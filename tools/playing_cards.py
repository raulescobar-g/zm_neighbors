"""Rounded table cards. One sheet carries all 13 ranks, a back and the edges."""
from __future__ import annotations

import functools
import math
from pathlib import Path

MATERIAL = "nb_ev_playing_cards"
ART = Path(__file__).resolve().parents[1] / "art" / "events" / (MATERIAL + ".tif")
HALF_W = 1.84
HALF_H = 2.6
RADIUS = .18
THICKNESS = .14
TILE = 256
MARGIN = 16


@functools.cache
def atlas():
    return ART.read_bytes()


def _uv(tile, u, v):
    # Local +Y is the top of the card. OBJ V increases from the bottom.
    size = TILE - 2 * MARGIN
    x, y = tile % 4, 3 - tile // 4
    return ((x * TILE + MARGIN + u * size) / (4 * TILE),
            (y * TILE + MARGIN + v * size) / (4 * TILE))


def playing(mesh, rank):
    if not 1 <= rank <= 13:
        raise ValueError("Invalid blackjack rank")
    edge = []
    for k, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(4):
            angle = math.pi / 2 * (k + j / 3)
            edge.append((x * (HALF_W - RADIUS) + RADIUS * math.cos(angle),
                         y * (HALF_H - RADIUS) + RADIUS * math.sin(angle)))
    z = THICKNESS / 2
    for a, b in zip(edge, edge[1:] + edge[:1]):
        length = math.dist(a, b)
        mesh._face([(*a, -z), (*b, -z), (*b, z), (*a, z)], None,
                   [_uv(14, .1 + t * length / 6, v) for t, v in
                    ((0, .12), (1, .12), (1, .88), (0, .88))])
        for side, tile, points in ((1, rank - 1, ((0, 0), a, b)),
                                   (-1, 13, ((0, 0), b, a))):
            mesh._face([(x, y, side * z) for x, y in points], None,
                       [_uv(tile, .5 + side * x / (2 * HALF_W), .5 + y / (2 * HALF_H))
                        for x, y in points])


BUILDERS = tuple((f"rank_{rank:02d}", functools.partial(playing, rank=rank), "plastic", 0)
                 for rank in range(1, 14))
