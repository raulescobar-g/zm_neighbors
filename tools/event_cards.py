"""Runtime inventory of the pre-rendered event HUD images.

The optional authoring programs need a renderer and a font. Consuming their
outputs during a normal staging pass needs only the Python standard library.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

if __package__:
    from . import rolls
else:
    import rolls

ART = Path(__file__).resolve().parents[1] / "art" / "rolls"
METERS = {"nb_stat_food": "Food", "nb_stat_water": "Water", "nb_stat_heat": "Temp °C"}
CARDS = {row.artwork: row for row in rolls.DECK}
# One second of motion plus two settling frames at the 20 Hz script rate.
# All panels have the same backing and differ only inside the spinning wheel.
SPIN = tuple(f"nb_spin_{i:02}" for i in range(22))
# The labels are static. BO3 draws the three live totals on independent
# numeric elements, so an animated payout never grows the string table.
SCORES = {
    "nb_read_slots": ("PAIR 400      TRIPLE 1500      777 10000",),
    "nb_read_run": ("LEVEL", "DONE %", "SPEED +%"),
    "nb_read_blackjack": ("YOU", "GOAL", "DEALER"),
    "nb_read_paid": ("YOU", "PAID", "DEALER"),
    "nb_read_dice": ("DIE", "POINT", "DIE"),
    "nb_read_win": ("DIE", "WIN  +1500", "DIE"),
    "nb_read_lost": ("DIE", "LOST", "DIE"),
    **{"nb_read_" + grade.lower(): (grade + " PACK", "PAID", "ALBUM")
       for grade in ("COMMON", "UNCOMMON", "RARE", "EPIC", "GRAIL")},
}
# The full-screen passes have the same material format as the cards.
# Their alpha falloff leaves more contrast at the sight than at the edges.
LENSES = ("nb_lens_night", "nb_lens_eclipse", "nb_lens_mist", "nb_lens_frost", "nb_lens_rush")
MATERIALS = (*CARDS, *METERS, *SPIN, *SCORES, *LENSES)


def spinner_script():
    lines = ["function nb_spin_frames()", "{", "    frames = [];"]
    lines.extend(f'    frames[{i}] = "{name}";' for i, name in enumerate(SPIN))
    return "\n".join([*lines, "    return frames;", "}"]) + "\n"


def image_name(name):
    return "nb_i_" + name[3:]


def fingerprint(name, payload):
    row = CARDS.get(name)
    data = (row.title, row.tip, row.tier, row.weight) if row else METERS.get(name, SCORES.get(name, name))
    digest = hashlib.sha256(json.dumps(data, ensure_ascii=True).encode("ascii"))
    digest.update(payload)
    return digest.hexdigest()


def textures():
    """Catch stale printed instructions and stale rarity colors before linking."""
    expected = json.loads((ART / "manifest.json").read_text(encoding="ascii"))
    if not isinstance(expected, dict) or set(expected) != set(MATERIALS):
        raise ValueError("Incomplete event artwork. Rebuild the roll cards.")
    for name in MATERIALS:
        data = (ART / (name + ".tif")).read_bytes()
        if fingerprint(name, data) != expected[name]:
            raise ValueError(f"{name}: artwork or gameplay text changed. Rebuild the roll cards.")
        yield name, data
