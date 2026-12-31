"""Geometry and movement contracts for the adverse event props.

These checks use the generated room solids, closed doors and a few visible
overhangs. They do not simulate the native renderer or the GSC scheduler.
"""

from functools import lru_cache
import math
from pathlib import Path
import re
import struct
import unittest

from tools import (art_assets, build, check_routes, event_mesh, hazard_props, malik, mixed_props,
                   points, roll_props, rolls)


ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "gameplay"
SCRIPT = "\n".join((GAME / (name + ".gsc")).read_text("ascii")
                   for name in ("hazards", "hazard_machines", "hazard_fields"))
CITY = (GAME / "hazard_events.gsc").read_text("ascii")
SLOTS = (GAME / "interactions.gsc").read_text("ascii")
MIXED = (GAME / "mixed.gsc").read_text("ascii")
VECTOR = r"\( ([-.\d]+), ([-.\d]+), ([-.\d]+) \)"


def body(name):
    return SCRIPT.split("function nb_b_" + name + "(", 1)[1].split("\n}", 1)[0]


def origins(pattern, script):
    return [tuple(map(float, row)) for row in re.findall(pattern + VECTOR, script)]


@lru_cache(maxsize=None)
def mesh(key):
    obj = event_mesh.Mesh()
    roll_props.BUILDERS[key](obj)
    return obj


@lru_cache(maxsize=None)
def mixed_mesh(key):
    obj = event_mesh.Mesh()
    next(draw for name, draw, *_ in mixed_props.BUILDERS if name == key)(obj)
    return obj


@lru_cache(maxsize=1)
def station_models():
    collector = event_mesh.Mesh()
    next(draw for name, draw, *_ in hazard_props.BUILDERS if name == "collector")(collector)
    models = {k: mesh(k) for k in ("pantry", "cooler", "dial", "token_red")}
    models.update({"m_" + k: mixed_mesh(k) for k in ("case", "duel", "crystal")})
    models["c_collector"] = collector
    return models


def case_lid_poses(spot, yaw):
    hinge = re.search(r"hinge = locker.origin \+ rear \* ([.\d]+) \+ \( 0, 0, ([.\d]+) \)", MIXED)
    y0, z0 = map(float, hinge.groups())
    cycle = MIXED.split("function nb_m_open_case()", 1)[1]
    opening = int(re.search(r"self RotateRoll\( (-\d+),", cycle)[1])
    for degrees in range(opening, 1, 2):
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        rolled = ((x, y0 + y*c - z*s, z0 + y*s + z*c) for x, y, z in mixed_mesh("lid").vertices)
        yield degrees, list(placed(rolled, spot, yaw))


def ground_pads():
    pads = origins(r"pads\[\d+\] = ", CITY)
    for idx, *offset in re.findall(r"index == (\d+) \)\s+point \+= " + VECTOR, body("ground_pad")):
        i = int(idx)
        pads[i] = tuple(a+float(b) for a, b in zip(pads[i], offset))
    return pads


def shed_sites():
    sites = ground_pads()
    for i, x, y, z in re.findall(r"sites\[(\d+)\] = " + VECTOR, body("shed_sites")):
        sites[int(i)] = tuple(map(float, (x, y, z)))
    return sites


def placed(vertices, position=(0, 0, 0), yaw=0):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    dx, dy, dz = position
    for x, y, z in vertices:
        yield x*c - y*s + dx, x*s + y*c + dy, z + dz


def bounds(vertices):
    axes = tuple(zip(*vertices))
    return tuple(f(values) for f in (min, max) for values in axes)


def overlaps(a, b):
    return all(a[i] < b[i+3] and a[i+3] > b[i] for i in range(3))


def entry_fraction(start, end, obstacle):
    # Clip the segment to successive slabs of the solid.
    enter, leave = 0, 1
    for axis in range(3):
        step = end[axis] - start[axis]
        if abs(step) < 1e-8:
            if not obstacle[axis] < start[axis] < obstacle[axis+3]:
                return 1
        else:
            a, b = sorted((obstacle[j] - start[axis])/step for j in (axis, axis+3))
            enter, leave = max(enter, a), min(leave, b)
            if enter >= leave:
                return 1
    return enter


def blocked(start, end, obstacle):
    return entry_fraction(start, end, obstacle) < 1


class HazardGeometry(unittest.TestCase):
    def test_no_duplicate_faces_or_degenerate_native_triangles(self):
        # The native converter dropped the original long rail bevels. Check
        # the minimum altitude / longest edge after float32 conversion.
        for key in roll_props.BUILDERS:
            with self.subTest(key=key):
                obj = mesh(key)
                vertices = [struct.unpack("<3f", struct.pack("<3f", *p)) for p in obj.vertices]
                seen = set()
                for row in obj.faces:
                    a, b, c = [vertices[int(ref.split("/")[0])-1] for ref in row]
                    # A thin leaf may carry a different color on the back.
                    face = min((a, b, c), (b, c, a), (c, a, b))
                    self.assertNotIn(face, seen)
                    seen.add(face)
                    x, y, z = (j-i for i, j in zip(a, b))
                    u, v, w = (j-i for i, j in zip(a, c))
                    area2 = math.hypot(y*w-z*v, z*u-x*w, x*v-y*u)
                    longest = max(math.dist(a, b), math.dist(b, c), math.dist(a, c))
                    self.assertGreater(area2, .0007*longest**2, row)

    def test_weather_and_shards_have_soft_alpha_and_no_opaque_shadows(self):
        effects = {"nb_breach", "nb_breach_fall", "nb_twister", "nb_flakes", "nb_cab_flash"}
        self.assertLessEqual(effects, art_assets.NO_SHADOW)
        seen = set()
        for name, obj, image, spec in roll_props.assets():
            if not spec.get("sheer"):
                continue
            self.assertNotIn("emission", spec)
            art_assets._check_tiff(name, image, alpha=True)
            size, = struct.unpack_from("<I", image, 18)
            opacity = image[-4*size*size+3::4]
            self.assertGreater(len(set(opacity)), 60)
            if "breach" not in name:
                self.assertEqual(opacity[0], 0)
            paint = name + "_paint"
            _, slots, count = art_assets.xmodel(obj, name, {paint})
            self.assertEqual(list(slots), [paint])
            self.assertGreater(count, 0)
            seen.add(name)
        self.assertEqual(seen, effects)

    def test_mine_blink_changes_only_finish(self):
        on, off = mesh("mine_on"), mesh("mine_off")
        self.assertEqual(on.vertices, off.vertices)
        self.assertEqual(on.normals, off.normals)
        self.assertNotEqual(on.coords, off.coords)
        for a, b in zip(on.faces, off.faces, strict=True):
            self.assertEqual([v.split("/")[0] for v in a], [v.split("/")[0] for v in b])
        mine = body("mine")
        self.assertLess(mine.index("lit != bright"), mine.index("elapsed < 1750"))
        self.assertLess(mine.index("elapsed < 1750"), mine.index("nb_hurt("))
        self.assertIn("mine NotSolid()", mine)

    def test_supply_rows_and_physical_dial_share_the_full_range(self):
        for key, model in (("B02F", "pantry"), ("B02W", "cooler"),
                           ("B11", "dial"), ("B14", "token_red")):
            self.assertRegex(SCRIPT, rf'nb_station\( "{key}", "[^"]+", undefined, "nb_{model}" \)')
        self.assertEqual(re.findall(r'nb_b_meter\( (\d), "([ A-Z]+)"', SCRIPT),
                         [("0", "FOOD"), ("1", "WATER"), ("2", "TEMP C")])
        climate = body("climate")
        self.assertIn("dial.angles[1] - 90", climate)
        self.assertIn("face * 8.87 + ( 0, 0, 35.5 )", climate)
        self.assertIn("4 * ( level.nb_air - shown )", climate)
        self.assertIn("wait 0.5;", climate)
        self.assertIn("tick % 14", climate)
        self.assertIn("Min( 40, level.nb_air + level.nb_trend )", climate)
        self.assertIn("Min( 40, level.nb_air + step )", body("adjust"))
        # The hand rotates inside the brass lip at radius 8.36. All its
        # geometry must remain in front of the face at depth 8.315.
        for x, y, z in mesh("heat_hand").vertices:
            self.assertLess(math.hypot(x, z), 8.36)
            self.assertGreater(8.87 - y, 8.315)


class HazardClearance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = build.build_level()
        paths = check_routes.Routes(cls.scene, points.gameplay())
        cls.solids = list(paths.boxes) + [door["bounds"] for door in points.gameplay()["doors"]]
        cls.floor = [p for p in paths.samples(paths.reachable(0)) if p[2] == 0]

    def furniture_vertices(self, prefixes):
        for model in self.scene.models:
            if not model.asset.startswith(prefixes):
                continue
            path = ROOT / "art" / "models" / (model.asset + ".obj")
            vertices = (tuple(float(v)*model.scale for v in line.split()[1:])
                        for line in path.read_text("ascii").splitlines() if line.startswith("v "))
            for v in placed(vertices, model.origin, model.yaw):
                yield model.asset, v

    def clear(self, box, *, overhang=()):
        self.assertFalse(any(overlaps(box, obstacle) for obstacle in self.solids), box)
        # Some furnishings extend beyond their collision brush. Test their
        # visible geometry too, especially the floor lamp beside the rails.
        if overhang:
            for asset, v in self.furniture_vertices(overhang):
                self.assertFalse(all(box[i] < v[i] < box[i+3] for i in range(3)), (asset, box, v))

    def test_every_station_and_four_shed_orientations(self):
        pads = ground_pads()
        slots = origins(r"spots\[\d+\] = ", SLOTS)
        angles = [int(a) for a in re.findall(r"angles\[\d+\] = (\d+);", SLOTS)]
        self.assertEqual((len(pads), len(slots)), (12, 10))
        for spot, yaw in zip(slots, angles, strict=True):
            for key in ("dial", "pantry", "cooler", "terminal", "token_red"):
                position = spot if key != "token_red" else (spot[0], spot[1], spot[2]+24)
                self.clear(bounds(placed(mesh(key).vertices, position, yaw)))
        sites = shed_sites()
        self.assertEqual(len(set(sites)), len(pads))
        works = origins(r"nb_c_works\( ", CITY)
        fixed = slots + origins(r'nb_c_toll\( "\w+", ', CITY)
        fixed += origins(r'nb_m_install\( "\w+", "[^"]+", ', MIXED)
        for index, pad in enumerate(sites):
            self.assertGreater(abs(pad[0]+224), 19.7+15.3)
            self.assertGreater(min(math.dist(pad, spot) for spot in fixed), 38, pad)
            for x, y, _ in works:
                self.assertTrue(abs(pad[0]-x) > 40.05 or abs(pad[1]-y) > 23.9, (pad, x, y))
            if index % 3 == 1:
                # All four reserved sites stay available even with B06 active.
                self.assertGreater(min(math.dist(pad, p) for j, p in enumerate(pads) if j % 3 != 1), 36)
            furniture = {2: ("nb_feeder",), 3: ("nb_bowls",)}.get(index, ())
            for angle in range(0, 360, 90):
                self.clear(bounds(placed(mesh("outbuilding").vertices, pad, angle)), overhang=furniture)
        for position in pads + origins(r"spots\[spots.size\] = ", body("mines")):
            shape = bounds(placed(mesh("mine_on").vertices, position))
            self.clear(shape)
            self.assertFalse(overlaps(shape, (-215, 234.9, .05, 184, 289.1, 47)))

    def test_stations_leave_room_for_malik_at_any_arrival_heading(self):
        # The actor may turn toward a player as it becomes visible. Use
        # both horizontal radii rather than trusting the marker yaw. These
        # are bind-pose envelopes, not a simulation of a running animation.
        lab = max(math.hypot(x, y) for x, y, _ in malik.mesh().positions)
        parts = [m.vertices for m in station_models().values()]
        parts.append(mixed_mesh("orb").vertices)
        parts.extend(verts for _, verts in case_lid_poses((0, 0, 0), 0))
        cabinet = max(math.hypot(x, y) for part in parts for x, y, _ in part)
        arrivals = [spawn["origin"] for zone in points.gameplay()["zones"]
                    for spawn in zone["dog_spawns"]]
        slots = origins(r"spots\[\d+\] = ", SLOTS)
        for spot in slots:
            for point in arrivals:
                if abs(point[2] - spot[2]) < check_routes.HEIGHT:
                    self.assertGreater(math.dist(spot[:2], point[:2]), lab + cabinet + 1, (spot, point))

    def test_lounge_chair_and_treadmill_clearance_with_the_seal(self):
        slots = origins(r"spots\[\d+\] = ", SLOTS)
        angles = [int(a) for a in re.findall(r"angles\[\d+\] = (\d+);", SLOTS)]
        # The lounger upholstery extends beyond its collision proxy.
        upholstery = [v for _, v in self.furniture_vertices(("nb_lounger",))]
        self.assertTrue(upholstery)
        for name, model in station_models().items():
            box = bounds(placed(model.vertices, slots[4], angles[4]))
            self.assertFalse(any(check_routes.contains(p, box) for p in upholstery), name)

        # A seal arriving before a permanent station must not displace a
        # tall machine onto the walk-up side of the running belt.
        station = SLOTS.split("function nb_station(", 1)[1].split("\n}", 1)[0]
        guard = 'if ( ( i == 7 ) != ( key == "B14" ) )'
        self.assertLess(station.index(guard), station.index("level.nb_bins[i].busy = true"))
        self.assertRegex(station, re.escape(guard) + r"\s+continue;")
        x, y, z = origins(r'nb_m_install\( "M15", "[^"]+", ', MIXED)[0]
        permanent = [bounds(placed(m.vertices, spot, yaw))
                     for spot, yaw in zip(slots[:7], angles[:7], strict=True)
                     for m in station_models().values()]
        for step in range(-8, 38):
            feet = (x, y + step, 0)
            self.assertFalse(any(check_routes.intersects(feet, box) for box in permanent), feet)

    def test_full_station_rack_leaves_quick_revive_visible_and_walkable(self):
        # Fill the regular slots in any draw order. The two spare locations
        # must stay unused even with all seven permanent units and the seal.
        installs = re.findall(r'nb_(?:station|m_install)\( "\w+", "[^"]+", undefined, "nb_(\w+)"',
                              SCRIPT + MIXED + CITY)
        cabinets = station_models()
        self.assertCountEqual(installs, cabinets.keys())
        slots = origins(r"spots\[\d+\] = ", SLOTS)
        self.assertEqual(len(slots) - len(installs), 2)

        # A circular envelope also covers the turning seal, lamp and hand.
        # Include the lid's entire swing about its hinge at local y=6.57.
        radius = max(math.hypot(x, y) for m in cabinets.values() for x, y, _ in m.vertices)
        radius = max(radius, max(math.hypot(x, 6.57 + math.hypot(y, z))
                                 for x, y, z in mixed_mesh("lid").vertices))
        occupied = [(x-radius, y-radius, z, x+radius, y+radius, z+check_routes.HEIGHT)
                    for x, y, z in slots[:len(installs)]]
        perk = points.gameplay()["perks"]["quick_revive"]
        self.assertEqual(perk["yaw"], 0)
        front = check_routes.proxy("quick_revive", perk)[3]
        x, y, z = check_routes.customer("quick_revive", perk)
        # Walk up from the east, including off-center approaches. The old
        # arrangement put both Water and Lucky Case inside the player hull.
        walk = [p for p in self.floor if x-8 <= p[0] <= x+38 and abs(p[1]-y) <= 24]
        self.assertTrue(walk)
        for point in [(x, y, z), *walk]:
            self.assertFalse(any(check_routes.intersects(point, box) for box in occupied), point)
        for dx, dy in ((0, 0), (55, -20), (55, 0), (55, 20)):
            eye = (x+dx, y+dy, z+56)
            for offset in range(-20, 21, 10):
                for height in range(24, 57, 8):
                    target = (front, y+offset, z+height)
                    self.assertFalse(any(blocked(eye, target, box) for box in occupied), (eye, target))

    def test_ficus_clears_the_lucky_case_and_its_opening_lid(self):
        # The bedroom plant reaches past its pot into the case's old hinge.
        leaves = [v for _, v in self.furniture_vertices(("nb_ficus",))]
        self.assertTrue(leaves)
        slots = origins(r"spots\[\d+\] = ", SLOTS)
        angles = [int(a) for a in re.findall(r"angles\[\d+\] = (\d+);", SLOTS)]
        lid = mixed_mesh("lid")
        faces = [tuple(int(v.split("/")[0])-1 for v in face) for face in lid.faces]
        for spot, yaw in zip(slots, angles, strict=True):
            near = [p for p in leaves if math.dist(p[:2], spot[:2]) < 24]
            if not near:
                continue
            base = bounds(placed(mixed_mesh("case").vertices, spot, yaw))
            self.assertFalse(any(check_routes.contains(p, base) for p in near), spot)
            for degrees, world in case_lid_poses(spot, yaw):
                extent = bounds(world)
                # Check individual faces. A box around a tilted lid also
                # contains empty space above the low end of the panel.
                for p in near:
                    if check_routes.contains(p, extent):
                        self.assertFalse(any(check_routes.contains(p, bounds(world[i] for i in face))
                                             for face in faces), (spot, degrees, p))

    def test_alcove_cabinets_are_clear_and_readable_past_three_reels(self):
        spot = origins(r"spots\[\d+\] = ", SLOTS)[2]
        yaw = int(re.search(r"angles\[2\] = (\d+);", SLOTS)[1])
        x, y, z = spot
        position, = origins(r'nb_m_install\( "M04", "[^"]+", ', MIXED)
        angle = int(re.search(r'"nb_m_slot", (\d+) \);', MIXED)[1])
        reels = bounds(placed(mixed_mesh("slot").vertices, position, angle))
        sink = bounds(v for _, v in self.furniture_vertices(("nb_basin",))
                      if math.dist(v, position) < 100)
        obstacles = [reels, sink] + [b for b in self.solids if overlaps(
            (x-100, y-100, z, x+100, y+100, z+80), b)]

        # The basin overhangs its proxy. Use the visible mesh, the complete
        # opening arc of Lucky Case and the swept radius of the spinning seal.
        shapes = {k: bounds(placed(m.vertices, spot, yaw)) for k, m in station_models().items()}
        radius = max(math.hypot(a, b) for a, b, _ in mesh("token_red").vertices)
        low, high = shapes["token_red"][2::3]
        shapes["token_red"] = (x-radius, y-radius, low+24, x+radius, y+radius, high+24)
        shapes["orb"] = bounds(placed(mixed_mesh("orb").vertices, (x, y, z+42.4), yaw))
        shapes["lid"] = bounds(p for _, pose in case_lid_poses(spot, yaw) for p in pose)
        for name, shape in shapes.items():
            self.assertFalse(any(overlaps(shape, b) for b in obstacles), (name, shape))

        # At the alcove entrance, looking directly at any control should
        # release even the sticky prompt of the neighboring slot machine.
        controls = [(0, -5, 24), (0, -7, 27), (0, -8.87, 31), (0, 0, 24), (0, 0, 38)]
        panel = [(a, -10, h) for a in range(-12, 13, 4) for h in range(12, 49, 6)]
        threshold = float(re.search(r"best = (0\.\d+);", SLOTS)[1])
        sticky = float(re.search(r"dot \+= (0\.\d+);", SLOTS)[1])
        for foot in ((-380, -316, 0), (-376, -316, 0)):
            self.assertIn(foot, self.floor)
            a = math.radians(yaw)
            ahead = (foot[0]-x)*math.sin(a) - (foot[1]-y)*math.cos(a)
            self.assertGreater(ahead, math.cos(math.radians(35))*math.dist(foot, spot))
            eye = (*foot[:2], 56)
            for target in placed(controls + panel, spot, yaw):
                self.assertFalse(any(blocked(eye, target, b) for b in obstacles), (eye, target))
            for target in placed(controls, spot, yaw):
                self.assertLess(math.dist(eye, target), 90)
                dot = sum((a-b)*(c-b) for a, b, c in zip(position, eye, target))
                dot /= math.dist(eye, position) * math.dist(eye, target)
                self.assertLess(dot + sticky, threshold, (eye, target))

    def test_supply_and_dial_focus_remain_visible_from_the_room(self):
        slots = origins(r"spots\[\d+\] = ", SLOTS)
        angles = [int(a) for a in re.findall(r"angles\[\d+\] = (\d+);", SLOTS)]
        controls = [(0, -5, 24), (0, -7, 27), (0, -8.87, 31)]
        for (x, y, z), yaw in zip(slots, angles, strict=True):
            obstacles = [b for b in self.solids if overlaps((x-100, y-100, 1, x+100, y+100, 70), b)]
            front = math.sin(math.radians(yaw)), -math.cos(math.radians(yaw))
            eyes = []
            for a, b, _ in self.floor:
                ahead = (a-x)*front[0] + (b-y)*front[1]
                if 28 <= ahead <= 80 and math.hypot(a-x, b-y) <= math.sqrt(2)*ahead:
                    eyes.append((a, b, 56))
            for target in placed(controls, (x, y, z), yaw):
                visible = sum(math.dist(eye, target) < 89 and not any(
                    blocked(eye, target, b) for b in obstacles) for eye in eyes)
                self.assertGreater(visible, 30, ((x, y, z), yaw, target))

    def test_taxi_clears_all_closed_doors_and_rolls_both_ways(self):
        ambush = body("ambush")
        start, stop = origins(r"(?:start|stop) = ", ambush)
        self.assertEqual(start[1:], stop[1:])
        self.assertIn("offset = ( -39 + i * 78, 0, 10.68 )", ambush)
        for key in ("cab", "cab_flash"):
            points_at_ends = [p for point in (start, stop) for p in placed(mesh(key).vertices, point, 180)]
            self.clear(bounds(points_at_ends))
        axle = mesh("cab_axle").vertices
        radius = max(math.hypot(x, z) for x, y, z in axle)
        self.assertAlmostEqual(radius, 10.68, places=4)
        roll = math.degrees(math.dist(start, stop)/radius)
        angles = re.findall(r"nb_b_drive\( axles, \w+, ([-.\d]+),", ambush)
        self.assertEqual(len(angles), 2)
        for degrees, wanted in zip(angles, (roll, -roll)):
            self.assertAlmostEqual(float(degrees), wanted, places=2)
        self.assertEqual(body("drive").count("duration, accel, decel );"), 3)
        self.assertIn("axle RotatePitch(", body("drive"))
        self.assertEqual(ambush.count("nb_b_flash("), 1)
        self.assertIn("i < 12", ambush)

    def test_tram_and_track_share_a_running_face_in_both_directions(self):
        express = body("express")
        rail, = origins(r"rail = nb_prop\( ", express)
        self.assertIn("direction * -156, 3", express)
        self.assertIn("direction * 156, 3", express)
        self.assertIn("epoch != level.nb_epoch", express)
        self.assertIn("direction *= -1", express)
        track = bounds(placed(mesh("track").vertices, rail, 90))
        self.clear(track)
        for direction in (-1, 1):
            swept = []
            for offset in (-156, 156):
                position = (rail[0], rail[1]+offset, rail[2]+3)
                swept.extend(placed(mesh("streetcar").vertices, position, direction*90))
            envelope = bounds(swept)
            self.clear(envelope, overhang=("nb_standing_lamp", "nb_glass_table"))
            self.assertAlmostEqual(envelope[2], track[5])
            self.assertGreater(envelope[1], track[1])
            self.assertLess(envelope[4], track[4])

    def test_tram_lifts_clear_both_closed_gates_and_hide_below_an_opaque_floor(self):
        express = body("express")
        rail, = origins(r"rail = nb_prop\( ", express)
        offsets = origins(r"(?:depart|arrive) = nb_prop\( rail.origin \+ ", express)
        self.assertEqual(offsets, [(0, -156, -72), (0, 156, 0)])
        track = mesh("track")
        tray = mesh("tram_lift")
        fixed = list(track.vertices)
        car = bounds(mesh("streetcar").vertices)
        self.assertLess(car[5]+3-72, -3)
        self.assertAlmostEqual(bounds(tray.vertices)[5], 3)
        # Measure the actual expansion joint at the sides. The top bevel
        # widens its visible opening by .13 on each rail.
        head = max(abs(x) for x, y, z in fixed if z > 2.6)
        joint = 156-head-max(abs(x) for x, y, z in tray.vertices if z > 2.6)
        self.assertGreater(joint, 0)
        self.assertLess(joint, .08)
        for _, offset, _ in offsets:
            base = (rail[0], rail[1]+offset, rail[2])
            platform = bounds(placed(tray.vertices, base, 90))
            self.clear(platform)
            # The well always sits over a solid slab, never stairs, a
            # window or a playable room underneath the sinking carriage.
            self.assertTrue(any(s[2] < 0 == s[5] and s[0] <= platform[0] and s[1] <= platform[1]
                                and s[3] >= platform[3] and s[4] >= platform[4] for s in self.solids))
            # Everything above the backing plate must clear the ascending
            # car, including the hazard strips, clip heads and end lights.
            cavity = (offset+car[0], car[1], .751, offset+car[3], car[4], car[5]+3)
            for face in track.faces:
                surface = bounds(fixed[int(v.split("/")[0])-1] for v in face)
                self.assertFalse(overlaps(cavity, surface), (offset, surface))
        # The north opening straddles the edge of the permanent woven rug.
        cover = bounds(v for v in fixed if v[0] > 106 and abs(abs(v[1])-19.88) < .001)
        self.assertGreater(cover[3]-cover[0], car[3]-car[0])
        self.assertGreater(cover[4]-cover[1], car[4]-car[1])
        north = bounds(placed([(cover[0], cover[1], cover[5]), (cover[3], cover[4], 3)], rail, 90))
        self.clear(north, overhang=("nb_woolrug",))
        self.assertGreaterEqual(cover[5], .72)

    def test_no_mine_or_temporary_carpet_moves_with_the_lift(self):
        rail, = origins(r"rail = nb_prop\( ", body("express"))
        canister, = origins(r"bomb = nb_prop\( ", body("bomb"))
        fixed = bounds(placed(mesh("track").vertices, rail, 90))
        platforms = [bounds(placed(mesh("tram_lift").vertices, (rail[0], rail[1]+dy, 0), 90))
                     for dy in (-156, 156)]
        replacements = origins(r"point = ", body("mines"))
        self.assertEqual(len(replacements), 2)
        self.assertLess(body("mines").index("point = ("), body("mines").index("safe = true"))
        for spot in replacements:
            x, y, z = spot
            if x == rail[0]:
                self.assertIn("base += ( 0, 0, 1.31 )", body("mine"))
                # Supported by a fixed sleeper, between the running rails.
                self.assertEqual((y-rail[1]) % 20, 0)
                z += 1.31
            mine = bounds(placed(mesh("mine_on").vertices, (x, y, z)))
            self.clear(mine, overhang=("nb_media_plant",))
            # These three cards can be active together. A live casing
            # embedded in Hair Trigger's base is impossible to read.
            self.assertGreater(math.dist(spot, canister), 30)
            if x != rail[0]:
                self.assertFalse(overlaps(mine, fixed))
            self.assertFalse(any(overlaps(mine, deck) for deck in platforms))
        rug = mixed_mesh("rug")
        carpets = re.findall(r'nb_m_scenery\( ' + VECTOR + r', "nb_m_rug", (\d+)', MIXED)
        self.assertGreater(len(carpets), 0)
        for x, y, z, yaw in carpets:
            shape = bounds(placed(rug.vertices, (float(x), float(y), float(z)), int(yaw)))
            self.assertFalse(any(overlaps(shape, deck) for deck in platforms))

    def test_mines_clear_active_mixed_props_and_the_full_robot_route(self):
        script = body("mines")
        self.assertIn('level.nb_maintenance_bot ) || nb_active( "M14" )', script)
        self.assertIn('level.nb_unlocked["M11"] ) || nb_active( "M25" )', script)
        points = ground_pads()
        for index, x, y, z in re.findall(r"spots\[(\d+)\] = " + VECTOR, script):
            points[int(index)] = tuple(map(float, (x, y, z)))
        stops = origins(r"stops\[\d+\] = ", MIXED)
        self.assertEqual(len(stops), 9)
        # Sweep the low chassis along all legs. The upper arms can safely
        # pass overhead, but parking the wheels on the lamp conceals it.
        base = max(math.hypot(x, y) for x, y, z in mixed_mesh("worker").vertices if z < 10)
        casing = max(math.hypot(x, y) for x, y, _ in mesh("mine_on").vertices)
        turf = re.findall(r'nb_m_scenery\( ' + VECTOR + r', "nb_m_rug", (\d+)', MIXED)
        surfaces = [bounds(placed(mixed_mesh("rug").vertices, tuple(map(float, xyz)), int(yaw)))
                    for *xyz, yaw in turf]
        belt, = origins(r'nb_m_install\( "M15", "[^"]+", ', MIXED)
        surfaces.append(bounds(placed(mixed_mesh("treadmill").vertices, belt, 180)))
        for index, point in enumerate(points):
            if index % 3 == 1:
                continue
            mine = bounds(placed(mesh("mine_on").vertices, point))
            nearby = {2: ("nb_standing_lamp",), 3: ("nb_bowls", "nb_office")}.get(index, ())
            self.clear(mine, overhang=nearby)
            self.assertFalse(any(overlaps(mine, surface) for surface in surfaces), point)
            for a, b in zip(stops, stops[1:]+stops[:1]):
                direction = tuple(j-i for i, j in zip(a, b))
                t = sum((x-i)*d for x, i, d in zip(point, a, direction))/math.dist(a, b)**2
                closest = tuple(i+d*max(0, min(1, t)) for i, d in zip(a, direction))
                self.assertGreater(math.dist(point, closest), base+casing, (point, a, b))

    def test_spectators_keep_the_mines_visible_and_the_shed_has_free_sites(self):
        actors = [v for key in ("waver", "crowd", "fan") for v in mixed_mesh(key).vertices]
        groups = re.findall(r'nb_m_group\( ' + VECTOR + r', (\d+) \)', MIXED)
        self.assertGreaterEqual(len(groups), 15)
        # These are the actual show groups including both alternate sites,
        # expanded by the full range of standing sway.
        angles = {int(group[3])+change for group in groups for change in range(-3, 4)}
        turns = {a: bounds(placed(actors, yaw=a)) for a in angles}
        # The broad base of the crouch rail can catch a dancer's toes
        # while the upper rail clears their arms. Check low vertices
        # independently, including every degree of the landing turn.
        stripe = event_mesh.Mesh()
        next(draw for name, draw, *_ in hazard_props.BUILDERS if name == "stripes")(stripe)
        rails = [bounds(placed(stripe.vertices, base)) for base in origins(r"nb_c_works\( ", CITY)]
        self.assertEqual(len(rails), 3)
        feet = [p for p in actors if p[2] < 7]
        shoes = {a: bounds(placed(feet, yaw=a)) for a in angles}
        crowd = []
        for x, y, z, yaw in groups:
            offset = tuple(map(float, (x, y, z)))*2
            for change in range(-3, 4):
                angle = int(yaw)+change
                footprint = tuple(a+b for a, b in zip(shoes[angle], offset))
                self.assertFalse(any(overlaps(footprint, rail) for rail in rails), footprint)
                crowd.append(tuple(a+b for a, b in zip(turns[angle], offset)))
        covered = set()
        for i, site in enumerate(shed_sites()):
            hut = bounds(placed(mesh("outbuilding").vertices, site))
            if any(overlaps(hut, person) for person in crowd):
                covered.add(i)
        self.assertEqual(covered, {0, 1, 8})
        self.assertIn('nb_active( "M25" ) && ( index == 0 || index == 1 || index == 8 )',
                      body("shed_pad"))
        self.assertGreaterEqual(len(set(range(1, 12, 3))-covered), 3)
        pads = ground_pads()
        replacement, = origins(r"spots\[8\] = ", body("mines"))
        pads[8] = replacement
        for i, p in enumerate(pads):
            if i % 3 != 1:
                mine = bounds(placed(mesh("mine_on").vertices, p))
                self.assertFalse(any(overlaps(mine, person) for person in crowd), p)

    def test_twister_warning_aims_at_visible_supported_floor(self):
        funnel = body("funnel")
        self.assertIn("self GetPlayerAngles()", funnel)
        self.assertIn("i < 8", funnel)
        self.assertIn("rays = 4;", funnel)
        self.assertIn('Abs( trial[2] - base[2] ) > 12', funnel)
        travel = float(re.search(r"travel = Min\( ([.\d]+),", funnel)[1])
        radius = float(re.search(r"span = ([.\d]+);", funnel)[1])
        # Regression for the actual courtyard approach where the player
        # used to spawn inside the column and drift into the south wall.
        origin = (-220, 224, 32)
        yaw = math.atan2(277-224, -160+220)
        goal = origin[0]+math.cos(yaw)*travel, origin[1]+math.sin(yaw)*travel, 32
        path = [(origin, goal)] + [(goal, (goal[0]+dx, goal[1]+dy, 32))
                                    for dx, dy in ((radius, 0), (-radius, 0), (0, radius), (0, -radius))]
        for start, end in path:
            self.assertFalse(any(blocked(start, end, solid) for solid in self.solids))
        self.assertTrue(any(blocked(goal, (*goal[:2], -1), solid) for solid in self.solids))
        # The crown spreads out overhead. The shaft must clear a standing
        # player at the warning location, including their collision radius.
        shaft = max(math.hypot(x, y) for x, y, z in mesh("twister").vertices if z <= 72)
        self.assertGreater(travel, shaft + 16)
        self.assertGreater(radius, shaft)

    def storm_target(self, x, y, floor):
        script = body("funnel")
        self.assertIn("heading = i * 45;", script)
        self.assertRegex(script, r"if \( !moving \)\s+\{[^}]+heading = angles\[1\] \+ offset;")
        self.assertIn("rays * clearance + space + 0.01 * travel", script)
        self.assertRegex(script, r"if \( clearance \* span < 20 \)\s+value = clearance;")
        rays = int(re.findall(r"rays = (\d+);", script)[1])
        span = int(re.findall(r"span = (\d+);", script)[1])
        self.assertEqual(rays, 8)
        directions = [(math.cos(t*math.tau/rays), math.sin(t*math.tau/rays)) for t in range(rays)]
        area = (x-200, y-200, floor-24, x+200, y+200, floor+45)
        local = [s for s in self.solids if overlaps(s, area)]

        def clearance(point, u, v, distance):
            end = (point[0]+u*distance, point[1]+v*distance, point[2])
            return min(entry_fraction(point, end, s) for s in local)

        choices = []
        for dx, dy in directions:
            travel = min(70, clearance((x, y, floor+32), dx, dy, 110)*110-32)
            if travel < 27:
                continue
            u, v = x+travel*dx, y+travel*dy
            depth = min(entry_fraction((u, v, floor+22), (u, v, floor-22), s) for s in local)
            z = floor+22-44*depth
            if abs(z-floor) > 12:
                continue
            room = [clearance((u, v, z+32), a, b, span) for a, b in directions]
            nearest = min(room)
            score = nearest if nearest*span < 20 else rays*nearest+sum(room)+.01*travel
            choices.append((score, (u, v, z), nearest*span))
        return max(choices)[1:]

    def test_twister_retargets_away_from_the_jug_corner_even_with_fixed_aim(self):
        # The original retarget chose the player's gaze on every orbit.
        # Facing the northwest corner sent them back into it repeatedly.
        jug = points.gameplay()["perks"]["juggernog"]["origin"]
        for x, y in [(-228, 296), (-228, 272), (-228, 240), (-252, 216), (-212, 292)]:
            best, _ = self.storm_target(x, y, 0)
            self.assertGreater(best[0], x+40)
            self.assertGreater(math.dist(best, jug), math.dist((x, y, 0), jug)+25)

    def test_twister_chooses_wider_interior_orbits_and_handles_tight_spaces(self):
        for origin in ((-320, 44, 192), (172, 384, 0)):
            _, space = self.storm_target(*origin)
            self.assertGreaterEqual(space, 20, origin)
        # Both possible moves in this upstairs recess fall below 20 units.
        # The shorter view has room for the player, the longer has only 9.9.
        _, space = self.storm_target(536, -72, 192)
        self.assertGreater(space, 17)

    def test_breakaway_fragments_clear_the_sill_and_land_inside(self):
        center, = origins(r"glass = nb_prop\( ", SCRIPT)
        self.clear(bounds(placed(mesh("breach").vertices, center, 90)))
        *trader, heading = map(float, re.search(
            r'nb_m_install\( "M12", "[^"]+", ' + VECTOR + r', "nb_m_worker", (\d+)', MIXED).groups())
        # The trader faces diagonally across the room. A separating plane
        # proves that every shard clears the worker, including the hands.
        shoulder = max(y-x for x, y, _ in placed(mixed_mesh("worker").vertices, trader, heading))
        motion = body("shards")
        for row in ("glass", "upper"):
            start, = origins(row + r" = nb_prop\( pane \+ ", motion)
            _, yaw, _ = origins(row + r"\.angles = ", motion)[0]
            *end, duration, ramp = map(float, re.search(
                row + r" MoveTo\( pane \+ " + VECTOR + r", ([.\d]+), ([.\d]+), 0 \)", motion).groups())
            turn, spin = map(float, re.search(row + r" RotateYaw\( ([-.\d]+), ([.\d]+)", motion).groups())
            self.assertEqual(spin, duration)
            for step in range(round(duration*100)+1):
                time = step*.01
                progress = time*time/(2*ramp) if time <= ramp else time-ramp/2
                t = progress/(duration-ramp/2)
                pivot = tuple(c+a+(b-a)*t for c, a, b in zip(center, start, end))
                angle = yaw+turn*time/duration
                chips = list(placed(mesh("breach_fall").vertices, pivot, angle))
                self.clear(bounds(chips))
                self.assertGreater(min(y-x for x, y, _ in chips), shoulder+2)

    def test_warning_canister_matches_shot_silhouette_from_base_to_beacon(self):
        bomb, = origins(r"bomb = nb_prop\( ", body("bomb"))
        model = mesh("bomb")
        self.clear(bounds(placed(model.vertices, bomb)))
        shot = body("shot")
        self.assertIn("BulletTrace( eye, eye + direction", shot)
        self.assertIn('b = trace["position"] - base;', shot)
        self.assertIn("BulletTrace( who GetEye()", body("impacts"))
        self.assertIn("VectorDot( p, p ) <= 1", body("band"))
        profile = [tuple(map(float, row)) for row in re.findall(
            r'nb_b_band\( a, b, ([.\d]+), ([.\d]+), ([.\d]+), ([.\d]+) \)', shot)]
        self.assertTrue(profile)
        self.assertEqual(profile[0][0], 0)
        self.assertEqual(profile[-1][2], max(v[2] for v in model.vertices))
        for prev, curr in zip(profile, profile[1:]):
            self.assertEqual(prev[2], curr[0])
        self.assertTrue(all(lo < hi and min(r0, r1) > 0 for lo, r0, hi, r1 in profile))

        def radius(z):
            return max(r0+(r1-r0)*(z-lo)/(hi-lo) for lo, r0, hi, r1 in profile if lo <= z <= hi)

        # The former overlapping spheres missed the body between centers,
        # counted empty space beside the lamp and missed the tip itself.
        self.assertGreater(radius(16.5), 10.6)
        self.assertLess(radius(48), 4)
        self.assertGreater(radius(51.4), 1)
        # Intersect the actual mesh edges with quarter-unit horizontal
        # sections, then compare both front and diagonal silhouettes.
        vertices = list(model.vertices)
        widths = {}
        for face in model.faces:
            corners = [vertices[int(ref.split("/")[0])-1] for ref in face]
            for i, bottom in enumerate(corners):
                top = corners[i-1]
                for step in range(math.ceil(bottom[2]*4), math.ceil(top[2]*4)):
                    z = step / 4
                    t = (z-bottom[2]) / (top[2]-bottom[2])
                    x, y = (bottom[j]+t*(top[j]-bottom[j]) for j in (0, 1))
                    front, diagonal = widths.get(z, (0, 0))
                    widths[z] = max(front, abs(x)), max(diagonal, abs(x+y)/math.sqrt(2))
        self.assertGreater(len(widths), 200)
        for z, values in widths.items():
            for actual in values:
                self.assertLess(radius(z)-actual, .45, z)
                # Small edge bolts protrude up to 1.11 units.
                self.assertLess(actual-radius(z), 1.12, z)


class HazardMotion(unittest.TestCase):
    def test_seal_countdown_warns_about_damage_until_someone_breaks_it(self):
        timer = body("countdown")
        self.assertIn("16s", next(card.tip for card in rolls.DECK if card.key == "B14"))
        self.assertNotIn("IPrintLnBold", timer)
        self.assertIn('self endon( "nb_finished" )', timer)
        self.assertIn('self waittill( "nb_use", person )', body("break"))
        self.assertIn("self nb_retire()", body("break"))
        self.assertNotIn("nb_retire()", timer)
        events = ["wait 11;", "Damage starts in five seconds", "wait 5;",
                  "while ( true )", "person nb_hurt( 55 )", "wait 0.75;"]
        offsets = [timer.index(item) for item in events]
        self.assertEqual(offsets, sorted(offsets))

    def test_lifts_share_motion_curves_and_never_extend_the_tram_damage_window(self):
        express, rise, lower = map(body, ("express", "rise", "lower"))
        self.assertEqual(express.count('"nb_tram_lift", true'), 2)
        self.assertIn('start - ( 0, 0, 72 ), "nb_streetcar"', express)
        self.assertEqual(rise.count(", 1.35, 0.32, 0.38 );"), 2)
        self.assertEqual(lower.count(", 1.35, 0.38, 0.32 );"), 2)
        self.assertIn("platform MoveTo( low, 0.65", rise)
        self.assertIn("platform MoveTo( dock, 0.65", lower)
        self.assertLess(.65+1.35, 3)
        # A canceled warning returns the tram to the same end. A launch
        # uses the other end and starts the regular cooldown immediately.
        events = ["car thread nb_b_rise( depart, start )", "wait 3;", "epoch != level.nb_epoch",
                  "car nb_b_lower( depart, start )", "continue;", "car MoveTo( finish, 2, 0.35, 0.35 )",
                  "i < 41", "break;", "person nb_hurt( 5000 )", "wait 0.05;",
                  "car thread nb_b_lower( arrive, finish )", "depart = arrive", "arrive = swap",
                  "direction *= -1", "wait( 29 + RandomInt( 19 ) )"]
        offsets = [express.index(item) for item in events]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn("nb_hurt", rise+lower)
        self.assertLess(lower.index('self waittill( "movedone" )'), lower.index("platform MoveTo("))
        self.assertLess(lower.index('platform waittill( "movedone" )'), lower.index("self nb_retire()"))

    def test_pogo_launch_and_wallet_lock_end_at_wave_boundary(self):
        self.assertIn('!IsDefined( person.nb_speed_wave["b1"] )', body("pogo"))
        self.assertIn("ground && !now", body("hop"))
        self.assertIn("GetTime() >= next_jump", body("hop"))
        self.assertEqual(body("hop").count("SetVelocity("), 1)
        self.assertIn("level.nb_income_lock = true", body("broke"))
        self.assertIn("person.score > 0", body("broke"))
        self.assertIn('level endon( "nb_round_over" )', body("broke"))
        end = (GAME / "draw.gsc").read_text("ascii").split("function nb_end_round()", 1)[1]
        self.assertIn("level.nb_income_lock = false", end)
        self.assertIn("person.nb_speed_wave = []", end)
        self.assertIn("level.nb_blind_until - GetTime()", body("dark"))
        self.assertIn("!self nb_m_armored()", body("shade"))

    def test_twister_has_equal_damping_and_impulse_with_two_steps(self):
        script = body("twister")
        self.assertEqual(script.count("storm RotateYaw("), 1)
        self.assertLess(script.index("storm RotateYaw("), script.index("wait 3;"))
        self.assertLess(script.index("wait 3;"), script.index("tick < 360"))
        self.assertIn("host nb_b_funnel()", script)
        self.assertIn("host nb_b_funnel( true )", script)
        self.assertIn("person nb_b_crosswind( delta )", script)
        self.assertIn("VectorNormalize( wind ) * 52", body("crosswind"))
        self.assertIn('edge["fraction"] - 0.32', body("crosswind"))
        # Rotating the crosswind into the pull cannot give a stronger kick.
        inward, scale = map(float, re.search(r"pull = ([.\d]+) - ([.\d]+) \* side", script).groups())
        self.assertAlmostEqual(inward-scale, .84)
        for i in range(21):
            side = i / 20
            self.assertLessEqual(math.hypot(inward-scale*side, side), math.hypot(.84, 1)+1e-7)
        self.assertIn("wait 0.05;", script)
        self.assertIn("tick % 16 == 0", script)
        self.assertIn("if ( grounded )", script)
        drag = float(re.search(r"vel\[0\] \* ([.\d]+)", script)[1])
        fraction = float(re.search(r"strength \) \* ([.\d]+) / dist", script)[1])
        self.assertAlmostEqual(drag*drag, .76, places=5)
        self.assertAlmostEqual((1+drag)*fraction, 1, places=5)

    def test_twister_brakes_only_the_wall_bound_axis(self):
        coast = body("coast")
        self.assertIn("reach = 17 + 0.15 * Abs( speed );", coast)
        self.assertIn("room / 0.15", coast)
        self.assertIn("nb_b_coast( x, ( 1, 0, 0 ) )", body("twister"))
        self.assertIn("nb_b_coast( y, ( 0, 1, 0 ) )", body("twister"))
        self.assertEqual(body("twister").count("nb_b_coast("), 2)
        for speed in (25, 135, 250, 400):
            for distance in (17, 22, 36, 52, 88, 120):
                limited = min(speed, (distance-17)/.15)
                self.assertGreaterEqual(distance-limited*.05, 17)
                if distance >= 17+.15*speed:
                    self.assertEqual(limited, speed)

    def test_snow_and_surge_complete_their_motions(self):
        drift = body("drift")
        self.assertIn('snow waittill( "movedone" );', drift)
        self.assertEqual(drift.count("MoveTo("), 1)
        self.assertNotIn(".origin =", drift)
        self.assertIn(", -150 )", drift)
        self.assertLess(max(z for x, y, z in mesh("flakes").vertices), 150)
        self.assertIn("i < 17", body("flakes"))
        self.assertIn("wait 1.5;", body("flakes"))
        self.assertIn("nb_b_drift( point, 128, 4 )", body("flakes"))
        self.assertIn("level.nb_m_flood", body("surge"))
        self.assertEqual(body("surge").count('waittill( "movedone" )'), 3)

    def test_transient_movers_stop_with_the_wave(self):
        for name in ("pogo", "hop", "ambush", "mine", "flash", "shards", "flakes", "drift", "twister", "surge"):
            self.assertIn('level endon( "nb_round_over" );', body(name), name)
            self.assertIn('level endon( "end_game" );', body(name), name)
        self.assertIn("if ( i == 22 )", body("shed"))
        self.assertIn("shed MoveTo( spot - below", body("shed"))
        self.assertIn("nb_c_clear( point )", body("shed_pad"))
        self.assertIn("nb_active( \"B06\" )", body("shed_pad"))
        self.assertIn("nb_b_travel( point )", body("shed_pad"))
        self.assertIn("level.nb_c_walkers", body("travel"))
        self.assertRegex(body("shed_pad"), r"level\.nb_maintenance_bot nb_b_crosses\( point \) \)\s+continue;")
        self.assertIn("self.nb_destination - self.origin", body("crosses"))


if __name__ == "__main__":
    unittest.main()
