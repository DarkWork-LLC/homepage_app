import json
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.db import OperationalError
from django.utils import timezone
from .models import Player, Room
from . import services


@csrf_exempt
def ensure_world(request=None):
    """Idempotently generate the world if it has not been created."""
    if not Room.objects.filter(id=services.HUB_ROOM_ID).exists():
        services.init_world()
    ensure_bots(request)


def ensure_bots(request):
    """Seed a handful of AI bots on first visit if none exist."""
    if not Player.objects.filter(is_bot=True).exists():
        try:
            services.create_bot(count=10)
        except Exception:
            pass


def ensure_player(request):
    """Create a Player record for the logged-in user if missing."""
    try:
        return request.user.player
    except Player.DoesNotExist:
        player = Player.objects.create(user=request.user, online=True)
        services.new_player_state(player)
        return player


def index(request):
    try:
        ensure_world(request)
        if request.user.is_authenticated:
            ensure_player(request)
            return render(request, "game/game.html")
        return render(request, "game/login.html")
    except OperationalError:
        return JsonResponse(
            {"error": "Database is being initialized. Please refresh in a moment."},
            status=503)


@csrf_exempt
def register_view(request):
    if request.method == "POST":
        name = request.POST.get("name")
        password = request.POST.get("password")
        race = request.POST.get("race", "Human")
        gender = request.POST.get("gender", "Other")
        game_class = request.POST.get("gameClass", "Street Samurai")
        gang_name = request.POST.get("gang_name", "")

        if not name or not password:
            return JsonResponse({"message": "Name and password required."}, status=400)
        if User.objects.filter(username=name).exists():
            return JsonResponse({"message": "Handle already in use."}, status=400)

        try:
            ensure_world(request)
            user = User.objects.create_user(username=name, password=password)
            player = Player.objects.create(user=user, online=True)
            services.new_player_state(player, race=race, game_class=game_class, gender=gender)
            if gang_name:
                player.gang_name = gang_name
                player.save(update_fields=["gang_name"])
            login(request, user)
            return JsonResponse({"message": "Registered.", "status": "ok"})
        except OperationalError:
            return JsonResponse({"message": "Database error. Try again."}, status=503)
    return JsonResponse({"message": "Use POST."}, status=400)


@csrf_exempt
def login_view(request):
    if request.method == "POST":
        name = request.POST.get("name")
        password = request.POST.get("password")
        user = authenticate(request, username=name, password=password)
        if user is not None:
            ensure_world(request)
            login(request, user)
            player = ensure_player(request)
            player.online = True
            player.save(update_fields=["online"])
            return JsonResponse({"message": "Login successful.", "status": "ok"})
        return JsonResponse({"message": "Login failed."}, status=400)
    return render(request, "game/login.html")


@csrf_exempt
def logout_view(request):
    if request.user.is_authenticated:
        try:
            player = request.user.player
            player.online = False
            player.save(update_fields=["online"])
        except Exception:
            pass
        logout(request)
    return JsonResponse({"message": "Logged out.", "status": "ok"})


@csrf_exempt
def command_view(request):
    try:
        if not request.user.is_authenticated:
            return JsonResponse({"output": "NOT AUTHENTICATED.", "status": ""})
        player = ensure_player(request)
        player.online = True
        player.save(update_fields=["online"])

        if request.method == "POST":
            try:
                data = json.loads(request.body)
            except Exception:
                data = request.POST.dict()
            command = data.get("command", "")
            chat = data.get("chat")
            output = services.execute_command(player, command, chat_msg=chat)
            if player.notification:
                output = player.notification + "\n" + output
                player.notification = ""
                player.save(update_fields=["notification"])
            return JsonResponse({"output": output, "status": services.get_status_str(player)})
        output = services.execute_command(player, "look")
        return JsonResponse({"output": output, "status": services.get_status_str(player)})
    except OperationalError:
        return JsonResponse({"output": "Database error. Reconnecting...", "status": "OFFLINE"})


@csrf_exempt
def poll_view(request):
    try:
        if not request.user.is_authenticated:
            return JsonResponse({"status": "idle", "authenticated": False})
        player = ensure_player(request)
        if not player.online:
            player.online = True
            player.save(update_fields=["online"])
        data = services.get_poll_data(player)
        data["authenticated"] = True
        return JsonResponse(data)
    except (OperationalError, Exception):
        return JsonResponse({"status": "db_not_ready", "authenticated": False})


@csrf_exempt
def map_api_view(request):
    try:
        if not request.user.is_authenticated:
            return JsonResponse({"rooms": [], "authenticated": False})
        player = ensure_player(request)
        return JsonResponse({"rooms": services.get_map_data(player), "authenticated": True})
    except (OperationalError, Exception):
        return JsonResponse({"rooms": [], "authenticated": False})


@csrf_exempt
def player_info_view(request):
    try:
        if not request.user.is_authenticated:
            return JsonResponse({"player_name": "Unknown", "authenticated": False})
        player = ensure_player(request)
        return JsonResponse({
            "player_name": request.user.username,
            "level": player.lvl,
            "hp": player.hp,
            "hp_max": player.hp_max,
            "authenticated": True,
        })
    except (OperationalError, Exception):
        return JsonResponse({"player_name": "Unknown", "authenticated": False})


@csrf_exempt
def chat_users_view(request):
    """Return players and bots in the current room."""
    try:
        if not request.user.is_authenticated:
            return JsonResponse({"users": [], "authenticated": False})
        player = ensure_player(request)
        qs = Player.objects.filter(location=player.location, online=True)
        users = [{"name": p.user.username, "type": "Bot" if p.is_bot else "Player",
                  "is_bot": p.is_bot, "level": p.lvl} for p in qs]
        return JsonResponse({"users": users, "authenticated": True})
    except (OperationalError, Exception):
        return JsonResponse({"users": [], "authenticated": False})


def user_guide_view(request):
    return render(request, "user_guide.html")