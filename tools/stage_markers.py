"""Validate the level builder's marker contract and emit stock Zombies entities."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

if __package__:
    from . import iwmap
else:
    import iwmap


# Keep the graph independent of list order. The same names drive door targets,
# purchase flags and the adjacency calls in the local map script.
LINKS = {
    ("start_zone", "zone_kitchen"): "kitchen",
    ("zone_kitchen", "zone_garage"): "garage",
    ("start_zone", "zone_garden"): "garden",
    ("zone_garden", "zone_unit_1b"): "unit_1b",
    ("zone_garden", "zone_unit_2a"): "unit_2a",
    ("zone_garden", "zone_unit_2b"): "unit_2b",
    ("zone_unit_2b", "zone_garage"): "return",
}
ZONES = {name for pair in LINKS for name in pair}
PERKS = ("quick_revive", "juggernog", "speed_cola", "double_tap")
GATE_MATERIAL = "t7_metal_garage_door_rollup_01_bare_wet"


def read_json(path: Path) -> dict:
    def unique_fields(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError(f"repeated JSON key {name!r}")
            result[name] = value
        return result

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        return data
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _fields(value, required, where):
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be an object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required)
    if missing or extra:
        raise ValueError(f"{where}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def _items(value, where, count=None, minimum=1):
    if not isinstance(value, list) or len(value) < minimum or (count is not None and len(value) != count):
        length = str(count) if count is not None else f"at least {minimum}"
        raise ValueError(f"{where} must be an array of {length} items")
    return value


def _number(value, where):
    if type(value) not in (int, float) or not (-1e7 <= value <= 1e7) or not math.isfinite(value):
        raise ValueError(f"{where} must be a finite Radiant coordinate or angle")


def coordinates(value, where, size=3):
    for item in _items(value, where, count=size):
        _number(item, where)
    if size == 6 and any(round(value[i], 4) >= round(value[i + 3], 4) for i in range(3)):
        raise ValueError(f"{where}: box must have positive extents at map precision")
    return value


def _placement(value, where):
    _fields(value, {"origin", "yaw"}, where)
    _number(value["yaw"], f"{where}.yaw")
    return coordinates(value["origin"], f"{where}.origin")


def _touches(a, b):
    return all(max(a[i], b[i]) < min(a[i + 3], b[i + 3]) for i in range(3))


def _inside(point, bounds):
    return any(all(b[i] <= point[i] <= b[i + 3] for i in range(3)) for b in bounds)


def door_sides(door):
    """Place a use point on each approach, clear of the solid in between."""
    slab = door["bounds"]
    axis = min((0, 1), key=lambda i: slab[i + 3] - slab[i])
    low, high = list(door["trigger"]), list(door["trigger"])
    low[axis + 3] = slab[axis] - 1
    high[axis] = slab[axis + 3] + 1
    if min(side[axis + 3] - side[axis] for side in (low, high)) < 16:
        raise ValueError(f"Provide a usable approach on both sides of the {door['to']} gate")
    return low, high


def validate(data: dict) -> None:
    _fields(
        data,
        {"version", "starts", "zones", "doors", "wallbuys", "perks", "power", "box", "pap", "quest"},
        "gameplay",
    )
    if type(data["version"]) is not int or data["version"] != 3:
        raise ValueError("Expected version 3 markers. See docs/markers.md.")

    zones = {}
    feet = {}
    for i, zone in enumerate(_items(data["zones"], "zones", count=len(ZONES))):
        where = f"zones[{i}]"
        _fields(zone, {"name", "bounds", "spawns"}, where)
        name = zone["name"]
        if not isinstance(name, str) or name not in ZONES or name in zones:
            raise ValueError(f"{where}: unknown or duplicate zone {name!r}")
        bounds = _items(zone["bounds"], f"{name}.bounds")
        for j, b in enumerate(bounds):
            coordinates(b, f"{name}.bounds[{j}]", 6)
            if any(_touches(b, prior) for prior in bounds[:j]):
                raise ValueError(f"{name}.bounds[{j}] overlaps another box in the same zone")
            for other, boxes in zones.items():
                if any(_touches(b, prior) for prior in boxes):
                    raise ValueError(f"{name}.bounds[{j}] overlaps zone {other}")
        zones[name] = bounds
        for j, spawn in enumerate(_items(zone["spawns"], f"{name}.spawns", minimum=2)):
            label = f"{name}.spawns[{j}]"
            point = _placement(spawn, label)
            if not _inside(point, bounds):
                raise ValueError(f"{label} lies outside {name}")
            key = iwmap.vector(point)
            if key in feet:
                raise ValueError(f"{label} coincides with {feet[key]}")
            feet[key] = label

    starts = []
    for i, start in enumerate(_items(data["starts"], "starts", count=4)):
        point = _placement(start, f"starts[{i}]")
        if not _inside(point, zones["start_zone"]):
            raise ValueError(f"starts[{i}] lies outside start_zone")
        if any(math.dist(point, prior) < 40 for prior in starts):
            raise ValueError(f"starts[{i}] must be at least 40 units from the other starts")
        if iwmap.vector(point) in feet:
            raise ValueError(f"starts[{i}] coincides with a zombie riser")
        starts.append(point)

    seen = set()
    interactions = []
    for i, door in enumerate(_items(data["doors"], "doors", count=len(LINKS))):
        where = f"doors[{i}]"
        _fields(door, {"from", "to", "cost", "bounds", "trigger"}, where)
        pair = (door["from"], door["to"])
        if not all(isinstance(x, str) for x in pair) or pair not in LINKS or pair in seen:
            raise ValueError(f"{where}: unknown or duplicate connection {pair}")
        seen.add(pair)
        cost = door["cost"]
        if type(cost) is not int or not 0 <= cost <= 2147483647 or (cost == 0) != (LINKS[pair] == "return"):
            raise ValueError(f"{where}.cost must be positive for purchases and zero only for the return")
        gate = coordinates(door["bounds"], f"{where}.bounds", 6)
        trigger = coordinates(door["trigger"], f"{where}.trigger", 6)
        if not _touches(gate, trigger):
            raise ValueError(f"{where}.trigger does not reach its gate")
        sides = door_sides(door)
        for name in pair:
            if not any(_touches(side, b) for b in zones[name] for side in sides):
                raise ValueError(f"{where}.trigger does not reach {name}")
        interactions.append((where, trigger))

    _fields(data["perks"], PERKS, "perks")
    for role, marker in placements(data).items():
        point = _placement(marker, role)
        expected = {
            "quick_revive": "start_zone",
            "juggernog": "zone_garden",
            "speed_cola": "zone_unit_1b",
            "double_tap": "zone_unit_2b",
            "wallbuy_1": "start_zone",
            "wallbuy_2": "zone_garden",
            "power": "zone_garage",
            "pap": "zone_garage",
            "box": "zone_unit_2b",
        }[role]
        if not _inside(point, zones[expected]):
            raise ValueError(f"{role} lies outside {expected}")

    labels = set()
    for i, device in enumerate(_items(data["quest"], "quest", count=5)):
        where = f"quest[{i}]"
        _fields(device, {"label", "origin", "trigger"}, where)
        label = device["label"]
        if (
            not isinstance(label, str)
            or not re.fullmatch(r"[a-zA-Z0-9 .'-]{1,40}", label)
            or not label.strip()
            or label.strip().lower() in labels
        ):
            raise ValueError(f"{where}.label must be a distinct safe name (see docs/markers.md)")
        labels.add(label.strip().lower())
        coordinates(device["origin"], f"{where}.origin")
        trigger = coordinates(device["trigger"], f"{where}.trigger", 6)
        if not any(_touches(trigger, b) for bounds in zones.values() for b in bounds):
            raise ValueError(f"{where}.trigger lies outside the playable zones")
        interactions.append((where, trigger))

    for i, (label, trigger) in enumerate(interactions):
        for other, prior in interactions[:i]:
            if _touches(trigger, prior):
                raise ValueError(f"Competing use triggers for {label} and {other}")


def placements(data):
    guns = _items(data["wallbuys"], "wallbuys", count=2)
    return {
        **data["perks"],
        "power": data["power"],
        "pap": data["pap"],
        "box": data["box"],
        "wallbuy_1": guns[0],
        "wallbuy_2": guns[1],
    }


def transform(marker):
    return {"origin": iwmap.vector(marker["origin"]), "angles": iwmap.vector((0, marker["yaw"], 0))}


def brush_entity(name, kind, fields, bounds, material):
    key = "neighbors/" + name
    brush = iwmap.box(bounds, material, key=key + "/brush")
    return iwmap.entity(key, kind, fields, [brush])


def door_brushes(key, bounds):
    """One moving entity per purchase. The service shutters stay industrial."""
    prefix = f"neighbors/nb_{key}/"
    if key in {"garage", "return"}:
        yield iwmap.box(bounds, GATE_MATERIAL, key=prefix + "roller")
        return
    x, y, z, u, v, h = bounds
    wide = u - x > v - y
    low, high = (x, u) if wide else (y, v)
    width, height = high - low, h - z

    def panel(label, a, b, bottom, top, material):
        rect = (a, y, bottom, b, v, top) if wide else (x, a, bottom, u, b, top)
        return iwmap.box(rect, material, key=prefix + label)

    if key == "garden":
        # Unit 1A's full-height patio glass has a 4.5-inch frame and 8-inch
        # kick. Keep even the lock in the panel so it retracts with the door.
        rim = min(6.75, width / 5)
        latch = low + rim
        kick, header = z + height / 12, h - min(6.75, height / 10)
        yield panel("hinge", high - rim, high, z, h, "nb_frame")
        yield panel("kick", latch, high - rim, z, kick, "nb_frame")
        yield panel("top", latch, high - rim, header, h, "nb_frame")
        yield panel("window", latch, high - rim, kick, header, iwmap.WINDOW_GLASS)
        plate = z + height * 0.35
        length = height * 0.09
        yield panel("lower", low, latch, z, plate, "nb_frame")
        yield panel("upper", low, latch, plate + length, h, "nb_frame")
        yield panel("edge", low, low + rim / 3, plate, plate + length, "nb_frame")
        for i, material in enumerate(("nb_aluminum", "nb_monitor", "nb_aluminum")):
            yield panel(
                f"lock{i}", low + rim / 3, latch,
                plate + length * i / 3, plate + length * (i + 1) / 3, material,
            )
        return

    # Keep the jambs, wood panels and glass within the same clearance envelope
    # used by the route tests. Glazing leaves a view through to the next room.
    panels = 3 if key == "kitchen" else 1
    rim = min(3, width / (panels * 8))
    for i in range(panels):
        a, b = low + width * i / panels, low + width * (i + 1) / panels
        waist = z + height * (0.33 if key == "kitchen" else 0.51)
        rail = h - min(6, height * 0.1)
        yield panel(f"left{i}", a, a + rim, z, h, "nb_frame")
        yield panel(f"right{i}", b - rim, b, z, h, "nb_frame")
        yield panel(f"base{i}", a + rim, b - rim, z, waist, "nb_natural")
        yield panel(f"pull{i}", a + rim, b - rim, waist, waist + rim, "nb_gilt")
        yield panel(f"glass{i}", a + rim, b - rim, waist + rim, rail, iwmap.WINDOW_GLASS)
        yield panel(f"top{i}", a + rim, b - rim, rail, h, "nb_frame")


def gameplay_entities(data, factory):
    """Emit the editable gameplay layer. Stock actor settings come from the local template."""
    yield iwmap.entity("neighbors/editor", "info_player_start", transform(data["starts"][0]))
    for i, marker in enumerate(data["starts"], 1):
        for target, note in (
            ("initial_spawn_points", "initial_spawn"),
            ("player_respawn_point", "start_zone"),
        ):
            yield iwmap.entity(
                f"neighbors/{target}/{i}",
                "script_struct",
                {
                    **transform(marker),
                    "targetname": target,
                    "script_noteworthy": note,
                    **({"script_string": "zclassic_start_room"} if note == "initial_spawn" else {}),
                },
            )

    # This actor is a factory. The live pack enters through the dog_location
    # structs selected by the stock zone manager, never at the factory itself.
    yield iwmap.entity(
        "neighbors/malik/factory",
        "actor_spawner_zm_factory_zombie_dog",
        {
            **transform(data["zones"][0]["spawns"][0]),
            "targetname": "nb_malik_factory",
            "script_noteworthy": "zombie_dog_spawner",
            "model": "zombie_wolf",
            "count": "9999",
            "script_forcespawn": "1",
            "spawnflags": "3",
        },
    )

    for zone in data["zones"]:
        name = zone["name"]
        targets = name + "_spawners"
        for i, bounds in enumerate(zone["bounds"]):
            yield brush_entity(
                f"{name}/volume/{i}",
                "info_volume",
                {
                    "targetname": name,
                    "target": targets,
                    "script_noteworthy": "player_volume",
                },
                bounds,
                "volume",
            )
        if factory is not None:
            fields = {
                k: v
                for k, v in factory.items()
                if k not in ("classname", "target", "targetname", "origin", "angles", "killtarget")
            }
            fields.update(
                transform(zone["spawns"][0]),
                targetname=targets,
                script_noteworthy="zombie_spawner",
                count="9999",
                script_forcespawn="1",
            )
            yield iwmap.entity("neighbors/" + name + "/factory", factory["classname"], fields)
        for i, spawn in enumerate(zone["spawns"]):
            # Reuse the same clear, tested floor footprints. The stock
            # round tracker activates just one class of spawn at a time.
            yield iwmap.entity(
                f"neighbors/{name}/malik/{i}",
                "script_struct",
                {**transform(spawn), "targetname": targets, "script_noteworthy": "dog_location"},
            )
            yield iwmap.entity(
                f"neighbors/{name}/riser/{i}",
                "script_struct",
                {
                    **transform(spawn),
                    "targetname": targets,
                    "script_string": "find_flesh",
                    "script_noteworthy": "riser_location",
                },
            )

    for door in data["doors"]:
        key = LINKS[door["from"], door["to"]]
        target = "nb_" + key
        bounds = door["bounds"]
        # Ground-floor purchases must never finish inside an upstairs flat.
        # Upper doors lift past the roof. The return is deleted by the quest.
        lift = bounds[5] - bounds[2] + 4
        if bounds[2] == 0 and key != "return":
            lift = -lift
        yield iwmap.entity(
            "neighbors/" + target,
            "script_brushmodel",
            {
                "targetname": target,
                "script_vector": iwmap.vector((0, 0, lift)),
                "script_transition_time": "0.8",
            },
            door_brushes(key, bounds),
        )
        if key == "return":
            trigger = {"targetname": "nb_return_hint"}
        else:
            trigger = {
                "targetname": "zombie_door",
                "target": target,
                "script_flag": "nb_open_" + key,
                "zombie_cost": str(door["cost"]),
            }
        # A use trace to the middle of the closed slab can hit the door
        # itself. Both approaches target one mover and one stock purchase.
        trigger["cursorhint"] = "HINT_ACTIVATE"
        for side, use in enumerate(door_sides(door)):
            yield brush_entity(f"{target}/use/{side}", "trigger_use", trigger, use, "trigger")

    for i, device in enumerate(data["quest"], 1):
        name = f"nb_device_{i}"
        yield brush_entity(
            name,
            "trigger_use",
            {"targetname": name, "script_string": device["label"]},
            device["trigger"],
            "trigger",
        )
