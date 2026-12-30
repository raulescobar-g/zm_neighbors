"""Original roulette pickups, hazards and headwear for the local build.

Generate each mesh and its finish together, without a game asset dependency.
"""

from __future__ import annotations

import math
import random

if __package__:
    from . import malik
else:
    import malik

BALL = "nb_tennis_ball"
CONE = "nb_traffic_cone"
GOLD = "nb_gold_chip"
RED = "nb_red_chip"
CROWN = "nb_crown"
RING = "nb_chip_ring"
MODELS = (BALL, CONE, GOLD, RED, CROWN, RING)


def _revolve(name, profile, segments, *, peaks=0, loop=False):
    """Turn a closed profile (radius, height, U-independent shade row) into OBJ."""
    lines = [f"o {name}", f"usemtl {name}_paint"]
    points = []
    tex = []
    normals = []
    faces = []
    previous = []
    rows = profile + [(*profile[0][:2], 1)] if loop else profile
    for i, (radius, height, v) in enumerate(rows):
        row = []
        r0, z0, _ = profile[i - 1 if loop else max(0, i - 1)]
        r1, z1, _ = profile[(i + 1) % len(profile) if loop else min(len(profile) - 1, i + 1)]
        dr, dz = r1 - r0, z1 - z0
        for j in range(segments + 1):
            u = j / segments
            x, y = math.cos(math.tau * u), math.sin(math.tau * u)
            if loop and i == len(profile):
                vertex = 1 + j % segments
            elif j < segments and (radius or not j):
                # Raise the upper rim of the crown into eight lobes.
                # Differentiate the deformed profile in both directions.
                angle = math.tau * u * peaks
                wave = 1 - math.cos(angle)
                lift = max(0, height - 8) * wave
                points.append((radius * x, radius * y, height + lift))
                if radius:
                    slope = dz + (max(0, z1 - 8) - max(0, z0 - 8)) * wave
                    tilt = max(0, height - 8) * peaks * math.sin(angle) * dr / radius
                    length = math.hypot(dr, slope, tilt)
                    normals.append(((x * slope - y * tilt) / length, (y * slope + x * tilt) / length, -dr / length))
                else:
                    normals.append((0, 0, -1 if i == 0 else 1))
                vertex = len(points)
            else:
                vertex = row[0][0]
            tex.append((u, v))
            row.append((vertex, len(tex)))
        if previous:
            for j in range(segments):
                a, b, c, d = previous[j], previous[j + 1], row[j + 1], row[j]
                if a[0] != b[0]:
                    faces.append((a, b, c))
                if c[0] != d[0]:
                    faces.append((a, c, d))
        previous = row
    for key, values in (("v", points), ("vt", tex), ("vn", normals)):
        lines.extend(key + " " + " ".join(f"{k:.7f}" for k in row) for row in values)
    lines.extend("f " + " ".join(f"{p}/{uv}/{p}" for p, uv in face) for face in faces)
    return "\n".join(lines) + "\n"


def _finish(paint, seed, size=256):
    rng = random.Random(seed)
    pixels = bytearray()
    for y in range(size):
        for x in range(size):
            rgb = paint((x + 0.5) / size, 1 - (y + 0.5) / size)
            fibers = rng.randrange(-10, 11)
            pixels.extend(max(0, min(255, k + fibers)) for k in rgb)
    return malik._rgb_tiff(size, pixels)


def _felt(u, v):
    # The seam is a single continuous curve around the ball. Correct the
    # width for the slope of each bend on the sphere.
    phase = math.tau * u
    angle = (v - 0.5) * math.pi
    bend = 0.86 * math.sin(2 * phase)
    slope = 1.72 * math.cos(2 * phase) / math.cos(bend)
    edge = abs(angle - bend) / math.hypot(1, slope)
    if edge < 0.054:
        return (249, 252, 232)
    if edge < 0.077:
        return (119, 146, 28)
    # A little paw print on each side of the ball.
    x, y = ((u - 0.125 + 0.25) % 0.5 - 0.25) * math.tau, angle
    if (x / 0.212) ** 2 + ((y + 0.096) / 0.16) ** 2 < 1:
        return (20, 41, 39)
    for a, b in ((0.086, 0.2), (0.242, 0.088)):
        if ((abs(x) - a) / 0.071) ** 2 + ((y - b) / 0.102) ** 2 < 1:
            return (20, 41, 39)
    return (196, 245, 23)


def _safety(u, v):
    if v < 0.11 or v > 0.952:
        return (37, 38, 42)
    if 0.32 < v < 0.475 or 0.63 < v < 0.79:
        return (252, 245, 228)
    if 0.188 < v < 0.217 and 0.24 < (u * 10 - v * 19) % 1 < 0.74:
        return (39, 36, 42)
    return (248, 78, 15)


def assets():
    ball = []
    for k in range(21):
        t = math.pi * k / 20
        ball.append((9 * math.sin(t) if 0 < k < 20 else 0, -9 * math.cos(t), k / 20))
    yield BALL, _revolve(BALL, ball, 36), _finish(_felt, 626), {
        "surface": "cloth", "gloss": [0, 1.8], "emission": 0.8,
    }
    # Origin at the head joint. The base sits just above the forehead.
    cone = [
        (0, 3.8, 0.02), (8.4, 3.8, 0.03), (8.8, 4.05, 0.05), (8.8, 4.86, 0.08),
        (8.5, 5.1, 0.09), (7.2, 5.1, 0.1), (6.82, 5.4, 0.13), (6.48, 5.9, 0.16),
        (1.81, 20.5, 0.888), (1.78, 21.15, 0.91), (1.56, 21.4, 0.929),
        (1.16, 21.4, 0.936), (0.98, 21.0, 0.95), (0.98, 19, 0.97), (0, 19, 0.984),
    ]
    yield CONE, _revolve(CONE, cone, 24), _finish(_safety, 126), {
        "surface": "plastic", "gloss": [2.5, 5],
    }

    # Use both symbols and color. Gold tokens have a starburst, mines have
    # a dark field, caution stripes and a large white X on both faces.
    chip = [
        (0, -1.7, 0.01), (8.0, -1.7, 0.27), (8.5, -1.87, 0.29), (9.0, -2, 0.31),
        (11.1, -2, 0.38), (11.8, -1.76, 0.4), (12, -1.3, 0.42), (12, 1.3, 0.58),
        (11.8, 1.76, 0.6), (11.1, 2, 0.62), (9, 2, 0.69), (8.5, 1.87, 0.71),
        (8, 1.7, 0.73), (0, 1.7, 0.99),
    ]
    for name in (GOLD, RED):
        image = _finish(lambda u, v: _chip(u, v, name == GOLD), 505 if name == GOLD else 112)
        yield name, _revolve(name, chip, 48), image, {
            "surface": "plastic", "gloss": [4, 8], "emission": 0.82,
        }

    rim = [
        (0, 4, 0.01), (6.3, 4, 0.05), (6.85, 4.2, 0.08), (7.0, 4.55, 0.11),
        (7.0, 5.1, 0.14), (6.72, 5.35, 0.18), (6.72, 7.2, 0.4), (7.0, 7.55, 0.43),
        (7.1, 8.0, 0.47), (7.56, 10.2, 0.65), (7.6, 10.5, 0.68), (7.45, 10.62, 0.70),
        (7.22, 10.62, 0.72), (7.09, 10.48, 0.74), (7.02, 10.2, 0.76),
        (6.46, 8, 0.81), (6.14, 7.4, 0.85), (5.8, 7.1, 0.89), (0, 7.1, 0.99),
    ]
    yield CROWN, _revolve(CROWN, rim, 96, peaks=8), _finish(_gems, 777), {
        "surface": "metal", "gloss": [6, 10], "emission": 0.45,
    }

    # A hollow rotating boundary around a live mine. Keep the sight line
    # through the middle clear and the outside radius equal to the hit test.
    ring = [
        (83, -0.5, 0.0), (87.5, -0.5, 0.15), (88, 0.0, 0.23),
        (88, 0.5, 0.31), (87.5, 1, 0.4), (83, 1, 0.8), (82.5, 0.5, 0.87), (82.5, 0, 0.95),
    ]
    yield RING, _revolve(RING, ring, 128, loop=True), _finish(_warning, 88, 512), {
        "surface": "plastic", "gloss": [1, 3], "emission": 1.2,
    }


def _warning(u, v):
    if 0.45 < v < 0.75 and (u * 32 - abs(v - 0.6) * 1.8) % 1 < 0.42:
        return (255, 231, 163)
    return (242, 21, 5)


def _chip(u, v, gold):
    radius = min(v, 1 - v)
    rim = (255, 175, 15) if gold else (255, 28, 25)
    dark = (57, 23, 8) if gold else (36, 8, 18)
    white = (255, 250, 218)
    if radius > 0.30:
        if gold:
            return white if (u * 12) % 1 < 0.32 else rim
        return dark if (u * 12 + v * 5) % 1 < 0.32 else rim
    if radius > 0.265:
        return dark if radius < 0.278 else white
    if radius > 0.225:
        return rim
    if gold:
        rays = math.cos(8 * math.tau * u)
        if radius < 0.144 + 0.057 * rays:
            return white if radius < 0.075 else rim
    elif radius < 0.197 and radius * abs(math.cos(2 * math.tau * u)) < 0.072:
        return (255, 252, 247)
    return dark


def _gems(u, v):
    if v > 0.83:
        return (127, 8, 40)
    if 0.18 < v < 0.4:
        sector = u * 16
        cut = abs(sector % 1 - 0.5) * 2.9 + abs(v - 0.29) * 10
        if cut < 0.28:
            return (255, 235, 223)
        if cut < 0.85:
            return (208, 13, 57) if int(sector) % 2 else (16, 154, 179)
        if cut < 1.02:
            return (94, 41, 8)
    if 0.14 < v < 0.19 or 0.39 < v < 0.43:
        return (157, 72, 6)
    if 0.65 < v < 0.73 or 0.445 < v < 0.47:
        return (255, 238, 136)
    return (250, 176, 28)
