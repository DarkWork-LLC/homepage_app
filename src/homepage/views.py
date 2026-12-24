"""Django views for Dark Work, LLC homepage."""

from datetime import datetime

from django.shortcuts import render, get_object_or_404
from django.http import Http404
from django.template.loader import get_template
from django.template import TemplateDoesNotExist

from .models import Project

PROJECTS = [
    'dumb_phone',
    'darknesses',
    'darkwork',
    'zombie_tim',
    'battle_chess_mobile',
    'nervous',
    'securephone',
    'snesgems',
    'dreama_vision',
    'gangwar',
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
    'snesgems': 'SNES Gems Emulator',
    'dreama_vision': 'DreamaVision',
    'gangwar': 'Gangwar MUD',
}

# Map project slugs to their descriptions
PROJECT_DESCRIPTIONS = {
    'dumb_phone': 'A comprehensive network security application for Android and iOS that provides real-time protection against threats, monitoring network traffic, and blocking malicious connections through two distinct firewall modes.',
    'darknesses': 'A professional multi-user, terminal-style cyberpunk RPG (MUD) built with Django. Explore a procedurally generated grid, engage in tactical combat, and compete with other users in a gritty neon-soaked world.',
    'darkwork': 'Darkworks Lab is a local-first security monitoring application built with Flutter for Android and Linux. It brings Bluetooth and network discovery, hardware telemetry, system monitoring, filesystem integrity scanning, event logging, and SDR status into one responsive interface.',
    'zombie_tim': "Zombie Tim is the world's first undead AI assistant with a gory, beautiful UI, enhanced intelligence, and word-learning capabilities!",
    'battle_chess_mobile': 'A visceral, cartoon-style chess game built with Flutter and the Flame engine. Featuring chunky pieces with big personalities and high-impact combat animations.',
    'nervous': 'A state-of-the-art Flutter mobile application developed by Dark Work, LLC that measures real-time nervousness, anxiety, and physiological stress using phone sensors and paired smartwatch biometrics.',
    'securephone': 'SecurePhone is a communications prototype with Tor-backed SMS relay requests and call signaling.',
    'snesgems': 'A Python-Django web application that runs Super Nintendo (SNES) games directly in your browser with WebAssembly Snes9x, mobile touch controls, browser save states, and a WYSIWYG rich-text page editor.',
    'dreama_vision': 'A sleep-aware dream journal that fuses watch sleep data and phone screen-time quiet periods to infer when you dreamed, then lets you journal and interpret dreams offline with a rule-based ~90-symbol lexicon and a living Flame night sky.',
    'gangwar': 'A Django-powered MUD / terminal RPG: build a criminal empire, trade drugs, acquire weapons, recruit gang members, and wage war in a procedurally generated neon city with bot AI and real-time chat.',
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
    'snesgems': 'snesgems',
    'dreama_vision': 'dreama_vision',
    'gangwar': 'gangwar',
}

# Map project slugs to live links
PROJECT_LINKS = {
    'darknesses': '/darknesses/play/',
    'snesgems': '/snesgems/play/',
    'darkwork': 'https://play.google.com/store/apps/details?id=com.darkworks.lab',
    'battle_chess_mobile': 'https://play.google.com/store/apps/details?id=com.battlechess.battle_chess_mobile',
    'dreama_vision': None,
    'gangwar': '/gangwar/play/',
}

DOC_TYPES = {
    'readme': 'README',
    'user_guide': 'User Guide',
    'license': 'License',
    'privacy': 'Privacy Policy',
    'architecture': 'Architecture',
    'changelog': 'Changelog',
    'security': 'Security',
    'release_summary': 'Release Summary',
    'release_notes': 'Release Notes',
    'terms': 'Terms of Service',
}

DOC_TYPE_NAMES = {
    'readme': 'README',
    'user_guide': 'User Guide',
    'license': 'License',
    'privacy': 'Privacy Policy',
    'architecture': 'Architecture',
    'changelog': 'Changelog',
    'security': 'Security',
    'release_summary': 'Release Summary',
    'release_notes': 'Release Notes',
    'terms': 'Terms of Service',
}

# Map doc_type to template suffix
DOC_TYPE_SUFFIXES = {
    'readme': 'readme',
    'user_guide': 'userguide',
    'license': 'license',
    'privacy': 'privacy',
    'architecture': 'architecture',
    'changelog': 'changelog',
    'security': 'security',
    'release_summary': 'release_summary',
    'release_notes': 'release_notes',
    'terms': 'terms',
}


def home(request):
    """Render the homepage."""
    return render(request, 'home.html')


def product(request, project):
    """Render a project product page with full README."""
    if project not in PROJECTS:
        raise Http404(f"Project '{project}' not found.")

    prefix = TEMPLATE_PREFIXES.get(project)
    # Try to load the README content template
    readme_template = f'{prefix}/readme_content.html'

    # Only expose document types that actually have a template for this project,
    # so the document grid never links to a missing page.
    available_doc_types = []
    for dt in DOC_TYPES:
        suffix = DOC_TYPE_SUFFIXES.get(dt)
        if suffix:
            try:
                get_template(f'{prefix}/{suffix}.html')
                available_doc_types.append(dt)
            except TemplateDoesNotExist:
                pass

    return render(request, 'product.html', {
        'project': project,
        'project_name': PROJECT_NAMES.get(project, project),
        'project_description': PROJECT_DESCRIPTIONS.get(project, ''),
        'project_link': PROJECT_LINKS.get(project),
        'readme_template': readme_template,
        'doc_types': available_doc_types,
        'doc_type_names': DOC_TYPE_NAMES,
    })


def document(request, project, doc_type):
    """Render a document page for a specific project and document type."""
    if project not in PROJECTS or doc_type not in DOC_TYPES:
        raise Http404(f"Document '{project}/{doc_type}' not found.")

    prefix = TEMPLATE_PREFIXES.get(project)
    suffix = DOC_TYPE_SUFFIXES.get(doc_type)
    template_name = f'{prefix}/{suffix}.html'

    try:
        get_template(template_name)
    except TemplateDoesNotExist:
        raise Http404(f"Document template '{template_name}' not found for project '{project}'.")

    return render(request, template_name, {
        'project': project,
        'project_name': PROJECT_NAMES.get(project, project),
        'doc_type': doc_type,
        'doc_type_name': DOC_TYPE_NAMES.get(doc_type, doc_type),
    })


def inject_globals(request):
    """Inject global variables into templates."""
    return {
        'projects': PROJECTS,
        'project_names': PROJECT_NAMES,
        'project_descriptions': PROJECT_DESCRIPTIONS,
        'current_year': datetime.now().year,
    }