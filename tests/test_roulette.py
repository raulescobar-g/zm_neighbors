"""Offline checks on the actual GSC and the skinned model consumed by Mod Tools."""

import math
import re
import shlex
import struct
import unittest
from collections import Counter
from pathlib import Path

from tools import art_assets, malik, points, roll_props, stage

ROOT = Path(__file__).resolve().parents[1]


class HouseRules(unittest.TestCase):
    def setUp(self):
        self.code = (ROOT / "gameplay/roulette.gsc").read_text("ascii")

    def cards(self, deck):
        start, end = stage._function(stage._mask(self.code), "nb_" + deck)
        return re.findall(r'nb_card\( deck, "(\w+)", "([^"]+)", "([^"]+)" \);', self.code[start:end])

    def test_decks_have_unique_short_labels_and_real_effects(self):
        treats, dares = self.cards("treats"), self.cards("dares")
        self.assertEqual([key for key, _, _ in treats[:4]], ["couch", "bottomless", "double_points", "tips"])
        all_cards = treats + dares
        self.assertEqual((len(treats), len(dares)), (12, 12))
        self.assertEqual(len({c[0] for c in all_cards}), len(all_cards))
        self.assertEqual(len({c[1] for c in all_cards}), len(all_cards))
        self.assertTrue(all(len(title) <= 24 and len(tip) <= 40 for _, title, tip in all_cards))
        for key, _, _ in all_cards:
            if key not in {"full_ammo", "minigun", "double_points", "insta_kill"}:
                self.assertRegex(self.code, rf'\bkey == "{key}"')
        self.assertIn("zm_powerups::specific_powerup_drop", self.code)
        self.assertIn("nb_players().size < 2", self.code)
        self.assertIn('card.key == deck.previous', self.code)
        self.assertIn('deck.cards[pick] = deck.cards[deck.left]', self.code)

    def test_fetch_and_cones_have_limits_and_teardown(self):
        def body(name):
            return self.code.split("function nb_" + name + "(", 1)[1].split("\nfunction ", 1)[0]

        self.assertIn('card.key == "cones" && level.round_number % 6 == 0', body("draw"))
        self.assertIn('Attach( "nb_traffic_cone", "j_head", true )', body("cones"))
        self.assertIn("150 * ( person.headshots - person.nb_heads )", body("cones"))
        self.assertIn('gift.key == "fetch"', body("roll"))
        self.assertIn('else if ( malik )', body("roll"))
        self.assertEqual(re.findall(r"thread nb_fetch\( (\d+) \)", body("roll")), ["3", "1"])
        on_death = body("on_drop")
        self.assertLess(on_death.index('waittill( "death" )'), on_death.index("basket.left <= 0"))
        self.assertLess(on_death.index("basket.left--"), on_death.index("thread nb_ball("))
        pickup = body("ball")
        self.assertIn('ball SetModel( "nb_tennis_ball" )', pickup)
        self.assertIn("ball NotSolid()", pickup)
        self.assertIn("Distance( person.origin, feet ) > 48", pickup)
        self.assertLess(pickup.index('trace["fraction"] < 1'), pickup.index("buddy nb_award( 300 )"))
        self.assertEqual(pickup.count('ball notify( "nb_collected" )'), 2)
        self.assertEqual(pickup.count("ball Delete()"), 2)
        for func in ("fetch", "on_drop", "ball", "bounce"):
            self.assertIn('level endon( "end_of_round" )', body(func))
        self.assertIn('level waittill( "end_of_round" )', body("end_ball"))
        self.assertIn("self Delete()", body("end_ball"))

    def test_rotation_is_endless_and_round_effects_are_bounded(self):
        self.assertEqual(self.code.count('level waittill( "start_of_round" )'), 1)
        self.assertEqual(self.code.count("thread nb_roll("), 1)
        self.assertIn("nb_book_malik( number )", self.code)
        self.assertIn('level waittill( "end_of_round" )', self.code)
        self.assertIn('level endon( "end_of_round" )', self.code)
        self.assertIn('fine = Int( Min( 150, person.score ) )', self.code)
        self.assertIn('add_to_player_score( Int( amount ) )', self.code)
        self.assertNotRegex(self.code, r"(?i)\b(?:endgame|intermission|EnableInvulnerability|DoDamage|TakeWeapon)\(")
        self.assertNotRegex(self.code, r"SetText\([^;\n]*\+ [a-zA-Z_]+\s*\)")
        self.assertEqual(self.code.count("NewHudElem()"), 1)
        items = set(re.findall(r"board\.(\w+) = nb_item\(", self.code))
        self.assertEqual(items, set(re.findall(r"board\.(\w+) Destroy\(", self.code)))
        self.assertEqual(items, set(re.findall(r"board\.(\w+)\.alpha = 0", self.code)))
        self.assertIn("board.clock SetValue( left )", self.code)

    def test_timed_bonus_countdown_survives_double_rolls(self):
        timer = self.code.split("function nb_bonus_time(", 1)[1].split("\nfunction ", 1)[0]
        self.assertIn("board.seconds SetValue( 20 - Int( pulse / 10 ) )", timer)
        self.assertIn("stacked && pulse == 25", timer)
        self.assertIn("!stacked && pulse == 50", timer)
        self.assertNotIn("board.clock", timer)
        gift = self.code.split("function nb_gift(", 1)[1].split("\nfunction ", 1)[0]
        self.assertIn("pulse < 200", gift)
        self.assertIn("nb_bonus_time( board, gift.title, stacked, pulse )", gift)
        self.assertLess(gift.index("wait 0.1"), gift.index("nb_hide_timer( board )"))
        self.assertIn('MALIK ROUND    /    DOUBLE TROUBLE', self.code)

    def test_malik_tracks_exactly_every_six_rounds(self):
        gsc = (ROOT / "gameplay/malik.gsc").read_text("ascii")
        expr = re.search(r"level\.next_dog_round = number \+ (\d+) - \( number % (\d+) \);", gsc)
        self.assertIsNotNone(expr)
        step, period = map(int, expr.groups())
        for number in range(1, 1501):
            self.assertEqual(number + step - number % period, (number // 6 + 1)*6)
        self.assertIn("number % 6 == 0", self.code)
        self.assertIn('self SetModel( "nb_malik" )', gsc)
        self.assertNotIn("round_spawn_func", gsc)
        self.assertNotIn("round_wait_func", gsc)

    def test_rent_waits_for_a_clear_shot_and_counts_one_household_kill(self):
        source = stage._mask(self.code)
        a, b = stage._function(source, "nb_rent_ready")
        ready = self.code[a:b]
        self.assertIn("GetAITeamArray( level.zombie_team )", ready)
        self.assertIn("IsAlive( actor )", ready)
        self.assertIn("!IsDefined( actor.nb_malik_visible )", ready)
        dog = (ROOT / "gameplay/malik.gsc").read_text("ascii")
        self.assertLess(dog.index('self waittill( "visible" )'), dog.index("self.nb_malik_visible = true"))
        self.assertIn("BulletTrace(", ready)
        self.assertIn('trace["entity"] == actor', ready)
        countdown = self.code.split("function nb_countdown(", 1)[1].split("\nfunction ", 1)[0]
        wait_at = countdown.index("while ( !nb_rent_ready() )")
        self.assertLess(wait_at, countdown.index("person.nb_initial_kills = person.kills"))
        self.assertLess(wait_at, countdown.index("board.clock SetValue( left )"))
        self.assertIn('task.key == "rent" && person.nb_pass', countdown)
        self.assertIn("if ( person.nb_pass || rent_paid )", countdown)

    def test_four_neighbors_and_optional_wifi(self):
        data = points.gameplay()
        self.assertTrue({"zone_fer", "zone_mau"} <= {z["name"] for z in data["zones"]})
        self.assertEqual([x["label"] for x in data["quest"]],
                         ["Range timer", "Raul's TV", "Fer's radio", "Mau's amp", "Eddie's TV"])
        self.assertNotIn("power_on", self.code)
        self.assertNotIn("nb_open_return", self.code)
        circuit = (ROOT / "gameplay/circuit.gsc").read_text("ascii")
        self.assertNotIn("initial_blackscreen_passed", circuit)
        self.assertIn("Wi-Fi", circuit)

    def test_local_menu_entry_matches_the_map(self):
        lines = (ROOT / "gameplay/usermap.info").read_text("ascii").splitlines()
        info = dict(shlex.split(line) for line in lines)
        self.assertEqual(len(info), len(lines))
        self.assertEqual(info["mapName"], Path(stage.MAP).stem)
        self.assertEqual(info["title"], "Neighbors")
        self.assertIn("Malik", info["description"])
        self.assertEqual(int(info["maxPlayers"]), len(points.gameplay()["starts"]))
        self.assertEqual((info["isZombieMap"], info["isModMap"]), ("1", "0"))


class RollProps(unittest.TestCase):
    def test_watertight_shapes_readable_uvs_and_outward_normals(self):
        assets = list(roll_props.assets())
        self.assertEqual(tuple(item[0] for item in assets), roll_props.MODELS)
        self.assertEqual(assets, list(roll_props.assets()))
        for name, obj, image, spec in assets:
            with self.subTest(prop=name):
                paint = name + "_paint"
                art_assets._check_tiff(paint, image)
                data, slots, count = art_assets.xmodel(obj, name, {paint})
                self.assertTrue(data.startswith(b"*LZ4*"))
                self.assertEqual(slots, (paint,))
                self.assertIn("surface", spec)
                edges = Counter()
                records = {k: [None] for k in ("v", "vt", "vn")}
                for line in obj.splitlines():
                    kind, *fields = line.split()
                    if kind in records:
                        records[kind].append(tuple(map(float, fields)))
                    if kind != "f":
                        continue
                    pts, tex, normals = zip(*(map(int, f.split("/")) for f in fields), strict=True)
                    a, b, c = pts
                    edges.update(((a, b), (b, c), (c, a)))
                    p, q, r = [records["v"][i] for i in pts]
                    face = malik.cross(malik.sub(q, p), malik.sub(r, p))
                    for index in normals:
                        self.assertGreater(sum(x*y for x, y in zip(face, records["vn"][index], strict=True)), 0)
                    (a, b), (c, d), (e, f) = [records["vt"][i] for i in tex]
                    self.assertGreater(abs((c-a)*(f-b) - (e-a)*(d-b)), 1e-7)
                    self.assertLessEqual(max(a, c, e) - min(a, c, e), 0.05)
                self.assertEqual(len(edges), count * 3)
                self.assertTrue(all(n == edges[b, a] == 1 for (a, b), n in edges.items()))
                self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in records["vt"][1:]))


class Malik(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = malik.mesh()

    def test_joint_chain_skinning_and_proportions(self):
        joints = malik.rig()
        self.assertEqual(next(iter(joints)), "tag_origin")
        for parent, position, axes in joints.values():
            if parent is not None:
                self.assertIn(parent, joints)
            self.assertTrue(all(math.isfinite(component) for component in position))
            for axis in axes:
                self.assertAlmostEqual(math.hypot(*axis), 1)
            self.assertEqual(malik.cross(axes[0], axes[1]), axes[2])
        self.assertGreater(len(self.mesh.positions), 9000)
        self.assertLess(len(self.mesh.positions), 65536)
        influences = Counter()
        for weights in self.mesh.weights:
            self.assertTrue(weights.keys() <= joints.keys())
            self.assertTrue(0 < len(weights) <= 4)
            self.assertAlmostEqual(sum(weights.values()), 1)
            self.assertGreater(min(weights.values()), 0)
            influences.update(weights.keys())
        for part in ("j_head", "j_jaw", "j_tail3", "j_palm_ri", "j_palm_le", "j_ball_ri", "j_ball_le"):
            self.assertGreater(influences[part], 15)
        z = [v[2] for v in self.mesh.positions]
        self.assertTrue(0 <= min(z) < .5 and 50 < max(z) < 60)

    def test_watertight_sections_and_index_bounds(self):
        mesh = self.mesh
        edges = Counter()
        for slot, a, b, c in mesh.faces:
            self.assertIn(slot, (0, 1))
            p, q, r = [mesh.positions[i] for i in (a, b, c)]
            cross = malik.cross(malik.sub(q, p), malik.sub(r, p))
            self.assertGreater(math.hypot(*cross), 1e-7)
            for i in (a, b, c):
                self.assertGreater(sum(x*y for x, y in zip(cross, mesh.normals[i], strict=True)), 0)
            edges.update(((a, b), (b, c), (c, a)))
        self.assertTrue(all(n == edges[b, a] == 1 for (a, b), n in edges.items()))
        self.assertEqual(len(mesh.positions), len(mesh.normals))
        self.assertEqual(len(mesh.positions), len(mesh.uv))
        for normal in mesh.normals:
            self.assertAlmostEqual(math.hypot(*normal), 1)
        self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in mesh.uv))

    def test_coat_seam_and_detail_atlas(self):
        for slot, *ids in self.mesh.faces:
            uv = self.mesh.face_uv(slot, ids)
            self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in uv))
            (a, b), (c, d), (e, f) = uv
            self.assertGreater(abs((c-a)*(f-b) - (e-a)*(d-b)), 1e-7)
            span = max(a, c, e) - min(a, c, e)
            if slot == 0:
                self.assertLessEqual(span, .125)
            else:
                self.assertLessEqual(span, .125/8)
                self.assertEqual(len({(int(u*4), int(v*4)) for u, v in uv}), 1)

    def test_animated_model_records_and_textures(self):
        blob = art_assets.labrador_model()
        self.assertEqual(blob, art_assets.labrador_model())
        self.assertEqual(blob[:5], b"*LZ4*")
        raw = blob[-int.from_bytes(blob[5:9], "little"):]
        joints = malik.rig()
        self.assertEqual(struct.unpack_from("<6H", raw), (0x46C8, 0, 0x24D1, 7, 0x76BA, len(joints)))
        at = 12
        for i, (name, (parent, _, _)) in enumerate(joints.items()):
            p = -1 if parent is None else list(joints).index(parent)
            self.assertEqual(struct.unpack_from("<Hxxii", raw, at), (0xF099, i, p))
            end = raw.index(b"\0", at+12)
            self.assertEqual(raw[at+12:end].decode(), name)
            at = (end+4) & ~3
        for i in range(len(joints)):
            self.assertEqual(struct.unpack_from("<HH", raw, at), (0xDD9A, i))
            at += 60
        self.assertEqual(struct.unpack_from("<HH", raw, at), (0x950D, len(self.mesh.positions)))
        at += 4
        for i, weights in enumerate(self.mesh.weights):
            self.assertEqual(struct.unpack_from("<HH", raw, at), (0x8F03, i))
            self.assertEqual(struct.unpack_from("<HH", raw, at+20), (0xEA46, len(weights)))
            at += 24
            for name, value in sorted(weights.items(), key=lambda p: -p[1]):
                code, joint, weight = struct.unpack_from("<HHf", raw, at)
                self.assertEqual((code, joint), (0xF1AB, list(joints).index(name)))
                self.assertAlmostEqual(value, weight)
                at += 8
        self.assertEqual(struct.unpack_from("<HxxI", raw, at), (0xBE92, len(self.mesh.faces)))
        self.assertIn(b"nb_malik_detail\0", raw)
        self.assertIn(b"nb_malik_coat\0", raw)
        images = malik.textures()
        self.assertEqual(images, malik.textures())
        for name, payload in images.items():
            art_assets._check_tiff(name, payload)
