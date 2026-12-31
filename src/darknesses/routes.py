"""Flask blueprint for the Darknesses BBS MUD web application."""
# pylint: disable=line-too-long, too-many-locals, too-many-branches, too-many-statements

import json
import logging
import os
from datetime import datetime, timezone

from flask import (
    Blueprint,
    jsonify,
    redirect,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.security import check_password_hash, generate_password_hash

from app import db
from darknesses.flask_models import (
    DarknessChatMessage,
    DarknessItem,
    DarknessNpc,
    DarknessPlayer,
    DarknessRoom,
    DarknessUser,
)

logger = logging.getLogger('darknesses')

darknesses_bp = Blueprint('darknesses', __name__)

RACE_BASE_STATS = {
    'Cyborg': {'str_stat': 13, 'hea_stat': 12, 'agi_stat': 10, 'int_stat': 11, 'cha_stat': 8, 'wil_stat': 10},
    'Bio-hacked': {'hea_stat': 13, 'str_stat': 11, 'cha_stat': 9, 'agi_stat': 11, 'int_stat': 10, 'wil_stat': 10},
    'Android': {'int_stat': 14, 'wil_stat': 12, 'cha_stat': 7, 'hea_stat': 10, 'str_stat': 10, 'agi_stat': 10},
    'Mutant': {'str_stat': 12, 'hea_stat': 13, 'wil_stat': 10, 'cha_stat': 8, 'agi_stat': 11, 'int_stat': 10},
    'Human': {'cha_stat': 12, 'wil_stat': 11, 'str_stat': 10, 'hea_stat': 10, 'agi_stat': 10, 'int_stat': 10},
    'Dark Elf': {'str_stat': 10, 'int_stat': 10, 'wil_stat': 11, 'agi_stat': 12, 'hea_stat': 8, 'cha_stat': 10},
    'Void-Walker': {'wil_stat': 14, 'agi_stat': 11, 'str_stat': 8, 'hea_stat': 10, 'int_stat': 10, 'cha_stat': 8},
    'Synth-Soul': {'int_stat': 15, 'cha_stat': 7, 'wil_stat': 12, 'str_stat': 8, 'hea_stat': 10, 'agi_stat': 10},
    'Orc': {'str_stat': 13, 'agi_stat': 13, 'int_stat': 8, 'cha_stat': 8, 'hea_stat': 10, 'wil_stat': 10},
    'Elf': {'agi_stat': 12, 'wil_stat': 10, 'hea_stat': 9, 'cha_stat': 11, 'str_stat': 9, 'int_stat': 10},
    'Goblin': {'cha_stat': 12, 'agi_stat': 11, 'str_stat': 8, 'int_stat': 10, 'hea_stat': 10, 'wil_stat': 10},
}

CLASS_MODS = {
    'Street Samurai': {'attack': 5},
    'Netrunner': {'mana_max': 40},
    'Techie': {'defense': 3},
    'Medie': {'hp_max': 40},
    'Fixer': {'money': 50},
    'Thief': {'attack': 3},
    'Heavy': {'defense': 5, 'hp_max': 30},
    'Psycher': {'mana_max': 40},
    'Warlock': {'mana_max': 40},
    'Priest': {'hp_max': 45},
    'Jade Dragon': {'attack': 3, 'hp_max': 25},
    'Trickster': {'mana_max': 30},
}

DIR_ALIASES = {
    'n': 'north',
    'north': 'north',
    's': 'south',
    'south': 'south',
    'e': 'east',
    'east': 'east',
    'w': 'west',
    'west': 'west',
}


def _ensure_world_seeded():
    """Ensure the starter hub rooms exist in the database."""
    hub = db.session.get(DarknessRoom, 1)
    if hub is not None:
        return hub

    hub = DarknessRoom(
        id=1,
        name='The Neon Hub',
        description='A bustling intersection of neon lights and rainy streets.',
        exits={'north': 2, 'east': 3, 'south': 4, 'west': 5},
        safe_zone=True,
        zone='hub',
        theme='urban',
        map_x=0,
        map_y=0,
    )
    north = DarknessRoom(
        id=2,
        name='Chrome Alley',
        description='Flickering holosignage reflects off rain-slicked steel.',
        exits={'south': 1},
        safe_zone=False,
        zone='hub',
        theme='alley',
        map_x=0,
        map_y=-1,
    )
    east = DarknessRoom(
        id=3,
        name='Black Market Exchange',
        description='Shady vendors trade cyberdecks, stims, and contraband.',
        exits={'west': 1},
        shop_name='Neon Exchange',
        safe_zone=True,
        zone='hub',
        theme='market',
        map_x=1,
        map_y=0,
    )
    south = DarknessRoom(
        id=4,
        name='Subway Access',
        description='The low hum of maglev trains echoes down concrete stairs.',
        exits={'north': 1},
        transporter_name='Central Line',
        safe_zone=True,
        zone='hub',
        theme='transit',
        map_x=0,
        map_y=1,
    )
    west = DarknessRoom(
        id=5,
        name='Data Terminal Plaza',
        description='Public uplinks line the plaza beneath glowing server towers.',
        exits={'east': 1},
        safe_zone=True,
        zone='hub',
        theme='plaza',
        map_x=-1,
        map_y=0,
    )
    db.session.add_all([hub, north, east, south, west])
    db.session.commit()
    logger.info('Seeded starter Darknesses hub rooms (ids 1-5).')
    return hub


def _status_str(player):
    return (
        f'HP:{player.hp}/{player.hp_max}'
        f'|MA:{player.mana}/{player.mana_max}'
        f'|LVL:{player.lvl}'
        f'|EXP:{player.exp}'
        f'|CR:{player.money}'
    )


def _format_look(player):
    room = player.location or _ensure_world_seeded()
    exits = room.exits or {}
    exit_str = ', '.join(exits.keys()) if exits else 'none'
    lines = [
        f'[Location] {room.name}',
        room.description,
        f'[Exits: {exit_str}]',
    ]
    npcs = DarknessNpc.query.filter_by(room_id=room.id).all()
    for npc in npcs:
        lines.append(f'[Entity] {npc.name} is here.')

    others = DarknessPlayer.query.filter_by(location_id=room.id, online=True).all()
    for other in others:
        if other.id != player.id and other.user:
            lines.append(f'[User] {other.user.username} is here.')

    items = DarknessItem.query.filter_by(room_id=room.id).all()
    if items:
        lines.append('Items: ' + ', '.join(i.name for i in items))

    return '\n'.join(lines)


def _current_player():
    user_id = session.get('darknesses_user_id')
    if not user_id:
        return None
    user = db.session.get(DarknessUser, user_id)
    if not user or not user.player:
        return None
    return user.player


@darknesses_bp.route('', strict_slashes=False)
@darknesses_bp.route('/', strict_slashes=False)
def index():
    """Serve the Darknesses BBS MUD web application interface."""
    game_html_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), 'templates', 'darknesses', 'game.html')
    )
    if os.path.exists(game_html_path):
        with open(game_html_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = content.replace('{% load static %}', '')
        content = content.replace(
            "{% static 'css/style.css' %}",
            url_for('darknesses_static', filename='css/style.css'),
        )
        content = content.replace(
            "{% static 'js/chat.js' %}",
            url_for('darknesses_static', filename='js/chat.js'),
        )
        content = content.replace(
            '/static/game/images/dark_work_logo.svg',
            url_for('static', filename='images/dark_work_logo.svg'),
        )
        return content
    logger.error('Darknesses game interface template not found at %s', game_html_path)
    return 'Darknesses BBS game interface not found.', 404


@darknesses_bp.route('/register/', methods=['POST'])
def register():
    """Register a new Darknesses user and player character."""
    name = (request.form.get('name') or '').strip()
    password = (request.form.get('password') or '').strip()
    race = request.form.get('race', 'Human')
    gender = request.form.get('gender', 'Other')
    game_class = request.form.get('gameClass', 'Street Samurai')

    if not name or not password:
        logger.warning('Registration failed: missing name or password.')
        return jsonify({'message': 'Name and password required.'}), 400

    custom_stats_json = request.form.get('stats')
    custom_stats = {}
    if custom_stats_json:
        try:
            custom_stats = json.loads(custom_stats_json)
        except json.JSONDecodeError:
            custom_stats = {}

    try:
        if DarknessUser.query.filter_by(username=name).first():
            logger.warning('Registration failed: handle "%s" already in use.', name)
            return jsonify({'message': 'Handle already in use.'}), 400

        start_room = _ensure_world_seeded()

        stats = {
            'str_stat': 10,
            'int_stat': 10,
            'wil_stat': 10,
            'agi_stat': 10,
            'hea_stat': 10,
            'cha_stat': 10,
        }
        if race in RACE_BASE_STATS:
            stats.update(RACE_BASE_STATS[race])

        if custom_stats:
            total_sum = 0
            for s_key in ('str', 'int', 'wil', 'agi', 'hea', 'cha'):
                val = int(custom_stats.get(s_key, 10))
                total_sum += val
                stats[f'{s_key}_stat'] += val - 10

            if total_sum > 80:
                logger.warning(
                    'Registration failed for "%s": stat total %d exceeds 80.', name, total_sum
                )
                return jsonify({
                    'message': (
                        f'Stat point allocation error. Max total points is 80 '
                        f'(You assigned {total_sum}).'
                    )
                }), 400

        c_mods = CLASS_MODS.get(game_class, {})
        attack = 10 + (stats['str_stat'] // 2) + c_mods.get('attack', 0)
        defense = 5 + (stats['agi_stat'] // 2) + c_mods.get('defense', 0)
        hp_max = 100 + (stats['hea_stat'] * 2) + c_mods.get('hp_max', 0)
        mana_max = 20 + (stats['wil_stat'] * 2) + c_mods.get('mana_max', 0)
        initial_money = 25 + c_mods.get('money', 0)

        now = datetime.now(timezone.utc)
        user = DarknessUser(
            username=name,
            password_hash=generate_password_hash(password),
        )
        db.session.add(user)
        db.session.flush()

        player = DarknessPlayer(
            user_id=user.id,
            race=race,
            gender=gender,
            game_class=game_class,
            location_id=start_room.id,
            money=initial_money,
            attack=attack,
            defense=defense,
            hp=hp_max,
            hp_max=hp_max,
            mana=mana_max,
            mana_max=mana_max,
            last_seen=now,
            last_activity=now,
            last_move_time=now,
            **stats,
        )
        db.session.add(player)
        db.session.commit()

        logger.info('Registered new Darknesses player "%s" (%s / %s).', name, race, game_class)
        return jsonify({'message': f'Character initialized! Welcome to the grid, {name}.'})
    except IntegrityError:
        db.session.rollback()
        logger.warning('Registration integrity error for "%s".', name)
        return jsonify({'message': 'Username already taken.'}), 400
    except OperationalError as exc:
        db.session.rollback()
        logger.error('Registration database error for "%s": %s', name, exc)
        return jsonify({'message': 'System initializing. Try again in 10 seconds.'}), 503


@darknesses_bp.route('/login/', methods=['POST'])
def login():
    """Authenticate an existing Darknesses player."""
    name = (request.form.get('name') or '').strip()
    password = (request.form.get('password') or '').strip()
    try:
        user = DarknessUser.query.filter_by(username=name).first()
        if user and check_password_hash(user.password_hash, password):
            session['darknesses_user_id'] = user.id
            now = datetime.now(timezone.utc)
            if user.player:
                user.player.online = True
                user.player.last_seen = now
                user.player.last_activity = now
                if user.player.location_id is None:
                    user.player.location_id = _ensure_world_seeded().id
                db.session.commit()
            logger.info('Darknesses login succeeded for "%s".', name)
            return jsonify({'success': True})
        logger.warning('Darknesses login failed for "%s".', name)
        return jsonify({'success': False, 'message': 'Invalid credentials'})
    except OperationalError as exc:
        logger.error('Login database error for "%s": %s', name, exc)
        return jsonify({'success': False, 'message': 'Database not ready.'})


@darknesses_bp.route('/command/', methods=['POST'])
def command():
    """Process an in-game terminal command."""
    player = _current_player()
    if not player:
        return jsonify({'message': 'Not authenticated'}), 401

    now = datetime.now(timezone.utc)
    player.last_seen = now
    player.last_activity = now

    payload = request.get_json(silent=True) or {}
    full_cmd = (payload.get('command') or '').strip()
    if not full_cmd:
        db.session.commit()
        return jsonify({'output': '', 'status': _status_str(player)})

    parts = full_cmd.split(' ', 1)
    cmd = parts[0].lower()
    args = parts[1].strip() if len(parts) > 1 else ''

    if cmd == 'exit':
        player.online = False
        db.session.commit()
        username = player.user.username if player.user else 'unknown'
        session.pop('darknesses_user_id', None)
        logger.info('Darknesses player "%s" logged out.', username)
        return jsonify({'output': 'LOGGING OUT...', 'status': 'OFFLINE', 'action': 'exit'})

    if cmd in ('look', 'l'):
        output = _format_look(player)
    elif cmd in DIR_ALIASES:
        direction = DIR_ALIASES[cmd]
        room = player.location or _ensure_world_seeded()
        target_id = (room.exits or {}).get(direction)
        if target_id is None:
            output = f'You cannot go {direction}.'
        else:
            target = db.session.get(DarknessRoom, target_id)
            if target is None:
                output = f'The way {direction} is blocked.'
            else:
                player.location = target
                player.location_id = target.id
                player.last_move_time = now
                db.session.flush()
                output = _format_look(player)
    elif cmd == 'who':
        online_players = DarknessPlayer.query.filter_by(online=True).all()
        lines = ['\n=== Nodes Currently Linked ===']
        for p in online_players:
            uname = p.user.username if p.user else 'unknown'
            bot_marker = ' (bot)' if p.is_bot else ''
            lines.append(f'  {uname}{bot_marker} (Lvl {p.lvl}) - {p.game_class}')
        output = '\n'.join(lines)
    elif cmd in ('stats', 'score'):
        output = (
            f'=== {player.user.username} ===\n'
            f'Race: {player.race} | Class: {player.game_class} | Level: {player.lvl}\n'
            f'HP: {player.hp}/{player.hp_max} | MA: {player.mana}/{player.mana_max}\n'
            f'STR:{player.str_stat} INT:{player.int_stat} WIL:{player.wil_stat} '
            f'AGI:{player.agi_stat} HEA:{player.hea_stat} CHA:{player.cha_stat}\n'
            f'ATK:{player.attack} DEF:{player.defense} Credits:{player.money}'
        )
    elif cmd == 'say' and args:
        msg = DarknessChatMessage(
            sender_id=player.user_id,
            room_id=player.location_id,
            content=args,
        )
        db.session.add(msg)
        output = f'You say: {args}'
    elif cmd == 'help':
        output = 'Commands: look (l), n/s/e/w, who, stats, say <msg>, help, exit'
    else:
        output = f'Unknown command: {cmd}. Type "help" for available commands.'

    db.session.commit()
    return jsonify({'output': output, 'status': _status_str(player)})


@darknesses_bp.route('/poll/', methods=['GET'])
def poll():
    """Return live status, room occupants, and items for the side panel."""
    player = _current_player()
    if not player:
        return jsonify({'authenticated': False})

    room = player.location or _ensure_world_seeded()
    npcs = [
        {'name': n.name, 'lvl': n.lvl, 'hp': n.hp, 'hp_max': n.hp_max}
        for n in DarknessNpc.query.filter_by(room_id=room.id).all()
    ]
    players = [
        {
            'user__username': p.user.username if p.user else 'unknown',
            'lvl': p.lvl,
            'is_bot': p.is_bot,
        }
        for p in DarknessPlayer.query.filter_by(location_id=room.id, online=True).all()
    ]
    items = [{'name': i.name} for i in DarknessItem.query.filter_by(room_id=room.id).all()]

    return jsonify({
        'authenticated': True,
        'status': _status_str(player),
        'location': room.name,
        'npcs': npcs,
        'players': players,
        'items': items,
        'notification': '',
    })


@darknesses_bp.route('/map/', methods=['GET'])
def map_api():
    """Return world rooms and coordinates for the minimap canvas."""
    player = _current_player()
    if not player:
        return jsonify({'authenticated': False})

    _ensure_world_seeded()
    rooms = []
    for r in DarknessRoom.query.all():
        rooms.append({
            'id': r.id,
            'name': r.name,
            'x': r.map_x,
            'y': r.map_y,
            'exits': r.exits or {},
            'current': r.id == player.location_id,
            'safe_zone': r.safe_zone,
        })
    return jsonify({'authenticated': True, 'rooms': rooms})


@darknesses_bp.route('/guide/', methods=['GET'])
def user_guide():
    """Redirect to the Flask-served Darknesses user guide page."""
    return redirect(url_for('document', project='darknesses', doc_type='user_guide'))
