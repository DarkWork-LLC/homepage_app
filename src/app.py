"""Flask application for Dark Work, LLC homepage."""
# pylint: disable=line-too-long, broad-exception-caught

import argparse
import os
from datetime import datetime

from flask import Flask, render_template, abort, send_from_directory, redirect

app = Flask(__name__)
app.name = 'app'

PROJECTS = [
    'dumb_phone',
    'darknesses',
    'darkwork',
    'zombie_tim',
    'battle_chess_mobile',
    'nervous',
    'securephone',
    'snesgems'
]

# Map project slugs to their display names
PROJECT_NAMES = {
    'dumb_phone': 'Dumb Phone',
    'darknesses': 'Darknesses BBS',
    'darkwork': 'Darkworks Lab',
    'zombie_tim': 'Zombie Tim',
    'battle_chess_mobile': 'Battle Chess',
    'nervous': 'Nervous?',
    'securephone': 'SecurePhone',
    'snesgems': 'SNES Gems Emulator'
}

# Map project slugs to their descriptions
PROJECT_DESCRIPTIONS = {
    'dumb_phone': 'A comprehensive network security application for Android and iOS that provides real-time protection against threats, monitoring network traffic, and blocking malicious connections through two distinct firewall modes.',
    'darknesses': 'A professional multi-user, terminal-style cyberpunk RPG (MUD) built with Django. Explore a procedurally generated grid, engage in tactical combat, and compete with other users in a gritty neon-soaked world.',
    'darkwork': 'Darkworks Lab is a local-first security monitoring application built with Flutter for Android and Linux. It brings Bluetooth and network discovery, hardware telemetry, system monitoring, filesystem integrity scanning, event logging, and SDR status into one responsive interface.',
    'zombie_tim': 'Zombie Tim is the world\'s first undead AI assistant with a gory, beautiful UI, enhanced intelligence, and word-learning capabilities!',
    'battle_chess_mobile': 'A visceral, cartoon-style chess game built with Flutter and the Flame engine. Featuring chunky pieces with big personalities and high-impact combat animations.',
    'nervous': 'A state-of-the-art Flutter mobile application developed by Dark Work, LLC that measures real-time nervousness, anxiety, and physiological stress using phone sensors and paired smartwatch biometrics.',
    'securephone': 'SecurePhone is a communications prototype with Tor-backed SMS relay requests and call signaling.',
    'snesgems': 'A Python-Django web application that runs Super Nintendo (SNES) games directly in your browser with WebAssembly Snes9x, mobile touch controls, browser save states, and a WYSIWYG rich-text page editor.'
}

# Map project slugs to their template name prefix
TEMPLATE_PREFIXES = {
    'dumb_phone': 'dumb_phone',
    'darknesses': 'darknesses',
    'darkwork': 'darkwork',
    'zombie_tim': 'zombie_tim',
    'battle_chess_mobile': 'battle_chess_mobile',
    'nervous': 'nervous',
    'securephone': 'securephone',
    'snesgems': 'snesgems'
}

# Map project slugs to live links
PROJECT_LINKS = {
    'darknesses': 'https://darknesses.pythonanywhere.com',
    'snesgems': 'https://hoobylab.pythonanywhere.com',
    'darkwork': 'https://play.google.com/store/apps/details?id=com.darkworks.lab',
    'battle_chess_mobile': 'https://play.google.com/store/apps/details?id=com.battlechess.battle_chess_mobile'
}

# Map project slugs to web application endpoints
WEB_APP_LINKS = {
    'battle_chess_mobile': '/battle-chess/'
}

DOC_TYPES = {
    'readme': 'README',
    'user_guide': 'User Guide',
    'license': 'License',
    'privacy': 'Privacy Policy',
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
