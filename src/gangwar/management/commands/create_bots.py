"""Create AI bots for the Gangwar MUD."""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create AI bots that mimic users (wander, chat, trade, fight)"

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=12, help='Number of bots to create')

    def handle(self, *args, **options):
        from gangwar import services
        count = options.get('count', 12)
        services.create_bot(count=count)
        self.stdout.write(self.style.SUCCESS(f"Created {count} bots."))
