"""WSGI entry point for Namecheap (Phusion Passenger) hosting deployment."""

import sys
import os
import glob

# Add root, src, and homepage_app directory to Python path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, 'src')
APP_PACKAGE_DIR = os.path.join(ROOT_DIR, 'homepage_app')

for path in [ROOT_DIR, SRC_DIR, APP_PACKAGE_DIR]:
    if path not in sys.path:
        sys.path.insert(0, path)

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

# Try importing application from homepage_app, homepage_app.app, src.app, or app
application = None
import_errors = []

try:
    from homepage_app import app as application
except Exception as e:
    import_errors.append(f"homepage_app: {e}")
    try:
        from homepage_app.app import app as application
    except Exception as e:
        import_errors.append(f"homepage_app.app: {e}")
        try:
            from src.app import app as application
        except Exception as e:
            import_errors.append(f"src.app: {e}")
            try:
                from app import app as application
            except Exception as e:
                import_errors.append(f"app: {e}")

if application is None:
    raise ImportError(f"Could not import Flask application ('application'). Import errors: {import_errors}")
