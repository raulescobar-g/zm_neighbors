"""Procedural meshes and small texture atlases for the apartment events."""

from __future__ import annotations

import math
import random
import struct


def _rgb_tiff(width, pixels, *, alpha=False, height=None):
    """Write one uncompressed little-endian strip. Alpha, if present, is straight."""
    height = width if height is None else height
    channels = 4 if alpha else 3
    count = 11 if alpha else 10
    if len(pixels) != width * height * channels:
        raise ValueError("Incorrect pixel count")
    bits = 8 + 2 + count * 12 + 4
    data = bytearray(struct.pack("<2sHIH", b"II", 42, 8, count))
    tags = [
        (256, 4, 1, width), (257, 4, 1, height), (258, 3, channels, bits),
        (259, 3, 1, 1), (262, 3, 1, 2), (273, 4, 1, bits + 2 * channels),
        (277, 3, 1, channels), (278, 4, 1, height), (279, 4, 1, len(pixels)), (284, 3, 1, 1),
    ]
    if alpha:
        tags.append((338, 3, 1, 2))
    for tag in tags:
        data.extend(struct.pack("<HHII", *tag))
    data.extend(struct.pack("<I", 0) + bytes([8, 0]) * channels)
    return bytes(data + pixels)


def _finish(paint, seed, size=256):
    rng = random.Random(seed)
    pixels = bytearray()
    for y in range(size):
        for x in range(size):
            rgb = paint((x + 0.5) / size, 1 - (y + 0.5) / size)
            fibers = rng.randrange(-10, 11)
            pixels.extend(max(0, min(255, k + fibers)) for k in rgb)
    return _rgb_tiff(size, pixels)


# The small equipment shares the casino palette. Keep the origin on the
# floor except for badges, airborne effects, and attached particles.
def _token(m, color):
    m.turn((0, 0, 0), [(0, -1.5), (8, -1.5), (8.5, -1), (8.5, 1), (8, 1.5), (0, 1.5)], color)
    for z in (-1.6, 1.6):
        m.cylinder((0, 0, z), 6.1, 0.32, "ink")
        m.cylinder((0, 0, z * 1.12), 4.9, 0.18, color)
        for i in range(8):
            t = i * math.tau / 8
            m.cylinder((7.1 * math.sin(t), 7.1 * math.cos(t), z), 0.66, .38, "paper", segments=8)


def _terminal(m):
    m.turn((0, 0, 0), [(0, 0), (10, 0), (10, 2), (7, 4), (4, 5), (4, 22), (0, 22)], "coal")
    m.cylinder((0, 0, 18), 4.2, 2, "sun")
    m.box((0, 0, 30), (21, 13, 17), "denim")
    for side in (-1, 1):
        m.box((0, side * 6.6, 31), (18, 0.45, 11), "ink")
        for i in (-6, 0, 6):
            m.box((i, side * 7, 31), (2.5, 0.4, 2.5), "mint")
    m.cylinder((0, 0, 39.5), 4, 2, "orange")


def _pantry(m):
    m.box((0, 0, 12), (27, 19, 23), "teak")
    for i in (-1, 1):
        for z in (2, 22):
            m.box((0, 9.8 * i, z), (28, 1.7, 3), "oak")
        for x in (-11, 11):
            m.box((x, 10 * i, 12), (3, 1.5, 23), "walnut")
    for x in (-8, 0, 8):
        for y in (-4, 4):
            m.bulb((x, y, 24), 4.1, 5.4, "lime" if x != 0 else "red", segments=12)
            m.cylinder((x, y, 29.5), 0.55, 2, "leaf", segments=8)


def _water(m):
    m.box((0, 0, 15), (17, 17, 30), "paper")
    m.box((0, -8.6, 22), (12, 1, 10), "steel")
    for side in (-1, 1):
        m.cylinder((3 * side, -10, 24), 1.6, 3, "red" if side == -1 else "blue", axis="y")
    m.turn((0, 0, 30), [(0, 0), (3, 0), (3, 3), (8, 5), (8.5, 7), (8.5, 17), (8, 18), (0, 18)], "cyan")
    for z in (37, 40, 43, 46):
        m.cylinder((0, 0, z), 8.8, .8, "denim")


def _bomb(m):
    m.turn((0, 0, 0), [(0, 0), (10, 0), (11, 2), (11, 34), (9, 42), (5, 47), (0, 49)], "coal")
    for z in (4, 8, 32, 36):
        m.cylinder((0, 0, z), 11.4, 2, "sun")
    for side in (-1, 1):
        m.box((0, side * 10.4, 20), (13, 3, 13), "sun")
        m.cylinder((0, side * 12, 20), 5.6, 0.8, "ink", axis="y")
        m.box((0, side * 12.6, 21.4), (2.2, 1, 5), "red")
        m.box((0, side * 12.6, 17), (2.2, 1, 1.5), "red")
        m.box((side * 12, 0, 6), (5, 15, 12), "orange")
    m.bulb((0, 0, 49), 3, 3, "red")


def _mine(m, on):
    m.turn((0, 0, 0), [(0, 0), (12, 0), (13, 2), (12, 3.5), (0, 3.5)], "coal")
    m.cylinder((0, 0, 3.8), 9.7, 0.8, "sun")
    m.cylinder((0, 0, 4.4), 8.5, 0.6, "red" if on else "ink")
    for i in range(8):
        a = i * math.tau / 8
        m.cylinder((11 * math.cos(a), 11 * math.sin(a), 3.7), 0.85, 1, "silver", segments=8)
    m.cylinder((0, 0, 5.7), 3.3, 2.2, "peach" if on else "red")


def _car(m, rail=False):
    m.box((0, 0, 10), (92, 40, 13), "coal")
    for side in (-1, 1):
        for x in (-29, 29):
            m.cylinder((x, side * 20, 9), 8.8, 4, "ink", axis="y")
            m.cylinder((x, side * 22, 9), 5.8, 1.2, "steel", axis="y")
        m.box((side * 45, 0, 18), (3, 40, 7), "silver")
        for y in (-13, 13):
            m.cylinder((side * 47, y, 20), 3.8, 2, "cream", axis="x")
    if rail:
        m.box((0, 0, 40), (89, 40, 48), "red")
        m.box((0, 0, 48), (90, 41, 21), "ink")
        m.box((0, 0, 66), (92, 42, 6), "paper")
        m.box((0, 0, 61), (91, 41, 4), "navy")
        for j in (-1, 1):
            m.box((45 * j, 0, 49), (2, 33, 17), "denim")
            for i in range(-2, 3):
                m.box((17 * i, 21 * j, 48), (13, 1, 17), "denim")
            m.box((0, 21 * j, 32), (90, 1, 3.5), "sun")
    else:
        m.box((0, 0, 21), (88, 39, 12), "denim")
        m.box((-6, 0, 33), (49, 36, 14), "ink")
        m.box((-6, 0, 41), (51, 38, 3), "blue")
        for i in (-1, 1):
            for j in (0, 1):
                m.box((-18 + 23 * j, i * 18.1, 34), (20, 0.5, 10), "steel")
                m.box((-18 + 23 * j, i * 19.6, 24), (6, 0.6, 1), "silver")


def _rail(m):
    for x in range(-200, 201, 20):
        m.box((x, 0, .6), (6, 43, 1.1), "walnut")
    for y in (-14, 14):
        m.box((0, y, 1.8), (412, 2.25, 1.8), "steel")
        m.box((0, y, 2.8), (412, 2.75, .35), "silver")


def _shed(m):
    m.box((0, 0, 30), (32, 29, 60), "leaf")
    for side in (-1, 1):
        for i in range(7):
            m.box((side * 16, 4 * i - 12, 29), (1.7, 1, 55), "pine")
        m.box((0, side * 15.4, 30), (26, 2, 54), "lime")
        m.cylinder((0, side * 16.7, 42), 8, 1, "ink", axis="y")
        for i in range(3):
            m.cylinder((4 * math.cos(math.tau * i / 3), side * 17.4,
                        42 + 4 * math.sin(math.tau * i / 3)), 2.85, .7, "sun", axis="y")
        m.box((8, side * 17, 24), (4, 2, 2), "ink")
    m.box((0, 0, 61.5), (37, 34, 4), "paper")
    m.cylinder((10, 8, 67), 3, 11, "steel")


def _spiral(m, flakes=False):
    rng = random.Random(629)
    for i in range(90):
        angle = i * .73
        z = i * 1.42
        r = rng.uniform(12, 120) if flakes else 5 + i * .5
        tint = "white" if flakes else ("ice", "steel", "paper", "teak")[i % 4]
        m.box((math.sin(angle) * r, math.cos(angle) * r, z), (1, 1, 1) if flakes else (6, 3, 2), tint)


def _breach(m):
    # A buckled window frame with a gap at the center. The irregular bits
    # are fixed ornaments. They cannot become blockers in the AI mesh.
    for side in (-1, 1):
        m.box((side * 29, 0, 0), (3, 4, 88), "walnut")
        m.box((0, 0, side * 43), (60, 4, 3), "walnut")
        m.box((side * 26, -1, 0), (1.2, 3, 83), "silver")
        for i in range(9):
            length = 2 + (i * 13 + 3 * side) % 9
            m.box((6 * i - 24, 0, (42 - length / 2) * side), (5.8, .45, length), "ice")


def _dial(m):
    m.box((0, 0, 17), (18, 10, 34), "coal")
    m.box((0, 0, 26), (22, 12, 17), "paper")
    for j in (-1, 1):
        m.cylinder((0, j * 6.5, 26), 7.5, 1.8, "blue", axis="y")
        m.cylinder((0, j * 7.5, 26), 5.5, .6, "ink", axis="y")
        m.box((0, j * 8, 29), (1.5, .8, 6), "red")


BUILDERS = {
    "token_red": lambda m: _token(m, "red"),
    "token_blue": lambda m: _token(m, "blue"),
    "terminal": _terminal,
    "pantry": _pantry, "cooler": _water, "bomb": _bomb,
    "mine_on": lambda m: _mine(m, True), "mine_off": lambda m: _mine(m, False),
    "cab": _car, "streetcar": lambda m: _car(m, True), "track": _rail,
    "outbuilding": _shed, "twister": _spiral, "flakes": lambda m: _spiral(m, True), "dial": _dial,
    "breach": _breach,
}


def _mesh_class():
    if __package__:
        from . import mixed_props
    else:
        import mixed_props
    return mixed_props.Mesh, mixed_props._paint


MODELS = tuple("nb_" + name for name in BUILDERS)


def assets():
    mesh_class, paint = _mesh_class()
    for i, (key, maker) in enumerate(BUILDERS.items()):
        m = mesh_class()
        maker(m)
        spec = {"surface": "metal"}
        if key in ("mine_on", "flakes", "token_red"):
            spec["emission"] = 1.15
        yield MODELS[i], m.obj(MODELS[i]), _finish(paint, 43 + i, 128), spec
