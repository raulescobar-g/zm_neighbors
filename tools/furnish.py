"""Original brush furnishings. Preserve the measured anchors and leave running lanes."""

from __future__ import annotations

if __package__:
    from .level import PLAN
else:
    from level import PLAN

AMBER = (1, 0.53, 0.23)
ICE = (0.28, 0.66, 1)
RED = (1, 0.12, 0.055)
MINT = (0.25, 1, 0.67)


def rectangle(body):
    points = [p for polygon in body["polys"] for p in polygon]
    x, y = zip(*points)
    return tuple(round(v) for v in (min(x), min(y), max(x), max(y)))


def table(scene, x, y, u, v, h, surface="oak"):
    scene.add(surface, x, y, h - 4, u, v, h)
    for a in (x + 1, u - 3):
        for b in (y + 1, v - 3):
            scene.add("steel", a, b, 0, a + 2, b + 2, h - 4)


def couch(scene, x, y, u, v, facing, cover):
    # The long axis runs north/south. A recessed kick plate keeps the base legible.
    scene.add("trim", x + 2, y + 3, 0, u - 2, v - 3, 6)
    scene.add(cover, x, y, 6, u, v, 18)
    a, b = (x, x + 8) if facing == "east" else (u - 8, u)
    scene.add(cover, a, y, 18, b, v, 49)
    for p in (y, v - 6):
        scene.add(cover, x, p, 18, u, p + 6, 36)
    a, b = (a + 8, u) if facing == "east" else (x, b - 8)
    for k in range(3):
        t = y + 6 + (v - y - 12) * k / 3
        scene.add(cover, a, t, 18, b, t + (v - y - 12) / 3 - 0.5, 25)
    a, b = (a, a + 6) if facing == "east" else (b - 6, b)
    for p in (y + 10, v - 26):
        scene.add("blue" if cover == "carpet" else "plaster", a, p, 25, b, p + 15, 42)


def bed(scene, x, y, u, v, pillows_west=True):
    scene.add("trim", x + 2, y + 2, 0, u - 2, v - 2, 13)
    scene.add("oak", x, y, 13, u, v, 18)
    scene.add("plaster", x + 1, y + 1, 18, u - 1, v - 1, 27)
    a, b = (x, x + 3) if pillows_west else (u - 3, u)
    scene.add("teak", a, y, 18, b, v, 55)
    a, b = (x + 4, x + 20) if pillows_west else (u - 20, u - 4)
    for p in (y + 4, (y + v) / 2 + 2):
        scene.add("porcelain", a, p, 27, b, p + (v - y) / 2 - 6, 34)
    a, b = (x + 23, u) if pillows_west else (x, u - 23)
    scene.add("blue", a, y, 27, b, v, 32)
    scene.add("carpet", a + 8, y, 32, a + 14, v, 34)


def pot(scene, x, y, z=0, size=6):
    scene.add("tile_red", x - size, y - size, z, x + size, y + size, z + 13, "round_z")
    scene.add("beams", x - 1, y - 1, z + 13, x + 1, y + 1, z + 40, "round_z")
    for dx, dy, h in ((-3, 1, 42), (2, -4, 35), (4, 4, 28)):
        scene.add(
            "blue", x + dx - size, y + dy - size, z + h - 14, x + dx + size, y + dy + size, z + h, "round_z"
        )


def tv(scene, owner, x, y, side):
    """Large wall set, a signal trace and an equipment console."""
    scene.group = owner + "/signal"

    def panel(mat, a, b, p, q, bottom, top):
        lo, hi = sorted((x + side * a, x + side * b))
        scene.add(mat, lo, y + p, bottom, hi, y + q, top)

    panel("oak", -2, 14, -33, 33, 0, 22)
    panel("trim", 14, 15, -33, 33, 20, 24)
    for p in (-31, -10, 11):
        panel("black", 14, 14.5, p, p + 19, 4, 17)
        panel("alloy", 14.5, 15, p + 7, p + 12, 14, 15)
    panel("black", -2, 0, -32, 32, 33, 86)
    panel("screen", 0, 0.5, -30, 30, 36, 83)
    for p, q, h in (
        (-24, -13, 56),
        (-13, -10, 59),
        (-10, -7, 64),
        (-7, -4, 48),
        (-4, 2, 52),
        (2, 8, 56),
        (8, 12, 60),
        (12, 23, 56),
    ):
        panel("luminous", 0.5, 1, p, q, h, h + 2)
    panel("luminous", 0, 1, -2, 2, 54, 58)
    panel("luminous", 0, 1, 24, 27, 34, 35)
    panel("black", 3, 8, -20, 20, 22, 27)
    scene.light(x + side * 16, y, 66, ICE, 140, 4.6)


def washer(scene, x, y):
    scene.add("enamel", x, y, 0, x + 23, y + 23, 51)
    scene.add("porcelain", x + 1, y - 1, 39, x + 22, y, 49)
    scene.add("alloy", x + 3, y - 2, 6, x + 20, y, 38, "round_y")
    scene.add("black", x + 5, y - 3, 10, x + 18, y - 2, 34, "round_y")
    scene.add("luminous", x + 3, y - 2, 42, x + 10, y - 1, 45)


def vanity(scene, x, y, u, v):
    scene.add("oak", x, y, 0, u, v, 42)
    scene.add("porcelain", x - 1, y - 1, 42, u + 1, v + 1, 46)
    mx, my = (x + u) / 2, (y + v) / 2
    scene.add("alloy", mx - 7, my - 5, 46, mx + 7, my + 5, 47, "round_z")
    scene.add("steel", mx - 1, my - 8, 46, mx + 1, my - 6, 57)
    scene.add("steel", mx - 1, my - 8, 57, mx + 1, my - 2, 59)


def toilet(scene, x, y):
    scene.add("porcelain", x - 8, y - 11, 0, x + 8, y - 5, 37)
    scene.add("porcelain", x - 5, y - 5, 0, x + 5, y + 8, 15, "round_z")
    scene.add("porcelain", x - 9, y - 5, 15, x + 9, y + 13, 22, "round_z")
    scene.add("enamel", x - 7, y - 3, 22, x + 7, y + 11, 24, "round_z")


def desk(scene, x, y, u, v, facing_x=False):
    table(scene, x, y, u, v, 39, "veneer")
    mx, my = (x + u) / 2, (y + v) / 2
    scene.add("steel", mx - 2, my - 2, 39, mx + 2, my + 2, 56)
    if facing_x:
        scene.add("black", mx, my - 14, 48, mx + 3, my + 14, 74)
        scene.add("screen", mx - 1, my - 13, 50, mx, my + 13, 72)
        scene.add("alloy", x + 1, my - 10, 39, x + 6, my + 10, 41)
    else:
        scene.add("black", mx - 13, my - 1, 48, mx + 13, my + 1, 73)
        scene.add("screen", mx - 12, my - 2, 50, mx + 12, my - 1, 71)
        scene.add("alloy", mx - 9, y + 1, 39, mx + 9, y + 6, 41)


def raul(scene):
    flat = PLAN["raul"]
    pieces, fixtures = flat["pieces"], flat["fixtures"]
    scene.group = "raul/living"
    x, y, u, v = rectangle(pieces[3])
    scene.add("carpet", x, y, 0, u, v, 1)
    couch(scene, *rectangle(pieces[4]), "west", "carpet")
    x, y, u, v = rectangle(pieces[9])
    table(scene, x + 1, y + 2, u - 2, v - 2, 22)
    scene.add("black", 200, 167, 22, 211, 175, 24)
    scene.add("porcelain", 196, 181, 22, 200, 185, 27, "round_z")
    desk(scene, *rectangle(pieces[20]), facing_x=True)
    table(scene, 217, 271, 236, 290, 24, "black")
    scene.add("steel", 217, 271, 24, 221, 290, 53)
    pot(scene, 137, 122)
    scene.add("trim", 127, 222, 42, 137, 239, 46)
    scene.add("trim", 127, 222, 74, 137, 239, 78)
    tv(scene, "raul", 129, 178, 1)

    scene.group = "raul/bedroom"
    bed(scene, *rectangle(pieces[34]))
    for i in (49, 51):
        x, y, u, v = rectangle(pieces[i])
        scene.add("teak", x, y, 0, u, v, 31)
        scene.add("black", x + 5, y + 5, 31, x + 12, y + 12, 35, "round_z")
        scene.add("alloy", x + 8, y + 8, 35, x + 9, y + 9, 49)
        scene.add("luminous", x + 3, y + 3, 49, x + 14, y + 14, 60, "round_z")
    scene.add("black", 119, 36, 43, 122, 81, 84)
    scene.add("screen", 118, 37, 45, 119, 80, 82)
    # Quick Revive occupies the former wardrobe rather than a narrow aisle.
    scene.group = "raul/bathroom"
    toilet(scene, 19, 202)
    vanity(scene, *rectangle(fixtures[7]))
    scene.add("streaks", 39, 191, 53, 73, 192, 96)
    x, y, u, v = rectangle(fixtures[8])
    scene.add("porcelain", x, y, 0, u, v, 19)
    scene.add("tiles", x, y, 19, x + 2, v, 111)
    scene.add("tiles", x, v - 2, 19, u, v, 111)
    scene.add("glass", x + 2, y, 19, x + 25, y + 1, 101)
    scene.group = "raul/laundry"
    for x in (3, 29):
        washer(scene, x, 357)
    scene.add("veneer", 3, 370, 76, 59, 381, 80)
    scene.add("alloy", 91, 356, 0, 111, 376, 89, "round_z")
    scene.add("rust", 91, 356, 61, 111, 376, 66, "round_z")
    scene.group = "raul/patio"
    for x in (204, 244):
        table(scene, x - 10, 22, x + 10, 43, 23, "teak")
        scene.add("teak", x - 10, 41, 23, x + 10, 44, 43)
    scene.add("steel", 218, 9, 0, 230, 21, 22, "round_z")
    pot(scene, 224, 15, 22, 4)
    kitchen(scene, fixtures)
    garage(scene, pieces)


def kitchen(scene, fixtures):
    scene.group = "raul/kitchen"
    for i in (0, 2, 3):
        x, y, u, v = rectangle(fixtures[i])
        x = max(x, 127)
        y = max(y, 341)
        u = min(u, 171)
        v = min(v, 488)
        scene.add("teak", x, y, 0, u, v, 43)
        scene.add("porcelain", x, y, 43, u, v, 47)
        if i != 3:
            for p in (y + 4, v - 24):
                scene.add("veneer", u, p, 5, u + 1, p + 18, 40)
                scene.add("steel", u + 1, p + 5, 35, u + 2, p + 12, 37)
            scene.add("oak", x, y, 79, x + 14, v, 118)
    x, y, u, v = rectangle(fixtures[4])
    scene.add("enamel", x, y, 0, u, 489, 95)
    scene.add("black", x, y - 1, 62, u, y, 65)
    for z in (19, 70):
        scene.add("steel", x + 3, y - 2, z, x + 5, y, z + 18)
    # Pull back the island at the paid threshold for two-way foot traffic.
    x, y, u, v = rectangle(fixtures[5])
    scene.add("oak", x + 2, y + 17, 0, u - 1, v, 41)
    scene.add("porcelain", x + 1, y + 16, 41, u, v + 1, 46)
    scene.add("alloy", 201, 365, 46, 224, 385, 47)
    scene.add("steel", 211, 384, 47, 213, 386, 59)
    scene.add("steel", 211, 378, 58, 213, 386, 60)
    for y in (377, 398):
        scene.add("steel", 233, y - 6, 0, 244, y + 5, 4, "round_z")
        scene.add("steel", 237, y - 2, 4, 240, y + 1, 31, "round_z")
        scene.add("oak", 232, y - 7, 31, 245, y + 6, 34, "round_z")

    scene.group = "kitchen/signal"
    scene.add("enamel", 127, 398, 0, 151, 428, 44)
    scene.add("black", 151, 400, 5, 152, 426, 31)
    scene.add("alloy", 152, 402, 29, 154, 424, 32)
    for x in (135, 145):
        for y in (405, 420):
            scene.add("black", x - 4, y - 4, 44, x + 4, y + 4, 46, "round_z")
    scene.add("black", 127, 398, 44, 133, 428, 63)
    scene.add("luminous", 133, 406, 51, 134, 418, 59)
    for y in (401, 423):
        scene.add("steel", 133, y, 52, 135, y + 3, 58, "round_x")
    scene.light(148, 412, 64, AMBER, 125, 4.5)


def garage(scene, pieces):
    scene.group = "garage/sedan"
    # Shorten the parked car to keep co-op paths beside the power and PaP.
    cx, cy = pieces[56]["x"] - 13, pieces[56]["y"] - 3.5
    x, y = cx - 72, cy - 27
    scene.add("black", x + 6, y + 3, 8, x + 138, y + 51, 20)
    scene.add("blue", x, y, 19, x + 144, y + 54, 40)
    scene.add("enamel", x + 2, y + 1, 40, x + 142, y + 53, 44)
    scene.add("streaks", x + 28, y + 3, 44, x + 119, y + 51, 72, "cabin")
    scene.add("blue", x + 47, y + 3, 72, x + 97, y + 51, 76)
    for a in (x + 18, x + 112):
        for b in (y - 3, y + 51):
            scene.add("black", a - 8, b, 0, a + 8, b + 6, 32, "round_y")
            scene.add("alloy", a - 5, b - 1, 6, a + 5, b + 7, 26, "round_y")
    for b in (y + 1, y + 51):
        scene.add("steel", x + 70, b, 44, x + 73, b + 2, 72)
        for a in (x + 55, x + 90):
            scene.add("steel", a, b - 2, 35, a + 8, b + 4, 37)
    for b in (y + 5, y + 39):
        scene.add("luminous", x + 144, b, 30, x + 145, b + 10, 39)
        scene.add("tile_red", x - 1, b, 29, x, b + 10, 39)
    scene.add("steel", x - 2, y + 1, 16, x, y + 53, 24)
    scene.add("steel", x + 144, y + 1, 16, x + 146, y + 53, 24)
    for z in (26, 30, 34, 38):
        scene.add("black", x + 144, y + 17, z, x + 145, y + 37, z + 2)

    scene.group = "garage/workbench"
    a, b, c, d = rectangle(pieces[140])
    c -= 14
    table(scene, a + 3, b + 2, c, d, 47)
    scene.add("ribbed", a + 3, b + 2, 47, c, b + 4, 109)
    for i in range(6):
        t = a + 8 + 7 * i
        scene.add("alloy", t, b + 4, 68 + i % 3 * 6, t + 2, b + 6, 95)
        scene.add("rust", t - 1, b + 4, 64 + i % 3 * 6, t + 3, b + 6, 76 + i % 3 * 6)
    scene.add("rust", a + 8, b + 6, 47, a + 26, b + 19, 64)
    scene.add("steel", a + 8, b + 6, 59, a + 26, b + 19, 61)
    scene.add("steel", a + 3, b + 2, 110, c, b + 11, 114)
    scene.add("luminous", a + 5, b + 4, 108, c - 2, b + 9, 110)
    for x, y in ((554, 371), (316, 481)):
        for z in (0, 12, 24):
            scene.add("black", x, y - 8, z, x + 16, y + 8, z + 11, "round_z")
    scene.add("rust", 277, 469, 0, 309, 488, 70)
    for z in range(13, 67, 12):
        scene.add("alloy", 282, 467, z, 304, 469, z + 3)


def eddie(scene):
    flat = PLAN["eddie"]
    pieces = flat["pieces"]

    def footprint(name):
        piece = pieces[name]
        x, y, w, d = (piece[k] for k in ("x", "y", "w", "d"))
        if piece["rot"] % 180:
            w, d = d, w
        return round(x - w / 2), round(y - d / 2), round(x + w / 2), round(y + d / 2)

    scene.group = "eddie/living"
    x, y, u, v = footprint("rug")
    scene.add("carpet", x, y, 0, u, v, 1)
    x, y, u, v = footprint("sofa")
    couch(scene, x, y, u, v, "east", "blue")
    chaise = flat["chaise"]
    scene.add("blue", u, y, 0, x + chaise["depth"], y + chaise["width"], 25)
    # The desktop faces inwards. Its chair is tucked under it, away from
    # the balcony door and the nearest zombie riser.
    desk(scene, *footprint("desk"))
    table(scene, 42, 245, 61, 262, 21, "enamel")
    scene.add("steel", 42, 244, 21, 61, 247, 48)
    x, y, u, v = footprint("pedestal")
    scene.add("teak", x, y, 0, u, v, 38)
    scene.add("black", 70, 205, 0, 78, 213, 20, "round_z")
    pot(scene, 137, 148)
    tv(scene, "eddie", 129, pieces["media"]["y"], -1)

    scene.group = "eddie/kitchen"
    # The middle of the counter run is gone, leaving a socket for the box.
    scene.add("oak", 2, 3, 0, 25, 25, 43)
    scene.add("porcelain", 2, 3, 43, 25, 26, 46)
    scene.add("trim", 2, 3, 81, 25, 17, 124)
    x, y = flat["fixtures"][2][0]
    scene.add("teak", x, y, 0, 102, 108, 43)
    scene.add("tiles", x - 1, y - 1, 43, 103, 111, 47)
    for dx in (47, 71):
        scene.add("alloy", dx, 86, 47, dx + 17, 100, 48)
        scene.add("black", dx + 3, 89, 48, dx + 14, 97, 49)
    scene.add("steel", 66, 86, 47, 68, 88, 63)
    scene.add("steel", 64, 86, 63, 69, 94, 65)
    scene.add("enamel", 119, 3, 0, 146, 34, 98)
    scene.add("steel", 123, 34, 37, 125, 36, 88)

    scene.group = "eddie/bedroom"
    bed(scene, *footprint("bed"), pillows_west=False)
    x, y, u, v = footprint("dresser")
    scene.add("oak", x, y, 0, u, v, 46)
    for z in (6, 20, 34):
        scene.add("trim", u, y + 1, z, u + 1, v - 1, z + 11)
        scene.add("alloy", u + 1, y + 19, z + 5, u + 2, v - 19, z + 7)
    x, y, u, v = footprint("cherry")
    scene.add("teak", x, y, 0, u, v, 32)
    pot(scene, 265, 342, 32, 5)
    # Packed bags at the far end leave the bedroom/balcony cross-cut open.
    for a in (171, 189):
        scene.add("carpet", a, 353, 0, a + 15, 366, 31)
        scene.add("alloy", a + 5, 356, 31, a + 10, 360, 37)
    scene.group = "eddie/bath"
    vanity(scene, 200, 76, 218, 101)
    toilet(scene, 258, 143)
    scene.add("porcelain", 246, 50, 0, 274, 111, 18)
    scene.add("tiles", 272, 51, 18, 274, 110, 118)
    scene.add("glass", 246, 51, 18, 247, 77, 106)
    scene.add("trim", 155, 2, 38, 268, 17, 42)
    for x in (161, 198, 234):
        scene.add("beams", x, 3, 0, x + 20, 16, 31)
    scene.group = "eddie/balcony"
    scene.add("beams", 3, 299, 0, 31, 312, 31)
    scene.add("ribbed", 4, 300, 31, 30, 311, 56)
    for y in (330, 341):
        scene.add("steel", 10, y, 0, 19, y + 8, 32, "round_z")
    pot(scene, 128, 350)


def maya(scene):
    scene.group = "maya/kitchen"
    scene.add("oak", 5, 3, 0, 136, 23, 42)
    scene.add("tiles", 4, 3, 42, 137, 25, 46)
    for x in (8, 36, 64, 92):
        scene.add("veneer", x, 23, 6, x + 26, 24, 39)
        scene.add("alloy", x + 8, 24, 30, x + 18, 25, 33)
    for x in (79, 100):
        scene.add("steel", x, 12, 46, x + 15, 21, 47)
    table(scene, 45, 69, 110, 95, 44, "teak")
    pot(scene, 101, 82, 44, 5)
    scene.add("black", 46, 75, 44, 69, 89, 48)
    scene.add("screen", 48, 76, 48, 67, 85, 49)

    scene.group = "maya/living"
    couch(scene, 6, 164, 39, 233, "east", "teak")
    table(scene, 63, 176, 91, 217, 21)
    scene.add("black", 67, 179, 21, 85, 200, 22)
    scene.add("plaster", 68, 181, 22, 78, 199, 23)
    scene.add("blue", 110, 166, 0, 132, 234, 31)
    for z in (42, 69, 98):
        scene.add("trim", 115, 166, z, 132, 234, z + 4)
        for j, y in enumerate((170, 183, 204, 218)):
            scene.add("beams" if j % 2 else "veneer", 118, y, z + 4, 130, y + 9, z + 18 - j)
    for y in (166, 232):
        scene.add("steel", 115, y, 31, 132, y + 2, 113)
    scene.group = "maya/signal"
    table(scene, 14, 328, 121, 355, 42, "veneer")
    scene.add("black", 61, 337, 42, 94, 351, 69)
    scene.add("enamel", 62, 336, 44, 93, 337, 67)
    scene.add("luminous", 73, 335, 50, 85, 336, 58)
    for x in (66, 89):
        scene.add("steel", x - 2, 334, 49, x + 2, 336, 57, "round_y")
    for x in (64, 90):
        scene.add("alloy", x, 348, 69, x + 1, 349, 104, "round_z")
    for x in (24, 101):
        scene.add("teak", x, 331, 42, x + 14, 353, 76)
        for z in (46, 63):
            scene.add("black", x + 2, 330, z, x + 12, 331, z + 11, "round_y")
    scene.add("black", 39, 333, 42, 56, 351, 60)
    for z in range(46, 59, 4):
        scene.add("luminous", 41, 332, z, 53, 333, z + 1)
    scene.light(74, 318, 65, MINT, 155, 5)
    scene.group = "maya/bed"
    bed(scene, 196, 33, 271, 99, False)
    # Leave a continuous aisle around the foot of the bed.
    scene.add("oak", 155, 4, 0, 170, 37, 59)
    for z in (6, 23, 40):
        scene.add("teak", 170, 6, z, 171, 35, z + 15)
        scene.add("alloy", 171, 16, z + 8, 172, 25, z + 10)
    pot(scene, 257, 119)
    scene.group = "maya/bath"
    toilet(scene, 260, 168)
    vanity(scene, 238, 213, 272, 238)
    scene.add("glass", 241, 240, 56, 271, 241, 101)
    scene.group = "maya/propagation bench"
    table(scene, 150, 328, 214, 353, 44, "oak")
    for i in range(4):
        pot(scene, 159 + i * 15, 338, 44, 5)
    for x in (153, 209):
        scene.add("steel", x, 347, 44, x + 2, 349, 103)
    scene.add("steel", 150, 333, 103, 214, 350, 107)
    scene.add("luminous", 154, 335, 100, 209, 341, 103)
    pot(scene, 158, 262)
    pot(scene, 261, 352, 0, 8)


def luis(scene):
    scene.group = "luis/living"
    couch(scene, 119, 128, 152, 211, "east", "carpet")
    table(scene, 183, 151, 211, 193, 22, "teak")
    scene.add("black", 187, 156, 22, 204, 172, 24)
    scene.add("beams", 135, 4, 0, 149, 14, 24)
    # A damaged hi-fi beneath the boarded front windows.
    scene.add("oak", 243, 123, 0, 267, 194, 32)
    for y in (128, 168):
        scene.add("black", 244, y, 32, 264, y + 19, 50)
        scene.add("alloy", 242, y + 3, 35, 244, y + 16, 48, "round_x")
    scene.group = "luis/kitchen"
    scene.add("teak", 241, 4, 0, 267, 111, 42)
    scene.add("tiles", 239, 4, 42, 267, 111, 46)
    scene.add("porcelain", 248, 66, 46, 262, 93, 48)
    for p in (20, 42):
        scene.add("black", 244, p, 46, 259, p + 12, 48, "round_z")
    for y in (7, 39, 71):
        scene.add("teak", 251, y, 80, 268, y + 30, 120)
        scene.add("alloy", 250, y + 5, 84, 251, y + 9, 94)
    table(scene, 154, 50, 199, 77, 41, "oak")
    scene.add("black", 169, 56, 41, 184, 70, 43)
    scene.add("screen", 169, 68, 43, 184, 71, 57)

    scene.group = "luis/bed"
    bed(scene, 5, 28, 77, 86)
    scene.add("trim", 6, 111, 0, 35, 130, 48)
    scene.group = "luis/bath"
    scene.add("tiles", 4, 150, 0, 29, 233, 19)
    scene.add("glass", 29, 154, 19, 30, 184, 102)
    toilet(scene, 90, 156)
    vanity(scene, 76, 214, 101, 236)
    scene.group = "luis/booth"
    desk(scene, 8, 306, 33, 337, True)
    for x in (6, 33, 60, 87):
        scene.add("carpet", x, 345, 43, x + 22, 348, 118)
    scene.add("steel", 58, 259, 0, 71, 272, 4, "round_z")
    scene.add("black", 64, 265, 4, 65, 266, 83, "round_z")
    scene.add("alloy", 61, 263, 83, 68, 268, 93, "round_z")

    scene.group = "luis/studio"
    table(scene, 238, 259, 260, 339, 40, "black")
    for i in range(24):
        y = 263 + i * 3
        scene.add("porcelain", 238, y, 40, 254, y + 2.5, 43)
        if i % 7 not in (2, 6):
            scene.add("black", 246, y + 2, 43, 254, y + 3.5, 46)
    for x in (125, 154, 183, 212):
        scene.add("carpet", x, 346, 67, x + 23, 348, 116)
    scene.group = "luis/signal"
    scene.add("black", 148, 322, 0, 208, 345, 62)
    scene.add("ribbed", 151, 321, 4, 205, 322, 39)
    scene.add("luminous", 174, 320, 43, 182, 322, 50)
    for x in (154, 162, 193, 200):
        scene.add("alloy", x - 2, 319, 44, x + 2, 322, 52, "round_y")
    for x in (159, 192):
        scene.add("steel", x - 5, 329, 62, x + 5, 340, 74)
    scene.light(179, 304, 64, RED, 150, 4.5)
