"""Exercise the release path with invented build products and no game installation."""

import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from tools import build_windows as native
from tools import stage

ROOT = Path(__file__).resolve().parents[1]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def link(zone, tag):
    for name in (
        "loadingimage.png",
        "previewimage.png",
        "zm_neighbors.ff",
        "zm_neighbors.xpak",
        "en_zm_neighbors.ff",
        "en_zm_neighbors.xpak",
    ):
        write(zone / name, tag + name.encode("ascii"))
    for lang in ("all", "en"):
        for suffix in ("sabl", "sabs"):
            write(zone / f"snd/{lang}/zm_neighbors.{lang}.{suffix}", tag)


class WindowsBuild(unittest.TestCase):
    def setUp(self):
        (ROOT / "build").mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=ROOT / "build")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.root = self.work / "Mod Tools 455130"
        self.game = self.work / "Local Game"
        self.zone = self.root / native.MAP_DIR / "zone"
        self.installed = self.game / native.MAP_DIR
        self.info = write(self.work / "gameplay/usermap.info", b"menu text")
        write(self.game / "BlackOps3.exe", b"placeholder")
        self.commands = native._commands(self.root, "english", False)
        for _, args, _ in self.commands:
            write(args[0], b"placeholder")
        self.calls = []
        checker = patch.object(native.check_navmesh, "check")
        self.check_nav = checker.start()
        self.addCleanup(checker.stop)
        for stub in (patch.object(stage, "PROJECT", self.work), redirect_stdout(StringIO())):
            stub.__enter__()
            self.addCleanup(stub.__exit__, None, None, None)

    def fake_tool(self, args, **options):
        action, command, output = self.commands[len(self.calls)]
        self.assertEqual(args, command)
        self.assertEqual(options["cwd"], args[0].parent)
        self.assertEqual(options["env"]["TA_GAME_PATH"], str(self.root) + "\\")
        self.assertEqual(options["env"]["TA_TOOLS_PATH"], str(self.root) + "\\")
        self.assertEqual(options["env"]["TA_LOCAL_ASSET_CACHE"], str(self.root / "share/assetconvert") + "\\")
        self.assertNotIn("shell", options)
        if action == "link":
            link(self.zone, b"new")
        else:
            for target in output:
                write(target, b"refreshed")
        self.calls.append(action)
        options["stdout"].write(b"done")
        return subprocess.CompletedProcess(args, 0)

    def build(self, game, *, side_effect=None):
        with (
            patch.object(stage, "stage"),
            patch.object(native, "_staged"),
            patch.object(native, "_check_idle"),
            patch.object(subprocess, "run", side_effect=side_effect or self.fake_tool),
        ):
            native.build(self.root, game=game, apply=True)

    def test_full_build_separate_game_and_retained_backup(self):
        link(self.installed / "zone", b"previous")
        old = native._existing(self.game)
        self.build(self.game)
        self.assertEqual(self.calls, ["index", "compile", "light", "link"])
        self.check_nav.assert_called_once_with(
            self.root / (native.RAW + "_navmesh.hkt"), self.work / "data/gameplay.json"
        )
        self.assertEqual(len(native._existing(self.game)), 11)
        self.assertEqual((self.installed / "usermap.info").read_bytes(), self.info.read_bytes())
        self.assertEqual(native._package(self.installed / "zone"), native._package(self.zone))
        backups = list((self.game / native.PREVIOUS).glob("*/zm_neighbors"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(native._package(backups[0], installed=True), old)
        self.assertFalse((self.root / stage.LOCK).exists())
        self.assertEqual(len(list((self.work / "build/native").glob("*.log"))), 4)

    def test_disconnected_stairs_stop_before_lighting_or_install(self):
        link(self.installed / "zone", b"previous")
        before = native._existing(self.game)
        self.check_nav.side_effect = ValueError("no direct path down the courtyard stairs")
        with self.assertRaisesRegex(ValueError, "courtyard stairs"):
            self.build(self.game)
        self.assertEqual(self.calls, ["index", "compile"])
        self.assertEqual(native._existing(self.game), before)
        self.assertFalse((self.root / stage.LOCK).exists())

    def test_first_install_repeat_and_preservation_of_edits(self):
        link(self.zone, b"first")
        native._install(self.zone, self.game, self.info, None)
        first = native._existing(self.game)
        native._install(self.zone, self.game, self.info, first)
        self.assertFalse((self.game / native.PREVIOUS).exists())
        write(self.installed / "usermap.info", b"hand edited")
        with self.assertRaisesRegex(ValueError, "changed during"):
            native._install(self.zone, self.game, self.info, first)
        self.assertEqual((self.installed / "usermap.info").read_bytes(), b"hand edited")

    def test_all_files_are_flushed_before_the_live_copy_changes(self):
        link(self.installed / "zone", b"old")
        before = native._existing(self.game)
        link(self.zone, b"new")
        target = self.zone / "zm_neighbors.xpak"
        target.write_bytes(b"a" * (1024 * 1024 + 17))
        sizes = []

        def record(fd):
            self.assertEqual(native._existing(self.game), before)
            sizes.append(os.fstat(fd).st_size)

        with patch.object(native.os, "fsync", record):
            native._install(self.zone, self.game, self.info, before)
        expected = [p.stat().st_size for p in self.zone.rglob("*") if p.is_file()]
        self.assertCountEqual(sizes, expected + [self.info.stat().st_size])
        self.assertEqual(native._package(self.installed / "zone"), native._package(self.zone))

    def test_flush_error_leaves_the_game_and_backups_untouched(self):
        link(self.installed / "zone", b"old")
        before = native._existing(self.game)
        link(self.zone, b"new")
        with (
            patch.object(native.os, "fsync", side_effect=OSError("disk unavailable")),
            self.assertRaisesRegex(OSError, "disk unavailable"),
        ):
            native._install(self.zone, self.game, self.info, before)
        self.assertEqual(native._existing(self.game), before)
        self.assertFalse((self.game / native.PREVIOUS).exists())
        self.assertFalse(list(self.game.glob(".neighbors-*")))

    def test_shared_folder_respects_custom_menu_file(self):
        write(self.root / "BlackOps3.exe", b"placeholder")
        menu = write(self.root / native.MAP_DIR / "usermap.info", b"custom")
        self.build(self.root)
        self.assertEqual(menu.read_bytes(), b"custom")
        self.assertFalse((self.root / native.PREVIOUS).exists())

    def test_missing_language_pair_and_unknown_files_block_copy(self):
        link(self.zone, b"test")
        (self.zone / "en_zm_neighbors.xpak").unlink()
        with self.assertRaisesRegex(ValueError, "unexpected package"):
            native._install(self.zone, self.game, self.info, None)
        self.assertFalse(self.installed.exists())
        link(self.installed / "zone", b"test")
        extra = write(self.installed / "scripts/custom.gsc", b"my work")
        with self.assertRaisesRegex(ValueError, "custom.gsc"):
            self.build(self.game)
        self.assertEqual(self.calls, [])
        self.assertEqual(extra.read_bytes(), b"my work")

    def test_no_install_on_stale_nav_or_reported_error(self):
        link(self.installed / "zone", b"old")
        before = native._existing(self.game)
        for error in (b"", b"^1ERROR: failed to convert", b"UNRECOVERABLE ERROR"):
            with self.subTest(error=error):
                self.calls.clear()
                nav = write(self.root / (native.RAW + "_navmesh.hkt"), b"stale")

                def problem(args, error=error, **options):
                    if not error and args[0].name == "cod2map64.exe":
                        write(args[-1], b"new map")
                        return subprocess.CompletedProcess(args, 0)
                    options["stdout"].write(error)
                    return self.fake_tool(args, **options)

                with self.assertRaisesRegex(ValueError, "fresh|reported an error"):
                    self.build(self.game, side_effect=problem)
                self.assertEqual(nav.read_bytes(), b"stale")
                self.assertEqual(native._existing(self.game), before)
                self.assertFalse((self.root / stage.LOCK).exists())
                self.assertNotIn("link", self.calls)

    def test_relink_is_limited_to_known_first_pass_diagnostics(self):
        primary = b'Linking "zm_neighbors" (test): processing...done: 4s\r\n'
        localized = b"^1ERROR: Failed to link localized fastfile 'zm_neighbors' for english.\r\n"
        dropped = b"^3DROPPED VERTS. 1 warnings\r\n"
        complete = b'Linking "en_zm_neighbors" (test): processing...done: 1s\r\n'
        self.assertTrue(native._retryable_link(primary + localized, 1))
        self.assertTrue(native._retryable_link(primary + dropped + complete, 1))
        self.assertFalse(native._retryable_link(primary + dropped, 1))
        self.assertFalse(native._retryable_link(primary + dropped + b"cleanup done: 1s", 1))
        self.assertFalse(native._retryable_link(primary + dropped + complete, 0))
        self.assertFalse(native._retryable_link(primary + complete, 1))
        for fatal in (b"script compile error", b"^1ERROR: bad model", b"FATAL: test"):
            self.assertFalse(native._retryable_link(primary + fatal + b"\n" + localized, 1))

    def test_retry_requires_a_fresh_success_and_keeps_both_logs(self):
        old = b"previous"
        link(self.installed / "zone", old)
        first = native._existing(self.game)
        report = (b'Linking "zm_neighbors" (test): processing...done: 4s\n'
                  b"^1ERROR: Failed to link localized fastfile 'zm_neighbors' for english.\n")
        cases = ("fail", "stale", "stale language", "success")
        for result in cases:
            with self.subTest(result=result):
                self.calls.clear()

                def simulate(args, **options):
                    if args[0].name != "linker_modtools.exe":
                        return self.fake_tool(args, **options)
                    self.calls.append("link")
                    if len(self.calls) == 4 or result == "fail":
                        link(self.zone, b"not deployable")
                        for name in ("zm_neighbors.ff", "en_zm_neighbors.ff"):
                            os.utime(self.zone / name, (1000000000, 1000000000))
                        options["stdout"].write(report)
                        return subprocess.CompletedProcess(args, 1)
                    if result == "stale language":
                        write(self.zone / "zm_neighbors.ff", b"only the main file changed")
                    elif result == "success":
                        link(self.zone, b"verified")
                    return subprocess.CompletedProcess(args, 0)

                if result == "success":
                    self.build(self.game, side_effect=simulate)
                    self.assertTrue((self.installed / "zone/zm_neighbors.ff").read_bytes().startswith(b"verified"))
                else:
                    with self.assertRaisesRegex(ValueError, "fresh|reported an error"):
                        self.build(self.game, side_effect=simulate)
                    self.assertEqual(native._existing(self.game), first)
                self.assertEqual(self.calls, ["index", "compile", "light", "link", "link"])
        logs = self.work / "build/native"
        self.assertEqual(len(list(logs.glob("*-link.log"))), len(cases))
        self.assertEqual(len(list(logs.glob("*-link-retry.log"))), len(cases))

    def test_swap_failure_returns_last_playable_copy(self):
        link(self.installed / "zone", b"old")
        before = native._existing(self.game)
        link(self.zone, b"new")
        rename = Path.rename

        def fail(path, to):
            if to == self.installed and native.PREVIOUS not in path.parts:
                raise PermissionError("busy")
            return rename(path, to)

        with patch.object(Path, "rename", fail), self.assertRaisesRegex(PermissionError, "busy"):
            native._install(self.zone, self.game, self.info, before)
        self.assertEqual(native._existing(self.game), before)

    def test_busy_game_and_invalid_options(self):
        tasks = subprocess.CompletedProcess([], 0, stdout=b'"BlackOps3.exe","257"\r\n')
        with (
            patch.object(native.sys, "platform", "win32"),
            patch.object(subprocess, "run", return_value=tasks),
            self.assertRaisesRegex(ValueError, "BlackOps3.exe"),
        ):
            native._check_idle()
        with self.assertRaisesRegex(ValueError, "language"):
            native._commands(self.root, "en --other", False)
        self.assertIn("+high", self.commands[2][1])
        self.assertIn("+low", native._commands(self.root, "english", True)[2][1])

    @unittest.skipIf(os.name == "nt", "Unprivileged Windows accounts cannot always make links")
    def test_refuse_linked_destinations(self):
        other = self.work / "unrelated"
        other.mkdir()
        (self.game / "usermaps").symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "link or junction"):
            self.build(self.game)
        self.assertEqual(list(other.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
