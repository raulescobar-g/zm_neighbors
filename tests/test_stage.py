"""Offline staging checks. Fixtures are invented, never copied from a game."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from tools import art_assets, build_windows, iwmap, stage
from tools import stage_map as maps
from tools import stage_markers as markers

ROOT = Path(__file__).resolve().parents[1]


def fake_map(key, entities, *, original=False):
    world = iwmap.entity(
        key + "/world",
        "worldspawn",
        {"ssi": key, "gravity": "770"} if original else {"ssi": key},
        [iwmap.box([0, 0, -10, 200, 400, 0], key)],
    )
    return iwmap.write_map([world, *entities])


def write(root, name, contents):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents.encode("utf-8") if isinstance(contents, str) else contents)
    return path


def dummy_server():
    # Deliberately unlike the stock script. Only the public hook names
    # and syntax matter. Exercise nested braces, fake hooks and CRLF.
    imports = ("shared/flag_shared", "zm/zm_usermap", "zm/_zm_zonemgr", "zm/_zm_utility")
    script = "".join("#using scripts\\" + s.replace("/", "\\") + ";\n" for s in imports)
    script += """
    // function main() { }  zm_usermap::main();
    function test_routes() { /* } */ fake_flag(); }
    function main ( ) {
        if ( true ) { test_print( "quoted } // and /*" ); }
        zm_usermap :: main ( );
        home[ 0 ] = "start_zone";
        level.zone_manager_init_func = &test_routes;
        level thread zm_zonemgr::manage_zones ( home );
        test_after();
    }
    function unrelated() { /* { */ }
    """
    return b"\xef\xbb\xbf" + script.replace("\n", "\r\n").encode("ascii")


def example_chest():
    return [
        iwmap.entity(
            "fake/point",
            "script_struct",
            {"targetname": "treasure_chest_use", "script_noteworthy": "start_chest", "zombie_cost": "950"},
        ),
        iwmap.entity(
            "fake/barrier",
            "zbarrier_zmcore_MagicBox",
            {"script_noteworthy": "start_chest_zbarrier", "local_settings": "keep this"},
        ),
    ]


def dummy_template(extra=()):
    return fake_map(
        "discarded_geometry",
        [
            iwmap.entity(
                "old/factory",
                "actor_spawner_zm_factory_zombie",
                {
                    "script_noteworthy": "zombie_spawner",
                    "origin": "111 111 111",
                    "spawnflags": "19",
                    "model": "local_actor",
                    "target": "remove_me",
                    "coop_count": "{9999, 0, 0, 0}",
                },
            ),
            iwmap.entity(
                "old/spawn",
                "script_struct",
                {"targetname": "initial_spawn_points", "script_noteworthy": "player_1"},
            ),
            iwmap.entity(
                "old/zone",
                "info_volume",
                {"targetname": "start_zone"},
                [iwmap.box([0, 0, -20, 220, 400, 120], "trigger")],
            ),
            iwmap.entity("old/model", "misc_model", {"model": "unwanted_prop"}),
            iwmap.entity("old/prefab", "misc_prefab", {"model": "_prefabs/unwanted.map"}),
            iwmap.entity("old/dog", "actor_spawner_zm_factory_dog", {"targetname": "old_dog"}),
            iwmap.entity("old/light", "light", {"origin": "95 23 111", "demo": "old_light"}),
            iwmap.entity("old/sun", "volume_sun", {"local_sun": "keep", "ssi": "wrong_sky"}),
            iwmap.entity("old/fog", "volume_fog", {"test": "stock_fog"}),
            *extra,
        ],
        original=True,
    )


def file_tree(root):
    return {
        p.relative_to(root).as_posix(): (p.read_bytes() if p.is_file() else None) for p in root.rglob("*")
    }


class Staging(unittest.TestCase):
    def setUp(self):
        build = ROOT / "build"
        build.mkdir(exist_ok=True)
        work = tempfile.TemporaryDirectory(dir=build)
        self.addCleanup(work.cleanup)
        self.project = Path(work.name) / "art"
        self.root = Path(work.name) / "Mod Tools with spaces"
        package = patch.object(stage, "PROJECT", self.project)
        package.start()
        self.addCleanup(package.stop)
        silent = redirect_stdout(StringIO())
        silent.__enter__()
        self.addCleanup(silent.__exit__, None, None, None)
        write(self.project, "data/gameplay.json", (ROOT / "data/gameplay.json").read_bytes())
        for file in (ROOT / "gameplay").glob("*.gsc"):
            write(self.project, f"gameplay/{file.name}", file.read_bytes())
        write(
            self.project,
            stage.MAP,
            fake_map(
                "new_geometry",
                [
                    iwmap.entity("art/light", "light", {"origin": "5 4 120"}),
                    iwmap.entity("art/sun", "volume_sun", {"ssi": "authored_sky"}),
                ],
            ),
        )
        write(self.root, stage.MAP, dummy_template())
        write(self.root, stage.GSC, dummy_server())
        write(self.root, stage.CSC, "function main() { /* client must remain untouched */ }")
        write(
            self.root,
            stage.ZONE,
            "scriptparsetree,scripts/zm/zm_neighbors.gsc // fixture\n"
            "scriptparsetree,scripts/zm/zm_neighbors.csc\n",
        )
        self.prefabs = {}
        for role, stem in maps.PREFABS.items():
            target = "use_elec_switch" if role == "power" else "test_" + role
            inners = (
                example_chest()
                if role == "box"
                else [iwmap.entity("test/" + role, "trigger_use", {"targetname": target})]
            )
            self.prefabs[role] = write(
                self.root, "map_source/" + maps.CORE + stem + ".map", fake_map("example", inners)
            )
        self.before = file_tree(self.root)

    def test_cli_default_and_explicit_dry_run_do_not_write(self):
        self.assertEqual(stage.main(["--bo3", str(self.root)]), 0)
        self.assertEqual(stage.main(["--bo3", str(self.root), "--dry-run"]), 0)
        self.assertEqual(self.before, file_tree(self.root))
        self.assertEqual(stage.main(["--check"]), 0)

    def test_build_preflight_rereads_staged_sources_without_writes(self):
        files = {art_assets.GDT: b"fixture"}
        write(self.project, "gameplay/usermap.info", "fixture")
        for _, args, _ in build_windows._commands(self.root, "english", False):
            write(self.root, args[0].relative_to(self.root), b"fixture")
        with patch.object(art_assets, "convert", return_value=files), patch("subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "Stage the current"):
                build_windows.build(self.root)
            stage.stage(self.root, apply=True)
            before = file_tree(self.root.parent)
            self.assertEqual(build_windows.main(["--bo3", str(self.root)]), 0)
            self.assertEqual(before, file_tree(self.root.parent))
            write(self.root, stage.GSC, b"modified server")
            with self.assertRaisesRegex(ValueError, "Local edits"):
                build_windows.build(self.root, apply=True)
            run.assert_not_called()

    def empty_tools(self):
        root = self.root.parent / "Tools 455130"
        contents = {
            ".map": dummy_template(),
            ".gsc": dummy_server(),
            ".csc": "function main() { test_template(); }",
            ".zone": "scriptparsetree,scripts/zm/template.gsc\nscriptparsetree,scripts/zm/template.csc\n",
            ".szc": "sound=template\n",
            ".png": b"\x89PNG\r\n\x1a\nbinary template \xff",
        }
        for name in stage.TEMPLATE_FILES:
            write(root, stage.TEMPLATE + "/" + name, contents[Path(name).suffix])
        return root

    def test_local_new_level_is_separate_and_never_overwrites(self):
        root = self.empty_tools()
        original = file_tree(root)
        args = ["--bo3", str(root), "--new-level"]
        self.assertEqual(stage.main(args), 0)
        self.assertEqual(original, file_tree(root))
        self.assertEqual(stage.main([*args, "--apply"]), 0)
        fresh = file_tree(root)
        added = {p for p in fresh.keys() - original.keys() if fresh[p] is not None}
        self.assertEqual(added, {n.replace("template", "zm_neighbors") for n in stage.TEMPLATE_FILES})
        self.assertTrue(all(fresh[n] == before for n, before in original.items()))
        self.assertIn(b"test_zm_neighbors()", fresh[stage.CSC])
        self.assertIn(b"zm_neighbors.gsc", fresh[stage.ZONE])
        self.assertEqual(fresh[stage.GSC], dummy_server())
        self.assertNotIn(b"neighbors_roulette", fresh[stage.GSC])
        for name in added:
            if name.endswith(".png"):
                self.assertEqual(fresh[name], original[stage.TEMPLATE + "/" + name.replace("zm_neighbors", "template")])
        new_map = stage.unpack(fresh[stage.MAP])
        self.assertNotEqual(maps._GUID.findall(new_map), maps._GUID.findall(dummy_template()))
        maps._unique_ids(new_map)
        self.assertEqual(maps._template_factory(maps.parse_map(new_map))["model"], "local_actor")
        with self.assertRaisesRegex(ValueError, "Refusing to replace"):
            stage.new_level(root, apply=True)
        self.assertEqual(file_tree(root), fresh)
        with self.assertRaisesRegex(ValueError, "Refusing to replace"):
            stage.new_level(self.root, apply=True)

    def test_bad_template_and_failed_new_level_leave_no_partial_project(self):
        root = self.empty_tools()
        extra = write(root, stage.TEMPLATE + "/extra.dat", b"unexpected")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            stage.new_level(root, apply=True)
        extra.unlink()
        original = file_tree(root)
        change = stage._change

        def fail_client(target, name, before, after):
            if name == stage.CSC and after is not None:
                raise OSError("locked client")
            return change(target, name, before, after)

        with patch.object(stage, "_change", side_effect=fail_client), self.assertRaisesRegex(OSError, "locked"):
            stage.new_level(root, apply=True)
        self.assertEqual(original, file_tree(root))
        stage.new_level(root, apply=True)
        self.assertEqual((root / stage.GSC).read_bytes(), dummy_server())

    def test_protect_synthetic_template_and_stock_support(self):
        stage.stage(self.root, apply=True)
        source = (self.root / stage.MAP).read_text()
        compiled = maps.parse_map(source)
        for obsolete in (
            "unwanted_prop",
            "unwanted.map",
            "old_dog",
            "old_light",
            "remove_me",
            "111 111 111",
            "discarded_geometry",
            "wrong_sky",
        ):
            self.assertNotIn(obsolete, source)
        self.assertEqual(compiled.world.fields["gravity"], "770")
        self.assertEqual(compiled.world.fields["ssi"], "new_geometry")
        self.assertEqual(compiled.world.brushes, 1)
        self.assertIn('"local_sun" "keep"', source)
        self.assertIn('"ssi" "authored_sky"', source)
        self.assertIn("stock_fog", source)
        self.assertEqual(source.count('"model" "local_actor"'), 7)
        self.assertEqual(source.count('"classname" "misc_prefab"'), 9)
        self.assertEqual(source.count('"targetname" "initial_spawn_points"'), 4)
        self.assertEqual(source.count('"targetname" "player_respawn_point"'), 4)
        self.assertEqual(source.count('"targetname" "zombie_door"'), 12)
        self.assertEqual(source.count('"classname" "script_brushmodel"'), 7)
        self.assertEqual(source.count('"classname" "trigger_use"'), 19)
        self.assertNotIn('"zombie_cost" "0"', source)
        self.assertEqual(source.count('"targetname" "nb_return_hint"'), 2)
        self.assertNotIn('"target" "nb_return"', source)
        for key in set(markers.LINKS.values()) - {"return"}:
            faces = [e.fields for e in compiled.entities if e.fields.get("target") == "nb_" + key]
            self.assertEqual(len(faces), 2)
            self.assertEqual(faces[0], faces[1])
            self.assertEqual(faces[0]["script_flag"], "nb_open_" + key)
            self.assertEqual(faces[0]["cursorhint"], "HINT_ACTIVATE")
        self.assertNotIn("treasure_chest_use", source)  # in the referenced local prefab
        for name in markers.ZONES:
            target = name + "_spawners"
            volumes = [
                e for e in compiled.entities if e.kind == "info_volume" and e.fields["targetname"] == name
            ]
            self.assertTrue(volumes)
            self.assertTrue(all(e.fields["target"] == target and e.brushes == 1 for e in volumes))
            self.assertGreaterEqual(
                sum(
                    e.fields.get("targetname") == target and e.fields.get("script_string") == "find_flesh"
                    for e in compiled.entities
                ),
                2,
            )
        for name, old in self.before.items():
            if old is not None and name not in stage.TARGETS:
                self.assertEqual((self.root / name).read_bytes(), old)
        for name in stage.TARGETS:
            copy = self.root / stage.BACKUP / Path(name).name
            self.assertEqual(copy.read_bytes(), self.before[name])

    def test_script_lifecycle_and_only_one_quest_controller(self):
        stage.stage(self.root, apply=True)
        blob = (self.root / stage.GSC).read_bytes()
        self.assertTrue(blob.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", blob.replace(b"\r\n", b""))
        script = stage.unpack(blob)
        start, end = stage._function(stage._mask(script), "main")
        main = script[start:end]
        self.assertLess(main.index("dog_rounds_allowed = true"), main.index("zm_usermap"))
        self.assertLess(main.index("level.dog_setup_func = &neighbors_malik"), main.index("zm_usermap"))
        self.assertLess(main.index("manage_zones"), main.index("thread neighbors_circuit"))
        self.assertIn("test_after();", main)
        self.assertIn("function unrelated()", script)
        a, b = stage._function(stage._mask(script), "test_routes")
        self.assertIn("fake_flag()", script[a:b])
        self.assertEqual(script[a:b].count("add_adjacent_zone"), 7)
        self.assertEqual(script.count("thread neighbors_circuit()"), 1)
        self.assertEqual(script.count("function neighbors_circuit()"), 1)
        self.assertIn('GetEntArray( "nb_return_hint", "targetname" )', script)
        for key in set(markers.LINKS.values()) - {"return"}:
            self.assertIn(f'names["nb_open_{key}"]', script)
        self.assertIn('door.zombie_cost', script)
        self.assertEqual(script.count("thread neighbors_roulette()"), 1)
        self.assertEqual(script.count("function neighbors_malik()"), 1)
        zone = (self.root / stage.ZONE).read_text()
        for name in art_assets.RUNTIME_MODELS:
            self.assertEqual(script.count(f'#precache( "model", "{name}" );'), 1)
            self.assertEqual(zone.splitlines().count("xmodel," + name), 1)
        for module in (
            r"zm\_zm_score", r"zm\_zm_powerups", r"zm\_zm_perks", r"shared\clientfield_shared", r"shared\ai\zombie_utility",
        ):
            self.assertEqual(script.count("#using scripts\\" + module + ";"), 1)
        ordered = [
            "shutter DisconnectPaths()",
            'flag::wait_till( "power_on" )',
            'active waittill( "trigger"',
            "zm_utility::is_player_valid",
            "active Delete()",
            "shutter ConnectPaths()",
            'flag::set( "nb_open_return" )',
            "shutter Delete()",
        ]
        offsets = [script.index(h) for h in ordered]
        self.assertEqual(sorted(offsets), offsets)

    def test_real_project_in_synthetic_local_usermap(self):
        # Exercise the complete shipped brush file, with the actor class used
        # by the usermap template in addition to the older factory variant.
        template = (
            dummy_template([iwmap.entity("old/sky", "misc_skybox", {"model": "night_sky"})])
            .replace("actor_spawner_zm_factory_zombie", "actor_spawner_zm_usermap_zombie")
            .replace('"gravity" "770"', '"gravity" "770"\n"lutmaterial" "night_lut"\n"fsi" "night_fog"')
        )
        write(self.root, stage.MAP, template.replace("\n", "\r\n"))
        with patch.object(stage, "PROJECT", ROOT):
            stage.stage(self.root, apply=True)
        text = stage.unpack((self.root / stage.MAP).read_bytes())
        doc = maps.parse_map(text)
        source = maps.read_art((ROOT / stage.MAP).read_text())
        self.assertEqual(source.world.brushes, doc.world.brushes)
        self.assertEqual(doc.world.fields["ssi"], "default_day")
        self.assertEqual(doc.world.fields["wsi"], "default_day")
        self.assertEqual(doc.world.fields["skyboxmodel"], "skybox_default_day")
        self.assertEqual(doc.world.fields["lutmaterial"], "luts_t7_default")
        self.assertEqual(doc.world.fields["fsi"], "default")
        self.assertNotIn("night_", text)
        gdt = (self.root / art_assets.GDT).read_text()
        models = {e.fields["model"] for e in doc.entities if e.kind == "misc_model"}
        all_models = {p.stem for p in (self.root / art_assets.MODELS).glob("*.XMODEL_BIN")}
        self.assertEqual(models | set(art_assets.RUNTIME_MODELS), all_models)
        self.assertTrue(models.isdisjoint(art_assets.RUNTIME_MODELS))
        self.assertEqual(gdt.count('"type" "animated"'), 1)
        self.assertIn('"nb_malik" ( "xmodel.gdf" )', gdt)
        self.assertGreater(len(models), 100)
        for model in all_models:
            self.assertIn(f'"{model}" ( "xmodel.gdf" )', gdt)
            with (self.root / art_assets.MODELS / (model + ".XMODEL_BIN")).open("rb") as data:
                self.assertEqual(data.read(5), b"*LZ4*")
        for image in (ROOT / "art/textures").glob("*.tif"):
            self.assertEqual((self.root / art_assets.TEXTURES / image.name).read_bytes(), image.read_bytes())
        self.assertNotIn("discarded_geometry", text)
        self.assertEqual(text.count('"classname" "actor_spawner_zm_usermap_zombie"'), 7)
        self.assertEqual(text.count('"script_noteworthy" "riser_location"'), 31)
        self.assertEqual(text.count('"script_noteworthy" "zombie_dog_spawner"'), 1)
        self.assertEqual(text.count('"classname" "actor_spawner_zm_factory_zombie_dog"'), 1)
        locations = {}
        for kind in ("dog_location", "riser_location"):
            locations[kind] = {
                (e.fields["targetname"], e.fields["origin"], e.fields["angles"])
                for e in doc.entities if e.fields.get("script_noteworthy") == kind
            }
        self.assertEqual(len(locations["dog_location"]), 31)
        self.assertEqual(locations["dog_location"], locations["riser_location"])
        for e in doc.entities:
            if e.kind == "misc_prefab" and "spawnable_weapon_" in e.fields["model"]:
                self.assertEqual(e.fields["origin"].split()[2], "0")
            if e.kind == "info_volume":
                self.assertIn(") volume ", e.raw)
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.MAP).read_text(), template)

        self.assertFalse((self.root / art_assets.GDT).exists())
        for folder in (art_assets.TEXTURES, art_assets.MODELS):
            self.assertEqual(list((self.root / folder).iterdir()), [])

    def test_asset_safety_dry_run_recovery_and_unrelated_files(self):
        model = art_assets.MODELS + "/nb_test.XMODEL_BIN"
        files = {model: b"synthetic", art_assets.GDT: b"definitions"}
        with patch.object(art_assets, "convert", return_value=files):
            stage.stage(self.root)
            self.assertEqual(file_tree(self.root), self.before)
            write(self.root, model, b"pre-existing")
            with self.assertRaisesRegex(ValueError, "Pre-existing"):
                stage.stage(self.root, apply=True)
            self.assertFalse((self.root / stage.BACKUP).exists())
            self.assertEqual((self.root / model).read_bytes(), b"pre-existing")
            (self.root / model).unlink()
            stage.stage(self.root, apply=True)
            snapshot = file_tree(self.root)
            stage.stage(self.root, apply=True)
            self.assertEqual(file_tree(self.root), snapshot)
            # A missing output is repairable. A modified one belongs to the editor.
            (self.root / model).unlink()
            stage.stage(self.root, apply=True)
            self.assertEqual(file_tree(self.root), snapshot)
            write(self.root, art_assets.GDT, b"edited")
            for restore in (True, False):
                with self.assertRaisesRegex(ValueError, "Local edits"):
                    stage.stage(self.root, restore=restore, apply=True)
            write(self.root, art_assets.GDT, b"definitions")
        other = art_assets.TEXTURES + "/unrelated.tif"
        write(self.root, other, b"retain")
        stage.stage(self.root, restore=True, apply=True)
        self.assertFalse((self.root / art_assets.GDT).exists())
        self.assertFalse((self.root / model).exists())
        self.assertEqual((self.root / other).read_bytes(), b"retain")

    def test_bad_texture_aborts_before_writing_anything(self):
        write(self.project, stage.MAP, fake_map("nb_planks", []))
        write(self.project, "art/models.json", "{}")
        write(self.project, "art/materials.json", '{"nb_planks":{"color":"nb_planks","surface":"wood"}}')
        write(
            self.project,
            "art/textures/nb_planks.tif",
            (ROOT / "art/textures/nb_planks.tif").read_bytes()[:500],
        )
        for apply in (False, True):
            with self.subTest(apply=apply):
                with self.assertRaisesRegex(ValueError, "TIFF.+nb_planks"):
                    stage.stage(self.root, apply=apply)
                self.assertEqual(self.before, file_tree(self.root))

    def test_rollback_removes_only_created_assets_and_rejects_untrusted_paths(self):
        model = art_assets.MODELS + "/nb_test.XMODEL_BIN"
        files = {model: b"synthetic", art_assets.GDT: b"definitions"}
        original = stage._atomic_write

        def fail_gsc(path, data):
            if path == self.root / stage.GSC:
                raise OSError("test locked GSC")
            original(path, data)

        with patch.object(art_assets, "convert", return_value=files):
            with (
                patch.object(stage, "_atomic_write", side_effect=fail_gsc),
                self.assertRaisesRegex(OSError, "test locked GSC"),
            ):
                stage.stage(self.root, apply=True)
            for name in files:
                self.assertFalse((self.root / name).exists())
            for name in stage.TARGETS:
                self.assertEqual((self.root / name).read_bytes(), self.before[name])
            stage.stage(self.root, apply=True)
        record = self.root / stage.BACKUP / "manifest.json"
        manifest = json.loads(record.read_text())
        manifest["generated"][stage.CSC] = stage._digest(self.before[stage.CSC])
        record.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Invalid generated"):
            stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.CSC).read_bytes(), self.before[stage.CSC])
        self.assertTrue((self.root / model).exists())

    def test_repeat_restore_and_restage(self):
        stage.stage(self.root, apply=True)
        first = file_tree(self.root)
        stage.stage(self.root, apply=True)
        stage.stage(self.root, restore=True)
        self.assertEqual(first, file_tree(self.root))
        stage.stage(self.root, restore=True, apply=True)
        for name, old in self.before.items():
            if old is not None:
                self.assertEqual((self.root / name).read_bytes(), old)
        stage.stage(self.root, apply=True)
        self.assertEqual(first, file_tree(self.root))

    def test_different_build_restore_first(self):
        stage.stage(self.root, apply=True)
        quest = self.project / "gameplay/circuit.gsc"
        quest.write_bytes(quest.read_bytes() + b"// new build\n")
        with self.assertRaisesRegex(ValueError, "different build"):
            stage.stage(self.root, apply=True)
        stage.stage(self.root, restore=True, apply=True)
        stage.stage(self.root, apply=True)
        self.assertIn("new build", (self.root / stage.GSC).read_text())

    def test_upgrade_two_file_backup_preserves_original_zone(self):
        # Earlier installs managed only the map and GSC.
        stage.stage(self.root, apply=True)
        backup = self.root / stage.BACKUP
        record = backup / "manifest.json"
        manifest = json.loads(record.read_text())
        del manifest["files"][stage.ZONE]
        manifest["version"] = 1
        record.write_text(json.dumps(manifest))
        (backup / Path(stage.ZONE).name).unlink()
        zone = write(self.root, stage.ZONE, self.before[stage.ZONE] + b"// older local support file\n")
        original = zone.read_bytes()
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual(zone.read_bytes(), original)
        stage.stage(self.root, apply=True)
        self.assertEqual(json.loads(record.read_text())["version"], 2)
        self.assertEqual((backup / zone.name).read_bytes(), original)
        self.assertEqual(zone.read_bytes().count(b"xmodel,nb_malik"), 1)
        staged = zone.read_bytes()
        zone.write_bytes(staged + b"// hand edit\n")
        with self.assertRaisesRegex(ValueError, "Local edits"):
            stage.stage(self.root, restore=True, apply=True)
        zone.write_bytes(staged)
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual(zone.read_bytes(), original)

    def test_local_edits_and_corrupt_backup_block_writes(self):
        stage.stage(self.root, apply=True)
        installed = (self.root / stage.MAP).read_bytes()
        write(self.root, stage.MAP, b"local edit")
        for restore in (True, False):
            with self.assertRaisesRegex(ValueError, "Local edits"):
                stage.stage(self.root, restore=restore, apply=True)
        self.assertEqual((self.root / stage.MAP).read_bytes(), b"local edit")
        write(self.root, stage.MAP, installed)
        backup = self.root / stage.BACKUP / "zm_neighbors.gsc"
        backup.write_bytes(b"bad copy")
        with self.assertRaisesRegex(ValueError, "checksum"):
            stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.MAP).read_bytes(), installed)

    def test_write_failure_rolls_back_and_allows_retry(self):
        original = os.replace

        def fail_second(source, target):
            if Path(target) == self.root / stage.GSC:
                raise OSError("simulated sharing violation")
            original(source, target)

        with (
            patch.object(stage.os, "replace", side_effect=fail_second),
            self.assertRaisesRegex(OSError, "sharing violation"),
        ):
            stage.stage(self.root, apply=True)
        for name in stage.TARGETS:
            self.assertEqual((self.root / name).read_bytes(), self.before[name])
        self.assertFalse((self.root / stage.LOCK).exists())
        self.assertFalse(list(self.root.rglob(".nb-*")))
        stage.stage(self.root, apply=True)
        # Simulate losing power between the two independent atomic renames.
        write(self.root, stage.MAP, self.before[stage.MAP])
        (self.project / stage.MAP).unlink()
        self.prefabs["power"].unlink()
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.GSC).read_bytes(), self.before[stage.GSC])

    def test_missing_or_incompatible_sources_fail_before_backup(self):
        for name, fragment in [
            (stage.GSC, "no hooks"),
            (stage.CSC, "no client main"),
            (stage.ZONE, "// no scripts"),
            (stage.MAP, fake_map("wrong", [])),
        ]:
            with self.subTest(name=name):
                write(self.root, name, fragment)
                with self.assertRaises(ValueError):
                    stage.stage(self.root, apply=True)
                self.assertFalse((self.root / stage.BACKUP).exists())
                write(self.root, name, self.before[name])
        missing = self.prefabs["quick_revive"]
        missing.unlink()
        errors = StringIO()
        with redirect_stderr(errors):
            self.assertEqual(stage.main(["--bo3", str(self.root), "--apply"]), 1)
        self.assertIn("Missing local prefab", errors.getvalue())
        self.assertFalse((self.root / stage.BACKUP).exists())

    def test_stamped_chest_and_prefab_alignment(self):
        self.prefabs["box"].unlink()
        write(self.root, stage.MAP, dummy_template(example_chest()))
        custom = write(self.project, "local.json", '{"power":{"offset":[10,2,3],"yaw":90}}')
        stage.stage(self.root, prefabs=custom, apply=True)
        doc = maps.parse_map((self.root / stage.MAP).read_text())
        self.assertIsNotNone(maps._chest(doc.entities))
        self.assertIn("keep this", maps._chest(doc.entities)[1].raw)
        self.assertEqual(doc.world.brushes, 2)
        switch = next(e for e in doc.entities if "power_switch.map" in e.fields.get("model", ""))
        data = markers.read_json(self.project / "data/gameplay.json")
        expected = maps._transform(data["power"], {"offset": [10, 2, 3], "yaw": 90})
        self.assertEqual(switch.fields["origin"], iwmap.vector(expected["origin"]))
        self.assertEqual(switch.fields["angles"], iwmap.vector([0, expected["yaw"], 0]))
        self.assertEqual(
            maps._transform({"origin": [4, 2, 1], "yaw": 90}, {"offset": [2, 1, 0], "yaw": 90})["origin"],
            [3, 4, 1],
        )

    def test_dangling_box_or_switch_rejected(self):
        self.prefabs["box"].write_text(fake_map("no_pair", example_chest()[:1]))
        with self.assertRaisesRegex(ValueError, "_zbarrier"):
            stage.stage(self.root, apply=True)
        self.prefabs["power"].write_text(fake_map("wrong", []))
        with self.assertRaisesRegex(ValueError, "use_elec_switch"):
            stage.stage(self.root, apply=True)
        self.assertFalse((self.root / stage.BACKUP).exists())

    def test_stand_and_separate_local_chest_layout(self):
        stand = fake_map("display", [iwmap.entity("box/blocks", "misc_model", {"model": "blocks"})])
        self.prefabs["box"].write_text(stand)
        layout = "map_source/" + maps.CHEST_LAYOUT
        with self.assertRaisesRegex(ValueError, "No complete Mystery Box"):
            stage.stage(self.root, apply=True)
        pair = example_chest()
        extra = [
            e.replace("start_chest", "unused_chest").replace("keep this", "discard this")
            for e in pair
        ]
        for broken in (extra, pair[:1], pair + pair):
            write(self.root, layout, fake_map("broken", broken))
            with self.assertRaises(ValueError):
                stage.stage(self.root, apply=True)
        self.assertFalse((self.root / stage.BACKUP).exists())
        other = iwmap.entity("other/base", "misc_prefab", {"model": "_prefabs/ignore.map"})
        write(self.root, layout, fake_map("chests", [*extra, *pair, other]))
        platform = "map_source/" + maps.CHEST_PLATFORM
        write(self.root, platform, fake_map("unexpected_gameplay", pair))
        with self.assertRaisesRegex(ValueError, "scenery-only"):
            stage.stage(self.root, apply=True)
        write(self.root, platform, stand)
        with self.assertRaisesRegex(ValueError, "No complete Mystery Box"):
            custom = {"box": {"model": maps.CORE + maps.PREFABS["box"] + ".map"}}
            stage.stage(self.root, prefabs=write(self.project, "explicit.json", json.dumps(custom)))
        stage.stage(self.root, apply=True)
        source = (self.root / stage.MAP).read_text()
        level = maps.parse_map(source)
        point, barrier = maps._chest(level.entities)
        self.assertIn("keep this", barrier.raw)
        self.assertNotIn("unused_chest", source)
        self.assertNotIn(maps.CHEST_LAYOUT, source)
        self.assertNotIn("_prefabs/ignore.map", source)
        self.assertEqual(point.fields["origin"], barrier.fields["origin"])
        self.assertEqual(point.fields["angles"], barrier.fields["angles"])
        self.assertEqual(point.fields["angles"], "0 180 0")
        self.assertEqual(point.fields["origin"].split()[2], "206.25")
        stand = next(e for e in level.entities if e.fields.get("model") == maps.CHEST_PLATFORM)
        self.assertEqual(stand.fields["angles"], "0 270 0")
        self.assertNotIn(maps.PREFABS["box"], source)
        self.assertEqual(level.world.brushes, 2)  # One clip under the new chest.
        jugg = next(e for e in level.entities if maps.PREFABS["juggernog"] in e.fields.get("model", ""))
        self.assertEqual(float(jugg.fields["angles"].split()[1]) % 360, 0)

    def test_nested_prefab_and_path_guards(self):
        child = "_prefabs/zm/elsewhere/child.map"
        write(self.root, "map_source/" + child, self.prefabs["power"].read_bytes())
        self.prefabs["power"].write_text(
            fake_map("group", [iwmap.entity("group/child", "misc_prefab", {"model": child})])
        )
        stage.stage(self.root)
        write(self.root, "map_source/" + child, self.prefabs["power"].read_bytes())
        with self.assertRaisesRegex(ValueError, "Recursive"):
            stage.stage(self.root)
        for name in ("_prefabs/../outside.map", "C:/map.map", "/outside.map", "_prefabs/x.txt"):
            with self.assertRaises(ValueError):
                maps._prefab_name(name)
        with self.assertRaises(ValueError):
            stage.stage(self.project, apply=True)
        with self.assertRaises(ValueError):
            stage.stage(self.root, apply=True, restore=True)

    def test_refuse_links(self):
        path = self.root / stage.MAP
        target = self.root / "elsewhere.map"
        path.rename(target)
        try:
            path.symlink_to(target)
        except OSError as exc:
            self.skipTest(f"Symbolic links not permitted here: {exc}")
        with self.assertRaisesRegex(ValueError, "link or junction"):
            stage.stage(self.root, apply=True)
        self.assertEqual(target.read_bytes(), self.before[stage.MAP])


class InputChecks(unittest.TestCase):
    def test_documented_markers_and_errors(self):
        base = markers.read_json(ROOT / "data/gameplay.json")
        markers.validate(base)
        mutations = [
            (("version",), True),
            (("version",), 99),
            (("starts",), []),
            (("starts", 0), base["starts"][1]),
            (("starts", 1, "origin"), [10000, 0, 0]),
            (("doors", -1, "cost"), 1),
            (("doors", 1, "cost"), False),
            (("doors", 1, "to"), "zone_unit_2b"),
            (("doors", 0, "bounds"), [0] * 6),
            (("doors", 0, "trigger"), base["doors"][0]["bounds"]),
            (("zones", 1, "spawns"), []),
            (("zones", 1, "name"), "start_zone"),
            (("zones", 0, "bounds", 1), base["zones"][0]["bounds"][0]),
            (("perks", "double_tap"), base["perks"]["speed_cola"]),
            (("zones", 3, "bounds"), base["zones"][0]["bounds"]),
            (("quest", 0, "label"), '" }'),
            (("quest", 1, "trigger"), base["quest"][0]["trigger"]),
            (("power", "yaw"), float("nan")),
            (("power", "yaw"), False),
            (("wallbuys", 0, "origin"), [1, 2]),
            (("pap",), {}),
        ]
        for keys, value in mutations:
            with self.subTest(keys=keys, value=value):
                changed = deepcopy(base)
                parent = changed
                for key in keys[:-1]:
                    parent = parent[key]
                parent[keys[-1]] = value
                with self.assertRaises(ValueError):
                    markers.validate(changed)
        base["doors"].reverse()
        base["zones"].reverse()
        markers.validate(base)
        entities = "".join(markers.gameplay_entities(base, None))
        self.assertEqual(entities.count('"targetname" "zombie_door"'), 12)

    def test_parser_handles_braces_comments_and_invalid_inputs(self):
        sample = fake_map("material", []).replace("// entity 0", "// }\n/* { } */\n// entity 0")
        self.assertEqual(maps.parse_map(sample).world.brushes, 1)
        for invalid in (
            "iwmap 3\n",
            "iwmap 4\n{}",
            sample + "}",
            sample + "{",
            sample + ' "',
            sample + " /*",
            sample + '{ "classname" "worldspawn" }',
        ):
            with self.assertRaises(ValueError):
                maps.parse_map(invalid)
        source = stage.unpack(dummy_server())
        with self.assertRaises(ValueError):
            stage.patch_gsc(stage.patch_gsc(source))
        with self.assertRaises(ValueError):
            stage.patch_gsc(source.replace("start_zone", "other_zone"))
        with self.assertRaises(ValueError):
            stage.patch_gsc(source.replace("zm_usermap :: main ( );", "// disabled"))


if __name__ == "__main__":
    unittest.main()
