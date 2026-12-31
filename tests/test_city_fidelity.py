"""Offline surface, prop envelope and timing checks for C01-C14 and X01-X02."""

import math
import re
import struct
import unittest
from pathlib import Path

from tools import city_effects, event_mesh, hazard_props

SCRIPT = (Path(__file__).resolve().parents[1] / "gameplay/hazard_events.gsc").read_text("ascii")


def body(name):
    return SCRIPT.split(f"function nb_c_{name}(", 1)[1].split("\nfunction ", 1)[0]


def mesh(key):
    result = event_mesh.Mesh()
    next(build for name, build, *_ in hazard_props.BUILDERS if name == key)(result)
    return result


def triangles(model):
    positions, uvs, normals = map(list, (model.vertices, model.coords, model.normals))
    for face in model.faces:
        corners = [tuple(int(i) - 1 for i in c.split("/")) for c in face]
        yield tuple((positions[i], uvs[j], normals[k]) for i, j, k in corners)


class CitySurfaces(unittest.TestCase):
    def test_all_triangles_have_area_matching_normals_and_unfolded_uvs(self):
        for name, *_ in hazard_props.BUILDERS:
            with self.subTest(name=name):
                model = mesh(name)
                seen = set()
                for triangle in triangles(model):
                    points, uv, normals = zip(*triangle)
                    key = tuple(sorted(points))
                    self.assertNotIn(key, seen)
                    seen.add(key)
                    normal = event_mesh._cross(*points)
                    for index, n in enumerate(normals):
                        self.assertGreater(math.dist(points[index - 1], points[index]), .05)
                        self.assertAlmostEqual(math.hypot(*n), 1, places=5)
                        self.assertGreater(event_mesh._dot(normal, n), .1)
                    (u, v), (x, y), (r, s) = uv
                    self.assertGreater(abs((x - u) * (s - v) - (y - v) * (r - u)), 1e-12)

    def test_transparent_art_has_feathered_edges_and_intermediate_opacity(self):
        for key in ("flame", "vapor", "tread"):
            with self.subTest(key=key):
                # These locally generated TIFFs have one uncompressed strip.
                image = city_effects.image(key)
                count = struct.unpack_from("<H", image, 8)[0]
                directory = struct.iter_unpack("<HHII", image[10:10 + count * 12])
                tags = {tag: value for tag, _, _, value in directory}
                self.assertEqual((tags[259], tags[277], tags[338]), (1, 4, 2))
                w, h = tags[256], tags[257]
                alpha = image[tags[273] + 3::4]
                self.assertEqual(len(alpha), w * h)
                edges = alpha[:w] + alpha[-w:] + alpha[::w] + alpha[w - 1::w]
                self.assertEqual(max(edges), 0)
                self.assertGreater(max(alpha), 145)
                self.assertGreater(len(set(alpha)), 100)
                self.assertGreater(sum(15 < a < 130 for a in alpha), .12 * w * h)

    def test_models_match_their_floor_and_hit_envelopes(self):
        for key in ("warden", "mist"):
            # Both actors turn in a clear 16-unit standing hull.
            verts = mesh(key).vertices
            self.assertLessEqual(max(math.hypot(x, y) for x, y, z in verts), 16)
            self.assertTrue(all(0 <= z <= 69 for x, y, z in verts))
        for key, z in (("dish", 77), ("boiler", 82)):
            self.assertGreater(min(h + z for x, y, h in mesh(key).vertices), 65)
        self.assertTrue(all(abs(x) <= 26 and abs(y) <= 10 and 0 < z < 4
                            for x, y, z in mesh("fissure").vertices))
        self.assertTrue(all(math.hypot(x, y) <= 112 for x, y, z in mesh("vapor").vertices))
        self.assertTrue(all(abs(x) <= 13 and abs(y) <= 11 and z >= 0
                            for x, y, z in mesh("collector").vertices))
        self.assertAlmostEqual(min(z for x, y, z in mesh("wall").vertices), -34)
        self.assertTrue(all(0 < z <= .25 for x, y, z in mesh("tread").vertices))
        self.assertAlmostEqual(min(z for x, y, z in mesh("empty").vertices), -2.24)
        self.assertIn("target = floor + ( 0, 0, 2.24 )", body("drop"))


class CityMotion(unittest.TestCase):
    def test_walker_timing_tracks_distance_and_keeps_the_original_loop_length(self):
        patrol = body("patrol")
        strides = list(map(float, re.findall(r"stride = ([\d.]+);", patrol)))
        self.assertEqual(len(strides), 2)
        self.assertIn("Distance2D( start, finish ) / stride + 0.5", patrol)
        self.assertIn("walker MoveTo( finish, 0.05 * steps, ease_in, ease_out )", patrol)
        for field in ("lane", "west"):
            lane = [tuple(map(int, xyz.split(", "))) for xyz in
                    re.findall(rf"{field}\[\d+\] = \( ([\d, -]+) \);", SCRIPT)]
            distances = [math.dist(a, b) for a, b in zip(lane, lane[1:])]
            self.assertEqual(sum(distances), 580)
            for stride, duration in zip(strides, (9.8, 15.4)):
                ticks = [int(d / stride + .5) for d in distances]
                self.assertAlmostEqual(.05 * sum(ticks), duration)
                self.assertGreaterEqual(.05 * min(ticks), .4)
                for count, length in zip(ticks, distances):
                    self.assertLess(abs(length / count / stride - 1), .06)
        self.assertIn("nb_c_visible( contact, 34 )", patrol)
        self.assertEqual(patrol.count("walker.angles ="), 1)

    def test_equipment_and_wall_do_not_snap_to_new_positions_or_yaws(self):
        self.assertNotRegex(SCRIPT, r"\b(?:dish|gauge|wall|walker)\.origin\s*=")
        for key, obj in (("transmitter", "dish"), ("boiler", "gauge")):
            self.assertIn(f"{obj} nb_c_track(", body(key))
            self.assertIn("wait 0.05;", body(key))
        self.assertIn("self MoveTo( position, 0.05 )", body("track"))
        self.assertIn("flat = ( delta[0], delta[1], 0 )", body("wall"))
        self.assertIn("wall nb_c_turn(", body("wall"))
        self.assertNotIn("well.angles", body("pull"))
        yaw, seconds = map(float, re.search(r"well RotateYaw\( (\d+), (\d+)", body("pull")).groups())
        self.assertAlmostEqual(yaw / seconds, 260)

    def test_wall_checks_full_width_and_keeps_a_rear_approach(self):
        search = body("wall_start")
        self.assertIn("i < 3", search)
        self.assertIn("trace[\"fraction\"] * 0.9", search)
        self.assertIn("if ( !cost )", search)
        self.assertIn("!IsAlive( actor )", search)
        self.assertIn('support["fraction"] >= 1', search)
        self.assertIn("Abs( spot[2] - floor[2] - 34 ) > 3", search)
        width = max(abs(y) for x, y, z in mesh("wall").vertices)
        self.assertEqual(math.ceil(width), int(re.search(r"side \* (\d+)", search)[1]))
        # A zombie on the centerline at the old spawn point clears the
        # alternative wall by its entire standing radius on either side.
        turns = re.findall(r"turn [+-]= (\d+)", search)
        self.assertEqual(len(turns), 2)
        for angle in map(int, turns):
            self.assertLess(angle, 30)
            self.assertGreater((142 - 6) * math.sin(math.radians(angle)), width + 16)
        for term in ("wait 1.2;", "7.0 / dist", "person nb_hurt( 24 )", "wait 1.8;"):
            self.assertIn(term, body("wall"))

    def test_straight_shot_moves_once_and_checks_the_whole_flight(self):
        bolt, impact = body("bolt"), body("struck")
        self.assertEqual(bolt.count("bolt MoveTo("), 1)
        self.assertLess(bolt.index("BulletTrace("), bolt.index("bolt MoveTo("))
        self.assertLess(bolt.index("bolt MoveTo("), bolt.index("while ("))
        self.assertIn("start + direction * 528", bolt)
        self.assertIn("Distance( start, finish ) / 220.0", bolt)
        self.assertIn("person nb_c_struck( start, dest )", bolt)
        self.assertIn("person nb_hurt( 32 )", bolt)
        self.assertIn("VectorDot( eye - start, flat ) / length_sq", impact)
        self.assertIn("Distance2D( hit, eye ) <= 17 && self nb_c_visible(", impact)

    def test_evidence_expires_and_responds_only_to_real_movements_and_perk_loss(self):
        decaf = body("decaf")
        self.assertLess(decaf.index('notify( "specialty_armorvest_stop" )'), decaf.index("nb_c_drop()"))
        tracks = body("tracks")
        for condition in ("i < 80 && prints < 4", "step < 15", "step > 42", "self nb_m_armored()"):
            self.assertIn(condition, tracks)
        for key in ("tracks", "drop"):
            cue = body(key)
            self.assertLess(cue.index("self nb_c_floor("), cue.index("nb_prop("))
            self.assertIn("thread nb_c_dry()", cue)
        for key in ("tracks", "drop", "dry"):
            self.assertIn('level endon( "nb_round_over" );', body(key))
        dry = body("dry")
        self.assertLess(dry.index("wait 3;"), dry.index("self nb_retire()"))
        self.assertNotIn('self endon( "nb_finished" )', dry)

    def test_gate_rotations_and_steam_warning_complete_before_the_next_transition(self):
        toll = body("toll")
        self.assertIn("now >= moving_until && raised != wanted", toll)
        movement = int(re.search(r"moving_until = now \+ (\d+)", toll)[1])
        durations = re.findall(r"arm RotatePitch\( -?\d+, ([.\d]+)", toll)
        self.assertEqual(len(durations), 2)
        self.assertGreaterEqual(movement, 1000 * max(map(float, durations)))
        burst = body("burst")
        self.assertLess(burst.index("wait 1.35;"), burst.index("person nb_hurt( 55 )"))
        self.assertLess(burst.index("mark nb_retire()"), burst.index('"nb_c_vapor"'))
        self.assertNotIn("mark MoveTo(", burst)
        self.assertNotIn("flame MoveTo(", body("fire"))
