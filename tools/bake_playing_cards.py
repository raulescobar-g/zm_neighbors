"""Author the small, two-way printed cards dealt at the bedroom table.

Run with Pillow and the same variable Noto Sans file as bake_roll_cards.py.
The game installer reads the finished RGB sheet and has no font dependency.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

if __package__:
    from . import playing_cards as cards
else:
    import playing_cards as cards

S = 3
W, H = 224 * S, 316 * S
INK, RED, GOLD = "#101b32", "#be1532", "#b17c2c"
PAPER = "#fff8e7"
SUITS = ("spade", "diamond", "club", "heart")


def pip(draw, suit, x, y, radius, color, inverted=False):
    def point(a, b):
        return (round(S * (x + radius * a)), round(S * (y + radius * b * (-1 if inverted else 1))))

    def disc(a, b, r):
        p, q = point(a, b)
        d = int(S * r * radius)
        draw.ellipse((p - d, q - d, p + d, q + d), color)

    def shape(*points):
        draw.polygon([point(*p) for p in points], color)

    if suit == "diamond":
        shape((0, -1.15), (.85, 0), (0, 1.15), (-.85, 0))
    elif suit == "heart":
        disc(-.43, -.34, .54)
        disc(.43, -.34, .54)
        shape((-.87, -.04), (.87, -.04), (0, 1.04))
    else:
        shape((0, -.2), (-.2, .8), (-.45, 1), (.45, 1), (.2, .8))
        if suit == "club":
            disc(0, -.5, .55)
            disc(-.49, .19, .51)
            disc(.49, .19, .51)
        else:
            shape((0, -1.1), (.84, -.16), (0, .31), (-.84, -.16))
            disc(-.45, .17, .51)
            disc(.45, .17, .51)


def label(layer, font, letter, x, y, size, ink):
    draw = ImageDraw.Draw(layer)
    face = ImageFont.truetype(str(font), int(size * S))
    face.set_variation_by_axes([815, 76])
    a, b, c, d = draw.textbbox((0, 0), letter, font=face)
    draw.text((round(x*S - (a+c)/2), round(y*S - (b+d)/2)), letter, fill=ink, font=face)


def corner(font, rank, suit, ink):
    patch = Image.new("RGBA", (W, H))
    letter = {1: "A", 11: "J", 12: "Q", 13: "K"}.get(rank, str(rank))
    label(patch, font, letter, 26, 33, 43 if rank == 10 else 51, ink)
    pip(ImageDraw.Draw(patch), suit, 26, 74, 14, ink)
    return patch


def court(im, font, rank, suit, ink):
    # Two crowns mirror one another above and below the large rank. Their
    # silhouettes stay legible at the table's short viewing distance.
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((53*S, 25*S, 171*S, 291*S), 20*S, INK, GOLD, 3*S)
    half = Image.new("RGBA", (W, H))
    pen = ImageDraw.Draw(half)
    pen.polygon([(x*S, y*S) for x, y in (
        (66, 53), (92, 75), (112, 43), (132, 75), (158, 53),
        (145, 99), (79, 99))], GOLD)
    pen.rectangle((79*S, 104*S, 145*S, 110*S), fill=PAPER)
    pip(pen, suit, 112, 81, 13, PAPER)
    im.paste(half, mask=half)
    flip = half.transpose(Image.Transpose.ROTATE_180)
    im.paste(flip, mask=flip)
    draw.rounded_rectangle((58*S, 117*S, 166*S, 199*S), 21*S, PAPER)
    label(im, font, ("J", "Q", "K")[rank - 11], 112, 158, 90, ink)


def face(font, rank):
    im = Image.new("RGB", (W, H), PAPER)
    pen = ImageDraw.Draw(im)
    suit = SUITS[(rank - 1) % len(SUITS)]
    ink = INK if suit in ("spade", "club") else RED
    patch = corner(font, rank, suit, ink)
    im.paste(patch, mask=patch)
    patch = patch.transpose(Image.Transpose.ROTATE_180)
    im.paste(patch, mask=patch)
    if rank > 10:
        court(im, font, rank, suit, ink)
    elif rank == 1:
        pen.ellipse((44*S, 69*S, 180*S, 247*S), outline=GOLD, width=3*S)
        pip(pen, suit, 112, 158, 62, ink)
        pip(pen, "diamond", 112, 158, 15, GOLD)
    else:
        rows = (0, 0, 0, 0, 2, 2, 3, 3, 3, 4, 4)[rank]
        middle = {2: (55, 261), 3: (55, 158, 261), 5: (158,), 7: (106,),
                  8: (106, 210), 9: (158,), 10: (87, 229)}.get(rank, ())
        stamps = [(112, y) for y in middle]
        stamps.extend((x, 55 + 206 * i / (rows - 1)) for i in range(rows) for x in (72, 152))
        assert len(stamps) == rank
        for x, y in stamps:
            pip(pen, suit, x, y, 36 if rank <= 3 else 25, ink, y > 158)
    return im


def reverse():
    back = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(back)
    draw.rounded_rectangle((9*S, 9*S, W-9*S, H-9*S), 15*S, INK, GOLD, 5*S)
    for outer in (115, 84):
        for k in range(16):
            a = math.tau * k / 16
            b = a + math.pi / 16
            c = a + math.pi / 8
            shape = [(round(S * (112 + .68*r*math.cos(t))), round(S * (158 + r*math.sin(t))))
                     for r, t in ((outer, a), (48, b), (outer, c), (36, b))]
            draw.polygon(shape, GOLD if outer == 115 else PAPER)
    pip(draw, "diamond", 112, 158, 32, GOLD)
    return back


def render(font):
    side = cards.TILE
    trim = side - cards.MARGIN * 2
    sheet = Image.new("RGB", (side*4, side*4), PAPER)
    for tile in range(14):
        print_side = face(font, tile+1) if tile < 13 else reverse()
        x = side * (tile % 4) + cards.MARGIN
        y = side * (tile // 4) + cards.MARGIN
        sheet.paste(print_side.resize((trim, trim), Image.Resampling.LANCZOS), (x, y))
    # Cut edge of the stock in tile 14. Tile 15 remains blank.
    pen = ImageDraw.Draw(sheet)
    for i, color in enumerate(("#f1daba", "#dec18d", "#ffefcd", "#edd4ad", "#d4b784")):
        y = side*3 + i*side//5
        pen.rectangle((side*2, y, 3*side-1, y+side//5), fill=color)
    return sheet


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True, type=Path)
    render(parser.parse_args().font).save(cards.ART, compression="tiff_adobe_deflate")
