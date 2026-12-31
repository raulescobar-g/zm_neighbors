"""Shared material assignments for generated event meshes.

The event builders use one palette in OBJ space. At conversion, partition
triangles by finish, keeping bodywork lit independently of signal lamps.
Bespoke effect maps use their own shaders and never enter this path.
"""

from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path

if __package__:
    from .event_mesh import COLORS
else:
    from event_mesh import COLORS

ART = Path(__file__).resolve().parents[1] / "art" / "events"
COLOR = "nb_event_color"
NORMAL = "nb_event_normal"
WINDOW = "nb_event_window"
CONTACT = "nb_event_contact"


@lru_cache(maxsize=1)
def atlas():
    return (ART / (COLOR + ".tif")).read_bytes()


def normal_map():
    return (ART / (NORMAL + ".tif")).read_bytes()


# Match the lacquer, fabric and timber already used by the static furniture.
# The impact surface and highlight width are separate in the native material.
FINISHES = {
    "alloy": ("metal", (5.8, 10.2)),
    "brass": ("metal", (6.6, 11)),
    "lacquer": ("plastic", (3.2, 7.3)),
    "rubber": ("rubber", (0.4, 2.7)),
    "timber": ("wood", (2.6, 5.5)),
    "fabric": ("cloth", (0.3, 2.2)),
    "aggregate": ("rock", (0.8, 3)),
    "leaf": ("foliage", (1, 3.4)),
    "lamp": ("glass", (7.2, 11.6)),
    "glazing": ("glass", (8, 12)),
}

LIGHTS = {
    "nb_mine_on": ("red", "orange"),
    "nb_bomb": ("red",),
    "nb_cab": ("white", "red", "orange"),
    "nb_streetcar": ("white", "orange"),
    "nb_track": ("orange",),
    "nb_c_dish": ("lime", "ice"),
    "nb_c_bolt": ("white", "lime", "mint"),
    "nb_c_refuge": ("blue", "cyan", "white"),
    "nb_c_refuge_bedroom": ("blue", "cyan", "white"),
    "nb_c_refuge_hall": ("blue", "cyan", "white"),
    "nb_c_steam": ("orange", "sun", "white"),
    "nb_c_stripes": ("sun",),
    "nb_c_warden": ("red", "cream", "white", "sun"),
    "nb_c_cell": ("red",),
    "nb_c_mist": ("ice", "foam", "mint"),
    "nb_c_collector": ("lime",),
    "nb_c_turnstile": ("lime", "cyan"),
    "nb_c_boiler": ("red", "orange"),
    "nb_jukebox": ("sun", "red", "peach", "cyan", "white"),
}
INDICATORS = ("sun", "cyan", "ice", "lime")
SPECTATORS = {"nb_m_crowd", "nb_m_waver", "nb_m_fan"}


def _kind(name, tint, spec):
    if spec.get("emission") and tint in LIGHTS.get(name, INDICATORS):
        return "lamp"
    if name in SPECTATORS:
        if tint == "violet":
            return "glazing"
        if tint in {"navy", "denim", "coal"}:
            return "fabric"
    if name == "nb_c_wall" and tint in {"teak", "cedar"}:
        return "aggregate"
    if tint == "paper" and name in {"nb_c_stripes", "nb_c_boiler", "nb_c_arm"}:
        return "lacquer"
    if tint == "felt" and name in {"nb_c_collector", "nb_c_dish"}:
        return "lacquer"
    if tint == "clay" and name.startswith("nb_m_") and name not in {"nb_m_shelf", "nb_m_cactus"}:
        return "lacquer"
    if tint == "denim" and name in {"nb_m_forge", "nb_m_worker"}:
        return "lacquer"
    if name in {"nb_cab", "nb_streetcar"}:
        if tint == "navy":
            return "glazing"
        if tint == "denim":
            return "lacquer"
    if tint in ("steel", "silver"):
        return "alloy"
    if tint == "brass":
        return "brass"
    if tint in ("teak", "walnut", "oak", "cedar"):
        return "timber"
    if tint in ("leaf", "pine", "mint") and spec["surface"] == "foliage":
        return "leaf"
    if tint in ("felt", "denim", "paper") or spec["surface"] == "cloth":
        return "fabric"
    if tint in ("dust", "sand", "clay") or spec["surface"] == "rock":
        return "aggregate"
    if tint in ("ink", "coal") or spec["surface"] == "rubber":
        return "rubber"
    return "lacquer"


def _material(name, tint, spec):
    kind = _kind(name, tint, spec)
    surface, gloss = FINISHES[kind]
    material = {"color": COLOR, "normal": NORMAL, "surface": surface, "gloss": gloss}
    if kind == "glazing":
        material = {"color": WINDOW, "surface": surface, "gloss": gloss}
    elif kind == "lamp":
        # Share the same native shader across indicators of similar intensity.
        level = min((20, 45, 85, 130), key=lambda n: abs(n - 100 * spec["emission"]))
        material["emission"] = level / 100
        kind += str(level)
    return "nb_ev_" + kind, material


def _glaze(name, faces, records, count):
    """Keep a continuous reflected horizon across the entire glass surface."""
    points = [None] + [tuple(map(float, line.split()[1:])) for line in records if line.startswith("v ")]
    z0, z1 = (25, 40) if name == "nb_cab" else (31, 51)
    visor = name in SPECTATORS
    if visor:
        # The three head positions differ. Center the reflection on each
        # curved visor, independently of the origin used for jumping.
        glass = [points[int(p.split("/")[0])] for f in faces for p in f.split()[1:]]
        xs, ys, zs = zip(*glass)
        cx, cy = (min(xs) + max(xs)) / 2, max(ys) + 3
        z0, z1 = min(zs), max(zs)
    uv = {}
    for face in faces:
        corners, angles = [], []
        for part in face.split()[1:]:
            vi, _, ni = map(int, part.split("/"))
            x, y, z = points[vi]
            if visor:
                angles.append(.5 + math.atan2(x - cx, cy - y) / math.tau)
            else:
                angles.append(.5 + math.atan2(y*1.8, x) / math.tau)
            corners.append((vi, ni, .04 + .92 * (z-z0) / (z1-z0)))
        # Project the horizontal caps and the flat faces around the edge of
        # each pane from above. A cylindrical projection at one height has
        # zero UV area and the native XMesh importer flags it as stretching.
        if len({c[2] for c in corners}) == 1:
            dx, dy = (18, 12) if visor else (120, 60)
            angles = [.5 + points[vi][0]/dx for vi, _, _ in corners]
            corners = [(vi, ni, .5 + points[vi][1]/dy) for vi, ni, _ in corners]
            wrap = False
        else:
            # A triangle may straddle the rear seam. Let the sampler wrap it.
            wrap = max(angles) - min(angles) > .5
        output = []
        for (vi, ni, v), u in zip(corners, angles):
            if wrap and u < .5:
                u += 1
            if (u, v) not in uv:
                records.append(f"vt {u:.8f} {v:.8f}")
                uv[u, v] = count + len(uv)
            output.append(f"{vi}/{uv[u, v]}/{ni}")
        yield "f " + " ".join(output)


def bind(name, obj, spec):
    """Resolve authored UVs to finishes and batch triangles by surface."""
    if spec.get("sheer"):
        raise ValueError(f"{name}: translucent effects require a separate texture")
    palette = [_material(name, tint, spec) for tint in COLORS]
    by_uv = [None]
    bindings, faces, records = {}, {}, []
    for line in obj.splitlines():
        if line.startswith("vt "):
            u, v = map(float, line.split()[1:])
            if not (0 <= u < 1 and 0 <= v < 1):
                raise ValueError(f"{name}: coordinates outside the event atlas")
            by_uv.append(int(u * 8) + 8 * int(v * 4))
            records.append(line)
        elif line.startswith("f "):
            indices = {by_uv[int(p.split("/")[1])] for p in line.split()[1:]}
            if len(indices) != 1 or None in indices:
                raise ValueError(f"{name}: triangle crosses event finishes")
            key, definition = palette[indices.pop()]
            bindings[key] = definition
            faces.setdefault(key, []).append(line)
        elif not line.startswith("usemtl "):
            records.append(line)
    if "nb_ev_glazing" in faces:
        faces["nb_ev_glazing"] = list(_glaze(name, faces["nb_ev_glazing"], records, len(by_uv)))
    for key, batch in faces.items():
        records.append("usemtl " + key)
        records.extend(batch)
    return "\n".join(records) + "\n", bindings


# x, y, floor height and horizontal radii of the contact patch in model space.
# Include only pieces that stay on a flat floor. The car rides three units
# above it on rails. A booth has an offset post and the work rail has two feet.
FEET = {
    "nb_m_slot": [(0, 0, -42, 13, 9.5)],
    "nb_m_speaker": [(0, 0, -16, 8.1, 5.7)],
    "nb_m_blown": [(0, 0, -16, 8.1, 5.7)],
    "nb_m_blackjack": [(0, 0, -38, 8.25, 6.3)],
    "nb_m_craps": [(0, 0, -38, 8.25, 6.3)],
    "nb_m_treadmill": [(0, 0, -12, 16.9, 29.9)],
    "nb_m_worker": [(0, 0, 0, 13, 11.5)],
    "nb_m_crystal": [(0, 0, 0, 11.7, 9.3)],
    "nb_m_duel": [(0, 0, 0, 11.7, 9.3)],
    "nb_m_case": [(0, 0, 0, 11.7, 9.3)],
    "nb_cab": [(0, 0, 0, 58, 23.5)],
    "nb_streetcar": [(0, 0, -3, 41, 18.5)],
    "nb_pantry": [(0, 0, 0, 13, 10.2)],
    "nb_cooler": [(0, 0, 0, 9, 8.8)],
    "nb_bomb": [(0, 0, 0, 11.3, 11.3)],
    "nb_mine_on": [(0, 0, 0, 12.5, 12.5)],
    "nb_mine_off": [(0, 0, 0, 12.5, 12.5)],
    "nb_dial": [(0, 0, 0, 10.5, 7.65)],
    "nb_token_red": [(0, 0, -24, 8.8, 8.8)],
    "nb_c_collector": [(0, 0, 0, 12.8, 9.3)],
    "nb_c_warden": [(0, 0, 0, 10, 11.7)],
    "nb_c_turnstile": [(-13, 0, 0, 5.1, 6.5)],
    "nb_c_stripes": [(x, 0, 0, 4.2, 8.6) for x in (-18.5, 18.5)],
    "nb_wunderfizz": [(0, 0, 0, 15.6, 19.2)],
    "nb_jukebox": [(0, 0, 0, 12.5, 19.5)],
}
ROUND_FEET = {"nb_m_blackjack", "nb_m_craps", "nb_bomb", "nb_token_red", "nb_mine_on", "nb_mine_off"}


def with_contact(name, obj, materials):
    """Build soft ambient occlusion into a model, requiring no extra entities."""
    if name not in FEET:
        return obj, materials
    # Use the right (round) or left (box) half of the same transparent image.
    left = .5 if name in ROUND_FEET else 0
    first = obj.count("\nv ") + 1
    tex = obj.count("\nvt ") + 1
    normal = obj.count("\nvn ") + 1
    rows = ["usemtl nb_ev_contact", "vn 0 0 1"]
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for x, y in corners:
        rows.append(f"vt {left+.25+x*.248} {.5+y*.496}")
    for x, y, floor, rx, ry in FEET[name]:
        for dx, dy in corners:
            rows.append(f"v {x+dx*rx*1.67:.4f} {y+dy*ry*1.67:.4f} {floor+.21:.4f}")
        for tri in ((0, 1, 2), (0, 2, 3)):
            rows.append("f " + " ".join(f"{first+i}/{tex+i}/{normal}" for i in tri))
        first += 4
    surface = {"color": CONTACT, "surface": "cloth", "gloss": (0, 0), "sheer": True}
    return obj + "\n".join(rows) + "\n", {**materials, "nb_ev_contact": surface}
