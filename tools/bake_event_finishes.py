"""Rebake the event TIFFs. Only art authoring uses Pillow and NumPy.

Use the apartment's existing CC0 scans and synthesize the enamel, brushed
metal and fine scuffs locally. No downloaded inputs or game files.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

if __package__:
    from . import event_finishes as finishes
    from .event_mesh import PALETTE
else:
    import event_finishes as finishes
    from event_mesh import PALETTE


TILE = 256
# Keep the high-saturation cue colors recognizable while retaining highlight
# headroom on light-colored surfaces in the sunlit courtyard.
BASE = {
    "ink": (27, 29, 34), "coal": (49, 51, 54), "steel": (112, 120, 126),
    "silver": (184, 190, 192), "paper": (230, 218, 194), "white": (224, 227, 223),
    "brass": (183, 130, 63), "sun": (244, 185, 55), "clay": (152, 72, 51),
    "teak": (131, 73, 44), "walnut": (87, 52, 36), "oak": (178, 132, 78),
    "cedar": (157, 99, 69), "felt": (23, 94, 66), "red": (189, 38, 41),
    "orange": (225, 95, 27), "blue": (46, 101, 182), "navy": (33, 44, 69),
    "lime": (156, 207, 71), "cyan": (74, 205, 224), "leaf": (74, 130, 61),
    "pine": (35, 70, 45), "mint": (117, 183, 128), "pink": (214, 68, 136),
    "violet": (133, 72, 182), "peach": (230, 163, 107),
}
WOODS = {"teak": ("walnut_red", "oak_n"), "oak": ("oak", "oak_n"),
         "walnut": ("walnut", "walnut_n"), "cedar": ("pecan", "pale_n")}


def sample(name):
    path = finishes.ART.parent / "textures" / ("nb_" + name + ".tif")
    with Image.open(path) as source:
        return np.array(source.convert("RGB").resize((TILE, TILE), Image.Resampling.LANCZOS), float)


def center(a):
    return a - a.mean(axis=(0, 1))


def variations(rng, x, y):
    noise = rng.standard_normal((y, x)).astype("float32")
    enlarged = Image.fromarray(noise).resize((TILE, TILE), Image.Resampling.BICUBIC)
    return center(np.asarray(enlarged, float))


def scuffs(rng, count):
    # Fine broken scratches in several directions, with shallow raised edges.
    mask = Image.new("L", (TILE, TILE))
    pen = ImageDraw.Draw(mask)
    for _ in range(count):
        x, y = rng.uniform(0, TILE, 2)
        a = rng.uniform(-1.5, 1.5)
        length = rng.exponential(9) + 3
        pen.line((x, y, x + np.cos(a)*length, y + np.sin(a)*length), int(rng.integers(52, 208)))
    return np.array(mask.filter(ImageFilter.GaussianBlur(.55)), float) / 255


def swatch(name, base, rng):
    large = variations(rng, 6, 6)
    wear = variations(rng, 43, 43)
    speckle = variations(rng, 235, 235)
    patina = np.zeros((TILE, TILE, 3))
    normals = np.zeros_like(patina[:, :, :2])
    if name in WOODS:
        color, relief = WOODS[name]
        patina = center(sample(color)) * (1.24 if name != "oak" else 1.04)
        normals = center(sample(relief)[:, :, :2]) * 1.7
        shade = large * 1.9 + speckle * 1.2
    elif name in {"steel", "silver", "brass"}:
        streaks = variations(rng, 5, 256)
        scratches = scuffs(rng, 65)
        shade = 3.3*large + 2.2*wear + 4.3*streaks + 1.2*speckle - 29*scratches
        if name == "brass":
            oxide = np.maximum(0, large + wear*.45 - .64)
            patina = oxide[:, :, None] * (-17, -8, 4)
    elif name in {"ink", "coal", "felt", "denim", "paper"}:
        cloth = name in {"felt", "denim", "paper"}
        relief = {"felt": "woven_n", "denim": "linen_n", "paper": "linen_n"}.get(name, "hide_n")
        normals = center(sample(relief)[:, :, :2]) * (1.1 if cloth else .56)
        shade = 1.35*large + 1.35*wear + 1.2*speckle + (.42 if cloth else .25)*normals[:, :, 0]
        if name == "felt":
            shade += center(sample("carpet")[:, :, 0]) * .11
    elif name in {"sand", "dust", "clay"}:
        patina = center(sample("concrete" if name == "clay" else "slab")) * .65
        normals = center(sample("slab_n")[:, :, :2]) * 1.6
        shade = 3.4*large + 1.8*wear + 5*speckle
    elif name == "leaf":
        patina = center(sample("leaf")) * .29
        normals = center(sample("leaf_n")[:, :, :2]) * .71
        shade = large*3 + wear + speckle*1.4
    else:
        # Coated panels have broad color variation and a subtle orange peel.
        shade = large*1.8 + wear*1.15 + speckle*1.38 - scuffs(rng, 22)*18
        if name in {"cream", "white"}:
            patina = center(sample("quartz")) * .64
    color = np.array(BASE.get(name, base)) + patina + shade[:, :, None]
    dy, dx = np.gradient(shade)
    normals += np.stack((-dx, dy), axis=2) * .89
    normal = np.dstack((normals, np.full_like(shade, 127.5)))
    normal = 127.5 + normal * (127.5 / np.linalg.norm(normal, axis=2, keepdims=True))
    return color, normal


def contact_sheet():
    """Diffuse shadow with a soft outer edge, one box footprint and one oval."""
    image = np.zeros((128, 256, 4), dtype=np.uint8)
    image[:, :, :3] = (19, 17, 18)
    y, x = (np.indices((128, 128)) + .5) / 64 - 1
    for i, n in enumerate((6, 2)):
        radius = (x**n + y**n)**(1/n)
        t = np.clip((radius-.28)/.71, 0, 1)
        alpha = 151 * (1 - t*t*(3-2*t))
        image[:, i*128:(i+1)*128, 3] = np.rint(alpha)
    return image


def window_tint():
    """A continuous cool horizon reflected across a curved band of smoked glass."""
    y, x = np.indices((256, 512))
    angle = (x+.5) * np.pi/256
    v = (y+.5) / 256
    # Vertical mullions and a warm overhang break the broad sky reflection.
    height = v + .066*np.sin(3*angle + .5) + .035*np.cos(angle)
    sky = np.clip((.66-height)*3.7, 0, 1)
    sky *= np.clip((height+.09)*4.8, .2, 1)
    overhang = np.exp(-((height-.18)/.035)**2)
    bands = np.exp(-((np.cos(angle*6+v*.11)-.15)/.19)**2)
    glare = np.maximum(0, np.sin(angle*4 + .19*v))**15
    dust = np.random.default_rng(529).normal(0, 1.15, sky.shape)
    reflection = (sky*(1-bands*.50) + .39*overhang + .71*glare*(1-v))
    glass = (23, 30, 37) + reflection[:, :, None]*(49, 66, 79)
    glass += (11*np.exp(-((height-.70)/.065)**2) + dust)[:, :, None]
    return np.clip(np.rint(glass), 0, 255).astype(np.uint8)


def bake():
    tables = [np.zeros((TILE*4, TILE*8, 3), dtype=np.uint8) for _ in range(2)]
    for i, (name, base) in enumerate(PALETTE.items()):
        x, y = (i % 8) * TILE, (3 - i // 8) * TILE
        for image, tile in zip(tables, swatch(name, base, np.random.default_rng(15150+i)), strict=True):
            image[y:y+TILE, x:x+TILE] = np.clip(np.rint(tile), 0, 255).astype(np.uint8)
    finishes.ART.mkdir(exist_ok=True)
    for name, pixels in ((finishes.COLOR, tables[0]), (finishes.NORMAL, tables[1]),
                         (finishes.CONTACT, contact_sheet()), (finishes.WINDOW, window_tint())):
        Image.fromarray(pixels).save(finishes.ART / (name + ".tif"), compression="tiff_adobe_deflate")


if __name__ == "__main__":
    bake()
