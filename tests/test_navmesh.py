"""Test the ground-mesh validator with small invented polygons and no game files."""

import struct
import unittest
from unittest.mock import patch

from tools import check_navmesh as nav


def integer(value):
    bits = (abs(value) << 1) | (value < 0)
    result = bytearray()
    while bits >= 128:
        result.append((bits & 127) | 128)
        bits >>= 7
    return result + bytes([bits])


def sample(opposite=7):
    # Two adjacent squares connected along a shared edge. These are just
    # the columns consumed by the reader, not a loadable map or tagfile.
    data = bytearray(nav.HEADER)
    data += b"hkaiNavMeshQueryMediator hkaiNavMeshFace hkaiNavMeshEdge vertices oppositeCellIndex"
    data += bytes.fromhex("04 08 08 06 06 04 08 1a ee 05")
    for mask, columns in [
        (0x37, [[0, 4], [-1, -1], [4, 4], [0, 0], [52685, 52685]]),
        (0x1F, [
            [0, 1, 2, 3, 1, 4, 5, 2],
            [1, 2, 3, 0, 4, 5, 2, 1],
            [-1, opposite, -1, -1, -1, -1, -1, 1],
            [-1, 1, -1, -1, -1, -1, -1, 0],
        ]),
    ]:
        data += integer(len(columns[0])) + bytes([mask])
        for column in columns:
            data += integer(4)
            for value in column:
                data += integer(value)
    data += bytes([4] * 8) + integer(6) + integer(4)
    for x, y in ((0, 0), (40, 0), (40, 40), (0, 40), (80, 0), (80, 40)):
        data += struct.pack("<4f", x * 0.0254, y * 0.0254, 0, 0)
    return data


def tile(x, y, z, neighbors):
    poly = [(x, y, z), (x + 40, y, z), (x + 40, y + 40, z), (x, y + 40, z)]
    return poly, list(neighbors)


class Navigation(unittest.TestCase):
    def test_tables_and_reciprocal_links(self):
        mesh = nav.read(sample())
        self.assertEqual(len(mesh), 2)
        self.assertAlmostEqual(mesh[1][0][1][0], 80, places=4)
        self.assertEqual(mesh[0][1], [-1, 1, -1, -1])
        self.assertEqual(nav.reachable(mesh, (20, 20, 4)), {0, 1})
        self.assertEqual(nav.reachable(mesh, (60, 20, 4)), {0, 1})

    def test_refuse_unrecognized_truncated_or_inconsistent_tables(self):
        for raw in (b"", b"test", sample()[:140], sample()[:-20], sample(2), sample(256)):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                nav.read(raw)

    def test_detour_cannot_mask_a_broken_flight(self):
        # Two ends of a stair with a detour through a parallel corridor.
        mesh = [
            tile(0, 0, 0, (-1, -1, 2, -1)),
            tile(40, 0, 10, (-1, -1, 3, -1)),
            tile(0, 40, 0, (0, 3, -1, -1)),
            tile(40, 40, 10, (1, -1, -1, 2)),
        ]
        bottom, top = (20, 20, 0), (60, 20, 10)
        flight = {"test": (bottom, top, (0, 0, 80, 39))}
        data = {"starts": [{"origin": bottom}], "zones": [{"name": "top", "dog_spawns": [{"origin": top}]}]}
        self.assertEqual(nav.reachable(mesh, bottom), set(range(4)))
        with patch.object(nav, "FLIGHTS", flight):
            issues = list(nav.problems(mesh, data))
            self.assertEqual(issues, ["no direct path up the test stairs", "no direct path down the test stairs"])
            mesh[0][1][1], mesh[1][1][3] = 1, 0
            self.assertEqual(list(nav.problems(mesh, data)), [])
            data["zones"][0]["dog_spawns"][0]["origin"] = (60, 20, 192)
            self.assertIn("top outside", next(nav.problems(mesh, data)))

    def test_stacked_floors_do_not_cross_at_the_same_xy(self):
        mesh = [tile(0, 0, h, [-1] * 4) for h in (0, 192)]
        self.assertEqual(nav.reachable(mesh, (20, 20, 4)), {0})
        self.assertEqual(nav.reachable(mesh, (20, 20, 196)), {1})
        self.assertFalse(nav.reachable(mesh, (20, 20, 120)))

    def test_tiny_connection_does_not_count_as_a_stair_route(self):
        mesh = nav.read(sample())
        mesh[0][0][2] = (40, 12, 0)
        self.assertEqual(nav.reachable(mesh, (10, 10, 0), (0, 0, 80, 40)), {0})

    def test_entrance_must_cross_portals_on_the_track_without_a_detour(self):
        mesh = [
            tile(0, 0, 0, (-1, -1, 2, -1)),
            tile(40, 0, 0, (-1, -1, 3, -1)),
            tile(0, 40, 0, (0, 3, -1, -1)),
            tile(40, 40, 0, (1, -1, -1, 2)),
        ]
        data = {"starts": [{"origin": (20, 20, 0)}]}
        lanes = [
            ("blocked", (4, 4, 0, 76, 36, 72)),
            ("clear", (4, 44, 0, 76, 76, 72)),
            ("vertical", (4, 4, 0, 36, 76, 72)),
        ]
        self.assertEqual(nav.reachable(mesh, (20, 20, 0)), set(range(4)))
        with patch.object(nav.check_routes, "entrance_sweeps", return_value=lanes):
            issues = list(nav.entrance_problems(mesh, data))
            self.assertEqual(len(issues), 1)
            self.assertTrue(issues[0].startswith("blocked missing direct navigation"))
            mesh[0][1][1], mesh[1][1][3] = 1, 0
            self.assertFalse(list(nav.entrance_problems(mesh, data)))

    def test_entrance_cannot_borrow_an_upper_floor_or_detached_face(self):
        lane = (4, 4, 0, 76, 36, 72)
        mesh = [tile(0, 0, 0, [-1] * 4), tile(40, 0, 0, [-1] * 4),
                tile(0, 0, 192, (-1, 3, -1, -1)), tile(40, 0, 192, (-1, -1, -1, 2))]
        self.assertFalse(nav.direct_lane(mesh, set(range(4)), lane))
        upper = (4, 4, 192, 76, 36, 264)
        self.assertFalse(nav.direct_lane(mesh, {0, 1}, upper))
        self.assertTrue(nav.direct_lane(mesh, {2, 3}, upper))


if __name__ == "__main__":
    unittest.main()
