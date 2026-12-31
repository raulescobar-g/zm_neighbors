"""Compose the original event cards and status panels from the studio renders.

Art authoring only. Run after render_event_art.py, with Pillow and NumPy and
--font pointing at the variable Noto Sans family (weight and width axes).
"""

from __future__ import annotations

import argparse
from functools import lru_cache
import json
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

if __package__:
    from . import bake_lenses
    from . import event_cards as cards
else:
    import bake_lenses
    import event_cards as cards


ICONS = cards.ART.parents[1] / "build" / "roll-icons"
# Work at 2x the stored size for thin text, masked corners and engraved lines.
SCALE = 2
MIXED, ADVERSE = (106, 207, 249), (252, 120, 86)
RARE, LEGEND = (211, 151, 254), (252, 192, 70)
STATUS = {"nb_stat_food": ("B02", (243, 178, 92)), "nb_stat_water": ("M08", (108, 195, 242)),
          "nb_stat_heat": ("B11", (246, 129, 94))}


def swatch(row):
    if row.weight == 1:
        return LEGEND
    if row.weight == 3:
        return RARE
    return MIXED if row.tier == 1 else ADVERSE


def background(w, h, accent):
    # Dark smoked metal, angled cuts at opposing corners, warm edge-light.
    size = (w*SCALE, h*SCALE)
    canvas = Image.new("RGBA", size)
    mask = Image.new("L", size)
    points = [(0, 11), (11, 0), (w-1, 0), (w-1, h-11), (w-11, h-1), (0, h-1)]
    shape = [(x*SCALE, y*SCALE) for x, y in points]
    ImageDraw.Draw(mask).polygon(shape, fill=241)
    rng = random.Random(211)
    grain = (max(0, min(255, round(rng.gauss(110, 28)))) for _ in range(w*h))
    gradient = Image.new("RGB", (w, h))
    # Keep fine dithering in the dark range, far below the lettering.
    pixels = []
    for i, noise in enumerate(grain):
        y, x = divmod(i, w)
        glow = max(0., 1 - ((x-h*.47)**2+(y-h*.59)**2)/(h*h*1.19))**2
        value = (noise - 110) / 14 + 7*(1-y/h)
        pixels.append(tuple(max(0, int(base+value+glow*c*.28)) for base,c in zip((9, 14, 19), accent)))
    gradient.putdata(pixels)
    canvas.paste(gradient.resize(size, Image.Resampling.BICUBIC))
    canvas.putalpha(mask)
    pen = ImageDraw.Draw(canvas)
    pen.line([*shape, shape[0]], (87, 92, 94, 197), width=SCALE)
    pen.line(shape[:2]+[(int(h*.9*SCALE), 0)], accent, width=4*SCALE)
    pen.line(shape[3:5]+[((w-h*.68)*SCALE, (h-1)*SCALE)], accent, width=4*SCALE)
    pen.line([(1, 11*SCALE), (1, (h-1)*SCALE)], accent, width=4*SCALE)
    return canvas


def pin(canvas, key, rect):
    with Image.open(ICONS / (key + ".png")) as image:
        image = image.convert("RGBA")
        icon = image.crop(image.getbbox())
    x, y, width, height = (int(v*SCALE) for v in rect)
    icon.thumbnail((width, height), Image.Resampling.LANCZOS)
    x += (width-icon.width)//2
    y += (height-icon.height)//2
    shadow = Image.new("RGBA", canvas.size)
    mask = Image.new("L", canvas.size)
    mask.paste(icon.getchannel("A"), (x+2*SCALE, y+3*SCALE))
    shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(3*SCALE)))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(icon, (x, y))


@lru_cache(maxsize=128)
def font(path, pixels, weight, width):
    face = ImageFont.truetype(str(path), pixels*SCALE)
    face.set_variation_by_axes([weight, width])
    return face


def lettering(canvas, path, text, x, center, span, size, weight, color, *, centered=False):
    pen = ImageDraw.Draw(canvas)
    for height in range(size, size-7, -1):
        for width in (93, 87, 80, 75, 69, 63):
            face = font(path, height, weight, width)
            if pen.textlength(text, font=face) <= span*SCALE:
                box = pen.textbbox((0, 0), text, font=face)
                top = center*SCALE - (box[1]+box[3])/2
                left = x*SCALE - ((box[0]+box[2])/2 if centered else 0)
                pen.text((left, top), text, font=face, fill=color)
                return
    raise ValueError("Card text needs a shorter caption: " + text)


def compose(name, path):
    if name in cards.LENSES:
        return bake_lenses.compose(name)
    if name in cards.CARDS:
        row = cards.CARDS[name]
        accent = swatch(row)
        canvas = background(512, 128, accent)
        pin(canvas, row.key, (10, 6, 120, 114))
        lettering(canvas, path, row.title.upper(), 143, 44, 350, 39, 820, accent)
        lettering(canvas, path, row.tip, 144, 89, 350, 25, 570, (245, 246, 244))
    elif name in cards.SCORES:
        columns = cards.SCORES[name]
        border = {"nb_read_lost": ADVERSE, "nb_read_win": (116, 224, 160),
                  "nb_read_rare": MIXED, "nb_read_epic": RARE}.get(name, LEGEND)
        canvas = background(512, 128, border)
        pen = ImageDraw.Draw(canvas)
        pen.line((32, 108, 992, 108), fill=(95, 86, 71, 242), width=SCALE)
        for x in (171, 341):
            pen.line((x*SCALE, 122, x*SCALE, 227), fill=(77, 82, 88, 243), width=SCALE)
        for i, label in enumerate(columns):
            x = 256 if len(columns) == 1 else (86, 256, 426)[i]
            width = 464 if len(columns) == 1 else 154
            lettering(canvas, path, label, x, 29, width, 26, 685, (238, 234, 220), centered=True)
    elif name in cards.SPIN:
        canvas = background(512, 128, (192, 175, 146))
        pin(canvas, name, (10, 6, 120, 114))
        lettering(canvas, path, "R O L L I N G", 144, 28, 350, 22, 710, (224, 187, 126))
    else:
        icon, accent = STATUS[name]
        canvas = background(256, 64, accent)
        pin(canvas, icon, (10, 6, 48, 49))
        lettering(canvas, path, cards.METERS[name].upper(), 65, 32, 108, 26, 715, (246, 246, 243))
    return canvas.resize(tuple(s//SCALE for s in canvas.size), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True, type=Path)
    args = parser.parse_args()
    cards.ART.mkdir(exist_ok=True, parents=True)
    records = {}
    for name in cards.MATERIALS:
        image = compose(name, args.font)
        path = cards.ART / (name + ".tif")
        image.save(path, compression="tiff_adobe_deflate")
        records[name] = cards.fingerprint(name, path.read_bytes())
    (cards.ART / "manifest.json").write_text(json.dumps(records, sort_keys=True, indent=2)+"\n", encoding="ascii")


if __name__ == "__main__":
    main()
