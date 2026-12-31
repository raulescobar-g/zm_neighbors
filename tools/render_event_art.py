"""Optional Blender authoring pass for the 59 original card illustrations.

Run from project root with Blender in background mode and --python pointing
at this file. Roll codes after -- restrict rendering to the named cards.
Only the packed results are needed by the standard-library Mod Tools stager.
"""

from pathlib import Path
import math
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import art_assets, card_details, event_cards, event_finishes, rolls  # noqa: E402

OUT = ROOT / "build" / "roll-icons"
PROPS = {
    "M03": "m_flush", "M04": "m_slot", "M05": "m_speaker", "M06": "m_blackjack",
    "M07": "m_crystal", "M10": "m_shelf", "M11": "m_rug", "M14": "m_worker",
    "M15": "m_treadmill", "M16": "m_duel", "M18": "m_coin", "M20": "m_forge",
    "M21": "m_cactus", "M22": "m_craps", "M23": "m_balloons", "M24": "m_case",
    "M25": "m_crowd", "M26": "m_booster", "M27": "m_album", "M28": "m_gate_short",
    "B02": "pantry", "B05": "cab", "B06": "mine_on", "B08": "bomb", "B09": "twister",
    "B11": "dial", "B12": "streetcar", "B13": "outbuilding", "B14": "token_red",
    "C01": "c_dish", "C02": "c_flame", "C03": "c_stripes", "C05": "c_well",
    "C06": "c_moon", "C07": "c_fissure", "C08": "c_empty", "C09": "c_wall",
    "C10": "c_warden", "C12": "c_collector", "C13": "c_mist", "C14": "c_turnstile",
    "X02": "c_boiler",
}
PARTS = {
    # Offsets and rotations are relative to the stationary cabinet or vehicle.
    # A single angle means yaw. A pair specifies yaw and a local Y rotation.
    "B05": [("cab_axle", (x, 0, 10.68), 0) for x in (-39, 39)],
    "B11": [("heat_hand", (0, -8.87, 35.5), 0)],
    "C14": [("c_arm", (-13, 5.25, 26), 0)],
    "M04": [("m_reel", (x, -1.5, 3.8), -90) for x in (-7, 0, 7)],
    "M06": [
        ("m_rank_01", (0, 7, 2), (0, 180)),
        *((f"m_rank_{rank:02d}", ((2 + 4 * i) * side, -5, 1), side * (.65 + .2 * i))
          for side, hand in ((-1, (1, 13)), (1, (10, 9))) for i, rank in enumerate(hand)),
    ],
    "M07": [("m_orb", (0, 0, 42.4), 0)],
    "M20": [("m_ram", (0, .86, 14.42), 0)],
    "M22": [("m_die", (-4.48, -2.12, 2.77), 79), ("m_die", (4.48, -2.12, 2.77), 103)],
    "M24": [("m_lid", (0, 6.57, 38.95), 0)],
    "M25": [("m_waver", (0, 0, 0), 0), ("m_fan", (0, 0, 0), 0)],
    "M27": [(card, (-16 + 8 * col, -3.35, -10 + 10 * row), 0)
            for row, card in enumerate(("m_card", "m_skyline", "m_nocturne"))
            for col in range(5)],
}
# View each object from its recognizable side, with tilt for flat items.
VIEWS = {
    "M03": (.27, -1, 1.48), "M06": (.4, -1, 1.39), "M09": (.5, -1, .24),
    "M11": (.5, -1, 1.05), "M14": (.65, -1, .35), "M15": (1, -.6, .7),
    "M18": (.44, -1, .12), "M22": (.44, -1, 1.24), "M27": (.3, -1, .17),
    "M28": (.48, -1, .32),
    "B02": (.6, -1, .86), "B05": (.96, -1, .54), "B06": (.4, -1, .92),
    "B11": (.31, -1, .22), "B12": (1.52, -1, .71), "C01": (.74, -1, .7),
    "C05": (.43, -1, .43), "C06": (-1, -.43, .28), "C07": (.35, -1, 1.3),
    "C09": (1, -.5, .36), "C10": (1, -.61, .38), "C13": (1, -.4, .31),
    "X02": (1, -.4, .3),
}
TILT = {"M02": -28, "M08": 14, "M09": 13, "M12": 22, "M13": -14, "M17": -17,
        "M18": -23, "B03": -12, "B04": -7, "B07": -25, "B09": 10, "C04": -18,
        "C05": -12, "C06": 21, "C07": -28, "C08": -23, "X01": -26, "X02": -9}


def get_assets(keys):
    assets = {}
    custom = set(keys) & card_details.MAKERS.keys()
    for key in custom:
        name = "nb_detail_" + key.lower()
        obj, spec = event_finishes.bind(name, card_details.build(key), {"surface": "metal"})
        assets[key] = obj, spec, None
    for i, name in enumerate(event_cards.SPIN):
        if name in keys:
            wheel = card_details.roulette(i / (len(event_cards.SPIN)-1))
            obj, spec = event_finishes.bind(name, wheel, {"surface": "metal"})
            assets[name] = obj, spec, None
    requested = {PROPS[k] for k in keys if k not in assets}
    requested.update(alias for k in keys for alias, _, _ in PARTS.get(k, ()))
    for group in art_assets.RUNTIME:
        if not requested.intersection(name[3:] for name in group.MODELS):
            continue
        for name, obj, paint, spec in group.assets():
            key = name[3:]
            if key not in requested:
                continue
            if paint is event_finishes.atlas():
                obj, specs = event_finishes.bind(name, obj, spec)
                path = None
            else:
                path = OUT / (name + ".tif")
                path.write_bytes(paint)
                specs = {name + "_paint": spec}
            assets[key] = obj, specs, path
    return assets


def material(name, spec, custom):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    shader = tree.nodes.get("Principled BSDF")
    def texture(path):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        return node
    swatch = texture(custom or event_finishes.ART / (spec["color"] + ".tif"))
    tree.links.new(swatch.outputs["Color"], shader.inputs["Base Color"])
    if spec.get("sheer"):
        swatch.image.alpha_mode = "STRAIGHT"
        tree.links.new(swatch.outputs["Alpha"], shader.inputs["Alpha"])
    if not custom and spec.get("normal"):
        relief = texture(event_finishes.ART / (event_finishes.NORMAL + ".tif"))
        relief.image.colorspace_settings.name = "Non-Color"
        normal = tree.nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = .82
        tree.links.new(relief.outputs["Color"], normal.inputs["Color"])
        tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    if spec.get("emission"):
        tree.links.new(swatch.outputs["Color"], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = spec["emission"] * .45
    if name == "nb_c_flame_paint":
        tree.links.new(swatch.outputs["Color"], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = .85
    surface = spec["surface"]
    shader.inputs["Roughness"].default_value = {
        "metal": .28, "glass": .19, "rock": .76, "cloth": .85,
        "rubber": .62, "wood": .38, "plastic": .32}.get(surface, .46)
    shader.inputs["Metallic"].default_value = .72 if surface == "metal" else .02
    return m


def model(asset, offset, orientation=0):
    obj, specs, custom = asset
    yaw, flip = orientation if isinstance(orientation, tuple) else (orientation, 0)
    rotation = Matrix.Rotation(math.radians(yaw), 3, "Z")
    if flip:
        rotation = rotation @ Matrix.Rotation(math.radians(flip), 3, "Y")
    verts, uv, normals = [], [], []
    triangles, coords, directions, assignments = [], [], [], []
    mesh = bpy.data.meshes.new("Card")
    slots = {}
    for name, spec in specs.items():
        slots[name] = len(mesh.materials)
        mesh.materials.append(material(name, spec, custom))
    for line in obj.splitlines():
        op, *rest = line.split()
        if op == "v":
            verts.append(rotation @ Vector(tuple(map(float, rest))) + Vector(offset))
        elif op == "vt":
            uv.append(tuple(map(float, rest)))
        elif op == "vn":
            normals.append(tuple(rotation @ Vector(tuple(map(float, rest)))))
        elif op == "usemtl":
            slot = slots[rest[0]]
        elif op == "f":
            corners = [tuple(int(i)-1 for i in tri.split("/")) for tri in rest]
            triangles.append([v for v, _, _ in corners])
            coords.extend(uv[t] for _, t, _ in corners)
            directions.extend(normals[n] for _, _, n in corners)
            assignments.append(slot)
    mesh.from_pydata(verts, [], triangles)
    mesh.update()
    layer = mesh.uv_layers.new()
    for item, values in zip(layer.data, coords, strict=True):
        item.uv = values
    for poly, slot in zip(mesh.polygons, assignments, strict=True):
        poly.material_index = slot
        poly.use_smooth = True
    mesh.normals_split_custom_set(directions)
    obj = bpy.data.objects.new("Card", mesh)
    bpy.context.collection.objects.link(obj)
    return verts


def render(scene, key, assets):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    base = model(assets[PROPS.get(key, key)], (0, 0, 0))
    for part, offset, orientation in PARTS.get(key, ()):
        base.extend(model(assets[part], offset, orientation))
    low = Vector([min(dim) for dim in zip(*base)])
    high = Vector([max(dim) for dim in zip(*base)])
    center, size = (low + high) / 2, max(high-low)
    view = Vector((0, -1, 2.1) if key in event_cards.SPIN else VIEWS.get(key, (.41, -1, .35))).normalized()
    bpy.ops.object.camera_add(location=center + view*size*3)
    cam = bpy.context.object
    cam.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(TILT.get(key, 0)))
    cam.data.type = "ORTHO"
    cam.data.clip_start, cam.data.clip_end = .01, size*9
    rotation = cam.rotation_euler.to_matrix()
    flat = [rotation.transposed() @ (v-center) for v in base]
    xx, yy, _ = zip(*flat)
    offset = Vector(((max(xx)+min(xx))/2, (max(yy)+min(yy))/2, 0))
    cam.location += rotation @ offset
    cam.data.ortho_scale = 1.046 * max(max(xx)-min(xx), max(yy)-min(yy))
    scene.camera = cam
    # Key, cool rim, and a narrow warm kick separate the silhouettes.
    for pos, power, width, color in (
        ((-.6, .78, 1.38), 46, 1.18, (1, .86, .71)),
        ((1.2, .74, -.81), 94, .76, (.43, .71, 1)),
        ((-1.42, .26, -.56), 63, .44, (1, .67, .35)),
        ((.72, -.57, 1.18), 17, 1.04, (.78, .88, 1)),
    ):
        direction = rotation @ Vector(pos)
        bpy.ops.object.light_add(type="AREA", location=center+direction*size)
        lamp = bpy.context.object
        lamp.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        lamp.data.energy = power * size**2
        lamp.data.shape = "DISK"
        lamp.data.size = width*size
        lamp.data.color = color
    scene.render.filepath = str(OUT / (key + ".png"))
    bpy.ops.render.render(write_still=True)


def main():
    all_keys = {r.key for r in rolls.DECK}
    assert set(PROPS).isdisjoint(card_details.MAKERS)
    assert all_keys == PROPS.keys() | card_details.MAKERS.keys()
    keys = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    keys = keys or [*sorted(all_keys), *event_cards.SPIN]
    if keys == ["wheel"]:
        keys = event_cards.SPIN
    OUT.mkdir(exist_ok=True, parents=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 20
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 384
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Softbox")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (.64, .75, .88, 1)
    background.inputs[1].default_value = .44
    assets = get_assets(keys)
    for key in keys:
        print("Rendering", key, flush=True)
        render(scene, key, assets)


if __name__ == "__main__":
    main()
