"""Compose the project's art and gameplay with the owner's local Radiant setup.

Only stock prefab references enter the level. No prefab files are written.
"""

from __future__ import annotations

import math
import re
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

if __package__:
    from . import iwmap
    from . import stage_markers as markers
else:
    import iwmap
    import stage_markers as markers

# Filenames, relative to map_source/_prefabs/zm/zm_core. Local overrides can
# select differently named prefabs and correct their pivots without a rebuild.
PREFABS = {
    "quick_revive": "vending_revive_struct",
    "juggernog": "vending_juggernaut_struct",
    "speed_cola": "vending_sleight_struct",
    "double_tap": "vending_doubletap_struct",
    "power": "power_switch",
    "pap": "vending_weapon_upgrade_spawnable",
    "wallbuy_1": "spawnable_weapon_ar_marksman",
    "wallbuy_2": "spawnable_weapon_smg_standard",
    "box": "buyable_magic_box_start",
    "window": "barricade_reciever_wood",
}
# Markers face the customer. Stock prefabs have different local front axes.
# A .map can override these in a local alignment file, in degrees.
YAW_OFFSETS = {
    "quick_revive": 90,
    "juggernog": 90,
    "speed_cola": 90,
    "double_tap": 90,
    "power": 90,
    "pap": 180,
    "wallbuy_1": -90,
    "wallbuy_2": -90,
    "box": -90,
    "window": 90,
}
CORE = "_prefabs/zm/zm_core/"
CHEST_LAYOUT = "_prefabs/zm/zm_giant/script/zm_giant_magicboxes.map"
CHEST_PLATFORM = "_prefabs/zm/zm_giant/geo/zm_giant_magicbox_platform.map"
SETUP = {
    "volume_sun",
    "umbra_volume",
    "volume_umbra",
    "volume_fog",
    "volume_lighting",
    "volume_light",
    "volume_fpstool",
    "volume_vista",
    "volume_reflection_probe",
    "reflection_probe",
    "misc_skybox",
    "light",
    "light_spot",
    "light_omni",
}
# Split on structural braces only. A quoted GUID contains braces and comments
# may themselves contain apparent entities or half-finished key/value pairs.
_TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|/\*|"([^"\r\n]*)"[ \t]+"([^"\r\n]*)"|"[^"\r\n]*"|"|[{}]', re.DOTALL)
_LAYER = re.compile(r'(?m)^[ \t]*layer[ \t]+"[^"\n]*"[ \t]*\r?\n')
_GUID = re.compile(r'(?m)^[ \t]*guid[ \t]+"([^"]+)"', re.IGNORECASE)


@dataclass
class Entity:
    fields: dict
    raw: str
    brushes: int

    @property
    def kind(self):
        return self.fields["classname"].lower()


@dataclass
class Map:
    header: str
    world: Entity
    entities: list[Entity]


def parse_map(source: str, location="map") -> Map:
    """Parse top-level entities, leaving all nested geometry intact."""
    if not re.match(r"\Aiwmap[ \t]+4[ \t]*\r?\n", source):
        raise ValueError(f"{location}: expected iwmap 4")
    depth = 0
    entities = []
    header = None
    for token in _TOKEN.finditer(source):
        part = token[0]
        if part == "{":
            if not depth:
                start = token.start()
                if header is None:
                    header = re.sub(r"//\s*entity\s+0\s*\Z", "", source[:start])
                fields = {}
                brushes = 0
            elif depth == 1:
                brushes += 1
            depth += 1
        elif part == "}":
            depth -= 1
            if depth < 0:
                raise ValueError(f"{location}: unmatched closing brace")
            if not depth:
                if not fields.get("classname"):
                    raise ValueError(f"{location}: entity {len(entities)} has no classname")
                entities.append(Entity(fields, source[start : token.end()] + "\n", brushes))
        elif part in ('"', "/*"):
            raise ValueError(f"{location}: unterminated quote or comment")
        elif depth == 1 and token[1] is not None:
            if token[1] in fields:
                raise ValueError(f"{location}: duplicate {token[1]!r} in entity {len(entities)}")
            fields[token[1]] = token[2]
    if depth:
        raise ValueError(f"{location}: unterminated entity or brush")
    if not entities or entities[0].kind != "worldspawn" or any(e.kind == "worldspawn" for e in entities[1:]):
        raise ValueError(f"{location}: expected exactly one initial worldspawn")
    return Map(header, entities[0], entities[1:])


def _unique_ids(source):
    ids = [s.casefold() for s in _GUID.findall(source)]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate Radiant guid in composed map")


def read_art(source):
    art = parse_map(source, "generated map")
    if not art.world.brushes:
        raise ValueError("Generated worldspawn has no geometry. Run tools/build.py.")
    for ent in art.entities:
        if ent.kind not in SETUP and ent.kind not in {"misc_model", "misc_volume_decal"}:
            raise ValueError(f"Unexpected entity in the art layer: {ent.kind}")
    _unique_ids(source)
    return art


def _template_factory(template):
    actors = [
        e
        for e in template.entities
        if e.kind in ("actor_spawner_zm_factory_zombie", "actor_spawner_zm_usermap_zombie")
        and e.fields.get("script_noteworthy") == "zombie_spawner"
    ]
    has_start = any(
        e.kind == "script_struct" and e.fields.get("targetname") == "initial_spawn_points"
        for e in template.entities
    )
    has_zone = any(
        e.kind == "info_volume" and e.fields.get("targetname") == "start_zone" for e in template.entities
    )
    if not (actors and has_start and has_zone and template.world.brushes):
        raise ValueError(
            "Expected a fresh ZM Mod Level with a zombie factory, initial_spawn_points, "
            "start_zone and world geometry. Check the local template."
        )
    if any(e.fields.get("targetname", "").startswith("nb_") for e in template.entities):
        raise ValueError("This map is already staged. Use its original backup or a fresh ZM Mod Level.")
    return actors[0].fields


def safe_path(root: Path, relative: str) -> Path:
    """Resolve only ordinary files and directories below the supplied root."""
    rel = PurePosixPath(relative.replace("\\", "/"))
    if rel.is_absolute() or not rel.parts or ".." in rel.parts or ":" in str(rel):
        raise ValueError(f"Unsafe relative path: {relative!r}")
    current = root
    for part in rel.parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"Refusing a link or junction in the staging path: {current}")
        if not stat.S_ISDIR(info.st_mode) and not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Expected an ordinary file or directory: {current}")
    return current


def _prefab_name(model):
    if not isinstance(model, str):
        raise ValueError("Expected a prefab path relative to map_source")
    name = model.replace("\\", "/")
    if not (
        name.lower().startswith("_prefabs/")
        and name.lower().endswith(".map")
        and re.fullmatch(r"[a-zA-Z0-9_. /-]+", name)
        and all(part not in ("", ".", "..") for part in name.split("/"))
    ):
        raise ValueError(f"Expected _prefabs/.../*.map, got {model!r}")
    return name


def _find_prefab(root, name, template):
    """Prefer stock paths actually referenced by the template, then zm_core."""
    stem = PREFABS[name]
    models = [
        e.fields.get("model", "").replace("\\", "/") for e in template.entities if e.kind == "misc_prefab"
    ]
    for model in models:
        if PurePosixPath(model).stem.lower() == stem:
            return _prefab_name(model)
    stock = CORE + stem + ".map"
    if safe_path(root, "map_source/" + stock).is_file():
        return stock
    if name == "box":
        for model in models:
            if re.search(r"(?:magic_?box|mystery_?box|treasure_chest)", model, re.IGNORECASE):
                return _prefab_name(model)
    core = safe_path(root, "map_source/" + CORE)
    if core.is_dir():
        matches = [p for p in core.rglob("*.map") if p.stem.casefold() == stem]
        if len(matches) == 1:
            return _prefab_name(matches[0].relative_to(root / "map_source").as_posix())
    return stock


def _prefab_contents(root, model, ancestors=()):
    """Inspect local source only, including referenced subprefabs."""
    if model.casefold() in ancestors or len(ancestors) > 16:
        raise ValueError(f"Recursive or overly nested prefab: {model}")
    path = safe_path(root, "map_source/" + model)
    if not path.is_file():
        raise ValueError(f"Missing local prefab: {path}. Check Mod Tools or supply --prefabs.")
    doc = parse_map(path.read_text(encoding="utf-8-sig", errors="surrogateescape"), str(path))
    for ent in doc.entities:
        if ent.kind == "misc_prefab":
            nested = _prefab_name(ent.fields.get("model"))
            yield from _prefab_contents(root, nested, (*ancestors, model.casefold()))
        else:
            yield ent


def _chest(entities):
    points = [
        e
        for e in entities
        if e.kind == "script_struct" and e.fields.get("targetname") == "treasure_chest_use"
    ]
    if not points:
        return None
    if len(points) != 1:
        raise ValueError("Choose a single starting Mystery Box prefab with --prefabs.")
    name = points[0].fields.get("script_noteworthy")
    barriers = [
        e
        for e in entities
        if e.kind.startswith("zbarrier") and e.fields.get("script_noteworthy") == f"{name}_zbarrier"
    ]
    if not name or len(barriers) != 1:
        raise ValueError("Mystery Box needs one matching script_noteworthy and *_zbarrier pair.")
    return points[0], barriers[0]


def _local_start_chest(root):
    """The base tools can ship the stand and its playable pair separately."""
    path = safe_path(root, "map_source/" + CHEST_LAYOUT)
    if not path.is_file():
        return None
    # Read only the two top-level gameplay records. Do not place this entire
    # multi-location prefab or import any of its other chests or scenery.
    level = parse_map(path.read_text(encoding="utf-8-sig", errors="surrogateescape"), str(path))
    names = {"start_chest", "start_chest_zbarrier"}
    return _chest([e for e in level.entities if e.fields.get("script_noteworthy") in names])


def _relocate_box(marker, pair):
    """Put the matching use point and animated chest together on the stand."""
    if marker["yaw"] % 90:
        raise ValueError("A stamped box requires an axis-aligned marker or a complete box prefab")
    x, y, z = marker["origin"]
    point, barrier = pair
    for ent in (point, barrier):
        fields = {
            k: v for k, v in ent.fields.items()
            if k not in ("classname", "target", "targetname", "angle", "angles", "origin")
        }
        fields.update(markers.transform({**marker, "origin": [x, y, z + 14.25]}))
        if ent is point:
            fields["targetname"] = "treasure_chest_use"
        yield iwmap.entity("neighbors/box/" + ent.kind, ent.fields["classname"], fields)


def _transform(marker, spec, role=None):
    # Wall marks are authored at chalk height. The placement origin of the
    # stock weapon prefabs is on the floor.
    base = [8 if role == "window" else 0, 0, -52 if role in ("wallbuy_1", "wallbuy_2") else 0]
    offset = markers.coordinates(spec.get("offset", base), "prefab offset")
    yaw = spec.get("yaw", YAW_OFFSETS.get(role, 0))
    markers.coordinates([0, yaw, 0], "prefab yaw")
    angle = math.radians(marker["yaw"])
    c, s = math.cos(angle), math.sin(angle)
    x, y, z = marker["origin"]
    dx, dy, dz = offset
    return {"origin": [x + dx * c - dy * s, y + dx * s + dy * c, z + dz], "yaw": marker["yaw"] + yaw}


def stock_items(root, template, data, overrides):
    """Return references, optional stamped-chest clip, and a readable inventory."""
    unknown = overrides.keys() - PREFABS.keys()
    if unknown:
        raise ValueError(f"Unknown --prefabs roles: {sorted(unknown)}")
    generated = []
    inventory = {}
    clip = ""
    # A shared local prefab is instanced once per entry. Pair the receiver
    # and both exterior spawn locations with one map-unique script_string.
    window_spec = overrides.get("window", {})
    if not isinstance(window_spec, dict) or window_spec.keys() - {"model", "offset", "yaw"}:
        raise ValueError("Invalid --prefabs entry for window")
    receiver = (_prefab_name(window_spec["model"]) if "model" in window_spec
                else _find_prefab(root, "window", template))
    contents = list(_prefab_contents(root, receiver))
    if not any(e.kind == "script_struct" and e.fields.get("targetname") == "exterior_goal" for e in contents) or not any(
        e.kind.lower().startswith("zbarrier_") for e in contents
    ):
        raise ValueError(f"Window prefab requires an exterior_goal and a board barrier: {receiver}")
    inventory["window"] = receiver
    for window in data["windows"]:
        placement = _transform(window, window_spec, "window")
        fields = {**markers.transform(placement), "model": receiver, "script_string": "nb_w_" + window["id"]}
        generated.append(iwmap.entity("neighbors/receiver/" + window["id"], "misc_prefab", fields))
    for role, marker in markers.placements(data).items():
        spec = overrides.get(role, {})
        if not isinstance(spec, dict) or spec.keys() - {"model", "offset", "yaw"}:
            raise ValueError(f"Invalid --prefabs entry for {role}. See docs/INSTALL.md.")
        name = _prefab_name(spec["model"]) if "model" in spec else _find_prefab(root, role, template)
        adjusted = _transform(marker, spec, role)
        path = safe_path(root, "map_source/" + name)
        if role == "box" and not path.exists() and "model" not in spec:
            contents = []
        else:
            contents = list(_prefab_contents(root, name))
        if role == "power" and not any(e.fields.get("targetname") == "use_elec_switch" for e in contents):
            raise ValueError(f"Power prefab has no use_elec_switch: {name}")
        if role == "box":
            try:
                complete = _chest(contents)
            except ValueError:
                # A partially stamped stock box can have its barrier in the
                # top-level template and the use struct in the prefab.
                if "model" in spec:
                    raise
                complete = None
        if role == "box" and not complete:
            pair = _chest([*template.entities, *contents])
            stand = (
                "model" not in spec
                and name.casefold() == CORE + PREFABS["box"] + ".map"
                and bool(contents)
                and all(e.kind == "misc_model" for e in contents)
            )
            if stand and not pair:
                pair = _local_start_chest(root)
            if not pair or "model" in spec:
                raise ValueError(
                    f"No complete Mystery Box in {name}, the stock template or {CHEST_LAYOUT}. "
                    "Specify a single complete box with --prefabs."
                )
            generated.extend(_relocate_box(adjusted, pair))
            x, y, z = adjusted["origin"]
            w, d = (48, 16) if adjusted["yaw"] % 180 == 0 else (16, 48)
            clip = iwmap.box((x - w, y - d, z, x + w, y + d, z + 36), "clip", key="neighbors/box/clip")
            if stand:
                # The core display stand uses a plywood material that the
                # base install does not provide. The actual chest platform
                # uses the included wood models and runs along local Y.
                name = CHEST_PLATFORM
                contents = list(_prefab_contents(root, name))
                if not contents or any(e.kind != "misc_model" for e in contents):
                    raise ValueError(f"Expected a scenery-only Mystery Box platform: {name}")
                adjusted = {**adjusted, "yaw": adjusted["yaw"] + 90}
                inventory["box_setup"] = "one local start_chest and matching animated barrier"
            else:
                inventory[role] = "relocated local template chest + new clip"
                continue
        if not contents:
            raise ValueError(f"Empty {role} prefab: {name}")
        if name.casefold() in (n.casefold() for n in inventory.values()):
            raise ValueError(f"Two gameplay roles would use the same prefab: {name}")
        inventory[role] = name
        generated.append(
            iwmap.entity("neighbors/" + role, "misc_prefab", {**markers.transform(adjusted), "model": name})
        )
    return generated, clip, inventory


def _with_defaults(entity, defaults):
    # Keep the project's geometry, origin and authored lighting. Fill missing
    # world / sun settings from the fresh local tool version.
    fields = {
        key: value
        for key, value in defaults.items()
        if key not in entity.fields and key not in ("origin", "target", "targetname")
    }
    additions = "".join(f'"{k}" "{v}"\n' for k, v in fields.items())
    position = entity.raw.index('"classname"')
    return entity.raw[:position] + additions + entity.raw[position:]


def compose(art, template, data, root, overrides):
    actor = _template_factory(template)
    stock, clip, inventory = stock_items(root, template, data, overrides)
    world = _with_defaults(art.world, template.world.fields)
    if clip:
        world = world[: world.rindex("}")] + clip + "}\n"
    setup = {e.kind: e for e in template.entities if e.kind in SETUP}
    supplied = {e.kind for e in art.entities}
    if art.world.fields.get("skyboxmodel"):
        supplied.add("misc_skybox")
    kept = [_LAYER.sub("", e.raw) for e in template.entities if e.kind in SETUP and e.kind not in supplied]
    artwork = [
        _with_defaults(e, setup[e.kind].fields) if e.kind in setup and e.kind == "volume_sun" else e.raw
        for e in art.entities
    ]
    bodies = [world, *artwork, *kept, *markers.gameplay_entities(data, actor), *stock]
    header = art.header.rstrip() + '\n"_prefabs" flags prefab expanded\n'
    header += "".join(
        f'"{path}" flags prefab\n' for path in inventory.values() if path.lower().endswith(".map")
    )
    source = header + "".join(f"// entity {i}\n{body}" for i, body in enumerate(bodies))
    _unique_ids(source)
    checked = parse_map(source, "assembled map")
    if len(checked.entities) != len(bodies) - 1:
        raise ValueError("Entity count changed when serializing the map")
    return source, inventory, len(kept)
