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
M03|Plumbing|Flush a toilet in any apartment
M04|Three Reels|Spin in the 1A laundry
M05|Feedback|Shoot the speaker by the 1A TV
M06|Twenty One|Play cards in the 1A bedroom
M07|Crystal Ball|Buy a forecast in 1A
M08|Burst Pipe|Get upstairs / Power cuts out|weather
M09|On the Roof|Rain in the courtyard|weather
M10|Top Shelf|New shelves in all four homes
M11|Remodel|New rugs cover the cracks|terrain
M12|Swap Meet|Trade in the 1A bathroom
M13|Last Call|Unsteady aim and movement|legs
M14|Maintenance|Crouch past the robot in 1A
M15|Cardio|Run on the treadmill in 1A
M16|High Noon|Shoot the target on the signal
M17|Crossfire|Your bullets hurt friends
M18|Coin Toss|Win or lose 100 every 10s|wallet
M19|Wet Floors|Crouch to stop sliding|legs
M20|Silversmith|Forge armor with 4 ingots
M21|Desert Heat|Keep away from the cacti|terrain
M22|Two Dice|Roll on the 1A patio
M23|House Party|Balloons in the apartments
M24|Lucky Case|Pay for a mystery trade in 1A
M25|Standing Room|The crowd blocks your view|sight
M26|Overclock|Buy a speed boost in 1A
M27|Collectors Club|Find the album in the 1A bath
M28|Turnstiles|Crouch under closed gates|gates
B01|Pogo|Jump to travel|legs
B02|Empty Fridge|Refill food and water in 1A
B03|Broke|Zero points this wave|wallet
B04|Broken Pane|Watch the 1A bathroom window
B05|Cross Street|Go prone before the taxi stops|evade
B06|Watch Your Step|Jump over the mines|terrain
B07|Lights Out|Vision cuts out in bursts|sight
B08|Hair Trigger|Never shoot the bomb in 1A
B09|Twister|Stay clear of teammates|evade
B10|Whiteout|Snow cuts visibility|weather
B11|Thermostat|Keep 1A between 8 and 32 C
B12|Express|Clear the rails on the bell
B13|Bad Plumbing|Back away from the green shed
B14|Last Strike|Use the red seal in 1A in 16s|boss
B15|Surge|Go upstairs within 20s|evade
C01|Visitors|Dodge the green bolts|evade
C02|Flashover|Enter a blue ring or leave 1A|evade
C03|Road Work|Crouch under the striped bars|gates
C04|Wrong Address|You will teleport into 1A|evade
C05|Event Horizon|Fight the pull of the vortex|evade
C06|Red Moon|Worse odds for 2 rounds
C07|Fault Line|Jump over glowing cracks|terrain
C08|Decaf|Juggernog keeps wearing off
C09|Closing In|Turn a corner to lose the wall|evade
C10|Night Patrol|Avoid the patrol in 1A|evade
C11|Heavy Boots|Movement at 60 percent|legs
C12|Rent Due|Pay rent in 1A from next round|wallet
C13|Low Clouds|Avoid the creatures in the mist|weather
C14|Toll Booth|Pay or crawl under the arm|gates
X01|Grid Failure|Electronic shops are offline|sight
X02|Boiler Room|Dodge steam and kill the guard|boss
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
    def artwork(self):
        return "nb_roll_" + self.key.lower()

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
            f'{row.weight}, {once}, "{row.group}", "{row.title}", "{row.artwork}" );'
        )
    return "\n".join([*lines, "    return book.cards;", "}"]) + "\n"
