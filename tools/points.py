"""Gameplay in the four apartments. Horizontal inputs are local plan inches."""

from __future__ import annotations

if __package__:
    from . import entries, level
    from .level import DX, DY, ENTRY_HEAD, HEAD, STOREY, bounds, xy
else:
    import entries
    import level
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
        "dog_spawns": [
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


def gameplay():
    home, kitchen, garage = "start_zone", "zone_kitchen", "zone_garage"
    garden, unit_1b, unit_2a, unit_2b = "zone_garden", "zone_unit_1b", "zone_unit_2a", "zone_unit_2b"
    up = STOREY
    patio_left, patio_right = level.FRONT_1A
    studio_left, studio_right = level.FRONT_2A
    entry_1b, end_1b = level.FRONT_1B
    entry_2b, end_2b = level.FRONT_2B
    north, south = level.GARAGE_ENTRY
    return {
        "version": 6,
        "windows": [entry.marker(xy, STOREY) for entry in entries.WINDOWS],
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
                    (155, -133, 270),
                    (246, -44, 180),
                    (420, 136, 180),
                    (304, 154, 90),
                    (149, -52, 0, up),
                    (414, -133, 270, up),
                ],
            ),
            zone(
                unit_1b,
                [(-3, 0, -16, 275.5, 358, 176), (141.5, 358, -16, 275.5, 371.25, 176)],
                # Keep the kitchen dog spawn clear of the relocated breakfast stools.
                [(31, 46, 270), (173, 115, 180), (157, 218, 90), (25, 274, 0)],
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
            gate(kitchen, garage, 1000, 269.75, north, 275.75, south),
            gate(home, garden, 1000, patio_left, 52, patio_right, 58, height=ENTRY_HEAD),
            gate(garden, unit_1b, 750, DX - 6, DY + entry_1b, DX, DY + end_1b),
            gate(garden, unit_2a, 1000, studio_left, -6, studio_right, 0, up),
            gate(garden, unit_2b, 1250, DX - 6, DY + entry_2b, DX, DY + end_2b, up),
            gate(unit_2b, garage, 1250, 510, 347, 570, 353),
        ],
        "perks": {
            "quick_revive": place(22, 155, 0),
            "juggernog": place(141, -61, 0),
            "speed_cola": place(DX + 250, DY + 303, 180),
            "double_tap": place(DX + 253, DY + 224, 180, up),
        },
        "wallbuys": [place(121, 292, 180, 52), place(445, 62, 180, 52)],
        "wunderfizz": place(*level.CABINETS["wunderfizz"][1:3], 0, up),
        "jukebox": place(DX + level.CABINETS["jukebox"][1], DY + level.CABINETS["jukebox"][2], 0, up),
        "power": place(356, 359, 270),
        "pap": place(561, 445, 180),
        "box": place(DX + 225, DY + 17, 270, up),
    }
