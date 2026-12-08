#!/usr/bin/env python3
"""WSGI entry point for Flask project (Python 3.13) on Namecheap (Phusion Passenger)."""

import glob
import os
import sys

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

# Dynamically discover and add virtual environment site-packages on Namecheap/cPanel
HOME = os.path.expanduser('~')
possible_site_packages = []

# 1. Search cPanel virtualenv paths: ~/virtualenv/homepage_app/*/lib/python*/site-packages
cpanel_venv_dir = os.path.join(HOME, 'virtualenv', 'homepage_app')
if os.path.isdir(cpanel_venv_dir):
    possible_site_packages.extend(glob.glob(os.path.join(cpanel_venv_dir, '*', 'lib', 'python*', 'site-packages')))

# 2. Search local .venv paths: .venv/lib*/python*/site-packages
for venv_base in [CURRENT_DIR, os.path.join(HOME, 'homepage_app')]:
    possible_site_packages.extend(glob.glob(os.path.join(venv_base, '.venv', 'lib*', 'python*', 'site-packages')))

for site_packages in possible_site_packages:
    if os.path.exists(site_packages) and site_packages not in sys.path:
        sys.path.insert(0, site_packages)

# Initialize Flask WSGI application
try:
    from app import app as application
except Exception as e:
    import traceback
    print("CRITICAL: Failed to load Flask WSGI application in passenger_wsgi.py:", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    raise
