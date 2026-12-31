"""Test suite for homepage_app Flask application."""
# pylint: disable=line-too-long, missing-module-docstring, missing-class-docstring, wrong-import-position, import-outside-toplevel, too-many-locals

import ast
import contextlib
import glob
import json
import os
import sqlite3
import sys
import tempfile
import unittest

# Add src to path so we can import app
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC_DIR = os.path.join(REPO_ROOT, 'src')
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from app import app, db, PROJECTS, DOC_TYPES, TEMPLATE_PREFIXES, DOC_TYPE_SUFFIXES


def _sqlite_loggers():
    """Return distinct logger names recorded in SQLite app_log."""
    db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '', 1)
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        return {r[0] for r in conn.execute('SELECT DISTINCT logger_name FROM app_log').fetchall()}


class TestApp(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_home(self):
        """Test the home page."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dark Work, LLC', response.data)
        self.assertIn(b'darknesses', response.data)

    def test_static_logo(self):
        """Test that the static logo image is accessible."""
        response = self.client.get('/static/images/dark_work_logo.svg')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<svg', response.data)
        response.close()

    def test_battle_chess_redirect(self):
        """Test that /battle-chess redirects to /battle-chess/."""
        response = self.client.get('/battle-chess')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers['Location'].endswith('/battle-chess/'))
        response.close()

    def test_project_pages(self):
        """Test each project page."""
        for project in PROJECTS:
            with self.subTest(project=project):
                response = self.client.get(f'/{project}')
                self.assertEqual(response.status_code, 200, f"Project page {project} failed")
                self.assertIn(project.encode(), response.data.lower() if project != 'zombieTim' else b'zombie')

    def test_document_pages(self):
        """Test each document page returns 200 if its template exists, else 404."""
        templates_dir = os.path.join(SRC_DIR, 'templates')
        for project in PROJECTS:
            for doc_type in DOC_TYPES:
                with self.subTest(project=project, doc_type=doc_type):
                    prefix = TEMPLATE_PREFIXES[project]
                    suffix = DOC_TYPE_SUFFIXES[doc_type]
                    template_path = os.path.join(templates_dir, prefix, f'{suffix}.html')
                    response = self.client.get(f'/{project}/{doc_type}')
                    if os.path.isfile(template_path):
                        self.assertEqual(
                            response.status_code, 200,
                            f"Expected 200 for {project}/{doc_type} (template exists at {template_path})"
                        )
                    else:
                        self.assertEqual(response.status_code, 404)
                    response.close()

    def test_404_pages(self):
        """Test 404 for non-existent projects/docs."""
        response = self.client.get('/invalid_project')
        self.assertEqual(response.status_code, 404)

        response = self.client.get('/dumb_phone/invalid_doc')
        self.assertEqual(response.status_code, 404)

    def test_darknesses_static_assets(self):
        """Test Darknesses CSS and JS static assets are served."""
        for asset in ('css/style.css', 'js/chat.js'):
            with self.subTest(asset=asset):
                response = self.client.get(f'/darknesses/static/{asset}')
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_darknesses_web_app(self):
        """Test Darknesses BBS web app play route."""
        response = self.client.get('/darknesses/play')
        self.assertIn(response.status_code, (200, 301, 302))
        response.close()

    def test_darknesses_guide_redirect(self):
        """Test Darknesses user guide redirects to the document page."""
        response = self.client.get('/darknesses/play/guide/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers['Location'].endswith('/darknesses/user_guide'))
        response.close()

    def test_darknesses_unauthenticated_endpoints(self):
        """Test Darknesses endpoints enforce authentication properly."""
        cmd = self.client.post('/darknesses/play/command/', json={'command': 'look'})
        self.assertEqual(cmd.status_code, 401)

        poll = self.client.get('/darknesses/play/poll/')
        self.assertEqual(poll.status_code, 200)
        self.assertFalse(poll.get_json()['authenticated'])

        map_res = self.client.get('/darknesses/play/map/')
        self.assertEqual(map_res.status_code, 200)
        self.assertFalse(map_res.get_json()['authenticated'])

    def test_darknesses_register_login_and_commands(self):
        """Test Darknesses registration, login, command, poll, and map routes."""
        from darknesses.flask_models import DarknessUser

        with app.app_context():
            existing = DarknessUser.query.filter_by(username='testrunner').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

        # Missing fields rejected
        bad = self.client.post('/darknesses/play/register/', data={'name': 'onlyname'})
        self.assertEqual(bad.status_code, 400)

        # Successful registration
        reg = self.client.post('/darknesses/play/register/', data={
            'name': 'testrunner',
            'password': 'secret',
            'race': 'Human',
            'gameClass': 'Netrunner',
            'stats': json.dumps({'str': 10, 'int': 10, 'wil': 10, 'agi': 10, 'hea': 10, 'cha': 10}),
        })
        self.assertEqual(reg.status_code, 200)
        self.assertIn('Welcome to the grid', reg.get_json()['message'])

        # Duplicate handle rejected
        dup = self.client.post('/darknesses/play/register/', data={
            'name': 'testrunner',
            'password': 'secret',
        })
        self.assertEqual(dup.status_code, 400)

        # Bad password fails login
        bad_login = self.client.post('/darknesses/play/login/', data={
            'name': 'testrunner',
            'password': 'wrongpassword',
        })
        self.assertEqual(bad_login.status_code, 200)
        self.assertFalse(bad_login.get_json()['success'])

        # Login succeeds
        login = self.client.post('/darknesses/play/login/', data={
            'name': 'testrunner',
            'password': 'secret',
        })
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.get_json()['success'])

        # Commands, poll, map work while logged in
        look = self.client.post('/darknesses/play/command/', json={'command': 'look'})
        self.assertEqual(look.status_code, 200)
        self.assertIn('The Neon Hub', look.get_json()['output'])

        move = self.client.post('/darknesses/play/command/', json={'command': 'n'})
        self.assertEqual(move.status_code, 200)
        self.assertIn('Chrome Alley', move.get_json()['output'])

        poll = self.client.get('/darknesses/play/poll/')
        self.assertEqual(poll.status_code, 200)
        self.assertTrue(poll.get_json()['authenticated'])

        map_res = self.client.get('/darknesses/play/map/')
        self.assertEqual(map_res.status_code, 200)
        self.assertGreaterEqual(len(map_res.get_json()['rooms']), 1)

        logout = self.client.post('/darknesses/play/command/', json={'command': 'exit'})
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(logout.get_json()['action'], 'exit')

        # Cleanup test user
        with app.app_context():
            existing = DarknessUser.query.filter_by(username='testrunner').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

        # Verify SQLite app_log recorded darknesses and homepage_app events
        loggers = _sqlite_loggers()
        self.assertIn('darknesses', loggers)
        self.assertIn('homepage_app', loggers)

    def test_snes_play_route(self):
        """Test SNES emulator play routes."""
        for route in ('/snes/', '/snes/play'):
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_snes_api_and_logging(self):
        """Test SNES API endpoint returns structured JSON and logs to SQLite."""
        res = self.client.get('/snes/api/roms/')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn('roms', data)
        self.assertIsInstance(data['roms'], list)
        if data['roms']:
            sample = data['roms'][0]
            for key in ('id', 'name', 'filename', 'size', 'file_size'):
                self.assertIn(key, sample)

        loggers = _sqlite_loggers()
        self.assertIn('snes', loggers)

    def test_snes_rom_stream_missing(self):
        """Test streaming a non-existent ROM returns 404."""
        res = self.client.get('/snes/api/roms/999999/stream/')
        self.assertEqual(res.status_code, 404)
        res.close()


class TestPassengerWsgi(unittest.TestCase):
    """Regression tests for passenger_wsgi.py deployment safety."""

    @property
    def wsgi_path(self):
        """Return the absolute path to passenger_wsgi.py."""
        return os.path.join(REPO_ROOT, 'passenger_wsgi.py')

    def test_syntax_and_no_cpanel_stub_recursion(self):
        """Ensure passenger_wsgi.py parses cleanly and is not a recursive cPanel stub."""
        with open(self.wsgi_path, 'r', encoding='utf-8') as f:
            source = f.read()

        ast.parse(source, filename=self.wsgi_path)
        self.assertNotIn("load_source('wsgi', 'passenger_wsgi.py')", source)
        self.assertIn('def discover_and_add_site_packages():', source)
        self.assertIn('from app import app as application', source)

    def test_discover_site_packages_filters_version_and_preserves_priority(self):
        """Ensure discover_and_add_site_packages drops wrong-version ~/.local and keeps venv ahead of user site-packages."""
        py_ver = f'python{sys.version_info.major}.{sys.version_info.minor}'
        wrong_ver = 'python3.6' if py_ver != 'python3.6' else 'python3.5'

        with open(self.wsgi_path, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read(), filename=self.wsgi_path)

        func_node = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == 'discover_and_add_site_packages'
        )
        func_module = ast.Module(body=[func_node], type_ignores=[])

        with tempfile.TemporaryDirectory() as tmpdir:
            app_dir = os.path.join(tmpdir, 'homepage_app')
            src_dir = os.path.join(app_dir, 'src')
            venv_sp = os.path.join(app_dir, 'venv', 'lib64', py_ver, 'site-packages')
            wrong_local_sp = os.path.join(tmpdir, '.local', 'lib', wrong_ver, 'site-packages')
            right_local_sp = os.path.join(tmpdir, '.local', 'lib', py_ver, 'site-packages')

            for path in (src_dir, venv_sp, wrong_local_sp, right_local_sp):
                os.makedirs(path, exist_ok=True)

            fake_sys = type('FakeSys', (), {
                'version_info': sys.version_info,
                'executable': os.path.join(app_dir, 'venv', 'bin', 'python'),
                'path': [wrong_local_sp],  # Simulate polluted PYTHONPATH from server
            })
            fake_site = type('FakeSite', (), {
                'getusersitepackages': staticmethod(lambda: right_local_sp),
            })

            ns = {
                'HOME': tmpdir,
                'CURRENT_DIR': app_dir,
                'glob': glob,
                'os': os,
                'site': fake_site,
                'sys': fake_sys,
            }
            exec(compile(func_module, self.wsgi_path, 'exec'), ns)  # pylint: disable=exec-used
            ns['discover_and_add_site_packages']()

            resulting_path = fake_sys.path
            self.assertNotIn(wrong_local_sp, resulting_path)
            self.assertIn(src_dir, resulting_path)
            self.assertIn(venv_sp, resulting_path)
            self.assertIn(right_local_sp, resulting_path)
            self.assertLess(resulting_path.index(src_dir), resulting_path.index(venv_sp))
            self.assertLess(resulting_path.index(venv_sp), resulting_path.index(right_local_sp))


if __name__ == '__main__':
    unittest.main()
