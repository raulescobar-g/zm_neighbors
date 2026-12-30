"""Gameplay in the four apartments. Horizontal inputs are local plan inches."""

from __future__ import annotations

if __package__:
    from .level import DX, DY, ENTRY_HEAD, HEAD, STOREY, bounds, xy
else:
    from level import DX, DY, ENTRY_HEAD, HEAD, STOREY, bounds, xy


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


def gate(a, b, cost, x, y, u, v, z=0, height=HEAD):
    dx, dy = (0, 23) if (u - x) > (v - y) else (23, 0)
    return {
        "from": a,
        "to": b,
        "cost": cost,
        "bounds": list(bounds(x, y, z, u, v, z + height)),
        "trigger": list(bounds(x - dx, y - dy, z, u + dx, v + dy, z + 86)),
    }


def device(label, x, y, height, rect, z=0):
    a, b, c, d = rect
    return {"label": label, "origin": [*xy(x, y), z + height], "trigger": list(bounds(a, b, z, c, d, z + 86))}


def gameplay():
    home, kitchen, garage = "start_zone", "zone_kitchen", "zone_garage"
    garden, unit_1b, unit_2a, unit_2b = "zone_garden", "zone_unit_1b", "zone_unit_2a", "zone_unit_2b"
    up = STOREY
    return {
        "version": 3,
        # Keep a full player width away from the reading light's fronds.
        "starts": [place(x, y, 90, 4) for x in (170, 198) for y in (280, 309)],
        "zones": [
            zone(
                home,
                [(0, 0, -16, 124.25, 383, 176), (124.25, 55, -16, 270.5, 337, 176)],
                [(165, 82, 270), (104, 60, 270), (50, 236, 0), (99, 325, 90), (189, 75, 270)],
            ),
            zone(
                kitchen,
                [(124.25, 337, -16, 272.75, 490, 176)],
                [(173, 385, 270), (209, 440, 90), (244, 439, 180)],
            ),
            zone(
                garage,
                [(272.75, 350, -16, 585, 490, 176)],
                [(309, 402, 0), (550, 388, 180), (385, 469, 90), (486, 371, 270)],
            ),
            # One exterior zone includes both stair landings and the gallery.
            zone(
                garden,
                [
                    (124.25, -165, -16, 449, 0, 396),
                    (124.25, 0, -16, 270.5, 55, 176),
                    (270.5, 0, -16, 449, 185, 396),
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
                unit_1b,
                [(-3, 0, -16, 275.5, 358, 176), (141.5, 358, -16, 275.5, 371.25, 176)],
                [(47, 46, 270), (173, 115, 180), (157, 218, 90), (25, 274, 0)],
                (DX, DY, 0),
            ),
            zone(
                unit_2a,
                [(0, 0, -16, 270.5, 350, 198)],
                [(83, 112, 0), (135, 49, 270), (202, 221, 180), (84, 310, 90)],
                (0, 0, up),
            ),
            # Keep the entire fire escape in Unit 2B's zone right up to the shutter.
            zone(
                unit_2b,
                [
                    (-3, 0, -16, 275.5, 358, 198),
                    (141.5, 358, -16, 275.5, 371.25, 198),
                    (510 - DX, 175 - DY, -up - 16, 570 - DX, 350 - DY, 198),
                ],
                [(93, 53, 270), (99, 153, 270), (215, 130, 270), (174, 284, 90), (58, 319, 0)],
                (DX, DY, up),
            ),
        ],
        "doors": [
            gate(home, kitchen, 750, 154, 335, 269.75, 337.5),
            gate(kitchen, garage, 1000, 269.75, 417, 275.75, 457),
            gate(home, garden, 1000, 139, 52, 181, 58, height=ENTRY_HEAD),
            gate(garden, unit_1b, 750, 446, -70, 452, -30),
            gate(garden, unit_2a, 1000, 162, -6, 206, 0, up),
            gate(garden, unit_2b, 1250, 446, -70, 452, -30, up),
            gate(unit_2b, garage, 0, 510, 347, 570, 353),
        ],
        "perks": {
            "quick_revive": place(22, 155, 0),
            "juggernog": place(165, -144, 270),
            "speed_cola": place(DX + 250, DY + 303, 180),
            "double_tap": place(DX + 253, DY + 224, 180, up),
        },
        "wallbuys": [place(121, 224, 180, 52), place(445, 62, 180, 52)],
        "power": place(356, 359, 270),
        "pap": place(561, 445, 180),
        "box": place(DX + 225, DY + 17, 270, up),
        "quest": [
            device("Range timer", 133, 412, 62, (152, 396, 186, 431)),
            device("1A TV", 129, 178, 69, (148, 159, 180, 197)),
            device("1B radio", DX + 78, DY + 338, 55, (DX + 56, DY + 294, DX + 100, DY + 326)),
            device("2A amplifier", 178, 327, 45, (156, 280, 201, 317), up),
            device("2B TV", DX + 127, DY + 238, 63, (DX + 90, DY + 220, DX + 117, DY + 256), up),
        ],
    }
