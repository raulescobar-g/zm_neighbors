"""Original black Labrador for Neighbors. Build the mesh, rig and textures in memory.

The dog faces -Y in the bind pose. Joint names are the public animation interface
of the local dog actor. No stock mesh, animation, weight map or texture is read.
"""

from __future__ import annotations

import math
import random
import struct
from dataclasses import dataclass, field

MODEL = "nb_malik"
COAT = "nb_malik_coat"
TRIM = "nb_malik_detail"
NORMAL = "nb_malik_fur_n"

# Each tile in the small detail atlas is sampled well inside its edge.
COLORS = {
    "ear": (27, 30, 35),
    "lip": (19, 18, 21),
    "nose": (36, 35, 38),
    "black": (8, 7, 8),
    "eye": (94, 57, 23),
    "honey": (133, 82, 30),
    "glint": (233, 238, 240),
    "mouth": (51, 22, 27),
    "tongue": (182, 83, 91),
    "nail": (53, 48, 44),
    "collar": (230, 72, 23),
    "piping": (255, 151, 56),
    "brass": (210, 151, 61),
    "buckle": (70, 43, 20),
    "tooth": (211, 196, 164),
    "crease": (111, 44, 52),
}


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def unit(v):
    return mul(v, 1 / math.hypot(*v))


def rig():
    """A compact authoring rig. Roll the limb axes in opposite pairs."""
    joints = {}

    def joint(name, parent, pivot, tilt=0, roll=1, mirror=1):
        if name == "tag_origin":
            axes = ((0, -1, 0), (1, 0, 0), (0, 0, 1))
        else:
            c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
            a, b = (0, mirror*c, mirror*s), (0, -mirror*roll*s, mirror*roll*c)
            axes = (a, b, cross(a, b))
        joints[name] = (parent, pivot, axes)

    joint("tag_origin", None, (0, 0, 0))
    joint("j_mainroot", "tag_origin", (0, 7.5, 32.5), 0, -1)
    joint("j_pelvis", "j_mainroot", (0, 7.5, 32.5), 178, -1)
    joint("j_spine1", "j_mainroot", (0, 7.5, 32.5), 180)
    joint("j_spine2", "j_spine1", (0, 0, 32.5), 180, -1)
    joint("j_spine3", "j_spine2", (0, -7.5, 32.5), 172, -1)
    joint("j_spine4", "j_spine3", (0, -13.5, 33.5), 170, -1)
    joint("j_neck", "j_spine4", (0, -16.5, 38.5), 140, -1)
    joint("j_neck_end", "j_neck", (0, -20, 44), 132, -1)
    joint("j_head", "j_neck_end", (0, -24.5, 51), 120, -1)
    joint("j_jaw", "j_head", (0, -27.5, 48.3), 207)
    joint("j_helmet", "j_head", (0, -27.5, 56), 180)
    joint("j_nose", "j_head", (0, -36, 49))
    joint("tag_eye", "j_head", (0, -32.5, 52.6), 180, -1)
    joint("tag_mouth_fx", "j_head", (0, -34, 47.5), 202)
    joint("j_tail_base", "j_pelvis", (0, 19.5, 36), -23)
    joint("j_tail0", "j_tail_base", (0, 26, 31), -60)
    joint("j_tail1", "j_tail0", (0, 29.7, 23), -76)
    joint("j_tail2", "j_tail1", (0, 31.5, 15.5), -72)
    joint("j_tail3", "j_tail2", (0, 34, 8.5), -55)
    for side, sign in (("le", 1), ("ri", -1)):
        def limb(name, parent, x, y, z, angle, side=side, sign=sign):
            if parent not in ("j_pelvis", "j_spine4", "j_head"):
                parent += "_" + side
            joint(name + "_" + side, parent, (x*sign, y, z), angle, 1, sign)

        limb("j_hip_base", "j_pelvis", 4.8, 13, 38.5, -36)
        limb("j_hip", "j_hip_base", 5.9, 16.5, 32.5, -112)
        limb("j_knee", "j_hip", 6, 14.5, 21, -60)
        limb("j_ankle", "j_knee", 6.2, 20, 10.5, -102)
        limb("j_ball", "j_ankle", 6, 18, 2.1, 180)
        limb("j_toe", "j_ball", 6, 14.5, 1.2, 180)
        limb("j_shoulder_base", "j_spine4", 4.8, -14.5, 40, -99)
        limb("j_shoulder", "j_shoulder_base", 6.1, -18.5, 32, -69)
        limb("j_elbow", "j_shoulder", 7.1, -14.7, 21.2, -95)
        limb("j_wrist", "j_elbow", 7.5, -16.3, 7, -105)
        limb("j_palm", "j_wrist", 7.7, -17.5, 2.1, 176)
        limb("j_palm_end", "j_palm", 7.7, -21, 1.2, 180)
        limb("j_eyeball", "j_head", 2.9, -32, 52.6, 180)
    return joints


def mix(a, b, t):
    weights = {}
    for spec, part in ((a, 1-t), (b, t)):
        channels = {spec: 1} if isinstance(spec, str) else spec
        for name, value in channels.items():
            weights[name] = weights.get(name, 0) + part * value
    return {name: w for name, w in weights.items() if w > 0.00001}


def curve(values, index, t):
    """Cubic interpolation of section centers and radii."""
    a, b = values[max(0, index-1)], values[index]
    c, d = values[index+1], values[min(index+2, len(values)-1)]
    return tuple(
        y + t*0.5*(z-x + t*(2*x-5*y+4*z-w + t*(3*(y-z)+w-x)))
        for x, y, z, w in zip(a, b, c, d, strict=True)
    )


@dataclass
class Lab:
    positions: list = field(default_factory=list)
    weights: list = field(default_factory=list)
    normals: list = field(default_factory=list)
    uv: list = field(default_factory=list)
    faces: list = field(default_factory=list)

    def vertex(self, xyz, normal, weights, color, u, v):
        if color != "fur":
            tile = list(COLORS).index(color)
            u, v = ((tile % 4 + .25 + .5*u) / 4, (tile // 4 + .25 + .5*v) / 4)
        self.positions.append(xyz)
        self.normals.append(normal)
        self.uv.append((u, v))
        self.weights.append(mix(weights, weights, 0))
        return len(self.positions)-1

    def face_uv(self, slot, ids):
        """Unwrap cylindrical seams per corner while sharing the skinned vertices."""
        coords = [self.uv[i] for i in ids]
        # Work in local [0, 1] coordinates on both full wraps and atlas
        # patches. A seam triangle must never interpolate across a tile.
        if slot:
            left, top = ((int(v*4)+.25)/4 for v in coords[0])
            coords = [((u-left)*8, (v-top)*8) for u, v in coords]
        ring = [u for u, v in coords if 0 < v < 1]
        if max(ring) - min(ring) > .5:
            coords = [(1 if u == 0 else u, v) for u, v in coords]
        if len(ring) == 2:
            # Each triangle approaching a pole has its own tip coordinate.
            center = sum(u for u, v in coords if 0 < v < 1) * .5
            coords = [(center if v in (0, 1) else u, v) for u, v in coords]
        if slot:
            return [(left+u/8, top+v/8) for u, v in coords]
        return coords

    def loft(self, color, rings, *, n=18, steps=2, upright=False, yaw=0, shape=None):
        """Skin closed rings along a centerline. No coincident pole triangles.

        A section describes (x, y, z, width, depth, slope, weights). For a
        horizontal sweep slope tips the section around its local X axis.
        Yaw rotates the section about Z for eyes, paws and folded ears.
        """
        radii = [r[:-1] for r in rings]
        rows = []
        for i in range(len(rings)-1):
            for j in range(steps):
                t = j / steps
                rows.append((*curve(radii, i, t), mix(rings[i][-1], rings[i+1][-1], t)))
        rows.append(rings[-1])
        circles = []
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for x, y, z, a, b, slope, _ in rows:
            tilt = math.radians(slope)
            d, h = (b, 0) if upright else (b*math.sin(tilt), b*math.cos(tilt))
            u = c*a, s*a, 0
            v = -s*d, c*d, h
            circle = []
            for j in range(n):
                phase = math.tau*j/n
                point = add((x, y, z), add(mul(u, math.cos(phase)), mul(v, math.sin(phase))))
                circle.append(shape(*point) if shape else point)
            circles.append(circle)

        def face(a, b, c):
            self.faces.append((0 if color == "fur" else 1, a, b, c))

        prev = []
        for i, points in enumerate(circles):
            here = []
            pole = i in (0, len(rows)-1)
            for j in range(1 if pole else n):
                if pole:
                    # Follow the centerline at a tapered or angled tip. A
                    # plane normal can point behind the outer eyelid faces.
                    adjacent = circles[1 if i == 0 else -2]
                    center = tuple(sum(axis)/n for axis in zip(*adjacent, strict=True))
                    tangent = sub(points[j], center)
                    if math.hypot(*tangent) < 1e-6:
                        # Flat collar caps share the center of their rim.
                        u = sub(adjacent[0], center)
                        v = sub(adjacent[n//4], center)
                        tangent = cross(v, u) if i == 0 else cross(u, v)
                    normal = unit(tangent)
                else:
                    around = sub(points[(j+1) % n], points[j-1])
                    along = sub(circles[i+1][j], circles[i-1][j])
                    normal = unit(cross(around, along))
                here.append(self.vertex(points[j], normal, rows[i][-1], color, j/n, i/(len(rows)-1)))
            if prev:
                for j in range(n):
                    k = (j+1) % n
                    if len(prev) == 1:
                        face(prev[0], here[k], here[j])
                    elif pole:
                        face(prev[j], prev[k], here[0])
                    else:
                        face(prev[j], prev[k], here[k])
                        face(prev[j], here[k], here[j])
            prev = here

    def oval(self, color, bone, at, extent, yaw=0, n=14):
        x, y, z = at
        w, d, h = extent
        rings = []
        for i in range(n//2+1):
            theta = math.pi * i / (n//2)
            r = math.sin(theta)
            rings.append((x, y, z-h*math.cos(theta), w*r, d*r, 0, bone))
        self.loft(color, rings, upright=True, steps=1, yaw=yaw, n=n)


def _sculpt(x, y, z):
    """Blend the brows, cheeks and jowls into the continuous head surface."""
    if y > -23 or z < 41:
        return x, y, z

    # Sculpt in the same local frame as the eyes. The ridge above each
    # eye shades its upper lid and tapers back towards the edge of the skull.
    u, v = abs(x) - 3.16, y + 32.37
    a = math.radians(36)
    c, s = math.cos(a), math.sin(a)
    across = c*u + s*v
    depth = s*u - c*v
    up = z - 52.51 - 0.06*across
    brow = math.exp(-((across+.1)/1.82)**2 - ((up-.91)/.92)**2)
    socket = math.exp(-(across/1.1)**2 - (up/.52)**2)
    cheek = math.exp(-((across-1.17)/2.16)**2 - ((up+2.52)/1.83)**2)
    offset = (.92*brow - .21*socket + .47*cheek)*math.exp(-(depth/2.8)**2)
    x += x/math.hypot(x, .5) * s * offset
    y -= c * offset

    # The two whisker pads meet at a shallow groove under the nose.
    front = math.exp(-((y+34.94)/2.14)**2)
    roll = math.exp(-((abs(x)-1.91)/1.33)**2 - ((z-47.46)/1.86)**2)
    x += .22*x*front*math.exp(-((z-48.04)/1.54)**2)
    y -= .48*roll*math.exp(-((y+36.8)/1.6)**2)
    z -= 1.12*roll*front
    return x, y, z


def body(dog):
    hip, back, rib, chest = "j_pelvis", "j_spine2", "j_spine3", "j_spine4"
    neck, nape, head = "j_neck", "j_neck_end", "j_head"
    # Tucked waist, deep chest and a continuous sweep up the neck to the skull.
    dog.loft("fur", [
        (0, 23.2, 32.8, 0, 0, 0, hip),
        (0, 22.2, 32.8, 4.2, 4.4, 0, hip),
        (0, 18, 32.2, 7.65, 7.6, 0, hip),
        (0, 13, 32.4, 8.0, 8.4, 1, hip),
        (0, 7, 32.3, 7.8, 8.25, 2, mix(hip, "j_spine1", .57)),
        (0, 1, 31.2, 8.15, 9.2, 3, back),
        (0, -6, 30.4, 9.05, 10.35, 6, rib),
        (0, -12.5, 30.2, 9.1, 11.1, 15, chest),
        (0, -16, 30.7, 8.35, 10.7, 35, chest),
        (0, -17.9, 33.1, 7.45, 9.3, 59, mix(chest, neck, .28)),
        (0, -18.7, 37.5, 6.75, 7.75, 65, neck),
        (0, -20.2, 41.3, 6.1, 6.65, 57, mix(neck, nape, .58)),
        (0, -22.5, 45.7, 5.35, 5.9, 48, nape),
        (0, -25.2, 49.1, 5.6, 5.7, 34, head),
        (0, -27, 50.5, 6.22, 5.75, 16, head),
        (0, -29.4, 50.9, 5.91, 5.35, 0, head),
        (0, -31.5, 50.3, 4.75, 4.35, -8, head),
        (0, -33.2, 49.65, 3.58, 2.65, -10, head),
        (0, -35.8, 49.25, 3.16, 2.18, -9, head),
        (0, -37.15, 48.9, 2.1, 1.77, -8, head),
        (0, -37.85, 49, 0, 0, 0, head),
    ], n=56, steps=4, shape=_sculpt)
    # The Lab's thick, tapering otter tail has four independent bends.
    dog.loft("fur", [
        (0, 16.7, 36, 0, 0, 180, hip),
        (0, 19.8, 36.4, 2.85, 2.75, 196, "j_tail_base"),
        (0, 23, 34.7, 2.47, 2.53, 210, "j_tail_base"),
        (0, 26.4, 31, 2.17, 2.22, 232, "j_tail0"),
        (.4, 29.7, 23, 1.87, 1.87, 251, "j_tail1"),
        (1.5, 31.5, 15.5, 1.5, 1.45, 251, "j_tail2"),
        (2.6, 34.5, 9.7, 1.18, 1.14, 229, "j_tail3"),
        (3.2, 36.7, 8, .81, .79, 208, "j_tail3"),
        (3.45, 38, 7.8, 0, 0, 194, "j_tail3"),
    ], n=16, steps=3)


def legs(dog, side, sign):
    def joint(part):
        return "j_" + part + "_" + side

    hip, knee, ankle, foot = map(joint, ("hip", "knee", "ankle", "ball"))
    shoulder, elbow, wrist, paw = map(joint, ("shoulder", "elbow", "wrist", "palm"))
    for profile in (
        [
            (6, 18, .8, 0, 0, foot),
            (6, 18.2, 2, 1.55, 1.82, foot),
            (6, 18.7, 4.5, 1.36, 1.45, ankle),
            (6, 20, 9.3, 1.43, 1.89, ankle),
            (6, 20.25, 11, 1.63, 2.01, mix(ankle, knee, .48)),
            (6, 18.9, 14.1, 1.99, 2.32, knee),
            (6, 15.25, 20.8, 2.73, 3.38, mix(knee, hip, .54)),
            (5.9, 15.1, 24.7, 3.39, 5.1, hip),
            (5.4, 16.25, 29.8, 3.89, 6.21, mix(hip, "j_pelvis", .24)),
            (4.9, 16.65, 34.4, 3.75, 5.45, mix(hip, "j_pelvis", .58)),
            (4.6, 16.35, 37.4, 2.83, 3.7, "j_pelvis"),
            (4.15, 16, 39.4, 0, 0, "j_pelvis"),
        ],
        [
            (7.7, -17.5, .8, 0, 0, paw),
            (7.7, -17.4, 2.2, 1.69, 2.06, paw),
            (7.6, -16.7, 4, 1.57, 1.61, wrist),
            (7.5, -16.35, 6.5, 1.63, 1.97, mix(wrist, elbow, .35)),
            (7.43, -16.3, 9.1, 1.68, 1.8, elbow),
            (7.32, -15.95, 14.6, 2, 2.26, elbow),
            (7, -15.3, 19.3, 2.3, 2.91, elbow),
            (6.7, -14.95, 21.6, 2.53, 3.49, mix(elbow, shoulder, .58)),
            (6.3, -16.1, 26.2, 3.18, 4.49, shoulder),
            (5.6, -17.6, 31, 3.58, 4.78, mix(shoulder, "j_spine4", .24)),
            (5.1, -16.5, 36, 3.1, 4.5, mix(shoulder, "j_spine4", .67)),
            (4.1, -15.6, 39.5, 0, 0, "j_spine4"),
        ],
    ):
        dog.loft("fur", [(sign*x, y, z, a, b, 0, w) for x, y, z, a, b, w in profile], upright=True)
    for x, y, bone in ((6, 18, foot), (7.7, -17.5, paw)):
        dog.oval("fur", bone, (sign*x, y-.9, 1.68), (2.21, 2.94, 1.6), n=18)
        for dx in (-1.59, -.54, .54, 1.59):
            toe = y - 3.06 + .48*abs(dx)
            dog.oval("fur", bone, (sign*x+dx, toe, 1.16), (.8, 1.48, 1.08), yaw=dx*7, n=10)
            dog.oval("nail", bone, (sign*x+dx, toe-1.27, .77), (.32, .54, .46), yaw=dx*7, n=8)


def eye(dog, s):
    # Tilt the almond and its lids around the side of the skull. Keep the
    # iris recessed in the brow when the animated head is seen in profile.
    head = "j_head"
    yaw = 36*s
    rad = math.radians(yaw)

    def local(x, depth, height):
        forward = math.sin(rad), -math.cos(rad), 0
        across = math.cos(rad)*s, math.sin(rad)*s, 0
        base = (s*3.16, -32.37, 52.51+height+.06*x)
        return add(add(base, mul(forward, depth)), mul(across, x))

    def oval(color, at, extent, n=18):
        dog.oval(color, head, local(*at), extent, yaw=yaw, n=n)

    oval("lip", (0, .12, 0), (1.13, .44, .64))
    oval("eye", (-.06, .37, 0), (.76, .30, .62))
    oval("honey", (-.07, .52, -.21), (.5, .15, .32))
    oval("black", (-.15, .57, .025), (.51, .16, .49))
    oval("glint", (-.15-.16*s, .705, .19), (.098, .063, .098), 12)
    # A swept arc along each lid softens the edge of the iris.
    for lid in (1, -1):
        rings = []
        for i in range(11):
            phase = math.pi * i/10
            width = math.sin(phase)
            x = lid*math.cos(phase)
            h = lid*(.595 if lid == 1 else .5)*width
            here = local(x, .38+.16*width*width, h)
            tilt = math.degrees(math.atan2(lid*.56*math.cos(phase), width))
            rings.append((*here, .127*width, .127*width, tilt, head))
        # Sweep along local X, with the rings perpendicular to the eyelid.
        dog.loft("lip", rings, n=12, steps=1, yaw=yaw-90*lid*s)


def _nose(x, y, z):
    # Recess the nostrils and leave the narrow ridge of the philtrum.
    if y > -38:
        return x, y, z
    groove = ((abs(x) - 1.14)/.53)**2 + ((z - 49.76)/.39)**2
    dent = .51*math.exp(-groove) + .09*math.exp(-(x/.13)**2 - ((z-49.1)/.59)**2)
    return x - x*.16*dent, y + dent, z


def _tongue(x, y, z):
    # A broad rounded tip with a shallow central crease.
    fold = math.exp(-((x-.18)/.20)**2) * .12
    return x, y + fold*max(0, min(1, -y-37)), z - fold


def face(dog):
    head, jaw = "j_head", "j_jaw"
    dog.oval("mouth", head, (0, -32.25, 46.89), (2.93, 4.77, 1.36), n=22)
    dog.loft("fur", [
        (0, -25.5, 47, 0, 0, 0, head),
        (0, -28, 46.55, 3.85, 2.27, 0, mix(head, jaw, .66)),
        (0, -31.9, 45.21, 2.85, 1.47, -10, jaw),
        (0, -34.7, 44.7, 2.45, 1.24, -10, jaw),
        (0, -36, 44.68, 1.8, 1, 0, jaw),
        (0, -36.76, 44.9, 0, 0, 0, jaw),
    ], n=20)
    dog.oval("lip", jaw, (0, -33.5, 45.4), (2.79, 3.34, .83), n=18)
    dog.loft("tongue", [
        (0, -30, 46.4, 0, 0, 0, jaw),
        (0, -33.3, 46.14, 1.68, .66, 0, jaw),
        (0, -35.85, 45.93, 1.73, .54, -3, jaw),
        (.15, -37.4, 45.68, 1.45, .43, -23, jaw),
        (.27, -38.16, 44.97, 1.21, .37, -60, jaw),
        (.31, -38.31, 44.38, .74, .26, -78, jaw),
        (.32, -38.37, 44.16, 0, 0, -89, jaw),
    ], n=24, steps=3, shape=_tongue)
    dog.loft("nose", [
        (0, -37.51, 48.33, 0, 0, 0, head),
        (0, -37.59, 48.55, .85, .9, 0, head),
        (0, -37.62, 49.17, 1.81, 1.46, 0, head),
        (0, -37.64, 50.01, 2.18, 1.48, 0, head),
        (0, -37.55, 50.64, 2.03, 1.2, 0, head),
        (0, -37.38, 50.95, 1.5, .79, 0, head),
        (0, -37.21, 51.09, 0, 0, 0, head),
    ], upright=True, n=48, steps=4, shape=_nose)
    for s in (-1, 1):
        # Wide, tapered drop ears with a fold along the cheek.
        dog.loft("fur", [
            (s*6.02, -30.2, 44.86, 0, 0, 0, head),
            (s*6.42, -29.6, 45.56, .69, 1.81, 0, head),
            (s*6.83, -28.78, 47.94, .99, 3.16, 0, head),
            (s*6.92, -27.35, 51.7, 1.14, 3.12, 0, head),
            (s*6.33, -26.7, 53.77, 1.28, 2.85, 0, head),
            (s*5.18, -26.85, 54.72, 1.55, 2.3, 0, head),
            (s*4.54, -27.1, 55.36, 0, 0, 0, head),
        ], n=20, steps=3, upright=True, yaw=12*s)
        dog.oval("lip", head, (s*2.68, -33.72, 46.88), (.61, 2.91, .47), yaw=-11*s, n=14)
        dog.oval("tooth", head, (s*2.39, -35.23, 46.53), (.32, .51, .75), n=14)
        dog.oval("black", head, (s*1.11, -38.48, 49.76), (.6, .15, .34), yaw=26*s, n=16)
        eye(dog, s)


def collar(dog):
    bone = mix("j_neck", "j_neck_end", .8)

    def band(color, mid, width, depth):
        def section(pos, a, b):
            return (0, -20.35-.49*pos, 41.67+.87*pos, a, b, 60, bone)
        a, b = 6.53+depth, 7.22+depth
        low, high = mid-width, mid+width
        dog.loft(color, [
            section(low, 0, 0), section(low, a-.14, b-.14),
            section(low+.08, a, b), section(high-.08, a, b),
            section(high, a-.14, b-.14), section(high, 0, 0),
        ], n=32, steps=1)

    band("collar", 0, 1.27, 0)
    band("piping", -.92, .13, .05)
    band("piping", .92, .13, .05)
    dog.oval("brass", bone, (0, -26.86, 37.42), (.56, .45, 1.22))
    dog.oval("brass", bone, (0, -27.22, 35.7), (1.66, .39, 1.66), n=24)
    # Raised M on the front of the disc.
    for s in (-1, 1):
        dog.oval("buckle", bone, (s*.72, -27.56, 35.7), (.17, .105, .9), n=10)
        dog.loft("buckle", [
            (0, -27.63, 35.39, 0, 0, 0, bone),
            (s*.08, -27.63, 35.52, .18, .09, 0, bone),
            (s*.63, -27.56, 36.36, .19, .09, 0, bone),
            (s*.72, -27.56, 36.52, 0, 0, 0, bone),
        ], n=8, steps=1, upright=True)


def mesh():
    dog = Lab()
    body(dog)
    legs(dog, "le", 1)
    legs(dog, "ri", -1)
    face(dog)
    collar(dog)
    return dog


def _rgb_tiff(width, pixels):
    """Little-endian single-strip RGB for the local image converter."""
    assert len(pixels) == width*width*3
    bits = 8 + 2 + 10*12 + 4
    blob = bytearray(struct.pack("<2sHIH", b"II", 42, 8, 10))
    for tag, fmt, n, value in [
        (256, 4, 1, width), (257, 4, 1, width), (258, 3, 3, bits), (259, 3, 1, 1),
        (262, 3, 1, 2), (273, 4, 1, bits+6), (277, 3, 1, 3), (278, 4, 1, width),
        (279, 4, 1, len(pixels)), (284, 3, 1, 1),
    ]:
        blob.extend(struct.pack("<HHII", tag, fmt, n, value))
    blob.extend(struct.pack("<I3H", 0, 8, 8, 8))
    return bytes(blob + pixels)


def _detail_map():
    """Paint the 16 atlas patches with a wrap and a quarter-tile gutter."""
    rng = random.Random(506)
    names = tuple(COLORS)
    pixels = bytearray()
    for y in range(512):
        v = min(1, max(0, (y % 128 - 31.5) / 64))
        for x in range(512):
            patch = names[(y//128)*4 + x//128]
            rgb = COLORS[patch]
            u = ((x % 128 - 31.5) / 64) % 1
            if patch == "collar":
                # Raised cross-weave and two rows of dark edge stitches.
                rib = (x + y % 2) % 3
                tint = (rib - 1)*7 + rng.randrange(-4, 5)
                if abs(abs(v - .5) - .16) < .026 and u*32 % 1 < .70:
                    tint -= 32
            elif patch == "nose":
                tint = rng.randrange(-9, 9) - (13 if rng.randrange(5) == 0 else 0)
            elif patch in ("eye", "honey"):
                tint = 13*math.sin(u*math.tau*9 + v*14) + rng.randrange(-6, 7)
            elif patch == "tongue":
                tint = 18*v - 10 + rng.randrange(-5, 6)
                if abs(u - .25) < .015:
                    tint -= 26
            else:
                pixels.extend(rgb)
                continue
            pixels.extend(min(255, max(0, int(c + tint))) for c in rgb)
    return _rgb_tiff(512, pixels)


def textures():
    atlas = _detail_map()
    # Short directional undercoat with a subtler second layer of guard hairs.
    rng = random.Random(626)
    size = 256
    heights = [rng.randrange(0, 11) for _ in range(size*size)]
    for _ in range(16000):
        x, y = rng.randrange(size), rng.randrange(size)
        length = rng.randrange(4, 16)
        intensity = rng.randrange(-8, 14)
        lean = rng.uniform(-.22, .22)
        for k in range(length):
            at = ((y+k) % size)*size + round(x + k*lean) % size
            heights[at] += round(intensity*(length-k)/length)
    coat, normal = bytearray(), bytearray()
    for i, v in enumerate(heights):
        v = min(39, max(-14, v))
        coat.extend((23+v, 24+v, 26+v))
        dx = max(-34, min(34, heights[i-1 if i % size else i+size-1] - heights[i]))
        dy = max(-24, min(24, heights[i-size] - heights[i]))
        normal.extend((128+dx, 128+dy, 255-round((dx*dx+dy*dy)/255)))
    return {COAT: _rgb_tiff(size, coat), NORMAL: _rgb_tiff(size, normal), TRIM: atlas}
