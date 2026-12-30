"""Gameplay in the four apartments. Horizontal inputs are local plan inches."""

from __future__ import annotations

if __package__:
    from .level import DX, DY, STOREY, bounds, xy
else:
    from level import DX, DY, STOREY, bounds, xy


def place(x, y, yaw, z=0):
    return {"origin": [*xy(x, y), z], "yaw": yaw}


def zone(name, areas, spawns, offset=(0, 0, 0)):
    dx, dy, dz = offset
    return {
        "name": name,
        "bounds": [
            list(bounds(dx + a, dy + b, dz + bottom, dx + c, dy + d, dz + top))
            for a, b, bottom, c, d, top in areas
        ],
        "spawns": [
            place(x + dx, y + dy, yaw, 4 + dz + (extra[0] if extra else 0)) for x, y, yaw, *extra in spawns
        ],
    }


def gate(a, b, cost, x, y, u, v, z=0):
    dx, dy = (0, 23) if (u - x) > (v - y) else (23, 0)
    return {
        "from": a,
        "to": b,
        "cost": cost,
        "bounds": list(bounds(x, y, z, u, v, z + 112)),
        "trigger": list(bounds(x - dx, y - dy, z, u + dx, v + dy, z + 86)),
    }


def device(label, x, y, height, rect, z=0):
    a, b, c, d = rect
    return {"label": label, "origin": [*xy(x, y), z + height], "trigger": list(bounds(a, b, z, c, d, z + 86))}


def gameplay():
    home, kitchen, garage = "start_zone", "zone_kitchen", "zone_garage"
    garden, maya, luis, eddie = "zone_garden", "zone_maya", "zone_luis", "zone_eddie"
    up = STOREY
    return {
        "version": 2,
        "starts": [place(x, y, 90, 4) for x in (165, 197) for y in (248, 282)],
        "zones": [
            zone(
                home,
                [(0, 0, -16, 124.25, 383, 144), (124.25, 55, -16, 270.5, 337, 144)],
                [(165, 82, 270), (103, 54, 270), (50, 236, 0), (99, 325, 90), (206, 78, 270)],
            ),
            zone(
                kitchen,
                [(124.25, 337, -16, 272.75, 490, 144)],
                [(250, 353, 270), (174, 444, 90), (254, 441, 180)],
            ),
            zone(
                garage,
                [(272.75, 350, -16, 585, 490, 158)],
                [(309, 402, 0), (557, 417, 180), (385, 469, 90), (486, 371, 270)],
            ),
            # One exterior zone includes both stair landings and the gallery.
            zone(
                garden,
                [
                    (124.25, -165, -16, 449, 0, 338),
                    (124.25, 0, -16, 270.5, 55, 144),
                    (270.5, 0, -16, 449, 185, 338),
                ],
                [
                    (210, -118, 270),
                    (246, -44, 180),
                    (420, 136, 180),
                    (304, 154, 90),
                    (149, -52, 0, up),
                    (387, -133, 270, up),
                ],
            ),
            zone(
                maya,
                [(-3, 0, -16, 275.5, 358, 144), (141.5, 358, -16, 275.5, 371.25, 144)],
                [(47, 46, 270), (173, 115, 180), (157, 218, 90), (25, 286, 0)],
                (DX, DY, 0),
            ),
            zone(
                luis,
                [(0, 0, -16, 270.5, 350, 168)],
                [(83, 112, 0), (135, 49, 270), (202, 221, 180), (55, 309, 90)],
                (0, 0, up),
            ),
            # Keep the entire fire escape in Eddie's zone right up to the shutter.
            zone(
                eddie,
                [
                    (-3, 0, -16, 275.5, 358, 168),
                    (141.5, 358, -16, 275.5, 371.25, 168),
                    (510 - DX, 175 - DY, -up - 16, 570 - DX, 350 - DY, 168),
                ],
                [(94, 55, 270), (99, 153, 270), (231, 130, 270), (176, 271, 90), (49, 319, 0)],
                (DX, DY, up),
            ),
        ],
        "doors": [
            gate(home, kitchen, 750, 156, 334, 200, 340),
            gate(kitchen, garage, 1000, 269.75, 417, 275.75, 457),
            gate(home, garden, 1000, 139, 52, 181, 58),
            gate(garden, maya, 750, 446, -70, 452, -30),
            gate(garden, luis, 1000, 162, -6, 206, 0, up),
            gate(garden, eddie, 1250, 446, -70, 452, -30, up),
            gate(eddie, garage, 0, 510, 347, 570, 353),
        ],
        "perks": {
            "quick_revive": place(22, 155, 0),
            "juggernog": place(165, -144, 270),
            "speed_cola": place(DX + 250, DY + 303, 180),
            "double_tap": place(DX + 253, DY + 235, 180, up),
        },
        "wallbuys": [place(269.5, 100, 180, 52), place(445, 62, 180, 52)],
        "power": place(364, 358, 270),
        "pap": place(554, 471, 90),
        "box": place(DX + 68, DY + 22, 270, up),
        "quest": [
            device("Range timer", 133, 412, 55, (152, 396, 186, 431)),
            device("Raul's TV", 129, 178, 56, (148, 159, 180, 197)),
            device("Maya's radio", DX + 78, DY + 338, 55, (DX + 56, DY + 294, DX + 100, DY + 326)),
            device("Luis's amp", 178, 327, 45, (156, 280, 201, 317), up),
            device("Eddie's TV", DX + 129, DY + 238, 55, (DX + 90, DY + 220, DX + 117, DY + 256), up),
        ],
    }
