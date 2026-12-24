"""Start the Gangwar telnet MUD server."""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Start the Gangwar telnet MUD server"

    def add_arguments(self, parser):
        parser.add_argument('--port', type=int, default=4000, help='Telnet port')

    def handle(self, *args, **options):
        port = options.get('port', 4000)
        from gangwar import services
        services.start_mud_server(port=port)
        self.stdout.write(self.style.SUCCESS(f"MUD server started on port {port}."))
