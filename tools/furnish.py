"""Place rigid furniture and independent, snag-free player/AI clip brushes.

Each model's pivot is a point in its original floor plan, in inches. Keeping
the footprint in that same space lets moves, rotations and scale changes
apply to both the visible object and its collision in one operation.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

if __package__:
    from .level import ROOT, SCALE, STOREY, xy
else:
    from level import ROOT, SCALE, STOREY, xy

CATALOG = json.loads((ROOT / "art/models.json").read_text(encoding="utf-8"))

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
    "storage": [(154, 1, 273, 18, 31)],
    "sink": [(252, 50, 275, 111, 36)],
    "toilet": [(246, 122, 274, 138, 28)],
    "shower": [(237, 153, 275, 200, 82)],
    "utility": [(158, 125, 180, 147, 58)],
    "workstation": [(34, 265, 81, 286, 30), (49, 234, 74, 258, 46)],
    "media": [(118, 209, 134, 268, 26)],
    "sideboard": [(134, 152, 146, 177, 22)],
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

    if collide:
        for x0, y0, x1, y1, height in FOOTPRINTS.get(prop, ()):
            p, q = rotate(x0, y0)
            u, v = rotate(x1, y1)
            scene.add("clip", min(p, u), min(q, v), z, max(p, u), max(q, v), z + height * scale * SCALE)


def group(scene, room, *props):
    scene.group = room
    for prop in props:
        place(scene, prop)


def raul(scene):
    group(
        scene,
        "raul/living",
        "front_door",
        "sofa",
        "sleeper",
        "prints",
        "woolrug",
        "glass_table",
        "pendant",
        "office",
        "lounger",
        "baskets",
        "bonsai",
        "media_plant",
    )
    place(scene, "standing_lamp", y=236)
    group(scene, "raul/signal", "console")
    scene.add("clip", 127, 144, 42, 129.5, 212, 100)
    group(
        scene,
        "raul/bedroom",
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
    group(scene, "raul/bath", "vanity", "wc", "bathtub", "basin")
    group(scene, "raul/laundry", "laundry", "heater", "feeder")
    group(scene, "raul/patio", "terrace_set", "planter", "doormat")
    group(scene, "raul/kitchen", "kitchen", "refrigerator", "runner", "coffee_bar")
    place(scene, "kitchen_print", y=346)
    place(scene, "bowls", 232, 324)
    place(scene, "island", y=381)
    scene.group = "kitchen/signal"
    scene.add("clip", 127, 398, 54, 137, 427, 68)
    group(scene, "raul/garage", "workbench", "garage_cabinet")
    place(scene, "sedan", 430, 426, scale=0.78)


def eddie(scene):
    group(
        scene,
        "eddie/lounge",
        "sectional",
        "greenrug",
        "workstation",
        "blinds",
        "sunshade",
        "fan_west",
        "gallery",
    )
    place(scene, "sideboard", y=155)
    group(scene, "eddie/signal", "media")
    scene.add("clip", 126, 216, 42, 130, 263, 84)
    # The mystery box occupies the space left open in the north counter run.
    group(scene, "eddie/kitchen", "fridge", "breakfast", "storage")
    group(scene, "eddie/bedroom", "linen", "fan_east")
    place(scene, "double_bed", y=301)
    place(scene, "reading_chair", x=152, scale=0.84)
    group(scene, "eddie/bath", "toilet", "sink", "shower", "utility")
    scene.group = "eddie/balcony"
    place(scene, "ficus", 127, 347, scale=0.8)


def maya(scene):
    group(scene, "maya/kitchen", "galley", "fridge")
    place(scene, "breakfast", 76, 85, scale=0.9)
    scene.group = "maya/living"
    place(scene, "sofa", 23, 198, yaw=180, scale=0.87)
    place(scene, "prints", 1, 198, yaw=180, scale=0.88)
    place(scene, "glass_table", 73, 198, yaw=180, scale=0.8)
    place(scene, "woolrug", 59, 198, yaw=90, scale=0.72)
    place(scene, "paper_light", 65, 200)
    place(scene, "bookcase")
    group(scene, "maya/signal", "broadcast")
    scene.group = "maya/radio room"
    place(scene, "prints", 78, 357, z=33, yaw=270, scale=0.88)
    place(scene, "baskets", 14, 283, z=16, yaw=90, scale=0.93)
    place(scene, "ficus", 20, 309, scale=0.83)
    scene.group = "maya/bedroom"
    place(scene, "double_bed", 233, 77, scale=0.91)
    place(scene, "curtain", 211, 5, scale=0.87)
    scene.group = "maya/bath"
    place(scene, "toilet", 258, 169)
    place(scene, "vanity", 254, 226, yaw=180, scale=0.9)
    group(scene, "maya/nursery", "potting")
    for i, x in enumerate((159, 176, 191, 206)):
        place(scene, "ficus", x, 340, z=43.5, scale=0.42 + 0.1 * (i % 2), yaw=i * 90, collide=False)
    place(scene, "bonsai", 161, 262, scale=0.8)
    place(scene, "planter", 257, 350, yaw=90, scale=0.6)


def luis(scene):
    scene.group = "luis/lounge"
    place(scene, "sectional", 153, 161, scale=0.87)
    place(scene, "greenrug", 168, 165, scale=0.88)
    place(scene, "media", 262, 158)
    place(scene, "fan_east", 191, 170)
    place(scene, "media_plant", 124, 17, scale=0.92)
    scene.group = "luis/kitchen"
    place(scene, "galley", 255, 57, yaw=270)
    place(scene, "breakfast", 181, 73, yaw=180, scale=0.71)
    scene.group = "luis/bedroom"
    for prop in ("platform_bed", "bedrug", "nightstand"):
        place(scene, prop, *[n * 0.86 + 3 for n in CATALOG[prop]["pivot"]], scale=0.86)
    place(scene, "paper_light", 54, 61)
    scene.group = "luis/bath"
    place(scene, "bathtub", 22, 193, yaw=270, scale=0.86)
    place(scene, "wc", 88, 162)
    place(scene, "vanity", 86, 227, yaw=180, scale=0.75)
    scene.group = "luis/booth"
    place(scene, "office", 35, 317, yaw=180, scale=0.81)
    place(scene, "microphone")
    group(scene, "luis/studio", "keys", "studio_wall", "six_string")
    place(scene, "greenrug", 174, 298, yaw=90, scale=0.69)
    group(scene, "luis/signal", "combo")


def garden(scene):
    group(scene, "court/stair rails", "stair_rail", "escape_rail")
    scene.group = "court/entrances"
    for x, y, z, yaw in ((132, 49, 0, 0), (220, -9, STOREY, 0), (443, -15, 0, 90), (443, -15, STOREY, 90)):
        place(scene, "sconce", x, y, z=z, yaw=yaw)
    for x in (497, 580):
        place(scene, "sconce", x, 344)
    scene.group = "court/garden"
    for x, y, size, turn in ((340, 36, 1.7, 0), (371, 68, 2.2, 90), (343, 93, 1.42, 180)):
        place(scene, "bonsai", x, y, z=37, yaw=turn, scale=size, collide=False)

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
