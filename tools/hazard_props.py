"""Original apartment event models, with one painted material per rigid prop.

Apertures in the steam and refuge rings follow the server's radii. Props
lacking a floor base, including the wall, pivot around their visible center.
"""

from __future__ import annotations

import math

if __package__:
    from . import mixed_props, roll_props
else:
    import mixed_props
    import roll_props


def _band(m, r, z, width, color, height=1.1):
    m.turn((0, 0, z), [(r - width, 0), (r, 0), (r, height),
                       (r - width, height), (r - width, 0)], color, segments=48)


def _boundary(m, radius, warning):
    color, edge = ("orange", "sun") if warning else ("blue", "cyan")
    _band(m, radius, 1.0, 3, color)
    _band(m, radius - 4.0, 1.1, 1.5, edge)
    for i in range(16):
        angle = math.tau * i / 16
        x, y = (radius - 1.5) * math.cos(angle), (radius - 1.5) * math.sin(angle)
        m.cylinder((x, y, 2.4), 1.5, 1.5, edge, segments=8)
        if i % 4 == 0:
            m.turn((x, y, 3), [(0, 0), (1.6, 0), (1.6, 4), (0, 7)], "white", segments=8)


def _dish(m):
    m.turn((0, 0, 0), [(0, -5), (7, -5), (12, -3), (16, -1),
                       (16, 1), (9, 3), (0, 3)], "silver")
    m.turn((0, 0, 0), [(9, 3), (7, 6), (4, 8), (0, 8)], "leaf")
    _band(m, 16.25, -.6, 1.3, "lime", 1.25)
    m.cylinder((0, 0, -5), 4.8, 2, "lime")
    for i in range(8):
        t = math.tau * i / 8
        m.bulb((11 * math.cos(t), 11 * math.sin(t), 2.4), 1.5, 1.25, "lime", segments=8)


def _bolt(m):
    m.bulb((0, 0, 0), 4.8, 4.8, "lime", segments=12)
    for axis in "xyz":
        m.cylinder((0, 0, 0), 1.65, 11.5, "white", segments=8, axis=axis)


def _flame(m):
    for i, (x, y, h) in enumerate(((-17, -2, 26), (-9, 4, 45), (-1, -3, 56),
                                    (6, 5, 28), (12, -1, 36), (20, 3, 22))):
        m.turn((x, y, 0), [(0, 0), (5, 0), (7, h * .26), (5, h * .62), (0, h)],
               "orange" if i % 2 else "red", segments=8)
        m.turn((x + 1, y - 5, 1), [(0, 0), (4, 0), (5, h * .2), (0, h * .6)], "sun", segments=8)


def _stripes(m):
    for x in (-24, 24):
        m.box((x, 0, 2), (8, 18, 4), "coal")
        m.box((x, 0, 26), (3, 3, 48), "steel")
        m.cylinder((x, 0, 56), 2.5, 4, "coal")
        m.bulb((x, 0, 59), 2.3, 3, "sun", segments=12)
    m.box((0, 0, 51), (64, 5, 10), "paper")
    for side in (-1, 1):
        for x in range(-28, 24, 10):
            panel = [(x + a, 2.55 * side, z) for a, z in ((0, 46), (5, 46), (10, 56), (5, 56))]
            m._face(panel if side < 0 else panel[::-1], "orange")


def _well(m):
    m.bulb((0, 0, 0), 13.5, 13.5, "ink")
    _band(m, 20, -1.4, 6.5, "violet", 2.8)
    for arm in range(3):
        for i in range(10):
            t = math.tau * arm / 3 + .17 * i
            r = 18 + i * 1.9
            m.box((r * math.cos(t), r * math.sin(t), (i - 3) * .9),
                  (4 - .24 * i, 4 - .24 * i, 2), "pink" if i < 5 else "ice")


def _moon(m):
    m.bulb((0, 0, 0), 19, 19, "red", segments=32)
    for i, (h, size) in enumerate(((-10, 3), (3, 5), (11, 2.5), (-3, 4), (7, 3.5), (-8, 5))):
        t = i * math.tau / 6
        r = math.sqrt(19 * 19 - h * h) - size * .7
        m.bulb((r * math.cos(t), r * math.sin(t), h), size, size, "clay", segments=12)
    _band(m, 28, -.6, 2, "orange")


def _fissure(m):
    # A tapering seam over offset pieces of broken floorboard.
    for i, y in enumerate((0, 2, 3, -1, -3, 1, 3, -1, -3, 0)):
        x = -22.5 + i * 5
        m.box((x, y, .6), (5.05, 12, 1.15), "coal")
        m.box((x, y, 1.25), (5.1, 8, .8), "orange")
        m.box((x, y, 1.8), (5.1, 2 + i % 3, .4), "sun")
        if i % 3 == 1:
            m.box((x, y + 5, 2.4), (3.1, 4, 3), "clay")


def _wall(m):
    m.box((0, 0, 0), (4, 64, 60), "cream")
    for row in range(6):
        lengths = (16, 16, 16, 16) if row % 2 else (8, 16, 16, 16, 8)
        edge = -32
        for col, length in enumerate(lengths):
            m.box((0, edge + length / 2, row * 10 - 25), (5, length - 1, 9),
                  "clay" if (col + row * 2) % 4 else "cedar")
            edge += length
    for z in (-31, 31):
        m.box((0, 0, z), (7, 68, 3), "steel")
    for y in (-24, 24):
        m.cylinder((0, y, -31), 3, 4, "coal", axis="y", segments=12)


def _warden(m):
    # A rolling building intercom with a searchlight, visor and red beacon.
    m.turn((0, 0, 0), [(0, 1), (10, 1), (13, 4), (12, 9), (7, 12),
                       (7, 16), (10, 17), (12, 44), (0, 44)], "navy", segments=12)
    _band(m, 13, 5, 2, "sun", 2)
    _band(m, 11, 24, 3, "steel", 3)
    m.box((9, 0, 35), (7, 11, 12), "coal")
    for z in (32, 34, 36, 38):
        m.box((12.6, 0, z), (.5, 8, .65), "silver")
    m.cylinder((0, 0, 49), 7, 10, "steel")
    m.cylinder((0, 0, 55), 13, 2, "ink")
    m.bulb((0, 0, 56), 8, 5, "red", segments=16)
    m.cylinder((6, 0, 49), 5, 5, "coal", axis="x")
    m.cylinder((9, 0, 49), 4, 1.2, "sun", axis="x")
    m.bulb((10, 0, 49), 3, 3, "paper", segments=12)


def _cell(m):
    for z in (1, 68):
        _band(m, 26, z, 2.8, "red", height=2.5)
    for i in range(12):
        t = math.tau * i / 12
        m.cylinder((25 * math.cos(t), 25 * math.sin(t), 35), .72, 67, "brass", segments=8)


def _mist(m):
    # Translucence is suggested with pale bands and the shared fog overlay.
    m.bulb((0, 0, 38), 13.5, 12.5, "foam", segments=16)
    _band(m, 15, 34, 3, "ice", 2)
    for side in (-1, 1):
        m.bulb((12, side * 5, 40), 3, 4, "navy", segments=10)
        m.bulb((14.6, side * 5, 41), 1.35, 1.35, "white", segments=8)
    for i in range(8):
        for j in range(8):
            t = i * math.tau / 8 + math.sin(j * .76) * .28
            r = 9 + .95 * j
            x, y = math.cos(t) * r, math.sin(t) * r
            m.cylinder((x, y, 31 - 3.7 * j), 2.8 - .22 * j, 4.2,
                       "cyan" if j % 3 else "ice", segments=8)


def _collector(m):
    m.turn((0, 0, 0), [(0, 0), (11, 0), (11, 2), (5, 5), (5, 17),
                       (9, 19), (9, 20), (0, 20)], "brass")
    m.box((0, 0, 30), (20, 14, 20), "felt")
    m.box((0, 0, 40), (22, 16, 2), "brass")
    m.cylinder((0, 0, 47), 8, 12, "oak")
    m.cylinder((0, 0, 53), 11, 1.6, "ink")
    m.cylinder((0, 0, 57), 8.2, 7, "navy")
    m.cylinder((0, 0, 55), 8.4, 1.5, "brass")
    for side in (-1, 1):
        m.box((0, 7.3 * side, 34), (16, 1.1, 5), "brass")
        m.box((0, 7.95 * side, 34), (14, .45, 1.8), "ink")
        m.box((0, 8.3 * side, 30.7), (10, .55, 7), "paper")
        for z in (29.4, 31.5):
            m.box((0, 8.65 * side, z), (7, .2, .62), "felt")
        for x in (-3.3, 3.3):
            m.cylinder((x, 7 * side, 49), 2.6, 1.5, "ink", axis="y", segments=14)
            m.cylinder((x, 7.9 * side, 49), 1.8, .3, "ice", axis="y", segments=14)


def _turnstile(m):
    # Pivot at the lane center. The matching use point is on the west post.
    m.box((-13, 0, 2), (10, 14, 4), "ink")
    m.box((-13, 0, 25), (7, 8, 45), "steel")
    m.box((-13, 0, 39), (9, 11, 14), "brass")
    m.box((-13, -5.7, 37), (6, .6, 6), "ink")
    m.box((-13, -6.1, 37), (1, .4, 4), "sun")
    m.box((-13, 5.7, 39), (7, .6, 7), "red")
    m.box((-13, 6.1, 39), (5, .35, 1.5), "paper")
    m.box((2, 0, 26), (27, 3, 4), "paper")
    for x in range(-8, 14, 8):
        m.box((x, 0, 26), (4, 3.15, 4.15), "red")
    m.box((0, -8, 1.2), (4, 18, .8), "lime")
    m._face([(-10, 1, 1.7), (10, 1, 1.7), (0, 13, 1.7)], "lime")


def _boiler(m):
    # Pressure dial with a hot sector, brass rim and two copper exhausts.
    m.cylinder((0, 0, 0), 12, 8, "brass", axis="x", segments=32)
    for side in (-1, 1):
        m.cylinder((side * 4.25, 0, 0), 10.4, .65, "ink", axis="x", segments=32)
        for i in range(11):
            t = math.radians(-25 + i * 23)
            m.box((side * 4.7, 8.5 * math.cos(t), 8.5 * math.sin(t)),
                  (.4, 1.5, 1.5), "red" if i < 4 else "sun")
        m.cylinder((side * 5.2, 0, 0), 1.7, 1.6, "orange", axis="x", segments=12)
        for i in range(1, 8):
            m.box((side * 5.4, i * .76, i * .65), (.7, 1, 1), "red")
        m.cylinder((0, side * 13, 0), 2.6, 15, "clay", segments=12)
        m.cylinder((0, side * 13, 7), 3.2, 3, "brass", segments=12)
        m.cylinder((0, side * 13, 8.7), 1.9, .6, "orange", segments=12)


BUILDERS = (
    ("dish", _dish, "metal", .48),
    ("bolt", _bolt, "plastic", 2),
    ("refuge", lambda m: _boundary(m, 54, False), "metal", 1.25),
    ("flame", _flame, "plastic", 1.35),
    ("stripes", _stripes, "metal", .28),
    ("well", _well, "plastic", .48),
    ("moon", _moon, "rock", .75),
    ("fissure", _fissure, "rock", 1.05),
    ("wall", _wall, "rock", .16),
    ("warden", _warden, "metal", .39),
    ("cell", _cell, "metal", .56),
    ("mist", _mist, "plastic", .43),
    ("collector", _collector, "metal", .28),
    ("turnstile", _turnstile, "metal", .4),
    ("boiler", _boiler, "metal", .65),
    ("steam", lambda m: _boundary(m, 112, True), "metal", 1.15),
)
MODELS = tuple("nb_c_" + key for key, *_ in BUILDERS)


def assets():
    for i, (key, builder, surface, emission) in enumerate(BUILDERS):
        mesh = mixed_props.Mesh()
        builder(mesh)
        name = MODELS[i]
        texture = roll_props._finish(mixed_props._paint, 906 + i, 128)
        yield name, mesh.obj(name), texture, {"surface": surface, "emission": emission}
