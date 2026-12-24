import json
from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Player, Room, NPC, Item, ChatMessage
from . import services


class GameLogicTests(TestCase):
    def setUp(self):
        self.client = Client()
        services.init_world()
        self.hub = Room.objects.get(id=services.HUB_ROOM_ID)
        self.user = User.objects.create_user(username="neo", password="password")
        self.player = Player.objects.create(user=self.user, online=True, location=self.hub)
        services.new_player_state(self.player)
        self.client.login(username="neo", password="password")

    def test_look_command(self):
        out = services.execute_command(self.player, "look")
        self.assertIn("The Neon Hub", out)

    def test_register_via_http(self):
        c = Client()
        r = c.post("/register/", {"name": "morpheus", "password": "pw",
                                  "race": "Cyborg", "gameClass": "Netrunner"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")
        p = User.objects.get(username="morpheus").player
        self.assertEqual(p.race, "Cyborg")
        self.assertTrue(p.money > 0)

    def test_buy_sell_drugs(self):
        out = services.trade_drugs_cmd(self.player, "buy", "weed", 2)
        self.player.refresh_from_db()
        self.assertTrue(self.player.drugs.get("weed", 0) >= 2)
        out2 = services.trade_drugs_cmd(self.player, "sell", "weed", 2)
        self.player.refresh_from_db()
        self.assertEqual(self.player.drugs.get("weed", 0), 0)

    def test_attack_npc(self):
        npc = NPC.objects.create(name="Drone", location=self.hub, attack=5, defense=2,
                                 hp=30, hp_max=30, lvl=1, money_drop=10, exp_drop=10)
        out = services.attack_target(self.player, "drone")
        npc.refresh_from_db()
        self.assertLess(npc.hp, 30)

    def test_create_bots(self):
        count = services.create_bot(count=5)
        self.assertEqual(Player.objects.filter(is_bot=True).count(), count)

    def test_bot_ai_tick(self):
        services.create_bot(count=3)
        for bot in Player.objects.filter(is_bot=True):
            services.process_bot_ai(bot)
        self.assertTrue(True)

    def test_command_status(self):
        out = services.execute_command(self.player, "status")
        self.assertIn("Street Samurai", out)

    def test_poll_data(self):
        data = services.get_poll_data(self.player)
        self.assertIn("status", data)
        self.assertIn("chat", data)