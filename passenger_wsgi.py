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

# Dynamically load virtualenv site-packages if present
for site_packages in glob.glob(os.path.join(current_dir, '.venv', 'lib', 'python*', 'site-packages')):
    if site_packages not in sys.path:
        sys.path.insert(0, site_packages)

# Import Flask application instance for Phusion Passenger
from app import app as application
