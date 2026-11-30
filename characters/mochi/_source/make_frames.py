#!/usr/bin/env python3
"""Makes Mochi, the calico cat, from its picture, and builds every animation in its pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/mochi.png, the picture in the README
    python3 make_frames.py --check         # is Mochi sitting still the picture? (numbers)
    python3 make_frames.py --parts DIR     # saves every cut-out part and a few stills into DIR, to look at

Mochi's look is a picture made by the project's author with an AI image generator:
reference.webp, next to this script. Mochi is a cut-out puppet of that picture. The script takes
the picture off its white paper, cuts it into parts (the head, each ear, the scarf round its
neck and the end that hangs from its knot, the body, each front paw, each hind paw), paints in
what each part covered, and then every frame of every clip is those parts moved, turned and
bent with the tools in tools/puppet_art.py. Sitting still, Mochi is the picture. What the
picture does not have is painted by the script in the picture's own colours: eyelids, an open
mouth, its tail (hidden behind it in the picture), and the things in its clips (a ball of yarn,
gold coins, music notes, hearts, stars).

Everything is measured in the picture's own pixels ("units"), from its top-left corner. Each
clip is a function of time that returns a pose; prepare() adds what follows through on springs
(the ears, the end of the scarf, the tail); render() draws a pose.

Needs numpy and pillow. This folder starts with "_" and holds a .gdignore, so the app and Godot
do not load anything from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
import puppet_art as pa                                         # noqa: E402
from chibi_art import bump, clamp, lerp, ramp, smooth, spline  # noqa: E402

# ---------------------------------------------------------------- the picture
PICTURE = pa.load(HERE / "reference.webp")
W, H = PICTURE.size                       # 1024 x 1024
RGB = np.asarray(PICTURE.convert("RGB"), dtype=np.float32)
PAPER_COLOUR = np.array([255, 255, 255], np.float32)  # the paper the picture is on
LINE = (92, 58, 52)                       # the picture's outline: a warm dark brown
FEET = (514, 921)                         # the point of the picture that sits on the floor

TINT = 255.0 - RGB.min(axis=2)            # how far each pixel is from white: 0 on the paper
TINT_SMOOTH = pa.blur(TINT, 1)
LUM = 0.3 * RGB[..., 0] + 0.59 * RGB[..., 1] + 0.11 * RGB[..., 2]
YS, XS = np.mgrid[0:H, 0:W]
BORDER = [(x, y) for x in range(0, W, 8) for y in (0, H - 1)] + [(x, y) for y in range(0, H, 8) for x in (0, W - 1)]


def shifted(points, dx, dy):
    return [(x + dx, y + dy) for x, y in points]


def poly(points, soft=0.0):
    """The inside of a polygon, as a mask the size of the picture."""
    return pa.mask_polygon((W, H), points, soft)


def soften(mask, times=1):
    """A yes/no mask with its edge softened over about a pixel (less than pa.feather does)."""
    m = np.asarray(mask, dtype=np.float32)
    for _ in range(times):
        p = np.pad(m, 1, mode="edge")
        m = (p[:-2, 1:-1] + 2 * p[1:-1, 1:-1] + p[2:, 1:-1]) / 4
        p = np.pad(m, 1, mode="edge")
        m = (p[1:-1, :-2] + 2 * p[1:-1, 1:-1] + p[1:-1, 2:]) / 4
    return m


def flood(allowed, seeds):
    """The pixels of the yes/no array `allowed` joined to any of the seed points (through their
    sides, not their corners). It spreads along whole rows and then whole columns at a time,
    over and over until nothing more is reached, which is quick in numpy."""
    allowed = np.asarray(allowed, dtype=bool)
    reached = np.zeros_like(allowed)
    for x, y in seeds:
        x, y = int(min(max(x, 0), allowed.shape[1] - 1)), int(min(max(y, 0), allowed.shape[0] - 1))
        reached[y, x] = allowed[y, x]

    def runs(a):
        # Every unbroken run of allowed pixels along a row gets a number of its own.
        start = a.copy()
        start[:, 1:] &= ~a[:, :-1]
        return np.where(a, np.cumsum(start.ravel()).reshape(a.shape), 0)

    across, down = runs(allowed), runs(allowed.T)
    count = -1
    while True:
        for run, grid in ((across, reached), (down, reached.T)):
            hit = np.zeros(int(run.max()) + 1, dtype=bool)
            hit[run[grid]] = True
            hit[0] = False
            grid |= hit[run]
        now = int(reached.sum())
        if now == count:
            return reached
        count = now


def grown(mask, by):
    return pa.grow(np.asarray(mask, dtype=np.float32), by) > 0.5


def shrunk(mask, by):
    return pa.shrink(np.asarray(mask, dtype=np.float32), by) > 0.5


def moved(a, dy, dx):
    """The array one step over (what is left empty is 0)."""
    out = np.zeros_like(a)
    h, w = a.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def around(a):
    """The array moved one step each of the eight ways: every pixel's neighbours in turn."""
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                yield moved(a, dy, dx)


def depth_of(mask, most):
    """How many pixels inside the yes/no mask each of its pixels is (1 along its edge), up to
    `most`."""
    image = Image.fromarray((np.asarray(mask) * 255).astype(np.uint8), "L")
    depth = np.zeros(np.asarray(mask).shape, np.float32)
    for _ in range(most):
        depth += np.asarray(image, dtype=np.float32) / 255.0
        image = image.filter(ImageFilter.MinFilter(3))
    return depth


# ---------------------------------------------------------------- off its paper
# The picture is on white paper, and Mochi's fur is a cream only a little darker than the paper;
# but a dark line runs all the way round it, unbroken. So a flood from the border through
# everything nearly white takes the paper away and stops at that line; along the line each
# pixel is then made as see-through as it is close to white, measured against the line's own
# colour beside it, and the white is taken out of those pixels, so that no pale rim is left on
# a dark desktop.
PAPER = 6.0        # the flood that takes the paper away rises this far above white
FULL = 0.9         # a pixel this far up the slope to the colour beside it is solid


def slope_top(depth, steps):
    """The tint at the top of the slope each pixel stands on, looking inwards: the most that
    can be reached in `steps` steps, each to a neighbour that is higher and no nearer the
    outside."""
    top = TINT_SMOOTH.copy()
    for _ in range(steps):
        best = top.copy()
        for higher, deeper, theirs in zip(around(TINT_SMOOTH), around(depth), around(top)):
            np.maximum(best, np.where((higher >= TINT_SMOOTH + 0.5) & (deeper >= depth), theirs, 0.0), out=best)
        top = best
    return top


def soft_edge(mask, steps=4):
    """How solid each pixel of the yes/no `mask` is: 1, but for its outermost pixels where they
    are only part of the way up the slope from the paper to a colour (and never less solid than
    the pixels outside them)."""
    depth = depth_of(mask, steps + 2)
    top = slope_top(depth, steps)
    a = mask.astype(np.float32)
    edge_ = mask & (depth <= steps) & (TINT_SMOOTH < FULL * top)
    a[edge_] = np.clip(TINT[edge_] / (FULL * top[edge_]), 0.0, 1.0)
    for k in range(2, steps + 2):
        outer = np.zeros_like(a)
        for theirs, nearer in zip(around(a), around(depth)):
            np.maximum(outer, np.where((nearer < depth) & (nearer > 0), theirs, 0.0), out=outer)
        layer = mask & (depth == k)
        a[layer] = np.maximum(a[layer], outer[layer])
    return a


EYE_ZONES = [((392, 375), 50), ((633, 375), 50)]     # the eyes, whose white highlights are not paper


def figure_alpha():
    """How much of each pixel is Mochi (0 to 1)."""
    paper = pa.flood(TINT_SMOOTH <= PAPER, BORDER)
    # Where the strands of the scarf's fringe touch, they shut in a few pockets of paper: every
    # pocket of white inside the line is paper, but for the highlights in the eyes.
    eyes = np.zeros((H, W), bool)
    for (x, y), r in EYE_ZONES:
        eyes |= (XS - x) ** 2 + (YS - y) ** 2 < r * r
    paper |= (TINT_SMOOTH <= PAPER) & ~eyes
    core = flood(~paper, [(514, 600)])                              # Mochi is one piece; the rest is specks
    alpha = soft_edge(core)
    alpha[alpha < 0.02] = 0.0
    alpha[~flood(alpha > 0, [(514, 600)])] = 0.0
    return alpha


ALPHA = figure_alpha()
SOLID = ALPHA >= 0.999


def carried_on(image, mask, reach=(1, 2, 4, 8, 16)):
    """An RGB array with the colours under `mask` carried on past its edge: for giving the
    figure's soft edge the figure's own colours in place of the paper's that are mixed into it
    there. (Worked out at half the size, which is quicker: these colours are never seen as they
    are, only through a soft edge.)"""
    h, w = mask.shape
    keep = np.asarray(mask) > 0.5
    k = np.pad(keep, ((0, h % 2), (0, w % 2))).astype(np.float32)
    c = np.pad(np.asarray(image, dtype=np.float32), ((0, h % 2), (0, w % 2), (0, 0))) * k[..., None]
    k = k.reshape(k.shape[0] // 2, 2, k.shape[1] // 2, 2).sum(axis=(1, 3))
    c = c.reshape(c.shape[0] // 2, 2, c.shape[1] // 2, 2, 3).sum(axis=(1, 3)) / np.maximum(k, 1.0)[..., None]
    small = pa.fill_in(Image.fromarray(np.clip(np.rint(c), 0, 255).astype(np.uint8), "RGB"), (k > 0).astype(np.float32), reach)
    out = np.asarray(small.convert("RGB"), dtype=np.float32).repeat(2, axis=0).repeat(2, axis=1)[:h, :w].copy()
    out[keep] = np.asarray(image)[keep]
    return out


# The picture with the paper's white taken out of its soft edge.
CLEAN = carried_on(RGB, SOLID)

# ---------------------------------------------------------------- where the parts are
# Read off the picture. Polygons run along the picture's dark lines; the scarf is told from the
# rest by its colour (nothing else in the picture is that lilac), and the hind paws by the line
# that runs right round each of them.

# The ears. Each grows out of the head with no line between them: it is cut along a line
# across its base, from the notch where its outer edge meets the side of the head to the one
# where its inner edge meets the top. The line of the head's top that the ear hides is painted
# on the head beneath it (HEAD_TOP_L, HEAD_TOP_R: the middle of that line).
EAR_L_BASE = ((266.0, 287.0), (410.0, 151.0))
EAR_R_BASE = ((612.0, 148.0), (752.0, 288.0))
EAR_L_TIP = (256.0, 94.0)
EAR_R_TIP = (770.0, 96.0)
HEAD_TOP_L = [(264, 292), (270, 262), (282, 233), (300, 207), (322, 186), (348, 169), (376, 157), (404, 149), (420, 145)]
HEAD_TOP_R = [(600, 144), (628, 151), (656, 162), (683, 177), (707, 197), (728, 222), (743, 251), (752, 282), (755, 294)]
EAR_L_POLY = [(240, 300), EAR_L_BASE[0], EAR_L_BASE[1], (440, 125), (440, 40), (180, 40), (180, 300)]
EAR_R_POLY = [(590, 125), EAR_R_BASE[0], EAR_R_BASE[1], (775, 300), (860, 300), (860, 40), (590, 40)]

# The head ends under the scarf: this line runs along the middle of the band round its neck.
NECK_LINE = [(200, 520), (270, 538), (300, 550), (350, 562), (400, 571), (450, 576), (500, 578), (550, 577), (600, 572),
             (650, 563), (700, 556), (760, 548), (860, 540)]
NECK = (514.0, 560.0)                     # the head tips about this
# The head's outline where the scarf hides it, each side, carried on down to the middle of the band.
CHIN_L = [(262, 466), (266, 482), (272, 498), (280, 514), (290, 530), (302, 548), (312, 566)]
CHIN_R = [(762, 466), (758, 482), (752, 498), (744, 514), (734, 530), (722, 548), (712, 566)]
# The body's outline where the scarf hides it: up under the band each side, and down the right
# side under the hanging end.
SHOULDER_EDGE_L = [(278, 540), (280, 556), (283, 572), (286, 588)]
SIDE_R = [(736, 540), (742, 560), (750, 580), (760, 604), (770, 628), (780, 656), (788, 684), (794, 714), (797, 744),
          (798, 760)]

# The scarf's hanging end, from under the knot down to its fringe.
END_POLY = [(676, 596), (690, 602), (705, 604), (722, 600), (740, 592), (752, 582), (760, 570), (776, 556), (870, 690), (870, 790),
            (700, 790), (676, 650)]
KNOT = (712.0, 586.0)                     # the end hangs from here

# The front paws, each a forearm across the belly with the paw at its end: the line along its
# top, round the paw and back along its underside, and the chord across its open end, where it
# runs into the body under the scarf.
ARM_L_POLY = [(296, 612), (352, 612), (366, 614), (384, 624), (402, 638), (416, 654), (426, 674), (428, 694), (420, 712), (404, 722),
              (380, 726), (350, 724), (320, 716), (296, 706), (284, 696), (280, 660)]
ARM_R_POLY = [(732, 612), (676, 612), (660, 614), (642, 624), (624, 638), (608, 652), (598, 668), (594, 688), (600, 708), (616, 722),
              (640, 728), (670, 726), (700, 716), (720, 706), (730, 696)]
SHOULDER_L = (322.0, 640.0)               # what each front paw turns about
SHOULDER_R = (700.0, 640.0)

# The hind paws: a seed inside each (the flood stops at its line), and the body's bottom
# outline behind each (the middle of the line), painted on the body beneath it.
FOOT_L_SEED = (352.0, 812.0)
FOOT_R_SEED = (676.0, 812.0)
BOTTOM_L = [(270, 862), (286, 876), (300, 885), (330, 889), (360, 890), (390, 889), (414, 887.5), (432, 890)]
BOTTOM_R = [(596, 890), (612, 887), (640, 889), (670, 890), (700, 889), (726, 885), (742, 879), (760, 866)]
HEEL_L = (352.0, 860.0)                   # the hind paws wriggle about these
HEEL_R = (676.0, 860.0)

BODY_BASE = (514.0, 900.0)                # the body swells and settles about its base

_fig = ALPHA > 0
_G, _B = RGB[..., 1], RGB[..., 2]
LAVENDER = _fig & (_B - _G > 12)                          # the scarf: nothing else is so blue
DARK = _fig & (LUM < 130)


def whole(mask):
    """A yes/no mask with its holes filled in."""
    return ~flood(~mask, BORDER)


def more(mask, by=2):
    """A part that lies over another, a little larger: enough to take the whole of its own
    outline with it, soft edge and all, so that no ghost of the line stays behind on the part
    beneath when it moves."""
    return grown(mask, by) & _fig


def share_out(parts, among=None, steps=24):
    """`parts` are yes/no masks. Every pixel of the yes/no mask `among` that none of them has
    goes to the part nearest it. Returns the new masks."""
    label = np.zeros((H, W), np.int32)
    for i, m in enumerate(parts, 1):
        label[m] = i
    todo_all = among & (label == 0)
    for _ in range(steps):
        todo = todo_all & (label == 0)
        if not todo.any():
            break
        best = np.zeros_like(label)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            best = np.maximum(best, np.roll(label, (dy, dx), axis=(0, 1)))
        label[todo] = best[todo]
    return [label == i for i in range(1, len(parts) + 1)]


# The scarf: its colour, and the dark line round it and between its folds.
SCARF = whole(flood(LAVENDER | (grown(LAVENDER, 10) & DARK), [(450, 570)]))


def over(mask, by=4):
    """A part that lies on top (of the head, or the body), a little larger, as `more` makes it:
    it grows `by` pixels over what is beneath it, but not into the scarf."""
    return mask | (more(mask, by) & ~SCARF)


END = SCARF & (poly(END_POLY) > 0.5)
# (Everything of the figure past the line of the body's right side is the scarf's: the dark
# rims of the pockets of paper between the strands of its fringe too.)
END = over(END | (_fig & (poly(list(SIDE_R) + [(900, 800), (900, 560)]) > 0.5) & (YS > 600)))
# Round the neck, with the knot; it takes the whole of its line with it, so that when the head
# tips under it no trace of the line is left on the chin.
BAND = over(SCARF & ~END) & ~END
SCARF = BAND | END
EAR_L = _fig & (poly(EAR_L_POLY) > 0.5)
EAR_R = _fig & (poly(EAR_R_POLY) > 0.5)
_above_neck = poly(NECK_LINE + [(860, 0), (200, 0)]) > 0.5
HEAD = _fig & _above_neck & ~SCARF & ~EAR_L & ~EAR_R


def paw(seed):
    """A hind paw: everything inside its line, and the line."""
    inner = whole(flood(_fig & ~DARK, [seed]))
    return over(inner | (grown(inner, 9) & DARK))


def arm(points):
    """A front paw: what is inside its polygon, and the whole of its line."""
    inside_ = _fig & (poly(points) > 0.5) & ~SCARF
    return over(inside_ | (grown(inside_, 9) & DARK & ~SCARF & grown(poly(points) > 0.5, 6)))


FOOT_L = paw(FOOT_L_SEED)
FOOT_R = paw(FOOT_R_SEED)
ARM_L = arm(ARM_L_POLY)
ARM_R = arm(ARM_R_POLY)
BODY = _fig & ~(HEAD | EAR_L | EAR_R | SCARF | ARM_L | ARM_R | FOOT_L | FOOT_R)

# Every solid pixel belongs to one part; the figure's soft outside edge goes to the part whose
# solid pixels it touches, so that every pixel of that edge is drawn once.
HEAD, EAR_L, EAR_R, BAND, END, ARM_L, ARM_R, FOOT_L, FOOT_R, BODY = share_out(
    [m & SOLID for m in (HEAD, EAR_L, EAR_R, BAND, END, ARM_L, ARM_R, FOOT_L, FOOT_R, BODY)], among=_fig)

# ---------------------------------------------------------------- cutting, filling in, painting


def fill_from(image, known, region, reach=(2, 4, 8, 16, 32, 64), even=3):
    """The RGB array `image` with the pixels of `region` painted in from the pixels of `known`
    nearest them (blended, further and further off), and then evened out a little (over `even`
    pixels), which takes out the bands that leaves. Returns a new array."""
    ys, xs = np.nonzero(region)
    if len(xs) == 0:
        return image.copy()
    room = 2 * max(reach)
    x0, y0 = max(int(xs.min()) - room, 0), max(int(ys.min()) - room, 0)
    x1, y1 = min(int(xs.max()) + room + 1, W), min(int(ys.max()) + room + 1, H)
    here = region[y0:y1, x0:x1]
    source = known[y0:y1, x0:x1] & ~here
    crop = Image.fromarray(np.clip(np.rint(image[y0:y1, x0:x1]), 0, 255).astype(np.uint8), "RGB")
    got = np.asarray(pa.fill_in(crop, source.astype(np.float32), reach).convert("RGB"), dtype=np.float32)
    if even:
        weight = (here | source).astype(np.float32)
        smoothed = pa.blur(got * weight[..., None], even) / np.maximum(pa.blur(weight, even), 1e-3)[..., None]
        # (Not right at the edge, where it has to run on from what is beside it.)
        deep = np.clip((pa.blur(here.astype(np.float32), 3) - 0.55) * 4, 0, 1)[..., None]
        got = got * (1 - deep) + smoothed * deep
    out = image.copy()
    out[y0:y1, x0:x1][here] = got[here]
    return out


def lay(image, paint, clip=None, alpha=1.0):
    """Lays what was drawn on a pa.Paint over the RGB array `image`, in place (only inside
    `clip`, a mask, if one is given)."""
    k = paint.k
    layer = np.asarray(paint.image.reduce(k), dtype=np.float32)
    x0, y0 = int(round(paint.box[0])), int(round(paint.box[1]))
    h, w = layer.shape[:2]
    a = layer[..., 3:4] / 255.0 * alpha
    if clip is not None:
        a = a * np.asarray(clip, dtype=np.float32)[y0:y0 + h, x0:x0 + w, None]
    image[y0:y0 + h, x0:x0 + w] = image[y0:y0 + h, x0:x0 + w] * (1 - a) + layer[..., :3] * a


def brush(paint, points, colour, width, width_end=None, taper=0.0, taper_end=None, alpha=1.0, curved=True):
    """A stroke along the points on a pa.Paint: `width` wide at the start and `width_end` at the
    end, drawn out to a point over the first `taper` and the last `taper_end` of its length."""
    path = spline(points, closed=False, n=8) if curved and len(points) > 2 else list(points)
    shape = art.ribbon(path, width, width_end, taper, taper_end)
    if shape:
        paint.polygon(shape, colour, alpha)
    return paint


def tint_layer(paint, colour, radius=0.0, alpha=1.0, clip=None):
    """What was drawn on a pa.Paint, as a layer of one colour: its edge softened over about
    `radius` units (only how solid it is is blurred, so a pale colour gets no dark rim), faded
    by `alpha`, and kept inside `clip` (another Paint's shape) if one is given."""
    a = paint.image.getchannel("A")
    if radius > 0:
        a = a.filter(ImageFilter.GaussianBlur(radius * paint.k))
    if clip is not None:
        a = ImageChops.multiply(a, clip.image.getchannel("A"))
    if alpha < 1.0:
        a = a.point(lambda v: int(v * alpha))
    layer = Image.new("RGBA", paint.image.size, tuple(colour[:3]) + (255,))
    layer.putalpha(a)
    return layer


def cut(image, mask, pivot=None, name=""):
    """A part: the pixels of the RGB array `image` under `mask` (0 to 1), cropped to what is
    there. (Like pa.Part.cut, for a picture that is an array of numbers.)"""
    ys, xs = np.nonzero(mask > 0.004)
    if len(xs) == 0:
        raise ValueError(f"the mask for '{name}' covers nothing")
    room = 12
    x0, y0 = max(int(xs.min()) - room, 0), max(int(ys.min()) - room, 0)
    x1, y1 = min(int(xs.max()) + room + 1, mask.shape[1]), min(int(ys.max()) + room + 1, mask.shape[0])
    data = np.dstack([image[y0:y1, x0:x1], np.asarray(mask[y0:y1, x0:x1], dtype=np.float32) * 255.0])
    return pa.Part(Image.fromarray(np.clip(np.rint(data), 0, 255).astype(np.uint8), "RGBA"), (x0, y0), pivot, name)


def edge(mask):
    """A part's mask made ready for cutting: soft where it lies against another part, and along
    the outside of the figure exactly as soft as the figure is (each pixel of that soft outside
    edge goes to one part only, so the edge is the picture's own)."""
    mine = np.asarray(mask, dtype=bool)
    return np.where(SOLID, np.where(mine, soften(mine | ~SOLID), soften(mine)), mine * ALPHA)


def inside(mask, by=1):
    """The pixels of a part that lies on top, all but its outermost ring. Only there is the part
    beneath painted afresh: under the top part's soft edge it keeps the picture's own pixels,
    so that with everything in its place the picture is exactly as it was."""
    return shrunk(mask, by)


def tucked(mask, *over):
    """A part's mask (what can be seen of it in the picture) carried on two pixels under the
    parts that lie on top of it, wherever they touch, so that the soft edge of the part on top
    always has something beneath it."""
    on_top = np.zeros_like(mask)
    for m in over:
        on_top |= m
    return mask | (grown(mask, 2) & on_top & SOLID)


def below(line, far=2000.0):
    """The side of a line (a list of points from left to right) that is towards the bottom of
    the picture, as a yes/no mask."""
    return poly(list(line) + [(line[-1][0], far), (line[0][0], far)]) > 0.5


def right_of(line, far=2000.0):
    """The side of a line (a list of points from top to bottom) that is towards the right."""
    return poly(list(line) + [(far, line[-1][1]), (far, line[0][1])]) > 0.5


_lum_cream = (LUM > 215) & ~LAVENDER

# -- the head: the line of its top carried on where each ear hides it, the patch's colour inside
# that line; and its chin carried on down under the scarf, with its outline each side
_head = CLEAN.copy()
_tops = {}
for _key, _ear, _top in (("l", EAR_L, HEAD_TOP_L), ("r", EAR_R, HEAD_TOP_R)):
    _dome = _ear & SOLID & below(shifted(_top, 0, -3.5))          # what of the ear is inside the line of the head's top
    _patch = HEAD & SOLID & ~DARK & (YS < 300) & ~grown(_ear, 3) & (XS < 512 if _key == "l" else XS > 512) & (LUM < 215)
    _head = fill_from(_head, _patch, _dome & inside(_ear), reach=(4, 8, 16, 32, 64), even=5)
    _p = pa.Paint((min(x for x, _ in _top) - 10, min(y for _, y in _top) - 10, max(x for x, _ in _top) + 10, max(y for _, y in _top) + 10))
    brush(_p, _top, LINE, 7.5)
    lay(_head, _p, clip=_dome & inside(_ear))
    _tops[_key] = _dome
_chin = BAND & SOLID & _above_neck & (poly(shifted(CHIN_L, -3.5, 0) + shifted(CHIN_R, 3.5, 0)[::-1]) > 0.5)
_head = fill_from(_head, HEAD & SOLID & ~DARK & (YS > 440) & (LUM > 200), _chin & inside(BAND), reach=(4, 8, 16, 32, 64), even=6)
_p = pa.Paint((250, 455, 780, 580))
brush(_p, CHIN_L, LINE, 7.5)
brush(_p, CHIN_R, LINE, 7.5)
lay(_head, _p, clip=_chin & inside(BAND))
HEAD_ALL = tucked(HEAD, EAR_L, EAR_R, BAND) | _tops["l"] | _tops["r"] | _chin

# -- the ears: as they are (they lie over the head, and run into it along their base)
_ears = CLEAN.copy()

# -- the body: its top carried on up under the scarf, each side; its right side down under the
# hanging end; the belly under each front paw; and its bottom edge behind each hind paw
_body = CLEAN.copy()
_shoulders = BAND & SOLID & ~_above_neck & (poly(shifted(SHOULDER_EDGE_L, -3.5, 0) + [(SIDE_R[0][0] + 3.5, 540), (760, 620), (280, 620)]) > 0.5)
_side = END & SOLID & ~right_of(shifted(SIDE_R, 3.5, 0))
_new = (_shoulders & inside(BAND)) | (_side & inside(END))
_body = fill_from(_body, BODY & SOLID & ~DARK & (YS > 600) & (YS < 760) & (XS > 560), _side & inside(END), reach=(4, 8, 16, 32, 64), even=6)
_body = fill_from(_body, (BODY | _side) & SOLID & ~DARK & (YS > 600) & (YS < 700) & ~(_shoulders & ~inside(BAND)),
                  _shoulders & inside(BAND), reach=(4, 8, 16, 32, 64), even=6)
_p = pa.Paint((260, 530, 810, 770))
brush(_p, SHOULDER_EDGE_L, LINE, 7.5)
brush(_p, SIDE_R, LINE, 7.5)
lay(_body, _p, clip=_new)
# Under the front paws the belly is cream, with nothing on it; the shadow each paw casts on it
# stays in the picture (and goes, with belly_l and belly_r, when the paw is lifted away).
_belly_new = {}
for _key, _arm in (("l", ARM_L), ("r", ARM_R)):
    _u = _arm & SOLID & inside(_arm)
    _body = fill_from(_body, BODY & SOLID & _lum_cream & ~grown(_arm, 12), _u, reach=(4, 8, 16, 32, 64), even=8)
    _belly_new[_key] = _u
_feet_new = {}
for _key, _foot, _bottom in (("l", FOOT_L, BOTTOM_L), ("r", FOOT_R, BOTTOM_R)):
    _u = _foot & SOLID & ~below(shifted(_bottom, 0, 3.5))
    _body = fill_from(_body, BODY & SOLID & ~DARK & (YS > 820) & ~grown(_foot, 3), _u & inside(_foot), reach=(4, 8, 16, 32, 64), even=5)
    _p = pa.Paint((min(x for x, _ in _bottom) - 12, 860, max(x for x, _ in _bottom) + 12, 905))
    brush(_p, _bottom, LINE, 7.5)
    lay(_body, _p, clip=_u & inside(_foot))
    _feet_new[_key] = _u
# (The body runs on under the whole of each front paw, rim and all: where a paw meets the end of
# the scarf, there is no body round its rim to tuck it under.)
BODY_ALL = tucked(BODY, ARM_L, ARM_R, FOOT_L, FOOT_R, BAND, END) | _shoulders | _side | (ARM_L & SOLID) | (ARM_R & SOLID) | \
    _feet_new["l"] | _feet_new["r"]

# The belly with no shadow under each front paw, to lay over the body as the paw is lifted away
# (the shadow in the picture would be left behind).
SHADOW_L = [(286, 690), (300, 700), (330, 712), (370, 722), (405, 722), (424, 706), (434, 708), (428, 730), (404, 744),
            (360, 748), (320, 740), (288, 724), (278, 704)]
SHADOW_R = [(740, 690), (722, 702), (690, 716), (650, 728), (616, 726), (598, 708), (588, 712), (594, 734), (618, 748),
            (660, 750), (700, 742), (728, 728), (742, 706)]
_shadows = {}
_away_from_edge = shrunk(_fig, 16) & ~grown(SCARF, 2)
for _key, _arm, _zone in (("l", ARM_L, SHADOW_L), ("r", ARM_R, SHADOW_R)):
    # (All round the paw, as far as the faint glow round its line reaches, and the shadow below it.)
    _sh = ((poly(_zone) > 0.5) | grown(_arm, 14)) & BODY_ALL & SOLID & _away_from_edge
    _clean = fill_from(_body, BODY & SOLID & _lum_cream & ~grown(_sh, 4), _sh, reach=(4, 8, 16, 32, 64), even=8)
    _shadows[_key] = (_clean, _sh)

# -- the end of the scarf: carried on up under the knot
END_TOP = [(668, 600), (690, 606), (705, 608), (722, 604), (740, 596), (754, 586), (762, 574), (780, 560), (770, 540),
           (740, 556), (700, 572), (668, 578)]
_end_top = BAND & SOLID & (poly(END_TOP) > 0.5)
_end = fill_from(CLEAN, END & LAVENDER & ~DARK, _end_top & inside(BAND), reach=(2, 4, 8, 16, 32), even=4)
END_ALL = tucked(END, BAND, ARM_R) | _end_top
BAND_ALL = tucked(BAND, ARM_L, ARM_R)     # (the front paws are drawn over the scarf, so that they can be lifted in front of it)

# ---------------------------------------------------------------- the face
# At rest the picture's face is untouched. What it can do besides is painted here, once: each
# eye half shut, shut, smiling or screwed up (the fur of the face carried on over the eye, and
# the lid's line drawn on that in the colour of the eye's own outline), and its mouth open
# (painted under the line of its mouth, which stays as it is).
LASH = (84, 46, 40)                       # the colour of the eyes' own outline
EYES = {  # the middle of each eye, half its width and height, and which side its outer corner is on
    "l": dict(cx=392.5, cy=374.0, rx=44.0, ry=44.5, side=-1),
    "r": dict(cx=632.5, cy=374.0, rx=44.0, ry=44.5, side=1),
}


def _eye_shape(e, more_by=0.0):
    return poly(art.oval(e["cx"], e["cy"], e["rx"] + more_by, e["ry"] + more_by)) > 0.5


_eyes_wide = {k: _eye_shape(e, 7.0) for k, e in EYES.items()}
_both_eyes = _eyes_wide["l"] | _eyes_wide["r"]
# The face with no eyes in it: the fur round each eye (and its blush) carried on over it.
_no_eyes = fill_from(_head, HEAD & SOLID & ~grown(_both_eyes, 3) & (LUM > 150), _both_eyes, reach=(2, 4, 8, 16, 32, 64), even=6)


def _eye_point(e, s, v):
    """A point of an eye: s runs from -1 at its outer corner to 1 at its inner one, v from -1
    at its top to 1 at its bottom."""
    return (e["cx"] - e["side"] * s * e["rx"], e["cy"] + v * e["ry"])


def _lid(key, kind):
    """One eye in another state, as a part to lay over the head."""
    e = EYES[key]
    image = _no_eyes.copy()
    wide = _eyes_wide[key]
    box = (int(e["cx"] - 1.6 * e["rx"]), int(e["cy"] - 1.6 * e["ry"]), int(e["cx"] + 1.6 * e["rx"]), int(e["cy"] + 1.6 * e["ry"]))
    p = pa.Paint(box)
    steps = [i / 10 - 1 for i in range(21)]

    def arc(v_of_s, w, w_end=None, taper=0.3, reach=0.92):
        brush(p, [_eye_point(e, reach * s, v_of_s(s)) for s in steps], LASH, w, w_end, taper=taper, taper_end=taper, curved=False)

    mask = wide
    if kind == "closed":                  # asleep, or the middle of a blink: a curve that hangs down
        arc(lambda s: 0.10 + 0.34 * (1 - s * s), 13.0, taper=0.3)
    elif kind == "happy":                 # a smile: a curve that arches up
        arc(lambda s: 0.36 - 0.62 * (1 - s * s) ** 0.9, 13.0, taper=0.3)
    elif kind == "squint":                # screwed up tight: > <
        brush(p, [_eye_point(e, -0.80, -0.50), _eye_point(e, 0.62, 0.02), _eye_point(e, -0.80, 0.54)], LASH, 13.0, taper=0.22,
              taper_end=0.22, curved=False)
    elif kind == "half":                  # the lid half way down: the top of the eye is covered
        def line(s):
            return -0.08 - 0.12 * (1 - s * s)
        arc(line, 12.0, taper=0.12, reach=1.0)
        above = poly([_eye_point(e, s, line(s) + 0.03) for s in (-1.6, *steps, 1.6)] + [_eye_point(e, 1.6, -1.6), _eye_point(e, -1.6, -1.6)])
        mask = wide & (above > 0.5)
        image = np.where(mask[..., None], image, _head)        # below the lid the eye is the picture's
    lay(image, p)
    return cut(image, soften(grown(wide, 5), 3), NECK, f"{kind}_{key}")


LIDS = {(kind, key): _lid(key, kind) for kind in ("half", "closed", "happy", "squint") for key in ("l", "r")}

# The mouth: the line of it (a "w") stays as it is; open, a mouth is painted under the middle of
# it, hanging from between its two curves, with a tongue in it when it is wide.
MOUTH_INSIDE = (128, 52, 56)
TONGUE = (236, 132, 134)


def open_mouth(gape):
    """The open mouth, `gape` 0 to 1 (1 as wide as it goes), as a part to lay over the head."""
    depth = 6.0 + 40.0 * gape
    half = 26.0 + 6.0 * gape
    cx = 513.0
    top = [(cx - half, 434.0), (cx - half * 0.5, 428.0 - 2 * gape), (cx, 425.0 - 3 * gape), (cx + half * 0.5, 428.0 - 2 * gape),
           (cx + half, 434.0)]
    bottom = [(cx + half * math.cos(a), 434.0 + depth * math.sin(a)) for a in np.linspace(0.15, math.pi - 0.15, 13)]
    shape = spline(top + bottom, n=6)
    box = (cx - half - 14, 410, cx + half + 14, 434 + depth + 14)
    p = pa.Paint(box).polygon(shape, MOUTH_INSIDE)
    if gape > 0.25:
        tongue = pa.Paint(box).ellipse(cx, 434.0 + depth * 0.86, half * 0.62, depth * 0.42, TONGUE)
        hole = pa.Paint(box).polygon(shape, (255, 255, 255)).image.getchannel("A")
        tongue.image.putalpha(ImageChops.multiply(tongue.image.getchannel("A"), hole))
        p.image = Image.alpha_composite(p.image, tongue.image)
    p.line(shape, LINE, 6.0, closed=True)
    return p.part(NECK, "mouth")

# ---------------------------------------------------------------- the parts
head = cut(_head, edge(HEAD_ALL), NECK, "head")
ear_l = cut(_ears, edge(EAR_L), EAR_L_TIP, "ear_l")
ear_r = cut(_ears, edge(EAR_R), EAR_R_TIP, "ear_r")
band = cut(CLEAN, edge(BAND_ALL), BODY_BASE, "band")
end = cut(_end, edge(END_ALL), KNOT, "end")
body = cut(_body, edge(BODY_ALL), BODY_BASE, "body")
arm_l = cut(CLEAN, edge(ARM_L), SHOULDER_L, "arm_l")
arm_r = cut(CLEAN, edge(ARM_R), SHOULDER_R, "arm_r")
foot_l = cut(CLEAN, edge(FOOT_L), HEEL_L, "foot_l")
foot_r = cut(CLEAN, edge(FOOT_R), HEEL_R, "foot_r")
# (Feathered all round, as they are laid over the body's own picture of the same place.)
belly_l = cut(_shadows["l"][0], pa.feather(_shadows["l"][1].astype(np.float32), 7) * SOLID, SHOULDER_L, "belly_l")
belly_r = cut(_shadows["r"][0], pa.feather(_shadows["r"][1].astype(np.float32), 7) * SOLID, SHOULDER_R, "belly_r")

# ---------------------------------------------------------------- a front paw held up
# In the picture the front paws lie on the belly. Held up high (to wave, to beckon, for joy)
# each is a forearm painted in the fur's colours with the picture's line down its sides, and on
# top the palm of the paw, which is the sole of the hind paw below it, made smaller: toe beans
# and all, as a lucky cat holds its paw up.
FUR, FUR_SHADE = (254, 249, 237), (228, 200, 182)
UP_LENGTH = 132.0                         # from the shoulder to the wrist of a front paw held up
UP_SHOULDERS = {"l": (318.0, 652.0), "r": (710.0, 652.0)}
PALM_SIZE = 0.7
SOLE_MIDDLE = {"l": (352.0, 858.0), "r": (676.0, 858.0)}   # the middle of each hind paw's sole


def _forearm(key):
    sx, sy = UP_SHOULDERS[key]
    wy = sy - UP_LENGTH
    box = (sx - 60, wy - 40, sx + 60, sy + 40)
    p = pa.Paint(box)
    left = [(sx - 38, sy + 26), (sx - 37, sy - 30), (sx - 35, sy - 90), (sx - 32, wy)]
    right = [(sx + 38, sy + 26), (sx + 37, sy - 30), (sx + 35, sy - 90), (sx + 32, wy)]
    top = [(sx - 32 + 64 * t, wy - 22 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)]
    shape = spline(left, closed=False, n=6) + top + spline(right, closed=False, n=6)[::-1]
    p.polygon(shape, FUR)
    inner = -1 if key == "r" else 1                       # (the side towards the middle of the body is in shade)
    shade = pa.Paint(box)
    brush(shade, [(sx + inner * 26, sy + 10), (sx + inner * 25, sy - 60), (sx + inner * 23, wy - 6)], FUR_SHADE, 20.0, 14.0)
    p.image = Image.alpha_composite(p.image, tint_layer(shade, FUR_SHADE, 5.0, 0.8, clip=pa.Paint(box).polygon(shape, (255, 255, 255))))
    # (The lines down its sides fade out at the bottom, where the paw comes out of the body.)
    brush(p, left[::-1], LINE, 7.0, 0.5, taper=0.0, taper_end=0.45)
    brush(p, right[::-1], LINE, 7.0, 0.5, taper=0.0, taper_end=0.45)
    return p.part((sx, sy), f"forearm_{key}")


def _palm(key, foot):
    cx, cy = SOLE_MIDDLE[key]
    sx, sy = UP_SHOULDERS[key]
    wy = sy - UP_LENGTH
    w, h = foot.image.size
    small = foot.image.resize((max(1, round(w * PALM_SIZE)), max(1, round(h * PALM_SIZE))), Image.LANCZOS)
    at = (sx, wy - 30.0)                  # where the middle of the palm goes
    origin = (at[0] - (cx - foot.origin[0]) * PALM_SIZE, at[1] - (cy - foot.origin[1]) * PALM_SIZE)
    return pa.Part(small, origin, (sx, wy), f"palm_{key}")


# ---------------------------------------------------------------- the tail
# Mochi's tail is behind it in the picture, out of sight. It is painted here, in the colours of
# the patches on its head, with the picture's dark line round it: out to one side it curves up
# beside the body, and turned back about its root it is hidden behind the body again.
TAIL_ROOT = (318.0, 836.0)                # where it joins the body, behind it
TAIL_PATH = [(318, 836), (262, 842), (208, 830), (168, 800), (142, 758), (130, 708), (132, 658), (146, 616), (168, 586)]
TAIL_HIDDEN = 72.0                        # turned this far (clockwise) about its root, it is behind the body
TAN, TAN_SHADE, TAN_LIGHT = (216, 176, 124), (186, 140, 96), (238, 208, 160)
BROWN, BROWN_SHADE = (170, 128, 98), (138, 98, 74)


def _tail():
    path = spline(TAIL_PATH, closed=False, n=10)
    box = (60, 520, 360, 900)
    shape = art.ribbon(path, 50.0, 38.0, 0.0, 0.0)
    tip = path[-1]
    p = pa.Paint(box)
    p.polygon(shape, TAN)
    p.ellipse(tip[0], tip[1], 19.0, 19.0, TAN)
    within = pa.Paint(box).polygon(shape, (255, 255, 255))
    within.ellipse(tip[0], tip[1], 19.0, 19.0, (255, 255, 255))
    clip = within.image.getchannel("A")

    def clipped(layer):
        layer.image.putalpha(ImageChops.multiply(layer.image.getchannel("A"), clip))
        p.image = Image.alpha_composite(p.image, layer.image)

    # Rings of the darker brown, and its tip.
    n = len(path)
    rings = pa.Paint(box)
    for at in (0.30, 0.52, 0.74):
        i = int(at * (n - 1))
        (x0, y0), (x1, y1) = path[max(i - 1, 0)], path[min(i + 1, n - 1)]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        cx, cy = path[i]
        brush(rings, [(cx - 34 * nx - 9 * dx / L, cy - 34 * ny - 9 * dy / L), (cx + 6 * dx / L, cy + 6 * dy / L),
                      (cx + 34 * nx - 9 * dx / L, cy + 34 * ny - 9 * dy / L)], BROWN, 24.0)
    rings.ellipse(tip[0], tip[1], 26.0, 26.0, BROWN)
    brush(rings, path[int(0.88 * (n - 1)):], BROWN, 44.0)
    clipped(rings)
    # Shade along its outer side and light along its inner side, soft, as the picture is painted.
    shade = pa.Paint(box)
    brush(shade, [(x - 16, y + 4) for x, y in path], TAN_SHADE, 22.0, 18.0)
    p.image = Image.alpha_composite(p.image, tint_layer(shade, BROWN_SHADE, 5.0, 0.45, clip=within))
    light = pa.Paint(box)
    brush(light, [(x + 12, y - 6) for x, y in path[2:-3]], TAN_LIGHT, 10.0, 6.0, taper=0.3, taper_end=0.3)
    p.image = Image.alpha_composite(p.image, tint_layer(light, TAN_LIGHT, 3.0, 0.6, clip=within))
    # The line round it.
    outline = spline(TAIL_PATH, closed=False, n=10)
    ring = art.ribbon(outline, 50.0, 38.0, 0.0, 0.0)
    p.line(ring[: len(ring) // 2], LINE, 7.5)
    p.line(ring[len(ring) // 2:], LINE, 7.5)
    a0 = math.atan2(path[-1][1] - path[-2][1], path[-1][0] - path[-2][0])
    p.line([(tip[0] + 19 * math.cos(a0 + t), tip[1] + 19 * math.sin(a0 + t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 16)], LINE, 7.5)
    return p.part(TAIL_ROOT, "tail")


tail = _tail()
forearm_l, forearm_r = _forearm("l"), _forearm("r")
palm_l, palm_r = _palm("l", foot_l), _palm("r", foot_r)

# ---------------------------------------------------------------- soft parts: the ears, the end of the scarf, the tail
_warped = {}


def ear_bent(part, base, tip, angle, fold=0.0):
    """An ear turned `angle` degrees (clockwise) about the middle of its base, more and more
    from its base to its tip, so that along the base, where it grows out of the head, nothing
    moves; and folded back towards its base by `fold` (0 to 1), as an ear laid flat."""
    if abs(angle) < 0.05 and fold < 0.005:
        return part
    key = (part.name, round(angle * 4), round(fold * 100))
    if key in _warped:
        return _warped[key]
    if len(_warped) > 4000:
        _warped.clear()
    (ax, ay), (bx, by) = base
    mx, my = (ax + bx) / 2, (ay + by) / 2
    nx, ny = -(by - ay), bx - ax
    length = math.hypot(nx, ny)
    nx, ny = nx / length, ny / length
    if (tip[0] - mx) * nx + (tip[1] - my) * ny < 0:
        nx, ny = -nx, -ny
    tall = (tip[0] - mx) * nx + (tip[1] - my) * ny
    a_full = math.radians(key[1] / 4)
    f = key[2] / 100

    def source(x, y):
        dx, dy = x - mx, y - my
        t = smooth((dx * nx + dy * ny) / tall, 0.0, 1.0)
        a = -a_full * t
        c, s_ = math.cos(a), math.sin(a)
        rx, ry = dx * c - dy * s_, dx * s_ + dy * c
        along = rx * nx + ry * ny
        if along > 0:                     # (folded: what is shown at a height comes from further up)
            stretch = 1.0 / max(1.0 - 0.55 * f * t, 0.2) - 1.0
            rx, ry = rx + along * stretch * nx, ry + along * stretch * ny
        return (mx + rx, my + ry)

    reach = max(math.hypot(cx - mx, cy - my) for cx in (part.box[0], part.box[2]) for cy in (part.box[1], part.box[3]))
    _warped[key] = part.warped(source, pad=int(reach * abs(a_full)) + 6, cells=12)
    return _warped[key]


def flopped(part, root, angle, near, far, cells=14):
    """A part bent over about `root`: turned `angle` degrees (clockwise) at `far` units from
    the root and beyond, not at all within `near`, and smoothly more in between. So a front paw
    swings from its shoulder, and a tail curls, and where they join the body nothing moves."""
    if abs(angle) < 0.05:
        return part
    key = (part.name, round(angle * 4), near, far)
    if key not in _warped:
        if len(_warped) > 4000:
            _warped.clear()
        a_full = math.radians(key[1] / 4)
        rx, ry = root

        def source(x, y):
            dx, dy = x - rx, y - ry
            a = -a_full * smooth(math.hypot(dx, dy), near, far)
            c, s = math.cos(a), math.sin(a)
            return (rx + dx * c - dy * s, ry + dx * s + dy * c)

        reach = max(math.hypot(cx - rx, cy - ry) for cx in (part.box[0], part.box[2]) for cy in (part.box[1], part.box[3]))
        _warped[key] = part.warped(source, pad=int(reach * abs(a_full)) + 4, cells=cells)
    return _warped[key]


END_TOP_Y, END_HEM_Y, END_BOTTOM_Y = 600.0, 712.0, 760.0


def hung(swing, fringe, ripple=0.0, phase=0.0):
    """The end of the scarf swung sideways: held at the knot, pushed over by `swing` units at
    its bottom, more and more the further down; the fringe below its hem by `fringe` units more.
    `ripple` adds a wave along it (for when it streams in the wind)."""
    if abs(swing) < 0.05 and abs(fringe) < 0.05 and abs(ripple) < 0.05:
        return end
    key = ("hung", round(swing * 2), round(fringe * 2), round(ripple * 2), round(phase * 8) % 50)
    if key in _warped:
        return _warped[key]
    if len(_warped) > 4000:
        _warped.clear()
    sw, fr, rp, ph = key[1] / 2, key[2] / 2, key[3] / 2, key[4] / 8

    def source(x, y):
        t = min(max((y - END_TOP_Y) / (END_BOTTOM_Y - END_TOP_Y), 0.0), 1.3)
        u = min(max((y - END_HEM_Y) / (END_BOTTOM_Y - END_HEM_Y), 0.0), 1.3)
        return (x - sw * t ** 1.6 - fr * u ** 1.4 - rp * t * math.sin(7.0 * t + ph), y)

    room = int(abs(sw) * 1.6 + abs(fr) * 1.5 + abs(rp) * 1.4) + 4
    _warped[key] = end.warped(source, pad=room, cells=12)
    return _warped[key]


# ---------------------------------------------------------------- one frame
VIEW = (-1100.0, -1500.0, 2200.0, 1620.0)   # left, top, width, height of the scene, in units from the feet
DENSITY = 0.3                             # saved pixels per unit: the picture is about three times the size of a frame

BASE = dict(
    x=0.0, y=0.0,                         # where it sits, from its usual place (units; up is negative)
    lean=0.0, pivot=None,                 # the whole of it turned (degrees, clockwise), about its feet or about `pivot`
    squash=0.0,                           # squashed down and out, about the floor (0.1: a tenth shorter)
    width=1.0,                            # its width: a card turn squeezes this through 0 (-1: turned round)
    breath=0.0,                           # the body swollen with a breath, 0 to 1
    head=0.0, nod=0.0, head_x=0.0,        # the head tipped about the neck (degrees), sunk (units) and moved across
    ear_l=0.0, ear_r=0.0,                 # each ear turned outwards (degrees at its tip; negative: inwards)
    flat_l=0.0, flat_r=0.0,               # each ear laid back flat, 0 to 1
    eyes="open",                          # or "half", "closed", "happy", "squint"; or a pair (left, right)
    mouth=0.0,                            # its mouth open, 0 to 1
    arm_l=(0.0, 0.0, 0.0), arm_r=(0.0, 0.0, 0.0),   # each front paw moved (across, down) and swung from its shoulder (degrees,
                                          # clockwise; a front paw swung up is negative on the left and positive on the right)
    up_l=None, up_r=None,                 # a front paw held up instead: how far it leans out from upright (degrees)
    beckon_l=0.0, beckon_r=0.0,           # ... and its palm folded forward, 0 to 1, as a lucky cat beckons
    foot_l=(0.0, 0.0, 0.0), foot_r=(0.0, 0.0, 0.0),  # each hind paw moved (across, down) and turned about its heel
    feet_follow=False,                    # the hind paws lean and squash with the body (in the air)
    tail=TAIL_HIDDEN, curl=0.0,           # the tail turned about its root (TAIL_HIDDEN: behind the body; 0: out to its side),
                                          # and its tip curled further (degrees, clockwise)
    scarf=0.0, fringe=0.0,                # the end of the scarf swung (units at its bottom), and its fringe further
    scarf_turn=0.0, ripple=0.0, ripple_at=0.0,  # the end turned about the knot (degrees), and rippling
    still=0.0,                            # 1: nothing stirs on its springs (so that a clip can come round to the picture itself)
    behind=(), before=(),                 # other things to draw, behind it and in front (see things())
)


def rig(pose):
    """Where a pose puts each part: a matrix for the floor ("stand"), the whole figure ("root"),
    the body ("chest"), the head ("neck"), and so on."""
    p = {**BASE, **pose}
    q = p["squash"]
    pivot = FEET if p["pivot"] is None else p["pivot"]
    # (Edge on in a card turn it keeps a sliver of its width: pa.Scene cannot draw a part of no width.)
    width = p["width"] if abs(p["width"]) > 0.03 else math.copysign(0.03, p["width"])
    stand = pa.move(p["x"], p["y"]) @ pa.scale(width, 1.0, about=FEET)
    root = stand @ pa.turn(p["lean"], pivot) @ pa.scale(1 + 0.6 * q, 1 - q, about=FEET)
    chest = root @ pa.scale(1 + 0.012 * p["breath"], 1 + 0.010 * p["breath"], about=BODY_BASE)
    neck = chest @ pa.move(p["head_x"], p["nod"] - 3.0 * p["breath"]) @ pa.turn(p["head"], NECK)
    ground = root if p["feet_follow"] else stand @ pa.scale(1 + 0.3 * q, 1.0, about=FEET)

    def limb(base, key, about):
        dx, dy, a = p[key]
        return base @ pa.move(dx, dy) @ pa.turn(a, about)

    return dict(
        stand=stand, root=root, chest=chest, neck=neck, ground=ground,
        arm_l=chest @ pa.move(p["arm_l"][0], p["arm_l"][1]), arm_r=chest @ pa.move(p["arm_r"][0], p["arm_r"][1]),
        foot_l=limb(ground, "foot_l", HEEL_L), foot_r=limb(ground, "foot_r", HEEL_R),
        tie=chest @ pa.turn(p["scarf_turn"], KNOT),
        tail=chest @ pa.turn(p["tail"], TAIL_ROOT),
    )


def things(items, m):
    """The other things of a pose, ready to draw: each is (part, matrix, how solid), or a
    function that is given the pose's matrices (see rig()) and returns a list of those, for
    things that are held or that sit on Mochi."""
    for item in items:
        for part, matrix, alpha in (item(m) if callable(item) else [item]):
            # (Nothing that has shrunk or faded to nothing: pa.Scene cannot draw a part of no size.)
            if alpha > 0.004 and abs(matrix[0, 0] * matrix[1, 1] - matrix[0, 1] * matrix[1, 0]) > 1e-6:
                yield part, matrix, min(alpha, 1.0)


def lifted(arm):
    """How far a front paw has moved from where it lies on the belly, 0 to 1."""
    dx, dy, a = arm
    return clamp(max(abs(a) / 16.0, abs(dx) / 14.0, abs(dy) / 14.0))


def render(pose, density=DENSITY):
    """One frame: Mochi in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    m = rig(p)
    scene = pa.Scene(VIEW, density, FEET, smooth=1 if density >= 1 else 2)
    for part, matrix, alpha in things(p["behind"], m):
        scene.draw(part, matrix, alpha)
    if p["tail"] < TAIL_HIDDEN - 3.0:     # (turned further back than that it is out of sight behind the body)
        scene.draw(flopped(tail, TAIL_ROOT, p["curl"], 60.0, 330.0), m["tail"])
    scene.draw(body, m["chest"])
    for key, part in (("l", belly_l), ("r", belly_r)):
        away = 1.0 if p["up_" + key] is not None else lifted(p["arm_" + key])
        if away > 0.004:
            scene.draw(part, m["chest"], away)
    scene.draw(foot_l, m["foot_l"])
    scene.draw(foot_r, m["foot_r"])
    scene.draw(head, m["neck"])
    scene.draw(ear_bent(ear_l, EAR_L_BASE, EAR_L_TIP, -p["ear_l"], p["flat_l"]), m["neck"])
    scene.draw(ear_bent(ear_r, EAR_R_BASE, EAR_R_TIP, p["ear_r"], p["flat_r"]), m["neck"])
    eyes = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    for key, kind in zip(("l", "r"), eyes):
        if kind != "open":
            scene.draw(LIDS[(kind, key)], m["neck"])
    if p["mouth"] > 0.02:
        scene.draw(open_mouth(min(p["mouth"], 1.0)), m["neck"])
    scene.draw(hung(p["scarf"], p["fringe"], p["ripple"], p["ripple_at"]), m["tie"])
    scene.draw(band, m["chest"])
    for key, arm, shoulder, forearm, palm, way in (("l", arm_l, SHOULDER_L, forearm_l, palm_l, -1.0),
                                                   ("r", arm_r, SHOULDER_R, forearm_r, palm_r, 1.0)):
        if p["up_" + key] is None:
            scene.draw(flopped(arm, shoulder, p["arm_" + key][2], 30.0, 95.0), m["arm_" + key])
        else:
            held = m["arm_" + key] @ pa.turn(way * p["up_" + key], UP_SHOULDERS[key])
            scene.draw(forearm, held)
            fold = clamp(p["beckon_" + key])
            scene.draw(palm, held @ pa.scale(1.0, 1.0 - 0.5 * fold, about=palm.pivot))
    for part, matrix, alpha in things(p["before"], m):
        scene.draw(part, matrix, alpha)
    return scene.picture()

# ---------------------------------------------------------------- the things in its clips
# Painted from shapes with chibi_art's Canvas, in the picture's colours and with its dark line,
# each once, as a part with its middle at (0, 0); a clip puts one down with a matrix.
YARN, YARN_SHADE, YARN_LIGHT, YARN_STRAND = (206, 180, 224), (158, 126, 196), (236, 222, 246), (132, 100, 172)
GOLD, GOLD_SHADE, GOLD_LIGHT = (246, 204, 96), (204, 150, 52), (255, 240, 176)
HEART, HEART_SHADE = (240, 110, 124), (196, 66, 90)
DUST, DUST_SHADE, DUST_LINE = (250, 244, 232), (222, 206, 190), (156, 128, 112)


def prop(half_width, half_height, draw, name):
    """Something painted on a Canvas that reaches `half_width` and `half_height` units each way
    from its middle, as a part."""
    cv = art.Canvas(-half_width, -half_height, 2 * half_width, 2 * half_height, 1.0)
    draw(cv)
    return pa.Part(Image.fromarray(cv.picture(), "RGBA"), (-half_width, -half_height), (0.0, 0.0), name)


def _yarn(cv):
    """A ball of yarn, the same lavender as the scarf (it is what the scarf was knitted from)."""
    r = 70.0
    m = cv.mask(art.oval(0, 0, r, r))
    cv.paint(m.grown(cv.units(6.0)), LINE)
    cv.paint(m, YARN)
    cv.shade(m, YARN_SHADE, depth=20, soft=6, alpha=0.8)
    # The wound strands: arcs across it, each way.
    for k, (a, off) in enumerate(((-30, -28), (-30, 4), (-30, 34), (40, -40), (40, -6), (40, 28), (95, -18), (95, 20))):
        rad = math.radians(a)
        pts = []
        for u in np.linspace(-1.0, 1.0, 15):
            x, y = u * r * 1.05, off + 22 * (1 - u * u) * (1 if k % 2 else -1)
            pts.append((x * math.cos(rad) - y * math.sin(rad), x * math.sin(rad) + y * math.cos(rad)))
        cv.paint(cv.mask(art.ribbon(pts, 5.5)) & m, YARN_STRAND, 0.75)
    cv.soft(m, art.oval(-26, -30, 22, 12, -35), YARN_LIGHT, blur=4, alpha=0.9)
    # The loose end, trailing off it.
    cv.stroke(spline([(52, 46), (78, 64), (100, 58), (118, 70)], closed=False, n=6), LINE, 11.0)
    cv.stroke(spline([(52, 46), (78, 64), (100, 58), (118, 70)], closed=False, n=6), YARN_STRAND, 5.0)


def _coin(cv):
    """A gold coin, oval, as a lucky cat holds."""
    m = cv.mask(art.oval(0, 0, 46, 62))
    cv.paint(m.grown(cv.units(5.5)), LINE)
    cv.paint(m, GOLD)
    cv.shade(m, GOLD_SHADE, depth=12, soft=4, alpha=0.85)
    cv.stroke(art.oval(0, 0, 32, 46), GOLD_SHADE, 4.5, closed=True, alpha=0.9)
    cv.stroke([(-14, -12), (14, -12)], GOLD_SHADE, 4.0)
    cv.stroke([(-14, 8), (14, 8)], GOLD_SHADE, 4.0)
    cv.soft(m, art.oval(-16, -26, 9, 16, -20), (255, 255, 236), blur=2, alpha=0.95)


def _heart(cv):
    pts = [(0, 54), (-36, 17), (-50, -7), (-41, -32), (-19, -38), (0, -21), (19, -38), (41, -32), (50, -7), (36, 17)]
    m = cv.mask(spline(pts, n=6))
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, HEART)
    cv.shade(m, HEART_SHADE, depth=10, soft=3)
    cv.soft(m, art.oval(-22, -16, 13, 7, -30), (255, 228, 232), blur=1.5, alpha=0.95)


def _exclaim(cv):
    bar = [(-12, -66), (16, -66), (7, 10), (-4, 10)]
    m = cv.mask(spline(bar, n=4)) | cv.mask(art.oval(0, 40, 13, 12))
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, GOLD)
    cv.rim(m, (255, 255, 240), depth=3.5)


def _note(cv):
    """A music note, in the scarf's lavender."""
    head = art.oval(-14, 34, 22, 16, -20)
    stem = [(4, 30), (10, 30), (10, -52), (4, -52)]
    flag = spline([(10, -52), (34, -38), (40, -14), (30, 4), (34, -18), (24, -32), (10, -36)], n=5)
    m = cv.mask(head) | cv.mask(stem) | cv.mask(flag)
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, YARN)
    cv.shade(m, YARN_SHADE, depth=8, soft=3, alpha=0.8)


def _streak(cv):
    """A streak of speed behind a dash."""
    cv.brush([(-150, 0), (150, 0)], DUST_LINE, 11.0, 22.0, taper=0.5, taper_end=0.0, alpha=0.7)
    cv.brush([(-136, 0), (144, 0)], DUST, 4.0, 13.0, taper=0.5, taper_end=0.0)


yarn = prop(132, 92, _yarn, "yarn")
coin = prop(62, 78, _coin, "coin")
heart = prop(64, 66, _heart, "heart")
exclaim = prop(34, 80, _exclaim, "exclaim")
note = prop(56, 64, _note, "note")
streak = prop(160, 22, _streak, "streak")
star = prop(46, 46, lambda cv: art.sparkle(cv, 0, 0, 40, (255, 255, 255), DUST_LINE), "star")
gold_star = prop(46, 46, lambda cv: art.sparkle(cv, 0, 0, 40, (255, 240, 170), LINE), "gold_star")
puffs = [prop(100, 92, lambda cv, k=k: art.puff(cv, 0, 0, 70, DUST, DUST_LINE, seed=k, shade=DUST_SHADE), f"puff{k}") for k in range(3)]


def put(part, x, y, turn=0.0, size=1.0, alpha=1.0, wide=None):
    """A thing put down with its middle at (x, y), turned and sized: an entry for a pose's
    `behind` or `before`."""
    return (part, pa.move(x, y) @ pa.turn(turn) @ pa.scale(size if wide is None else wide, size), alpha)


def cloud(part, x, y, size, life, strength=1.0):
    """A puff of dust at a moment of its short life (0 to 1): it swells quickly and then thins
    away."""
    swell = smooth(life, 0.0, 0.25) * (1 - 0.4 * smooth(life, 0.3, 1.0))
    return put(part, x, y, 0.0, size * swell, strength * (1 - smooth(life, 0.45, 1.0)))

# ---------------------------------------------------------------- moving it about
FLOOR = float(FEET[1])


def hop(t, start, air, height, crouch=0.06, wind=0.16, land=0.2):
    """A hop that leaves the floor at `start` and lands `air` seconds later: (how far up, as a
    negative y; squash). It crouches first, stretches on the way up and squashes as it lands."""
    if start - wind <= t < start:
        return 0.0, crouch * math.sin(math.pi * 0.5 * (t - start + wind) / wind) ** 2 * (1.0 if t < start - 0.03 else 0.6)
    if start <= t < start + air:
        u = (t - start) / air
        return -height * 4 * u * (1 - u), -0.6 * crouch * math.sin(math.pi * u) ** 0.7 * (1 - 0.5 * u)
    if start + air <= t < start + air + land:
        v = (t - start - air) / land
        return 0.0, 1.15 * crouch * (1 - v) ** 2 * math.cos(math.pi * 0.5 * v)
    return 0.0, 0.0


def blink(t, at):
    """The eyes during a blink that starts at any of the times `at`: half shut, shut, half shut."""
    for b in at:
        if b <= t < b + 0.28:
            return "closed" if 0.09 <= t - b < 0.19 else "half"
    return None


def rate(values, fps, loops):
    """How fast each of a row of numbers is changing, per second."""
    n = len(values)
    out = []
    for i in range(n):
        a = values[(i - 1) % n] if (loops or i > 0) else values[i]
        b = values[(i + 1) % n] if (loops or i < n - 1) else values[i]
        out.append((b - a) * fps / 2)
    return out


def prepare(poses, fps, loops):
    """Follow-through, on springs: the ears flick up as Mochi drops and out as it goes up, and
    trail behind its head when that tips; the end of the scarf hangs plumb when it leans, trails
    when it moves and swings on after it stops, its fringe later still; the tail, when it is out,
    trails and curls; and the head sinks and bobs when it lands. A pose's own values for these
    are added to what the springs give."""
    full = [{**BASE, **p} for p in poses]
    side = [math.copysign(1.0, p["width"]) for p in full]
    vx = [v * s for v, s in zip(rate([p["x"] for p in full], fps, loops), side)]     # (as Mochi feels it: turned round, the other way)
    vy = rate([p["y"] + 0.5 * p["nod"] for p in full], fps, loops)
    ay = rate(rate([p["y"] for p in full], fps, loops), fps, loops)
    tip = rate([p["head"] + p["lean"] for p in full], fps, loops)                    # degrees a second
    lean_rate = [math.radians(v) for v in rate([p["lean"] for p in full], fps, loops)]
    out = [dict(p) for p in poses]
    ears = {k: art.settle([clamp(-0.02 * v, -10, 18) + s * 0.06 * w for v, w in zip(vy, tip)], fps, hz, 0.3, loops)
            for k, s, hz in (("ear_l", 1.0, 4.2), ("ear_r", -1.0, 4.6))}
    plumb = [clamp(3.0 * p["lean"] - 0.03 * (v + 300 * r), -70, 70) for p, v, r in zip(full, vx, lean_rate)]
    scarf = art.settle(plumb, fps, 1.7, 0.3, loops)
    late = art.settle(plumb, fps, 1.2, 0.3, loops)
    swish = art.settle([clamp(-0.03 * v, -24, 24) for v in vx], fps, 2.2, 0.32, loops)
    curl = art.settle([clamp(0.03 * v - 0.025 * u, -30, 30) for v, u in zip(vy, vx)], fps, 2.6, 0.3, loops)
    sink = art.settle([clamp(-v / 420.0, -30, 60) for v in ay], fps, 3.3, 0.42, loops)   # a weight on a spring, shaken by the body
    for i, (o, p) in enumerate(zip(out, full)):
        k = 1.0 - p["still"]     # 0 where the clip says nothing may stir (so that it comes round to the picture itself)
        o["ear_l"] = p["ear_l"] + k * ears["ear_l"][i]
        o["ear_r"] = p["ear_r"] + k * ears["ear_r"][i]
        o["scarf"] = p["scarf"] + k * scarf[i]
        o["fringe"] = p["fringe"] + k * 0.8 * (late[i] - scarf[i])
        shown = clamp((TAIL_HIDDEN - p["tail"]) / 30.0)            # (a tail out of sight does not stir)
        o["tail"] = min(p["tail"] + k * shown * swish[i], TAIL_HIDDEN)
        o["curl"] = p["curl"] + k * shown * curl[i]
        o["nod"] = p["nod"] + k * clamp(sink[i], -8, 18)
    # The eyes never jump between open and shut: a frame with the lids half way comes between.
    shut = ("closed", "happy", "squint")
    eyes = [p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"]) for p in full]
    for i, o in enumerate(out):
        if i == 0 and not loops:
            continue
        o["eyes"] = tuple("half" if (was == "open" and now in shut) or (was in shut and now == "open") else now
                          for was, now in zip(eyes[i - 1], eyes[i]))
    return out


def tail_out(amount, angle=8.0):
    """The tail's turn when it is `amount` (0 to 1) of the way out from behind the body to
    `angle`."""
    return lerp(TAIL_HIDDEN, angle, amount)


def raise_paw(amount, up=0.0, key="l"):
    """A front paw on its way up from the belly, `amount` 0 to 1: first swung up from its
    shoulder, its paw coming up across the body; then (from half way) the paw held up, leaning in
    over the body at first and then out to `up` degrees from upright. Returns what to put in a
    pose."""
    way = -1.0 if key == "l" else 1.0
    if amount < 0.5:
        return {"arm_" + key: (0.0, -10.0 * amount, way * 120.0 * amount)}
    return {"up_" + key: lerp(-50.0, up, smooth(amount, 0.5, 1.0))}


def idle(t):
    """Sitting as in the picture: it breathes, blinks and flicks an ear; its tail comes out from
    behind it, swishes, and goes back; it kneads the floor with its front paws, its eyes half
    shut, content; it tips its head to one side, an ear cocked; and gives a slow blink, which is
    how a cat says it likes you. (The clip comes round to the picture itself.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    p = dict(breath=breath, still=1.0 - smooth(t, 0.0, 0.4) * (1 - smooth(t, 7.6, 8.0)))
    p["ear_r"] = 15.0 * bump(t, 0.7, 0.06, 0.05, 0.15) - 6.0 * bump(t, 0.83, 0.05, 0.0, 0.12)     # an ear flick
    out = smooth(t, 1.3, 1.9) * (1 - smooth(t, 3.3, 3.9))       # the tail out from behind, two swishes, and back
    phase = 2 * math.pi * 0.9 * (t - 1.3)
    p["tail"] = tail_out(out, 6.0 + 12.0 * math.sin(phase))
    p["curl"] = out * 16.0 * math.sin(phase - 1.1)
    knead = bump(t, 3.9, 0.3, 1.2, 0.3)                       # kneading, left, right, left, right
    if knead > 0:
        k = math.sin(2 * math.pi * 2.0 * (t - 3.9))
        p["arm_l"] = (0.0, (8.0 * max(0.0, k) - 3.0) * knead, -9.0 * max(0.0, -k) * knead)
        p["arm_r"] = (0.0, (8.0 * max(0.0, -k) - 3.0) * knead, 9.0 * max(0.0, k) * knead)
        p["nod"] = 5.0 * knead
        p["lean"] = 1.2 * k * knead
        if 4.15 <= t < 5.45:
            p["eyes"] = "half"
    curious = bump(t, 5.55, 0.35, 0.75, 0.4)                  # head on one side, an ear cocked
    p["head"] = 8.0 * curious
    p["lean"] = p.get("lean", 0.0) + 1.5 * curious
    p["ear_l"] = -9.0 * bump(t, 5.85, 0.1, 0.2, 0.2)
    if 6.85 <= t < 7.45:                                      # a slow blink
        p["eyes"] = "half" if t < 6.97 or t >= 7.33 else "closed"
    e = blink(t, (1.05, 3.45))
    if e:
        p["eyes"] = e
    return p


# The app moves a walking buddy 0.55 of its height every second, and its height is that of the
# idle clip's frames. A paw on the floor has to go back under the body exactly that fast, or it
# would seem to slip. (main() says so if this is out.)
WALK_SPEED = 498.0                        # units a second
WALK_PERIOD = 0.5                         # seconds for a step with each hind paw
STRIDE = WALK_SPEED * WALK_PERIOD / 4     # how far each paw goes forward and back (units)


def walk(t):
    """A waddle to the right, as a round cat seen from the front must go: each hind paw in turn
    is lifted and brought on while the other, flat on the floor, carries Mochi over it; the body
    rocks from one to the other, the front paws swing, and its tail is up behind it."""
    w = 2 * math.pi * t / WALK_PERIOD
    s = math.sin(w)
    rise = 12 * abs(s)

    def foot(phase):                      # the first half on the floor, going back; then lifted, swinging forward
        phase %= 1.0
        if phase < 0.5:
            return (STRIDE * (1 - 4 * phase), rise, 0.0)
        u = (phase - 0.5) * 2
        return (STRIDE * (2 * smooth(u, 0, 1) - 1), rise - 30 * math.sin(math.pi * u), 10 * math.sin(math.pi * u))

    return dict(lean=1.5 - 4.0 * s, y=-rise, squash=0.02 * math.cos(2 * w), head=2.0 * s, nod=2.0 * math.cos(2 * w),
                foot_l=foot(t / WALK_PERIOD), foot_r=foot(t / WALK_PERIOD + 0.5),
                arm_l=(0.0, -3.0, -8.0 - 8.0 * s), arm_r=(0.0, -3.0, 8.0 - 8.0 * s),
                tail=-4.0 + 6.0 * math.sin(w + 0.8), curl=-14.0 + 10.0 * math.sin(w - 0.4), scarf=-14.0)


def grooming(t):
    """Sitting and washing: it licks a front paw, then wipes its face with it, its eyes shut, two
    long strokes; puts the paw down, pleased with itself, and its tail swishes."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0)
    p = dict(breath=breath)
    up = smooth(t, 0.45, 0.85) * (1 - smooth(t, 4.2, 4.6))   # the paw up
    if up > 0:
        p.update(raise_paw(up, -36.0))
        # Up at its mouth, licked; then over its cheek and up to its ear, and down again, twice.
        lick = smooth(t, 0.75, 0.95) * (1 - smooth(t, 2.2, 2.45))
        wash = smooth(t, 2.3, 2.55) * (1 - smooth(t, 4.0, 4.3))
        stroke = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 2.45) / 0.8) if wash > 0 else 0.0
        if "up_l" in p:
            p["up_l"] += -6.0 * wash + 30.0 * stroke * wash
            p["arm_l"] = (60.0 * lick + 46.0 * wash - 30.0 * stroke * wash,
                          -70.0 * lick - 4.0 * math.sin(2 * math.pi * 3.0 * t) * lick - 60.0 * wash - 50.0 * stroke * wash, 0.0)
            p["beckon_l"] = 0.35 * lick + 0.3 * wash
        p["head"] = -7.0 * up - 4.0 * stroke * wash
        p["nod"] = 16.0 * up
        p["lean"] = -1.5 * up
        p["mouth"] = 0.3 * max(0.0, math.sin(2 * math.pi * 3.0 * t)) * lick
        if 0.85 <= t < 4.3:
            p["eyes"] = "closed" if wash > 0.5 or lick > 0.5 else "half"
        p["ear_l"] = 14.0 * stroke * wash
        p["flat_l"] = 0.4 * stroke * wash
    done = bump(t, 4.5, 0.25, 0.7, 0.3)                       # pleased with itself
    if done > 0:
        p["eyes"] = "happy" if done > 0.4 else p.get("eyes", "open")
        p["head"] = p.get("head", 0.0) + 4.0 * done
    out = smooth(t, 4.4, 4.9) * (1 - smooth(t, 5.4, 5.9))
    p["tail"] = tail_out(out, 4.0 + 12.0 * math.sin(2 * math.pi * 1.2 * (t - 4.4)))
    p["curl"] = out * 18.0 * math.sin(2 * math.pi * 1.2 * (t - 4.4) - 1.0)
    e = blink(t, (0.2, 5.6))
    if e:
        p["eyes"] = e
    return p


def asleep(t):
    """Asleep where it sits, sunk down into its scarf: its eyes shut, its ears gone soft, breathing
    slowly, its tail round beside it; an ear twitches as it dreams. (The app adds the Zs.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    late = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 0.5) / 4.0)
    twitch = bump(t, 2.5, 0.06, 0.05, 0.14)
    return dict(squash=0.05 + 0.01 * breath, breath=breath, eyes="closed", head=5.0 - 1.5 * late, nod=40.0 + 6.0 * breath,
                ear_l=10.0 - 2.0 * late, ear_r=9.0 - 2.0 * late + 14.0 * twitch, flat_l=0.3, flat_r=0.3 - 0.2 * twitch,
                arm_l=(0.0, 5.0, 4.0), arm_r=(0.0, 5.0, -4.0), tail=tail_out(1.0, 30.0), curl=28.0 + 4.0 * late, still=1.0)


def paws_up(t):
    """The clip shown during every built-in dance move: both front paws held up, pumping in
    turn, a bounce on every beat, a happy face, its tail going."""
    w = 2 * math.pi * t
    beat = (t % 0.5) / 0.5
    bounce = math.sin(math.pi * beat) ** 2
    return dict(up_l=16.0 + 8.0 * math.sin(w), up_r=16.0 - 8.0 * math.sin(w),
                arm_l=(0.0, -16.0 * max(0.0, math.sin(w)), 0.0), arm_r=(0.0, -16.0 * max(0.0, -math.sin(w)), 0.0),
                y=-20.0 * bounce, squash=0.03 * math.cos(2 * math.pi * beat), lean=3.0 * math.sin(w), head=-3.5 * math.sin(w + 0.4),
                eyes="happy", mouth=0.45 + 0.15 * bounce, tail=tail_out(1.0, 2.0 + 14.0 * math.sin(2 * w)),
                curl=10.0 * math.sin(2 * w - 1.0))


def carried(t):
    """Picked up: it hangs there, stretched, its front paws up and paddling, its hind paws
    kicking, its ears laid back and its tail hanging down: eyes screwed shut, mewing."""
    w = 2 * math.pi * t / 0.4
    s, quick = math.sin(w), math.sin(2 * w)
    return dict(squash=-0.045 + 0.008 * math.cos(2 * w), lean=2.5 * s, head=-2.0 * s, eyes="squint", mouth=0.55 + 0.1 * quick,
                up_l=40.0 + 8.0 * s, up_r=40.0 - 8.0 * s, arm_l=(0.0, 10.0 * s, 0.0), arm_r=(0.0, -10.0 * s, 0.0),
                ear_l=22.0, ear_r=22.0, flat_l=0.6, flat_r=0.6, feet_follow=True,
                foot_l=(-6.0 * s, 16.0 + 6.0 * max(0.0, s), 12.0 + 12.0 * s), foot_r=(6.0 * s, 16.0 + 6.0 * max(0.0, -s), -12.0 + 12.0 * s),
                tail=-56.0 + 4.0 * quick, curl=-6.0 + 6.0 * quick, scarf=8.0 * s, fringe=6.0 * quick, still=1.0)


def falling(t):
    """Dropping through the air: paws up and out, ears pricked up, mouth wide open, the end of
    the scarf blown up, the tail streaming up."""
    w = 2 * math.pi * t / 0.12
    s = math.sin(w)
    return dict(squash=-0.05, mouth=0.9, up_l=52.0 + 6.0 * s, up_r=52.0 - 6.0 * s, ear_l=-12.0 + 3.0 * s, ear_r=-12.0 - 3.0 * s,
                feet_follow=True, foot_l=(-8.0, 6.0, 18.0 + 5.0 * s), foot_r=(8.0, 6.0, -18.0 + 5.0 * s),
                tail=tail_out(1.0, 24.0), curl=-34.0 + 6.0 * s, scarf_turn=-70.0 + 6.0 * s, ripple=10.0, ripple_at=-w, still=1.0)


def palm_middle(m, key, up, beckon=0.0):
    """Where the middle of a held-up front paw's palm is, given a pose's matrices."""
    way = -1.0 if key == "l" else 1.0
    sx, sy = UP_SHOULDERS[key]
    held = m["arm_" + key] @ pa.turn(way * up, (sx, sy))
    wrist = sy - UP_LENGTH
    return pa.apply(held, (sx, wrist - 30.0 * (1.0 - 0.5 * clamp(beckon))))


# -- Lucky Cat
COIN_IN_PAW = (642.0, 668.0)              # where a coin sits on the right front paw, lying on the belly
COINS = ((1.25, -1.0), (1.75, 1.0), (2.25, -1.0), (2.75, 1.0))   # when a coin tumbles up out from behind it, and which way


def lucky_body(t):
    p = {}
    up = smooth(t, 0.0, 0.3) * (1 - smooth(t, 3.6, 3.95))       # the beckoning paw: up, and down at the end
    if up > 0:
        p.update(raise_paw(up, -4.0, "l"))
    if 0.3 <= t < 3.1 and "up_l" in p:                        # beckoning, on every beat
        beat = ((t - 0.3) % 0.5) / 0.5
        fold = math.sin(math.pi * clamp(beat / 0.55)) ** 2
        p["beckon_l"] = fold
        p["up_l"] -= 7.0 * fold
        p["arm_l"] = (0.0, 10.0 * fold, 0.0)
        p["head"] = -2.5 + 3.5 * fold
        p["y"] = -6.0 * fold
        p["lean"] = -1.5 * fold
    ta = smooth(t, 3.05, 3.25) * (1 - smooth(t, 3.6, 3.95))   # both paws up, coin and all
    if ta > 0:
        p.update(raise_paw(ta, 16.0, "r"))
        if "up_l" in p:
            p["up_l"] = lerp(p["up_l"], 16.0, ta)
            p["beckon_l"] = 0.0
        y, q = hop(t, 3.22, 0.28, 50, wind=0.12)
        p["y"], p["squash"] = y, q
        p["mouth"] = 0.75 * ta
        p["head"] = 0.0
    p["eyes"] = "happy" if 3.15 <= t < 3.75 else ("open", "happy") if 2.0 <= t < 2.45 else "open"
    p["tail"] = tail_out(smooth(t, 0.2, 0.6) * (1 - smooth(t, 3.6, 3.95)), 6.0 + 10.0 * math.sin(2 * math.pi * (t - 0.2)))
    p["curl"] = 12.0 * math.sin(2 * math.pi * (t - 0.2) - 1.0) * smooth(t, 0.2, 0.6) * (1 - smooth(t, 3.6, 3.95))
    return p


def lucky_cat(t):
    """Lucky Cat, eight beats: up comes its paw, and it beckons on every beat, as the lucky cats
    in shop windows do; a gold coin pops into its other paw, more coins tumble up from behind
    it, it winks; and at the end it holds both paws up, coin and all, delighted."""
    p = lucky_body(t)
    before, behind = [], []
    if 0.8 <= t < 3.68:                                       # the coin in its other paw
        pop = 1.0 + 0.3 * bump(t, 0.8, 0.05, 0.0, 0.2)
        if t < 3.08:
            before.append(lambda m, pop=pop: [put(coin, *pa.apply(m["arm_r"], COIN_IN_PAW), -14.0, 0.62 * pop)])
        else:                                                 # ... held up on its palm
            body = lucky_body(t)
            up = body.get("up_r")
            if up is not None:
                before.append(lambda m, up=up: [put(coin, *palm_middle(m, "r", up), 8.0, 0.66)])
        a = bump(t, 0.8, 0.06, 0.15, 0.25)
        if a > 0:
            for dx, dy, size in ((-70, -60, 0.8), (60, -90, 0.6)):
                before.append(lambda m, dx=dx, dy=dy, size=size, a=a: [put(gold_star, pa.apply(m["arm_r"], COIN_IN_PAW)[0] + dx,
                                                                         pa.apply(m["arm_r"], COIN_IN_PAW)[1] + dy, 30 * a, size * a, a)])
    for start, way in COINS:                                  # coins tumbling up from behind it, over and down
        if start <= t < start + 0.9:
            u = (t - start) / 0.9
            x = FEET[0] + way * (240 + 330 * u)
            y = FLOOR - 560 - 700 * u + 900 * u * u
            spin = math.cos(2 * math.pi * 2.5 * u)
            (behind if u < 0.35 else before).append(put(coin, x, y, way * 40 * u, 0.55, 1 - smooth(u, 0.75, 1.0),
                                                        wide=0.55 * (0.25 + 0.75 * abs(spin))))
    ta = bump(t, 3.2, 0.12, 0.3, 0.25)
    if ta > 0:
        for dx, dy, size in ((-420, -980, 1.2), (400, -1040, 1.0), (-300, -620, 0.7), (460, -700, 0.8)):
            before.append(put(gold_star, FEET[0] + dx, FLOOR + dy, 40 * ta, size * ta, ta))
    p["before"], p["behind"] = tuple(before), tuple(behind)
    return p


# -- Yarn Ball
POUNCE, POUNCE_AIR, POUNCE_X = 2.0, 0.45, 300.0      # when Mochi leaves the floor to pounce, for how long, and how far
YARN_STOP = 470.0                                    # where the ball stops, from Mochi's feet
BATS = (2.7, 3.05, 3.4)                              # when it bats the ball up


def mochi_x(t):
    """Where Mochi is in Yarn Ball: over to the ball in one pounce, and back in two hops."""
    if t < POUNCE:
        return 0.0
    if t < POUNCE + POUNCE_AIR:
        return POUNCE_X * smooth(t, POUNCE, POUNCE + POUNCE_AIR)
    if t < 3.9:
        return POUNCE_X
    if t < 4.6:
        return POUNCE_X * (1 - 0.5 * smooth(t, 3.9, 4.2) - 0.5 * smooth(t, 4.3, 4.6))
    return 0.0


def yarn_place(t):
    """Where the ball of yarn is (from Mochi's usual feet), how far up, how much it has rolled
    (degrees), and how squashed: (x, up, roll, squash), or None when it is gone."""
    if t < 1.0:                                       # rolling in from the right
        u = t / 1.0
        x = YARN_STOP + 300.0 * (1 - u) ** 2
        return x, 0.0, -math.degrees((x - YARN_STOP) / 70.0), 0.0
    if t < POUNCE + POUNCE_AIR:
        return YARN_STOP, 0.0, 0.0, 0.0
    if t < 3.65:                                      # pounced on, then batted up, again and again
        up = 0.0
        for b in BATS:
            if b <= t < b + 0.3:
                v = (t - b) / 0.3
                up = 90.0 * 4 * v * (1 - v)
        squash = 0.18 * bump(t, POUNCE + POUNCE_AIR, 0.02, 0.05, 0.15)
        return YARN_STOP + 20.0 * math.sin(2 * math.pi * 1.5 * (t - 2.45)), up, 25.0 * (t - 2.45) * 60, squash
    if t < 4.1:                                       # swatted away to the right
        u = (t - 3.65) / 0.45
        return YARN_STOP + 330.0 * u, 140.0 * 4 * u * (1 - u), 540.0 * u, 0.0
    return None


def yarn_body(t):
    x = mochi_x(t)
    p = dict(x=x)
    look = smooth(t, 0.45, 0.7) * (1 - smooth(t, 1.0, 1.2))       # it spots the ball
    p["head"] = 7.0 * look
    p["ear_l"], p["ear_r"] = -8.0 * look, -8.0 * look
    crouch = smooth(t, 1.1, 1.3) * (1 - smooth(t, 1.92, 2.0))     # crouched, wiggling its bottom, ready to pounce
    if crouch > 0:
        wig = math.sin(2 * math.pi * 5.0 * (t - 1.1))
        p.update(squash=0.08 * crouch, nod=10.0 * crouch, lean=3.5 * wig * crouch, head=4.0 * crouch, ear_l=-10.0 * crouch,
                 ear_r=-10.0 * crouch)
        p["arm_l"] = (0.0, 4.0 * crouch, 0.0)
        p["arm_r"] = (0.0, 4.0 * crouch, 0.0)
    if POUNCE - 0.2 <= t < POUNCE + POUNCE_AIR + 0.25:            # the pounce: up, paws out, and down on the ball
        y, q = hop(t, POUNCE, POUNCE_AIR, 150, crouch=0.08, wind=0.2)
        p["y"], p["squash"] = y, q
        reach = smooth(t, POUNCE - 0.05, POUNCE + 0.1) * (1 - smooth(t, POUNCE + POUNCE_AIR, POUNCE + POUNCE_AIR + 0.2))
        if reach > 0.02:
            p["up_l"], p["up_r"] = -26.0 + 10 * (1 - reach), 44.0 - 10 * (1 - reach)
        p["lean"] = 6.0 * smooth(t, POUNCE - 0.1, POUNCE + 0.1) * (1 - smooth(t, POUNCE + POUNCE_AIR, POUNCE + POUNCE_AIR + 0.2))
        p["mouth"] = 0.5 * bump(t, POUNCE, 0.1, 0.25, 0.1)
    for k, b in enumerate(BATS):                                  # batting it up, right, left, right
        hit = bump(t, b - 0.12, 0.1, 0.06, 0.2)
        if hit > 0:
            key = "r" if k % 2 == 0 else "l"
            p["arm_" + key] = (0.0, -14.0 * hit, (60.0 if key == "r" else -40.0) * hit)
    if 2.5 <= t < 3.75:
        p["eyes"] = "happy"
        p["mouth"] = max(p.get("mouth", 0.0), 0.35)
    swat = bump(t, 3.5, 0.1, 0.05, 0.25)                          # and away it goes
    if swat > 0:
        p["arm_r"] = (0.0, -16.0 * swat, 80.0 * swat)
        p["lean"] = p.get("lean", 0.0) + 4.0 * swat
    for start in (3.9, 4.3):                                      # hopping back
        y, q = hop(t, start, 0.3, 60, wind=0.1)
        if y or q:
            p["y"], p["squash"] = y, q
    pleased = bump(t, 4.65, 0.2, 0.9, 0.3)
    if pleased > 0:
        p["eyes"] = "happy"
        p["head"] = p.get("head", 0.0) - 5.0 * pleased
        p["mouth"] = 0.3 * pleased
    out = smooth(t, 0.4, 0.9) * (1 - smooth(t, 5.3, 5.85))
    hunt = math.sin(2 * math.pi * (5.0 if 1.1 <= t < 2.0 else 1.2) * t)
    p["tail"] = tail_out(out, 4.0 + 10.0 * hunt)
    p["curl"] = out * 22.0 * hunt
    e = blink(t, (0.15, 5.6))
    if e:
        p["eyes"] = e
    return p


def yarn_ball(t):
    """Yarn Ball, twelve beats: a ball of the lavender yarn its scarf was knitted from rolls in.
    Mochi spots it ("!"), crouches and wiggles its bottom, pounces on it, bats it up, left,
    right, left, swats it away, and hops back, very pleased with itself: hearts."""
    p = yarn_body(t)
    before = []
    if 0.45 <= t < 1.25:
        a = bump(t, 0.45, 0.1, 0.45, 0.2)
        before.append(lambda m, a=a: [put(exclaim, *pa.apply(m["neck"], (850.0, 40.0)), 14.0, 0.6 + 0.4 * a, a)])
    place = yarn_place(t)
    if place is not None:
        x, up, roll, squash = place
        fade = smooth(t, 0.0, 0.25) * (1 - smooth(t, 3.85, 4.1))
        before.append(put(yarn, FEET[0] + x, FLOOR - 70.0 * (1 - squash) - up, roll, 1.0, fade, wide=1.0 + squash))
    if POUNCE + POUNCE_AIR <= t < POUNCE + POUNCE_AIR + 0.5:     # dust where it lands
        life = ramp(t, POUNCE + POUNCE_AIR, POUNCE + POUNCE_AIR + 0.5)
        for k, side in enumerate((-1, 1)):
            before.append(cloud(puffs[k], FEET[0] + POUNCE_X + side * (300 + 120 * life), FLOOR - 40 - 30 * life, 0.9, life))
    for k, (dx, start) in enumerate(((-160, 4.75), (140, 5.0), (0, 5.25))):
        a = bump(t, start, 0.15, 0.35, 0.3)
        if a > 0:
            rise = 160 * ramp(t, start, start + 0.8)
            before.append(put(heart, FEET[0] + dx, FLOOR - 1000 - rise - 40 * k, -12 + 12 * k, 0.75, a))
    p["before"] = tuple(before)
    return p


# -- Meow Song
MEOWS = (0.25, 1.25, 2.25)                # when it sings "me-ow"


def meow_body(t):
    w = 2 * math.pi * t / 1.0
    p = dict(lean=5.0 * math.sin(w), head=-4.0 * math.sin(w + 0.4), y=-8.0 * abs(math.sin(2 * w)))
    beat = math.sin(2 * w)
    p["arm_l"] = (0.0, -6.0 * max(0.0, beat), -14.0 * max(0.0, beat))
    p["arm_r"] = (0.0, -6.0 * max(0.0, -beat), 14.0 * max(0.0, -beat))
    for start in MEOWS:                   # "me-" with the mouth a little open, "-ow" wide, its head up
        me = bump(t, start, 0.08, 0.1, 0.06)
        ow = bump(t, start + 0.22, 0.1, 0.2, 0.15)
        if me > 0 or ow > 0:
            p["mouth"] = max(0.35 * me, 0.95 * ow)
            p["nod"] = -10.0 * ow
            p["eyes"] = "happy"
            p["ear_l"], p["ear_r"] = 8.0 * ow, 8.0 * ow
    finale = smooth(t, 3.0, 3.2) * (1 - smooth(t, 3.65, 3.95))
    if finale > 0:
        p.update(raise_paw(finale, 22.0, "l"))
        p.update(raise_paw(finale, 22.0, "r"))
        p.pop("arm_l", None) if "up_l" in p else None
        p.pop("arm_r", None) if "up_r" in p else None
        y, q = hop(t, 3.2, 0.3, 60, wind=0.12)
        p["y"], p["squash"] = y, q
        p["mouth"] = 1.0 * bump(t, 3.15, 0.08, 0.35, 0.15)
        p["eyes"] = "squint" if 3.2 <= t < 3.6 else "happy"
        p["lean"], p["head"] = 0.0, 0.0
    p["tail"] = tail_out(smooth(t, 0.1, 0.5) * (1 - smooth(t, 3.6, 3.95)), 4.0 + 12.0 * math.sin(2 * w + 1.0))
    p["curl"] = 14.0 * math.sin(2 * w) * smooth(t, 0.1, 0.5) * (1 - smooth(t, 3.6, 3.95))
    return p


def floating_note(u, side, j):
    """A note floating up beside the head, `u` (0 to 1) of the way through its short life, on
    one side (-1 left, 1 right), the second of a pair (`j` 1) a little higher: an entry for a
    pose's `before`, which follows the head."""
    def at(m):
        x, y = pa.apply(m["neck"], (513.0 + side * (250 + 220 * u), 450.0 - 420 * u - 50 * j))
        return [put(note, x, y, side * 12 * math.sin(6 * u), 0.55 + 0.25 * smooth(u, 0, 0.2),
                    (1 - smooth(u, 0.7, 1.0)) * smooth(u, 0, 0.1))]
    return at


def meow_song(t):
    """Meow Song, eight beats: it sways to the music and sings, "me-ow!", three times, notes
    floating up from its mouth, its paws keeping time on its belly; then a big finish, both paws
    up, eyes screwed shut, "MEOW!", and stars."""
    p = meow_body(t)
    before = []
    for k, start in enumerate(MEOWS):
        for j in range(2):
            s0 = start + 0.25 + 0.15 * j
            if s0 <= t < s0 + 1.0:
                u = (t - s0) / 1.0
                side = 1 if (k + j) % 2 == 0 else -1
                before.append(floating_note(u, side, j))
    ta = bump(t, 3.25, 0.12, 0.3, 0.25)
    if ta > 0:
        for dx, dy, size, part in ((-430, -960, 1.2, gold_star), (420, -1020, 1.0, gold_star), (-330, -600, 0.7, star),
                                   (470, -650, 0.8, star)):
            before.append(put(part, FEET[0] + dx, FLOOR + dy, 40 * ta, size * ta, ta))
    p["before"] = tuple(before)
    return p


# -- Fishing. The app draws the rod, its line and float, the pond and the catch, the same for
# every buddy, from the point where the clip's paw holds the rod ("grip" in character.json).
# Mochi holds the rod in its right front paw (the one on the side it faces), held up and out
# beside its head, the palm curled round the rod, so the rod goes up and away from its face.
HOLD_UP, HOLD_CURL = 40.0, 0.6            # the paw held up this far out from upright (degrees), its palm this curled
REEL_UP, REEL_CURL = 30.0, 0.8            # ... and while it reels in: drawn in nearer upright, gripping harder


def holding(pose, key, up, curl, at):
    """`pose` with its front paw `key` held up `up` degrees out from upright, its palm curled by
    `curl`, and the middle of that palm at `at` (units), whatever the body does: the paw is moved
    so that it stays on the rod."""
    q = {**pose, "up_" + key: up, "beckon_" + key: curl, "arm_" + key: (0.0, 0.0, 0.0)}
    m = rig(q)
    back = np.linalg.inv(m["chest"])
    want, now = pa.apply(back, at), pa.apply(back, palm_middle(m, key, up, curl))
    q["arm_" + key] = (want[0] - now[0], want[1] - now[1], 0.0)
    return q


GRIP_HOLD = tuple(float(v) for v in palm_middle(rig({"up_r": HOLD_UP}), "r", HOLD_UP, HOLD_CURL))
GRIP_REEL = tuple(float(v) for v in palm_middle(rig({"up_r": REEL_UP}), "r", REEL_UP, REEL_CURL))


def fish_hold(t):
    """Fishing: sitting by the water, the rod held up in its right front paw, waiting patiently
    for a bite. It breathes slowly, its head tipped towards the float, blinks, flicks an ear, and
    its tail comes out and sweeps lazily to and fro. Its paw never leaves the rod, which the app
    draws there; with no rod (when it goes to pick up what it caught) the paw is just held up."""
    w = 2 * math.pi * t / 4.0                                      # (four seconds, and round again)
    p = dict(breath=0.5 - 0.5 * math.cos(2 * w), head=5.0 + 1.5 * math.sin(w), nod=2.0,
             tail=tail_out(1.0, 10.0 + 9.0 * math.sin(w)), curl=14.0 * math.sin(w - 1.1))
    p["ear_l"] = -9.0 * bump(t, 2.2, 0.1, 0.12, 0.2)               # an ear flicks
    if 1.6 <= t < 2.1:                                             # a contented half-shut moment
        p["eyes"] = "half"
    e = blink(t, (0.6, 3.2))
    if e:
        p["eyes"] = e
    return holding(p, "r", HOLD_UP, HOLD_CURL, GRIP_HOLD)


def fish_reel(t):
    """Reeling in a catch: leaning back with the effort, its eyes screwed shut, its ears back and
    its mouth open a little, it pulls at the rod in small tugs, two to the loop, its other paw
    braced and its tail going. Its paw never leaves the rod."""
    u = (t / 0.4) % 1.0
    tug = smooth(u, 0.0, 0.25) * (1 - smooth(u, 0.25, 1.0))      # a quick pull, and a slower give
    p = dict(lean=-2.5 - 1.8 * tug, head=-3.0 - 2.5 * tug, squash=0.012 * tug, eyes="squint", mouth=0.25 + 0.2 * tug,
             flat_l=0.35, flat_r=0.35, arm_l=(0.0, -6.0, -14.0),   # (its other front paw braced, a little up)
             tail=tail_out(1.0, 4.0 + 10.0 * math.sin(2 * math.pi * t / 0.4)), curl=12.0 * math.sin(2 * math.pi * t / 0.4 - 1.0))
    return holding(p, "r", REEL_UP, REEL_CURL, GRIP_REEL)


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, WALK_PERIOD, 20, 1.0),
    "sit": (None, grooming, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Paws Up", paws_up, 1.0, 20, 1.0),
    "dance_lucky_cat": ("Lucky Cat", lucky_cat, 4.0, 20, 0.75),
    "dance_yarn_ball": ("Yarn Ball", yarn_ball, 6.0, 15, 0.7),
    "dance_meow_song": ("Meow Song", meow_song, 4.0, 20, 0.75),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
}
# Where the paw holds the fishing rod in the fishing clips, in units from the feet (the app
# draws the rod from there).
POINTS = {"fish_hold": {"grip": (GRIP_HOLD[0] - FEET[0], GRIP_HOLD[1] - FEET[1])},
          "fish_reel": {"grip": (GRIP_REEL[0] - FEET[0], GRIP_REEL[1] - FEET[1])}}

SHOWCASE = [
    # The picture in the README (docs/mochi.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.12, None),
    ("Paws Up (every dance move)", "dance", 0.25, (200, 170, 240)),
    ("Lucky Cat", "dance_lucky_cat", 1.6, (250, 200, 110)),
    ("Yarn Ball", "dance_yarn_ball", 2.75, (190, 160, 230)),
    ("Meow Song", "dance_meow_song", 1.6, (240, 150, 170)),
    ("Grooming", "sit", 3.0, None),
    ("Napping", "sleep", 2.0, None),
]

TARGET_HEIGHT = 136                       # how tall Mochi sitting still is on screen, in pixels at 100%
# The sheets are saved as WebP with their colours a little lossy (95 of 100) and how see-through
# each pixel is exact: a painted picture packs badly losslessly, for a difference that cannot be
# seen at the size it is shown.
QUALITY = 95


PARTS = dict(head=head, ear_l=ear_l, ear_r=ear_r, band=band, end=end, body=body, arm_l=arm_l, arm_r=arm_r, foot_l=foot_l,
             foot_r=foot_r, belly_l=belly_l, belly_r=belly_r, tail=tail, forearm_l=forearm_l, forearm_r=forearm_r, palm_l=palm_l,
             palm_r=palm_r, yarn=yarn, coin=coin, note=note, **{f"eyes_{kind}_{key}": part for (kind, key), part in LIDS.items()})


def look(folder):
    """Saves every cut-out part on a chequered ground, and Mochi as the frames have it (sitting
    still, its tail out and its paws up, and asleep) on white, green and black: for looking at
    when the cutting is changed."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, part in PARTS.items():
        w, h = part.image.size
        yy, xx = np.mgrid[0:h, 0:w]
        squares = ((xx // 12 + yy // 12) % 2 * 60 + 150).astype(np.uint8)
        ground = Image.fromarray(np.dstack([squares] * 3 + [np.full_like(squares, 255)]), "RGBA")
        ground.alpha_composite(part.image)
        ground.convert("RGB").save(folder / f"part_{name}.png")
    frames = [Image.fromarray(render(pose, DENSITY), "RGBA")
              for pose in ({}, dict(tail=0.0, up_l=16.0, up_r=16.0, eyes="happy", mouth=0.5), asleep(0.0))]
    boxes = [frame.getbbox() for frame in frames]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    w, h = box[2] - box[0] + 20, box[3] - box[1] + 20
    page = Image.new("RGB", (3 * w, 3 * h))
    for row, frame in enumerate(frames):
        for k, colour in enumerate(((255, 255, 255), (0, 230, 60), (16, 16, 18))):
            ground = Image.new("RGBA", (w, h), colour + (255,))
            ground.alpha_composite(frame.crop(box), (10, 10))
            page.paste(ground.convert("RGB"), (k * w, row * h))
    page.save(folder / "standing.png")
    print(f"{folder}: {len(PARTS)} parts and standing.png (sitting still, paws up, and asleep, on white, green and black)")


def check():
    """Is Mochi sitting still the picture? Draws the pose with nothing changed at the picture's
    own size, compares it with the picture inside the figure, and says whether the idle clip
    starts in that very pose."""
    frame = render({}, 1.0)
    x0, y0 = int(-VIEW[0] - FEET[0]), int(-VIEW[1] - FEET[1])     # where the picture's corner is in the frame
    outside = frame.copy()
    outside[y0:y0 + H, x0:x0 + W] = 0
    full = frame[y0:y0 + H, x0:x0 + W]
    alpha = full[..., 3].astype(np.float32) / 255.0
    shown = full[..., :3].astype(np.float32) * alpha[..., None] + PAPER_COLOUR * (1.0 - alpha[..., None])
    colour = np.abs(shown - RGB).max(axis=2)[SOLID]
    print(f"the figure: {int(SOLID.sum())} solid pixels of the picture's {W * H}")
    print(f"colour inside it: differs by at most {int(colour.max())} of 255, on average {colour.mean():.3f} "
          f"({int((colour > 1).sum())} pixels by more than 1, {int((colour > 16).sum())} by more than 16)")
    print(f"its edge (how see-through): differs by at most {float(np.abs(alpha - ALPHA).max()):.3f} of 1 from the figure's own")
    print(f"drawn outside the picture's frame: {int((outside[..., 3] > 0).sum())} pixels")
    _, clip, seconds, fps, _ = CLIPS["idle"]
    poses = prepare([clip(i / fps) for i in range(int(round(seconds * fps)))], fps, True)
    print("the idle clip starts in this pose exactly:", "yes" if np.array_equal(render(poses[0], 1.0), frame) else "no")


def main():
    args = sys.argv[1:]
    if "--showcase" in args:
        art.showcase(PACK.parent.parent / "docs" / "mochi.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--check" in args:
        check()
        return
    if "--parts" in args:
        look(Path(args[args.index("--parts") + 1]))
        return
    only = [a for a in args if not a.startswith("--")]
    manifest = art.build_pack(PACK, "Mochi", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only,
                              quality=QUALITY, points=POINTS)
    # How fast the app will move it when it walks (see WALK_SPEED).
    sitting = int(render({}, DENSITY)[..., 3].any(axis=1).sum()) / DENSITY
    speed = 0.55 * manifest["height"] * sitting / TARGET_HEIGHT
    if abs(speed - WALK_SPEED) > 0.02 * WALK_SPEED:
        print(f"note: the app will walk Mochi at about {speed:.0f} units a second, and WALK_SPEED is {WALK_SPEED:.0f}: "
              "set it to that and build the walk again, or its paws will seem to slip")


if __name__ == "__main__":
    main()
