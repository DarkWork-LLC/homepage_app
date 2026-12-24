"""
ASGI config for the Gangwar MUD project.

Exposes the ASGI application for WebSocket / async-capable deployment.
The game also ships a dedicated asyncio telnet server (see
``game/mud_server.py``) for native MUD clients.
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gangwar.settings")

application = get_asgi_application()
