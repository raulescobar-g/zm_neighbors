"""Offline geometry and material regression checks for the live props."""

from collections import Counter
import math
import unittest

from tools import art_assets, event_finishes as finishes, mixed_props, roll_props
from tools.event_mesh import COLORS, Mesh, _cross, _dot


def unpack(mesh):
    points, coords, normals = list(mesh.vertices), list(mesh.coords), list(mesh.normals)
    for face in mesh.faces:
        corners = [list(map(int, corner.split("/"))) for corner in face]
        yield [(points[a - 1], coords[b - 1], normals[c - 1]) for a, b, c in corners]


class EventMesh(unittest.TestCase):
    def closed(self, mesh, expected):
        # Every edge must have one opposite partner, including the joins
        # between the curved portions and the flat panels.
        edges = Counter()
        self.assertGreater(len(mesh.faces), 0)
        for face in unpack(mesh):
            points, uv, normals = zip(*face)
            self.assertEqual(len(set(points)), 3)
            normal = _cross(*points)
            for n in normals:
                self.assertAlmostEqual(math.hypot(*n), 1, places=5)
                self.assertGreater(_dot(n, normal), .5)
            for a, b in zip(points, points[1:] + points[:1]):
                edges[a, b] += 1
            for u, v in uv:
                x, y = u * 8, v * 4
                self.assertEqual(COLORS[int(y) * 8 + int(x)], expected)
                self.assertGreater(min(x % 1, y % 1), .08)
                self.assertLess(max(x % 1, y % 1), .92)
            (u, v), (x, y), (r, s) = uv
            self.assertGreater(abs((x-u)*(s-v) - (y-v)*(r-u)), 1e-13)
        self.assertEqual(len(mesh.vertices) - len(edges)//2 + len(mesh.faces), 2)
        for (a, b), count in edges.items():
            self.assertEqual(count, 1)
            self.assertEqual(edges[b, a], 1)

    def test_bevel_is_closed_rounded_and_preserves_collision_bounds(self):
        center, size = (-14, 5, 1), (11, 8, 25)
        for steps in (1, 2, 3, 5):
            mesh = Mesh()
            mesh.bevel(center, size, .7, "brass", segments=steps)
            self.closed(mesh, "brass")
            self.assertEqual(len(mesh.faces), 12 + 24 * steps + 8 * steps**2)
            for c, length, values in zip(center, size, zip(*mesh.vertices)):
                self.assertEqual((min(values), max(values)), (c - length/2, c + length/2))
            # No facet seam: the normals agree on every shared position.
            per_point = {}
            for face in unpack(mesh):
                for point, _, n in face:
                    self.assertEqual(per_point.setdefault(point, n), n)

    def test_sloping_struts_and_elliptical_profiles_smooth_outside_only(self):
        for end in ((4, 7, 1), (-2, 3, -6), (0, 0, 4)):
            m = Mesh()
            m.rod((0, 0, 0), end, .25, "steel", segments=16)
            self.closed(m, "steel")
            self.assertEqual(len(m.normals), 18)
        for axis in "xyz":
            m = Mesh()
            m.cylinder((3, 1, -2), 3.9, 4, "oak", axis=axis, aspect=.58)
            self.closed(m, "oak")
            self.assertEqual(len(m.normals), 26)
            m = Mesh()
            m.bulb((0, 0, 2), 3, 4.5, "red", axis=axis, aspect=.6, segments=16)
            self.closed(m, "red")

    def test_bad_dimensions_fail_before_conversion(self):
        m = Mesh()
        with self.assertRaises(ValueError):
            m.rod((1, 2, 3), (1, 2, 3), 1, "paper")
        with self.assertRaises(ValueError):
            m.bevel((0, 0, 0), (1, 1, 5), -.2, "paper")
        with self.assertRaises(ValueError):
            m.cylinder((0, 0, 0), 2, 4, "navy", axis="invalid")

    def test_lamps_do_not_light_the_whole_machine(self):
        m = Mesh()
        for i, tint in enumerate(("oak", "red", "silver", "orange", "felt", "ink", "cyan")):
            m.box((0, 0, i*4), (1, 1, 1), tint)
        name = "nb_mine_on"
        obj, materials = finishes.bind(name, m.obj(name), {"surface": "metal", "emission": 1.1})
        _, slots, count = art_assets.xmodel(obj, name, materials)
        self.assertEqual(count, 7 * 12)
        self.assertEqual(len(slots), 6)
        self.assertEqual(obj.count("usemtl "), len(slots))
        self.assertEqual(sum("emission" in v for v in materials.values()), 1)
        lamp, = [k for k, v in materials.items() if "emission" in v]
        self.assertEqual(obj.split("usemtl " + lamp)[1].split("usemtl")[0].count("\nf "), 24)
        images, gdt = art_assets._surfaces(materials)
        self.assertEqual(images, {finishes.COLOR: (False, False), finishes.NORMAL: (True, False)})
        self.assertEqual(sum("lit_emissive" in line for line in gdt), 1)
        self.assertTrue(all("normalMap" in line for line in gdt))
        self.assertLess(materials["nb_ev_fabric"]["gloss"][1], materials["nb_ev_alloy"]["gloss"][0])

    def test_staging_rejects_atlas_uv_bleed(self):
        obj = "vt 0.06 0.1\nvt 0.19 0.1\nvt 0.065 0.11\nf 1/1/1 2/2/1 3/3/1"
        with self.assertRaisesRegex(ValueError, "crosses event finishes"):
            finishes.bind("nb_sample", obj, {"surface": "metal"})
        with self.assertRaisesRegex(ValueError, "outside"):
            finishes.bind("nb_sample", "vt 0.9 -0.5", {"surface": "metal"})

    def test_color_and_relief_have_identical_tile_footprints(self):
        for name, data in ((finishes.COLOR, finishes.atlas()), (finishes.NORMAL, finishes.normal_map())):
            art_assets._check_tiff(name, data)
            start = int.from_bytes(data[4:8], "little")
            count = int.from_bytes(data[start:start+2], "little")
            tags = {}
            for i in range(count):
                k = start + 2 + i*12
                tags[int.from_bytes(data[k:k+2], "little")] = int.from_bytes(data[k+8:k+12], "little")
            self.assertEqual((tags[256], tags[257]), (8*256, 4*256))

    def test_glass_projection_keeps_area_around_flat_edges_and_curved_visors(self):
        builders = {"nb_" + key: roll_props.BUILDERS[key] for key in ("cab", "streetcar")}
        builders.update({"nb_m_" + k: fn for k, fn, *_ in mixed_props.BUILDERS
                         if "nb_m_" + k in finishes.SPECTATORS})
        self.assertLessEqual(finishes.SPECTATORS, builders.keys())
        for name, build in builders.items():
            raw = Mesh()
            build(raw)
            obj, materials = finishes.bind(name, raw.obj(name), {"surface": "metal", "emission": .67})
            self.assertEqual(materials["nb_ev_glazing"]["color"], finishes.WINDOW)
            if name in finishes.SPECTATORS:
                self.assertIn("nb_ev_fabric", materials)
                self.assertIn("nb_ev_lamp85", materials)
            coords = [None] + [tuple(map(float, row.split()[1:])) for row in obj.splitlines()
                               if row.startswith("vt ")]
            glass = obj.split("usemtl nb_ev_glazing\n")[1].split("usemtl ")[0]
            self.assertGreater(len(glass.splitlines()), 100)
            for face in glass.splitlines():
                a, b, c = (coords[int(t.split("/")[1])] for t in face.split()[1:])
                area = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
                self.assertGreater(abs(area), 1e-8, (name, face))

    def test_soft_contacts_are_in_the_mesh_and_clear_the_floor(self):
        self.assertLessEqual(finishes.FEET.keys(), set(art_assets.RIGID_PROPS))
        self.assertLessEqual(finishes.ROUND_FEET, finishes.FEET.keys())
        self.assertEqual(finishes.FEET["nb_mine_on"], finishes.FEET["nb_mine_off"])
        self.assertEqual(finishes.FEET["nb_m_speaker"], finishes.FEET["nb_m_blown"])
        # Include a mesh whose texture, normal and vertex indices all differ.
        m = Mesh()
        m.cylinder((0, 0, 3), 4, 5, "ink")
        for name, feet in finishes.FEET.items():
            obj, bindings = finishes.bind(name, m.obj(name), {"surface": "metal"})
            merged, materials = finishes.with_contact(name, obj, bindings)
            _, slots, count = art_assets.xmodel(merged, name, materials)
            self.assertEqual(count, len(m.faces) + 2*len(feet), name)
            self.assertEqual(slots[-1], "nb_ev_contact")
            self.assertTrue(materials["nb_ev_contact"]["sheer"])
            extra = merged[len(obj):]
            z = [float(line.split()[-1]) for line in extra.splitlines() if line.startswith("v ")]
            for i, (_, _, floor, _, _) in enumerate(feet):
                self.assertEqual(len(z[4*i:4*i+4]), 4)
                for height in z[4*i:4*i+4]:
                    self.assertAlmostEqual(height - floor, .21)


if __name__ == "__main__":
    unittest.main()
