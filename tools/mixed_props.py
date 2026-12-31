"""Build the mixed-roll props from original geometry and painted color swatches.

Coordinates are in Radiant units. The casino games and small machines pivot
at the part players aim at. Each model needs just one material in the zone.
"""

from __future__ import annotations

import math
import random

if __package__:
    from . import roll_props
else:
    import roll_props


# An 8 by 4 atlas leaves a gutter around each swatch. The interiors are
# subtly lighter so edge trim, rounded caps and raised panels read at distance.
PALETTE = {
    "ink": (22, 24, 35), "coal": (42, 44, 54), "steel": (119, 130, 146), "silver": (191, 204, 219),
    "paper": (252, 240, 215), "white": (247, 252, 255), "sun": (255, 198, 63), "brass": (190, 122, 42),
    "teak": (119, 64, 36), "walnut": (78, 41, 30), "oak": (184, 133, 77), "clay": (172, 67, 42),
    "red": (236, 44, 60), "orange": (251, 102, 21), "peach": (255, 177, 112), "pink": (240, 60, 152),
    "violet": (159, 80, 227), "navy": (37, 43, 85), "denim": (53, 88, 133), "blue": (44, 131, 246),
    "cyan": (74, 226, 254), "ice": (189, 244, 253), "foam": (79, 205, 166), "lime": (176, 228, 77),
    "felt": (18, 106, 79), "leaf": (75, 158, 78), "pine": (24, 72, 48), "mint": (126, 211, 140),
    "cream": (237, 204, 145), "dust": (215, 176, 111), "sand": (240, 206, 148), "cedar": (153, 97, 68),
}
COLORS = tuple(PALETTE)
RGB = tuple(PALETTE.values())


def _paint(u, v):
    i, j = u * 8, v * 4
    tone = RGB[int(i) + int(j) * 8]
    shade = 1.02 - 0.38 * ((i % 1 - 0.5) ** 2 + (j % 1 - 0.5) ** 2)
    return tuple(round(c * shade) for c in tone)


def _cross(a, b, c):
    u, v, w = (b[i] - a[i] for i in range(3))
    x, y, z = (c[i] - a[i] for i in range(3))
    n = (v * z - w * y, w * x - u * z, u * y - v * x)
    length = math.hypot(*n)
    return tuple(round(t / length, 6) for t in n)


class Mesh:
    """Emit indexed OBJ with outward winding for the project's rigid writer."""

    def __init__(self):
        self.vertices = {}
        self.normals = {}
        self.coords = {}
        self.faces = []

    def _face(self, points, color, uv=None):
        normal = _cross(*points[:3])
        n = self.normals.setdefault(normal, len(self.normals) + 1)
        if uv is None:
            col = COLORS.index(color)
            uv = [((col % 8 + i) / 8, (col // 8 + j) / 4)
                  for i, j in ((.24, .24), (.76, .24), (.76, .76), (.24, .76))]
        indices = []
        for vertex, coord in zip(points, uv):
            point = tuple(round(k, 6) for k in vertex)
            v = self.vertices.setdefault(point, len(self.vertices) + 1)
            t = self.coords.setdefault(coord, len(self.coords) + 1)
            indices.append(f"{v}/{t}/{n}")
        self.faces.append([indices[0], indices[1], indices[2]])
        if len(indices) == 4:
            self.faces.append([indices[0], indices[2], indices[3]])

    def box(self, center, size, color):
        """Add a closed box. All sizes are full extents."""
        x, y, z = center
        a, b, c = (d * .5 for d in size)
        v = [(x + i * a, y + j * b, z + k * c)
             for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
        for corners in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                        (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)):
            self._face([v[i] for i in corners], color)

    def turn(self, center, profile, color, *, segments=24, axis="z", aspect=1):
        """Turn a (radius, height) profile. A radius of zero closes a cap."""
        x, y, z = center
        prev = []
        for radius, height in profile:
            row = []
            for i in range(segments):
                t = math.tau * i / segments
                p, q = radius * math.cos(t), radius * math.sin(t) * aspect
                if axis == "y":
                    row.append((x + p, y - height, z + q))
                elif axis == "x":
                    row.append((x + height, y + p, z + q))
                else:
                    row.append((x + p, y + q, z + height))
            if prev:
                for i in range(segments):
                    a, b, c, d = prev[i - 1], prev[i], row[i], row[i - 1]
                    if a == b:
                        self._face([a, c, d], color)
                    elif c == d:
                        self._face([a, b, c], color)
                    else:
                        self._face([a, b, c, d], color)
            prev = row

    def cylinder(self, center, radius, length, color, **kwargs):
        h = length * .5
        self.turn(center, [(0, -h), (radius, -h), (radius, h), (0, h)], color, **kwargs)

    def bulb(self, center, radius, height, color, **kwargs):
        rim = []
        for i in range(11):
            t = math.pi * i / 10
            rim.append((radius * math.sin(t) if 0 < i < 10 else 0, -height * math.cos(t)))
        self.turn(center, rim, color, **kwargs)

    def obj(self, name):
        rows = [f"o {name}", f"usemtl {name}_paint"]
        for prefix, entries in (("v", self.vertices), ("vt", self.coords), ("vn", self.normals)):
            rows.extend(f"{prefix} " + " ".join(str(k) for k in item) for item in entries)
        rows.extend("f " + " ".join(tri) for tri in self.faces)
        return "\n".join(rows) + "\n"


def _flush(m):
    # An illuminated ceramic valve on the existing bathroom fixtures.
    m.turn((0, 0, 0), [(0, -7), (2.1, -7), (2.1, -3), (5, -2),
                       (5.2, -1), (5.2, 0), (0, 0)], "steel")
    m.cylinder((0, 0, .14), 4.4, .6, "cyan")
    m.cylinder((0, 0, .55), 3.1, .65, "white")
    m.box((4.5, 0, 1), (8, 1.7, 1.2), "silver")
    m.bulb((8.6, 0, 1), 1.7, 1.5, "blue", segments=12)


def _slot(m):
    m.box((0, 0, -30), (23, 14, 23), "walnut")
    m.box((0, 0, -40), (25.5, 16, 4), "brass")
    m.box((0, -7.1, -29), (19, .8, 13), "teak")
    m.cylinder((0, -7.8, -29), 5, .9, "brass", axis="y", segments=6)
    m.cylinder((0, -8.25, -29), 3.7, .5, "red", axis="y", segments=6)
    m.box((0, 0, 0), (25, 15, 39), "walnut")
    m.box((0, -7.6, 4), (23, 1, 22), "ink")
    for x in (-12, 12):
        m.box((x, -7.7, 0), (1.4, .8, 39), "brass")
    for x in (-7, 0, 7):
        m.box((x, -8.2, 4), (6, .7, 10), "paper")
        m.box((x, -8.7, 7), (4, .5, 1), "red")
        for j in range(6):
            m.box((x + 1.4 - .53 * j, -8.7, 6 - j), (1.1, .5, 1.2), "red")
    for x in range(-10, 11, 2):
        m.cylinder((x, -7.8, 17), .67, .9, "sun", axis="y", segments=10)
    m.box((0, -9, -8), (23, 8, 2.4), "brass")
    for i, color in zip((-7, 0, 7), ("red", "foam", "red")):
        m.cylinder((i, -11, -6.3), 1.6, 1.2, color)
    m.box((0, -8, -14), (15, 1.5, 4), "steel")
    m.box((0, -9, -14), (13, .5, 2.7), "ink")
    m.cylinder((14, -3, -3), 3, 5, "brass", axis="x")
    m.cylinder((15, -3, 4), 1, 15, "silver")
    m.bulb((15, -3, 13), 2.6, 2.6, "red")


def _speaker(m):
    m.box((0, 0, 0), (16, 10, 22), "ink")
    m.box((0, -5, 0), (14.5, .6, 20), "coal")
    for z, radius in ((-3.7, 5.7), (6, 2.65)):
        m.cylinder((0, -5.4, z), radius, .55, "sun", axis="y")
        m.turn((0, -5, z), [(0, .65), (radius * .6, .85), (radius * .88, 1.7),
                             (radius * .93, 1.2), (radius * .93, 1), (0, 1)],
               "ink", axis="y")
        m.cylinder((0, -6.75, z), radius * .35, .45, "steel", axis="y")
    m.box((5.3, -5.5, 8.2), (1.6, .6, .7), "red")


def _visor(m, x, y, z, width, color):
    m.bulb((x, y, z), width, width * 1.04, color, aspect=.9, segments=16)
    m.box((x, y - width * .81, z), (width * 1.49, 1.76, width * .69), "ink")
    for direction in (-1, 1):
        m.box((x + direction * width * .38, y - width * .81 - .95, z), (1.6, .35, 1.8), "cyan")


def _table(m, *, dice=False):
    # The two games share a dealer design. Cards and dice are physical pieces.
    m.cylinder((0, 1, -2.7), 21, 4, "walnut", aspect=.59, segments=44)
    m.cylinder((0, 1, -.4), 21.2, 1, "brass", aspect=.59, segments=44)
    m.cylinder((0, 1, .35), 20.5, .6, "felt", aspect=.58, segments=44)
    m.cylinder((0, 8, 8), 6, 14, "navy")
    m.box((0, 2.3, 8), (3.5, 1.2, 10), "paper")
    for x in (-1, 1):
        m.box((1.2 * x, 1.5, 11), (1.9, .7, 1.7), "red")
        m.box((7 * x, 4.1, 8), (3, 4, 11), "denim")
        m.bulb((7 * x, 1, 3), 2.4, 2, "paper", segments=10)
    _visor(m, 0, 7, 19, 5.2, "silver")
    if dice:
        for x, pips in ((-3.3, (-1, 0, 1)), (3.3, (-1, 1))):
            m.box((x, -5.25, 3), (4.6, 4.6, 4.6), "red")
            for p in pips:
                m.cylinder((x + p, -7.65, 3 + p), .4, .25, "paper", segments=8, axis="y")
                m.cylinder((x - p, -5.25 + p, 5.4), .4, .25, "paper", segments=8)
    else:
        for x, suit in ((-3, "red"), (3, "ink")):
            m.box((x, -5, .86), (5, 7, .32), "paper")
            m.cylinder((x, -5, 1.09), 1.4, .2, suit, segments=4)
            for side in (-1, 1):
                m.cylinder((x + side * 1.55, -5 + side * 2.5, 1.08), .4, .2, suit, segments=4)
    for side in (-1, 1):
        for i in range(5):
            m.cylinder((side * 13, -3, 1.1 + .72 * i), 2, .7,
                       ("red", "paper", "sun", "blue", "paper")[i], segments=18)


def _shelf(m):
    m.box((0, 6, 28), (62, 1, 56), "walnut")
    for x in (-30, 30):
        m.box((x, 0, 28), (2, 13, 56), "teak")
    rng = random.Random(18)
    colors = ("paper", "red", "sun", "denim", "leaf", "cream", "teak", "clay")
    for z in (1, 19, 37, 55):
        m.box((0, 0, z), (61, 14, 2), "oak")
        if z == 55:
            break
        x = -27
        while x < 25:
            h = rng.uniform(9, 15.6)
            d = rng.uniform(2, 4)
            m.box((x, 0, z + 1 + h * .5), (d, 10, h), rng.choice(colors))
            m.box((x, -5.05, z + 2.6), (d * .79, .2, .8), "brass")
            x += d + .1


def _rug(m):
    for i, color in enumerate(("teak", "cream", "red", "cream", "denim")):
        m.box((0, 0, .08 * i), (99 - 6 * i, 136 - 6 * i, .16), color)
    for x in (-42, 42):
        for y in range(-54, 55, 12):
            m.cylinder((x, y, .4), 3.3, .2, "cream", segments=4)
    for i, color in enumerate(("paper", "clay", "sun", "navy", "paper")):
        m.cylinder((0, 0, .46 + i * .05), 34 - i * 7.2, .1, color, segments=8, aspect=1.45)
    for end in (-1, 1):
        for x in range(-48, 49, 3):
            m.box((x, 69 * end, 0), (1, 5, .15), "cream")


def _worker(m):
    for x in (-9, 9):
        for y in (-6, 6):
            m.cylinder((x, y, 4), 4, 4.2, "coal", axis="x")
    m.box((0, 0, 10), (27, 20, 6), "steel")
    m.box((0, 0, 22), (22, 17, 20), "orange")
    m.box((0, -8.7, 22), (20, .8, 4), "paper")
    m.cylinder((0, 0, 34), 6, 7, "coal")
    _visor(m, 0, 0, 44, 9.5, "steel")
    m.cylinder((0, -2, 49), 11.6, 1.3, "sun", aspect=.94)
    m.bulb((0, 0, 49), 10.5, 6.9, "sun")
    m.cylinder((0, 0, 56), 2.8, 4, "orange")
    for side in (-1, 1):
        m.box((side * 13, 0, 25), (4, 6, 12), "coal")
        m.box((side * 13, -6, 21), (5, 11, 5), "sun")
        m.box((side * 13, -14, 21), (6, 5, 6), "silver")
    m.box((0, -14, 22), (23, 3, 17), "orange")
    for z in (17, 27):
        m.box((0, -15.6, z), (21, .3, 1), "coal")
    m.box((0, -16, 23.75), (2, .7, 4.3), "ink")
    m.box((0, -16, 20), (2, .7, 1.4), "ink")


def _treadmill(m):
    m.box((0, 0, -10), (34, 58, 3.3), "coal")
    m.box((0, 0, -8.1), (28, 56, .6), "ink")
    for y in range(-24, 26, 8):
        m.box((0, y, -7.7), (28, .65, .17), "steel")
    for x in (-16, 16):
        m.box((x, 0, -7.8), (2, 58, 1.2), "orange")
        m.box((x, 24, 7), (2, 2, 34), "steel")
        m.box((x, 15, 24), (2, 21, 3), "coal")
    m.box((0, 24, 26), (35, 5, 7), "coal")
    m.box((0, 21.4, 26), (27, .5, 5.8), "ink")
    for x in range(-12, 13, 3):
        m.box((x, 21, 26), (1.5, .5, 2.3), "lime" if x < 7 else "red")


def _target(m):
    # Centre is the bullseye, also the point used by the aim test.
    m.cylinder((0, 0, 0), 15, 1.4, "brass", axis="y", segments=40)
    for i, tone in enumerate(("red", "white", "red", "white", "red")):
        m.cylinder((0, -.8 - i * .15, 0), 14 - i * 2.7, .3, tone, axis="y", segments=40)
    m.cylinder((0, 0, 15), 16, 1.3, "walnut", aspect=.42)
    m.turn((0, 0, 15), [(0, 0), (9, 0), (7, 7), (6, 7.8), (0, 7.8)], "teak")
    m.cylinder((0, 0, 17), 8.82, 2, "ink")


def _forge(m):
    m.box((0, 1.5, -6), (30, 15, 17), "navy")
    m.box((0, 1.5, 3), (31, 15, 2), "steel")
    for z in (-10, -5, 0):
        m.box((0, -6.4, z), (27, 1.2, 4.3), "denim")
        m.box((0, -7.4, z + .7), (23, .8, .9), "silver")
    for x, z in ((-6, 6), (6, 6), (0, 10)):
        m.box((x, 1.5, z), (11, 8, 4), "silver")
        m.box((x, 1.5, z + 2.1), (7, 3, .4), "steel")


def _cactus(m):
    m.cylinder((0, 0, 2), 11, 3.8, "dust", segments=21)
    m.turn((0, 0, 0), [(0, 0), (5, 0), (6, 8), (5.4, 53), (4.2, 56), (2, 58), (0, 58)], "leaf")
    for direction, z in ((-1, 19), (1, 31)):
        m.cylinder((direction * 8, 0, z), 3.6, 12, "leaf", axis="x")
        m.cylinder((direction * 13, 0, z + 7), 3.65, 16, "leaf")
        m.bulb((direction * 13, 0, z + 15), 3.7, 3.1, "mint", segments=12)
        m.bulb((direction * 13, 0, z + 17), 2.4, 3.1, "pink", segments=12)
    for i in range(8):
        s = math.sin(math.tau * i / 8)
        c = math.cos(math.tau * i / 8)
        m.cylinder((5.3 * s, 5.3 * c, 31), .71, 44, "mint", segments=6)
        for k in range(6):
            m.turn((6.2 * s, 6.2 * c, 8 + k * 7 + (i % 2) * 3.5),
                   [(0, 0), (.63, 0), (0, 3)], "cream", segments=5)
    m.bulb((0, 0, 59), 3.2, 3.4, "pink", segments=12)


def _balloons(m):
    for x, y, z, tone in ((-12, -5, 18, "pink"), (10, -5, 4, "cyan"), (2, 11, 27, "sun")):
        m.turn((x, y, z), [(0, -15), (2, -15), (1, -13), (5, -10), (8, -6),
                           (10, 0), (9, 5), (7.2, 8), (4.5, 10), (0, 11)], tone)
        m.cylinder((x, y, z - 36), .21, 43, "cream", segments=5)
        m.bulb((x - 4, y - 7.9, z + 4), 1.26, 2.15, "white", segments=8)


def _crowd(m):
    for x, y, z, color, side in ((-16, 0, 0, "violet", -1), (0, 7, 5, "blue", 1), (16, -2, 0, "pink", 1)):
        for i in (-1, 1):
            m.cylinder((x + i * 4, y, 14 + z), 3, 26, "ink", segments=10)
            m.box((x + i * 4, y - 2, 3 + z), (6.2, 11, 5), color)
        m.turn((x, y, 26 + z), [(0, 0), (7.8, 0), (7.5, 7), (9, 18), (7, 22), (0, 22)],
               "navy", aspect=.67, segments=16)
        m.cylinder((x, y, z + 40), 8.7, 2.1, color, aspect=.68, segments=16)
        _visor(m, x, y, 54 + z, 6.6, "coal")
        for i in (-1, 1):
            h = 13 if i == side else 6
            m.cylinder((x + i * 9, y, 40 + h * .5 + z), 2.3, h + 3, "coal", segments=10)
            m.cylinder((x + i * 9, y, 43 + h + z), 2.4, 1.8, color, segments=10)
        m.cylinder((x + side * 9, y, 64 + z), 1.1, 14, "cyan", segments=10)


def _booster(m):
    m.box((0, 0, -9), (24, 16, 6), "coal")
    m.box((0, 5, -1), (22, 6, 20), "red")
    m.box((0, 0, 10), (24, 16, 5), "ink")
    for i, color in zip((-7, 0, 7), ("pink", "lime", "cyan")):
        m.cylinder((i, -2.5, 1), 2.8, 13, color)
        for z in (-5, 7):
            m.cylinder((i, -2.5, z), 3, 1.6, "steel")
        m.box((i, -8.2, -9), (4, .8, 1.8), color)
    m.bulb((0, 0, 13), 3, 3.6, "orange", segments=14)


def _album(m):
    m.box((0, 0, 0), (46, 4, 34), "brass")
    m.box((0, -2, 0), (44, .6, 32), "navy")
    tiers = ("silver", "mint", "blue", "violet", "sun")
    for row in range(3):
        for col in range(5):
            m.box((-16 + col * 8, -2.5, -10 + row * 10), (7.6, .4, 9.6), tiers[col])
            m.box((-16 + col * 8, -2.8, -10 + row * 10), (6.7, .2, 8.7), "ink")
    m.box((0, -4, -17), (33, 8, 3.5), "violet")
    m.box((0, -8, -17), (19, .4, 1.3), "ink")


def _card(m):
    m.box((0, 0, 0), (6.6, .35, 8.6), "sun")
    m.box((0, -.23, 0), (5.7, .1, 7.8), "violet")
    m.cylinder((0, -.35, .5), 2.4, .17, "ice", axis="y", segments=5)
    m.cylinder((0, -.47, .6), 1.45, .15, "pink", axis="y", segments=5)
    m.box((0, -.4, -2.7), (4.4, .16, .8), "white")


def _gate(m, width=114):
    edge = width / 2 - 1.5
    for x in range(3 - width // 2, width // 2, 6):
        m.cylinder((x, 0, 51), .77, 100, "steel", segments=8)
    for z in range(4, 105, 16):
        m.cylinder((0, 0, z), .6, width - 2, "silver", axis="x", segments=8)
    for side in (-1, 1):
        m.box((side * edge, 0, 52), (3, 4, 104), "coal")
    for z in (7, 88):
        m.box((0, 0, z), (width, 3, 5), "orange")
        for x in range(4 - width // 2, width // 2 - 1, 8):
            m.box((x, 0, z), (4, 3.4, 5.1), "ink")


def _rain(m):
    # Two sheets chase one another a quarter-second apart, so a long
    # fall uses two moving entities regardless of player count.
    rng = random.Random(820)
    for _ in range(890):
        x, y = rng.uniform(-231, 231), rng.uniform(-199, 199)
        z = rng.uniform(0, 505)
        h = rng.uniform(7, 14)
        color = rng.choice(("ice", "silver", "cyan"))
        a, b, c = (x, y + .44, z), (x - .41, y - .32, z), (x + .41, y - .32, z)
        tip = (x - 1.5, y, z + h)
        for face in ((a, c, b), (a, b, tip), (b, c, tip), (c, a, tip)):
            m._face(face, color)


def _sand(m):
    # Only the apartment floorplates receive sand upstairs. Avoid a false
    # walkable surface spanning the open courtyard or crossing the stairs.
    for x, y, u, v, floor in ((-480, -555, 610, 454, 0), (-480, -345, -75, 180, 192),
                              (198, -82, 610, 454, 192)):
        p, q, r, s = x - 65, y + 54, u - 65, v + 54
        m._face([(p, q, floor), (r, q, floor), (r, s, floor), (p, s, floor)],
                None, [(p / 104, q / 104), (r / 104, q / 104),
                       (r / 104, s / 104), (p / 104, s / 104)])


def _sand_color(u, v):
    ridges = math.sin(math.tau * (v * 8 + u * 2) + .82 * math.sin(math.tau * (v + u)))
    dune = math.cos(math.tau * (v - u))
    wave = round(10 * ridges + 6 * dune)
    return 235 + wave, 199 + wave, 144 + wave


def _water(m):
    def corner(i, j):
        return (i * 36 - 576, j * 36 - 540, .63 * math.sin(i * 1.9 + j * 1.7))

    for a in range(32):
        for b in range(30):
            polygon = [corner(a, b), corner(a + 1, b), corner(a + 1, b + 1), corner(a, b + 1)]
            m._face(polygon, None, [(x / 143, y / 143) for x, y, _ in polygon])


def _water_color(u, v):
    # Repeat across the sheet. Integer frequencies keep tile edges continuous.
    wave = math.cos(math.tau * (3 * u + v) + 2 * math.sin(math.tau * v))
    crest = math.sin(math.tau * (3 * v - u) + 1.7 * math.sin(math.tau * (3 * u + v)))
    tint = int((crest + wave) * 12) + (42 if crest * wave > .83 else 0)
    return 41 + tint, 137 + tint, 171 + tint, 122 + tint


def _water_image():
    rgba = bytearray()
    for y in range(128):
        for x in range(128):
            rgba.extend(_water_color((x + .5) / 128, 1 - (y + .5) / 128))
    return roll_props._rgb_tiff(128, rgba, alpha=True)


# Key, function, surface, optional emission for markers visible in a blackout.
BUILDERS = (
    ("flush", _flush, "metal", .36),
    ("slot", _slot, "metal", .21),
    ("speaker", _speaker, "metal", .21),
    ("blackjack", _table, "wood", .1),
    ("craps", lambda m: _table(m, dice=True), "wood", .1),
    ("shelf", _shelf, "wood", 0),
    ("rug", _rug, "cloth", 0),
    ("worker", _worker, "metal", .21),
    ("treadmill", _treadmill, "rubber", .15),
    ("target", _target, "metal", .83),
    ("forge", _forge, "metal", .25),
    ("cactus", _cactus, "foliage", .16),
    ("balloons", _balloons, "plastic", .16),
    ("crowd", _crowd, "metal", .67),
    ("booster", _booster, "metal", .29),
    ("album", _album, "metal", .26),
    ("card", _card, "plastic", .64),
    ("gate", _gate, "metal", .22),
    ("rain", _rain, "plastic", .47),
    ("sand", _sand, "rock", 0),
    ("water", _water, "plastic", 0),
    ("gate_short", lambda m: _gate(m, 84), "metal", .22),
)
MODELS = tuple("nb_m_" + key for key, *_ in BUILDERS)


def assets():
    for i, (key, make, surface, light) in enumerate(BUILDERS):
        mesh = Mesh()
        make(mesh)
        spec = {"surface": surface}
        if light:
            spec["emission"] = light
        if key == "water":
            pixels = _water_image()
            spec["gloss"] = [8, 12]
            spec["sheer"] = True
        elif key == "sand":
            pixels = roll_props._finish(_sand_color, 846)
        else:
            pixels = roll_props._finish(_paint, 704 + i, 128)
        yield MODELS[i], mesh.obj(MODELS[i]), pixels, spec
