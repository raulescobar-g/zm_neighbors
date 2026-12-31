"""Source and placement regressions for the apartment-specific mixed events."""

from __future__ import annotations

import math
import re
import unittest
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

from tools import art_assets, build, check_routes, mixed_props, points, rolls, stage_markers

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "gameplay/mixed.gsc").read_text("ascii")


def body(name):
    return SCRIPT.split("function " + name + "(", 1)[1].split("\nfunction ", 1)[0]


def xyz(point):
    return tuple(float(x) for x in point.split(", "))


def occluded(eye, focus, box):
    """Exact segment against the same conservative hulls as the route test."""
    start, end = 0.0, 1.0
    for k in range(3):
        if focus[k] == eye[k]:
            if not box[k] < eye[k] < box[k + 3]:
                return False
            continue
        lo, hi = sorted((box[j] - eye[k]) / (focus[k] - eye[k]) for j in (k, k + 3))
        start, end = max(start, lo), min(end, hi)
        if start >= end:
            return False
    return True


class MixedDeck(unittest.TestCase):
    def test_catalog_and_guide_match_server_dispatch(self):
        ids = [f"M{int(i):02d}" for i in re.findall(r"case (\d+):", body("nb_mixed"))]
        self.assertEqual(ids, [entry.key for entry in rolls.DECK if entry.key.startswith("M")])
        self.assertEqual(ids, [f"M{i:02d}" for i in range(1, 29)])
        guide = (ROOT / "docs/mixed.md").read_text("utf8")
        self.assertEqual(ids, re.findall(r"^\| (M\d\d) \|", guide, flags=re.M))
        stations = re.findall(r'nb_m_install\( "(M\d\d[A-D]?)"', body("nb_mixed"))
        cases = re.findall(r'case "(M\d\d[A-D]?)":', body("nb_m_use"))
        self.assertCountEqual(stations, cases)
        for key in stations:
            self.assertIn(key[:3], rolls.ONCE, "only one listener per installation")
        functions = set(re.findall(r"function (nb_m\w+)\(", SCRIPT))
        self.assertEqual(set(re.findall(r"\b(nb_m\w+)\(", SCRIPT)), functions)

    def test_slot_payouts_for_all_thousand_triplets(self):
        # Read the ordered equality rules directly from the GSC. A triplet
        # must never also collect a double or pay twice for the jackpot.
        rules = re.findall(r"if \( (.+) \)\s*return (\d+);", body("nb_m_payout"))
        self.assertEqual(len(rules), 3)
        counts = Counter()
        for digits in product(range(10), repeat=3):
            values = dict(zip("abc", digits))
            values["7"] = 7
            prize = 0
            for condition, pay in rules:
                if any(all(values[lhs] == values[rhs] for lhs, rhs in
                           (pair.split(" == ") for pair in clause.split(" && ")))
                       for clause in condition.split(" || ")):
                    prize = int(pay)
                    break
            counts[prize] += 1
            if prize == 10000:
                self.assertEqual(digits, (7, 7, 7))
        self.assertEqual(counts, {0: 720, 400: 270, 1500: 9, 10000: 1})
        self.assertEqual(body("nb_m_slots").count("nb_charge( 250 )"), 1)
        self.assertIn("nb_m_payout( a, b, c )", body("nb_m_slots"))

    def test_dice_pass_line_and_one_stake_per_hand(self):
        source = body("nb_m_dice_result")
        rules = re.findall(r"if \( (total == .+?) \)\s*return (-?1);", source)
        self.assertEqual([int(result) for _, result in rules], [1, -1, 1, -1])
        natural, loss = [set(map(int, re.findall(r"total == (\d+)", cond))) for cond, _ in rules[:2]]
        self.assertEqual(rules[2:], [("total == point", "1"), ("total == 7", "-1")])
        sums = Counter(a + b for a, b in product(range(1, 7), repeat=2))
        odds = Fraction()
        for total, count in sums.items():
            if total in loss:
                continue
            settle = 1 if total in natural else Fraction(count, count + sums[7])
            odds += Fraction(count, 36) * settle
        self.assertEqual(odds, Fraction(244, 495))
        self.assertIn("nb_charge( 750 )", body("nb_m_dice"))
        self.assertNotIn("nb_charge(", body("nb_m_throw"))
        self.assertIn("nb_award( 1500 )", body("nb_m_throw"))
        self.assertIn("wait 1.2;", body("nb_m_throw"))

    def test_pack_odds_cover_each_draw_and_bound_the_average_return(self):
        opening = body("nb_m_pack")
        prices = list(map(int, re.findall(r"costs\[\d+\] = (\d+);", opening)))
        prizes = list(map(int, re.findall(r"prizes\[\d+\] = (\d+);", opening)))
        self.assertEqual(prices, [750, 2000, 10000])
        self.assertEqual(prizes, [300, 1000, 3500, 12000, 100000])
        self.assertIn("nb_m_rarity( tier, RandomInt( 10000 ) )", opening)
        self.assertLess(opening.index("Use again to buy"), opening.index("nb_charge("))
        blocks = re.split(r"\n    }", body("nb_m_rarity"))
        for tier, block in zip((2, 1, 0), blocks[:3], strict=True):
            if tier:
                self.assertIn(f"if ( tier == {tier} )", block)
            cutoffs = [(int(n), int(i)) for n, i in re.findall(
                r"if \( draw < (\d+) \)\s*return (\d+);", block)]
            cutoffs.append((10000, int(re.findall(r"return (\d+);", block)[-1])))
            self.assertEqual([n for n, _ in cutoffs], sorted({n for n, _ in cutoffs}))
            results = [next(rank for n, rank in cutoffs if n > i) for i in range(10000)]
            self.assertEqual(results.count(4), (1, 10, 200)[tier])
            expected = sum(prizes[rank] for rank in results) / len(results)
            self.assertGreater(expected, prices[tier] * .75)
            self.assertLess(expected, prices[tier])

    def test_temporary_effects_and_shared_inventory(self):
        self.assertIn('self nb_equip( "M20" )', body("nb_m_forge"))
        self.assertIn("self.nb_m_ingots -= 4;", body("nb_m_forge"))
        self.assertIn("person.nb_m_heads % 30 == 0", body("nb_mixed_kill"))
        self.assertIn("damage *= 2;", body("nb_m_shots"))
        self.assertIn("victim nb_hurt( damage );", body("nb_m_shots"))
        self.assertEqual(SCRIPT.count("level.nb_clear_lava = true;"), 2)
        for fn in ("nb_m_sway", "nb_m_coin", "nb_m_skate", "nb_m_gate", "nb_m_dance"):
            self.assertIn('level endon( "nb_round_over" );', body(fn))
        flood = body("nb_m_flood")
        self.assertIn("GetTime() - start < 180000", flood)
        self.assertIn("level.nb_m_outage = false;", flood)
        self.assertIn('person nb_speed( "m8", 1.0, true );', flood)
        self.assertIn("level.nb_m_flood = undefined;", flood)
        self.assertNotIn("level.nb_power_out =", SCRIPT)
        self.assertNotIn("SetOrigin(", SCRIPT)

    def test_model_material_and_texture_contract(self):
        names = set(re.findall(r'"(nb_m_\w+)"', SCRIPT)) - {"nb_m_refresh"}
        self.assertCountEqual(names, mixed_props.MODELS)
        for name, obj, texture, spec in mixed_props.assets():
            with self.subTest(model=name):
                material = name + "_paint"
                model, slots, count = art_assets.xmodel(obj, name, {material})
                self.assertEqual(slots, (material,))
                self.assertLess(count, 10000)
                self.assertTrue(model.startswith(b"*LZ4*"))
                art_assets._check_tiff(material, texture, alpha=(name == "nb_m_water"))
                images, _ = art_assets._surfaces({material: {**spec, "color": material}})
                self.assertEqual(images[material], (False, name == "nb_m_water"))


class MixedLocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene = build.build_level()
        cls.cacti = [xyz(p) for p in re.findall(r"spikes\[\d+\] = \( (.*?) \)", SCRIPT)]
        # Treat every contact radius as completely forbidden. The 16-unit
        # player hull expands these boxes to 26, covering the 25-unit hazard.
        for x, y, z in cls.cacti:
            scene.raw("clip", (x - 10, y - 10, z - 1, x + 10, y + 10, z + 61))
        cls.routes = check_routes.Routes(scene, points.gameplay())

    def test_cacti_leave_all_gate_states_and_stock_machines_reachable(self):
        self.assertEqual(len(self.cacti), 8)
        self.assertIn("nb_m_near( position, 25 )", body("nb_m_desert"))
        self.assertEqual(self.routes.all_open + 1, 128)
        self.assertEqual(self.routes.diagnose(), [])

    def test_enough_visible_approaches_in_each_unlocked_zone(self):
        r = self.routes
        positions = {k: xyz(point) for k, point in re.findall(
            r'nb_m_install\( "(M\d\d[A-D]?)", "[^"]+", \( ([\d, -]+) \)', SCRIPT)}
        positions["M12"] = (*positions["M12"][:2], 43)
        positions["M05"] = xyz(re.search(r'\( ([\d, -]+) \), "nb_m_speaker"', SCRIPT)[1])
        self.assertEqual(len(positions), 13)
        zones = {"M03B": "zone_unit_1b", "M03C": "zone_unit_2a", "M03D": "zone_unit_2b",
                 "M20": "zone_garage", "M22": "zone_garden"}
        all_cells = list(r.samples(r.reachable(r.all_open)))
        for key, p in positions.items():
            with self.subTest(station=key):
                boxes = [b for b in r.boxes if all(b[i] < p[i] + 90 and b[i + 3] > p[i] - 90 for i in range(3))]
                visible = Counter()
                for cell in all_cells:
                    eye = (cell[0], cell[1], cell[2] + 58)
                    if r.mask[cell] or math.dist(eye, p) >= 87 or math.dist(eye[:2], p[:2]) < 24:
                        continue
                    if not any(occluded(eye, p, box) for box in boxes):
                        visible[r.region[cell]] += 1
                for mask in range(r.all_open + 1):
                    if zones.get(key, "start_zone") in r.expected(mask):
                        count = sum(visible[node] for node in r.reachable(mask))
                        self.assertGreaterEqual(count, 6, f"{key}, gate mask {mask:#x}")

    def test_moving_gates_follow_the_bought_door_planes(self):
        markers = self.routes.data["doors"]
        by_flag = {"nb_open_" + stage_markers.LINKS[d["from"], d["to"]]: d["bounds"] for d in markers}
        rows = re.findall(r'nb_m_gate\( level.nb_epoch, \( (.*?) \), (\d+), "(.*?)" \)', SCRIPT)
        self.assertEqual(len(rows), 4)
        gate = body("nb_m_gate")
        sizes = re.findall(r'model = "(nb_m_gate\w*)";\s*reach = (\d+);', gate)
        self.assertEqual([name for name, _ in sizes], ["nb_m_gate", "nb_m_gate_short"])
        self.assertIn('if ( purchase == "nb_open_unit_2b" )', gate)
        grates = {name: [float(line.split()[1]) for line in obj.splitlines() if line.startswith("v ")]
                  for name, obj, _, _ in mixed_props.assets() if name.startswith("nb_m_gate")}
        for position, yaw, flag in rows:
            slab = by_flag[flag]
            self.assertEqual(xyz(position), (sum(slab[0::3]) / 2, sum(slab[1::3]) / 2, slab[2]))
            self.assertEqual(int(yaw), 90 if slab[3] - slab[0] < slab[4] - slab[1] else 0)
            model, reach = sizes[int(flag == "nb_open_unit_2b")]
            span = max(slab[i+3] - slab[i] for i in (0, 1))
            self.assertEqual((min(grates[model]), max(grates[model])), (-span / 2, span / 2))
            self.assertEqual(int(reach) * 2, span)
        self.assertEqual(gate.count(") < reach"), 2)
        self.assertIn("level flag::get( purchase )", gate)
        self.assertIn('person GetStance() != "stand"', gate)
        self.assertNotRegex(gate, r"\b(?:Solid|DisconnectPaths|ConnectPaths)\(")


if __name__ == "__main__":
    unittest.main()
