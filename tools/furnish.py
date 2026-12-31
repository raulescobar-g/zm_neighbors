"""Place rigid furniture and independent, snag-free player/AI clip brushes.

Each model's pivot is a point in its original floor plan, in inches. Keeping
the footprint in that same space lets moves, rotations and scale changes
apply to both the visible object and its collision in one operation.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

if __package__:
    from .level import CABINETS, CEILING, ROOT, SCALE, STOREY, xy
else:
    from level import CABINETS, CEILING, ROOT, SCALE, STOREY, xy

CATALOG = json.loads((ROOT / "art/models.json").read_text(encoding="utf-8"))

# Stop a jump onto furniture where a zombie cannot follow. Extend only
# player collision above the existing solid, leaving line of fire and the
# ground navigation footprint intact. Index 1 is the chair at each desk.
NO_PERCH = {"glass_table": {0}, "lounger": {0, 1, 2}, "office": {1}, "workstation": {1}}

# Attachment points on the models, in the same plan space as the pivot.
# Cords reach the actual ceiling even when a fitting is reused upstairs.
# The long island lamp also has a separate hanging planter behind it.
SUSPENSIONS = {
    "baskets": [(215, 68, 103.25, 0.75), (248, 68, 99.25, 0.75)],
    "island": [(213, 349, 72.5, 1.375), (213, 403, 72.5, 1.375), (213, 409, 101.5, 0.75)],
    "paper_light": [(45, 58.5, 94.75, 1.5)],
}

# West, north, east, south, height in inches. Thin feet, cables, soft leaves
# and open space below hanging lights deliberately have no separate clip.
FOOTPRINTS = {
    "platform_bed": [(2, 29, 85, 88, 28), (3, 10, 21, 28, 24)],
    "nightstand": [(2, 90, 20, 108, 24)],
    "ficus": [(99, 10, 117, 28, 32)],
    "wc": [(9, 191, 25, 217, 28)],
    "vanity": [(38, 190, 74, 210, 34)],
    "bathtub": [(1, 264, 59, 297, 82)],
    "basin": [(4, 302, 26, 321, 34)],
    "laundry": [(10, 354, 64, 382, 39)],
    "heater": [(90, 355, 112, 377, 58)],
    "front_door": [(141, 59, 144, 93, 95)],
    "console": [(127, 143, 144, 213, 19)],
    "media_plant": [(129, 108, 142, 134, 22)],
    "office": [(241, 250, 269, 310, 30), (215, 270, 238, 290, 40)],
    "standing_lamp": [(128, 224, 139, 241, 66), (139, 244, 149, 255, 28)],
    "pendant": [(253, 222, 268, 236, 32)],
    "sofa": [(233, 139, 269, 217, 31)],
    "glass_table": [(190, 156, 221, 200, 16)],
    "lounger": [(225, 74, 261, 104, 31), (205, 101, 231, 126, 17), (253, 119, 268, 133, 25)],
    "bonsai": [(182, 98, 198, 114, 35)],
    "coffee_bar": [(127, 307, 150, 334, 37)],
    "island": [(194, 338, 232, 414, 36), (232, 344, 252, 410, 40)],
    "kitchen": [(127, 338, 151, 489, 36), (151, 465, 178, 489, 36)],
    "refrigerator": [(178, 462, 214, 489, 70)],
    "workbench": [(276, 354, 336, 379, 36)],
    "garage_cabinet": [(276, 466, 311, 489, 83)],
    "sedan": [(350, 385, 530, 458, 43), (405, 390, 500, 453, 55)],
    "terrace_set": [(185, 14, 256, 46, 28)],
    "planter": [(131, 1, 143, 47, 26)],
    "galley": [(1, 1, 105, 26, 36)],
    "fridge": [(107, 1, 145, 34, 70)],
    "breakfast": [(36, 77, 102, 119, 36)],
    # The chest sits under the back shelf in Unit 2B's walk-in closet.
    "storage": [(154, 1, 183, 18, 31), (264, 1, 273, 18, 31)],
    "sink": [(252, 50, 275, 111, 36)],
    "toilet": [(246, 122, 274, 138, 28)],
    "shower": [(237, 153, 275, 200, 82)],
    "utility": [(158, 125, 180, 147, 58), (160, 79, 190, 106, 73)],
    "workstation": [(34, 265, 81, 286, 30), (49, 234, 74, 258, 46)],
    "media": [(118, 209, 134, 268, 26)],
    # The purifier is tall. Keep the separate robot vacuum low enough to
    # step over on the turn into the bathroom.
    "sideboard": [(135, 151, 145.5, 161, 20.5), (135, 164, 148, 176.5, 3.5)],
    "sectional": [(3, 169, 35, 258, 35), (35, 169, 62, 200, 18)],
    "double_bed": [(190, 265, 273, 334, 30), (257, 242, 273, 264, 25), (257, 334, 273, 352, 25)],
    "reading_chair": [(143, 248, 162, 310, 36)],
    "linen": [(145, 355, 174, 368, 45)],
    "broadcast": [(16, 329, 121, 354, 46)],
    "combo": [(148, 322, 208, 345, 42)],
    "keys": [(238, 258, 264, 340, 34)],
    "microphone": [(58, 259, 70, 271, 60)],
    "potting": [(150, 328, 214, 353, 29)],
    "bookcase": [(110, 166, 130, 234, 78)],
}


@dataclass(frozen=True)
class Model:
    room: str
    prop: str
    asset: str
    origin: tuple
    yaw: int
    scale: float


def place(scene, prop, x=None, y=None, *, z=0, yaw=0, scale=1, collide=True):
    record = CATALOG[prop]
    a, b = record["pivot"]
    x = a if x is None else x
    y = b if y is None else y
    dx, dy, dz = scene.offset
    origin = (*xy(x + dx, y + dy), z + dz)
    for asset in record["models"]:
        scene.models.append(Model(scene.group, prop, asset, origin, yaw, scale))

    def rotate(u, v):
        p, q = (u - a) * scale, (v - b) * scale
        p, q = {0: (p, q), 90: (q, -p), 180: (-p, -q), 270: (-q, p)}[yaw]
        return x + p, y + q

    for u, v, height, radius in SUSPENSIONS.get(prop, ()):
        p, q = rotate(u, v)
        top = CEILING[scene.group.split("/", 1)[0]]
        hook = z + height * scale * SCALE
        scene.add("steel", p - 0.125, q - 0.125, hook, p + 0.125, q + 0.125, top - 0.75)
        scene.add("alloy", p - radius, q - radius, top - 0.75, p + radius, q + radius, top, "round_z")
    if prop == "curtain":
        # A single rail above the paired window. The concealed brackets
        # return to the wall on either side of the two sheer panels.
        p, q = rotate(9, 3.5)
        u, _ = rotate(106, 3.5)
        h = z + 96 * scale * SCALE
        scene.add("alloy", p, q - 0.5, h - 0.75, u, q + 0.5, h + 0.75, "round_x")
        for t in (p + 1.5, u - 1.5):
            scene.add("alloy", t - 0.5, 0, h - 0.625, t + 0.5, q, h + 0.625)

    if collide:
        for index, (x0, y0, x1, y1, height) in enumerate(FOOTPRINTS.get(prop, ())):
            p, q = rotate(x0, y0)
            u, v = rotate(x1, y1)
            top = z + height * scale * SCALE
            scene.add("clip", min(p, u), min(q, v), z, max(p, u), max(q, v), top)
            if index in NO_PERCH.get(prop, ()):
                ceiling = CEILING[scene.group.split("/", 1)[0]]
                scene.add("no_perch", min(p, u), min(q, v), top, max(p, u), max(q, v), ceiling)


def group(scene, room, *props):
    scene.group = room
    for prop in props:
        place(scene, prop)


def cabinet(scene, name):
    """A single AI/player footprint under the persistent script model."""
    owner, x, y, width, depth, height = CABINETS[name]
    scene.group = f"{owner}/{name}"
    a, b = depth / (2 * SCALE), width / (2 * SCALE)
    scene.add("clip", x - a, y - b, 0, x + a, y + b, height)


def unit_1a(scene):
    group(
        scene,
        "unit_1a/living",
        "sofa",
        "sleeper",
        "prints",
        "woolrug",
        "glass_table",
        "baskets",
    )
    # A wide glass slider only helps the horde when the parked door,
    # planter and patio seating are clear of the entire approach.
    place(scene, "front_door", 131, 76)
    place(scene, "bonsai", 217.5, 69, scale=0.55)
    place(scene, "lounger", 240.35, 96, scale=0.9)
    place(scene, "media_plant", 134.5, 123, scale=0.75)
    # Keep the wall opening and the landing between the desk and sofa clear.
    place(scene, "pendant", 243, 126)
    place(scene, "office", y=287)
    # The lamp and its wall hanging fit on the return by the coffee bar.
    place(scene, "standing_lamp", 141.71, 289, scale=0.78)
    group(scene, "unit_1a/signal", "console")
    scene.add("clip", 127, 144, 42, 129.5, 212, 100)
    group(
        scene,
        "unit_1a/bedroom",
        "platform_bed",
        "nightstand",
        "bedrug",
        "paper_light",
        "curtain",
        "bedroom_tv",
        "ficus",
        "weights",
        "speakers",
    )
    group(scene, "unit_1a/bath", "vanity", "wc", "bathtub", "basin")
    group(scene, "unit_1a/laundry", "laundry", "heater", "feeder")
    scene.group = "unit_1a/patio"
    place(scene, "terrace_set", 241.5, 23, scale=0.65)
    place(scene, "planter", 134.25, 24, scale=0.5)
    place(scene, "doormat", x=173)
    group(scene, "unit_1a/kitchen", "kitchen", "refrigerator", "runner", "coffee_bar")
    place(scene, "kitchen_print", y=346)
    # The low feeding stand sits against the end of the island. Keep the mat
    # just clear of the retracting partition's travel.
    place(scene, "bowls", 236, 326, scale=0.8)
    place(scene, "island", 246, 375, scale=0.78)
    scene.group = "kitchen/signal"
    scene.add("clip", 127, 398, 54, 137, 427, 68)
    group(scene, "unit_1a/garage", "workbench", "garage_cabinet")
    place(scene, "sedan", 430, 424, scale=0.85)


def unit_2b(scene):
    cabinet(scene, "jukebox")
    group(
        scene,
        "unit_2b/lounge",
        "sectional",
        "greenrug",
        "workstation",
        "blinds",
        "sunshade",
        "fan_west",
        "gallery",
    )
    place(scene, "sideboard")
    group(scene, "unit_2b/signal", "media")
    scene.add("clip", 126, 216, 42, 130, 263, 84)
    group(scene, "unit_2b/kitchen", "galley", "fridge")
    place(scene, "breakfast", 71, 92)
    group(scene, "unit_2b/closet", "storage")
    group(scene, "unit_2b/bedroom", "linen", "fan_east")
    place(scene, "double_bed", x=236, y=295, scale=0.90)
    # Keep the aisle past the dresser clear of the window landing.
    place(scene, "reading_chair", x=151.25, scale=0.9)
    group(scene, "unit_2b/bath", "toilet", "sink", "shower", "utility")


def unit_1b(scene):
    group(scene, "unit_1b/kitchen", "galley", "fridge")
    # Leave space for the third lane to continue inside the entrance,
    # with a separate walkable aisle between this table and the galley.
    place(scene, "breakfast", 76, 75, scale=0.8)
    scene.group = "unit_1b/living"
    place(scene, "sofa", 23, 202, yaw=180, scale=0.87)
    place(scene, "prints", 0.44, 198, yaw=180, scale=0.88)
    place(scene, "glass_table", 73, 198, yaw=180, scale=0.8)
    place(scene, "woolrug", 59, 198, yaw=90, scale=0.72)
    place(scene, "paper_light", 65, 200)
    place(scene, "bookcase")
    group(scene, "unit_1b/signal", "broadcast")
    scene.group = "unit_1b/radio room"
    place(scene, "prints", 78, 357.56, z=33, yaw=270, scale=0.88)
    place(scene, "baskets", 14, 283, z=16, yaw=90, scale=0.93)
    place(scene, "ficus", 20, 309, scale=0.83)
    scene.group = "unit_1b/bedroom"
    place(scene, "double_bed", 235.75, 77, scale=0.91)
    place(scene, "curtain", 211, 4)
    scene.group = "unit_1b/bath"
    place(scene, "toilet", 262, 169)
    place(scene, "vanity", 255, 230.625, yaw=180, scale=0.9)
    group(scene, "unit_1b/nursery", "potting")
    for i, x in enumerate((159, 176, 191, 206)):
        place(scene, "ficus", x, 340, z=43.5, scale=0.42 + 0.1 * (i % 2), yaw=i * 90, collide=False)
    place(scene, "bonsai", 161, 262, scale=0.8)
    place(scene, "planter", 257, 350, yaw=90, scale=0.6)


def unit_2a(scene):
    cabinet(scene, "wunderfizz")
    scene.group = "unit_2a/lounge"
    # Leave a running lane behind the sectional to the bathroom and booth.
    place(scene, "sectional", 168, 161, scale=0.87)
    place(scene, "greenrug", 183, 165, scale=0.88)
    place(scene, "media", 261, 158)
    place(scene, "fan_east", 191, 170)
    place(scene, "media_plant", 254, 219, yaw=180, scale=0.92)
    scene.group = "unit_2a/kitchen"
    place(scene, "galley", 256.5, 57, yaw=270)
    place(scene, "fridge", 133, 17)
    place(scene, "breakfast", 181, 73, yaw=180, scale=0.71)
    scene.group = "unit_2a/bedroom"
    for prop in ("platform_bed", "bedrug", "nightstand"):
        x, y = CATALOG[prop]["pivot"]
        place(scene, prop, x * 0.86, y * 0.86 + 3, scale=0.86)
    place(scene, "paper_light", 54, 61)
    scene.group = "unit_2a/bath"
    place(scene, "bathtub", 23, 193, yaw=270, scale=0.86)
    place(scene, "wc", 89.25, 156.75)
    place(scene, "vanity", 90.75, 229.625, yaw=180, scale=0.68)
    scene.group = "unit_2a/booth"
    # The desk's wall art is 30.5 inches east of its original pivot.
    place(scene, "office", 30.5 * 0.81, 317, yaw=180, scale=0.81)
    place(scene, "microphone", 86, 273)
    group(scene, "unit_2a/studio", "keys", "studio_wall", "six_string")
    place(scene, "greenrug", 174, 298, yaw=90, scale=0.69)
    group(scene, "unit_2a/signal", "combo")


def garden(scene):
    group(scene, "court/stair rails", "stair_rail", "escape_rail")
    scene.group = "court/entrances"
    # Seat each backplate on the siding. The patio has a narrow return
    # between the trim of the entrance and the inside corner.
    place(scene, "sconce", 129.5, 48, z=19.5, scale=0.82)
    for x, y, z, yaw in ((242, -10.8, STOREY, 0), (441.2, -11, 0, 90), (441.2, -11, STOREY, 90)):
        place(scene, "sconce", x, y, z=z, yaw=yaw)
    for x in (497, 580):
        place(scene, "sconce", x, 342.2)
    scene.group = "court/garden"
    # The three trunks line up with the small clips through the raised bed.
    # Keep low planting inside the edging and foliage below the gallery.
    for x, y, size, turn in ((340, 36, 0.5, 0), (371, 68, 0.68, 90), (343, 93, 0.46, 180)):
        place(scene, "courtyard_tree", x, y, z=37, yaw=turn, scale=size, collide=False)
    for i, (x, y) in enumerate(((334, 30), (366, 34), (337, 62), (380, 58), (337, 92), (373, 96))):
        place(scene, "hedge", x, y, z=37, yaw=i % 4 * 90, scale=0.47 + 0.06 * (i % 2), collide=False)
    for i, x in enumerate((243, 264, 285, 306, 325)):
        place(scene, "hedge", x, -87, z=19, yaw=i % 4 * 90, scale=0.38 + 0.04 * (i % 3), collide=False)

    scene.group = "court/landscape"
    for x, y, z, size, turn in (
        (15, -146, -63, 1.36, 90),
        (182, -270, -63, 1.38, 0),
        (334, -320, -63, 1.95, 270),
        (673, -345, -63, 1.8, 180),
        (-117, 121, -63, 1.48, 180),
        (414, 269, -47, 1.06, 90),
        (691, 280, -47, 1.31, 0),
        (718, 570, -63, 1.71, 90),
        (363, 596, -63, 1.29, 180),
        (548, 595, -63, 1.34, 0),
    ):
        place(scene, "courtyard_tree", x, y, z=z, yaw=turn, scale=size, collide=False)
    for i, x in enumerate((27, 72, 152, 202, 250, 310, 365)):
        place(
            scene,
            "hedge",
            x,
            -58 if i < 2 else -267,
            z=-63,
            yaw=90 * (i % 4),
            scale=1.82 if i < 2 else 2.4,
            collide=False,
        )
    for i, x in enumerate((444, 618, 664, 703)):
        place(scene, "hedge", x, 255, z=-47, yaw=i * 90, scale=1.52, collide=False)
