"""Cabinet meshes and clips, personal music and paid perk inventory contracts."""

from __future__ import annotations

import io
import json
from pathlib import Path
import re
import tempfile
import unittest
import wave

from tools import art_assets, build, cabinet_props, check_routes, level, music_assets, perks, points, stage

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "gameplay"


class Cabinets(unittest.TestCase):
    def test_both_models_cook_with_a_single_painted_surface(self):
        self.assertEqual(set(cabinet_props.MODELS), {"nb_wunderfizz", "nb_jukebox"})
        for name, obj, pixels, spec in cabinet_props.assets():
            with self.subTest(name=name):
                slot = name + "_paint"
                packed, slots, triangles = art_assets.xmodel(obj, name, {slot})
                self.assertTrue(packed.startswith(b"*LZ4*"))
                self.assertEqual(slots, (slot,))
                self.assertTrue(3000 < triangles < 10000)
                art_assets._check_tiff(slot, pixels)
                self.assertEqual(spec["surface"], "metal")
                vertices = [list(map(float, line.split()[1:])) for line in obj.splitlines() if line.startswith("v ")]
                _, _, _, width, depth, height = level.CABINETS[name[3:]]
                self.assertTrue(all(abs(x) <= depth / 2 and abs(y) <= width / 2 and 0 <= z <= height
                                    for x, y, z in vertices))

    def test_east_facing_customer_space_matches_single_collision_hull(self):
        scene, data = build.build_level(), points.gameplay()
        self.assertNotIn("radios", data)
        script = stage.scripts()
        for key, unit in [("wunderfizz", "unit_2a"), ("jukebox", "unit_2b")]:
            x, y, z = data[key]["origin"]
            self.assertEqual((z, data[key]["yaw"]), (level.STOREY, 0))
            hull, = (s for s in scene.solids if s.label == f"{unit}/{key}")
            self.assertEqual(hull.surface, "clip")
            a, b, c, u, v, h = hull.bounds
            self.assertEqual(((a+u)/2, (b+v)/2, c), (x, y, z))
            self.assertEqual((v-b, u-a, h-c), level.CABINETS[key][3:])
            self.assertEqual(check_routes.customer(key, data[key]), [u+23, y, z])
            self.assertEqual(script.count(f'nb_cabinet( "{key}", "nb_{key}",'), 1)
            self.assertIn("nb_" + key, art_assets.RUNTIME_MODELS)
            self.assertFalse(any(check_routes.intersects([u+23, y, z], solid.bounds)
                                 for solid in scene.solids if solid.surface == "clip"))


class Jukebox(unittest.TestCase):
    def setUp(self):
        (ROOT / "build").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=ROOT / "build")
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        (self.project / "data").mkdir()
        self.path = self.project / "data/jukebox.json"
        self.path.write_bytes((ROOT / "data/jukebox.json").read_bytes())
        self.library = self.project / music_assets.LIBRARY

    def wav(self, number, frames):
        self.library.mkdir(parents=True, exist_ok=True)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as stream:
            stream.setparams((2, 2, 48000, 0, "NONE", ""))
            stream.writeframes(bytes(4 * frames))
        path = self.library / f"{number:02}.wav"
        path.write_bytes(buf.getvalue())
        return path

    def test_empty_library_browses_all_titles_without_requesting_a_sound(self):
        labels = music_assets.credits(self.project)
        self.assertEqual(len(labels), 47)
        self.assertEqual(labels[1], "01  Allergic  /  Post Malone")
        self.assertIn("LA CANCION", labels[22])
        self.assertEqual(labels[47], "47  Virtual Diva  /  Don Omar")
        self.assertEqual(music_assets.recordings(music_assets.library(self.project)), {})
        body = music_assets.script(self.project)
        self.assertEqual(body.count('", "", 0.0000 );'), 47)
        self.assertNotIn("spotify", body.lower())
        runtime = (GAME / "jukebox.gsc").read_text("ascii")
        self.assertEqual(runtime.count("PlayLocalSound("), 1)
        self.assertIn("self StopLocalSound( self.nb_playing )", runtime)
        self.assertNotIn("start_of_round", runtime)
        self.assertNotIn("level.nb_playing", runtime)
        self.assertIn("( self.nb_selection + total + step ) % total", runtime)

    def test_partial_local_playlist_is_in_order_with_lengths_from_pcm(self):
        self.wav(47, 72000)
        self.wav(12, 12000)
        script = music_assets.script(self.project)
        self.assertEqual(script.count("    nb_track("), 2)
        self.assertIn('"nb_jukebox_12", 0.2500', script)
        self.assertIn('"nb_jukebox_47", 1.5000', script)
        self.assertLess(script.index("nb_jukebox_12"), script.index("nb_jukebox_47"))
        self.assertEqual(len(music_assets.recordings(music_assets.library(self.project))), 2)
        self.wav(48, 8)
        with self.assertRaisesRegex(ValueError, "Invalid jukebox file"):
            music_assets.library(self.project)

    def test_reject_empty_truncated_and_mono_recordings(self):
        path = self.wav(1, 0)
        with self.assertRaisesRegex(ValueError, "Invalid track length"):
            music_assets.library(self.project)
        path = self.wav(1, 48)
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "truncated"):
            music_assets.library(self.project)
        with wave.open(str(path), "wb") as audio:
            audio.setparams((1, 2, 48000, 0, "NONE", ""))
            audio.writeframes(bytes(96))
        with self.assertRaisesRegex(ValueError, "16-bit stereo PCM"):
            music_assets.library(self.project)

    def test_labels_cannot_become_script_syntax(self):
        data = json.loads(self.path.read_text("utf-8"))
        data[1]["title"] = 'New "title"\\n^1[{+activate}];'
        self.path.write_text(json.dumps(data))
        self.assertNotRegex(music_assets.credits(self.project)[2], r'[";\\^{}]')
        data[3]["slot"] = data[2]["slot"]
        self.path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "credit 04"):
            music_assets.credits(self.project)


class Wunderfizz(unittest.TestCase):
    def test_all_custom_drinks_have_live_effects_and_the_native_pool_is_separate(self):
        self.assertEqual((len(perks.NATIVE), len(perks.HOUSE)), (7, 60))
        self.assertEqual(len({row[0] for row in perks.CATALOG}), 67)
        self.assertEqual(len({row[1] for row in perks.CATALOG}), 67)
        self.assertEqual(perks.script().count('    nb_drink( "'), 67)
        script = "\n".join((GAME / file).read_text("ascii") for file in
                           ("wunderfizz.gsc", "drinks_gear.gsc", "drinks_combat.gsc", "drinks_motion.gsc"))
        refs = set(re.findall(r'nb_has\( "([a-z_]+)" \)', script))
        refs |= set(re.findall(r'nb_lost\["([a-z_]+)"\]', script))
        self.assertEqual(refs, {key for key, *_ in perks.HOUSE})
        self.assertNotIn(" SetPerk(", script)
        self.assertIn("level.perk_purchase_limit = 7;", script)
        self.assertIn("self zm_perks::give_perk( drink.key, false )", script)

    def test_use_is_personal_atomic_and_charges_only_for_a_possible_grant(self):
        text = (GAME / "wunderfizz.gsc").read_text("ascii")
        buy = text.split("function nb_fizz_use()", 1)[1].split("function nb_fizz_activate", 1)[0]
        self.assertLess(buy.index("self nb_fizz_review()"), buy.index("self nb_charge("))
        self.assertLess(buy.index("if ( !options.size )"), buy.index("self nb_charge("))
        self.assertEqual(buy.count("self nb_charge( 1500 )"), 1)
        self.assertEqual(buy.count("RandomInt( options.size )"), 1)
        self.assertNotRegex(stage._mask(buy), r"\bwait(?:till)?\s*[ (0-9]")
        self.assertIn('level flag::get( "power_on" )', text)
        self.assertIn("!self nb_fizz_owned( drink )", text)
        self.assertIn("level.solo_lives_given >= 3", text)
        self.assertIn('self waittill( "player_downed" )', text)
        self.assertIn('self waittill( "bled_out" )', text)
        self.assertIn("self.nb_drinks[drink.key] = drink;", buy)

    def test_guide_and_round_interactions_match_active_perks(self):
        guide = (ROOT / "docs/PERKS.md").read_text("utf-8")
        for _, title, tip in perks.CATALOG:
            self.assertEqual(guide.count(f"| {title} | {tip} |"), 1)
        self.assertIn('drink.key == "specialty_armorvest" && nb_active( "C08" )',
                      (GAME / "wunderfizz.gsc").read_text("ascii"))
        self.assertIn('!victim nb_phd()', (GAME / "hazards.gsc").read_text("ascii"))
        self.assertIn('!person nb_has( "bramble" )', (GAME / "hazard_events.gsc").read_text("ascii"))
        self.assertIn('level.magicbox_should_upgrade_weapon_override = &nb_fizz_box_upgrade',
                      (GAME / "wunderfizz.gsc").read_text("ascii"))

    def test_secondary_damage_does_not_proc_perks_or_change_actor_spawns(self):
        combat = (GAME / "combat.gsc").read_text("ascii")
        attack = combat.split("function nb_outgoing", 1)[1].split("function nb_watch_deaths", 1)[0]
        self.assertLess(attack.index('mod == "MOD_TRIGGER_HURT"'), attack.index("nb_fizz_attack"))
        effects = (GAME / "drinks_combat.gsc").read_text("ascii")
        self.assertIn('self, self, "none", "MOD_TRIGGER_HURT"', effects)
        self.assertIn("if ( hits >= 10 )", effects)
        self.assertIn("set_zombie_run_cycle_restore_from_override()", effects)
        self.assertIn('self.animname != "zombie"', effects)
        self.assertNotRegex(effects, r"Spawn\(|SetOrigin\(|zombie_total\s*=")


if __name__ == "__main__":
    unittest.main()
