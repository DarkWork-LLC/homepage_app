"""WSGI entry point for Namecheap (Phusion Passenger) hosting."""

import sys
import os
import glob

# Add application root and src directories to Python path
try:
    current_dir = os.path.dirname(os.path.abspath(__file__))
except NameError:
    current_dir = os.getcwd()

src_dir = os.path.join(current_dir, 'src')

if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

HOME = os.path.expanduser('~')
APP_NAME = os.path.basename(current_dir)

# Dynamically locate and add virtualenv site-packages (supporting .venv and Namecheap cPanel virtualenv)
search_patterns = [
    os.path.join(current_dir, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', APP_NAME, '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', 'public_html', APP_NAME, '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'public_html', APP_NAME, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, '.local', 'lib', 'python*', 'site-packages'),
]

for pattern in search_patterns:
    for site_packages in glob.glob(pattern):
        if site_packages not in sys.path:
            sys.path.insert(0, site_packages)

try:
    # Import Flask application instance for Phusion Passenger
    from app import app as application
except Exception as e:
    import traceback
    print("Error loading Flask application in passenger_wsgi.py:", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    raise
