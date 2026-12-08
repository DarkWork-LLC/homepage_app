#!/usr/bin/env python3
"""WSGI entry point for Django project (Python 3.13) on Namecheap (Phusion Passenger)."""

import sys
import os

# Get absolute path of current directory
try:
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CURRENT_DIR = os.getcwd()

SRC_DIR = os.path.join(CURRENT_DIR, 'src')

# Add application root and src directory to Python path
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Explicitly add Python 3.13 virtual environment site-packages on Namecheap/cPanel
HOME = os.path.expanduser('~')
PYTHON_VERSION = '3.13'
VENV_SITE_PACKAGES = os.path.join(HOME, 'virtualenv', 'homepage_app', PYTHON_VERSION, 'lib', f'python{PYTHON_VERSION}', 'site-packages')
LOCAL_VENV_SITE_PACKAGES = os.path.join(CURRENT_DIR, '.venv', 'lib', f'python{PYTHON_VERSION}', 'site-packages')

for site_packages in [VENV_SITE_PACKAGES, LOCAL_VENV_SITE_PACKAGES]:
    if os.path.exists(site_packages) and site_packages not in sys.path:
        sys.path.insert(0, site_packages)

# Configure Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')

# Initialize Django WSGI application
try:
    from django.core.wsgi import get_wsgi_application
    application = get_wsgi_application()
except Exception as e:
    import traceback
    print("CRITICAL: Failed to load Django WSGI application in passenger_wsgi.py:", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    raise
