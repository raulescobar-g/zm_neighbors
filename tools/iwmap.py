"""Small, deterministic writer for Radiant Black brushwork (iwmap 4)."""

from __future__ import annotations

import math
import re
import uuid
from collections.abc import Iterable, Mapping, Sequence

NAMESPACE = uuid.UUID("c1a7a74a-206c-4f9f-a55f-b77366e6aace")
MATERIAL = re.compile(r"[a-zA-Z0-9_.\-/]+")
FACE_SUFFIX = "64 64 0 0 0 0 lightmap_gray 16384 16384 0 0 0 0"


def guid(key: str) -> str:
    """Stable editor IDs make regenerated map files reviewable."""
    return "{" + str(uuid.uuid5(NAMESPACE, key)).upper() + "}"


def num(value: float) -> str:
    if not math.isfinite(value):
        raise ValueError("Expected a finite coordinate")
    value = round(value, 4)
    return f"{value:.4f}".rstrip("0").rstrip(".") if value else "0"


def vector(xyz: Iterable[float]) -> str:
    return " ".join(map(num, xyz))


def box(
    bounds: Sequence[float], material: str, *, key: str | None = None, faces: Mapping[str, str] | None = None
) -> str:
    """Return the complete brush. Coordinates are (west, south, low, east, north, high)."""
    if len(bounds) != 6 or any(not math.isfinite(v) for v in bounds):
        raise ValueError(f"Invalid bounds: {bounds}")
    if any(round(bounds[i], 4) >= round(bounds[i + 3], 4) for i in range(3)):
        raise ValueError(f"Degenerate brush: {bounds}")
    # Cube corners are the three bits XYZ (bit zero selects east). Radiant's
    # plane normals point into the solid. Preserve winding for every face.
    corners = [vector(bounds[k + 3 * ((index >> k) & 1)] for k in range(3)) for index in range(8)]
    sides = {
        "bottom": (0, 1, 2),
        "top": (4, 6, 5),
        "west": (0, 2, 4),
        "east": (1, 5, 3),
        "south": (0, 4, 1),
        "north": (2, 3, 6),
    }
    if faces and set(faces) - sides.keys():
        raise ValueError("Unknown brush face")
    brush_id = guid(key or f"box/{vector(bounds)}/{material}/{sorted((faces or {}).items())}")
    result = ["{", f' guid "{brush_id}"']
    for side, indices in sides.items():
        surface = (faces or {}).get(side, material)
        if not MATERIAL.fullmatch(surface):
            raise ValueError(f"Invalid material: {surface}")
        plane = " ".join(f"( {corners[i]} )" for i in indices)
        result.append(f" {plane} {surface} {FACE_SUFFIX}")
    return "\n".join([*result, "}", ""])


def entity(key: str, classname: str, values: Mapping[str, str], brushes: Iterable[str] = ()) -> str:
    result = ["{", f'guid "{guid(key)}"']
    for name, value in {"classname": classname, **values}.items():
        if any(c in name + value for c in '"\n\r'):
            raise ValueError(f"Invalid field in {key}")
        result.append(f'"{name}" "{value}"')
    for i, brush in enumerate(brushes):
        result += [f"// brush {i}", brush.rstrip()]
    result.append("}")
    return "\n".join(result) + "\n"


def write_map(entities: Iterable[str]) -> str:
    header = 'iwmap 4\n"script_startingnumber" 0\n"000_Global" flags expanded active\n'
    return header + "".join(f"// entity {i}\n{body}" for i, body in enumerate(entities))


def prism(bounds: Sequence[float], material: str, form: str, *, key: str) -> str:
    """Extrude a convex profile with inward-facing planes along a world axis."""
    if not MATERIAL.fullmatch(material):
        raise ValueError(f"Invalid material: {material}")
    if form == "cabin":
        # Cross-section through the rear glass, roof and windshield, in Z/X.
        axis = 1
        polygon = [(0, 0), (1, 0.21), (1, 0.76), (0, 1)]
    elif form in ("round_x", "round_y", "round_z"):
        axis = "xyz".index(form[-1])
        polygon = [
            (0.5 + 0.5 * math.cos(i * math.pi / 4), 0.5 + 0.5 * math.sin(i * math.pi / 4)) for i in range(8)
        ]
    else:
        raise ValueError(f"Unknown profile: {form}")
    i, j = (axis + 1) % 3, (axis + 2) % 3

    def point(p, end):
        xyz = list(bounds[:3])
        for side, t in zip((i, j), p, strict=True):
            xyz[side] += t * (bounds[side + 3] - bounds[side])
        xyz[axis] = bounds[axis + 3 * end]
        return vector(xyz)

    bottom = [point(p, 0) for p in polygon]
    top = [point(p, 1) for p in polygon]
    faces = [(bottom[0], bottom[1], bottom[2]), (top[0], top[2], top[1])]
    faces.extend((bottom[k - 1], top[k - 1], bottom[k]) for k in range(len(polygon)))
    lines = ["{", f' guid "{guid(key)}"']
    for face in faces:
        lines.append(" " + " ".join(f"( {p} )" for p in face) + f" {material} {FACE_SUFFIX}")
    return "\n".join([*lines, "}", ""])
