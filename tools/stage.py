#!/usr/bin/env python3
"""Stage Neighbors into a locally generated BO3 ZM Mod Level. Dry-run by default."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from . import art_assets, event_cards, iwmap, music_assets, perks, rolls, stage_map, weapon_assets
    from . import stage_markers as markers
else:
    import art_assets
    import event_cards
    import iwmap
    import music_assets
    import perks
    import rolls
    import stage_map
    import stage_markers as markers
    import weapon_assets


PROJECT = Path(__file__).resolve().parents[1]
MAP = "map_source/zm/zm_neighbors.map"
GSC = "usermaps/zm_neighbors/scripts/zm/zm_neighbors.gsc"
CSC = "usermaps/zm_neighbors/scripts/zm/zm_neighbors.csc"
ZONE = "usermaps/zm_neighbors/zone_source/zm_neighbors.zone"
SZC = "usermaps/zm_neighbors/sound/zoneconfig/zm_neighbors.szc"
VERSION = 4
TARGETS = (MAP, GSC, ZONE, SZC, CSC)
SCRIPTS = {
    "jukebox": "nb_jukebox_use",
    "wunderfizz": "nb_fizz_use",
    "drinks_gear": "nb_fizz_gear",
    "drinks_motion": "nb_fizz_motion",
    "drinks_combat": "nb_fizz_sight",
    "malik": "neighbors_malik",
    "draw": "neighbors_draw",
    "interactions": "nb_slots",
    "combat": "nb_guarded",
    "mixed": "nb_mixed_setup",
    "hazards": "nb_hazard_setup",
    "hazard_fields": "nb_b_surge",
    "hazard_machines": "nb_b_pantry",
    "hazard_events": "nb_city_setup",
}
BACKUP = ".zm_neighbors-backup"
LOCK = ".zm_neighbors-stage.lock"
TEMPLATE = "rex/templates/ZM Mod Level"
TEMPLATE_FILES = (
    "map_source/zm/template.map",
    "usermaps/template/scripts/zm/template.gsc",
    "usermaps/template/scripts/zm/template.csc",
    "usermaps/template/sound/zoneconfig/template.szc",
    "usermaps/template/zone/loadingimage.png",
    "usermaps/template/zone/previewimage.png",
    "usermaps/template/zone_source/template.zone",
)


def unpack(blob):
    return blob.decode("utf-8-sig", errors="surrogateescape").replace("\r\n", "\n")


def repack(source, original):
    bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
    if b"\r\n" in original:
        source = source.replace("\n", "\r\n")
    return bom + source.encode("utf-8", errors="surrogateescape")


def _mask(text, strings=True):
    # Keep offsets stable while looking for function boundaries or active code.
    tokens = r'//[^\n]*|/\*.*?\*/|/#.*?#/|"(?:\\.|[^"\\])*"'

    def blank(match):
        if not strings and match[0].startswith('"'):
            return match[0]
        return re.sub(r"[^\n]", " ", match[0])

    return re.sub(tokens, blank, text, flags=re.DOTALL)


def _function(code, name):
    found = list(re.finditer(r"\bfunction\s+" + re.escape(name) + r"\s*\(\s*\)\s*\{", code, re.IGNORECASE))
    if len(found) != 1:
        raise ValueError(f"Expected one {name}() in the fresh map script")
    start = found[0].end()
    depth = 1
    for i in range(start, len(code)):
        if code[i] == "{":
            depth += 1
        elif code[i] == "}":
            depth -= 1
            if depth == 0:
                return start, i
    raise ValueError(f"Missing closing brace for {name}() in map script")


def _one(code, pattern, description):
    found = list(re.finditer(pattern, code, re.IGNORECASE))
    if len(found) != 1:
        raise ValueError(f"Expected one {description} in the locally generated ZM Mod Level")
    return found[0]


def zone_connections():
    return "\n".join(
        f'    zm_zonemgr::add_adjacent_zone( "{a}", "{b}", "nb_open_{key}" );'
        for (a, b), key in markers.LINKS.items()
    )


def scripts():
    parts = []
    for name, entry in SCRIPTS.items():
        part = (PROJECT / f"gameplay/{name}.gsc").read_text(encoding="ascii")
        _function(_mask(part), entry)
        parts.append(part.rstrip())
    parts.append(rolls.script())
    parts.append(event_cards.spinner_script())
    parts.append(perks.script())
    parts.append(music_assets.script(PROJECT))
    data = markers.read_json(PROJECT / "data/gameplay.json")
    markers.validate(data)
    lines = ["function nb_cabinets()", "{"]
    for key in ("jukebox", "wunderfizz"):
        point = ", ".join(iwmap.num(v) for v in data[key]["origin"])
        lines.append(f'    nb_cabinet( "{key}", "nb_{key}", ( {point} ) );')
    parts.append("\n".join([*lines, "}"]))
    full = "\n\n".join(parts)
    code = _mask(full).lower()
    names = re.findall(r"\bfunction\s+(\w+)\s*\(", code)
    if len(set(names)) != len(names):
        raise ValueError("Duplicate gameplay function in map scripts")
    missing = set(re.findall(r"\b((?:nb|neighbors)_\w+)\s*\(", code)) - set(names)
    if missing:
        raise ValueError(f"Unresolved gameplay functions: {', '.join(sorted(missing))}")
    return full


def _add_box_table(source, *, client):
    """Extend the existing callbacks, leaving the stock weapons registered first."""
    code = _mask(source)
    _one(code.replace("\\", "/"), r"#using\s+scripts/zm/_zm_weapons\s*;", "Zombies weapons import")
    start, end = _function(code, "main")
    if client:
        callback = "include_weapons"
        _one(code[start:end], r"\binclude_weapons\s*\(\s*\)\s*;", "client weapons startup")
    else:
        bind = _one(code, r"\blevel\._zombie_custom_add_weapons\s*=", "server weapons callback")
        if not start <= bind.start() < end:
            raise ValueError("Expected the server weapons callback in main()")
        callback = _one(code[bind.end():end], r"^\s*&\s*(\w+)\s*;", "local weapons callback")[1]
    start, end = _function(code, callback)
    loader = r"\bzm_weapons\s*::\s*load_weapon_spec_from_table\s*\("
    call = _one(code, loader, "weapon table loader")
    if not start <= call.start() < end:
        raise ValueError(f"Expected weapon table loader inside {callback}()")
    stock = re.escape(weapon_assets.DEFAULT_TABLE)
    args = _mask(source[call.end():end], strings=False)
    match = _one(args, rf'^\s*"{stock}"\s*,\s*1\s*\)\s*;', "default Zombies table starting at row 1")
    index = call.end() + match.end()
    addition = f'\n    zm_weapons::load_weapon_spec_from_table( "{weapon_assets.TABLE}", 1 );'
    return source[:index] + addition + source[index:]


def patch_csc(source):
    return _add_box_table(source, client=True)


def patch_gsc(source):
    """Hook the local template's game and zone startup without replacing either."""
    code = _mask(source)
    if re.search(
        r"\b(?:neighbors_\w+|add_adjacent_zone)\s*\(|"
        r"\blevel\.(?:dog_rounds_allowed|dog_setup_func|dog_round_track_override|dog_spawn_func)\s*=",
        code, re.IGNORECASE,
    ):
        raise ValueError("Found gameplay edits in the map GSC. Start from a fresh ZM Mod Level.")
    imports = code.replace("\\", "/")
    for module in ("zm/zm_usermap", "zm/_zm_zonemgr", "zm/_zm_utility", "shared/flag_shared"):
        _one(imports, r"#using\s+scripts/" + module + r"\s*;", f"#using scripts/{module}")
    # The tools require every #using before the first #precache.
    extra = ""
    for module in (
        "zm/_zm", "zm/_zm_score", "zm/_zm_powerups", "zm/_zm_perks",
        "zm/_zm_magicbox", "zm/_zm_weapons", "shared/ai/zombie_utility",
        "shared/clientfield_shared", "zm/_zm_laststand", "shared/laststand_shared", "zm/_zm_bgb",
    ):
        if not re.search(r"#using\s+scripts/" + module + r"\s*;", imports, re.IGNORECASE):
            extra += "#using scripts\\" + module.replace("/", "\\") + ";\n"
    last_import = list(re.finditer(r"#using\s+[^;]+;", imports, re.IGNORECASE))[-1]
    start, end = _function(code, "main")
    main = code[start:end]
    init = _one(main, r"\bzm_usermap\s*::\s*main\s*\(\s*\)\s*;", "stock Zombies entry point")
    callback = _one(main, r"\blevel\.zone_manager_init_func\s*=\s*&\s*(\w+)\s*;", "zone callback")
    manage = _one(
        main,
        r"\blevel\s+thread\s+zm_zonemgr\s*::\s*manage_zones\s*\(\s*(\w+)\s*\)\s*;",
        "zone manager startup",
    )
    if not init.end() <= callback.start() < manage.start():
        raise ValueError("Unexpected initialization order in map GSC")
    assignments = _mask(source[start:end], strings=False)
    _one(assignments, rf'\b{manage[1]}\s*\[\s*0\s*\]\s*=\s*"start_zone"\s*;', "initial start_zone")
    _, zone_end = _function(code, callback[1])
    precache = "".join(f'\n#precache( "model", "{name}" );' for name in art_assets.RUNTIME_MODELS)
    precache += "".join(f'\n#precache( "material", "{name}" );' for name in event_cards.MATERIALS)
    edits = [
        (last_import.end(), precache),
        (
            start + init.start(),
            "level.dog_rounds_allowed = true;\n    level.dog_setup_func = &neighbors_malik;\n    ",
        ),
        (start + manage.end(), "\n    level thread neighbors_draw();"),
        (zone_end, "\n" + zone_connections() + "\n"),
    ]
    for index, addition in sorted(edits, reverse=True):
        source = source[:index] + addition + source[index:]
    return _add_box_table(extra + source.rstrip("\n"), client=False) + "\n\n" + scripts()


def patch_zone(source):
    """Static furniture links through the map. Dynamic resources need explicit entries."""
    active = _mask(source, strings=False).replace("\\", "/")
    resources = [
        *(("xmodel", name) for name in art_assets.RUNTIME_MODELS),
        *(("image", event_cards.image_name(name)) for name in event_cards.MATERIALS),
        *(("material", name) for name in event_cards.MATERIALS),
        ("stringtable", weapon_assets.TABLE),
        *(("image", name) for name in weapon_assets.ICONS),
        *(("weapon", name) for name in weapon_assets.WEAPONS),
    ]
    for kind, name in resources:
        if re.search(rf'(?im)^\s*{kind}\s*,\s*"?{re.escape(name)}\b', active):
            raise ValueError(f"Existing {name} {kind} in the template zone. Use a fresh ZM Mod Level.")
    return source.rstrip("\n") + "\n" + "".join(f"{kind},{name}\n" for kind, name in resources)


def project_inputs():
    data = markers.read_json(PROJECT / "data/gameplay.json")
    markers.validate(data)
    art = stage_map.read_art(unpack((PROJECT / MAP).read_bytes()))
    edges = zone_connections()
    script = scripts()
    # Exercise the same brush writer and parser in offline mode. No substitute
    # game assets, prefab implementations or stock scripts are synthesized.
    entities = list(markers.gameplay_entities(data, None))
    source = iwmap.write_map([art.world.raw, *entities])
    test = stage_map.parse_map(source, "gameplay layer")
    stage_map._unique_ids(source)
    movers = [e.fields.get("targetname") for e in test.entities if e.kind == "script_brushmodel"]
    uses = [e.fields for e in test.entities if e.kind == "trigger_use"]
    if len(movers) != len(markers.LINKS) or len(uses) != 2 * len(markers.LINKS):
        raise ValueError("Expected two use triggers per door")
    for name in ("jukebox", "wunderfizz"):
        if script.count(f'nb_cabinet( "{name}", "nb_{name}",') != 1:
            raise ValueError(f"Missing cabinet binding for {name}")
    for door in data["doors"]:
        key = markers.LINKS[door["from"], door["to"]]
        target, flag = "nb_" + key, "nb_open_" + key
        sides = [use for use in uses if use.get("target") == target]
        if movers.count(target) != 1 or len(sides) != 2 or f'"{flag}"' not in edges or any(
            use.get("targetname") != "zombie_door"
            or use.get("script_flag") != flag
            or use.get("zombie_cost") != str(door["cost"])
            for use in sides
        ):
            raise ValueError(f"Unbound stock zombie door: {target}")
    count = sum(len(z["dog_spawns"]) for z in data["zones"])
    fields = [e.fields for e in test.entities]
    dogs = [f for f in fields if f.get("script_noteworthy") == "dog_location"]
    spawns = [f for f in fields if f.get("script_noteworthy") == "spawn_location"]
    if len(dogs) != count or sum(f.get("script_noteworthy") == "zombie_dog_spawner" for f in fields) != 1:
        raise ValueError("Incomplete stock dog setup")
    if any(f.get("script_noteworthy") == "riser_location" for f in fields):
        raise ValueError("Floor risers are prohibited")
    for window in data["windows"]:
        pair = [f for f in spawns if f.get("script_string") == "nb_w_" + window["id"]]
        if len(pair) != 2 or any(f.get("targetname") != window["zone"] + "_spawners" for f in pair):
            raise ValueError(f"Missing exterior lanes for {window['id']}")
    print(
        f"Source OK: {art.world.brushes} world brushes, 4 starts, {len(data['zones'])} zones, "
        f"{len(data['windows'])} windows, {len(spawns)} exterior starts, {count} dog locations, "
        f"{len(movers)} buyable doors."
    )
    return art, data


def _digest(data):
    if isinstance(data, music_assets.Recording):
        return data.digest
    return hashlib.sha256(data).hexdigest()


def _read(root, name):
    file = stage_map.safe_path(root, name)
    if not file.is_file():
        raise ValueError(
            f"Missing {file}. Check the Mod Tools root and create a fresh zm_neighbors ZM Mod Level."
        )
    return file.read_bytes()


def _load_backup(root, current):
    base = stage_map.safe_path(root, BACKUP)
    if not base.exists():
        return None, None
    manifest = markers.read_json(stage_map.safe_path(root, BACKUP + "/manifest.json"))
    if manifest.get("version") not in (1, 2, 3, VERSION) or not isinstance(manifest.get("files"), dict):
        raise ValueError(f"Invalid backup manifest in {base}")
    originals = {}
    for target in TARGETS:
        if manifest["version"] < {ZONE: 2, SZC: 3, CSC: 4}.get(target, 1) and target not in manifest["files"]:
            # Prior stagers didn't touch this file. Preserve it during restore,
            # then save it before the first change on upgrade.
            originals[target] = current[target]
            continue
        entry = manifest["files"].get(target)
        if not isinstance(entry, dict) or any(
            not re.fullmatch("[a-f0-9]{64}", str(entry.get(k, ""))) for k in ("original", "staged")
        ):
            raise ValueError(f"Invalid backup record for {target}")
        originals[target] = _read(root, BACKUP + "/" + Path(target).name)
        if _digest(originals[target]) != entry["original"]:
            raise ValueError(f"Backup checksum mismatch for {target}. No files changed.")
        if _digest(current[target]) not in (entry["original"], entry["staged"]):
            raise ValueError(
                f"Local edits detected in {target}. Preserve your work before restoring. "
                f"Originals are in {base}."
            )
    generated = manifest.get("generated", {})
    if not isinstance(generated, dict) or any(
        not _generated_target(name)
        or (manifest["version"] < 4 and name in weapon_assets.TARGETS)
        or not isinstance(digest, str)
        or not re.fullmatch("[a-f0-9]{64}", digest)
        for name, digest in generated.items()
    ):
        raise ValueError("Invalid generated asset record in the backup manifest")
    return originals, manifest


def _atomic_write(path, data):
    """Same-directory replacement also works across separate Steam libraries."""
    fd, temp = tempfile.mkstemp(prefix=".nb-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def _save_backup(root, originals, manifest, first):
    dest = root / BACKUP
    record = (json.dumps(manifest, indent=2) + "\n").encode("ascii")
    if first:
        with tempfile.TemporaryDirectory(prefix=".nb-backup-", dir=root) as temp:
            for name in TARGETS:
                _atomic_write(Path(temp) / Path(name).name, originals[name])
            _atomic_write(Path(temp) / "manifest.json", record)
            os.rename(temp, dest)
    else:
        old = _load_backup(root, originals)[1]["files"]
        for target in (ZONE, SZC, CSC):
            if target in old:
                continue
            name = BACKUP + "/" + Path(target).name
            existing = _existing(root, name)
            if existing not in (None, originals[target]):
                raise ValueError(f"Existing backup differs from {target}")
            _change(root, name, existing, originals[target])
        _atomic_write(dest / "manifest.json", record)
    _load_backup(root, originals)


@contextmanager
def _lock(root):
    path = root / LOCK
    try:
        path.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"Stager lock already exists: {path}. See docs/INSTALL.md for recovery.") from exc
    try:
        yield
    finally:
        path.rmdir()


def _existing(root, name):
    path = stage_map.safe_path(root, name)
    if not path.exists():
        return None
    if name.endswith(".wav") and name in music_assets.TARGETS:
        return music_assets.Recording.inspect(path)
    return path.read_bytes()


def _generated_target(name):
    return art_assets.is_target(name) or name in music_assets.TARGETS or name in weapon_assets.TARGETS


def _asset_state(root, previous, incoming):
    """New assets must be absent. We can only remove an unchanged staged file."""
    state = {}
    for name in sorted(previous.keys() | incoming.keys()):
        if not _generated_target(name):
            raise ValueError(f"Invalid staging target {name}")
        blob = _existing(root, name)
        if blob is not None:
            if name not in previous:
                raise ValueError(f"Pre-existing asset at {name}. Staging will not overwrite it.")
            if _digest(blob) != previous[name]:
                raise ValueError(f"Local edits detected in {name}. Preserve your work before restoring.")
        state[name] = blob
    return state


def _change(root, name, before, after):
    path = stage_map.safe_path(root, name)
    if _existing(root, name) != before:
        raise ValueError(f"{name} changed while staging. Close Radiant and APE and retry.")
    if before == after:
        return False
    if after is None:
        path.unlink()
    elif before is None:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Publish new files atomically without replacing a concurrent edit.
        # Temporary and final files live on the same Steam library volume.
        path = stage_map.safe_path(root, name)
        fd, temp = tempfile.mkstemp(prefix=".nb-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                if isinstance(after, music_assets.Recording):
                    after.copy_to(stream)
                else:
                    stream.write(after)
                stream.flush()
                os.fsync(stream.fileno())
            if os.name == "nt":
                os.rename(temp, path)  # On Windows, fails if the target exists.
            else:
                os.link(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)
    elif isinstance(before, music_assets.Recording) or isinstance(after, music_assets.Recording):
        raise ValueError(f"Refusing to replace a recording at {name}. Restore the previous stage first.")
    else:
        _atomic_write(path, after)
    return True


def _install(root, existing, desired):
    # During restore, keep a rollback copy on the same volume until all
    # edits succeed. Hard links cost no extra audio space on NTFS. The
    # fallback also streams, for libraries without hard-link support.
    removed = {name: track for name, track in existing.items()
               if isinstance(track, music_assets.Recording) and desired[name] is None}
    if not removed:
        return _install_checked(root, existing, desired)
    with tempfile.TemporaryDirectory(prefix=".nb-restore-", dir=root) as folder:
        before = dict(existing)
        for name, track in removed.items():
            saved = Path(folder) / track.path.name
            try:
                os.link(track.path, saved)
            except OSError:
                with saved.open("xb") as output:
                    track.copy_to(output)
            before[name] = music_assets.Recording(saved, track.digest)
        _install_checked(root, before, desired)


def _install_checked(root, existing, desired):
    changed = []
    try:
        for name, blob in desired.items():
            if _change(root, name, existing[name], blob):
                changed.append(name)
                if _existing(root, name) != blob:
                    raise OSError(f"Could not verify {name} after replacement")
    except (OSError, ValueError, KeyboardInterrupt) as exc:
        failed = []
        for name in reversed(changed):
            try:
                _change(root, name, desired[name], existing[name])
            except (ValueError, OSError):
                failed.append(name)
        if failed:
            raise OSError(
                f"{exc}. Incomplete rollback of {failed}. Use the backup in {root / BACKUP}."
            ) from exc
        raise


def _check_support_files(zone_source, client):
    zone = _mask(unpack(zone_source), strings=False).replace("\\", "/")
    _one(zone, r'(?m)^\s*sound\s*,\s*"?zm_neighbors"?\s*$', "map sound bank")
    for ext in ("gsc", "csc"):
        _one(
            zone,
            rf'(?m)^\s*scriptparsetree\s*,\s*"?scripts/zm/zm_neighbors\.{ext}"?\s*$',
            f"scriptparsetree for the map .{ext}",
        )
    _function(_mask(unpack(client)), "main")


def _fresh_sources(root):
    """Instantiate the owner's installed template without launching the editor."""
    source = stage_map.safe_path(root, TEMPLATE)
    if not source.is_dir():
        raise ValueError(f"Missing {source}. Choose the root of the installed BO3 Mod Tools.")
    actual = set()
    for directory, children, files in os.walk(source):
        for name in children + files:
            path = Path(directory) / name
            stage_map.safe_path(root, path.relative_to(root).as_posix())
        actual.update((Path(directory) / name).relative_to(source).as_posix() for name in files)
    if actual != set(TEMPLATE_FILES):
        raise ValueError("Unexpected ZM Mod Level contents. Use New in the installed Launcher instead.")
    files = {}
    for relative in TEMPLATE_FILES:
        dest = relative.replace("template", "zm_neighbors")
        blob = _read(root, f"{TEMPLATE}/{relative}")
        if not blob:
            raise ValueError(f"Empty local template input: {relative}")
        if not relative.endswith(".png"):
            blob = blob.replace(b"template", b"zm_neighbors")
        if dest == MAP:
            # New Radiant entities and brushes need new identities. Keep the
            # template's original encoding, spacing and line endings.
            blob = re.sub(
                rb'(?m)^(\s*guid\s+"\{)[\da-fA-F-]{36}(\}")',
                lambda match: match[1] + str(uuid.uuid4()).encode("ascii") + match[2],
                blob,
            )
        files[dest] = blob
    stage_map._template_factory(stage_map.parse_map(unpack(files[MAP]), "installed template"))
    _check_support_files(files[ZONE], files[CSC])
    patch_gsc(unpack(files[GSC]))  # Check hooks, leave the new level pristine.
    patch_csc(unpack(files[CSC]))
    return files


def new_level(root, *, apply=False):
    """Fallback for split Steam installs where the Launcher cannot find BO3."""
    root = root.resolve(strict=True)
    if not root.is_dir() or root == PROJECT:
        raise ValueError("Choose the Mod Tools installation directory, separate from this checkout.")

    def check_empty():
        for target in (MAP, "usermaps/zm_neighbors", BACKUP):
            path = stage_map.safe_path(root, target)
            if path.exists():
                raise ValueError(
                    f"Refusing to replace {path}. Use the normal staging dry run for an existing level."
                )

    check_empty()
    files = _fresh_sources(root)
    print(f"Fresh ZM Mod Level: {root / MAP} and {root / 'usermaps/zm_neighbors'}")
    if not apply:
        print("Dry run only. No files written.")
        return
    with _lock(root):
        check_empty()
        missing_parents = set()
        for name in files:
            folder = (root / name).parent
            while folder != root and not folder.exists():
                missing_parents.add(folder)
                folder = folder.parent
        created = []
        try:
            for folder in sorted(missing_parents, key=lambda p: len(p.parts)):
                folder.mkdir()
                created.append(folder)
            _install(root, dict.fromkeys(files), files)
        except (OSError, ValueError, KeyboardInterrupt):
            # Never remove an existing directory or any concurrent edits.
            for folder in reversed(created):
                try:
                    folder.rmdir()
                except OSError:
                    pass
            raise
    print("Created and verified the stock template. Now dry-run staging without --new-level.")


def stage(root, *, apply=False, restore=False, prefabs=None):
    root = root.resolve(strict=True)
    if not root.is_dir() or root == PROJECT or (root / MAP).resolve() == (PROJECT / MAP).resolve():
        raise ValueError("Choose the Mod Tools installation directory, separate from this checkout.")
    current = {name: _read(root, name) for name in TARGETS}
    originals, old = _load_backup(root, current)
    previous = (old or {}).get("generated", {})
    incoming = {}
    if restore:
        if not old:
            raise ValueError(f"No staging backup at {root / BACKUP}")
        desired = dict(originals)
    else:
        originals = originals or dict(current)
        _check_support_files(originals[ZONE], originals[CSC])
        gsc = patch_gsc(unpack(originals[GSC]))
        csc = patch_csc(unpack(originals[CSC]))
        weapon_assets.check_support(
            unpack(_read(root, "share/raw/" + weapon_assets.DEFAULT_TABLE)),
            unpack(_read(root, weapon_assets.COMMON)),
            unpack(_read(root, weapon_assets.EXAMPLE)),
        )
        template = stage_map.parse_map(unpack(originals[MAP]), "stock template")
        art, data = project_inputs()
        overrides = markers.read_json(prefabs) if prefabs else {}
        source, inventory, kept = stage_map.compose(art, template, data, root, overrides)
        incoming = dict(art_assets.convert(PROJECT, art))
        if incoming.keys() & weapon_assets.TARGETS:
            raise ValueError("Weapon images must be distinct from scenery and runtime textures")
        incoming.update(weapon_assets.files())
        slots = music_assets.library(PROJECT)
        sound_config = originals[SZC]
        if slots:
            incoming.update(music_assets.recordings(slots))
            header = unpack(_read(root, music_assets.ALIAS_DIR + "/user_aliases.csv")).partition("\n")[0]
            incoming[music_assets.CSV] = music_assets.aliases(header, slots)
            sound_config = repack(music_assets.patch_config(unpack(originals[SZC])), originals[SZC])
        desired = {
            MAP: repack(source, originals[MAP]),
            GSC: repack(gsc, originals[GSC]),
            CSC: repack(csc, originals[CSC]),
            ZONE: repack(patch_zone(unpack(originals[ZONE])), originals[ZONE]),
            SZC: sound_config,
        }
        print(f"Preserving stock world defaults and {kept} supplemental setup entities.")
        for role, name in inventory.items():
            print(f"  {role:14} {name}")
        manifest = {
            "version": VERSION,
            "files": {
                name: {"original": _digest(originals[name]), "staged": _digest(desired[name])}
                for name in TARGETS
            },
        }
        if incoming:
            manifest["generated"] = {name: _digest(blob) for name, blob in incoming.items()}
    assets = _asset_state(root, previous, incoming)
    if (
        not restore
        and old
        and manifest != old
        and (current != originals or any(v is not None for v in assets.values()))
    ):
        raise ValueError(
            "A different build is staged. First run --restore --apply, then stage the new build."
        )
    for name in TARGETS:
        action = "unchanged" if current[name] == desired[name] else "restore" if restore else "replace"
        print(f"  {action:14} {root / name} ({len(desired[name])} bytes)")
    if assets:
        verb = "remove" if restore else "create"
        count = sum(blob != incoming.get(name) for name, blob in assets.items())
        print(f"  {verb:14} {count} of {len(assets)} custom asset files under {root}")
        for path in (art_assets.MODELS, art_assets.TEXTURES, art_assets.GDT, music_assets.FOLDER,
                     music_assets.CSV, weapon_assets.GDT, weapon_assets.CSV):
            print(f"                  {path}")
        if restore:
            desired.update(dict.fromkeys(assets))
        else:
            # Do not expose the GDT or level until all of their inputs exist.
            desired = {**incoming, **desired}
        current.update(assets)
    if not apply:
        print(f"Dry run only. No files written. Backup location: {root / BACKUP}")
        return
    if current == desired:
        print("Already up to date. No writes needed.")
        return
    with _lock(root):
        if (
            any(_existing(root, name) != blob for name, blob in current.items())
            or _load_backup(root, current)[1] != old
        ):
            raise ValueError("The template or backup changed. Close Radiant and retry.")
        if not restore and old != manifest:
            _save_backup(root, originals, manifest, first=old is None)
        _install(root, current, desired)
    print(f"{'Restored' if restore else 'Staged'} and verified source files. Backup: {root / BACKUP}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="check the generated project without BO3")
    mode.add_argument("--bo3", type=Path, help="Mod Tools root containing map_source and usermaps")
    switch = parser.add_mutually_exclusive_group()
    switch.add_argument("--apply", action="store_true", help="back up and write (default: dry run)")
    switch.add_argument("--dry-run", action="store_true", help="report the plan only (default)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--restore", action="store_true", help="restore the map, scripts and zone files and remove unchanged assets"
    )
    action.add_argument(
        "--new-level", action="store_true", help="create only a fresh zm_neighbors from the installed ZM template"
    )
    parser.add_argument("--prefabs", type=Path, help="local stock prefab path and alignment overrides")
    args = parser.parse_args(argv)
    if args.check and (args.apply or args.restore or args.prefabs or args.new_level):
        parser.error("--apply, --restore, --new-level and --prefabs require --bo3")
    if (args.restore or args.new_level) and args.prefabs:
        parser.error("--restore and --new-level do not read prefabs")
    try:
        if args.check:
            art, _ = project_inputs()
            art_assets.convert(PROJECT, art)
            weapon_assets.files()
            print(f"Mystery Box OK: {len(weapon_assets.VARIANTS)} pairs, {len(weapon_assets.ICONS)} HUD images, "
                  f"{len(weapon_assets.references())} common references to check during staging.")
            print(f"Jukebox OK: {len(music_assets.library(PROJECT))} local tracks, {music_assets.SLOTS} titles.")
            print("Offline source checks only. Native prefabs, compilation and play require Mod Tools.")
        elif args.new_level:
            new_level(args.bo3, apply=args.apply)
        else:
            stage(args.bo3, apply=args.apply, restore=args.restore, prefabs=args.prefabs)
    except (OSError, ValueError) as error:
        print(f"stage: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
