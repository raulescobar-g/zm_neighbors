"""Guard the V3 dealer and its ten reusable event positions."""

from collections import Counter
from itertools import combinations
import math
from pathlib import Path
import re
import unittest

from tools import build, check_routes, entries, points, rolls, stage, stage_markers

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "gameplay"


class Dealer(unittest.TestCase):
    def test_full_runtime_has_only_mixed_effects_and_hazards(self):
        rows = {row.key: row for row in rolls.DECK}
        self.assertEqual(set(rows), {f"{suit}{n:02}" for suit, count in
                                     (("M", 28), ("B", 15), ("C", 14), ("X", 2))
                                     for n in range(1, count + 1)})
        self.assertEqual(Counter(row.tier for row in rows.values()), {1: 28, 2: 31})
        script = stage.scripts()
        self.assertNotRegex(script, r'nb_benefit|nb_lucky|nb_bonus_|"[PG]\d\d"')
        self.assertEqual(len(re.findall(r'^    nb_card\( book, "', script, re.M)), 59)
        self.assertNotIn("benefits", stage.SCRIPTS)
        self.assertNotRegex(script, r"\b(?:card|pick)\.tier == 0")
        self.assertIn("nb_pick( level.round_number + 1", script)
        self.assertIn("level.nb_forecast = pick.tier", script)

    def test_first_draw_bias_and_red_moon(self):
        draw = (GAME / "draw.gsc").read_text("ascii")
        self.assertIn("return card.weight * 2;", draw)
        self.assertIn("weight = card.weight * 3;", draw)
        self.assertIn("weight *= 4;", draw)
        for players in (1, 4):
            closed = {"M08", "B15"}
            if players == 1:
                closed.add("M17")
            tickets = Counter()
            for row in rolls.DECK:
                if row.key not in closed:
                    tickets[row.tier] += row.weight * (2 if row.tier == 1 else 3)
            self.assertEqual(tickets[2], 603)
            self.assertEqual(tickets[1], 396 if players == 1 else 412)
            self.assertGreater(tickets[2], tickets[1])

    def test_only_one_courtyard_water_surface_is_dealt(self):
        # Burst Pipe lasts beyond the round. Surge can be selected before or
        # after Burst Pipe in a multi-draw, before either script has started.
        draw = (GAME / "draw.gsc").read_text("ascii")
        allowed = draw.split("function nb_allowed(", 1)[1].split("\nfunction ", 1)[0]
        for first, second in (("M08", "B15"), ("B15", "M08")):
            self.assertIn(f'card.key == "{first}" && other.key == "{second}"', allowed)
            self.assertRegex(allowed, rf'card.key == "{first}" && [^\n]+IsDefined\( level.nb_m_flood \)')

    def test_station_slots_have_room_with_both_first_doors_closed(self):
        script = (GAME / "interactions.gsc").read_text("ascii")
        slots = [tuple(map(int, row)) for row in re.findall(
            r"spots\[\d+\] = \( (-?\d+), (-?\d+), (\d+) \);", script)]
        yaws = [int(v) for v in re.findall(r"angles\[\d+\] = (\d+);", script)]
        self.assertEqual(len(set(slots)), 10)
        self.assertGreaterEqual(min(math.dist(a, b) for a, b in combinations(slots, 2)), 34)
        data = points.gameplay()
        route = check_routes.Routes(build.build_level(), data)
        floor = [p for p in route.samples(route.reachable(0)) if p[2] == 0 and not route.mask[p]]
        landings = {}
        for window in data["windows"]:
            a = entries.local(window, -17.5, -60, .1)
            b = entries.local(window, 17.5, -8, 91)
            landings[window["id"]] = (*map(min, a, b), *map(max, a, b))
        for (x, y, z), yaw in zip(slots, yaws, strict=True):
            # The laundry alcove has room for the machine and its moving
            # parts. The player stands in the aisle facing the controls.
            hull = (x-17, y-17, z, x+17, y+17, z+60)
            self.assertTrue(check_routes.supported(hull, route.boxes), hull)
            for key, landing in landings.items():
                self.assertFalse(stage_markers._touches(hull, landing), (key, x, y))
            angle = math.radians(yaw)
            approaches = 0
            for u, v, h in floor:
                distance = math.hypot(u-x, v-y)
                if not 31 <= distance <= 73:
                    continue
                ahead = (u-x) * math.sin(angle) - (v-y) * math.cos(angle)
                if ahead >= .85 * distance and not check_routes.intersects((u, v, h), hull):
                    approaches += 1
            self.assertGreaterEqual(approaches, 6, (x, y))

    def test_prompt_waits_for_the_model_and_only_follows_a_visible_station(self):
        script = (GAME / "interactions.gsc").read_text("ascii")
        build_station = script.split("function nb_station(", 1)[1].split("\nfunction ", 1)[0]
        self.assertLess(build_station.index("nb_prop( position, model, true )"),
                        build_station.index("machine.nb_ready_at = GetTime() + 100;"))
        focus = script.split("function nb_facing(", 1)[1].split("\nfunction ", 1)[0]
        self.assertLess(focus.index("now < node.nb_ready_at"), focus.index("VectorDot("))
        self.assertIn("previous == node", focus)
        self.assertLess(focus.index("dot +="), focus.index("BulletTrace("))
        self.assertLess(focus.index("BulletTrace("), focus.index("picked = node;"))
        self.assertIn("self.nb_m_busy == node.nb_key", script)
        self.assertIn("self.nb_m_busy = key;", (GAME / "mixed.gsc").read_text("ascii"))

if __name__ == "__main__":
    unittest.main()
