#!/usr/bin/env python3
"""Build the editable art map and its synchronized gameplay markers. No game files needed."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__:
    from . import courtyard, furnish, iwmap, level, points, stage_markers
else:
    import courtyard
    import furnish
    import iwmap
    import level
    import points
    import stage_markers

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "map_source/zm/zm_neighbors.map"
MARKERS = "data/gameplay.json"
SKY = (-1152, -1216, -144, 1280, 1232, 768)
VOLUMES = [
    ("volume_sun", "sun_volume", (-1072, -1120, -112, 1184, 1136, 576)),
    ("umbra_volume", "umbra_volume", (-672, -784, -32, 848, 656, 352)),
    ("volume_fpstool", "volume_fpstool", (-672, -784, -32, 848, 656, 352)),
]


def sky_seal(scene):
    scene.group = "court/ground"
    scene.raw("asphalt", (-1060, -1100, -110, 1180, 1120, -96))
    scene.group = "sky"
    x, y, z, u, v, h = SKY
    for box in [
        (x - 32, y - 32, z - 32, u + 32, v + 32, z),
        (x - 32, y - 32, h, u + 32, v + 32, h + 32),
        (x - 32, y - 32, z, x, v + 32, h),
        (u, y - 32, z, u + 32, v + 32, h),
        (x, y - 32, z, u, y, h),
        (x, v, z, u, v + 32, h),
    ]:
        scene.raw("sky", box)


def light_home(scene, name):
    """Actual lamp geometry and local point lights. The night SSI provides fill."""
    ice, red, amber, mint = furnish.ICE, furnish.RED, furnish.AMBER, furnish.MINT
    lights = {
        "raul": [
            (57, 56, amber),
            (99, 162, ice),
            (45, 246, red),
            (59, 333, amber),
            (202, 100, ice),
            (205, 243, amber),
            (105, 281, amber),
            (178, 390, red),
            (245, 421, ice),
            (314, 408, amber),
            (432, 417, ice),
            (540, 433, red),
        ],
        "maya": [
            (66, 96, mint),
            (181, 60, amber),
            (240, 189, ice),
            (84, 204, amber),
            (60, 295, mint),
            (204, 295, mint),
        ],
        "luis": [
            (54, 64, red),
            (52, 197, ice),
            (195, 86, amber),
            (169, 183, red),
            (77, 275, ice),
            (168, 273, red),
        ],
        "eddie": [
            (81, 60, amber),
            (69, 156, ice),
            (68, 216, amber),
            (236, 66, ice),
            (215, 172, red),
            (197, 297, ice),
            (93, 323, red),
        ],
    }
    probes = {
        "raul": [
            (96, 91, (0, 0, 124, 188)),
            (99, 251, (0, 188, 124, 383)),
            (173, 210, (124, 58, 270, 337)),
            (174, 376, (124, 337, 272, 490)),
            (336, 402, (273, 353, 585, 490)),
        ],
        "maya": [(124, 118, (0, 0, 151, 245)), (174, 103, (151, 0, 275, 245)), (83, 282, (0, 245, 275, 358))],
        "luis": [(79, 93, (0, 0, 106, 241)), (190, 100, (106, 0, 270, 241)), (145, 298, (0, 241, 270, 350))],
        "eddie": [
            (62, 50, (0, 0, 149, 105)),
            (87, 161, (0, 105, 187, 290)),
            (235, 127, (188, 0, 275, 203)),
            (180, 227, (139, 203, 275, 371)),
        ],
    }
    scene.group = name + "/lighting"
    ceiling = 128 if name in ("raul", "maya") else 136
    for x, y, color in lights[name]:
        if name == "eddie" and y > 290 and x < 141:
            scene.light(x, y, 98, color, 210, 5)
            continue
        scene.add("steel", x - 12, y - 3, ceiling - 5, x + 12, y + 3, ceiling)
        scene.add("luminous", x - 10, y - 2, ceiling - 7, x + 10, y + 2, ceiling - 5)
        scene.light(x, y, ceiling - 16, color, 252, 5.3)
    for x, y, footprint in probes[name]:
        scene.probe(x, y, 65, footprint, ceiling)


def _unit_number(scene, x, y, z, code, west):
    # Seven-segment enamel unit plates. The first digit is the floor.
    strokes = {"1": "bc", "2": "abged", "A": "abcefg", "B": "fgcde"}
    shapes = {
        "a": (0, 17, 5, 19),
        "b": (4, 10, 5, 17),
        "c": (4, 2, 5, 9),
        "d": (0, 0, 5, 2),
        "e": (0, 2, 1, 9),
        "f": (0, 10, 1, 17),
        "g": (0, 8, 5, 11),
    }
    scene.group = "court/unit " + code

    def plaque(material, a, b, u, v, back, front):
        if west:
            scene.add(material, x - front, y + a, z + b, x - back, y + u, z + v)
        else:
            scene.add(material, x + a, y - front, z + b, x + u, y - back, z + v)

    plaque("black", -2, -3, 15, 22, -1, 1)
    for i, letter in enumerate(code):
        for part in strokes[letter]:
            a, b, u, v = shapes[part]
            plaque("luminous", a + i * 8, b, u + i * 8, v, 1, 1.5)


def wayfinding(scene):
    for x, y, z, code, west in (
        (251, 51, 77, "1A", False),
        (445, -89, 76, "1B", True),
        (140, -7, 236, "2A", False),
        (445, -89, 236, "2B", True),
    ):
        _unit_number(scene, x, y, z, code, west)

    # Sconces along the two shared routes, with different color temperatures.
    for x, y, z, rgb in (
        (181, -58, 113, furnish.ICE),
        (380, -56, 116, furnish.MINT),
        (213, -80, 251, furnish.ICE),
        (372, -117, 273, furnish.ICE),
        (300, 45, 112, furnish.AMBER),
        (420, 159, 123, furnish.MINT),
        (542, 235, 245, furnish.RED),
        (536, 321, 99, furnish.RED),
    ):
        scene.light(x, y, z, rgb, 320, 5)
    scene.probe(210, -34, 64, (124, -165, 446, 0), 140)
    scene.probe(310, 153, 67, (276, 0, 446, 185), 180)
    with scene.at(0, 0, level.STOREY):
        scene.probe(305, -46, 70, (124, -165, 446, 0), 174)
    scene.probe(540, 315, 75, (510, 175, 570, 350), 330)


def build_level():
    scene = level.Level()
    for name, location in [
        ("raul", (0, 0, 0)),
        ("maya", (level.DX, level.DY, 0)),
        ("luis", (0, 0, level.STOREY)),
        ("eddie", (level.DX, level.DY, level.STOREY)),
    ]:
        with scene.at(*location):
            if name in ("raul", "eddie"):
                level.architecture(scene, name)
            else:
                courtyard.new_home(scene, name)
            getattr(furnish, name)(scene)
            light_home(scene, name)
    courtyard.outdoors(scene)
    courtyard.roofs(scene)
    wayfinding(scene)
    sky_seal(scene)
    return scene


def serialize(scene):
    def brush(solid):
        material = level.MATERIALS[solid.surface]
        key = f"art/{solid.label}/{iwmap.vector(solid.bounds)}"
        if solid.form == "box":
            return iwmap.box(solid.bounds, material, key=key)
        return iwmap.prism(solid.bounds, material, solid.form, key=key)

    bodies = [
        iwmap.entity(
            "neighbors/world",
            "worldspawn",
            {
                "ssi": "zm_factory",
                "wsi": "zm_factory",
                "skyboxmodel": "skybox_zm_factory",
                "lightingquality": "1024",
                "samplescale": "1",
                "gravity": "800",
            },
            (brush(s) for s in scene.solids),
        )
    ]
    for kind, material, bounds in VOLUMES:
        settings = (
            {
                "ssi": "zm_factory",
                "ssi1": "zm_factory",
                "ssi2": "zm_factory",
                "ssi3": "zm_factory",
                "grid_density": "32",
                "shadowSplitDistance": "2000",
            }
            if kind == "volume_sun"
            else {}
        )
        bodies.append(
            iwmap.entity(
                "neighbors/" + kind,
                kind,
                settings,
                [iwmap.box(bounds, material, key="neighbors/" + kind + "/brush")],
            )
        )
    for light in scene.lights:
        pos = iwmap.vector(light.pos)
        bodies.append(
            iwmap.entity(
                "neighbors/light/" + pos,
                "light",
                {
                    "origin": pos,
                    "PRIMARY_TYPE": "PRIMARY_OMNI",
                    "spawnflags": "82",
                    "_color": iwmap.vector(light.rgb),
                    "radius": iwmap.num(light.radius),
                    "stops": iwmap.num(light.stops),
                    "ENABLE_FALLOFF": "1",
                    "PRIMARY_NOSHADOWMAP": "1",
                    "bake_intensity_scale": "1",
                    "lightingstate1": "1",
                    "lightingstate2": "1",
                    "lightingstate3": "1",
                    "lightingstate4": "1",
                },
            )
        )
    for origin, bounds in scene.probes:
        pos = iwmap.vector(origin)
        sizes = [[abs(origin[i] - bounds[j + i]) for i in range(3)] for j in (0, 3)]
        if min(min(side) for side in sizes) <= 0:
            raise ValueError(f"Empty reflection probe at {pos}")
        bodies.append(
            iwmap.entity(
                "neighbors/probe/" + pos,
                "reflection_probe",
                {
                    "origin": pos,
                    "box": "1",
                    "resolution": "128",
                    "in_play_space": "1",
                    "size_min": iwmap.vector(sizes[0]),
                    "size_max": iwmap.vector(sizes[1]),
                },
            )
        )
    # Project a few stains onto floors. Use local stock material names only.
    for x, y, z, angle, pattern, width in [
        (184, 302, 0, 20, "blood_droplets_01", 44),
        (98, 251, 0, 40, "blood_smear_02", 62),
        (173, 442, 0, 77, "grunge_papers_01", 56),
        (337, 423, 0, 0, "grunge_oil_stain_01", 109),
        (205, -63, 0, 41, "blood_grunge_01", 55),
        (394, -111, 160, -28, "blood_smear_01", 98),
        (535, 306, 0, 90, "grunge_rust_05", 44),
        (531, 80, 0, 0, "grunge_papers_02", 65),
        (148, 217, 160, 65, "blood_splatter_02", 79),
        (548, 92, 160, 12, "blood_droplets_02", 46),
    ]:
        pos = iwmap.vector((*level.xy(x, y), z + 1))
        bodies.append(
            iwmap.entity(
                "neighbors/stain/" + pos,
                "misc_volume_decal",
                {
                    "origin": pos,
                    "angles": iwmap.vector((90, angle, 0)),
                    "model": "vol_decal_cube",
                    "decalsize": iwmap.vector((6, width, width)),
                    "decalLayerSort": "Grunge",
                    "decalLayerSortEnum": "14",
                    "decalEditorSortEnum": "0",
                    "modeloverridematerial": "t7_decal_" + pattern,
                },
            )
        )
    return iwmap.write_map(bodies)


def outputs():
    scene = build_level()
    data = points.gameplay()
    stage_markers.validate(data)
    return {OUTPUT: serialize(scene), MARKERS: json.dumps(data, indent=2) + "\n"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the checked-in sources are stale")
    args = parser.parse_args(argv)
    stale = []
    for name, value in outputs().items():
        file = ROOT / name
        if args.check:
            if not file.exists() or file.read_text(encoding="ascii") != value:
                stale.append(name)
        else:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(value.encode("ascii"))
        print(f"{name}: {len(value):,} bytes")
    if stale:
        print(f"Regenerate with python tools/build.py: {', '.join(stale)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
