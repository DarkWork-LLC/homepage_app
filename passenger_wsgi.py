"""WSGI entry point for Namecheap (Phusion Passenger) hosting deployment."""

import sys
import os
import glob

# Determine application root directory (works whether run from homepage_app or public_html)
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser('~')

# Find where homepage_app is located
if os.path.exists(os.path.join(CURRENT_DIR, 'src', 'app.py')):
    APP_ROOT = CURRENT_DIR
elif os.path.exists(os.path.join(HOME, 'homepage_app', 'src', 'app.py')):
    APP_ROOT = os.path.join(HOME, 'homepage_app')
elif os.path.exists(os.path.join(HOME, 'public_html', 'homepage_app', 'src', 'app.py')):
    APP_ROOT = os.path.join(HOME, 'public_html', 'homepage_app')
else:
    APP_ROOT = CURRENT_DIR

SRC_DIR = os.path.join(APP_ROOT, 'src')

if APP_ROOT not in sys.path:
    sys.path.insert(0, APP_ROOT)

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Dynamically locate and add virtualenv site-packages to sys.path on Namecheap/cPanel
search_patterns = [
    os.path.join(APP_ROOT, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'public_html', 'homepage_app', '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'homepage_app', '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', 'public_html', 'homepage_app', '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', 'homepage_app', '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, '.local', 'lib', 'python*', 'site-packages'),
]

for pattern in search_patterns:
    for site_packages in glob.glob(pattern):
        if site_packages not in sys.path:
            sys.path.insert(0, site_packages)

# Import Flask app instance as 'application' for Phusion Passenger
from app import app as application
