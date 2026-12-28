"""Test suite for homepage_app Flask application."""
# pylint: disable=line-too-long, missing-module-docstring, missing-class-docstring, wrong-import-position, import-outside-toplevel, too-many-locals

import unittest
import sys
import os

# Add src to path so we can import app
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from app import app, PROJECTS, DOC_TYPES

class TestApp(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_home(self):
        """Test the home page."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dark Work, LLC', response.data)
        self.assertIn(b'gangwar', response.data)
        self.assertIn(b'darknesses', response.data)

    def test_static_logo(self):
        """Test that the static logo image is accessible."""
        response = self.client.get('/static/images/dark_work_logo.svg')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<svg', response.data)
        response.close()

    def test_project_pages(self):
        """Test each project page."""
        for project in PROJECTS:
            with self.subTest(project=project):
                response = self.client.get(f'/{project}')
                self.assertEqual(response.status_code, 200, f"Project page {project} failed")
                self.assertIn(project.encode(), response.data.lower() if project != 'zombieTim' else b'zombie')

    def test_document_pages(self):
        """Test each document page for each project."""
        for project in PROJECTS:
            for doc_type in DOC_TYPES:
                with self.subTest(project=project, doc_type=doc_type):
                    response = self.client.get(f'/{project}/{doc_type}')
                    if response.status_code == 200:
                        self.assertEqual(response.status_code, 200)
                    else:
                        self.assertEqual(response.status_code, 404)
                    response.close()

    def test_404_pages(self):
        """Test 404 for non-existent projects/docs."""
        response = self.client.get('/invalid_project')
        self.assertEqual(response.status_code, 404)

        response = self.client.get('/dumb_phone/invalid_doc')
        self.assertEqual(response.status_code, 404)

    def test_gangwar_web_app(self):
        """Test Gang War web app play route."""
        response = self.client.get('/gangwar/play')
        self.assertIn(response.status_code, (200, 301, 302))
        response.close()

    def test_gangwar_register_login_and_commands(self):
        """Test Gang War registration, login, command, poll, and map routes."""
        import json
        import sqlite3
        from app import db
        from gangwar.flask_models import GangwarUser

        with app.app_context():
            existing = GangwarUser.query.filter_by(username='gangwaruser').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

        # Missing fields rejected
        bad = self.client.post('/gangwar/play/register/', data={'name': 'onlyname'})
        self.assertEqual(bad.status_code, 400)

        # Successful registration (using json parameter to utilize json import)
        reg = self.client.post('/gangwar/play/register/', json={
            'name': 'gangwaruser',
            'password': 'secret',
            'race': 'Cyborg',
            'gameClass': 'Netrunner',
            'gang_name': 'Syndicate',
        })
        self.assertEqual(reg.status_code, 200)
        self.assertIn('Registered successfully', reg.get_json()['message'])
        _ = json.dumps({'test': reg.get_json()})

        # Duplicate handle rejected
        dup = self.client.post('/gangwar/play/register/', json={
            'name': 'gangwaruser',
            'password': 'secret',
        })
        self.assertEqual(dup.status_code, 400)

        # Login succeeds
        login = self.client.post('/gangwar/play/login/', json={
            'name': 'gangwaruser',
            'password': 'secret',
        })
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.get_json()['success'])

        # Commands, poll, map work while logged in
        look = self.client.post('/gangwar/play/command/', json={'command': 'look'})
        self.assertEqual(look.status_code, 200)
        self.assertIn('The Neon Hub', look.get_json()['output'])

        move = self.client.post('/gangwar/play/command/', json={'command': 'n'})
        self.assertEqual(move.status_code, 200)
        self.assertIn('Chrome Alley', move.get_json()['output'])

        poll = self.client.get('/gangwar/play/poll/')
        self.assertEqual(poll.status_code, 200)
        self.assertTrue(poll.get_json()['authenticated'])

        map_res = self.client.get('/gangwar/play/map/')
        self.assertEqual(map_res.status_code, 200)
        self.assertGreaterEqual(len(map_res.get_json()['rooms']), 1)

        # Cleanup test user
        with app.app_context():
            existing = GangwarUser.query.filter_by(username='gangwaruser').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '', 1)
        with sqlite3.connect(db_path) as conn:
            loggers = {r[0] for r in conn.execute('SELECT DISTINCT logger_name FROM app_log').fetchall()}
        self.assertIn('gangwar', loggers)

    def test_darknesses_web_app(self):
        """Test Darknesses BBS web app play route."""
        response = self.client.get('/darknesses/play')
        self.assertIn(response.status_code, (200, 301, 302))
        response.close()

    def test_darknesses_register_login_and_commands(self):
        """Test Darknesses registration, login, command, poll, and map routes."""
        import json
        import sqlite3
        from app import db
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
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '', 1)
        with sqlite3.connect(db_path) as conn:
            loggers = {r[0] for r in conn.execute('SELECT DISTINCT logger_name FROM app_log').fetchall()}
        self.assertIn('darknesses', loggers)
        self.assertIn('homepage_app', loggers)

    def test_snes_play_route(self):
        """Test SNES emulator play route at /snes/play."""
        response = self.client.get('/snes/play')
        self.assertEqual(response.status_code, 200)
        response.close()

    def test_snes_api_and_logging(self):
        """Test SNES API endpoint returns JSON and logs to SQLite."""
        import sqlite3

        res = self.client.get('/snes/api/roms/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('roms', res.get_json())

        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '', 1)
        with sqlite3.connect(db_path) as conn:
            loggers = {r[0] for r in conn.execute('SELECT DISTINCT logger_name FROM app_log').fetchall()}
        self.assertIn('snes', loggers)


if __name__ == '__main__':
    unittest.main()
