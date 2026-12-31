"""Optical falloff for the weather and light passes, baked with the HUD art."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _ice(rng, size):
    """Grow fine branching crystals near the periphery at twice output size."""
    w, h = size
    plate = Image.new("L", (w * 2, h * 2))
    pen = ImageDraw.Draw(plate)

    def needle(x, y, angle, length, strength, level):
        u, v = length * math.cos(angle), length * math.sin(angle)
        pen.line((x, y, x + u, y + v), fill=strength, width=level + 1)
        if level:
            for t in (.33, .54, .71):
                for side in (-1, 1):
                    bend = angle + side * rng.uniform(.87, 1.16)
                    span = length * (1 - t) * rng.uniform(.46, .88)
                    needle(x + u*t, y + v*t, bend, span, int(strength*.82), level - 1)

    for _ in range(410):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(.86, 1.44)
        x, y = w + math.cos(a)*w*r*.66, h + math.sin(a)*h*r*.75
        angle = a + math.pi + rng.uniform(-.54, .54)
        needle(x, y, angle, rng.uniform(16, 88), int(rng.integers(100, 256)), 2)
    soft = plate.filter(ImageFilter.GaussianBlur(2))
    layer = Image.blend(plate, soft, .3).resize(size, Image.Resampling.LANCZOS)
    return np.asarray(layer, float) / 255


def compose(name):
    """Bake the tint separately from the in-game fade and time of day."""
    w, h = (1024, 512) if name == "nb_lens_frost" else (512, 256)
    rng = np.random.default_rng(21491)
    y, x = np.mgrid[:h, :w]
    # A 1000 x 600 HUD element centered on the 480-high virtual screen.
    # Use the middle 16:9 area for art direction and leave room for wider views.
    x = ((x + .5) / w - .5) * (1000 / (240 * 16 / 9))
    y = ((y + .5) / h - .5) * (600 / 240)
    r = np.hypot(x, y)
    rim = 1 - np.exp(-.91 * r**2)

    def noise(cols, rows):
        coarse = rng.standard_normal((rows, cols)).astype("float32")
        field = Image.fromarray(coarse).resize((w, h), Image.Resampling.BICUBIC)
        return np.asarray(field, float)

    cloud = .52*noise(7, 6) + .26*noise(13, 14) + .15*noise(27, 23) + .07*noise(79, 60)
    if name == "nb_lens_night":
        # Preserve contrast near the reticle. Deepen the lower half and
        # keep the light overhead cooler for rain, nighttime and power cuts.
        rgb = (228 - 35*y, 240 - 32*y, 252 - 24*y)
        opacity = .68 + .36*rim + .045*y
    elif name == "nb_lens_eclipse":
        sun = np.exp(-.87*(x - .13)**2 - 2.8*(y + .65)**2)
        rgb = (208 + 47*sun - 82*y, 114 + 112*sun, 168 - 64*sun)
        opacity = .59 + .29*rim + .16*sun
    elif name == "nb_lens_mist":
        # Keep the moving clouds in world space. Only the diffuse scatter
        # is screen-aligned, with low, soft horizontal banks.
        bank = np.exp(-3.1 * (y - .29 + .07*cloud)**2)
        rgb = (237 + 12*bank, 243 + 10*bank, 254 + 0*x)
        opacity = .52 + .36*rim + .145*bank + .045*cloud
    elif name == "nb_lens_frost":
        ice = _ice(rng, (w, h))
        edge = np.clip((rim - .25) * 1.6, 0, 1)
        rgb = (244 - 33*edge + 70*ice, 251 - 15*edge + 38*ice, 255 + 0*x)
        opacity = .68 + .21*rim + edge*(.056*cloud + .24*ice)
    elif name == "nb_lens_rush":
        # The game's animated tint controls the pulse. No frame changes,
        # random noise updates or full-screen white flashes.
        rgb = (241 - 24*x, 242 + 16*y, 241 + 24*x)
        opacity = .14 + .97*rim
    else:
        raise ValueError(name)

    pixels = np.stack((*rgb, 255 * opacity), axis=-1)
    # Fine fixed dither spans one quantization step on shallow gradients.
    pixels += rng.uniform(-.5, .5, (h, w, 1))
    return Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
