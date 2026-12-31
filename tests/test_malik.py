"""V3 dog scheduling, skinned mesh and binary conversion regressions."""

import math
import re
import struct
import unittest
from collections import Counter
from pathlib import Path

from tools import art_assets, malik, points, stage, stage_markers


class Pack(unittest.TestCase):
    def test_book_every_sixth_round_from_the_opener(self):
        gameplay = Path(__file__).resolve().parents[1] / "gameplay"
        draw = (gameplay / "draw.gsc").read_text("ascii")
        dog = (gameplay / "malik.gsc").read_text("ascii")
        start = draw.index('level waittill( "start_of_round" );')
        hook = draw.index("nb_book_malik( number );")
        self.assertLess(start, draw.index("number = level.round_number;", start))
        self.assertLess(draw.index("number = level.round_number;", start), hook)
        self.assertLess(hook, draw.index("continue;", start))
        self.assertEqual(draw.count("nb_book_malik("), 1)
        step, period = map(int, re.search(
            r"level\.next_dog_round = number \+ (\d+) - \( number % (\d+) \);", dog
        ).groups())
        for number in range(1, 151):
            self.assertEqual(number + step - number % period, 6 * (1 + number // 6))
        self.assertIn(f'self SetModel( "{malik.MODEL}" );', dog)
        self.assertLess(dog.index('self endon( "death" )'), dog.index('self waittill( "visible" )'))
        self.assertLess(dog.index('self waittill( "visible" )'), dog.index('clientfield::set( "dog_fx", 0 )'))
        self.assertNotRegex(dog, r"(?i)\b(?:Spawn|SetOrigin|DoDamage|Delete|weapon_give)\s*\(")
        self.assertNotRegex(stage.scripts(), r"\b(?:round_(?:spawn|wait)_func|dog_round_track_override|dog_spawn_func)\b")

    def test_native_factory_and_locations_remain_separate_from_the_lab(self):
        data = points.gameplay()
        self.assertEqual(sum(len(zone["dog_spawns"]) for zone in data["zones"]), 31)
        source = "".join(stage_markers.gameplay_entities(data, None))
        self.assertEqual(source.count('"script_noteworthy" "zombie_dog_spawner"'), 1)
        self.assertEqual(source.count('"script_noteworthy" "dog_location"'), 31)
        self.assertIn('"model" "zombie_wolf"', source)
        self.assertNotIn(malik.MODEL, source)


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
