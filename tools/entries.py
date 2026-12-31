"""Boarded window geometry and the marker frames used by the BO3 stager.

Each center is on the wall axis in the complex plan. Yaw points *into* the
playable room. The model pivot of the local wood receiver faces south at
zero yaw, 8 units inside the wall. Keep the sill and the actor approach at
the same heights as the stock traversal.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Window:
    name: str
    zone: str
    wall: str
    x: float
    y: float
    upper: bool
    yaw: int

    def marker(self, xy, storey):
        return {
            "id": self.name,
            "zone": self.zone,
            "origin": [*xy(self.x, self.y), storey if self.upper else 0],
            "yaw": self.yaw,
        }


WINDOWS = (
    Window("lounge", "start_zone", "unit_1a/w19", 273.5, 234, False, 180),
    Window("bath", "start_zone", "unit_1a/w8", -3, 235, False, 0),
    Window("pantry", "zone_kitchen", "unit_1a/w25", 245, 493, False, 90),
    Window("workshop", "zone_garage", "unit_1a/w25", 333, 493, False, 90),
    Window("yard", "zone_garden", "court/south", 413, 188, False, 90),
    Window("landing", "zone_garden", "court/north", 415, -168, True, 270),
    Window("east", "zone_unit_1b", "unit_1b/wall 0", 632, -186, False, 270),
    Window("studio", "zone_unit_2a", "unit_2a/wall 2", 73, 353, True, 90),
    Window("bed", "zone_unit_2b", "unit_2b/w26", 662, 191.25, True, 90),
)
DIRECTIONS = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
WIDTH, SILL, LINTEL = 64, 35, 123


def back(window):
    # The two perpendicular passages between 1A and the yard must not meet.
    return 139 if window["id"] == "lounge" else 176


def lanes(window):
    return ((-23, back(window) - 47), (23, back(window) - 35))


def local(window, side, depth, height=0):
    """Window coordinates in world units. Positive depth goes outdoors."""
    x, y, z = window["origin"]
    u, v = DIRECTIONS[window["yaw"]]
    return [round(x - depth * u - side * v, 4), round(y - depth * v + side * u, 4), z + height]


def apertures(run, cuts, scale):
    """Replace a sash at the same spot or cut a new opening through the wall."""
    dx, dy, _ = run.level.offset
    for entry in WINDOWS:
        if entry.wall != run.level.group:
            continue
        cx, cy = entry.x - dx, entry.y - dy
        center, line = (cx, cy) if run.along_x else (cy, cx)
        if line != run.line:
            raise ValueError(f"Window {entry.name} left its wall")
        half = WIDTH / (2 * scale)
        a, b = center - half, center + half
        kept = []
        for cut in cuts:
            if cut[0] >= b or cut[1] <= a:
                kept.append(cut)
            elif cut[2] != "window":
                raise ValueError(f"Window {entry.name} intersects a door")
        cuts = [*kept, (a, b, "barricade", SILL / scale, LINTEL / scale)]
    return cuts


def court(scene, scale, storey):
    """Open the yard wall and the high stair landing onto service corridors."""
    for name, left, right in (("yard", 276.5, 452), ("landing", 386, 446)):
        win = next(w for w in WINDOWS if w.name == name)
        side = WIDTH / (2 * scale)
        lo, hi = win.x - side, win.x + side
        z = storey if win.upper else 0
        scene.group = win.wall
        for a, b in ((left, lo), (hi, right)):
            if win.upper:
                scene.add("brick", a, win.y - 3, 106, b, win.y + 3, z + 132)
            else:
                scene.add("brick", a, win.y - 3, -12, b, win.y + 3, 99)
                scene.add("cement", a, win.y - 3.5, 99, b, win.y + 3.5, 106)
                scene.add("clip", a, win.y - 3, 106, b, win.y + 3, 396)
        scene.add("brick", lo, win.y - 3, 106 if win.upper else -12, hi, win.y + 3, z + SILL)
        scene.add("cement", lo, win.y - 3, z + LINTEL, hi, win.y + 3, z + 132)
        scene.add("clip", lo, win.y - 3, z + 132, hi, win.y + 3, 396)
        if win.upper:
            for a, b in ((left, lo), (hi, right)):
                scene.add("clip", a, win.y - 3, z + 132, b, win.y + 3, 396)
        else:
            for x in (lo - 5, hi):
                scene.add("brick", x, win.y - 3, 106, x + 5, win.y + 3, 132)


def surround(scene, window):
    """A recessed utility hall outside each apartment, inaccessible to players."""
    scene.group = "entry/" + window["id"]

    def block(finish, x, y, z, u, v, h):
        p, q = local(window, x, y, z), local(window, u, v, h)
        scene.raw(finish, (*map(min, p, q), *map(max, p, q)))

    # The barrier and board animations are provided only by the installed tools.
    # A player-only clip prevents vaulting into the service hall or sitting
    # on the sill. Bullets and the stock zombie traverse still pass through.
    block("window_clip", -32, -5, SILL, 32, 5, LINTEL)
    frame = "trim" if window["zone"] != "zone_garage" else "alloy"
    for s in (-1, 1):
        a, b = sorted((32 * s, 36 * s))
        block(frame, a, -6.3, SILL - 4, b, -4.5, LINTEL + 4)
        block("steel", a, 4.5, SILL - 3, b, 6.5, LINTEL + 4)
    block(frame, -32, -6.3, LINTEL, 32, -4.5, LINTEL + 4)
    block("oak", -32, -7, SILL - 3, 32, -4.5, SILL)
    block("steel", -32, 4.5, LINTEL, 32, 6.5, LINTEL + 4)
    # Wide enough for two actors to pass each other behind a barricade.
    # Finish the outside wall over the window for a clean silhouette.
    rear = back(window)
    block("slab", -57, 4.5, -10, 57, rear, 0)
    block("cement", -57, 4.5, 121, 57, rear, 127)
    block("siding_cool", -57, rear - 5, 0, 57, rear, 121)
    for a, b in ((-57, -52), (52, 57)):
        block("siding", a, 4.5, 0, b, rear - 5, 121)
    for x in (-49, 47):
        block("steel", x, 16, 0, x + 2, 19, 118)
        block("alloy", x, rear - 20, 0, x + 2, rear - 16, 118)
    # Two dark utility doors at the far end, wired lights above them.
    for x in (-23, 23):
        block("steel", x - 22, rear - 7, 0, x + 22, rear - 5, 96)
        block("pane", x - 20, rear - 8, 0, x + 20, rear - 7, 94)
        for i in range(5):
            block("alloy", x - 13, rear - 8.25, 62 + i * 3, x + 13, rear - 8, 63 + i * 3)
        block("rust", x + 13, rear - 10, 39, x + 16, rear - 8, 46)
    block("black", -19, 60, 117, 19, 69, 121)
    block("lit", -17, 61, 116, 17, 68, 117)
