"""Original props for the server's Fetch and Cone Zone rolls.

Neither prop is permanent level geometry. Generate the mesh and finish
together so the stripes, felt seam and collar stay aligned at any size.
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
MODELS = (BALL, CONE)


def _revolve(name, profile, segments):
    """Turn a closed profile (radius, height, U-independent shade row) into OBJ."""
    lines = [f"o {name}", f"usemtl {name}_paint"]
    points = []
    tex = []
    normals = []
    faces = []
    previous = []
    for i, (radius, height, v) in enumerate(profile):
        row = []
        r0, z0, _ = profile[max(0, i - 1)]
        r1, z1, _ = profile[min(len(profile) - 1, i + 1)]
        dr, dz = r1 - r0, z1 - z0
        length = math.hypot(dr, dz)
        for j in range(segments + 1):
            u = j / segments
            x, y = math.cos(math.tau * u), math.sin(math.tau * u)
            if j < segments and (radius or not j):
                points.append((radius * x, radius * y, height))
                if radius:
                    normals.append((x * dz / length, y * dz / length, -dr / length))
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
