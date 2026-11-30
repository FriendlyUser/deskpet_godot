#!/usr/bin/env python3
"""Makes Kibo, the baby gorilla, from his picture, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/kibo.png, a picture of him for the README (or --showcase FILE)
    python3 make_frames.py --check         # is Kibo sitting still the picture? (numbers)
    python3 make_frames.py --parts DIR     # saves every cut-out part and a few stills into DIR, to look at
    python3 make_frames.py --outlines FILE # the picture with every part tinted, to check the cuts

Kibo's look is a picture supplied by the project's author: reference.webp, next to this
script. Kibo is a cut-out puppet of that picture. The script takes the picture off its white
paper, cuts it into parts (the head, each ear, the body, each arm with its hand, each leg, each
foot), paints in what each part covered, and then every frame of every clip is those parts
moved, turned and bent with the tools in tools/puppet_art.py. Sitting still, Kibo is the
picture. What the picture does not have is painted by the script in the picture's own colours:
eyelids, an open mouth or one pressed shut, and the things in his clips.

Everything is measured in the picture's own pixels ("units"), from its top-left corner. Each
clip is a function of time that returns a pose; prepare() adds what follows through on springs
(the ears, the head); render() draws a pose.

Needs numpy and pillow. This folder starts with "_" and holds a .gdignore, so the app and Godot
do not load anything from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
import puppet_art as pa                                         # noqa: E402
from chibi_art import bump, clamp, lerp, ramp, smooth, spline  # noqa: E402

# ---------------------------------------------------------------- the picture
PICTURE = pa.load(HERE / "reference.webp")
W, H = PICTURE.size                       # 723 x 720
RGB = np.asarray(PICTURE.convert("RGB"), dtype=np.float32)
PAPER_COLOUR = np.array([255, 255, 255], np.float32)  # the paper the picture is on
LINE = (62, 38, 42)                       # the picture's outline: a very dark plum brown
FEET = (366, 674)                         # the point of the picture that sits on the floor
MIDDLE = (366, 470)                       # a point well inside the figure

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
# The picture is on white paper, and Kibo is dark all round, with a dark line round him nearly
# everywhere: the colour itself says where he ends. Only along the top of his head and his
# left shoulder, where the light catches the tips of his fur, is the edge pale (cream, then
# tan), and the picture has a faint glow a pixel or two wide round the figure.
PAPER = 8.0        # the flood that takes the paper away rises this far above white
STRONG = 110.0     # a colour this far from white is Kibo's, whatever is round it
TINTED = 36.0      # ... and so is one this far, where a band of it touches such a colour
REACH = 6          # (within this many pixels)
FULL = 0.9         # a pixel this far up the slope to the colour beside it is solid
FADE = (1.0, 1.0, 0.8, 0.55, 0.3)       # how the soft edge dies away, pixel by pixel outwards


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
    the pixels outside them). Also returns the top of each pixel's slope."""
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
    return a, top


def figure_alpha():
    """How much of each pixel is Kibo (0 to 1)."""
    left = ~pa.flood(TINT_SMOOTH <= PAPER, BORDER)                   # what the flood leaves: the figure and its glow
    # Whatever strong colour encloses (with gaps of a few pixels in its lines closed).
    strong = left & (TINT_SMOOTH >= STRONG)
    closed = pa.shrink(pa.grow(strong.astype(np.float32), 3), 3) > 0.5
    outside = pa.flood(~closed, BORDER)
    core = pa.flood(~outside, [MIDDLE])
    # Tinted pixels that touch it, where they make a band and not a thin line: the pale tips of
    # the fur along the top of the head.
    band = pa.grow(pa.shrink((left & (TINT_SMOOTH >= TINTED)).astype(np.float32), 2), 2) > 0.5
    for _ in range(REACH):
        core |= grown(core, 1) & left & band & (TINT_SMOOTH >= TINTED)
    alpha, top = soft_edge(core)
    # Outside it the slope runs on down, a ring of pixels at a time, never more solid further out.
    reference = np.where(core, top, 0.0)
    done, last = core.copy(), alpha.copy()
    for k in range(1, len(FADE)):
        ring = grown(done, 1) & ~done
        r, inner = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
        for theirs_r, theirs_a, theirs_done in zip(around(reference), around(last), around(done.astype(np.float32))):
            np.maximum(r, theirs_r * theirs_done, out=r)
            np.maximum(inner, theirs_a * theirs_done, out=inner)
        a = np.minimum(np.clip(TINT / np.maximum(FULL * r, 1.0), 0.0, 1.0), inner)
        alpha[ring] = (a * FADE[k])[ring]
        reference[ring] = r[ring]
        last = np.where(ring, a, last)
        done |= ring
    alpha[alpha < 0.02] = 0.0
    alpha[~flood(alpha > 0, [MIDDLE])] = 0.0                         # no specks: Kibo is one piece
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
# Read off the picture. Polygons run along the picture's dark lines; the feet, which are pale
# grey against dark fur, are told from what is round them by colour, and so are the hands from
# the pale chest round them.
# The head's own outline where it lies over each ear (the middle of the line), from the top.
EAR_L_EDGE = [(252, 186), (243, 198), (239, 212), (237, 228), (236, 244), (234, 257), (231, 267), (226, 276), (219, 284),
              (213, 291), (208, 297)]
EAR_R_EDGE = [(521, 218), (512, 226), (500, 232), (493, 242), (491, 255), (492, 268), (496, 282), (500, 295), (501, 308),
              (500, 320), (503, 332), (515, 338), (522, 341)]
EAR_L_POLY = shifted(EAR_L_EDGE[1:], -2, 0) + [(200, 300), (120, 300), (120, 188), (236, 188)]
EAR_R_POLY = shifted(EAR_R_EDGE, 2, 0) + [(540, 345), (620, 345), (620, 200), (521, 200)]
# The lower edge of the head: its jowls and the fur under its chin, from the notch in its
# outline on the left to the one on the right.
HEAD_BOTTOM = [(222, 349), (232, 360), (242, 372), (255, 384), (275, 395), (300, 403), (335, 407), (375, 408), (415, 406),
               (450, 401), (485, 394), (512, 384), (532, 372), (550, 357)]
# Each arm, with its hand: the line along its top (where the light of the chest meets it, and
# out through the fur of the shoulder to the outline), round its hand, and the line along its
# underside, where it lies over the leg.
ARM_L_POLY = [(100, 380), (165, 392), (182, 420), (195, 446), (207, 436), (222, 431), (236, 432), (245, 439), (251, 445),
              (267, 450), (282, 460), (297, 470), (310, 470), (322, 468), (331, 475), (333, 500), (332, 530), (330, 541),
              (326, 548), (316, 555), (308, 561), (298, 565), (286, 567), (276, 565), (267, 561), (250, 552), (240, 553),
              (225, 550), (210, 545), (190, 538), (172, 531), (160, 526), (100, 526)]
ARM_R_POLY = [(336, 472), (350, 468), (375, 468), (400, 462), (418, 455), (430, 452), (440, 447), (450, 446), (460, 447),
              (467, 444), (477, 442), (482, 444), (520, 420), (548, 400), (570, 385), (640, 385), (640, 522), (562, 522),
              (543, 533), (523, 543), (497, 550), (470, 555), (453, 559),
              (451, 568), (447, 576), (441, 580), (434, 579), (430, 574),   # (round the bracelet's lowest leaf, which hangs over the leg)
              (420, 576), (408, 577), (398, 577), (385, 575), (370, 571), (358, 566), (348, 558), (341, 550), (336, 541),
              (334, 530), (335, 500)]
# The pale chest and belly round the hands (above them, between them and below them) are not
# the arms': they are told from the hands by colour, up to the hands' dark outlines. (Each hand
# takes a ring of the chest a pixel wide with it too, so that it takes the whole of its outline,
# soft edge and all. The faint trace of the line that is left on the chest is painted out once
# the hands move: see chest_clean.)
CHEST_BOX = [(250, 400), (460, 400), (460, 600), (250, 600)]
CHEST_SEEDS = [(345, 440), (366, 430), (330, 575)]
HANDS_MEET = [(318, 495), (350, 495), (350, 560), (318, 560)]   # where the fingers of the two hands meet
# The legs: the two great tufts of fur it sits on, below the arms; and the feet in front. Each
# leg's inner side runs down from under its hand to the floor, behind its foot: on the left
# along the picture's line between the leg and the belly, and on to the floor; on the right
# (where the picture has no line there) from under the hand, past the corner of the foot. These
# are the middles of the line drawn along that side of each leg; the leg ends just beyond it.
LEG_L_INNER = [(279, 566), (285, 576), (290, 586), (294, 602), (297, 622), (299, 642), (300, 660), (301, 678)]
LEG_R_INNER = [(424, 565), (416, 577), (410, 590), (408, 606), (407, 626), (406, 646), (405, 662), (404, 678)]
THIGH_L_POLY = ([(100, 520), (160, 524), (172, 531), (190, 538), (210, 545), (225, 550), (240, 553), (250, 552), (267, 561), (276, 564)]
                + shifted(LEG_L_INNER, 3, 0) + [(304, 700), (100, 700)])
THIGH_R_POLY = ([(640, 515), (562, 522), (543, 533), (523, 543), (497, 550), (470, 555), (446, 562), (432, 568)]
                + shifted(LEG_R_INNER, -3, 0) + [(401, 700), (640, 700)])
FOOT_L_ZONE = [(256, 600), (275, 588), (290, 583), (305, 584), (322, 590), (334, 600), (336, 630), (330, 652), (320, 664),
               (290, 668), (262, 664), (252, 630)]
FOOT_R_ZONE = [(344, 600), (358, 589), (380, 585), (398, 588), (408, 597), (413, 630), (407, 660), (396, 670), (365, 670),
               (352, 657), (346, 630)]

# What each part turns about.
NECK = (370.0, 405.0)                     # the head tips about this
EAR_L_ROOT = (236.0, 250.0)               # where each ear joins the head (behind it)
EAR_R_ROOT = (496.0, 285.0)
SHOULDER_L = (186.0, 428.0)               # the arms swing about these, under the fur of the shoulders
SHOULDER_R = (546.0, 424.0)
HIP_L = (228.0, 590.0)                    # the legs are narrowed towards these, and turn about where they meet the floor below them
HIP_R = (504.0, 590.0)
HEEL_L = (300.0, 664.0)                   # the feet rock on their heels
HEEL_R = (392.0, 668.0)
BODY_BASE = (366.0, 674.0)                # the body swells and settles about its base
HIPS = (366.0, 610.0)                     # and sways about his hips

_fig = ALPHA > 0
PALE = _fig & (LUM > 118)                 # the grey of its face, chest, hands and feet, and the light on its fur
DARK = _fig & (LUM < 80)


def whole(mask):
    """A yes/no mask with its holes filled in."""
    return ~flood(~mask, BORDER)


def more(mask, by=2):
    """A part that lies over another, a little larger: enough to take the whole of its own
    outline with it, soft edge and all, so that no ghost of the line stays behind on the part
    beneath when it moves."""
    return grown(mask, by) & _fig


def by_colour(zone, seed, reach=7):
    """A pale part on a darker ground: the pale pixels joined to `seed` inside the polygon
    `zone`, holes filled, and the dark line beside them (inside `zone`)."""
    z = poly(zone) > 0.5
    part = whole(flood(PALE & z, [seed]))
    return part | (grown(part, reach) & DARK & z)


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


FOOT_L = more(by_colour(FOOT_L_ZONE, (290, 615)))
FOOT_R = more(by_colour(FOOT_R_ZONE, (375, 615)))
_gap = whole(flood(PALE & (poly(CHEST_BOX) > 0.5), CHEST_SEEDS))     # (with the strokes of fur on it)
ARM_L = more(_fig & (poly(ARM_L_POLY) > 0.5) & ~_gap, 1)
ARM_R = more(_fig & (poly(ARM_R_POLY) > 0.5) & ~_gap, 1) & ~ARM_L
# (The lines where the fingers meet, between the two polygons, go to the hand nearest them.)
_meet = _fig & ~_gap & ~ARM_L & ~ARM_R & (poly(HANDS_MEET) > 0.5)
ARM_L, ARM_R = share_out([ARM_L, ARM_R], among=ARM_L | ARM_R | _meet)
EAR_L = _fig & (poly(EAR_L_POLY) > 0.5)
EAR_R = _fig & (poly(EAR_R_POLY) > 0.5)
_above = poly(HEAD_BOTTOM + [(640, 357), (640, 0), (100, 0), (100, 349)]) > 0.5
HEAD = more(_fig & _above & ~EAR_L & ~EAR_R) & ~ARM_L & ~ARM_R
EAR_L &= ~HEAD
EAR_R &= ~HEAD
THIGH_L = _fig & (poly(THIGH_L_POLY) > 0.5) & ~ARM_L & ~FOOT_L & ~FOOT_R
THIGH_R = _fig & (poly(THIGH_R_POLY) > 0.5) & ~ARM_R & ~FOOT_L & ~FOOT_R
TORSO = _fig & ~(HEAD | EAR_L | EAR_R | ARM_L | ARM_R | THIGH_L | THIGH_R | FOOT_L | FOOT_R)


# What is left of the body after the cuts may have a few slivers of the other parts' outlines
# in it, away from the body itself: each goes to the part it lies against.
_body = flood(TORSO, [(366, 440), (334, 496), (320, 575), (338, 620)])   # (the chest, and the belly between the hands and the feet)
HEAD, EAR_L, EAR_R, TORSO, ARM_L, ARM_R, THIGH_L, THIGH_R, FOOT_L, FOOT_R = share_out(
    [HEAD, EAR_L, EAR_R, _body, ARM_L, ARM_R, THIGH_L, THIGH_R, FOOT_L, FOOT_R], among=_fig & SOLID)


def share_soft_edge(parts):
    """`parts` are yes/no masks that between them hold every solid pixel of the figure once.
    Returns them with the figure's soft outside edge shared out afresh: each soft pixel goes to
    the part whose solid pixels it touches (so that every pixel of that edge is drawn once)."""
    return share_out([m & SOLID for m in parts], among=_fig)


HEAD, EAR_L, EAR_R, TORSO, ARM_L, ARM_R, THIGH_L, THIGH_R, FOOT_L, FOOT_R = share_soft_edge(
    [HEAD, EAR_L, EAR_R, TORSO, ARM_L, ARM_R, THIGH_L, THIGH_R, FOOT_L, FOOT_R])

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


# The fine grain of the picture's fur (its strokes and specks, without their colour), from the
# middle of the body's right side, where there is nothing but fur: laid over a patch painted
# in, it keeps the patch from looking smoother than the fur round it.
# (Its few bright dashes are toned down: repeated, they would show as a pattern.)
_grain_box = (470, 600, 560, 660)
_g = RGB[_grain_box[1]:_grain_box[3], _grain_box[0]:_grain_box[2]]
GRAIN = np.clip((_g - pa.blur(_g, 4)).mean(axis=2), -12.0, 12.0)


def grain_field(seed=3):
    """The fur's grain over the whole picture, with no pattern in it: copies of the patch of
    grain, each faded out softly towards its edges, are laid down overlapping, every one a
    little off a regular grid and some of them turned half round (which keeps the slant of the
    strokes), and added up. (Tiled, the same few bright dashes came round in rows.) The copies
    are placed from a fixed seed, so every build is the same."""
    rng = np.random.default_rng(seed)
    gh, gw = GRAIN.shape
    window = (np.sin(np.pi * (np.arange(gh) + 0.5) / gh)[:, None] * np.sin(np.pi * (np.arange(gw) + 0.5) / gw)[None, :]) ** 2
    total = np.zeros((H + 3 * gh, W + 3 * gw), np.float32)
    weight = np.zeros_like(total)
    for y in range(0, H + gh, gh // 2):
        for x in range(0, W + gw, gw // 2):
            oy, ox = y + int(rng.integers(0, gh // 2)), x + int(rng.integers(0, gw // 2))
            tile = GRAIN if rng.random() < 0.5 else GRAIN[::-1, ::-1]
            total[oy:oy + gh, ox:ox + gw] += tile * window
            weight[oy:oy + gh, ox:ox + gw] += window ** 2
    return (total / np.sqrt(np.maximum(weight, 1e-3)))[gh:gh + H, gw:gw + W]


GRAIN_FIELD = grain_field()


def grained(image, region, strength=0.8):
    """The RGB array `image` with the fur's grain laid over the pixels of `region`."""
    out = image.copy()
    out[region] = np.clip(out[region] + strength * GRAIN_FIELD[region][:, None], 0, 255)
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


def painted(paint):
    """What was drawn on a pa.Paint, as an RGBA array the size of the picture."""
    out = np.zeros((H, W, 4), np.float32)
    layer = np.asarray(paint.image.reduce(paint.k), dtype=np.float32)
    x0, y0 = int(round(paint.box[0])), int(round(paint.box[1]))
    h, w = layer.shape[:2]
    out[y0:y0 + h, x0:x0 + w] = layer[:H - y0, :W - x0]
    return out


def brush(paint, points, colour, width, width_end=None, taper=0.0, taper_end=None, alpha=1.0, curved=True):
    """A stroke along the points on a pa.Paint: `width` wide at the start and `width_end` at the
    end, drawn out to a point over the first `taper` and the last `taper_end` of its length."""
    path = spline(points, closed=False, n=8) if curved and len(points) > 2 else list(points)
    shape = art.ribbon(path, width, width_end, taper, taper_end)
    if shape:
        paint.polygon(shape, colour, alpha)
    return paint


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


def under(mask, top, reach):
    """Where a part that lies beneath runs on under the part on top of it: the solid pixels of
    `top` within `reach` of `mask`."""
    return grown(mask, reach) & top & SOLID


_fur = SOLID & ~PALE & (LUM > 62)         # fur, and not the lines on it

# -- the ears: each carried on behind the head
_ears = CLEAN.copy()
_ear_under = {}
for _key, _ear, _top in (("l", EAR_L, 200), ("r", EAR_R, 228)):
    # (Not above the top of the ear: a twitch turns the ear about its root, and what is carried
    # on up there would swing out from behind the head.)
    _u = under(_ear, HEAD, 34) & (YS > _top)
    # (Painted from the ear's own colours a little way off: right beside the head the ear is in
    # the shadow of the head's outline, and that would paint what is hidden dark.)
    _ears = fill_from(_ears, _ear & SOLID & ~grown(HEAD, 5) & (LUM > 90), _u & inside(HEAD), reach=(4, 8, 16, 32), even=3)
    _ear_under[_key] = _u
EAR_L_ALL = tucked(EAR_L, HEAD) | _ear_under["l"]
EAR_R_ALL = tucked(EAR_R, HEAD) | _ear_under["r"]

# -- the body: all of it, as if nothing lay over it. Under the head its fur runs on up under the
# chin; under the arms are its sides and the pale front of its chest and belly; under the legs
# and the feet, its belly and the fur between its legs.
TORSO_SHAPE = [(330, 314), (290, 318), (256, 330), (222, 349), (200, 362), (180, 395), (170, 420), (168, 445), (170, 475), (177, 505), (188, 533),
               (203, 556), (225, 575), (255, 590), (285, 602), (300, 630), (325, 646), (352, 646), (380, 632), (402, 604),
               (440, 594), (478, 584), (510, 568), (532, 547), (548, 520), (558, 490), (562, 460), (562, 430), (558, 400),
               (552, 375), (550, 357), (514, 332), (478, 319), (440, 314)]
OUTLINE_HIDDEN = TORSO_SHAPE[5:30]        # its outline where the arms and the legs hide it: down its sides and round its bottom
# The pale front of the chest and belly, where the hands and arms hide it.
BELLY_PATCH = [(250, 400), (251, 445), (256, 480), (266, 515), (280, 550), (292, 580), (306, 600), (326, 610), (352, 610),
               (376, 600), (396, 580), (418, 550), (436, 510), (446, 475), (451, 447), (452, 410)]
_shape = poly(TORSO_SHAPE) > 0.5
_over = [HEAD, ARM_L, ARM_R, THIGH_L, THIGH_R, FOOT_L, FOOT_R]
_hidden = _shape & SOLID & ~TORSO
_new = _hidden & np.logical_or.reduce([inside(m) for m in _over])
_pale_side = poly(BELLY_PATCH, soft=5)[..., None]
FAR = (2, 4, 8, 16, 32, 64, 128)          # (how far a fill reaches: some of what is hidden is a long way from anything like it)
# (From the chest a little way off the hands: right beside them it has a trace of their outlines.)
_light = fill_from(CLEAN, TORSO & SOLID & PALE & (YS > 405) & ~grown(ARM_L | ARM_R, 4), _new & (_pale_side[..., 0] > 0.01), reach=FAR, even=6)
_dark = fill_from(CLEAN, TORSO & _fur, _new, reach=FAR, even=6)
_torso = CLEAN.copy()
_torso[_new] = (_light * _pale_side + _dark * (1 - _pale_side))[_new]
_torso = grained(_torso, _new & (poly(BELLY_PATCH) < 0.5), 0.9)
_p = pa.Paint((150, 380, 580, 670))
brush(_p, OUTLINE_HIDDEN, LINE, 6.0)
lay(_torso, _p, clip=_new)
TORSO_ALL = tucked(TORSO, *_over) | (_shape & SOLID)

# -- the legs: each carried on up under its arm, and in behind its foot. Each has its outline
# drawn all round what was hidden: from where its outline comes out from under the arm on the
# outside, over its top and down its inner side to the floor, joining the picture's own lines.
THIGH_L_TOP = [(162, 526), (180, 506), (205, 498), (232, 498), (258, 506), (276, 520), (284, 538), (283, 554)]
THIGH_R_TOP = [(561, 524), (550, 505), (522, 496), (492, 496), (462, 504), (442, 518), (431, 536), (426, 552)]
LEG_L_LINE, LEG_R_LINE = THIGH_L_TOP + LEG_L_INNER, THIGH_R_TOP + LEG_R_INNER
_legs = CLEAN.copy()
_leg_all = {}
LEG_TOP_MASKS = {}
for _key, _thigh, _line, _inner, _arm, _foot in (("l", THIGH_L, LEG_L_LINE, LEG_L_INNER, ARM_L, FOOT_L),
                                                  ("r", THIGH_R, LEG_R_LINE, LEG_R_INNER, ARM_R, FOOT_R)):
    _in = 3 if _key == "l" else -3                     # (towards the middle)
    _far = (100, 700) if _key == "l" else (640, 700)
    _shape_leg = poly(_line[:-len(_inner)] + shifted(_inner, _in, 0) + [(_inner[-1][0] + _in, 700), _far, (_far[0], _line[0][1])]) > 0.5
    _u = _shape_leg & SOLID & ~_thigh & (_arm | _foot)
    _hid = _u & (inside(_arm) | inside(_foot))
    # (Painted from the leg's fur away from the arm: right under the arm it is purple with the
    # soft edge of the arm's dark line.)
    _legs = fill_from(_legs, _thigh & _fur & ~grown(_arm, 10), _hid, reach=FAR, even=5)
    _legs = grained(_legs, _hid, 0.9)
    _p = pa.Paint((140, 480, 600, 690))
    brush(_p, _line, LINE, 6.0)
    lay(_legs, _p, clip=_hid)
    _leg_all[_key] = _thigh | (tucked(_thigh, _arm, _foot) & _shape_leg) | _u
    # The dark line along the underside of the arm, in the picture, is shared by the arm and the
    # leg it lies on, and the leg keeps the lower half of it, and the arm's outermost pixels over
    # it (see inside()): once the arm or the leg moves, that would be a dark crease across the top
    # of the leg. Where it is, but for along the outside of the figure, where it runs into the
    # leg's outline:
    _crease = ((grown(_arm, 6) & _thigh) | (_u & _arm & ~inside(_arm))) & (LUM < 75) & ~grown(~SOLID, 6)
    LEG_TOP_MASKS[_key] = grown(_crease, 2) & _leg_all[_key] & SOLID
THIGH_L_ALL, THIGH_R_ALL = _leg_all["l"], _leg_all["r"]

# -- the top of each leg, clean: the crease painted out, once, as fur (with the leg's own
# outline drawn on where that runs through it), and laid over the leg whenever the leg or the
# arm has moved (see render()). (On the left the picture has a line down the inner side of the
# leg, from under the hand, and the outline drawn on goes on into it; on the right it has none.)
_tops = _legs.copy()
for _key, _thigh, _arm, _top_line in (("l", THIGH_L, ARM_L, LEG_L_LINE), ("r", THIGH_R, ARM_R, THIGH_R_TOP)):
    _crease = LEG_TOP_MASKS[_key]
    _known = ((_thigh & _fur & ~grown(_arm, 10)) | (_leg_all[_key] & inside(_arm))) & ~grown(_crease, 2)
    _tops = fill_from(_tops, _known, _crease, reach=(2, 4, 8, 16, 32), even=3)
    _tops = grained(_tops, _crease, 0.9)
    _p = pa.Paint((140, 480, 600, 690))
    brush(_p, _top_line, LINE, 6.0)
    lay(_tops, _p, clip=_crease)

# -- the arms: each is cut from the body through the fur of its shoulder, softly, and a cap of
# that fur (the body's, as the picture has it) lies over the top of the arm, so that the arm
# turns under it and no edge shows.
ARM_L_CUT = [(165, 392), (182, 420), (195, 446)]
ARM_R_CUT = [(482, 444), (520, 420), (548, 400), (570, 385)]
_body_side_l = poly(ARM_L_CUT + [(240, 420), (200, 360)])                     # the body's side of each cut
_body_side_r = poly(ARM_R_CUT + [(590, 350), (470, 405)])
# (Only where the body lies beneath, solid: near the outline of the shoulder the arm stays solid.)
_beneath = pa.feather(shrunk(TORSO_ALL & SOLID, 3), 1.5)
ARM_L_FADE = 1.0 - pa.feather(_body_side_l, 4) * _beneath
ARM_R_FADE = 1.0 - pa.feather(_body_side_r, 4) * _beneath
_soft_cut = (ARM_L_FADE < 0.999) | (ARM_R_FADE < 0.999)
CAP_L = [(140, 380), (178, 384), (198, 404), (208, 428), (204, 452), (188, 464), (166, 468), (140, 468)]
CAP_R = [(600, 372), (556, 372), (528, 394), (516, 424), (522, 452), (540, 464), (566, 468), (600, 468)]
# (Under the soft cut the body keeps the picture's own pixels, so that it is the picture there
# with the arm in its place; the cap hides them when the arm moves.)
_torso = np.where(grown(_soft_cut, 2)[..., None], CLEAN, _torso)
# Right beside the hands the chest keeps the picture's pixels, which have a trace of the hands'
# outlines in them, and so do the outermost pixels under each hand (and the line where the two
# hands meet). A clean ring of chest is painted there, from the chest away from the outlines and
# from what is painted in under the hands, and laid over the body only once the hands have moved
# away (see render()). It is laid with what is painted under the hands, so that its soft edge
# falls only on clean chest, away from the outlines, and on what it is the same as.
_hands = ARM_L | ARM_R
_in_chest = (poly(CHEST_BOX) > 0.5) & SOLID & ~(HEAD | THIGH_L | THIGH_R | FOOT_L | FOOT_R)
_ring = grown(_hands, 6) & ~inside(ARM_L) & ~inside(ARM_R) & _in_chest
_clean = fill_from(_torso, (_gap & SOLID & ~grown(_hands, 6)) | (_new & _hands), _ring, reach=(2, 4, 8, 16), even=2)
CHEST_CLEAN = (_ring | (_new & _hands)) & _in_chest

# ---------------------------------------------------------------- the face
# At rest the picture's face is untouched. What it can do besides is painted here, once: each
# eye half shut, shut, smiling, screwed up or a little lowered (the grey of the face carried on
# over the eye, and the lid's line drawn on that), and an open mouth or one pressed shut (over a
# muzzle with its smile painted out).
LASH = (44, 24, 28)
EYES = {  # the middle of each eye, and half its width and height
    "l": dict(cx=289.3, cy=255.0, rx=19.0, ry=20.0),
    "r": dict(cx=398.0, cy=265.5, rx=20.5, ry=21.5),
}
_eyes_wide = {k: poly(art.oval(e["cx"], e["cy"], e["rx"] + 5.0, e["ry"] + 5.0)) > 0.5 for k, e in EYES.items()}
_both_eyes = _eyes_wide["l"] | _eyes_wide["r"]
_head = CLEAN.copy()
_no_eyes = fill_from(_head, HEAD & SOLID & PALE & ~grown(_both_eyes, 3) & (YS < 300), _both_eyes, reach=(2, 4, 8, 16), even=4)


def _eye_point(e, s, v):
    """A point of an eye: s runs from -1 at its left to 1 at its right, v from -1 at its top to
    1 at its bottom."""
    return (e["cx"] + s * e["rx"], e["cy"] + v * e["ry"])


def _lid(key, kind):
    """One eye in another state, as a part to lay over the head."""
    e = EYES[key]
    image = _no_eyes.copy()
    wide = _eyes_wide[key]
    box = (int(e["cx"] - 2 * e["rx"]), int(e["cy"] - 2 * e["ry"]), int(e["cx"] + 2 * e["rx"]), int(e["cy"] + 2 * e["ry"]))
    p = pa.Paint(box)
    steps = [i / 10 - 1 for i in range(21)]

    def arc(v_of_s, w, taper=0.3, reach=1.0):
        brush(p, [_eye_point(e, reach * s, v_of_s(s)) for s in steps], LASH, w, taper=taper, taper_end=taper, curved=False)

    mask = wide
    if kind == "closed":                  # asleep, or the middle of a blink: a curve that hangs down
        arc(lambda s: 0.12 + 0.34 * (1 - s * s), 6.5, taper=0.3, reach=1.05)
    elif kind == "happy":                 # a smile: a curve that arches up
        arc(lambda s: 0.36 - 0.62 * (1 - s * s) ** 0.9, 7.0, taper=0.3, reach=1.05)
    elif kind == "squint":                # screwed up tight: > on the left, < on the right
        d = -1 if key == "l" else 1
        brush(p, [_eye_point(e, -0.85 * d, -0.55), _eye_point(e, 0.55 * d, 0.0), _eye_point(e, -0.85 * d, 0.55)], LASH, 6.5,
              taper=0.2, taper_end=0.2, curved=False)
    elif kind in ("half", "low"):         # the lid half way down, or a little way (looking down): the top of the eye is covered
        top, curve, width = (-0.02, 0.12, 6.0) if kind == "half" else (-0.58, 0.22, 5.0)

        def line(s):
            return top - curve * (1 - s * s)
        arc(line, width, taper=0.1, reach=1.06)
        above = poly([_eye_point(e, s, line(s) + 0.04) for s in (-1.6, *steps, 1.6)] + [_eye_point(e, 1.6, -1.8), _eye_point(e, -1.6, -1.8)])
        mask = wide & (above > 0.5)
        image = np.where(mask[..., None], image, _head)        # below the lid the eye is the picture's
    lay(image, p)
    return cut(image, soften(grown(wide, 3), 2), NECK, f"{kind}_{key}")


LIDS = {(kind, key): _lid(key, kind) for kind in ("half", "closed", "happy", "squint", "low") for key in ("l", "r")}

# The mouth. The picture's smile is a single line; the muzzle is painted again without it (but
# for the little hooks at its ends), and an open mouth is drawn on that whenever the mouth opens.
SMILE = [(279.5, 314), (286, 320), (296, 326.5), (306, 331), (318, 334.5), (330, 336), (342, 335.5), (354, 333), (365, 328),
         (374, 322), (382, 315.5)]
MOUTH_MIDDLE = (331.0, 336.0)
MOUTH_INSIDE, MOUTH_DEEP, TONGUE = (112, 46, 58), (72, 26, 36), (214, 120, 132)
_line_zone = np.zeros((H, W), bool)
_p = pa.Paint((260, 296, 400, 352))
brush(_p, SMILE, (0, 0, 0), 9.0)
_line_zone = np.asarray(_p.part().image, dtype=np.float32)[..., 3] > 0
_zone = np.zeros((H, W), bool)
_zone[296:296 + _line_zone.shape[0], 260:260 + _line_zone.shape[1]] = _line_zone
_no_mouth = fill_from(_head, HEAD & SOLID & PALE & ~grown(_zone, 2) & (YS > 300) & (YS < 372), _zone, reach=(2, 4, 8, 16), even=4)
# Pressed shut, his mouth is a flat line, which those little hooks would not suit: for that the
# muzzle is painted again without the smile, a little more widely (no trace of its edge is left
# beside the flat line), and without the hooks.
_p = pa.Paint((250, 290, 410, 360))
brush(_p, SMILE, (0, 0, 0), 14.0)
for _x, _y in ((278.0, 311.0), (384.0, 314.0)):          # the hooks
    _p.ellipse(_x, _y, 8.0, 8.0, (0, 0, 0))
_line_zone = np.asarray(_p.part().image, dtype=np.float32)[..., 3] > 0
_set_zone = np.zeros((H, W), bool)
_set_zone[290:290 + _line_zone.shape[0], 250:250 + _line_zone.shape[1]] = _line_zone
_no_smile = fill_from(_head, HEAD & SOLID & PALE & ~grown(_set_zone, 2) & (YS > 296) & (YS < 372), _set_zone, reach=(2, 4, 8, 16), even=4)
_mouths = {}


def mouth_part(kind, amount):
    """The mouth, opened: "open" is the smile opened downwards into a grin, `amount` 1 about
    as deep as the eyes are wide; "oh" is a small round mouth, `amount` 1 the size of an eye.
    Or "set": pressed shut, the smile drawn out flat (`amount` 1: a straight line, a little
    shorter than the smile). As a part to lay over the head (cached)."""
    key = (kind, round(amount * 20))
    if key in _mouths:
        return _mouths[key]
    a = key[1] / 20
    box = (256, 296, 408, 400)
    p = pa.Paint(box)
    if kind == "open":
        n = len(SMILE)
        lower = []
        for i, (x, y) in enumerate(SMILE):
            s = 2 * i / (n - 1) - 1
            lower.append((x + 2.0 * s * a, y + 26.0 * a * (1 - s * s) ** 0.75))
        shape = spline(SMILE + lower[::-1][1:-1], closed=True, n=6)
        p.polygon(shape, MOUTH_DEEP)
        mx, my = MOUTH_MIDDLE
        p.ellipse(mx + 2, my + 16.0 * a, 26.0 * min(1.0, a + 0.2), 9.0 * a, TONGUE, alpha=0.95)
        p.polygon(spline(SMILE + [(x, y + 7.0 * a * (1 - (2 * i / (n - 1) - 1) ** 2)) for i, (x, y) in enumerate(SMILE)][::-1][1:-1],
                         closed=True, n=6), MOUTH_INSIDE, alpha=0.6)
        brush(p, shape + shape[:1], LINE, 4.5, curved=False)
    elif kind == "set":
        n = len(SMILE)
        (x0, y0), (x1, y1) = SMILE[0], SMILE[-1]
        line = []
        for i, (x, y) in enumerate(SMILE):
            s = 2 * i / (n - 1) - 1
            # (Straight across from end to end, but for a slight sag, a little lower than the
            # ends of the smile and drawn in a little from them.)
            flat_x, flat_y = x - 6.0 * s, y0 + (y1 - y0) * (s + 1) / 2 + 2.0 + 3.0 * (1 - s * s)
            line.append((lerp(x, flat_x, a), lerp(y, flat_y, a)))
        brush(p, line, LINE, 6.5, taper=0.18, taper_end=0.18)
    else:
        mx, my = MOUTH_MIDDLE
        oval = art.oval(mx, my - 2.0, 9.0 * a + 3.0, 11.0 * a + 2.0)
        p.polygon(oval, MOUTH_DEEP)
        p.ellipse(mx, my + 5.0 * a, 6.0 * a, 4.0 * a, TONGUE, alpha=0.9)
        brush(p, oval + oval[:1], LINE, 4.5, curved=False)
    muzzle, zone = (_no_smile, _set_zone) if kind == "set" else (_no_mouth, _zone)
    image = muzzle.copy()
    lay(image, p)
    drawn = np.zeros((H, W), bool)
    painted = np.asarray(p.part().image, dtype=np.float32)[..., 3] > 0
    drawn[box[1]:box[1] + painted.shape[0], box[0]:box[0] + painted.shape[1]] = painted
    _mouths[key] = cut(image, soften(grown(drawn | zone, 2), 2) * SOLID, NECK, f"mouth_{kind}")
    return _mouths[key]


# ---------------------------------------------------------------- the parts
head = cut(_head, edge(HEAD), NECK, "head")
ear_l = cut(_ears, edge(EAR_L_ALL), EAR_L_ROOT, "ear_l")
ear_r = cut(_ears, edge(EAR_R_ALL), EAR_R_ROOT, "ear_r")
torso = cut(_torso, edge(TORSO_ALL), BODY_BASE, "torso")
chest_clean = cut(_clean, soften(CHEST_CLEAN), BODY_BASE, "chest_clean")
# (A cap keeps a little inside the body's outline, and is soft all round, so that it never
# makes an edge of its own.)
_in_body = shrunk(_shape, 5)
cap_l = cut(CLEAN, pa.feather(poly(CAP_L) * _in_body, 4) * SOLID, BODY_BASE, "cap_l")
cap_r = cut(CLEAN, pa.feather(poly(CAP_R) * _in_body, 4) * SOLID, BODY_BASE, "cap_r")
arm_l = cut(CLEAN, edge(ARM_L) * ARM_L_FADE, SHOULDER_L, "arm_l")
arm_r = cut(CLEAN, edge(ARM_R) * ARM_R_FADE, SHOULDER_R, "arm_r")
# Raised high, an arm comes up from behind the shoulder: then it is drawn behind the body, cut
# off cleanly at the shoulder (a soft edge there would show beside the body).
arm_l_up = cut(CLEAN, edge(ARM_L & (_body_side_l < 0.5)), SHOULDER_L, "arm_l_up")
arm_r_up = cut(CLEAN, edge(ARM_R & (_body_side_r < 0.5)), SHOULDER_R, "arm_r_up")
RAISED = 95.0                             # an arm turned out further than this (degrees) is drawn behind the body
thigh_l = cut(_legs, edge(THIGH_L_ALL), HIP_L, "thigh_l")
thigh_r = cut(_legs, edge(THIGH_R_ALL), HIP_R, "thigh_r")
# The top of each leg without the crease the arm leaves on it, laid over the leg only when the
# leg or the arm has moved (sitting still he is the picture).
LEG_TOPS = {key: cut(_tops, soften(LEG_TOP_MASKS[key]), hip, f"leg_top_{key}") for key, hip in (("l", HIP_L), ("r", HIP_R))}
# The line down the inner side of each leg where the picture shows the leg's fur there (a little
# of it, between the hand and the foot): drawn over the leg only when the leg has moved, so that
# sitting still he is the picture.
LEG_LINES = {}
for _key, _inner, _thigh in (("l", LEG_L_INNER, THIGH_L), ("r", LEG_R_INNER, THIGH_R)):
    _p = pa.Paint((240, 540, 460, 690))
    brush(_p, _inner, LINE, 6.0)
    _drawn = painted(_p)
    LEG_LINES[_key] = cut(_drawn[..., :3], _drawn[..., 3] / 255.0 * (_thigh & SOLID & (LUM > 65)), HIP_L if _key == "l" else HIP_R,
                          f"leg_line_{_key}")
foot_l = cut(CLEAN, edge(FOOT_L), HEEL_L, "foot_l")
foot_r = cut(CLEAN, edge(FOOT_R), HEEL_R, "foot_r")


def lowest(mask):
    """The lowest row of the picture where a part is more solid than not."""
    return float(np.nonzero((mask & (ALPHA > 0.5)).any(axis=1))[0].max())


# How low each leg and each foot reaches in the picture: when he stands, each comes down onto the
# floor. (The left foot and leg are a little above it, as he sits.)
LEG_L_LOW, LEG_R_LOW = lowest(THIGH_L_ALL), lowest(THIGH_R_ALL)
FOOT_L_LOW, FOOT_R_LOW = lowest(FOOT_L), lowest(FOOT_R)

# ---------------------------------------------------------------- bending
_warped = {}


def _remember(key, make):
    """A bent part, made once for each key. (Everything about it must follow from the key
    alone, or a clip built by itself could come out unlike the same clip built after others.)"""
    if key not in _warped:
        if len(_warped) > 4000:
            _warped.clear()
        _warped[key] = make()
    return _warped[key]


def reached(part, shoulder, side, dx, dy):
    """An arm with its hand carried (dx outwards, dy down, in units) and the arm drawn out or
    gathered in between: nothing moves at the shoulder, and the hand moves whole."""
    key = (part.name, round(dx), round(dy))
    if key[1] == 0 and key[2] == 0:
        return part
    sx, sy = shoulder

    def source(x, y):
        k = smooth(math.hypot(x - sx, y - sy), 30.0, 135.0)
        return (x - side * key[1] * k, y - key[2] * k)

    return _remember(key, lambda: part.warped(source, pad=max(abs(key[1]), abs(key[2])) + 4, cells=12))


# How far each pixel is outside the head (0 inside it): an ear bends out there, and not where it
# meets the head, nor behind it.
OUT_OF_HEAD = depth_of(~HEAD, 64)


def flicked(part, root, angle, near, far):
    """An ear bent about where it joins the head: turned `angle` degrees (clockwise) about its
    root `far` units out from the head and beyond, and not at all nearer the head than `near`
    (so that where it meets the head it stays there, and what is painted in behind the head
    never swings out)."""
    key = (part.name, round(angle * 4))
    if key[1] == 0:
        return part
    rx, ry = root

    def source(x, y):
        dx, dy = x - rx, y - ry
        out = OUT_OF_HEAD[min(max(int(round(y)), 0), H - 1), min(max(int(round(x)), 0), W - 1)]
        a = -math.radians(key[1] / 4) * smooth(out, near, far)
        c, s = math.cos(a), math.sin(a)
        return (rx + dx * c - dy * s, ry + dx * s + dy * c)

    return _remember(key, lambda: part.warped(source, pad=int(90 * abs(math.radians(key[1] / 4))) + 4, cells=10))


# ---------------------------------------------------------------- one frame
VIEW = (-760.0, -1120.0, 1520.0, 1180.0)  # left, top, width, height of the scene, in units from the feet
FLOOR = float(FEET[1])
DENSITY = 0.43                            # saved pixels per unit: the picture is a little over twice the size of a frame
RISE = 56.0                               # how far his body comes up when he stands
LEG_TALL = 150.0                          # from the top of a leg (under the arm) to the floor
FOOT_OUT = 34.0                           # how far each foot goes out from the middle when he stands, to be under its leg

BASE = dict(
    x=0.0, y=0.0,                         # where he sits, from his usual place (units; up is negative)
    lean=0.0, pivot=None,                 # the whole of him turned (degrees, clockwise), about his feet or about `pivot`
    squash=0.0,                           # squashed down and out, about the floor (0.1: a tenth shorter)
    width=1.0,                            # his width: a card turn squeezes this through 0 (-1: turned round)
    sway=0.0,                             # the body, arms and head leant over (degrees, clockwise) about his hips; legs stay put
    bob=0.0,                              # the body, arms and head raised (units), the legs drawn out to meet them
    breath=0.0,                           # the body swollen with a breath, 0 to 1
    stand=0.0,                            # 0 sitting, as in the picture; 1 up on his feet
    down=0.0,                             # 0 sitting; 1 lying on his tummy, his chin on his hands
    head=0.0, nod=0.0, head_x=0.0,        # the head tipped about the neck (degrees, clockwise), sunk (units) and moved across
    ear_l=0.0, ear_r=0.0,                 # each ear turned outwards (degrees at its tip; negative: forwards and in)
    arm_l=(0.0, 0.0, 0.0), arm_r=(0.0, 0.0, 0.0),  # each arm: turned outwards about its shoulder (degrees; negative: the
                                          # hand comes up and in, to the chest), and its hand carried outwards and down (units)
    leg_l=(0.0, 0.0, 0.0), leg_r=(0.0, 0.0, 0.0),  # each leg with its foot: moved across (units, right is positive), lifted, and
                                          # turned about its hip (degrees, clockwise)
    foot_l=(0.0, 0.0, 0.0), foot_r=(0.0, 0.0, 0.0),  # each foot alone: moved (across, down) and turned on its heel
    eyes="open",                          # or "half", "closed", "happy", "squint", "low" (looking down); or a pair (left, right)
    mouth=0.0,                            # 0 his smile, as in the picture; more: open, in a grin (1 wide open)
    oh=0.0,                               # a small round mouth instead, this big (1: about as big as an eye)
    set=0.0,                              # or his mouth pressed shut, his smile drawn out flat (1: a straight line)
    still=0.0,                            # 1: nothing stirs on its springs (so that a clip can come round to the picture itself)
    behind=(), before=(),                 # other things to draw, behind him and in front (see things())
)


def rig(pose):
    """Where a pose puts each part: a matrix for the floor ("stand"), the whole figure ("root"),
    the body ("chest"), the head ("neck"), and so on."""
    p = {**BASE, **pose}
    q = p["squash"]
    pivot = FEET if p["pivot"] is None else p["pivot"]
    # (Edge on in a card turn he keeps a sliver of his width: pa.Scene cannot draw a part of no width.)
    width = p["width"] if abs(p["width"]) > 0.03 else math.copysign(0.03, p["width"])
    stand = pa.move(p["x"], p["y"]) @ pa.scale(width, 1.0, about=FEET)
    root = stand @ pa.turn(p["lean"], pivot) @ pa.scale(1 + 0.6 * q, 1 - q, about=FEET)
    rise = RISE * p["stand"] + p["bob"]
    d = p["down"]
    # Lying on his tummy his body is pressed flat to the floor and spreads a little.
    body = root @ pa.turn(p["sway"], HIPS) @ pa.move(0.0, -rise) @ pa.scale(1 + 0.10 * d, 1 - 0.52 * d, about=BODY_BASE)
    chest = body @ pa.scale(1 + 0.014 * p["breath"], 1 + 0.012 * p["breath"], about=BODY_BASE)
    neck = body @ pa.move(p["head_x"], p["nod"] - 5.0 * p["breath"]) @ pa.scale(1.0, 1.0 / (1 - 0.52 * d), about=NECK) \
        @ pa.scale(1.0 / (1 + 0.10 * d), 1.0, about=NECK) @ pa.turn(p["head"], NECK)

    def arm(key, shoulder, side):
        a = p[key][0]
        return chest @ pa.turn(-side * a, shoulder)

    def leg(key, hip, low):
        dx, lift, a = p[key]
        # Standing, a leg is drawn out from the floor up to the body, which has come up, and a
        # little narrower; and its bottom comes down onto the floor (in the picture the left one
        # sits a little higher than the floor, as he is sitting). Its foot is carried across by
        # leaning the leg from its top, which stays under the body.
        top = FLOOR - LEG_TALL                   # the top of the leg, sitting
        up = top - rise                          # ... and now
        sole = low + p["stand"] * (FLOOR - low)  # the bottom of the leg
        return (root @ pa.move(0.0, -lift) @ pa.shear(dx / (sole - up), about=(hip[0], up)) @ pa.turn(a, (hip[0], sole))
                @ pa.move(0.0, up - top) @ pa.scale(1.0 - 0.10 * p["stand"], (sole - up) / (low - top), about=(hip[0], top))
                @ pa.scale(1 + 0.10 * d, 1 - 0.52 * d, about=BODY_BASE))

    def foot(key, leg_key, heel, side, low):
        ldx, lift, la = p[leg_key]
        dx, dy, a = p[key]
        out = side * FOOT_OUT * p["stand"]
        down = p["stand"] * (FLOOR - low)        # standing, the foot is flat on the floor
        return root @ pa.move(ldx + dx + out, dy - lift + down) @ pa.turn(la, (heel[0], FEET[1])) @ pa.turn(a, heel)

    return dict(
        stand=stand, root=root, body=body, chest=chest, neck=neck, rise=rise,
        arm_l=arm("arm_l", SHOULDER_L, -1), arm_r=arm("arm_r", SHOULDER_R, 1),
        leg_l=leg("leg_l", HIP_L, LEG_L_LOW), leg_r=leg("leg_r", HIP_R, LEG_R_LOW),
        foot_l=foot("foot_l", "leg_l", HEEL_L, -1, FOOT_L_LOW), foot_r=foot("foot_r", "leg_r", HEEL_R, 1, FOOT_R_LOW),
    )


def things(items, m):
    """The other things of a pose, ready to draw: each is (part, matrix, how solid), or a
    function that is given the pose's matrices (see rig()) and returns a list of those, for
    things that are held or that sit on Kibo."""
    for item in items:
        for part, matrix, alpha in (item(m) if callable(item) else [item]):
            # (Nothing that has shrunk or faded to nothing: pa.Scene cannot draw a part of no size.)
            if alpha > 0.004 and abs(matrix[0, 0] * matrix[1, 1] - matrix[0, 1] * matrix[1, 0]) > 1e-6:
                yield part, matrix, min(alpha, 1.0)


def render(pose, density=DENSITY):
    """One frame: Kibo in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    m = rig(p)
    scene = pa.Scene(VIEW, density, FEET, smooth=1 if density >= 1 else 2)
    for part, matrix, alpha in things(p["behind"], m):
        scene.draw(part, matrix, alpha)
    scene.draw(flicked(ear_l, EAR_L_ROOT, -p["ear_l"], 2.0, 40.0), m["neck"])
    scene.draw(flicked(ear_r, EAR_R_ROOT, p["ear_r"], 2.0, 40.0), m["neck"])
    arms = [(key, part_up if p[key][0] > RAISED else part, shoulder, side) for key, part, part_up, shoulder, side in
            (("arm_l", arm_l, arm_l_up, SHOULDER_L, -1), ("arm_r", arm_r, arm_r_up, SHOULDER_R, 1))]
    for key, part, shoulder, side in arms:
        if p[key][0] > RAISED:
            scene.draw(reached(part, shoulder, side, p[key][1], p[key][2]), m[key])
    scene.draw(torso, m["chest"])
    moved = max(abs(a) / 5.0 + (abs(dx) + abs(dy)) / 8.0 for a, dx, dy in (p["arm_l"], p["arm_r"]))
    if moved > 0.004:
        scene.draw(chest_clean, m["chest"], min(moved, 1.0))
    scene.draw(thigh_l, m["leg_l"])
    scene.draw(thigh_r, m["leg_r"])
    for key in ("l", "r"):
        dx, lift, a = p["leg_" + key]
        shown = clamp(p["stand"] + abs(dx) / 15.0 + abs(lift) / 10.0 + abs(a) / 8.0)
        # (The crease along the top of the leg goes as soon as the leg, or the arm over it, moves:
        # the body raised or leant over moves the arm off the leg too.)
        turn, out, down = p["arm_" + key]
        clean_top = clamp(max(shown, abs(turn) / 5.0 + (abs(out) + abs(down)) / 8.0, abs(p["bob"]) / 6.0, abs(p["sway"]) / 3.0))
        if clean_top > 0.004:
            scene.draw(LEG_TOPS[key], m["leg_" + key], clean_top)
        if shown > 0.004:
            scene.draw(LEG_LINES[key], m["leg_" + key], shown)
    scene.draw(foot_l, m["foot_l"])
    scene.draw(foot_r, m["foot_r"])
    for key, part, shoulder, side in arms:
        if p[key][0] <= RAISED:
            scene.draw(reached(part, shoulder, side, p[key][1], p[key][2]), m[key])
    scene.draw(cap_l, m["chest"])
    scene.draw(cap_r, m["chest"])
    scene.draw(head, m["neck"])
    eyes = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    for key, kind in zip(("l", "r"), eyes):
        if kind != "open":
            scene.draw(LIDS[(kind, key)], m["neck"])
    if p["oh"] > 0.05:
        scene.draw(mouth_part("oh", p["oh"]), m["neck"])
    elif p["mouth"] > 0.05:
        scene.draw(mouth_part("open", p["mouth"]), m["neck"])
    elif p["set"] > 0.05:
        scene.draw(mouth_part("set", p["set"]), m["neck"])
    for part, matrix, alpha in things(p["before"], m):
        scene.draw(part, matrix, alpha)
    return scene.picture()


# ---------------------------------------------------------------- the things in his clips
# Painted from shapes with chibi_art's Canvas, in the picture's colours and with its dark line,
# each once, as a part with its middle at (0, 0); a clip puts one down with a matrix. The greens
# are those of the vine round his wrist.
LEAF, LEAF_SHADE, LEAF_LIGHT = (172, 176, 98), (112, 118, 52), (214, 212, 150)
VINE_GREEN, VINE_DARK = (150, 150, 86), (96, 92, 44)
CREAM = (240, 224, 212)                   # the light on the tips of his fur
DUST, DUST_SHADE, DUST_LINE = (236, 232, 228), (204, 196, 196), (134, 118, 122)
HEART = (214, 150, 150)                   # a soft, dusty rose, in the warm tones of his picture
HEART_SHADE, HEART_SHINE = LINE, CREAM    # shaded with the plum of his line, lit with the cream on his fur


def prop(half_width, half_height, draw, name):
    """Something painted on a Canvas that reaches `half_width` and `half_height` units each way
    from its middle, as a part."""
    cv = art.Canvas(-half_width, -half_height, 2 * half_width, 2 * half_height, 1.0)
    draw(cv)
    return pa.Part(Image.fromarray(cv.picture(), "RGBA"), (-half_width, -half_height), (0.0, 0.0), name)


def _leaf(cv):
    """A leaf like those on the vine round his wrist: pointed, with a rib down its middle."""
    shape = spline([(-30, 0), (-14, -12), (8, -12), (30, 0), (8, 12), (-14, 12)], n=6)
    m = cv.mask(shape)
    cv.paint(m.grown(cv.units(3.5)), LINE)
    cv.paint(m, LEAF)
    cv.shade(m, LEAF_SHADE, depth=6, soft=2, alpha=0.8)
    cv.rim(m, LEAF_LIGHT, depth=2.5, alpha=0.8)
    cv.brush([(-28, 0), (24, 0)], LEAF_SHADE, 2.6, 1.0, taper=0.0, taper_end=0.6)


VINE_LENGTH = 440.0                       # from where the vine hangs to its end


def _vine(cv):
    """A long hanging vine, a little wavy, with leaves along it, from y = -VINE_LENGTH / 2 down
    to VINE_LENGTH / 2."""
    top = -VINE_LENGTH / 2
    pts = [(4.0 * math.sin(y / 70.0), top + y) for y in range(0, int(VINE_LENGTH) + 1, 20)]
    cv.brush(pts, LINE, 22.0, 16.0, taper=0.0, taper_end=0.0)
    cv.brush(pts, VINE_GREEN, 14.0, 9.0, taper=0.0, taper_end=0.0)
    cv.brush([(x - 2.0, y) for x, y in pts], LEAF_LIGHT, 2.5, 2.0, taper=0.0, taper_end=0.0, alpha=0.6)
    for k, y in enumerate(range(150, int(VINE_LENGTH) - 30, 70)):
        side = 1 if k % 2 else -1
        x0 = 4.0 * math.sin(y / 70.0)
        shape = [(x0, top + y), (x0 + side * 22, top + y - 14), (x0 + side * 46, top + y - 10), (x0 + side * 22, top + y + 4)]
        m = cv.mask(spline(shape, n=6))
        cv.paint(m.grown(cv.units(3.0)), LINE)
        cv.paint(m, LEAF)
        cv.rim(m, LEAF_LIGHT, depth=2.0, alpha=0.7)


def _boom(cv):
    """Short strokes bursting out from a point: a thump on his chest."""
    for a in range(0, 360, 45):
        c, s_ = math.cos(math.radians(a + 22)), math.sin(math.radians(a + 22))
        line = [(26 * c, 26 * s_), (62 * c, 62 * s_)]
        cv.brush(line, LINE, 13.0, 9.0, taper=0.0, taper_end=0.0)
        cv.brush(line, CREAM, 6.0, 3.5, taper=0.0, taper_end=0.0)


def _heart(cv):
    pts = [(0, 54), (-36, 17), (-50, -7), (-41, -32), (-19, -38), (0, -21), (19, -38), (41, -32), (50, -7), (36, 17)]
    m = cv.mask(spline(pts, n=6))
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, HEART)
    cv.shade(m, HEART_SHADE, depth=10, soft=3, alpha=0.4)
    cv.soft(m, art.oval(-22, -16, 13, 7, -30), HEART_SHINE, blur=1.5, alpha=0.95)


leaf = prop(40, 22, _leaf, "leaf")
vine = prop(60, int(VINE_LENGTH / 2) + 20, _vine, "vine")
boom = prop(72, 72, _boom, "boom")
heart = prop(64, 66, _heart, "heart")
note = prop(40, 50, lambda cv: art.note(cv, -4, 22, 52, CREAM, LINE), "note")
star = prop(46, 46, lambda cv: art.sparkle(cv, 0, 0, 40, (255, 248, 220), LINE), "star")
puffs = [prop(100, 92, lambda cv, k=k: art.puff(cv, 0, 0, 70, DUST, DUST_LINE, seed=k, shade=DUST_SHADE), f"puff{k}") for k in range(3)]
# (The vine is put down by its top, and its upper part fades away, so that it seems to come
# down from far above.)
_v = np.asarray(vine.image, dtype=np.float32).copy()
_v[..., 3] *= np.clip((np.arange(_v.shape[0]) - 20.0) / (0.45 * VINE_LENGTH), 0.0, 1.0)[:, None] ** 1.5
vine = pa.Part(Image.fromarray(np.clip(np.rint(_v), 0, 255).astype(np.uint8), "RGBA"), (vine.origin[0], -20.0), (0.0, 0.0), "vine")


def put(part, x, y, turn=0.0, size=1.0, alpha=1.0, wide=None):
    """A thing put down with its middle at (x, y), turned and sized: an entry for a pose's
    `behind` or `before`."""
    return (part, pa.move(x, y) @ pa.turn(turn) @ pa.scale(size if wide is None else wide, size), alpha)


def cloud(part, x, y, size, life, strength=1.0):
    """A puff of dust at a moment of its short life (0 to 1): it swells quickly and then thins
    away."""
    swell = smooth(life, 0.0, 0.25) * (1 - 0.4 * smooth(life, 0.3, 1.0))
    return put(part, x, y, 0.0, size * swell, strength * (1 - smooth(life, 0.45, 1.0)))


# ---------------------------------------------------------------- moving him about


def hop(t, start, air, height, crouch=0.06, wind=0.16, land=0.2):
    """A hop that leaves the floor at `start` and lands `air` seconds later: (how far up, as a
    negative y; squash). He crouches first, stretches on the way up and squashes as he lands."""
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
    """Follow-through, on springs: the ears flick up as Kibo drops and droop as he goes up, and
    swing on after his head when it tips; and his head sinks and bobs when he lands. A pose's
    own values for these are added to what the springs give."""
    full = [{**BASE, **p} for p in poses]
    vy = rate([p["y"] - p["bob"] - RISE * p["stand"] for p in full], fps, loops)
    ay = rate(vy, fps, loops)
    tip = rate([p["head"] + p["lean"] + p["sway"] for p in full], fps, loops)                   # degrees a second
    out = [dict(p) for p in poses]
    ears = {k: art.settle([clamp(-0.016 * v, -10, 14) + s * 0.05 * w for v, w in zip(vy, tip)], fps, hz, 0.3, loops)
            for k, s, hz in (("ear_l", -1.0, 3.6), ("ear_r", 1.0, 4.0))}
    sink = art.settle([clamp(-v / 500.0, -20, 40) for v in ay], fps, 3.3, 0.42, loops)        # a weight on a spring, shaken by the body
    for i, (o, p) in enumerate(zip(out, full)):
        k = 1.0 - p["still"]     # 0 where the clip says nothing may stir (so that it comes round to the picture itself)
        o["ear_l"] = p["ear_l"] + k * ears["ear_l"][i]
        o["ear_r"] = p["ear_r"] + k * ears["ear_r"][i]
        o["nod"] = p["nod"] + k * clamp(sink[i], -6, 12)
    # The eyes never jump between open and shut: a frame with the lids half way comes between.
    shut = ("closed", "happy", "squint")
    eyes = [p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"]) for p in full]
    for i, o in enumerate(out):
        if i == 0 and not loops:
            continue
        o["eyes"] = tuple("half" if (was == "open" and now in shut) or (was in shut and now == "open") else now
                          for was, now in zip(eyes[i - 1], eyes[i]))
    return out


def idle(t):
    """Sitting as in the picture: he breathes, blinks, and twitches an ear; he looks to one
    side, pats his tummy, pleased, and tips his head the other way, curious, wriggling his toes.
    (The clip comes round to the picture itself.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    p = dict(breath=breath, still=1.0 - smooth(t, 0.0, 0.4) * (1 - smooth(t, 7.6, 8.0)))
    aside = bump(t, 1.2, 0.4, 0.9, 0.4)                           # a look to one side, an ear twitching
    p["head"] = -6.0 * aside
    p["sway"] = -1.5 * aside
    p["ear_r"] = 9.0 * bump(t, 1.75, 0.06, 0.06, 0.14) - 6.0 * bump(t, 2.0, 0.06, 0.04, 0.12)
    pat = bump(t, 3.1, 0.25, 1.0, 0.3)                            # he pats his tummy, twice
    if pat > 0:
        beat = 0.5 - 0.5 * math.cos(2 * math.pi * 2.0 * (t - 3.1))
        p["arm_l"] = (-15.0 * pat * beat, 0.0, 0.0)
        p["arm_r"] = (-15.0 * pat * beat, 0.0, 0.0)
        p["mouth"] = 0.5 * pat
        p["head"] += 2.0 * pat * math.sin(2 * math.pi * 2.0 * (t - 3.1))
    if 3.25 <= t < 4.45:
        p["eyes"] = "happy"
    curious = bump(t, 5.1, 0.4, 1.1, 0.45)                        # head on the other side, toes wriggling
    p["head"] += 7.0 * curious
    p["sway"] += 1.2 * curious
    p["ear_l"] = 9.0 * bump(t, 5.4, 0.06, 0.06, 0.14)
    wiggle = bump(t, 5.6, 0.15, 0.6, 0.2) * math.sin(2 * math.pi * 3.0 * (t - 5.6))
    p["foot_l"] = (0.0, 0.0, -7.0 * wiggle)
    p["foot_r"] = (0.0, 0.0, 7.0 * wiggle)
    e = blink(t, (0.7, 2.6, 6.9))
    if e:
        p["eyes"] = e
    return p


# The app moves a walking buddy 0.55 of its height every second, and its height is that of the
# idle clip's frames: about 613 units, so 337 units a second. A foot on the floor has to go back
# under him exactly that fast, or it would seem to slip. (main() says so if this is out.)
WALK_SPEED = 337.0                        # units a second
WALK_PERIOD = 0.5                         # seconds for a step with each foot
STRIDE = WALK_SPEED * WALK_PERIOD / 4     # how far each foot goes either way of where it stands (units)


def step(phase, stride, lift):
    """Where a foot is in a step, for a walk to the right: (across, how far off the floor). The
    first half on the floor, carried back under him as he goes; then lifted and brought on."""
    phase %= 1.0
    if phase < 0.5:
        return stride * (1 - 4 * phase), 0.0
    u = (phase - 0.5) * 2
    return stride * (2 * smooth(u, 0, 1) - 1), lift * math.sin(math.pi * u)


def walk(t):
    """A toddle to the right, sideways as he must go seen from the front, up on his feet: he
    rocks over each foot as it takes his weight, and the other is lifted and brought on. Each
    foot is still on the floor while it carries him, and his arms are out for balance."""
    u = t / WALK_PERIOD
    w = 2 * math.pi * u
    s = math.sin(w)
    (ax, al), (bx, bl) = step(u, STRIDE, 34.0), step(u + 0.5, STRIDE, 34.0)
    return dict(stand=1.0, bob=6.0 * abs(s) - 4.0, sway=-4.5 * s, head=2.5 * s, nod=2.0 * math.cos(2 * w),
                arm_l=(24.0 + 9.0 * s, 10.0, 0.0), arm_r=(24.0 - 9.0 * s, 10.0, 0.0),
                leg_l=(ax, al, -3.0 * al / 34.0), leg_r=(bx, bl, 3.0 * bl / 34.0), mouth=0.25, ear_l=2.0 * s, ear_r=-2.0 * s)


# Lying on his tummy, his chin on his hands.
LYING = dict(down=1.0, nod=200.0, still=0.0)


def lying(t):
    """Lying on his tummy with his chin on his hands: he looks about, smiles, yawns hugely,
    rests his cheek a while with his eyes half shut, and looks up again."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0)
    p = dict(LYING, breath=breath)
    aside = bump(t, 0.4, 0.35, 0.8, 0.35)                         # a look to one side
    p["head"] = -7.0 * aside
    p["ear_l"] = 8.0 * bump(t, 0.9, 0.06, 0.06, 0.14)
    yawn = bump(t, 1.9, 0.45, 0.7, 0.35)                          # a big yawn: head back, mouth as wide as it goes
    if yawn > 0:
        p["mouth"] = 1.45 * yawn
        p["nod"] = LYING["nod"] - 20.0 * yawn
        p["head"] += 3.0 * yawn
    if 2.15 <= t < 3.25:
        p["eyes"] = "closed"
    rest = bump(t, 3.7, 0.45, 1.1, 0.45)                          # his cheek on his hands, eyes half shut, content
    p["head"] += 11.0 * rest
    p["nod"] += 10.0 * rest
    if 3.95 <= t < 5.1:
        p["eyes"] = "half"
    p["ear_r"] = 7.0 * bump(t, 5.3, 0.06, 0.06, 0.14)
    e = blink(t, (0.15, 1.45, 5.55))
    if e:
        p["eyes"] = e
    return p


def _turned(lean, pivot):
    """Where every solid pixel of him goes, turned `lean` degrees about `pivot`: (xs, ys)."""
    ys, xs = np.nonzero(ALPHA > 0.5)
    a = math.radians(lean)
    dx, dy = xs - pivot[0], ys - pivot[1]
    return pivot[0] + dx * math.cos(a) - dy * math.sin(a), pivot[1] + dx * math.sin(a) + dy * math.cos(a)


def _on_the_floor(lean, pivot):
    """How far to move him down so that, turned `lean` degrees about `pivot`, the lowest point
    of him is on the floor."""
    return FLOOR - float(_turned(lean, pivot)[1].max())


def _over_the_feet(lean, pivot):
    """How far to move him across so that, turned `lean` degrees about `pivot`, he is as far
    each side of the point that stands on the floor as sitting up (so that he does not jump
    sideways when he lies down)."""
    xs = _turned(lean, pivot)[0]
    return FEET[0] - float(xs.min() + xs.max()) / 2


# Asleep, curled up on his side: the whole of him turned onto his left (as we look at him).
SLEEP_LEAN, SLEEP_PIVOT = -84.0, (366.0, 560.0)
SLEEPING = dict(lean=SLEEP_LEAN, pivot=SLEEP_PIVOT, y=_on_the_floor(SLEEP_LEAN, SLEEP_PIVOT) + 4.0,
                x=_over_the_feet(SLEEP_LEAN, SLEEP_PIVOT), eyes="closed", still=1.0)


def asleep(t):
    """Asleep, curled up on his side with a little smile, breathing slowly; an ear twitches,
    and a foot, as he dreams. (The app adds the Zs.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    late = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 0.6) / 4.0)
    return dict(SLEEPING, breath=breath, head=-2.0 + 2.0 * late,
                ear_r=-8.0 * bump(t, 1.4, 0.06, 0.05, 0.14), foot_r=(0.0, 0.0, 9.0 * bump(t, 2.7, 0.08, 0.06, 0.16)))


def happy_claps(t):
    """The clip shown during every built-in dance move: sat up, clapping twice a beat and
    bouncing, with a big happy grin."""
    w = 2 * math.pi * t
    apart = 0.5 - 0.5 * math.cos(4 * w)                           # the hands meet twice a second
    return dict(y=-14.0 * abs(math.sin(2 * w)), sway=3.0 * math.sin(w), head=-4.0 * math.sin(w + 0.4), eyes="happy",
                mouth=0.85 + 0.1 * math.sin(4 * w), breath=0.6,
                arm_l=(14.0 * apart, 52.0 * apart, -30.0 * apart), arm_r=(14.0 * apart, 52.0 * apart, -30.0 * apart))


def carried(t):
    """Picked up under his arms like a toddler: arms up, legs dangling and kicking, an "oh!"
    on his face."""
    w = 2 * math.pi * t / 0.4
    s, quick = math.sin(w), math.sin(2 * w)
    return dict(squash=-0.03 + 0.006 * math.cos(2 * w), stand=0.75, sway=2.5 * s, head=-2.0 * s, oh=0.55 + 0.1 * quick,
                arm_l=(198.0 + 4.0 * s, -10.0, 20.0), arm_r=(198.0 - 4.0 * s, -10.0, 20.0), eyes="open",
                leg_l=(-8.0 + 10.0 * quick, 6.0 * quick, -4.0 - 6.0 * quick), leg_r=(8.0 + 10.0 * quick, -6.0 * quick, 4.0 - 6.0 * quick),
                foot_l=(0.0, 0.0, 12.0 * quick), foot_r=(0.0, 0.0, -12.0 * quick), ear_l=10.0, ear_r=10.0, still=1.0)


def falling(t):
    """Dropping through the air: arms flung up and fluttering, legs out, mouth wide open in an
    "oh!", ears up."""
    w = 2 * math.pi * t / 0.12
    s = math.sin(w)
    return dict(squash=-0.05, oh=1.25, arm_l=(188.0 + 7.0 * s, -10.0, 0.0), arm_r=(188.0 - 7.0 * s, -10.0, 0.0),
                leg_l=(-10.0, 12.0, -12.0 + 3.0 * s), leg_r=(10.0, 12.0, 12.0 + 3.0 * s), foot_l=(0.0, 0.0, -10.0),
                foot_r=(0.0, 0.0, 10.0), ear_l=-10.0 + 3.0 * s, ear_r=-10.0 - 3.0 * s, still=1.0)


# -- Chest Drum
CHEST = (338.0, 424.0)                    # where his fists land on his chest (before he stands)
FLING = 210.0                             # how far his arms turn out when he flings them up (degrees): up high, beside his head


def chest_drum(t):
    """Chest Drum, eight beats: up on his feet, chest out, he drums on it with his fists, left
    and right, hooting; flings his arms up high with a grin and a hop; and sits back down, proud."""
    up = smooth(t, 0.12, 0.45) * (1 - smooth(t, 3.15, 3.5))
    p = dict(stand=up, breath=0.4 * smooth(t, 0.0, 0.3) * (1 - smooth(t, 3.4, 3.8)) + 0.6 * smooth(t, 0.2, 0.5) * (1 - smooth(t, 2.4, 2.7)))
    drum = smooth(t, 0.45, 0.6) * (1 - smooth(t, 2.4, 2.55))
    behind, before = [], []
    if drum > 0:
        w = 2 * math.pi * 2.0 * (t - 0.5)                         # each fist twice a second, the two in turn
        # (His right hand lies further from its shoulder than his left, so it needs less of a turn
        # to come as high.)
        p["arm_l"] = (-26.0 * drum - 10.0 * drum * math.sin(w), 0.0, -10.0 * drum)
        p["arm_r"] = (-18.0 * drum + 8.0 * drum * math.sin(w), 0.0, -10.0 * drum)
        p["sway"] = 2.0 * drum * math.sin(w)
        p["head"] = -2.0 * drum * math.sin(w)
        p["nod"] = -10.0 * drum
        p["oh"] = drum * (0.75 + 0.25 * abs(math.sin(w)))
        p["eyes"] = "squint" if 0.6 <= t < 2.4 else p.get("eyes", "open")
        for k in range(8):                                        # a thump each time a fist lands
            hit = 0.5 + 0.25 * k + 0.125
            a = bump(t, hit - 0.02, 0.03, 0.04, 0.1)
            if a > 0 and hit < 2.45:
                side = -1 if k % 2 == 0 else 1
                before.append(put(boom, CHEST[0] + side * 78, CHEST[1] - RISE * up - 10 * a, 15.0 * k, 0.6 + 0.5 * a, a))
    fling = bump(t, 2.5, 0.12, 0.38, 0.2)                         # arms up high, a grin and a hop
    if fling > 0:
        p["arm_l"] = (lerp(p.get("arm_l", (0.0,))[0], FLING, fling), -15.0 * fling, 0.0)
        p["arm_r"] = (lerp(p.get("arm_r", (0.0,))[0], FLING, fling), -15.0 * fling, 0.0)
        p["mouth"] = 1.2 * fling
        p["oh"] = 0.0
        p["eyes"] = "happy"
    y, squash = hop(t, 2.62, 0.3, 46.0, crouch=0.05, wind=0.12)
    p["y"], p["squash"] = y, squash + 0.05 * bump(t, 3.38, 0.05, 0.03, 0.2)
    proud = bump(t, 3.35, 0.12, 0.25, 0.15)                       # (over by 3.87 s: the clip ends as it began)
    if proud > 0:
        p["mouth"] = max(p.get("mouth", 0.0), 0.7 * proud)
        p["eyes"] = "happy" if proud > 0.5 else "open"
    for k, (dx, start) in enumerate(((-230, 2.6), (240, 2.72))):  # stars as his arms go up
        a = bump(t, start, 0.08, 0.2, 0.2)
        if a > 0:
            before.append(put(star, FEET[0] + dx, FLOOR - 640 - 60 * a - 30 * k, 30 * a, 0.7 + 0.3 * a, a))
    p["still"] = 1.0 - smooth(t, 0.0, 0.2) * (1 - smooth(t, 3.75, 4.0))
    p["behind"], p["before"] = tuple(behind), tuple(before)
    return p


# -- Jungle Shuffle
SIDESTEP = 56.0                           # how far each foot steps sideways


def _shuffle_feet(t):
    """Where each foot is during the Jungle Shuffle, from where it stands: (left foot across,
    lifted; right foot across, lifted). Two steps to the left (left foot leading), two back to
    the right, and back to the middle."""
    steps = [  # (start, which foot, how far)
        (0.5, "l", -1), (0.75, "r", -1), (1.0, "l", -1), (1.25, "r", -1),
        (1.5, "r", 1), (1.75, "l", 1), (2.0, "r", 1), (2.25, "l", 1),
    ]
    at = {"l": 0.0, "r": 0.0}
    lift = {"l": 0.0, "r": 0.0}
    for start, foot, way in steps:
        u = ramp(t, start, start + 0.25)
        at[foot] += way * SIDESTEP * smooth(u, 0, 1)
        if 0 < u < 1:
            lift[foot] = 30.0 * math.sin(math.pi * u)
    return at["l"], lift["l"], at["r"], lift["r"]


def jungle_shuffle(t):
    """Jungle Shuffle, eight beats: up on his feet, he shuffles two steps to the left and two
    back to the right, bounces at the knees pumping his arms, spins round, and sits back down
    with his arms out: ta-da!"""
    up = smooth(t, 0.1, 0.4) * (1 - smooth(t, 3.45, 3.75))
    lx, ll, rx, rl = _shuffle_feet(t)
    x = (lx + rx) / 2
    beat = 2 * math.pi * 2.0 * t                                  # two beats a second
    p = dict(stand=up, x=x, leg_l=(lx - x, ll, -4.0 * ll / 30.0), leg_r=(rx - x, rl, 4.0 * rl / 30.0), mouth=0.7 * smooth(t, 0.0, 0.3),
             eyes="happy" if 0.15 <= t < 3.85 else "open")
    shuffling = smooth(t, 0.4, 0.55) * (1 - smooth(t, 2.45, 2.6))
    p["bob"] = -8.0 * shuffling * abs(math.sin(beat))
    p["sway"] = 4.0 * shuffling * math.sin(beat / 2)
    p["head"] = -3.0 * shuffling * math.sin(beat / 2)
    p["arm_l"] = (lerp(0.0, 30.0 + 14.0 * math.sin(beat / 2), shuffling), 14.0 * shuffling, 0.0)
    p["arm_r"] = (lerp(0.0, 30.0 - 14.0 * math.sin(beat / 2), shuffling), 14.0 * shuffling, 0.0)
    pump = bump(t, 2.5, 0.1, 0.4, 0.1)                            # bounce at the knees, arms pumping
    if pump > 0:
        k = math.sin(2 * math.pi * 4.0 * (t - 2.5))
        p["bob"] += -14.0 * pump * abs(k)
        p["arm_l"] = (lerp(p["arm_l"][0], 128.0 + 40.0 * k, pump), 0.0, 0.0)
        p["arm_r"] = (lerp(p["arm_r"][0], 128.0 - 40.0 * k, pump), 0.0, 0.0)
    spin = 3.0 <= t < 3.4                                         # round he goes
    if spin:
        p["width"] = math.cos(2 * math.pi * smooth(t, 3.0, 3.4))
        p["arm_l"] = p["arm_r"] = (20.0, 10.0, 0.0)
    tada = bump(t, 3.35, 0.15, 0.25, 0.15)                        # sitting down: ta-da! (over by 3.9 s, as the clip ends as it began)
    if tada > 0:
        arm = (20.0, 10.0, 0.0) if spin else (0.0, 0.0, 0.0)
        p["arm_l"] = p["arm_r"] = tuple(lerp(a, b, tada) for a, b in zip(arm, (60.0, 30.0, -20.0)))
        p["mouth"] = 1.1 * tada + 0.6 * (1 - tada)
    p["squash"] = 0.05 * bump(t, 3.62, 0.04, 0.02, 0.18)
    p["mouth"] *= 1 - smooth(t, 3.75, 3.95)
    behind, before = [], []
    for k, start in enumerate((0.6, 1.1, 1.6, 2.1, 2.6)):         # notes floating up
        life = ramp(t, start, start + 0.9)
        if 0 < life < 1:
            side = -1 if k % 2 == 0 else 1
            before.append(put(note, FEET[0] + side * (290 + 30 * (k % 2)) + 40 * math.sin(6 * life), FLOOR - 520 - 240 * life,
                              -10.0 * side, 1.4, bump(life, 0.0, 0.15, 0.55, 0.3)))
    p["still"] = 1.0 - smooth(t, 0.0, 0.2) * (1 - smooth(t, 3.8, 4.0))
    p["behind"], p["before"] = tuple(behind), tuple(before)
    return p


# -- Vine Swing
GRIP_ARM = (212.0, 0.0, 40.0)             # his right arm up, its hand over his shoulder, holding the vine
_hand = pa.apply(rig(dict(stand=1.0, arm_r=GRIP_ARM))["arm_r"], (375.0, 520.0 + GRIP_ARM[2]))
VINE_AT = (round(_hand[0]), round(_hand[1]) - VINE_LENGTH + 70.0)   # where the vine hangs from (his hand is near its end)
HANG = 70.0                               # how far he lifts off the floor, hanging from it (his feet clear the floor all the swing)
SWING_START, SWING_END = 1.95, 6.15


def swing_angle(t):
    """How far the vine (and Kibo on it) has swung out, in degrees: a few swings, growing and
    dying away."""
    if not SWING_START <= t < SWING_END:
        return 0.0
    size = 24.0 * smooth(t, SWING_START, SWING_START + 1.0) * (1 - smooth(t, SWING_END - 1.2, SWING_END))
    return size * math.sin(2 * math.pi * (t - SWING_START) / 1.4)


def vine_swing(t):
    """Vine Swing, sixteen beats: a vine comes down beside him; he looks up, gets up, reaches
    and takes hold; and off he swings, out and back, his other arm waving and his legs
    swinging, leaves flying; he lets go, drops to sit, claps, and the vine goes back up."""
    p = dict(mouth=0.0)
    look = bump(t, 0.3, 0.3, 1.0, 0.3)                            # he looks up at it
    p["head"] = 7.0 * look
    p["nod"] = -8.0 * look
    p["oh"] = 0.6 * bump(t, 0.35, 0.15, 0.5, 0.2)
    up = smooth(t, 0.9, 1.25) * (1 - smooth(t, 6.3, 6.55))        # up on his feet (and, hanging, his legs long)
    p["stand"] = up
    reach = smooth(t, 1.05, 1.5) * (1 - smooth(t, 6.2, 6.5))      # his right hand up to the vine
    p["arm_r"] = tuple(v * reach for v in GRIP_ARM)
    held = SWING_START - 0.3 <= t < 6.35
    crouch = bump(t, 1.6, 0.15, 0.05, 0.15)
    p["squash"] = 0.06 * crouch + 0.06 * bump(t, 6.5, 0.04, 0.02, 0.2)
    lift = HANG * smooth(t, SWING_START - 0.2, SWING_START + 0.1) * (1 - smooth(t, 6.15, 6.42))
    a = swing_angle(t)
    if held:
        # Hanging from the vine, he swings with it about where it hangs from.
        p["lean"] = a
        p["pivot"] = (VINE_AT[0], VINE_AT[1] + lift)
        p["y"] = -lift
        swinging = smooth(t, SWING_START, SWING_START + 0.3) * (1 - smooth(t, 6.0, 6.3))
        speed = (swing_angle(t + 0.02) - swing_angle(t - 0.02)) / 0.04
        p["arm_l"] = (lerp(0.0, 150.0 + 25.0 * math.sin(2 * math.pi * 2.0 * t), swinging), -10.0 * swinging, 0.0)
        p["leg_l"] = (-0.12 * speed * swinging, 30.0 * swinging, -0.25 * speed * swinging)    # (his legs drawn up a little)
        p["leg_r"] = (-0.12 * speed * swinging, 30.0 * swinging, -0.25 * speed * swinging)
        p["mouth"] = 1.1 * swinging
        if SWING_START + 0.15 <= t < 6.05:
            p["eyes"] = "happy"
    clap = bump(t, 6.75, 0.1, 0.55, 0.2)                          # sat down again: he claps
    if clap > 0:
        apart = 0.5 - 0.5 * math.cos(2 * math.pi * 3.0 * (t - 6.75))
        p["arm_l"] = (10.0 * apart * clap, 34.0 * apart * clap, -16.0 * apart * clap)
        p["arm_r"] = (10.0 * apart * clap, 34.0 * apart * clap, -16.0 * apart * clap)
        p["mouth"] = 0.9 * clap
        if 6.8 <= t < 7.45:
            p["eyes"] = "happy"
    # The vine: down it comes, and back up at the end; held, it swings with him.
    drop = 1 - smooth(t, 0.05, 0.75)
    away = smooth(t, 7.0, 7.85)
    shown = t < 7.85
    behind, before = [], []
    if shown:
        top_y = VINE_AT[1] - 200.0 * drop - 220.0 * away
        sway_free = 3.0 * math.sin(2 * math.pi * 0.7 * t) * (1 - smooth(t, 1.3, 1.6)) + 4.0 * bump(t, 6.35, 0.1, 0.1, 0.6)
        behind.append((vine, pa.move(VINE_AT[0], top_y) @ pa.turn(a + sway_free), smooth(t, 0.05, 0.5) * (1.0 - smooth(t, 7.4, 7.85))))
    for k in range(5):                                            # leaves shaken loose
        born = SWING_START + 0.5 + 0.7 * k
        life = (t - born) / 1.4
        if 0 <= life < 1:
            x0 = FEET[0] + (1 if k % 2 else -1) * (330 + 30 * k)
            behind.append(put(leaf, x0 + 50 * math.sin(5 * life + k), VINE_AT[1] + 280 + 380 * life, 160 * life + 60 * k,
                              0.8, 1 - smooth(life, 0.7, 1.0)))
    land = 6.42
    if land <= t < land + 0.45:
        life = ramp(t, land, land + 0.45)
        for side in (-1, 1):
            behind.append(cloud(puffs[1 + (side > 0)], FEET[0] + side * (250 + 90 * life), FLOOR - 50 - 30 * life, 0.7, life))
    for k, (dx, start) in enumerate(((-240, 6.95), (230, 7.1))):  # hearts
        h = bump(t, start, 0.1, 0.3, 0.25)
        if h > 0:
            before.append(put(heart, FEET[0] + dx, FLOOR - 640 - 120 * ramp(t, start, start + 0.65) - 30 * k, -12 + 24 * k, 0.6, h))
    e = blink(t, (1.4, 7.55))
    if e:
        p["eyes"] = e
    p["still"] = 1.0 - smooth(t, 0.0, 0.2) * (1 - smooth(t, 7.7, 8.0))
    p["behind"], p["before"] = tuple(behind), tuple(before)
    return p


# -- Fishing
# The app draws the rod, its line and float, the pond and the catch, the same way for every
# buddy, from the point of each fishing clip where his hands hold the rod (its "grip" in
# character.json): the rod runs out from there to the right and up (the way he walks), over
# him, and a fist is drawn over its handle there. So in every frame his hands are on that point:
# his right hand (as we look: the one with the bracelet) on it, and his left hand against it.
FISH_GRIP = (428.0, 492.0)                # where his hands hold the rod while he waits for a bite
REEL_GRIP = (422.0, 488.0)                # ... and while he reels a catch in (a little higher, and nearer his middle)
HAND_L = (298.0, 520.0)                   # the middle of each hand in the picture
HAND_R = (368.0, 526.0)


def hand_on(pose, key, hand, at, turn):
    """The setting of the arm `key` ("arm_l" or "arm_r") that puts the point `hand` of its hand
    (a point of the picture) at the point `at` of the frame, with the rest of `pose` as it is:
    the arm turned `turn` degrees about its shoulder, and its hand carried the rest of the way
    (see reached())."""
    shoulder, side = (SHOULDER_L, -1) if key == "arm_l" else (SHOULDER_R, 1)
    x, y = pa.apply(np.linalg.inv(rig({**pose, key: (turn, 0.0, 0.0)})[key]), at)     # where the hand has to be carried to
    k = max(smooth(math.hypot(x - shoulder[0], y - shoulder[1]), 30.0, 135.0), 1e-3)   # (how much of the carry gets there)
    return (turn, side * (x - hand[0]) / k, (y - hand[1]) / k)


def on_the_rod(pose, grip, left):
    """The pose with his right hand (as we look) on the rod at `grip`, and his left hand `left`
    (units) from there, against it. Worked out afresh for every frame, so that his hands stay
    where the rod is whatever his body does. (The right arm is turned out a little as it is
    gathered in, and the left one a little up as it reaches across: then neither makes an
    elbow that sticks out.)"""
    pose["arm_r"] = hand_on(pose, "arm_r", HAND_R, grip, 16.0)
    pose["arm_l"] = hand_on(pose, "arm_l", HAND_L, (grip[0] + left[0], grip[1] + left[1]), -8.0)
    return pose


def fishing(t):
    """Fishing, waiting for a bite: sitting as in the picture, he holds the rod (the app draws
    it) in both hands in front of him, a little to the right, his head tipped a little towards
    the water and his lids a little lowered, looking down at the float. He breathes slowly,
    blinks, twitches an ear and wriggles his toes; his hands stay on the rod."""
    w = 2 * math.pi * t / 4.0
    p = dict(breath=0.5 - 0.5 * math.cos(w), head=4.0 + 1.0 * math.sin(w), nod=4.0, sway=1.0, eyes="low")
    p["ear_r"] = 8.0 * bump(t, 2.2, 0.06, 0.06, 0.14)
    wiggle = bump(t, 1.4, 0.15, 0.5, 0.2) * math.sin(2 * math.pi * 3.0 * (t - 1.4))
    p["foot_r"] = (0.0, 0.0, 6.0 * wiggle)
    e = blink(t, (0.8, 3.1))
    if e:
        p["eyes"] = e
    return on_the_rod(p, FISH_GRIP, (-63.0, 38.0))            # (his left hand on the handle, behind the other)


def reeling(t):
    """Reeling a catch in: leaning back, his eyes screwed up and his mouth set, he tugs at the
    rod (the app draws it), twice in the loop, his toes braced; his hands stay on the rod,
    together."""
    u = (t / 0.4) % 1.0
    pull = smooth(u, 0.0, 0.3) * (1 - smooth(u, 0.35, 1.0))      # a quick tug back, and slowly forward again
    p = dict(sway=-8.0 - 2.5 * pull, head=-6.0 - 2.0 * pull, nod=-2.0 * pull, breath=0.6 + 0.3 * pull, eyes="squint", set=1.0,
             foot_l=(0.0, 0.0, -5.0 * pull), foot_r=(0.0, 0.0, 5.0 * pull))
    return on_the_rod(p, REEL_GRIP, (-45.0, 10.0))            # (his left hand beside the other)


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, WALK_PERIOD, 20, 1.0),
    "sit": (None, lying, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Happy Claps", happy_claps, 1.0, 20, 1.0),
    "dance_chest_drum": ("Chest Drum", chest_drum, 4.0, 20, 0.75),
    "dance_jungle_shuffle": ("Jungle Shuffle", jungle_shuffle, 4.0, 20, 0.75),
    "dance_vine_swing": ("Vine Swing", vine_swing, 8.0, 15, 0.7),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fishing, 4.0, 10, 0.75),
    "fish_reel": (None, reeling, 0.8, 15, 0.75),
}
# Points of clips that the app needs, in units from his feet: where his hands hold the fishing rod.
POINTS = {"fish_hold": {"grip": (FISH_GRIP[0] - FEET[0], FISH_GRIP[1] - FEET[1])},
          "fish_reel": {"grip": (REEL_GRIP[0] - FEET[0], REEL_GRIP[1] - FEET[1])}}

TARGET_HEIGHT = 144                       # how tall Kibo sitting still is on screen, in pixels at 100%
# The sheets are saved as WebP with their colours a little lossy (95 of 100) and how see-through
# each pixel is exact: lossless, a painted picture like this one makes the pack several times
# larger on disk, for a difference that cannot be seen at the size it is shown.
QUALITY = 95

SHOWCASE = [
    # A picture of him for the README (docs/kibo.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.15, None),
    ("Happy Claps (every dance move)", "dance", 0.25, (240, 170, 90)),
    ("Chest Drum", "dance_chest_drum", 1.15, (200, 120, 90)),
    ("Jungle Shuffle", "dance_jungle_shuffle", 2.7, (130, 200, 110)),
    ("Vine Swing", "dance_vine_swing", 2.3, (150, 190, 90)),
    ("Lying down", "sit", 0.9, None),
    ("Napping", "sleep", 2.0, None),
]

PARTS = dict(head=head, ear_l=ear_l, ear_r=ear_r, torso=torso, chest_clean=chest_clean, cap_l=cap_l, cap_r=cap_r, arm_l=arm_l, arm_r=arm_r,
             arm_l_up=arm_l_up, arm_r_up=arm_r_up, thigh_l=thigh_l, thigh_r=thigh_r, leg_top_l=LEG_TOPS["l"], leg_top_r=LEG_TOPS["r"],
             leg_line_l=LEG_LINES["l"], leg_line_r=LEG_LINES["r"],
             foot_l=foot_l, foot_r=foot_r, mouth_open=mouth_part("open", 1.0),
             mouth_oh=mouth_part("oh", 1.0), mouth_set=mouth_part("set", 1.0), vine=vine, leaf=leaf, boom=boom,
             **{f"eyes_{kind}_{key}": part for (kind, key), part in LIDS.items()})
OUTLINED = dict(head=(HEAD, (255, 60, 60)), ear_l=(EAR_L, (255, 200, 0)), ear_r=(EAR_R, (255, 200, 0)), torso=(TORSO, (60, 160, 255)),
                arm_l=(ARM_L, (60, 255, 120)), arm_r=(ARM_R, (200, 80, 255)), thigh_l=(THIGH_L, (255, 140, 0)),
                thigh_r=(THIGH_R, (0, 220, 220)), foot_l=(FOOT_L, (255, 0, 200)), foot_r=(FOOT_R, (255, 255, 80)))


def outlines(path):
    """Saves the picture with each part's pixels tinted a colour of its own, twice the size:
    for checking where the cuts run."""
    image = CLEAN.copy()
    for mask, colour in OUTLINED.values():
        image[mask] = image[mask] * 0.6 + np.array(colour, np.float32) * 0.4
    image[~_fig] = 255.0
    out = Image.fromarray(np.clip(np.rint(image), 0, 255).astype(np.uint8), "RGB")
    out.resize((2 * W, 2 * H), Image.NEAREST).save(path)
    print(f"{path}: the parts of the picture, each in a colour")


def look(folder):
    """Saves every cut-out part on a chequered ground, and Kibo sitting, standing and lying as
    the frames have him, on white, green and black: for looking at when the cutting is changed."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, part in PARTS.items():
        w, h = part.image.size
        yy, xx = np.mgrid[0:h, 0:w]
        squares = ((xx // 12 + yy // 12) % 2 * 60 + 150).astype(np.uint8)
        ground = Image.fromarray(np.dstack([squares] * 3 + [np.full_like(squares, 255)]), "RGBA")
        ground.alpha_composite(part.image)
        ground.convert("RGB").save(folder / f"part_{name}.png")
    frames = [Image.fromarray(render(pose, DENSITY), "RGBA") for pose in ({}, dict(stand=1.0), dict(LYING))]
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
    print(f"{folder}: {len(PARTS)} parts and standing.png (sitting, standing and lying down, on white, green and black)")


def check():
    """Is Kibo sitting still the picture? Draws the pose with nothing changed at the picture's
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
        at = args.index("--showcase") + 1
        path = Path(args[at]) if at < len(args) and not args[at].startswith("--") else PACK.parent.parent / "docs" / "kibo.png"
        art.showcase(path, SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--check" in args:
        check()
        return
    if "--parts" in args:
        look(Path(args[args.index("--parts") + 1]))
        return
    if "--outlines" in args:
        outlines(Path(args[args.index("--outlines") + 1]))
        return
    only = [a for a in args if not a.startswith("--")]
    manifest = art.build_pack(PACK, "Kibo", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only,
                              quality=QUALITY, facing="right", points=POINTS)
    # How fast the app will move him when he walks (see WALK_SPEED).
    sitting = int(render({}, DENSITY)[..., 3].any(axis=1).sum()) / DENSITY
    speed = 0.55 * manifest["height"] * sitting / TARGET_HEIGHT
    if abs(speed - WALK_SPEED) > 0.02 * WALK_SPEED:
        print(f"note: the app will walk Kibo at about {speed:.0f} units a second, and WALK_SPEED is {WALK_SPEED:.0f}: "
              "set it to that and build the walk again, or his feet will seem to slip")


if __name__ == "__main__":
    main()

