"""The outdoor spawn, receiver and indoor dismount must agree for all windows."""

import copy
from pathlib import Path
import unittest

from tools import build, check_routes, entries, iwmap, points, stage_map, stage_markers


class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = build.build_level()
        cls.data = points.gameplay()
        cls.routes = check_routes.Routes(cls.scene, cls.data)
        cls.boxes = [(s.bounds, s.label) for s in cls.scene.solids if s.surface != "window_clip"]
        cls.boxes.extend(
            (check_routes.proxy(role, marker), role) for role, marker in cls.routes.objects.items()
            if role in check_routes.FOOTPRINTS
        )

    def test_window_lane_and_dismount_clearances(self):
        self.assertEqual(len(self.data["windows"]), 9)
        self.assertEqual({w["zone"] for w in self.data["windows"]}, stage_markers.ZONES)
        self.assertEqual(len([s for s in self.scene.solids if s.surface == "window_clip"]), 9)
        for window in self.data["windows"]:
            for label, width, near, far, low, high in (
                ("opening", 31.99, -4.5, 5, 35.01, 115),
                ("landing", 17.5, -60, -8, 0.1, 91),
                ("approach", 31, 7, 122, 0.1, 85),
                ("queue", 42, 78, entries.back(window) - 10, 0.1, 82),
            ):
                a = entries.local(window, -width, near, low)
                b = entries.local(window, width, far, high)
                hull = (*map(min, a, b), *map(max, a, b))
                with self.subTest(window=window["id"], clearance=label):
                    self.assertEqual([name for box, name in self.boxes if stage_markers._touches(hull, box)], [])

    def test_outdoor_halls_are_private_and_land_only_in_their_zone(self):
        routes = self.routes
        all_reachable = routes.reachable(routes.all_open)
        regions = set()
        for w in self.data["windows"]:
            hall = routes.near(entries.local(w, 0, 42, 3))
            self.assertIsNotNone(hall)
            self.assertNotIn(hall, all_reachable)
            self.assertNotIn(hall, regions, w["id"])
            regions.add(hall)
            for side, depth in entries.lanes(w):
                self.assertEqual(routes.near(entries.local(w, side, depth, 4)), hall)
            node = routes.near(entries.local(w, 0, -40, 3))
            self.assertIsNotNone(node)
            for mask in range(routes.all_open + 1):
                self.assertEqual(node in routes.reachable(mask), w["zone"] in routes.expected(mask), (mask, w))

    def test_no_interior_defaults_or_script_relocations(self):
        factory = {"classname": "actor_spawner_zm_factory_zombie"}
        bodies = list(stage_markers.gameplay_entities(self.data, factory))
        text = iwmap.write_map([iwmap.entity("a", "worldspawn", {}), *bodies])
        doc = stage_map.parse_map(text)
        self.assertNotIn("find_flesh", text)
        self.assertNotIn("riser_location", text)
        actors = [e.fields for e in doc.entities if e.kind.startswith("actor_spawner_")]
        self.assertEqual(len(actors), 8)
        for e in actors:
            point = tuple(map(float, e["origin"].split()))
            self.assertFalse(any(check_routes.contains(point, b) for z in self.data["zones"] for b in z["bounds"]))
        for z in self.data["zones"]:
            matching = [e.fields for e in doc.entities if e.fields.get("targetname") == z["name"] + "_spawners"]
            dogs = [d for d in matching if d["script_noteworthy"] == "dog_location"]
            self.assertEqual(len(dogs), len(z["dog_spawns"]))
            for w in self.data["windows"]:
                if w["zone"] != z["name"]:
                    continue
                starts = [d for d in matching if d.get("script_string") == "nb_w_" + w["id"]]
                self.assertEqual([d["script_noteworthy"] for d in starts], ["spawn_location"] * 2)
                self.assertCountEqual([d["origin"] for d in starts],
                                      [iwmap.vector(entries.local(w, a, b, 4)) for a, b in entries.lanes(w)])
                pivot = stage_map._transform(w, {}, "window")
                self.assertEqual(iwmap.vector(pivot["origin"]), iwmap.vector(entries.local(w, 0, -8)))
                self.assertEqual((pivot["yaw"] - 90) % 360, w["yaw"])
        for path in (Path(__file__).resolve().parents[1] / "gameplay").glob("*.gsc"):
            self.assertNotRegex(path.read_text(), r"(?i)\b(?:forceTeleport|do_zombie_rise|spawn_zombie)\s*\(")

    def test_reject_bad_receiver_pairs_and_dog_tables(self):
        for key, value in (("yaw", 20), ("yaw", 0), ("id", "bath"), ("zone", "zone_garage")):
            data = copy.deepcopy(self.data)
            data["windows"][0][key] = value
            with self.assertRaises(ValueError):
                stage_markers.validate(data)
        for zone in range(len(self.data["zones"])):
            data = copy.deepcopy(self.data)
            data["zones"][zone]["dog_spawns"] = []
            with self.assertRaisesRegex(ValueError, "dog_spawns"):
                stage_markers.validate(data)
