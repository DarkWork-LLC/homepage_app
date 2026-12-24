#!/usr/bin/env python3
"""WSGI entry point combining Flask (homepage) and Django (Gangwar MUD) for Phusion Passenger."""

import glob
import os
import site
import sys
import traceback
from datetime import datetime

# 1. Fix cPanel / LiteSpeed FCGI PYTHONHOME mismatch where PYTHONHOME points to a non-existent python version
if 'PYTHONHOME' in os.environ:
    ph = os.environ['PYTHONHOME']
    if not os.path.exists(ph) or not os.path.exists(os.path.join(ph, 'lib')):
        os.environ.pop('PYTHONHOME', None)
os.environ['PYTHONHOME'] = sys.prefix

# 2. Get absolute path of current directory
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


# 3. Add project paths to sys.path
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
    gangwar_dir = os.path.join(src_dir, 'gangwar')
    if os.path.isdir(gangwar_dir) and gangwar_dir not in sys.path:
        sys.path.insert(0, gangwar_dir)

# 4. Universally discover and add virtual environment & user site-packages to sys.path BEFORE any imports!
possible_site_packages = []

# A. User site-packages (~/.local/lib/python*/site-packages)
if hasattr(site, 'getusersitepackages'):
    user_sp = site.getusersitepackages()
    if isinstance(user_sp, str):
        possible_site_packages.append(user_sp)
    elif isinstance(user_sp, (list, tuple)):
        possible_site_packages.extend(user_sp)

possible_site_packages.extend(glob.glob(os.path.join(HOME, '.local', 'lib', 'python*', 'site-packages')))
possible_site_packages.extend(glob.glob(os.path.join(HOME, '.local', 'lib64', 'python*', 'site-packages')))

# B. Executable prefix site-packages
if sys.executable:
    exec_dir = os.path.dirname(sys.executable)
    venv_prefix = os.path.dirname(exec_dir)
    possible_site_packages.extend(glob.glob(os.path.join(venv_prefix, 'lib', 'python*', 'site-packages')))
    possible_site_packages.extend(glob.glob(os.path.join(venv_prefix, 'lib64', 'python*', 'site-packages')))

# C. cPanel virtualenv paths under ~/virtualenv/
cpanel_virtualenv_root = os.path.join(HOME, 'virtualenv')
if os.path.isdir(cpanel_virtualenv_root):
    possible_site_packages.extend(glob.glob(os.path.join(cpanel_virtualenv_root, '*', '*', 'lib', 'python*', 'site-packages')))
    possible_site_packages.extend(glob.glob(os.path.join(cpanel_virtualenv_root, '*', 'lib', 'python*', 'site-packages')))

# D. Local .venv and venv paths
for venv_base in candidate_dirs:
    possible_site_packages.extend(glob.glob(os.path.join(venv_base, '.venv', 'lib*', 'python*', 'site-packages')))
    possible_site_packages.extend(glob.glob(os.path.join(venv_base, 'venv', 'lib*', 'python*', 'site-packages')))

for site_packages in possible_site_packages:
    if os.path.exists(site_packages) and site_packages not in sys.path:
        sys.path.insert(0, site_packages)

# 5. Prevent infinite self-import recursion caused by cPanel passenger stubs
if getattr(sys, '_passenger_wsgi_loading', False):
    pass
else:
    sys._passenger_wsgi_loading = True


try:
    # Import Flask app
    from app import app as flask_app

    # Import Django app (Gangwar)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gangwar.settings")
    import django
    django.setup()
    from gangwar.wsgi import application as django_app

    # Dispatcher WSGI Middleware
    class DispatcherMiddleware:
        """Routes requests between Flask (homepage) and Django (Gangwar MUD)."""
        def __init__(self, flask_application, django_application):
            self.flask_app = flask_application
            self.django_app = django_application

        def __call__(self, environ, start_response):
            path = environ.get('PATH_INFO', '')
            # Route Gangwar game traffic and API calls to Django
            django_prefixes = (
                '/gangwar', '/admin', '/login', '/register', '/logout',
                '/command', '/poll', '/map', '/player', '/api', '/guide'
            )
            if any(path.startswith(prefix) for prefix in django_prefixes):
                return self.django_app(environ, start_response)
            return self.flask_app(environ, start_response)

    application = DispatcherMiddleware(flask_app, django_app)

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
