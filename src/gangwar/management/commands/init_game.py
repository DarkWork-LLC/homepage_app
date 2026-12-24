"""Initialise/regenerate the game world (rooms, NPCs, items)."""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Initialise the Gangwar world (hub, sectors, NPCs, items)"

    def add_arguments(self, parser):
        parser.add_argument('--seed', type=int, default=None, help='World generation seed')

    def handle(self, *args, **options):
        from gangwar import services
        created = services.init_world(seed=options.get('seed'))
        self.stdout.write(self.style.SUCCESS(
            f"World ready. Created {created['rooms']} rooms, "
            f"{created['npcs']} NPCs, {created['items']} items."
        ))
