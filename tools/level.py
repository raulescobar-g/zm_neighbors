"""Measured floor plans -> an editable, brush-based BO3 survival level.

Horizontal inputs are inches on the original plan (+Y south). Heights, lights
and interactive props use game units. Only emit whole Radiant coordinates.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "data/apartments.json").read_text(encoding="utf-8"))
# The two original homes occupy opposite corners of the new complex.
# Offsets use plan inches horizontally and world units vertically.
DX, DY, STOREY = 452, -183, 160
SCALE = 2
HEAD = 108
CEILING = {"raul": 128, "eddie": 136}
# Use material identifiers resolved by the owner's local Mod Tools database.
MATERIALS = {
    "plaster": "t7_plaster_cracked_light_01",
    "blue": "t7_plaster_smooth_dirty_01_blue_pale_wet",
    "brick": "t7_brick_worn_heavy_grout_red",
    "outside": "t7_concrete_wall_weathered_01_wet",
    "cement": "t7_concrete_trowelled",
    "pavers": "t7_concrete_tiles_2x2_dirty_01_wet",
    "slab": "t7_concrete_floor_garage_cracked_wet_nw",
    "wood": "t7_wood_planks_worn",
    "teak": "t7_wood_planks_damaged_teak",
    "oak": "t7_wood_worn_dark_oak",
    "veneer": "t7_wood_plywood_bare",
    "beams": "t7_wood_beam_worn_oak",
    "trim": "t7_wood_trim_dark_brown",
    "tiles": "t7_ceramic_tiles_16x16",
    "porcelain": "t7_ceramic_tile_shower_white_cracks",
    "tile_red": "t7_ceramic_tile_shower_red",
    "carpet": "t7_concrete_wall_dark_01",
    "steel": "t7_metal_worn_iron_dark",
    "black": "t7_metal_graphite_matte_black",
    "alloy": "t7_metal_bare_tungsten_brushed_2_worn",
    "rust": "t7_metal_paint_rust_brown",
    "shutter": "t7_metal_garage_door_rollup_01_bare_wet",
    "tread": "t7_metal_floor_catwalk_reinforced",
    "ribbed": "t7_metal_corrugated_rust",
    "enamel": "t7_metal_paint_worn_grey",
    "streaks": "t7_glass_dirty_streaks",
    "glass": "t7_glass_plain_cracked",
    "luminous": "t7_glass_window_warehouse_backlit",
    "screen": "t7_glass_plain_opaque",
    "asphalt": "t7_asphalt_damaged_dark_wet_nw",
    "sky": "sky",
    "clip": "clip_full",
    "seal": "caulk",
}


def xy(x, y):
    return (round((x - 320) * SCALE), round((120 - y) * SCALE))


def bounds(x0, y0, z0, x1, y1, z1):
    x, y = xy(x0, y1)
    u, v = xy(x1, y0)
    return (x, y, round(z0), u, v, round(z1))


@dataclass(frozen=True)
class Solid:
    surface: str
    bounds: tuple
    label: str
    form: str = "box"


@dataclass(frozen=True)
class Light:
    pos: tuple
    rgb: tuple
    radius: int
    stops: float


class Level:
    def __init__(self):
        self.solids = []
        self.lights = []
        self.group = "shell"
        self._seen = set()
        self.offset = (0, 0, 0)
        self.probes = []

    @contextmanager
    def at(self, x, y, z):
        previous = self.offset
        self.offset = (x, y, z)
        try:
            yield
        finally:
            self.offset = previous

    def add(self, surface, x, y, z, u, v, h, form="box"):
        dx, dy, dz = self.offset
        self.raw(surface, bounds(x + dx, y + dy, z + dz, u + dx, v + dy, h + dz), form)

    def raw(self, surface, coords, form="box"):
        if surface not in MATERIALS or min(b - a for a, b in zip(coords, coords[3:])) < 1:
            raise ValueError(f"{self.group} invalid {surface} {coords}")
        if coords in self._seen:
            raise ValueError(f"{self.group} duplicate solid {coords}")
        self._seen.add(coords)
        self.solids.append(Solid(surface, coords, self.group, form))

    def light(self, x, y, z, rgb, radius=260, stops=4):
        dx, dy, dz = self.offset
        self.lights.append(Light((*xy(x + dx, y + dy), z + dz), rgb, radius, stops))

    def probe(self, x, y, z, footprint, height=125):
        dx, dy, dz = self.offset
        a, b, c, d = footprint
        limits = bounds(a + dx, b + dy, dz, c + dx, d + dy, dz + height)
        self.probes.append(((*xy(x + dx, y + dy), z + dz), limits))


def strips(points):
    """Disjoint, axis-aligned slabs, including concave room outlines."""
    depths = sorted({p[1] for p in points})
    edges = list(zip(points, points[1:] + points[:1]))
    if any(a != c and b != d for (a, b), (c, d) in edges):
        raise ValueError("Unexpected diagonal plan edge")
    for y, v in pairwise(depths):
        mid = (y + v) / 2
        xs = sorted(a for (a, b), (_, d) in edges if min(b, d) < mid < max(b, d))
        if not xs or len(xs) % 2:
            raise ValueError("Non-simple floor plan")
        for i in range(0, len(xs), 2):
            yield xs[i], y, xs[i + 1], v


# Changes from the apartment plans. Leave clear space for each door model
# supplied by the gameplay layer. The final cut is the garage service entrance.
CUTS = {
    ("raul", "w18"): [(139, 181)],
    ("raul", "w21"): [(417, 457)],
    ("raul", "w20"): [(510, 570)],
    ("eddie", "w9"): [(113, 153)],
    ("eddie", "w17"): [(81.5, 121.5)],
}


def architecture(level, owner):
    plan = PLAN[owner]
    ceiling = CEILING[owner]
    for room in plan["rooms"]:
        level.group = owner + "/" + room["id"]
        floor = {
            "wood": "wood",
            "concrete": "slab",
            "tile": "tiles",
            "sealed": "slab",
            "carpet": "carpet",
        }.get(room["floor"], "wood")
        if owner == "eddie" and floor == "wood":
            floor = "teak"
        for a, b, c, d in strips(room["pts"]):
            level.add("pavers" if room["outdoor"] else floor, a, b, -12, c, d, 0)
            if not room["outdoor"]:
                level.add("cement", a, b, ceiling, c, d, ceiling + 12)

    for wall in plan["walls"]:
        _measured_wall(level, owner, wall, ceiling)

    if owner == "raul":
        level.group = "raul/kitchen threshold"
        # A damaged divider converts the open kitchen into the first buy.
        for x, u in ((124.25, 156), (200, 270.5)):
            level.add("brick", x, 334, 0, u, 340, 128)
            level.add("steel", x, 333, 98, u, 341, 103)
        level.add("steel", 156, 334, 112, 200, 340, 128)
        level.add("luminous", 166, 332, 115, 190, 334, 120)


def _measured_wall(level, owner, wall, ceiling):
    key = wall["id"]
    level.group = f"{owner}/{key}"
    if wall["kind"] == "railing":
        return  # the fire escape interrupts the balcony rail
    a, b = wall["a"]
    c, d = wall["b"]
    horizontal = b == d
    start, end, center = (a, c, b) if horizontal else (b, d, a)
    half = wall["T"] / 2
    outer = wall["kind"] == "exterior"
    finish = "plaster" if owner == "raul" else "blue"
    if wall["pos"] == "garage" or wall["neg"] == "garage" or (owner == "raul" and key in ("w20", "w27")):
        finish = "cement"
    # Outer walls also cover the roof slab edges.
    height = ceiling + 12 if outer else ceiling

    def span(surface, p, q, lo, hi, extra=0, offset=0):
        low, high = center - half - extra + offset, center + half + extra + offset
        x, y, u, v = (p, low, q, high) if horizontal else (low, p, high, q)
        level.add(surface, x, y, lo, u, v, hi)

    def solid(p, q):
        if q - p < 0.5:
            return
        span(finish, p, q, 0, height)
        if q - p > 1:
            span("trim" if not outer else "steel", p, q, 0, 5, 0.5)
            span("oak" if owner == "raul" else "steel", p, q, ceiling - 5, ceiling, 0.5)

    cuts = []
    override = CUTS.get((owner, key), ())
    for opening in wall["openings"]:
        if override and opening["type"] == "door":
            continue
        p, q = start + opening["t0"], start + opening["t1"]
        kind = opening["type"]
        if opening["style"] == "overhead":
            kind = "shutter"
        if kind == "door" and (q - p < 27 or (owner == "eddie" and key in ("w3", "w5"))):
            kind = "closet"
        cuts.append((p, q, kind))
    cuts.extend((p, q, "gate") for p, q in override)
    prev = start - wall["ext0"]
    for p, q, kind in sorted(cuts):
        solid(prev, p)
        top = 112 if kind in ("gate", "shutter") else HEAD
        span(finish, p, q, top, height)
        span("steel" if outer else "trim", p - 1.5, q + 1.5, top, top + 4, 1.5)
        sill = 32 if kind == "window" else 0
        for j, k in ((p - 1.5, p), (q, q + 1.5)):
            span("steel" if outer else "trim", j, k, sill, top, 1.5)
        if kind == "window":
            span(finish, p, q, 0, sill)
            span("oak", p - 1, q + 1, sill - 3, sill, 2)
            span("glass", p, q, sill, top, 0.5 - half)
            span("black", (p + q) / 2 - 1, (p + q) / 2 + 1, sill, top, 1 - half)
            span("steel", p, q, 67, 70, 1 - half)
            # Boards bolted to the outside of the damaged windows.
            exterior = -1 if center < 100 else 1
            for i, z in enumerate((40, 59, 88)):
                side = exterior * (half + 1)
                span("beams" if i != 1 else "teak", p - 3, q + 3, z, z + 7, 1 - half, side)
        if kind == "shutter":
            span("shutter", p, q, 0, top, 1 - half)
            for z in range(9, top, 16):
                span("steel", p, q, z, z + 2, 2 - half)
        if kind == "closet":
            span("oak", p, q, 0, top, 1 - half)
            for z in range(10, top, 11):
                span("trim", p + 1, q - 1, z, z + 2, 2 - half)
        prev = q
    solid(prev, end + wall["ext1"])
