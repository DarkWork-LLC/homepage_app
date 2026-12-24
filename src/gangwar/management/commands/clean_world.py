"""Clean stale sessions and players from the Gangwar world."""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Clean stale sessions and players from the Gangwar world"

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=30, help='Remove players inactive for N days')

    def handle(self, *args, **options):
        from gangwar import services
        days = options.get('days', 30)
        services.clean_world(days=days)
        self.stdout.write(self.style.SUCCESS(f"Cleaned players inactive for {days}+ days."))
