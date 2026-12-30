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
SKY = (-1152, -1216, -192, 1280, 1232, 768)
VOLUMES = [
    ("volume_sun", "sun_volume", (-1072, -1120, -160, 1184, 1192, 576)),
    ("umbra_volume", "umbra_volume", (-672, -784, -32, 848, 656, 420)),
    ("volume_fpstool", "volume_fpstool", (-672, -784, -32, 848, 656, 420)),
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
    """Daylight at the windows, soft white bounce in the interior rooms."""
    warm = (1, 0.906, 0.784)
    white = (1, 0.968, 0.921)
    sky = (0.865, 0.93, 1)
    lights = {
        "raul": [
            (57, 24, sky),
            (99, 162, white),
            (45, 246, white),
            (59, 333, warm),
            (205, 78, sky),
            (205, 234, white),
            (105, 281, white),
            (178, 390, warm),
            (245, 421, white),
            (314, 408, warm),
            (432, 417, white),
            (540, 433, white),
        ],
        "maya": [
            (66, 61, white),
            (181, 40, sky),
            (240, 189, white),
            (84, 204, warm),
            (26, 286, sky),
            (204, 295, white),
        ],
        "luis": [
            (36, 64, sky),
            (52, 197, white),
            (195, 86, warm),
            (241, 170, sky),
            (77, 275, sky),
            (168, 273, white),
        ],
        "eddie": [
            (81, 60, warm),
            (69, 156, white),
            (74, 257, sky),
            (236, 66, white),
            (215, 172, white),
            (197, 328, sky),
            (93, 323, sky),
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
    ceiling = level.CEILING[name]
    for x, y, color in lights[name]:
        if color == sky:
            scene.light(x, y, 105, color, 320, 5.2)
            continue
        scene.add("trim", x - 3, y - 3, ceiling - 1, x + 3, y + 3, ceiling, "round_z")
        scene.add("luminous", x - 2, y - 2, ceiling - 1.5, x + 2, y + 2, ceiling - 1, "round_z")
        scene.light(x, y, ceiling - 24, color, 290, 5)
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
        (153.5, 51, 151.5, "1A", False),
        (445, -89, 76, "1B", True),
        (140, -7, 268, "2A", False),
        (445, -89, 268, "2B", True),
    ):
        _unit_number(scene, x, y, z, code, west)

    for x, y, z in ((181, -58, 113), (380, -56, 116), (300, 45, 112), (542, 235, 277)):
        scene.light(x, y, z, (1, 0.955, 0.891), 295, 4.25)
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
    furnish.garden(scene)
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
                "ssi": "default_day",
                "wsi": "default_day",
                "skyboxmodel": "skybox_default_day",
                "fsi": "default",
                "lutmaterial": "luts_t7_default",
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
                "ssi": "default_day",
                "ssi1": "default_day",
                "ssi2": "default_day",
                "ssi3": "default_day",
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
    for model in scene.models:
        pos = iwmap.vector(model.origin)
        bodies.append(
            iwmap.entity(
                f"neighbors/{model.room}/{model.asset}/{pos}",
                "misc_model",
                {
                    "model": model.asset,
                    "origin": pos,
                    "angles": iwmap.vector((0, model.yaw, 0)),
                    "modelscale": iwmap.num(model.scale),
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
