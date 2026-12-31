"""Original two-to-one pickup silhouettes, drawn in 128 × 64 design units."""

from __future__ import annotations

import math
from functools import lru_cache

if __package__:
    from . import roll_props
else:
    import roll_props

CLEAR, WHITE, STEEL, INK, GOLD = range(5)
PALETTE = ((0, 0, 0), (247, 245, 229), (165, 185, 192), (52, 68, 79), (255, 183, 61))
WIDTH, HEIGHT = 256, 128


def _courier(draw):
    draw(WHITE, (5, 17), (11, 15), (13, 19), (48, 19), (48, 26), (25, 26),
         (12, 34), (11, 42), (5, 40))
    draw(CLEAR, (12, 24), (22, 24), (12, 30))
    draw(STEEL, (14, 20), (44, 20), (44, 22), (14, 22))
    draw(WHITE, (51, 26), (68, 29), (63, 41), (66, 57), (52, 57), (50, 51), (54, 37))
    draw(STEEL, (54, 43), (61, 41), (62, 49), (53, 51))
    draw(INK, (53, 52), (65, 50), (65, 52), (53, 54))
    draw(WHITE, (78, 25), (93, 26), (90, 43), (82, 43), (79, 37), (62, 37), (64, 34), (78, 34))
    draw(WHITE, (38, 17), (44, 13), (92, 13), (102, 16), (107, 22), (104, 28),
         (90, 31), (57, 31), (52, 27), (39, 27))
    draw(WHITE, (44, 15), (44, 9), (49, 9), (51, 15))
    draw(WHITE, (93, 16), (97, 9), (100, 9), (100, 16))
    draw(WHITE, (104, 19), (121, 19), (121, 25), (103, 25))
    draw(INK, (44, 17), (78, 17), (75, 21), (44, 21))
    draw(GOLD, (45, 23), (63, 23), (60, 26), (45, 26))
    for x in (81, 87, 93):
        draw(INK, (x, 18), (x + 3, 18), (x + 1, 24), (x - 2, 24))


def _switch(draw):
    draw(WHITE, (4, 15), (34, 15), (48, 22), (46, 28), (31, 23), (11, 23),
         (10, 37), (4, 37))
    draw(STEEL, (10, 17), (33, 17), (39, 20), (10, 20))
    draw(WHITE, (47, 23), (58, 26), (49, 48), (38, 48))
    draw(STEEL, (47, 31), (53, 31), (47, 45), (42, 45))
    draw(WHITE, (52, 31), (68, 31), (68, 35), (51, 35))
    draw(WHITE, (70, 31), (83, 30), (76, 57), (65, 57))
    draw(STEEL, (66, 52), (76, 52), (75, 55), (65, 55))
    draw(WHITE, (40, 11), (103, 11), (107, 15), (108, 24), (97, 25),
         (91, 31), (86, 31), (83, 43), (67, 43), (60, 26), (40, 24))
    draw(WHITE, (43, 12), (45, 7), (50, 7), (52, 12))
    draw(WHITE, (97, 11), (98, 6), (102, 6), (103, 12))
    draw(WHITE, (105, 16), (124, 16), (124, 22), (105, 22))
    draw(INK, (46, 15), (78, 15), (77, 19), (46, 19))
    draw(INK, (62, 22), (89, 22), (85, 27), (81, 40), (70, 40))
    draw(GOLD, (66, 24), (72, 24), (77, 37), (72, 37))
    for x in (88, 93, 98):
        draw(INK, (x, 14), (x + 2, 14), (x + 2, 19), (x, 19))


def _relay(draw):
    draw(WHITE, (5, 18), (8, 16), (29, 16), (39, 19), (52, 19), (52, 28), (31, 28),
         (8, 41), (5, 40))
    draw(STEEL, (9, 20), (27, 20), (35, 24), (9, 36))
    draw(WHITE, (43, 26), (58, 27), (51, 48), (39, 48), (39, 45), (45, 32))
    draw(WHITE, (55, 33), (72, 33), (72, 36), (54, 36))
    draw(WHITE, (68, 26), (79, 26), (81, 38), (85, 47), (92, 54), (83, 59),
         (76, 50), (71, 39))
    draw(INK, (74, 32), (76, 32), (79, 44), (85, 53), (83, 54), (77, 45))
    draw(WHITE, (34, 15), (86, 15), (86, 28), (72, 30), (39, 28))
    draw(WHITE, (39, 16), (40, 10), (46, 10), (48, 16))
    draw(WHITE, (78, 17), (84, 13), (104, 13), (107, 21), (102, 27), (78, 27))
    draw(WHITE, (103, 17), (123, 17), (123, 23), (103, 23))
    draw(WHITE, (100, 15), (102, 8), (106, 7), (110, 9), (110, 20), (104, 20))
    draw(CLEAR, (104, 11), (108, 11), (107, 15), (104, 15))
    draw(INK, (40, 18), (74, 18), (74, 21), (40, 21))
    draw(GOLD, (41, 24), (52, 24), (52, 27), (41, 27))
    for x in (78, 84, 90, 96):
        draw(INK, (x, 18), (x + 3, 18), (x + 1, 24), (x - 2, 24))


def _turnstile(draw):
    draw(WHITE, (5, 17), (11, 16), (15, 20), (55, 19), (61, 12), (84, 12),
         (89, 18), (104, 18), (109, 21), (107, 33), (101, 38), (103, 47),
         (99, 50), (91, 49), (85, 45), (67, 45), (62, 49), (52, 49), (46, 43),
         (34, 42), (12, 46), (6, 45))
    draw(WHITE, (105, 22), (123, 22), (123, 28), (105, 28))
    draw(CLEAR, (65, 16), (80, 16), (84, 21), (60, 21))
    draw(CLEAR, (44, 31), (51, 29), (62, 30), (57, 40), (51, 40), (44, 36))
    draw(CLEAR, (70, 32), (80, 31), (86, 36), (83, 41), (67, 41))
    draw(INK, (14, 22), (55, 22), (55, 27), (14, 27))
    draw(GOLD, (17, 23), (34, 23), (34, 26), (17, 26))
    draw(STEEL, (11, 30), (40, 30), (38, 37), (12, 41))
    draw(INK, (61, 24), (103, 24), (101, 28), (61, 28))
    for x in (90, 95):
        draw(INK, (x, 31), (x + 2, 31), (x + 2, 36), (x, 36))


SHAPES = {"nb_msmc": _courier, "nb_vector": _switch, "nb_mp5": _relay, "nb_p90": _turnstile}


@lru_cache(maxsize=len(SHAPES))
def texture(key):
    """Fill scanline pairs at twice the output resolution for smooth edges."""
    pitch = WIDTH * 2
    canvas = bytearray(pitch * HEIGHT * 2)

    def draw(color, *points):
        edges = tuple(zip(points, points[1:] + points[:1], strict=True))
        for j in range(4 * min(p[1] for p in points), 4 * max(p[1] for p in points)):
            y = (j + .5) / 4
            cuts = sorted(math.ceil(4 * (x + (y - a) * (u - x) / (b - a)) - .5)
                          for (x, a), (u, b) in edges if min(a, b) <= y < max(a, b))
            for left, right in zip(cuts[::2], cuts[1::2], strict=True):
                canvas[j * pitch + left:j * pitch + right] = bytes([color]) * (right - left)

    SHAPES[key](draw)
    pixels = bytearray()
    for y in range(HEIGHT):
        for i in range(2 * y * pitch, (2 * y + 1) * pitch, 2):
            samples = canvas[i:i + 2] + canvas[i + pitch:i + pitch + 2]
            if not any(samples):
                pixels.extend(bytes(4))
                continue
            # Keep RGB independent of alpha to avoid dark fringes on the HUD.
            colors = [PALETTE[n] for n in samples if n]
            pixels.extend(round(sum(c) / len(c)) for c in zip(*colors, strict=True))
            pixels.append(round(255 * len(colors) / 4))
    return roll_props._rgb_tiff(WIDTH, pixels, alpha=True, height=HEIGHT)
