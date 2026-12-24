# Gang War: Blood in the Streets #

## Game Overview

Gang War is a brutal text-based role-playing game set in a dystopian urban wasteland where you build and command a criminal empire through drug trafficking, violent gang warfare, and ruthless street survival. As a rising gang leader, you'll navigate treacherous streets filled with rival gangs, corrupt police, and deadly encounters.

Start with nothing but a pistol and $1000, then expand your criminal operations by dealing drugs, recruiting violent thugs, and eliminating competition through bloody combat. The city streets run red with blood as you fight for dominance.

## How to Play

### Getting Started
1. Launch the game and create a new character
2. Choose your player name and gang name
3. Begin in the city with $1000, a pistol, 10 bullets, and basic equipment

### Core Gameplay Loop
- **Explore Locations**: Move between different areas of the city
- **Deal Drugs**: Buy low, sell high, and expand your criminal network
- **Recruit Members**: Grow your gang through successful operations and intimidation
- **Combat**: Fight rival gangs, police, and other threats in turn-based battles
- **Manage Resources**: Balance money, weapons, health, and gang morale
- **Wander Streets**: Encounter random events, police chases, and opportunities

### Locations
- **City Hub**: Central navigation point with daily drug price alerts
- **Crackhouse**: Buy/sell drugs and engage in risky encounters
- **Gun Shack**: Purchase weapons, ammunition, and upgrades
- **Bank**: Deposit money for interest or manage savings
- **Bar**: Gather information and meet shady contacts
- **Alleyway**: Explore dark alleys with multiple interconnected rooms for hidden opportunities and dangers
- **Pick n' Save**: Buy supplies, fake IDs, information, and recruit new members
- **Prostitutes**: Get services, reduce stress, and recruit new gang members

### Combat System
Fight using various weapons in turn-based MUD-style combat with detailed battle descriptions:
- **Pistols and Bullets**: Basic firearms with automatic upgrade options
- **AR-15**: Assault rifle for high damage
- **Ghost Guns**: Untraceable weapons with jamming risk
- **Grenades**: Area damage explosives
- **Missile Launchers**: Massive destructive power
- **Vampire Bats**: Melee weapon with multi-strike capability
- **Knives**: Fast multi-stab attacks
- **Special Weapons**: Sword, axe, golden gun, poison blowgun (dropped by NPCs)
- **Special Ammunition**: Exploding bullets and hollow point bullets for enhanced damage
- **Body Armor**: Various vests for damage reduction
- **Gang Members**: Your recruited members fight alongside you
- **Drug Usage**: Use drugs during combat for various effects

Enemies include police, rival gang members, NPCs, and the deadly Squidies gang. Combat features collateral damage where gang members can die, and detailed grim descriptions of violence.

### Winning the Game
Build your gang to 10+ members, gather intelligence, and launch a final assault on the Squidies' headquarters. Survive long enough to become the ultimate gang lord of the city.

### Losing the Game
Die in combat, get arrested, or run out of lives. The streets are unforgiving.

## Technical Requirements
- Python 3.8+
- Django 4.2 (web client + game backend)
- Any modern web browser (JavaScript enabled) — or a plain telnet/MUD client

## Installation & Running

### Local Development
1. Install dependencies: `pip install -r requirements.txt`
2. Set up the database and world: `python manage.py migrate && python manage.py init_game`
3. (Optional) Pre-spawn AI bots: `python manage.py create_bots`
4. Run the servers:
   - **Web client**: `python manage.py runserver 127.0.0.1:8000`
   - **Telnet MUD server**: `python manage.py start_mud_server --port 4000`
5. Play at `http://localhost:8000` in a browser, or `telnet localhost 4000` in a terminal/MUD client. Both connect to the same shared world.

### Bot System Management
- `python manage.py create_bots [--count N]` — spawn AI bots that mimic users (wander, chat, trade, fight)
- `python manage.py process_bots` — run one bot AI tick manually
- `python manage.py clean_world` — reset stale sessions/players
- `python manage.py start_mud_server` — starts with a built-in bot loop so bots roam automatically while the server runs

### Chat System
Chat is room-based: you only see messages from players and bots in the same location.
The web client polls for updates; telnet clients receive output inline.

## Features
- **Dynamic Economy**: Fluctuating drug prices with daily market alerts and busts/flooded markets
- **Real-time Multiplayer Chat**: Location-based chat system where you only see messages from players/bots in the same room
- **PVP Framework**: Player vs player challenge system
- **High Score Tracking**: Persistent leaderboard with money earned, days survived, and achievements
- **Extensive Combat System**: Multiple weapons, special ammo, body armor, and tactical combat
- **NPC Interactions**: Talk to, trade with, and fight non-player characters with unique loot drops
- **Alleyway Exploration**: Multi-room dungeon-like exploration with hidden treasures and traps
- **Gang Management**: Recruit and manage gang members who participate in combat
- **Banking System**: Deposit money for interest and manage savings accounts
- **Fake ID System**: Protection from police encounters and enhanced street operations
- **Information Gathering**: Intelligence system for police awareness and strategic advantages
- **Drug Usage in Combat**: Various drugs provide different combat effects
- **Day/Night Cycle**: Time progression with step limits and daily price fluctuations
- **Random Encounters**: Police chases, baby momma incidents, gang fights, and Squidie hit squads
- **Collateral Damage**: Realistic combat where gang members can die in battle
- **Bot AI System**: Intelligent bots that wander streets, use drugs, trade with players, and only chat when in the same room

## Bot System

### Room-Based Bot AI
Bots only appear in wandering/street rooms (entrance, dead_end, side_street, dumpster, underground areas, rooftops, industrial zones, etc.). They are NOT in city-specific locations like bar, bank, crackhouse, or gun shack.

### Dynamic Chat Visibility
Chat messages are room-filtered:
- Player messages: Always visible
- System messages: Always visible (/who, /top)
- Bot messages: Only visible when bot is in the same room as player

### Bot Behaviors
- **Wandering**: Bots move randomly through 60+ allowed rooms (20% chance per tick)
- **Drug Usage**: Bots occasionally use drugs they're carrying (30% chance), applying heal/damage effects
- **Trading**: Bots buy/sell drugs on the market and can initiate trades with nearby players
- **Combat**: Bots challenge players in their territory with turf warnings
- **Death**: Bots that die from drug damage drop their inventory and respawn elsewhere

### Bot Chat Features
- Trading announcements: "Secured a batch of {drug}" or "Unloaded some weight of {drug}"
- Turf challenges: "Yo {player}, this is MY turf! Get out or get smoked!"
- Trade offers: "Hey {player}, I got {qty} {drug} for ${price}. Type '/trade {bot_name}' to buy!"
- Drug usage messages: Shows effect results when player is in same room

## Content Warning
This game contains extreme violence, gore, drug use, criminal activity, and mature themes. All depictions are fictional and for entertainment purposes only.

---

*Built with Django (web) + asyncio telnet MUD server. All rights reserved.*

Here is a clean, well-organized Markdown section ready to copy and paste into a README.md or documentation file.
markdown
---

## 👨‍💻 Author & Support

Created and maintained by **[darkwork.io](https://darkwork.io)**  
📧 **Support:** [support@darkwork.io](mailto:support@darkwork.io)

### 💖 Support the Project

If you find this project helpful, consider supporting its ongoing development and maintenance via crypto:

| Asset | Network | Public Address |
| :--- | :--- | :--- |
| **Bitcoin (BTC)** | Bitcoin | `bc1qfv69rux98r7u3sr786j2qpsenmkskvkf58ynkk` |
| **Ethereum (ETH)** | Ethereum (ERC-20) | `0xD1A6b95958dE597c2D9478A3b4212adF0789BF81` |
| **Solana (SOL)** | Solana | `4sAaizpXmFS4yedakv7mLN1Z2myGh2CWnes3YJBhF1Hb` |
| **Litecoin (LTC)** | Litecoin | `ltc1qcx3xsrpxqm7q7gpkxhxhtaeqgdqpmq0jdrw7vh` |
| **Stellar (XLM)** | Stellar | `GCVYEJ7GC7LZZ2EBZL5DXWCLTZPTXX7YEUXLS36YGE6BA37R5BHRI2XG` |
Use code with caution.

What makes this layout work well:

• Copy-friendly addresses: Wrapping the wallet strings in backticks (`) prevents accidental formatting issues and makes them stand out clearly on GitHub, GitLab, and most Markdown viewers.
• Scannable table: Aligning the ticker, network, and address prevents users from sending funds on the wrong chain.
• Clickable links: Turns darkwork.io and support@darkwork.io into functional web and mailto: links.
Would you like to adjust the layout style (such as a compact bullet list or collapsible dropdown instead of a table), or add QR code badges for any of these addresses?
