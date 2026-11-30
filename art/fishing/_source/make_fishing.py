#!/usr/bin/env python3
"""Cuts the pond, the old boot and the coin for fishing out of their pictures.

    python3 make_fishing.py              # writes pond.webp, boot.webp and coin_16x1.webp (and .import files) next to this folder
    python3 make_fishing.py --look FILE  # also draws them side by side on a grey board, to look at

The three pictures (reference_pond.webp, reference_boot.webp and reference_coin.webp, each
1200 x 896) are on a black background, with no transparency. Each is cut out its own way:

- The pond, like the bushes (art/bushes/_source/make_bushes.py): every pixel bright enough is
  water, bank or grass; that shape is closed a little and its holes filled, and well inside it
  everything is solid (the dark rim and the shade in the water are kept, so a desktop never
  shows through the pond). Near the outline a pixel is taken as the pond laid over black: how
  much pond comes from how bright it is, and its colour is divided by that, so no black fringe
  is left round the grass. Specks far from the pond are dropped.
- The boot: the largest solid shape, closed and filled, then opened (shrunk and grown back by
  BOOT_OPEN pixels): whatever is thinner than that goes, which is the grass by its heel and the
  bright rim of its shadow, while the boot itself, much thicker, keeps its shape. It is then
  grown by a pixel so its dark outline is kept, and its edge softened by a pixel. Its shadow on
  the ground is left out: the app draws a shadow of its own, under wherever the boot is.
- The coin: a circle, found from the bright part of the picture, with a smooth edge. Its
  shadow is left out too. From its face the coin's turn is made: COIN_FRAMES frames of a whole
  turn about its upright axis, the face narrowing to its rim and the back (the face mirrored,
  a little darker) coming round, with the rim showing in between. The app shows these while a
  coin spins in the air, and the face alone, turned, while it rolls.

The script also prints the boot's outline for the physics (BOOT_HULL in engine/fishing_catch.gd),
which is made from the cut-out and must be pasted there again if the boot ever changes. Its sole
is made flat: the picture is seen a little from above, so the bottom of the heel is higher in it
than the front of the sole, and a boot resting on that outline would rock back onto its heel.

Needs numpy and pillow. This folder starts with "_" and holds a .gdignore, so the app and Godot
do not load anything from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
# The widest each is saved at, in pixels. The game draws a pond about 1.6 times a buddy's height
# across, a boot about 0.45 and a coin about 0.22 (buddies are seldom over 300 pixels tall), and
# smaller copies are made for drawing them small, so these leave room to spare.
POND_WIDTH = 640
BOOT_WIDTH = 256
COIN_SIZE = 128          # the coin's face, across
COIN_FRAMES = 16         # frames of one whole turn
COIN_EDGE = 0.1          # how thick the coin is, in its widths
COIN_BACK = 0.82         # how much darker its back is than its face

POND_SOLID_FROM = 30     # brightest channel at or above this: pond, bank or grass, solid
POND_CLEAR_BELOW = 6     # at or below this: the black background
POND_CORE_DEPTH = 10     # how far inside the outline (in the picture's pixels) the pond is solid
POND_SHADE = np.array([6.0, 18.0, 26.0], np.float32)   # the dark water between the ripples
BOOT_SOLID_FROM = 40     # the boot is at least this bright (most of its shadow is darker)
BOOT_OPEN = 7            # anything thinner than twice this (in the picture's pixels) is not the boot
SOLE_FROM = 0.33         # corners of the outline lower than this (in the boot's heights from its
                         # middle) behind its lowest one are on its sole: see flat_sole()
COIN_SOLID_FROM = 50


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


def box_sum(a):
    """Each pixel's sum over its 3 x 3 neighbourhood (the picture's edge counts as empty)."""
    p = np.pad(a, [(1, 1), (1, 1)] + [(0, 0)] * (a.ndim - 2))
    h, w = a.shape[:2]
    return sum(p[y:y + h, x:x + w] for y in range(3) for x in range(3))


def carried_out(rgb, known, steps=24):
    """[rgb] with every pixel outside [known] given the colour of the known pixels nearest it,
    carried out ring by ring for [steps] rings, and past that their average. Then no pixel at
    the edge, nor any that cannot be seen at all, keeps the black of the background: an edge
    softened into the black would ring the catch with a dark line, and so would the app's
    smaller copies of the picture (its mipmaps), which mix in the colour of the pixels round it
    even where they cannot be seen."""
    colour = np.where(known[..., None], rgb, 0.0).astype(np.float32)
    k = known.astype(np.float32)
    for _ in range(steps):
        if k.min() > 0.0:
            break
        weight = box_sum(k)
        more = (k == 0.0) & (weight > 0.0)
        colour[more] = (box_sum(colour * k[..., None])[more]) / weight[more][:, None]
        k[more] = 1.0
    if k.min() == 0.0:
        colour[k == 0.0] = colour[k > 0.0].mean(axis=0)
    return colour


def bled(image):
    """[image] with the colour of every pixel that cannot be seen (alpha 0) carried out from the
    pixels that can: see carried_out(). How see-through each pixel is stays as it was."""
    px = np.asarray(image.convert("RGBA"), dtype=np.float32)
    rgb = carried_out(px[..., :3], px[..., 3] > 0.0)
    rgb = np.where(px[..., 3:4] > 0.0, px[..., :3], rgb)
    return Image.fromarray(np.dstack([rgb, px[..., 3]]).round().clip(0, 255).astype(np.uint8), "RGBA")


def largest_part(mask, step=4):
    """The biggest connected part of the shape. The parts are found on a copy [step] times
    smaller (a part joined there by a thread under [step] pixels wide counts as joined), and the
    biggest is then taken from the shape at full size."""
    h, w = mask.shape
    small = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(
        (max(1, w // step), max(1, h // step)), Image.BOX)) > 0
    sh, sw = small.shape
    label = np.zeros(small.shape, np.int32)
    sizes = [0]
    for y0 in range(sh):
        for x0 in range(sw):
            if not small[y0, x0] or label[y0, x0]:
                continue
            n = len(sizes)
            label[y0, x0] = n
            todo, count = [(y0, x0)], 0
            while todo:
                y, x = todo.pop()
                count += 1
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < sh and 0 <= xx < sw and small[yy, xx] and not label[yy, xx]:
                        label[yy, xx] = n
                        todo.append((yy, xx))
            sizes.append(count)
    if len(sizes) == 1:
        return mask
    biggest = int(np.argmax(sizes))
    keep = Image.fromarray((label == biggest).astype(np.uint8) * 255).resize((w, h), Image.NEAREST)
    keep = np.asarray(keep.filter(ImageFilter.MaxFilter(2 * step + 1))) > 127
    return mask & keep


def cut_pond(picture):
    rgb = np.asarray(picture.convert("RGB"), dtype=np.float32)
    bright = rgb.max(axis=2)
    pond = bright >= POND_SOLID_FROM
    body = fill_holes(shrink(grow(pond, 4), 4))
    water = largest_part(body)
    core = shrink(water, POND_CORE_DEPTH)
    a = np.clip((bright - POND_CLEAR_BELOW) / float(POND_SOLID_FROM - POND_CLEAR_BELOW), 0.0, 1.0)
    colour = np.where(a[..., None] > 0.0, rgb / np.maximum(a[..., None], 1e-3), 0.0)
    shade = rgb * a[..., None] + POND_SHADE * (1.0 - a[..., None])
    colour = np.where(core[..., None], shade, colour)
    a = np.where(core, 1.0, a)
    # The grass and pebbles on the bank are kept; specks far from the pond are not.
    a = np.where(grow(water, 40), a, 0.0)
    colour = np.clip(colour, 0.0, 255.0)
    image = Image.fromarray(np.dstack([colour, a * 255.0]).round().astype(np.uint8), "RGBA")
    return image.crop(image.getbbox())


def cut_boot(picture):
    rgb = np.asarray(picture.convert("RGB"), dtype=np.float32)
    bright = rgb.max(axis=2)
    closed = fill_holes(shrink(grow(bright >= BOOT_SOLID_FROM, 3), 3))
    body = largest_part(grow(shrink(closed, BOOT_OPEN), BOOT_OPEN) & closed)
    shape = grow(body, 1)
    soft = np.asarray(Image.fromarray(shape.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    a = np.where(shape, np.maximum(soft, 0.75), soft * 0.6)
    # The edge's colour is the boot's own, carried out from just inside it: the pixels the edge is
    # made of are partly (and the outermost ones wholly) the black background in the picture.
    inside = shrink(body, 1)
    rgb = np.where(inside[..., None], rgb, carried_out(rgb, inside))
    image = Image.fromarray(np.dstack([rgb, a * 255.0]).round().clip(0, 255).astype(np.uint8), "RGBA")
    return image.crop(image.getbbox())


def coin_face(picture):
    rgb = np.asarray(picture.convert("RGB"), dtype=np.float32)
    bright = rgb.max(axis=2)
    ys, xs = np.nonzero(bright >= COIN_SOLID_FROM)
    # (The coin is the bright part's middle; its shadow is darker and lies below it.)
    cx, cy = (xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0
    radius = min(xs.max() - xs.min(), ys.max() - ys.min()) / 2.0 - 1.0
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
    a = np.clip(radius - d + 0.5, 0.0, 1.0)
    # (Its edge in the colour of its rim, carried out from just inside: see cut_boot.)
    inside = d < radius - 1.5
    rgb = np.where(inside[..., None], rgb, carried_out(rgb, inside))
    image = Image.fromarray(np.dstack([rgb, a * 255.0]).round().clip(0, 255).astype(np.uint8), "RGBA")
    box = (int(math.floor(cx - radius - 1)), int(math.floor(cy - radius - 1)),
           int(math.ceil(cx + radius + 1)), int(math.ceil(cy + radius + 1)))
    return image.crop(box).resize((COIN_SIZE, COIN_SIZE), Image.LANCZOS)


def darker(image, by):
    px = np.asarray(image, dtype=np.float32).copy()
    px[..., :3] *= by
    return Image.fromarray(np.clip(px, 0, 255).round().astype(np.uint8), "RGBA")


def rim_colour(face):
    """The colour of the coin's rim, from its face's outermost ring (for the edge seen side on)."""
    px = np.asarray(face, dtype=np.float32)
    n = face.size[0]
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx + 0.5 - n / 2.0, yy + 0.5 - n / 2.0)
    ring = (d > n / 2.0 - 6) & (d < n / 2.0 - 2) & (px[..., 3] > 200)
    return tuple(int(round(v)) for v in px[ring][:, :3].mean(axis=0))


def coin_frames(face):
    """A whole turn of the coin about its upright axis, as COIN_FRAMES frames side by side."""
    n = COIN_SIZE
    edge = COIN_EDGE * n
    frame_w = int(math.ceil(n + edge)) + 4
    frame_h = n + 4
    sheet = Image.new("RGBA", (frame_w * COIN_FRAMES, frame_h), (0, 0, 0, 0))
    back = darker(face.transpose(Image.FLIP_LEFT_RIGHT), COIN_BACK)
    rim = rim_colour(face)
    for k in range(COIN_FRAMES):
        turn = 2.0 * math.pi * k / COIN_FRAMES
        c, s = math.cos(turn), math.sin(turn)
        width = max(1.0, abs(c) * n)
        shown = face if c >= 0.0 else back
        big = 4  # drawn larger, then shrunk, for smooth edges
        board = Image.new("RGBA", (frame_w * big, frame_h * big), (0, 0, 0, 0))
        draw = ImageDraw.Draw(board)
        mid = frame_w / 2.0
        # The two faces are the coin's thickness apart, seen at this turn; the rim joins them.
        near = mid - s * edge / 2.0
        far = mid + s * edge / 2.0
        steps = max(2, int(abs(far - near) * big))
        for i in range(steps + 1):
            x = far + (near - far) * i / steps
            # The rim is lit in the middle of its thickness and darker towards each face.
            light = 0.72 + 0.28 * math.sin(math.pi * i / steps)
            colour = tuple(int(v * light) for v in rim) + (255,)
            draw.ellipse([(x - width / 2.0) * big, 2 * big, (x + width / 2.0) * big, (2 + n) * big], fill=colour)
        board = board.resize((frame_w, frame_h), Image.LANCZOS)
        squeezed = shown.resize((max(1, int(round(width))), n), Image.LANCZOS)
        board.alpha_composite(squeezed, (int(round(near - squeezed.size[0] / 2.0)), 2))
        sheet.alpha_composite(board, (k * frame_w, 0))
    return sheet, frame_w


def hull(image, most=12):
    """The convex outline of the solid part of [image], as at most [most] points, each in the
    picture's heights from its middle (x to the right, y down)."""
    a = np.asarray(image)[..., 3] > 128
    ys, xs = np.nonzero(a)
    points = sorted(set(zip(xs.tolist(), ys.tolist())))

    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    lower, upper = [], []
    for p in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    full = lower[:-1] + upper[:-1]
    # Keep the points that matter most: drop, one at a time, the point whose removal takes away
    # the least area, until only [most] are left.
    while len(full) > most:
        best, smallest = 0, float("inf")
        for i in range(len(full)):
            o, p, q = full[i - 1], full[i], full[(i + 1) % len(full)]
            area = abs(cross(o, p, q))
            if area < smallest:
                best, smallest = i, area
        full.pop(best)
    w, h = image.size
    return [((x + 0.5 - w / 2.0) / h, (y + 0.5 - h / 2.0) / h) for x, y in full]


def flat_sole(points, sole_from=SOLE_FROM):
    """[points] (an outline from hull()) with its sole flat: every corner behind the lowest one
    (towards the heel, on the right) and below [sole_from] is put down level with it, and corners
    left in a line along the sole between two others are dropped."""
    lowest = max(points, key=lambda p: p[1])
    out = [(x, lowest[1]) if x > lowest[0] and y > sole_from else (x, y) for x, y in points]
    kept = []
    for i, p in enumerate(out):
        before, after = out[i - 1], out[(i + 1) % len(out)]
        if before[1] == p[1] == after[1] == lowest[1]:
            continue
        kept.append(p)
    return kept


def sized(image, width):
    w, h = image.size
    return image.resize((width, max(1, round(h * width / float(w)))), Image.LANCZOS)


def save(image, name):
    path = OUT / name
    # (exact: the colours of the pixels that cannot be seen are kept as bled() made them, not
    # thrown away for a smaller file.)
    bled(image).save(path, "WEBP", lossless=False, quality=90, alpha_quality=100, method=6, exact=True)
    (OUT / (name + ".import")).write_text("[remap]\n\nimporter=\"keep\"\n")
    print("%s: %d x %d, %d bytes" % (name, image.size[0], image.size[1], path.stat().st_size))


def main(args):
    pond = sized(cut_pond(Image.open(HERE / "reference_pond.webp")), POND_WIDTH)
    boot = sized(cut_boot(Image.open(HERE / "reference_boot.webp")), BOOT_WIDTH)
    face = coin_face(Image.open(HERE / "reference_coin.webp"))
    sheet, frame_w = coin_frames(face)
    save(pond, "pond.webp")
    save(boot, "boot.webp")
    save(sheet, "coin_%dx1.webp" % COIN_FRAMES)
    print("coin frames: %d of %d x %d" % (COIN_FRAMES, frame_w, sheet.size[1]))
    print("BOOT_HULL (paste into engine/fishing_catch.gd):")
    print("const BOOT_HULL := [" + ", ".join(
        "Vector2(%.3f, %.3f)" % p for p in flat_sole(hull(boot))) + "]")
    print("boot aspect (width / height): %.3f" % (boot.size[0] / float(boot.size[1])))
    print("pond aspect (width / height): %.3f" % (pond.size[0] / float(pond.size[1])))
    if "--look" in args:
        target = Path(args[args.index("--look") + 1])
        made = [pond, boot, sheet]
        gap = 20
        width = max(m.size[0] for m in made) + 2 * gap
        height = sum(m.size[1] for m in made) + gap * (len(made) + 1)
        for colour, suffix in (((128, 128, 128, 255), ""), ((250, 250, 250, 255), "_light"), ((20, 30, 60, 255), "_dark")):
            board = Image.new("RGBA", (width, height), colour)
            y = gap
            for m in made:
                board.alpha_composite(m, (gap, y))
                y += m.size[1] + gap
            board.save(target.with_name(target.stem + suffix + target.suffix))


if __name__ == "__main__":
    main(sys.argv[1:])
