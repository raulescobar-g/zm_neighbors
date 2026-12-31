"""Original lobby soda fountain and apartment jukebox. +X faces the customer."""

from __future__ import annotations

import math

if __package__:
    from . import mixed_props, roll_props
else:
    import mixed_props
    import roll_props

MODELS = ("nb_wunderfizz", "nb_jukebox")


def _disc(m, x, z, radius, depth, color, y=0, segments=32):
    m.cylinder((x, y, z), radius, depth, color, axis="x", segments=segments)


def _jukebox(m):
    # Arched walnut shell and a recessed, chrome-edged record display.
    m.box((-1, 0, 28), (21, 38, 53), "walnut")
    _disc(m, -1, 54, 19, 21, "walnut", segments=48)
    for x, radius, color in ((9.6, 18.8, "brass"), (10, 16, "cream"), (10.4, 14, "ink")):
        _disc(m, x, 54, radius, .55, color, segments=48)
    for z, w, d, h, c in ((2, 39, 25, 4, "ink"), (5, 38, 24, 2, "silver"),
                           (7, 36, 23, 2, "red"), (37, 38, 24, 2, "brass")):
        m.box((0, 0, z), (d, w, h), c)
    for side in (-1, 1):
        for y, radius, c in ((17, 1.72, "peach"), (14.7, .6, "cyan"), (13.5, .45, "silver")):
            m.cylinder((10.5, side * y, 31), radius, 46, c, segments=12)
        for z in (9, 11, 33, 35, 51, 53):
            m.cylinder((10.5, side * 17, z), 1.96, 1, "brass", segments=12)
    # An inlaid arch of alternating bulbs over a grooved vinyl record.
    for i in range(25):
        t = math.pi * i / 24
        _disc(m, 10.65, 54 + 17.25 * math.sin(t), 0.76, 1.3,
              ("cyan", "white", "sun", "red")[i % 4], 17.25 * math.cos(t), 8)
    for i, (radius, c) in enumerate(((11.6, "steel"), (11.3, "ink"), (9.7, "coal"), (9.5, "ink"),
                                     (8, "coal"), (7.8, "ink"), (4, "red"), (2.8, "cream"), (.6, "silver"))):
        _disc(m, 10.8 + i * .16, 55, radius, .21, c)
    # Selector chart and two rows of keys. The bass grille is fluted.
    m.box((10.5, 0, 40.9), (3, 28, 6), "coal")
    for i in range(12):
        m.box((12.1, -11 + 2 * i, 41.8), (.45, 1.74, 2.65), "paper" if i % 2 else "cream")
        m.box((12.37, -11 + 2 * i, 41.9), (.2, 1.2, .38), "teak")
        m.box((12.36, -11 + 2 * i, 39.6), (1, 1.52, 1.16), "red" if i % 4 == 0 else "ice")
    m.box((9.75, 0, 21.5), (1, 26, 28), "ink")
    for i in range(-8, 9):
        h = 19 + 8 * (1 - (i / 8) ** 2)
        m.cylinder((10.9, i * 1.48, 21.7), .43, h, "brass" if i % 3 else "silver", segments=8)
    for z in (14, 15, 28, 29):
        m.box((11.42, 0, z), (.5, 25, .4), "silver")
    _disc(m, 11.75, 22, 4.3, .72, "silver")
    _disc(m, 12.16, 22, 3.65, .28, "red")
    _disc(m, 12.45, 22, 1.3, .36, "sun")


def _fizz(m):
    # Enamel base, coin slot, return cup and a carousel of coloured bottles.
    m.turn((0, 0, 0), [(0, 0), (15.6, 0), (15.6, 4), (13.8, 6), (13.8, 29),
                       (15, 32), (15, 34), (0, 34)], "navy", aspect=1.23)
    for z, radius, color in ((4, 15.8, "silver"), (7, 14, "cyan"), (29, 14, "brass"),
                             (34, 15, "silver"), (58, 15, "brass"), (60, 14.6, "ice")):
        m.cylinder((0, 0, z), radius, 1.9, color, aspect=1.22)
    for z in range(10, 18, 2):
        m.box((13.4, 0, z), (.88, 12, .55), "silver")
    m.box((13.3, 0, 23), (2.5, 12, 9), "brass")
    m.box((14.65, 0, 23), (.5, 10, 7), "ink")
    m.box((15.04, -2.7, 23), (.5, .66, 4), "silver")
    _disc(m, 15.1, 23, 1.8, .7, "red", 2.3, 16)
    m.cylinder((0, 0, 46), 7.7, 24, "steel")
    for i, c in enumerate(("red", "sun", "lime", "blue", "violet", "orange", "cyan", "pink")):
        t = math.tau * i / 8
        x, y = 10.8 * math.cos(t), 13.2 * math.sin(t)
        m.turn((x, y, 35), [(0, 0), (2.5, 0), (2.65, .7), (2.65, 10.5),
                            (1.25, 13.2), (1.25, 17), (0, 17)], c, segments=12)
        m.cylinder((x, y, 41), 2.73, 5, "paper", segments=12)
        m.cylinder((x, y, 52), 1.55, 1.4, "silver", segments=12)
    for side in (-1, 1):
        m.cylinder((0, side * 17.6, 46), 1.45, 24, "brass")
        m.cylinder((0, side * 17.6, 46), 1.52, 16, "cream")
    # Twin coils framing a raised question mark, visible across the room.
    m.turn((0, 0, 60), [(0, 0), (14, 0), (13.4, 3), (8, 6), (0, 6)], "navy", aspect=1.2)
    for y in (-15, 15):
        m.cylinder((0, y, 71), 1.8, 20, "silver", segments=12)
        for z in range(64, 78, 3):
            m.cylinder((0, y, z), 2.5, .9, "brass", segments=12)
        m.bulb((0, y, 81), 2.3, 3.2, "cyan", segments=10)
    for x, r, depth, c in ((0, 15.9, 12, "brass"), (6.1, 15, 1, "silver"),
                           (6.7, 14, .7, "cyan"), (7.14, 12.7, .45, "navy")):
        _disc(m, x, 77, r, depth, c)
    for i in range(18):
        t = math.radians(168 - i * 15)
        _disc(m, 7.8, 81 + 5.15 * math.sin(t), 1.62, .95, "sun", 5.15 * math.cos(t), 10)
    m.box((7.8, 0, 74.5), (.95, 3.2, 4.8), "sun")
    _disc(m, 7.8, 69, 1.8, .95, "sun", segments=16)


def assets():
    for i, builder in enumerate((_fizz, _jukebox)):
        mesh = mixed_props.Mesh()
        builder(mesh)
        name = MODELS[i]
        texture = roll_props._finish(mixed_props._paint, 1410 + i, 128)
        yield name, mesh.obj(name), texture, {"surface": "metal", "emission": .42}
