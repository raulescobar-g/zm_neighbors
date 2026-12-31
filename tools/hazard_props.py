"""Rigid apparatus, floor markers and original effects for the apartment hazards.

The patrol, wall and projectile travel along model +X. Machines face -Y.
The toll arm pivots at its own origin. World units and hit radii match GSC.
"""

from __future__ import annotations

import math
import random

if __package__:
    from . import city_effects, event_finishes, event_mesh
else:
    import city_effects
    import event_finishes
    import event_mesh


def _polar(angle, radius, height, offset=0):
    c, s = math.cos(angle), math.sin(angle)
    return radius * c - offset * s, radius * s + offset * c, height


def _band(m, radius, z, width, color, height=1.1, segments=48):
    m.turn((0, 0, z), [(radius - width, 0), (radius, 0), (radius, height),
                       (radius - width, height), (radius - width, 0)], color,
           segments=segments)


def _chain(m, points, radius, color, segments=8):
    """Sections of conduit with tight overlapping unions at the bends."""
    for a, b in zip(points, points[1:]):
        m.rod(a, b, radius, color, segments=segments)
    for p in points[1:-1]:
        m.bulb(p, radius * 1.05, radius * 1.05, color, segments=segments)


def _beacon(m, center, color, scale=1):
    """Sealed industrial warning light. Height includes the mounting foot."""
    for finish, profile in (
        ("coal", [(0, 0), (2.4, 0), (2.4, .9), (2, 1.28), (0, 1.28)]),
        ("silver", [(0, .78), (2.22, .78), (2.22, 1.13), (0, 1.13)]),
        (color, [(0, 1.2), (1.92, 1.2), (1.92, 3.8), (1.8, 4.42), (1.4, 4.7), (0, 4.82)]),
        ("coal", [(0, 4.52), (1.89, 4.52), (1.89, 4.86), (1.7, 5.05), (0, 5.05)]),
    ):
        m.turn(center, [(r * scale, h * scale) for r, h in profile], finish, segments=16)
    x, y, z = center
    for i in range(6):
        a = i * math.tau / 6
        p = (x + 1.99 * scale * math.cos(a), y + 1.99 * scale * math.sin(a), z + 2.86 * scale)
        m.cylinder(p, .13 * scale, 3.56 * scale, "steel", segments=6)


def _light_strip(m, radius, z, width, color, height, arcs):
    if not arcs:
        _band(m, radius, z, width, color, height, segments=96)
        return
    profile = ((radius - width, z), (radius, z), (radius, z + height), (radius - width, z + height))
    for start, end in arcs:
        steps = math.ceil((end - start) / 3.75)
        for i in range(steps + 1):
            angle = math.radians(start + (end - start) * i / steps)
            row = [_polar(angle, r, h) for r, h in profile]
            if i == 0:
                m._face(row, color)
            else:
                for j in range(4):
                    m._face((old[j - 1], row[j - 1], row[j], old[j]), color)
            old = row
        m._face(old[::-1], color)


def _boundary(m, radius, warning, arcs=()):
    """Concentric light strips, locking bolts and directional chevrons."""
    color, edge = ("orange", "sun") if warning else ("blue", "cyan")
    _light_strip(m, radius, .45, 4.8, "ink", .46, arcs)
    _light_strip(m, radius - .22, .88, 1.1, edge, .32, arcs)
    _light_strip(m, radius - 1.62, .87, 2.65, color, .26, arcs)
    _light_strip(m, radius - 5.9, .74, .58, edge, .27, arcs)
    for i in range(24):
        if arcs and not any(start + 4.5 <= i * 15 <= end - 4.5 for start, end in arcs):
            continue
        t = math.tau * i / 24
        if i % 3 == 0:
            p = _polar(t, radius - 2.8, .91)
            m.turn(p, [(0, 0), (2.21, 0), (2.21, .73), (1.8, 1.07), (0, 1.07)],
                   "coal", segments=12)
            m.cylinder((*p[:2], 2.04), 1.48, .31, edge, segments=12)
            m.cylinder((*p[:2], 2.22), 1.02, .21, "white", segments=12)
        else:
            m.cylinder(_polar(t, radius - 3, 1.27), .66, .4, "silver", segments=6)
        # Road markings point out of a blast, into a shelter.
        sign = 1 if warning else -1
        for side in (-1, 1):
            corners = [_polar(t, radius - 11 + sign * r, .99, side * s)
                       for r, s in ((.15, 0), (-2.8, 3), (-.45, 3), (2.5, 0))]
            if sign * side > 0:
                corners.reverse()
            m._face(corners, edge)


def _dish(m):
    # Spun aluminum carrier and shielded green radome. The recessed
    # projector is distinct from the outer band when seen from below.
    m.turn((0, 0, 0), [(0, -4.78), (6, -4.78), (9, -4.02), (14.6, -1.82), (15.98, -1.2),
                       (16.22, -.9), (16.22, .76), (15.84, 1.24), (10.3, 3.1),
                       (7, 3.65), (0, 3.65)], "steel", segments=48)
    _band(m, 16.38, -.62, 1, "coal", 1.24)
    _band(m, 16.44, -.27, .45, "lime", .54)
    _band(m, 8.83, 3.29, 1.36, "silver", .64)
    m.turn((0, 0, 0), [(0, 3.53), (7.72, 3.53), (7.05, 5.51), (5.75, 7.05),
                       (4.08, 8.06), (2.2, 8.66), (0, 8.87)], "felt", segments=36)
    m.turn((0, 0, 0), [(0, -6.22), (4.54, -6.22), (5.62, -5.47), (5.62, -4.3),
                       (0, -4.3)], "coal", segments=32)
    m.turn((0, 0, 0), [(0, -6.92), (2.18, -6.8), (3.83, -6.21),
                       (3.9, -5.67), (0, -5.67)], "lime", segments=32)
    _band(m, 4.49, -6.44, .4, "silver", .39)
    _band(m, 7.28, -4.89, .78, "lime", .68)
    for i in range(12):
        t = math.tau * i / 12
        center = _polar(t, 12.58, 2.14)
        m.cylinder(center, 1.26, .83, "coal", segments=12)
        m.turn((*center[:2], 2.48), [(0, 0), (1.02, 0), (.91, .43), (.6, .73), (0, .85)],
               "lime" if i % 3 else "ice", segments=12)
        m.rod(_polar(t, 8.11, -4.3), _polar(t, 14.87, -1.61), .36, "silver", segments=8)
        if i % 2 == 0:
            _chain(m, [_polar(t, r, h) for r, h in ((7.77, 3.76), (7.12, 5.59),
                   (5.8, 7.12), (4.11, 8.14), (1.89, 8.79))], .23, "silver", segments=6)
    m.cylinder((0, 0, 8.85), 2.1, .62, "silver", segments=16)
    m.cylinder((0, 0, 9.2), 1.26, .39, "lime", segments=16)


def _bolt(m):
    # The impact center is the leading white arc. All streaks trail along -X.
    m.turn((0, 0, 0), [(0, -21), (1.35, -10), (3.08, -5), (3.62, -1), (3.25, 1.43),
                       (2.44, 2.58), (1.47, 3.32), (0, 3.57)], "white", axis="x")
    # One continuous tube per filament. Shared rings prevent gaps between
    # segments when the projectile passes very close to the camera.
    for i in range(7):
        tone = "lime" if i % 2 else "mint"
        old = None
        for j in range(15):
            u = j / 14
            a = math.tau * i / 7 - 1.54 * (1 - u)
            r = .15 + 1.58 * u + 3.82 * math.sin(math.pi * u)
            x = 2.45 - (16 + (i * 3 % 5)) * (1 - u)
            y, z = math.cos(a) * r, math.sin(a) * r
            w = .18 + .45 * math.sin(math.pi * u)
            row = []
            for k in range(8):
                c, s = math.cos(math.tau * k / 8), math.sin(math.tau * k / 8)
                row.append(((x, y + w * c, z + w * s), (0, c, s)))
            for k in range(8):
                if old:
                    pts, normals = zip(old[k - 1], old[k], row[k], row[k - 1])
                    m._face(pts, tone, normals=normals)
                else:
                    m._face((row[k][0], row[k - 1][0], (x - .18, y, z)), tone)
                if j == 14:
                    m._face((row[k - 1][0], row[k][0], (x + .18, y, z)), tone)
            old = row


def _stripes(m):
    # The gap below the rail corresponds to crouch clearance. Both sides
    # carry reflective tape. The footprint fits the narrow west hall jambs.
    for x in (-18.5, 18.5):
        m.bevel((x, 0, 1.6), (8.4, 17.2, 3.2), .77, "coal")
        m.bevel((x, 0, 3.67), (5.5, 15.6, 1.24), .33, "steel")
        for s in (-1, 1):
            m.cylinder((x, s * 6.3, 4.46), 1, .67, "silver", segments=6)
            m.rod((x, s * 6.3, 4.5), (x, s * 1.5, 21), .72, "steel", segments=10)
        m.bevel((x, 0, 15.15), (4.3, 4.3, 23.4), .37, "steel")
        m.bevel((x, 0, 37.1), (3.17, 3.17, 23.2), .24, "silver")
        for z in (6.3, 26.8, 45.3):
            m.bevel((x, 0, z), (4.72, 4.72, 2.02), .24, "coal")
        for z in (30, 34.2, 38.4, 42.6):
            m.cylinder((x, 0, z), .49, 3.36, "ink", axis="y", segments=8)
        m.bevel((x, 0, 56.21), (6.1, 5, 1.7), .28, "coal")
        _beacon(m, (x, 0, 57.03), "sun", 1.13)
    m.bevel((0, 0, 51), (49.5, 4, 10), .63, "silver")
    m.bevel((0, 0, 51), (48.8, 4.21, 8.9), .27, "paper")
    for side in (-1, 1):
        for x in range(-24, 17, 8):
            panel = [(x + a, 2.2 * side, z) for a, z in ((0, 46.62), (4, 46.62),
                                                        (8, 55.38), (4, 55.38))]
            m._face(panel if side < 0 else panel[::-1], "orange")
        for x in (-18.5, 18.5):
            for z in (48.18, 53.82):
                m.cylinder((x, side * 2.34, z), .65, .42, "steel", axis="y", segments=6)


def _empty(m):
    # A discarded glass soda bottle. The center of its rolling surface
    # rests 2.24 units above the ground. The open mouth is recessed.
    m.turn((0, 0, 0), [(0, -5.73), (1.65, -5.73), (1.92, -5.86), (2.13, -5.82),
                       (2.24, -5.56), (2.24, -5.12), (2.13, -4.84), (2.13, .93),
                       (2.24, 1.14), (2.24, 1.57), (2.15, 1.94), (1.88, 2.39),
                       (1.46, 2.88), (1.11, 3.48), (.93, 4.12), (.93, 5.53),
                       (1.11, 5.64), (1.11, 6.06), (.96, 6.21), (.69, 6.21),
                       (.64, 6.06), (.64, 5.1), (0, 5.1)], "pine", axis="x", segments=24)
    m.cylinder((5.24, 0, 0), .65, .16, "ink", axis="x", segments=16)
    m.cylinder((-1.94, 0, 0), 2.16, 4.87, "paper", axis="x")
    m.cylinder((-1.94, 0, 0), 2.18, 4.12, "red", axis="x")
    m.cylinder((4.85, 0, 0), .98, .7, "red", axis="x", segments=16)
    for i in range(24):
        corners = []
        for k, d in ((i, -1), (i + 1, -1), (i + 1, 1), (i, 1)):
            t = math.tau * k / 24
            corners.append((-1.94 + math.sin(2 * t) + d * .56, 2.21 * math.cos(t), 2.21 * math.sin(t)))
        m._face(corners, "cream")


def _wall(m):
    # Running bond within a narrow rolling partition. The mortar bed stops
    # short of the brick faces, which have small independent depth changes.
    rng = random.Random(368)
    m.box((0, 0, .9), (4.19, 62.8, 56.9), "dust")
    for row in range(12):
        lengths = (12.56,) * 5 if row % 2 else (6.28,) + (12.56,) * 4 + (6.28,)
        y = -31.4
        for length in lengths:
            color = rng.choice(("clay", "clay", "clay", "clay", "cedar", "teak"))
            m.bevel((0, y + length / 2, -25.28 + row * 4.76),
                    (rng.uniform(4.88, 5.28), length - .35, 4.43), .19,
                    color, segments=1)
            y += length
    for z in (-28.52, 30.55):
        m.bevel((0, 0, z), (6.83, 67, 2.49), .36, "steel")
        m.bevel((0, 0, z + .41), (7.02, 66.85, .68), .21, "coal")
    for side in (-1, 1):
        m.bevel((0, 32.15 * side, 1), (5.87, 2.06, 57.72), .35, "steel")
        # Twin hinge knuckles and steel straps over both faces.
        for z in (-19, 18):
            m.cylinder((0, 33.14 * side, z), 1.37, 7.5, "coal", segments=12)
            for height in (-2.44, 2.44):
                m.cylinder((0, 33.14 * side, z + height), 1.53, 2.13, "silver", segments=12)
            for face in (-1, 1):
                m.bevel((face * 2.94, side * 28.08, z), (.87, 10.1, 3.18), .21, "steel", segments=1)
                for y in (24.78, 30.91):
                    m.cylinder((face * 3.56, side * y, z), .77, .46, "silver", axis="x", segments=6)
        y = 24 * side
        m.cylinder((0, y, -31.37), 2.63, 3.2, "coal", axis="y", segments=16)
        for s in (-1, 1):
            m.bevel((0, y + s * 1.87, -30.5), (3.2, .58, 4.26), .23, "steel", segments=1)
            m.cylinder((0, y + s * 2.32, -31.37), .8, .54, "silver", axis="y", segments=6)


def _warden(m):
    # A service robot converted to night watch. Twin independent drive
    # wheels, rubber bump rail, intercom, gimballed lamp and a beacon cage.
    for s in (-1, 1):
        y = 9 * s
        m.turn((0, y, 6.06), [(0, -2.2), (5.42, -2.2), (5.9, -1.7), (6.06, -1.25),
                            (6.06, 1.25), (5.9, 1.7), (5.42, 2.2), (0, 2.2)],
               "ink", axis="y", segments=24)
        m.cylinder((0, y + 2.3 * s, 6.06), 4.51, .53, "steel", axis="y", segments=24)
        m.cylinder((0, y + 2.55 * s, 6.06), 3.57, .38, "coal", axis="y", segments=24)
        m.cylinder((0, y + 2.87 * s, 6.06), 1.8, .72, "silver", axis="y", segments=8)
        for i in range(6):
            a = i * math.tau / 6
            m.cylinder((2.8 * math.cos(a), y + 2.78 * s, 6.06 + 2.8 * math.sin(a)),
                       .39, .26, "steel", axis="y", segments=6)
    m.bevel((0, 0, 8.8), (21.85, 14.69, 10.5), 2.41, "coal", segments=3)
    m.bevel((0, 0, 14.61), (23.78, 21.26, 5.72), 2.19, "ink", segments=3)
    m.bevel((0, 0, 14.38), (23.96, 21.42, 1.21), .54, "steel")
    m.bevel((0, 0, 17), (21.77, 21.24, 5.5), 2.14, "navy", segments=3)
    m.cylinder((0, 0, 23), 6.24, 8.59, "steel")
    for z in (20, 21.6, 23.2):
        m.cylinder((0, 0, z), 6.71, .78, "coal")
    m.bevel((0, 0, 32.84), (17.96, 20.71, 17.82), 3, "navy", segments=4)
    m.bevel((0, 0, 40.28), (18.33, 20.86, 1.11), .48, "silver")
    m.bevel((8.97, 0, 33), (1.3, 13.2, 10.4), .51, "steel")
    m.bevel((9.72, 0, 33), (.61, 11.89, 9.21), .25, "ink")
    for i in range(6):
        m.bevel((10.11, 0, 29.71 + i * 1.3), (.65, 10.82, .49), .19, "steel", segments=1)
    for s in (-1, 1):
        m.bevel((0, s * 10.32, 32.45), (11.84, .68, 10.85), .24, "coal")
        for x in (-4.4, 4.4):
            for z in (28.41, 36.43):
                m.cylinder((x, s * 10.79, z), .49, .37, "steel", segments=6, axis="y")
        m.bevel((0, s * 10.72, 32.46), (9.16, .71, 2.51), .29, "red")
        m.bevel((11.98, s * 5.97, 16.29), (1.52, 4.47, 1.55), .58, "sun")
    for z in (29.51, 32.51, 35.51):
        m.bevel((-9.05, 0, z), (.58, 12.73, 1.14), .24, "ink", segments=1)
    m.cylinder((0, 0, 42), 6, 2.68, "coal")
    m.cylinder((0, 0, 43.45), 5.81, .81, "steel")
    m.bevel((0, 0, 50.02), (13.72, 15.24, 14.83), 4, "steel", segments=4)
    for s in (-1, 1):
        m.cylinder((0, s * 7.81, 50.32), 4.19, 2.1, "ink", axis="y", segments=16)
        m.cylinder((0, s * 9.12, 50.32), 2.25, .67, "silver", axis="y", segments=8)
    m.turn((0, 0, 50), [(0, 5.68), (6.35, 5.68), (6.67, 6.27), (6.67, 8.46),
                        (6.22, 9.31), (5.47, 9.31), (5.1, 8.66), (0, 8.66)],
           "coal", axis="x", segments=32)
    m.cylinder((8.68, 0, 50), 4.93, .42, "brass", axis="x", segments=24)
    m.turn((0, 0, 50), [(0, 8.78), (4.33, 8.78), (4.05, 9.63), (3.2, 10.4),
                        (2.23, 10.79), (0, 11.07)], "cream", axis="x", segments=24)
    m.cylinder((11.09, 0, 50), 1.54, .34, "white", axis="x", segments=16)
    _beacon(m, (-.71, 0, 57.21), "red", 1.58)


def _cell(m):
    # The narrowest detention pad has 22.5 units of clearance. The
    # sockets clear a standing player and sit inside the retaining rings.
    for z in (.08, 66.72):
        _band(m, 21.78, z, 3.38, "coal", 3.11)
        _band(m, 21.96, z + 1.08, .53, "red", .99)
        _band(m, 18.64, z + 1.08, .46, "red", .99)
    for i in range(16):
        t = math.tau * i / 16
        m.cylinder(_polar(t, 20.1, 35), .73, 65, "steel", segments=12)
        for z in (4.04, 66):
            m.cylinder(_polar(t, 20.1, z), 1.29, 2.08, "silver", segments=10)
        if i % 4 == 0:
            m.cylinder(_polar(t, 20.1, 26.18), 1.39, 4, "coal", segments=10)
            m.cylinder(_polar(t, 20.1, 26.18), 1.56, 1.11, "red", segments=10)
    _band(m, 20.67, 25.68, 1.09, "steel", .97)


def _rent_sign(m):
    # Enamel strokes on a brass plate. Local coordinates use the front
    # elevation, with +Z up and the player approaching from -Y.
    glyphs = (
        ((0, 0, 0, 4), (0, 4, 2.5, 4), (2.5, 4, 2.5, 2), (0, 2, 2.5, 2), (1, 2, 2.7, 0)),
        ((0, 0, 0, 4), (0, 4, 2.5, 4), (0, 2, 2, 2), (0, 0, 2.5, 0)),
        ((0, 0, 0, 4), (0, 4, 2.5, 0), (2.5, 0, 2.5, 4)),
        ((0, 4, 2.8, 4), (1.4, 4, 1.4, 0)),
    )
    m.bevel((0, -8.13, 46.7), (20.14, 1.24, 7.38), .57, "brass")
    m.bevel((0, -8.78, 46.7), (19.35, .39, 6.57), .14, "pine")
    for i, strokes in enumerate(glyphs):
        x = -7.87 + i * 4.34
        for a, b, c, d in strokes:
            m.rod((x + a, -9.05, 44.7 + b), (x + c, -9.05, 44.7 + d),
                  .35, "cream", segments=8)


def _collector(m):
    # Lockable deposit safe, built around the use focus at z=38. Keep
    # the base and receipt tray inside a 26 by 22 unit slot.
    m.bevel((0, 0, 1.78), (25.65, 18.53, 3.56), .79, "coal")
    m.bevel((0, 0, 3.84), (24.12, 17.7, 1.23), .34, "brass")
    m.bevel((0, 0, 27.6), (23.51, 15.91, 48.4), 1.67, "pine", segments=3)
    m.bevel((0, 0, 51.76), (24.75, 17.86, 1.75), .81, "brass")
    m.bevel((0, 0, 52.97), (23.24, 16.63, 1.39), .61, "felt")
    _rent_sign(m)
    # Cash flap with a folded return lip and a status lamp.
    m.bevel((0, -8.28, 38.05), (19.65, 1.55, 7.02), .57, "brass")
    m.bevel((0, -9.11, 38.05), (16.75, .78, 3.27), .32, "ink")
    m.bevel((0, -9.54, 39.21), (16.39, .72, .86), .24, "steel")
    m.bevel((0, -9.64, 36.61), (17.66, 2.09, .68), .27, "brass")
    m.bevel((-3.75, -9.18, 40.68), (5.23, .58, .64), .23, "lime")
    for x in (-9.02, 9.02):
        for z in (35.38, 40.73):
            m.cylinder((x, -9.12, z), .37, .37, "oak", axis="y", segments=8)
    m.bevel((0, -8.28, 19.34), (20.64, 1.04, 26.75), .46, "ink")
    m.bevel((0, -8.83, 19.34), (19.76, .76, 25.86), .32, "felt")
    # Mechanical keypad and a thermal receipt curled out of the return slot.
    m.bevel((4.86, -9.49, 25.08), (7.9, .94, 11.52), .41, "brass")
    for i in range(4):
        for j in range(3):
            p = (2.64 + j * 2.21, -10.07, 28.86 - 2.52 * i)
            tone = "clay" if i == 3 and j == 0 else "coal"
            m.bevel(p, (1.8, .78, 1.88), .29, tone, segments=1)
            m.box((p[0], -10.5, p[2]), (.56, .13, .66), "cream")
    m.bevel((-4.53, -9.42, 29.16), (8.12, 1.54, 2.63), .53, "brass")
    m.bevel((-4.53, -10.26, 29.16), (7.24, .41, 1.13), .15, "ink")
    m.box((-4.53, -10.51, 25.1), (6.63, .19, 8.1), "paper")
    for i in range(6):
        width = (4.25, 5.76, 4.24, 5.29, 3.18, 4.46)[i]
        m.box((-7.33 + width * .5, -10.66, 28 - 1.06 * i), (width, .14, .32), "steel")
    # Keyed lock, continuous hinge and a pull handle on the lower door.
    for z in (9.51, 16.32, 23.13, 29.94):
        m.cylinder((-9.74, -9.18, z), .81, 4.37, "brass", segments=10)
    m.cylinder((4.83, -9.51, 13.27), 2.63, .93, "brass", axis="y")
    m.cylinder((4.83, -10.08, 13.27), 1.75, .71, "steel", axis="y")
    m.box((4.83, -10.48, 13.27), (.57, .19, 1.88), "ink")
    _chain(m, [(-5.97, -9.09, 13.27), (-5.97, -10.38, 13.27),
               (-.97, -10.38, 13.27), (-.97, -9.09, 13.27)], .55, "brass")
    for side in (-1, 1):
        for z in (8, 9.71, 11.42, 13.13, 14.84):
            m.bevel((side * 11.73, 0, z), (.48, 9.51, .72), .18, "coal", segments=1)


def _turnstile(m):
    # The post and its signs stay fixed. The pay arm sits on the far side
    # of the post, to clear both the reader and its raised casing.
    m.bevel((-13, 0, 1.6), (10, 13, 3.2), .71, "coal")
    for x in (-16.44, -9.56):
        for y in (-4.83, 4.83):
            m.cylinder((x, y, 3.38), .82, .78, "silver", segments=6)
    m.bevel((-13, -.6, 18.73), (7.29, 7.18, 32.06), 1.12, "steel")
    m.bevel((-13, -.6, 5.62), (8.46, 8.14, 3.9), .71, "coal")
    m.bevel((-13, -.6, 19.16), (7.63, 7.36, 1.6), .52, "brass")
    m.bevel((-13, -.6, 25.85), (8.38, 7.31, 7.26), 1.08, "coal")
    m.cylinder((-13, 3.31, 26), 3.15, 1.34, "steel", axis="y", segments=20)
    m.bevel((-13, -1.61, 38.01), (9.76, 9.18, 14.89), 1.41, "steel", segments=3)
    m.bevel((-13, -6.16, 37.93), (8.41, 1.34, 12.14), .62, "coal")
    m.bevel((-13, -6.87, 40.68), (6.61, .43, 3.44), .16, "ink")
    m.bevel((-13, -7.14, 40.68), (5.52, .36, 1.24), .13, "cyan")
    m.bevel((-13, -6.73, 36.25), (6.49, 1.86, 3.78), .64, "brass")
    m.bevel((-13, -7.74, 36.53), (5.43, .53, .92), .19, "ink")
    m.bevel((-13, -7.74, 35.34), (4.13, .74, .51), .2, "silver")
    # Rear-facing no-entry medallion. Its back is clear of the arm.
    m.cylinder((-13, 2.92, 39.36), 4.3, .54, "paper", axis="y")
    m.cylinder((-13, 3.23, 39.36), 3.88, .39, "red", axis="y")
    m.bevel((-13, 3.51, 39.36), (5.59, .31, 1.36), .1, "white")
    # Enamel arrow on the floor, pointing toward +Y.
    m.bevel((2, -7, .51), (3.88, 14.53, .58), .17, "lime")
    m._face([(-6, .05, .81), (10, .05, .81), (2, 8.9, .81)], "lime")


def _arm(m):
    # The center of the axle is the script-model origin. Negative pitch
    # raises this arm in either lane after applying the booth's yaw.
    m.bevel((13.6, 0, 0), (28.5, 2.38, 4.72), .47, "paper")
    m.cylinder((0, 0, 0), 3.27, 2.72, "coal", axis="y", segments=24)
    m.cylinder((0, 0, 0), 2.51, 3.13, "steel", axis="y", segments=20)
    m.cylinder((0, 0, 0), 1.43, 3.49, "silver", axis="y", segments=6)
    m.bevel((27.61, 0, 0), (1.24, 2.48, 4.89), .34, "coal")
    for side in (-1, 1):
        for x in (3.63, 10.96, 18.29):
            points = [(x + dx, 1.28 * side, z) for dx, z in
                      ((0, -2.12), (3.71, -2.12), (6.37, 2.12), (2.66, 2.12))]
            m._face(points if side < 0 else points[::-1], "red")


def _boiler(m):
    # The actor carries a double-faced manometer. A red zone, tapered
    # pointer and fluted brass bezel make the dial legible at a distance.
    m.turn((0, 0, 0), [(0, -3.14), (11.32, -3.14), (11.74, -2.66),
                       (11.74, 2.66), (11.32, 3.14), (0, 3.14)],
           "coal", axis="x", segments=40)
    for side in (-1, 1):
        def dial(a, r, x):
            return side * x, side * r * math.cos(a), r * math.sin(a)

        m.cylinder((side * 3.18, 0, 0), 11.87, .78, "brass", axis="x", segments=40)
        m.cylinder((side * 3.61, 0, 0), 10.73, .51, "ink", axis="x", segments=40)
        m.cylinder((side * 3.87, 0, 0), 10.24, .34, "paper", axis="x", segments=40)
        for i in range(41):
            a = math.radians(225 - 270 * i / 40)
            mark = i % 5 == 0
            if i >= 32:
                q = math.radians(225 - 270 * (i - 1) / 40)
                m._face((dial(a, 7.39, 4.16), dial(a, 9.83, 4.16),
                         dial(q, 9.83, 4.16), dial(q, 7.39, 4.16)), "red")
            m.rod(dial(a, 7.65 if mark else 8.79, 4.31), dial(a, 9.56, 4.31),
                  .21 if mark else .12, "ink", segments=6)
        a = .23
        m.rod(dial(a + math.pi, 3.54, 4.58), dial(a, 8.31, 4.58), .39, "red", segments=8)
        m.cylinder((side * 4.74, 0, 0), 1.38, 1.46, "brass", axis="x", segments=16)
        m.cylinder((side * 5.48, 0, 0), .84, .47, "coal", axis="x", segments=8)
        m.bevel((side * 4.24, 0, -5), (.44, 5.12, 1.47), .18, "steel")
        # Twin pressure relief stacks with threaded unions and copper feed.
        m.cylinder((0, side * 13.52, .43), 1.77, 12.72, "clay", segments=16)
        m.cylinder((0, side * 13.52, 6.76), 2.51, 2.54, "brass", segments=8)
        m.cylinder((0, side * 13.52, 8.19), 1.86, .62, "ink", segments=16)
        m.cylinder((0, side * 13.52, 8.46), 1.37, .31, "orange", segments=16)
        _chain(m, [(0, side * 13.52, -4.33), (0, side * 13.52, -7.51),
                   (0, side * 11.44, -9.39), (0, side * 5.23, -9.39)], 1.43, "brass")
    m.cylinder((0, 0, -11.36), 3.56, 2.52, "brass", segments=8)
    m.cylinder((0, 0, -13.47), 2.41, 2.57, "steel", segments=16)


BUILDERS = (
    ("dish", _dish, "metal", .85),
    ("bolt", _bolt, "plastic", 1.9),
    ("refuge", lambda m: _boundary(m, 54, False), "metal", 1.25),
    # Clip only the two rings whose far arcs would reappear across a wall.
    # The visible section ends follow the lines from each pad to its jambs.
    ("refuge_bedroom", lambda m: _boundary(m, 54, False, ((61, 198), (223, 299))), "metal", 1.25),
    ("refuge_hall", lambda m: _boundary(m, 54, False, ((48, 132), (222, 287))), "metal", 1.25),
    ("flame", city_effects.flame, "plastic", None),
    ("stripes", _stripes, "metal", .61),
    ("well", city_effects.well, "plastic", .92),
    ("moon", city_effects.moon, "rock", 4.75),
    ("fissure", city_effects.fissure, "rock", 1.68),
    ("fissure_rug", lambda m: city_effects.fissure(m, textile="rug"), "rock", 1.68),
    ("fissure_runner", lambda m: city_effects.fissure(m, textile="runner"), "rock", 1.68),
    ("wall", _wall, "rock", None),
    ("warden", _warden, "metal", .8),
    ("cell", _cell, "metal", .57),
    ("mist", city_effects.mist, "plastic", .17),
    ("collector", _collector, "metal", .54),
    ("turnstile", _turnstile, "metal", .59),
    ("boiler", _boiler, "metal", .52),
    ("steam", lambda m: _boundary(m, 112, True), "metal", 1.15),
    ("vapor", city_effects.vapor, "plastic", None),
    ("arm", _arm, "metal", None),
    ("empty", _empty, "plastic", None),
    ("tread", city_effects.tread, "rubber", None),
)
MODELS = tuple("nb_c_" + key for key, *_ in BUILDERS)


def assets():
    for i, (key, builder, surface, emission) in enumerate(BUILDERS):
        mesh = event_mesh.Mesh()
        builder(mesh)
        name = MODELS[i]
        spec = {"surface": surface}
        if key in city_effects.TEXTURED:
            texture = city_effects.image(key)
            if key in city_effects.TRANSLUCENT:
                spec["sheer"] = True
        else:
            texture = event_finishes.atlas()
        if emission:
            spec["emission"] = emission
        yield name, mesh.obj(name), texture, spec
