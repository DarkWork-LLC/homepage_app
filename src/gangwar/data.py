"""
Gangwar game-data loader.

This module is the bridge between gangwar's JSON game data (drug catalogues,
weapon prices, battle descriptions, NPC data, etc.) and the Django MUD stack.
It loads the JSON files from ``model/`` once and caches them so services and
views can reference the gangwar content without re-reading disk.
"""
import json
import os
from pathlib import Path

_BASE = Path(__file__).resolve().parent.parent
MODEL_DIR = _BASE / "model"


def _load(filename, default=None):
    path = MODEL_DIR / filename
    try:
        if path.exists():
            text = path.read_text(encoding="utf-8").strip()
            if text:
                return json.loads(text)
        return default if default is not None else {}
    except Exception:
        return default if default is not None else {}


# ── Gangwar game data (content preserved exactly) ─────────────────────────────

WEAPON_PRICES = _load("weapon_prices.json", {})
DRUG_CONFIG = _load("drug_config.json", {})
DRUGS = DRUG_CONFIG.get("drugs", {})
DRUG_EFFECTS = DRUG_CONFIG.get("drug_effects", {})

COMBAT_CONFIG = _load("combat_config.json", {})
BATTLE_DESCRIPTIONS = _load("battle_descriptions.json", {})
WEAPON_KILL_MESSAGES = _load("weapon_kill_messages.json", {})

ROOMS = _load("rooms.json", {})
ROOMS_CONFIG = _load("rooms_config.json", {})
ROOMS_CONFIG_ROOMS = ROOMS_CONFIG.get("rooms", {})

NPCS = _load("npcs.json", {})
NPC_DIALOGUES = _load("npc_dialogues.json", {})
NPC_EVOLUTION_CONFIG = _load("npc_evolution_config.json", {})

WANDERING_CONFIG = _load("wandering_config.json", {})
WANDER_EVENTS = _load("wander_events.json", {})
WANDER_MESSAGES = WANDER_EVENTS.get("wander_messages", [])

GLOBAL_MARKET = _load("global_market.json", {})
CURRENT_DRUG_PRICES = _load("current_drug_prices.json", {})

SHOP_CONFIG = _load("shop_config.json", {})
PROSTITUTE_CONFIG = _load("prostitute_config.json", {})
HIGHSCORE_CONFIG = _load("highscore_config.json", {})
PLAYER_STATE = _load("player_state.json", {})
GAME_CONFIG = _load("game_config.json", {})

# Alias kept for backwards-compatible access from services.
MODEL_PATH = MODEL_DIR
