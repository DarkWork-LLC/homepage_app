"""Context processors for the homepage Django app."""

from .views import (
    PROJECTS,
    PROJECT_NAMES,
    PROJECT_DESCRIPTIONS,
)
from datetime import datetime


def inject_globals(request):
    """Inject global variables into templates."""
    return {
        'projects': PROJECTS,
        'project_names': PROJECT_NAMES,
        'project_descriptions': PROJECT_DESCRIPTIONS,
        'current_year': datetime.now().year,
    }