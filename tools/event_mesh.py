"""Small indexed rigid meshes for the event props.

World units and winding follow the source OBJ convention. Keep the 8 by 4
finish layout in sync with art/events. Custom effects can supply their own UVs.
"""
from __future__ import annotations

import itertools
import math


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


def _cross(a, b, c):
    u, v, w = (b[i] - a[i] for i in range(3))
    x, y, z = (c[i] - a[i] for i in range(3))
    n = (v * z - w * y, w * x - u * z, u * y - v * x)
    length = math.hypot(*n)
    return tuple(round(t / length, 6) for t in n)


def _unit(vector):
    length = math.hypot(*vector)
    if length < 1e-10:
        raise ValueError("Zero-length normal")
    return tuple(x / length for x in vector)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _product(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def _tile(color, coords):
    """Give each face its own gutter so distant mip levels don't bleed."""
    slot = COLORS.index(color)
    u0, v0 = slot % 8, slot // 8
    return [((u0 + .09 + .82 * u) / 8, (v0 + .09 + .82 * v) / 4)
            for u, v in coords]


def _planar(points, normal, color):
    # Dominant-axis projection keeps grain consistent across adjoining facets.
    axis = max(range(3), key=lambda k: abs(normal[k]))
    s, t = [(1, 2), (0, 2), (0, 1)][axis]
    xs, ys = [p[s] for p in points], [p[t] for p in points]
    x0, y0 = min(xs), min(ys)
    width, height = max(xs) - x0, max(ys) - y0
    # Avoid stretching one entire board's grain over each tiny screw or edge.
    scale = max(width, height, 8)
    u = (.5 - .5 * width / scale) * (1 + .7 * math.sin(x0 * .63))
    v = (.5 - .5 * height / scale) * (1 + .7 * math.sin(y0 * .71))
    return _tile(color, [(u + (x - x0) / scale, v + (y - y0) / scale)
                         for x, y in zip(xs, ys)])


class Mesh:
    """Indexed OBJ with per-corner normals and optional explicitly unwrapped UVs."""

    def __init__(self):
        self.vertices = {}
        self.normals = {}
        self.coords = {}
        self.faces = []

    def _face(self, points, color, uv=None, *, normals=None):
        if len(points) not in (3, 4):
            raise ValueError("A face must be a triangle or quad")
        if normals is None or uv is None:
            normal = _cross(*points[:3])
        if normals is None:
            normals = [normal] * len(points)
        if uv is None:
            uv = _planar(points, normal, color)
        indices = []
        for vertex, coord, direction in zip(points, uv, normals, strict=True):
            point = tuple(round(k, 6) for k in vertex)
            direction = tuple(round(k, 6) for k in direction)
            coord = tuple(round(k, 8) for k in coord)
            v = self.vertices.setdefault(point, len(self.vertices) + 1)
            t = self.coords.setdefault(coord, len(self.coords) + 1)
            n = self.normals.setdefault(direction, len(self.normals) + 1)
            indices.append(f"{v}/{t}/{n}")
        self.faces.append(indices[:3])
        if len(indices) == 4:
            self.faces.append([indices[0], indices[2], indices[3]])

    def box(self, center, size, color):
        """Add a closed box with full extents, with crisp planar normals."""
        x, y, z = center
        a, b, c = (d * .5 for d in size)
        v = [(x + i * a, y + j * b, z + k * c)
             for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
        for corners in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                        (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)):
            self._face([v[i] for i in corners], color)

    def bevel(self, center, size, radius, color, *, segments=2):
        """Round a box using planar centers, quarter-cylinders and octants.

        Vertices shared by the corner and edge patches have identical normals.
        Two segments cost 92 triangles and keep the outer bounds unchanged.
        """
        if radius == 0:
            self.box(center, size, color)
            return
        if radius < 0 or min(size) <= 0 or not isinstance(segments, int) or segments < 1:
            raise ValueError("Bad bevel dimensions")
        radius = min(radius, min(size) * .475)
        ext = tuple(length * .5 - radius for length in size)
        signs = (-1, 1)

        def patch(rows):
            vertices, normals = [], []
            for anchor, normal in rows:
                normal = _unit(normal)
                vertices.append(tuple(c + e * a + radius * n
                                      for c, e, a, n in zip(center, ext, anchor, normal)))
                normals.append(normal)
            if _dot(_cross(*vertices[:3]), normals[0]) < 0:
                vertices.reverse()
                normals.reverse()
            self._face(vertices, color, normals=normals)

        for axis in range(3):
            j, k = (axis + 1) % 3, (axis + 2) % 3
            for side in signs:
                rows = []
                normal = [0, 0, 0]
                normal[axis] = side
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    anchor = normal.copy()
                    anchor[j], anchor[k] = u, v
                    rows.append((anchor, normal))
                patch(rows)
            for sj, sk in itertools.product(signs, repeat=2):
                for step in range(segments):
                    rows = []
                    for side, t in ((-1, step), (1, step), (1, step + 1), (-1, step + 1)):
                        a = [0, 0, 0]
                        a[axis], a[j], a[k] = side, sj, sk
                        n = [0, 0, 0]
                        n[j], n[k] = sj * (segments - t), sk * t
                        rows.append((a, n))
                    patch(rows)
        for sx, sy, sz in itertools.product(signs, repeat=3):
            def point(i, j):
                return ((sx, sy, sz), (sx * i, sy * j, sz * (segments - i - j)))
            for i in range(segments):
                for j in range(segments - i):
                    patch([point(i, j), point(i + 1, j), point(i, j + 1)])
                    if i + j < segments - 1:
                        patch([point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)])

    def rod(self, start, end, radius, color, *, segments=12):
        """A closed cylinder aimed along an arbitrary line segment."""
        axis = _unit(tuple(b - a for a, b in zip(start, end, strict=True)))
        ref = (0, 0, 1) if abs(axis[2]) < .9 else (1, 0, 0)
        side = _unit(_product(axis, ref))
        up = _product(axis, side)
        if radius <= 0 or segments < 3:
            raise ValueError("Bad rod dimensions")
        rim = []
        for i in range(segments):
            angle = math.tau * i / segments
            n = tuple(x * math.cos(angle) + y * math.sin(angle) for x, y in zip(side, up))
            rim.append((tuple(a + y * radius for a, y in zip(start, n)),
                        tuple(b + y * radius for b, y in zip(end, n)), n))
        for i, (c, d, m) in enumerate(rim):
            a, b, n = rim[i - 1]
            self._face([start, c, a], color)
            self._face([end, b, d], color)
            self._face([a, c, d, b], color, normals=[n, m, m, n])

    def turn(self, center, profile, color, *, segments=24, axis="z", aspect=1, smooth=True):
        """Lathe a profile. Preserve hard rims but smooth curved silhouettes."""
        if axis not in ("x", "y", "z") or aspect <= 0 or segments < 3:
            raise ValueError("Bad lathe settings")
        def orient(p, q, h):
            if axis == "x":
                return h, p, q
            if axis == "y":
                return p, -h, q
            return p, q, h

        profile = tuple(profile)
        directions = []
        length = [0.]
        for (ra, ha), (rb, hb) in zip(profile, profile[1:]):
            directions.append(_unit((hb - ha, ra - rb)))
            length.append(length[-1] + math.hypot(hb - ha, ra - rb))
        seam = profile[0] == profile[-1]
        angles = [(math.cos(math.tau*i/segments), math.sin(math.tau*i/segments))
                  for i in range(segments)]
        rows = []
        for radius, height in profile:
            rows.append([tuple(a + b for a, b in zip(center, orient(radius * p, radius * q * aspect, height)))
                         for p, q in angles])
        for k, (radial, axial) in enumerate(directions):
            def edge(index, neighbor):
                r, z = radial, axial
                if seam or 0 <= neighbor < len(directions):
                    other = directions[neighbor % len(directions)]
                    if _dot((r, z), other) > .65:
                        r, z = _unit((r + other[0], z + other[1]))
                if not profile[index][0] and abs(z) > .65:
                    r, z = 0., math.copysign(1., z)
                return [_unit(orient(p * r, q * r / aspect, z)) for p, q in angles]
            if smooth:
                lower, upper = edge(k, k - 1), edge(k + 1, k + 1)
            cap = not profile[k][0] or not profile[k + 1][0]
            for i in range(segments):
                j = (i + 1) % segments
                a, b, c, d = rows[k][i], rows[k][j], rows[k+1][j], rows[k+1][i]
                if a == b and c == d:
                    continue
                indices = (0, 2, 3) if a == b else ((0, 1, 2) if c == d else (0, 1, 2, 3))
                normals = None
                if smooth:
                    values = lower[i], lower[j], upper[j], upper[i]
                    normals = [values[q] for q in indices]
                if cap:
                    u, v = angles[i]
                    x, y = angles[j]
                    uv = [(.5, .5), (.5+x/2, .5+y/2), (.5+u/2, .5+v/2)]
                    if c == d:
                        uv = uv[::-1]
                else:
                    left, right = i / segments, (i + 1) / segments
                    bottom, top = length[k] / length[-1], length[k+1] / length[-1]
                    uv = [(left, bottom), (right, bottom), (right, top), (left, top)]
                self._face([(a,b,c,d)[q] for q in indices], color,
                           _tile(color, uv), normals=normals)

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
