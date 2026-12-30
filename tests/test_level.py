"""Regression checks against the exported four-apartment block. No native tools."""

from __future__ import annotations

import json
import math
import re
import unittest
from collections import Counter
from itertools import combinations, pairwise
from pathlib import Path

from tools import build, furnish, iwmap, level, points, stage_map, stage_markers
from tools import check_routes as nav

ROOT = Path(__file__).resolve().parents[1]
FACE = re.compile(
    r"\( ([^()]+) \) \( ([^()]+) \) \( ([^()]+) \) (\S+) ((?:[-\d.]+ ){6}" + re.escape(iwmap.LIGHTMAP) + ")"
)


def overlaps(a, b):
    return all(a[i] < b[i + 3] and a[i + 3] > b[i] for i in range(3))


class GeneratedLevel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = build.build_level()
        cls.data = points.gameplay()
        cls.source = (ROOT / build.OUTPUT).read_text(encoding="ascii")
        cls.map = stage_map.read_art(cls.source)

    def test_reproducible_editable_output(self):
        self.assertEqual(self.source, build.serialize(self.scene))
        self.assertEqual(self.source, build.serialize(build.build_level()))
        self.assertEqual(self.data, json.loads((ROOT / build.MARKERS).read_text()))
        self.assertEqual(self.map.world.brushes, len(self.scene.solids))
        self.assertGreater(self.map.world.brushes, 1600)
        expected = Counter((m.asset, iwmap.vector(m.origin), m.yaw, m.scale) for m in self.scene.models)
        placed = Counter(
            (
                e.fields["model"],
                e.fields["origin"],
                int(e.fields["angles"].split()[1]),
                float(e.fields["modelscale"]),
            )
            for e in self.map.entities
            if e.kind == "misc_model"
        )
        self.assertEqual(placed, expected)
        self.assertEqual({m.prop for m in self.scene.models}, set(furnish.CATALOG))
        self.assertGreater(sum(v["triangles"] for v in furnish.CATALOG.values()), 650_000)
        self.assertEqual(len({s.bounds for s in self.scene.solids}), self.map.world.brushes)
        self.assertEqual(self.map.header.count("iwmap 4"), 1)
        self.assertNotIn("misc_prefab", self.source)
        self.assertNotIn("script_struct", self.source)
        self.assertNotIn("trigger_use", self.source)

    def test_every_exported_face_has_inward_winding(self):
        blocks = self.map.world.raw.split("// brush ")[1:]
        self.assertEqual(len(blocks), len(self.scene.solids))
        for solid, block in zip(self.scene.solids, blocks, strict=True):
            faces = FACE.findall(block)
            self.assertEqual(len(faces), 10 if solid.form.startswith("round_") else 6)
            mid = [(solid.bounds[i] + solid.bounds[i + 3]) / 2 for i in range(3)]
            for a, b, c, material, suffix in faces:
                self.assertEqual(material, level.MATERIALS[solid.surface])
                self.assertEqual(suffix, iwmap.face_suffix(material))
                p, q, r = ([float(k) for k in s.split()] for s in (a, b, c))
                u, v = ([point[k] - p[k] for k in range(3)] for point in (q, r))
                normal = [u[(k + 1) % 3] * v[(k + 2) % 3] - u[(k + 2) % 3] * v[(k + 1) % 3] for k in range(3)]
                self.assertGreater(
                    sum((mid[k] - p[k]) * normal[k] for k in range(3)),
                    0,
                    f"Bad plane in {solid.label} {solid.bounds}",
                )

    def test_sky_is_a_closed_six_sided_shell(self):
        sky = build.SKY
        walls = [s.bounds for s in self.scene.solids if s.label == "sky"]
        self.assertEqual(len(walls), 6)
        for axis in range(3):
            others = [k for k in range(3) if k != axis]
            for end in (0, 3):
                self.assertTrue(
                    any(
                        b[axis + 3 - end] == sky[axis + end]
                        and all(b[k] <= sky[k] and b[k + 3] >= sky[k + 3] for k in others)
                        for b in walls
                    )
                )
        for s in self.scene.solids:
            if s.label != "sky":
                self.assertTrue(all(sky[k] < s.bounds[k] < s.bounds[k + 3] < sky[k + 3] for k in range(3)))

    def test_atmosphere_and_lighting(self):
        counts = Counter(e.kind for e in self.map.entities)
        for name, material, bounds in build.VOLUMES:
            self.assertEqual(counts[name], 1)
            volume = next(e for e in self.map.entities if e.kind == name)
            self.assertEqual(volume.brushes, 1)
            self.assertIn(") " + material + " ", volume.raw)
            for zone in self.data["zones"]:
                self.assertTrue(all(nav.contains(s["origin"], bounds) for s in zone["spawns"]))
        self.assertEqual(self.map.world.fields["ssi"], "default_day")
        self.assertEqual(self.map.world.fields["skyboxmodel"], "skybox_default_day")
        self.assertEqual(counts["misc_volume_decal"], 0)
        self.assertTrue(all(min(light.rgb) > 0.75 for light in self.scene.lights))
        self.assertEqual(counts["light"], len(self.scene.lights))
        self.assertEqual(counts["reflection_probe"], len(self.scene.probes))
        for probe in (e for e in self.map.entities if e.kind == "reflection_probe"):
            self.assertEqual(probe.fields["resolution"], "4x")
        for point in [light.pos for light in self.scene.lights] + [p for p, _ in self.scene.probes]:
            self.assertTrue(nav.contains(point, build.SKY))
            self.assertFalse(
                any(
                    all(s.bounds[k] < point[k] < s.bounds[k + 3] for k in range(3)) for s in self.scene.solids
                ),
                f"Emitter in a solid: {point}",
            )

    def test_light_types_and_reflection_boxes_survive_export(self):
        lights = [e.fields for e in self.map.entities if e.kind == "light"]
        self.assertEqual({s["spawnflags"] for s in lights}, {"68", "84", "82"})
        self.assertEqual(len({s["origin"] for s in lights}), len(lights))
        for lamp in lights:
            spot = lamp["PRIMARY_TYPE"] == "PRIMARY_SPOT"
            shadow = lamp["PRIMARY_NOSHADOWMAP"] == "0"
            if spot:
                self.assertEqual(lamp["spawnflags"], "68" if shadow else "84")
                self.assertTrue(0 < float(lamp["fov_outer"]) < 180)
                self.assertTrue(0 <= float(lamp["cut_on"]) < float(lamp["radius"]))
                self.assertEqual(len(lamp["angles"].split()), 3)
            else:
                self.assertEqual(lamp["PRIMARY_TYPE"], "PRIMARY_OMNI")
                self.assertFalse(shadow)
                self.assertNotIn("fov_outer", lamp)
        volumes = []
        for probe in (e.fields for e in self.map.entities if e.kind == "reflection_probe"):
            center, low, high = [
                list(map(float, probe[key].split())) for key in ("origin", "size_min", "size_max")
            ]
            self.assertTrue(min(low + high) > 0)
            bounds = [center[i] - low[i] for i in range(3)] + [center[i] + high[i] for i in range(3)]
            volumes.append(bounds)
        for a, b in combinations(volumes, 2):
            self.assertFalse(overlaps(a, b), (a, b))

    def test_authored_homes_and_quest_props(self):
        for owner in ("unit_1a", "unit_1b", "unit_2a", "unit_2b"):
            self.assertGreater(sum(s.label.startswith(owner + "/") for s in self.scene.solids), 100)
            self.assertGreater(len({m.prop for m in self.scene.models if m.room.startswith(owner + "/")}), 12)
        expected = ["kitchen", "unit_1a", "unit_1b", "unit_2a", "unit_2b"]
        for owner, device in zip(expected, self.data["quest"], strict=True):
            self.assertTrue(
                any(
                    s.label == owner + "/signal" and nav.contains(device["origin"], s.bounds)
                    for s in self.scene.solids
                ),
                device["label"],
            )
        # The two doors are vertically aligned without sharing triggers.
        lower, upper = [
            next(d for d in self.data["doors"] if d["to"] == zone) for zone in ("zone_unit_1b", "zone_unit_2b")
        ]
        self.assertEqual(lower["bounds"][:2], upper["bounds"][:2])
        self.assertFalse(overlaps(lower["trigger"], upper["trigger"]))

    def test_gates_and_stock_footprints_fit(self):
        for d in self.data["doors"]:
            self.assertFalse(any(overlaps(d["bounds"], s.bounds) for s in self.scene.solids), d)
        for role, loc in stage_markers.placements(self.data).items():
            if role in nav.FOOTPRINTS:
                self.assertFalse(
                    any(overlaps(nav.proxy(role, loc), s.bounds) for s in self.scene.solids), role
                )
            else:
                x, y, z = loc["origin"]
                theta = math.radians(loc["yaw"])
                against = (x - 3 * math.cos(theta), y - 3 * math.sin(theta), z)
                self.assertTrue(any(nav.contains(against, s.bounds) for s in self.scene.solids), role)
        entities = stage_map.parse_map(
            iwmap.write_map([self.map.world.raw, *stage_markers.gameplay_entities(self.data, None)])
        ).entities
        for door in self.data["doors"]:
            key = stage_markers.LINKS[door["from"], door["to"]]
            leaf = next(e for e in entities if e.fields.get("targetname") == "nb_" + key)
            vec = list(map(float, leaf.fields["script_vector"].split()))
            opened = [v + vec[k % 3] for k, v in enumerate(door["bounds"])]
            self.assertFalse(overlaps(door["bounds"], opened))
            if key != "return":
                self.assertTrue(opened[5] <= 0 or opened[2] >= level.STOREY + level.HEAD)

    def test_gate_triggers_clear_both_solid_faces(self):
        for door in self.data["doors"]:
            with self.subTest(gate=door["to"]):
                slab = door["bounds"]
                near, far = stage_markers.door_sides(door)
                axis = min((0, 1), key=lambda i: slab[i+3] - slab[i])
                self.assertLess(near[axis+3], slab[axis])
                self.assertGreater(far[axis], slab[axis+3])
                for side in (near, far):
                    self.assertFalse(overlaps(side, slab))
                    self.assertTrue(nav.contains(side[:3], door["trigger"]))
                    self.assertTrue(nav.contains(side[3:], door["trigger"]))
                    self.assertGreater(side[axis+3] - side[axis], nav.RADIUS)

    def test_glazed_doors_fill_only_the_planned_gate(self):
        def volume(b):
            return math.prod(b[i + 3] - b[i] for i in range(3))

        for door in self.data["doors"]:
            key = stage_markers.LINKS[door["from"], door["to"]]
            bounds = door["bounds"]
            parts = []
            for brush in stage_markers.door_brushes(key, bounds):
                corners = [
                    tuple(map(float, pt.split())) for a, b, c, _, _ in FACE.findall(brush) for pt in (a, b, c)
                ]
                self.assertTrue(all(nav.contains(p, bounds) for p in corners))
                axes = tuple(zip(*corners, strict=True))
                part = tuple(map(min, axes)) + tuple(map(max, axes))
                self.assertFalse(any(overlaps(part, prev) for prev in parts))
                parts.append(part)
            self.assertAlmostEqual(sum(map(volume, parts)), volume(bounds))

    def test_each_stair_flight(self):
        for prefix, ascending in (("court/main stairs", True), ("return/fire escape", False)):
            treads = [
                s.bounds
                for s in self.scene.solids
                if s.label == prefix and s.surface == "tread" and s.bounds[5] - s.bounds[2] == 2
            ]
            self.assertEqual(len(treads), 20)
            edges = [s.bounds for s in self.scene.solids if s.label == prefix and s.surface == "nosing"]
            self.assertEqual(len(edges), len(treads))
            heights = [0 if ascending else level.STOREY] + [b[5] for b in treads]
            self.assertEqual(heights[-1], level.STOREY if ascending else 0)
            for bottom, top in pairwise(heights):
                rise = (top - bottom) * (1 if ascending else -1)
                self.assertTrue(0 < rise <= nav.STEP)
                self.assertLess(abs(rise - level.STOREY / 20), 1)
            axis = 0 if ascending else 1
            for b, edge in zip(treads, edges, strict=True):
                self.assertEqual(b[2::3], edge[2::3])
                self.assertEqual(b[1 - axis :: 3], edge[1 - axis :: 3])
                self.assertEqual(b[1 - axis + 3] - b[1 - axis], 96 if ascending else 90)
                self.assertEqual(b[axis], edge[axis + 3])
                self.assertEqual(b[axis + 3] - edge[axis], 9)


class Paths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = build.build_level()
        cls.data = points.gameplay()
        cls.routes = nav.Routes(cls.scene, cls.data)

    def test_every_gate_mask(self):
        self.assertEqual(self.routes.all_open + 1, 128)
        self.assertEqual(self.routes.diagnose(), [])

    def test_each_doorway_needs_a_direct_crossing(self):
        passages = self.routes.passages
        self.assertEqual(Counter(p.label.split("/")[0] for p in passages),
                         {"unit_1a": 9, "unit_1b": 7, "unit_2a": 7, "unit_2b": 6})
        cells = list(self.routes.samples(self.routes.reachable(self.routes.all_open)))
        # Unit 2A's bathroom also has an exit through the bedroom. A couch
        # across this opening would leave the zone graph fully connected.
        door = next(p for p in passages if p.label == "unit_2a/wall 4" and p.start[1] < 0)
        self.assertTrue(self.routes.crosses(door, cells))
        closed = [
            p for p in cells
            if abs(p[0] - door.start[0]) > 5 or p[2] < level.STOREY or not -140 < p[1] < -64
        ]
        self.assertFalse(self.routes.crosses(door, closed))

    def test_bedroom_aisle_works_without_mantling(self):
        behind_bed = (*level.xy(level.DX + 230, level.DY + 16), 0)
        self.assertIn(self.routes.near(behind_bed), self.routes.reachable(self.routes.all_open))

    def test_zone_leak_away_from_risers_is_detected(self):
        data = points.gameplay()
        garden = next(z for z in data["zones"] if z["name"] == "zone_garden")
        # Extend the garden into Unit 1A's living room without touching a riser.
        garden["bounds"].append(list(level.bounds(156, 232, 0, 176, 252, 72)))
        self.assertTrue(any("zone bypass: zone_garden" in x for x in nav.Routes(self.scene, data).diagnose()))

    def test_wider_hull_and_low_obstacle_climbing(self):
        # Treat broad movement and the ability to climb a low prop as separate
        # stress tests. Neither is a simulation of the engine's mantle logic.
        for radius, step in [(20, 12), (16, 52)]:
            with self.subTest(radius=radius, step=step):
                self.assertEqual(nav.Routes(self.scene, self.data, radius, step).diagnose(), [])

    def test_purchase_order_and_quest_return(self):
        masks = {stage_markers.LINKS[d["from"], d["to"]]: 1 << i for i, d in enumerate(self.data["doors"])}
        kitchen, garden = masks["kitchen"], masks["garden"]
        garage, unit_2b = kitchen | masks["garage"], garden | masks["unit_2b"]
        for role, opened in {
            "quick_revive": 0,
            "wallbuy_1": 0,
            "power": garage,
            "pap": garage,
            "juggernog": garden,
            "wallbuy_2": garden,
            "box": unit_2b,
            "double_tap": unit_2b,
            "speed_cola": garden | masks["unit_1b"],
        }.items():
            loc = self.routes.objects[role]
            x, y, z = loc["origin"]
            angle = math.radians(loc["yaw"])
            approach = nav.FOOTPRINTS.get(role, (0, 0, 0))[1] / 2 + 23
            if role.startswith("wallbuy"):
                z -= 52
            sample = self.routes.near((x + math.cos(angle) * approach, y + math.sin(angle) * approach, z), 12)
            self.assertIn(sample, self.routes.reachable(opened), role)
        for device, needed in zip(
            self.data["quest"],
            [kitchen, 0, garden | masks["unit_1b"], garden | masks["unit_2a"], unit_2b],
            strict=True,
        ):
            self.assertTrue(
                any(
                    nav.contains(p, device["trigger"])
                    for p in self.routes.samples(self.routes.reachable(needed))
                ),
                device["label"],
            )
        other_side = self.routes.near((*level.xy(540, 325), 0))
        self.assertNotIn(other_side, self.routes.reachable(garage))
        self.assertIn(other_side, self.routes.reachable(unit_2b))
        self.assertIn(other_side, self.routes.reachable(garage | masks["return"]))

    def test_solver_detects_a_missing_shutter(self):
        data = points.gameplay()
        # A deliberately narrow shutter leaves a walkable gap in its aperture.
        data["doors"][-1]["bounds"][3] = data["doors"][-1]["bounds"][0] + 4
        problems = nav.Routes(self.scene, data).diagnose()
        self.assertTrue(any("bypass" in x for x in problems))
        self.assertTrue(any("usable approach" in x for x in problems))


if __name__ == "__main__":
    unittest.main()
