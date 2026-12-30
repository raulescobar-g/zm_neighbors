"""Measured floor plans -> the surrounding structure of the BO3 survival level.

Horizontal inputs are inches on the original plan (+Y south). Heights, lights
and interactive props use game units. Keep sub-inch measurements on the Radiant grid.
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
DX, DY, STOREY = 452, -183, 192
SCALE = 1.5
HEAD = 120
ENTRY_HEAD = 144
CEILING = {"raul": 162, "eddie": 171, "maya": 162, "luis": 171}
# nb_* finishes ship as source in art/. Other names resolve in Mod Tools.
MATERIALS = {
    "plaster": "nb_cream",
    "blue": "nb_shell",
    "ceiling": "nb_chalk",
    "brick": "nb_shell",
    "outside": "nb_mist",
    "cement": "nb_concrete",
    "pavers": "nb_concrete",
    "slab": "nb_slab",
    "wood": "nb_planks",
    "teak": "nb_walnut",
    "oak": "nb_oak",
    "beams": "nb_walnut_dark",
    "trim": "nb_frame",
    "tiles": "nb_tile",
    "porcelain": "nb_porcelain",
    "carpet": "nb_blanket",
    "steel": "nb_rail",
    "black": "nb_monitor",
    "alloy": "nb_aluminum",
    "rust": "nb_gilt",
    "shutter": "t7_metal_garage_door_rollup_01_bare_wet",
    "tread": "nb_slab",
    "nosing": "nb_rail",
    "ribbed": "nb_rail",
    "enamel": "nb_frame",
    "glass": "glass_clear",
    "luminous": "nb_paper",
    "asphalt": "t7_asphalt_damaged_dark_wet_nw",
    "sky": "sky",
    "clip": "clip_full",
    "seal": "caulk",
    "lawn": "nb_lawn",
    "pane": "nb_slate",
}


def xy(x, y):
    return (round((x - 320) * SCALE, 4), round((120 - y) * SCALE, 4))


def bounds(x0, y0, z0, x1, y1, z1):
    x, y = xy(x0, y1)
    u, v = xy(x1, y0)
    return (x, y, round(z0, 4), u, v, round(z1, 4))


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
        self.models = []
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
        if (
            surface not in MATERIALS
            or min(b - a for a, b in zip(coords[:3], coords[3:], strict=True)) < 0.125
        ):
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
    edges = list(zip(points, points[1:] + points[:1], strict=True))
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
                level.add("ceiling", a, b, ceiling, c, d, ceiling + 12)

    for wall in plan["walls"]:
        _measured_wall(level, owner, wall, ceiling)

    if owner == "raul":
        level.group = "raul/kitchen threshold"
        # A full-width retracting partition keeps the kitchen open after
        # purchase. The header and the pocket beside the coffee bar stay put.
        level.add("plaster", 124.25, 335.75, 0, 154, 337, ceiling)
        level.add("trim", 152.5, 335, 0, 154, 337.5, ceiling)
        level.add("trim", 269.75, 335, 0, 270.5, 337.5, ceiling)
        level.add("glass", 154, 335.5, HEAD, 269.75, 337, ceiling)
        level.add("trim", 154, 335, HEAD, 269.75, 337.5, HEAD + 3)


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
    if owner == "raul" and key in ("w21", "w22"):
        finish = "plaster"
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
            span("trim", p, q, 0, 6.75, 0.5)
            span("trim", p, q, 6.75, 7.5, 0.32)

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
        top = 139.5 if kind == "window" else HEAD
        if owner == "raul" and key == "w18" and kind == "gate":
            top = ENTRY_HEAD
        span(finish, p, q, top + 2, height)
        span("trim", p - 1.5, q + 1.5, top, top + 4, 1.5)
        sill = 42 if kind == "window" else 0
        lip = 0 if kind == "gate" else 0.25
        for j, k in ((p - 1.5, p + lip), (q - lip, q + 1.5)):
            span("trim", j, k, sill, top, 1.5)
        if kind == "window":
            span(finish, p, q, 0, sill)
            span("trim", p - 1, q + 1, sill - 2, sill, 1.7)
            span("glass", p, q, sill, top, 0.35 - half)
            if q - p > 50:
                mid = (p + q) / 2
                span("trim", mid - 0.9, mid + 0.9, sill, top, 1.25 - half)
            span("trim", p, q, 94, 96, 1.2 - half)
            span("steel", p, q, 107, 108, 0.6 - half)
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
