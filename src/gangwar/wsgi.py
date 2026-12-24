"""
WSGI config for the Gangwar MUD project.
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gangwar.settings")

application = get_wsgi_application()
