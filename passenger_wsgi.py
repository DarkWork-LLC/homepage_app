"""WSGI entry point for Namecheap (Phusion Passenger) hosting deployment."""

import sys
import os
import glob

# Add root and src directory to Python path so Flask app in src/app.py can be imported
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, 'src')

if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Dynamically locate and add virtualenv site-packages to sys.path on Namecheap/cPanel
HOME = os.path.expanduser('~')
APP_NAME = os.path.basename(ROOT_DIR)

search_patterns = [
    os.path.join(ROOT_DIR, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'public_html', APP_NAME, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, APP_NAME, '.venv', 'lib', 'python*', 'site-packages'),
    os.path.join(ROOT_DIR, '.venv', '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'public_html', APP_NAME, '.venv', '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, APP_NAME, '.venv', '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', 'public_html', APP_NAME, '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', 'public_html', APP_NAME, 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', APP_NAME, '*', 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, 'virtualenv', APP_NAME, 'lib', 'python*', 'site-packages'),
    os.path.join(HOME, '.local', 'lib', 'python*', 'site-packages'),
]

for pattern in search_patterns:
    for site_packages in glob.glob(pattern):
        if site_packages not in sys.path:
            sys.path.insert(0, site_packages)

# Import Flask app instance as 'application' for Phusion Passenger
from app import app as application
