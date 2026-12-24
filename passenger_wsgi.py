#!/usr/bin/env python3
"""WSGI entry point for Phusion Passenger on Namecheap hosting."""

import glob
import os
import sys
import traceback
from datetime import datetime

# Get absolute path of current directory
try:
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CURRENT_DIR = os.getcwd()

HOME = os.path.expanduser('~')


def log_error(err_str):
    """Write startup errors to passenger_error.log for server debugging."""
    for log_dir in [CURRENT_DIR, os.path.join(HOME, 'homepage_app'), os.path.join(HOME, 'public_html')]:
        if os.path.isdir(log_dir):
            try:
                log_file = os.path.join(log_dir, 'passenger_error.log')
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{datetime.now().isoformat()}] WSGI ERROR:\n{err_str}\n\n")
            except Exception:
                pass


try:
    # Candidate project directories (both local directory and standard homepage_app location)
    candidate_dirs = [
        CURRENT_DIR,
        os.path.join(HOME, 'homepage_app'),
        os.path.join(HOME, 'public_html')
    ]

    for pdir in candidate_dirs:
        if os.path.isdir(pdir) and pdir not in sys.path:
            sys.path.insert(0, pdir)
        src_dir = os.path.join(pdir, 'src')
        if os.path.isdir(src_dir) and src_dir not in sys.path:
            sys.path.insert(0, src_dir)

    # Universally discover and add virtual environment site-packages on Namecheap/cPanel
    possible_site_packages = []

    # 0. Check python executable prefix site-packages
    if sys.executable:
        exec_dir = os.path.dirname(sys.executable)
        venv_prefix = os.path.dirname(exec_dir)
        possible_site_packages.extend(glob.glob(os.path.join(venv_prefix, 'lib', 'python*', 'site-packages')))
        possible_site_packages.extend(glob.glob(os.path.join(venv_prefix, 'lib64', 'python*', 'site-packages')))

    # 1. Search ALL cPanel virtualenv paths under ~/virtualenv/ (regardless of app name)
    cpanel_virtualenv_root = os.path.join(HOME, 'virtualenv')
    if os.path.isdir(cpanel_virtualenv_root):
        possible_site_packages.extend(glob.glob(os.path.join(cpanel_virtualenv_root, '*', '*', 'lib', 'python*', 'site-packages')))
        possible_site_packages.extend(glob.glob(os.path.join(cpanel_virtualenv_root, '*', 'lib', 'python*', 'site-packages')))

    # 2. Search local .venv and venv paths
    for venv_base in candidate_dirs:
        possible_site_packages.extend(glob.glob(os.path.join(venv_base, '.venv', 'lib*', 'python*', 'site-packages')))
        possible_site_packages.extend(glob.glob(os.path.join(venv_base, 'venv', 'lib*', 'python*', 'site-packages')))

    for site_packages in possible_site_packages:
        if os.path.exists(site_packages) and site_packages not in sys.path:
            sys.path.insert(0, site_packages)

    # Initialize Flask WSGI application
    from app import app as application

except Exception:
    err_tb = traceback.format_exc()
    log_error(err_tb)
    sys.stderr.write(err_tb)

    def application(environ, start_response):
        """Fallback WSGI application to render error trace on 500 status."""
        status = '500 Internal Server Error'
        headers = [('Content-Type', 'text/plain; charset=utf-8')]
        start_response(status, headers)
        return [f"Phusion Passenger WSGI Application Load Error:\n\n{err_tb}".encode('utf-8')]
