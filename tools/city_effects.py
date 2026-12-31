"""Parametric surfaces and straight-alpha effects for the apartment hazards.

All pixels are generated locally. The lunar and accretion maps wrap in longitude,
the plume maps fade to transparent on each exposed edge. These surfaces specify
UVs directly rather than sampling the equipment finishes.
"""

from __future__ import annotations

import math
import random
from functools import lru_cache

if __package__:
    from . import roll_props
else:
    import roll_props


# Tileable value noise. Use a private stream, independent of the gameplay seed.
def _lattice():
    source = random.Random(619333)
    return [[source.uniform(-1, 1) for _ in range(128)] for _ in range(128)]


_NOISE = _lattice()


def _noise(x, y):
    i = math.floor(x)
    j = math.floor(y)
    f, g = x - i, y - j
    f *= f * (3 - 2 * f)
    g *= g * (3 - 2 * g)
    a, b = _NOISE[j % 128], _NOISE[(j + 1) % 128]
    l, r = i % 128, (i + 1) % 128
    return (1 - g) * (a[l] + (a[r] - a[l]) * f) + g * (b[l] + (b[r] - b[l]) * f)


def _cloud(x, y):
    return (_noise(x, y) + .53 * _noise(x * 2.1, y * 2.1) +
            .31 * _noise(x * 4.3, y * 4.3) + .17 * _noise(x * 8.5, y * 8.5))


def _clamp(x):
    return max(0.0, min(1.0, x))


def _fire(u, v):
    # Shear the noise toward the narrow flame tips. Several hot tongues merge
    # at the base. Keep warm RGB in transparent texels to avoid dark mip seams.
    edge = _clamp(min(u, 1 - u, 1 - v, v) * 7.6)
    edge *= edge * (3 - 2 * edge)
    flow = _noise(u * 4.0, v * 4.5)
    x = (u - .5) * 2 + .13 * flow + v * .13 * math.sin(10 * v)
    plume = _cloud(7.6 * x + 2.3, 5.4 * v + 21)
    taper = abs(x) * (.63 + .39 * v)
    heat = _clamp(.96 - v - taper + (.17 + .21 * v) * plume)
    alpha = edge * _clamp(heat * 6) * (.44 + .42 * heat)
    return (251 + 4 * heat, 55 + 196 * _clamp(1.68 * heat),
            9 + 184 * _clamp((heat - .38) * 1.86), 252 * alpha)


def _heatmap(u, v):
    # A fractured basalt crust. The distance between the nearest two
    # mineral grains goes to zero along their shared crack. Warp the
    # domain before the search to break up the straight edges.
    x = u * 19 + .53 * _noise(22 * u, 11 * v)
    y = v * 8 + .49 * _noise(27 * u, 13 * v + 51)
    gx, gy = math.floor(x), math.floor(y)
    nearest = second = 100
    for j in (gy - 1, gy, gy + 1):
        for i in (gx - 1, gx, gx + 1):
            a = i + .5 + .37 * _NOISE[j % 128][i % 128]
            b = j + .5 + .37 * _NOISE[(j + 47) % 128][i % 128]
            distance = (x - a) ** 2 + (y - b) ** 2
            if distance < nearest:
                second, nearest = nearest, distance
            elif distance < second:
                second = distance
    rough = _cloud(31 * u, 13 * v)
    fleck = _noise(257 * u, 129 * v)
    vein = _clamp(1.07 - (second - nearest) * 8 + .09 * rough)
    rim = abs(v * 2 - 1)
    flow = _clamp(.87 - 3.37 * rim + .32 * rough + .14 * fleck)
    glow = _clamp(.05 + .94 * flow + vein * (.89 - 1.13 * rim) + .09 * rough)
    glow *= _clamp((1 - rim) * 3)
    crust = (26 + 10 * rough + 11 * fleck + 14 * nearest) * (1 - vein * .57)
    return (crust + 252 * _clamp(2.15 * glow),
            crust * .83 + 218 * _clamp(1.46 * glow - .34),
            crust * .8 + 163 * _clamp(2.29 * glow - 1.60))


def _channel(x):
    return 1.63 * math.sin(x * .32) + 1.18 * _noise(x * .47, 19)


# First raised section, edge in local X, top of pile. The kitchen
# instance turns 180 degrees, so its local +X points west.
_TEXTILES = {
    "rug": (28, 4.781, .625),
    "runner": (41, 18.443, .293),
}


def fissure(m, *, textile=None):
    # Every section shares a center seam and two independent broken
    # banks. The UVs follow the channel, keeping the bright material inside
    # the fractured edges even as the crack changes shape.
    rng = random.Random(18451)
    if textile:
        section, edge, pile = _TEXTILES[textile]
    old = None
    for i in range(49):
        u = i / 48
        x = (u - .5) * 52 + (rng.uniform(-.32, .32) if 0 < i < 48 else 0)
        # A short riser bridges the textile edge without lifting the
        # portion still on the hard floor.
        if textile and i in (section - 1, section):
            x = edge - (.47 if i < section else .07)
        lift = pile if textile and i >= section else 0
        center = _channel(x) + rng.uniform(-.35, .35)
        taper = .19 + .81 * math.sin(math.pi * u) ** .32
        row = [((x, center, lift + .19), (.01 + .98 * u, .5))]
        for s in (-1, 1):
            core = taper * (1.05 + rng.uniform(-.63, .74))
            width = 6.74 + 1.54 * _noise(x * .38, 13 * s) + rng.uniform(-.68, .68)
            span = min(9.85 - s * center, taper * width) - core
            height = taper * rng.uniform(.67, 1.91)
            bank = []
            for t, fraction, h in ((.16, 0, .14), (.24, .09, .48), (.34, .2, 1),
                                   (.48, .36, .73), (.68, .58, .46), (.84, .8, .26), (1, 1, 0)):
                y = center + s * (core + fraction * span)
                z = lift + .11 + h * height * rng.uniform(.66, 1.11)
                bank.append(((x, y, z), (.01 + .98 * u, .5 + s * .49 * t)))
            row = bank[::-1] + row if s < 0 else row + bank
        if old:
            for a, b, c, d in zip(old, row, row[1:], old[1:]):
                for triangle in ((a, b, c), (a, c, d)):
                    points, uv = zip(*triangle)
                    m._face(points, "white", uv)
        old = row

    # Some fragments sit on the embers and others scatter over the floor.
    for i in range(94):
        x = rng.uniform(-24.1, 24.1)
        side = -1 if i % 2 else 1
        y = side * rng.uniform(5, 8.9) if i < 67 else _channel(x) + side * rng.uniform(.58, 2.1)
        scale = rng.uniform(.24, 1.08)
        if textile:
            # Avoid straddling the raised textile edge with a flat chip.
            if x < edge:
                x = min(x, edge - .47 - 1.66 * scale)
            else:
                x = max(x, edge + .07 + 1.66 * scale)
        lift = pile if textile and x >= edge else 0
        chip = []
        for j in range(5):
            t = j * math.tau / 5
            r = scale * rng.uniform(.63, 1.19)
            chip.append((x + r * 1.39 * math.cos(t), y + r * .77 * math.sin(t), lift + .08))
        tip = (x + scale * .19, y - scale * .14, lift + scale * rng.uniform(.56, 1.11))
        for j in range(5):
            points = chip[j - 1], chip[j], tip
            uv = [(.5 + px / 54, .92 + (py - y) * .06) for px, py, _ in points]
            m._face(points, "white", uv)


def _vapor(u, v):
    # Two scales of turbulent detail keep the vent readable against both
    # sunlit walls and an unpowered interior without solid white planes.
    offset = _noise(u * 4, v * 6)
    dx = (u - .5) * 2 + .15 * offset
    wisps = _cloud(6 * dx + 7, v * 7 - offset * .6)
    edge = _clamp(min(u, 1 - u, v, 1 - v) * 8.4)
    edge *= edge * (3 - 2 * edge)
    density = _clamp(1.32 - abs(dx) / (.19 + .8 * v) - 1.15 * v + .32 * wisps)
    shade = 215 + 20 * wisps
    return shade - 4, shade + 5, shade + 13, edge * density * 198


def _plume(m, x, y, radius, height, yaw, bend, flipped):
    # Slightly bowed and leaning hot-gas sheets, with several vertical
    # subdivisions. The material is a single two-sided straight-alpha layer.
    c, s = math.cos(yaw), math.sin(yaw)
    old = None
    for k in range(6):
        v = k / 5
        row = []
        for a in (-1, 0, 1):
            along = a * radius + bend * (v * v - .25 * v)
            across = radius * (.14 * abs(a) + .11 * math.sin(4 * v + yaw))
            point = (x + c * along - s * across, y + s * along + c * across, v * height)
            row.append((point, ((1 - a if flipped else 1 + a) * .5, v)))
        if old:
            for i in (0, 1):
                face = old[i], old[i + 1], row[i + 1], row[i]
                m._face([p for p, _ in face], "white", [uv for _, uv in face])
        old = row


def flame(m):
    rng = random.Random(317)
    # Three nests of rising, curved ribbons. Each tongue covers an arc
    # rather than crossing the plume, and fades to zero at its perimeter.
    for count, radius, height, phase in ((3, 4.1, 66, .2), (5, 8.6, 49, 1.1), (7, 13.1, 32, 2.6)):
        for i in range(count):
            yaw = phase + i * math.tau / count
            h = height * rng.uniform(.72, 1.09)
            curl = rng.uniform(-.73, .73)
            spread = math.tau / count * rng.uniform(.64, .87)
            old = None
            for v in (0, .06, .15, .26, .41, .59, .81, 1):
                row = []
                for j in range(7):
                    u = j / 6
                    t = yaw + spread * (2 * u - 1) + curl * v + .15 * math.sin(v * 9 + yaw)
                    r = radius * (1 - .31 * v) * (1 + .13 * math.sin(7 * v + 3 * t))
                    x = r * math.cos(t) + 3.4 * v * v
                    y = r * math.sin(t) - 1.8 * v * v
                    row.append(((x, y, .13 + v * h), (1 - u if i % 2 else u, v)))
                if old:
                    for j in range(6):
                        pts, uv = zip(old[j], old[j + 1], row[j + 1], row[j])
                        m._face(pts, "white", uv)
                old = row
    # A shallow pool of light ties the individual flames to the floor.
    for i in range(24):
        a, b = i * math.tau / 24, (i + 1) * math.tau / 24
        points = ((0, 0, .16), (18 * math.cos(a), 18 * math.sin(a), .15),
                  (18 * math.cos(b), 18 * math.sin(b), .15))
        m._face(points, "white", [(.5, .135), (.31, 0), (.69, 0)])


def vapor(m):
    rng = random.Random(2016)
    # One transient model for the whole vent. No additional entities per jet.
    # All jets are inside the 112-unit warning circle.
    for i in range(17):
        angle = i * 2.4
        r = 19 + 56 * i / 16
        _plume(m, r * math.cos(angle), r * math.sin(angle), rng.uniform(18, 27),
               rng.uniform(45, 80), angle + .95, rng.uniform(-7, 7), i % 2)


def tread(m):
    # A single ground-facing card, longitudinal axis along the direction
    # of travel. The repeating work boot tread is symmetric left to right.
    m._face([(-6, -2.67, .15), (6, -2.67, .15), (6, 2.67, .15), (-6, 2.67, .15)],
            "white", [(1, 0), (1, 1), (0, 1), (0, 0)])


def _sole(u, v):
    x = abs(u - .5) * 2
    heel = (x / .75) ** 3 + abs((v - .165) / .135) ** 3
    toe = (x / .87) ** 2 + ((v - .726) / .25) ** 2
    waist = (x / .52) ** 2 + ((v - .5) / .16) ** 2
    dust = _cloud(17 * u, 31 * v)
    outline = _clamp(10 * (1 - min(toe, heel, waist)) + dust)
    # Paired chevrons, edge lugs and the transverse heel grooves.
    if v < .31:
        stamp = abs((v * 18) % 1 - .5) < .34 and abs(x - .36) > .057
    elif x > .59:
        stamp = (v * 13) % 1 > .21
    else:
        stamp = (v * 13 + x * 1.55) % 1 > .38 and x < .52
    wet = _clamp(.78 + .42 * dust + .16 * _noise(67 * u, 111 * v))
    return 30 + 7 * dust, 27 + 7 * dust, 21 + 6 * dust, outline * wet * (185 if stamp else 41)


def _sphere(m, radius, meridians, parallels, bottom, top):
    old = None
    for i in range(parallels + 1):
        v = i / parallels
        lat = math.pi * (v - .5)
        ring = 0 if i in (0, parallels) else math.cos(lat)
        row = []
        for j in range(meridians + 1):
            u = j / meridians
            normal = (ring * math.cos(math.tau * u), ring * math.sin(math.tau * u), math.sin(lat))
            row.append((tuple(radius * d for d in normal), (u, bottom + (top - bottom) * v), normal))
        if old:
            for j in range(meridians):
                corners = [old[j], old[j + 1], row[j + 1], row[j]]
                if i == 1:
                    corners.pop(0)
                if i == parallels:
                    corners.pop()
                points, uv, normals = zip(*corners)
                m._face(points, "white", uv, normals=normals)
        old = row


def moon(m):
    _sphere(m, 118, 88, 44, 0, 1)


def _impact_fields(width, height, relief):
    # A second scale of formation, broad enough to survive sky-distance
    # mip selection. Map new impacts onto the spherical surface so circular
    # rims still foreshorten correctly near the limb.
    # The first two coordinates select the near face seen from the landing
    # in the 512 by 256 equirectangular map. The last value gives the depth
    # of a basalt field or the reach of a crater's rays in crater radii.
    basins = ((331, 149, 24, .28), (346, 159, 13, .21), (352, 145, 8, .12),
              (331, 175, 13, .21), (377, 140, 14, .29), (393, 151, 13, .31),
              (400, 165, 11, .25), (370, 156, 9, .27), (353, 120, 12, .29),
              (419, 135, 12, .29), (300, 200, 18, .16), (430, 187, 9, .22))
    impacts = ((360, 189, 6.1, 9.2), (396, 152, 9, 3.6), (318, 146, 6.2, 4.7),
               (359, 134, 4.3, 3.1), (423, 143, 8, 3.4), (303, 175, 9, 2.6))
    step = math.pi / height
    for i, (u, v, radius, weight) in enumerate(basins + impacts):
        x0, y0 = round(u * width / 512), round(v * height / 256)
        size = radius * height / 256
        basin = i < len(basins)
        extent = 1.51 if basin else weight
        top = math.ceil(extent * size)
        lat0 = (y0 - height / 2) * step
        c, s = math.cos(lat0), math.sin(lat0)
        for y in range(max(0, y0 - top), min(height, y0 + top + 1)):
            lat = (y - height / 2) * step
            r, h = math.cos(lat), math.sin(lat)
            span = min(width // 2 - 1, math.ceil(top / max(.01, min(r, c))))
            for x in range(-span, span + 1):
                longitude = x * step
                axial = r * math.cos(longitude)
                d = math.acos(_clamp(h * s + c * axial)) / (step * size)
                if d > extent:
                    continue
                q = y * width + (x + x0) % width
                speckle = _noise(x * .72, y * .72)
                rock = _noise(x * .23 + 67, y * .23)
                if basin:
                    coast = d + .21 * rock + .14 * speckle + .26 * _noise(x * .08, y * .09)
                    lowland = _clamp((1 - coast) * 3.4)
                    edge = math.exp(-74 * (coast - 1.03) ** 2)
                    relief[q] += .076 * edge - weight * lowland * (.9 + .14 * rock)
                else:
                    # Broken reflective rims and radial fans of lighter
                    # ejecta thrown beyond the central bowl.
                    angle = math.atan2(h * c - s * axial, r * math.sin(longitude))
                    bowl = d + .065 * rock + .02 * speckle
                    ring = math.exp(-32 * (bowl - 1.09) ** 2)
                    shade = (math.cos(angle) + math.sin(angle)) * .31
                    streaks = abs(math.sin(5 * angle + .39 * math.sin(13 * angle) + x0)) ** 8
                    streaks += .42 * abs(math.cos(8 * angle + .61 * math.sin(3 * angle) + y0)) ** 19
                    streaks *= (.80 + .36 * math.cos(9 * angle + y0) + .28 * rock)
                    rays = (.06 + .5 * streaks) * _clamp(1 - d / extent) * _clamp(2.2 * d - 1.28)
                    peak = .49 * math.exp(-5 * bowl ** 2)
                    floor = .22 * _clamp(2.51 - 2.67 * bowl)
                    relief[q] += ring * (.26 + shade) + rays - floor + peak


def _lunar_surface(width, height):
    # Rasterize bowls, ejecta and raised sunlit rims directly on the
    # equirectangular plate. Compensate for map stretch near the poles.
    rng = random.Random(9661)
    relief = [0.0] * (width * height)
    for j in range(640):
        center = rng.randrange(width)
        row = rng.uniform(12, height - 12)
        scale = max(.3, math.sin(math.pi * row / height))
        size = (1.2 + 15 / (1 + j * .055)) * rng.uniform(.65, 1.2)
        rad = math.ceil(size * 1.36)
        for y in range(max(0, int(row) - rad), min(height, int(row) + rad + 1)):
            b = (y - row) / size
            for x in range(-math.ceil(rad / scale), math.ceil(rad / scale) + 1):
                a = x * scale / size
                d = math.hypot(a, b)
                if d > 1.36:
                    continue
                q = y * width + (x + center) % width
                wall = math.exp(-38 * (d - .85) ** 2)
                rim = math.exp(-60 * (d - 1.04) ** 2)
                relief[q] += (a - b) * (rim * .24 - wall * .28) + .22 * rim - .19 * max(0, 1 - d)

    _impact_fields(width, height, relief)
    pixels = bytearray()
    for y in range(height):
        lat = math.pi * ((y + .5) / height - .5)
        c = math.cos(lat)
        for x in range(width):
            lon = math.tau * (x + .5) / width
            a = math.cos(lon) * c
            b = math.sin(lon) * c
            d = math.sin(lat)
            maria = _cloud(3 * a + 1.8 * d, 3 * b + .75 * d)
            rock = _cloud(17 * a - 21 * d, 21 * b + 7 * d)
            light = .97 + .17 * a - .18 * d
            terrain = .71 + .23 * maria + .16 * rock + 1.4 * relief[y * width + x] + rng.uniform(-.08, .08)
            heat = _clamp(terrain * light)
            pixels.extend((round(84 + 171 * heat), round(20 + 152 * heat ** 1.48), round(11 + 104 * heat ** 2)))
    return roll_props._rgb_tiff(width, pixels, height=height)


def _disk(u, v):
    # The lower fifth is reserved for the event horizon. The accretion
    # disk uses the upper part, unwrapped in polar coordinates.
    if v < .2:
        return 7 + v * 19, 5 + v * 16, 13 + v * 32
    r = (v - .2) / .8
    angle = math.tau * (u + .56 * r)
    c, s = math.cos(angle), math.sin(angle)
    streaks = _cloud(c * 3.4 + r * 48, s * 3.4 + r * 7)
    energy = _clamp(.95 - .7 * r + .22 * streaks + .08 * math.sin(r * 105 + 4 * s))
    return 40 + 215 * energy, 9 + 217 * energy ** 3.3, 73 + 182 * energy ** .7


def well(m):
    _sphere(m, 13.0, 36, 18, .03, .16)
    # The inner lip is hot white. Fold the disk away from the viewer and
    # back under itself so it remains visible from both levels and edge on.
    rings = ((12.6, -.82), (13.5, -1.85), (16, -1.1), (22, -.52),
             (27, -.22), (26.87, .22), (22, .52), (16, 1.1), (13.5, 1.85), (12.6, .82))
    old = None
    for r, h in rings:
        row = []
        for i in range(65):
            u = i / 64
            theta = math.tau * u
            wave = math.sin(2 * theta + r * .09) * .085 * r
            row.append(((r * math.cos(theta), r * math.sin(theta), h + wave),
                        (u, .225 + .74 * (r - 12.6) / 14.4)))
        if old:
            for i in range(64):
                corners = [old[i], old[i + 1], row[i + 1], row[i]]
                pts, uv = zip(*corners)
                m._face(pts, "white", uv)
        old = row
    # Thin trails peel off the rim. Give the turn a visible direction even
    # against a pale wall, without a ring of floating box-shaped particles.
    for i in range(3):
        old = None
        for j in range(23):
            u = j / 22
            t = i * math.tau / 3 + 1.45 * u
            r = 24 + u * 12
            z = math.sin(2 * t + 2.2) * 2.3 + u * (i - 1) * 4
            w = 1.25 - 1.05 * u
            row = []
            for j0, j1 in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                row.append((((r + j0 * w) * math.cos(t), (r + j0 * w) * math.sin(t), z + j1 * w),
                            (u, .43 + .45 * u + j1 * .06)))
            if old:
                for k in range(4):
                    corners = [old[k - 1], row[k - 1], row[k], old[k]]
                    pts, uv = zip(*corners)
                    m._face(pts, "white", uv)
            if j in (0, 22):
                points = [p for p, _ in row]
                uv = [(.45, .52), (.54, .57), (.45, .62), (.36, .57)]
                m._face(points if j == 0 else points[::-1], "white", uv)
            old = row


def _skin(u, v):
    """A damp, mottled mantle, with the lower atlas strips for lenses and gills."""
    if v < .08:
        # Catchlights come from the material. Keep the lens edges dark.
        shade = _clamp(1 - abs(v - .043) * 28)
        return 5 + 13 * shade, 13 + 29 * shade, 20 + 44 * shade
    t = math.tau * u
    c, s = math.cos(t), math.sin(t)
    if v < .30:
        depth = (v - .1) / .2
        streak = .5 + .5 * math.sin(t * 3 + 4 * depth + .7 * math.sin(depth * 10))
        tissue = _cloud(c * 3 + depth * 2, s * 3 + depth * 13)
        pale = _clamp(.23 + .38 * streak + .28 * tissue + .19 * depth)
        return 59 + 144 * pale, 117 + 119 * pale, 120 + 114 * pale
    h = (v - .32) / .66
    tissue = _cloud(6 * c + 2 * h, 6 * s + 9 * h)
    fleck = _cloud(16 * c + 29 * h, 16 * s - 17 * h)
    # Raised translucent ribs, a dark vascular lattice and clusters of
    # opalescent spots. Wrap the angular detail over the longitude seam.
    w = t * 13 + .56 * math.sin(h * 6) + .21 * tissue
    rim = math.exp(-155 * (h - .26) ** 2)
    vein = math.exp(-7 * (1 + math.cos(w + .45 * fleck)))
    branch = math.exp(-17 * (1 + math.cos(3 * w + 31 * h + 1.44 * fleck)))
    spot = _clamp((fleck - .64) * 3.2)
    depth = _clamp(.58 + .2 * tissue + .1 * fleck + .27 * spot + .14 * math.cos(w) -
                   (vein * .35 + branch * .24) * (1 - h ** 3))
    # Dark, irregular sockets seat the lenses in the tissue.
    azimuth = min(t, math.tau - t)
    socket = min(((azimuth - a) / x) ** 2 + ((h - b) / y) ** 2
                 for a, b, x, y in ((.25, .58, .2, .071), (.57, .51, .15, .053), (.74, .56, .12, .048)))
    shade = 1 - (.56 + .11 * tissue) * math.exp(-.74 * socket)
    return shade * (85 + 152 * depth), shade * (139 + 99 * depth + 14 * rim), shade * (157 + 82 * depth + 13 * rim)


def _membrane(m, rings, bottom, top):
    """Close a grid of rings at both poles and shade the joins continuously."""
    count = len(rings[0])
    last = len(rings) - 1
    old = None
    for i, ring in enumerate(rings):
        row = []
        for j in range(count + 1):
            k = j % count
            if i in (0, last):
                n = (0, 0, -1 if i == 0 else 1)
            else:
                a, b, c = (r - l for r, l in zip(ring[(k + 1) % count], ring[k - 1]))
                x, y, z = (r - l for r, l in zip(rings[i + 1][k], rings[i - 1][k]))
                n = (b * z - c * y, c * x - a * z, a * y - b * x)
                length = math.hypot(*n)
                n = tuple(d / length for d in n)
            row.append((ring[k], (j / count, bottom + (top - bottom) * i / last), n))
        if old:
            for j in range(count):
                corners = [old[j], old[j + 1], row[j + 1], row[j]]
                if i == 1:
                    corners.pop(0)
                if i == last:
                    corners.pop()
                points, uv, normals = zip(*corners)
                m._face(points, "white", uv, normals=normals)
        old = row


def _gill(m, index, angle):
    height = 23 + 7.5 * math.cos(index * 3.7)
    rings = []
    for i in range(17):
        u = i / 16
        a = angle + .56 * (1 - u) + .19 * math.sin(7 * u + index * .89)
        r = 9.52 + 4.3 * (1 - u) + 1.71 * math.sin(9 * u + index * .79)
        x, y, z = r * math.cos(a), r * math.sin(a), 35 - height * (1 - u)
        width = .26 + 2.13 * u ** 1.37
        if not i:
            rings.append([(x, y, z - .54)] * 8)
        ring = []
        for j in range(8):
            t = math.tau * j / 8
            ring.append((x + width * math.cos(t), y + width * math.sin(t), z))
        rings.append(ring)
    rings.append([(x, y, z + 2.68)] * 8)
    _membrane(m, rings, .1, .27)


def mist(m):
    # Undulating bell and trailing gills. The ridges and color pattern
    # share the same thirteenfold symmetry, including at the scalloped rim.
    for i in range(13):
        _gill(m, i, i * math.tau / 13)
    profile = ((0, 27.3, 0), (5.7, 28.8, .4), (9.9, 30.5, .7), (12.86, 31.16, 1.26),
               (14.61, 31.83, 1.81), (15.16, 33.17, 1.35), (14.68, 35.12, .9),
               (14.11, 39.41, .68), (12.78, 42.78, .56), (10.78, 45.88, .45),
               (8.4, 48.53, .33), (5.4, 50.63, .22), (2.85, 51.64, .11), (0, 51.94, 0))
    rings = []
    for i, (radius, height, wave) in enumerate(profile):
        row = []
        for j in range(78):
            t = math.tau * j / 78
            rib = math.cos(13 * t + .56 * math.sin(i * 6 / (len(profile) - 1)))
            r = radius + .58 * wave * rib
            h = height + wave * (.31 * math.sin(4 * t) - .88 * rib)
            row.append((r * math.cos(t), r * math.sin(t), h))
        rings.append(row)
    _membrane(m, rings, .32, .98)
    # Clustered reflective lenses set into one edge of the mantle.
    for side in (-1, 1):
        for x, y, z, radius in ((12.72, 3.2, 41.1, 2.22), (11.62, 7.48, 38.16, 1.63),
                                (9.96, 9.12, 40.51, 1.12)):
            rings = []
            for i in range(9):
                a = math.pi * i / 8
                r = 0 if i in (0, 8) else radius * math.sin(a)
                rings.append([(x + r * math.cos(t * math.tau / 12), side * y + r * math.sin(t * math.tau / 12),
                               z - radius * math.cos(a)) for t in range(12)])
            _membrane(m, rings, .016, .066)


TRANSLUCENT = frozenset(("flame", "vapor", "tread"))
TEXTURED = TRANSLUCENT | {"fissure", "fissure_rug", "fissure_runner", "moon", "mist", "well"}


@lru_cache(maxsize=len(TEXTURED))
def image(key):
    if key == "moon":
        return _lunar_surface(512, 256)
    if key in ("fissure_rug", "fissure_runner"):
        return image("fissure")
    sampler = {"flame": _fire, "fissure": _heatmap, "vapor": _vapor, "well": _disk,
               "tread": _sole, "mist": _skin}[key]
    width = {"fissure": 512, "tread": 128}.get(key, 256)
    height = 256
    pixels = bytearray()
    for j in range(height):
        v = 1 - (j + .5) / height
        for i in range(width):
            rgb = sampler((i + .5) / width, v)
            pixels.extend(max(0, min(255, round(x))) for x in rgb)
    return roll_props._rgb_tiff(width, pixels, height=height, alpha=key in TRANSLUCENT)
