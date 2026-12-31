"""Miniatures for roll illustrations that don't have a unique world model.

All shapes are original. These are studio props used only for authoring the
card art, never spawned in the level or included as XModels.
"""

import math

if __package__:
    from .event_mesh import Mesh
else:
    from event_mesh import Mesh


def ring(m, center, radius, wire, tint, axis="z"):
    profile = [(radius + wire * math.cos(a), wire * math.sin(a))
               for a in (math.tau*i/12 for i in range(12))]
    m.turn(center, [*profile, profile[0]], tint, segments=48, axis=axis)


def line(m, points, gauge, color):
    for a, b in zip(points, points[1:]):
        m.rod(a, b, gauge, color)
    for p in points[1:-1]:
        m.bulb(p, gauge, gauge, color, segments=12)


def _switch(m):
    m.bevel((0, 0, 0), (7, 1, 9), .42, "paper", segments=4)
    m.bevel((0, -.6, 0), (4.8, .48, 6.4), .21, "steel")
    m.bevel((0, -.84, 0), (4.24, .32, 5.83), .14, "ink")
    m.bevel((0, -1.04, 0), (3.8, .5, 5.4), .24, "white")
    m.bevel((0, -1.45, 1.32), (3.8, .88, 2.67), .16, "white")
    m.cylinder((0, -1.9, 1.38), .5, .14, "lime", axis="y")
    for z in (-3.78, 3.78):
        m.cylinder((0, -.53, z), .24, .11, "steel", axis="y")
        m.box((0, -.59, z), (.28, .035, .055), "ink")


def _key(m):
    ring(m, (0, 0, 2), 2.25, .64, "brass", "y")
    ring(m, (0, 0, 2), 2.23, .14, "sun", "y")
    m.bevel((0, 0, -3.25), (1.47, .76, 6.4), .18, "brass")
    m.bevel((0, -.41, -3.55), (.39, .19, 5.42), .06, "sun")
    for z, w in ((-1.1, 2.08), (-3.7, 1.45), (-5.85, 1.87)):
        m.bevel((w/2, 0, z), (w, .74, .92), .14, "brass")


def _tap(m):
    m.turn((0, 0, 0), [(0, -3), (1.83, -3), (1.83, -2), (1.31, -2),
                       (1.31, 0), (1.7, 1.05), (1.31, 2), (0, 2)], "brass")
    m.cylinder((0, 0, 2.24), .49, 1.7, "steel")
    m.cylinder((0, 0, 1.78), 1.1, .76, "silver", segments=6, smooth=False)
    ring(m, (0, 0, 3.17), 2.4, .36, "red")
    for i in range(5):
        a = math.tau*i/5
        m.rod((0, 0, 3.12), (2.4*math.cos(a), 2.4*math.sin(a), 3.12), .26, "red")
    m.cylinder((0, 0, 3.4), .5, .5, "silver", segments=6, smooth=False)
    line(m, [(0, 0, .8), (2.96, 0, .8), (3.91, 0, .19), (3.91, 0, -.95)], .86, "brass")
    m.cylinder((3.91, 0, -1.15), 1.06, .6, "steel")
    m.turn((3.91, 0, -2.96), [(0, -1), (.58, -.79), (.72, -.2), (.32, .6), (0, 1.5)], "cyan")


def _umbrella(m):
    for i in range(10):
        def point(t, u):
            a = math.tau*(i+u)/10
            r = t*5.1
            return r*math.cos(a), r*math.sin(a), 4.5-2*t*t-.55*t*abs(2*u-1)
        for k in range(5):
            for j in range(4):
                a, b, c, d = point(k/5, j/4), point((k+1)/5, j/4), point((k+1)/5, (j+1)/4), point(k/5, (j+1)/4)
                m._face([a, b, c] if k == 0 else [a, b, c, d], "blue" if i % 2 else "cyan")
        line(m, [point(i/5, 0) for i in range(6)], .06, "silver")
    m.cylinder((0, 0, .83), .13, 8.2, "steel")
    line(m, [(0, 0, -.72), (0, 0, -3.5), (.24, 0, -4.07),
             (.96, 0, -4.37), (1.64, 0, -4.11), (1.97, 0, -3.4)], .29, "teak")


def _trade(m):
    for i in (-1, 1):
        start, end = (-2.3*i, 0, 1.44*i), (2.1*i, 0, 1.44*i)
        m.rod(start, end, .61, "mint" if i > 0 else "sun")
        m.turn((2.03*i, 0, 1.44*i), [(0, 0), (1.72, 0), (0, 2.1*i)],
               "foam" if i > 0 else "brass", axis="x", segments=6)
    ring(m, (0, .91, 0), 4.07, .38, "steel", "y")


def _drink(m):
    m.turn((0, 0, 0), [(0, -4.7), (2.04, -4.7), (2.3, -4.3), (2.34, -.2),
                       (2.19, .49), (.94, 1.85), (.87, 4.3), (0, 4.3)], "pine", segments=44)
    m.cylinder((0, 0, -2.18), 2.38, 3.2, "paper", segments=44)
    m.cylinder((0, 0, 4.26), 1.07, .89, "brass", segments=16, smooth=False)
    m.cylinder((0, -2.37, -2.1), 1.35, .23, "red", axis="y")
    m.bevel((0, -2.53, -2.1), (.52, .19, 1.9), .05, "white")
    m.bevel((0, -2.53, -2.1), (1.83, .19, .53), .05, "white")


def _rounds(m):
    for i in (-1, 0, 1):
        x, z = 2*i, .9*(1-abs(i))
        m.turn((x, 0, z), [(0, -3.8), (.99, -3.8), (.99, -3.45), (.78, -3.45),
                           (.78, -3.09), (.98, -3.02), (.97, 1.28), (.6, 2.02),
                           (.6, 2.77), (0, 2.77)], "brass")
        m.turn((x, 0, z), [(0, 2.7), (.56, 2.7), (.48, 3.66), (.17, 4.68),
                           (0, 4.79)], "clay")
        m.cylinder((x, 0, z+2.45), .612, .35, "red")


def _caution(m):
    m.bevel((0, 0, -3.3), (7.8, 6.72, .82), .36, "coal")
    for i, (z1, z2) in enumerate(zip((-3, -1.4, -.1, 1.34, 2.58), (-1.4, -.1, 1.34, 2.58, 4))):
        m.turn((0, 0, 0), [(0, z1), (2.31-z1*.34, z1), (2.31-z2*.34, z2), (0, z2)],
               "orange" if i % 2 == 0 else "white", segments=32)
    m.cylinder((0, 0, 4.02), .77, .09, "ink")


def _spring(m):
    for z in (-3.8, 3.8):
        m.cylinder((0, 0, z), 3, .55, "ink")
        m.cylinder((0, 0, z+.27), 2.87, .32, "sun")
    line(m, [(2.1*math.cos(i*math.pi/8), 2.1*math.sin(i*math.pi/8), 6.92*(i/72-.5))
             for i in range(73)], .34, "silver")


def _wallet(m):
    m.bevel((0, 0, 0), (9, 2.14, 6.6), .84, "walnut", segments=4)
    m.bevel((0, -1.12, 0), (8.73, .39, 6.22), .18, "teak")
    for i in range(14):
        for z in (-2.7, 2.7):
            m.bevel((-3.8+i*.56, -1.33, z), (.29, .08, .09), .03, "cream")
    m.bevel((3.4, -1.55, 0), (2.8, .5, 2.15), .2, "ink", segments=3)
    m.cylinder((3.05, -1.84, 0), .56, .3, "brass", axis="y")
    m.bevel((-1.58, -1.39, 0), (2.7, .28, .61), .1, "brass")


def _window(m):
    for i in (-1, 1):
        m.bevel((3.68*i, 0, 0), (.79, 1, 8.7), .16, "oak")
        m.bevel((0, 0, 4.17*i), (7.96, 1, .79), .16, "oak")
    for a, b, c in (
        ((-3.52, 4.1), (2.4, 4), (.71, 1.89)), ((-3.5, 4), (-3.5, -1.3), (-.71, .28)),
        ((1.83, 3.88), (3.5, 4), (3.5, .11)), ((3.52, -3.91), (3.52, -.11), (1.61, .65)),
        ((3.52, -3.85), (2.37, -1.95), (1.11, -3.85)), ((-3.51, -3.91), (-1.51, -3.91), (-3.51, 1))):
        m._face([(x, 0, z) for x,z in (a,b,c)], "ice")
        m.rod((a[0], 0, a[1]), (c[0], 0, c[1]), .08, "silver")


def _bulb(m):
    m.turn((0, 0, 0), [(0, -1.4), (1.44, -1.4), (1.71, -.3), (2.64, .8),
                       (2.96, 1.98), (2.79, 3.46), (1.8, 4.61), (.88, 4.99), (0, 5.1)],
           "navy", segments=40)
    for i in range(5):
        m.cylinder((0, 0, -1.68-i*.59), 1.6-i*.05, .5, "silver")
    m.cylinder((0, 0, -4.53), .85, .54, "coal")
    line(m, [(-1.88, -2.12, 2.38), (-.69, -2.92, 1.93), (.09, -2.86, 2.78),
             (.5, -2.89, 1.59), (1.7, -2.25, 1)], .14, "sun")


def _flake(m):
    for i in range(6):
        a = math.tau*i/6 + .2
        def polar(r, t=0):
            return (math.cos(a)*r-math.sin(a)*t, 0, math.sin(a)*r+math.cos(a)*t)
        m.rod(polar(0), polar(4.8), .34, "ice")
        for r in (1.67, 3.21):
            for sign in (-1, 1):
                m.rod(polar(r), polar(r+1.02, sign*1.17), .26, "cyan")
    ring(m, (0, 0, 0), 1.3, .25, "ice", "y")


def _float(m):
    ring(m, (0, 0, 0), 3.46, 1.01, "orange", "y")
    ring(m, (0, 0, 0), 4.98, .11, "brass", "y")
    for i in range(4):
        a = math.tau*i/4
        def local(u, v):
            return (math.cos(a)*u - math.sin(a)*v, 0, math.sin(a)*u + math.cos(a)*v)
        m.rod(local(3.28, -.85), local(3.28, .85), 1.19, "paper", segments=24)
        m.rod(local(3.28, 0), local(5.08, 0), .22, "steel")


def _compass(m):
    for r, h, y, tint in ((4.3, 1.45, 0, "brass"), (3.91, .56, -.71, "silver"),
                           (3.6, .38, -.89, "navy"), (.49, .33, -1.51, "brass")):
        m.cylinder((0, y, 0), r, h, tint, axis="y", segments=48)
    ring(m, (0, 0, 5), .81, .24, "brass", "y")
    for i in range(24):
        a = math.tau*i/24
        start = 2.7 if i%6==0 else 3
        m.rod((start*math.cos(a), -1.15, start*math.sin(a)), (3.4*math.cos(a), -1.15, 3.4*math.sin(a)), .09, "white")
    for sign in (-1, 1):
        m._face([(-.74, -1.38, .36), (.74, -1.38, -.36),
                 (1.33*sign, -1.38, 2.69*sign)], "red" if sign>0 else "paper")


def _boot(m):
    m.bevel((0, 0, -2.79), (8.84, 4.4, 1.08), .5, "ink", segments=4)
    for i in range(7):
        m.bevel((-3.66+1.19*i, 0, -3.31), (.74, 3.92, .55), .12, "coal")
    m.bevel((0, 0, -1.45), (8.52, 4.21, 2.42), 1.12, "coal", segments=4)
    m.bevel((1.97, 0, 1.16), (4.48, 4.2, 5.91), .98, "coal", segments=4)
    m.bevel((1.97, 0, 3.7), (4.56, 4.27, 1.31), .63, "ink", segments=4)
    for i in (-1, 1):
        m.bevel((1.97, 2.1*i, 2.59), (3.46, .2, .42), .09, "brass")
        m.bevel((-.22, 2.1*i, -2.17), (5.69, .17, .21), .08, "sun")
    m.bevel((-3.21, 0, -1.72), (2.18, 4.15, 2.04), .89, "steel", segments=4)
    for i in range(4):
        z = .05 + .91*i
        for j in (-1, 1):
            m.cylinder((.49, j*2.11, z), .25, .27, "brass", axis="y")
        line(m, [(.49, -2.2, z), (-.46, -1.91, z), (-.46, 1.91, z+.2), (.49, 2.2, z+.2)], .11, "cream")


def _plug(m):
    m.bevel((0, 0, -.3), (5, 3.9, 4.7), .98, "orange", segments=4)
    for x in (-1.4, 1.4):
        m.bevel((x, 0, 3.35), (.65, 1.08, 3.91), .13, "silver")
        m.cylinder((x, -.54, 4.27), .21, .08, "ink", axis="y")
    for i in range(3):
        m.cylinder((0, 0, -2.82-i*.49), 1.1-i*.17, .44, "coal")
    line(m, [(0, 0, -3.79), (-.32, 0, -4.74), (-1.16, 0, -5.22), (-2.3, 0, -5.32)], .55, "ink")


MAKERS = {
    "M01": _switch, "M02": _key, "M08": _tap, "M09": _umbrella, "M12": _trade,
    "M13": _drink, "M17": _rounds, "M19": _caution, "B01": _spring, "B03": _wallet,
    "B04": _window, "B07": _bulb, "B10": _flake, "B15": _float, "C04": _compass,
    "C11": _boot, "X01": _plug,
}


def build(key):
    m = Mesh()
    MAKERS[key](m)
    return m.obj("nb_detail_" + key.lower())


def roulette(progress):
    """Shallow walnut bowl, independently turning rotor and an ivory ball."""
    m = Mesh()
    m.turn((0, 0, 0), [(0, 0), (4.86, 0), (5.38, .92), (5.32, 1.12), (5.12, 1.24),
                       (4.93, 1.16), (4.36, .59), (0, .45)], "teak", segments=80)
    ring(m, (0, 0, 1.2), 5.14, .13, "brass")
    ring(m, (0, 0, .72), 4.38, .11, "brass")
    m.cylinder((0, 0, .6), 4.32, .25, "ink", segments=80)
    m.turn((0, 0, .77), [(0, 0), (2.97, 0), (2.85, .14), (2.38, .36), (0, .57)],
           "walnut", segments=64)
    ring(m, (0, 0, .87), 2.88, .09, "brass")
    phase = (1-(1-progress)**1.45) * 2.58

    def polar(t, radius, height):
        return radius * math.cos(t), radius * math.sin(t), height

    for i in range(25):
        t = math.tau * i / 25 + phase
        s = t + math.tau / 25
        color = "felt" if i == 0 else ("red" if i % 2 else "ink")
        m._face([polar(t, 2.96, .78), polar(t, 4.28, .78),
                 polar(s, 4.28, .78), polar(s, 2.96, .78)], color)
        m.rod(polar(t, 2.96, .81), polar(t, 4.28, .81), .045, "brass", segments=6)
    m.turn((0, 0, 1.26), [(0, 0), (1.25, 0), (1.16, .29), (.51, .59),
                          (.42, 1.31), (0, 1.36)], "brass")
    for i in range(4):
        angle = phase + math.pi*i/2
        top = polar(angle, 1.76, 2.38)
        m.rod((0, 0, 2.38), top, .13, "brass")
        m.bulb(top, .24, .26, "sun")
    m.bulb((0, 0, 2.7), .51, .46, "brass")
    # Opposite rotation. The ball descends into the pocket on the last turn.
    drop = min(1, max(0, (progress-.58)/.40))
    angle = 1.54 - 8.9*(1-(1-progress)**1.55)
    m.bulb(polar(angle, 4.66-.97*drop, 1.6-.32*drop), .51, .51, "white")
    return m.obj("nb_detail_spinner")
