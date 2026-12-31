#!/usr/bin/env python3
"""Build the editable art map and its synchronized gameplay markers. No game files needed."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__:
    from . import courtyard, entries, furnish, iwmap, level, points, stage_markers
else:
    import courtyard
    import entries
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
    ("umbra_volume", "umbra_volume", (-752, -824, -32, 848, 840, 420)),
    ("volume_fpstool", "volume_fpstool", (-752, -824, -32, 848, 840, 420)),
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


# Projected light from clear sky, direct sun and the warm-white fittings.
# Keep the local plan's Y pointing south and the height in game units.
SKYLIGHT = (0.87, 0.94, 1)
SUNLIGHT = (1, 0.936, 0.835)
PENDANT = (1, 0.904, 0.788)
WHITE = (1, 0.97, 0.93)


@dataclass(frozen=True)
class Spot(level.Light):
    angles: tuple
    cone: int
    shadow: bool
    cut_on: int


def _spot(scene, source, color, stops, radius=236, cone=110, *, target=None, shadow=False, cut_on=8):
    """Aim a Radiant spotlight down its local -Z axis at a plan-space mark."""
    x, y, z = source
    dx, dy, dz = scene.offset
    origin = (*level.xy(x + dx, y + dy), z + dz)
    angles = (0, 0, 0)
    if target:
        u, v, h = target
        east, north = (u - x) * level.SCALE, (y - v) * level.SCALE
        pitch = math.atan2(math.hypot(east, north), z - h)
        yaw = math.atan2(-north, -east)
        angles = (math.degrees(pitch), math.degrees(yaw), 0)
    scene.lights.append(Spot(origin, color, radius, stops, angles, cone, shadow, cut_on))


def _sun(scene, source, target, stops, radius, cone, cut_on):
    """A beam outside a window, clipped near the source and shadowed by the sash."""
    _spot(scene, source, SUNLIGHT, stops, radius, cone, target=target, shadow=True, cut_on=cut_on)


def _unit_1a_lights(scene):
    # Shallow morning sunlight enters beneath the upper gallery. The sky
    # fill inside the glass still reaches the sofa behind the mullions.
    _sun(scene, (161, -72, 143), (245, 186, 24), 16.6, 572, 39, 96)
    _sun(scene, (20, -80, 133), (70, 72, 44), 15.3, 382, 52, 58)
    scene.light(211, 73, 105, SKYLIGHT, 301, 8.1)
    scene.light(56, 14, 105, SKYLIGHT, 214, 7.7)

    # Paper globe over the bed, table lamp and desk-side shade. A warm,
    # short-radius omni keeps the shade itself bright on both sides.
    scene.light(45, 59, 122, PENDANT, 173, 7.8)
    scene.light(259.5, 125.5, 47, PENDANT, 110, 5.9)
    scene.light(257, 237, 76, PENDANT, 125, 6.4)
    scene.light(200, 200, 124, WHITE, 259, 7.2)
    scene.light(208, 290, 125, WHITE, 195, 7.4)

    # Lit recessed cans share their positions with the ceiling trim. Use
    # fewer sources than housings in the long hall and the garage.
    for room in ("bedentry", "wic", "bath", "laundry", "hall", "kitchen", "garage"):
        power = {"garage": 12.3, "kitchen": 12, "bath": 11.5}.get(room, 11.7)
        for index, (x, y) in enumerate(level.RECESSED[room]):
            if (room == "garage" and index not in (0, 3, 4, 7, 8)) or (room == "hall" and index == 1):
                continue
            shadow = room == "kitchen" and index in (0, 3)
            _spot(scene, (x, y, level.CEILING["unit_1a"] - 3), WHITE, power, shadow=shadow)

    # Linear pendant over the island and under-cabinet task lights
    # angled toward the backsplash.
    _spot(scene, (237.42, 372.66, 75.66), WHITE, 9.6, 112, 118, shadow=True)
    for y in (363, 408, 448):
        _spot(scene, (145, y, 77), PENDANT, 8.5, 71, 115, target=(137, y, 54), cut_on=3)


def _unit_2b_lights(scene):
    # Unit 2B faces the opposite direction. The steeper sun comes through
    # the open balcony door and the bedroom's south window.
    _sun(scene, (58, 356, 155), (113, 236, 20), 15.2, 355, 45, 52)
    _sun(scene, (171, 438, 166.5), (227, 312, 32), 15.2, 361, 41, 52)
    scene.light(79, 278, 105, SKYLIGHT, 256, 7.9)
    scene.light(208, 351, 104, SKYLIGHT, 219, 7.7)
    for x, y in ((70, 197), (208, 290)):
        _spot(scene, (x, y, 130), WHITE, 12.2, 249, 127, shadow=True)
    for x, y in level.FLUSH_MOUNTS:
        _spot(scene, (x, y, level.CEILING["unit_2b"] - 7), WHITE, 12.3, 239, 125)
    # The adjustable kitchen track lights the sink, stove and breakfast bar.
    for x, u, v, shadow in ((36, 32, 14, False), (66.5, 70, 90, True), (112.25, 102, 19, False)):
        _spot(scene, (x, 52, 160), PENDANT, 12.1, 208, 76, target=(u, v, 54), shadow=shadow)


def _neighbors_lights(scene, name):
    ceiling = level.CEILING[name]
    if name == "unit_1b":
        windows = [(181, 40), (26, 286)]
        fixtures = [(66, 61, True), (240, 189, False), (204, 295, False)]
        globe = (65, 200)
    else:
        windows = [(36, 64), (241, 170), (77, 275)]
        fixtures = [(52, 197, False), (195, 86, True), (168, 273, False)]
        globe = (54, 61)
        _spot(scene, (191, 170, 130), WHITE, 12, 249, 127, shadow=True)
    for x, y in windows:
        scene.light(x, y, 105, SKYLIGHT, 253, 7.7)
    scene.light(*globe, 122, PENDANT, 190, 7.8)
    for x, y, shadow in fixtures:
        scene.add("trim", x - 3, y - 3, ceiling - 1, x + 3, y + 3, ceiling, "round_z")
        scene.add("lit", x - 2, y - 2, ceiling - 1.5, x + 2, y + 2, ceiling - 1, "round_z")
        _spot(scene, (x, y, ceiling - 4), WHITE, 12.5, shadow=shadow)


# Probe centers are at seated or standing eye height, above the furniture.
# The box sides follow the walls or meet in open plan space. A single probe
# for the entire living room would reflect the patio in the office monitors.
PROBES = {
    "unit_1a": [
        (69, 78, 80, (0, 0, 124, 123)),
        (99, 162, 79, (0, 123, 124, 188)),
        (49, 235, 84, (0, 188, 78, 300)),
        (48, 332, 85, (0, 300, 78, 383)),
        (101, 251, 81, (78, 188, 124, 383)),
        (190, 27, 81, (124, 0, 271, 58)),
        (219, 108, 72, (124, 58, 271, 137)),
        (201, 174, 81, (124, 137, 271, 241)),
        (184, 266, 84, (124, 241, 271, 337)),
        (174, 385, 87, (124, 337, 273, 490)),
        (366, 406, 90, (273, 353, 585, 490)),
    ],
    "unit_2b": [
        (78, 61, 69, (0, 0, 149, 105)),
        # One continuous capture from the front door past the robot vacuum
        # and into the bathroom turn. The old x=139 cutoff left a hole in
        # the lighting at the bend, directly under the upstairs sideboard.
        (94, 163, 77, (-6, 105, 188, 203)),
        (84, 239, 72, (0, 203, 139.25, 290)),
        (96, 326, 83, (0, 290, 141.5, 358)),
        (217, 26, 83, (149, 0, 276, 46)),
        (170, 59, 79, (149, 46, 188, 105)),
        (218, 164, 78, (188, 46, 276, 203)),
        (181, 248, 83, (139.25, 203, 276, 290)),
        (223, 318, 72, (141.5, 290, 276, 371.25)),
    ],
    "unit_1b": [
        (124, 118, 75, (-6, 0, 151, 245)),
        (174, 103, 75, (151, 0, 275, 245)),
        (83, 282, 75, (0, 245, 275, 358)),
    ],
    "unit_2a": [
        (79, 93, 75, (0, 0, 106, 241)),
        (190, 100, 75, (106, 0, 270, 241)),
        (145, 298, 75, (0, 241, 270, 350)),
    ],
}


def light_home(scene, name):
    scene.group = name + "/lighting"
    if name == "unit_1a":
        _unit_1a_lights(scene)
    elif name == "unit_2b":
        _unit_2b_lights(scene)
    else:
        _neighbors_lights(scene, name)
    for x, y, z, footprint in PROBES[name]:
        scene.probe(x, y, z, footprint, level.CEILING[name])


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
        (166.5, 51, 151.5, "1A", False),
        (445, -63.5, 124, "1B", True),
        (140, -7, 268, "2A", False),
        (445, -53.5, 316, "2B", True),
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
        ("unit_1a", (0, 0, 0)),
        ("unit_1b", (level.DX, level.DY, 0)),
        ("unit_2a", (0, 0, level.STOREY)),
        ("unit_2b", (level.DX, level.DY, level.STOREY)),
    ]:
        with scene.at(*location):
            if name in ("unit_1a", "unit_2b"):
                level.architecture(scene, name)
            else:
                courtyard.new_home(scene, name)
            getattr(furnish, name)(scene)
            light_home(scene, name)
    courtyard.outdoors(scene)
    furnish.garden(scene)
    courtyard.roofs(scene)
    wayfinding(scene)
    entries.court(scene, level.SCALE, level.STOREY)
    for entry in entries.WINDOWS:
        marker = entry.marker(level.xy, level.STOREY)
        entries.surround(scene, marker)
        origin = tuple(entries.local(marker, 0, 65, 106))
        scene.lights.append(level.Light(origin, (0.92, 0.955, 1), 164, 4.3))
    sky_seal(scene)
    return scene


def _light_fields(light):
    spot = isinstance(light, Spot)
    shadow = spot and light.shadow
    fields = {
        "origin": iwmap.vector(light.pos),
        "PRIMARY_TYPE": "PRIMARY_SPOT" if spot else "PRIMARY_OMNI",
        # Spot = 4, omni = 2, disable shadow map = 16, enable falloff = 64.
        "spawnflags": str((4 if spot else 2) | (0 if shadow else 16) | 64),
        "_color": iwmap.vector(light.rgb),
        "radius": iwmap.num(light.radius),
        "stops": iwmap.num(light.stops),
        "ENABLE_FALLOFF": "1",
        "falloffdistance": "12",
        "PRIMARY_NOSHADOWMAP": "0" if shadow else "1",
        "bulbRadius": "0.01",
        "penumbraRadius": "1.5" if spot else "3",
        "def": "white_light",
        "bake_intensity_scale": "1",
        "lightingstate1": "1",
        "lightingstate2": "1",
        "lightingstate3": "1",
        "lightingstate4": "1",
    }
    if spot:
        fields.update(
            angles=iwmap.vector(light.angles),
            fov_outer=str(light.cone),
            cut_on=str(light.cut_on),
        )
    if shadow:
        fields.update(shadowUpdate="Never", shadowmapScale="1")
    return fields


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
        bodies.append(iwmap.entity("neighbors/light/" + pos, "light", _light_fields(light)))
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
                    # Radiant reads a multiplier here, never a pixel count.
                    "resolution": "4x",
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
