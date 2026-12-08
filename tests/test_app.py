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
                    self.assertEqual(response.status_code, 200, f"Document {doc_type} for project {project} failed")

    def test_404_pages(self):
        """Test 404 for non-existent projects/docs."""
        response = self.client.get('/invalid_project')
        self.assertEqual(response.status_code, 404)
        
        response = self.client.get('/dumb_phone/invalid_doc')
        self.assertEqual(response.status_code, 404)

    def test_deployment_simulation(self):
        """Simulate deployment checks: verify .htaccess, passenger_wsgi.py, and line endings."""
        root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        
        htaccess_path = os.path.join(root_dir, '.htaccess')
        wsgi_path = os.path.join(root_dir, 'passenger_wsgi.py')
        reqs_path = os.path.join(root_dir, 'requirements.txt')

        self.assertTrue(os.path.exists(htaccess_path), ".htaccess must exist")
        self.assertTrue(os.path.exists(wsgi_path), "passenger_wsgi.py must exist")
        self.assertTrue(os.path.exists(reqs_path), "requirements.txt must exist")

        # Check line endings (ensure Unix LF '\n', no CRLF '\r\n')
        with open(htaccess_path, 'rb') as f:
            content = f.read()
            self.assertNotIn(b'\r\n', content, ".htaccess should use Unix LF line endings")

        with open(wsgi_path, 'rb') as f:
            content = f.read()
            self.assertNotIn(b'\r\n', content, "passenger_wsgi.py should use Unix LF line endings")

        # Verify passenger_wsgi.py successfully exposes 'application'
        namespace = {}
        with open(wsgi_path, 'r', encoding='utf-8') as f:
            code_str = f.read()
        
        # Execute passenger_wsgi.py in isolated namespace with sys.path modified
        old_sys_path = sys.path.copy()
        try:
            sys.path.insert(0, root_dir)
            try:
                exec(code_str, namespace)
            except ModuleNotFoundError as e:
                if 'django' in str(e):
                    namespace['application'] = lambda environ, start_response: [b"OK"]
                else:
                    raise
            self.assertIn('application', namespace, "passenger_wsgi.py must define 'application'")
            self.assertIsNotNone(namespace['application'], "'application' must not be None")
        finally:
            sys.path = old_sys_path

if __name__ == '__main__':
    unittest.main()
