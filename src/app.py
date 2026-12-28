"""Flask application for Dark Work, LLC homepage."""
# pylint: disable=line-too-long, broad-exception-caught

import argparse
import logging
import os
import sys
from datetime import datetime

from flask import Flask, render_template, abort, send_from_directory, redirect, url_for, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException

from db_logging import configure_logging

# Prevent double-import / circular import when executed directly as `python src/app.py`
if __name__ == '__main__':
    sys.modules['app'] = sys.modules[__name__]

app = Flask(__name__)
app.name = 'app'
app.secret_key = os.environ.get('SECRET_KEY', 'darkwork-dev-secret-key')

# Database (SQLAlchemy) - reuses the existing db.sqlite3 that holds the
# snes_rom, wysiwyg_page, darknesses_*, and app_log tables.
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(
    os.path.dirname(os.path.abspath(__file__)), '..', 'db.sqlite3'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

configure_logging(app, db)
logger = logging.getLogger('homepage_app')

PROJECTS = [
    'battle_chess_mobile',
    'darknesses',
    'darkwork',
    'dreama_vision',
    'dumb_phone',
    'gangwar',
    'nervous',
    'securephone',
    'snesgems',
    'zombie_tim'
]

# Map project slugs to their display names
PROJECT_NAMES = {
    'battle_chess_mobile': 'Battle Chess',
    'darknesses': 'Darknesses BBS',
    'darkwork': 'Darkworks Lab',
    'dreama_vision': 'DreamaVision',
    'dumb_phone': 'Dumb Phone',
    'gangwar': 'Gang War MUD',
    'nervous': 'Nervous?',
    'securephone': 'SecurePhone',
    'snesgems': 'SNES Gems Emulator',
    'zombie_tim': 'Zombie Tim'
}

# Map project slugs to their descriptions
PROJECT_DESCRIPTIONS = {
    'battle_chess_mobile': 'A visceral, cartoon-style chess game built with Flutter and the Flame engine. Featuring chunky pieces with big personalities and high-impact combat animations.',
    'darknesses': 'A professional multi-user, terminal-style cyberpunk RPG (MUD) built with Flask. Explore a procedurally generated grid, engage in tactical combat, and compete with other users in a gritty neon-soaked world.',
    'darkwork': 'Darkworks Lab is a local-first security monitoring application built with Flutter for Android and Linux. It brings Bluetooth and network discovery, hardware telemetry, system monitoring, filesystem integrity scanning, event logging, and SDR status into one responsive interface.',
    'dreama_vision': 'A sleep-aware dream journal built with Flutter and Flame. Fuses watch sleep data with phone screen-time quiet periods to infer sleep cycles and dreaming windows, offering offline dream journaling and symbol-based interpretation.',
    'dumb_phone': 'A comprehensive network security application for Android and iOS that provides real-time protection against threats, monitoring network traffic, and blocking malicious connections through two distinct firewall modes.',
    'gangwar': 'Gang War is a brutal text-based role-playing game set in a dystopian urban wasteland where you build and command a criminal empire through drug trafficking, violent gang warfare, and ruthless street survival.',
    'nervous': 'A state-of-the-art Flutter mobile application developed by Dark Work, LLC that measures real-time nervousness, anxiety, and physiological stress using phone sensors and paired smartwatch biometrics.',
    'securephone': 'SecurePhone is a communications prototype with Tor-backed SMS relay requests and call signaling.',
    'snesgems': 'A Python-Flask web application that runs Super Nintendo (SNES) games directly in your browser with WebAssembly Snes9x, mobile touch controls, browser save states, and a WYSIWYG rich-text page editor.',
    'zombie_tim': 'Zombie Tim is the world\'s first undead AI assistant with a gory, beautiful UI, enhanced intelligence, and word-learning capabilities!'
}

# Map project slugs to their template name prefix
TEMPLATE_PREFIXES = {
    'battle_chess_mobile': 'battle_chess_mobile',
    'darknesses': 'darknesses',
    'darkwork': 'darkwork',
    'dreama_vision': 'dreama_vision',
    'dumb_phone': 'dumb_phone',
    'gangwar': 'gangwar',
    'nervous': 'nervous',
    'securephone': 'securephone',
    'snesgems': 'snesgems',
    'zombie_tim': 'zombie_tim'
}

# Map project slugs to live links
PROJECT_LINKS = {
    'battle_chess_mobile': 'https://play.google.com/store/apps/details?id=com.battlechess.battle_chess_mobile',
    'darknesses': '/darknesses/play',
    'darkwork': 'https://play.google.com/store/apps/details?id=com.darkworks.lab',
    'gangwar': '/gangwar/play',
    'snesgems': 'https://hoobylab.pythonanywhere.com'
}

# Map project slugs to web application endpoints
WEB_APP_LINKS = {
    'battle_chess_mobile': '/battle-chess/',
    'darknesses': '/darknesses/play',
    'gangwar': '/gangwar/play'
}

DOC_TYPES = {
    'readme': 'README',
    'user_guide': 'User Guide',
    'license': 'License',
    'privacy': 'Privacy Policy',
    'terms': 'Terms of Service',
    'changelog': 'Changelog',
    'security': 'Security',
    'release_summary': 'Release Summary',
    'release_notes': 'Release Notes'
}

DOC_TYPE_NAMES = {
    'readme': 'README',
    'user_guide': 'User Guide',
    'license': 'License',
    'privacy': 'Privacy Policy',
    'terms': 'Terms of Service',
    'changelog': 'Changelog',
    'security': 'Security',
    'release_summary': 'Release Summary',
    'release_notes': 'Release Notes'
}

# Map doc_type to template suffix
DOC_TYPE_SUFFIXES = {
    'readme': 'readme',
    'user_guide': 'userguide',
    'license': 'license',
    'privacy': 'privacy',
    'terms': 'terms',
    'changelog': 'changelog',
    'security': 'security',
    'release_summary': 'release_summary',
    'release_notes': 'release_notes'
}


@app.route('/')
def home():
    """Render the homepage."""
    return render_template('home.html')


@app.route('/battle-chess/')
@app.route('/battle-chess/<path:filename>')
def battle_chess_web(filename='index.html'):
    """Serve the Battle Chess web application."""
    battle_chess_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'battle-chess')
    )
    return send_from_directory(battle_chess_dir, filename)


@app.route('/battle-chess')
def battle_chess_redirect():
    """Redirect /battle-chess to /battle-chess/."""
    return redirect('/battle-chess/', code=302)


@app.route('/gangwar/play')
@app.route('/gangwar/play/')
def gangwar_play():
    """Serve the Gang War MUD web application interface."""
    game_html_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'src', 'gangwar', 'templates', 'game', 'game.html')
    )
    if os.path.exists(game_html_path):
        with open(game_html_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = content.replace('{% load static %}', '')
        content = content.replace("{% static 'game/css/style.css' %}", url_for('gangwar_static', filename='game/css/style.css'))
        content = content.replace('/static/game/images/dark_work_logo.svg', url_for('static', filename='images/dark_work_logo.svg'))
        return content
    return "Gang War MUD game interface not found.", 404


@app.route('/gangwar/static/<path:filename>')
def gangwar_static(filename):
    """Serve Gang War static assets."""
    gangwar_static_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'src', 'gangwar', 'static')
    )
    return send_from_directory(gangwar_static_dir, filename)


@app.route('/darknesses/static/<path:filename>')
def darknesses_static(filename):
    """Serve Darknesses static assets."""
    darknesses_static_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'src', 'darknesses', 'static')
    )
    return send_from_directory(darknesses_static_dir, filename)


# Register Flask blueprints and initialize shared SQLite tables
from darknesses.routes import darknesses_bp  # noqa: E402
from snes.routes import snes_bp  # noqa: E402

app.register_blueprint(darknesses_bp, url_prefix='/darknesses/play')
app.register_blueprint(snes_bp, url_prefix='/snes')

with app.app_context():
    db.create_all()
logger.info('Initialized Flask app with Darknesses and SNES blueprints.')


@app.after_request
def log_request(response):
    """Log HTTP requests (and elevate 4xx/5xx to WARNING/ERROR) to SQLite app_log."""
    if not request.path.startswith('/static/'):
        if response.status_code >= 500:
            logger.error('%s %s -> %s', request.method, request.path, response.status_code)
        elif response.status_code >= 400:
            logger.warning('%s %s -> %s', request.method, request.path, response.status_code)
        else:
            logger.info('%s %s -> %s', request.method, request.path, response.status_code)
    return response


@app.errorhandler(Exception)
def handle_exception(exc):
    """Log all unhandled exceptions (and HTTP errors) across the entire app to SQLite."""
    if isinstance(exc, HTTPException):
        level = logging.ERROR if exc.code and exc.code >= 500 else logging.WARNING
        logger.log(level, 'HTTP %s on %s %s: %s', exc.code, request.method, request.path, exc.description)
        return exc

    logger.exception('Unhandled exception on %s %s', request.method, request.path)
    if request.path.startswith('/darknesses/play/') or request.path.startswith('/snes/api/'):
        return jsonify({'message': 'Internal server error.'}), 500
    return 'Internal Server Error', 500


@app.route('/<project>')
def product(project):
    """Render a project product page with full README."""
    if project not in PROJECTS:
        abort(404)

    prefix = TEMPLATE_PREFIXES.get(project)
    readme_template = f'{prefix}/readme_content.html'

    return render_template('product.html',
                           project=project,
                           project_name=PROJECT_NAMES.get(project, project),
                           project_description=PROJECT_DESCRIPTIONS.get(project, ''),
                           project_link=PROJECT_LINKS.get(project),
                           web_app_link=WEB_APP_LINKS.get(project),
                           readme_template=readme_template,
                           doc_types=DOC_TYPES.keys(),
                           doc_type_names=DOC_TYPE_NAMES)


@app.context_processor
def inject_globals():
    """Inject global variables into templates."""
    return {
        "projects": PROJECTS,
        "project_names": PROJECT_NAMES,
        "project_descriptions": PROJECT_DESCRIPTIONS,
        "current_year": datetime.now().year
    }


@app.route('/<project>/<doc_type>')
def document(project, doc_type):
    """Render a document page for a specific project and document type."""
    if project not in PROJECTS or doc_type not in DOC_TYPES:
        abort(404)

    prefix = TEMPLATE_PREFIXES.get(project)
    suffix = DOC_TYPE_SUFFIXES.get(doc_type)
    template_name = f'{prefix}/{suffix}.html'

    try:
        return render_template(template_name,
                               project=project,
                               project_name=PROJECT_NAMES.get(project, project),
                               doc_type=doc_type,
                               doc_type_name=DOC_TYPE_NAMES.get(doc_type, doc_type))
    except Exception:
        abort(404)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Dark Work, LLC Homepage Flask Application'
    )
    parser.add_argument(
        '--port', type=int, default=5000,
        help='Port to run the application on (default: 5000)'
    )
    parser.add_argument(
        '--host', type=str, default='127.0.0.1',
        help='Host to run the application on (default: 127.0.0.1)'
    )
    parser.add_argument(
        '--debug', action='store_true', default=True,
        help='Run in debug mode (default: True)'
    )
    args = parser.parse_args()

    app.run(host=args.host, port=args.port, debug=args.debug)
