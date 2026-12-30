"""Conservative offline walkability checks, independent of the BO3 navmesh."""

from __future__ import annotations

import math
from collections import defaultdict
from itertools import product

if __package__:
    from . import build, points, stage_markers
else:
    import points
    import stage_markers

    import build

# Sample on a regular world grid with an axis-aligned standing player hull.
# Include both floors in a column and allow small rises at stair edges.
GRID = 4
RADIUS = 16
HEIGHT = 72
STEP = 12
# Leave conservative proxy footprints for the local stock interactables.
FOOTPRINTS = {
    "quick_revive": (54, 42, 96),
    "juggernog": (54, 42, 96),
    "double_tap": (54, 42, 96),
    "speed_cola": (54, 42, 96),
    "box": (106, 42, 58),
    "pap": (106, 56, 98),
    "power": (36, 14, 86),
}


def proxy(role, loc):
    width, depth, height = FOOTPRINTS[role]
    x, y, z = loc["origin"]
    if loc["yaw"] % 180 == 0:
        width, depth = depth, width
    return (x - width / 2, y - depth / 2, z, x + width / 2, y + depth / 2, z + height)


def intersects(p, b, radius=RADIUS):
    x, y, z = p
    a, d, c, u, v, h = b
    return (
        x + radius > a and x - radius < u and y + radius > d and y - radius < v and z + HEIGHT > c and z < h
    )


def contains(p, b):
    return all(b[i] <= coord <= b[i + 3] for i, coord in enumerate(p))


def _grid(low, high):
    return range((math.floor(low / GRID) + 1) * GRID, math.ceil(high / GRID) * GRID, GRID)


def columns(boxes, radius):
    # The sampling window covers the whole occupied block and an outside ring.
    touched = defaultdict(list)
    for a, b, z, u, v, h in boxes:
        if h < -65 or z > 355:
            continue
        xs = _grid(max(a - radius, -721), min(u + radius, 905))
        ys = _grid(max(b - radius, -842), min(v + radius, 681))
        for x, y in product(xs, ys):
            touched[x, y].append((z, h))
    result = {}
    for xy, spans in touched.items():
        floors = set()
        for _, top in spans:
            if -65 <= top <= 348 and not any(low < top + HEIGHT and high > top for low, high in spans):
                floors.add(top)
        if floors:
            result[xy] = floors
    return result


class Routes:
    """Compress connected floor samples into regions split at gate footprints."""

    def __init__(self, scene, data, radius=RADIUS, step=STEP):
        self.data = data
        self.passages = scene.passages
        self.radius = radius
        self.boxes = [s.bounds for s in scene.solids]
        self.objects = stage_markers.placements(data)
        self.boxes.extend(proxy(role, loc) for role, loc in self.objects.items() if role in FOOTPRINTS)
        self.doors = data["doors"]
        self.all_open = (1 << len(self.doors)) - 1
        floor = columns(self.boxes, radius)
        self.mask = {}
        for (x, y), heights in floor.items():
            for z in heights:
                cell = (x, y, z)
                self.mask[cell] = sum(
                    1 << i for i, d in enumerate(self.doors) if intersects(cell, d["bounds"], radius)
                )
        self.region = {}
        self.access = []
        self.neighbors = defaultdict(set)
        for point, flags in self.mask.items():
            if point in self.region:
                continue
            region = len(self.access)
            self.access.append(flags)
            self.region[point] = region
            todo = [point]
            while todo:
                x, y, z = todo.pop()
                for col in ((x + GRID, y), (x - GRID, y), (x, y + GRID), (x, y - GRID)):
                    for high in floor.get(col, ()):
                        if abs(z - high) > step:
                            continue
                        other = (*col, high)
                        if other in self.region:
                            dest = self.region[other]
                            if dest != region:
                                self.neighbors[region].add(dest)
                                self.neighbors[dest].add(region)
                        elif self.mask[other] == flags:
                            self.region[other] = region
                            todo.append(other)
        self.start = self.near(data["starts"][0]["origin"])
        if self.start is None or self.access[self.start]:
            raise ValueError("First player start is blocked")

    def near(self, point, tolerance=GRID):
        x, y, z = point
        closest = None
        best = math.inf
        for xx in _grid(x - tolerance - 0.01, x + tolerance + 0.01):
            for yy in _grid(y - tolerance - 0.01, y + tolerance + 0.01):
                for zz in range(round(z) - 6, round(z) + 4):
                    loc = (xx, yy, zz)
                    if loc in self.region:
                        dist = math.dist(point, loc)
                        if dist < best:
                            closest = self.region[loc]
                            best = dist
        return closest

    def reachable(self, opened):
        seen = {self.start}
        todo = [self.start]
        while todo:
            for node in self.neighbors[todo.pop()]:
                if node not in seen and self.access[node] & ~opened == 0:
                    seen.add(node)
                    todo.append(node)
        return seen

    def expected(self, opened):
        zones = {"start_zone"}
        changed = True
        while changed:
            changed = False
            for i, d in enumerate(self.doors):
                pair = {d["from"], d["to"]}
                if opened & (1 << i) and pair & zones and pair - zones:
                    zones.update(pair)
                    changed = True
        return zones

    def samples(self, region_ids):
        return (p for p, r in self.region.items() if r in region_ids)

    def crosses(self, opening, cells):
        """Check a short path between the two jambs without circling the room."""
        a, b = opening.start, opening.end
        n = 0 if a[0] == b[0] else 1
        t = 1 - n
        plane = a[n]
        low, high = sorted((a[t], b[t]))
        # Work in normal/tangent coordinates. Keep enough room on either
        # side to sidestep a handle, but never leave the immediate threshold.
        near = {
            (p[n], p[t]) for p in cells
            if abs(p[2] - opening.floor) < 5 and abs(p[n] - plane) <= 29 and low - 8 < p[t] < high + 8
        }
        todo = [p for p in near if p[0] <= plane - 20]
        near.difference_update(todo)
        while todo:
            x, y = todo.pop()
            if x >= plane + 20:
                return True
            for other in ((x + GRID, y), (x - GRID, y), (x, y + GRID), (x, y - GRID)):
                if other in near:
                    near.remove(other)
                    todo.append(other)
        return False

    def diagnose(self):
        problems = []
        spawns = []
        for name, positions in [
            ("start_zone", self.data["starts"]),
            *((z["name"], z["spawns"]) for z in self.data["zones"]),
        ]:
            for marker in positions:
                point = marker["origin"]
                node = self.near(point)
                if node is None or any(intersects(point, b, self.radius) for b in self.boxes):
                    problems.append(f"blocked start or riser in {name} at {point}")
                elif self.access[node]:
                    problems.append(f"start or riser in gate at {point}")
                spawns.append((name, point, node))

        # A mis-sized volume can leak into the next room without a single
        # spawn point crossing the wall. Index every accessible sample once
        # so that testing all combinations is still cheap.
        all_regions = self.reachable(self.all_open)
        all_cells = list(self.samples(all_regions))
        for opening in self.passages:
            if not self.crosses(opening, all_cells):
                problems.append(f"blocked doorway: {opening.label} at {opening.start} to {opening.end}")
        zones_by_region = defaultdict(dict)
        unzoned = []
        for point in all_cells:
            region = self.region[point]
            found = False
            for zone in self.data["zones"]:
                if any(contains(point, b) for b in zone["bounds"]):
                    zones_by_region[region].setdefault(zone["name"], point)
                    found = True
            if not found:
                unzoned.append(point)
        if unzoned:
            problems.append(f"{len(unzoned)} accessible samples outside all zones, e.g. {unzoned[:4]}")

        errors = set()
        for opened in range(self.all_open + 1):
            want = self.expected(opened)
            have = self.reachable(opened)
            for region in have:
                for zone, point in zones_by_region[region].items():
                    if zone not in want and (zone, region) not in errors:
                        problems.append(f"zone bypass: {zone} at {point} with gate mask {opened:#x}")
                        errors.add((zone, region))
            for name, point, node in spawns:
                if (node in have) != (name in want):
                    problem = (name, tuple(point), "bypass" if node in have else "unreachable")
                    if problem not in errors:
                        problems.append(f"{problem[2]}: {name} {point} with gate mask {opened:#x}")
                        errors.add(problem)

        for role, loc in self.objects.items():
            x, y, z = loc["origin"]
            if role.startswith("wallbuy"):
                z -= 52
            theta = math.radians(loc["yaw"])
            offset = FOOTPRINTS.get(role, (0, 0, 0))[1] / 2 + 23
            front = [x + math.cos(theta) * offset, y + math.sin(theta) * offset, z]
            if self.near(front, 12) not in all_regions:
                problems.append(f"blocked customer position at {role}: {front}")

        for i, d in enumerate(self.doors):
            try:
                sides = stage_markers.door_sides(d)
            except ValueError as error:
                # Retain any route leaks found above even on a malformed gate.
                problems.append(str(error))
                continue
            if not all(
                any(contains(p, side) and not self.mask[p] & (1 << i) for p in all_cells)
                for side in sides
            ):
                problems.append(f"gate {d['to']} cannot be used from both sides")
        paid = self.all_open ^ next(1 << i for i, d in enumerate(self.doors) if d["cost"] == 0)
        before_return = self.reachable(paid)
        for item in self.data["quest"]:
            if not any(contains(p, item["trigger"]) for p in self.samples(before_return)):
                problems.append(f"{item['label']} cannot be used before opening the return")

        return problems


def main():
    routes = Routes(build.build_level(), points.gameplay())
    issues = routes.diagnose()
    for message in issues:
        print(message)
    print(f"{routes.all_open + 1} gate states, {len(routes.region):,} floor samples, {len(issues)} problems.")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
