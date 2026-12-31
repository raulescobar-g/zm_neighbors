"""Offline staging checks. Fixtures are invented, never copied from a game."""

from __future__ import annotations

import csv
import json
import os
import shlex
import tempfile
import unittest
import wave
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch

from tools import (art_assets, build_windows, entries, event_cards, event_finishes,
                   iwmap, malik, music_assets, playing_cards, stage, weapon_assets)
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


def dummy_weapons(name):
    return (
        f"function {name} () {{ /* load fixture */\n"
        '    // zm_weapons::load_weapon_spec_from_table("ignored", 0);\n'
        f'    zm_weapons :: load_weapon_spec_from_table ( "{weapon_assets.DEFAULT_TABLE}", 1 );\n'
        "    test_inventory();\n}\n"
    )


def dummy_client():
    source = (
        "#using scripts\\zm\\_zm_weapons;\n"
        "function main() { test_template(); include_weapons(); }\n"
        + dummy_weapons("include_weapons")
    )
    return b"\xef\xbb\xbf" + source.replace("\n", "\r\n").encode("ascii")


def dummy_weapon_support(root):
    write(root, "share/raw/" + weapon_assets.DEFAULT_TABLE, ",".join(weapon_assets.COLUMNS) + "\n")
    write(root, weapon_assets.COMMON, "".join(",".join(r) + "\n" for r in sorted(weapon_assets.references())))
    fields = set().union(*(weapon_assets.fields(v, False) for v in weapon_assets.VARIANTS))
    write(root, weapon_assets.EXAMPLE, '"smg_standard_mp" ( "bulletweapon.gdf" ) {\n'
          + "".join(f'    "{k}" ""\n' for k in sorted(fields)) + "}\n")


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
        level._zombie_custom_add_weapons =&test_weapons;
        home[ 0 ] = "start_zone";
        level.zone_manager_init_func = &test_routes;
        level thread zm_zonemgr::manage_zones ( home );
        test_after();
    }
    function unrelated() { /* { */ }
    """
    return b"\xef\xbb\xbf" + (script + dummy_weapons("test_weapons")).replace("\n", "\r\n").encode("ascii")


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
        for name in stage.SCRIPTS:
            relative = f"gameplay/{name}.gsc"
            write(self.project, relative, (ROOT / relative).read_bytes())
        write(self.project, "data/jukebox.json", (ROOT / "data/jukebox.json").read_bytes())
        self.slots = (1, 12, 47)
        for index in self.slots:
            stream = BytesIO()
            with wave.open(stream, "wb") as audio:
                audio.setparams((2, 2, 48000, 0, "NONE", ""))
                audio.writeframes(bytes([index]) * 32)
            write(self.project, f"{music_assets.LIBRARY}/{index:02}.wav", stream.getvalue())
        self.header = "Name,FileSpec," + ",".join(music_assets.MIX)
        write(self.root, music_assets.ALIAS_DIR + "/user_aliases.csv", self.header + "\r\nunrelated,asset.wav\r\n")
        write(self.root, stage.SZC, '{"Name":"zm_neighbors",\r\n"Sources":[{"Name":"prior"},],}\r\n')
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
        write(self.root, stage.CSC, dummy_client())
        dummy_weapon_support(self.root)
        write(
            self.root,
            stage.ZONE,
            "scriptparsetree,scripts/zm/zm_neighbors.gsc // fixture\n"
            "scriptparsetree,scripts/zm/zm_neighbors.csc\nsound,zm_neighbors\n",
        )
        self.prefabs = {}
        for role, stem in maps.PREFABS.items():
            target = "use_elec_switch" if role == "power" else "test_" + role
            inners = (
                example_chest()
                if role == "box"
                else [iwmap.entity("test/" + role, "trigger_use", {"targetname": target})]
            )
            if role == "window":
                inners = [
                    iwmap.entity("mock/front", "script_struct", {"targetname": "exterior_goal"}),
                    iwmap.entity("mock/wood", "zbarrier_mock", {"targetname": "boards"}),
                ]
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
            ".csc": dummy_client(),
            ".zone": "scriptparsetree,scripts/zm/template.gsc\nscriptparsetree,scripts/zm/template.csc\nsound,template\n",
            ".szc": '{"Name":"template","Sources":[]}\n',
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
        self.assertEqual(source.count('"classname" "misc_prefab"'), 9 + len(entries.WINDOWS))
        self.assertEqual(source.count('"targetname" "initial_spawn_points"'), 4)
        self.assertEqual(source.count('"targetname" "player_respawn_point"'), 4)
        self.assertEqual(source.count('"targetname" "zombie_door"'), 14)
        self.assertEqual(source.count('"classname" "script_brushmodel"'), 7)
        self.assertEqual(source.count('"classname" "trigger_use"'), 14)
        self.assertNotIn('"zombie_cost" "0"', source)
        self.assertEqual(source.count('"targetname" "nb_return"'), 1)
        self.assertEqual(source.count('"target" "nb_return"'), 2)
        for key in markers.LINKS.values():
            faces = [e.fields for e in compiled.entities if e.fields.get("target") == "nb_" + key]
            self.assertEqual(len(faces), 2)
            self.assertEqual(faces[0], faces[1])
            self.assertEqual(faces[0]["script_flag"], "nb_open_" + key)
            self.assertEqual(faces[0]["cursorhint"], "HINT_ACTIVATE")
            self.assertGreater(int(faces[0]["zombie_cost"]), 0)
            if key == "return":
                self.assertEqual(faces[0]["zombie_cost"], "1250")
                shutter = next(e for e in compiled.entities if e.fields.get("targetname") == "nb_return")
                self.assertIn(markers.GATE_MATERIAL, shutter.raw)
                self.assertLess(float(shutter.fields["script_vector"].split()[2]), 0)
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
                    e.fields.get("targetname") == target and e.fields.get("script_noteworthy") == "spawn_location"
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

    def test_stock_script_retains_zone_manager_and_adds_both_hooks(self):
        stage.stage(self.root, apply=True)
        original = self.before[stage.GSC]
        lines = b"".join(
            f'    zm_zonemgr::add_adjacent_zone( "{a}", "{b}", "nb_open_{key}" );\r\n'.encode("ascii")
            for (a, b), key in markers.LINKS.items()
        )
        self.assertEqual(len(lines.splitlines()), 7)
        body = (self.root / stage.GSC).read_bytes()
        self.assertTrue(body.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"neighbors_music", body)
        self.assertEqual(body.count(b"    nb_cabinets();"), 1)
        self.assertEqual(body.count(b"level thread neighbors_draw();"), 1)
        self.assertIn(b"manage_zones ( home );\r\n    level thread neighbors_draw();", body)
        self.assertIn(b"fake_flag(); \r\n" + lines + b"}", body)
        self.assertTrue(body.endswith(stage.scripts().replace("\n", "\r\n").encode("ascii")))
        self.assertIn(b"    function unrelated() { /* { */ }", body)
        self.assertLess(body.rindex(b"#using "), body.index(b"#precache"))
        self.assertEqual(body.count(b"#using scripts\\shared\\clientfield_shared;"), 1)
        self.assertLess(body.index(b"level.dog_rounds_allowed = true;"), body.index(b"zm_usermap :: main"))
        self.assertLess(body.index(b"level.dog_setup_func = &neighbors_malik;"), body.index(b"zm_usermap :: main"))
        self.assertEqual(body.count(b"level.dog_setup_func"), 1)
        for name in art_assets.RUNTIME_MODELS:
            self.assertEqual(body.count(f'#precache( "model", "{name}" );'.encode()), 1)
        zone = (self.root / stage.ZONE).read_text().splitlines()
        for name in event_cards.MATERIALS:
            self.assertEqual(body.count(f'#precache( "material", "{name}" );'.encode()), 1)
            self.assertEqual(zone.count("material," + name), 1)
            self.assertEqual(zone.count("image," + event_cards.image_name(name)), 1)
        client = (self.root / stage.CSC).read_bytes()
        self.assertEqual(client, stage.repack(stage.patch_csc(stage.unpack(dummy_client())), dummy_client()))
        for script in (client, body):
            self.assertTrue(script.startswith(b"\xef\xbb\xbf"))
            self.assertNotIn(b"\n", script.replace(b"\r\n", b""))
            self.assertEqual(script.count(weapon_assets.TABLE.encode()), 1)
            self.assertLess(script.index(weapon_assets.DEFAULT_TABLE.encode()), script.index(weapon_assets.TABLE.encode()))
            self.assertLess(script.index(weapon_assets.TABLE.encode()), script.index(b"test_inventory();"))
        self.assertEqual((self.root / stage.ZONE).read_text(),
                         stage.patch_zone(self.before[stage.ZONE].decode()))
        self.assertNotIn(b"\n", body.replace(b"\r\n", b""))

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
        self.assertEqual(gdt.count('"type" "rigid"'), len(all_models) - 1)
        self.assertEqual(gdt.count('"type" "animated"'), 1)
        actor = gdt.split(f'"{malik.MODEL}" ( "xmodel.gdf" )', 1)[1].split("}", 1)[0]
        self.assertIn('"type" "animated"', actor)
        self.assertNotIn(malik.MODEL, models)
        self.assertIn(malik.COAT, actor)
        self.assertIn(malik.TRIM, actor)
        self.assertEqual((self.root / stage.ZONE).read_text().count(f"xmodel,{malik.MODEL}\n"), 1)
        # The ranks share a single piece of print artwork. Only effects
        # with bespoke skins should emit a model-specific texture.
        bespoke = {name + "_paint.tif" for group in art_assets.RUNTIME
                   for name, _, image, _ in group.assets()
                   if image is not event_finishes.atlas() and image is not playing_cards.atlas()}
        self.assertTrue({"nb_m_sand_paint.tif", "nb_m_water_paint.tif"} <= bespoke)
        self.assertNotIn("nb_m_rank_01_paint", gdt)
        for i in range(1, 14):
            self.assertEqual(gdt.count(f'"nb_m_rank_{i:02d}" ( "xmodel.gdf" )'), 1)
        for stem in (event_finishes.COLOR, event_finishes.NORMAL, playing_cards.MATERIAL):
            path = self.root / art_assets.TEXTURES / (stem + ".tif")
            self.assertEqual(path.read_bytes(), (event_finishes.ART / path.name).read_bytes())
            self.assertEqual(gdt.count('\\' + path.name + '"'), 1)
        self.assertEqual(
            {p.name for p in (self.root / art_assets.TEXTURES).glob("*.tif")},
            {p.name for p in (ROOT / "art/textures").glob("*.tif")}
            | {p.name for p in event_finishes.ART.glob("*.tif")}
            | {p.name for p in event_cards.ART.glob("*.tif")}
            | bespoke
            | {name + ".tif" for name in weapon_assets.ICONS}
            | {name + ".tif" for name in (malik.COAT, malik.NORMAL, malik.TRIM)},
        )
        self.assertGreater(len(models), 100)
        for model in all_models:
            self.assertIn(f'"{model}" ( "xmodel.gdf" )', gdt)
            with (self.root / art_assets.MODELS / (model + ".XMODEL_BIN")).open("rb") as data:
                self.assertEqual(data.read(5), b"*LZ4*")
        for image in (ROOT / "art/textures").glob("*.tif"):
            self.assertEqual((self.root / art_assets.TEXTURES / image.name).read_bytes(), image.read_bytes())
        self.assertNotIn("discarded_geometry", text)
        self.assertEqual(text.count('"classname" "actor_spawner_zm_usermap_zombie"'), 7)
        self.assertNotIn("riser_location", text)
        self.assertNotIn("find_flesh", text)
        self.assertEqual(text.count('"script_noteworthy" "dog_location"'), 31)
        self.assertEqual(text.count('"script_noteworthy" "zombie_dog_spawner"'), 1)
        self.assertEqual(text.count('"classname" "actor_spawner_zm_factory_zombie_dog"'), 1)
        self.assertEqual(text.count('"script_noteworthy" "spawn_location"'), 2 * len(entries.WINDOWS))
        uses = [e.fields for e in doc.entities if e.kind == "trigger_use"]
        self.assertCountEqual([e["targetname"] for e in uses], ["zombie_door"] * 14)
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
        client = (self.root / stage.CSC).read_bytes()
        manifest["generated"][stage.CSC] = stage._digest(self.before[stage.CSC])
        record.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Invalid generated"):
            stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.CSC).read_bytes(), client)
        self.assertTrue((self.root / model).exists())

    def remove_box_for_legacy_fixture(self, manifest):
        del manifest["files"][stage.CSC]
        (self.root / stage.BACKUP / Path(stage.CSC).name).unlink()
        write(self.root, stage.CSC, self.before[stage.CSC])
        for target in weapon_assets.TARGETS:
            del manifest["generated"][target]
            (self.root / target).unlink()

    def test_upgrade_four_file_backup_preserves_client_and_never_edits_stock_weapons(self):
        stage.stage(self.root, apply=True)
        backup = self.root / stage.BACKUP
        record = backup / "manifest.json"
        manifest = json.loads(record.read_text())
        self.remove_box_for_legacy_fixture(manifest)
        manifest["version"] = 3
        record.write_text(json.dumps(manifest))
        original = self.before[stage.CSC] + b"// previous local client addition\r\n"
        client = write(self.root, stage.CSC, original)
        with self.assertRaisesRegex(ValueError, "different build"):
            stage.stage(self.root, apply=True)
        with self.assertRaisesRegex(ValueError, "Stage the current"):
            build_windows._staged(self.root)
        stage.stage(self.root, apply=True, restore=True)
        self.assertEqual(client.read_bytes(), original)
        stage.stage(self.root, apply=True)
        self.assertEqual((backup / client.name).read_bytes(), original)
        self.assertTrue(client.read_bytes().endswith(b"// previous local client addition\r\n"))
        self.assertEqual(json.loads(record.read_text())["version"], stage.VERSION)
        build_windows._staged(self.root)
        for target, blob in weapon_assets.files().items():
            self.assertEqual((self.root / target).read_bytes(), blob)
        for key in ("share/raw/" + weapon_assets.DEFAULT_TABLE, weapon_assets.COMMON, weapon_assets.EXAMPLE):
            self.assertEqual((self.root / key).read_bytes(), self.before[key])
        stage.stage(self.root, apply=True, restore=True)
        self.assertEqual(client.read_bytes(), original)
        self.assertFalse(any((self.root / key).exists() for key in weapon_assets.TARGETS))

    def test_missing_common_model_preexisting_weapon_and_edited_client_block_all_writes(self):
        common = self.root / weapon_assets.COMMON
        common.write_bytes(self.before[weapon_assets.COMMON].replace(b"xmodel,wpn_t7_smg_ap9_view", b"missing"))
        before = file_tree(self.root)
        with self.assertRaisesRegex(ValueError, "Missing common weapon reference"):
            stage.stage(self.root, apply=True)
        self.assertEqual(file_tree(self.root), before)
        common.write_bytes(self.before[weapon_assets.COMMON])
        file = write(self.root, weapon_assets.GDT, b"pre-existing")
        before = file_tree(self.root)
        with self.assertRaisesRegex(ValueError, "Pre-existing asset"):
            stage.stage(self.root, apply=True)
        self.assertEqual(file_tree(self.root), before)
        file.unlink()
        stage.stage(self.root, apply=True)
        for key in (stage.CSC, *weapon_assets.TARGETS):
            file = self.root / key
            pristine = file.read_bytes()
            file.write_bytes(pristine + b"edit")
            before = file_tree(self.root)
            with self.assertRaisesRegex(ValueError, "Local edits"):
                stage.stage(self.root, apply=True, restore=True)
            self.assertEqual(file_tree(self.root), before)
            file.write_bytes(pristine)
        record = self.root / stage.BACKUP / "manifest.json"
        partial = json.loads(record.read_text())
        del partial["generated"][weapon_assets.CSV]
        record.write_text(json.dumps(partial))
        with self.assertRaisesRegex(ValueError, "Missing or outdated Mystery Box"):
            build_windows._staged(self.root)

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

    def test_jukebox_streams_large_files_and_detects_edits_during_copy(self):
        path = self.project / music_assets.LIBRARY / "01.wav"
        with wave.open(str(path), "wb") as audio:
            audio.setparams((2, 2, 48000, 0, "NONE", ""))
            audio.writeframes(bytes(2 * 1024 * 1024 + 128))
        source = music_assets.Recording.inspect(path)
        target = f"{music_assets.FOLDER}/{music_assets.SONGS[1]}.wav"
        original = Path.read_bytes

        def small_only(file):
            self.assertNotEqual(file.suffix, ".wav", "whole-file WAV read")
            return original(file)

        with patch.object(Path, "read_bytes", small_only):
            stage.stage(self.root, apply=True)
            self.assertEqual(stage._existing(self.root, target), source)
            stage.stage(self.root, apply=True)
            stage.stage(self.root, restore=True, apply=True)
            with path.open("r+b") as out:
                out.seek(-1, 2)
                out.write(b"x")
            with self.assertRaisesRegex(ValueError, "Recording changed"):
                stage._change(self.root, target, None, source)
            self.assertFalse((self.root / target).exists())
            self.assertFalse(list((self.root / target).parent.glob(".nb-*")))

    def test_failed_restore_preserves_streamed_audio_even_without_hard_links(self):
        stage.stage(self.root, apply=True)
        staged = file_tree(self.root)
        change, link = stage._change, os.link
        last = f"{music_assets.FOLDER}/{music_assets.SONGS[47]}.wav"
        first = self.root / music_assets.FOLDER / f"{music_assets.SONGS[1]}.wav"

        def interrupt(root, name, old, new):
            if name == last and new is None:
                self.assertFalse(first.exists())
                raise OSError("interrupted restore")
            return change(root, name, old, new)

        def no_backup_link(source, dest):
            if Path(dest).parent.name.startswith(".nb-restore-"):
                raise OSError("unsupported")
            return link(source, dest)

        with patch.object(stage, "_change", interrupt), patch.object(os, "link", no_backup_link):
            with self.assertRaisesRegex(OSError, "interrupted restore"):
                stage.stage(self.root, restore=True, apply=True)
        self.assertEqual(file_tree(self.root), staged)
        self.assertFalse(list(self.root.glob(".nb-restore-*")))

    def test_optional_jukebox_bank_is_map_scoped_and_restorable_on_v2_upgrade(self):
        stage.stage(self.root, apply=True)
        aliases = (self.root / music_assets.CSV).read_text()
        rows = list(csv.DictReader(StringIO(aliases)))
        self.assertEqual([r["Name"] for r in rows], [music_assets.SONGS[i] for i in self.slots])
        for row in rows:
            self.assertEqual(row["FileSpec"], f'zm_neighbors\\{row["Name"]}.wav')
            self.assertEqual({k: row[k] for k in music_assets.MIX}, music_assets.MIX)
        user = music_assets.ALIAS_DIR + "/user_aliases.csv"
        self.assertEqual((self.root / user).read_bytes(), self.before[user])
        config = (self.root / stage.SZC).read_bytes()
        self.assertIn(b'"Name":"prior"', config)
        self.assertEqual(config.count(b'nb_neighbors_jukebox.csv'), 1)
        self.assertNotIn(b"\n", config.replace(b"\r\n", b""))
        # Bootstrapping an installation with only the older three-file backup.
        backup = self.root / stage.BACKUP
        record = backup / "manifest.json"
        manifest = json.loads(record.read_text())
        del manifest["files"][stage.SZC]
        self.remove_box_for_legacy_fixture(manifest)
        manifest["version"] = 2
        (backup / Path(stage.SZC).name).unlink()
        for target in music_assets.TARGETS.intersection(manifest["generated"]):
            del manifest["generated"][target]
            (self.root / target).unlink()
        record.write_text(json.dumps(manifest))
        original = self.before[stage.SZC] + b" \r\n"
        write(self.root, stage.SZC, original)
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.SZC).read_bytes(), original)
        stage.stage(self.root, apply=True)
        self.assertEqual((backup / Path(stage.SZC).name).read_bytes(), original)
        self.assertEqual(json.loads(record.read_text())["version"], stage.VERSION)
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.SZC).read_bytes(), original)
        self.assertFalse(any((self.root / name).exists() for name in music_assets.TARGETS))

    def test_clean_checkout_needs_no_audio_and_no_alias_header(self):
        for slot in self.slots:
            (self.project / music_assets.LIBRARY / f"{slot:02}.wav").unlink()
        (self.root / music_assets.ALIAS_DIR / "user_aliases.csv").unlink()
        stage.stage(self.root, apply=True)
        server = (self.root / stage.GSC).read_text(encoding="utf-8-sig")
        self.assertEqual(server.count('    nb_track( "'), 47)
        self.assertEqual(server.count('", "", 0.0000 );'), 47)
        self.assertNotRegex(server, r'nb_radio_|nb_going_down|nb_patio_payout|nb_four_on_the_floor')
        self.assertEqual((self.root / stage.SZC).read_bytes(), self.before[stage.SZC])
        self.assertFalse(any((self.root / name).exists() for name in music_assets.TARGETS))
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / stage.SZC).read_bytes(), self.before[stage.SZC])

    def test_legacy_recordings_can_only_be_removed_by_verified_restore(self):
        stage.stage(self.root, apply=True)
        path = self.root / stage.BACKUP / "manifest.json"
        manifest = json.loads(path.read_text())
        for name in music_assets.LEGACY:
            blob = name.encode("ascii")
            write(self.root, name, blob)
            manifest["generated"][name] = stage._digest(blob)
        path.write_text(json.dumps(manifest))
        target = sorted(music_assets.LEGACY)[0]
        write(self.root, target, b"personal edit")
        with self.assertRaisesRegex(ValueError, "Local edits"):
            stage.stage(self.root, restore=True, apply=True)
        self.assertEqual((self.root / target).read_bytes(), b"personal edit")
        write(self.root, target, target.encode("ascii"))
        stage.stage(self.root, restore=True, apply=True)
        self.assertTrue(all(not (self.root / name).exists() for name in music_assets.LEGACY))

    def test_preflight_rejects_same_duration_recording_replaced_after_staging(self):
        stage.stage(self.root, apply=True)
        path = self.project / music_assets.LIBRARY / "47.wav"
        truth = path.read_bytes()
        path.write_bytes(truth[:-4] + bytes(4))
        with self.assertRaisesRegex(ValueError, "jukebox library changed"):
            build_windows._staged(self.root)
        path.write_bytes(truth)
        build_windows._staged(self.root)

    def test_audio_validation_prevents_mutation_and_preserves_user_work(self):
        wave_path = self.project / music_assets.LIBRARY / "12.wav"
        original = wave_path.read_bytes()
        for invalid in (b"no audio", original[:-2], original.replace(b"\x80\xbb", b"\x44\xac")):
            wave_path.write_bytes(invalid)
            with self.assertRaises(ValueError):
                stage.stage(self.root, apply=True)
            self.assertEqual(self.before, file_tree(self.root))
        wave_path.write_bytes(original)
        write(self.root, music_assets.CSV, "user file")
        with self.assertRaisesRegex(ValueError, "Pre-existing"):
            stage.stage(self.root, apply=True)
        self.assertEqual((self.root / music_assets.CSV).read_text(), "user file")
        (self.root / music_assets.CSV).unlink()
        stage.stage(self.root, apply=True)
        write(self.root, music_assets.CSV, "hand edit")
        with self.assertRaisesRegex(ValueError, "Local edits"):
            stage.stage(self.root, apply=True, restore=True)
        self.assertEqual((self.root / music_assets.CSV).read_text(), "hand edit")
        for invalid in ("", self.header + ",Name", "FileSpec,Name"):
            with self.assertRaises(ValueError):
                music_assets.aliases(invalid, self.slots)

    def test_different_build_restore_first(self):
        stage.stage(self.root, apply=True)
        markers_path = self.project / "data/gameplay.json"
        data = markers.read_json(markers_path)
        data["doors"][0]["cost"] = 975
        markers_path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "different build"):
            stage.stage(self.root, apply=True)
        stage.stage(self.root, restore=True, apply=True)
        stage.stage(self.root, apply=True)
        self.assertEqual((self.root / stage.MAP).read_text().count('"zombie_cost" "975"'), 2)

    def test_restore_and_restage_retire_old_runtime_models_and_zone_entries(self):
        # Simulate a previous three-file install with a script-only model.
        model = art_assets.MODELS + "/nb_legacy.XMODEL_BIN"
        with patch.object(art_assets, "convert", return_value={model: b"old runtime prop"}):
            stage.stage(self.root, apply=True)
        path = self.root / stage.BACKUP / "manifest.json"
        manifest = json.loads(path.read_text())
        extra = {stage.ZONE: b"xmodel,nb_legacy\n", stage.GSC: b"\nfunction legacy() {}\n"}
        for name, addition in extra.items():
            file = self.root / name
            contents = file.read_bytes() + addition
            file.write_bytes(contents)
            manifest["files"][name]["staged"] = stage._digest(contents)
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "different build"):
            stage.stage(self.root, apply=True)
        stage.stage(self.root, restore=True, apply=True)
        stage.stage(self.root, apply=True)
        self.assertFalse((self.root / model).exists())
        self.assertEqual((self.root / stage.ZONE).read_text(), stage.patch_zone(self.before[stage.ZONE].decode()))
        self.assertNotIn(b"legacy", (self.root / stage.GSC).read_bytes())

    def test_upgrade_two_file_backup_preserves_original_zone(self):
        # Earlier installs managed only the map and GSC.
        stage.stage(self.root, apply=True)
        backup = self.root / stage.BACKUP
        record = backup / "manifest.json"
        manifest = json.loads(record.read_text())
        del manifest["files"][stage.ZONE]
        self.remove_box_for_legacy_fixture(manifest)
        manifest["version"] = 1
        record.write_text(json.dumps(manifest))
        (backup / Path(stage.ZONE).name).unlink()
        zone = write(self.root, stage.ZONE, self.before[stage.ZONE] + b"// older local support file\n")
        original = zone.read_bytes()
        stage.stage(self.root, restore=True, apply=True)
        self.assertEqual(zone.read_bytes(), original)
        stage.stage(self.root, apply=True)
        self.assertEqual(json.loads(record.read_text())["version"], stage.VERSION)
        self.assertEqual((backup / zone.name).read_bytes(), original)
        self.assertEqual(zone.read_text(), stage.patch_zone(original.decode()))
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
            (stage.SZC, '{"Name":"other","Sources":[]}'),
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
        marker = markers.read_json(self.project / "data/gameplay.json")["perks"]["juggernog"]
        self.assertEqual(float(jugg.fields["angles"].split()[1]) % 360, (marker["yaw"] + 90) % 360)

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
    def test_map_description_matches_the_survival_level(self):
        data = markers.read_json(ROOT / "data/gameplay.json")
        lines = (ROOT / "gameplay/usermap.info").read_text("ascii").splitlines()
        info = dict(shlex.split(line) for line in lines)
        self.assertEqual(len(info), len(lines))
        self.assertEqual(info["mapName"], Path(stage.MAP).stem)
        self.assertEqual(info["title"], "Apartment Roulette")
        self.assertIn("Survive", info["description"])
        self.assertEqual(int(info["maxPlayers"]), len(data["starts"]))
        self.assertEqual((info["isZombieMap"], info["isModMap"]), ("1", "0"))

    def test_documented_markers_and_errors(self):
        base = markers.read_json(ROOT / "data/gameplay.json")
        markers.validate(base)
        mutations = [
            (("version",), True),
            (("version",), 99),
            (("wunderfizz", "origin"), base["jukebox"]["origin"]),
            (("jukebox", "origin"), base["wunderfizz"]["origin"]),
            (("jukebox", "yaw"), 90),
            (("wunderfizz", "origin"), [0, 0]),
            (("starts",), []),
            (("starts", 0), base["starts"][1]),
            (("starts", 1, "origin"), [10000, 0, 0]),
            (("doors", -1, "cost"), 0),
            (("doors", 1, "cost"), False),
            (("doors", 1, "to"), "zone_unit_2b"),
            (("doors", 0, "bounds"), [0] * 6),
            (("doors", 0, "trigger"), base["doors"][0]["bounds"]),
            (("zones", 1, "dog_spawns"), []),
            (("zones", 1, "name"), "start_zone"),
            (("zones", 0, "bounds", 1), base["zones"][0]["bounds"][0]),
            (("perks", "double_tap"), base["perks"]["speed_cola"]),
            (("zones", 3, "bounds"), base["zones"][0]["bounds"]),
            (("quest",), []),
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
        self.assertEqual(entities.count('"targetname" "zombie_door"'), 14)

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
        for hook in ("dog_rounds_allowed", "dog_setup_func", "dog_round_track_override", "dog_spawn_func"):
            with self.subTest(hook=hook), self.assertRaisesRegex(ValueError, "gameplay edits"):
                stage.patch_gsc(source.replace("test_after();", f"level.{hook} = &other;"))


if __name__ == "__main__":
    unittest.main()
