"""SQLAlchemy models for the Darknesses BBS MUD Flask blueprint."""

from datetime import datetime, timezone

from app import db


def _utcnow():
    return datetime.now(timezone.utc)


class DarknessRoom(db.Model):
    """A location in the Darknesses BBS world grid."""

    __tablename__ = 'darknesses_room'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    exits = db.Column(db.JSON, nullable=False, default=dict)
    shop_name = db.Column(db.String(255), nullable=True)
    transporter_name = db.Column(db.String(255), nullable=True)
    safe_zone = db.Column(db.Boolean, nullable=False, default=False)
    zone = db.Column(db.String(100), nullable=False, default='hub', index=True)
    theme = db.Column(db.String(100), nullable=False, default='urban')
    map_x = db.Column(db.Integer, nullable=False, default=0)
    map_y = db.Column(db.Integer, nullable=False, default=0)


class DarknessUser(db.Model):
    """User account for Darknesses BBS authentication."""

    __tablename__ = 'darknesses_user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=_utcnow)

    player = db.relationship(
        'DarknessPlayer',
        back_populates='user',
        uselist=False,
        cascade='all, delete-orphan',
    )


class DarknessPlayer(db.Model):
    """Player character state linked to a DarknessUser."""

    __tablename__ = 'darknesses_player'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('darknesses_user.id'),
        unique=True,
        nullable=False,
    )
    user = db.relationship('DarknessUser', back_populates='player')

    lvl = db.Column(db.Integer, nullable=False, default=1)
    exp = db.Column(db.Integer, nullable=False, default=0)
    money = db.Column(db.Integer, nullable=False, default=25)
    hp = db.Column(db.Integer, nullable=False, default=100)
    hp_max = db.Column(db.Integer, nullable=False, default=100)
    mana = db.Column(db.Integer, nullable=False, default=20)
    mana_max = db.Column(db.Integer, nullable=False, default=20)

    str_stat = db.Column(db.Integer, nullable=False, default=10)
    int_stat = db.Column(db.Integer, nullable=False, default=10)
    wil_stat = db.Column(db.Integer, nullable=False, default=10)
    agi_stat = db.Column(db.Integer, nullable=False, default=10)
    hea_stat = db.Column(db.Integer, nullable=False, default=10)
    cha_stat = db.Column(db.Integer, nullable=False, default=10)

    stat_points = db.Column(db.Integer, nullable=False, default=0)
    attack = db.Column(db.Integer, nullable=False, default=10)
    defense = db.Column(db.Integer, nullable=False, default=5)

    location_id = db.Column(db.Integer, db.ForeignKey('darknesses_room.id'), nullable=True)
    location = db.relationship('DarknessRoom', foreign_keys=[location_id])

    race = db.Column(db.String(50), nullable=False, default='Human')
    gender = db.Column(db.String(20), nullable=False, default='Other')
    game_class = db.Column(db.String(50), nullable=False, default='Street Samurai')
    online = db.Column(db.Boolean, nullable=False, default=False)
    is_bot = db.Column(db.Boolean, nullable=False, default=False)
    karma = db.Column(db.Integer, nullable=False, default=0)
    last_seen = db.Column(db.DateTime, default=_utcnow)
    last_activity = db.Column(db.DateTime, default=_utcnow)
    last_move_time = db.Column(db.DateTime, default=_utcnow)


class DarknessNpc(db.Model):
    """Non-player character occupying a room."""

    __tablename__ = 'darknesses_npc'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    lvl = db.Column(db.Integer, nullable=False, default=1)
    hp = db.Column(db.Integer, nullable=False, default=50)
    hp_max = db.Column(db.Integer, nullable=False, default=50)
    room_id = db.Column(db.Integer, db.ForeignKey('darknesses_room.id'), nullable=True)
    room = db.relationship('DarknessRoom', foreign_keys=[room_id])


class DarknessItem(db.Model):
    """Item placed in a room or inventory."""

    __tablename__ = 'darknesses_item'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    item_type = db.Column(db.String(50), nullable=False, default='misc')
    price = db.Column(db.Integer, nullable=False, default=0)
    room_id = db.Column(db.Integer, db.ForeignKey('darknesses_room.id'), nullable=True)
    room = db.relationship('DarknessRoom', foreign_keys=[room_id])


class DarknessChatMessage(db.Model):
    """In-game chat / room message."""

    __tablename__ = 'darknesses_chatmessage'

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('darknesses_user.id'), nullable=True)
    room_id = db.Column(db.Integer, db.ForeignKey('darknesses_room.id'), nullable=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=_utcnow)
