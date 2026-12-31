"""Source and placement regressions for the apartment-specific mixed events."""

from __future__ import annotations

import math
import re
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path

from tools import (
    art_assets, build, check_routes, event_finishes, event_mesh, mixed_props, points, roll_props, rolls,
    stage_markers,
)

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "gameplay/mixed.gsc").read_text("ascii")
INTERACTIONS = (ROOT / "gameplay/interactions.gsc").read_text("ascii")


def body(name):
    return SCRIPT.split("function " + name + "(", 1)[1].split("\nfunction ", 1)[0]


def xyz(point):
    return tuple(float(x) for x in point.split(", "))


@lru_cache(maxsize=None)
def vertices(model):
    mesh = mixed_props.Mesh()
    make = next(fn for key, fn, *_ in mixed_props.BUILDERS if f"nb_m_{key}" == model)
    make(mesh)
    return tuple(mesh.vertices)


def pads():
    return {i: xyz(pt) for i, pt in re.findall(r"spots\[(\d+)\] = \( (.*?) \);", INTERACTIONS)}


def placed_bounds(verts, position, yaw):
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    x, y, z = position
    world = [(x + u*c - v*s, y + u*s + v*c, z + h) for u, v, h in verts]
    return (*map(min, zip(*world)), *map(max, zip(*world)))


def intersects(first, second):
    return all(first[i] < second[i+3] and second[i] < first[i+3] for i in range(3))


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

    def test_reel_windows_land_on_exactly_one_printed_digit(self):
        # The cabinet faces east. The three drums spin independently around
        # world Y, and the black faceplate masks the other nine sectors.
        self.assertIn('"nb_m_slot", 90 );', body("nb_mixed"))
        self.assertIn('( 1.5, 7 * ( i - 1 ), 3.8 )', body("nb_m_reels"))
        turn = body("nb_m_turn_reel")
        self.assertIn("steps = digit - self.nb_digit", turn)
        self.assertIn("RotatePitch( steps * 36", turn)
        for previous, digit in product(range(10), repeat=2):
            steps = digit - previous
            while steps < 5:
                steps += 10
            self.assertEqual((previous + steps) % 10, digit)
            self.assertIn(steps, range(5, 15))
        # The narrow embossed strokes lie inside the full-width brass rules.
        ink = [(x, z) for x, y, z in vertices("nb_m_reel") if math.hypot(x, z) > 9.53 and abs(y) < 2]
        width = max(abs(y) for x, y, z in vertices("nb_m_reel"))
        self.assertLess(width * 2, 7)
        for digit in range(10):
            angle = (digit - 7) * math.tau / 10
            showing = set()
            for x, z in ink:
                front = x * math.cos(angle) + z * math.sin(angle) + 1.5
                if front > 10.375:
                    showing.add((round(math.atan2(z, x) * 10 / math.tau) + 7) % 10)
            self.assertEqual(showing, {digit})
        self.assertEqual(re.findall(r"nb_m_turn_reel\( ([abc]), ([.\d]+) \)", body("nb_m_slots")),
                         [("a", "0.65"), ("b", "0.95"), ("c", "1.2")])

    def test_dice_tumble_finishes_with_the_rolled_pips_on_top(self):
        die = vertices("nb_m_die")
        radius = max(math.hypot(*v) for v in die)
        self.assertLess(radius, 4.48, "the airborne dice can never intersect")
        self.assertGreater(2.77 + min(v[2] for v in die), .26, "felt clearance")
        self.assertIn("nb_m_turn_die( self.nb_face, true )", body("nb_m_tumble"))
        self.assertIn("nb_m_turn_die( value, false )", body("nb_m_tumble"))
        self.assertEqual(body("nb_m_place_dice").count('"nb_m_die"'), 2)
        turn = body("nb_m_turn_die")
        degrees = {1: 360}
        for rule, amount in re.findall(r"if \( (value == [^)]+) \)\s*degrees = (-?\d+);", turn):
            for value in re.findall(r"value == (\d)", rule):
                degrees[int(value)] = int(amount)
        self.assertEqual(set(degrees), set(range(1, 7)))
        self.assertIn("if ( value == 3 || value == 4 )\n        self RotateRoll", turn)
        # Only the centre of each pip disc on the outer surface lies on the
        # face's 1.23-unit grid. Its height after a pitch or roll gives the
        # top count regardless of the horizontal table orientation.
        outer = max(x for x, _, _ in die)
        for value, angle in degrees.items():
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            top = [(x, y, z) for x, y, z in die
                   if math.isclose(z*c + (y if value in (3, 4) else -x)*s, outer)]
            pips = [p for p in top if all(math.isclose(abs(a), outer) or
                                          abs(a/1.23 - round(a/1.23)) < .00001 for a in p)]
            self.assertEqual(len(pips), value)

    def test_orb_shows_the_paid_forecast_without_striking_the_cradle(self):
        init, run = body("nb_mixed"), body("nb_m_predict")
        self.assertIn("diviner.nb_orb.angles = diviner.angles", init)
        self.assertIn("diviner.nb_orb.nb_sun = true", init)
        self.assertLess(run.index("nb_charge( 2500 )"), run.index("orb RotateYaw("))
        self.assertIn("sun = pick.tier == 1;", run)
        self.assertIn("if ( orb.nb_sun != sun )", run)
        self.assertIn("orb.nb_sun = sun;", run)
        turns = [int(n) for n in re.findall(r"turn = (\d+);", run)]
        self.assertEqual(len(turns), 2)
        for previous, requested in product((0, 180), repeat=2):
            final = previous + turns[previous != requested]
            self.assertEqual(final % 360, requested)
        # Spin about Z preserves both height and radius. The cradle curves
        # up at the poles while the large front motif crosses the equator.
        center = xyz(re.search(r'diviner.origin \+ \( (.*?) \), "nb_m_orb"', init)[1])
        shell = vertices("nb_m_crystal")
        sphere = vertices("nb_m_orb")
        for low, high in ((0, 4), (4, 8)):
            free = min(math.dist(p, center) for p in shell if low <= abs(p[2]-center[2]) < high)
            radius = max(math.hypot(*p) for p in sphere if low <= abs(p[2]) < high)
            self.assertLess(radius+.07, free)

    def test_case_lid_stays_inside_the_pad_and_closes_on_the_same_hinge(self):
        init, cycle = body("nb_mixed"), body("nb_m_open_case")
        self.assertIn("locker.nb_lid.angles = locker.angles", init)
        self.assertIn("locker.angles[1] + 90", init)
        self.assertLess(body("nb_m_case").index("nb_exchange("),
                        body("nb_m_case").index("thread nb_m_open_case("))
        self.assertIn("self.nb_opening = undefined;", cycle)
        shifts = re.findall(r"RotateRoll\( (-?\d+), ([.\d]+)", cycle)
        delays = [float(n) for n in re.findall(r"wait ([.\d]+);", cycle)]
        self.assertEqual(len(shifts), 2)
        self.assertEqual(sum(int(n) for n, _ in shifts), 0)
        for (_, duration), delay in zip(shifts, delays, strict=True):
            self.assertGreater(delay, float(duration))
        offset = re.search(r"hinge = locker.origin \+ rear \* ([.\d]+) \+ \( 0, 0, ([.\d]+) \)", init)
        y0, z0 = map(float, offset.groups())
        lid = vertices("nb_m_lid")
        self.assertGreater(min(math.hypot(y, z) for _, y, z in lid), .64, "clear the axle")
        tray = max(z for _, y, z in vertices("nb_m_case") if math.hypot(y-y0, z-z0) > .64)
        for degrees in range(int(shifts[0][0]), 1, 2):
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            for x, y, z in lid:
                self.assertLess(math.hypot(x, y0 + y*c - z*s), 16)
                if math.hypot(y, z) > 1.1:  # sleeve wraps around the hinge
                    self.assertGreater(z0 + y*s + z*c, tray)

    def test_blackjack_deals_the_original_rank_face_up_without_an_extra_draw(self):
        models = re.findall(r'level.nb_m_ranks\[(\d+)\] = "(nb_m_rank_\d+)";', body("nb_mixed_setup"))
        self.assertEqual(models, [(str(i), f"nb_m_rank_{i+1:02d}") for i in range(13)])
        deal, start, spread = map(body, ("nb_m_deal", "nb_m_hand", "nb_m_spread"))
        self.assertEqual(deal.count("RandomInt("), 1)
        self.assertIn("rank = RandomInt( 13 ) + 1;", deal)
        self.assertIn("hand.faces = [];", start)
        face = deal.index("hand.faces[hand.count] = level.nb_m_ranks[rank - 1];")
        self.assertLess(face, deal.index("hand.count++;"))
        self.assertLess(face, deal.index("if ( rank == 1 )"))
        self.assertIn("hand.total += Int( Min( rank, 10 ) );", deal)
        self.assertIn("hand.total -= 10;", deal)
        self.assertIn("card = nb_prop( shoe, model, true );", spread)
        self.assertIn("card.angles = ( 0, 90, 0 );", spread)
        # Check the visible face of each actual mesh, including every
        # corner of its print. Bottom and edge ink live on separate tiles.
        builders = {key: make for key, make, *_ in mixed_props.BUILDERS}
        for rank, name in models:
            mesh = event_mesh.Mesh()
            builders[name.removeprefix("nb_m_")](mesh)
            normals, coords = list(mesh.normals), list(mesh.coords)
            tiles = set()
            for face in mesh.faces:
                for corner in face:
                    _, j, k = (int(n)-1 for n in corner.split("/"))
                    if normals[k][2] > .99:
                        u, v = coords[j]
                        tiles.add(int(4*u) + 4*(3-int(4*v)))
            self.assertEqual(tiles, {int(rank)}, name)

    def test_blackjack_pending_hand_cannot_mix_owners_or_delay_bets(self):
        hand, update, cycle, spread = map(body, ("nb_m_blackjack", "nb_m_display_cards",
                                               "nb_m_tableau", "nb_m_spread"))
        self.assertEqual(hand.count("nb_charge( 500 )"), 1)
        self.assertLess(hand.index("nb_charge("), hand.index("nb_m_display_cards("))
        self.assertLess(hand.index("nb_award( pay )"), hand.rindex("nb_m_display_cards("))
        # Only the owner of a queued hand needs time for the previous
        # cards to be collected before the second score disappears.
        self.assertLess(hand.index('nb_m_read( "nb_read_blackjack"'), hand.index("nb_m_display_cards("))
        self.assertLess(hand.index('nb_m_read( "nb_read_paid"'), hand.rindex("nb_m_display_cards("))
        self.assertRegex(update, r"nb_pending_hand = display;[^{}]*?self\.nb_m_hide_at = GetTime\(\) \+ 7500;")
        self.assertIn("self.nb_m_hide_at = GetTime() + 4000;", body("nb_m_read"))
        self.assertNotIn("wait ", hand + update)
        self.assertNotIn("nb_m_cards", update + cycle + spread)
        self.assertNotIn("RandomInt(", update + cycle + spread)
        self.assertNotIn("nb_charge(", update + cycle + spread)
        self.assertNotIn("nb_award(", update + cycle + spread)
        self.assertIn("display.closed || !IsDefined( display.owner ) || display.owner != self", update)
        self.assertRegex(update, r"display.owner != self \)\s*\{[^{}]*?display = SpawnStruct\(\);"
                                 r"\s*display.owner = self;\s*machine.nb_pending_hand = display;")
        self.assertIn("display.players = player_hand.faces;", update)
        self.assertIn("display.house = dealer.faces;", update)
        self.assertIn("display.expiry = GetTime() + 6000", update)
        self.assertIn("if ( first )\n        level thread nb_m_tableau( machine );", update)
        self.assertIn("display.closed || IsDefined( machine.nb_pending_hand ) || GetTime() >= display.expiry",
                      spread)
        self.assertLess(spread.index("display.closed = true;"), spread.index("nb_m_return_card( cards[i]"))
        # Late bets during collection have one pending slot. The same
        # worker takes it without sleeping or clearing the active owner's HUD.
        self.assertNotIn("wait ", cycle)
        self.assertLess(cycle.index("nb_m_spread("), cycle.index("machine.nb_tableau = undefined;"))
        self.assertLess(cycle.index("machine.nb_tableau = machine.nb_pending_hand;"),
                        cycle.index("machine.nb_pending_hand = undefined;"))
        self.assertIn("if ( IsDefined( display.owner ) )", cycle)

    def test_blackjack_last_hit_precedes_the_dealer_draw_even_when_it_settles(self):
        spread = body("nb_m_spread")
        self.assertIn("players < display.players.size && ( players == 0 || house > 0 )", spread)
        self.assertIn("else if ( house < display.house.size )", spread)
        # A six-card 21 against a five-card 18 exercises both replacements.
        # The last player card and four house cards arrive on the same tick.
        player, dealer = (2, 3, 2, 3, 5, 6), (4, 2, 3, 4, 5)
        drawn = []
        p = h = 0
        for np, nh in ((2, 1), (3, 1), (4, 1), (5, 1), (6, 5)):
            while p < np or h < nh:
                if p < np and (p == 0 or h > 0):
                    drawn.append(("player", player[p]))
                    p += 1
                else:
                    drawn.append(("house", dealer[h]))
                    h += 1
        self.assertEqual(drawn[:3], [("player", 2), ("house", 4), ("player", 3)])
        self.assertEqual(drawn[6], ("player", 6))
        self.assertEqual(drawn[7:], [("house", rank) for rank in dealer[1:]])

    def test_blackjack_later_hits_reuse_only_the_oldest_space_on_their_side(self):
        spread = body("nb_m_spread")
        self.assertIn("slot = index * 2;", spread)
        self.assertIn("if ( side == 1 )\n            slot++;", spread)
        self.assertIn("if ( IsDefined( cards[slot] ) )", spread)
        self.assertLess(spread.index("nb_m_return_card( cards[slot], shoe )"), spread.index("nb_prop("))
        self.assertIn("cards[slot] = card;", spread)
        self.assertIn("for ( i = 7; i >= 0; i-- )", spread)
        sweep = body("nb_m_return_card")
        self.assertEqual(sweep.count('waittill( "movedone" )'), 2)
        self.assertLess(sweep.rindex("waittill("), sweep.index("card nb_retire()"))
        slots = {}
        for counter in ("players", "house"):
            self.assertIn(f"model = display.{counter}[{counter}];", spread)
            self.assertIn(f"Max( 0, display.{counter}.size - 4 )", spread)
            slots[counter] = int(re.search(rf"index = {counter} % (\d+);", spread)[1])
        for count in range(1, 23):
            live = {}
            for draw in range(count):
                for side, cap in enumerate(slots.values()):
                    index = (draw % cap)*2 + side
                    if index in live:
                        self.assertEqual(live.pop(index), (side, draw - 4))
                    live[index] = (side, draw)
                    self.assertLessEqual(len(live), 8)
            self.assertEqual(set(live.values()), set(product(range(2), range(max(0, count-4), count))))

    def test_blackjack_spread_clears_the_shoe_rail_and_other_cards_after_rounding(self):
        table, card = vertices("nb_m_blackjack"), vertices("nb_m_rank_01")
        for i in range(2, 14):
            self.assertEqual(vertices(f"nb_m_rank_{i:02d}"), card)
        cycle = body("nb_m_spread")
        cover = body("nb_m_shoe")
        self.assertIn("level thread nb_m_shoe( felt );", body("nb_mixed"))
        self.assertNotIn("nb_station(", cover)
        self.assertIn('table waittill( "nb_finished" );', cover)
        self.assertIn("back nb_retire();", cover)
        self.assertIn("back.angles = ( 0, 90, 180 );", cover)
        back = xyz(re.search(r'table.origin \+ \( (.*?) \), "nb_m_rank_01", true', cover)[1])
        top = max(z for x, y, z in table if abs(x) <= 1.85 and 4.4 <= y <= 9.6)
        thickness = max(z for _, _, z in card)
        self.assertLess(back[2] - thickness, top)
        self.assertLess(top, back[2] + thickness - .08)
        self.assertIn('"nb_m_blackjack", 90', body("nb_mixed"))
        shoe = xyz(re.search(r"shoe = machine.origin \+ \( (.*?) \);", cycle)[1])
        self.assertEqual(shoe[:2], back[:2])
        self.assertLess(back[2]+thickness, shoe[2]-thickness)
        self.assertLess(max(z for x, y, z in table if abs(x) < 3.5 and y > 0),
                        shoe[2] + min(z for x, y, z in card))
        self.assertIn("( 5 - 6 * Int( index / 2 ), ( 2 + 4 * ( index % 2 ) ) * side, 1 )", cycle)
        self.assertIn("side * ( 0.65 + 0.2 * index )", cycle)
        mat = max(z for x, y, z in table if abs(x) < 8.35 and -7.98 < y < 3.98)
        self.assertGreater(mat, .8)
        bounds = []
        for side, index in product((-1, 1), range(4)):
            angle = side * (.65 + .2 * index)
            center = ((2 + 4*(index % 2))*side, -5 + 6*(index//2), 1)
            box = placed_bounds(card, center, angle)
            self.assertLess(max(abs(box[0]), abs(box[3])), 8.1, "side chips")
            self.assertLess(box[4], 3.8, "shoe front")
            self.assertGreater(box[1], -7.8, "baize edge")
            self.assertGreater(box[2], mat, "felt and chip rails")
            self.assertLess(box[2] - mat, .15, "no hovering cards")
            for x, y in product((box[0], box[3]), (box[1], box[4])):
                self.assertLess((x/17.6)**2 + (y/10.25)**2, 1, "padded table edge")
            self.assertFalse(any(intersects(box, prior) for prior in bounds))
            bounds.append(box)

    def test_flush_and_trade_feedback_follow_actual_transactions(self):
        flush, press, trade, turn = map(body, ("nb_m_flush", "nb_m_press", "nb_m_trade",
                                              "nb_m_acknowledge"))
        self.assertLess(flush.index("self.nb_m_flushed++"), flush.index("machine.nb_pressed"))
        self.assertLess(press.index("self.nb_pressed = true;"), press.index("self MoveTo("))
        self.assertLess(press.index("self MoveTo( home,"), press.index("self.nb_pressed = undefined;"))
        depth = float(re.search(r"MoveTo\( home - \( 0, 0, ([.\d]+)", press)[1])
        self.assertGreater(max(z for _, _, z in vertices("nb_m_flush"))-depth, 1.6)
        token = body("nb_m_spin_drain")
        tilt = int(re.search(r"coin.angles = \( (\d+), facing, 0 \)", token)[1])
        spin, span = re.search(r"coin RotatePitch\( (\d+), ([.\d]+)", token).groups()
        self.assertEqual(tilt + int(spin), 360)
        self.assertLess(float(span), float(re.search(r"drop \), ([.\d]+)", token)[1]))
        self.assertLess(trade.index("if ( self nb_exchange( offer, true ) )"),
                        trade.index("machine thread nb_m_acknowledge("))
        self.assertIn("!IsDefined( machine.nb_turning )", trade)
        self.assertIn("self.nb_turning = undefined;", turn)
        self.assertIn("Max( -15, Min( 15, turn ) )", turn)
        self.assertEqual(re.findall(r"RotateYaw\( (-?turn),", turn), ["turn", "-turn"])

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
        throw = body("nb_m_throw")
        waits = list(map(float, re.findall(r"wait ([.\d]+);", throw)))
        self.assertEqual(len(waits), 3)
        self.assertGreaterEqual(waits[0], .8, "pips revealed after the first landing")
        self.assertAlmostEqual(waits[0] + waits[1], 1.2, "reroll interval")
        self.assertAlmostEqual(waits[0] + waits[2], 1.2, "ready for another stake")
        self.assertLess(throw.index("wait 0.85;"), throw.index("if ( outcome )"))
        self.assertLess(throw.rindex("nb_m_read("), throw.index("self.nb_m_wager = undefined;"))

    def test_hit_speaker_reuses_the_cabinet_and_never_restarts_the_buzzer(self):
        shots, buzzer, rock = map(body, ("nb_m_shots", "nb_m_buzzer", "nb_m_rock"))
        hit = shots.split("speaker = level.nb_m_speaker;", 1)[1].split("IPrintLn", 1)[0]
        self.assertNotIn("nb_prop(", hit)
        self.assertLess(hit.index("level.nb_m_speaker = undefined;"), hit.index("SetModel("))
        self.assertIn('speaker SetModel( "nb_m_blown" );', hit)
        self.assertIn("speaker NotSolid();", hit)
        self.assertIn("level.nb_m_silent = speaker;", hit)
        self.assertIn("speaker thread nb_expire();", hit)
        self.assertIn("speaker == level.nb_m_speaker", buzzer)
        self.assertLess(buzzer.index("level.nb_m_silent nb_retire()"), buzzer.index("nb_prop("))
        self.assertIn('self endon( "nb_finished" );', rock)
        self.assertIn('level endon( "nb_round_over" );', rock)
        self.assertEqual(sum(map(float, re.findall(r"RotateYaw\( (-?[.\d]+),", rock))), 0)
        intact, blown = map(vertices, ("nb_m_speaker", "nb_m_blown"))
        self.assertEqual({p for p in intact if p[1] > -6.1}, {p for p in blown if p[1] > -6.1})
        self.assertLess(min(y for _, y, _ in blown), min(y for _, y, _ in intact))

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

    def test_motion_has_no_stale_aim_or_unconditional_velocity_writes(self):
        self.assertNotIn("SetPlayerAngles", body("nb_m_sway"))
        drift = body("nb_m_drift")
        self.assertIn('level endon( "nb_round_over" );', drift)
        self.assertIn("steering = true;", drift)
        self.assertIn("angles[1] + yaw * step", drift)
        self.assertIn("if ( current <= 0 && current < speed )", body("nb_m_deflect"))
        self.assertIn("velocity + normal * ( speed - current )", body("nb_m_deflect"))
        skate = body("nb_m_skate")
        self.assertIn("IsDefined( person.nb_m_on_belt )", skate)
        self.assertIn("VectorDot( carry, planar ) >= 0", skate)
        self.assertLess(skate.index('trace["fraction"] == 1'), skate.index("SetVelocity"))

    def test_small_aim_changes_cross_180_and_360_without_interrupting_the_drift(self):
        drift, wrap = body("nb_m_drift"), body("nb_m_signed_angle")
        self.assertIn("view_pitch = nb_m_signed_angle( angles[0] );", drift)
        self.assertIn("Abs( view_pitch ) < 77", drift)
        self.assertIn("while ( turn > 180 )\n        turn -= 360;", wrap)
        self.assertIn("while ( turn < -180 )\n        turn += 360;", wrap)
        for i, limit in enumerate((2, 3)):
            self.assertIn(f"Abs( nb_m_signed_angle( angles[{i}] - previous[{i}] ) ) > {limit}", drift)
            for angle, previous, rapid in ((-179, 179, False), (179, -179, False), (.3, 359.7, False),
                                           (359.7, -.3, False), (-176, 179, True), (357, 1, True)):
                delta = angle - previous
                while delta > 180:
                    delta -= 360
                while delta < -180:
                    delta += 360
                self.assertEqual(abs(delta) > limit, rapid)

    def test_treadmill_prompt_tracks_the_display_from_the_rear_of_the_belt(self):
        cabinet = body("nb_mixed").split("case 15:", 1)[1].split("break;", 1)[0]
        self.assertIn('treadmill = nb_m_install( "M15"', cabinet)
        self.assertIn('"nb_m_treadmill", 180 );', cabinet)
        focus = xyz(re.search(r"treadmill.nb_focus = treadmill.origin \+ \( (.*?) \);", cabinet)[1])
        threshold = float(re.search(r"best = (0\.\d+);", INTERACTIONS)[1])
        # Local coordinates after the treadmill turns 180 degrees. Test
        # standing on the belt and a step behind, looking at the screen
        # or its red stop switch. The old focus was under the runner.
        for x, y, height in product((-6, 0, 6), (10, 22, 36, 50), (56, 60)):
            eye = (x, y, height-12)
            ray = tuple(v-u for u, v in zip(eye, focus))
            self.assertLess(math.dist(eye, focus), 90)
            for target in ((0, -14.48, 34.67), (0, -13.91, 27.7)):
                aim = tuple(v-u for u, v in zip(eye, target))
                dot = sum(i*j for i, j in zip(ray, aim)) / (math.hypot(*ray)*math.hypot(*aim))
                self.assertGreater(dot, threshold, (eye, target))

    def test_belt_limits_forward_run_and_releases_the_runner_on_every_exit(self):
        move = (ROOT / "gameplay/combat.gsc").read_text("ascii").split("function nb_adjust_speed()", 1)[1]
        move = move.split("\nfunction ", 1)[0]
        cap = float(re.search(r"if \( IsDefined\( self.nb_m_on_belt \) \)\s*scale = ([.\d]+);", move)[1])
        self.assertLess(move.index("self.nb_perk_speed"), move.index("self.nb_m_on_belt"))
        self.assertLess(move.index("self.nb_m_on_belt"), move.index("SetMoveSpeedScale"))
        belt = body("nb_m_run")
        self.assertIn("level.nb_epoch == epoch", belt)
        self.assertIn("IsDefined( machine )", belt)
        self.assertIn("zm_utility::is_player_valid( self )", belt)
        self.assertIn('!aboard || !forward || Abs( velocity[2] ) > 3 || self GetStance() != "stand"', belt)
        self.assertEqual(belt.count("SetVelocity("), 1, "one entry momentum check")
        self.assertLess(belt.index("if ( !IsDefined( self.nb_m_on_belt ) )"), belt.index("SetVelocity("))
        self.assertIn("if ( delta[1] < -6 )", belt)
        self.assertNotIn("return;", belt)
        self.assertIn("self.nb_m_on_belt = undefined;\n        self nb_adjust_speed();", belt)
        self.assertEqual(belt.count("self nb_adjust_speed();"), 2)
        # Worst-case sprint from the rear tread retains enough room to
        # earn all five upgrades even before the front brake applies.
        self.assertIn("next_tick = GetTime() + 100;", belt)
        self.assertIn("self.nb_m_training == 20", belt)
        distance = 290 * cap * .1 * 20 * 5
        self.assertLess(distance, 22 + 13)

    def test_finishing_athletics_does_not_throw_a_runner_through_the_console(self):
        belt = body("nb_m_run")
        # Holding forward at 100% should stop only the score clock. Exiting
        # the running loop here would instantly restore up to 230% speed.
        loop, running = belt.split("delta = self.origin - machine.origin;", 1)
        self.assertNotIn("nb_m_fitness", loop)
        limit = "if ( self.nb_m_fitness < 5 && GetTime() >= next_tick )"
        self.assertIn(limit, running)
        self.assertLess(running.index("self.nb_m_on_belt = true;"), running.index(limit))
        self.assertLess(running.index(limit), running.index("self.nb_m_training++;"))
        self.assertIn("Step off to finish", running)
        self.assertNotIn("break;", running.split(limit, 1)[1])
        self.assertLess(running.index("wait 0.05;"), running.index("self.nb_m_on_belt = undefined;"))
        self.assertIn('node.nb_key == "M15" && IsDefined( self.nb_m_fitness ) && self.nb_m_fitness >= 5', INTERACTIONS)

    def test_press_stops_at_the_ingot_and_resets_after_success(self):
        forge = body("nb_m_forge")
        self.assertLess(forge.index("self.nb_m_ingots -= 4;"), forge.index("thread nb_m_stamp()"))
        self.assertLess(forge.index("thread nb_m_stamp()"), forge.index('self nb_equip( "M20" )'))
        self.assertIn("self.nb_stamping = undefined;", body("nb_m_stamp"))
        self.assertEqual(body("nb_m_stamp").count('self waittill( "movedone" );'), 2)
        center = xyz(re.search(r'press.origin \+ \( (.*?) \), "nb_m_ram"', body("nb_mixed"))[1])
        travel = xyz(re.search(r"raised - \( (.*?) \)", body("nb_m_stamp"))[1])
        self.assertEqual(travel[:2], (0, 0))
        ingot = max(z for x, y, z in vertices("nb_m_forge") if abs(x) < 1 and abs(y) < 1 and z < center[2])
        contact = center[2] - travel[2] + min(z for x, y, z in vertices("nb_m_ram"))
        self.assertGreater(contact, ingot)
        self.assertLess(contact - ingot, .1)
        guides = min(math.hypot(x, y-center[1]) for x, y, z in vertices("nb_m_forge")
                     if 16 < z < 20)
        shaft = max(math.hypot(x, y) for x, y, z in vertices("nb_m_ram") if z > 1.5)
        self.assertLess(shaft, guides)

    def test_shot_pours_into_the_cup_and_retires_before_the_next_serving(self):
        brew = body("nb_m_brew")
        self.assertLess(brew.index("nb_charge( 2000 )"), brew.index("thread nb_m_extract()"))
        self.assertLess(brew.index("thread nb_m_extract()"), brew.index("wait 3;"))
        extract = body("nb_m_extract")
        self.assertIn("flow nb_retire();", extract)
        self.assertIn('"nb_m_booster", 90 );', body("nb_mixed"))
        x, y, z = xyz(re.search(r"spout = self.origin \+ \( (.*?) \)", extract)[1])
        self.assertLess(math.hypot(y, 2.64 - x), .1, "spout must be over the cup centre")
        stem = vertices("nb_m_pour")
        self.assertLess(max(math.hypot(a, b) for a, b, _ in stem), .65)
        lo, hi = min(h for _, _, h in stem), max(h for _, _, h in stem)
        self.assertGreater(z + hi, -4.43, "upper end meets spout")
        self.assertLess(z + lo, -6.94, "lower end reaches coffee")
        start, stop = [float(n) for n in re.findall(r"spout [+-] \( 0, 0, ([.\d]+) \)", extract)]
        self.assertGreater(z + lo + start, -4.43)
        self.assertLess(z + hi - stop, -6.94)
        self.assertGreater(z + lo - stop, -10.74)
        moves = re.findall(r"flow MoveTo\( [^\n]*?, ([.\d]+), [\d.]+, 0 \);", extract)
        self.assertEqual(len(moves), 2)
        delays = re.findall(r"wait ([\d.]+);", extract)
        self.assertLess(sum(map(float, moves + delays)), 2.85)

    def test_all_three_card_designs_clear_the_feeder_and_retaining_clips(self):
        reveal = body("nb_m_reveal")
        models = re.findall(r'model = "(nb_m_\w+)";', reveal)
        self.assertEqual(models, ["nb_m_card", "nb_m_skyline", "nb_m_nocturne"])
        self.assertIn("card.angles = ( 0, 0, -90 );", reveal)
        self.assertIn("point + ( -16 + 8 * rarity, -3.35, -10 + 10 * set_id )", reveal)
        self.assertEqual(re.findall(r"RotateRoll\( (-?\d+),", reveal), ["90", "-90"])
        opening = xyz(re.search(r"opening = point \+ \( (.*?) \);", reveal)[1])
        clear = xyz(re.search(r"clear = point \+ \( (.*?) \);", reveal)[1])
        self.assertEqual(opening[2], clear[2])
        board = vertices("nb_m_album")
        rollers = [z for x, y, z in board if abs(x) <= 3.6 and y < -8.25 and z < -15]
        low = max(z for z in rollers if z < opening[2])
        high = min(z for z in rollers if z > opening[2])
        catches = min(x for x, y, z in board if 3 < x < 4 and y < -3.1 and -4 < z < -2)
        self.assertEqual(len({vertices(name) for name in models}), 3)
        for name in models:
            card = vertices(name)
            width, depth, height = (max(axis) - min(axis) for axis in zip(*card))
            self.assertLess(width, 2*catches)
            self.assertLess(height, 8.9)
            self.assertLess(depth, 1.2)
            # At -90 degrees of roll the card's relief faces upward.
            for x, y, z in card:
                self.assertLess(low, opening[2]-y)
                self.assertGreater(high, opening[2]-y)
                self.assertLess(opening[1]+z, -.06, "rear stop")
                self.assertGreater(opening[1]+z, -8.9, "inside at spawn")
            radius = max(math.hypot(y, z) for x, y, z in card)
            self.assertLess(clear[1]+radius, min(y for x, y, z in board))

    def test_album_serializes_only_the_physical_reveal(self):
        # Two customers can open packs together. Only the reveal is queued.
        pack, queue = body("nb_m_pack"), body("nb_m_album_queue")
        self.assertLess(pack.index("level.nb_m_found[index] = true;"),
                        pack.index("album thread nb_m_album_queue("))
        self.assertLess(pack.index("nb_award("), pack.index("album thread nb_m_album_queue("))
        self.assertIn('self endon( "nb_finished" );', queue)
        self.assertIn("else if ( !fresh )", queue)
        self.assertIn("i < self.nb_pending_cards.size", queue)
        self.assertNotIn("thread nb_m_reveal", queue)
        self.assertLess(queue.index("nb_m_reveal("), queue.index("self.nb_pending_cards = undefined;"))
        self.assertEqual(body("nb_m_reveal").count('card waittill( "movedone" );'), 5)

    def test_duel_clearance_matches_the_target_and_interaction_point(self):
        target = vertices("nb_m_target")
        self.assertLessEqual(max(math.hypot(x, z) for x, y, z in target), 15.01)
        self.assertIn("nb_m_clear_plate( eye, center, across )", body("nb_m_duel"))
        self.assertEqual(body("nb_m_clear_plate").count("] = "), 4)

    def test_coin_flourish_cannot_change_the_payout(self):
        self.assertIn("person nb_award( 100 )", body("nb_m_coin"))
        self.assertIn("Min( person.score, 100 )", body("nb_m_coin"))
        self.assertIn("wait 10;", body("nb_m_coin"))
        self.assertIn("BulletTrace", body("nb_m_toss"))
        for name in ("nb_m_toss", "nb_m_flip"):
            self.assertNotIn("nb_award", body(name))
            self.assertNotIn("nb_charge", body(name))
        self.assertIn("turn = 360;", body("nb_m_flip"))
        self.assertIn("turn = 540;", body("nb_m_flip"))
        self.assertLess(max(math.hypot(*pt) for pt in vertices("nb_m_coin")), 3.4)

    def test_decorative_floor_layers_and_flood_planes_do_not_coincide(self):
        levels = [float(x) for x in re.findall(r', ([\d.]+) \), "nb_m_rug"', body("nb_m_redecorate"))]
        self.assertEqual(len(levels), 6)
        sand = float(re.search(r', ([\d.]+) \), "nb_m_sand"', body("nb_m_desert"))[1])
        skate = body("nb_m_skate")
        water = float(re.search(r', ([\d.]+) \), "nb_m_water"', skate)[1])
        self.assertIn('!nb_active( "M08" )', skate)
        self.assertIn('!nb_active( "B15" )', skate)
        self.assertIn('!IsDefined( level.nb_m_flood )', skate)
        crust = max(z - round(z/192)*192 for _, _, z in vertices("nb_m_sand"))
        carpet = [z for _, _, z in vertices("nb_m_rug")]
        low = min(z for _, _, z in vertices("nb_m_water"))
        for h in levels:
            relative = h - round(h/192)*192
            self.assertLess(sand + crust + .1, relative + min(carpet))
            self.assertLess(relative + max(carpet) + .1, water + low)

    def test_sand_and_water_tile_across_the_floor_with_no_uv_seams(self):
        for paint in (mixed_props._sand_color, mixed_props._water_color):
            for i, j in product(range(1, 498, 47), range(1, 502, 53)):
                u, v = (i+.5)/512, (j+.5)/512
                self.assertEqual(paint(u, v), paint(u+1, v))
                self.assertEqual(paint(u, v), paint(u, v+1))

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
                translucent = name in {"nb_m_rain", "nb_m_water"}
                art_assets._check_tiff(material, texture, alpha=translucent)
                images, _ = art_assets._surfaces({material: {**spec, "color": material}})
                self.assertEqual(images[material], (False, translucent))
                if name.startswith("nb_m_rank_"):
                    self.assertIs(texture, mixed_props.playing_cards.atlas())
                elif name not in {"nb_m_water", "nb_m_rain", "nb_m_rug", "nb_m_sand"}:
                    self.assertEqual(texture, event_finishes.atlas())
                    bound_obj, finishes = event_finishes.bind(name, obj, spec)
                    _, slots, staged_count = art_assets.xmodel(bound_obj, name, set(finishes))
                    self.assertEqual(staged_count, count)
                    self.assertEqual(set(slots), set(finishes))
                    spectator = name in {"nb_m_crowd", "nb_m_waver", "nb_m_fan"}
                    self.assertEqual("nb_ev_glazing" in finishes, spectator)
                    for label, material in finishes.items():
                        if label == "nb_ev_glazing":
                            self.assertEqual(material["color"], event_finishes.WINDOW)
                        else:
                            self.assertEqual(material["normal"], event_finishes.NORMAL)

    def test_meshes_have_valid_normals_edges_and_uvs(self):
        for name, make, *_ in mixed_props.BUILDERS:
            with self.subTest(model=name):
                m = event_mesh.Mesh()
                make(m)
                points, uvs, normals = map(list, (m.vertices, m.coords, m.normals))
                seen = set()
                for face in m.faces:
                    indices = [tuple(int(n)-1 for n in corner.split("/")) for corner in face]
                    triangle = [points[i] for i, _, _ in indices]
                    geometry = tuple(sorted(triangle))
                    self.assertNotIn(geometry, seen)
                    seen.add(geometry)
                    normal = event_mesh._cross(*triangle)
                    for i, (_, _, k) in enumerate(indices):
                        self.assertGreater(math.dist(triangle[i-1], triangle[i]), .05)
                        self.assertGreater(event_mesh._dot(normal, normals[k]), .1)
                    (x, y), (u, v), (a, b) = (uvs[j] for _, j, _ in indices)
                    self.assertGreater(abs((u-x)*(b-y) - (a-x)*(v-y)), 1e-12)


class MixedLocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene = build.build_level()
        cls.feeder = next(m for m in scene.models if m.prop == "feeder")
        cls.coffee_bar = [m for m in scene.models if m.prop == "coffee_bar"]
        cls.cacti = [xyz(p) for p in re.findall(r"spikes\[\d+\] = \( (.*?) \)", SCRIPT)]
        # Treat every contact radius as completely forbidden. The 16-unit
        # player hull expands these boxes to 26, covering the 25-unit hazard.
        for x, y, z in cls.cacti:
            scene.raw("clip", (x - 10, y - 10, z - 1, x + 10, y + 10, z + 61))
        cls.routes = check_routes.Routes(scene, points.gameplay())

    def test_controls_face_visible_floor_space_before_any_purchase(self):
        """Check the -Y front panel of every cabinet against the shell and props."""
        stations = pads()
        yaws = {i: int(yaw) for i, yaw in re.findall(r"angles\[(\d+)\] = (\d+);", INTERACTIONS)}
        self.assertEqual(set(stations), set(map(str, range(10))))
        self.assertEqual(set(stations), set(yaws))
        self.assertIn("machine nb_station_yaw()", INTERACTIONS)
        self.assertIn("nb_station( key, title, position, model )", body("nb_m_install"))
        self.assertNotIn("SetModel(", body("nb_m_install"))
        self.assertIn("if ( IsDefined( yaw ) )", body("nb_m_install"))
        self.assertIn("machine.origin + ( 0, 0, 38 )", body("nb_m_install"))
        r = self.routes
        eyes = [(x, y, z + 58) for x, y, z in r.samples(r.reachable(0))
                if z == 0 and not r.mask[x, y, z]]
        for index, (x, y, z) in stations.items():
            angle = math.radians(yaws[index])
            front = (math.sin(angle), -math.cos(angle))
            for height in (24, 38):
                with self.subTest(slot=index, focus=height):
                    target = (x, y, z + height)
                    boxes = [b for b in r.boxes if all(b[i] < target[i] + 90 and b[i+3] > target[i] - 90
                                                        for i in range(3))]
                    count = 0
                    for eye in eyes:
                        distance = math.dist(eye[:2], target[:2])
                        if distance < 31 or math.dist(eye, target) > 84:
                            continue
                        facing = front[0] * (eye[0] - x) + front[1] * (eye[1] - y)
                        if facing < distance * math.cos(math.radians(34)):
                            continue
                        if not any(occluded(eye, target, b) for b in boxes):
                            count += 1
                    self.assertGreaterEqual(count, 6)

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
        yaws = {k: int(y) for k, y in re.findall(
            r'nb_m_install\( "(M\d\d[A-D]?)", "[^"]+", \( [\d, -]+ \), "nb_m_\w+", (\d+) \)', SCRIPT)}
        yaws["M05"] = int(re.search(r"speaker\.angles = \( 0, (\d+), 0 \);", SCRIPT)[1])
        self.assertEqual(len(positions), 13)
        self.assertEqual(set(yaws), set(positions))
        zones = {"M03B": "zone_unit_1b", "M03C": "zone_unit_2a", "M03D": "zone_unit_2b",
                 "M20": "zone_garage", "M22": "zone_garden"}
        all_cells = list(r.samples(r.reachable(r.all_open)))
        for key, p in positions.items():
            with self.subTest(station=key):
                angle = math.radians(yaws[key])
                front = (math.sin(angle), -math.cos(angle))
                boxes = [b for b in r.boxes if all(b[i] < p[i] + 90 and b[i + 3] > p[i] - 90 for i in range(3))]
                visible = Counter()
                for cell in all_cells:
                    eye = (cell[0], cell[1], cell[2] + 58)
                    if r.mask[cell] or math.dist(eye, p) >= 87 or math.dist(eye[:2], p[:2]) < 24:
                        continue
                    facing = front[0] * (eye[0] - p[0]) + front[1] * (eye[1] - p[1])
                    if facing < math.dist(eye[:2], p[:2]) * math.cos(math.radians(40)):
                        continue
                    if not any(occluded(eye, p, box) for box in boxes):
                        visible[r.region[cell]] += 1
                for mask in range(r.all_open + 1):
                    if zones.get(key, "start_zone") in r.expected(mask):
                        count = sum(visible[node] for node in r.reachable(mask))
                        self.assertGreaterEqual(count, 6, f"{key}, gate mask {mask:#x}")

    def test_turbo_mixer_base_sits_on_the_visible_counter(self):
        point = xyz(re.search(r'\( ([-\d, ]+) \), "nb_m_booster", 90', body("nb_mixed"))[1])
        device = vertices("nb_m_booster")
        low = min(z for _, _, z in device)
        base = placed_bounds([v for v in device if v[2] < low + 1.9], point, 90)
        edges = []
        for part in self.coffee_bar:
            lines = (ROOT / "art/models" / f"{part.asset}.obj").read_text("ascii").splitlines()
            verts = [tuple(float(a)*part.scale for a in line.split()[1:4])
                     for line in lines if line.startswith("v ")]
            # Limit the footprint to the worktop at the height of the feet.
            slab = [v for v in verts if abs(v[2]+part.origin[2]-base[2]) < 1.4]
            edges.append(placed_bounds(slab, part.origin, part.yaw))
        rear, left, _, front, right, _ = max(edges, key=lambda box: box[3])
        self.assertGreater(base[0], rear)
        self.assertGreater(base[1], left)
        self.assertLess(base[4], right)
        self.assertLess(base[3]-front, .1*(base[3]-base[0]), "tray overhang")

    def test_worker_route_sweeps_clear_of_world_and_all_cabinet_pads(self):
        source = body("nb_m_worker")
        stops = [xyz(p) for p in re.findall(r"stops\[\d+\] = \( (.*?) \);", source)]
        self.assertGreaterEqual(len(stops), 6)
        self.assertNotIn("bot.origin =", source)
        self.assertIn('bot waittill( "movedone" );', source)
        self.assertIn("next_job += 60000;", source)
        chassis = vertices("nb_m_worker")
        radius = math.ceil(max(math.hypot(x, y) for x, y, z in chassis))
        height = math.ceil(max(z for x, y, z in chassis))
        obstacles = list(self.routes.boxes)
        obstacles.extend(d["bounds"] for d in self.routes.doors)
        for x, y, z in pads().values():
            obstacles.append((x-16, y-16, z, x+16, y+16, z+54))
        # Treat the other stationary mixed machines as solid too, even
        # though the game lets players and AI move through these props.
        for pt, model, yaw in re.findall(r'\( ([\d, -]+) \), "(nb_m_\w+)", (\d+) \);', body("nb_mixed")):
            obstacles.append(placed_bounds(vertices(model), xyz(pt), int(yaw)))
        # The pet feeder extends beyond its collision hull. Check the wheel
        # path against the visible model, including the tray overhang.
        feeder = self.feeder
        rows = (ROOT / "art/models" / f"{feeder.asset}.obj").read_text("ascii").splitlines()
        points = [tuple(float(v)*feeder.scale for v in row.split()[1:4])
                  for row in rows if row.startswith("v ")]
        x0, y0, _, x1, y1, top = placed_bounds(points, feeder.origin, feeder.yaw)
        r = max(math.hypot(x, y) for x, y, z in chassis if z <= top)
        low = (x0-r, y0-r, -1, x1+r, y1+r, 1)
        for a, b in zip(stops, stops[1:] + stops[:1]):
            with self.subTest(start=a, end=b):
                self.assertFalse(occluded(a, b, low), "wheels clip the feeder")
                for x, y, z, u, v, h in obstacles:
                    if z >= height or h <= 0:
                        continue
                    expanded = (x-radius, y-radius, -1, u+radius, v+radius, 1)
                    self.assertFalse(occluded(a, b, expanded), f"swept chassis hits {(x, y, z, u, v, h)}")

    def test_maintenance_reserves_a_clear_leg_before_the_shed_relocates(self):
        worker = body("nb_m_worker")
        reserved = worker.index("bot.nb_destination = stops[i]")
        guard = worker.index("bot nb_b_crosses( level.nb_b_spawn )")
        self.assertLess(reserved, guard)
        self.assertLess(guard, worker.index("bot MoveTo("))
        self.assertIn("wait 0.2;", worker[guard:worker.index("bot RotateYaw(")])
        stops = [xyz(p) for p in re.findall(r"stops\[\d+\] = \( (.*?) \);", worker)]
        files = ["hazard_events", "hazards", "hazard_machines"]
        city, fields, machines = [(ROOT / f"gameplay/{file}.gsc").read_text("ascii") for file in files]
        selector = machines.split("function nb_b_shed_pad(", 1)[1].split("\n}", 1)[0]
        self.assertRegex(selector, r"level.nb_maintenance_bot nb_b_crosses\( point \) \)\s*continue;")
        crosses = machines.split("function nb_b_crosses(", 1)[1].split("\n}", 1)[0]
        clearance = int(re.search(r"clearance = (\d+);", crosses)[1])
        self.assertIn(f"Distance2D( level.nb_b_spawn, stops[0] ) < {clearance}", worker)
        roof = event_mesh.Mesh()
        roll_props.BUILDERS["outbuilding"](roof)
        radius = sum(max(math.hypot(x, y) for x, y, _ in mesh)
                     for mesh in (roof.vertices, vertices("nb_m_worker")))
        self.assertGreater(clearance, radius)
        sites = [xyz(p) for p in re.findall(r"pads\[\d+\] = \( (.*?) \);", city)]
        ground = fields.split("function nb_b_ground_pad(", 1)[1].split("\n}", 1)[0]
        for idx, pt in re.findall(r"index == (\d+) \)\s*point \+= \( (.*?) \);", ground):
            sites[int(idx)] = tuple(map(sum, zip(sites[int(idx)], xyz(pt))))
        for idx, pt in re.findall(r"sites\[(\d+)\] = \( (.*?) \);", machines):
            sites[int(idx)] = xyz(pt)
        self.assertEqual(len(sites), 12)
        # A shed present at activation can only block one starting site.
        for point in sites:
            start = stops[int(math.dist(point, stops[0]) < clearance)]
            self.assertGreater(math.dist(start, point), radius)
        for a, b in zip(stops, stops[1:] + stops[:1]):
            delta = tuple(y-x for x, y in zip(a, b))
            free = set()
            for i, point in enumerate(sites):
                dot = sum((v-u)*d for v, u, d in zip(point, a, delta))
                frac = max(0, min(1, dot / math.dist(a, b)**2))
                closest = tuple(x+frac*d for x, d in zip(a, delta))
                if math.dist(point, closest) >= clearance:
                    free.add(i)
            # Even with B06 mines and M25 spectators, two safe sites
            # remain. B13 may exclude its previous site and still move.
            self.assertGreaterEqual(len(free & {4, 7, 10}), 2)

    def test_crowd_and_furniture_avoid_the_persistent_tram_lane(self):
        express = (ROOT / "gameplay/hazard_machines.gsc").read_text("ascii")
        express = express.split("function nb_b_express()", 1)[1].split("\n}", 1)[0]
        rail = xyz(re.search(r'rail = nb_prop\( \( (.*?) \), "nb_track"', express)[1])
        offsets = [float(i) for i in re.findall(r"direction \* (-?\d+), 3", express)]
        self.assertEqual(len(offsets), 2)
        car = event_mesh.Mesh()
        roll_props.BUILDERS["streetcar"](car)
        ends = [placed_bounds(car.vertices, (rail[0], rail[1]+dy, rail[2]+3), yaw)
                for dy, yaw in product(offsets, (-90, 90))]
        sweep = (*map(min, zip(*(b[:3] for b in ends))), *map(max, zip(*(b[3:] for b in ends))))
        instances = re.findall(r'\( ([\d., -]+) \), "(nb_m_\w+)", (\d+) \);', SCRIPT)
        self.assertIn("nb_m_treadmill", {model for _, model, _ in instances})
        self.assertIn("nb_m_rug", {model for _, model, _ in instances})
        for position, model, yaw in instances:
            p = placed_bounds(vertices(model), xyz(position), int(yaw))
            self.assertFalse(intersects(p, (*sweep[:2], 0, *sweep[3:])), model)
        crowd = body("nb_m_show")
        audience = re.findall(r"nb_m_group\( \( (.*?) \), (\d+) \);", crowd)
        # A triple draw can include the bomb, the cab and the crowd at once.
        # Exclude only the two positions replaced on those specific draws.
        swaps = re.findall(r'if \( nb_active\( "(B\d+)" \).*?\n\s*nb_m_group\( \( (.*?) \), \d+ \);'
                           r'\s*else\s*nb_m_group\( \( (.*?) \), \d+ \);', crowd)
        self.assertEqual({key for key, _, _ in swaps}, {"B05", "B08"})
        self.assertEqual(len(audience)-len(swaps), 15)
        replaced = {key: old for key, new, old in swaps}
        self.assertIn("Distance( spot, level.nb_b_spawn ) < 47", body("nb_m_group"))
        cab = (ROOT / "gameplay/hazards.gsc").read_text("ascii").split("function nb_b_ambush()", 1)[1]
        lane = [xyz(row) for row in re.findall(r"(?:start|stop) = \( (.*?) \);", cab.split("\n}", 1)[0])]
        self.assertEqual(len(lane), 2)
        fields = (ROOT / "gameplay/hazard_fields.gsc").read_text("ascii")
        canister = xyz(re.search(r'bomb = nb_prop\( \( (.*?) \), "nb_bomb"', fields)[1])
        conflicts = []
        for key, name, points in (("B05", "cab", lane), ("B05", "cab_flash", lane),
                                  ("B08", "bomb", [canister])):
            prop = event_mesh.Mesh()
            roll_props.BUILDERS[name](prop)
            placed = [placed_bounds(prop.vertices, p, 180 if key == "B05" else 0) for p in points]
            box = (*map(min, zip(*(p[:3] for p in placed))), *map(max, zip(*(p[3:] for p in placed))))
            conflicts.append((key, box))
        fans = re.findall(r'nb_m_spectator\( spot, yaw, "(nb_m_\w+)", phase(?: \+ ([.\d]+))?',
                          body("nb_m_group"))
        self.assertCountEqual([name for name, _ in fans], ("nb_m_crowd", "nb_m_waver", "nb_m_fan"))
        self.assertEqual(len({float(delay or 0) for _, delay in fans}), 3)
        self.assertIn("fan = nb_prop( spot, model )", body("nb_m_spectator"))
        self.assertIn("wait( phase );", body("nb_m_dance"))
        self.assertIn("RandomInt( 7 ) - 3", body("nb_m_dance"))
        combined = [v for name, _ in fans for v in vertices(name)]
        previous = (-32.66, -9.78, .05, 32.26, 20.19, 84.16)
        bounds = placed_bounds(combined, (0, 0, 0), 0)
        for i in range(3):
            self.assertGreaterEqual(bounds[i], previous[i])
            self.assertLessEqual(bounds[i+3], previous[i+3])
        for position, yaw in audience:
            for turn in (-3, 0, 3):
                p = placed_bounds(combined, xyz(position), int(yaw)+turn)
                raised = (*p[:5], p[5] + 8.3)
                self.assertFalse(intersects(raised, sweep), position)
                for key, obstacle in conflicts:
                    if position != replaced[key]:
                        self.assertFalse(intersects(raised, obstacle), (key, position))
                for b in self.routes.boxes:
                    self.assertFalse(intersects(raised, b), f"crowd at {position} hits {b}")

    def test_three_party_balloons_stay_distinct_from_the_lounge_approach(self):
        # Find the wide equators in the actual lathed mesh. Project the
        # silhouettes from the floor in front of the coffee table. The rear
        # balloon used to disappear behind the red one from this angle.
        groups = re.findall(r"nb_m_bouquet\( \( (.*?) \), (\d+) \);", body("nb_m_party"))
        self.assertEqual(len(groups), 8)
        rings = defaultdict(list)
        for x, y, z in vertices("nb_m_balloons"):
            rings[z].append((x, y))
        centers = []
        for z, ring in rings.items():
            if len(ring) < 24:
                continue
            x, y = (sum(q) / len(q) for q in zip(*ring))
            radius = max(math.hypot(a-x, b-y) for a, b in ring)
            if radius > 10:
                centers.append((x, y, z, radius))
        self.assertEqual(len(centers), 3)
        eye = (-228, -196, 58)
        base = xyz(groups[0][0])
        movement = body("nb_m_float")
        shift = xyz(re.search(r"anchor \+ \( (.*?) \)", movement)[1])
        turn = int(re.search(r"RotateYaw\( (\d+),", movement)[1])
        for i in range(9):
            a = math.radians(int(groups[0][1]) + i * turn / 8)
            c, s = math.cos(a), math.sin(a)
            x, y, z = (b + d*i/8 - e for b, d, e in zip(base, shift, eye))
            projected = []
            for u, v, h, r in centers:
                ray = (x + u*c - v*s, y + u*s + v*c, z + h)
                distance = math.hypot(*ray)
                projected.append((tuple(j/distance for j in ray), math.asin(r/distance)))
            for (p, first), (q, second) in combinations(projected, 2):
                separation = math.acos(event_mesh._dot(p, q))
                self.assertGreater(separation, first + second)

    def test_rain_wraps_exactly_in_the_uncovered_courtyard(self):
        rain = body("nb_m_rainfall")
        height = int(re.search(r"top - \( 0, 0, (\d+) \)", rain)[1])
        streams = [xyz(x) for x in re.findall(r"top = \( (.*?) \);", rain)]
        self.assertEqual(len(streams), 2)
        lanes = Counter((x, y, round(z * 1000000) % (height * 1000000)) for x, y, z in vertices("nb_m_rain"))
        self.assertEqual(set(lanes.values()), {6})
        for sx, sy, _ in streams:
            for x, y, _ in lanes:
                mx, my = sx + x, sy + y
                south = -65.25 < mx < 189 and -97.5 < my < 169.5
                north = -293.625 < mx < 99 and 331.5 < my < 427.5
                self.assertTrue(south or north, f"covered rain position {(mx, my)}")

    def test_moving_gates_follow_the_bought_door_planes(self):
        markers = self.routes.data["doors"]
        by_flag = {"nb_open_" + stage_markers.LINKS[d["from"], d["to"]]: d["bounds"] for d in markers}
        rows = re.findall(r'nb_m_gate\( level.nb_epoch, \( (.*?) \), (\d+), "(.*?)" \)', SCRIPT)
        self.assertEqual(len(rows), 4)
        gate = body("nb_m_gate")
        sizes = re.findall(r'model = "(nb_m_gate\w*)";\s*reach = (\d+);', gate)
        self.assertEqual([name for name, _ in sizes], ["nb_m_gate", "nb_m_gate_short"])
        self.assertIn('if ( purchase == "nb_open_unit_2b" )', gate)
        grates = {name: [x for x, _, _ in vertices(name)] for name, _ in sizes}
        rise = int(re.search(r"raised = point \+ \( 0, 0, (\d+) \)", gate)[1])
        for model, _ in sizes:
            heights = [z for _, _, z in vertices(model)]
            self.assertGreaterEqual(min(heights), 42)
            self.assertLess(min(heights), 58)
            self.assertLess(max(heights) + rise, 192, "lower shutters must not poke through upstairs")
        self.assertIn("grate thread nb_m_raise( raised )", gate)
        self.assertIn('level waittill( "nb_round_over" );', body("nb_m_raise"))
        self.assertIn("self Delete();", body("nb_m_raise"))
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
