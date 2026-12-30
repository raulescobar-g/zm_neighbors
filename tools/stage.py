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
from contextlib import contextmanager
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from . import art_assets, iwmap, stage_map
    from . import stage_markers as markers
else:
    import art_assets
    import iwmap
    import stage_map
    import stage_markers as markers


PROJECT = Path(__file__).resolve().parents[1]
MAP = "map_source/zm/zm_neighbors.map"
GSC = "usermaps/zm_neighbors/scripts/zm/zm_neighbors.gsc"
CSC = "usermaps/zm_neighbors/scripts/zm/zm_neighbors.csc"
ZONE = "usermaps/zm_neighbors/zone_source/zm_neighbors.zone"
TARGETS = (MAP, GSC)
BACKUP = ".zm_neighbors-backup"
LOCK = ".zm_neighbors-stage.lock"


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
        raise ValueError(f"Expected one {name}() in the fresh map GSC")
    start = found[0].end()
    depth = 1
    for i in range(start, len(code)):
        if code[i] == "{":
            depth += 1
        elif code[i] == "}":
            depth -= 1
            if depth == 0:
                return start, i
    raise ValueError(f"Missing closing brace for {name}() in GSC")


def _one(code, pattern, description):
    found = list(re.finditer(pattern, code, re.IGNORECASE))
    if len(found) != 1:
        raise ValueError(f"Expected one {description} in the locally generated ZM Mod Level")
    return found[0]


def script_additions():
    script = (PROJECT / "gameplay/circuit.gsc").read_text(encoding="ascii")
    _function(_mask(script), "neighbors_circuit")
    edges = [
        f'    zm_zonemgr::add_adjacent_zone( "{a}", "{b}", "nb_open_{key}" );'
        for (a, b), key in markers.LINKS.items()
    ]
    return script, "\n".join(edges)


def patch_gsc(source):
    code = _mask(source)
    if re.search(
        r"\bneighbors_circuit\b|\badd_adjacent_zone\s*\(|\blevel\.dog_rounds_allowed\s*=", code, re.IGNORECASE
    ):
        raise ValueError("Found gameplay edits in the map GSC. Start from a fresh ZM Mod Level.")
    for module in ("zm/zm_usermap", "zm/_zm_zonemgr", "zm/_zm_utility", "shared/flag_shared"):
        _one(code.replace("\\", "/"), r"#using\s+scripts/" + module + r"\s*;", f"#using scripts/{module}")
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
    quest, edges = script_additions()
    edits = [
        (start + init.start(), "level.dog_rounds_allowed = false;\n    "),
        (start + manage.end(), "\n    level thread neighbors_circuit();"),
        (zone_end, "\n" + edges + "\n"),
    ]
    for offset, addition in sorted(edits, reverse=True):
        source = source[:offset] + addition + source[offset:]
    return source.rstrip("\n") + "\n\n" + quest


def project_inputs():
    data = markers.read_json(PROJECT / "data/gameplay.json")
    markers.validate(data)
    art = stage_map.read_art(unpack((PROJECT / MAP).read_bytes()))
    quest, edges = script_additions()
    # Exercise the same brush writer and parser in offline mode. No substitute
    # game assets, prefab implementations or stock scripts are synthesized.
    entities = list(markers.gameplay_entities(data, None))
    source = iwmap.write_map([art.world.raw, *entities])
    test = stage_map.parse_map(source, "gameplay layer")
    stage_map._unique_ids(source)
    names = [e.fields.get("targetname") for e in test.entities]
    for name in (
        "nb_device_1",
        "nb_device_2",
        "nb_device_3",
        "nb_device_4",
        "nb_device_5",
        "nb_return",
        "nb_return_hint",
    ):
        if names.count(name) != 1 or f'"{name}"' not in quest:
            raise ValueError(f"Missing or duplicate quest binding: {name}")
    for door in test.entities:
        if door.fields.get("targetname") == "zombie_door" and (
            names.count(door.fields["target"]) != 1 or door.fields["script_flag"] not in edges
        ):
            raise ValueError("Unbound stock zombie door")
    if '"nb_open_return"' not in edges or '"nb_open_return"' not in quest:
        raise ValueError("Missing return connection")
    count = sum(len(z["spawns"]) for z in data["zones"])
    print(
        f"Source OK: {art.world.brushes} world brushes, 4 starts, {len(data['zones'])} zones, "
        f"{count} risers, 6 purchases, 5 resets and a return shutter."
    )
    return art, data


def _digest(data):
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
    if manifest.get("version") != 1 or not isinstance(manifest.get("files"), dict):
        raise ValueError(f"Invalid backup manifest in {base}")
    originals = {}
    for target in TARGETS:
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
        not art_assets.is_target(name)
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
    return path.read_bytes() if path.exists() else None


def _asset_state(root, previous, incoming):
    """New assets must be absent. We can only remove an unchanged staged file."""
    state = {}
    for name in sorted(previous.keys() | incoming.keys()):
        if not art_assets.is_target(name):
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
                stream.write(after)
                stream.flush()
                os.fsync(stream.fileno())
            if os.name == "nt":
                os.rename(temp, path)  # On Windows, fails if the target exists.
            else:
                os.link(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)
    else:
        _atomic_write(path, after)
    return True


def _install(root, existing, desired):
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


def _check_support_files(root):
    zone = _mask(unpack(_read(root, ZONE)), strings=False).replace("\\", "/")
    for ext in ("gsc", "csc"):
        _one(
            zone,
            rf'(?m)^\s*scriptparsetree\s*,\s*"?scripts/zm/zm_neighbors\.{ext}"?\s*$',
            f"scriptparsetree for the map .{ext}",
        )
    _function(_mask(unpack(_read(root, CSC))), "main")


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
        _check_support_files(root)
        originals = originals or dict(current)
        gsc = patch_gsc(unpack(originals[GSC]))
        template = stage_map.parse_map(unpack(originals[MAP]), "stock template")
        art, data = project_inputs()
        overrides = markers.read_json(prefabs) if prefabs else {}
        source, inventory, kept = stage_map.compose(art, template, data, root, overrides)
        incoming = art_assets.convert(PROJECT, art)
        desired = {MAP: repack(source, originals[MAP]), GSC: repack(gsc, originals[GSC])}
        print(f"Preserving stock world defaults and {kept} supplemental setup entities.")
        for role, name in inventory.items():
            print(f"  {role:14} {name}")
        manifest = {
            "version": 1,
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
        for path in (art_assets.MODELS, art_assets.TEXTURES, art_assets.GDT):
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
    parser.add_argument(
        "--restore", action="store_true", help="restore the local map and GSC and remove unchanged staged art"
    )
    parser.add_argument("--prefabs", type=Path, help="local stock prefab path and alignment overrides")
    args = parser.parse_args(argv)
    if args.check and (args.apply or args.restore or args.prefabs):
        parser.error("--apply, --restore and --prefabs require --bo3")
    if args.restore and args.prefabs:
        parser.error("--restore does not read prefabs")
    try:
        if args.check:
            art, _ = project_inputs()
            art_assets.convert(PROJECT, art)
            print("Offline source checks only. Native prefabs, compilation and play require Mod Tools.")
        else:
            stage(args.bo3, apply=args.apply, restore=args.restore, prefabs=args.prefabs)
    except (OSError, ValueError) as error:
        print(f"stage: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
