#!/usr/bin/env python3
"""Cuts the bush for hide and seek out of its picture, and makes the bushes the game uses.

    python3 make_bushes.py              # writes bush_1.webp ... bush_3.webp (and .import files) next to this folder
    python3 make_bushes.py --look FILE  # also draws every bush side by side on a grey board, to look at

The picture (reference.webp, 1200 x 896) is a grass bush on a black background, with no
transparency. Black is not a colour that can simply be keyed out here: the blades at the
bottom and in the shadows are a very dark green, close to black. So the cut-out is done in two
parts:

1. The body of the bush. Every pixel brighter than a low threshold is grass. That shape is
   closed a little (grown and shrunk again, so narrow gaps between the blades join up) and its
   holes filled. Well inside that shape everything is solid: black showing between the blades
   there is the shade inside the bush, and becomes a very dark green.
2. The edges and the thin blade tips. Near the outline, the picture is grass laid over black.
   A pixel there is "a" parts grass and (1 - a) parts black, so its colour is a times the grass
   colour. "a" is taken from how bright the pixel is, and the grass colour is the pixel's colour
   divided by "a". That leaves no black fringe round the blades.

From the one cut-out it makes three bushes that do not look the same: the whole bush; a
smaller, rounder one, cropped from the middle and a little yellower; and a tall, narrow one,
cropped and a little darker and bluer. The game mirrors and scales them too, so up to six
bushes on the floor never look identical.

Needs numpy and pillow. This folder starts with "_" and holds a .gdignore, so the app and Godot
do not load anything from it, and it is not part of the builds.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
# The widest a bush is saved at, in pixels. The game draws a bush about 1.4 times a buddy's
# height across, and buddies are seldom over 300 pixels tall.
WIDTH = 480
SOLID_FROM = 44   # brightest channel at or above this: grass, solid
CLEAR_BELOW = 6   # brightest channel at or below this: the black background
CLOSE_BY = 3      # gaps up to twice this wide between the blades count as inside the bush
CORE_DEPTH = 30   # how far inside the outline (in the picture's pixels) the bush is solid
SHADE = np.array([10.0, 34.0, 16.0], np.float32)  # the shade deep inside the bush


def grow(mask, by):
    return np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * by + 1))) > 127


def shrink(mask, by):
    return np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(2 * by + 1))) > 127


def fill_holes(mask):
    """The shape with every hole in it filled: whatever the outside cannot reach is inside."""
    pad = np.pad(mask, 1).astype(np.uint8) * 255
    board = Image.fromarray(pad).copy()  # (a copy: newer Pillow makes a view, which floodfill cannot change)
    ImageDraw.floodfill(board, (0, 0), 128)
    outside = np.asarray(board) == 128
    return ~outside[1:-1, 1:-1]


def cut_out(picture):
    rgb = np.asarray(picture.convert("RGB"), dtype=np.float32)
    bright = rgb.max(axis=2)
    grass = bright >= SOLID_FROM
    # Close the shape a little (grown, then shrunk by as much: gaps a few pixels wide between
    # the blades join up), and fill what is left inside. Only well inside it is the bush solid.
    body = fill_holes(shrink(grow(grass, CLOSE_BY), CLOSE_BY))
    core = shrink(body, CORE_DEPTH)
    # Grass over black (see above): the share of grass from how bright the pixel is.
    a = np.clip((bright - CLEAR_BELOW) / float(SOLID_FROM - CLEAR_BELOW), 0.0, 1.0)
    colour = np.where(a[..., None] > 0.0, rgb / np.maximum(a[..., None], 1e-3), 0.0)
    # Deep inside, the black that shows between the blades is the shade inside the bush: it is
    # kept solid, a very dark green, so the desktop does not show through the middle of a bush.
    shade = rgb * a[..., None] + SHADE * (1.0 - a[..., None])
    colour = np.where(core[..., None], shade, colour)
    a = np.where(core, 1.0, a)
    # Specks well away from the bush are dropped (the picture has none, but a rebuilt one might).
    a = np.where(grow(body, 24), a, 0.0)
    colour = np.clip(colour, 0.0, 255.0)
    rgba = np.dstack([colour, a * 255.0]).round().astype(np.uint8)
    image = Image.fromarray(rgba, "RGBA")
    return image.crop(image.getbbox())


def tinted(image, r, g, b):
    """The bush with its colours multiplied by r, g and b (1 = unchanged)."""
    px = np.asarray(image, dtype=np.float32).copy()
    px[..., 0] *= r
    px[..., 1] *= g
    px[..., 2] *= b
    return Image.fromarray(np.clip(px, 0, 255).round().astype(np.uint8), "RGBA")


def cropped(image, left, right, top):
    """Part of the bush: from [left] to [right] of its width, and from [top] of its height down.
    Blades cut off at the sides fade out along a dome (wide at the bottom, narrower towards the
    top), so the smaller bush is round like the whole one, not cut off in straight lines."""
    w, h = image.size
    part = image.crop((round(w * left), round(h * top), round(w * right), h))
    pw, ph = part.size
    px = np.asarray(part, dtype=np.float32).copy()
    x = (np.arange(pw, dtype=np.float32) + 0.5) / pw * 2.0 - 1.0          # -1 at the left, 1 at the right
    y = 1.0 - (np.arange(ph, dtype=np.float32) + 0.5) / ph               # 0 at the bottom, 1 at the top
    # Half an ellipse standing on the bottom edge, a little wider than the part at the bottom.
    reach = 1.04 * np.sqrt(np.clip(1.0 - (y[:, None] / 1.12) ** 2, 0.0, 1.0))
    inside = (reach - np.abs(x[None, :])) / 0.16                           # 0 on the dome's edge, 1 well inside
    px[..., 3] *= np.clip(inside, 0.0, 1.0) ** 1.5
    part = Image.fromarray(px.round().astype(np.uint8), "RGBA")
    return part.crop(part.getbbox())


def sized(image, scale):
    w, h = image.size
    return image.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)


def bushes(whole):
    # All three at the same scale, so the blades are as wide in each.
    scale = WIDTH / float(whole.size[0])
    return [
        sized(whole, scale),
        sized(tinted(cropped(whole, 0.12, 0.88, 0.0), 1.08, 1.02, 0.85), scale),
        sized(tinted(cropped(whole, 0.24, 0.76, 0.0), 0.86, 0.94, 1.05), scale),
    ]


def main(args):
    whole = cut_out(Image.open(HERE / "reference.webp"))
    made = bushes(whole)
    for i, bush in enumerate(made, start=1):
        path = OUT / ("bush_%d.webp" % i)
        bush.save(path, "WEBP", lossless=False, quality=90, alpha_quality=100, method=6)
        (OUT / ("bush_%d.webp.import" % i)).write_text("[remap]\n\nimporter=\"keep\"\n")
        print("%s: %d x %d" % (path.name, bush.size[0], bush.size[1]))
    if "--look" in args:
        target = Path(args[args.index("--look") + 1])
        gap = 20
        board = Image.new("RGBA", (sum(b.size[0] for b in made) + gap * (len(made) + 1),
                max(b.size[1] for b in made) + 2 * gap), (128, 128, 128, 255))
        x = gap
        for bush in made:
            board.alpha_composite(bush, (x, board.size[1] - gap - bush.size[1]))
            x += bush.size[0] + gap
        white = Image.new("RGBA", board.size, (250, 250, 250, 255))
        x = gap
        for bush in made:
            white.alpha_composite(bush, (x, white.size[1] - gap - bush.size[1]))
            x += bush.size[0] + gap
        both = Image.new("RGBA", (board.size[0], board.size[1] * 2))
        both.paste(board, (0, 0))
        both.paste(white, (0, board.size[1]))
        both.save(target)


if __name__ == "__main__":
    main(sys.argv[1:])
