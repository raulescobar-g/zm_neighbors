"""New neighbors, shared galleries, stairs and the outer shell of the complex."""

from __future__ import annotations

if __package__:
    from .level import STOREY
else:
    from level import STOREY

# Each segment records endpoints and clear apertures in local plan space.
# The two new apartments share the structural grid with the measured homes.
MAYA = [
    (0, 0, 275.5, 0, [(18, 60, "window"), (178, 243, "window")]),
    (275.5, 0, 275.5, 371.25, [(269, 339, "window")]),
    (141.5, 371.25, 275.5, 371.25, []),
    (141.5, 358, 141.5, 371.25, []),
    (0, 358, 141.5, 358, []),
    (0, 0, 0, 358, [(113, 153, "gate"), (263, 305, "window")]),
    (151, 0, 151, 147, [(72, 112, "door")]),
    (151, 147, 275.5, 147, [(206, 240, "door")]),
    (187, 147, 187, 245, [(188, 222, "door")]),
    (145, 245, 275.5, 245, [(194, 234, "door")]),
    (145, 245, 145, 358, [(271, 322, "door")]),
    (0, 245, 145, 245, [(39, 97, "door")]),
]
LUIS = [
    (0, 0, 270.5, 0, [(18, 77, "window"), (162, 206, "gate")]),
    (270.5, 0, 270.5, 350, [(124, 200, "window")]),
    (0, 350, 270.5, 350, [(33, 84, "window")]),
    (0, 0, 0, 350, [(47, 99, "window")]),
    (106, 0, 106, 241, [(67, 107, "door"), (169, 206, "door")]),
    (0, 141, 106, 141, [(44, 77, "door")]),
    (0, 241, 270.5, 241, [(49, 90, "door"), (145, 213, "door")]),
    (112, 241, 112, 350, [(272, 318, "door")]),
]


def new_home(level, owner):
    upper = owner == "luis"
    height = 136 if upper else 128
    level.group = owner + "/shell"
    if upper:
        level.add("wood", 0, 0, -12, 270.5, 350, 0)
        level.add("cement", 0, 0, height, 270.5, 350, height + 12)
    else:
        for a, b, c, d in [(0, 0, 275.5, 358), (141.5, 358, 275.5, 371.25)]:
            level.add("teak", a, b, -12, c, d, 0)
            level.add("cement", a, b, height, c, d, height + 12)
    for i, segment in enumerate(LUIS if upper else MAYA):
        _new_wall(level, owner, height, upper, i, segment)


def _new_wall(level, owner, height, upper, i, segment):
    x, y, u, v, openings = segment
    level.group = f"{owner}/wall {i}"
    horizontal = y == v
    outer = i < (4 if upper else 6)
    low, high, center = (x, u, y) if horizontal else (y, v, x)
    if outer:
        center += -3 if center == 0 else 3
    half = 3 if outer else 2
    top = height + 12 if outer else height
    finish = ("brick" if upper else "outside") if outer else ("plaster" if upper else "blue")

    def strip(material, p, q, bottom, ceiling, pad=0):
        a, b = center - half - pad, center + half + pad
        if horizontal:
            level.add(material, p, a, bottom, q, b, ceiling)
        else:
            level.add(material, a, p, bottom, b, q, ceiling)

    def solid(p, q):
        if q <= p:
            return
        strip(finish, p, q, 0, top)
        strip("trim", p, q, 0, 6, 0.5)
        strip("steel", p, q, height - 7, height, 0.5)

    previous = low - (6 if outer and horizontal else 0)
    for start, end, kind in openings:
        solid(previous, start)
        lintel = 112 if kind == "gate" else 105
        strip(finish, start, end, lintel, top)
        strip("steel", start - 1.5, end + 1.5, lintel, lintel + 5, 1)
        bottom = 36 if kind == "window" else 0
        for a, b in ((start - 1.5, start), (end, end + 1.5)):
            strip("steel", a, b, bottom, lintel, 1)
        if kind == "window":
            strip(finish, start, end, 0, 36)
            strip("oak", start - 1, end + 1, 33, 36, 2)
            strip("glass", start, end, 36, lintel, -2)
            m = (start + end) / 2
            strip("steel", m - 1, m + 1, 36, lintel, -1)
            for z in (52, 82):
                strip("beams", start, end, z, z + 7, -1)
        previous = end
    solid(previous, high + (6 if outer and horizontal else 0))


def rail(level, x, y, u, v, z):
    """Posts and handrail plus continuous player/AI clip above the tread."""
    horizontal = y == v
    a, b = (x, u) if horizontal else (y, v)

    def bar(p, q, low, high, key, half=1.5):
        if horizontal:
            level.add(key, p, y - half, z + low, q, y + half, z + high)
        else:
            level.add(key, x - half, p, z + low, x + half, q, z + high)

    bar(a, b, 0, 7, "steel")
    bar(a, b, 51, 56, "steel")
    bar(a, b, 26, 29, "rust", 1)
    bar(a, b, 7, 176, "clip")
    posts = max(1, round((b - a) / 22))
    for j in range(posts + 1):
        middle = a + 1.5 + (b - a - 3) * j / posts
        bar(middle - 1.5, middle + 1.5, 7, 51, "steel", 1.75)


def stairs(level):
    """Twenty 8-unit risers in each flight. Treads remain actual geometry."""
    level.group = "court/main stairs"
    for i in range(20):
        x, top = 224 + 6 * i, 8 * (i + 1)
        level.add("cement", x, -165, 0, x + 6, -101, top - 2)
        level.add("tread", x, -165, top - 2, x + 6, -101, top)
        level.add("rust", x, -164, top - 3, x + 0.5, -102, top - 2)
    # The solid stair cheek stops players getting caught under the flight.
    level.add("brick", 224, -101, 0, 344, -97, 148)
    level.add("cement", 344, -165, 148, 446, -101, 160)
    level.add("tread", 124.25, -101, 148, 446, -6, 160)
    level.add("cement", 124.25, -6, 148, 270.5, 0, 160)
    rail(level, 124.25, -99, 344, -99, STOREY)
    rail(level, 275, -8, 446, -8, STOREY)
    rail(level, 124.25, -101, 124.25, -6, STOREY)
    rail(level, 344, -163, 446, -163, STOREY)

    level.group = "return/fire escape"
    # Balcony projects over the ground-floor radio room. Both side runs
    # terminate against masonry, so no jumps into the lower yard are possible.
    rail(level, 487, 173, 510, 173, STOREY)
    rail(level, 570, 173, 593.5, 173, STOREY)
    level.add("tread", 510, 175, 148, 570, 189, 160)
    level.add("tread", 510, 309, -12, 570, 353, 0)
    rail(level, 510, 175, 510, 189, 160)
    rail(level, 570, 175, 570, 189, 160)
    rail(level, 510, 309, 510, 347, 0)
    rail(level, 570, 309, 570, 347, 0)
    for i in range(20):
        y, top = 189 + 6 * i, STOREY - (i + 1) * 8
        level.add("ribbed", 510, y, -45, 570, y + 6, top - 2)
        level.add("tread", 510, y, top - 2, 570, y + 6, top)
        level.add("rust", 511, y + 5.5, top - 3, 569, y + 6, top - 2)
        for x in (510, 570):
            level.add("steel", x - 1.5, y, top, x + 1.5, y + 6, top + 7)
            level.add("steel", x - 1.5, y, top + 50, x + 1.5, y + 6, top + 56)
            level.add("clip", x - 1.5, y, top + 7, x + 1.5, y + 6, top + 176)
            if i % 3 == 0:
                level.add("rust", x - 1.5, y, top + 7, x + 1.5, y + 3, top + 50)
    for x in (510, 570):
        level.add("steel", x - 2, 297, -45, x + 2, 301, 130)
        level.add("luminous", x - 2, 297, 130, x + 2, 301, 143)
        level.add("steel", x - 3, 296, 143, x + 3, 302, 147)


def outdoors(level):
    level.group = "court/garden"
    level.add("pavers", 124.25, -165, -12, 446, -6, 0)
    level.add("pavers", 276.5, -6, -12, 446, 185, 0)
    # Walkable door sills between the two buildings and the courtyard.
    level.add("tread", 446, -70, -12, 452, -30, 0)
    level.add("tread", 446, -70, 148, 452, -30, 160)
    # Keep the garden perimeter solid even where a body could mantle a wall.
    for x, y, u, v in [
        (118.25, -171, 124.25, -6),
        (124.25, -171, 446, -165),
        (276.5, 185, 452, 191),
        (446, 175, 452, 185),
    ]:
        level.add("brick", x, y, -12, u, v, 99)
        level.add("cement", x - 0.5, y - 0.5, 99, u + 0.5, v + 0.5, 106)
        level.add("clip", x, y, 106, u, v, 356)
    # The high side of the main stair needs protection above the garden wall.
    rail(level, 224, -165, 344, -165, 160)
    level.add("cement", 224, -170, 106, 344, -165, 160)
    for x in (131, 180, 263, 347, 424):
        level.add("outside", x - 3, -172, 0, x + 3, -161, 134)
        level.add("steel", x - 4, -173, 134, x + 4, -160, 138)
        level.add("luminous", x - 2, -161, 87, x + 2, -160, 100)
    # A raised planter breaks up the sightline and leaves two running lanes.
    level.add("brick", 316, 12, 0, 397, 115, 32)
    level.add("cement", 314, 10, 32, 399, 117, 36)
    level.add("beams", 319, 15, 36, 394, 112, 37)
    for x, y, h in ((348, 34, 105), (365, 66, 95), (343, 94, 113)):
        level.add("beams", x - 3, y - 3, 37, x + 3, y + 3, h)
        for f in range(3):
            s = 13 - f * 3
            level.add("blue", x - s, y - s, h - 38 + f * 13, x + s, y + s, h - 25 + f * 13)
        level.add("luminous", x + 3, y - 2, 49, x + 4, y + 2, 62)
    for x, y in ((343, -17), (343, -89), (130, -18)):
        level.add("cement", x - 3, y - 3, 0, x + 3, y + 3, 148)
        level.add("steel", x - 4, y - 4, 0, x + 4, y + 4, 16)
        level.add("rust", x - 4, y - 4, 83, x + 4, y + 4, 90)
    stairs(level)
    level.group = "court/background"
    level.add("slab", 276.5, 191, -61, 776, 347, -49)
    for x in (317, 623, 689):
        level.add("cement", x, 211, -49, x + 29, 274, -40)
        for z in range(-39, 9, 10):
            level.add("rust", x + 1, 212, z - 1, x + 28, 273, z + 7)
    # Repeated bay spacing ties the occupied units to the rest of the block.
    for x, y, u, v in [
        (-141, -365, 83, -300),
        (123, -410, 686, -372),
        (811, -292, 868, 389),
        (-138, -140, -79, 301),
        (52, 558, 655, 638),
    ]:
        level.add("brick", x, y, -62, u, v, 435)
        level.add("cement", x - 1, y - 1, 435, u + 1, v + 1, 446)
        along_x = u - x > v - y
        for floor in (24, 132, 240, 348):
            for j in range(16, round((u - x if along_x else v - y) - 27), 51):
                mat = "luminous" if (j * 13 + floor) % 7 < 3 else "black"
                if along_x:
                    t = y if y > 495 else v
                    level.add(mat, x + j, t - 1, floor, x + j + 24, t + 1, floor + 46)
                else:
                    t = x if x > 640 else u
                    level.add(mat, t - 1, y + j, floor, t + 1, y + j + 24, floor + 46)


def roofs(level):
    """Tie both wings together with floor bands, a common cornice and utilities."""
    level.group = "court/foundations"
    for x, y, u, v in (
        (-6, -6, 124.25, 389),
        (124.25, -165, 446, -6),
        (124.25, -6, 276.5, 496),
        (276.5, -6, 446, 191),
        (446, -189, 733.5, 181),
        (587.5, 181, 733.5, 194.25),
        (276.5, 347, 591, 496),
        (510, 309, 570, 347),
    ):
        level.add("outside", x, y, -96, u, v, -12)
    level.group = "court/floor bands"
    for x, y, u, v in ((-6, -6, 276.5, 356), (446, -189, 733.5, 181), (587.5, 181, 733.5, 194.25)):
        level.add("cement", x, y, 140, u, v, 148)
    # The overhang above the original patio doubles as the upper entrance.
    for x in (135, 260):
        level.add("steel", x - 2, -3, 0, x + 2, 2, 140)
        level.add("rust", x - 3, -4, 0, x + 3, 3, 18)
    for x, y, u, v in ((-7, -7, 277.5, 357), (445, -190, 734.5, 182)):
        for t in (x, u - 1):
            level.add("steel", t, y, 139, t + 1, v, 153)
        for t in (y, v - 1):
            level.add("steel", x + 1, t, 139, u - 1, t + 1, 153)

    level.group = "court/parapets"
    # Eddie's balcony stays open to the sky.
    for x, y, u, v in ((-7, -7, 277.5, 357), (445, -190, 734.5, 109), (589, 109, 734.5, 196)):
        level.add("slab", x, y, 308, u, v, 312)
        for t in (x, u - 3):
            level.add("brick", t, y, 312, t + 3, v, 329)
            level.add("steel", t - 0.5, y, 329, t + 3.5, v, 332)
        for t in (y, v - 3):
            if t == y and x == 589:
                continue
            end = 589 if v == 109 and t > y else u
            level.add("brick", x + 3, t, 312, end - 3, t + 3, 329)
            level.add("steel", x + 3, t - 0.5, 329, end - 3, t + 3.5, 332)
    # Roofs over the two single-storey runs beyond Luis's apartment.
    level.add("slab", -6, 356, 140, 125, 389, 145)
    level.add("slab", 125, 356, 140, 591, 496, 145)
    level.add("slab", 276.5, 347, 140, 591, 356, 145)
    for x, y, u, v in [(125, 492, 591, 496), (587, 347, 591, 492), (277, 347, 587, 353)]:
        level.add("cement", x, y, 145, u, v, 158)
        level.add("steel", x, y, 158, u, v, 161)

    level.group = "court/mechanical"
    for x, y, z in ((35, 250, 312), (156, 73, 312), (530, -129, 312), (635, 4, 312), (195, 411, 145)):
        level.add("steel", x, y, z, x + 56, y + 42, z + 5)
        level.add("enamel", x + 2, y + 2, z + 5, x + 54, y + 40, z + 41)
        for i in range(5):
            level.add("black", x + 7, y + 40, z + 9 + i * 6, x + 49, y + 41, z + 12 + i * 6)
        for a in (x + 15, x + 41):
            level.add("steel", a - 10, y + 11, z + 41, a + 10, y + 31, z + 44, "round_z")
            level.add("black", a - 8, y + 13, z + 44, a + 8, y + 29, z + 45, "round_z")
            level.add("alloy", a - 7, y + 19, z + 45, a + 7, y + 23, z + 46)
            level.add("alloy", a - 2, y + 14, z + 45, a + 2, y + 28, z + 46)
        level.add("alloy", x + 54, y + 8, z + 8, x + 73, y + 13, z + 15)
        level.add("alloy", x + 69, y + 8, z, x + 73, y + 13, z + 8)
    for x, y in ((99, 99), (689, -94)):
        level.add("cement", x - 9, y - 9, 312, x + 9, y + 9, 328)
        level.add("steel", x - 2, y - 2, 328, x + 2, y + 2, 451, "round_z")
        for i in range(4):
            length = 22 - i * 4
            level.add("alloy", x - length, y - 1, 388 + i * 16, x + length, y + 1, 391 + i * 16)
        level.add("luminous", x - 2, y - 2, 451, x + 2, y + 2, 459, "round_z")

    # Vertical bands and drainpipes break up the otherwise blind end walls.
    level.group = "court/downpipes"
    for x, y in ((-8, 9), (-8, 328), (736, -158), (736, 75), (444, -156), (278, 19)):
        level.add("steel", x - 1.5, y - 1.5, 0, x + 1.5, y + 1.5, 310, "round_z")
        for z in (16, 118, 190, 276):
            level.add("rust", x - 2, y - 2, z, x + 2, y + 2, z + 5, "round_z")
    for x in (146, 224, 296, 368, 440, 512, 579):
        level.add("outside", x - 3, 496, -43, x + 3, 499, 145)
        level.add("steel", x - 4, 496, 136, x + 4, 500, 146)
    for x in (183, 331, 476):
        level.add("steel", x - 13, 496, 89, x + 13, 500, 108)
        level.add("ribbed", x - 11, 500, 91, x + 11, 501, 106)
