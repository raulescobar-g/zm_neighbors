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

if __package__:
    from . import entries, iwmap
else:
    import entries
    import iwmap

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "data/apartments.json").read_text(encoding="utf-8"))
# The two original homes occupy opposite corners of the new complex.
# Offsets use plan inches horizontally and world units vertically.
DX, DY, STOREY = 452, -183, 192
SCALE = 1.5
HEAD = 120
ENTRY_HEAD = 144
# Clear spans in plan inches, shared by the jambs and the purchasable slabs.
# The two east doors share the south jamb. Upstairs the coat closet sets
# the other jamb, so that landing uses a shorter grille.
FRONT_1A = (135, 211)
FRONT_1B = (88, 164)
FRONT_2A = (156, 232)
FRONT_2B = (108, 164)
GARAGE_ENTRY = (392, 458)
CEILING = {"unit_1a": 162, "unit_2b": 171, "unit_1b": 162, "unit_2a": 171}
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
    "parquet": "nb_parquet",
    "siding": "nb_siding",
    "siding_cool": "nb_siding_cool",
    "limestone": "nb_limestone",
    "roller": "nb_roller",
    "putty": "nb_putty",
    "oak": "nb_oak",
    "beams": "nb_walnut_dark",
    "trim": "nb_frame",
    "tiles": "nb_tile",
    "porcelain": "nb_porcelain",
    "carpet": "nb_carpet",
    "steel": "nb_rail",
    "black": "nb_monitor",
    "alloy": "nb_aluminum",
    "rust": "nb_gilt",
    "shutter": "t7_metal_garage_door_rollup_01_bare_wet",
    "tread": "nb_slab",
    "nosing": "nb_rail",
    "ribbed": "nb_rail",
    "enamel": "nb_frame",
    "glass": iwmap.WINDOW_GLASS,
    "luminous": "nb_paper",
    "lit": "nb_lens",
    "asphalt": "t7_asphalt_damaged_dark_wet_nw",
    "sky": "sky",
    "clip": "clip_full",
    "no_perch": "clip_player",
    "window_clip": "clip_player",
    "seal": "caulk",
    "lawn": "nb_lawn",
    "pane": "nb_slate",
}

# Ceiling fittings, in the same plan inches as furniture pivots. Keep the
# recessed rows independent of the smaller number of lights used in the bake.
RECESSED = {
    "living": [(x, y) for x in (163.75, 231) for y in (93, 162.5, 232.5, 302)],
    "kitchen": [(x, y) for x in (164.5, 232.5) for y in (375, 452)],
    "bed": [(x, y) for x in (31, 93) for y in (33.25, 90)],
    "bedentry": [(101, 155.5)],
    "wic": [(38.75, 155.5)],
    "bath": [(38.75, 216), (38.75, 272)],
    "laundry": [(38.75, 341.5)],
    "hall": [(101, y) for y in (214, 266, 319)],
    "mech": [(101, 364)],
    "coat": [(245.5, 477)],
    "garage": [(x, y) for x in (304, 366.5, 429, 491, 554) for y in (390, 453)],
}
FLUSH_MOUNTS = [(28, 134), (221, 138), (212, 22)]
# Local plan coordinates of the two custom cabinets. Their fronts face +X.
# The widths and depths are in world units, matching the original meshes.
# Format is owner, pivot x/y in that apartment, width, depth, height.
CABINETS = {
    "wunderfizz": ("unit_2a", 126, 257.5, 40, 32, 94),
    "jukebox": ("unit_2b", 10, 52, 39, 26, 74),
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

    def top_at(self, x, y):
        """Highest solid point under (x, y), clamped to the brush footprint."""
        if self.form not in ("ramp_x", "ramp_y"):
            return self.bounds[5]
        axis = 0 if self.form == "ramp_x" else 1
        lo, hi = self.bounds[axis::3]
        t = min(1, max(0, ((x, y)[axis] - lo) / (hi - lo)))
        z, h = self.bounds[2::3]
        return z + (h - z) * t


@dataclass(frozen=True)
class Light:
    pos: tuple
    rgb: tuple
    radius: int
    stops: float


@dataclass(frozen=True)
class Passage:
    """An opening players should be able to cross, even if the room has another exit."""

    label: str
    start: tuple
    end: tuple
    floor: int


class Level:
    def __init__(self):
        self.solids = []
        self.lights = []
        self.models = []
        self.group = "shell"
        self._seen = set()
        self.offset = (0, 0, 0)
        self.probes = []
        self.passages = []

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
    ("unit_1a", "w18"): [FRONT_1A],
    ("unit_1a", "w21"): [GARAGE_ENTRY],
    ("unit_1a", "w20"): [(510, 570)],
    ("unit_2b", "w9"): [FRONT_2B],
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
        if owner == "unit_2b":
            floor = {"wood": "parquet", "tiles": "porcelain"}.get(floor, floor)
        for a, b, c, d in strips(room["pts"]):
            level.add("pavers" if room["outdoor"] else floor, a, b, -12, c, d, 0)
            if not room["outdoor"]:
                level.add("ceiling", a, b, ceiling, c, d, ceiling + 12)

    for wall in plan["walls"]:
        _measured_wall(level, owner, wall, ceiling)
    _ceiling_fittings(level, owner, ceiling)
    _wall_fittings(level, owner)

    if owner == "unit_1a":
        level.group = "unit_1a/kitchen threshold"
        WallRun(level, True, 336.25).passage(154, 269.75)
        # Keep the sightline from the coffee cart to the kitchen counter.
        # The thin fixed sidelight and transom frame the retracting partition.
        level.add("glass", 126.5, 336.625, 0, 154, 337, HEAD)
        level.add("trim", 153.625, 336.25, 0, 154, 337.25, HEAD)
        level.add("glass", 126.5, 336.125, HEAD + 1, 270.5, 336.5, ceiling)
        level.add("trim", 126.5, 335, HEAD, 270.5, 337.5, HEAD + 1)
        # Fill above the two cabinet runs to the ceiling, leaving the coffee
        # bar and wall clock clear of the return.
        level.group = "unit_1a/kitchen soffit"
        level.add("plaster", 126.5, 337, 144, 138.75, 490, ceiling)
        level.add("plaster", 138.75, 477, 144, 216, 490, ceiling)
        level.add("plaster", 126.5, 488.5, 0, 128, 490, ceiling)
        level.group = "unit_1a/garage return"
        level.add("cement", 583, 353, 0, 585, 355, ceiling)
        level.group = "unit_1a/patio return"
        level.add("siding", 270, -6, 0, 270.5, 52, ceiling)
    else:
        # Wrap both faces of the wall behind the workstation. The outside
        # pier bridges the floor joint, the inside bead hides the corner seam.
        level.group = "unit_2b/workstation return"
        level.add("blue", 0, 286.25, 0, 1.5, 287.75, ceiling)
        level.add("trim", -9, 282, 0, -6.5, 298, ceiling + 12)


@dataclass(frozen=True)
class WallRun:
    """Joinery in inches. Positive depth is measured from the wall into the room."""

    level: Level
    along_x: bool
    line: float
    normal: int = 1

    def face(self, offset, normal):
        return WallRun(self.level, self.along_x, self.line + self.normal * offset, self.normal * normal)

    def passage(self, start, end):
        dx, dy, dz = self.level.offset

        def point(distance):
            x, y = (distance, self.line) if self.along_x else (self.line, distance)
            return xy(x + dx, y + dy)

        self.level.passages.append(Passage(self.level.group, point(start), point(end), dz))

    def panel(self, finish, left, right, bottom, top, back, front, form="box"):
        a, b = sorted((self.line + self.normal * back, self.line + self.normal * front))
        x, y, u, v = (left, a, right, b) if self.along_x else (a, left, b, right)
        self.level.add(finish, x, y, bottom * SCALE, u, v, top * SCALE, form)

    def boss(self, finish, u, height, radius, back, front):
        form = "round_y" if self.along_x else "round_x"
        self.panel(finish, u - radius, u + radius, height - radius, height + radius, back, front, form)


def _window(run, owner, p, q, bottom, top, has_model=False):
    """Single-hung sashes, with a separate inner track for each sliding pane."""
    west = owner in ("unit_1a", "unit_2a")
    frame = "trim" if west else "steel"
    mid = (top + bottom) * 0.5
    # The workstation model includes its own bronze sash and blind.
    if has_model:
        run.panel("glass", p + 1, q - 1, bottom + 1, top - 1, -0.15, 0.15)
        return
    count = 2 if q - p > 50 else 1
    for i in range(count):
        a = p + (q - p) * i / count
        b = p + (q - p) * (i + 1) / count
        left, right = a + 1.5, b - 1.5
        # All four edges are captured in the frame, including the fixed
        # upper light. Two parallel sheets would double the glass haze.
        run.panel("glass", left, right, bottom + 1.5, top - 1.5, -0.15, 0.15)
        for u, v in ((a, left), (right, b)):
            run.panel(frame, u, v, bottom, top, -1.5, 1.5)
        for z in (bottom, top - 1.5):
            run.panel(frame, left, right, z, z + 1.5, -1.5, 1.5)
        # The vinyl sash is bronze on the street side of the west apartments.
        if west:
            for u in (a, right):
                run.panel("steel", u, u + 1.5, bottom, top, -1.75, -1.5)
            for z in (bottom, top - 1.5):
                run.panel("steel", left, right, z, z + 1.5, -1.75, -1.5)
        run.panel(frame, left, right, mid - 1, mid + 1, -1.5, 1.5)
        run.panel("steel", left, right, mid - 0.75, mid + 0.75, -1.75, -1.5)
        for u in (left, right - 0.875):
            run.panel(frame, u, u + 0.875, bottom + 1.5, mid - 1, 0.15, 1.5)
        run.panel(frame, left, right, mid - 1, mid, 1.5, 2)
        # Cam latch over the meeting rail.
        center = (a + b) / 2
        run.panel("alloy", center - 1, center + 1, mid, mid + 0.625, 1.5, 2.25)
        run.panel("steel", center - 0.375, center + 1.5, mid + 0.625, mid + 1, 1.625, 2.125)
        if west:
            run.panel("trim", a, b, top - 2.25, top, 1.5, 3)
            drop = top - 0.36 * (top - bottom) if owner == "unit_1a" else top - 2.25
            if owner == "unit_1a":
                run.panel("roller", a + 0.75, b - 0.75, drop, top - 2.25, 2.125, 2.25)
            run.panel("steel", a + 0.75, b - 0.75, drop - 0.875, drop, 2, 2.5)
        else:
            _slats(run, a + 0.125, b - 0.125, bottom + 2.5, top, 2.75)
    # The sill and apron turn into the room below the vinyl reveal.
    run.panel("trim", p - 1, q + 1, bottom - 1, bottom, 3, 5)
    run.panel("trim" if west else "putty", p - 0.5, q + 0.5, bottom - 2, bottom - 1, 3, 3.625)


def _slats(run, p, q, bottom, top, depth):
    """Open Venetian blind with gaps for the daylight bake."""
    run.panel("trim", p, q, top - 2, top, depth - 0.9, depth + 0.9)
    run.panel("trim", p, q, bottom, bottom + 0.625, depth - 0.9, depth + 0.9)
    rows = max(1, round((top - bottom - 3) / 1.875))
    for i in range(rows):
        z = bottom + 1.25 + i * (top - bottom - 3.25) / rows
        run.panel("trim", p, q, z, z + 0.25, depth - 0.75, depth + 0.75)
    for u in (p + 4, q - 4):
        run.panel("trim", u, u + 0.1875, bottom + 0.625, top - 2, depth + 0.625, depth + 0.875)


def _panels(run, p, q, height, slats=False):
    """Putty enamel rails and recessed panels on Unit 2B's doors."""
    margin = 2.5 if slats else 4
    face = "putty"
    run.panel("steel" if slats else "blue", p, q, 0.5, height - 0.5, -0.5, 0.5)
    for u in (p, q - margin):
        run.panel(face, u, u + margin, 0.5, height - 0.5, -0.875, 0.875)
    left, right = p + margin, q - margin
    for z, h in ((0.5, 6.5), (32, 37), (height - 5, height - 0.5)):
        run.panel(face, left, right, z, h, -0.875, 0.875)
    for z, h in ((6.5, 32), (37, height - 5)):
        if slats:
            rows = round((h - z) / 1.5)
            for i in range(rows):
                run.panel(
                    face, left, right, z + i * (h - z) / rows, z + (i + 1) * (h - z) / rows - 0.25, 0.5, 0.875
                )
        else:
            run.panel(face, left + 0.75, right - 0.75, z + 0.75, h - 0.75, -0.6875, 0.6875)


def _handle(run, x, latch_end, west):
    """Lever sets in the west wing and round knobs in the east wing."""
    for side in (-1, 1):
        f = run.face(0, side)
        if west:
            f.panel("black", x - 1.25, x + 1.25, 34.75, 37.25, 0.75, 1.125)
            f.boss("black", x, 36, 0.5, 1.125, 2)
            a = x - 4 if latch_end else x - 0.5
            f.panel("black", a, a + 4.5, 35.625, 36.375, 2, 2.625)
        else:
            f.boss("alloy", x, 36, 1.375, 0.75, 1.125)
            f.boss("alloy", x, 36, 0.5, 1.125, 2)
            f.boss("alloy", x, 36, 1, 2, 3.125)


# Swing a door back out of the path of play. Each pair is the hinge end
# (True for the high coordinate) and the normal of the open leaf in plan.
_SWINGS = {
    "unit_1a": {"w10": (True, -1), "w11": (False, -1), "w12": (True, -1), "w13": (True, -1), "w17": (True, -1)},
    "unit_2b": {
        "w12": (False, -1),
        "w13": (False, 1),
        "w14": (False, 1),
        # Park this glazed leaf alongside the workstation. Swinging it
        # outward closes the turn between the bedroom and the fire escape.
        "w17": (False, -1),
        "w20": (True, 1),
        # Open into the bedroom so the lever and blinds don't narrow the
        # top landing of the fire escape as two actors turn onto it.
        "w27": (True, 1),
    },
}


def _leaf(run, owner, key, p, q, top, half):
    west = owner == "unit_1a"
    if key == "w3" and not west:
        # The two folded laundry leaves park beside the stack.
        for k in (1, 3):
            fold = WallRun(run.level, True, p + k, 1)
            _panels(fold, run.line - half - 14.75, run.line - half, top, slats=k == 3)
        return
    if key not in _SWINGS[owner]:
        if west:
            return
        if key in ("w2", "w5", "w6", "w28"):
            face = run.face(0, -1 if key in ("w2", "w5") else 1)
            _panels(face, p, q, top, slats=key == "w5")
            _handle(face, q - 2.75, True, False)
        return
    park_door(
        run,
        p,
        q,
        *_SWINGS[owner][key],
        west=west,
        half=half,
        top=top,
        glazed=not west and key in ("w17", "w27"),
    )


def park_door(run, p, q, end, side, *, west, half=2, top=HEAD / SCALE, glazed=False):
    """Hang an open leaf at the low or high jamb of the plan aperture."""
    # Swing-clear hinges let the leaves park outside the jamb while keeping
    # their levers out of the spawn lanes. The balcony pair keeps its inset.
    allowance = 1.25 if glazed else -0.5
    hinge = q - allowance if end else p + allowance
    length = min(q - p, 36) - 0.5
    base = run.line + half * side
    left, right = sorted((base + side * 0.75, base + side * length))
    face = WallRun(run.level, not run.along_x, hinge)
    barrel = (-1 if end else 1) * (0.75 if west else 0.875)
    center = base + side
    for z in (10, 40, top - 8):
        face.panel(
            "alloy", center - 0.25, center + 0.25, z - 1.75, z + 1.75, barrel - 0.25, barrel + 0.25, "round_z"
        )
    handle = right - 2.75 if side > 0 else left + 2.75
    if west:
        face.panel("trim", left, right, 0.5, top - 0.5, -0.75, 0.75)
    elif glazed:
        # A small undercut lets the living-room leaf clear the rug pile.
        for u in (left, right - 4.5):
            face.panel("putty", u, u + 4.5, 1.375, top - 0.5, -0.875, 0.875)
        a, b = left + 4.5, right - 4.5
        face.panel("putty", a, b, 1.375, 8, -0.875, 0.875)
        face.panel("putty", a, b, top - 5, top - 0.5, -0.875, 0.875)
        face.panel("glass", a, b, 8, top - 5, -0.15, 0.15)
        face.boss("alloy", handle, 42, 1.25, -1.25, 1.25)
        _slats(face, a, b, 8, top - 4, 2)
    else:
        _panels(face, left, right, top)
    _handle(face, handle, side > 0, west)


def _garage_door(run, p, q, height):
    # An inward-facing sectional door with lift rails and hinge plates.
    run.panel("trim", p, q, 0, height, -0.75, 0.75)
    for u in (p, q - 1.25):
        run.panel("alloy", u, u + 1.25, 0, height, 0.75, 3.5)
    for i in (1, 2, 3):
        z = height * i / 4
        run.panel("alloy", p + 1.25, q - 1.25, z - 0.375, z + 0.375, 0.75, 1)
        for u in (p + 3, (p + q) / 2, q - 3):
            run.panel("alloy", u - 1.125, u + 1.125, z - 2, z + 2, 1, 1.5)
            run.panel("steel", u - 1.25, u + 1.25, z - 0.375, z + 0.375, 1.5, 2.25)


def _measured_wall(level, owner, wall, ceiling):
    key = wall["id"]
    level.group = f"{owner}/{key}"
    if owner == "unit_1a" and key == "w23":
        # The narrow coat closet becomes the kitchen window alcove.
        return
    if wall["kind"] == "railing":
        return  # the fire escape interrupts the balcony rail
    a, b = wall["a"]
    c, d = wall["b"]
    horizontal = b == d
    start, end, center = (a, c, b) if horizontal else (b, d, a)
    half = wall["T"] / 2
    outer = wall["kind"] == "exterior"
    west = owner == "unit_1a"
    garage = "garage" in (wall["pos"], wall["neg"]) or (west and key in ("w20", "w27"))
    run = WallRun(level, horizontal, center)
    room = 0
    if outer:
        # Plan wall +normal is south on a horizontal run, west on a vertical.
        out = next(r for r in (None, "patio", "balcony") if r in (wall["pos"], wall["neg"]))
        room = (-1 if wall["pos"] == out else 1) * (1 if horizontal else -1)

    cuts = []
    override = CUTS.get((owner, key), ())
    for opening in wall["openings"]:
        if override and opening["type"] == "door":
            continue
        p, q = start + opening["t0"], start + opening["t1"]
        kind = "shutter" if opening["style"] == "overhead" else opening["type"]
        if west and key == "w18" and kind == "window":
            # The former left sash is now the second glazed door leaf.
            if p < FRONT_1A[1]:
                continue
            p = FRONT_1A[1] + 7
        if west and key == "w4":
            # Line the lounge opening up with the bath so two actors can
            # run straight through both jambs without a turn in the hall.
            p, q = 214.5, 271.5
        if west and key == "w12":
            # The bath window feeds the lounge. A pocket opening avoids
            # funnelling the whole queue around a swinging leaf and handle.
            p, q, kind = 211, 264, "opening"
        if owner == "unit_2b" and key == "w20":
            p, q = 206, 246  # a clear approach to the chest in the dressing closet
        if owner == "unit_1a" and key == "w13":
            p = 311.5  # extra clearance for a wide hull to pass the laundry lever
        cuts.append((p, q, kind, opening["sill"], opening["top"]))
    gate_top = ENTRY_HEAD if west and key == "w18" else HEAD
    cuts.extend((p, q, "gate", 0, gate_top / SCALE) for p, q in override)
    if west and key == "w20":
        # Butt the garage wall against w19. The plan starts both at the
        # kitchen face, which would show a concrete stripe through plaster.
        start += 6
    partition(
        run,
        owner,
        start - wall["ext0"],
        end + wall["ext1"],
        cuts,
        ceiling,
        half=half,
        room=room,
        key=key,
        garage=garage,
    )


def partition(run, owner, start, end, cuts, ceiling, *, half, room, key=None, garage=False):
    """Frame each wall and dress both faces consistently throughout the complex.

    Room is the normal pointing indoors (+1 or -1), or zero for an interior wall.
    Openings are (start, end, kind, sill, head) in plan inches.
    """
    west = owner in ("unit_1a", "unit_2a")
    casing = "trim" if west else "putty"
    finish = "plaster" if west else "blue"
    if garage and key not in ("w21", "w22"):
        finish = "cement"
    cap = ceiling / SCALE + (8 if room else 0)

    def segment(left, right, base, top):
        if right - left < 0.25:
            return
        run.panel(finish, left, right, base, top, -half, half)
        if room:
            outside = run.face(-room * half, -room)
            outside.panel("siding" if west else "siding_cool", left, right, base, top, 0, 0.5)
        if base == 0 and not garage:
            for side in (room,) if room else (-1, 1):
                inside = run.face(side * half, side)
                high = 4.5 if west else 5
                inside.panel(casing, left, right, 0, high, 0, 0.625)
                inside.panel(casing, left, right, high, high + 0.25, 0, 0.4)

    previous = start
    for p, q, kind, sill, top in sorted(entries.apertures(run, cuts, SCALE)):
        segment(previous, p, 0, cap)
        segment(p, q, top, cap)
        previous = q
        if kind == "barricade":
            segment(p, q, 0, sill)
            continue
        if kind == "window":
            segment(p, q, 0, sill)
            _window(run.face(0, room), owner, p, q, sill, top, owner == "unit_2b" and key == "w17")
            continue
        # The heater and chest are used from the threshold. Closed closet
        # fronts elsewhere have no swing and aren't playable passages either.
        if kind in ("gate", "opening") or (
            kind == "door" and (key is None or key in _SWINGS[owner])
            and (owner, key) not in {("unit_1a", "w17"), ("unit_2b", "w20")}
        ):
            run.passage(p, q)
        if kind == "opening":
            continue  # The tall opening to Unit 1A's hall is untrimmed drywall.
        # Door stops are set back from the usable gate aperture.
        lip = 0 if kind == "gate" else 0.25
        for side in (-1, 1):
            f = run.face(side * half, side)
            exterior = side == -room
            finish_trim = "trim" if exterior else casing
            for u, v in ((p - 3, p + lip), (q - lip, q + 3)):
                f.panel(finish_trim, u, v, 0, top, 0, 1.125 if exterior else 0.75)
            f.panel(finish_trim, p - 3, q + 3, top, top + 3, 0, 1.125 if exterior else 0.75)
        if kind == "shutter":
            _garage_door(run.face(0, room), p, q, top)
        if key and kind == "door":
            _leaf(run, owner, key, p, q, top, half)
    segment(previous, end, 0, cap)


def _ceiling_fittings(level, owner, ceiling):
    """Model the housings separately from the area lighting of the rooms."""
    level.group = owner + "/ceiling fixtures"

    def disc(material, x, y, radius, near, far):
        level.add(
            material, x - radius, y - radius, ceiling - far, x + radius, y + radius, ceiling - near, "round_z"
        )

    if owner == "unit_1a":
        for room, positions in RECESSED.items():
            for x, y in positions:
                disc("trim", x, y, 2.75, 0, 0.5)
                disc("lit" if room not in ("living", "bed") else "ceiling", x, y, 2.125, 0.5, 0.75)
        vents = [(25, 20), (15.5, 206), (15.5, 313), (87, 213), (153.5, 103), (154, 361.5)]
        alarms = [(62, 96), (101, 235)]
    else:
        for x, y in FLUSH_MOUNTS:
            disc("alloy", x, y, 6.75, 0, 2.625)
            disc("lit", x, y, 6, 2.625, 3.75)
        # Six adjustable heads along the kitchen track.
        level.add("alloy", 32, 51.25, ceiling - 1.5, 116, 52.75, ceiling)
        disc("alloy", 74, 52, 2.875, 0, 1.875)
        for i in range(6):
            x = 36 + i * 15.25
            disc("black", x, 52, 0.5, 1.5, 4.375)
            disc("alloy", x, 52, 1.5, 4.375, 7.75)
            disc("lit", x, 52, 1.25, 7.75, 8)
        vents = [(114, 157), (179, 220), (181, 178)]
        alarms = [(163, 184), (209, 218), (113, 97)]
    for x, y in vents:
        level.add("trim", x - 6.25, y - 3.25, ceiling - 0.5, x + 6.25, y + 3.25, ceiling)
        for offset in (-2, -1, 0, 1, 2):
            v = y + offset
            level.add("steel", x - 5.25, v - 0.2, ceiling - 0.75, x + 5.25, v + 0.2, ceiling - 0.5)
    for x, y in alarms:
        disc("trim", x, y, 2.75, 0, 1.75)
        disc("putty", x, y, 2.25, 1.75, 2.125)
        disc("trim", x, y, 2, 2.125, 2.625)


def _switch(face, x, z, count=1):
    half = 1.5 + (count - 1) * 0.875
    face.panel("trim", x - half, x + half, z - 2.25, z + 2.25, 0, 0.25)
    for i in range(count):
        u = x + 1.75 * (i - (count - 1) / 2)
        face.panel("putty", u - 0.625, u + 0.625, z - 1.375, z + 1.375, 0.25, 0.375)
        face.panel("trim", u - 0.5, u + 0.5, z - 1.25, z + 1.25, 0.375, 0.625)


def _outlet(face, x, z):
    face.panel("trim", x - 1.375, x + 1.375, z - 2.25, z + 2.25, 0, 0.25)
    for h in (z - 0.8125, z + 0.8125):
        face.panel("trim", x - 0.6875, x + 0.6875, h - 0.625, h + 0.625, 0.25, 0.375)
        for u in (x - 0.25, x + 0.25):
            face.panel("steel", u - 0.0625, u + 0.0625, h - 0.125, h + 0.25, 0.375, 0.5)
        face.panel("steel", x - 0.125, x + 0.125, h - 0.5, h - 0.25, 0.375, 0.5)


def _wall_fittings(level, owner):
    level.group = owner + "/wall fittings"
    if owner == "unit_1a":
        _switch(WallRun(level, True, 58), 214.5, 48)
        _switch(WallRun(level, False, 126.5), 314, 48)
        _switch(WallRun(level, False, 79.75), 204, 48)
        _switch(WallRun(level, False, 79.75), 307, 48)
        _switch(WallRun(level, False, 75.25, -1), 207, 48)
        # Clear the Quick Revive machine on the west wall of the walk-in.
        for wall, lo, hi, z in (
            (WallRun(level, False, 0), 125.5, 185.75, 82),
            (WallRun(level, True, 185.75, -1), 22, 73, 68),
        ):
            wall.panel("trim", lo, hi, z, z + 0.75, 0, 12)
            wall.panel(
                "steel", lo, hi, z - 3.375, z - 2.125, 8.75, 10, "round_x" if wall.along_x else "round_y"
            )
            for u in (lo + 6, hi - 6):
                wall.panel("trim", u - 0.5, u + 0.5, z - 7.5, z, 0, 0.625)
                wall.panel("trim", u - 0.5, u + 0.5, z - 0.5, z, 0.625, 11)
                wall.panel("trim", u - 0.25, u + 0.25, z - 3.25, z - 0.5, 9.75, 10.25)
        return

    # Switches sit on the coat partition, clear of the movable peninsula
    # model used in the other units.
    peninsula = WallRun(level, False, 35.25)
    _switch(peninsula, 83.125, 43.25, 2)
    _outlet(peninsula, 90, 43.25)
    _switch(WallRun(level, True, 73.75, -1), 15, 43.25, 2)
    # Large grille above the folding doors, thermostat and chime by the
    # entrance, triple rocker above the sectional and the balcony switch.
    laundry = WallRun(level, False, 146.75, -1)
    laundry.panel("trim", 82, 110, 86, 98, 0, 0.625)
    for j in range(13):
        h = 87 + j * 0.8125
        laundry.panel("putty", 83, 109, h, h + 0.375, 0.625, 0.875)
    entry = WallRun(level, False, 0)
    _outlet(entry, 45, 15.5)
    entry.panel("trim", 167.75, 172, 83.5, 88.5, 0, 1.625)
    for j in range(6):
        h = 84.625 + j * 0.5625
        entry.panel("putty", 168, 171.75, h, h + 0.25, 1.625, 1.875)
    entry.panel("trim", 167, 172.5, 47.25, 51, 0, 1.375)
    entry.panel("black", 167.375, 172.125, 49.5, 50.5, 1.375, 1.625)
    _switch(entry, 169.75, 44.25)
    _switch(entry, 186.5, 44.25, 3)
    _switch(WallRun(level, False, 141.5), 248, 46, 2)
    balcony = WallRun(level, True, 290, -1)
    _switch(balcony, 124, 44.25)
    balcony.panel("trim", 122.5, 125.5, 13, 17.75, 0, 2.25)
    balcony.panel("pane", 122.625, 125.375, 17.75, 18.375, 0.5, 1.25)
