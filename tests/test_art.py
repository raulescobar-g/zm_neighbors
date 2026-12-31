"""Validate the editable mesh sources and the BO3 authoring-file converter."""

from __future__ import annotations

import json
import math
import struct
import unittest
from functools import lru_cache
from pathlib import Path

from tools import art_assets, build, furnish, iwmap, level, points, stage_markers
from tools import check_routes as nav

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art"


def uncompressed(blob):
    """Decode the stager's single literal-only LZ4 sequence independently."""
    if blob[:5] != b"*LZ4*":
        raise ValueError("Missing magic")
    expected = int.from_bytes(blob[5:9], "little")
    pos = 10
    size = blob[9] >> 4
    if size == 15:
        while True:
            part = blob[pos]
            pos += 1
            size += part
            if part != 255:
                break
    if size != expected or len(blob) != pos + expected:
        raise ValueError("Wrong literal count")
    return blob[pos:]


class ArtConversion(unittest.TestCase):
    tri = """o nb_sample
v 0 0 0
v 1 0 0
v 0 1 0
vt 0 0
vt 1 0
vt 0 1
vn 0 0 1
usemtl nb_oak
f 1/1/1 2/2/1 3/3/1
"""

    def test_rigid_v7_offsets_uv_normal_and_winding(self):
        blob, slots, count = art_assets.xmodel(self.tri, "nb_sample", {"nb_oak"})
        self.assertEqual((slots, count), (("nb_oak",), 1))
        raw = uncompressed(blob)
        self.assertEqual(struct.unpack_from("<6H", raw), (0x46C8, 0, 0x24D1, 7, 0x76BA, 1))
        self.assertEqual(raw[24:36], b"tag_origin\0\0")
        self.assertEqual(struct.unpack_from("<HH", raw, 96), (0x950D, 3))
        for i in range(3):
            base = 100 + 32 * i
            self.assertEqual(struct.unpack_from("<HH", raw, base), (0x8F03, i))
            self.assertEqual(struct.unpack_from("<HHHHf", raw, base + 20), (0xEA46, 1, 0xF1AB, 0, 1))
        self.assertEqual(struct.unpack_from("<HxxIHBB", raw, 196), (0xBE92, 1, 0x562F, 0, 0))
        for index, v in enumerate((0, 2, 1)):
            offset = 208 + index * 32
            self.assertEqual(struct.unpack_from("<3H3h", raw, offset), (0x8F03, v, 0x89EC, 0, 0, 32767))
            self.assertEqual(struct.unpack_from("<HHff", raw, offset + 20), (0x1AD4, 1, v == 1, v != 2))
        self.assertEqual(struct.unpack_from("<4H", raw, 304), (0x62AF, 1, 0x87D4, 0))
        self.assertIn(b"nb_oak\0", raw)
        self.assertIn(b"Lambert\0", raw)

    def test_rigid_uv_keeps_atlas_rows_and_repeating_textures(self):
        # OBJ uses a bottom-left origin. BO3 samples both swatches and
        # texture repeats from the top. Never clamp or wrap the mesh UV.
        for u, v in ((0.234375, 0.921875), (-0.25, 2.75), (3.5, -0.625)):
            tri = self.tri.replace("vt 0 0", f"vt {u} {v}")
            blob, _, _ = art_assets.xmodel(tri, "nb_sample", {"nb_oak"})
            self.assertEqual(struct.unpack_from("<ff", uncompressed(blob), 232), (u, 1 - v))

    def test_lengths_and_bad_inputs(self):
        for size in (0, 14, 15, 16, 269, 270, 271, 4096, 65536):
            raw = b"x" * size
            self.assertEqual(uncompressed(art_assets._literal_block(raw)), raw)
        for before, after in (
            ("v 0 0 0", "v inf 0 0"),
            ("1/1/1", "0/1/1"),
            ("2/2/1", "1/2/1"),
            ("3/3/1", "3/4/1"),
            ("usemtl nb_oak", "usemtl unexpected"),
            ("vn 0 0 1", "vn 0 0 0"),
            ("o nb_sample", "mtllib ../../external.mtl"),
            ("v 1 0 0", "v 1 0 0 1"),
            (" 2/2/1 3/3/1", " 2/2/1"),
            ("vt 0 0", "vt 0 nan"),
        ):
            with self.subTest(after=after), self.assertRaisesRegex(ValueError, "nb_sample.obj"):
                art_assets.xmodel(self.tri.replace(before, after), "nb_sample", {"nb_oak"})
        for bad in ("../foo", "nb_a/b", 'nb_a"b', "nb_UPPER", "nb_.."):
            with self.assertRaises(ValueError):
                art_assets.xmodel(self.tri, bad, {"nb_oak"})
        self.assertRaises(ValueError, art_assets._check_tiff, "nb_bad", b"II*\0" + bytes(17))

    def test_gdt_paths_and_roles(self):
        raw, slots, _ = art_assets.xmodel(self.tri.replace("nb_oak", "glass_clear_model"), "nb_sample", {})
        self.assertEqual(slots, (iwmap.WINDOW_GLASS,))
        self.assertIn(iwmap.WINDOW_GLASS.encode("ascii") + b"\0", uncompressed(raw))
        self.assertNotIn(b"glass_clear_model", uncompressed(raw))
        self.assertEqual(level.MATERIALS["glass"], slots[0])
        entry = art_assets._model_entry("nb_chair", ["nb_oak", "nb_cloth"])
        self.assertIn('"BulletCollisionLOD" "None"', entry)
        self.assertEqual(level.MATERIALS["clip"], "clip_full")
        self.assertIn(r'"filename" "zm_neighbors\\nb_chair.XMODEL_BIN"', entry)
        self.assertIn(r'"materials" "nb_oak\r\nnb_cloth\r\n"', entry)
        self.assertIn('"coreSemantic" "Normal"', art_assets._image("nb_grain_n", True))
        specs = json.loads((ART / "materials.json").read_text())
        files, definitions = art_assets._surfaces(specs)
        self.assertEqual(len(definitions), len(specs))
        self.assertEqual({p.stem for p in (ART / "textures").glob("*.tif")}, set(files))
        self.assertTrue({s for s in level.MATERIALS.values() if s.startswith("nb_")} <= specs.keys())
        mtl = (ART / "neighbors.mtl").read_text()
        self.assertEqual(
            {line.split()[1] for line in mtl.splitlines() if line.startswith("newmtl ")},
            set(specs) | art_assets.STOCK,
        )
        self.assertEqual(
            {p.stem for p in (ART / "models").glob("*.obj")},
            {n for row in furnish.CATALOG.values() for n in row["models"]},
        )

    def test_material_gloss_is_bounded_and_explicit(self):
        def definition(surface, **kwargs):
            _, entries = art_assets._surfaces({"nb_test": {"surface": surface, "color": "nb_test", **kwargs}})
            return entries[0]

        for invalid in ([4, 2], [0, 18], [-1, 0], [True, 2], [0, "2"], [0, float("nan")], 1, []):
            with self.subTest(gloss=invalid), self.assertRaisesRegex(ValueError, "gloss"):
                definition("cloth", gloss=invalid)
        varnish = definition("wood", gloss=[2, 7.25])
        self.assertIn('"glossRangeMin" "2"', varnish)
        self.assertIn('"glossRangeMax" "7.25"', varnish)
        self.assertLess(art_assets.GLOSS_BOUNDS["cloth"][1], art_assets.GLOSS_BOUNDS["wood"][1])

    def test_curtain_alpha_and_emissive_lamps(self):
        specs = json.loads((ART / "materials.json").read_text())
        curtain = (ART / "textures/nb_sheer.tif").read_bytes()
        floor = (ART / "textures/nb_planks.tif").read_bytes()
        art_assets._check_tiff("nb_sheer", curtain, alpha=True)
        with self.assertRaises(ValueError):
            art_assets._check_tiff("nb_sheer", curtain)
        with self.assertRaises(ValueError):
            art_assets._check_tiff("nb_planks", floor, alpha=True)
        self.assertNotIn("compressed no alpha", art_assets._image("nb_sheer", False, alpha=True))
        images, entries = art_assets._surfaces({k: specs[k] for k in ("nb_sheer", "nb_lens", "nb_lantern")})
        self.assertEqual(images["nb_sheer"], (False, True))
        self.assertEqual(sum('"materialType" "lit_transparent_nocull"' in item for item in entries), 1)
        self.assertEqual(sum('"materialType" "lit_emissive"' in item for item in entries), 2)
        for settings in ({"emission": -1}, {"emission": True}, {"sheer": True, "emission": 1}):
            with self.assertRaises(ValueError):
                art_assets._surfaces({"nb_bad": {"surface": "cloth", "color": "nb_bad", **settings}})

    def test_corrupt_texture_rejected_before_install(self):
        # Keep the IFD intact. A broken pixel stream must fail the dry run too.
        source = (ART / "textures/nb_planks.tif").read_bytes()
        art_assets._check_tiff("nb_planks", source)
        directory = struct.unpack_from("<I", source, 4)[0]
        field_count = struct.unpack_from("<H", source, directory)[0]
        rows = [directory + 2 + 12 * i for i in range(field_count)]
        fields = {struct.unpack_from("<H", source, row)[0]: row + 8 for row in rows}
        for tag in (258, 273, 279):
            with self.subTest(tag=tag):
                data = bytearray(source)
                struct.pack_into("<I", data, fields[tag], len(data))
                with self.assertRaisesRegex(ValueError, "nb_planks"):
                    art_assets._check_tiff("nb_planks", data)
        table = struct.unpack_from("<I", source, fields[273])[0]
        start = struct.unpack_from("<I", source, table)[0]
        data = bytearray(source)
        data[start] ^= 0x7F
        with self.assertRaisesRegex(ValueError, "strip 0"):
            art_assets._check_tiff("nb_planks", data)


def reserved(data):
    for key, marker in stage_markers.placements(data).items():
        if key in nav.FOOTPRINTS:
            yield key, nav.proxy(key, marker)
    for gate in data["doors"]:
        yield gate["to"], gate["bounds"]
    # Check the full triangle extents where a mesh overhangs its clip.
    # Ignore rugs and the low doormat, below one half-step.
    for key, (x, y, z, u, v, top) in nav.entrance_sweeps(data):
        yield key + " approach", (x, y, z + nav.STEP / 2, u, v, top)
    actors = [*data["starts"], *(s for zone in data["zones"] for s in zone["dog_spawns"])]
    for actor in actors:
        x, y, z = actor["origin"]
        yield f"actor at {x}, {y}, {z}", (x - 20, y - 20, z, x + 20, y + 20, z + nav.HEIGHT)


def local_box(bounds, model):
    def inverse(corner):
        x, y, z = ((p - o) / model.scale for p, o in zip(corner, model.origin, strict=True))
        return {0: (x, y, z), 90: (y, -x, z), 180: (-x, -y, z), 270: (-y, x, z)}[model.yaw]

    corners = tuple(zip(inverse(bounds[:3]), inverse(bounds[3:]), strict=True))
    return tuple(min(p) + 0.01 for p in corners) + tuple(max(p) - 0.01 for p in corners)


def disjoint(a, b):
    return any(a[i] >= b[i + 3] or a[i + 3] <= b[i] for i in range(3))


@lru_cache(maxsize=4)
def read_mesh(asset):
    lines = (ART / "models" / (asset + ".obj")).read_text(encoding="ascii").splitlines()
    vertices = [tuple(map(float, row.split()[1:])) for row in lines if row.startswith("v ")]
    extremes = tuple(zip(*vertices, strict=True))
    bounds = tuple(map(min, extremes)) + tuple(map(max, extremes))
    return lines, vertices, bounds


class VisibleGeometry(unittest.TestCase):
    def test_thin_trim_survives_single_precision_conversion(self):
        # Very long bevels on these pieces used to collapse in the linker.
        # Check the smallest angle after the conversion to XMODEL float32.
        for asset in ("nb_runner", "nb_combo_02", "nb_broadcast_02"):
            rows, vertices, _ = read_mesh(asset)
            points = [struct.unpack("<3f", struct.pack("<3f", *p)) for p in vertices]
            for row in rows:
                if not row.startswith("f "):
                    continue
                a, b, c = [points[int(ref.split("/")[0]) - 1] for ref in row.split()[1:]]
                _, middle, longest = sorted((math.dist(a, b), math.dist(b, c), math.dist(c, a)))
                x, y, z = (b[i] - a[i] for i in range(3))
                u, v, w = (c[i] - a[i] for i in range(3))
                twice_area = math.hypot(y*w - z*v, z*u - x*w, x*v - y*u)
                self.assertGreater(twice_area, 0.00053 * middle * longest, (asset, row))

    def test_landscaping_clear_of_playable_zones(self):
        # Check the full canopy, including leaves above head height on the
        # fire escape. Background greenery has no blocking player brushes.
        zones = [(z["name"], b) for z in points.gameplay()["zones"] for b in z["bounds"]]
        for model in build.build_level().models:
            if model.room != "court/landscape":
                continue
            _, _, extent = read_mesh(model.asset)
            for name, bounds in zones:
                self.assertTrue(disjoint(extent, local_box(bounds, model)), (model, name))

    def test_models_clear_starts_risers_gates_and_machine_spaces(self):
        # The smooth mesh can overhang its small player clip. Test individual
        # triangle AABBs near the reserved volumes, including all rotated copies.
        spaces = list(reserved(points.gameplay()))
        for model in build.build_level().models:
            lines, vertices, box = read_mesh(model.asset)
            nearby = [(name, local_box(b, model)) for name, b in spaces]
            nearby = [(name, b) for name, b in nearby if not disjoint(box, b)]
            if not nearby:
                continue
            for line in lines:
                if not line.startswith("f "):
                    continue
                xyz = list(
                    zip(*(vertices[int(ref.split("/")[0]) - 1] for ref in line.split()[1:]), strict=True)
                )
                bounds = tuple(map(min, xyz)) + tuple(map(max, xyz))
                for name, region in nearby:
                    if not disjoint(bounds, region):
                        self.fail(f"{model.room} {model.asset} touches {name} at {line}")
