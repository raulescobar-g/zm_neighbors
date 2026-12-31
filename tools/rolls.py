"""Single catalog for the endless apartment game, script linker and reference tests.

The codes are stable across balance changes. Group letters are only used in
the source and the playtest notes. Players see short names and instructions.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import re

# key, title, on-screen action, optional conflict group.
# The draw code will never select two entries from a group in the same spin.
ROWS = """
M01|Light Switch|Day and night trade places|sight
M02|All Clear|Business as usual
M03|Plumbing|The toilets now flush
M04|Three Reels|Play the slots in the laundry
M05|Feedback|Shoot the noisy speaker
M06|Twenty One|Play cards in the bedroom
M07|Crystal Ball|Buy a forecast in 1A
M08|Burst Pipe|High water and lost power|weather
M09|On the Roof|Rain is here|weather
M10|Top Shelf|Watch the higher shelves
M11|Remodel|New look for the lounge|terrain
M12|Swap Meet|Trade the gun in your hands
M13|Last Call|Unsteady aim and movement|legs
M14|Maintenance|Look out for the worker
M15|Cardio|Train for permanent speed
M16|High Noon|Find the target before it fires
M17|Crossfire|Your bullets hurt friends
M18|Coin Toss|Your balance can swing|wallet
M19|Wet Floors|Slide through the turn|legs
M20|Silversmith|Make armor in the garage
M21|Desert Heat|Mind the cacti|terrain
M22|Two Dice|Roll on the patio
M23|House Party|Balloons for everyone
M24|Lucky Case|Pay for a mystery trade in 1A
M25|Standing Room|The crowd blocks your view|sight
M26|Overclock|Turbo shots have a cost
M27|Collectors Club|Buy packs and fill the album
M28|Turnstiles|Crouch past closed gates|gates
B01|Pogo|Jump to travel|legs
B02|Empty Fridge|Eat and drink in 1A or go down
B03|Broke|Zero points this wave|wallet
B04|Broken Pane|Extra enemies in the lounge
B05|Cross Street|Go prone when the shots start|evade
B06|Watch Your Step|Jump over flashing mines|terrain
B07|Lights Out|Vision cuts out in bursts|sight
B08|Hair Trigger|Do not hit the bomb in 1A
B09|Twister|Avoid player collisions|evade
B10|Whiteout|Snow cuts visibility|weather
B11|Thermostat|Adjust the temperature in 1A
B12|Express|Clear the rails on the bell
B13|Bad Plumbing|Keep clear of the moving shed
B14|Last Strike|Break the seal or lose health|boss
B15|Surge|Reach the upper gallery|evade
C01|Visitors|Dodge the green bolts|evade
C02|Flashover|Move to the safe rings|evade
C03|Road Work|Cross the striped barriers low|gates
C04|Wrong Address|You will be moved at intervals|evade
C05|Event Horizon|Fight the pull of the vortex|evade
C06|Red Moon|The odds turn against you
C07|Fault Line|Avoid glowing fissures|terrain
C08|Decaf|Juggernog keeps wearing off
C09|Closing In|Avoid the pursuing wall|evade
C10|Night Patrol|Avoid the wandering warden|evade
C11|Heavy Boots|Run speed reduced|legs
C12|Rent Due|Pay the collector in 1A|wallet
C13|Low Clouds|Avoid the creatures in the mist|weather
C14|Toll Booth|Pay to cross or use the gap|gates
X01|Grid Failure|Electronic shops are offline|sight
X02|Boiler Room|Defeat the boiler guard|boss
"""

ONCE = frozenset("""
M03 M04 M06 M07 M09 M10 M11 M12 M14 M15 M16 M20 M21 M22 M23 M24 M26 M27 M28
B02 B04 B11 B12 B13 C12 C14
""".split())
# Ticket counts per still-eligible entry. No official probability table exists.
RARE = frozenset("M08 M16 M26 B08 B09 B15 C05 C06 C10".split())
LEGENDARY = frozenset("B14 X02".split())


@dataclass(frozen=True)
class Roll:
    key: str
    title: str
    tip: str
    group: str = ""

    @property
    def tier(self):
        return 1 if self.key[0] == "M" else 2

    @property
    def weight(self):
        return 1 if self.key in LEGENDARY else 3 if self.key in RARE else 8


DECK = tuple(Roll(*row.split("|")) for row in ROWS.strip().splitlines())


def script():
    """Expand trusted metadata into literal calls. No map-time file reads."""
    keys = {row.key for row in DECK}
    if len(keys) != len(DECK) or Counter(k[0] for k in keys) != dict(M=28, B=15, C=14, X=2):
        raise ValueError("Incomplete or duplicate event catalog")
    if (ONCE | RARE | LEGENDARY) - keys or RARE & LEGENDARY:
        raise ValueError("Unknown key or ambiguous rarity")
    lines = ["function nb_catalog()", "{", "    book = SpawnStruct();", "    book.cards = [];"]
    for row in DECK:
        if not re.fullmatch(r"[MBCX]\d{2}", row.key) or any(
            not re.fullmatch(r"[a-zA-Z0-9 /+.-]*", field) for field in (row.title, row.tip, row.group)
        ) or not (0 < len(row.title) <= 20 and 0 < len(row.tip) <= 37):
            raise ValueError(f"Invalid HUD entry for {row.key}")
        once = "true" if row.key in ONCE else "false"
        lines.append(
            f'    nb_card( book, "{row.key}", "{row.key[0]}", {int(row.key[1:])}, {row.tier}, '
            f'{row.weight}, {once}, "{row.group}", "{row.title}", "{row.tip}" );'
        )
    return "\n".join([*lines, "    return book.cards;", "}"]) + "\n"
