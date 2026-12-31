#!/usr/bin/env python3
"""WSGI entry point for the Flask (homepage + all games) application under Phusion Passenger."""
# pylint: disable=line-too-long, broad-exception-caught, import-outside-toplevel
# pylint: disable=too-many-locals, too-many-branches, protected-access

import glob
import os
import site
import sys
import subprocess
import traceback
from datetime import datetime

HOME = os.path.expanduser('~')
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__)) if '__file__' in locals() else os.getcwd()

# Dynamically discover and force Passenger to use the correct cPanel / local virtualenv interpreter
INTERP = None
for py_candidate in [
    os.path.join(HOME, 'virtualenv', 'homepage_app', '3.14', 'bin', 'python'),
    os.path.join(HOME, 'virtualenv', 'homepage_app', '3.13', 'bin', 'python'),
] + glob.glob(os.path.join(HOME, 'virtualenv', 'homepage_app', '*', 'bin', 'python')) + [
    os.path.join(CURRENT_DIR, '.venv', 'bin', 'python'),
    os.path.join(CURRENT_DIR, 'venv', 'bin', 'python')
]:
    if os.path.exists(py_candidate):
        INTERP = py_candidate
        break

if INTERP and sys.executable != INTERP:
    os.execl(INTERP, INTERP, *sys.argv)

# 1. Fix cPanel / LiteSpeed FCGI PYTHONHOME mismatch
if 'PYTHONHOME' in os.environ:
    ph = os.environ['PYTHONHOME']
    if not os.path.exists(ph) or not os.path.exists(os.path.join(ph, 'lib')):
        os.environ.pop('PYTHONHOME', None)
os.environ['PYTHONHOME'] = sys.prefix


def log_error(err_str):
    """Write startup errors to SQLite app_log and passenger_error.log for server debugging."""
    try:
        from db_logging import write_log_entry as _write_log_entry
        _write_log_entry('passenger_wsgi', 'ERROR', err_str, module='passenger_wsgi')
    except Exception:
        pass

    for log_dir in [CURRENT_DIR, os.path.join(HOME, 'homepage_app'), os.path.join(HOME, 'public_html')]:
        if os.path.isdir(log_dir):
            try:
                log_file = os.path.join(log_dir, 'passenger_error.log')
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{datetime.now().isoformat()}] WSGI ERROR:\n{err_str}\n\n")
            except Exception:
                pass


def discover_and_add_site_packages():
    """Discover and add site-packages directories to sys.path, prioritizing matching-version virtualenvs."""
    py_ver = f'python{sys.version_info.major}.{sys.version_info.minor}'

    candidate_dirs = [
        CURRENT_DIR,
        os.path.join(HOME, 'homepage_app'),
        os.path.join(HOME, 'public_html')
    ]

    # Drop any mismatched Python-version user site-packages inherited from the environment
    local_lib_prefix = os.path.join(HOME, '.local', 'lib')
    sys.path[:] = [
        p for p in sys.path
        if not (p.startswith(local_lib_prefix) and py_ver not in p)
    ]

    venv_site_packages = []

    # 1. cPanel virtualenv paths under ~/virtualenv/ (matching current Python version)
    cpanel_virtualenv_root = os.path.join(HOME, 'virtualenv')
    if os.path.isdir(cpanel_virtualenv_root):
        venv_site_packages.extend(glob.glob(os.path.join(cpanel_virtualenv_root, '*', '*', 'lib*', py_ver, 'site-packages')))
        venv_site_packages.extend(glob.glob(os.path.join(cpanel_virtualenv_root, '*', 'lib*', py_ver, 'site-packages')))

    # 2. Executable prefix site-packages (Current virtualenv interpreter)
    if sys.executable:
        exec_dir = os.path.dirname(sys.executable)
        venv_prefix = os.path.dirname(exec_dir)
        venv_site_packages.extend(glob.glob(os.path.join(venv_prefix, 'lib*', py_ver, 'site-packages')))

    # 3. Local .venv and venv paths (matching current Python version)
    for venv_base in candidate_dirs:
        venv_site_packages.extend(glob.glob(os.path.join(venv_base, '.venv', 'lib*', py_ver, 'site-packages')))
        venv_site_packages.extend(glob.glob(os.path.join(venv_base, 'venv', 'lib*', py_ver, 'site-packages')))

    # Deduplicate while preserving priority order, then prepend in reverse so priority #1 is first
    seen = set()
    ordered_venv_sp = []
    for sp in venv_site_packages:
        if os.path.exists(sp) and sp not in seen:
            seen.add(sp)
            ordered_venv_sp.append(sp)

    for sp in reversed(ordered_venv_sp):
        while sp in sys.path:
            sys.path.remove(sp)
        sys.path.insert(0, sp)

    # 4. Project and src directories ahead of site-packages so local modules resolve cleanly
    project_paths = []
    for pdir in candidate_dirs:
        src_dir = os.path.join(pdir, 'src')
        if os.path.isdir(src_dir) and src_dir not in project_paths:
            project_paths.append(src_dir)
        if os.path.isdir(pdir) and pdir not in project_paths:
            project_paths.append(pdir)

    for p in reversed(project_paths):
        while p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)

    # 5. User site-packages (~/.local/lib/pythonX.Y/site-packages) only as lowest-priority fallback
    user_site_packages = []
    if hasattr(site, 'getusersitepackages'):
        user_sp = site.getusersitepackages()
        if isinstance(user_sp, str):
            user_site_packages.append(user_sp)
        elif isinstance(user_sp, (list, tuple)):
            user_site_packages.extend(user_sp)

    user_site_packages.extend(glob.glob(os.path.join(HOME, '.local', 'lib*', py_ver, 'site-packages')))

    for sp in user_site_packages:
        if os.path.exists(sp) and sp not in sys.path and py_ver in sp:
            sys.path.append(sp)


discover_and_add_site_packages()

# Self-healing check: verify flask and flask_sqlalchemy are importable
try:
    import flask  # noqa: F401  # pylint: disable=unused-import
    import flask_sqlalchemy  # noqa: F401  # pylint: disable=unused-import
except ImportError:
    target_python = sys.executable
    for py_candidate in [
        os.path.join(HOME, 'virtualenv', 'homepage_app', '3.14', 'bin', 'python'),
        os.path.join(HOME, 'virtualenv', 'homepage_app', '3.13', 'bin', 'python'),
    ] + glob.glob(os.path.join(HOME, 'virtualenv', 'homepage_app', '*', 'bin', 'python')):
        if os.path.exists(py_candidate):
            target_python = py_candidate
            break

    for req_dir in [CURRENT_DIR, os.path.join(HOME, 'homepage_app')]:
        req_file = os.path.join(req_dir, 'requirements.txt')
        if os.path.exists(req_file):
            try:
                subprocess.run(
                    [target_python, '-m', 'pip', 'install', '--prefer-binary', '-r', req_file],
                    check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE
                )
            except Exception:
                pass
    discover_and_add_site_packages()

# Prevent infinite self-import recursion caused by cPanel passenger stubs
if getattr(sys, '_passenger_wsgi_loading', False):
    pass
else:
    sys._passenger_wsgi_loading = True


try:
    from app import app as application  # pylint: disable=unused-import
    from db_logging import write_log_entry
    write_log_entry('passenger_wsgi', 'INFO', 'Loaded Flask WSGI application successfully.', module='passenger_wsgi')

except Exception:
    ERR_TB = traceback.format_exc()
    log_error(ERR_TB)
    sys.stderr.write(ERR_TB)

    def application(_environ, start_response):
        """Fallback WSGI application to render error trace on 500 status."""
        status = '500 Internal Server Error'
        headers = [('Content-Type', 'text/plain; charset=utf-8')]
        start_response(status, headers)
        return [f"Phusion Passenger WSGI Application Load Error:\n\n{ERR_TB}".encode('utf-8')]
