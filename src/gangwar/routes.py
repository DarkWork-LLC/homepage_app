"""Flask blueprint for the Gang War MUD web application."""

import logging
import os

from flask import (
    Blueprint,
    jsonify,
    request,
    send_from_directory,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app import db
from gangwar.flask_models import (
    GangwarChatMessage,
    GangwarNpc,
    GangwarPlayer,
    GangwarRoom,
    GangwarUser,
)

logger = logging.getLogger('gangwar')

gangwar_bp = Blueprint('gangwar', __name__)

HUB_ROOM_ID = 1


def _ensure_world_seeded():
    """Ensure the starter hub rooms exist in the database."""
    hub = db.session.get(GangwarRoom, 1)
    if hub is not None:
        return hub

    hub = GangwarRoom(
        id=1,
        name='The Neon Hub',
        description='A bustling intersection of neon lights and rainy streets in the dystopian urban wasteland.',
        exits={'north': 2, 'east': 3, 'south': 4, 'west': 5},
        safe_zone=True,
        zone='hub',
        theme='urban',
        map_x=0,
        map_y=0,
    )
    alley = GangwarRoom(
        id=2,
        name='Chrome Alley',
        description='Flickering holosignage reflects off rain-slicked steel and gang tags.',
        exits={'south': 1},
        safe_zone=False,
        zone='hub',
        theme='alley',
        map_x=0,
        map_y=-1,
    )
    db.session.add_all([hub, alley])
    db.session.commit()
    return hub


def _current_player():
    user_id = session.get('gangwar_user_id')
    if not user_id:
        return None
    user = db.session.get(GangwarUser, user_id)
    if not user or not user.player:
        return None
    return user.player


@gangwar_bp.route('', strict_slashes=False)
@gangwar_bp.route('/', strict_slashes=False)
def index():
    """Serve the Gang War MUD web application interface."""
    game_html_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), 'templates', 'game', 'game.html')
    )
    if os.path.exists(game_html_path):
        with open(game_html_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = content.replace('{% load static %}', '')
        content = content.replace(
            "{% static 'game/css/style.css' %}",
            url_for('gangwar.gangwar_static', filename='game/css/style.css'),
        )
        content = content.replace(
            '/static/game/images/dark_work_logo.svg',
            url_for('static', filename='images/dark_work_logo.svg'),
        )
        return content
    logger.error('Gang War game interface template not found at %s', game_html_path)
    return 'Gang War MUD game interface not found.', 404


@gangwar_bp.route('/static/<path:filename>')
def gangwar_static(filename):
    """Serve Gang War static assets."""
    gangwar_static_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), 'static')
    )
    return send_from_directory(gangwar_static_dir, filename)


@gangwar_bp.route('/register/', methods=['POST'])
def register():
    """Register a new Gang War user and player character."""
    data = request.get_json(silent=True) or request.form
    name = (data.get('name') or '').strip()
    password = (data.get('password') or '').strip()
    race = data.get('race', 'Human')
    gender = data.get('gender', 'Other')
    game_class = data.get('gameClass', 'Street Samurai')
    gang_name = data.get('gang_name', 'The Syndicate')

    if not name or not password:
        logger.warning('Gangwar registration failed: missing name or password.')
        return jsonify({'message': 'Name and password required.'}), 400

    try:
        if GangwarUser.query.filter_by(username=name).first():
            logger.warning('Gangwar registration failed: handle "%s" already in use.', name)
            return jsonify({'message': 'Handle already in use.'}), 400

        start_room = _ensure_world_seeded()

        user = GangwarUser(
            username=name,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.flush()

        player = GangwarPlayer(
            user_id=user.id,
            race=race,
            gender=gender,
            game_class=game_class,
            gang_name=gang_name or 'The Syndicate',
            location_id=start_room.id,
            online=True,
            money=1000,
            hp=100,
            hp_max=100
        )
        db.session.add(player)
        db.session.commit()

        session['gangwar_user_id'] = user.id
        logger.info('Registered new Gang War player "%s" (%s / %s).', name, race, game_class)
        return jsonify({'message': 'Registered successfully.', 'status': 'ok'})
    except IntegrityError:
        db.session.rollback()
        return jsonify({'message': 'Handle already in use.'}), 400
    except Exception as exc:
        db.session.rollback()
        logger.exception('Gangwar registration error: %s', exc)
        return jsonify({'message': 'Database error. Try again.'}), 503


@gangwar_bp.route('/login/', methods=['POST'])
def login():
    """Log in an existing Gang War user."""
    data = request.get_json(silent=True) or request.form
    name = (data.get('name') or '').strip()
    password = (data.get('password') or '').strip()

    if not name or not password:
        return jsonify({'message': 'Name and password required.'}), 400

    user = GangwarUser.query.filter_by(username=name).first()
    if user and check_password_hash(user.password_hash, password):
        session['gangwar_user_id'] = user.id
        if user.player:
            user.player.online = True
            db.session.commit()
        logger.info('Gang War login succeeded for "%s".', name)
        return jsonify({'message': 'Login successful.', 'status': 'ok', 'success': True})

    logger.warning('Gang War login failed for "%s".', name)
    return jsonify({'message': 'Login failed.', 'success': False}), 400


@gangwar_bp.route('/logout/', methods=['POST'])
def logout():
    """Log out the current Gang War player."""
    player = _current_player()
    if player:
        player.online = False
        db.session.commit()
    session.pop('gangwar_user_id', None)
    return jsonify({'message': 'Logged out.', 'status': 'ok'})


@gangwar_bp.route('/player/info/', methods=['GET'])
def player_info():
    """Return current player info."""
    player = _current_player()
    if not player:
        return jsonify({'player_name': 'Unknown', 'authenticated': False})
    return jsonify({
        'player_name': player.user.username,
        'level': player.lvl,
        'hp': player.hp,
        'hp_max': player.hp_max,
        'authenticated': True,
    })


@gangwar_bp.route('/poll/', methods=['GET'])
def poll():
    """Poll for game status, notifications, and room chat."""
    player = _current_player()
    if not player:
        return jsonify({'status': 'idle', 'authenticated': False})

    player.online = True
    db.session.commit()

    notification = player.notification
    if notification:
        player.notification = ''
        db.session.commit()

    chat_msgs = []
    if player.location_id:
        msgs = GangwarChatMessage.query.filter_by(room_id=player.location_id).order_by(
            GangwarChatMessage.created_at.desc()
        ).limit(10).all()
        for m in reversed(msgs):
            sender = db.session.get(GangwarUser, m.sender_id) if m.sender_id else None
            chat_msgs.append({
                'player': sender.username if sender else 'System',
                'message': m.content,
                'is_bot': False
            })

    status_str = f'HP:{player.hp}/{player.hp_max}|MA:{player.mana}/{player.mana_max}'
    return jsonify({
        'status': status_str,
        'authenticated': True,
        'notification': notification,
        'chat': chat_msgs
    })


@gangwar_bp.route('/map/', methods=['GET'])
def map_data():
    """Return map rooms."""
    player = _current_player()
    if not player:
        return jsonify({'rooms': [], 'authenticated': False})
    rooms = GangwarRoom.query.all()
    room_list = [{
        'id': r.id,
        'name': r.name,
        'x': r.map_x,
        'y': r.map_y,
        'current': r.id == player.location_id
    } for r in rooms]
    return jsonify({'rooms': room_list, 'authenticated': True})


@gangwar_bp.route('/command/', methods=['POST'])
def command():
    """Execute a MUD command."""
    player = _current_player()
    if not player:
        return jsonify({'output': 'NOT AUTHENTICATED.', 'status': ''})

    player.online = True
    db.session.commit()

    data = request.get_json(silent=True) or request.form
    cmd = (data.get('command') or '').strip().lower()
    chat_msg = data.get('chat')

    if chat_msg and player.location_id:
        msg = GangwarChatMessage(
            sender_id=player.user_id,
            room_id=player.location_id,
            content=chat_msg
        )
        db.session.add(msg)
        db.session.commit()
        output = f'You say: {chat_msg}'
    elif cmd in ('look', 'l'):
        room = player.location or _ensure_world_seeded()
        exits = room.exits or {}
        exit_str = ', '.join(exits.keys()) if exits else 'none'
        output = f'[Location] {room.name}\n{room.description}\n[Exits: {exit_str}]'
        npcs = GangwarNpc.query.filter_by(room_id=room.id).all()
        for npc in npcs:
            output += f'\n[Entity] {npc.name} is here.'
        others = GangwarPlayer.query.filter_by(location_id=room.id, online=True).all()
        for o in others:
            if o.id != player.id and o.user:
                output += f'\n[User] {o.user.username} is here.'
    elif cmd in ('n', 'north', 's', 'south', 'e', 'east', 'w', 'west'):
        room = player.location
        exits = room.exits if room else {}
        dir_map = {'n': 'north', 's': 'south', 'e': 'east', 'w': 'west'}
        target_dir = dir_map.get(cmd, cmd)
        next_room_id = exits.get(target_dir)
        if next_room_id:
            next_room = db.session.get(GangwarRoom, next_room_id)
            if next_room:
                player.location_id = next_room.id
                db.session.commit()
                room = next_room
        exits_str = ', '.join((room.exits or {}).keys()) if room else 'none'
        output = f'[Location] {room.name if room else "Unknown"}\n{room.description if room else ""}\n[Exits: {exits_str}]'
    elif cmd == 'status':
        output = (
            f'=== CHARACTER STATUS ===\n'
            f'Name: {player.user.username}\n'
            f'Race: {player.race} | Class: {player.game_class} | Gang: {player.gang_name}\n'
            f'Level: {player.lvl} | EXP: {player.exp}\n'
            f'HP: {player.hp}/{player.hp_max} | Mana: {player.mana}/{player.mana_max}\n'
            f'Money: ${player.money} | Karma: {player.karma} | Deaths: {player.deaths}'
        )
    elif cmd == 'help':
        output = (
            '=== GANG WAR MUD COMMANDS ===\n'
            'LOOK / L           — Examine current room\n'
            'NORTH / SOUTH / ... — Move between rooms\n'
            'STATUS             — Show character stats\n'
            'HELP               — Show this help message'
        )
    else:
        output = f'Unknown command: "{cmd}". Type HELP for available commands.'

    status_str = f'HP:{player.hp}/{player.hp_max}|MA:{player.mana}/{player.mana_max}'
    return jsonify({'output': output, 'status': status_str})
