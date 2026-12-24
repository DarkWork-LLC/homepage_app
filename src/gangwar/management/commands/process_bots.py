"""Continuous bot AI processor (run as background daemon)."""
import time
from django.core.management.base import BaseCommand
from gangwar.models import Player


class Command(BaseCommand):
    help = "Process AI behavior for all online bots (runs continuously)"

    def handle(self, *args, **kwargs):
        from gangwar import services
        self.stdout.write("Bot AI processor starting...")
        try:
            while True:
                bots = Player.objects.filter(is_bot=True, online=True)
                actions = 0
                for bot in bots:
                    if services.process_bot_ai(bot):
                        actions += 1
                self.stdout.write(f"Processed {actions} bot actions")
                time.sleep(5)
        except KeyboardInterrupt:
            self.stdout.write("\nBot AI processor stopped.")
