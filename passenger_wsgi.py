#!/usr/bin/env python3
"""WSGI entry point for Flask application on Namecheap (Phusion Passenger)."""

import sys
import os
import glob

# Get absolute path of current directory and src directory
try:
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CURRENT_DIR = os.getcwd()

SRC_DIR = os.path.join(CURRENT_DIR, 'src')

# Add to Python path
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Add virtualenv site-packages for Flask and dependencies on cPanel / Namecheap
HOME = os.path.expanduser('~')
APP_NAME = os.path.basename(CURRENT_DIR)

search_patterns = [
    os.path.join(CURRENT_DIR, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', APP_NAME, '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', 'public_html', APP_NAME, '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'public_html', APP_NAME, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, '.local', 'lib', 'python*', 'site-packages'),
]

for pattern in search_patterns:
    for site_packages in glob.glob(pattern):
        if site_packages not in sys.path:
            sys.path.insert(0, site_packages)

# Import Flask app instance as 'application' required by Phusion Passenger
try:
    from app import app as application
    # Ensure production configuration for Flask under Phusion Passenger
    application.config['DEBUG'] = False
except Exception as e:
    import traceback
    print("CRITICAL: Failed to load Flask application in passenger_wsgi.py:", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    raise
