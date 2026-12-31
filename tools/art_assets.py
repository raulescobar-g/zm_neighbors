"""Translate Neighbors' editable art into local Radiant/APE inputs.

This standard-library writer converts rigid furniture and a skinned Labrador offline.
The Mod Tools still need to build the asset database, cook the materials
and compile the actual map.
"""

from __future__ import annotations

import math
import re
import struct
import zlib
from pathlib import Path

if __package__:
    from . import (cabinet_props, event_cards, event_finishes, hazard_props, iwmap, malik,
                   mixed_props, playing_cards, roll_props, stage_map, stage_markers)
else:
    import cabinet_props
    import event_cards
    import event_finishes
    import hazard_props
    import iwmap
    import malik
    import mixed_props
    import playing_cards
    import roll_props
    import stage_map
    import stage_markers

RUNTIME = (mixed_props, roll_props, hazard_props, cabinet_props)
RIGID_PROPS = tuple(name for group in RUNTIME for name in group.MODELS)
RUNTIME_MODELS = (malik.MODEL, *RIGID_PROPS)

# Thin effects, airborne particles, floor indicators and sky objects should
# never project opaque rectangles or pools of darkness across the map.
NO_SHADOW = {
    "nb_m_rain", "nb_m_water", "nb_m_sand", "nb_m_pour", "nb_flakes", "nb_twister",
    "nb_breach", "nb_breach_fall", "nb_cab_flash", "nb_c_flame", "nb_c_steam",
    "nb_c_vapor", "nb_c_bolt", "nb_c_refuge", "nb_c_well", "nb_c_moon",
    "nb_c_fissure", "nb_c_dish", "nb_c_stripes", "nb_c_tread",
    "nb_c_fissure_rug", "nb_c_fissure_runner", "nb_c_refuge_bedroom", "nb_c_refuge_hall",
}

GDT = "source_data/zm_neighbors_props.gdt"
MODELS = "model_export/zm_neighbors"
TEXTURES = "texture_assets/zm_neighbors"
NAME = re.compile(r"nb_[a-z0-9_]{1,50}")
STOCK = {"glass_clear_model"}
# Material gloss bounds in APE's 0 to 17 range. Surface type controls impacts,
# whereas these values control highlights. In particular, giving every
# surface the default custom range made fabric and leaves shine like plastic.
GLOSS_BOUNDS = {
    "cloth": (0, 2.4),
    "concrete": (0, 3),
    "foliage": (1, 3.8),
    "glass": (7, 11),
    "grass": (0, 2),
    "metal": (4, 9),
    "plaster": (0, 2),
    "plastic": (2, 5),
    "rock": (1, 4),
    "rubber": (0, 3),
    "wood": (2, 5),
}


def is_target(path):
    """Restrict the generated-file section of the restore manifest."""
    return isinstance(path, str) and (
        path == GDT
        or bool(re.fullmatch(rf"{MODELS}/{NAME.pattern}\.XMODEL_BIN", path))
        or bool(re.fullmatch(rf"{TEXTURES}/{NAME.pattern}\.tif", path))
    )


def _asset(name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError(f"Invalid Neighbors asset name {name!r}")
    return name


def _padded(text):
    data = text.encode("ascii")
    return data + bytes(4 - len(data) % 4)


def _literal_block(raw):
    """LZ4 permits a single run of literals followed by end of block."""
    size = len(raw)
    out = b"*LZ4*" + struct.pack("<I", size)
    if size < 15:
        return out + bytes([size << 4]) + raw
    runs, remainder = divmod(size - 15, 255)
    return out + b"\xf0" + b"\xff" * runs + bytes([remainder]) + raw


# Record IDs belong to the XMODEL binary data format. All integers are little
# endian. Geometry is local Z-up, with one bind pose and no animation tracks.
def _root_bone():
    header = struct.pack("<6H", 0x46C8, 0, 0x24D1, 7, 0x76BA, 1)
    bone = struct.pack("<Hxxii", 0xF099, 0, -1) + _padded("tag_origin")
    pose = struct.pack("<HHHxx3fHxx3f", 0xDD9A, 0, 0x9383, 0, 0, 0, 0x1C56, 1, 1, 1)
    for i, code in enumerate((0xDCFD, 0xCCDC, 0xFCBF)):
        row = [0, 0, 0]
        row[i] = 32767
        pose += struct.pack("<H3h", code, *row)
    return header + bone + pose


def _material(index, name):
    # The actual maps and surface types are bound in the GDT, not by an
    # absolute image path in the mesh. Keep the legacy lighting fields neutral.
    out = struct.pack("<HH", 0xA700, index) + _padded(name) + _padded("Lambert") + _padded("")
    out += struct.pack("<Hxx4B", 0x6DD8, 255, 255, 255, 255)
    for code, values in (
        (0x6DAB, (0, 0, 0, 1)),
        (0x37FF, (0, 0, 0, 1)),
        (0x4265, (0, 0, 0, 1)),
        (0xC835, (0.8, 0)),
        (0xFE0C, (0, 0)),
        (0x7E24, (6, 1)),
        (0x317C, (-1, -1, -1, 1)),
        (0xE593, (-1, -1, -1, 1)),
        (0x7D76, (-1, 1)),
        (0x83C7, (-1, -1)),
        (0x5CD2, (-1,)),
    ):
        out += struct.pack("<Hxx" + "f" * len(values), code, *values)
    return out


_POSITION = struct.Struct("<HHHxx3fHHHHf")
_CORNER = struct.Struct("<HHH3hHxx4BHHff")
_TRIANGLE = struct.Struct("<HBB")


def _vector(fields, size):
    if len(fields) != size:
        raise ValueError(f"expected {size} coordinates")
    result = tuple(map(float, fields))
    if any(not -65536 < v < 65536 for v in result):
        raise ValueError("non-finite or out-of-range coordinate")
    return result


def _normal(fields):
    values = _vector(fields, 3)
    length = math.hypot(*values)
    if not 0.98 < length < 1.02:
        raise ValueError("expected a unit normal")
    return tuple(round(v * 32767 / length) for v in values)


def labrador_model():
    """Skin the original Lab to its own animation-compatible bind pose."""
    dog = malik.mesh()
    bones = malik.rig()
    indices = {name: index for index, name in enumerate(bones)}
    data = bytearray(struct.pack("<6H", 0x46C8, 0, 0x24D1, 7, 0x76BA, len(bones)))
    for key, (parent, _, _) in bones.items():
        index = indices[key]
        parent_index = -1 if parent is None else indices[parent]
        if parent_index >= index or (index == 0) != (parent is None):
            raise ValueError(f"Invalid joint order at {key}")
        data.extend(struct.pack("<Hxxii", 0xF099, index, parent_index) + _padded(key))
    for key, (_, xyz, rows) in bones.items():
        data.extend(struct.pack("<HHHxx3fHxx3f", 0xDD9A, indices[key], 0x9383, *xyz, 0x1C56, 1, 1, 1))
        for code, row in zip((0xDCFD, 0xCCDC, 0xFCBF), rows, strict=True):
            data.extend(struct.pack("<H3h", code, *_normal(row)))
    data.extend(struct.pack("<HH", 0x950D, len(dog.positions)))
    for i, (xyz, weights) in enumerate(zip(dog.positions, dog.weights, strict=True)):
        if not 1 <= len(weights) <= 4 or not math.isclose(sum(weights.values()), 1, abs_tol=1e-5):
            raise ValueError(f"Invalid skin weights for Labrador vertex {i}")
        data.extend(struct.pack("<HHHxx3fHH", 0x8F03, i, 0x9383, *xyz, 0xEA46, len(weights)))
        for name, value in sorted(weights.items(), key=lambda pair: -pair[1]):
            data.extend(struct.pack("<HHf", 0xF1AB, indices[name], value))
    data.extend(struct.pack("<HxxI", 0xBE92, len(dog.faces)))
    normals = [_normal(n) for n in dog.normals]
    for slot, a, b, c in dog.faces:
        data.extend(_TRIANGLE.pack(0x562F, 0, slot))
        ids = (a, c, b)
        for v, uv in zip(ids, dog.face_uv(slot, ids), strict=True):
            data.extend(_CORNER.pack(
                0x8F03, v, 0x89EC, *normals[v], 0x6DD8, 255, 255, 255, 255, 0x1AD4, 1, *uv
            ))
    data.extend(struct.pack("<4H", 0x62AF, 1, 0x87D4, 0) + _padded(malik.MODEL))
    data.extend(struct.pack("<HH", 0xA1B2, 2))
    data.extend(_material(0, malik.COAT) + _material(1, malik.TRIM))
    return _literal_block(data)


def xmodel(source: str, name: str, materials):
    """Convert an indexed triangular OBJ. Reject files outside the supported subset."""
    _asset(name)
    vertices, uv, normals = [], [], []
    faces = bytearray()
    triangle_count = 0
    slots = {}
    slot = None
    obj = False
    line_no = 0
    try:
        for line in source.splitlines():
            line_no += 1
            fields = line.split()
            if not fields or fields[0].startswith("#"):
                continue
            op = fields[0]
            if op == "v":
                vertices.append(_vector(fields[1:], 3))
                if len(vertices) > 65535:
                    raise ValueError("split the model into pieces with at most 65535 vertices")
            elif op == "vt":
                # OBJ starts V at the bottom of the image, XMODEL at the top.
                # Preserve the full tile span, including UVs outside [0, 1].
                u, v = _vector(fields[1:], 2)
                uv.append((u, 1 - v))
            elif op == "vn":
                normals.append(_normal(fields[1:]))
            elif op == "usemtl" and len(fields) == 2:
                material = fields[1]
                if material in STOCK:
                    # The OBJ/MTL name is an authoring alias. Bind its actual
                    # installed asset in both the XMODEL and the GDT.
                    material = iwmap.WINDOW_GLASS
                elif material not in materials:
                    raise ValueError(f"unknown material {material!r}")
                slot = slots.setdefault(material, len(slots))
                if slot >= 64:
                    raise ValueError("too many materials for one rigid model")
            elif op == "f":
                if len(fields) != 4 or slot is None:
                    raise ValueError("expected a triangle following usemtl")
                faces.extend(_TRIANGLE.pack(0x562F, 0, slot))
                # OBJ front faces are counterclockwise. XMODEL reads clockwise.
                indices = []
                for item in (fields[1], fields[3], fields[2]):
                    v, t, n = map(int, item.split("/"))
                    if not (1 <= v <= len(vertices) and 1 <= t <= len(uv) and 1 <= n <= len(normals)):
                        raise ValueError("invalid vertex/texture/normal index")
                    indices.append(v)
                    faces.extend(
                        _CORNER.pack(
                            0x8F03,
                            v - 1,
                            0x89EC,
                            *normals[n - 1],
                            0x6DD8,
                            255,
                            255,
                            255,
                            255,
                            0x1AD4,
                            1,
                            *uv[t - 1],
                        )
                    )
                if len(set(indices)) != 3:
                    raise ValueError("collapsed triangle")
                triangle_count += 1
            elif op == "o" and fields[1:] == [name] and not obj:
                obj = True
            elif op != "mtllib" or fields[1:] != ["../neighbors.mtl"]:
                raise ValueError(f"unexpected record {op!r}")
        if not obj or not triangle_count:
            raise ValueError("expected a named object with faces")
    except (ValueError, OverflowError) as error:
        raise ValueError(f"{name}.obj:{line_no}: {error}") from error

    data = bytearray(_root_bone())
    data.extend(struct.pack("<HH", 0x950D, len(vertices)))
    for index, vertex in enumerate(vertices):
        data.extend(_POSITION.pack(0x8F03, index, 0x9383, *vertex, 0xEA46, 1, 0xF1AB, 0, 1))
    data.extend(struct.pack("<HxxI", 0xBE92, triangle_count))
    data.extend(faces)
    data.extend(struct.pack("<4H", 0x62AF, 1, 0x87D4, 0) + _padded(name))
    data.extend(struct.pack("<HH", 0xA1B2, len(slots)))
    for material, index in slots.items():
        data.extend(_material(index, material))
    return _literal_block(data), tuple(slots), triangle_count


def _entry(name, kind, **fields):
    def quote(value):
        escaped = str(value).replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")
        return f'"{escaped}"'

    lines = [f'\t"{name}" ( "{kind}.gdf" )', "\t{"]
    lines.extend(f'\t\t"{k}" {quote(v)}' for k, v in fields.items())
    return "\n".join([*lines, "\t}"])


def _image(name, normal, *, alpha=False):
    compression = "compressed high color" if alpha else "compressed no alpha"
    return _entry(
        "nb_i_" + name[3:],
        "image",
        baseImage=f"texture_assets\\zm_neighbors\\{name}.tif",
        imageType="Texture",
        type="image",
        semantic="normalMap" if normal else "diffuseMap",
        coreSemantic="Normal" if normal else "sRGB3chAlpha",
        colorSRGB=0,
        compressionMethod="compressed" if normal else compression,
        clampU=0,
        clampV=0,
        streamable=1,
        mipBase="1/1",
        mipMode="Average",
    )


def _surfaces(materials):
    images = {}
    entries = []
    for name, spec in sorted(materials.items()):
        _asset(name)
        if (
            not isinstance(spec, dict)
            or set(spec) - {"surface", "color", "normal", "gloss", "emission", "sheer"}
            or not isinstance(spec.get("surface"), str)
            or spec["surface"] not in GLOSS_BOUNDS
        ):
            raise ValueError(f"Invalid surface specification for {name}")
        gloss = spec.get("gloss", GLOSS_BOUNDS[spec["surface"]])
        if (
            not isinstance(gloss, (tuple, list))
            or len(gloss) != 2
            or any(type(v) not in (float, int) for v in gloss)
            or not 0 <= gloss[0] <= gloss[1] <= 17
        ):
            raise ValueError(f"Expected an ordered pair of gloss values in [0,17] for {name}")
        sheer = spec.get("sheer", False)
        if not isinstance(sheer, bool) or (sheer and "emission" in spec):
            raise ValueError(f"Invalid sheer fabric setting for {name}")
        links = {}
        for role in ("color", "normal"):
            if role == "normal" and role not in spec:
                continue
            file = _asset(spec.get(role))
            kind = (role == "normal", role == "color" and sheer)
            if images.setdefault(file, kind) != kind:
                raise ValueError(f"Image {file} has conflicting channel assignments")
            links[role + "Map"] = "nb_i_" + file[3:]
        shader = "lit"
        if "emission" in spec:
            strength = spec["emission"]
            if type(strength) not in (float, int) or not 0 < strength <= 999999:
                raise ValueError(f"Invalid emission scale for {name}")
            # The visible shade uses the same image in the albedo and
            # emission slots. Nearby light entities illuminate the room.
            shader = "lit_emissive"
            links.update(colorMap00=links["colorMap"], scaleRGB=strength)
        elif sheer:
            # Draw both sides of the woven sheet without duplicating the
            # geometry. The diffuse map holds straight alpha.
            shader = "lit_transparent_nocull"
            links["translucentShadowOpacity"] = 0.22
        entries.append(
            _entry(
                name,
                "material",
                **links,
                materialCategory="Geometry",
                materialType=shader,
                surfaceType=spec["surface"],
                glossSurfaceType="<custom>",
                glossRangeMin=gloss[0],
                glossRangeMax=gloss[1],
                template="material.template",
                usage="<not in editor>",
            )
        )
    return images, entries


def _model_entry(name, slots, *, animated=False):
    return _entry(
        name,
        "xmodel",
        type="animated" if animated else "rigid",
        scale=1,
        filename=f"zm_neighbors\\{name}.XMODEL_BIN",
        materials="".join(f"{slot}\r\n" for slot in slots),
        # Furniture uses clip_full brushes. The dog uses its actor hitbox.
        BulletCollisionLOD="None",
        ShadowLOD="Auto",
        dropLOD="Auto",
        lodPresets="custom",
        highLodDist=0,
        noCastShadow=int(name in NO_SHADOW),
    )


def _check_tiff(name, payload, *, alpha=False):
    """Validate single-page 8-bit RGB or straight-alpha RGBA TIFFs by strip."""
    if payload[:4] != b"II*\0" or len(payload) < 10:
        raise ValueError(f"Invalid TIFF header: {name}")
    directory = int.from_bytes(payload[4:8], "little")
    count = int.from_bytes(payload[directory : directory + 2], "little")
    end = directory + 2 + 12 * count
    if directory < 8 or not count or end + 4 > len(payload) or any(payload[end : end + 4]):
        raise ValueError(f"Invalid TIFF directory: {name}")
    tags = {}
    for i in range(count):
        row = directory + 2 + i * 12
        tag, kind, num, value = struct.unpack_from("<HHII", payload, row)
        if tag not in {256, 257, 258, 259, 262, 273, 277, 278, 279, 284, 338}:
            continue
        if tag in tags or kind not in (3, 4) or not 1 <= num <= 4096:
            raise ValueError(f"Invalid TIFF field {tag}: {name}")
        size = num * (2 if kind == 3 else 4)
        start = row + 8 if size <= 4 else value
        if start + size > len(payload):
            raise ValueError(f"Truncated TIFF field {tag}: {name}")
        tags[tag] = struct.unpack_from(f"<{num}{'H' if kind == 3 else 'I'}", payload, start)

    def scalar(tag, default=0):
        values = tags.get(tag, ())
        return values[0] if len(values) == 1 else default

    width, height = scalar(256), scalar(257)
    compression, rows = scalar(259, 1), scalar(278, height)
    channels = 4 if alpha else 3
    if (
        scalar(262) != 2
        or scalar(277) != channels
        or scalar(284, 1) != 1
        or tags.get(258) != (8,) * channels
        or tags.get(338) != ((2,) if alpha else None)
        or compression not in (1, 8, 32946)
        or not rows
        or any(dim not in {2**i for i in range(4, 13)} for dim in (width, height))
    ):
        mode = "RGBA" if alpha else "RGB"
        raise ValueError(f"Expected a power-of-two 8-bit {mode} TIFF (raw or Deflate): {name}")
    offsets, lengths = tags.get(273, ()), tags.get(279, ())
    if len(offsets) != len(lengths) or len(offsets) != (height + rows - 1) // rows:
        raise ValueError(f"Invalid TIFF strip count: {name}")
    for i, (offset, size) in enumerate(zip(offsets, lengths, strict=True)):
        expected = min(rows, height - i * rows) * width * channels
        if offset < 8 or not size or offset + size > len(payload):
            raise ValueError(f"Invalid TIFF strip {i}: {name}")
        data = payload[offset : offset + size]
        if compression != 1:
            decoder = zlib.decompressobj()
            try:
                data = decoder.decompress(data, expected + 1)
            except zlib.error as exc:
                raise ValueError(f"Damaged TIFF strip {i}: {name}") from exc
            if not decoder.eof or decoder.unused_data:
                raise ValueError(f"Invalid TIFF stream at strip {i}: {name}")
        if len(data) != expected:
            raise ValueError(f"Wrong TIFF strip size at strip {i}: {name}")


def runtime_assets(reserved=()):
    """Convert the complete live event set, checking each shared image only once."""
    models, textures, materials = {}, {}, {}
    for group in RUNTIME:
        for name, obj, image, spec in group.assets():
            if name in models or name in reserved:
                raise ValueError(f"Reserved asset name: {name}")
            if image is event_finishes.atlas():
                obj, bindings = event_finishes.bind(name, obj, spec)
                obj, bindings = event_finishes.with_contact(name, obj, bindings)
                if event_finishes.COLOR not in textures:
                    textures[event_finishes.COLOR] = image
                    textures[event_finishes.NORMAL] = event_finishes.normal_map()
                for binding in bindings.values():
                    color = binding["color"]
                    if color not in textures:
                        textures[color] = (event_finishes.ART / (color + ".tif")).read_bytes()
            else:
                paint = name + "_paint"
                if name.startswith("nb_m_rank_"):
                    # All thirteen ranks use the same printed sheet. Only
                    # the face UVs differ between the rigid XModels.
                    obj = obj.replace("usemtl " + paint + "\n", "usemtl " + playing_cards.MATERIAL + "\n")
                    paint = playing_cards.MATERIAL
                if textures.setdefault(paint, image) != image:
                    raise ValueError(f"Conflicting event texture: {paint}")
                bindings = {paint: {**spec, "color": paint}}
            for key, binding in bindings.items():
                if materials.setdefault(key, binding) != binding:
                    raise ValueError(f"Conflicting event finish: {key}")
            binary, slots, _ = xmodel(obj, name, bindings)
            models[name] = binary, slots
    if tuple(models) != RIGID_PROPS:
        raise ValueError("Runtime model set differs from the precache list")
    images, entries = _surfaces(materials)
    if images.keys() != textures.keys():
        raise ValueError("Runtime textures differ from the material bindings")
    conflicts = (images.keys() | materials.keys()) & (set(reserved) | models.keys())
    if conflicts:
        raise ValueError(f"Reserved event name: {sorted(conflicts)}")
    files, definitions = {}, []
    for name, (normal, alpha) in sorted(images.items()):
        _check_tiff(name, textures[name], alpha=alpha)
        files[f"{TEXTURES}/{name}.tif"] = textures[name]
        definitions.append(_image(name, normal, alpha=alpha))
    definitions.extend(entries)
    for name, (binary, slots) in models.items():
        files[f"{MODELS}/{name}.XMODEL_BIN"] = binary
        definitions.append(_model_entry(name, slots))
    # One 2D surface per final result keeps the client HUD below its visible
    # element limit even on a three-roll round with active supply meters.
    claimed = set(reserved) | models.keys() | images.keys() | materials.keys()
    for name, pixels in event_cards.textures():
        _asset(name)
        image = _asset(event_cards.image_name(name))
        if name in claimed or image in claimed:
            raise ValueError(f"Reserved event HUD name: {name}")
        claimed.update((name, image))
        _check_tiff(name, pixels, alpha=True)
        path = f"{TEXTURES}/{name}.tif"
        files[path] = pixels
        definitions.append(_entry(
            image, "image", baseImage=path.replace("/", "\\"), imageType="Texture",
            type="image", semantic="2d", coreSemantic="Linear4ch",
            compressionMethod="uncompressed", noPicMip=1, streamable=0,
            clampU=1, clampV=1, mipMode="Average", mipBase="1/1",
        ))
        definitions.append(_entry(
            name, "material", materialCategory="2d", materialType="2d_blend",
            # The native material importer requires a surface even for UI.
            surfaceType="plastic", colorMap=image, template="material.template", usage="<not in editor>",
        ))
    count = len(event_cards.MATERIALS)
    return files, definitions, len(materials) + count, len(images) + count


def convert(project: Path, art):
    """Build the complete local file set in memory. No filesystem writes."""
    placed = {e.fields.get("model", "") for e in art.entities if e.kind == "misc_model"}
    placed = {name for name in placed if name.startswith("nb_")}
    used = set(re.findall(r"\) (nb_[a-z0-9_]+) ", art.world.raw))
    if not placed and not used:
        return {}
    source = stage_map.safe_path(project, "art")
    materials = stage_markers.read_json(stage_map.safe_path(source, "materials.json"))
    catalog = stage_markers.read_json(stage_map.safe_path(source, "models.json"))
    images, entries = _surfaces(materials)
    if used - materials.keys():
        raise ValueError(f"Undefined brush finishes: {sorted(used - materials.keys())}")
    files = {}
    definitions = []
    for file, (normal, alpha) in sorted(images.items()):
        payload = stage_map.safe_path(source, f"textures/{file}.tif").read_bytes()
        _check_tiff(file, payload, alpha=alpha)
        files[f"{TEXTURES}/{file}.tif"] = payload
        definitions.append(_image(file, normal, alpha=alpha))
    definitions.extend(entries)
    models = set()
    total = 0
    for prop, record in sorted(catalog.items()):
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("models"), list)
            or not record["models"]
            or not isinstance(record.get("triangles"), int)
        ):
            raise ValueError(f"Invalid catalog entry {prop}")
        count = 0
        for name in record["models"]:
            _asset(name)
            if name in models:
                raise ValueError(f"Duplicate model {name}")
            models.add(name)
            obj = stage_map.safe_path(source, f"models/{name}.obj").read_text(encoding="ascii")
            binary, slots, triangles = xmodel(obj, name, materials)
            count += triangles
            files[f"{MODELS}/{name}.XMODEL_BIN"] = binary
            definitions.append(_model_entry(name, slots))
        if count != record["triangles"]:
            raise ValueError(
                f"Update the triangle count for {prop}: expected {record['triangles']}, got {count}"
            )
        total += count
    if placed != models:
        raise ValueError(f"Map/catalog mismatch for {sorted(placed ^ models)}. Run tools/build.py.")
    lab_images, lab_materials = _surfaces({
        malik.COAT: {"surface": "cloth", "color": malik.COAT, "normal": malik.NORMAL},
        malik.TRIM: {"surface": "cloth", "color": malik.TRIM},
    })
    if malik.MODEL in models or lab_images.keys() & (images.keys() | materials.keys()):
        raise ValueError("Labrador names are reserved for the animated actor")
    textures = malik.textures()
    if textures.keys() != lab_images.keys():
        raise ValueError("Labrador texture names differ from the material bindings")
    for name, blob in textures.items():
        _check_tiff(name, blob)
        files[f"{TEXTURES}/{name}.tif"] = blob
    definitions.extend(
        _image(name, normal, alpha=alpha) for name, (normal, alpha) in sorted(lab_images.items())
    )
    definitions.extend(lab_materials)
    definitions.append(_model_entry(malik.MODEL, (malik.COAT, malik.TRIM), animated=True))
    files[f"{MODELS}/{malik.MODEL}.XMODEL_BIN"] = labrador_model()
    models.add(malik.MODEL)
    additions, entries, surfaces, maps = runtime_assets(models | images.keys() | materials.keys() | lab_images.keys())
    files.update(additions)
    definitions.extend(entries)
    files[GDT] = "\n".join(["{", *definitions, "}", ""]).replace("\n", "\r\n").encode("ascii")
    print(
        f"Art OK: {len(catalog)} props, {len(placed)} rigid models, {total:,} source triangles, "
        f"one animated Lab, {len(RIGID_PROPS)} rigid runtime props, "
        f"{len(materials) + len(lab_materials) + surfaces} materials, "
        f"{len(images) + len(lab_images) + maps} images."
    )
    return files
