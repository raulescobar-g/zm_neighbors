"""Checks for the apartment hazard scripts, generated assets and furnished routes."""

from __future__ import annotations

import math
import re
import unittest
from functools import lru_cache
from itertools import product
from pathlib import Path

from tools import (art_assets, build, check_routes, city_effects, event_finishes, event_mesh,
                   hazard_props, mixed_props, points, roll_props, rolls)

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "gameplay"
SCRIPT = (GAME / "hazard_events.gsc").read_text("ascii")
GUIDE = (ROOT / "docs/events.md").read_text("utf8")


def body(name, source=SCRIPT):
    return source.split("function " + name + "(", 1)[1].split("\nfunction ", 1)[0]


def location(raw):
    return tuple(int(v) for v in raw.split(", "))


def positions(field, source=SCRIPT):
    return [location(p) for p in re.findall(rf"{field}\[\d+\] = \( ([\d, -]+) \);", source)]


@lru_cache(maxsize=None)
def vertices(name):
    builders = {**roll_props.BUILDERS, **{key: draw for key, draw, *_ in mixed_props.BUILDERS},
                **{key: draw for key, draw, *_ in hazard_props.BUILDERS}}
    model = event_mesh.Mesh()
    builders[name](model)
    return model.vertices


def bounds(points):
    axes = tuple(zip(*points))
    return tuple(map(min, axes)) + tuple(map(max, axes))


def placed(name, position, yaw=0):
    x, y, z = position
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return bounds((x + c * u - s * v, y + s * u + c * v, z + h)
                  for u, v, h in vertices(name))


def overlaps(a, b):
    return all(a[i] < b[i + 3] and b[i] < a[i + 3] for i in range(3))


def arm_sweep(position, direction):
    x, y, z = position
    for angle in range(79):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        for u, v, h in vertices("arm"):
            yield (x + direction * (u * c - h * s - 13), y + direction * (5.25 + v),
                   z + 26 + u * s + h * c)


def obstructs(eye, focus, box):
    """Intersect a sight line with a solid, ignoring a grazing contact."""
    low, high = 0.0, 1.0
    for axis, (a, b) in enumerate(zip(eye, focus)):
        if a == b:
            if not box[axis] < a < box[axis + 3]:
                return False
        else:
            first, last = sorted((box[k] - a) / (b - a) for k in (axis, axis + 3))
            low, high = max(first, low), min(last, high)
            if low >= high:
                return False
    return True


class EventRules(unittest.TestCase):
    def test_deck_and_guide_cover_every_dispatch_once(self):
        events = [entry for entry in rolls.DECK if entry.key.startswith(("C", "X"))]
        self.assertEqual(len(events), 16)
        self.assertEqual(re.findall(r'case "(\w+)":', body("nb_city")), [e.key for e in events])
        guide = re.findall(r"^\| ([CX]\d\d) \| ([^|]+) \|", GUIDE, flags=re.M)
        self.assertEqual(guide, [(e.key, e.title) for e in events])
        self.assertEqual({e.key for e in events} & rolls.ONCE, {"C12", "C14"})
        functions = re.findall(r"^function (\w+)\(", SCRIPT, flags=re.M)
        self.assertCountEqual([n for n in functions if not n.startswith("nb_c_")],
                              ["nb_city_setup", "nb_city", "nb_sweep"])
        handlers = set(re.findall(r"\b(nb_c_\w+)\(", SCRIPT))
        self.assertCountEqual(handlers, [n for n in functions if n.startswith("nb_c_")])
        hazards = (GAME / "hazards.gsc").read_text("ascii")
        self.assertIn("nb_city_setup();", hazards)
        self.assertIn("nb_city( key, epoch );", hazards)

    def test_wave_boundaries_and_shared_modifiers(self):
        for fn in ("transmitter", "bolt", "fire", "works", "shuffle", "pull", "cracks",
                   "decaf", "wall", "patrol", "infection", "burst"):
            self.assertIn('level endon( "nb_round_over" );', body("nb_c_" + fn))
        tint = body("nb_c_tint")
        self.assertLess(tint.index('waittill( "nb_round_over" )'), tint.index("veil Destroy()"))
        draw = (GAME / "draw.gsc").read_text("ascii")
        self.assertIn("level.nb_power_out = true;", body("nb_city"))
        self.assertIn("level.nb_power_out = false;", body("nb_end_round", draw))
        self.assertIn("level.nb_red_until = epoch + 2;", body("nb_city"))
        self.assertIn("weight *= 4;", body("nb_odds", draw))
        self.assertIn("while ( !level.nb_clear_lava )", body("nb_c_cracks"))
        self.assertIn('HasPerk( "specialty_armorvest" )', body("nb_c_decaf"))
        self.assertIn('notify( "specialty_armorvest_stop" )', body("nb_c_decaf"))
        self.assertIn('nb_speed( "c11", 0.60 )', body("nb_city"))
        self.assertIn("!self nb_m_armored()", body("nb_c_infection"))
        self.assertIn("self.health - 1", body("nb_c_infection"))
        self.assertNotIn("FreezeControls", SCRIPT)

    def test_rent_bills_are_personal_and_start_after_grace(self):
        rent = body("nb_c_rent")
        issuance = rent.index("person.nb_c_debt = Min( 6000, person.nb_c_debt + 1000 )")
        self.assertLess(rent.index('waittill( "start_of_round" )'), issuance)
        self.assertLess(rent.index('nb_active( "B03" )'), issuance)
        self.assertLess(issuance, rent.index('waittill( "nb_round_over" )'))
        self.assertLess(rent.index('waittill( "nb_round_over" )'), rent.index("nb_c_missed()"))
        cashier = body("nb_c_cashier")
        self.assertEqual(cashier.count("nb_charge("), 1)
        self.assertLess(cashier.index("person.nb_c_due != level.nb_epoch"),
                        cashier.index("person nb_charge( person.nb_c_debt )"))
        self.assertLess(cashier.index("nb_charge("), cashier.index("person.nb_c_debt = 0"))
        missed = body("nb_c_missed")
        self.assertLess(missed.index("guns.size > 1"), missed.index("weapon_take("))
        self.assertNotIn("level.nb_c_debt", SCRIPT)

    def test_boss_reuses_one_host_and_equipment_keeps_its_charge(self):
        boss = body("nb_c_boiler")
        self.assertIn("level.nb_guard = actor;", boss)
        self.assertIn("actor.nb_boiler = true;", boss)
        self.assertIn("level.nb_guard = undefined;", boss)
        self.assertIn("actor.health < actor.maxhealth * 0.5", boss)
        self.assertNotIn("zombie_total", SCRIPT)
        combat = (GAME / "combat.gsc").read_text("ascii")
        self.assertIn("IsDefined( self.nb_boiler )", body("nb_died", combat))
        self.assertIn('person nb_equip( "X02" )', body("nb_died", combat))
        equip = body("nb_equip", (GAME / "interactions.gsc").read_text("ascii"))
        self.assertNotIn("nb_sweep_ready", equip)
        sweep = body("nb_sweep")
        cooldown = sweep.index('self.nb_sweep_ready = now + 180000;')
        self.assertLess(sweep.index('now < self.nb_sweep_ready'), sweep.index("GetAITeamArray("))
        self.assertLess(sweep.index("!IsAlive( actor )"), cooldown)
        self.assertLess(cooldown, sweep.index("actor DoDamage("))

    def test_generated_models_compile_with_matching_radii_and_materials(self):
        self.assertCountEqual(hazard_props.MODELS, set(re.findall(r'"(nb_c_\w+)"', SCRIPT)))
        for name, obj, pixels, spec in hazard_props.assets():
            with self.subTest(model=name):
                material = name + "_paint"
                alpha = name in ("nb_c_flame", "nb_c_vapor", "nb_c_tread")
                self.assertEqual(spec.get("sheer", False), alpha)
                if name.removeprefix("nb_c_") in city_effects.TEXTURED:
                    self.assertIsNot(pixels, event_finishes.atlas())
                    art_assets._check_tiff(material, pixels, alpha=alpha)
                    bindings = {material: {**spec, "color": material}}
                    images, _ = art_assets._surfaces(bindings)
                    self.assertEqual(images[material], (False, alpha))
                else:
                    self.assertIs(pixels, event_finishes.atlas())
                    obj, bindings = event_finishes.bind(name, obj, spec)
                data, materials, count = art_assets.xmodel(obj, name, bindings)
                self.assertTrue(data.startswith(b"*LZ4*"))
                self.assertCountEqual(materials, bindings)
                self.assertLess(count, 10000)
                if name in ("nb_c_refuge", "nb_c_steam"):
                    vertices = [tuple(map(float, line.split()[1:])) for line in obj.splitlines()
                                if line.startswith("v ")]
                    radius = round(max(math.hypot(x, y) for x, y, z in vertices))
                    fn = "nb_c_sheltered" if name == "nb_c_refuge" else "nb_c_burst"
                    self.assertRegex(body(fn), rf"nb_c_visible\( .+?, {radius} \)")


class EventLocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = build.build_level()
        cls.routes = check_routes.Routes(cls.scene, points.gameplay())
        cls.floor = {p for p in cls.routes.samples(cls.routes.reachable(0)) if p[2] == 0}
        cls.tolls = [(key, location(spot), int(direction)) for key, spot, direction in re.findall(
            r'nb_c_toll\( "(C14[AB])", \( (.*?) \), (-?1) \)', SCRIPT)]
        stations = (GAME / "interactions.gsc").read_text("ascii")
        cls.slots = positions("spots", stations)
        cls.yaws = [int(s) for s in re.findall(r"angles\[\d+\] = (\d+);", stations)]
        cls.arms = {key: bounds(arm_sweep(p, d)) for key, p, d in cls.tolls}

    def test_toll_arm_sweep_clears_floors_furniture_and_both_lanes(self):
        toll = body("nb_c_toll")
        self.assertIn('spot + ( -13 * dir, 5.25 * dir, 26 ), "nb_c_arm"', toll)
        self.assertIn("arm.angles = desk.angles", toll)
        motions = re.findall(r"arm RotatePitch\( (-?\d+), ([.\d]+)", toll)
        self.assertEqual(motions, [("-78", "0.35"), ("78", "0.35")])
        boxes = self.routes.boxes + [d["bounds"] for d in self.routes.doors]
        for key, (x, y, z), direction in self.tolls:
            swept = self.arms[key]
            self.assertGreater(swept[2], z + 22)
            self.assertGreater(swept[5], z + 52)
            tip = swept[3] if direction == 1 else swept[0]
            self.assertLess(direction * (tip - x), 16)
            for box in boxes:
                self.assertFalse(overlaps(swept, box), (key, box))

    def test_red_moon_fits_sky_and_is_visible_through_open_upper_door(self):
        moon = event_mesh.Mesh()
        city_effects.moon(moon)
        center = location(re.search(r'moon = nb_prop\( \( (.*?) \), "nb_c_moon"', SCRIPT)[1])
        radius = max(math.hypot(*p) for p in moon.vertices)
        for i in range(3):
            self.assertGreater(center[i] - radius, build.SKY[i])
            self.assertLess(center[i] + radius, build.SKY[i + 3])
        self.assertGreater(center[2] - radius, 380)
        eye = (-184, 140, 250)
        self.assertIn((*eye[:2], 192), set(self.routes.samples(self.routes.reachable(self.routes.all_open))))
        solids = [s for s in self.scene.solids if s.surface not in ("clip", "glass", "sky", "noclip", "caulk")]
        for i in range(13):
            theta = i * math.tau / 12
            r = radius if i else 0
            target = (center[0] + r * math.cos(theta), center[1], center[2] + r * math.sin(theta))
            self.assertFalse([s.label for s in solids if obstructs(eye, target, s.bounds)], target)

    def test_landing_hulls_clear_with_all_doors_closed(self):
        pads = positions("pads")
        self.assertEqual(len(set(pads)), 12)
        self.assertTrue(self.slots)
        cage = vertices("cell")
        radius = max(math.hypot(u, v) for u, v, h in cage)
        self.assertLessEqual(radius, 22)
        self.assertGreater(min(math.hypot(u, v) for u, v, h in cage), 16)
        solids = [b for b in self.routes.boxes if b[2] < 70 and b[5] > 0]
        for x, y, z in pads:
            for dx in (-4, 0, 4):
                for dy in (-4, 0, 4):
                    self.assertIn((x + dx, y + dy, z), self.floor)
            gap = min(math.hypot(max(0, b[0] - x, x - b[3]), max(0, b[1] - y, y - b[4]))
                      for b in solids)
            self.assertGreater(gap, radius, (x, y))
            self.assertGreaterEqual(min(math.dist((x, y, z), s) for s in self.slots), 34)
            self.assertTrue(all(abs(x - spot[0]) > 16 or abs(y - spot[1]) > 13
                                for _, spot, _ in self.tolls))
        clear = body("nb_c_clear")
        for entity in ("GetPlayers()", "GetAITeamArray(", "level.nb_machines"):
            self.assertIn(entity, clear)
        move = body("nb_c_move")
        self.assertLess(move.index("nb_c_clear( spot )"), move.index("SetOrigin("))
        self.assertLess(move.index("nb_c_landing( spot, obstacles )"), move.index("SetOrigin("))
        landing = body("nb_c_landing")
        for item in ('level.nb_unlocked["B12"]', 'level.nb_machines["M15"]', "level.nb_c_walkers"):
            self.assertIn(item, landing)
        self.assertIn('nb_active( "B06" ) && index % 3 != 1', move)
        mines = body("nb_b_mines", (GAME / "hazards.gsc").read_text("ascii"))
        self.assertIn("safe && i % 3 != 1", mines)

    def test_all_walker_segments_and_crack_centers_are_on_the_floor(self):
        for field in ("lane", "west"):
            stops = positions(field)
            self.assertEqual(len(stops), 8)
            for a, b in zip(stops, stops[1:]):
                steps = int(math.dist(a, b) // check_routes.GRID)
                for i in range(steps + 1):
                    self.assertIn(tuple(p + (q - p) * i // steps for p, q in zip(a, b)), self.floor)
        cracks = positions("cracks")
        self.assertEqual(len(cracks), 9)
        cells = set(self.routes.samples(self.routes.reachable(self.routes.all_open)))
        self.assertTrue(set(cracks) <= cells)

    def test_shelters_stop_at_room_walls_and_flames_clear_their_edges(self):
        fire = body("nb_c_fire")
        pads = positions("pads")
        rings = re.findall(r'nb_prop\( level.nb_c_pads\[(\d+)\], "nb_c_(refuge\w*)" \)', fire)
        self.assertEqual([int(i) for i, _ in rings], list(range(4)))
        self.assertIn("nb_c_visible( level.nb_c_pads[i], 54 )", body("nb_c_sheltered"))
        walls = [s.bounds for s in self.scene.solids if s.surface in ("plaster", "trim", "siding", "tile")
                 and s.bounds[2] < 56 and s.bounds[5] > 30]
        for i, name in rings:
            x, y, z = pads[int(i)]
            verts = vertices(name)
            self.assertAlmostEqual(max(math.hypot(u, v) for u, v, h in verts), 54, places=4)
            near = [b for b in walls if x - 54 < b[3] and x + 54 > b[0] and y - 54 < b[4] and y + 54 > b[1]]
            for u, v, h in verts:
                self.assertFalse(any(obstructs((x, y, 30), (x + u, y + v, 56), b) for b in near), name)
        offsets = {int(i): location(delta) for i, delta in re.findall(
            r'i == (\d+) \)\s+spot \+= \( ([\d, -]+) \)', fire)}
        radius = max(math.hypot(x, y) for x, y, z in vertices("flame"))
        for index, pad in enumerate(pads[4:], 4):
            center = tuple(a + b for a, b in zip(pad, offsets.get(index, (0, 0, 0))))
            self.assertGreater(min(math.dist(center, p) for p in pads[:4]), 54 + radius)
            self.assertIn(center, self.floor)

    def _rug_bounds(self):
        # The two apartments on each floor reuse some textile meshes at
        # different scales and rotations. Measure all their layers together.
        layers = {}
        for model in self.scene.models:
            if not model.asset.startswith(("nb_woolrug_", "nb_greenrug_", "nb_bedrug_", "nb_runner")):
                continue
            self.assertEqual(model.yaw % 90, 0, model.asset)
            lines = (ROOT / "art/models" / (model.asset + ".obj")).read_text("ascii").splitlines()
            pts = (tuple(float(k) * model.scale for k in line.split()[1:]) for line in lines if line.startswith("v "))
            x, y, z = model.origin
            c, s = math.cos(math.radians(model.yaw)), math.sin(math.radians(model.yaw))
            box = bounds((x + c * u - s * v, y + s * u + c * v, z + h) for u, v, h in pts)
            layers.setdefault((x, y, z), []).extend((box[:3], box[3:]))
        result = []
        for (_, _, z), group in layers.items():
            a, b, _, u, v, w = bounds(group)
            result.append((a, b, z, u, v, w))
        return result

    def test_full_rotated_treads_and_bottles_follow_the_actual_rug_heights(self):
        corners = [tuple(map(float, text.split(", "))) for text in
                   re.findall(r"textiles\[\d+\] = \( ([\d., -]+) \);", body("nb_city_setup"))]
        recorded = [lo + hi for lo, hi in zip(corners[::2], corners[1::2], strict=True)]
        actual = self._rug_bounds()
        self.assertEqual(len(actual), 8)
        for ledge, rug in zip(sorted(recorded), sorted(actual), strict=True):
            for i in range(3):
                self.assertLessEqual(ledge[i], rug[i])
                self.assertGreaterEqual(ledge[i + 3], rug[i + 3])
            self.assertLess(max(abs(a - b) for a, b in zip(ledge, rug)), .011)
        support = body("nb_c_floor")
        self.assertIn("Max( floor[2], hi[2] )", support)
        for i, axis in enumerate(("x", "y")):
            self.assertIn(f"{axis} = Abs( along[{i}] ) + Abs( across[{i}] ) + 1;", support)
            self.assertIn(f"floor[{i}] - {axis} < lo[{i}]", support)
            self.assertIn(f"floor[{i}] + {axis} > hi[{i}]", support)
        # The bottle rolls along the floor by two units in either direction.
        # Its long axis points across the player's path.
        self.assertIn("forward * 5, right * 6.4", body("nb_c_drop"))
        self.assertTrue(all(math.hypot(y, z) + 2 <= 5 and abs(x) <= 6.4 for x, y, z in vertices("empty")))
        self.assertIn("forward * 6, right * 2.67", body("nb_c_tracks"))
        self.assertTrue(all(abs(x) <= 6 and abs(y) <= 2.67 for x, y, z in vertices("tread")))

    def test_cracks_follow_the_two_textile_edges_and_lie_flat_elsewhere(self):
        source = body("nb_c_cracks")
        variants = {int(i): key for i, key in re.findall(
            r'seams.size == (\d+) \)\s+seam = nb_prop\( spot, "nb_c_(fissure_\w+)"', source)}
        self.assertEqual(variants, {0: "fissure_rug", 3: "fissure_runner"})
        self.assertIn("seams.size % 2", source)
        self.assertIn("seam.angles = ( 0, 180, 0 )", source)
        textiles = self._rug_bounds()
        for i, origin in enumerate(positions("cracks")):
            name = variants.get(i, "fissure")
            box = placed(name, origin, 180 * (i % 2))
            covers = [b for b in textiles if overlaps(b, box)]
            self.assertEqual(bool(covers), i in variants, (i, covers))
            self.assertAlmostEqual(box[2] - origin[2], .08)
            if covers:
                # Verify the profile on both sides of each edge. A strip
                # spanning the transition must be up before the first pile.
                above = max(b[5] for b in covers) - origin[2]
                edge = min(origin[0] - b[3] if i % 2 else b[0] - origin[0] for b in covers)
                points = vertices(name)
                lip = max(x for x, y, z in points if x < edge)
                self.assertLess(edge - lip, .15)
                self.assertGreater(min(z for x, y, z in points if x >= lip), above + .05)
                self.assertLess(min(z for x, y, z in points if x >= edge), above + .15)

    def test_stations_clear_combined_equipment_and_both_patrol_routes(self):
        # A slot can receive any of the eight models. Check the actual yaw
        # against both directions of the train, both gate sweeps, work
        # rails, the treadmill and all four orientations of each cactus.
        self.assertEqual(len(self.slots), 10)
        mixed = (GAME / "mixed.gsc").read_text("ascii")
        fixed = {key: placed(name, location(p), int(yaw)) for key, p, name, yaw in re.findall(
            r'nb_m_install\( "(\w+)", "[^"]+", \( ([\d, -]+) \), "nb_m_(\w+)", (\d+) \)', mixed)}
        self.assertIn("M15", fixed)
        for i, point in enumerate(positions("spikes", mixed)):
            for yaw in range(0, 360, 90):
                fixed[f"cactus {i}/{yaw}"] = placed("cactus", point, yaw)
        for key, point, direction in self.tolls:
            fixed[key] = placed("turnstile", point, 0 if direction == 1 else 180)
            fixed[key + " arm"] = self.arms[key]

        express = body("nb_b_express", (GAME / "hazard_machines.gsc").read_text("ascii"))
        rail = location(re.search(r'rail = nb_prop\( \( (.*?) \), "nb_track"', express)[1])
        offsets = [int(v) for v in re.findall(r"direction \* (-?\d+), 3", express)]
        self.assertEqual(len(offsets), 2)
        ends = [placed("streetcar", (rail[0], rail[1] + dy, rail[2] + 3), yaw)
                for dy in offsets for yaw in (-90, 90)]
        train = bounds(p for b in ends for p in (b[:3], b[3:]))
        track = placed("track", rail, 90)
        barriers = [placed("stripes", location(p)) for p in re.findall(r"nb_c_works\( \( (.*?) \) \)", SCRIPT)]
        self.assertEqual(len(barriers), 3)
        for key, box in fixed.items():
            for obstacle in (track, train, *barriers):
                self.assertFalse(overlaps(obstacle, box), key)
        world = [*self.routes.boxes, *(door["bounds"] for door in self.routes.doors)]
        for barrier in barriers:
            self.assertFalse(any(overlaps(barrier, b) for b in (track, train, *world)))

        models = ("pantry", "cooler", "dial", "token_red", "crystal", "duel", "case", "collector")
        largest = max(math.hypot(x, y) for key in models for x, y, z in vertices(key))
        for p, yaw in zip(self.slots, self.yaws, strict=True):
            for key in models:
                origin = p if key != "token_red" else (*p[:2], p[2] + 24)
                box = placed(key, origin, yaw)
                for obstacle in (track, train, *barriers, *fixed.values(), *world):
                    self.assertFalse(overlaps(box, obstacle), (key, p, obstacle))

        # Sweep a radius-16 standing hull through each straight. Rounded
        # slot envelopes account for diagonally placed equipment at bends.
        for field in ("lane", "west"):
            stops = positions(field)
            for a, b in zip(stops, stops[1:]):
                self.assertEqual(sum(x != y for x, y in zip(a, b)), 1)
                x, y = min(a[0], b[0]), min(a[1], b[1])
                u, v = max(a[0], b[0]), max(a[1], b[1])
                sweep = (x - 16, y - 16, 0, u + 16, v + 16, 69)
                for key, box in fixed.items():
                    self.assertFalse(overlaps(sweep, box), (field, a, b, key))
                for px, py, _ in self.slots:
                    distance = math.hypot(max(0, x - px, px - u), max(0, y - py, py - v))
                    self.assertGreater(distance, largest + 16, (field, a, b, px, py))
                if field == "west":
                    self.assertFalse(overlaps(sweep, train) or overlaps(sweep, track))

    def test_stacked_encounters_have_four_distinct_patrol_starts(self):
        # At a stationary maintenance stop, no walker should wait for a
        # shed to relocate or for another patrol to vacate its start. A
        # transient moving job can clear between the quarter-second retries.
        machines = (GAME / "hazard_machines.gsc").read_text("ascii")
        ground = body("nb_b_ground_pad", (GAME / "hazards.gsc").read_text("ascii"))
        sites = positions("pads")
        for index, delta in re.findall(r"index == (\d+) \)\s+point \+= \( ([\d, -]+) \)", ground):
            i = int(index)
            sites[i] = tuple(x + y for x, y in zip(sites[i], location(delta)))
        for index, place in re.findall(r"sites\[(\d+)\] = \( ([\d, -]+) \)", body("nb_b_shed_sites", machines)):
            sites[int(index)] = location(place)
        jobs = positions("stops", (GAME / "mixed.gsc").read_text("ascii"))
        rails = [location(p) for p in re.findall(r"nb_c_works\( \( (.*?) \) \)", SCRIPT)]
        self.assertEqual((len(sites), len(jobs), len(rails)), (12, 9, 3))
        patrol = body("nb_c_patrol")
        self.assertIn("i < 42", patrol)
        self.assertIn("i % 3 ) / 3.0", patrol)
        self.assertIn("Distance2D( start, run ) >= 24", patrol)
        self.assertIn("Distance2D( start, other.origin ) < 32", patrol)
        margin = int(re.search(r"ahead - (\d+)", body("nb_c_clear_run"))[1])
        # The bot's next leg has five intervals between obstacle samples.
        length = max(math.dist(a, b) for a, b in zip(jobs, jobs[1:] + jobs[:1]))
        chassis = max(math.hypot(x, y) for x, y, z in vertices("worker"))
        self.assertGreater(math.sqrt(margin ** 2 - (length / 10) ** 2), chassis + 16)

        def can_start(p, target, blocks):
            length = math.dist(p, target)
            if length < 24:
                return False
            direction = tuple((b - a) / length for a, b in zip(p, target))
            for block in blocks:
                if math.dist(p, block) < margin:
                    return False
                ahead = sum((x - a) * u for a, x, u in zip(p, block, direction))
                if 0 < ahead < 24 + margin:
                    near = tuple(a + min(length, ahead) * u for a, u in zip(p, direction))
                    if math.dist(near, block) < margin:
                        return False
            return True

        for field in ("lane", "west"):
            path = positions(field)
            path += path[-2::-1]
            starts = [(tuple(p + (q - p) * t / 3 for p, q in zip(a, b)), b)
                      for a, b in zip(path, path[1:]) for t in range(3)]
            for shed, job, works in product([None, *sites], [None, *jobs], ([], rails)):
                blocks = works + [p for p in (shed, job) if p]
                for order in ((0, 0, 5, 10), (0, 5, 10, 0)):
                    used = []
                    for first in order:
                        offset = 3 * first
                        for p, target in starts[offset:] + starts[:offset]:
                            if all(math.dist(p, q) >= 32 for q in used) and can_start(p, target, blocks):
                                used.append(p)
                                break
                    self.assertEqual(len(used), 4, (field, blocks, order))

    def test_all_128_door_layouts_work_without_paying_or_crawling(self):
        self.assertEqual(len(self.tolls), 2)
        self.assertEqual(sum(d for _, _, d in self.tolls), 0)
        self.assertIn('person GetStance() == "prone"', body("nb_c_toll"))
        self.assertIn("person nb_charge( 1000 )", body("nb_c_ticket"))
        self.assertNotRegex(SCRIPT, r"\b(?:Solid|DisconnectPaths|ConnectPaths)\(")
        scene = build.build_level()
        # The 16-unit player hull expands the strips beyond the payment zone
        # in both axes. Include all eight permanent cacti at the same time.
        for _, (x, y, z), _ in self.tolls:
            scene.raw("clip", (x - .1, y - .25, z - 1, x + .1, y + .25, z + 71))
        cacti = positions("spikes", (GAME / "mixed.gsc").read_text("ascii"))
        self.assertEqual(len(cacti), 8)
        for x, y, z in cacti:
            scene.raw("clip", (x - 10, y - 10, z - 1, x + 10, y + 10, z + 61))
        closed = check_routes.Routes(scene, points.gameplay())
        self.assertEqual(closed.all_open + 1, 128)
        self.assertEqual(closed.diagnose(), [])

    def test_usable_payment_positions_in_the_start_room(self):
        def approaches(focus, direction):
            nearby = [b for b in self.routes.boxes if all(
                b[k] < focus[k] + 90 and b[k + 3] > focus[k] - 90 for k in range(3))]
            for x, y, z in self.floor:
                if direction and (y - focus[1]) * direction > -18:
                    continue
                eye = (x, y, z + 58)
                if math.dist(eye, focus) > 87 or math.dist(eye[:2], focus[:2]) < 24:
                    continue
                if not any(obstructs(eye, focus, box) for box in nearby):
                    yield eye

        for key, (x, y, z), direction in self.tolls:
            focus = (x - 13 * direction, y, z + 37)
            self.assertIn(f"| {key} | {(x, y, z)} | {focus} |", GUIDE)
            self.assertGreaterEqual(len(list(approaches(focus, direction))), 6, key)
        for slot in self.slots:
            self.assertGreaterEqual(len(list(approaches((*slot[:2], 38), 0))), 6, slot)


if __name__ == "__main__":
    unittest.main()
