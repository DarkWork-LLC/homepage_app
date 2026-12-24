"""
Game services for the Gangwar MUD.

Fusion of:
  * Darkness-BBS / MajorMUD reference services (legacy_code/game/services.py)
    - multiplayer rooms, terminal command dispatch, combat, bot AI, AFK
      sweeps, polling API, map data, procedural world generation.
  * Gangwar game content (src/app.py, model/*.json)
    - drug economy, weapon shop, gang warfare, prostitutes, bank, alleyway
      exploration, bots that mimic users with chat personalities & trading.
"""
import json
import random
import time
import os
from datetime import timedelta

from django.utils import timezone
from django.db.models import Q
from django.db import transaction

from . import data as gamedata
from .models import Player, Room, NPC, Item, InventoryItem, ChatMessage, GameWorld

# ═══════════════════════════════════════════════════════════════════════════════
# Race & Class tables (MajorMUD)
# ═══════════════════════════════════════════════════════════════════════════════
RACE_CHARACTERISTICS = {
    "Cyborg": "Cybernetic Resilience: +10% resistance to debuffs.",
    "Bio-hacked": "Adrenal Efficiency: Natural healing 20% faster.",
    "Android": "Systematic Mind: +15% mana efficiency.",
    "Mutant": "Adaptive Biology: Stats can exceed normal caps by 5.",
    "Human": "Versatile Potential: Gains 1.5x stat points on level up.",
    "Void-Walker": "Phase Shift: Can dodge 10% of incoming attacks.",
    "Synth-Soul": "Digital Presence: +20% stealth effectiveness.",
    "Orc": "Overclocked: +1 extra attack per combat round.",
    "Elf": "Ancient Grace: +10% crit chance.",
    "Goblin": "Street Cunning: +15% chance to find extra loot.",
}

RACE_BASE_STATS = {
    "Human": {"str": 10, "int": 10, "wil": 10, "agi": 10, "hea": 10, "cha": 10},
    "Cyborg": {"str": 13, "int": 11, "wil": 10, "agi": 10, "hea": 12, "cha": 8},
    "Android": {"str": 10, "int": 14, "wil": 12, "agi": 10, "hea": 10, "cha": 7},
    "Mutant": {"str": 12, "int": 10, "wil": 10, "agi": 11, "hea": 13, "cha": 8},
    "Orc": {"str": 14, "int": 8, "wil": 10, "agi": 9, "hea": 12, "cha": 6},
    "Elf": {"str": 9, "int": 12, "wil": 11, "agi": 13, "hea": 9, "cha": 10},
    "Goblin": {"str": 8, "int": 11, "wil": 9, "agi": 14, "hea": 8, "cha": 12},
    "Void-Walker": {"str": 10, "int": 13, "wil": 12, "agi": 11, "hea": 9, "cha": 10},
    "Synth-Soul": {"str": 8, "int": 14, "wil": 13, "agi": 12, "hea": 8, "cha": 9},
    "Bio-hacked": {"str": 11, "int": 10, "wil": 11, "agi": 11, "hea": 13, "cha": 9},
}

CLASS_MOVES = {
    "Street Samurai": [
        (1, "blade", "BLD", "Precise physical strike."),
        (5, "oni_strike", "ONI", "Fire-elemental strike."),
        (10, "zansetsu", "ZAN", "High-critical strike."),
        (15, "mirage", "MIR", "Defense boost based on AGI."),
        (20, "whirlwind", "WHL", "Multiple physical strikes."),
        (30, "omnislash", "OMN", "Ultimate physical combo."),
    ],
    "Netrunner": [
        (1, "hack", "HCK", "System water/ice damage."),
        (5, "overload", "OVR", "High air damage pulse."),
        (10, "synapse_burn", "SYN", "Burn target memory (Fire)."),
        (20, "blackout", "BKO", "Neural interference."),
        (30, "zero_day", "ZER", "Critical system failure."),
    ],
    "Trickster": [
        (1, "stab", "STB", "Sneak attack."),
        (5, "shadow_step", "SWS", "Teleport behind target."),
        (10, "backstab", "BSB", "Triple damage from stealth."),
        (15, "confound", "CON", "Confuse target."),
        (30, "grand_mystery", "GRM", "Wild card effect."),
    ],
}

DEFAULT_WEAPONS = {
    "pistol": 0, "bullets": 10, "grenades": 0, "vampire_bat": 0,
    "missile_launcher": 0, "missiles": 0, "vest": 0, "knife": 1,
    "ghost_guns": 0, "ar15": 0, "exploding_bullets": 0, "hollow_point_bullets": 0,
    "sword": 0, "axe": 0, "golden_gun": 0, "poison_blowgun": 0,
    "chain_whip": 0, "plasma_cutter": 0, "flamethrower": 0, "katana": 0,
    "brass_knuckles": 0, "uzi": 0, "sawed_off_shotgun": 0, "sniper_rifle": 0,
    "molotov": 0, "micro_smg": 0, "grenade_launcher": 0, "combat_knife": 0,
}

DEFAULT_DRUGS = {
    "weed": 0, "crack": 5, "coke": 0, "ice": 0, "percs": 0, "pixie_dust": 0,
    "lean": 0, "shrooms": 0, "acid": 0, "opium": 0, "crystal_blue": 0,
    "white_widow": 0, "purple_haze": 0, "fentanyl": 0, "ketamine": 0,
    "speed": 0, "blue_dream": 0, "red_devil": 0, "white_china": 0,
    "mdma_crystals": 0, "moon_rocks": 0, "blue_magic": 0, "grey_death": 0,
    "super_lemon_haze": 0,
}

DEFAULT_FLAGS = {"has_id": False, "has_info": False, "eric_met": False, "steve_met": False}

AFK_KICK_SECONDS = 3600
HUB_ROOM_ID = 1
# ═══════════════════════════════════════════════════════════════════════════════
# World Initialisation  (procedural, seeded)
# ═══════════════════════════════════════════════════════════════════════════════
ZONE_DEFS = {
    "hub": ("hub", 1, 3, "urban"),
    "slums": ("Slums", 1, 3, "urban"),
    "neon": ("Neon District", 2, 5, "neon"),
    "industrial": ("Industrial Zone", 3, 6, "industrial"),
    "corporate": ("Corporate Sector", 6, 10, "corporate"),
    "undergrid": ("Undergrid", 8, 12, "underground"),
    "wastes": ("The Wastes", 10, 15, "wastes"),
    "nexus": ("Nexus", 12, 18, "nexus"),
    "undercity": ("Undercity", 15, 20, "underground"),
}

# (key, display_name, price, qty, rarity, subtype, {extra stats})
WEAPON_ITEMS = [
    ("pistol", "Pistol", 1200, 1, "common", "one-handed", {"attack_bonus": 2}),
    ("ghost_gun", "Ghost Gun", 2000, 1, "rare", "one-handed", {"attack_bonus": 5}),
    ("ar15", "AR-15", 50000, 1, "uncommon", "two-handed", {"attack_bonus": 8}),
    ("knife", "Combat Knife", 300, 1, "common", "one-handed", {"attack_bonus": 1}),
    ("katana", "Katana", 15000, 1, "rare", "two-handed", {"attack_bonus": 10}),
    ("grenade", "Frag Grenade", 1000, 5, "common", "consumable", {"attack_bonus": 4}),
    ("vest_light", "Light Vest", 5000, 1, "common", "armor", {"defense_bonus": 5}),
    ("vest_medium", "Medium Vest", 15000, 1, "uncommon", "armor", {"defense_bonus": 10}),
    ("vest_heavy", "Heavy Vest", 25000, 1, "rare", "armor", {"defense_bonus": 15}),
]


def _default_drug_prices():
    prices = {}
    for name, d in gamedata.DRUGS.items():
        prices[name] = d.get("base_price", 1000)
    return prices


def init_world(seed=None):
    """Generate the starting hub + a first ring of sectors."""
    if seed is not None:
        random.seed(seed)
    gw, _ = GameWorld.objects.get_or_create(id=1, defaults={"seed": seed or 0})
    if seed:
        gw.seed = seed
        gw.save()

    hub = Room.objects.get_or_create(
        id=HUB_ROOM_ID,
        defaults={
            "name": "The Neon Hub",
            "description": ("A bustling intersection of neon lights and rainy "
                            "streets. The city's arteries pulse with electric life."),
            "exits": {}, "zone": "hub", "theme": "urban", "safe_zone": True,
            "map_x": 0, "map_y": 0,
        },
    )[0]

    created = {"rooms": 0, "npcs": 0, "items": 0}

    if not Room.objects.filter(zone="slums").exists():
        _gen_zone("Slums", "slums", 1, 3, hub, created)
    if not Room.objects.filter(zone="neon").exists():
        _gen_zone("Neon District", "neon", 2, 5, hub, created)

    # Seed starting items / weapons from the gangwar weapon catalogue
    for wname, label, price, qty, rarity, subtype, extras in WEAPON_ITEMS:
        if not Item.objects.filter(name=label).exists():
            it = Item.objects.create(
                name=label, description=f"A {label.lower()}.",
                item_type="weapon" if subtype not in ("consumable", "armor") else subtype,
                subtype=subtype, price=price, rarity=rarity)
            for k, v in extras.items():
                setattr(it, k, v)
            it.save()
            created["items"] += 1

    gw.total_rooms = Room.objects.count()
    gw.total_items = Item.objects.count()
    gw.save(update_fields=["total_rooms", "total_items", "seed"])
    return created


def _gen_zone(zone_name, zone_id, min_lvl, max_lvl, hub, counter):
    """Generate a small cluster of rooms for a zone and link to the hub."""
    room_specs = list(gamedata.ROOMS_CONFIG_ROOMS.values()) if gamedata.ROOMS_CONFIG_ROOMS else []
    chosen = random.sample(room_specs, min(2, len(room_specs))) if room_specs else []
    if not chosen:
        chosen = [{"title": f"{zone_name} Sector",
                    "description": f"Gang territory in {zone_name}.", "exits": {}}]
    prev = hub
    opposites = {"north": "south", "south": "north", "east": "west", "west": "east"}
    for i, spec in enumerate(chosen):
        r = Room.objects.create(
            name=spec.get("title", f"{zone_name} Room {i+1}"),
            description=spec.get("description", f"A sector of {zone_name}."),
            exits={}, zone=zone_id, theme=ZONE_DEFS[zone_id][3],
            safe_zone=False, map_x=i + 1, map_y=0)
        dir_choice = random.choice(["north", "east", "south", "west"])
        r.exits = {dir_choice: prev.id}
        prev.exits = dict(prev.exits or {})
        prev.exits[opposites[dir_choice]] = r.id
        prev.save(update_fields=["exits"])
        r.save(update_fields=["exits"])
        prev = r
        counter["rooms"] += 1
        _spawn_npc(r, min_lvl, max_lvl, counter)


def _spawn_npc(room, min_lvl, max_lvl, counter):
    npc_names = ["Street Thug", "Dealer", "Lookout", "Scavenger", "Gangster"]
    npc_data = random.choice(list(gamedata.NPCS.values())) if gamedata.NPCS else {}
    name = npc_data.get("name", random.choice(npc_names))
    NPC.objects.create(
        name=name,
        description=npc_data.get("description", "A local of the underworld."),
        location=room, attack=5 + min_lvl * 2, defense=2 + min_lvl,
        hp=20 + min_lvl * 10, hp_max=20 + min_lvl * 10,
        lvl=random.randint(min_lvl, max_lvl),
        money_drop=random.randint(10, 50), exp_drop=random.randint(20, 80),
        aggressive=random.random() < 0.3,
        npc_type=random.choice(["drone", "gang", "corporate"]),
        karma_alignment=random.randint(-50, 50),
        personality=npc_data.get("personality", "neutral"),
        is_alive=True, drugs=npc_data.get("drugs", {}),
        evolution=npc_data.get("evolution", {}))
    counter["npcs"] += 1
# ═══════════════════════════════════════════════════════════════════════════════
# Game-state helpers, status & movement
# ═══════════════════════════════════════════════════════════════════════════════
def new_player_state(player, race="Human", game_class="Street Samurai", gender="Other"):
    """Initialise a freshly-registered player with gangwar starting gear."""
    stats = RACE_BASE_STATS.get(race, RACE_BASE_STATS["Human"])
    for field, key in [("str_stat", "str"), ("int_stat", "int"), ("wil_stat", "wil"),
                       ("agi_stat", "agi"), ("hea_stat", "hea"), ("cha_stat", "cha")]:
        setattr(player, field, stats[key])
    player.race = race
    player.game_class = game_class
    player.gender = gender
    player.hp_max = 100 + stats["hea"] * 2
    player.hp = player.hp_max
    player.mana_max = 50
    player.mana = player.mana_max
    player.attack = 10 + stats["str"] // 2
    player.defense = 5 + stats["agi"] // 2
    player.money = 1000
    player.gang_name = f"{player.user.username}'s Crew"
    player.weapons = dict(DEFAULT_WEAPONS)
    player.weapons["pistol"] = 1
    player.drugs = {"crack": 5}
    player.drug_prices = _default_drug_prices()
    player.flags = dict(DEFAULT_FLAGS)
    player.current_location = "hub"
    hub = Room.objects.filter(id=HUB_ROOM_ID).first()
    if hub:
        player.location = hub
    player.save()
    return player


def get_status_str(player):
    """Terminal status line: HP:…|MA:…|LV:…|CR:…|BSY:…"""
    hp = f"{player.hp}/{player.hp_max}"
    ma = f"{player.mana}/{player.mana_max}"
    bsy = "REST" if player.resting else ("COMBAT" if player.auto_attack else "0")
    return f"HP:{hp}|MA:{ma}|LV:{player.lvl}|CR:{player.money}|BSY:{bsy}"


def get_look(player):
    """Build the room 'look' output in terminal style."""
    room = player.location
    if not room:
        return "[SYSTEM] You are nowhere. Contact an admin."
    lines = [f"[Location] {room.name}", room.description]
    exits = ", ".join(room.exits.keys()) if room.exits else "none"
    lines.append(f"[Exits: {exits}]")
    for p in Player.objects.filter(location=room, online=True):
        if p.id == player.id:
            continue
        tag = "[BOT]" if p.is_bot else "[USER]"
        lines.append(f"[User] {p.user.username} {tag} is here.")
    for npc in NPC.objects.filter(location=room, hp__gt=0):
        lines.append(f"[Entity] {npc.name} is here.")
    for item in room.items.all():
        lines.append(f"[Item] {item.name} lies on the ground.")
    return "\n".join(lines)


def touch_activity(player):
    """Record that a player/bot just DID something."""
    player.last_activity = timezone.now()
    try:
        player.save(update_fields=["last_activity"])
    except Exception:
        pass


def move_player_cmd(player, direction):
    """Handle movement. Returns (output, new_room)."""
    dir_map = {"n": "north", "s": "south", "e": "east", "w": "west"}
    direction = dir_map.get(direction, direction)
    room = player.location
    if not room or direction not in room.exits:
        return "PATH BLOCKED.", None
    try:
        new_room = Room.objects.get(id=room.exits[direction])
    except Room.DoesNotExist:
        return "PATH BLOCKED.", None
    old_room = player.location
    if player.resting:
        player.resting = False
        player.rest_started_at = None
    player.location = new_room
    player.current_location = new_room.name.lower().replace(" ", "_")
    player.last_move_time = timezone.now()
    player.save(update_fields=["location", "current_location", "last_move_time",
                               "resting", "rest_started_at"])
    touch_activity(player)
    out = get_look(player)
    for p in Player.objects.filter(location=old_room, online=True).exclude(id=player.id):
        p.notification = (p.notification + "\n" if p.notification else "") + \
                         f"[GRID] {player.user.username} leaves the sector."
        p.save(update_fields=["notification"])
    for p in Player.objects.filter(location=new_room, online=True).exclude(id=player.id):
        p.notification = (p.notification + "\n" if p.notification else "") + \
                         f"[GRID] {player.user.username} enters the sector."
        p.save(update_fields=["notification"])
    return out, new_room
# ═══════════════════════════════════════════════════════════════════════════════
# Combat System
# ═══════════════════════════════════════════════════════════════════════════════
def calculate_damage(atk, dfn, element="physical", weakness="none", resistance="none",
                     crit_chance=0):
    base_dmg = max(1, atk - dfn // 2)
    dmg = random.randint(max(1, base_dmg - 2), base_dmg + 2)
    is_crit = False
    if crit_chance > 0 and random.randint(1, 100) <= crit_chance:
        is_crit = True
        dmg = int(dmg * 2)
    strong_against = {"fire": "air", "air": "earth", "earth": "water", "water": "fire"}
    if element != "physical":
        if weakness == element or strong_against.get(element) == weakness:
            dmg = int(dmg * 1.5)
        elif resistance == element:
            dmg = int(dmg * 0.5)
    return dmg, is_crit


def _weapon_kill_message(weapon_key):
    """Pick a grim kill message for the given weapon from gangwar data."""
    kills = gamedata.WEAPON_KILL_MESSAGES.get("weapons", {})
    pool = kills.get(weapon_key) or kills.get("default", [])
    return random.choice(pool) if pool else "💀 You attack with deadly force! An enemy falls!"


def attack_target(player, target_name, auto=False):
    """Attack an NPC or another player by name. Returns output string."""
    room = player.location
    if not room:
        return "PATH BLOCKED."
    babies = player.weapons or {}
    # Decide weapon
    weapon_key = "default"
    if babies.get("ar15", 0) > 0:
        weapon_key = "ar15"
    elif babies.get("ghost_guns", 0) > 0:
        weapon_key = "ghost_gun"
    elif babies.get("pistol", 0) > 0:
        weapon_key = "pistol"
    elif babies.get("knife", 0) > 0:
        weapon_key = "knife"
    elif babies.get("grenades", 0) > 0:
        weapon_key = "grenade"

    # Consume ammo for ranged weapons
    if weapon_key in ("ar15", "ghost_gun", "pistol"):
        if babies.get("bullets", 0) <= 0:
            return "You are out of ammunition!"
        players_room = Player.objects.filter(location=room, online=True)
        ammo = "bullets"
        if babies.get(ammo, 0):
            babies[ammo] -= 1
            player.weapons = babies

    # Find target: NPC first, then player
    npc = NPC.objects.filter(location=room, name__icontains=target_name, hp__gt=0).first()
    ptarget = None
    if not npc:
        ptarget = Player.objects.filter(location=room, user__username__icontains=target_name,
                                         online=True).exclude(id=player.id).first()

    if not npc and not ptarget:
        return "TARGET NOT FOUND."

    target_attack = 5
    target_defense = 3
    target_hp_field = None
    target_obj = None
    target_name_str = target_name

    if npc:
        target_attack = npc.get_effective_attack()
        target_defense = npc.defense
        target_hp_field = "npc"
        target_obj = npc
        target_name_str = npc.name
    else:
        target_attack = ptarget.attack
        target_defense = ptarget.defense
        target_hp_field = "player"
        target_obj = ptarget
        target_name_str = ptarget.user.username

    # Player strikes
    crit = 15 + (player.lvl // 2)
    dmg, is_crit = calculate_damage(player.attack, target_defense,
                                    crit_chance=crit)
    lines = []

    # Re-consume ammo after reload check
    if target_hp_field == "npc":
        npc.hp = max(0, npc.hp - dmg)
        npc.save(update_fields=["hp"])
        lines.append(f"You hit {target_name_str} for {dmg} damage.")
        if is_crit:
            lines.append("[CRIT] A devastating critical strike!")
        if npc.hp <= 0:
            kill = _weapon_kill_message(weapon_key)
            lines.append(kill)
            lines.append(f"Gained {npc.exp_drop} exp and {npc.money_drop} credits.")
            player.exp += npc.exp_drop
            player.money += npc.money_drop
            player.current_score += npc.exp_drop
            npc.is_alive = False
            npc.save(update_fields=["hp", "is_alive"])
            _check_level_up(player)
        else:
            # Counter-attack
            ndmg, _ = calculate_damage(target_attack, player.defense)
            player.hp = max(0, player.hp - ndmg)
            lines.append(f"{target_name_str} hits you for {ndmg} damage.")
            player.damage_taken += ndmg
            player.save(update_fields=["hp", "exp", "money", "current_score",
                                       "weapons", "damage_taken"])
            if player.hp <= 0:
                lines.append("You have been knocked out!")
        player.save(update_fields=["exp", "money", "current_score", "weapons",
                                   "damage_taken", "hp"])
    else:
        ptarget.hp = max(0, ptarget.hp - dmg)
        ptarget.save(update_fields=["hp"])
        lines.append(f"You hit {target_name_str} for {dmg} damage.")
        if is_crit:
            lines.append("[CRIT] A devastating critical strike!")
        if ptarget.hp <= 0:
            lines.append(f"{target_name_str} has been defeated!")
        else:
            ndmg, _ = calculate_damage(ptarget.attack, player.defense)
            player.hp = max(0, player.hp - ndmg)
            player.damage_taken += ndmg
            lines.append(f"{target_name_str} hits you for {ndmg} damage.")
            player.save(update_fields=["hp", "weapons", "damage_taken"])
            if player.hp <= 0:
                lines.append("You have been knocked out!")
        player.save(update_fields=["hp", "weapons", "damage_taken"])

    return "\n".join(lines)


def _check_level_up(player):
    """Simple EXP → level progression."""
    need = player.lvl * 100
    while player.exp >= need:
        player.exp -= need
        player.lvl += 1
        player.hp_max += 20
        player.mana_max += 10
        player.attack += 2
        player.defense += 1
        player.stat_points += 3
        player.hp = player.hp_max
        player.mana = player.mana_max
        need = player.lvl * 100
    player.save(update_fields=["exp", "lvl", "hp_max", "mana_max", "attack",
                               "defense", "stat_points", "hp", "mana"])
    return f"\n[SYSTEM] You have reached Level {player.lvl}!"
# ═══════════════════════════════════════════════════════════════════════════════
# Gangwar Economy: drug trading, bank, prostitutes, shop, abilities
# ═══════════════════════════════════════════════════════════════════════════════
def drugs_have(player, drug, qty=1):
    drugs = player.drugs or {}
    return drugs.get(drug, 0) >= qty


def drugs_give(player, drug, qty=1):
    drugs = dict(player.drugs or {})
    drugs[drug] = drugs.get(drug, 0) + qty
    player.drugs = drugs


def drugs_take(player, drug, qty=1):
    drugs = dict(player.drugs or {})
    have = drugs.get(drug, 0)
    if have < qty:
        return False
    drugs[drug] = have - qty
    player.drugs = drugs
    return True


def trade_drugs_cmd(player, action, drug, qty):
    """BUY / SELL of drugs (gangwar market). Returns terminal output."""
    if drug not in gamedata.DRUGS:
        return "UNKNOWN SUBSTANCE."
    qty = max(1, int(qty))
    price = (player.drug_prices or {}).get(drug, 1000)
    if action == "buy":
        cost = price * qty
        if player.money < cost:
            return f"INSUFFICIENT CREDITS. Need {cost}."
        player.money -= cost
        drugs_give(player, drug, qty)
        player.save(update_fields=["money", "drugs"])
        return f"You bought {qty} kg of {drug} for {cost} credits."
    elif action == "sell":
        if not drugs_take(player, drug, qty):
            return f"You don't have {qty} kg of {drug}."
        earnings = price * qty
        player.money += earnings
        player.current_score += earnings // 10
        player.save(update_fields=["money", "drugs", "current_score"])
        return f"You sold {qty} kg of {drug} for {earnings} credits."
    return "COMMAND ERROR: use BUY or SELL."


def use_drug_cmd(player, drug):
    """Use a drug from the gangwar catalogue; applies heal/damage effects."""
    if not drugs_take(player, drug, 1):
        return f"You don't have any {drug}."
    effect = gamedata.DRUG_EFFECTS.get(drug, {})
    heal = effect.get("heal_amount", 0)
    dmg = effect.get("damage", 0)
    messages = [effect.get("message", f"You take the {drug}.")]
    if heal:
        player.hp = min(player.hp_max, player.hp + heal)
        messages.append(f"Healed {heal} HP.")
    if dmg:
        player.hp = max(0, player.hp - dmg)
        player.damage_taken += dmg
        messages.append(f"Took {dmg} damage.")
    player.save(update_fields=["hp", "drugs", "damage_taken"])
    return "\n".join(messages)


def bank_cmd(player, action, amount):
    """DEPOSIT / WITHDRAW / LOAN gangwar banking."""
    amount = max(0, int(amount))
    if action == "deposit":
        if player.money < amount:
            return "INSUFFICIENT CREDITS."
        player.money -= amount
        player.account += amount
        player.save(update_fields=["money", "account"])
        return f"Deposited {amount}. Balance: {player.account}."
    elif action == "withdraw":
        if player.account < amount:
            return "INSUFFICIENT FUNDS IN ACCOUNT."
        player.account -= amount
        player.money += amount
        player.save(update_fields=["money", "account"])
        return f"Withdrew {amount}. Balance: {player.account}."
    elif action == "loan":
        player.loan += amount
        player.money += amount
        player.loan_days = 0
        player.save(update_fields=["loan", "money", "loan_days"])
        return f"Took a loan of {amount}. Your debt: {player.loan}."
    elif action == "pay":
        payed = min(amount, player.loan)
        if player.money < payed:
            return "INSUFFICIENT CREDITS."
        player.money -= payed
        player.loan -= payed
        player.save(update_fields=["money", "loan"])
        return f"Paid {payed} off your loan. Remaining debt: {player.loan}."
    return "BANK COMMANDS: DEPOSIT, WITHDRAW, LOAN, PAY."


def prostitute_cmd(player, service):
    """Buy gangwar prostitute service; restores health / recruits a member."""
    services = gamedata.PROSTITUTE_CONFIG.get("services", {})
    cfg = services.get(service)
    if not cfg:
        return "INVALID SERVICE."
    cost = cfg.get("cost", 0)
    if player.money < cost:
        return f"You don't have {cost} credits for this service."
    player.money -= cost
    gain = random.randint(*cfg["health_gain"]) if cfg.get("health_gain") else 0
    if gain:
        player.hp = min(player.hp_max, player.hp + gain)
    if cfg.get("recruits_member"):
        player.members += 1
        player.current_score += 500
    player.save(update_fields=["money", "hp", "members", "current_score"])
    msg = cfg.get("message", "You enjoyed the service.")
    return msg.format(health=gain)


def picknsave_cmd(player, action):
    """Pick n' Save: buy_id, buy_info, recruit, heal."""
    shop = gamedata.SHOP_CONFIG.get("picknsave", {}).get("services", {})
    cfg = shop.get(action)
    if not cfg:
        return "PICKNSAVE COMMANDS: ID, INFO, RECRUIT, MEDICAL, FOOD."
    cost = cfg.get("cost", 0)
    if player.money < cost:
        return f"INSUFFICIENT CREDITS. Need {cost}."
    player.money -= cost
    msg = cfg.get("message", "Service complete.")
    if cfg.get("sets_flag"):
        flags = dict(player.flags or {})
        flags[cfg["sets_flag"]] = True
        player.flags = flags
    if cfg.get("recruits_member"):
        player.members += 1
        player.current_score += 500
    if cfg.get("heal_amount"):
        player.hp = min(player.hp_max, player.hp + cfg["heal_amount"])
    player.save(update_fields=["money", "flags", "members", "current_score", "hp"])
    return msg


def use_ability(player, move_name, args):
    """Cast a class ability against the target. Returns output or None."""
    learned = {m[1]: m for m in CLASS_MOVES.get(player.game_class, [])}
    move = learned.get(move_name)
    if not move:
        return None
    lvl_req, _, acr, desc = move
    if player.lvl < lvl_req:
        return f"You must be level {lvl_req} to use this ability."
    cost = 5 + (lvl_req // 2)
    if player.mana < cost:
        return "INSUFFICIENT MANA."
    player.mana -= cost
    target = args.strip() if args else ""
    # Damage scaling with primary stat
    dmg = player.str_stat * 2
    crit = 10
    room = player.location
    npc = NPC.objects.filter(location=room, name__icontains=target, hp__gt=0).first()
    if not npc:
        player.save(update_fields=["mana"])
        return f"You unleash {acr} ({desc})"
    ddmg, is_crit = calculate_damage(player.attack + dmg, npc.defense, crit_chance=crit)
    npc.hp = max(0, npc.hp - ddmg)
    npc.save(update_fields=["hp"])
    out = f"[{acr}] You unleash {move_name.replace('_', ' ')} at {npc.name} for {ddmg}!"
    if is_crit:
        out += " [CRIT]"
    if npc.hp <= 0:
        npc.is_alive = False
        npc.save(update_fields=["hp", "is_alive"])
        player.exp += npc.exp_drop
        player.money += npc.money_drop
        player.current_score += npc.exp_drop
        out += f"\n{npc.name} is destroyed! Gained {npc.exp_drop} exp."
        _check_level_up(player)
    else:
        ndmg, _ = calculate_damage(npc.get_effective_attack(), player.defense)
        player.hp = max(0, player.hp - ndmg)
        out += f"\n{npc.name} counters for {ndmg} damage."
    player.save(update_fields=["mana", "exp", "money", "current_score", "hp"])
    return out
# ═══════════════════════════════════════════════════════════════════════════════
# Inventory, shopping & gang warfare
# ═══════════════════════════════════════════════════════════════════════════════
def inventory_cmd(player):
    """Show gangwar inventory: weapons + drugs + gear."""
    lines = ["── ARSENAL ──"]
    weapons = player.weapons or {}
    for k, v in weapons.items():
        if v and not isinstance(v, bool):
            lines.append(f"  {k.replace('_', ' ').title()}: {v}")
    lines.append("── STASH ──")
    drugs = player.drugs or {}
    for k, v in drugs.items():
        if v:
            lines.append(f"  {k.replace('_', ' ').title()}: {v} kg")
    lines.append("── EQUIPPED ──")
    equipped = InventoryItem.objects.filter(player=player, equipped=True).select_related("item")
    if equipped.exists():
        for inv in equipped:
            lines.append(f"  {inv.item.name}")
    else:
        lines.append("  (none)")
    return "\n".join(lines)


def buy_weapon_cmd(player, item_key):
    """Buy a weapon from the gun shop (gangwar weapon catalogue)."""
    cat = gamedata.WEAPON_PRICES.get("weapons", {})
    if item_key not in cat:
        return "NO SUCH WEAPON FOR SALE."
    price = cat[item_key]["price"]
    if player.money < price:
        return f"INSUFFICIENT CREDITS. A {item_key.replace('_', ' ')} costs {price}."
    player.money -= price
    weapons = dict(player.weapons or {})
    weapons[item_key] = weapons.get(item_key, 0) + 1
    player.weapons = weapons
    player.save(update_fields=["money", "weapons"])
    return f"You purchased a {item_key.replace('_', ' ')} for {price} credits."


def gunshop_cmd(player):
    """List the gun shop inventory."""
    cat = gamedata.WEAPON_PRICES.get("weapons", {})
    lines = ["── GUN PAWN USA INVENTORY ──", "(use: BUY <item>)"]
    for key, info in cat.items():
        lines.append(f"  {key.replace('_', ' ').title()} — {info['price']} cr — {info['description']}")
    return "\n".join(lines)


def start_war_cmd(player):
    """Initiate a gang war against the Squidies."""
    if player.members < 3:
        return "You need at least 3 gang members to start a war."
    # Simplified war resolution using gangwar combat_config
    conf = gamedata.COMBAT_CONFIG.get("combat_mechanics", {})
    enemy_power = player.squids
    our_power = player.members * 6 + (player.weapons or {}).get("grenades", 0) * 2
    roll = random.randint(1, 100)
    win_chance = min(90, 40 + our_power * 2 - enemy_power // 2)
    if roll <= win_chance:
        player.squids = max(0, player.squids - random.randint(5, 15))
        reward = random.randint(5000, 15000)
        player.money += reward
        player.current_score += reward
        player.save(update_fields=["squids", "money", "current_score"])
        return (f"VICTORY! Your crew outguns the Squidies. You dealt {reward} "
                f"damage to their operation. Squidies remaining: {player.squids}")
    else:
        loss = random.randint(2, 8)
        player.members = max(1, player.members - loss)
        player.damage_taken += random.randint(10, 25)
        player.save(update_fields=["members", "damage_taken"])
        return f"DEFEAT! You lost {loss} members in the assault. Your crew is hurting."


def final_battle_cmd(player):
    """The final gang war to eliminate the Squidies."""
    if player.members < 10:
        return "You need at least 10 members for the final assault."
    our_power = player.members * 8 + (player.weapons or {}).get("grenades", 0) * 3
    squid_power = player.squids * 2
    roll = random.randint(1, 100)
    win_chance = min(95, 50 + our_power - squid_power)
    if roll <= win_chance:
        player.squids = 0
        bonus = 50000 + player.current_score
        player.money += bonus
        player.current_score += bonus
        player.save(update_fields=["squids", "money", "current_score"])
        return ("👑 YOU DESTROYED THE SQUIDIES! The city is yours! Your legend "
                f"will be told for generations. Final reward: {bonus} credits. "
                "Type 'score' to record your triumph.")
    else:
        player.lives -= 1
        player.damage_taken += 50
        player.save(update_fields=["lives", "damage_taken"])
        return "The final assault was repelled. You lost a life. Regroup and strike again."


_ABILITY_HINTS = {
    "blade": "blade", "oni_strike": "oni_strike", "zansetsu": "zansetsu",
    "mirage": "mirage", "whirlwind": "whirlwind", "omnislash": "omnislash",
    "hack": "hack", "overload": "overload", "synapse_burn": "synapse_burn",
    "blackout": "blackout", "zero_day": "zero_day",
    "stab": "stab", "shadow_step": "shadow_step", "backstab": "backstab",
    "confound": "confound", "grand_mystery": "grand_mystery",
}

def _is_ability(cmd):
    return cmd in _ABILITY_HINTS
# ═══════════════════════════════════════════════════════════════════════════════
# Command Dispatcher  (the terminal brain)
# ═══════════════════════════════════════════════════════════════════════════════
def execute_command(player, raw_command, chat_msg=None):
    """Process a terminal command for a player. Returns output string.

    ``chat_msg`` (optional) lets the web client forward a bare chat line.
    """
    raw_command = (raw_command or "").strip()
    if not raw_command:
        return ""

    touch_activity(player)

    # Bare chat line (web client) → say in room
    if chat_msg:
        room = player.location
        ChatMessage.objects.create(sender=player, room=room, message=chat_msg)
        return "[SAY] " + chat_msg

    parts = raw_command.split(" ", 1)
    cmd = parts[0].lower()
    args = parts[1].strip() if len(parts) > 1 else ""

    # ── Room & status ──────────────────────────────────────────────────────
    if cmd in ("look", "l"):
        return get_look(player)
    if cmd in ("north", "n", "south", "s", "east", "e", "west", "w"):
        out, _room = move_player_cmd(player, cmd)
        return out
    if cmd in ("go", "walk", "move"):
        if not args:
            return "GO <direction>"
        out, _room = move_player_cmd(player, args.split()[0].lower())
        return out
    if cmd in ("status", "stats", "score"):
        return status_cmd(player)
    if cmd in ("inventory", "inv", "i"):
        return inventory_cmd(player)
    if cmd == "who":
        return who_cmd(player)
    if cmd in ("help", "h", "?"):
        return help_cmd()

    # ── Combat ─────────────────────────────────────────────────────────────
    if cmd in ("attack", "hit", "kill", "fight"):
        if not args:
            return "ATTACK <target>"
        return attack_target(player, args)
    if _is_ability(cmd):
        out = use_ability(player, cmd, args)
        return out if out else "ABILITY FAILED."
    if cmd == "rest":
        player.resting = True
        player.rest_started_at = timezone.now()
        player.save(update_fields=["resting", "rest_started_at"])
        return "You rest and recover slowly."
    if cmd == "wake":
        player.resting = False
        player.save(update_fields=["resting"])
        return "You stop resting."
    if cmd in ("stealth", "sneak"):
        player.hidden = True
        player.save(update_fields=["hidden"])
        return "You fade into the shadows."

    # ── Gangwar economy ────────────────────────────────────────────────────
    if cmd in ("buy", "purchase"):
        if args.startswith("drug ") or _is_drug(args.split()[0] if args else ""):
            darg = args.replace("drug ", "", 1).split()
            if len(darg) < 2:
                return "BUY DRUG <qty> or BUY <qty> <drug>"
            drug = darg[0]
            qty = darg[1] if darg[1].isdigit() else 1
            return trade_drugs_cmd(player, "buy", drug, qty)
        return buy_weapon_cmd(player, args.strip())
    if cmd in ("sell",):
        if not args:
            return "SELL <qty> <drug>"
        darg = args.split()
        drug = darg[-1]
        qty = darg[0] if darg[0].isdigit() else 1
        return trade_drugs_cmd(player, "sell", drug, qty)
    if cmd == "use":
        if not args:
            return "USE <item|drug>"
        return use_item_cmd(player, args)
    if cmd == "drugstore":
        return drug_prices_cmd(player)
    if cmd == "bank":
        if not args:
            return "BANK <DEPOSIT|WITHDRAW|LOAN|PAY> <amount>"
        a = args.split()
        return bank_cmd(player, a[0].lower(), a[1] if len(a) > 1 else 0)
    if cmd in ("gunshop", "guns"):
        return gunshop_cmd(player)
    if cmd in ("picknsave", "store"):
        return picknsave_menu_cmd(player)
    if cmd == "id":
        return picknsave_cmd(player, "buy_id")
    if cmd == "recruit":
        return picknsave_cmd(player, "recruit")
    if cmd == "heal":
        return picknsave_cmd(player, "buy_medical")
    if cmd in ("prostitute", "hooker", "hoe"):
        return prostitute_menu_cmd(player)
    if cmd == "war" or cmd == "gangwar":
        return start_war_cmd(player)
    if cmd == "final":
        return final_battle_cmd(player)

    # ── Chat / social ──────────────────────────────────────────────────────
    if cmd in ("say", "'"):
        if not args:
            return "SAY <message>"
        room = player.location
        ChatMessage.objects.create(sender=player, room=room, message=args)
        return f"[SAY] {player.user.username}: {args}"
    if cmd in ("tell", "whisper"):
        return "TELL <player> <message> — (chat in same room is broadcast via SAY."

    # ── NPC interaction ────────────────────────────────────────────────────
    if cmd in ("talk", "converse"):
        return npc_talk_cmd(player, args)
    if cmd == "loot":
        return "LOOT the defeated enemies to collect their gear."

    # ── Hidden commands ────────────────────────────────────────────────────
    if cmd == "map":
        try:
            return json.dumps(get_map_data(player), indent=2)
        except Exception:
            return "MAP UNAVAILABLE."

    return "COMMAND ERROR: UNKNOWN INSTRUCTION. Type HELP."


def _is_drug(name):
    return name in gamedata.DRUGS
# ═══════════════════════════════════════════════════════════════════════════════
# Helper commands
# ═══════════════════════════════════════════════════════════════════════════════
def status_cmd(player):
    """Full character / gang status readout."""
    lines = [f"── {player.user.username} ({player.game_class}, Lv {player.lvl}) ──",
             f"HP: {player.hp}/{player.hp_max}   MA: {player.mana}/{player.mana_max}",
             f"Money: {player.money}   Account: {player.account}   Loan: {player.loan}",
             f"Gang: {player.gang_name} ({player.members} members)",
             f"Squidies remaining: {player.squids}",
             f"Day {player.day} — Day of the city.",
             f"Score: {player.current_score}   Lives: {player.lives}",
             f"Karma: {player.karma} ({'Good' if player.karma > 0 else 'Neutral' if player.karma == 0 else 'Bad'})"]
    if (player.flags or {}).get("has_id"):
        lines.append("You have a FAKE ID.")
    if (player.flags or {}).get("has_info"):
        lines.append("You have insider INFO about police activity.")
    return "\n".join(lines)


def who_cmd(player):
    """List online players in the room."""
    room = player.location
    lines = ["── PRESENT IN SECTOR ──"]
    people = Player.objects.filter(location=room, online=True)
    if not people.exists():
        lines.append("  No one else is here.")
    for p in people:
        tag = "[BOT]" if p.is_bot else "[USER]"
        lines.append(f"  {p.user.username} {tag} (Lv {p.lvl})")
    return "\n".join(lines)


def help_cmd():
    cmds = [
        "── COMMANDS ──",
        "  LOOK / L                 — examine the room",
        "  NORTH / SOUTH / EAST / WEST — move",
        "  GO <dir>                 — move",
        "  INVENTORY / I            — your gear & stash",
        "  STATUS / STATS / SCORE   — your full character sheet",
        "  WHO                      — who is in this sector",
        "  ATTACK <target>          — fight an enemy",
        "  BUY <weapon>             — buy from the gun shop",
        "  BUY <qty> <drug>         — buy drugs",
        "  SELL <qty> <drug>        — sell drugs",
        "  USE <drug>               — take a drug",
        "  DRUGSTORE                — show market prices",
        "  BANK <d|w|loan|pay> <amt>— banking",
        "  GUNSHOP / GUNS           — browse weapons",
        "  PICKNSAVE                — the grocery store",
        "  ID / RECRUIT / HEAL      — quick picknsave actions",
        "  PROSTITUTE               — visit the ladies",
        "  GANGWAR / WAR            — attack the Squidies",
        "  FINAL                    — the final assault",
        "  SAY <msg>                — chat in the room",
        "  REST / WAKE              — recovery",
        "  STEALTH / SNEAK          — hide in the shadows",
        "  MAP                      — sector grid map",
        "  HELP / H / ?             — this screen",
        "",
        "── CLASS ABILITIES ──",
        "  STREET SAMURAI: BLADE, ONI_STRIKE, ZANSETSU, MIRAGE, WHIRLWIND, OMNISLASH",
        "  NETRUNNER:     HACK, OVERLOAD, SYNAPSE_BURN, BLACKOUT, ZERO_DAY",
        "  TRICKSTER:     STAB, SHADOW_STEP, BACKSTAB, CONFOUND, GRAND_MYSTERY",
    ]
    return "\n".join(cmds)


def use_item_cmd(player, args):
    """USE anything: drugs or a weapon type."""
    item = args.split()[0].lower()
    if item in gamedata.DRUGS:
        return use_drug_cmd(player, item)
    if item in ("medkit", "bandage"):
        if player.money < 200:
            return "You need 200 credits for a medkit."
        player.money -= 200
        player.hp = min(player.hp_max, player.hp + 30)
        player.save(update_fields=["money", "hp"])
        return "You patch your wounds with the medkit. +30 HP."
    return f"No way to use {item}. Try a drug name."


def drug_prices_cmd(player):
    lines = ["── STREET PRICES ──"]
    prices = player.drug_prices or {}
    for drug, base in gamedata.DRUGS.items():
        cur = prices.get(drug, base.get("base_price", 0))
        lines.append(f"  {drug.replace('_', ' ').title()}: {cur} cr")
    return "\n".join(lines)


def picknsave_menu_cmd(player):
    return ("── PICK N' SAVE ──\n"
            "  5000 cr — BUY ID         (protected from police checks)\n"
            "  10000 cr — RECRUIT       (+1 gang member)\n"
            "  1000 cr — HEAL           (+50 HP)\n"
            "  500 cr — BUY FOOD        (morale)\n"
            "Use: ID, RECRUIT, HEAL or PICKNSAVE for this menu.")


def prostitute_menu_cmd(player):
    services = gamedata.PROSTITUTE_CONFIG.get("services", {})
    lines = ["── PROSTITUTES ──"]
    for key, cfg in services.items():
        lines.append(f"  {cfg['cost']} cr — {key.replace('_', ' ').title()}")
    lines.append("Use: PROSTITUTE <service name>")
    return "\n".join(lines)


def npc_talk_cmd(player, topic):
    """Talk to an NPC in the room on a given topic (gangwar evolving dialogues)."""
    room = player.location
    npc = NPC.objects.filter(location=room, hp__gt=0).first()
    if not npc:
        return "There is no one here to talk to."
    if npc.id not in gamedata.NPC_DIALOGUES:
        return f"{npc.name} grunts and gives you nothing. Try FIGHT instead."
    npc_dlg = gamedata.NPC_DIALOGUES[npc.id]
    topic = (topic or "greeting").lower()
    if topic == "greeting":
        greetings = npc_dlg.get("greetings", ["Hello."])
        return f"{npc.name}: {random.choice(greetings)}"
    topics = npc_dlg.get("topics", {})
    if topic not in topics:
        available = ", ".join(topics.keys()) or "greeting"
        return f"{npc.name} doesn't discuss that. Topics: {available}"
    resp_pool = topics[topic].get("responses", [])
    if not resp_pool:
        return f"{npc.name} has nothing to say about that."
    chosen = random.choice(resp_pool)
    cost = chosen.get("cost", 0)
    if cost and player.money < cost:
        return f"{npc.name}: 'Pay up {cost} credits and we'll talk.'"
    # Apply effect flags
    effect = chosen.get("effect")
    if effect == "has_info":
        flags = dict(player.flags or {})
        flags["has_info"] = True
        player.flags = flags
        player.save(update_fields=["flags"])
    return f"{npc.name}: {chosen.get('text', '...')}"
# ═══════════════════════════════════════════════════════════════════════════════
# Bot AI — bots that mimic users
# ═══════════════════════════════════════════════════════════════════════════════
_BOT_NAMES = [
    "NeonShade", "Wraith", "Circuitbreaker", "Synthrunner", "Dataphantom",
    "Voltstriker", "ZeroCool", "RogueAI", "Neural Jack", "Cyber Witch",
    "Binary Storm", "Echoprotocol", "Voidwalker", "Lasermonk", "Novablade",
    "Cipherpunk", "Jade Spirit", "Nexus Flame", "Prism Hack", "Rift Walker",
    "Viper Code", "Blitz", "Frost Byte", "Grim Access", "Ember Sync",
]

_BOT_PERSONALITIES = [
    ("neutral", 50, 50), ("smooth", 40, 60), ("street", 60, 40),
    ("flashy", 30, 70), ("cold", 70, 30), ("religious_pimp", 50, 50),
]

_BOT_GANGWAR_CHAT = {
    "smooth": [
        "Yo choom, I got the purest rock this side of the grid.",
        "Need a hookup? Prices are fire today.",
        "Cop a sack, you won't regret it.",
    ],
    "street": [
        "Watch your back out here, these blocks ain't safe.",
        "Squidies patrol the east sector. Keep your gun ready.",
        "I've seen cops staking out yesterday's corner.",
    ],
    "flashy": [
        "Check the chrome — I'm stacked!",
        "Looted a ghoul last night, wanna split the haul?",
        "Heard about a big score in the undercity.",
    ],
    "religious_pimp": [
        "Praise the Supplier — blessed be the game.",
        "The Lord giveth and the market taketh away.",
        "Blessings on your money, and your soul.",
    ],
    "cold": [
        "The grid is quiet tonight. Suit yourself.",
        "Don't get sloppy out here.",
        "I've seen men die for less.",
    ],
    "neutral": [
        "Market's fluctuating; buy low if you're smart.",
        "I'm watching the corner. Getting a pulse on the action.",
        "You look like someone with credits to spend.",
    ],
}


def create_bot(player_state_cls=None, count=12, reset=False, wipe_users=False):
    """Programmatically create AI bot players (mirrors legacy create_bots)."""
    from django.contrib.auth.models import User
    used = set(User.objects.filter(username__in=_BOT_NAMES).values_list("username", flat=True))
    if reset:
        Player.objects.filter(is_bot=True).update(online=False)
    created = 0
    for i in range(count):
        if len(used) >= len(_BOT_NAMES):
            name = f"Bot{i}"
        else:
            name = random.choice([n for n in _BOT_NAMES if n not in used])
        used.add(name)
        race = random.choice(list(RACE_BASE_STATS.keys()))
        game_class = random.choice(list(CLASS_MOVES.keys()))
        persona, aggr, social = random.choice(_BOT_PERSONALITIES)
        lvl = random.randint(1, 8)
        user, _ = User.objects.get_or_create(username=name, defaults={"password": "botpass"})
        room = Room.objects.exclude(safe_zone=True).first() or \
                Room.objects.filter(id=HUB_ROOM_ID).first()
        if Player.objects.filter(user=user).exists():
            continue
        bot = Player.objects.create(
            user=user, location=room, race=race, game_class=game_class,
            lvl=lvl, online=True, is_bot=True, bot_aggression=aggr, bot_social=social,
            chat_personality=persona, money=random.randint(500, 5000),
            members=random.randint(1, 12), gang_name=f"{name}'s Crew",
            day=1, max_steps=7, steps=0, current_score=random.randint(50, 500),
            lives=3, hp=100, hp_max=100, mana=50, mana_max=50,
            attack=10 + lvl, defense=5 + lvl,
            weapons=dict(DEFAULT_WEAPONS), drugs=dict(DEFAULT_DRUGS),
            drug_prices=_default_drug_prices(), flags=dict(DEFAULT_FLAGS),
            current_location="hub",
        )
        bot.weapons["pistol"] = random.randint(0, 1)
        bot.weapons["bullets"] = random.randint(30, 300)
        bot.weapons["knife"] = random.randint(0, 2)
        created += 1
    return created


def process_bot_ai(bot):
    """Run one AI tick for a bot. Bots roam, trade drugs, chat, and fight."""
    if not bot.is_bot or not bot.online:
        return ""
    room = bot.location
    if not room:
        return ""

    norm_persona = (bot.chat_personality or "neutral")
    lines = _BOT_GANGWAR_CHAT.get(norm_persona, _BOT_GANGWAR_CHAT["neutral"])

    # Occasionally chat if other players/NPCs are present (mimics a user).
    others = Player.objects.filter(location=room, online=True).exclude(id=bot.id)
    if others.exists() and random.random() < 0.25:
        ChatMessage.objects.create(sender=bot, room=room, message=random.choice(lines))
        return ""

    # Occasionally trade drugs on the market (buy low regex, sell high).
    if random.random() < 0.2:
        prices = bot.drug_prices or {}
        best = min(gamedata.DRUGS.keys(), key=lambda d: prices.get(d, 9999))
        if prices.get(best, 0) and (bot.weapons or {}).get("bullets", 0) > 50:
            drugs_give(bot, best, 1)
            bot.save(update_fields=["drugs"])
        return ""

    # Fight an NPC in the room (mimics user combat + leveling).
    npc = NPC.objects.filter(location=room, hp__gt=0).first()
    if npc and not room.safe_zone and random.random() < 0.35:
        attack_target(bot, npc.name, auto=True)
        return ""

    # Rest when hurt.
    if bot.hp < bot.hp_max * 0.4:
        bot.resting = True
        bot.rest_started_at = timezone.now()
        bot.hp = min(bot.hp_max, bot.hp + 5)
        bot.save(update_fields=["resting", "rest_started_at", "hp"])
        return ""

    # Use a drug if they have one and it heals.
    drugs = bot.drugs or {}
    if random.random() < 0.3:
        for drug, qty in list(drugs.items()):
            if qty > 0 and gamedata.DRUG_EFFECTS.get(drug, {}).get("heal_amount"):
                use_drug_cmd(bot, drug)
                break

    # Wander (move to a random exit), like users exploring.
    if room.exits:
        direction = random.choice(list(room.exits.keys()))
        move_player_cmd(bot, direction)
    return ""


def get_poll_data(player):
    """Return the JSON payload for the polling API (chat, NPCs, players)."""
    # Process bot AI for bots in the room (limited cadence).
    if random.random() < 0.5:
        for bot in Player.objects.filter(is_bot=True, online=True, location=player.location):
            process_bot_ai(bot)

    cutoff = timezone.now() - timedelta(seconds=60)
    msgs = ChatMessage.objects.filter(
        Q(room=player.location) | Q(room=None), timestamp__gt=cutoff
    ).order_by("timestamp")[:60]
    chat = [{"player": m.sender.user.username if m.sender else "System",
              "message": m.message, "world": (m.room is None),
              "is_bot": bool(m.sender and m.sender.is_bot)} for m in msgs]

    npcs = [{"id": n.id, "name": n.name, "hp": n.hp, "hp_max": n.hp_max,
             "lvl": n.lvl, "type": n.npc_type} for n in
            NPC.objects.filter(location=player.location, hp__gt=0)]

    players = [{"name": p.user.username, "lvl": p.lvl, "is_bot": p.is_bot} for p in
               Player.objects.filter(location=player.location, online=True)
               .exclude(id=player.id)]

    notification = player.notification
    player.notification = ""
    player.save(update_fields=["notification"])

    return {
        "status": get_status_str(player),
        "chat": chat,
        "npcs": npcs,
        "players": players,
        "notification": notification,
        "upload": None,
    }


def get_map_data(player):
    """Return a light map of rooms keyed by zone (for the web client)."""
    rooms = Room.objects.values("id", "name", "zone", "safe_zone", "map_x", "map_y")
    result = []
    for r in rooms:
        result.append({
            "id": r["id"], "name": r["name"], "zone": r["zone"],
            "safe": r["safe_zone"], "x": r["map_x"], "y": r["map_y"],
            "current": (player.location_id == r["id"]),
        })
    return result
# ═══════════════════════════════════════════════════════════════════════════════
# Resting / auto-combat ticks & high-score persistence
# ═══════════════════════════════════════════════════════════════════════════════
def process_resting(player):
    """Regenerate HP while resting (called on poll)."""
    if player.resting:
        start = player.rest_started_at
        if start:
            player.hp = min(player.hp_max, player.hp + 3)
            player.save(update_fields=["hp"])
            return f"[SYSTEM] You rest and recover. HP: {player.hp}/{player.hp_max}"
    return ""


def process_combat_tick(player):
    """Auto-combat tick for players locked in PvP (called on poll)."""
    if player.auto_attack and player.last_combat_player:
        target = player.last_combat_player
        if target.hp > 0 and target.online:
            return attack_target(player, target.user.username, auto=True)
        player.auto_attack = False
        player.last_combat_player = None
        player.save(update_fields=["auto_attack", "last_combat_player"])
    elif player.auto_attack and player.last_combat_npc:
        npc = player.last_combat_npc
        if npc.hp > 0:
            return attack_target(player, npc.name, auto=True)
        player.auto_attack = False
        player.last_combat_npc = None
        player.save(update_fields=["auto_attack", "last_combat_npc"])
    return ""


def save_high_score(player):
    """Record the player's score to the persistent leaderboard."""
    path = os.path.join(str(gamedata.MODEL_PATH), "high_scores.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            scores = json.load(f)
    except Exception:
        scores = []
    entry = {
        "player_name": player.user.username,
        "gang_name": player.gang_name,
        "score": player.current_score,
        "money_earned": player.money,
        "days_survived": player.day,
        "gang_wars_won": int(player.squids < 25),
        "fights_won": 0,
        "date_achieved": timezone.now().strftime("%Y-%m-%d"),
    }
    scores.append(entry)
    try:
        scores.sort(key=lambda s: s.get("score", 0), reverse=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scores[:50], f, indent=2)
    except Exception:
        pass
    return entry
