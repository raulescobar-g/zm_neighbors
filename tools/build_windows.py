#!/usr/bin/env python3
"""Compile an already staged Neighbors map with the owner's Windows Mod Tools."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from . import check_navmesh, stage
    from .stage_map import safe_path
else:
    import check_navmesh
    import stage
    from stage_map import safe_path

NAME = "zm_neighbors"
MAP_DIR = f"usermaps/{NAME}"
RAW = f"share/raw/maps/zm/{NAME}"
PREVIOUS = ".zm_neighbors-previous"
FAILED = re.compile(
    rb"\^1ERROR:|^\s*(?:\*+\s*)?(?:ERROR:|FATAL\b|UNRECOVERABLE\b)|\bscript compile error",
    re.IGNORECASE | re.MULTILINE,
)


def _hash(path):
    result = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def _check_idle():
    if sys.platform != "win32":
        raise ValueError("Run --apply in a signed-in Windows desktop session.")
    utility = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/tasklist.exe"
    processes = subprocess.run([utility, "/FO", "CSV", "/NH"], capture_output=True, check=False)
    if processes.returncode:
        raise ValueError("Could not check for a running game or editor.")
    busy = re.search(
        rb'^"((?:BlackOps3|modlauncher|cod2map64|radiant_modtools|asseteditor_modtools|linker_modtools|gdtdb)\.exe)"',
        processes.stdout,
        re.IGNORECASE | re.MULTILINE,
    )
    if busy:
        raise ValueError(f"Close {busy[1].decode('ascii')} before continuing.")


def _staged(root):
    """Require the complete install, including both scripts and all box pairs."""
    current = {key: stage._read(root, key) for key in stage.TARGETS}
    base, record = stage._load_backup(root, current)
    if not record or record["version"] != stage.VERSION or not record.get("generated"):
        raise ValueError("Stage the current project with tools/stage.py --apply first.")
    for key in stage.TARGETS:
        if stage._digest(current[key]) != record["files"][key]["staged"]:
            raise ValueError(f"Not fully staged: {key}")
    for key, patch in ((stage.GSC, stage.patch_gsc), (stage.CSC, stage.patch_csc), (stage.ZONE, stage.patch_zone)):
        clean = patch(stage.unpack(base[key]))
        if stage.repack(clean, base[key]) != current[key]:
            raise ValueError(f"The staged {key} differs from this checkout. Restore and stage again.")
    for key, data in stage.weapon_assets.files().items():
        if record["generated"].get(key) != stage._digest(data):
            raise ValueError(f"Missing or outdated Mystery Box asset: {key}")
    # The selector's script only includes duration and alias. A different
    # recording of exactly the same length must still force a clean re-stage.
    music = stage.music_assets
    local = music.library(stage.PROJECT)
    expected_audio = {}
    if local:
        header = stage.unpack(stage._read(root, music.ALIAS_DIR + "/user_aliases.csv")).partition("\n")[0]
        expected_audio[music.CSV] = stage._digest(music.aliases(header, local))
        for slot, (path, _) in local.items():
            expected_audio[f"{music.FOLDER}/{music.SONGS[slot]}.wav"] = _hash(path)
    staged_audio = {k: v for k, v in record["generated"].items() if k in music.TARGETS}
    if staged_audio != expected_audio:
        raise ValueError("The jukebox library changed. Restore and stage again.")
    for key, expected in record["generated"].items():
        if _hash(safe_path(root, key)) != expected:
            raise ValueError(f"Changed staged asset: {key}")


def _package(directory, *, installed=False):
    """Recognize only Neighbors, including the matching localized sound banks."""
    files = {}
    for item in directory.rglob("*"):
        key = item.relative_to(directory).as_posix()
        path = safe_path(directory, key)
        if path.is_file():
            files[key] = path
    prefix = "zone/" if installed else ""
    needed = {prefix + n for n in ("loadingimage.png", "previewimage.png", NAME + ".ff", NAME + ".xpak")}
    languages = {
        match[1] for name in files if (match := re.fullmatch(prefix + r"([a-z]{2,5})_zm_neighbors\.ff", name))
    }
    if not languages:
        raise ValueError(f"No localized Neighbors fastfile in {directory}")
    for language in languages:
        needed.update(f"{prefix}{language}_{NAME}.{ext}" for ext in ("ff", "xpak"))
    for language in languages | {"all"}:
        needed.update(f"{prefix}snd/{language}/{NAME}.{language}.{ext}" for ext in ("sabl", "sabs"))
    if installed and "usermap.info" in files:
        needed.add("usermap.info")
    if files.keys() != needed:
        raise ValueError(
            f"Missing or unexpected package files in {directory}: {sorted(needed ^ files.keys())}"
        )
    for key, path in files.items():
        if key.endswith((".ff", ".xpak")) and not path.stat().st_size:
            raise ValueError(f"Empty build product: {path}")
    return {key: _hash(path) for key, path in files.items()}


def _existing(game):
    destination = safe_path(game, MAP_DIR)
    return _package(destination, installed=True) if destination.exists() else None


def _install(zone, game, info, before):
    """Swap a verified package on the destination volume. Keep the old copy intact."""
    live = safe_path(game, MAP_DIR)
    expected = {"zone/" + key: value for key, value in _package(zone).items()}
    expected["usermap.info"] = _hash(info)
    if before == expected and _existing(game) == before:
        print("Installed copy already matches the new build.")
        return
    with tempfile.TemporaryDirectory(prefix=".neighbors-", dir=game) as temp:
        prepared = Path(temp) / NAME
        for key in expected:
            source = info if key == "usermap.info" else safe_path(zone, key.removeprefix("zone/"))
            output = prepared / key
            output.parent.mkdir(parents=True, exist_ok=True)
            # A read-back can hit the Windows file cache before a large XPAK
            # reaches disk. Finish each write before verifying or swapping.
            with source.open("rb") as src, output.open("xb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
                dst.flush()
                os.fsync(dst.fileno())
            shutil.copystat(source, output)
        if _package(prepared, installed=True) != expected:
            raise ValueError("Copy verification failed. The playable map was left alone.")
        if _existing(game) != before:
            raise ValueError("The local map changed during the build. It was left alone.")
        live.parent.mkdir(parents=True, exist_ok=True)
        backup = None
        if before is not None:
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = safe_path(game, f"{PREVIOUS}/{timestamp}/{NAME}")
            backup.parent.mkdir(parents=True)
            live.rename(backup)
            print(f"Previous local copy retained at {backup}")
        try:
            prepared.rename(live)
            if _existing(game) != expected:
                raise ValueError("Installed file verification failed.")
        except (OSError, ValueError, KeyboardInterrupt):
            if not prepared.exists() and live.exists():
                live.rename(prepared)
            if backup is not None and not live.exists():
                backup.rename(live)
            raise
        print(f"Verified {len(expected)} files at {live}")


def _commands(root, language, quick):
    if not re.fullmatch("[a-z]+", language):
        raise ValueError("Use a lower-case tool language name such as english.")
    source = safe_path(root, stage.MAP)
    bsp = safe_path(root, RAW + ".d3dbsp")
    nav = safe_path(root, RAW + "_navmesh.hkt")
    led = safe_path(root, RAW + ".led")
    fastfiles = [safe_path(root, f"{MAP_DIR}/zone/{NAME}.ff")]
    # The English child link can fail after writing the main fastfile.
    # A stale localized file from a previous build may still be present.
    if language == "english":
        fastfiles.append(safe_path(root, f"{MAP_DIR}/zone/en_{NAME}.ff"))
    index = safe_path(root, "gdtdb/gdtdb.exe")
    compiler = safe_path(root, "bin/cod2map64.exe")
    radiant = safe_path(root, "bin/radiant_modtools.exe")
    linker = safe_path(root, "bin/linker_modtools.exe")
    return [
        ("index", [index, "/update"], []),
        (
            "compile",
            [compiler, "-platform", "pc", "-navmesh", "-navvolume", "-loadFrom", source, bsp],
            [bsp, nav],
        ),
        (
            "light",
            [
                radiant,
                "-ledSilent",
                "+low" if quick else "+high",
                "+localprobes",
                "+forceclean",
                "+recompute",
                source,
            ],
            [led],
        ),
        ("link", [linker, "-language", language, "-modsource", NAME], fastfiles),
    ]


def _retryable_link(output, returncode):
    """The base linker sometimes needs a second pass after populating its cache."""
    if b'Linking "zm_neighbors"' not in output or b"done:" not in output:
        return False
    localized = re.compile(
        rb"(?m)^\^1ERROR: Failed to link localized fastfile 'zm_neighbors' for [a-z]+\.\r?$"
    )
    if FAILED.search(localized.sub(b"", output)):
        return False
    if localized.search(output):
        return True
    # A first conversion with dropped vertices has also returned nonzero
    # after both link stages reported completion. Never install that result.
    child = re.search(rb'Linking "[a-z]{2,5}_zm_neighbors"', output)
    return bool(
        returncode and b"^3DROPPED VERTS." in output and child
        and b"done:" in output[:child.start()] and b"done:" in output[child.end():]
    )


def _run_step(root, operation, args, products, log, *, retry=True):
    env = os.environ.copy()
    env.update(
        TA_GAME_PATH=str(root) + "\\",
        TA_TOOLS_PATH=str(root) + "\\",
        TA_LOCAL_ASSET_CACHE=str(safe_path(root, "share/assetconvert")) + "\\",
    )
    old = {path: path.stat().st_mtime_ns if path.is_file() else None for path in products}
    print(f"{operation} -> {log}", flush=True)
    with log.open("xb") as output:
        result = subprocess.run(
            args,
            cwd=args[0].parent,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            check=False,
        )
    report = log.read_bytes()
    if result.returncode or FAILED.search(report):
        if retry and operation == "link" and _retryable_link(report, result.returncode):
            _check_idle()
            _staged(root)
            print(f"First link exited with code {result.returncode}. Retrying once with cached assets.", flush=True)
            second = log.with_name(log.stem + "-retry.log")
            return _run_step(root, operation, args, products, second, retry=False)
        raise ValueError(f"{operation} reported an error (exit {result.returncode}). Inspect {log}")
    for path in products:
        if not path.is_file() or not path.stat().st_size or path.stat().st_mtime_ns == old[path]:
            raise ValueError(f"{operation} did not produce a fresh {path.name}. Inspect {log}")


def build(root, *, game=None, language="english", quick=False, apply=False, prefabs=None):
    root = root.resolve(strict=True)
    if game is not None:
        game = game.resolve(strict=True)
        if not safe_path(game, "BlackOps3.exe").is_file():
            raise ValueError("Choose the Steam game directory containing BlackOps3.exe.")
    split = game is not None and game != root
    # Recompute the dry-run plan against this checkout. A different map,
    # marker set, prefab override, script or texture requires a fresh stage.
    stage.stage(root, prefabs=prefabs)
    _staged(root)
    commands = _commands(root, language, quick)
    for operation, args, _ in commands:
        if not args[0].is_file():
            raise ValueError(f"Missing tool: {args[0]}")
        print(f"  {operation:10} {subprocess.list2cmdline(args)}")
    info = safe_path(stage.PROJECT, "gameplay/usermap.info")
    if not info.is_file():
        raise ValueError("Missing gameplay/usermap.info")
    before = None
    if split:
        before = _existing(game)
        print(f"Separate game install at {game / MAP_DIR}")
        if before:
            print(f"Previous copy will be kept under {game / PREVIOUS}")
    if not apply:
        print("Dry run. No tools started or files written.")
        return
    _check_idle()
    logs = safe_path(stage.PROJECT, "build/native")
    logs.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    with stage._lock(root):
        for operation, args, products in commands:
            if operation == "light":
                print("If Radiant asks to save the generated source after exporting, choose No.", flush=True)
            if operation in ("index", "link"):
                _staged(root)
            _run_step(root, operation, args, products, logs / f"{stamp}-{operation}.log")
            if operation == "compile":
                check_navmesh.check(safe_path(root, RAW + "_navmesh.hkt"), stage.PROJECT / "data/gameplay.json")
        _staged(root)
        _check_idle()
        zone = safe_path(root, MAP_DIR + "/zone")
        if split:
            _install(zone, game, info, before)
        else:
            print(f"Verified {len(_package(zone))} linked files at {zone}")
            if game is not None and stage._existing(root, MAP_DIR + "/usermap.info") is None:
                stage._change(root, MAP_DIR + "/usermap.info", None, info.read_bytes())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--bo3", required=True, type=Path, help="root of the staged BO3 Mod Tools installation"
    )
    parser.add_argument("--game", type=Path, help="also install for play in this local BO3 game directory")
    parser.add_argument("--prefabs", type=Path, help="same optional overrides used with stage.py")
    parser.add_argument("--language", default="english", help="installed game language (default english)")
    parser.add_argument("--quick", action="store_true", help="low lighting quality for iteration")
    parser.add_argument("--apply", action="store_true", help="build and write files (default dry run)")
    args = parser.parse_args(argv)
    try:
        build(
            args.bo3,
            game=args.game,
            language=args.language,
            quick=args.quick,
            apply=args.apply,
            prefabs=args.prefabs,
        )
    except (OSError, ValueError) as error:
        print(f"Build stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
