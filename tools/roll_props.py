"""Procedural meshes and small texture atlases for the apartment events."""

from __future__ import annotations

import math
import random
import struct

if __package__:
    from . import event_finishes, event_mesh
else:
    import event_finishes
    import event_mesh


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
    """A double-sided, reeded token. The red version rotates on a post."""
    standing = color == "red"
    axis = "y" if standing else "z"
    if standing:
        _seal_stand(m)
    def position(x, y, z):
        return (x, -z, y) if standing else (x, y, z)

    c = (0, 0, 0)
    m.turn(c, [(0, -1.4), (8.9, -1.4), (9.3, -1), (9.3, 1), (8.9, 1.4),
               (0, 1.4)], "brass", axis=axis, segments=40)
    m.turn(c, [(9.26, -.67), (9.46, -.5), (9.46, .5), (9.26, .67)], "sun", axis=axis, segments=40)
    for side in (-1, 1):
        for r, h, tone in [(8.55, 1.45, color), (6.43, 1.56, "sun"), (6.05, 1.7, "brass"),
                           (5.6, 1.83, "clay" if standing else "navy"), (5.22, 1.95, color)]:
            m.cylinder(position(0, 0, h*side), r, .24, tone, axis=axis, segments=32)
        for i in range(16):
            t = math.tau * i / 16
            x, y = math.sin(t), math.cos(t)
            if i % 2:
                m.cylinder(position(7.42*x, 7.42*y, 1.58*side), .32, .15, "sun", axis=axis, segments=8)
            else:
                m.rod(position(6.98*x, 6.98*y, 1.58*side), position(8.14*x, 8.14*y, 1.58*side),
                      .42, "paper", segments=8)
        # Exclamation or stacked wave crests, raised from the enamel.
        z = side*2.16
        if standing:
            m.bevel(position(0, 1.21, z), (1.62, .57, 4.9), .25, "paper")
            m.cylinder(position(0, -2.72, z), 1, .54, "paper", axis=axis, segments=16)
        else:
            for y in (-1.25, 1.25):
                pts = [position(-3.6+1.2*i, y + .58*math.sin(i), z) for i in range(7)]
                for a, b in zip(pts, pts[1:]):
                    m.rod(a, b, .46, "ice", segments=8)


def _seal_stand(m):
    # Axisymmetric base keeps the foot visually planted while the seal turns.
    m.turn((0, 0, -24), [(0, 0), (8.2, 0), (8.8, .4), (8.8, 1.3), (7.9, 1.86),
                         (5.4, 2.28), (3.64, 3.2), (2.4, 4.58), (2.4, 13.7), (0, 13.7)], "coal", segments=32)
    for z, r in [(-22.5, 8.47), (-19.43, 2.73), (-12.88, 2.68)]:
        m.cylinder((0, 0, z), r, .52, "brass")
    m.turn((0, 0, -11.91), [(0, 0), (2.62, 0), (2.99, .28), (2.99, 1.8),
                            (2.4, 2.74), (0, 2.74)], "steel")
    for s in (-1, 1):
        m.rod((s*1.28, 0, -10), (s*7.4, 0, -5), .64, "brass")


def _terminal(m):
    """Compact cast-metal pedestal with a protected three-lamp panel."""
    m.turn((0, 0, 0), [(0, 0), (9, 0), (9.6, .7), (9.6, 1.6), (8.1, 2.9),
                       (5, 3.9), (3.7, 5.48), (3.7, 21.9), (0, 21.9)], "coal")
    for z, r in [(1.23, 9.65), (5.88, 3.98), (18.3, 4.14)]:
        m.cylinder((0, 0, z), r, .61, "steel")
    m.bevel((0, 0, 30), (22, 12, 18), 1.8, "denim", segments=3)
    m.bevel((0, -5.96, 30.04), (20, 1.63, 14.8), .77, "steel")
    m.bevel((0, -6.71, 30.04), (18.8, .72, 13.67), .33, "ink")
    for x, color in [(-5.52, "orange"), (0, "sun"), (5.52, "mint")]:
        m.cylinder((x, -7.24, 31), 2.08, .49, "brass", axis="y")
        m.bulb((x, -7.52, 31), 1.66, .69, color, axis="y", segments=14)
        for z in (25.83, 26.64):
            m.box((x, -7.08, z), (3.1, .12, .4), "steel")
    for side in (-1, 1):
        for i in range(6):
            m.box((side*11, .5, 26+1.35*i), (.11, 6.7, .65), "ink")


def _pantry(m):
    """A stacked pair of slatted orchard crates, usable from the -Y face."""
    for bottom in (0, 10.9):
        m.bevel((0, 0, bottom+.59), (24.3, 18.6, 1.18), .15, "teak", segments=1)
        m.box((0, 0, bottom+4.84), (23, 17.5, 8.9), "walnut")
        for s in (-1, 1):
            for t in (-1, 1):
                m.bevel((11.17*s, 8.05*t, bottom+5.35), (2.3, 2.3, 10.7), .14, "cedar", segments=1)
            for i, (z, h) in enumerate(((1.75, 3.13), (5.2, 3.04), (8.99, 3.56))):
                tone = ("oak", "cedar", "oak")[i] if bottom else ("cedar", "oak", "cedar")[i]
                m.bevel((s*12.49, 0, bottom+z), (1, 18.27, h), .15, tone, segments=1)
                m.bevel((0, s*9.67, bottom+z), (25.9, .97, h), .16, tone, segments=1)
                for x in (-11.39, 11.39):
                    m.cylinder((x, s*10.15, bottom+z), .228, .136, "steel", segments=8, axis="y")
            # Routed hand hold with an inset and a brighter lower lip.
            m.bevel((s*12.99, 0, bottom+8.9), (.28, 7.18, 1.94), .14, "teak")
            m.bevel((s*13.11, 0, bottom+9.15), (.21, 6.81, 1.36), .1, "walnut")
    for x in (-11.73, 11.73):
        m.bevel((x, -10.20, 16.35), (1.42, .34, 10.02), .12, "steel", segments=1)
        for z in (12.44, 19.93):
            m.cylinder((x, -10.38, z), .256, .19, "silver", segments=6, axis="y", smooth=False)

    # Each fruit has a dimple, a crooked stem, and a veined folded leaf.
    rng = random.Random(157)
    tones = ("red", "lime", "red", "red", "leaf", "sun", "red", "lime", "red")
    for layer in (0, 1):
        for i in range(4-layer):
            for j in range(3-layer):
                x = (i - (3-layer)*.5) * 5.66 + rng.uniform(-.16, .16)
                y = (j - (2-layer)*.5) * 5.56 + rng.uniform(-.17, .17)
                z = 21.92 + layer * 3.86 + rng.uniform(-.12, .14)
                r = rng.uniform(2.61, 2.83)
                m.turn((x, y, z), [(0, -2.09), (1.19, -2.38), (r*.78, -1.9),
                                    (r*.97, -.62), (r, .54), (r*.92, 1.74), (r*.63, 2.38),
                                    (.89, 2.48), (0, 1.79)], rng.choice(tones), segments=12)
                angle = rng.uniform(0, math.tau)
                a, b = math.cos(angle), math.sin(angle)
                def tip(u, v, h):
                    return (x+u*a-v*b, y+u*b+v*a, z+h)
                m.rod(tip(0, 0, 1.72), tip(.43, -.15, 3.28), .14, "walnut", segments=6)
                stem, vein, end = tip(.27, 0, 2.78), tip(1.54, 0, 3.17), tip(2.77, .16, 2.74)
                for s, color in [(-1, "leaf"), (1, "pine")]:
                    edge = tip(1.37, s*.64, 3.03)
                    for tri in [(stem, vein, edge), (vein, end, edge)]:
                        m._face(tri, color)
                        m._face(tri[::-1], "felt")


def _water(m):
    """Bottle-fed water dispenser. The tray sits inside a real recess."""
    m.bevel((0, 0, 1.1), (17.93, 17.46, 2.2), .72, "coal")
    m.bevel((0, 0, 9.52), (17.55, 16.92, 16.08), 1.02, "paper", segments=3)
    m.bevel((0, 2.21, 22.22), (17.53, 12.46, 12.08), .94, "paper")
    m.bevel((0, -4.14, 22), (13.55, 1.36, 10.3), .63, "coal")
    for s in (-1, 1):
        m.bevel((7.57*s, -5.8, 22.12), (2.36, 5.29, 11.44), .62, "paper")
        for j in range(6):
            m.box((s*8.77, 1.8, 4.16+j*.99), (.14, 8.64, .48), "steel")
    m.bevel((0, -6.79, 17.45), (13.55, 5.98, 1.32), .54, "denim")
    for x in range(-5, 6):
        m.box((x, -6.96, 18.16), (.59, 4.4, .18), "silver")
    m.bevel((0, 0, 28.9), (17.8, 17.18, 5.01), 1.01, "paper", segments=3)
    m.bevel((0, -8.37, 28.87), (13.19, .94, 3.35), .42, "steel")
    for s, color in [(-1, "red"), (1, "blue")]:
        x = 3.33*s
        m.bevel((x, -8.93, 28.87), (4.73, .82, 2.36), .38, color)
        m.cylinder((x, -6.42, 25.52), 1.31, 3.91, "silver", axis="y", segments=16)
        m.cylinder((x, -7.52, 24.39), .82, 2.03, "steel", segments=16)
        m.cylinder((x, -7.52, 23.51), .99, .59, color, segments=16)
        m.cylinder((x, -7.52, 23.24), .53, .14, "ink", segments=12)
        m.bevel((x, -4.92, 22.17), (2.11, .82, 5.51), .34, "paper", segments=2)
    for z, r, h, color in [(31.46, 7.8, .84, "steel"), (31.99, 5.61, .6, "ink"), (32.67, 3.89, 1.08, "navy")]:
        m.cylinder((0, 0, z), r, h, color, segments=32)

    # The ribs and shoulder highlights are separate rolled edges.
    m.turn((0, 0, 33), [(0, 0), (3.08, 0), (3.4, .34), (3.49, 2.05), (4.9, 2.63),
                         (7.1, 3.98), (7.9, 5.38), (8.14, 6.67), (8.14, 17.79),
                         (7.9, 18.85), (7.03, 19.89), (5.47, 20.22), (4.1, 20), (0, 19.73)],
           "blue", segments=32)
    for z in (39.65, 41.56, 48.62, 50.54):
        m.turn((0, 0, z), [(8.07, -.58), (8.48, -.37), (8.54, .08), (8.39, .44), (8.05, .6)],
               "denim", segments=32)
        m.cylinder((0, 0, z+.23), 8.56, .14, "cyan", segments=32)
    m.bevel((0, -8.12, 45.13), (5.79, .56, 4.28), .26, "ice")
    m.turn((0, -8.44, 44.08), [(0, 0), (.51, .14), (.86, .57), (.81, 1.23), (0, 2.47)],
           "blue", segments=16)


def _striped(m, r, lo, hi, count, color, slant=.48):
    """Lay sloped stripes against a cylindrical surface without flat decals."""
    def point(index, t):
        angle = math.tau*(index + t*slant)/count
        return r*math.cos(angle), r*math.sin(angle), lo+t*(hi-lo)
    for i in range(count):
        for j in range(4):
            left, right = i+j/8, i+(j+1)/8
            for k in range(3):
                lower, upper = k/3, (k+1)/3
                m._face([point(left, lower), point(right, lower),
                         point(right, upper), point(left, upper)], color)


def _warning(m, axis, side):
    def p(x, z, radius):
        depth = side*radius*math.cos(x/10.63)
        across = radius*math.sin(x/10.63)
        return (depth, across, 21.8+z) if axis == "x" else (across, depth, 21.8+z)

    # Subdivide the markings along the curved wall. A single flat plaque
    # would project several units past the tank at its lower corners.
    for radius, scale, tone in [(10.73, 1, "ink"), (10.82, .82, "sun")]:
        for i in range(-8, 8):
            strip = []
            for k in (i, i+1):
                x = k*scale*.88
                strip.append(p(x, -4.32*scale, radius))
                if abs(k) < 8:
                    strip.append(p(x, (7.88-12.2*abs(k)/8)*scale, radius))
            if i != 7:
                strip[-2:] = strip[-2:][::-1]
            if (axis == "x") == (side > 0):
                strip.reverse()
            m._face(strip, tone)
    bar = (.33, 1.56, 4.27) if axis == "x" else (1.56, .33, 4.27)
    m.bevel(p(0, 1.49, 10.91), bar, .15, "ink")
    m.cylinder(p(0, -2, 10.89), .86, .27, "ink", axis=axis, segments=16)


def _bomb(m):
    """Warning canister and beacon. The firing test follows this profile."""
    c = (0, 0, 0)
    m.turn(c, [(0, 0), (9.42, 0), (10.91, .57), (11.28, 1.34), (11.28, 3.26),
               (10.62, 4.11), (0, 4.11)], "coal", segments=40)
    m.turn(c, [(0, 3.47), (9.73, 3.47), (10.63, 5.14), (10.63, 35.58), (10.52, 37.69),
               (10.04, 39.82), (8.91, 42.21), (7.27, 43.94), (5.24, 44.84), (0, 44.84)],
           "sun", segments=48)
    for z in (5, 35.9):
        m.turn((0, 0, z), [(10.34, -1.41), (11.07, -1.16), (11.49, -.61), (11.49, .78),
                            (10.79, 1.24), (10.34, 1.24)], "coal", segments=40)
        m.cylinder((0, 0, z), 11.62, .49, "steel", segments=40)
    for z in (7.41, 30.23):
        m.cylinder((0, 0, z+1.42), 10.79, 3.06, "orange", segments=48)
        _striped(m, 10.94, z-.14, z+2.95, 13, "ink")
    for s in (-1, 1):
        _warning(m, "x", s)
        _warning(m, "y", s)
        for t in (-1, 1):
            x, y = 7.81*s, 7.81*t
            m.cylinder((x, y, 20.46), .56, 32.2, "steel", segments=12)
            for z in (6, 34.93):
                m.cylinder((x, y, z), .98, 1.86, "coal", segments=8, smooth=False)
                m.cylinder((x, y, z), 1, .62, "silver", segments=8, smooth=False)
    m.turn(c, [(0, 44.26), (5.67, 44.26), (5.67, 45.24), (5.12, 45.83), (4.87, 46.07),
               (4.87, 47.17), (0, 47.17)], "coal", segments=32)
    m.cylinder((0, 0, 46.31), 5.07, .61, "silver", segments=32)
    m.turn(c, [(0, 47.09), (3.82, 47.09), (3.79, 49.46), (3.34, 50.59), (2.55, 51.17),
               (.97, 51.52), (0, 51.58)], "red", segments=32)
    for i in range(8):
        t = i*math.tau/8
        m.cylinder((4.27*math.cos(t), 4.27*math.sin(t), 47.15), .32, .4, "steel",
                   segments=6, smooth=False)


def _mine(m, on):
    """Only the two indicator colors change. Silhouette and fasteners stay put."""
    c = (0, 0, 0)
    m.turn(c, [(0, 0), (11.73, 0), (12.46, .41), (12.46, 1.58), (11.61, 2.5),
               (10.71, 3.16), (8.58, 3.16), (8.17, 3.66), (0, 3.66)], "coal", segments=32)
    m.cylinder((0, 0, 1.09), 12.52, .64, "orange" if on else "teak", segments=32)
    m.turn(c, [(7.52, 3.13), (8.95, 3.13), (9.17, 3.53), (9.17, 4.68), (8.64, 4.99),
               (6.17, 4.99), (5.82, 4.49), (0, 4.49)], "brass", segments=32)
    _striped(m, 9.29, 3.49, 4.68, 16, "ink", .33)
    m.turn(c, [(0, 4.39), (5.88, 4.39), (6.52, 4.76), (6.52, 5.32),
               (6.07, 5.69), (0, 5.69)], "ink", segments=32)
    m.turn(c, [(0, 5.68), (4.77, 5.68), (4.49, 6.29), (3.17, 6.67), (0, 6.96)],
           "red" if on else "walnut", segments=32)
    for i in range(8):
        t = math.tau*i/8
        x, y = math.cos(t), math.sin(t)
        m.cylinder((x*10.44, y*10.44, 3.22), .86, .49, "steel", segments=6, smooth=False)
        m.cylinder((x*10.44, y*10.44, 3.46), .38, .09, "ink", segments=6, smooth=False)
        m.rod((x*6.74, y*6.74, 5.01), (x*8.43, y*8.43, 5.01), .29, "sun", segments=8)


def _loft(m, rings, tone):
    """Join consistently wound sections. Keep caps hard and flanks smooth."""
    def sub(a, b):
        return tuple(i-j for i, j in zip(a, b))
    def normal(a, b):
        x, y, z = a
        h, k, l = b
        n = (y*l-z*k, z*h-x*l, x*k-y*h)
        length = math.hypot(*n)
        return tuple(t/length for t in n)

    count = len(rings[0])
    for k, ring in enumerate(rings):
        before = rings[max(k-1, 0)]
        after = rings[min(k+1, len(rings)-1)]
        normals = [normal(sub(ring[(i+1) % count], ring[i-1]), sub(after[i], before[i]))
                   for i in range(count)]
        if k:
            for i in range(count):
                m._face([before[i-1], before[i], ring[i], ring[i-1]], tone,
                        normals=[previous[i-1], previous[i], normals[i], normals[i-1]])
        previous = normals
    for ring in (rings[0][::-1], rings[-1]):
        center = tuple(sum(axis)/count for axis in zip(*ring))
        for i in range(count):
            m._face((center, ring[i-1], ring[i]), tone)


def _cabin_section(x0, x1, width, z, corner):
    """Horizontal station of a rounded cab, door frame or roof."""
    ring = []
    for i, (x, y) in enumerate(((x1-corner, width-corner), (x0+corner, width-corner),
                                (x0+corner, corner-width), (x1-corner, corner-width))):
        for j in range(5):
            a = math.pi/2*(i + j/4)
            ring.append((x+corner*math.cos(a), y+corner*math.sin(a), z))
    return ring


def _cab_axle(m):
    """A paired wheelset rotates about the local Y origin, radius 10.68."""
    m.cylinder((0, 0, 0), 1.93, 38.8, "coal", axis="y", segments=12)
    for s in (-1, 1):
        center = (0, 20.51*s, 0)
        m.turn(center, [(0, -3.19), (6.4, -3.19), (7.57, -3.59), (8.76, -3.59),
                        (9.72, -3.19), (10.44, -2.58), (10.65, -1.88),
                        (10.65, 1.88), (10.44, 2.58), (9.72, 3.19),
                        (8.76, 3.59), (7.57, 3.59), (6.4, 3.19), (0, 3.19)],
               "ink", axis="y", segments=32)
        for y in (-1.36, 0, 1.36):
            m.cylinder((0, 20.51*s+y, 0), 10.68, .28, "coal", axis="y", segments=32)
        for r, d, h, tone in [(7.29, 23.99, .38, "coal"), (6.52, 24.18, .46, "silver"),
                              (5.84, 24.46, .19, "ink"), (2.41, 24.75, .62, "steel"),
                              (1.34, 25.11, .42, "silver")]:
            m.cylinder((0, d*s, 0), r, h, tone, axis="y", segments=24)
        for i in range(8):
            a = math.tau*i/8
            x, z = math.cos(a), math.sin(a)
            m.rod((1.7*x, 24.69*s, 1.7*z), (5.75*x-.92*z, 24.51*s, 5.75*z+.92*x),
                  .64, "silver", segments=8)
            m.cylinder((1.79*x, 25.09*s, 1.79*z), .32, .29, "coal", segments=6, axis="y", smooth=False)


def _cab_shell(m):
    # A continuous pressed-steel shell follows the two real wheel cutouts.
    # The inner chassis is narrower than the gap between the tire shoulders.
    m.bevel((0, 0, 13.85), (119.1, 33.47, 17.5), 2.54, "coal")
    stations = [(-62, 8.42), (-61.54, 7.48), (-60, 6.75), (-57.52, 6.56)]
    for x in (-39, 39):
        arc = [(x-11.73*math.cos(i*math.pi/16), 10.65+11.73*math.sin(i*math.pi/16)) for i in range(17)]
        arch = [(x-12.09, 6.31)] + arc + [(x+12.09, 6.31)]
        stations.extend(arch)
        for s in (-1, 1):
            for (a, u), (b, v) in zip(arch, arch[1:]):
                m.rod((a, s*23.22, u+.39), (b, s*23.22, v+.39), .42, "ink", segments=6)
        if x < 0:
            stations.extend([(-21, 6.14), (0, 6.21), (21, 6.14)])
    stations.extend([(56, 6.59), (59.56, 6.88), (61.34, 7.3), (62, 8.53)])
    rings = []
    for x, lo in stations:
        u = max(0, (abs(x)-51)/11)
        w = 23.38 - 3.78*u**3
        hi = 26.44 - .75*(x/50)**2 - (4.72 if x > 0 else 3.24)*u**2
        right = [(w-1.6, lo), (w-.51, lo+.23), (w, lo+.89),
                 (w, hi-1.57), (w-.31, hi-.72), (w-1.1, hi-.2),
                 (w-3.39, hi+.11), (.59*w, hi+.47), (.23*w, hi+.64)]
        rings.append([(x, y, z) for y, z in right] + [(x, -y, z) for y, z in right[::-1]])
    _loft(m, rings, "sun")
    # Follow the actual shoulder ridge so neither seam disappears under the
    # curving hood or floats above it at the tapered ends.
    for prev, row in zip(rings, rings[1:]):
        if prev[7][0] < 34 and row[7][0] > -42:
            continue
        for s in (-1, 1):
            m._face([(x, s*y+edge, z+.075) for (x, y, z), edge in
                     ((prev[7], -.1), (row[7], -.1), (row[7], .1), (prev[7], .1))], "brass")

    # Tinted wrap-around glazing, weather stripping and a crowned roof.
    _loft(m, [_cabin_section(*row) for row in [
        (-43, 35, 20.4, 25.42, 3.84), (-40.96, 32.62, 20.58, 27.31, 3.68),
        (-37.17, 28.28, 20.02, 30.84, 3.84), (-32.95, 22.57, 18.97, 34.61, 4.01),
        (-27.38, 15.78, 17.37, 38.98, 4.14), (-25.4, 13.21, 16.73, 39.85, 4.2)]], "navy")
    _loft(m, [_cabin_section(*row) for row in [
        (-28.05, 16.26, 17.66, 38.76, 4.31), (-27.61, 15.83, 17.8, 39.34, 4.6),
        (-26.22, 14.42, 17.36, 40.13, 5.1), (-23.46, 11.63, 15.96, 40.71, 5.62),
        (-16.18, 5.28, 10.33, 41.11, 5.97)]], "sun")
    for s in (-1, 1):
        for low, high, radius, tone in [(-39.11, -25.15, 1.4, "sun"),
                                        (-3.67, -4.92, 1.01, "ink"),
                                        (30.41, 13.57, 1.06, "sun")]:
            high_y = 16.72 if tone == "sun" else 17.54
            m.rod((low, 20.23*s, 26.15), (high, high_y*s, 39.27), radius, tone)
        m.rod((-28.61, 20.62*s, 27.09), (-25.34, 19.56*s, 33.66), .39, "coal", segments=8)
        m.rod((-25.34, 19.56*s, 33.66), (-22.68, 17.49*s, 38.86), .39, "coal", segments=8)
        m.rod((-39.51, 20.43*s, 27.14), (30.71, 20.43*s, 27.14), .49, "silver")
        m.rod((-25.83, 17.48*s, 38.76), (14.49, 17.48*s, 38.76), .36, "steel")
        m.rod((22.41, 19.46*s, 27.86), (21.34, 24.25*s, 28.58), .71, "ink")
        m.bevel((21.12, 24.31*s, 29.64), (3.98, 5.44, 2.88), 1.28, "sun")
        m.bevel((19.16, 24.36*s, 29.77), (.34, 4.16, 2.08), .15, "silver")

    # Wipers lie on the inclined windshield.
    for y in (-6.76, 6.76):
        m.rod((32.76, y-4.67, 27.43), (30.96, y+3.37, 29.26), .22, "coal", segments=8)
        m.rod((30.92, y-5.12, 29.26), (30.92, y+5.71, 29.26), .29, "ink", segments=8)


def _taxi_trim(m):
    for s in (-1, 1):
        m.box((0, s*23.4, 7.31), (53.76, .41, 1.87), "coal")
        m.box((0, s*23.42, 8.37), (53.44, .37, .45), "silver")
        # Door gaps, recessed pull handles and checker stripe.
        for x in (-25.97, -3.71, 25.87):
            m.box((x, s*23.39, 16.66), (.21, .18, 16.34), "brass")
        for x in (-21.61, 1.76):
            m.bevel((x, 23.47*s, 17.19), (6.98, .49, 1.67), .23, "brass")
            m.bevel((x, 23.81*s, 17.48), (5.89, .8, .83), .38, "silver")
        m.cylinder((6.22, 23.42*s, 17.15), .48, .31, "steel", axis="y", segments=12)
        m.box((6.22, 23.61*s, 17.15), (.15, .09, .59), "ink")
        for x, tone in [(-53.27, "red"), (53.27, "orange")]:
            m.bevel((x, 23.34*s, 15.3), (2.86, .65, 1.34), .25, "coal")
            m.bevel((x, 23.64*s, 15.3), (2.28, .43, .93), .18, tone)
        m.box((0, s*23.42, 21.44), (51.28, .19, 2.56), "paper")
        for i in range(40):
            m.box(((i-19.5)*1.28, s*23.53, 20.81+(i % 2)*1.26), (1.27, .09, 1.26), "ink")
        m.rod((-50.5, s*23.32, 24.09), (49.31, s*23.32, 24.09), .25, "steel", segments=8)
    # The raised sign has lettering on both broad sides.
    m.bevel((-6, 0, 41.46), (19.41, 8.29, 1.37), .61, "coal")
    m.bevel((-6, 0, 44.21), (18.28, 6.56, 5.55), 1.34, "paper")
    for s in (-1, 1):
        for a, b in [((-7, 1.45), (-4.14, 1.45)), ((-5.57, -1.45), (-5.57, 1.46)),
                     ((-3.72, -1.45), (-2.33, 1.45)), ((-2.33, 1.45), (-.91, -1.45)),
                     ((-3.23, -.56), (-1.48, -.56)), ((.42, -1.45), (3.24, 1.45)),
                     ((.42, 1.45), (3.24, -1.45)), ((5.49, -1.45), (5.49, 1.45))]:
            m.rod((-6-s*a[0], 3.3*s, 44.32+a[1]), (-6-s*b[0], 3.3*s, 44.32+b[1]),
                  .34, "ink", segments=6)


def _cab_lights(m):
    # Projector bezels, bumper, lower intake, side markers and tail lamps.
    for s in (-1, 1):
        m.bevel((61.33*s, 0, 10.28), (4.67, 42.96, 7.57), 1.82, "sun", segments=3)
        m.bevel((63.48*s, 0, 11.89), (1.06, 40.48, 1.83), .49, "coal")
        m.bevel((63.91*s, 0, 12.32), (.32, 38.81, .41), .105, "silver")
        m.bevel((62.17, 14.17*s, 17.64), (1.66, 11.43, 5.91), .81, "coal")
        for y in (11.61, 16.54):
            m.cylinder((63.16, y*s, 17.75), 2.3, .64, "silver", axis="x", segments=16)
            m.bulb((63.53, y*s, 17.75), 1.84, .56, "white", axis="x", segments=12)
        m.bevel((61.88, 20.09*s, 17.5), (2.18, 1.63, 3.94), .72, "orange")
        m.bevel((-61.96, 14.84*s, 18.23), (2.12, 11.93, 5.73), 1.01, "ink")
        m.bevel((-62.86, 14.92*s, 18.23), (1.13, 10.87, 4.93), .55, "red")
        m.box((-63.41, 14.67*s, 18.24), (.17, 10.41, .56), "silver")
        m.bevel((-63.43, 11.5*s, 18.94), (.27, 2.29, 1.55), .14, "white")
        m.cylinder((-62.43, 15.97*s, 6.48), 1.21, 3.29, "steel", axis="x", segments=12)
        m.cylinder((-64.09, 15.97*s, 6.48), .97, .11, "ink", axis="x", segments=12)
    m.bevel((62.17, 0, 17.66), (1.94, 17.44, 6.72), .93, "silver")
    m.bevel((63.06, 0, 17.66), (.73, 16.33, 5.63), .36, "ink")
    for y in range(-7, 8):
        m.box((63.46, y, 17.67), (.29, .26, 4.86), "steel")
    m.bevel((63.56, 0, 8.72), (.66, 24.05, 2.46), .32, "coal")
    m.bevel((-62.44, 0, 17.5), (1.46, 10.83, 4.92), .71, "coal")
    m.box((-63.26, 0, 17.5), (.23, 9.89, 4.07), "cream")
    for z in (16.87, 18.11):
        m.box((-63.42, 0, z), (.19, 6.98, .61), "brass")


def _car(m):
    _cab_shell(m)
    _taxi_trim(m)
    _cab_lights(m)


def _streetcar(m):
    """A short bidirectional electric tram with sealed doors and twin bogies."""
    m.bevel((0, 0, 11.97), (86.4, 30.88, 7.61), 2.43, "coal")
    m.bevel((0, 0, 22.78), (89.52, 36.76, 22.87), 3.38, "red", segments=4)
    _loft(m, [_cabin_section(*row) for row in [
        (-44.52, 44.52, 18.29, 30.37, 3.21), (-44.84, 44.84, 18.64, 32.21, 3.84),
        (-44.84, 44.84, 18.64, 34.37, 3.84), (-43.92, 43.92, 18.41, 50.03, 3.99),
        (-43.24, 43.24, 18.3, 52.48, 4.09)]], "ink")
    _loft(m, [_cabin_section(*row) for row in [
        (-43.16, 43.16, 18.09, 51.02, 3.62), (-44.37, 44.37, 18.92, 51.91, 4.28),
        (-44.37, 44.37, 18.92, 53.39, 4.28), (-43.96, 43.96, 18.68, 56.73, 4.81),
        (-42.72, 42.72, 17.93, 58.49, 5.17), (-39.72, 39.72, 15.69, 59.52, 6.23),
        (-35.62, 35.62, 10.38, 59.98, 6.84)]], "cream")
    for side in (-1, 1):
        _tram_side(m, side)
        _tram_end(m, side)
        for x in (-26.74, 26.74):
            m.bevel((x, 14*side, 7.2), (25.47, 4.1, 5.01), 1.13, "coal")
            for offset in (-6.61, 6.61):
                cx = x+offset
                for radius, y, length, tone in [
                        (5.87, 14, 3.28, "steel"), (5.42, 15.55, 1.32, "ink"),
                        (3.47, 16.27, .54, "steel"), (2.08, 16.74, .72, "coal")]:
                    m.cylinder((cx, y*side, 5.87), radius, length, tone, axis="y", segments=20)
                m.cylinder((cx, 17.24*side, 5.87), 1.16, .61, "silver",
                           axis="y", segments=6, smooth=False)
            m.bevel((x, 17.51*side, 8.71), (21.33, .86, 1.44), .36, "steel", segments=1)
            for j in (-1, 1):
                m.box((x+j*6.61, 17.55*side, 7.35), (1.37, .56, 2.81), "steel")
    m.bevel((0, 0, 61.91), (42.16, 22.52, 5.52), 1.33, "steel")
    for side in (-1, 1):
        for x in range(24, 38, 3):
            m.bevel((x*side, 0, 59.88), (1.57, 23.63, .94), .39, "silver", segments=1)
        m.bevel((0, 11.26*side, 62.09), (39.5, .55, 2.98), .25, "ink")
        for i in range(-8, 9):
            m.box((i*2.17, 11.56*side, 62.08), (.72, .26, 2.77), "silver")
        m.cylinder((10.32*side, 0, 64.65), 7.45, .69, "coal", segments=24)
        for i in range(8):
            a = i*math.pi/4
            m.rod((10.32*side+1.14*math.cos(a), 1.14*math.sin(a), 65),
                  (10.32*side+6.5*math.cos(a), 6.5*math.sin(a), 65),
                  .32, "steel", segments=6)
        m.cylinder((10.32*side, 0, 65.17), 1.57, .47, "steel", segments=12)


def _tram_side(m, s):
    for x in (-33.42, -18.26, 18.26, 33.42):
        m.bevel((x, 18.47*s, 42.19), (13.72, .98, 15.89), .48, "steel")
        m.bevel((x, 18.91*s, 42.19), (12.98, .58, 15.05), .27, "navy")
        m.box((x, 19.22*s, 46.45), (13.24, .19, .56), "coal")
    for side in (-1, 1):
        x = 25.98*side
        m.box((x, 18.43*s, 29.17), (31.42, .29, 2.22), "sun")
        m.box((x, 18.41*s, 26.96), (31.42, .28, .61), "cream")
        m.box((x, 18.38*s, 15.88), (30.65, .32, .77), "silver")
        for j in range(4):
            m.box((x, 18.44*s, 18.57+1.65*j), (13.83, .38, .8), "clay")
        for dx in (-12.61, 12.61):
            m.cylinder((x+dx, 18.56*s, 17.94), .57, .42, "orange", axis="y", segments=10)
    # Slim bi-parting doors with a step and a rubber center seam.
    m.bevel((0, 18.42*s, 32.13), (20.26, 1.15, 39.82), .54, "coal")
    for x in (-4.74, 4.74):
        m.bevel((x, 18.91*s, 32.53), (8.9, .61, 37.78), .29, "silver", segments=1)
        m.bevel((x, 19.19*s, 40.61), (7.61, .29, 18.92), .092, "ink")
        m.box((x, 19.36*s, 40.57), (6.84, .14, 18.02), "navy")
        m.box((x, 19.28*s, 28.78), (8.63, .24, 1.16), "sun")
        m.box((x, 19.31*s, 16.24), (7.02, .26, 2.44), "steel")
        m.bevel((x, 19.31*s, 24.26), (4.42, .48, 5.68), .21, "steel", segments=1)
        for j in range(3):
            m.box((x, 19.57*s, 22.77+j*1.44), (3.41, .16, .54), "coal")
    for x in (-11.58, 11.58):
        for z in (20.29, 26.08):
            m.cylinder((x, s*18.76, z), .72, .91, "steel", axis="y", segments=12)
        m.rod((x, s*19.16, 20.28), (x, s*19.16, 26.08), .43, "silver", segments=8)
    m.box((0, 17.67*s, 12.39), (21.17, 3.74, .98), "coal")
    m.box((0, 19.57*s, 12.56), (20.36, .26, .65), "sun")
    m.box((0, 18.95*s, 53.47), (79.56, .16, .54), "red")


def _tram_sign(m, s):
    """An inset amber matrix; use only the lit cells on the black face."""
    glyphs = {
        "E": ("111", "100", "110", "100", "111"),
        "X": ("101", "101", "010", "101", "101"),
        "P": ("110", "101", "110", "100", "100"),
        "R": ("110", "101", "110", "101", "101"),
        "S": ("111", "100", "111", "001", "111"),
    }
    m.bevel((44.14*s, 0, 54.84), (1.16, 22.83, 5.48), .55, "ink")
    for i, char in enumerate("EXPRESS"):
        for j, row in enumerate(glyphs[char]):
            for k, bit in enumerate(row):
                if bit == "1":
                    y, z = (4*i+k-13)*.75, 54.84+(2-j)*.76
                    m._face([(44.79*s, (y+dy)*s, z+dz) for dy, dz in
                             ((-.26,-.27), (.26,-.27), (.26,.27), (-.26,.27))], "orange")


def _tram_end(m, s):
    # Sloped windshield follows the front shape. The opposite end can lead too.
    panel = [(45.06*s, -14.12, 34.73), (45.06*s, 14.12, 34.73),
             (44.12*s, 13.89, 50.38), (44.12*s, -13.89, 50.38)]
    m._face(panel if s > 0 else panel[::-1], "navy")
    for y in (-7.07, 7.07):
        m.rod((45.33*s, y-4.57, 34.71), (44.87*s, y+1.21, 43.27), .29, "steel", segments=8)
        m.rod((44.98*s, y-1.91, 39.56), (44.56*s, y+4.98, 47.82), .37, "ink", segments=8)
    _tram_sign(m, s)
    m.bevel((44.63*s, 0, 29.17), (.66, 31.69, 2.22), .32, "sun")
    m.bevel((44.71*s, 0, 17.76), (2.05, 32.86, 5.41), .98, "coal")
    m.bevel((46.17*s, 0, 13.77), (4.68, 7.74, 4.71), 1.01, "steel", segments=1)
    m.bevel((48.34*s, 0, 13.75), (.72, 5.39, 2.77), .34, "ink", segments=1)
    m.bevel((44.81*s, 0, 24.12), (.97, 11.86, 4.72), .42, "coal")
    for i in (-1, 0, 1):
        m.box((45.31*s, 0, 24.12+i*1.18), (.24, 10.42, .42), "silver")
    for y in (-11.64, 11.64):
        m.cylinder((44.93*s, y, 24.12), 3.14, 1.24, "ink", axis="x", segments=24)
        m.cylinder((45.57*s, y, 24.12), 2.51, .35, "silver", axis="x", segments=24)
        m.bulb((45.79*s, y, 24.12), 1.99, .63, "white", axis="x", segments=14)


def _rail_chairs(m, x):
    for y in (-14, 14):
        m.box((x, y, 1.37), (4.91, 7.18, .29), "coal")
        for dy in (-2.66, 2.66):
            m.cylinder((x, y+dy, 1.73), .59, .52, "steel", segments=6, smooth=False)


def _rail_heads(m, span, count):
    """Level rail tops at z=3 on both the fixed and the moving sections."""
    for y in (-14, 14):
        # Narrow faces spanning the whole lane collapse in the native
        # converter. Leave a narrow expansion joint between rail lengths.
        for i in range(count):
            x = (i - (count-1)/2)*span/count
            length = span/count - .06
            m.box((x, y, 1.57), (length, 3.46, .34), "steel")
            m.box((x, y, 2.1), (length, 1.19, .86), "coal")
            m.bevel((x, y, 2.71), (length, 2.22, .58), .13, "silver", segments=1)


def _rail(m):
    """Permanent sleepers between two recessed, illuminated lift frames."""
    for i, x in enumerate(range(-100, 101, 20)):
        m.bevel((x, 0, .68), (6.31, 38.66, 1.24), .17, "teak" if i % 3 else "walnut", segments=1)
        _rail_chairs(m, x)
    _rail_heads(m, 214.32, 5)
    for center in (-156, 156):
        # The lip of the living-room rug reaches z=.623 under the north
        # frame. The dark recess covers that edge as the grate descends.
        m.box((center, 0, .39), (98.08, 39.76, .72), "ink")
        for side in (-1, 1):
            y = 20.07*side
            m.box((center, y, .66), (99.94, .46, 1.22), "coal")
            m.box((center, y, 1.28), (99.76, .39, .16), "steel")
            for dx in (-41.7, -24.3, 0, 24.3, 41.7):
                m.bevel((center+dx, y, 1.4), (6.6, .36, .25), .08, "orange", segments=1)
            x = center+side*49.46
            m.bevel((x, 0, .66), (1.02, 39.61, 1.18), .15, "steel", segments=1)
            for dy in (-7.01, 7.01):
                m.bevel((x, dy, 1.28), (.76, 7.44, .34), .12, "ink", segments=1)
                m.bevel((x, dy, 1.45), (.52, 6.53, .28), .10, "orange", segments=1)
            for dy in (-18.5, -11.71, -2.61, 0, 2.61, 11.71, 18.5):
                m.cylinder((x, dy, 1.29), .31, .24, "silver", segments=6, smooth=False)


def _tram_lift(m):
    """Steel service platform with an open grate, edge bands and rail clips."""
    # Box girders support the grating below the running rails. Distinct
    # surface heights avoid coplanar faces while the lift is parked.
    for s in (-1, 1):
        m.box((0, 14*s, .84), (97.49, 6.18, .9), "coal")
        m.box((0, 6.3*s, .825), (95.56, .93, .21), "coal")
        m.bevel((47.98*s, 0, .83), (1.48, 34.1, .96), .19, "steel", segments=1)
        y = 18.35*s
        m.bevel((0, y, .84), (97.56, 2.47, .92), .17, "steel", segments=1)
        m.box((0, y, 1.32), (96.84, 1.95, .1), "sun")
        for x in range(-45, 46, 5):
            skew = s*.83
            m._face([(x-skew-1.2, y-.98, 1.405), (x-skew+1.2, y-.98, 1.405),
                     (x+skew+1.2, y+.98, 1.405), (x+skew-1.2, y+.98, 1.405)], "ink")
    for x in range(-42, 43, 12):
        _rail_chairs(m, x)
        m.bevel((x, 0, .84), (1.88, 22.23, .86), .14, "steel", segments=1)
    for x in range(-46, 47, 2):
        if abs(x) % 12 == 6:
            continue
        m.box((x, 0, .94), (.83, 22.08, .52), "steel")
        m.box((x, 0, 1.21), (.46, 21.88, .11), "silver")
    # Bolted inspection hatch and two opposing lift chevrons.
    m.bevel((0, 0, 1.39), (9.52, 14.67, .33), .145, "coal", segments=1)
    for s in (-1, 1):
        for x in (-3.92, 3.92):
            m.cylinder((x, s*6.44, 1.61), .35, .19, "steel", segments=6, smooth=False)
        for side in (-1, 1):
            m.rod((3.18*side, 1.8*s, 1.71), (0, 4.52*s, 1.71), .43, "sun", segments=8)
    _rail_heads(m, 97.68, 3)


def _shed(m):
    """Molded utility booth. Square footprint so any cardinal heading fits."""
    m.bevel((0, 0, 1.83), (30.21, 29.48, 3.66), 1.24, "coal")
    m.bevel((0, .34, 31.73), (28.31, 26.69, 58.71), 2.11, "pine", segments=3)
    m.bevel((0, .31, 60.51), (29.39, 28.41, 2.47), 1.13, "coal")
    _loft(m, [_cabin_section(*row) for row in [
        (-15.16, 15.16, 14.77, 61.19, 2.33), (-15.23, 15.23, 14.8, 62.81, 2.46),
        (-14.31, 14.31, 13.98, 64.62, 2.93), (-11.93, 11.93, 11.97, 65.58, 2.96),
        (-8.79, 8.79, 8.76, 65.94, 2.96)]], "cream")
    # Embossed door, recessed gasket and replaceable kick panel.
    m.bevel((0, -12.88, 31.54), (24.29, 1.49, 55.89), .72, "ink")
    m.bevel((0, -13.43, 31.49), (22.98, 1.46, 54.62), .69, "leaf")
    m.bevel((0, -14.11, 9.14), (20.28, .52, 6.42), .24, "steel")
    for s in (-1, 1):
        x = 9.37*s
        m.cylinder((x, -14.42, 9.12), .31, .15, "coal", segments=6, axis="y", smooth=False)
        m.bevel((s*14.08, .31, 31.04), (1.1, 22.15, 52.51), .54, "leaf")
        for j in range(4):
            m.bevel((s*14.68, -7.27+5.09*j, 27.12), (.92, 2.64, 40.63), .38, "pine", segments=1)
        m.bevel((s*14.62, .26, 52.51), (.72, 18.54, 7.18), .33, "ink")
        for j in range(4):
            m.box((s*14.97, .26, 50.08+1.54*j), (.62, 19.04, .74), "felt")
    m.bevel((0, 13.76, 31.31), (24.31, 1.08, 53.35), .53, "leaf")
    for x in (-8.53, -4.27, 0, 4.27, 8.53):
        m.bevel((x, 14.35, 28.11), (2.14, 1.31, 40.19), .55, "pine", segments=1)
    for z in (12.87, 31.45, 50.63):
        m.bevel((-10.28, -14.12, z), (3.18, .44, 3.96), .21, "steel")
        m.cylinder((-11.56, -14.21, z), .73, 4.72, "silver", segments=12)
    for z in (21.98, 28.26):
        m.cylinder((8.79, -14.38, z), .91, .91, "steel", axis="y", segments=12)
    m.rod((8.79, -14.91, 21.69), (8.79, -14.91, 28.58), .38, "silver")
    m.bevel((4.77, -14.24, 25.26), (4.38, .64, 2.29), .28, "coal")
    m.box((4.78, -14.58, 25.29), (2.93, .23, 1.04), "red")
    # Hazard plaque, three linked curves and a central negative space.
    m.bevel((0, -14.23, 40.34), (16.78, .58, 16.91), .27, "ink")
    m.bevel((0, -14.53, 40.34), (15.82, .26, 15.93), .08, "sun")
    m.turn((0, -14.72, 40.34), [(3.67, -.07), (4.57, -.07), (4.57, .07),
                               (3.67, .07), (3.67, -.07)], "ink", axis="y", segments=36)
    for i in range(3):
        a = i*math.tau/3
        dx, dz = math.sin(a), math.cos(a)
        for r, offset, d, tone in [(3.21, 3.28, 14.81, "ink"), (2.21, 4.44, 14.89, "sun")]:
            m.cylinder((dx*offset, -d, 40.34+dz*offset), r, .14, tone, axis="y", segments=24)
    m.cylinder((0, -14.9, 40.34), 1.09, .18, "sun", axis="y", segments=16)
    for i in range(3):
        m.box((0, -14.21, 51.33+1.63*i), (15.81, .46, .74), "pine")
    # Shielded roof vent.
    for r, z, h, tone in [(3.15, 65.71, 1.82, "steel"), (2.36, 68.41, 5.24, "coal"),
                          (2.52, 69.16, .8, "steel"), (3.11, 71.52, 1.23, "silver")]:
        m.cylinder((8.21, 7.74, z), r, h, tone, segments=16)


def _effect(paint, size=128):
    """Straight alpha with edge color left in place for bilinear filtering."""
    pixels = bytearray()
    for y in range(size):
        v = 1 - (y + .5)/size
        for x in range(size):
            values = paint((x+.5)/size, v)
            pixels.extend(max(0, min(255, round(c))) for c in values)
    return _rgb_tiff(size, pixels, alpha=True)


def _mist(u, v):
    # Warped layers of suspended grit. The density fades at all four edges
    # of the ribbon, including the ends near the floor and ceiling.
    tau = math.tau
    warp = .057*math.sin(tau*2*u) + .026*math.sin(tau*5*u+3*v)
    t = v + warp - .5
    mist = (.62 + .12*math.sin(17*tau*t + math.sin(15*u))
            + .16*math.sin(6*tau*t+7*u) + .08*math.cos(43*u-121*t))
    weight = max(0, 1-4*t*t)**2 * min(1, 10*u, 10*(1-u))
    grain = 8*math.sin(2167*u+11249*v)
    gray = 112+82*mist + grain
    return gray+6, gray+3, gray-4, 157*mist*weight


def _powder(u, v):
    x, y = u*2-1, v*2-1
    r = math.hypot(x, y)
    falloff = max(0, 1-r*r)
    alpha = 255*falloff**2 * (1-.2*math.sin(6*math.atan2(y, x))*r)
    return 247-30*r, 252-16*r, 255, alpha


def _flare(u, v):
    x, y = u*2-1, v*2-1
    r = math.hypot(x, y)
    a = math.atan2(y, x)
    streak = (.48+.22*math.cos(a*7)+.19*math.cos(a*4+1))**2
    inner = math.exp(-12*r*r)
    edge = max(0, 1-r)**1.7
    return 255, 135+105*inner, 51+185*inner, 255*inner + 484*edge*streak


def _glass(u, v):
    # Map each triangle independently so the fractured edges catch the light.
    edge = min(v, u-.5*v, 1-u-.5*v)
    sparkle = max(0, 1-19*abs(edge))**2
    reflection = max(0, 1-5*abs(u+.3*v-.62))
    light = 45*reflection + 99*sparkle
    return 146+light, 190+.72*light, 209+.5*light, 63+36*reflection+172*sparkle


def _chip(u, v):
    # The falling pieces are much smaller on screen than the fixed pane.
    # Keep a broad sky glint visible even after the texture is mipmapped.
    r, g, b, opacity = _glass(u, v)
    glint = max(0, 1 - 7*abs(u - .22*v - .43))
    return r+28+54*glint, g+21+34*glint, b+24+21*glint, 1.42*opacity+30+40*glint


def _sprite(m, center, horizontal, vertical):
    points = [tuple(c+i*u+j*v for c, u, v in zip(center, horizontal, vertical))
              for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    m._face(points, "white", uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _cab_flash(m):
    for side in (-1, 1):
        _sprite(m, (11.38, side*22.64, 32.36), (9.33, 0, 0), (0, 0, 7.98))
        _sprite(m, (11.38, side*26.18, 32.36), (0, 5.82, 0), (.89, 0, 4.66))
        _sprite(m, (11.38, side*26.07, 32.36), (0, 5.29, 0), (4.27, 0, 1.11))


def _twister(m):
    """Nested, translucent dust ribbons. The whole field spins as one mover."""
    for band in range(9):
        phase = band*2.39996
        turns = 1.51 + .27*(band % 4)
        width = 13.4 + 2.7*(band % 3)
        steps = 80
        for i in range(steps+1):
            t = i/steps
            z = 6.2 + 107*t
            r = (5.4+39.74*t**1.65) * (.83 + .09*(band % 5))
            r *= 1 + .12*math.sin(phase+11*t)
            a = phase - t*turns*math.tau
            x, y = 8*t*math.sin(6.3*t), 9*t*math.cos(7*t)
            points = []
            for sign in (-1, 1):
                radius = r*(1+.17*sign)
                h = z + sign*width*(.39+.61*t)
                points.append((x+radius*math.cos(a), y+radius*math.sin(a), h))
            if i:
                m._face([*last, *points[::-1]], "steel",
                        uv=[(prev, 0), (prev, 1), (t, 1), (t, 0)])
            last, prev = points, t


def _flakes(m):
    # Two crossed, feathered flakes remain visible at oblique camera angles.
    rng = random.Random(223)
    for i in range(216):
        a = i*2.39996
        r = 241*math.sqrt((i+.5)/216)
        z = rng.uniform(1.76, 139.24)
        size = rng.uniform(.61, 1.66)
        center = (r*math.cos(a), r*math.sin(a), z)
        vertical = (-size*.28, size*.11, size*1.31)
        for b in (a, a+math.pi/2):
            _sprite(m, center, (size*math.cos(b), size*math.sin(b), 0), vertical)


def _shard(m, a, b, c):
    m._face([a, b, c], "ice", uv=[(.002, .002), (.998, .002), (.5, .998)])


def _breach(m):
    """Cracks cling to the existing window, leaving its board lane open."""
    rng = random.Random(416)
    w, h = 31.64, 43.53
    corners = [(-w, -h), (w, -h), (w, h), (-w, h)]
    outer, inner = [], []
    for n, (x0, z0) in enumerate(corners):
        x1, z1 = corners[(n+1) % 4]
        steps = 13 if n % 2 == 0 else 16
        for i in range(steps):
            t = (i+rng.uniform(-.22, .22))/steps if i else 0
            x = x0 + t*(x1-x0)
            z = z0 + t*(z1-z0)
            outer.append((x, .18, z))
            f = .94 - .29*rng.random()**1.45
            if i in (3, steps-4):
                f = rng.uniform(.54, .72)
            inner.append((x*f, rng.uniform(-.82, .54), z*f))
    for i in range(len(outer)):
        _shard(m, outer[i-1], outer[i], inner[i])
        _shard(m, outer[i-1], inner[i], inner[i-1])


def _breach_fall(m):
    rng = random.Random(829)
    for _ in range(51):
        x = rng.uniform(-18.87, 18.87)
        y = rng.uniform(-2.19, .26)
        z = rng.uniform(-17.91, 17.91)
        r = rng.uniform(.71, 2.94)
        angle = rng.uniform(0, math.tau)
        def chip(u, v, d):
            return (x+r*(u*math.cos(angle)-v*math.sin(angle)),
                    y+r*d, z+r*(u*math.sin(angle)+v*math.cos(angle)))
        _shard(m, chip(-1.0, -.6, 0), chip(1.0, -.41, .26), chip(.26, 1.45, rng.uniform(-.63, .48)))


def _scale_digits(m, text, x, y, z, scale):
    """Small raised markings on a -Y instrument face."""
    segments = {
        "a": (0, 1, .95, .18), "d": (0, -1, .95, .18), "g": (0, 0, .95, .18),
        "b": (.5, .5, .18, .88), "c": (.5, -.5, .18, .88),
        "e": (-.5, -.5, .18, .88), "f": (-.5, .5, .18, .88),
    }
    digits = {"0": "abcdef", "2": "abged", "4": "fgbc", "C": "afed"}
    for i, digit in enumerate(text):
        u = x + (i - (len(text)-1)*.5)*scale*1.61
        for name in digits[digit]:
            dx, dz, w, h = segments[name]
            m.box((u+dx*scale, y, z+dz*scale), (w*scale, .055, h*scale), "coal")


def _dial(m):
    """Vented temperature controller. The needle is an independent mover."""
    m.bevel((0, 0, 1.37), (21, 15.3, 2.74), .74, "coal")
    m.bevel((0, 0, 13.32), (17.82, 11.68, 22.74), 1.03, "steel", segments=3)
    m.bevel((0, -5.81, 10.35), (15.18, .55, 11.86), .25, "denim")
    for z in range(6, 16):
        m.box((0, -6.1, z), (12.36, .09, .6), "ink")
        m.box((0, -6.2, z+.22), (12.5, .37, .31), "steel")
    m.bevel((0, 0, 32.82), (23.9, 12.54, 30.42), 1.94, "denim", segments=3)
    m.bevel((0, -6.18, 32.82), (22.72, 1.8, 29.57), .86, "cream")
    for s in (-1, 1):
        for z in (19.93, 45.69):
            m.cylinder((s*9.52, -7.12, z), .38, .31, "steel", axis="y", segments=8)
            m.box((s*9.52, -7.28, z), (.51, .07, .12), "ink")
        for z in range(23, 33):
            m.box((s*11.95, .57, z), (.13, 6.93, .45), "navy")
    for x, color in [(-4.5, "blue"), (4.5, "red")]:
        m.cylinder((x, -7.27, 21.51), 2.42, .67, "steel", axis="y")
        m.cylinder((x, -7.74, 21.51), 1.86, .91, "coal", axis="y")
        m.bulb((x, -8.24, 21.51), 1.54, .51, color, axis="y", segments=16)
        m.box((x, -8.76, 21.51), (1.84, .16, .4), "white")
        if x > 0:
            m.box((x, -8.75, 21.51), (.4, .22, 1.78), "white")

    center = (0, -7, 35.5)
    m.turn(center, [(0, -.58), (9.51, -.58), (10.17, .08), (10.17, 1.07),
                    (9.62, 1.74), (8.64, 1.74), (8.36, 1.21), (0, 1.21)],
           "brass", axis="y", segments=48)
    m.cylinder((0, -8.2, 35.5), 8.53, .23, "paper", axis="y", segments=48)
    # Model and script agree on 4 degrees per degree C. Safe band is 8..32.
    for c in range(41):
        rad = math.radians((c - 20) * 4)
        dx, dz = math.sin(rad), math.cos(rad)
        tone = "blue" if c < 8 else ("red" if c > 32 else "coal")
        major = c % 5 == 0
        inner = 6.38 if major else 7.29
        m.rod((inner*dx, -8.37, 35.5+inner*dz), (7.89*dx, -8.37, 35.5+7.89*dz),
              .136 if major else .085, tone, segments=6)
    for label, x, z in [("0", -5.4, 36.48), ("20", 0, 40.49), ("40", 5.12, 36.48)]:
        _scale_digits(m, label, x, -8.35, z, .72)
    _scale_digits(m, "C", .61, -8.35, 31.51, 1.01)
    m.cylinder((-1.21, -8.36, 32.47), .35, .09, "coal", axis="y", segments=12)


def _heat_hand(m):
    # Local +Z points to 20 C. RotatePitch turns it toward the warm side.
    m.cylinder((0, 0, 0), .86, .69, "ink", axis="y", segments=24)
    m.cylinder((0, -.37, 0), .57, .36, "brass", axis="y", segments=24)
    m.bevel((0, 0, -.91), (.94, .21, 2.72), .08, "coal")
    for x in (-.34, .34):
        m.rod((x, 0, .17), (0, 0, 7.28), .134, "red", segments=8)
    for y in (-.075, .075):
        pts = [(-.36, y, .51), (.36, y, .51), (0, y, 7.28)]
        m._face(pts if y < 0 else pts[::-1], "red")


BUILDERS = {
    "token_red": lambda m: _token(m, "red"),
    "token_blue": lambda m: _token(m, "blue"),
    "terminal": _terminal,
    "pantry": _pantry, "cooler": _water, "bomb": _bomb,
    "mine_on": lambda m: _mine(m, True), "mine_off": lambda m: _mine(m, False),
    "cab": _car, "cab_axle": _cab_axle, "cab_flash": _cab_flash,
    "streetcar": _streetcar, "track": _rail, "tram_lift": _tram_lift, "outbuilding": _shed,
    "twister": _twister, "flakes": _flakes, "dial": _dial, "heat_hand": _heat_hand,
    "breach": _breach, "breach_fall": _breach_fall,
}

EFFECTS = {"twister": _mist, "flakes": _powder, "cab_flash": _flare,
           "breach": _glass, "breach_fall": _chip}


MODELS = tuple("nb_" + name for name in BUILDERS)


def assets():
    for i, (key, maker) in enumerate(BUILDERS.items()):
        m = event_mesh.Mesh()
        maker(m)
        if key in EFFECTS:
            spec = {"surface": "glass" if key.startswith("breach") else "cloth", "sheer": True}
            yield MODELS[i], m.obj(MODELS[i]), _effect(EFFECTS[key]), spec
            continue
        spec = {"surface": "metal"}
        if key in ("mine_on", "bomb", "cab", "streetcar", "track"):
            spec["emission"] = 1.15
        yield MODELS[i], m.obj(MODELS[i]), event_finishes.atlas(), spec
