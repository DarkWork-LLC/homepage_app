"""
Django models for the Gangwar MUD.

A fusion of the Darkness-BBS / MajorMUD reference structure (legacy_code/game/models.py)
and the gangwar GameState dataclass (src/app.py / model/dataclasses.json).
"""
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Index


class Item(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    item_type = models.CharField(max_length=50)
    subtype = models.CharField(max_length=50, default="none")
    price = models.IntegerField(default=0)
    rarity = models.CharField(max_length=20, default="common")
    attack_bonus = models.IntegerField(default=0)
    defense_bonus = models.IntegerField(default=0)
    speed_bonus = models.IntegerField(default=0)
    heal_amount = models.IntegerField(default=0)
    str_bonus = models.IntegerField(default=0)
    int_bonus = models.IntegerField(default=0)
    wil_bonus = models.IntegerField(default=0)
    agi_bonus = models.IntegerField(default=0)
    hea_bonus = models.IntegerField(default=0)
    cha_bonus = models.IntegerField(default=0)
    element = models.CharField(max_length=20, default="physical")
    addiction_chance = models.FloatField(default=0.0)
    warp_to_room = models.ForeignKey(
        "Room", on_delete=models.SET_NULL, null=True, blank=True, related_name="warp_items")

    class Meta:
        indexes = [
            Index(fields=["item_type", "subtype"]), Index(fields=["name"]),
            Index(fields=["price"]), Index(fields=["rarity"]),
        ]

    def __str__(self):
        return self.name


class Room(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    exits = models.JSONField(default=dict)
    shop_name = models.CharField(max_length=255, null=True, blank=True)
    safe_zone = models.BooleanField(default=False)
    zone = models.CharField(max_length=100, default="hub")
    theme = models.CharField(max_length=100, default="urban")
    map_x = models.IntegerField(default=0)
    map_y = models.IntegerField(default=0)
    items = models.ManyToManyField(Item, blank=True, related_name="rooms")
    shop_inventory = models.ManyToManyField(Item, blank=True, related_name="shops")
    respawn_npcs = models.BooleanField(default=True)
    respawn_timer = models.IntegerField(default=600)
    last_npc_spawn = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [Index(fields=["zone"]), Index(fields=["safe_zone"])]

    def __str__(self):
        return self.name
class Player(models.Model):
    """A human player OR a bot that mimics a user.

    Merges MajorMUD Player fields (level, stats, mana, karma, combat state,
    stealth, resting, party, notifications) with gangwar GameState
    (gang_name, money/account/loan, members, squids, day/steps, drug prices,
    weapon & drug inventory, flags).
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="gangwar_player")
    # MajorMUD progression
    lvl = models.IntegerField(default=1)
    exp = models.IntegerField(default=0)
    hp = models.IntegerField(default=100)
    hp_max = models.IntegerField(default=100)
    mana = models.IntegerField(default=20)
    mana_max = models.IntegerField(default=20)
    str_stat = models.IntegerField(default=10)
    int_stat = models.IntegerField(default=10)
    wil_stat = models.IntegerField(default=10)
    agi_stat = models.IntegerField(default=10)
    hea_stat = models.IntegerField(default=10)
    cha_stat = models.IntegerField(default=10)
    stat_points = models.IntegerField(default=0)
    attack = models.IntegerField(default=10)
    defense = models.IntegerField(default=5)
    # Location & world
    location = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True)
    race = models.CharField(max_length=50, default="Human")
    gender = models.CharField(max_length=20, default="Other")
    game_class = models.CharField(max_length=50, default="Street Samurai")
    online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(auto_now=True)
    karma = models.IntegerField(default=0)
    deaths = models.IntegerField(default=0)
    # ── Gangwar GameState fields ──
    gang_name = models.CharField(max_length=100, default="The Syndicate")
    money = models.IntegerField(default=1000)
    account = models.IntegerField(default=0)
    loan = models.IntegerField(default=0)
    loan_days = models.IntegerField(default=0)
    members = models.IntegerField(default=1)
    squids = models.IntegerField(default=25)
    day = models.IntegerField(default=1)
    max_steps = models.IntegerField(default=7)
    steps = models.IntegerField(default=0)
    current_score = models.IntegerField(default=0)
    lives = models.IntegerField(default=3)
    damage_taken = models.IntegerField(default=0)
    current_location = models.CharField(max_length=100, default="city")
    weapons = models.JSONField(default=dict)
    drugs = models.JSONField(default=dict)
    drug_prices = models.JSONField(default=dict)
    flags = models.JSONField(default=dict)
    squids_pistols = models.IntegerField(default=50)
    squids_bullets = models.IntegerField(default=500)
    squids_grenades = models.IntegerField(default=20)
    squids_missile_launcher = models.IntegerField(default=5)
    squids_missiles = models.IntegerField(default=50)
    inventory = models.ManyToManyField(Item, through="InventoryItem")
    addiction_points = models.IntegerField(default=0)
    withdrawal_timer = models.IntegerField(default=0)
    last_combat_npc = models.ForeignKey(
        "NPC", on_delete=models.SET_NULL, null=True, blank=True, related_name="combating_players")
    last_combat_player = models.ForeignKey(
        "Player", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="combating_players_target")
    auto_attack = models.BooleanField(default=False)
    last_combat_tick = models.DateTimeField(null=True, blank=True)
    last_weapon_used = models.CharField(max_length=100, default="default")
    hidden = models.BooleanField(default=False)
    stealth_started_at = models.DateTimeField(null=True, blank=True)
    resting = models.BooleanField(default=False)
    rest_started_at = models.DateTimeField(null=True, blank=True)
    notification = models.TextField(default="", blank=True)
    party_invite = models.ForeignKey(
        "Party", on_delete=models.SET_NULL, null=True, blank=True, related_name="invited_players")
    is_bot = models.BooleanField(default=False)
    bot_karma = models.IntegerField(default=50)
    bot_aggression = models.IntegerField(default=50)
    bot_social = models.IntegerField(default=50)
    last_bot_action = models.DateTimeField(null=True, blank=True)
    chat_personality = models.CharField(max_length=50, default="neutral")
    last_activity = models.DateTimeField(null=True, blank=True)
    last_move_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            Index(fields=["online", "is_bot"]), Index(fields=["location", "online"]),
            Index(fields=["lvl", "exp"]), Index(fields=["karma"]),
            Index(fields=["deaths"]), Index(fields=["is_bot", "online"]),
        ]

    def __str__(self):
        return self.user.username

class InventoryItem(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    equipped = models.BooleanField(default=False)
    quantity = models.IntegerField(default=1)

    class Meta:
        indexes = [
            Index(fields=["player", "equipped"]), Index(fields=["player", "item"]),
        ]


class NPC(models.Model):
    """A non-player character with gangwar evolution metadata."""
    name = models.CharField(max_length=255)
    description = models.TextField()
    location = models.ForeignKey(Room, on_delete=models.CASCADE)
    attack = models.IntegerField()
    defense = models.IntegerField()
    hp = models.IntegerField()
    hp_max = models.IntegerField()
    lvl = models.IntegerField()
    money_drop = models.IntegerField()
    exp_drop = models.IntegerField()
    aggressive = models.BooleanField(default=True)
    npc_type = models.CharField(max_length=50, default="drone")
    respawnable = models.BooleanField(default=True)
    karma_alignment = models.IntegerField(default=0)
    element = models.CharField(max_length=20, default="physical")
    weakness = models.CharField(max_length=20, default="none")
    resistance = models.CharField(max_length=20, default="none")
    weapon = models.ForeignKey(
        Item, on_delete=models.SET_NULL, null=True, blank=True, related_name="wielding_npcs")
    last_move_time = models.DateTimeField(null=True, blank=True)
    drops = models.ManyToManyField(Item, blank=True)
    personality = models.CharField(max_length=50, default="neutral")
    is_alive = models.BooleanField(default=True)
    last_interaction = models.CharField(max_length=255, default="")
    unique_drops = models.JSONField(default=list)
    drugs = models.JSONField(default=dict)
    evolution = models.JSONField(default=dict)

    class Meta:
        indexes = [
            Index(fields=["location", "hp"]), Index(fields=["hp"]),
            Index(fields=["npc_type"]), Index(fields=["location"]),
        ]

    def __str__(self):
        return self.name

    def get_effective_attack(self):
        base = self.attack
        if self.weapon and self.weapon.attack_bonus:
            base += self.weapon.attack_bonus
        return base

    def get_effective_element(self):
        if self.weapon and self.weapon.element and self.weapon.element != "physical":
            return self.weapon.element
        return self.element


class ChatMessage(models.Model):
    sender = models.ForeignKey(Player, on_delete=models.CASCADE, null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, null=True, blank=True)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["timestamp"]
        indexes = [Index(fields=["timestamp"]), Index(fields=["room", "timestamp"])]


class GameWorld(models.Model):
    """Singleton model to store world generation metadata."""
    seed = models.IntegerField(default=0)
    generated_at = models.DateTimeField(auto_now=True)
    total_rooms = models.IntegerField(default=0)
    total_npcs = models.IntegerField(default=0)
    total_items = models.IntegerField(default=0)
    version = models.IntegerField(default=1)


class ProceduralWeaponSpawn(models.Model):
    zone = models.CharField(max_length=100)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    spawned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["zone", "item"]
        indexes = [Index(fields=["zone", "spawned_at"])]


class Party(models.Model):
    """A party of up to 3 players led by one player."""
    name = models.CharField(max_length=100, default="Unnamed Party")
    leader = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="led_parties")
    members = models.ManyToManyField(Player, through="PartyMembership", related_name="parties")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} (Leader: {self.leader.user.username})"

    @property
    def member_count(self):
        return self.members.count()

    @property
    def is_full(self):
        return self.member_count >= 3


class PartyMembership(models.Model):
    party = models.ForeignKey(Party, on_delete=models.CASCADE)
    player = models.ForeignKey(Player, on_delete=models.CASCADE)
    invited = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["party", "player"]

