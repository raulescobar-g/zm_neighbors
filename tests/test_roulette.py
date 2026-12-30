"""Offline checks on the actual GSC and the skinned model consumed by Mod Tools."""

import math
import re
import shlex
import struct
import unittest
from collections import Counter, namedtuple
from itertools import combinations
from pathlib import Path

from tools import art_assets, malik, points, roll_props, stage

ROOT = Path(__file__).resolve().parents[1]


Event = namedtuple("Event", "tier key family mode title tip")


class Roulette(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = (ROOT / "gameplay/roulette.gsc").read_text("ascii")
        cls.events = [Event(*re.findall(r'"([^"]+)"', row))
                      for row in cls.code.splitlines() if row.strip().startswith("nb_event( wheel,")]

    def body(self, name):
        return self.code.split("function nb_" + name + "(", 1)[1].split("\nfunction ", 1)[0]

    def test_catalog_descriptions_match_the_play_guide_and_dispatch(self):
        self.assertEqual(Counter(e.tier for e in self.events),
                         {"GOOD": 12, "MID": 8, "BAD": 9, "RARE": 8, "LEGENDARY": 5})
        self.assertEqual(len({e.key for e in self.events}), len(self.events))
        self.assertEqual(len({e.title for e in self.events}), len(self.events))
        guide = (ROOT / "docs/ROLLS.md").read_text("utf8")
        self.assertEqual(re.findall(r"^\| ([A-Z][A-Z0-9 -]+) \|", guide, re.M), [e.title for e in self.events])
        for event in self.events:
            self.assertLessEqual(len(event.title), 17)
            self.assertLessEqual(len(event.tip), 32)
            self.assertIn(event.mode, {"start", "all", "coop", "zm"})
            self.assertRegex(self.code, rf'(?:key|kills|loot|horde) == "{event.key}"')
        self.assertIn("zm_powerups::specific_powerup_drop", self.code)
        self.assertIn("zm_perks::give_random_perk()", self.code)
        self.assertIn('zombie_utility::set_zombie_run_cycle( speed )', self.code)

    def test_actual_weights_cover_all_100_values(self):
        body = self.body("tier")
        limits = [(int(n), t) for n, t in re.findall(r'if \( roll < (\d+) \)\s+return "(\w+)";', body)]
        limits.append((100, re.findall(r'return "(\w+)";', body)[-1]))
        outcomes = Counter(next(t for limit, t in limits if n < limit) for n in range(100))
        self.assertIn("nb_tier( RandomInt( 100 ) )", self.body("spin"))
        self.assertEqual(outcomes, {"GOOD": 32, "MID": 26, "BAD": 28, "RARE": 11, "LEGENDARY": 3})

    def test_nonstop_schedule_including_overlapping_malik_waves(self):
        rules = [tuple(map(int, m)) for m in re.findall(
            r'if \( number >= (\d+) && number % (\d+) == 0 \)\s+return (\d+);', self.body("count"))]
        self.assertEqual(rules, [(20, 3, 3), (10, 5, 2)])
        self.assertRegex(self.body("count"), r"return 1;\s*}\s*$")
        self.assertEqual(self.code.count('level waittill( "start_of_round" )'), 1)
        self.assertEqual(self.code.count("thread nb_roll("), 1)
        self.assertIn("nb_book_malik( number )", self.code)
        self.assertIn("number % 6 == 0", self.code)
        dog = (ROOT / "gameplay/malik.gsc").read_text("ascii")
        step, period = map(int, re.search(r"level\.next_dog_round = number \+ (\d+) - \( number % (\d+) \);", dog).groups())
        for number in range(1, 1501):
            self.assertEqual(number + step - number % period, (number // 6 + 1)*6)
            rolls = next((n for first, every, n in rules if number >= first and number % every == 0), 1)
            if number % 6 == 0:
                self.assertEqual(rolls, 3 if number >= 24 else 1)
        self.assertIn('self SetModel( "nb_malik" )', dog)
        self.assertNotRegex(dog, r"round_(spawn|wait)_func")
        self.assertNotRegex(self.code, r"(?i)\b(?:endgame|intermission|EnableInvulnerability|DoDamage|TakeWeapon)\(")

    def test_triples_have_legal_draws_even_after_excluding_three_previous_picks(self):
        # Exhaust every legal pair from the shipped catalog. The next reel
        # may also exclude up to three prior results, including after a quit.
        eligible = self.body("eligible")
        self.assertIn('entry.mode == "coop" && players < 2', eligible)
        self.assertIn('entry.mode == "zm" && number % 6 == 0', eligible)
        self.assertIn('number == 1 && entry.mode != "start"', eligible)
        self.assertIn("entry.key == last.key", eligible)
        self.assertIn("entry.family == other.family", eligible)
        self.assertIn("preferred = legal;", self.body("spin"))
        self.assertNotIn("while", self.body("spin"))
        self.assertEqual({e.key for e in self.events if e.mode == "start"},
                         {"cash", "bottomless", "double_points", "bounty"})
        self.assertTrue(all(e.mode == "zm" for e in self.events if e.family == "horde"))
        pairs = set(re.findall(r'entry\.family == "(\w+)" && other\.family == "(\w+)"', eligible))
        self.assertEqual(pairs, {("horde", "supply"), ("supply", "horde"), ("loot", "hazard"), ("hazard", "loot")})

        def allowed(a, b):
            return (a.family != b.family and (a.family, b.family) not in pairs
                    and {a.key, b.key} != {"king", "chain"})

        for banned in (set(), {"coop"}, {"zm"}, {"zm", "coop"}):
            pool = [e for e in self.events if e.mode not in banned]
            for a, b in combinations(pool, 2):
                if allowed(a, b):
                    count = sum(allowed(a, c) and allowed(b, c) for c in pool)
                    self.assertGreater(count, 3, (banned, a.key, b.key))

    def test_reels_share_the_round_but_have_separate_clocks(self):
        self.assertIn("slot < 3", self.body("board"))
        self.assertEqual(self.code.count("NewHudElem()"), 1)
        self.assertIn("board.parts[board.parts.size] = item", self.body("item"))
        self.assertIn("foreach ( item in board.parts )", self.body("remove_board"))
        self.assertIn("item Destroy()", self.body("remove_board"))
        self.assertIn("item.alpha = 0", self.body("hide"))
        self.assertNotRegex(self.code, r"SetText\([^;\n]*\+")
        self.assertIn("nb_effect( spins[i], board.reels[i] )", self.body("roll"))
        self.assertIn("reel.seconds SetValue( 20 - Int( pulse / 10 ) )", self.body("timed"))
        self.assertIn("pulse < 200", self.body("timed"))
        self.assertIn("pulse % 60 == 0", self.body("timed"))
        self.assertIn("nb_clear_reel( reel )", self.body("timed"))
        self.assertIn("fine = Int( Min( amount, self.score ) )", self.code)
        self.assertIn("add_to_player_score( Int( amount ) )", self.code)
        self.assertIn("if ( gun != held || gun.clipSize <= 0 )", self.body("mag"))

    def test_live_props_cannot_pay_twice_or_persist_across_rounds(self):
        for func in ("roll", "wave", "effect", "headshots", "on_kill", "pickup", "bounce", "life", "mine"):
            for signal in ("end_game", "end_of_round"):
                self.assertIn(f'level endon( "{signal}" )', self.body(func), func)
        self.assertIn('level waittill( "end_of_round" )', self.body("expire"))
        self.assertIn("self Delete()", self.body("expire"))
        self.assertIn('self notify( "nb_finished" )', self.body("retire"))
        self.assertIn("prop NotSolid()", self.body("prop"))
        self.assertIn("prop thread nb_expire()", self.body("prop"))
        self.assertIn("state.balls = 1", self.body("wave"))
        self.assertIn("state.balls = 3", self.body("wave"))
        kill = self.body("on_kill")
        self.assertLess(kill.index("state.balls--"), kill.index("thread nb_pickup( spot, true )"))
        self.assertLess(kill.index("state.chips--"), kill.index("thread nb_pickup( spot, false )"))
        pickup = self.body("pickup")
        self.assertLess(pickup.index("!nb_visible("), pickup.index("prop nb_retire()"))
        self.assertLess(pickup.index("prop nb_retire()"), pickup.index("buddy nb_award("))
        self.assertIn("tick < 150", pickup)
        self.assertIn("Distance( person.origin, feet ) > 48", pickup)
        self.assertIn("!nb_visible(", self.body("pull"))
        self.assertIn("!nb_visible(", self.body("mine"))
        self.assertIn("GetTime() - person.nb_blast < 1000", self.body("mine"))
        self.assertIn('state.horde == "cones"', self.body("headshots"))
        self.assertIn('self Attach( "nb_crown", "j_head", true )', self.body("modify"))
        self.assertIn('self Attach( "nb_traffic_cone", "j_head", true )', self.body("modify"))
        self.assertIn("state.crowned = true", self.body("modify"))
        self.assertIn("self nb_scale( 8 )", self.body("modify"))
        self.assertIn("actor.nb_modified = level.round_number", self.body("wave"))
        self.assertIn("if ( malik ||", self.body("wave"))

    def test_script_hooks_and_calls_match_the_declared_signatures(self):
        scripts, _ = stage.script_additions()
        source = re.sub(r'"(?:\\.|[^"\\])*"', 'string', stage._mask(scripts, strings=False))
        calls = re.findall(r"\b(?:nb_|neighbors_)\w+\s*\(", source)
        declarations = re.findall(r"\bfunction\s+(\w+)\s*\(([^)]*)\)", source)
        arity = {name: args.count(",") + bool(args.strip()) for name, args in declarations}
        self.assertEqual(len(arity), len(declarations))
        self.assertGreater(len(calls), len(arity))
        for call in re.finditer(r"\b((?:nb_|neighbors_)\w+)\s*\(", source):
            # Commas inside a vector, a subscript or a nested call do not
            # separate arguments to the outer function.
            name = call[1]
            self.assertIn(name, arity)
            depth, count = 0, 0
            for pos in range(call.end(), len(source)):
                char = source[pos]
                if char == ")" and depth == 0:
                    count += bool(source[call.end():pos].strip())
                    break
                if char in "([":
                    depth += 1
                elif char in ")]":
                    depth -= 1
                elif char == "," and depth == 0:
                    count += 1
            else:
                self.fail(f"Unterminated call to {name}")
            self.assertEqual(count, arity[name], name)

    def test_mine_size_and_models_match_the_visual_warning(self):
        scripts, _ = stage.script_additions()
        for model in art_assets.RUNTIME_MODELS:
            self.assertIn(f'"{model}"', scripts)
        kill = self.body("on_kill")
        self.assertIn("else if ( state.chips > 0 )", kill)
        self.assertLess(kill.index("state.balls > 0"), kill.index("state.chips > 0"))
        mine = self.body("mine")
        self.assertIn('ring nb_retire()', mine)
        radius = int(re.search(r'Distance\( person.origin, feet \) > (\d+)', mine)[1])
        ring = next(obj for name, obj, _, _ in roll_props.assets() if name == roll_props.RING)
        distances = [math.hypot(*map(float, line.split()[1:3])) for line in ring.splitlines() if line.startswith("v ")]
        self.assertAlmostEqual(max(distances), radius, places=5)
        self.assertGreater(min(distances), 0.9 * radius)

    def test_numeric_units_in_the_menu_quest_and_doors(self):
        data = points.gameplay()
        self.assertEqual([x["label"] for x in data["quest"]],
                         ["Range timer", "1A TV", "1B radio", "2A amplifier", "2B TV"])
        self.assertNotIn("power_on", self.code)
        self.assertNotIn("nb_open_return", self.code)
        circuit = (ROOT / "gameplay/circuit.gsc").read_text("ascii")
        self.assertEqual(dict(re.findall(r'names\["nb_open_(\w+)"\] = "([^"]+)";', circuit)),
                         {"unit_1b": "Unit 1B", "unit_2a": "Unit 2A", "unit_2b": "Unit 2B",
                          "garage": "Garage", "garden": "Courtyard", "kitchen": "Kitchen"})
        lines = (ROOT / "gameplay/usermap.info").read_text("ascii").splitlines()
        info = dict(shlex.split(line) for line in lines)
        self.assertEqual(len(info), len(lines))
        self.assertEqual(info["mapName"], Path(stage.MAP).stem)
        self.assertEqual(info["title"], "Apartment Roulette")
        self.assertIn("Malik", info["description"])
        self.assertEqual(int(info["maxPlayers"]), len(data["starts"]))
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
