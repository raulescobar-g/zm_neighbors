"""Build the mixed-roll props from original geometry and painted color swatches.

Coordinates are in Radiant units. The casino games and small machines pivot
at the part players aim at. The exporter binds finishes to each painted region.
"""

from __future__ import annotations

import math
import random

if __package__:
    from . import event_finishes, playing_cards, roll_props
    from .event_mesh import Mesh
else:
    import event_finishes
    import playing_cards
    import roll_props
    from event_mesh import Mesh


def _bezel(m, x, y, z, r, color="silver", *, segments=28):
    """Rolled face trim, open in the centre for a dial, speaker or lamp."""
    m.turn((x, y, z), [(r * a, r * b) for a, b in (
        (1, -.02), (1, .04), (.98, .09), (.93, .115), (.89, .09),
        (.88, .025), (.88, -.02), (1, -.02)
    )], color, axis="y", segments=segments)


def _screws(m, xs, y, zs, *, radius=.24, color="silver"):
    for x in xs:
        for z in zs:
            m.cylinder((x, y, z), radius, .11, color, axis="y", segments=8, smooth=False)
            m.box((x, y - .064, z), (radius * 1.34, .061, max(.062, radius * .34)), "ink")


def _gauge(m, x, y, z, radius, *, angle=1.04):
    _bezel(m, x, y, z, radius, segments=24)
    m.cylinder((x, y, z), .91 * radius, .08 * radius, "paper", axis="y")
    for i in range(13):
        a = math.pi * (1.24 - i * 1.48 / 12)
        p, q = radius * math.cos(a), radius * math.sin(a)
        k = .59 if i % 3 == 0 else .71
        m.rod((x + p * k, y - .043 * radius, z + q * k),
              (x + p * .83, y - .043 * radius, z + q * .83),
              .025 * radius, "red" if i > 9 else "ink", segments=5)
    m.rod((x, y - .06 * radius, z),
          (x + .71 * radius * math.cos(angle), y - .06 * radius, z + .71 * radius * math.sin(angle)),
          .043 * radius, "clay", segments=7)
    m.cylinder((x, y - .077 * radius, z), radius * .115, .14 * radius, "coal",
               segments=12, axis="y")


def _flush(m):
    # Leave room for the raised seat hinge and the front of the tank lid.
    m.turn((0, 0, 0), [(0, -.25), (3.8, -.25), (3.94, .08), (3.89, .5),
                       (3.68, .88), (3.5, .93), (3.32, .78), (0, .78)], "silver", segments=36)
    # The stock tank lid already has a low ceramic push button. Leave it
    # covered even when the new spring-loaded cap is fully depressed.
    m.cylinder((0, 0, 1.18), 3.38, .9, "ink", segments=36)
    m.turn((0, 0, 1.61), [(0, 0), (3.23, 0), (3.23, .26), (3.06, .48),
                         (2.55, .68), (1.36, .75), (0, .76)], "blue", segments=36)
    m.turn((0, 0, 2.09), [(3.05, -.04), (3.02, .05), (2.9, .13), (2.78, .14),
                          (2.76, .06), (3.05, -.04)], "ice", segments=36)
    m.cylinder((0, 0, 2.36), 2.26, .16, "navy", segments=32)
    for i in range(3):
        x = (i - 1) * 1.06
        m.turn((x, 0, 2.45), [(0, -.06), (.32, -.06), (.31, .07), (.15, .15), (0, .17)],
               "ice", aspect=1.45 if i == 1 else 1, segments=12)
    for i in range(24):
        a = math.tau * i / 24
        m.cylinder((3.89 * math.cos(a), 3.89 * math.sin(a), .36), .088, .46,
                   "steel", segments=5)


def _slot(m):
    # A floor-standing, mechanically operated fruit machine. The money tray,
    # casting and control deck project towards the customer (local -Y).
    m.bevel((0, 0, -40.88), (25.8, 18.8, 2.24), .44, "coal")
    m.bevel((0, 0, -39.32), (25, 18, 1.2), .29, "brass")
    m.bevel((0, 0, -24.1), (23, 16, 29.6), .97, "walnut")
    m.bevel((0, -8, -25), (19.4, 1.2, 22.8), .54, "brass")
    m.bevel((0, -8.38, -25), (18.4, 1, 21.8), .43, "teak")
    m.bevel((0, -8.72, -26), (15.5, .8, 13.2), .35, "walnut")
    for side in (-1, 1):
        m.rod((side * 10.62, -7.76, -38.7), (side * 10.62, -7.76, -9.7), .36, "brass")
        for i in range(4):
            m.box((side * 4.1, -9.23, -24 - i * 1.17), (5.5, .35, .61), "ink")
            m.box((side * 4.1, -9.42, -23.68 - i * 1.17), (5.5, .33, .14), "brass")
    m.bevel((0, -9.3, -16.9), (15.7, 3.24, 4.1), .48, "steel")
    m.box((0, -10.96, -16.7), (14.4, .3, 2.87), "ink")
    m.bevel((0, -11.6, -18.5), (15.8, 4.53, 1.24), .26, "silver")
    m.bevel((0, -13.45, -17.8), (15.8, .98, 1.26), .32, "brass")
    m.bevel((0, 0, 4.9), (24.6, 17, 30), 1.3, "walnut", segments=3)
    m.bevel((0, -8.25, 4.9), (23.8, 2.2, 28.4), .84, "brass")
    m.bevel((0, -9.14, 4.95), (22.85, 1.1, 27.35), .5, "clay")
    m.bevel((0, -9.57, 3.8), (21.85, .91, 15.43), .41, "coal")
    for x in (-7, 0, 7):
        m.bevel((x, -9.97, 3.8), (6.79, .64, 13.94), .27, "brass")
        m.box((x, -10.25, 3.8), (6.25, .25, 13.45), "ink")
        # The independently turning drums emerge through this aperture.
        # Leave enough depth to mask the neighbouring numbers on each reel.
        for side in (-1, 1):
            m.bevel((x, -10.48, 3.8 + side * 5.02), (5.98, .52, 2.91), .19, "coal", segments=1)
            m.rod((x - 2.67, -10.77, 3.8 + side * 3.73),
                  (x + 2.67, -10.77, 3.8 + side * 3.73), .13, "brass", segments=8)
    # Glazed marquee, brass medallion, retention bolts and incandescent bulbs.
    m.bevel((0, -9.74, 14.5), (21.8, .73, 5.7), .31, "walnut")
    for x in (-9.1, -7.15, -5.2, -3.25, 3.25, 5.2, 7.15, 9.1):
        m.cylinder((x, -10.07, 14.7), .95, .44, "brass", axis="y", segments=12)
        m.turn((x, -10.27, 14.7), [(0, 0), (.71, 0), (.67, .26), (.43, .57), (0, .7)],
               "paper" if abs(x) > 6 else "sun", axis="y", segments=10)
    m.cylinder((0, -10.17, 14.7), 2.49, .62, "brass", axis="y")
    m.cylinder((0, -10.53, 14.7), 2.09, .3, "clay", axis="y")
    m.cylinder((0, -10.74, 14.7), 1.52, .24, "sun", axis="y", segments=4, smooth=False)
    m.bevel((0, -4.05, -9.55), (25.7, 20.7, 2.1), .64, "brass")
    m.bevel((0, -11.6, -8.44), (21.2, 4.74, .66), .28, "ink")
    for x, color in ((-6.9, "clay"), (0, "foam"), (6.9, "clay")):
        m.cylinder((x, -11.89, -8.09), 1.96, .47, "silver", segments=20)
        m.turn((x, -11.89, -7.87), [(0, -.04), (1.65, -.04), (1.64, .5), (1.42, .77),
                                   (.96, .85), (0, .89)], color, segments=18)
    _screws(m, (-9.9, 9.9), -9.73, (-5.9, 18.1))
    m.cylinder((13.15, -3, -2), 3.26, 3.16, "brass", axis="x")
    m.cylinder((14.96, -3, -2), 2.52, 1, "steel", axis="x")
    m.rod((14.98, -3, -1.43), (14.98, -6.78, 10.94), .68, "silver")
    m.rod((14.98, -5.94, 8.12), (14.98, -6.78, 10.94), 1.03, "brass")
    m.bulb((14.98, -7.2, 12.2), 2.27, 2.38, "clay", segments=18)


def _reel(m):
    # M04 is installed facing east. Author one drum on the world Y axis
    # so the engine can turn it with RotatePitch, independent of cabinet yaw.
    # Positive pitch brings the next number above the window down to centre.
    strokes = ("abcdef", "bc", "abged", "abgcd", "fgbc",
               "afgcd", "afgecd", "abc", "abcdefg", "abfgcd")
    radius = 9.5

    def patch(a, b, left, right, r, color, shear=0):
        coords = []
        normals = []
        for angle, y in ((a, left), (a, right), (b, right), (b, left)):
            c, s = math.cos(angle), math.sin(angle)
            coords.append((r*c, y + (shear if angle == b else 0), r*s))
            normals.append((c, 0, s))
        m._face(coords, color, normals=normals)

    def mark(center, u, v, width, height, color):
        # Subdivide the long strokes to follow the drum and keep the embossing
        # clear of the paper beneath it at every angle, including grazing views.
        count = max(1, math.ceil(height/.72))
        for i in range(count):
            a = center + (v + (i/count-.5) * height) / radius
            b = center + (v + ((i+1)/count-.5) * height) / radius
            patch(a, b, u - width*.5, u + width*.5, radius+.055, color)

    for i, segments in enumerate(strokes):
        center = (i - 7) * math.tau / 10
        for j in range(-6, 6):
            a, b = center + j * math.pi/60, center + (j+1) * math.pi/60
            patch(a, b, -2.85, 2.85, radius, "paper" if -5 <= j < 5 else "cream")
        if i == 7:
            # The jackpot mark has a sloping stem and a serifed crossbar.
            mark(center, 0, 1.89, 3.81, .82, "clay")
            mark(center, -1.56, 1.21, .69, .49, "clay")
            for j in range(7):
                a, b = (center + (k * .531 - 2.27) / radius for k in (j, j+1))
                y = -1.17 + j * .303
                patch(a, b, y, y + .94, radius+.055, "clay", shear=.303)
            segments = ""
        for code, u, v in (("a", 0, 1.99), ("d", 0, -1.99), ("g", 0, 0)):
            if code in segments:
                mark(center, u, v, 2.91, .57, "clay")
        for code, u, v in (("b", 1.39, 1), ("c", 1.39, -1), ("e", -1.39, -1), ("f", -1.39, 1)):
            if code in segments:
                mark(center, u, v, .63, 1.36, "clay")
        # Separator bars make moving sectors legible as each drum brakes.
        mark(center, 0, -2.76, 5.41, .18, "brass")
    for side in (-1, 1):
        m.cylinder((0, side * 2.86, 0), radius-.063, .14, "steel", axis="y", segments=80)


def _die(m):
    # Opposites total seven. World +Z is one, -X is two and -Y is three.
    # The GSC tumble rotates the selected face to the top of the felt table.
    m.bevel((0, 0, 0), (4.92, 4.92, 4.92), .54, "clay", segments=3)
    patterns = {1: [(0, 0)], 2: [(-1, -1), (1, 1)],
                3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)]}
    patterns[5] = patterns[4] + [(0, 0)]
    patterns[6] = patterns[4] + [(-1, 0), (1, 0)]
    for value, axis, side in ((1, "z", 1), (6, "z", -1), (2, "x", -1),
                              (5, "x", 1), (3, "y", -1), (4, "y", 1)):
        for a, b in patterns[value]:
            coords = [a * 1.23, b * 1.23]
            coords.insert("xyz".index(axis), 2.462 * side)
            m.cylinder(tuple(coords), .397, .069, "paper", axis=axis, segments=12)


def _torn_cone(m, z, radius):
    # Expose a dark basket and its voice coil through the torn paper.
    m.cylinder((0, -6.24, z), 3.92, .11, "ink", axis="y", segments=32)
    m.cylinder((0, -6.32, z), 1.68, .17, "brass", axis="y", segments=24)
    m.cylinder((0, -6.44, z), 1.17, .16, "steel", axis="y", segments=20)
    m.cylinder((0, -6.54, z), .91, .16, "ink", axis="y", segments=20)
    m.turn((0, -6.2, z), [(radius*.9, .04), (5.58, .67), (5.33, 1.01),
                          (4.93, 1.12), (4.65, .93), (4.42, .57), (4.4, .09)],
           "ink", axis="y", segments=36)
    rng = random.Random(154)
    rim = []
    for i in range(36):
        a = math.tau*i/36
        r = rng.uniform(2.15, 4.13)
        h = rng.uniform(-8.74, -6.47)
        rim.append(((4.59*math.cos(a), -6.93, z+4.59*math.sin(a)),
                    (r*math.cos(a), h, z+r*math.sin(a))))
    for i, (a, b) in enumerate(rim):
        c, d = rim[i-1]
        if i in (3, 6, 12, 15, 22, 26, 29):
            continue
        m._face([c, a, b], "coal")
        m._face([c, b, d], "coal" if i % 7 else "steel")
    # A twisted pair hangs by its tinned ends, well within the speaker's feet.
    for color, path in (
            ("red", ((.82, -6.55, .62), (1.88, -8.42, .34), (2.15, -9.52, -2.38),
                     (1.79, -9.55, -5.22), (.52, -9.49, -7.6), (-.71, -9.1, -8.14))),
            ("steel", ((-1.16, -6.45, -.19), (-.84, -8.19, -.64), (.45, -9.06, -3.24),
                       (.04, -9.01, -5.61), (-1.11, -8.92, -6.54), (-2.53, -8.71, -6.46)))):
        points = [(x, y, z+h) for x, y, h in path]
        for a, b in zip(points, points[1:]):
            m.rod(a, b, .16, color if b != points[-1] else "brass", segments=7)
    # The lower-right edge of the perforated dust cap still hangs from the rim.
    m.turn((3.12, -7.36, z-4.34), [(0, -.21), (1.78, -.21), (1.97, .13),
                                  (1.68, .66), (.97, .98), (0, 1.07)],
           "ink", axis="y", segments=16)
    _bezel(m, 3.12, -7.36, z-4.34, 2.04, "steel", segments=20)


def _speaker(m, *, blown=False):
    # Veneered hi-fi cabinet with rubber isolation feet and front reflex port.
    for x in (-5.9, 5.9):
        for y in (-3.8, 3.8):
            m.cylinder((x, y, -15.53), 1.09, .94, "ink", segments=12)
    m.bevel((0, 0, -1.33), (16.3, 11.3, 27.56), .61, "walnut", segments=3)
    m.bevel((0, -5.61, -1.33), (15.29, .69, 26.55), .30, "coal")
    # A front-facing concave cone, rolled suspension and domed dust cap.
    for z, radius in ((-2.4, 6.29), (7.02, 2.84)):
        m.cylinder((0, -6.02, z), radius, .36, "ink", axis="y", segments=36)
        _bezel(m, 0, -6.14, z, radius, "steel", segments=40)
        if blown and radius > 4:
            _torn_cone(m, z, radius)
        else:
            m.turn((0, -6.2, z), [(a * radius, b * radius) for a, b in (
                (.9, .01), (.895, .135), (.84, .19), (.79, .196), (.74, .168),
                (.714, .119), (.71, .071), (.9, .01)
            )], "ink", axis="y", segments=40)
            m.turn((0, -6.22, z), [(.74 * radius, 0), (.74 * radius, .124 * radius),
                                    (.33 * radius, .011 * radius), (0, .01 * radius)],
                   "coal" if radius > 4 else "brass", axis="y", segments=40)
            m.turn((0, -6.25, z), [(.348 * radius, 0), (.315 * radius, .073 * radius),
                                    (.202 * radius, .142 * radius), (0, .169 * radius)],
                   "ink", axis="y", segments=32)
        for j in range(8):
            a = math.tau * j / 8
            m.cylinder((radius * .94 * math.cos(a), -6.13 - .11 * radius,
                        z + radius * .94 * math.sin(a)), radius * .031,
                       .12, "ink", axis="y", segments=6, smooth=False)
    m.bevel((0, -5.99, -11.43), (12.9, .42, 2.12), .17, "steel")
    m.bevel((0, -6.18, -11.43), (12.39, .26, 1.69), .09, "ink")
    _screws(m, (-6.91, 6.91), -5.99, (-13.8, 11.23), radius=.22)
    m.bevel((4.87, -6.06, 9.53), (2.65, .4, 1.11), .15, "brass")
    m.cylinder((4.95, -6.35, 9.55), .32, .18, "ink" if blown else "red", axis="y", segments=12)


def _chip_stack(m, x, y, z, count, color, *, radius=1.62):
    # Stagger chips by a fraction of a unit as if stacked by hand.
    for i in range(count):
        px, py = x + .07 * math.sin(i * 9), y + .08 * math.cos(i * 7)
        pz = z + .43 * i
        m.cylinder((px, py, pz + .215), radius, .42, color, segments=14)
        for j in range(4):
            a = i * .48 + math.pi * .5 * j
            p, q = math.cos(a), math.sin(a)
            m._face([(px + radius * (.996 * p + side * .17 * q),
                      py + radius * (.996 * q - side * .17 * p), pz + h)
                     for side, h in ((1, .04), (-1, .04), (-1, .39), (1, .39))], "paper")
    h = z + .43 * count
    m.cylinder((px, py, h), radius * .76, .066, "paper", segments=16)
    m.cylinder((px, py, h + .05), radius * .57, .078, "brass", segments=16)


def _shoe(m):
    # Raised baize keeps the landing plane at an integer model origin.
    # Give the two hands their own outlined lanes clear of chips and rails.
    m.bevel((0, -2, .49), (16.86, 12.08, .55), .21, "pine")
    m.bevel((0, -2, .701), (16.38, 11.7, .262), .093, "felt")
    m.box((0, -2, .822), (.082, 11.49, .07), "brass")
    for side in (-1, 1):
        for i in range(14):
            m.box((side * 8.26, -7.4 + i*.83, .767), (.072, .48, .07), "cream")
        m.box((side * 4, -2, .816), (7.58, .122, .074), "denim" if side < 0 else "clay")
    # The dealer draws from a visible stack. The opening faces the player.
    m.bevel((0, 7, .53), (5.01, 5.78, .53), .19, "walnut")
    m.bevel((0, 9.91, 1.51), (4.97, .43, 1.93), .14, "brass")
    for side in (-1, 1):
        m.bevel((side*2.23, 7, 1.47), (.53, 5.32, 1.91), .2, "brass")
        for x, count, color in ((6.29, 3, "pine"), (9.59, 6, "coal")):
            _chip_stack(m, side*x, 5.99, .265, count + side, color, radius=1.46)
    # Seat the loose face-down card at z=2 with its lower ink just
    # inside the stack. The higher brass guide rails keep it centered.
    m.bevel((0, 7, 1.37), (3.68, 5.2, 1.16), .14, "cream")
    for i in range(4):
        m.box((0, 4.39, .96 + .27*i), (3.47, .064, .069), "paper")


def _table(m, *, dice=False):
    # Turned pedestal and oval base stay on the floor, with enough clearance
    # to tuck the edge of the top next to the end of the bed or patio set.
    m.turn((0, 0, -38), [(0, 0), (7.94, 0), (8.25, .63), (8.14, 1.4), (7.71, 1.9),
                         (7.2, 2.3), (6.4, 3.3), (5.1, 5), (4.5, 7.5), (4, 23),
                         (4.4, 26), (6.42, 29.3), (8.5, 30.1), (8.5, 33.3), (0, 33.3)],
           "walnut", aspect=.76, segments=28)
    for r, z in ((8.21, -36.93), (5.36, -32.6), (4.61, -26.9), (4.54, -14.18), (6.6, -8.91)):
        m.cylinder((0, 0, z), r, .66, "brass", aspect=.76)
    m.turn((0, 0, 0), [(0, -5), (16, -5), (19.71, -4.15), (20.3, -3.44), (20.3, -.19),
                        (19.68, .02), (0, .02)], "walnut", aspect=.59, segments=44)
    m.cylinder((0, 0, -3.47), 20.49, .48, "brass", aspect=.59, segments=44)
    m.cylinder((0, 0, .04), 19.13, .44, "felt", aspect=.58, segments=44)
    m.turn((0, 0, 0), [(20.34, -.28), (20.81, .09), (20.96, .93), (20.61, 1.68),
                        (19.87, 1.94), (18.93, 1.81), (18.19, 1.13), (18.07, .19),
                        (18.17, -.28), (20.34, -.28)], "ink", aspect=.59, segments=48)
    m.turn((0, 0, 0), [(17.96, .22), (17.96, .33), (17.61, .33), (17.61, .22)],
           "brass", aspect=.587, segments=42)
    # Paint betting arcs in the cloth and set inlays into the padded rail.
    for j in range(13):
        a = math.pi * (1 + j / 12)
        m.cylinder((19.75 * math.cos(a), 11.64 * math.sin(a), 1.916), .34, .067,
                   "cream", segments=8, aspect=.8)
        if 0 < j < 12:
            m._face([(radius * math.cos(t), radius * .58 * math.sin(t), .294)
                     for radius, t in ((14.9, a-.091), (15.27, a-.091), (15.27, a+.091),
                                       (14.9, a+.091))], "cream")
    for side in (-1, 1):
        _chip_stack(m, side * 12.25, -1.59, .264, 8 if side > 0 else 5, "clay")
        _chip_stack(m, side * 11.03, 2.04, .264, 3 if side > 0 else 4, "denim")
    if dice:
        m.bevel((0, 6.74, .55), (17.3, 4.56, .64), .27, "brass")
        m.box((0, 6.74, .86), (16.75, 4.19, .19), "ink")
        for i, color in enumerate(("denim", "clay", "pine", "coal", "violet")):
            _chip_stack(m, -6.63 + i * 3.31, 6.76, .96, (3, 5, 8, 4, 6)[i], color, radius=1.48)
        # A centre stripe marks the two separate landing areas on the felt.
        m.box((0, -.78, .293), (.19, 9.84, .061), "cream")
    else:
        _shoe(m)


def _rosette(m, center, radius, color, *, tips=5):
    x, y, z = center
    points = []
    for j in range(2 * tips):
        a = math.pi / 2 + math.pi * j / tips
        r = radius * (1 if j % 2 == 0 else .48)
        points.append((x + r * math.cos(a), y, z + r * math.sin(a)))
    for a, b in zip(points, points[1:] + points[:1]):
        m._face([(x, y - radius * .17, z), a, b], color)


def _plinth(m, trim, wood="walnut"):
    """Furniture-sized plinth for machines that share a 1A wall slot."""
    m.bevel((0, 0, .65), (23.3, 18.6, 1.3), .31, "ink")
    m.bevel((0, 0, 1.84), (22.9, 18.2, 1.38), .44, trim)
    m.bevel((0, 0, 14.69), (20, 16, 24.85), .69, wood)
    for side in (-1, 1):
        m.rod((9.24 * side, -7.7, 2.46), (9.24 * side, -7.7, 27.14), .48, trim)
        for z in (3.05, 26.31):
            m.cylinder((9.24 * side, -7.7, z), .72, .8, trim, segments=10)
    m.bevel((0, -7.94, 14.98), (15.83, .74, 20.56), .33, trim)
    m.bevel((0, -8.3, 14.98), (15, .56, 19.51), .24, wood)
    _screws(m, (-6.27, 6.27), -8.6, (6.6, 23.27), color=trim)
    # Coin return, key cylinder and recessed finger pull.
    m.bevel((0, -8.62, 16.83), (7.36, .86, 9.3), .39, "coal")
    m.bevel((0, -9.02, 18.68), (4.8, .64, 2.46), .27, trim)
    m.box((0, -9.39, 18.68), (3.41, .17, .47), "ink")
    m.cylinder((0, -9.19, 14.39), 1.21, .46, trim, axis="y", segments=16)
    m.box((0, -9.48, 14.39), (.4, .19, 1.61), "ink")
    m.bevel((0, 0, 27.62), (22.3, 18.2, 1.65), .56, trim)
    m.bevel((0, 0, 28.91), (23.37, 19.15, 1.38), .46, wood)


def _crystal(m):
    # A column and hollow cradle for the spinning star globe. Keep the
    # sockets and armillary ring clear of its raised constellations.
    _plinth(m, "brass")
    m.turn((0, 0, 29.51), [(0, 0), (9, 0), (9.24, .4), (9.17, 1.11),
                            (8.7, 1.57), (6.5, 1.85), (5.1, 2.77), (4.7, 3.68),
                            (5.17, 4.34), (6.49, 5.43), (6.79, 6.7), (6.7, 7.26),
                            (6.26, 7.43), (5.1, 6.34), (4, 5.53), (2, 4.75), (0, 4.51)],
           "brass", segments=36)
    for z, radius, color in ((30.58, 9.37, "walnut"), (32.39, 6.17, "teak"), (33.76, 5.53, "silver")):
        m.cylinder((0, 0, z), radius, .41, color, segments=36)
    center_z = 42.4
    # Concentric brass limbs and stars. Open gaps leave the sphere visible.
    m.turn((0, 0, center_z), [(10.1, -.51), (10.57, -.33), (10.61, .28), (10.22, .53),
                               (9.84, .49), (9.64, .24), (9.65, -.29), (10.1, -.51)],
           "brass", axis="y", segments=48)
    for i in range(24):
        a = math.pi * i / 12
        px, pz = 10.33 * math.cos(a), center_z + 10.33 * math.sin(a)
        if i % 6:
            m.cylinder((px, -.47, pz), .155, .21, "paper", axis="y", segments=8)
        else:
            m.cylinder((px, -.03, pz), 1.01, 1.48, "teak", axis="y", segments=16)
            m.cylinder((px, -.81, pz), .74, .3, "brass", axis="y", segments=16)
            _rosette(m, (px, -1.01, pz), .69, "cream")
    for side in (-1, 1):
        m.rod((side * 8.23, 0, 30.41), (side * 10.32, 0, center_z), .56, "brass")
        m.rod((side * 8.49, 0, center_z), (side * 10.31, 0, center_z), .37, "silver")
        m.cylinder((side * 8.12, 0, 31.32), .9, 1.43, "brass", segments=12)
    # A chased belt crosses the face at the equator's inclination.
    tilt = .38
    def orbit(a):
        return (8.78 * math.cos(a), 8.78 * math.sin(a) * math.cos(tilt),
                center_z + 8.78 * math.sin(a) * math.sin(tilt))
    for i in range(32):
        m.rod(orbit(i * math.tau / 32), orbit((i+1) * math.tau / 32), .24,
              "brass", segments=8)


def _orb(m):
    # The gold sun marks a mixed draw. A red crescent on the reverse marks a
    # hazard. Project each ray onto the curved lacquer instead of a flat card.
    radius = 7.94
    profile = [(radius*math.sin(i*math.pi/24), -radius*math.cos(i*math.pi/24)) for i in range(25)]
    profile[-1] = (0, radius)
    m.turn((0, 0, 0), profile, "navy", segments=48)

    def jewel(side, x, z, distance=8.08):
        # At 180 degrees yaw, the reverse reads left to right from the aisle.
        return side*x, -side*math.sqrt(distance**2 - x*x - z*z), z

    def star(side, x, z, r, tint, tips):
        ring = []
        for j in range(tips * 2):
            a = math.pi / 2 + j * math.pi / tips
            d = r if j % 2 == 0 else r*.45
            ring.append((x + d*math.cos(a), z + d*math.sin(a)))
        for i, (px, pz) in enumerate(ring):
            qx, qz = ring[i-1]
            m._face([jewel(side, x, z, 8.22), jewel(side, qx, qz), jewel(side, px, pz)], tint)

    for side in (-1, 1):
        for index in range(12):
            a = math.tau * index / 12
            x, z = 5.36 * math.cos(a), 5.36 * math.sin(a)
            star(side, x, z, .71 if index % 3 == 0 else .44, "ice", 4)
        rim = [(3.79, 7.07), (3.92, 6.91), (4.13, 6.83), (4.16, 6.95),
               (4.03, 7.07), (3.83, 7.18), (3.79, 7.07)]
        m.turn((0, 0, 0), [(r, side*t) for r, t in rim[::side]], "brass", axis="y", segments=40)
    star(1, 0, 0, 3.31, "cream", 8)
    m.cylinder((0, -8.18, 0), .74, .19, "sun", axis="y", segments=18)
    # Offset circular limbs form a crescent. A dark enamel field sits behind
    # it on the reverse of the same sphere.
    arcs = []
    for j in range(23):
        a = (j/22 - .5) * math.pi
        arcs.append([(shift*math.cos(a) - .59, 2.9*math.sin(a)) for shift in (3.08, 1.23)])
    for i in range(22):
        a, b = arcs[i]
        c, d = arcs[i+1]
        face = [a, c]
        if i < 21:
            face.append(d)
        if i:
            face.append(b)
        m._face([jewel(-1, x, z, 8.17) for x, z in face], "red")
    star(-1, -1.84, .34, .89, "sun", 5)


def _duel(m):
    # Miniature gallery with raised brass stars, folded side irons and a
    # matching target. The actual timed target uses the same bullseye design.
    _plinth(m, "brass", "teak")
    m.bevel((0, 4.3, 41.17), (21.5, 5.28, 23.8), .79, "walnut")
    m.bevel((0, 1.84, 41.17), (19.37, .99, 21.58), .38, "brass")
    m.bevel((0, 1.44, 41.17), (18.46, .84, 20.61), .37, "teak")
    for x in (-6.2, -3.1, 0, 3.1, 6.2):
        m.box((x, .99, 41.14), (.148, .15, 20.08), "walnut")
    for x in (-10.07, 10.07):
        m.rod((x, 1.1, 30), (x, 1.1, 53.1), .68, "brass")
        m.bulb((x, 1.1, 53.14), .94, 1.25, "brass", segments=12)
        m.rod((x, -5.18, 30.8), (x, .8, 40.72), .59, "steel")
    m.bevel((0, 2.03, 52.48), (22.64, 6.77, 2.14), .43, "brass")
    m.bevel((0, -.93, 52.28), (18.79, 1.48, 3.75), .53, "walnut")
    for x in range(-8, 9, 4):
        _rosette(m, (x, -1.7, 52.4), 1.47, "brass")
    _bullseye(m, (0, .45, 41.67), 7.95, segments=26)
    m.bevel((0, -3.23, 30.79), (21.37, 10.16, 2.7), .52, "coal")
    for x in (-7.68, 7.68):
        m.cylinder((x, -4.21, 32.25), 1.73, .54, "brass", segments=18)
        m.cylinder((x, -4.21, 32.72), 1.34, .6, "clay", segments=18)
    # Fluted steel chamber in a walnut display cradle.
    m.cylinder((0, -3.91, 33.2), 2.67, 6.02, "steel", axis="y", segments=24)
    for i in range(6):
        x, z = 1.71 * math.cos(math.tau * i / 6), 33.2 + 1.71 * math.sin(math.tau * i / 6)
        m.cylinder((x, -6.91, z), .71, .2, "ink", axis="y", segments=12)
        m.cylinder((x, -7.03, z), .52, .17, "brass", axis="y", segments=10)
    m.cylinder((0, -7.03, 33.2), .64, .41, "coal", axis="y", segments=6, smooth=False)


def _case(m):
    # The fixed tray carries vents, rubber bumpers and the lower latch halves.
    # The metal spine across the rear edge is also the lid pivot.
    _plinth(m, "steel", "pine")
    m.bevel((0, -1, 33.18), (24.1, 14.8, 7.34), 1.37, "coal", segments=3)
    m.bevel((0, -1, 36.69), (23.63, 14.42, .84), .33, "ink")
    for side in (-1, 1):
        m.bevel((side*11.62, -1, 37.54), (1.39, 14.43, 2.58), .31, "coal")
        x = side * 8.84
        m.bevel((x, -8.55, 37.45), (3.89, 1.47, 2.71), .3, "coal")
        m.bevel((x, -9.14, 37.58), (2.98, .85, 2.16), .22, "steel")
        m.bevel((x, -9.73, 37.53), (2.37, .53, 1.81), .2, "brass")
        m.bevel((side * 4.09, -8.5, 35.22), (2.44, 1.05, 4.04), .38, "steel")
        m.rod((side * 4.09, -8.92, 35.61), (side * 4.09, -10.23, 32.4), .42, "silver")
        for end in (-1, 1):
            m.bevel((side * 11.29, -1 + 6.04 * end, 31.62), (2.34, 3.12, 3.71), .67, "steel")
        m.bevel((side * 12.03, -1, 35.41), (.77, 8.51, 3.24), .28, "ink")
        for z in (34.45, 35.41, 36.37):
            m.box((side * 12.45, -1, z), (.18, 7.22, .25), "steel")
        m.cylinder((side * 7.84, 6.57, 38.95), .58, 5.46, "steel", axis="x", segments=14)
        for offset in (-2.5, 2.5):
            m.bevel((side * 7.84 + offset, 6.21, 37.61), (.82, 1.41, 2.57), .24, "steel")
            m.cylinder((side * 7.84 + offset, 6.57, 38.95), .63, .35, "brass",
                       axis="x", segments=14)
    m.bevel((0, -7.8, 37.54), (23.27, 1.31, 2.58), .32, "ink")
    m.bevel((0, 5.04, 36.99), (23.27, .88, 1.51), .24, "ink")
    m.cylinder((0, -10.25, 32.38), .71, 8.74, "ink", axis="x", segments=16)
    for x in (-3.83, 3.83):
        m.cylinder((x, -10.25, 32.38), .78, .51, "silver", axis="x", segments=16)
    m.bevel((0, -8.57, 36.1), (5.39, 1.26, 5.21), .33, "brass")
    m.cylinder((0, -9.27, 36.1), 2.14, .47, "ink", axis="y")
    _rosette(m, (0, -9.55, 36.1), 1.93, "cream")
    # Foam-lined slots with a spare magazine and five brass cartridges.
    m.bevel((-5.3, -1, 37.36), (9.11, 10.79, .67), .29, "steel")
    m.bevel((-5.3, -1, 37.68), (8.37, 9.93, .65), .24, "ink")
    for x in (-7.86, -5.34, -2.82):
        m.bevel((x, -1.52, 38.02), (1.08, 6.13, .42), .15, "steel", segments=1)
    m.bevel((-5.34, -5.71, 38.07), (9.69, 1.24, .82), .24, "coal")
    m.box((-5.34, 2.66, 37.99), (5.76, .51, .44), "brass")
    for i in range(5):
        y = i * 2.29 - 5.72
        m.bevel((5.27, y, 37.21), (9.71, 2.19, .66), .22, "coal", segments=1)
        m.cylinder((4.18, y, 37.87), .82, 6.81, "brass", axis="x", segments=14)
        m.cylinder((1.19, y, 37.87), .87, .48, "silver", axis="x", segments=14)
        m.turn((7.51, y, 37.87), [(0, 0), (.68, 0), (.57, 1.17), (.39, 1.81), (0, 2.57)],
               "clay", axis="x", segments=14)


def _lid(m):
    # Model origin is the hinge axle. Closed, every part of the underside
    # stays above the foam and cartridges in the tray.
    m.bevel((0, -7.88, 2.99), (24.13, 14.03, 2.19), .93, "pine")
    m.bevel((0, -7.88, 1.99), (24.48, 14.17, 1.14), .39, "steel")
    for x in (-10.26, -7.1, 7.1, 10.26):
        m.bevel((x, -7.88, 4.09), (1.76, 13.17, 1.21), .43, "pine")
    for side in (-1, 1):
        # An open sleeve turns around the stationary axle.
        m.turn((side*7.84, 0, 0), [(.69, -1.63), (.95, -1.63), (1.02, -1.41),
                                    (1.02, 1.41), (.95, 1.63), (.69, 1.63), (.69, -1.63)],
               "steel", axis="x", segments=20)
        m.bevel((side*7.84, -1.29, .78), (3.06, .95, 1.34), .22, "steel")
        m.bevel((side*11.61, -7.88, .96), (1.22, 14.12, 1.77), .31, "coal")
        m.bevel((0, -7.88 + side*6.41, .96), (22.72, 1.32, 1.77), .24, "ink")
        x = side * 8.84
        m.bevel((x, -15.12, 1.06), (3.89, 1.47, 1.97), .3, "coal")
        m.bevel((x, -15.71, 1.13), (2.98, .85, 1.77), .22, "steel")
        m.cylinder((x, -16.06, .59), .46, 3.58, "silver", axis="x", segments=12)
        _screws(m, (x-.71, x+.71), -16.09, (1.56,), radius=.17)
        for end in (-1, 1):
            m.bevel((side*11.29, -7.88 + end*5.4, 2.69), (2.35, 3.17, 2.86), .68, "steel")
    m.bevel((0, -7.87, 4.07), (9.6, 7.47, .36), .12, "coal")
    for i in (-1, 0, 1):
        y = -7.87 + i * 2.2
        m.cylinder((0, y, 4.37), .51, 6.01, "brass", axis="x", segments=10)
        m.cylinder((-2.44, y, 4.37), .57, .46, "silver", axis="x", segments=10)
        m.turn((3, y, 4.37), [(0, 0), (.48, 0), (.37, .57), (0, 1.45)],
               "cedar", axis="x", segments=10)
    # Padded interior in a steel frame, stamped with two brass chevrons.
    m.bevel((0, -7.88, 1.46), (22.31, 11.69, .84), .37, "ink")
    for i in range(9):
        for j in range(5):
            if abs(i-4) <= 1 and abs(j-2) <= 1:
                continue
            m.bevel(((i-4)*2.39, -7.88 + (j-2)*2.22, .94), (2.31, 2.09, .95),
                    .43, "coal", segments=1)
    m.bevel((0, -7.88, .95), (6.84, 6.39, .91), .37, "pine")
    for y in (-10.13, -7.37):
        for side in (-1, 1):
            m.rod((side*2.31, y+1.68, .53), (0, y, .53), .43, "brass", segments=8)


def _bullseye(m, center, radius, *, segments):
    x, y, z = center
    m.turn(center, [(0, -.12 * radius), (.94 * radius, -.12 * radius),
                     (radius, -.07 * radius), (radius, .02 * radius),
                     (.98 * radius, .06 * radius), (0, .06 * radius)],
           "steel", axis="y", segments=segments)
    # Separate radial bands meet at shared edges, with no stacked coplanar discs.
    for i, color in enumerate(("clay", "paper", "clay", "paper", "red")):
        outside = radius * (.94 - i * .188)
        inside = 0 if i == 4 else radius * (.94 - (i+1) * .188)
        m.turn((x, y - .066 * radius, z), [(outside, 0), (inside, 0)],
               color, axis="y", segments=segments)
    for i in range(4):
        a = math.pi * (.25 + i * .5)
        m.cylinder((x + .961 * radius * math.cos(a), y - .066 * radius,
                    z + .961 * radius * math.sin(a)), .021 * radius, .03 * radius,
                   "coal", axis="y", segments=6, smooth=False)


def _target(m):
    # A spring-loaded metal shooting-gallery plate. The red edge aligns with
    # the ray test, the mounting hardware sits behind the shootable surface.
    _bullseye(m, (0, 0, 0), 15, segments=56)
    for x in (-7.47, 7.47):
        m.bevel((x, 2.64, -1.01), (2.53, 2.19, 20.93), .38, "coal")
        for z in (-8, 6):
            m.cylinder((x, 3.83, z), .93, .74, "silver", axis="y", segments=6, smooth=False)
    m.cylinder((0, 2.56, -8.3), 1.43, 19.91, "steel", axis="x")
    m.bevel((0, 3.63, -3.61), (11.71, 3.6, 15.1), .7, "coal")
    for x in (-4, -2, 0, 2, 4):
        m.box((x, 5.46, -3.68), (.78, .32, 10.61), "ink")
    for side in (-1, 1):
        m.rod((side * 5.11, 4.36, 2.6), (side * 9.93, 4.13, -4.49), .51, "brass")


def _chevrons(m, x, y, z, width, height, *, count=6, back=False):
    # Angled warning tape on a recessed panel. Both faces of a gate are seen.
    span = width / count
    for i in range(count):
        left = x - width * .5 + i * span
        pts = [(left + u * span, y, z + v * height * .5)
               for u, v in ((0, -1), (.45, -1), (1, 1), (.55, 1))]
        m._face(pts[::-1] if back else pts, "ink")


def _worker(m):
    # Low mobile platform with four independently shrouded traction wheels.
    m.bevel((0, 0, 7.28), (21.13, 19.07, 6.47), 1.27, "coal")
    for side in (-1, 1):
        for y in (-6.89, 6.89):
            x = side * 10.61
            m.turn((x, y, 4.63), [(0, -2.19), (3.9, -2.19), (4.41, -1.88),
                                  (4.63, -1.31), (4.63, 1.31), (4.41, 1.88),
                                  (3.9, 2.19), (0, 2.19)], "ink", axis="x", segments=18)
            m.cylinder((side * 12.78, y, 4.63), 2.76, .44, "steel", axis="x", segments=16)
            m.cylinder((side * 13.05, y, 4.63), 1.62, .59, "coal", axis="x", segments=10)
            m.cylinder((side * 13.28, y, 4.63), .87, .65, "silver", axis="x", segments=6, smooth=False)
        m.bevel((side * 10.11, 0, 10.1), (6.98, 23.24, 2.65), .77, "steel")
        m.bevel((side * 10.18, 0, 11.15), (5.7, 22.46, 1.26), .43, "coal")
    m.bevel((0, -10.56, 7.43), (16.35, 2.75, 4.1), .66, "ink")
    m.bevel((0, -11.85, 7.49), (14.72, .86, 2.68), .35, "silver")
    for x in (-5.61, 5.61):
        m.cylinder((x, -12.38, 7.5), .95, .28, "ink", axis="y", segments=12)
        m.cylinder((x, -12.57, 7.5), .63, .26, "ice", axis="y", segments=12)
    # Welded equipment locker and removable vented service hatch.
    m.bevel((0, 0, 20.13), (21.79, 17.8, 18.69), 1.3, "orange", segments=3)
    m.bevel((0, -8.75, 19.86), (18.46, 1.47, 15.13), .64, "steel")
    m.bevel((0, -9.4, 19.86), (17.32, .82, 14.02), .38, "coal")
    for j in range(5):
        z = 15.27 + j * 1.33
        m.box((0, -9.86, z), (13.3, .32, .76), "ink")
        m.box((0, -10.14, z + .31), (13.3, .41, .19), "steel")
    m.box((0, -9.94, 23.23), (13.9, .37, 2.73), "sun")
    _chevrons(m, 0, -10.15, 23.23, 13.7, 2.68)
    _screws(m, (-7.72, 7.72), -9.83, (14, 25.47))
    m.bevel((0, 8.87, 19.58), (17.65, 2.24, 14.49), .73, "steel")
    for i in range(6):
        m.box((0, 10.04, 15.93 + i * 1.48), (14.61, .38, .72), "coal")
    # Exposed hydraulic elbows, hinge pins and metal grippers.
    for side in (-1, 1):
        a, b = (side * 10, 0, 26), (side * 13.5, -.81, 20.16)
        c = (side * 13.5, -10.9, 22.86)
        m.rod(a, b, 2.43, "coal", segments=14)
        m.cylinder((side * 11.03, 0, 26), 3.05, 4.83, "steel", axis="x", segments=16)
        m.cylinder((side * 13.63, 0, 26), 1.88, .57, "ink", axis="x", segments=12)
        m.rod(b, c, 1.87, "silver")
        m.rod(b, (side * 13.5, -6.73, 21.74), 2.61, "orange")
        m.cylinder(b, 2.65, 5.18, "coal", axis="x", segments=14)
        m.cylinder((side * 16.12, -.81, 20.16), 1.21, .41, "silver",
                   axis="x", segments=6, smooth=False)
        m.bevel(c, (4.21, 4.13, 5.63), .67, "coal")
        for dz in (-1.83, 1.83):
            m.rod((side * 13.5, -12.23, 22.86 + dz),
                  (side * 12.89, -16.27, 22.86 + dz * .62), .69, "steel", segments=8)
        # Braided hydraulic return hose, routed around the top of the joint.
        cable = [(side * x, y, z) for x, y, z in (
            (8.42, 3.94, 28.68), (8.76, 4.03, 31.72), (10.15, 3.81, 33.24),
            (12.61, 2.4, 33.31), (14.48, .76, 31.82), (14.87, -.19, 29.71),
            (14.71, -.4, 27.44), (13.74, -.19, 26.49))]
        for j, (a, b) in enumerate(zip(cable, cable[1:])):
            m.rod(a, b, .46 if j in (0, 6) else .36, "brass" if j in (0, 6) else "ink", segments=8)
        for z in (14.76, 16.01, 17.26):
            m.box((side * 10.96, 2.01, z), (.29, 7.56, .58), "coal")
        for y in (-6.89, 6.89):
            for j in range(5):
                a = math.tau * j / 5
                m.cylinder((side * 13.03, y + 2.14 * math.cos(a), 4.63 + 2.14 * math.sin(a)),
                           .26, .36, "silver", axis="x", segments=6, smooth=False)
    # Telescoping neck, insulated camera housing and industrial amber beacon.
    m.cylinder((0, 0, 29.68), 6.8, 1.74, "steel", segments=20)
    m.cylinder((0, 0, 33), 4.13, 6.75, "coal", segments=18)
    for z in (31.35, 33.09, 34.84):
        m.cylinder((0, 0, z), 4.82, .73, "silver", segments=18)
    m.bevel((0, 0, 42.12), (20.38, 14.71, 13.07), 2.74, "steel", segments=3)
    m.bevel((0, -.09, 47.14), (21.75, 16.38, 4.08), 1.7, "orange", segments=3)
    m.bevel((0, -7.13, 41.99), (18.41, 3.39, 9.65), 1.33, "ink")
    m.bevel((0, -7.89, 46.15), (20.74, 5.7, 1.46), .63, "coal")
    for x in (-4.78, 4.78):
        m.cylinder((x, -8.91, 41.6), 3.07, .64, "steel", axis="y", segments=20)
        m.cylinder((x, -9.29, 41.6), 2.56, .74, "ink", axis="y", segments=20)
        m.turn((x, -9.62, 41.6), [(0, 0), (2.13, 0), (1.92, .33), (1.48, .52),
                                   (0, .69)], "denim", axis="y", segments=20)
        m.cylinder((x, -10.25, 41.6), 1.08, .14, "cyan", axis="y", segments=14)
        m.cylinder((x-.42, -10.37, 42.12), .32, .11, "ice", axis="y", segments=8)
    m.cylinder((0, 0, 49.43), 3.82, .94, "coal", segments=20)
    m.turn((0, 0, 49.87), [(0, 0), (3.09, 0), (3, 2.55), (2.67, 3.57),
                             (2.05, 3.93), (0, 4.02)], "sun", segments=20)
    m.cylinder((0, 0, 51.01), 3.12, .28, "brass", segments=20)
    m.rod((7.25, 4.41, 48.1), (8.83, 5.71, 56.36), .26, "steel", segments=8)
    m.cylinder((7.25, 4.41, 49.44), .86, .96, "ink", segments=12)
    _screws(m, (-8.06, 8.06), -8.91, (39.2, 44.01), radius=.24)
    for x in (-6.4, 6.4):
        m.cylinder((x, -10.98, 45.98), .41, .65, "sun", axis="y", segments=10)
    for dz in (-.82, 0, .82):
        m.box((0, -8.93, 40.97 + dz), (2.48, .27, .31), "steel")


def _treadmill(m):
    # Segmented textured belt sits between extruded aluminium edge rails.
    m.bevel((0, 0, -10.03), (33.85, 59.73, 3.94), 1.32, "ink")
    m.bevel((0, 0, -8.16), (27.32, 57.05, 1.17), .41, "coal")
    for y in range(-26, 23):
        m.box((0, y, -7.5), (26.27, .19, .23), "ink")
    for y in (-27.57, 27.57):
        m.cylinder((0, y, -9.29), 2.04, 28.1, "ink", axis="x")
    m.bevel((0, 25.74, -6.63), (33.17, 9.43, 7.64), 1.76, "coal", segments=3)
    for j in range(-6, 7):
        m.box((j * 1.83, 25.37, -2.76), (.67, 4.34, .45), "ink")
    for side in (-1, 1):
        x = side * 15.48
        m.bevel((x, 0, -7.94), (3.53, 59.91, 2.38), .74, "steel")
        m.bevel((x, -2.5, -6.92), (2.87, 50.74, .96), .36, "coal")
        m.box((side * 14.32, -2.5, -6.39), (.41, 49.82, .22), "orange")
        for j in range(-5, 5):
            m.box((x, j * 4.9, -6.32), (1.53, .62, .18), "ink")
        m.cylinder((side * 17.21, -26.41, -8.42), 1.16, .42, "ink",
                   axis="x", segments=6, smooth=False)
        m.rod((x, 25.42, -6.28), (x, 16.25, 28.4), 1.57, "steel", segments=18)
        m.rod((x, 25.42, -6.28), (x, 23.5, 1.02), 2.01, "ink", segments=18)
        m.rod((x, 16.36, 27.74), (x, 3.38, 22.81), 1.42, "coal", segments=16)
        m.rod((x, 5.83, 23.74), (x, -1.28, 21.07), 1.68, "ink", segments=16)
        m.rod((x, 4.73, 23.32), (x, 2.02, 22.31), 1.74, "silver", segments=16)
        m.bulb((x, -1.28, 21.07), 1.59, 1.6, "ink", segments=12)
        m.cylinder((x, 16.46, 25.11), 2.03, 3.9, "coal", axis="x", segments=16)
    m.bevel((0, 17.97, 27.23), (36.01, 7.55, 7.77), 1.59, "coal", segments=3)
    m.bevel((0, 17.69, 33.12), (28.34, 5.1, 14.64), 1.6, "steel", segments=3)
    m.bevel((0, 15.63, 33.12), (27.42, 2.38, 13.73), 1.02, "ink")
    m.bevel((0, 14.48, 34.67), (23.71, .52, 8.21), .23, "navy")
    # Route profile, pulse icon, stop switch and a row of preset keys.
    # Each player's actual progress is on the private running display.
    for i, h in enumerate((1.27, 1.87, 3, 3.73, 3.16, 4, 5.5, 4.9, 4.64, 4.07, 3.27, 2.05)):
        m.box((-10.26 + i * 1.21, 14.15, 31.77 + h * .5), (.72, .18, h),
              "cyan" if i < 7 else "denim")
    pulse = [(4.05, 34.21), (5.18, 34.21), (5.81, 35.04), (6.42, 33.14),
             (7.29, 37.29), (8.12, 32.15), (9.05, 34.21), (10.55, 34.21)]
    for (x, z), (xx, zz) in zip(pulse, pulse[1:]):
        m.rod((x, 14.11, z), (xx, 14.11, zz), .17, "ice", segments=7)
    for x in (-10.8, -8.4, -6, -3.6, 3.6, 6, 8.4, 10.8):
        m.bevel((x, 14.14, 28.07), (1.92, .81, 1.65), .27, "steel" if abs(x) < 9 else "foam", segments=1)
    m.cylinder((0, 13.91, 27.7), 1.71, 1.8, "red", axis="y", segments=18)
    _screws(m, (-12.14, 12.14), 14.38, (29.87, 38.32), radius=.21)


def _shelf(m):
    # Wall-mounted bookcase with full depth dadoed boards and a solid back.
    m.bevel((0, 6.63, 24), (53.89, 1.74, 48), .41, "walnut")
    for height in (3.78, 44.22):
        m.box((0, 7.67, height), (49.31, 1.14, 2.18), "coal")
    for x in (-26.48, 26.48):
        m.bevel((x, .22, 24), (1.52, 14.44, 48), .23, "teak")
        m.box((x, -6.99, 24), (1.27, .23, 47.6), "oak")
    for z in (.86, 16.3, 31.74, 47.17):
        m.bevel((0, 0, z), (54.81, 14.88, 1.66), .29, "teak")
        m.box((0, -7.42, z+.12), (54.46, .18, .78), "oak")
    rng = random.Random(18)
    palette = ("navy", "denim", "pine", "teak", "clay", "coal", "paper", "cedar", "brass")
    # Cloth-bound books with inset paper blocks, raised spines and gilt bands.
    for row, x, count in ((0, -24.8, 9), (1, -5.42, 10), (2, -24.8, 11)):
        z = 1.69 + 15.44 * row
        for _ in range(count):
            h, w = rng.uniform(9.32, 13.05), rng.uniform(1.94, 3.18)
            y = rng.uniform(-.65, 1.17)
            x += w * .5
            tone = rng.choice(palette)
            m.box((x, y, z + h * .5), (w, 8.74, h), tone)
            m.box((x, y, z + h), (w - .29, 8.09, .12), "cream")
            m.bevel((x, y - 4.41, z + h * .5), (w, .76, h), .31, tone, segments=1)
            for i, height in enumerate((1.29, 2, h - 1.03)):
                m.box((x, y - 4.81, z + height), (w * .83, .113, .23), "brass" if i else "cream")
            if rng.random() > .42:
                for j in range(2):
                    m.box((x, y - 4.82, z + h * .59 - j * .65),
                          (w * (.51 if j else .73), .11, .29), "paper")
            x += w * .5 + rng.uniform(.06, .18)
    # Horizontally shelved folios and two glazed vases.
    for i, c in enumerate(("pine", "navy", "teak", "clay")):
        z = 2.52 + i * 1.67
        x = 15.95 - i * .37
        m.bevel((x, 0, z), (16.34 - i, 10, 1.61), .22, c, segments=1)
        m.box((x, -5.04, z), (14.96 - i, .14, .88), "cream")
    for x, z, scale, color in ((-16.82, 17.13, 1, "denim"), (16.8, 32.57, .87, "felt")):
        m.turn((x, 0, z), [(r * scale, h * scale) for r, h in (
            (0, 0), (3.12, 0), (3.46, .34), (3.5, 1.4), (4.51, 3.59), (4.69, 5.77),
            (4.15, 7.21), (2.76, 8.52), (2.42, 10.01), (2.93, 11.21), (2.51, 11.52),
            (2.18, 11.1), (1.99, 9), (0, 8.08))], color, segments=22)
        m.cylinder((x, 0, z + 5 * scale), 4.73 * scale, .34, "brass", segments=22)
    # A leather-wrapped rangefinder camera rests on the stack of folios.
    m.bevel((14.83, -.63, 10.93), (11.62, 5.14, 5.17), .58, "coal")
    m.bevel((14.83, -.63, 13.23), (11.73, 5.27, 1.37), .33, "silver")
    m.bevel((14.83, -.63, 8.72), (11.71, 5.11, .73), .2, "steel")
    m.cylinder((10.92, -1.07, 14.2), .83, .67, "clay", segments=14)
    m.cylinder((18.73, .03, 14.12), 1.11, .69, "steel", segments=14)
    m.bevel((11.41, -3.27, 13.24), (2.13, .42, .81), .12, "ink", segments=1)
    for radius, y, depth, color in ((2.53, -3.53, .86, "steel"), (2.21, -4.16, .79, "ink"),
                                     (2.39, -4.88, .65, "silver"), (2.11, -5.27, .3, "ink"),
                                     (1.81, -5.43, .31, "navy")):
        m.cylinder((15.19, y, 11.16), radius, depth, color, axis="y", segments=18)
    m.cylinder((14.61, -5.63, 11.79), .38, .16, "denim", axis="y", segments=10)


def _ingot(m, x, y, z):
    # Cast silver bar with tapered sides, softened shoulders and a struck mark.
    loops = []
    for a, b, h in ((5.16, 3.43, 0), (5.32, 3.58, .32), (4.65, 2.97, 3.14),
                    (4.37, 2.69, 3.45)):
        c = .59
        loops.append([(x+u, y+v, z+h) for u, v in
                      ((-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c), (a-c, b),
                       (-a+c, b), (-a, b-c), (-a, -b+c))])
    for i in range(8):
        j = (i+1) % 8
        for low, high in zip(loops, loops[1:]):
            m._face([low[i], low[j], high[j], high[i]], "silver")
        m._face([(x, y, z), loops[0][j], loops[0][i]], "silver")
        m._face([(x, y, z+3.45), loops[-1][i], loops[-1][j]], "silver")
    m.cylinder((x, y, z + 3.51), 1.96, .13, "steel", segments=6, smooth=False)
    m.cylinder((x, y, z + 3.56), 1.53, .11, "silver", segments=6, smooth=False)
    for u in (-.69, 0, .69):
        m.box((x+u, y, z+3.63), (.27, 1.32, .09), "steel")


def _forge(m):
    # Sits on the actual garage worktop. Drawer pulls and cast ingots
    # distinguish this machine from the armory case, even in a blackout.
    m.bevel((0, 0, -14.94), (27.13, 13.5, 1.79), .52, "ink")
    m.bevel((0, 0, -6.51), (26.46, 13.18, 16.49), .82, "denim")
    m.bevel((0, -6.57, -6.39), (24.67, .97, 14.38), .33, "ink")
    for z in (-11, -6.37, -1.73):
        m.bevel((0, -7.09, z), (23.91, .7, 4.23), .29, "steel")
        m.bevel((0, -7.39, z-.1), (23.42, .49, 3.69), .2, "denim")
        m.bevel((0, -7.72, z+.6), (21.33, .71, 1.11), .29, "silver")
        m.box((0, -8, z+.21), (20.4, .34, .19), "coal")
        m.box((-7.72, -7.68, z-1.01), (4.85, .16, .75), "paper")
    for side in (-1, 1):
        m.bevel((side * 13.19, 0, -6.17), (.68, 10.31, 9.71), .29, "coal")
        for i in range(5):
            m.box((side * 13.61, 0, -9.66 + i * 1.68), (.33, 8.61, .55), "steel")
    m.bevel((0, 0, 2.03), (27.91, 13.98, 1.89), .49, "steel")
    m.bevel((0, 0, 3.13), (26.46, 12.63, .72), .28, "coal")
    _screws(m, (-10.82, 10.82), -7.68, (-12.03, -2.86))
    for x in (-5.49, 5.49):
        _ingot(m, x, -.3, 3.49)
    _ingot(m, 0, -.3, 7.01)
    # Benchtop arbor press, guide columns and return spring.
    for side in (-1, 1):
        x = side * 11.88
        m.cylinder((x, .86, 12.93), 1.01, 19.75, "steel", segments=16)
        for z in (4.32, 20.59):
            m.cylinder((x, .86, z), 1.53, 1.79, "silver", segments=16)
        m.cylinder((x, .86, 23.63), 1.16, 2.11, "steel", segments=6, smooth=False)
    m.bevel((0, .86, 22.11), (27.48, 7.41, 2.87), .58, "denim")
    m.bevel((0, -2.91, 22.14), (20.61, .35, 1.88), .13, "orange")
    _chevrons(m, 0, -3.11, 22.14, 20.43, 1.81, count=9)
    # The piston is a second rigid part. The fixed annular guides have
    # enough internal diameter for its chrome shaft along the entire stroke.
    for z in (16.32, 17.21, 18.1, 19, 19.89):
        m.turn((0, .86, z), [(2.51, -.18), (2.79, -.22), (2.96, -.1), (2.96, .1),
                              (2.79, .22), (2.51, .18), (2.51, -.18)], "coal", segments=20)
    m.cylinder((0, .86, 24.68), 3.44, 2.92, "steel", segments=18)
    m.cylinder((0, .86, 25.81), 2.24, 7.57, "coal", segments=16, axis="x")
    m.rod((3, .86, 25.81), (10.8, -5.13, 30.37), .59, "steel")
    m.rod((9.83, -4.37, 29.8), (13.58, -7.24, 31.99), .96, "clay")
    _screws(m, (-11.81, 11.81), -2.94, (22.14,), radius=.42)
    # Raised service rail with pressure gauge, lamp and cut-off switch.
    m.bevel((0, 5.61, 7.28), (27.22, 2.58, 9.82), .56, "coal")
    m.bevel((0, 5.51, 12.27), (27.73, 3.05, .96), .32, "steel")
    _gauge(m, 8.21, 4.19, 8.6, 3.27)
    for x in (-10.73, -8.43, -6.13):
        m.cylinder((x, 4.28, 9.41), .96, .51, "silver", axis="y", segments=12)
        m.cylinder((x, 3.98, 9.41), .77, .29, "sun" if x < -9 else "clay", axis="y", segments=12)


def _ram(m):
    # From the platen pivot up into the blue crosshead. At full travel the
    # lower edge reaches the die stamp on the top ingot, just above the bars.
    m.bevel((0, 0, 0), (10.51, 6.04, 1.76), .31, "steel")
    m.turn((0, 0, 0), [(0, .65), (2.88, .65), (2.88, 1.11), (2.72, 1.31),
                       (2.41, 1.46), (2.41, 10.08), (0, 10.08)], "silver", segments=24)
    _screws(m, (-4.15, 4.15), -3.06, (0,), radius=.35)
    for x in (-3.97, 3.97):
        m.cylinder((x, 0, .89), .64, .64, "silver", segments=6, smooth=False)
        m.cylinder((x, 0, 1.23), .34, .11, "ink", segments=6, smooth=False)


def _booster(m):
    # A narrow countertop espresso press that overhangs the coffee bar.
    m.bevel((0, 0, -14.31), (17.82, 14.9, 2.79), .63, "ink")
    m.bevel((0, 0, -12.68), (17.13, 14.46, 1.74), .55, "silver")
    m.bevel((0, 4.62, -3.17), (16.42, 5.21, 20.97), 1.01, "clay", segments=3)
    m.bevel((0, 1.98, -3.83), (14.51, .91, 14.31), .36, "steel")
    m.bevel((0, -1.99, -11.51), (15.87, 9.47, 1.11), .32, "coal")
    for i in range(-8, 9):
        m.box((i * .86, -2.03, -10.88), (.41, 8.21, .27), "silver")
    # Curved enameled housing, cup warmer and twin extraction buttons.
    m.bevel((0, .64, 5.89), (18.16, 13.7, 9.39), 1.87, "clay", segments=4)
    m.bevel((0, .64, 1.63), (18.17, 13.77, 1.89), .65, "silver")
    m.bevel((0, .64, 10.53), (16.21, 12.03, .89), .37, "steel")
    # The dosing hopper and tamper distinguish the turbo mixer from the
    # apartment's existing straight espresso machine.
    m.cylinder((0, .64, 11.52), 5.23, 1.41, "ink", segments=26)
    m.turn((0, .64, 11.89), [(0, 0), (3.76, 0), (4.41, 1.92), (5.52, 8.03),
                             (5.44, 9.05), (0, 9.05)], "navy", segments=28)
    for j in range(5):
        radius = 4.64 + .21 * j
        m.box((0, .65 - radius, 14.71 + j * 1.18), (2.18 if j % 2 == 0 else 1.19, .23, .29),
              "ice")
    m.cylinder((0, .64, 20.72), 5.78, .73, "silver", segments=24)
    m.turn((0, .64, 21.06), [(0, 0), (5.79, 0), (5.81, .43), (5.44, .79),
                             (3.74, 1.07), (0, 1.09)], "ink", segments=28)
    m.cylinder((0, .64, 22.5), 1.77, 1.29, "steel", segments=18)
    m.bevel((0, .64, 23.21), (5.21, 3.93, 1.33), .59, "clay")
    for i in (-1, 1):
        x = i * 5.99
        m.cylinder((x, -6.17, 6.14), 1.96, .81, "steel", axis="y", segments=18)
        m.cylinder((x, -6.58, 6.14), 1.64, .72, "ink", axis="y", segments=18)
        m.rod((x, -6.98, 6.11), (x + .56, -6.98, 7.37), .17, "ice", segments=6)
        m.cylinder((x, -6.28, 3.39), .48, .39, "lime" if i < 0 else "sun", axis="y", segments=12)
    _gauge(m, 0, -6.29, 6.13, 3.24, angle=.85)
    m.turn((0, -2.43, 0), [(0, -3.15), (2.69, -3.15), (3.15, -2.67), (3.21, -1.73),
                             (3.96, -1.51), (4.03, -.51), (3.71, -.12), (3.63, 1), (0, 1)],
           "silver", segments=26)
    m.rod((0, -4.61, -2.42), (4.68, -7.42, -2.42), .51, "steel")
    m.rod((4.22, -7.14, -2.42), (9.14, -10.07, -2.42), .84, "ink")
    m.cylinder((0, -2.69, -3.64), .88, 1.58, "steel", segments=16)
    m.cylinder((0, -2.69, -4.4), .65, .18, "ink", segments=16)
    # Porcelain shot cup and two-tone crema.
    m.turn((0, -2.64, -10.74), [(0, 0), (1.56, 0), (1.72, .21), (1.75, .48),
                                 (2.11, .78), (2.43, 1.84), (2.63, 3.89), (2.53, 4.1),
                                 (2.31, 4.06), (2.26, 3.52), (2.2, 2.44), (0, 2.2)],
           "paper", segments=30)
    m.cylinder((0, -2.64, -7.01), 2.28, .09, "oak", segments=28)
    m.cylinder((0, -2.64, -6.94), 1.83, .07, "teak", segments=24)
    # Sweep one continuous porcelain handle. The slightly enlarged roots
    # join the wall of the cup without the joints of separate rod segments.
    rings = []
    for i in range(21):
        a = math.pi * (i/20 - .5) * 1.24
        center = (-2.52 - 1.57 * math.cos(a), -2.64, -8.46 + 1.16 * math.sin(a))
        tx, tz = 1.57 * math.sin(a), 1.16 * math.cos(a)
        length = math.hypot(tx, tz)
        radius = .3 + .12 * abs(i / 10 - 1)**5
        rim = []
        for j in range(10):
            b = math.tau * j / 10
            normal = (-tz * math.cos(b) / length, math.sin(b), tx * math.cos(b) / length)
            rim.append((tuple(c + radius * t for c, t in zip(center, normal)), normal))
        if i in (0, 20):
            for j in range(10):
                ends = (rim[j-1][0], rim[j][0])
                m._face([center, *(ends if not i else ends[::-1])], "paper")
        if rings:
            prev = rings[-1]
            for j in range(10):
                cols = (prev[j-1], rim[j-1], rim[j], prev[j])
                m._face([p for p, _ in cols], "paper", normals=[n for _, n in cols])
        rings.append(rim)
    m.rod((-6.3, -1.92, .84), (-6.3, -3.8, -5.84), .36, "silver")
    m.rod((-6.3, -3.8, -5.84), (-5.81, -4.81, -8.7), .36, "silver")


def _pour(m):
    # Short amber stream. A narrow crema streak curls down one side. Both
    # ends tuck into the opaque spout and cup during the start and stop.
    m.turn((0, 0, 0), [(0, -2.76), (.42, -2.74), (.56, -2.63), (.58, -2.55),
                       (.42, -2.46), (.28, -2.24), (.24, -1.72), (.32, -.73),
                       (.41, -.27), (.46, .16), (0, .16)], "brass", segments=16)
    path = []
    for i, radius in enumerate((.36, .32, .29, .26, .23, .2, .21, .26, .37)):
        a = .63 * i
        path.append((radius * math.cos(a), radius * math.sin(a), -.27 - .27 * i))
    for start, end in zip(path, path[1:]):
        m.rod(start, end, .077, "cream", segments=6)


def _album(m):
    # Perforated collector board on a vanity stand. The physical pockets
    # match the reveal coordinates on the server, from common to grail.
    m.bevel((0, 0, .45), (46, 4.2, 33.1), 1.32, "brass", segments=3)
    m.bevel((0, -1.92, .37), (44.61, .93, 32.54), .39, "navy")
    m.bevel((0, 4.56, -17.3), (45.81, 8.55, 1.32), .67, "coal")
    for side in (-1, 1):
        m.rod((side * 21.31, 7.62, -17.16), (side * 21.31, .94, 3.13), .76, "steel")
    tiers = ("silver", "mint", "blue", "violet", "sun")
    for row in range(3):
        for col in range(5):
            x, z = -16 + col * 8, -10 + row * 10
            m.bevel((x, -2.42, z), (7.61, .52, 9.62), .21, tiers[col], segments=1)
            m.box((x, -2.7, z), (6.93, .23, 8.88), "ink")
            _rosette(m, (x, -2.84, z + .27), 1.31, "coal", tips=6)
            for i in range(col+1):
                m.box((x - .51 * col + 1.02 * i, -2.85, z-3.43), (.67, .13, .31), tiers[col])
            for side in (-1, 1):
                # Small retaining clips frame the cards without covering them.
                m.box((x + side * 3.64, -2.93, z-3), (.21, .67, 1.74), "steel")
    _screws(m, (-21.31, 21.31), -2.43, (-14.09, 14.38), radius=.37)
    # Give the motorized feeder a real throat. A card can start completely
    # hidden inside it and slide out edge-first without crossing the cabinet.
    m.bevel((0, -4.13, -15.54), (33.71, 8.63, .96), .38, "coal")
    m.bevel((0, -4.13, -17.67), (33.71, 8.63, .58), .21, "coal")
    m.bevel((0, -8.27, -15.57), (30.63, .9, .93), .31, "brass")
    m.bevel((0, -8.28, -17.58), (30.63, .87, .48), .16, "brass")
    m.box((0, .03, -16.68), (7.4, .18, 1.42), "ink")
    for side in (-1, 1):
        m.bevel((side*10.25, -4.13, -16.68), (13.2, 8.63, 1.86), .33, "coal")
        m.bevel((side*9.48, -8.27, -16.68), (11.66, .9, 1.61), .27, "brass")
        m.cylinder((side*13.19, -8.59, -16.39), .79, .46, "cyan", axis="y", segments=16)
    m.cylinder((0, -8.77, -15.65), .35, 7.11, "steel", axis="x", segments=14)
    m.cylinder((0, -8.77, -17.59), .26, 7.11, "steel", axis="x", segments=14)


def _card(m, series=0):
    # Tiny relief prints distinguish the courtyard, skyline and after-dark
    # collections even at a distance. Rarity is indicated by the pocket trim.
    m.bevel((0, 0, 0), (6.47, .36, 8.61), .14, "brass")
    m.bevel((0, -.18, 0), (6.09, .17, 8.13), .055, "navy", segments=1)
    sky = ("mint", "denim", "ink")[series]
    m.bevel((0, -.26, .75), (5.49, .16, 5.97), .05, sky, segments=1)
    m.box((0, .19, 0), (5.61, .11, 7.55), "clay")

    def patch(x, z, w, h, depth, tone):
        m._face([(x+u*w/2, -depth, z+v*h/2) for u, v in
                 ((-1, -1), (1, -1), (1, 1), (-1, 1))], tone)

    if series == 0:
        # A balcony tree against the courtyard arch and late-afternoon sun.
        m.cylinder((1.14, -.39, 2.18), .97, .09, "sun", axis="y", segments=20)
        patch(0, -1.59, 5.44, 1.17, .46, "cream")
        for side in (-1, 1):
            patch(side*2.27, .62, .76, 3.91, .48, "paper")
            patch(side*2.22, 2.65, .96, .32, .49, "cream")
        patch(0, -.13, .4, 1.77, .49, "walnut")
        for x, z, radius, color in ((-.63, .91, .87, "pine"), (.61, .89, .84, "pine"),
                                     (-.28, 1.69, .95, "leaf"), (.13, .76, .72, "leaf")):
            m.cylinder((x, -.52-z*.04, z), radius, .09, color, axis="y", segments=12)
        m._face([(-.81, -.58, -1.61), (.81, -.58, -1.61), (1, -.58, -.57), (-1, -.58, -.57)], "clay")
        patch(0, -.58, 2.16, .28, .61, "brass")
    else:
        if series == 1:
            m.cylinder((-1.2, -.4, 1.96), 1.1, .09, "orange", axis="y", segments=24)
            patch(0, -.85, 5.44, 2.63, .46, "peach")
            heights = (2.05, 3.04, 4.83, 3.44, 2.5)
        else:
            m.cylinder((.71, -.39, 1.94), 1.13, .09, "ice", axis="y", segments=24)
            m.cylinder((1.13, -.478, 2.25), 1.01, .09, "ink", axis="y", segments=24)
            for x, z in ((-1.92, 2.83), (-.73, 3.08), (-1.34, 1.66), (2.19, 1.62), (.21, .44)):
                _rosette(m, (x, -.41, z), .23, "paper", tips=4)
            heights = (2.03, 2.67, 1.84, 2.34, 2.78)
        for i, height in enumerate(heights):
            x = (i-2)*1.06
            tone = ("navy", "ink", "steel", "navy", "coal")[i]
            patch(x, -2.11+height/2, 1.02, height, .56, tone)
            for j in range(int((height-.23)/.63)):
                for offset in (-.21, .21):
                    patch(x+offset, -1.69+j*.63, .26, .34, .60, "sun" if (i+j)%3 else "paper")
    for i, width in enumerate((4.79, 3.14, 2.41)):
        m.box((0, -.27, -2.6 - .5 * i), (width, .11, .29), "cream")


def _cactus(m):
    # Fluted saguaro stems. Each arm bends gradually from the trunk, carrying
    # its longitudinal ribs, areoles and spines around the bend.
    def stem(path, ribs, phase):
        slices = []
        for j, (x, y, z, radius) in enumerate(path):
            p, q = path[max(0, j-1)], path[min(len(path)-1, j+1)]
            angle = math.atan2(q[0] - p[0], q[2] - p[2])
            row = []
            for i in range(2 * ribs):
                a = math.pi * i / ribs + phase + .012 * j
                u, v = math.cos(a), math.sin(a)
                d = radius * (.846 if i % 2 else 1.0)
                normal = (u * math.cos(angle), v, -u * math.sin(angle))
                pt = tuple(c + d * n for c, n in zip((x, y, z), normal))
                row.append((pt, normal))
                if not (i % 2 or j % 2 or j == 0 or radius < 2):
                    continue
                # A pair of short ivory spines at each node.
                px, py, pz = pt
                for side in (-1, 1):
                    tip = (px + normal[0] * 1.28, py + normal[1] * 1.28,
                           pz + normal[2] * 1.28 + side * .86)
                    base = [(px - .18 * v, py + .18 * u, pz - .23),
                            (px + .18 * v, py - .18 * u, pz - .14),
                            (px, py, pz + .24)]
                    for k in range(3):
                        m._face((base[k-1], tip, base[k]), "cream")
            if slices:
                prev = slices[-1]
                for i in range(2 * ribs):
                    pts, normals = zip(prev[i-1], prev[i], row[i], row[i-1])
                    m._face(pts, "leaf" if i % 2 else "pine", normals=normals)
            slices.append(row)
        for idx in (0, -1):
            for i in range(2 * ribs):
                points = [path[idx][:3], slices[idx][i-1][0], slices[idx][i][0]]
                m._face(points if idx else points[::-1], "leaf")

    def blossom(x, y, z, scale):
        for i in range(7):
            a = math.tau * i / 7
            u, v = math.cos(a), math.sin(a)
            m.rod((x, y, z), (x + 2.18 * u * scale, y + 2.18 * v * scale,
                               z + (1.61 + .44 * (i % 2)) * scale), .61 * scale,
                  "clay" if i % 2 else "pink", segments=7)
        m.turn((x, y, z), [(0, .3), (1.27 * scale, scale), (.9 * scale, 2.09 * scale),
                           (0, 2.46 * scale)], "sun", segments=10)

    stem([(0, .1 * math.sin(i), z, r) for i, (z, r) in enumerate((
        (-.6, 3.38), (3, 4.43), (7, 5.12), (11, 5.61), (15, 5.85), (19, 5.96), (23, 5.91),
        (27, 5.87), (31, 5.8), (35, 5.72), (39, 5.66), (43, 5.61), (47, 5.42),
        (50, 5.24), (53, 4.91), (55, 4.3), (56.56, 3.42), (57.62, 2.12), (58, .76)))], 12, 0)
    for side, height, reach, drift in ((-1, 16, 17, .94), (1, 28.2, 11, -1.72)):
        stem([(side * x, drift * min(1, x / 12), height + z, r) for x, z, r in (
            (2.3, 0, 2.81), (5, .24, 3.24), (7.4, .54, 3.63), (9.5, 1.37, 3.86),
            (11.39, 3.02, 3.91), (12.47, 5.53, 3.94), (12.8, 8.06, 3.92),
            (12.92, 8 + reach * .3, 3.77), (13, 8 + reach * .55, 3.74),
            (13.19, 8 + reach * .8, 3.6), (13.41, 8 + reach, 3.46),
            (13.45, 10 + reach, 2.92), (13.52, 11.6 + reach, 1.74),
            (13.52, 12 + reach, .59))], 9, .13)
        blossom(13.52 * side, drift, height + 11.76 + reach, .75)
    blossom(.4, .1, 57.8, 1.18)
    blossom(-2.18, -1.21, 56.55, .68)
    # A wind-scoured rise and low ring of gravel soften the floor seam.
    m.turn((0, 0, 0), [(0, -.84), (11.13, -.84), (11.37, .12), (8.41, .91),
                        (6.43, 1.63), (4.24, 2.12), (0, 2.23)], "dust", segments=23, aspect=.87)
    rng = random.Random(328)
    for _ in range(18):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(5.51, 10.38)
        radius = rng.uniform(.41, 1.44)
        m.turn((d * math.cos(a), .86 * d * math.sin(a), (11.34 - d) * .26),
               [(0, -.26), (radius, 0), (.78 * radius, .53 * radius), (0, .68 * radius)],
               rng.choice(("oak", "cream", "cedar", "sand")), segments=6, smooth=False)


def _ribbon(m, path, half_width, color):
    # A continuous strip with narrow rolled edges. Each section turns about
    # the vertical as it descends, leaving a visible edge even at glancing angles.
    previous = None
    for x, y, z, angle in path:
        c, s = math.cos(angle), math.sin(angle)
        ring = [(x + u*c - v*s, y + u*s + v*c, z) for u, v in
                ((-half_width, -.054), (-half_width, .054),
                 (half_width, .054), (half_width, -.054))]
        if previous:
            for i in range(4):
                m._face((previous[i-1], previous[i], ring[i], ring[i-1]), color)
        else:
            m._face(ring[::-1], color)
        previous = ring
    m._face(previous, color)


def _balloons(m):
    # The bouquet hangs from three tied necks. Ribbons curve towards a
    # shared knot and curl freely below it, without drifting through a balloon.
    for j, (x, y, z, tone) in enumerate(((-11.67, -5.45, 16.3, "red"),
                                         (9.37, -4.97, 6.36, "blue"),
                                         (2.39, 11.84, 25.54, "brass"))):
        profile = [(0, -15.4), (1.68, -15.4), (1.54, -14.91), (.74, -14.04),
                   (.96, -13.68), (.92, -13.26), (2.22, -12.37), (4.14, -10.98),
                   (6.3, -8.77), (8.16, -6.56), (9.57, -3.43), (10.07, -.23),
                   (9.96, 2.03), (9.25, 4.52), (7.91, 6.93), (6.2, 8.52),
                   (4.32, 9.57), (2.01, 10.27), (0, 10.49)]
        m.turn((x, y, z), profile, tone, segments=32, aspect=.98)
        m.turn((x, y, z-15.39), [(1.38, -.09), (1.74, -.12), (1.85, -.02),
                                  (1.78, .24), (1.57, .33), (1.38, -.09)], tone, segments=16)
        m.cylinder((x, y, z-13.86), 1.03, .38, "silver", segments=12)
        line, curl = [], []
        for i in range(17):
            t = i / 16
            line.append(((1-t) * x + math.sin(math.pi*t) * (1.4 - j),
                         (1-t) * y - math.sin(math.pi*t) * .91,
                         (z - 14.21) * (1-t) - 28 * t, t * 4.8 + j * 1.81))
        for i in range(39):
            t = i / 38
            a = t * math.tau * (2+j*.27) + j*1.16
            r = min(1, t*6) * (1.28 + .32 * j)
            curl.append((r * math.cos(a) + (j-1) * 3.41 * t, r * math.sin(a) - t*1.42,
                         -28 - t * (13 + j * 4), a + .22))
        _ribbon(m, line, .23, ("brass", "paper", "silver")[j])
        _ribbon(m, curl, .4, tone)
    # Pinched bow and crimped clasp where all three lines meet.
    for side in (-1, 1):
        bow = []
        for i in range(21):
            angle = math.tau * i / 20
            bow.append((side * 1.71 * (1 - math.cos(angle)), .52 * math.sin(angle),
                        -28 + 1.64 * math.sin(angle) + .39 * (1-math.cos(angle))))
        for a, b in zip(bow, bow[1:]):
            m.rod(a, b, .26, "brass", segments=7)
    m.bulb((0, 0, -28), 1.12, 1.27, "silver", segments=12)


def _sleeve(m, a, b, radii, color):
    """Sweep a tapered garment around a bent limb, with a slight cuff fold."""
    length = math.dist(a, b)
    x, y, z = ((q-p) / length for p, q in zip(a, b))
    h = math.hypot(y, z)
    side, up = (0, z/h, -y/h), (-h, x*y/h, x*z/h)
    count = 8
    prev = None
    for t, r in zip((-.04, .18, .74, .9, 1.09), radii):
        ring = []
        for i in range(count):
            angle = i * math.tau / count
            normal = tuple(u * math.cos(angle) + v * math.sin(angle) for u, v in zip(side, up))
            pos = tuple(p + t * (q-p) + r * n for p, q, n in zip(a, b, normal))
            ring.append((pos, normal))
        if prev:
            for i in range(count):
                points, normals = zip(prev[i-1], prev[i], ring[i], ring[i-1])
                m._face(points, color, normals=normals)
        else:
            center = tuple(p + t * (q-p) for p, q in zip(a, b))
            for i in range(count):
                m._face([center, ring[i][0], ring[i-1][0]], color)
        prev = ring
    center = tuple(p + t * (q-p) for p, q in zip(a, b))
    for i in range(count):
        m._face([center, ring[i-1][0], ring[i][0]], color)


def _glove(m, wrist, side, accent, pose):
    x, y, z = wrist
    if pose == "wave":
        # Spread four gloved fingers and a thumb, with a padded palm.
        m.bevel((x, y-.2, z+1.68), (4.41, 2.03, 4.31), .72, "ink")
        m.bevel((x, y-1.12, z+1.68), (3.24, .51, 2.79), .21, "coal", segments=1)
        for i, height in enumerate((6.01, 6.92, 7.49, 7.09)):
            dx = (i - 1.5) * 1.07
            tip = (x + dx*1.7, y-.38, z+height)
            m.rod((x+dx, y-.2, z+3.23), tip, .48, "ink", segments=7)
            m.cylinder(tip, .48, .54, "coal", segments=7)
        m.rod((x+1.44, y-.57, z+.68), (x+3.63, y-1.77, z+3.92), .69, "ink", segments=7)
        m.box((x, y-1.39, z+1.31), (2.51, .29, .4), accent)
    elif pose == "headset":
        # Hands cupped over the earphones, fingertips facing the viewer.
        m.bevel((x, y+.32, z+2.04), (2.38, 4.47, 5.64), .91, "ink", segments=1)
        m.box((x+side*1.14, y+.27, z+2.33), (.21, 2.97, .63), accent)
        for j in range(4):
            h = z + .8 + j * 1.04
            m.rod((x, y-.76, h), (x-.95*side, y-2.34, h+.33), .5, "coal", segments=6)
    else:
        m.bevel((x, y-.31, z+1.83), (4.13, 3.48, 4.53), 1.03, "ink", segments=1)
        for j in range(4):
            dx = x + (j-1.5)*.94
            m.rod((dx, y-1.85, z+1.31), (dx, y-1.69, z+3.39), .5, "coal", segments=6)
        m.rod((x - side*1.4, y-1.51, z+.72), (x - side*2.31, y-1.81, z+2.68),
              .74, "ink", segments=6)


def _helmet(m, p, accent, pose):
    """Full-face shell with a curved smoke shield and LED strip under the brow."""
    m.turn(p(0, .08, 61), [(0, -5.72), (3.24, -5.72), (4.03, -4.89), (4.72, -3.31),
                           (5.06, -1.59), (5.12, 1.96), (5.02, 3.27), (0, 3.27)],
           "ink", segments=20, aspect=1.06)
    shell = {-1: "ink", 0: "steel", 1: "silver"}[pose]
    m.turn(p(0, .12, 64.12), [(0, -.18), (5.14, -.18), (5.23, .14), (4.95, .77),
                              (4.17, 1.89), (2.94, 2.83), (1.42, 3.34), (0, 3.53)],
           shell, segments=20, aspect=1.07)
    m.cylinder(p(0, .12, 64.4), 5.24, .42, accent, aspect=1.07, segments=20)
    for side in (-1, 1):
        m.rod(p(1.01*side, -4.85, 65.36), p(1.58*side, -3.92, 66.03), .24, "ink", segments=6)
        m.rod(p(.83*side, 5.46, 61.25), p(3.07*side, 4.47, 62.34), .24, accent, segments=6)
    # The shield sweeps back to the ear pivots, curving gently in elevation
    # too. The raised silver lip, gasket and printing follow the same surface.
    def shield(a, h, offset):
        x = (5.61 - .23*h*h + offset) * math.sin(a)
        y = -(6.49 - .48*h*h + offset) * math.cos(a) - .21
        z = 61.51 + 2.18*h + (.51 - .27*h) * math.sin(a)**2
        return p(x, y, z)

    def strip(a0, h0, a1, h1, height, offset, color, steps):
        previous = None
        for i in range(steps+1):
            a, h = a0 + (a1-a0)*i/steps, h0 + (h1-h0)*i/steps
            pair = []
            for v in (h, h+height):
                pos = shield(a, v, offset)
                da = tuple(u-w for u, w in zip(shield(a+.001, v, offset), shield(a-.001, v, offset)))
                dh = tuple(u-w for u, w in zip(shield(a, v+.001, offset), shield(a, v-.001, offset)))
                n = tuple(da[j-2]*dh[j-1] - da[j-1]*dh[j-2] for j in range(3))
                pair.append((pos, tuple(c/math.hypot(*n) for c in n)))
            if previous:
                verts, normals = zip(previous[0], pair[0], pair[1], previous[1])
                m._face(verts, color, normals=normals)
            previous = pair

    for j in range(-3, 3):
        strip(-1.17, j/3, 1.17, j/3, 1/3, 0, "violet", 18)
    for h in (-1.13, 1):
        strip(-1.19, h, 1.19, h, .13, 0, "silver", 18)
    for h in (-1.24, 1.13):
        strip(-1.19, h, 1.19, h, .11, -.02, "ink", 18)
    if pose == 1:
        strip(-.64, .21, -.1, -.36, .24, .08, accent, 6)
        strip(.1, -.36, .64, .21, .24, .08, accent, 6)
    elif pose == 0:
        for j in range(-3, 4):
            h = .51 - abs(j)*.12
            strip(.176*j-.049, -h, .176*j+.049, -h, 2*h, .09, accent, 2)
    else:
        strip(-.49, -.13, .49, -.13, .26, .08, accent, 11)
        for j in (-1, 1):
            strip(.61*j-.047, -.13, .61*j+.047, -.13, .26, .08, accent, 2)
    # Chin guard, air slots and concentric alloy ear cups.
    m.turn(p(0, -1.03, 57.96), [(0, -2.12), (3.69, -2.12), (4.18, -1.54), (4.65, -.49),
                               (4.85, .57), (4.51, 1.67), (0, 1.67)],
           "ink", segments=16, aspect=1.122)
    for i in range(3):
        z, y = 57 + .53*i, -5.98 - .189*i
        m.rod(p(-1.49, y, z), p(1.49, y, z), .156, "steel", segments=6)
    for side in (-1, 1):
        m.rod(p(side*1.97, -5.96, 57.43), p(side*4.43, -3.18, 59.51),
              .4, "steel", segments=8)
        for r, x, width, color in ((2.56, 5.02, 1.39, "ink"), (2.26, 5.65, .48, "steel"),
                                    (1.84, 5.89, .47, "ink"), (1.36, 6.04, .36, accent),
                                    (.83, 6.18, .32, "steel")):
            m.cylinder(p(side*x, -.45, 60.95), r, width, color, axis="x", segments=12)
        m.cylinder(p(side*5.43, -2.12, 62.55), .49, .78, "silver", axis="x", segments=7)
        m.cylinder(p(side*5.79, -2.12, 62.55), .24, .21, "ink", axis="x", segments=6)


def _crowd(m, pose=0):
    # The front row waves to the room and cups a headset. The taller
    # spectator behind them pumps a fist and holds up a light stick.
    # Rows specify the elbow and wrist in the jacket's local frame.
    gestures = {
        -1: (((-11.28, -4.51, 59.92), (-8.58, -6.21, 69.43), "wave"),
             ((11.61, -5.46, 43.13), (3.12, -8.23, 47.89), "fist")),
        0: (((-11.74, -.64, 59.48), (-7.4, -4.23, 68.57), "fist"),
            ((11.86, -2.1, 60.46), (5.29, -4.18, 68.36), "stick")),
        1: (((-11.13, -4.49, 47.55), (-7.29, -2.57, 57.64), "headset"),
            ((11.04, -4.16, 48.24), (7.23, -2.56, 57.94), "headset")),
    }

    x, y, facing, accent, kit, shift = {
        -1: (-18.71, 1.46, .09, "cyan", "navy", -1.34),
        0: (.21, 11.65, -.03, "lime", "coal", 0),
        1: (18.46, -1.83, -.08, "sun", "denim", -2.66),
    }[pose]
    u, v = math.cos(facing), math.sin(facing)

    def p(a, b, c):
        height = c + shift * max(0, min(1, (c - 5) / 26))
        return (x + a*u - b*v, y + a*v + b*u, height)

    for side in (-1, 1):
        # Split stance with trainers, cuffs and tucked trouser knees.
        d = side * (4.82 + pose * .45)
        step = side * (2.1 if pose else -2.46)
        ankle, knee, hip = p(d, step, 4.24), p(d - .5, step*.5-1.1, 18.9), p(side*3.69, 0, 32.8)
        m.bevel(p(d, step-1.38, 1.27), (5.26, 9.24, 2.43), .89, "ink", segments=1)
        m.bevel(p(d, step-1.38, 2.9), (5.19, 8.77, 3.69), .96, "coal", segments=1)
        _sleeve(m, ankle, knee, (2.24, 2.41, 2.89, 2.66, 2.8), "coal")
        _sleeve(m, knee, hip, (2.88, 2.82, 3.52, 3.63, 3.21), "ink")
        m.bevel(p(d, step-1.57, 1.48), (5.34, 9.07, .64), .24, "steel", segments=1)
        m.bevel(p(d, step-4.12, 3.37), (4.81, 2.94, 1.51), .64, kit, segments=1)
        for dz in (0, .68):
            m.box(p(d, step-3.15+dz, 4.76), (3.23, .31, .25), "steel")
        m.bevel(p(side*6.73, step*.33, 26.57), (1.49, 5.47, 5.44), .42, "coal", segments=1)
        m.cylinder(knee, 2.81, 1.37, "coal", segments=9)
        m.bevel(p(d-.5, step*.5-3.41, 18.9), (4.6, 2.45, 5.27), .91, "ink", segments=1)
        for h in (18.44, 19.36):
            m.box(p(d-.5, step*.5-4.56, h), (2.6, .37, .43), "coal")
        m.cylinder(ankle, 2.68, 1.83, kit, segments=9)
        m.cylinder(p(d, step, 5.57), 2.64, .49, accent, segments=9)
    # Hooded jackets are wider at the shoulder than the hip.
    m.turn(p(0, 0, 30.65), [(0, 0), (6.73, 0), (7.69, 1.05), (7.36, 3.58),
                              (6.86, 7.83), (7.56, 13.7), (8.96, 18.62),
                              (8.54, 21.49), (6.69, 23.26), (3.03, 24.41), (0, 24.41)],
           kit, segments=14, aspect=.64)
    m.cylinder(p(0, 0, 32.5), 7.8, .97, "ink", aspect=.65, segments=14)
    m.cylinder(p(0, 0, 50.81), 8.89, .97, accent, aspect=.65, segments=14)
    m.rod(p(0, -4.63, 33.2), p(0, -5.84, 50.86), .22, "steel", segments=6)
    m.cylinder(p(0, 0, 55.2), 3.41, 4.43, "ink", segments=10)
    m.turn(p(0, .24, 54.13), [(0, -2.26), (4.99, -2.26), (6.29, -.18), (5.96, 1.23),
                               (4.83, 1.73), (3.36, 1.27), (0, 1.27)], kit, segments=12)
    m.cylinder(p(0, 0, 55.47), 4.23, .56, "ink", segments=12)
    # The waver's daypack is shallower to leave room for the arm behind it.
    inset = 1.49 if pose == -1 else .16
    m.bevel(p(0, 4.47-inset/2, 45.12), (12.51, 5.88-inset, 16.21), 1.8, "coal")
    m.bevel(p(0, 7.04-inset, 43.56), (9.83, 2.51, 9.19), 1.04, kit)
    m.box(p(0, 8.27-inset, 46.45), (8.14, .22, .65), accent)
    m.box(p(0, 7.44-inset, 50.42), (8.47, .29, .36), "ink")
    m.box(p(2.62, 7.59-inset, 49.99), (.51, .39, 1.46), "steel")
    for dx in (-1, 1):
        m.box(p(dx*3.82, 8.29-inset, 42.76), (.49, .28, 5.33), "ink")
        m.bevel(p(dx*3.82, 8.36-inset, 43.22), (1.11, .31, 1.31), .115, "steel", segments=1)
    for side in (-1, 1):
        # Chest pocket, taped seam and release tab for the backpack.
        m.bevel(p(3.21*side, -5.02, 44.94), (3.7, 1.04, 5.16), .49, kit)
        m.rod(p(1.63*side, -5.69, 46.66), p(4.77*side, -5.46, 46.66),
              .24, "ink", segments=6)
        m.box(p(2.21*side, -5.69, 46.12), (.68, .26, 1.41), "steel")
        m.box(p(5.26*side, -4.61, 45.29), (1.47, .91, 2.26), "ink")
        m.rod(p(4.33*side, -4.81, 52.81), p(5.24*side, -4.52, 42.61),
              .48, "coal", segments=6)
        m.rod(p(1.21*side, -5.09, 36.11), p(5.21*side, -3.16, 39.13),
              .26, "steel", segments=6)
        m.rod(p(5.24*side, -4.52, 42.61), p(5.19*side, -4.56, 44.12),
              .51, accent, segments=6)
    for side, (joint, hand, action) in zip((-1, 1), gestures[pose]):
        shoulder = p(side*7.6, 0, 50.95)
        elbow, wrist = p(*joint), p(*hand)
        _sleeve(m, shoulder, elbow, (2.78, 3.29, 2.61, 2.83, 2.4), kit)
        _sleeve(m, elbow, wrist, (2.44, 2.57, 2.29, 2.44, 1.93), kit)
        m.turn(elbow, [(0, -2.83), (1.94, -2.36), (2.92, -1.17), (3.06, .46),
                       (2.63, 1.64), (1.82, 2.41), (0, 2.83)], "coal", segments=10)
        cuff = tuple(a + (b-a)*.84 for a, b in zip(elbow, wrist))
        m.rod(cuff, wrist, 2.66, accent, segments=12)
        _glove(m, wrist, side, accent, action)
        if action == "stick":
            cap = p(-1.67, -6.74, 83.7)
            m.rod((wrist[0], wrist[1], wrist[2]+3.13), cap, .93, accent, segments=10)
            m.cylinder(cap, .98, .59, "ice", segments=10)
    _helmet(m, p, accent, pose)


def _gate(m, width=114):
    # The bottom seal stops at crouch height. The rear and front both carry
    # a caution band so players on either side can read the opening.
    edge = width / 2 - 1.53
    bottom, top = 44, 127
    for x in range(3 - width // 2, width // 2, 6):
        m.cylinder((x, 0, 85.5), .77, 78.1, "steel", segments=10)
    for z in range(55, top, 11):
        m.cylinder((0, 0, z), .71, width-2, "silver", axis="x", segments=10)
    for side in (-1, 1):
        m.bevel((side * edge, 0, 85.5), (3.06, 4.52, 83), .38, "coal")
        m.bevel((side * (edge - .14), 0, 85.5), (1.98, 5.04, 81.33), .36, "steel")
        for z in (51.3, 85.5, 119.7):
            m.cylinder((side * edge, 0, z), 1.23, 5.79, "steel", axis="y", segments=14)
            m.cylinder((side * edge, 0, z), .69, 6.23, "ink", axis="y", segments=6, smooth=False)
    for z in (49.4, 121.6):
        m.bevel((0, 0, z), (width - 5.54, 3.96, 7.94), .39, "steel")
        m.box((0, 0, z), (width - 5.71, 4.19, 5.9), "orange")
        for side in (-1, 1):
            _chevrons(m, 0, side*2.14, z, width-6.24, 5.88,
                      count=width//9, back=side > 0)
            for x in (8-width/2, width/2-8):
                m.bevel((x, side*2.24, z), (5.79, .48, 3.05), .19, "ink", segments=1)
                m.bevel((x, side*2.51, z), (4.98, .36, 2.31), .14, "sun", segments=1)
    m.bevel((0, 0, bottom + .92), (width-4, 4.64, 1.84), .54, "ink")
    m.bevel((0, 0, top - .89), (width-4, 4.64, 1.78), .51, "coal")


def _coin(m):
    # Small two-sided casino coin with reeded edge, stamped fields and raised
    # H/T marks. The front is heads, a half turn exposes the reverse.
    m.turn((0, 0, 0), [(0, -.24), (2.93, -.24), (3.08, -.18), (3.14, -.12),
                        (3.14, .12), (3.08, .18), (2.93, .24), (0, .24)],
           "brass", axis="y", segments=48)
    for i in range(48):
        a = math.tau * i / 48
        x, z = 3.13 * math.cos(a), 3.13 * math.sin(a)
        m.cylinder((x, 0, z), .064, .28, "brass", axis="y", segments=6)
    for side in (-1, 1):
        m.cylinder((0, side*.24, 0), 2.83, .11, "cream", axis="y", segments=40)
        m.cylinder((0, side*.28, 0), 2.68, .11, "brass", axis="y", segments=40)
        m.cylinder((0, side*.32, 0), 2.13, .11, "pine" if side < 0 else "clay",
                   axis="y", segments=36)
        for i in range(16):
            a = math.tau * i / 16
            m.cylinder((2.4 * math.cos(a), side*.36, 2.4 * math.sin(a)), .109, .1,
                       "cream", axis="y", segments=8)
    for x in (-.76, .76):
        m.bevel((x, -.39, 0), (.58, .21, 2.56), .066, "cream")
    m.box((0, -.41, 0), (1.03, .17, .51), "cream")
    m.bevel((0, .39, -.22), (.57, .21, 2.2), .066, "cream")
    m.bevel((0, .39, 1), (2.31, .21, .57), .066, "cream")


def _sheet(m, bounds, cells, sample, texcoord):
    """Shared vertices, UVs and analytical derivatives for fabric and water."""
    x0, y0, x1, y1 = bounds
    cols, rows = cells
    lines = []
    for j in range(rows+1):
        y = y0 + (y1-y0) * j / rows
        row = []
        for i in range(cols+1):
            x = x0 + (x1-x0) * i / cols
            z, dx, dy = sample(x, y)
            length = math.hypot(dx, dy, 1)
            row.append(((x, y, z), texcoord(x, y), (-dx/length, -dy/length, 1/length)))
        if lines:
            prev = lines[-1]
            for i in range(cols):
                pts, uv, normals = zip(prev[i], prev[i+1], row[i+1], row[i])
                m._face(pts, None, uv, normals=normals)
        lines.append(row)


def _rug(m):
    # Softly curled edges, narrow bound sides and uneven cotton fringe.
    def fold(x, y):
        a, b = (x / 49.5)**12, (y / 68)**12
        height = .085 * a + .062 * b
        return height, .085 * 12 / 49.5 * (x/49.5)**11, .062 * 12 / 68 * (y/68)**11
    _sheet(m, (-49.5, -68, 49.5, 68), (24, 32), fold,
           lambda x, y: (.5 + x / 99.3, .5 + y / 136.5))
    for side in (-1, 1):
        for axis in (0, 1):
            x, y = 49.5 * side, 68 * side
            a, b = ((x, -y), (x, y)) if axis == 0 else ((x, y), (-x, y))
            m._face([(*a, -.38), (*b, -.38), (*b, .147), (*a, .147)],
                    None, [(.046, .11), (.046, .91), (.055, .91), (.055, .11)])
        rng = random.Random(18 * side + 19)
        for i in range(87):
            x = -48.21 + 1.12 * i
            dx, length = rng.uniform(-.44, .44), rng.uniform(2.13, 3.83)
            strand = [(x-.48, side*67.93, .091), (x+.48, side*67.93, .091),
                      (x+dx+.29, side*(68+length), -.26), (x+dx-.29, side*(68+length), -.26)]
            m._face(strand if side > 0 else strand[::-1], None,
                    [(.005, .01), (.013, .01), (.013, .045), (.005, .045)])


def _rug_color(u, v):
    # Symmetric, hand-knotted medallions, palmettes and guard stripes. The
    # small position drift and warp/weft variation keep the pile from tiling.
    x = abs(u - .5) * 99
    y = abs(v - .5) * 136
    x += .12 * math.sin(y * .55) + .06 * math.sin(y * 2.4)
    y += .11 * math.sin(x * .67)
    cream = (216, 193, 149)
    navy = (40, 51, 64)
    madder = (141, 59, 49)
    rust = (175, 90, 55)
    teal = (77, 115, 106)
    gold = (196, 144, 87)
    edge = min(49.5 - x, 68 - y)
    if edge < 2.1:
        color = cream if edge < 1.2 else madder if edge < 1.67 else navy
    elif edge < 4.24 or 10.92 <= edge < 13.1:
        stripe = (x + y) % 3.12
        color = navy if stripe < 1.21 else gold if stripe < 1.89 else rust
    elif edge < 10.92:
        a, b = abs((x if edge == 68-y else y) % 10 - 5), abs(edge - 7.58)
        d = a + 1.43 * b
        color = navy if d < 1.38 else cream if d < 3.36 else teal if d < 4.27 else madder
        if b > 2.59:
            color = gold
    elif edge < 14.4:
        color = cream if edge < 13.86 else navy
    else:
        a = abs(x % 8 - 4)
        b = abs(y % 8 - 4)
        distance = x + y * .72 + abs((y * .84) % 5 - 2.5) * .59
        corner = (35 - x) + (53 - y) * .73
        color = madder
        if corner < 14.2:
            color = cream if corner > 12.41 else navy
        elif distance < 6.35:
            color = gold if distance > 3.12 else madder
        elif distance < 13.62:
            color = teal if distance < 11.83 else cream
        elif distance < 23.1:
            color = navy if distance < 21.51 else gold
        elif distance < 25.47:
            color = rust if distance < 24.52 else cream
        if a + b < 1.41:
            color = cream if color != cream else navy
        elif abs(a-b) < .55 and a < 2.68:
            color = gold
        elif y < 2.71 and x > 24 or x < 2.13 and y > 30:
            color = gold if abs((x+y) % 4 - 2) < 1.3 else teal
    pile = 1 + .067 * math.sin(v * math.tau * 167) + .051 * math.sin(u * math.tau * 116)
    pile += .042 * math.cos((u + .11 * v) * math.tau * 7)
    return tuple(round(c * pile) for c in color)


def _rain(m):
    # Two staggered streams occupy only the open-air gaps beside the gallery.
    # Each streak is crossed transparent strips. Matching positions every
    # 128 units make the vertical wrap invisible below the apartment roofline.
    rng = random.Random(820)
    for _ in range(342):
        if rng.random() < .66:
            x, y = rng.uniform(-58, 180), rng.uniform(-90, 162)
        else:
            x, y = rng.uniform(-282, 90), rng.uniform(337, 421)
        base = rng.uniform(0, 128)
        w = rng.uniform(.34, .72)
        h = rng.uniform(8.2, 17.2)
        for i in range(6):
            z = base + 128 * i
            for dx, dy in ((w, 0), (0, w)):
                a, b = x - dx, x + dx
                c, d = y - dy - 170, y + dy - 170
                m._face([(a, c, z), (b, d, z), (b-.13*h, d+.038*h, z+h),
                         (a-.13*h, c+.038*h, z+h)], None,
                        [(.01, .01), (.99, .01), (.99, .99), (.01, .99)])


def _rain_color(u, v):
    width = max(0, 1 - (u * 2 - 1)**2)
    falloff = min(1, v * 13) * (1-v)**1.19
    return 180, 201, 213, round(192 * width**2 * falloff)


def _sand(m):
    # Cover the two upstairs floorplates independently. A phantom sand bridge
    # across the open stairwell would obscure enemies and mask the drop.
    def ripple(x, y):
        # Long undulations are sampled by the mesh. The much shorter wind
        # ripples belong in the texture so the grid cannot alias their crests.
        sweep = .024 * x - .017 * y
        a = .031 * x + .055 * y + math.sin(sweep)
        b = .061 * x - .049 * y
        dx = .089 * (.031 + .024 * math.cos(sweep)) * math.cos(a) + .041 * .061 * math.cos(b)
        dy = .089 * (.055 - .017 * math.cos(sweep)) * math.cos(a) - .041 * .049 * math.cos(b)
        return .089 * math.sin(a) + .041 * math.sin(b), dx, dy
    for x, y, u, v, floor, cells in (
        (-480, -555, 610, 454, 0, (53, 49)), (-480, -345, -75, 180, 192, (21, 26)),
        (198, -82, 610, 454, 192, (21, 26)),
    ):
        def sample(a, b):
            z, dx, dy = ripple(a, b)
            return z + floor, dx, dy
        def wind(a, b):
            return a / 147 + .073 * math.sin(.017 * b), b / 147 + .069 * math.cos(.024 * a)
        _sheet(m, (x-65, y+54, u-65, v+54), cells, sample, wind)


def _sand_color(u, v):
    # The lee and windward slopes have different tones. Break up each crest
    # with intersecting ripples, iron-rich grains and fine quartz flecks.
    x, y = math.tau * u, math.tau * v
    phase = 14*y + 4*x + 1.61*math.sin(2*x + y) + .82*math.sin(5*x - 3*y)
    ridge = math.sin(phase) + .51 * math.sin(2*phase + 1.42)
    ripple = math.sin(3*x - 23*y + 2.1 * math.cos(x + 3*y))
    variation = math.sin(2*x - 3*y) * math.cos(x + y)
    wave = (10 + 6*variation) * ridge + 6*ripple + 5*math.cos(x-y) + 3*math.sin(3*x+2*y)
    i, j = int(u * 512) % 512, int(v * 512) % 512
    grain = (i * 73856093) ^ (j * 19349663)
    grain = ((grain * 3266489917) >> 19) & 1023
    fleck = -64 if grain < 42 else 36 if grain > 980 else 0
    value = round(wave + (grain - 512) / 25 + fleck)
    return 207 + value, 174 + value, 119 + value


def _water(m):
    # The normal is the analytic derivative of the same shallow wave field
    # that drives the mesh, so grazed light is continuous across triangles.
    waves = ((.14, .069, .019), (.094, -.033, .083), (.073, .093, -.061))
    def sample(x, y):
        z = dx = dy = 0
        for amplitude, a, b in waves:
            phase = a*x + b*y
            z += amplitude * math.sin(phase)
            slope = amplitude * math.cos(phase)
            dx += a * slope
            dy += b * slope
        return z, dx, dy
    _sheet(m, (-576, -540, 576, 540), (64, 60), sample, lambda x, y: (x / 218, y / 218))


def _water_color(u, v):
    x, y = math.tau * u, math.tau * v
    a = 3*x + 9*y + 1.7*math.sin(2*x-y) + .84*math.cos(5*x+3*y)
    b = 5*x - 7*y + 1.38*math.cos(2*y - 3*x) + .63*math.sin(9*y-3*x)
    ripples = math.sin(2*a - b) + .61 * math.cos(4*a - b)
    facets = math.sin(a) * math.cos(b)
    crest = max(0, .67 * facets + .41 * ripples - .41)
    light = int(12*math.sin(a) + 8*math.cos(b) + 6*ripples + 112*crest**2)
    return 57 + light, 117 + light, 132 + light, 105 + light // 2


def _alpha_image(size, paint):
    rgba = bytearray()
    for y in range(size):
        for x in range(size):
            rgba.extend(paint((x + .5) / size, 1 - (y + .5) / size))
    return roll_props._rgb_tiff(size, rgba, alpha=True)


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
    ("rain", _rain, "plastic", 0),
    ("sand", _sand, "rock", 0),
    ("water", _water, "plastic", 0),
    ("gate_short", lambda m: _gate(m, 84), "metal", .22),
    ("crystal", _crystal, "metal", .44),
    ("case", _case, "metal", .2),
    ("duel", _duel, "metal", .2),
    ("coin", _coin, "metal", 0),
    ("reel", _reel, "metal", 0),
    ("die", _die, "plastic", 0),
    ("ram", _ram, "metal", 0),
    ("pour", _pour, "plastic", 0),
    ("orb", _orb, "metal", .4),
    ("lid", _lid, "metal", 0),
    *playing_cards.BUILDERS,
    ("waver", lambda m: _crowd(m, -1), "metal", .67),
    ("fan", lambda m: _crowd(m, 1), "metal", .67),
    ("blown", lambda m: _speaker(m, blown=True), "metal", 0),
    ("skyline", lambda m: _card(m, 1), "plastic", .64),
    ("nocturne", lambda m: _card(m, 2), "plastic", .64),
)
MODELS = tuple("nb_m_" + key for key, *_ in BUILDERS)


def assets():
    for i, (key, make, surface, light) in enumerate(BUILDERS):
        mesh = Mesh()
        make(mesh)
        spec = {"surface": surface}
        if light:
            spec["emission"] = light
        if key.startswith("rank_"):
            pixels = playing_cards.atlas()
            spec["gloss"] = [2.4, 5.6]
        elif key == "water":
            pixels = _alpha_image(256, _water_color)
            spec["gloss"] = [9, 14]
            spec["sheer"] = True
        elif key == "rain":
            pixels = _alpha_image(64, _rain_color)
            spec["gloss"] = [8, 12]
            spec["sheer"] = True
        elif key == "sand":
            pixels = roll_props._finish(_sand_color, 846, 512)
        elif key == "rug":
            pixels = roll_props._finish(_rug_color, 707, 512)
        else:
            pixels = event_finishes.atlas()
        yield MODELS[i], mesh.obj(MODELS[i]), pixels, spec
