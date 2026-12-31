"""Guard the V3 dealer and its ten reusable event positions."""

from collections import Counter
from itertools import combinations
import math
from pathlib import Path
import re
import unittest

from tools import build, check_routes, points, rolls, stage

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

    def test_station_slots_have_room_with_both_first_doors_closed(self):
        script = (GAME / "interactions.gsc").read_text("ascii")
        slots = [tuple(map(int, row)) for row in re.findall(
            r"spots\[\d+\] = \( (-?\d+), (-?\d+), (\d+) \);", script)]
        self.assertEqual(len(set(slots)), 10)
        self.assertGreaterEqual(min(math.dist(a, b) for a, b in combinations(slots, 2)), 34)
        route = check_routes.Routes(build.build_level(), points.gameplay())
        reachable = set(route.samples(route.reachable(0)))
        for point in slots:
            self.assertIn(point, reachable, point)

if __name__ == "__main__":
    unittest.main()
