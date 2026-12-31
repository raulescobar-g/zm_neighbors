"""Checks for the apartment hazard scripts, generated assets and furnished routes."""

from __future__ import annotations

import math
import re
import unittest
from pathlib import Path

from tools import art_assets, build, check_routes, hazard_props, points, rolls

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

    def test_generated_models_compile_with_matching_radii_and_single_materials(self):
        self.assertCountEqual(hazard_props.MODELS, set(re.findall(r'"(nb_c_\w+)"', SCRIPT)))
        for name, obj, pixels, spec in hazard_props.assets():
            with self.subTest(model=name):
                material = name + "_paint"
                data, materials, count = art_assets.xmodel(obj, name, {material})
                self.assertTrue(data.startswith(b"*LZ4*"))
                self.assertEqual(materials, (material,))
                self.assertLess(count, 10000)
                art_assets._check_tiff(material, pixels)
                images, _ = art_assets._surfaces({material: {**spec, "color": material}})
                self.assertEqual(images[material], (False, False))
                if name in ("nb_c_refuge", "nb_c_steam"):
                    vertices = [tuple(map(float, line.split()[1:])) for line in obj.splitlines()
                                if line.startswith("v ")]
                    radius = round(max(math.hypot(x, y) for x, y, z in vertices))
                    fn = "nb_c_sheltered" if name == "nb_c_refuge" else "nb_c_burst"
                    self.assertRegex(body(fn), rf"nb_c_visible\( .+?, {radius} \)")


class EventLocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = check_routes.Routes(build.build_level(), points.gameplay())
        cls.floor = {p for p in cls.routes.samples(cls.routes.reachable(0)) if p[2] == 0}
        cls.tolls = [(key, location(spot), int(direction)) for key, spot, direction in re.findall(
            r'nb_c_toll\( "(C14[AB])", \( (.*?) \), (-?1) \)', SCRIPT)]
        cls.slots = positions("spots", (GAME / "interactions.gsc").read_text("ascii"))

    def test_landing_hulls_clear_with_all_doors_closed(self):
        pads = positions("pads")
        self.assertEqual(len(set(pads)), 12)
        self.assertTrue(self.slots)
        for x, y, z in pads:
            for dx in (-4, 0, 4):
                for dy in (-4, 0, 4):
                    self.assertIn((x + dx, y + dy, z), self.floor)
            self.assertGreaterEqual(min(math.dist((x, y, z), s) for s in self.slots), 19)
            self.assertTrue(all(abs(x - spot[0]) > 16 or abs(y - spot[1]) > 13
                                for _, spot, _ in self.tolls))
        clear = body("nb_c_clear")
        for entity in ("GetPlayers()", "GetAITeamArray(", "level.nb_machines"):
            self.assertIn(entity, clear)
        move = body("nb_c_move")
        self.assertLess(move.index("nb_c_clear( spot )"), move.index("SetOrigin("))
        self.assertIn('nb_active( "B06" ) && index % 3 != 1', move)
        mines = body("nb_b_mines", (GAME / "hazards.gsc").read_text("ascii"))
        self.assertIn("safe && i % 3 != 1", mines)

    def test_all_walker_segments_and_crack_centers_are_on_the_floor(self):
        stops = positions("lane")
        self.assertEqual(len(stops), 8)
        for a, b in zip(stops, stops[1:]):
            steps = int(math.dist(a, b) // check_routes.GRID)
            for i in range(steps + 1):
                self.assertIn(tuple(p + (q - p) * i // steps for p, q in zip(a, b)), self.floor)
        cracks = positions("cracks")
        self.assertEqual(len(cracks), 9)
        cells = set(self.routes.samples(self.routes.reachable(self.routes.all_open)))
        self.assertTrue(set(cracks) <= cells)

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
