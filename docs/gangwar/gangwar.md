# Gangwar MUD — Integrated into Homepage Project

The Gangwar MUD has been folded into the homepage project as a Django app, similar to `snes` and `darknesses`. It is accessible at `/gangwar/play/`.
```

## Features

- **Room-based bot AI**: Bots only appear in wandering/street rooms
- **Room-filtered chat**: You only see messages from players/bots in the same room
- **Dynamic economy**: Fluctuating drug prices with daily market alerts
- **PVP framework**: Player vs player challenge system
- **High score tracking**: Persistent leaderboard
- **Extensive combat system**: Multiple weapons, special ammo, body armor
- **Gang management**: Recruit and manage gang members
- **Banking system**: Deposit money for interest
- **Day/night cycle**: Time progression with step limits
- **Random encounters**: Police chases, gang fights, and more

## Database

All components share the same SQLite database (`db.sqlite3`) located at the project root. Migrations are handled through Django's migration system.

## Management Commands

- `python manage.py init_game` — Initialize/regenerate the game world
- `python manage.py create_bots --count N` — Create AI bots
- `python manage.py start_mud_server --port PORT` — Start the telnet MUD server
- `python manage.py clean_world --days N` — Clean stale sessions/players
- `python manage.py process_bots` — Process bot AI tick manually

## Deployment

The game is deployed as part of the homepage project. See the project's README for deployment instructions.

## License

This software is the exclusive property of Dark Work. Unauthorized use, copying, or distribution is prohibited.
