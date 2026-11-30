#!/usr/bin/env python3
"""Makes Twiga, the baby giraffe, from her picture, and builds every animation in her pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py fish_hold fish_reel fish_stow fish_unstow fish_walk   # only the fishing clips
    python3 make_frames.py --showcase      # draws docs/twiga.png, her picture in the README (or --showcase FILE)
    python3 make_frames.py --check         # is Twiga sitting still the picture? (numbers)
    python3 make_frames.py --parts DIR     # saves every cut-out part and a few stills into DIR, to look at

Twiga's look is a picture supplied by the project's owner: reference.webp, next to this
script. Twiga is a cut-out puppet of that picture. The script takes the picture off its paper,
cuts it into parts (the head, its forelock, each ear, the neck and body with the mane, each
front leg and its hoof, the twig she holds, each hind leg, the tail), paints in what each part
covered, and then every frame of every clip is those parts moved, turned and bent with the
tools in tools/puppet_art.py. Sitting still, Twiga is the picture. What the picture does not
have is painted by the script in the picture's own colours: eyelids, an open mouth, the legs
she stands on to walk, and the things in her clips.

Everything is measured in the picture's own pixels ("units"), from its top-left corner. Each
clip is a function of time that returns a pose; prepare() adds what follows through on springs
(the ears, the forelock, the tail); render() draws a pose.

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
from chibi_art import bump, clamp, lerp, ramp, rnd, smooth, spline  # noqa: E402

# ---------------------------------------------------------------- the picture
PICTURE = pa.load(HERE / "reference.webp")
W, H = PICTURE.size                       # 723 x 720
RGB = np.asarray(PICTURE.convert("RGB"), dtype=np.float32)
PAPER_COLOUR = np.array([255, 255, 255], np.float32)  # the paper the picture is on
LINE = (92, 50, 32)                       # the picture's outline: a dark brown
FEET = (330, 661)                         # the point of the picture that sits on the floor

TINT = 255.0 - RGB.min(axis=2)            # how far each pixel is from white: 0 on the paper
TINT_SMOOTH = pa.blur(TINT, 1)
LUM = 0.3 * RGB[..., 0] + 0.59 * RGB[..., 1] + 0.11 * RGB[..., 2]
YS, XS = np.mgrid[0:H, 0:W]
BORDER = [(x, y) for x in range(0, W, 8) for y in (0, H - 1)] + [(x, y) for y in range(0, H, 8) for x in (0, W - 1)]


def shifted(points, dx, dy):
    return [(x + dx, y + dy) for x, y in points]


def beside(points, by):
    """The line through `points` moved `by` units to its left, as seen going along it (y
    downwards; a negative `by` moves it to its right)."""
    out = []
    for i, (x, y) in enumerate(points):
        (ax, ay), (bx, by_) = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        n = math.hypot(bx - ax, by_ - ay)
        out.append((x + by * (by_ - ay) / n, y - by * (bx - ax) / n))
    return out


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
# The picture is on near-white paper, and a strong dark line goes all the way round Twiga, so
# the paper is simply what a flood of "nearly white" from the border of the picture reaches. It
# goes pixel by pixel (not over a blur), so that it gets into the narrow slits of paper between
# the leaves of the twig, and it is let rise a little way above white, so that the faint warm
# wash the paper has next to the line goes too. (One pinhole of paper between two leaves is
# reached from a seed of its own; the white glints in the eyes are inside their dark rings, out
# of its reach.) Along the edge each pixel is then made as see-through as it is close to white,
# measured against the colour it runs up to, and the white is taken out of those pixels, so no
# pale rim is left on a dark desktop.
PAPER = 25.0       # the flood that takes the paper away rises this far above white
FULL = 0.9         # a pixel this far up the slope to the colour beside it is solid
HOLES = [(420, 430)]                      # paper the flood from the border cannot reach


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


def figure_alpha():
    """How much of each pixel is Twiga (0 to 1)."""
    figure = ~flood(TINT <= PAPER, BORDER + HOLES)
    alpha = soft_edge(figure)
    alpha[alpha < 0.02] = 0.0
    alpha[~flood(alpha > 0, [(330, 450)])] = 0.0                     # no specks: Twiga is one piece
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
# Read off the picture. Polygons run along the picture's dark lines (a little to the side of
# the part that owns the line); the twig is told from what is round it by its green.
#
# The head, with its ossicones and the flower: its edge where it lies over the left ear (no
# line there: the ear runs into the head), over the mane and over the neck (the line of the
# jaw goes with the head), and over the right ear (the head's own line goes with it).
HEAD_POLY = [(224, 0), (224, 118), (232, 140), (243, 151), (252, 158), (257, 165), (253, 186), (249, 206),
             (241, 208), (234, 221), (230, 240), (231, 260), (235, 281), (243, 301), (255, 319), (272, 333), (296, 344),
             (322, 350), (340, 352), (360, 351), (380, 349), (402, 347), (428, 340), (454, 326), (476, 306), (494, 282),
             (600, 282), (600, 196), (476, 196), (474, 190), (471, 180), (464, 165), (454, 150), (445.5, 139), (447, 132),
             (448.5, 124), (449.5, 113), (447, 104), (441, 97), (432, 86), (425, 0)]
EAR_L_POLY = [(110, 110), (224, 118), (232, 140), (243, 151), (252, 158), (257, 165), (253, 186), (249, 206),
              (241, 208), (238, 214), (226, 222), (210, 227), (192, 232), (110, 240)]
EAR_R_POLY = [(425, 0), (432, 86), (441, 97), (447, 104), (449.5, 113), (448.5, 124), (447, 132), (445.5, 139), (454, 150),
              (464, 165), (471, 180), (474, 190), (476, 196), (600, 196), (600, 0)]
# The top edge of each ear, carried on under the head (the middle of its line), and its colour.
# Behind the head each ear goes on only below this, so that when it flops nothing of it shows
# past the head but the ear itself, with its line.
EAR_L_TOP = [(226, 148), (240, 154), (252, 160.5), (264, 168), (275, 176)]
EAR_R_TOP = [(458, 102.5), (450, 108), (442, 114.5), (434, 121), (427, 128)]
EAR_LINE_L, EAR_LINE_R = (150, 112, 76), (196, 162, 112)
# The forelock on top of the head is what lies inside its own outline (see TUFT below), found
# within this zone. The zone stops where the forelock's line runs into the line of an ossicone
# (on the left, and at the top right) or of the flower (on the right), so that those stay with
# the head.
TUFT_ZONE = [(284, 99), (286.5, 95.5), (286.5, 90), (290, 85), (296, 73), (305, 67), (318, 69), (330, 63), (350, 57),
             (366, 63), (373, 73.5), (380, 76.5), (387, 79.5), (393, 81.5), (397, 86), (401, 96), (402.5, 104), (402.5, 127),
             (401, 134), (395, 142), (391, 150), (390, 158.5), (360, 158.5), (350, 159), (340, 160), (316, 158), (297, 150),
             (287, 132), (281, 110)]
TUFT_SEEDS = [(340, 120), (300, 105), (390, 120)]       # inside the forelock
# The line of the top of the head under the forelock: from the left ossicone's edge, where the
# forelock hides it, across the top of the head and up the right ossicone's edge to where the
# picture's line comes out again above the forelock.
SCALP = [(283, 94), (284, 99), (287, 104), (293, 107), (304, 105), (320, 101), (340, 98), (356, 97.5), (366, 97), (373, 95.5),
         (379, 91.5), (382.5, 86), (384, 80), (384.5, 74)]
# The tail: everything to the left of the body's outline where the tail comes out from behind it.
TAIL_POLY = [(90, 455), (176, 455), (179, 560), (181, 584), (182, 600), (184, 614), (90, 626)]
# The front legs. The left one is a forearm across the chest, from the shoulder (where it runs
# into the body with no line) to its hoof; the right one is folded, a round knee with the hoof
# turned in under it. Both hooves grip the stem of the twig.
ARM_L_POLY = [(305, 455), (320, 467), (340, 479), (356, 486), (370, 493), (382, 503), (384, 520), (366, 551), (350, 554),
              (330, 554), (310, 550), (289, 540), (269, 527), (266, 505), (276, 482), (292, 462)]
ARM_R_POLY = [(384, 500), (392, 488), (408, 478), (425, 468), (446, 461), (472, 468), (472, 532), (453, 535), (443, 540),
              (434, 546), (420, 552), (400, 553), (386, 547), (382, 520)]
HOOF_L_AT = (362.0, 525.0, 21.0, 30.0, 0.0)       # each front hoof: an oval round its outline (middle, half sizes, turn)
HOOF_R_AT = (405.0, 522.0, 23.0, 31.5, -10.0)
TWIG_ZONE = [(340, 340), (500, 340), (500, 470), (470, 472), (440, 480), (420, 490), (395, 500), (385, 510),
             (372, 548), (368, 580), (345, 580), (345, 540), (360, 480), (380, 420)]
# The front edge of the neck and the chest, down to the belly (the middle of its line): where
# the leaves and the right front leg hide it, this is where it would be. It runs on from the
# picture's line above the leaves and joins it again below the front leg.
CHEST_EDGE = [(398, 340), (397, 348), (395, 364), (395, 380), (396, 392), (397.5, 404), (400, 418), (404, 434), (409.5, 452),
              (416, 472), (423, 492), (429, 510), (434, 526), (437.3, 540), (438, 552), (438, 564), (437, 572)]
# Off the front of the body, past this, everything is the twig (but the right front leg).
TWIG_FROM = [(403, 340), (403, 380), (404, 405), (408, 430), (415, 455), (424, 480), (433, 505), (439, 528), (441, 546),
             (441, 572)]
# The tips of two leaves, which are brown rather than green, and lie over the chest.
LEAF_TIPS = [[(363, 427), (381, 427), (381, 453), (363, 453)], [(399, 395), (409, 395), (409, 411), (399, 411)]]
# The hind legs, stretched out in front of her: the near one (lower left) from where it leaves
# the haunch to its hoof, whose sole faces us; the far one, behind the belly.
LEG_NEAR_POLY = [(266, 553), (290, 556), (310, 563), (326, 574), (337, 584), (347, 590), (356, 593), (364, 596.5), (370, 602.5),
                 (373.5, 612), (375, 624), (374, 636), (370, 646), (362, 657), (352, 668), (330, 669), (300, 665), (266, 661)]
# (FAR_THIGH is its front edge, where it lies against the belly.)
FAR_THIGH = [(440, 538), (442, 556), (443, 575), (440, 583), (434, 596), (426, 608), (419, 614), (412, 620), (403, 626), (394, 632)]
LEG_FAR_POLY = FAR_THIGH + [(394, 662), (530, 662), (530, 560), (470, 548), (448, 538)]

# What each part turns about.
NECK = (330.0, 340.0)                     # the head tips about this
EAR_L_ROOT = (252.0, 186.0)               # where each ear joins the head (behind it)
EAR_R_ROOT = (458.0, 150.0)
TUFT_ROOT = (345.0, 150.0)
TAIL_ROOT = (190.0, 598.0)                # where the tail comes out from behind the body
BODY_BASE = (330.0, 655.0)                # the body swells and settles about its base
SHOULDER_L = (284.0, 492.0)               # the front legs swing about these
SHOULDER_R = (440.0, 482.0)
HIP_NEAR = (266.0, 606.0)                 # the hind legs she sits on swing about these
HIP_FAR = (436.0, 592.0)                  # (the middle of the far one's round thigh: see THIGH_FAR)
GRIP = (379.0, 512.0)                     # where the hooves hold the twig

_fig = ALPHA > 0
_R, _G, _B = RGB[..., 0], RGB[..., 1], RGB[..., 2]
GREEN = _fig & (_G >= _R - 6) & (_G - _B > 25) & (LUM > 60)           # the leaves and the stem (nothing else in her is green)


def whole(mask):
    """A yes/no mask with its holes filled in."""
    return ~flood(~mask, BORDER)


def more(mask, by=2):
    """A part that lies over another, a little larger: enough to take the whole of its own
    outline with it, soft edge and all, so that no ghost of the line stays behind on the part
    beneath when it moves."""
    return grown(mask, by) & _fig


def oval_mask(at):
    """The inside of an oval (middle, half sizes, turn), as a yes/no mask the size of the picture."""
    x, y, rx, ry, turn_ = at
    return poly(art.oval(x, y, rx, ry, turn_)) > 0.5


_zone = poly(TWIG_ZONE) > 0.5
_green = GREEN & _zone
HOOF_L = oval_mask(HOOF_L_AT) & _fig
HOOF_R = oval_mask(HOOF_R_AT) & _fig & ~HOOF_L
# (Off the front of the body, all of it is the twig but the right front leg.)
_off_body = ((poly(TWIG_FROM + [(600, 575), (600, 300), (400, 300)]) > 0.5) & ~(poly(ARM_R_POLY) > 0.5)
             & ~(poly(HEAD_POLY) > 0.5))
TWIG = (more(whole(_green | (grown(_green, 7) & (LUM < 150) & _zone)), 1) | (_fig & _zone & _off_body)) & ~HOOF_L & ~HOOF_R
# (Over the right front leg the leaves take the whole of their outline, and the pale green where
# a leaf's tip runs into the leg, so that no ghost of them stays on the knee when the twig moves.)
TWIG |= (grown(TWIG, 2) & _fig & ((LUM < 150) | ((_G > _R - 25) & (_G - _B > 20))) & (poly(ARM_R_POLY) > 0.5)
         & ~HOOF_L & ~HOOF_R)
# (And the brown tips of the leaves over the chest, with their outline.)
_tips = sum((poly(_tip) > 0.5).astype(np.uint8) for _tip in LEAF_TIPS).astype(bool) & _fig & ~HOOF_L & ~HOOF_R
for _ in range(8):
    TWIG |= grown(TWIG, 1) & (LUM < 190) & _tips
TWIG |= grown(TWIG, 1) & _tips
ARM_L = more(_fig & (poly(ARM_L_POLY) > 0.5) & ~HOOF_L & ~HOOF_R & ~TWIG) & ~HOOF_L & ~HOOF_R & ~TWIG
ARM_R = more(_fig & (poly(ARM_R_POLY) > 0.5) & ~HOOF_L & ~HOOF_R & ~TWIG) & ~HOOF_L & ~HOOF_R & ~TWIG & ~ARM_L
# (The forelock: a flood from its middle over everything lighter than its line, and then its
# line, as far as the dark goes; so it takes none of the head's yellow round it.)
_tuft_zone = (poly(TUFT_ZONE) > 0.5) & _fig
_tuft = whole(flood((LUM > 150) & _tuft_zone, TUFT_SEEDS))
for _ in range(9):
    _tuft |= grown(_tuft, 1) & (LUM < 175) & _tuft_zone
# (Its lower lobes are shaded, so those steps can run out before the line under them is crossed:
# a few more go along the dark of the line only, which never runs out into the head's own shade.)
for _ in range(8):
    _tuft |= grown(_tuft, 1) & (LUM < 125) & _tuft_zone
TUFT = grown(_tuft, 2) & _tuft_zone
HEAD = more(_fig & (poly(HEAD_POLY) > 0.5) & ~TUFT & ~TWIG) & ~TUFT & ~TWIG
EAR_L = more(_fig & (poly(EAR_L_POLY) > 0.5) & ~HEAD & ~TUFT) & ~HEAD & ~TUFT
EAR_R = more(_fig & (poly(EAR_R_POLY) > 0.5) & ~HEAD & ~TUFT) & ~HEAD & ~TUFT
TAIL = _fig & (poly(TAIL_POLY) > 0.5)
LEG_NEAR = more(_fig & (poly(LEG_NEAR_POLY) > 0.5) & ~ARM_L & ~HOOF_L & ~TWIG) & ~ARM_L & ~HOOF_L & ~TWIG
LEG_FAR = _fig & (poly(LEG_FAR_POLY) > 0.5) & ~ARM_R & ~HOOF_R & ~LEG_NEAR
TORSO = _fig & ~(HEAD | TUFT | EAR_L | EAR_R | TAIL | ARM_L | ARM_R | HOOF_L | HOOF_R | TWIG | LEG_NEAR | LEG_FAR)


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


# What is left of the body after the cuts may have a few slivers of the other parts' outlines
# in it, away from the body itself: each goes to the part it lies against.
_body = flood(TORSO, [(330, 450)])
_ALL = [HEAD, TUFT, EAR_L, EAR_R, TAIL, ARM_L, ARM_R, HOOF_L, HOOF_R, TWIG, LEG_NEAR, LEG_FAR]
(HEAD, TUFT, EAR_L, EAR_R, TAIL, ARM_L, ARM_R, HOOF_L, HOOF_R, TWIG, LEG_NEAR, LEG_FAR, TORSO) = share_out(
    _ALL + [_body], among=_fig & SOLID)


def share_soft_edge(parts):
    """`parts` are yes/no masks that between them hold every solid pixel of the figure once.
    Returns them with the figure's soft outside edge shared out afresh: each soft pixel goes to
    the part whose solid pixels it touches (so that every pixel of that edge is drawn once)."""
    return share_out([m & SOLID for m in parts], among=_fig)


(HEAD, TUFT, EAR_L, EAR_R, TAIL, ARM_L, ARM_R, HOOF_L, HOOF_R, TWIG, LEG_NEAR, LEG_FAR, TORSO) = share_soft_edge(
    [HEAD, TUFT, EAR_L, EAR_R, TAIL, ARM_L, ARM_R, HOOF_L, HOOF_R, TWIG, LEG_NEAR, LEG_FAR, TORSO])

# The far hind leg's thigh is round about its hip (THIGH_FAR units from it, under the body). At
# its lower left, past that, the leg's line runs into the belly's: that stays with the body.
THIGH_FAR = 47.5
_disc = (XS - HIP_FAR[0]) ** 2 + (YS - HIP_FAR[1]) ** 2 < THIGH_FAR ** 2
_corner = LEG_FAR & ~((XS - HIP_FAR[0]) ** 2 + (YS - HIP_FAR[1]) ** 2 < (THIGH_FAR + 1.5) ** 2) & (XS < 440) & (YS > HIP_FAR[1])
# And the body takes the soft edge of its own line where it lies over the thigh (with a hard
# edge there: see the parts), so that the leg carries no thread of that line when it turns.
_corner |= LEG_FAR & grown(TORSO & SOLID, 2) & _disc
# The middle of the far leg's own top line and bottom line where they come out from under the
# body, each carried on a little way in under it to meet the round thigh's outline. Below the
# bottom one, where the leg's line meets the belly's, the line is the belly's: that stays with
# the body too.
FAR_TOP = [(434.0, 547.3), (437.0, 548.3), (440.0, 550.1), (444.0, 552.5), (448.0, 554.6)]
FAR_BOTTOM = [(400.0, 619.0), (403.5, 622.8), (407.0, 624.4), (411.0, 625.5), (415.0, 626.5)]
_above_top = (poly(beside(FAR_TOP, 2.75) + [(448, 520), (434, 520)]) > 0.5) & (XS >= 436)
_below_bottom = (poly(beside(FAR_BOTTOM, -2.75) + [(415, 660), (396, 660)]) > 0.5) & (XS <= 412)
_corner |= LEG_FAR & _below_bottom
LEG_FAR, TORSO = LEG_FAR & ~_corner, TORSO | _corner
# (On the right of the near hind leg's hoof, its mask reaches a pixel past the soft edge of its
# line into the belly's cream: that pixel goes back to the body, so no cream fringe goes with it.)
_fringe = LEG_NEAR & SOLID & grown(TORSO & SOLID, 1) & (LUM > 195) & (XS > 355) & (YS > 590) & (YS < 640)
LEG_NEAR, TORSO = LEG_NEAR & ~_fringe, TORSO | _fringe
# (So does the soft outside edge of the front of the chest where the right front leg's foot
# comes down to it: it is the body's edge, which the leg only touches.)
_chest = ARM_R & ~SOLID & (XS > 428) & (XS <= 441) & (YS >= 536) & (YS < 552)
# (And so does the top of the chest's line itself, below the knee, which the leg's mask reached:
# otherwise it goes with the leg, and sticks out past the chest when the leg lifts.)
_chest |= ARM_R & (poly(shifted(CHEST_EDGE, -2.5, 0) + [(470, 640), (470, 340)]) > 0.5) & (YS >= 538) & (YS < 552)
# (Nor is the shade on the belly below the knee's line, between the hoof and the chest, the leg's:
# else it slides over the chest's line when the leg moves.)
KNEE_UNDER = [(405.0, 547.0), (425.0, 543.5), (431.0, 541.5), (435.0, 538.5), (438.0, 537.0)]
_chest |= ARM_R & SOLID & (poly(KNEE_UNDER + [(438, 562), (405, 562)]) > 0.5)
ARM_R, TORSO = ARM_R & ~_chest, TORSO | _chest
# (Where the left ear and the head meet over the mane, the few pixels of mane left between them
# go with the head.)
_gap = TORSO & SOLID & grown(HEAD, 2) & grown(EAR_L, 2) & (YS > 190) & (YS < 240)
HEAD, TORSO = HEAD | _gap, TORSO & ~_gap
_firm = TORSO & SOLID & _disc & grown(LEG_FAR, 2)
# The front hooves cast a little shadow on the belly just below them, and their outlines meet in a
# dark notch there: those go with the hooves, so that no mark of them is left on the belly when
# the hooves move.
_shade = grown(HOOF_L | HOOF_R, 6) & TORSO & SOLID & (LUM < 224) & (YS > 525) & (YS < 575) & (XS > 335) & (XS < 440)
HOOF_L, HOOF_R = share_out([HOOF_L, HOOF_R], among=_shade | HOOF_L | HOOF_R)
# (And one row of the belly's cream round that shadow, so that the hooves' outermost row is the
# belly's own colour: see the body, below.)
_shade = grown(HOOF_L | HOOF_R, 1) & TORSO & SOLID & (YS > 525) & (YS < 580) & (XS > 335) & (XS < 440)
HOOF_L, HOOF_R = share_out([HOOF_L, HOOF_R], among=_shade | HOOF_L | HOOF_R)
TORSO &= ~(HOOF_L | HOOF_R)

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


def faded_in(points, length):
    """A mask the size of the picture: 0 along the line through the two `points` (a cut where a
    part runs into the body with no line) and on its left, rising to 1 `length` units away from
    it on its right (as seen going from the first point to the second, y downwards)."""
    (ax, ay), (bx, by) = points
    nx, ny = -(by - ay), bx - ax
    d = ((XS - ax) * nx + (YS - ay) * ny) / math.hypot(nx, ny)
    return np.clip(d / length, 0.0, 1.0).astype(np.float32)


# -- the head: carried on behind the forelock, with the line of its top (SCALP); above that line,
# between the ossicones, is the sky
_sky = poly(beside(SCALP, 2.5) + [(382, 40), (285.5, 40)]) > 0.5       # above the middle of that line
_under_tuft = TUFT & SOLID & ~_sky
_new = _under_tuft & inside(TUFT)
# (Painted from the head's yellow round it, not the flower's pink; and the spot just below the
# forelock goes on up under it.)
_spot = (((XS - 376.0) / 17.0) ** 2 + ((YS - 172.0) / 19.0) ** 2 < 1) & (LUM > 120)
_head = fill_from(CLEAN, HEAD & SOLID & (YS < 220) & (XS > 270) & (XS < 420) & (((LUM > 170) & (_B < _G - 40)) | _spot), _new,
                  reach=(2, 4, 8, 16, 32, 64))
_p = pa.Paint((270, 60, 410, 125))
brush(_p, SCALP, LINE, 5.0, alpha=0.9)
lay(_head, _p, clip=_new)
HEAD_ALL = tucked(HEAD, TUFT) | _under_tuft

# -- the ears: each carried on behind the head, but only below the line of its top edge, with
# that line
_ears = CLEAN.copy()
_ear_under = {}
_ear_base = {
    "l": poly(beside(EAR_L_TOP, 2.5) + [(285, 196), (262, 214), (240, 224), (150, 240), (150, 120)]) > 0.5,
    "r": poly([(560, 60), (470, 90)] + beside(EAR_R_TOP, -2.5) + [(420, 140), (436, 184), (466, 180), (530, 178), (560, 178)]) > 0.5,
}
for _key, _ear, _top, _colour in (("l", EAR_L, EAR_L_TOP, EAR_LINE_L), ("r", EAR_R, EAR_R_TOP, EAR_LINE_R)):
    _u = under(_ear, HEAD, 26) & _ear_base[_key]
    # (Painted from the ear's own yellow a little way off its outline.)
    _ears = fill_from(_ears, _ear & SOLID & ~grown(HEAD, 3) & (LUM > 170), _u & inside(HEAD), reach=(4, 8, 16, 32, 64), even=3)
    _xs, _ys = [x for x, _ in _top], [y for _, y in _top]
    _p = pa.Paint((min(_xs) - 10, min(_ys) - 10, max(_xs) + 10, max(_ys) + 10))
    brush(_p, _top, _colour, 5.0)
    lay(_ears, _p, clip=_u & inside(HEAD))
    _ear_under[_key] = _u
EAR_L_ALL = tucked(EAR_L, HEAD) | _ear_under["l"]
EAR_R_ALL = tucked(EAR_R, HEAD) | _ear_under["r"]

# -- the tail: carried on behind the body at its root (rounded off inside the body)
TAIL_STUMP = [(176, 576), (200, 576), (206, 598), (198, 620), (176, 620)]
_u = under(TAIL, TORSO, 16) & (poly(TAIL_STUMP) > 0.5)
_tail = fill_from(CLEAN, TAIL & SOLID & (XS > 150) & (YS > 580), _u & inside(TORSO), reach=(2, 4, 8, 16), even=2)
TAIL_ALL = tucked(TAIL, TORSO) | _u

# -- the body: the neck carried on up under the head, the mane under the head's edge and the
# ear's, the chest and belly behind the front legs and the twig (out to where the body's own
# edge would be), and the belly down to its own outline under the leg in front of it
BELLY_BOTTOM = [(240, 640), (266, 648), (290, 651), (315, 651), (340, 648), (360, 643), (378, 636), (396, 629)]
_body_side = poly(shifted(CHEST_EDGE, 3.0, 0) + [(441, 640), (180, 640), (180, 340)]) > 0.5
_belly_side = poly(shifted(BELLY_BOTTOM, 0, 3.0) + [(480, 629), (480, 300), (180, 300), (180, 640)]) > 0.5
_mane_side = np.clip((272.0 - XS) / 22.0, 0.0, 1.0)[..., None]
# Where a front leg or a hind leg runs into the body with no line, the body keeps the picture's
# own pixels for a little way (the leg fades out over them: so the joint stays put when it moves).
ARM_L_CUT = [(264, 528), (298, 452)]
LEG_NEAR_CUT = [(266, 668), (266, 548)]
JOINT = 22.0                              # how far the leg fades in from the cut
ARM_L_FADE, LEG_NEAR_FADE = faded_in(ARM_L_CUT, JOINT), faded_in(LEG_NEAR_CUT, JOINT)
_keep = (((ARM_L_FADE < 1.0) & ARM_L) | ((LEG_NEAR_FADE < 1.0) & LEG_NEAR)) & SOLID
# Under the head and the left ear the neck and the mane go on up only as far as their own edges
# would: the front of the neck straight on up under the jaw, and the outside of the mane on up
# behind the ear, each with the picture's line. So when the head tips, what it uncovers is neck
# and mane with an outline round them, and nothing painted sticks out past them.
NECK_FRONT = [(397.5, 352.0), (399.0, 320.0), (400.5, 290.0), (401.5, 260.0), (402.0, 220.0)]
MANE_BACK = [(207.5, 244.0), (208.5, 228.0), (212.0, 213.0), (219.0, 199.0), (229.0, 188.0), (242.0, 179.0), (258.0, 173.0)]
_neck_up = poly([(150, 430), (150, 250)] + beside(MANE_BACK, 3.0) + [(262, 140), (406, 140)] + beside(NECK_FRONT, -3.0)[::-1]
                + [(401, 430)]) > 0.5
# (The head and the ear together: where they meet, neither one's edge may leave a crack in this.
# The neck and the mane are painted right up to their edge, and over this the head and the ear
# keep a hard edge (see the parts, below): so no thread of their outline is left behind on the
# neck or the mane when the head tips. But not their outermost row, which is the mane's and the
# neck's own fur beside their line: that lies softly over the picture's own fur, as their edge
# does everywhere else, so that no thread of paint shows along it when she breathes.)
_under_top = under(TORSO, HEAD | EAR_L, 70) & (HEAD | EAR_L) & _neck_up
_under_head, _under_ear = _under_top & HEAD, _under_top & ~HEAD
TOP_RIM = _under_top & grown(TORSO & SOLID, 1) & (LUM > 140)          # (not where it is their dark line)
_front = (ARM_L | ARM_R | HOOF_L | HOOF_R | TWIG) & SOLID & _body_side & _belly_side & ~_keep
_under_leg = LEG_NEAR & SOLID & _belly_side & ~_keep & (YS < 660)
_neck = fill_from(CLEAN, TORSO & SOLID & (XS > 262) & (YS > 340) & (YS < 430) & (LUM > 135), _under_head & (XS > 250),
                  reach=(2, 4, 8, 16, 32, 64, 128), even=5)
_mane = fill_from(CLEAN, TORSO & SOLID & (XS < 258) & (YS > 200) & (YS < 360), (_under_head & (XS < 300)) | _under_ear,
                  reach=(2, 4, 8, 16, 32, 64, 128), even=2)
_torso = CLEAN.copy()
_torso[_under_head] = (_mane * _mane_side + _neck * (1 - _mane_side))[_under_head]
_torso[_under_ear] = _mane[_under_ear]
# (The mane up behind the ear has the light the picture's mane has just inside its outline.)
MANE_LIGHT = (245, 188, 106)
_p = pa.Paint((190, 160, 300, 260))
brush(_p, beside(MANE_BACK, -6.0), MANE_LIGHT, 7.0, taper=0.15, taper_end=0.3, alpha=0.75)
_p.soften(2.5)
lay(_torso, _p, clip=_under_ear | (_under_head & (XS < 262)))
_p = pa.Paint((190, 160, 410, 360))
brush(_p, NECK_FRONT, LINE, 5.0)
brush(_p, MANE_BACK, LINE, 5.0)
lay(_torso, _p, clip=_under_head | _under_ear)
_torso[TOP_RIM] = CLEAN[TOP_RIM]
_leg_new = _under_leg & inside(LEG_NEAR)
# (Under the twig and the hooves the body is painted right up to their edge, and they keep a hard
# edge over it, so that no ghost of their outline is left on the chest and the belly. The hooves'
# outermost row is the belly's own cream at the edge of their shadow, though: as with the head,
# that lies softly over the picture.)
HOOF_RIM = (HOOF_L | HOOF_R) & _front & grown(TORSO & SOLID, 1) & (LUM > 200)
_new = ((_front & (inside(ARM_L | ARM_R | HOOF_L | HOOF_R | TWIG) | HOOF_L | HOOF_R | TWIG)) & ~HOOF_RIM) | _leg_new
_pool = TORSO & SOLID & (LUM > 150) & (YS > 420) & (YS < 650)
_torso = fill_from(_torso, _pool, _new, reach=(2, 4, 8, 16, 32, 64), even=6)
# (Under the hooves and their shadow it is painted again from the belly's cream just round them,
# not from further off, so that it is the very cream of the belly beside them.)
_torso = fill_from(_torso, TORSO & SOLID & grown(HOOF_L | HOOF_R, 10) & (LUM > 200), _new & (HOOF_L | HOOF_R), reach=(2, 4, 8, 16),
                   even=3)
# Under the near hind leg: the haunch's yellow fur, from the picture just behind the leg, with
# its spots carried on; and in front of the haunch, the belly's cream, from the picture just
# above the leg; a little darker towards the floor. The front of the haunch goes on down from
# where the picture's own yellow ends above the leg, and rounds off back towards the floor, so
# that the cream runs along the bottom of the belly.
_lower = (LEG_NEAR & SOLID & _belly_side) | _leg_new
_yellow = fill_from(_torso, TORSO & SOLID & (XS < 264) & (LUM > 150) & (YS > 540), _lower, reach=(2, 4, 8, 16, 32, 64, 128), even=4)
_cream = fill_from(_torso, TORSO & SOLID & (LUM > 215) & (YS > 545) & (YS < 600) & (XS > 292) & (XS < 430), _lower,
                   reach=(2, 4, 8, 16, 32, 64), even=4)
_down = np.clip((YS - 556.0) / 95.0, 0.0, 1.0)
_haunch = 322.0 + 6.0 * np.sin(math.pi * _down) - 22.0 * _down * _down
_u = np.clip((XS - _haunch) / 10.0 + 0.5, 0.0, 1.0)[..., None]
_u = _u * _u * (3 - 2 * _u)
_fur = (_yellow * (1 - _u) + _cream * _u) * (1.0 - 0.08 * np.clip((YS - 600.0) / 50.0, 0.0, 1.0))[..., None]
# (The colour of her spots, from one on her haunch: for these, and for the legs she stands on.)
SPOT_COLOUR = tuple(int(v) for v in np.median(RGB[(YS > 612) & (YS < 638) & (XS > 246) & (XS < 262) & (LUM < 150) & SOLID], axis=0))
HAUNCH_SPOTS = [(303.0, 593.0, 13.0, 10.5, 12.0), (292.0, 630.0, 13.5, 9.5, -8.0)]   # middle, half sizes, turn
_spots = np.minimum(sum(poly(art.oval(*_spot), soft=1.0) for _spot in HAUNCH_SPOTS), 1.0)[..., None] * 0.9
_fur = _fur * (1 - _spots) + np.array(SPOT_COLOUR, np.float32) * _spots
# (And the two big spots the leg's cut runs through go on whole under the leg, each in its own
# colour from the picture, so that the haunch keeps them whole when the leg swings away.)
CUT_SPOTS = [((270.9, 581.9, 19.9, 17.2, -16.0), (200, 140, 71)), ((265.0, 626.0, 15.0, 12.0, -10.0), SPOT_COLOUR)]
for _spot, _colour in CUT_SPOTS:
    _s = poly(art.oval(*_spot), soft=1.0)[..., None] * 0.95
    _fur = _fur * (1 - _s) + np.array(_colour, np.float32) * _s
_torso[_leg_new] = _fur[_leg_new]
_p = pa.Paint((220, 330, 460, 670))
brush(_p, CHEST_EDGE[1:], LINE, 5.0)
brush(_p, BELLY_BOTTOM, LINE, 5.5)
lay(_torso, _p, clip=_new)
TORSO_ALL = (tucked(TORSO, HEAD, EAR_L, ARM_L, ARM_R, HOOF_L, HOOF_R, TWIG, LEG_NEAR) | _under_head | _under_ear | _front
             | _under_leg | _keep)
# Where the line of the right front leg's knee runs into the chest's line at the front, the body
# goes on under the leg only as far as its own outline. Past that the line is the knee's, and the
# leg takes it away with it when it lifts (with a hard edge there, so the picture is as it was).
KNEE_END = TORSO_ALL & ~TORSO & ARM_R & ~_body_side & (YS > 500) & (YS < 560)
TORSO_ALL &= ~KNEE_END
# Up on her legs (or with them folded under her) the near hind leg is not there, so the body has
# no trace of it: the same fur is painted where the leg was, running softly into the picture
# round it; and where the leg ran into the haunch, the picture's own fur there (a spot and all)
# fades into the paint, so there is no seam.
_ring = grown(_lower, 6) & ~_lower & TORSO & SOLID & ~LEG_NEAR
_fur = fill_from(_fur, _lower, _ring, reach=(2, 4, 8), even=0)
_soft = np.clip(pa.blur(_lower.astype(np.float32), 4) * 1.6 - 0.3, 0.0, 1.0)
_soft = np.where(_lower, np.maximum(_soft, 0.75), _soft)
_joint = np.where(_lower, LEG_NEAR_FADE, (XS > 290).astype(np.float32))         # (none of it past the cut, on the haunch)
_joint = (_joint * _joint * (3 - 2 * _joint))
_k = (np.minimum(_soft, _joint) * ((_lower | _ring) & (YS < 656)))[..., None]
_torso_up = _torso * (1 - _k) + _fur * _k
_p = pa.Paint((220, 590, 420, 670))
brush(_p, BELLY_BOTTOM, LINE, 5.5)
lay(_torso_up, _p, clip=_lower)
# Nor is the far hind leg she sits on: the belly gets an outline of its own where it lay against it.
_p = pa.Paint((380, 520, 460, 645))
brush(_p, beside(FAR_THIGH, -2.5)[:-1] + [BELLY_BOTTOM[-1]], LINE, 5.5)
lay(_torso_up, _p, clip=TORSO & grown(LEG_FAR, 8))
# (And the body stops at that outline: the edge of the leg's fur and the start of its top line,
# which the body has where it lies over the leg, are not there with the leg gone.)
_leg_side = poly(beside(FAR_THIGH, 0.5) + [(394, 662), (530, 662), (530, 530), (441, 530)]) > 0.5
TORSO_UP_ALL = TORSO_ALL & ~(LEG_NEAR & ~_belly_side) & ~_leg_side

# -- the far hind leg: carried on under the body as the round top of its thigh, about its hip,
# with its outline; so however the leg turns about its hip, nothing of it can show but that
# round top
_over = TORSO | ARM_R | HOOF_R | HOOF_L | TWIG | ARM_L | LEG_NEAR
# (Where the thigh's round top meets the leg's own top and bottom lines, it stops at their outer
# edge, and its outline runs into theirs: so the leg's outline goes on unbroken when it turns.)
_trim = (_above_top | _below_bottom) & ~grown(LEG_FAR, 1)
_u = _disc & SOLID & ~LEG_FAR & _over & ~_trim
_v = _u & (inside(_over) | _firm)
_legs = fill_from(CLEAN, LEG_FAR & SOLID & (LUM > 120) & _disc, _v, reach=(2, 4, 8, 16, 32), even=4)
_p = pa.Paint((380, 535, 492, 649))
_p.line(art.oval(HIP_FAR[0], HIP_FAR[1], THIGH_FAR - 2.75, THIGH_FAR - 2.75), LINE, 5.5, closed=True)
brush(_p, FAR_TOP, LINE, 5.5)
brush(_p, FAR_BOTTOM, LINE, 5.5)
lay(_legs, _p, clip=_v)
LEG_FAR_ALL = (tucked(LEG_FAR, TORSO, ARM_R, HOOF_R) | _u) & ~_trim
LEG_NEAR_ALL = tucked(LEG_NEAR, ARM_L, HOOF_L, TWIG)

# -- the front legs: the left one carried on under its hoof; the right one under its hoof and
# up under the leaves to the round top of its knee (its outline there carries on the picture's
# own, from where the leaves cover it), so that with the twig lifted away it is a folded leg
KNEE_R = [(453.0, 483.0), (449.0, 474.0), (443.0, 466.0), (434.0, 460.0), (423.0, 457.0), (412.0, 459.0), (402.0, 465.0),
          (394.0, 474.0), (389.0, 485.0), (387.0, 495.0)]
_arms = CLEAN.copy()
_u = under(ARM_L, HOOF_L, 14) & inside(HOOF_L)
_arms = fill_from(_arms, ARM_L & SOLID & (LUM > 150), _u, reach=(2, 4, 8, 16), even=3)
_knee = poly(beside(KNEE_R, -2.5) + [(382, 520), (386, 547), (400, 553), (420, 552), (434, 546), (443, 540), (453, 535), (472, 532),
                                     (472, 483)]) > 0.5
_v = (TWIG | HOOF_R) & SOLID & _knee
# (Here the leaves keep a hard edge where they lie over the leg, so the leg under them is painted
# right up to it: no thread of their outline is left on the knee.)
KNEE_TWIG = TWIG & SOLID & _knee
_new = _v & (inside(TWIG | HOOF_R) | KNEE_TWIG)
_arms = fill_from(_arms, ARM_R & SOLID & (LUM > 150), _new, reach=(2, 4, 8, 16, 32, 64), even=4)
_p = pa.Paint((380, 445, 465, 505))
brush(_p, KNEE_R, LINE, 5.5)
lay(_arms, _p, clip=_new & TWIG)
# (Each part is carried on a little under every part drawn after it that it touches.)
ARM_L_ALL = tucked(ARM_L, ARM_R, HOOF_L, HOOF_R, TWIG) | _u
ARM_R_ALL = tucked(ARM_R, HOOF_L, HOOF_R, TWIG) | _v
HOOF_L_ALL = tucked(HOOF_L, HOOF_R)

# -- the twig: its stem carried on behind the hooves that grip it
STEM = [(355.0, 568.0), (386.0, 490.0)]
STEM_COLOUR, STEM_LINE = (126, 138, 86), (84, 74, 44)
_twig = CLEAN.copy()
_w = (HOOF_L | HOOF_R) & SOLID & (poly(art.ribbon(STEM, 13.0)) > 0.5)
_p = pa.Paint((340, 480, 400, 580))
brush(_p, STEM, STEM_LINE, 11.0, curved=False)
brush(_p, STEM, STEM_COLOUR, 5.0, curved=False)
lay(_twig, _p, clip=_w & inside(HOOF_L | HOOF_R))
TWIG_ALL = tucked(TWIG, HOOF_L, HOOF_R) | _w


def painted_mask(paint):
    """How much of each pixel of the picture what was drawn on a pa.Paint covers (0 to 1)."""
    layer = np.asarray(paint.image.reduce(paint.k), dtype=np.float32)[..., 3] / 255.0
    x0, y0 = int(round(paint.box[0])), int(round(paint.box[1]))
    out = np.zeros((H, W), np.float32)
    out[y0:y0 + layer.shape[0], x0:x0 + layer.shape[1]] = layer
    return out


# -- the twig put away (to fish): the front legs and hooves without the bits of its stem that they
# have, where it runs up between the hooves and on down under the left one (when she holds the
# twig, it covers them); and the twig on its own, with its stem whole: painted in along its
# length where the hooves and the left leg had it, from below the left hoof up to between them
STEM_MIDDLE = [(354.5, 570.0), (378.5, 498.0), (388.0, 478.0)]     # the middle of the stem, read off the picture
_band = poly(art.ribbon(STEM_MIDDLE, 16.0)) > 0.5
STEM_BITS = grown(_band & ~TWIG & SOLID & (_G - _R > -28) & (LUM < 185), 1) & _band & ~TWIG
_p = pa.Paint((340, 480, 400, 575))
brush(_p, [(356.5, 560.0), (380.5, 494.0)], STEM_LINE, 10.0, curved=False)
brush(_p, [(356.5, 560.0), (380.5, 494.0)], STEM_COLOUR, 4.5, curved=False)
_loose = _twig.copy()
lay(_loose, _p)
STEM_WHOLE = painted_mask(_p)
# Wherever the twig on its own shows past her bare hooves, it is the picture's own twig, with the
# bits of stem that the hooves and the left leg had; and it keeps a hard edge where it lies over
# her (only against the paper is its edge soft): so held in its place it is just as in the
# picture. Only under the hooves is its stem painted.
_hidden = shrunk(HOOF_L | HOOF_R, 2) & ~grown(STEM_BITS, 2)     # (where the bare hooves cover it whole)
_own = (TWIG | grown(STEM_BITS, 1)) & ~_hidden
_loose[_own] = CLEAN[_own]
LOOSE = np.where(_hidden, STEM_WHOLE, np.where(SOLID, _own.astype(np.float32), TWIG * ALPHA))
# Without the twig, what the front legs were carried on under it, and the soft edge they have
# against it, take the colours of the leg beside them: so no thread of the twig's outline is left
# on them. (The knee under the leaves is painted already: see above.) The bare hooves, which are
# drawn over the twig, do not reach over it at all: their edge against it is hard.
_twiggy = (TWIG | STEM_BITS) & ~KNEE_TWIG
_arms_bare = fill_from(_arms, ((ARM_L_ALL | ARM_R_ALL) & SOLID & ~grown(_twiggy, 1)) | KNEE_TWIG, grown(ARM_L_ALL | ARM_R_ALL, 2) & _twiggy,
                       reach=(1, 2, 4, 8), even=0)
_off_twig = ~((_twiggy & ~(HOOF_L_ALL | HOOF_R)) | STEM_BITS)

# ---------------------------------------------------------------- the face
# At rest the picture's face is not touched. What it can do besides is painted here, once: each
# eye half shut, shut, smiling or screwed up (the fur of the face carried on over the eye, and
# the lid's line drawn on that in the colour of the eye's own outline); its two brows, which are
# parts of their own so that they can lift and tip; and its mouth open in a few ways, each over
# the muzzle with the picture's smile taken out.
LASH = (72, 34, 26)
EYES = {  # the middle of each eye, half its width and height (to the outside of its dark ring), and which side its outer corner is on
    "l": dict(cx=317.5, cy=249.5, rx=23.5, ry=24.5, side=-1),
    "r": dict(cx=440.5, cy=227.5, rx=20.5, ry=23.0, side=1),
}


def _eye_shape(e, more_by=0.0):
    return poly(art.oval(e["cx"], e["cy"], e["rx"] + more_by, e["ry"] + more_by)) > 0.5


_eyes_wide = {k: _eye_shape(e, 4.0) for k, e in EYES.items()}
_both_eyes = _eyes_wide["l"] | _eyes_wide["r"]
# The face with no eyes in it.
_no_eyes = fill_from(_head, HEAD & SOLID & ~grown(_both_eyes, 3) & (LUM > 165) & ~(EAR_R | TUFT), _both_eyes, reach=(2, 4, 8, 16, 32),
                     even=5)


def _eye_point(e, s, v):
    """A point of an eye: s runs from -1 at its outer corner to 1 at its inner one, v from -1
    at its top to 1 at its bottom."""
    return (e["cx"] - e["side"] * s * e["rx"], e["cy"] + v * e["ry"])


def _lid(key, kind):
    """One eye in another state, as a part to lay over the head."""
    e = EYES[key]
    image = _no_eyes.copy()
    wide = _eyes_wide[key]
    box = (int(e["cx"] - 1.8 * e["rx"]), int(e["cy"] - 1.6 * e["ry"]), int(e["cx"] + 1.8 * e["rx"]), int(e["cy"] + 1.6 * e["ry"]))
    p = pa.Paint(box)
    steps = [i / 10 - 1 for i in range(21)]

    def arc(v_of_s, w, w_end=None, taper=0.3, reach=0.98):
        brush(p, [_eye_point(e, reach * s, v_of_s(s)) for s in steps], LASH, w, w_end, taper=taper, taper_end=taper, curved=False)

    mask = wide
    if kind == "closed":                  # asleep, or the middle of a blink: a curve that hangs down, with a lash at the corner
        arc(lambda s: 0.10 + 0.32 * (1 - s * s), 6.5, taper=0.3)
        brush(p, [_eye_point(e, -0.86, 0.20), _eye_point(e, -1.16, 0.34)], LASH, 4.0, 1.2, taper_end=0.6)
    elif kind == "happy":                 # a smile: a curve that arches up
        arc(lambda s: 0.30 - 0.56 * (1 - s * s) ** 0.9, 7.0, taper=0.3)
    elif kind == "squint":                # screwed up tight: > <
        brush(p, [_eye_point(e, -0.80, -0.48), _eye_point(e, 0.62, 0.06), _eye_point(e, -0.80, 0.56)], LASH, 6.5, taper=0.2,
              taper_end=0.2, curved=False)
    elif kind == "half":                  # the lid half way down: the top of the eye is covered
        def line(s):
            return -0.02 - 0.10 * (1 - s * s)
        arc(line, 6.0, taper=0.12, reach=1.0)
        above = poly([_eye_point(e, s, line(s) + 0.02) for s in (-1.6, *steps, 1.6)] + [_eye_point(e, 1.6, -1.8), _eye_point(e, -1.6, -1.8)])
        mask = wide & (above > 0.5)
        image = np.where(mask[..., None], image, _head)        # below the lid the eye is the picture's
    lay(image, p)
    return cut(image, soften(grown(wide, 3), 2), NECK, f"{kind}_{key}")


LIDS = {(kind, key): _lid(key, kind) for kind in ("half", "closed", "happy", "squint") for key in ("l", "r")}

# The brows: two little dark marks over the eyes.
BROWS = {"l": (304.0, 195.0), "r": (432.0, 173.5)}
_brow_masks = {}
for _k, (_x, _y) in BROWS.items():
    _zone = ((XS - _x) / 18.0) ** 2 + ((YS - _y) / 13.0) ** 2 < 1
    _brow_masks[_k] = grown(whole(flood(_zone & HEAD & (LUM < 175), [(_x, _y)])), 2)
_brows = _brow_masks["l"] | _brow_masks["r"]
_head = fill_from(_head, HEAD & SOLID & ~grown(_brows, 3) & (LUM > 175), inside(_brows), reach=(2, 4, 8, 16), even=3)
_no_eyes = np.where(inside(_brows)[..., None], _head, _no_eyes)
brow_l = cut(CLEAN, soften(_brow_masks["l"], 2), BROWS["l"], "brow_l")
brow_r = cut(CLEAN, soften(_brow_masks["r"], 2), BROWS["r"], "brow_r")
for _key, _part in LIDS.items():          # (the lids were cut before the brows came off the head: take them off the lids too)
    _x0, _y0 = int(_part.origin[0]), int(_part.origin[1])
    _a = np.asarray(_part.image, dtype=np.float32)
    _h, _w = _a.shape[:2]
    _b = inside(_brows)[_y0:_y0 + _h, _x0:_x0 + _w]
    _a[..., :3][_b] = _head[_y0:_y0 + _h, _x0:_x0 + _w][_b]
    LIDS[_key] = _part.with_image(Image.fromarray(np.clip(np.rint(_a), 0, 255).astype(np.uint8), "RGBA"))

# The mouth. The picture's is a small closed smile; the others are painted over the muzzle with
# that smile taken out: open a little ("o"), open wide ("open", for a shout or a fall), a big
# yawn ("yawn"), a happy open grin ("grin") and a small worried wobble ("wobble").
MOUTH = (393.0, 290.0)                    # the middle of the smile
SMILE_ZONE = [(368, 278), (380, 284), (393, 287), (406, 283), (418, 274), (420, 292), (408, 302), (393, 305), (378, 302), (366, 292)]
MOUTH_DARK, TONGUE, TONGUE_SHADE = (120, 46, 40), (238, 140, 128), (205, 100, 94)
_smile = poly(SMILE_ZONE) > 0.5
_no_mouth = fill_from(_head, HEAD & SOLID & ~grown(_smile, 3) & (LUM > 200) & (YS > 268) & (YS < 320), _smile, reach=(2, 4, 8, 16),
                      even=3)


def lay_canvas(image, cv):
    """Lays what was drawn on a chibi_art.Canvas (of density 1, in the picture's units) over the
    RGB array `image`, in place."""
    layer = cv.picture().astype(np.float32)
    x0, y0 = int(round(cv.left)), int(round(cv.top))
    h, w = layer.shape[:2]
    a = layer[..., 3:4] / 255.0
    image[y0:y0 + h, x0:x0 + w] = image[y0:y0 + h, x0:x0 + w] * (1 - a) + layer[..., :3] * a


def _mouth(kind):
    """The mouth in another shape, as a part to lay over the head."""
    image = _no_mouth.copy()
    x, y = MOUTH
    cv = art.Canvas(x - 40, y - 30, 80, 70, 1.0)
    if kind == "wobble":                  # worried: a small wavy line
        cv.brush([(x - 13, y + 2), (x - 6.5, y - 2), (x, y + 2), (x + 6.5, y - 2), (x + 13, y + 2)], LASH, 4.0, taper=0.15)
    else:
        rx, ry, dy = {"o": (7.0, 6.5, 1.0), "open": (12.5, 13.5, 4.0), "yawn": (12.0, 16.5, 6.0), "grin": (15.0, 10.0, 0.0)}[kind]
        if kind == "grin":                # a D on its back: nearly flat along the top, round below
            top = y - 5.0
            outer = [(x - rx + 2 * rx * i / 16, top - 1.5 * math.sin(math.pi * i / 16)) for i in range(17)] + \
                    [(x + rx * math.cos(t), top + 2 * ry * math.sin(t)) for t in np.linspace(0.15, math.pi - 0.15, 20)]
        else:
            outer = art.oval(x, y + dy, rx, ry)
        cx = sum(q[0] for q in outer) / len(outer)
        cy = sum(q[1] for q in outer) / len(outer)
        inner = [(cx + (qx - cx) * 0.66, cy + (qy - cy) * 0.66) for qx, qy in outer]
        o, i = cv.mask(spline(outer, n=4)), cv.mask(spline(inner, n=4))
        cv.paint(o, LASH)
        cv.paint(i, MOUTH_DARK)
        bottom = max(q[1] for q in inner)
        tongue = art.oval(cx + 0.5, bottom - 0.10 * ry, 0.62 * rx, 0.42 * ry)
        cv.paint(i & cv.mask(tongue), TONGUE)
        cv.paint(i & cv.mask(art.oval(cx + 0.5, bottom - 0.42 * ry, 0.08 * rx + 0.6, 0.22 * ry)), TONGUE_SHADE, 0.6)
    lay_canvas(image, cv)
    where = grown(_smile, 12) & (poly(art.oval(x, y + 6, 32, 30)) > 0.5)
    return cut(image, soften(where, 3) * HEAD, NECK, f"mouth_{kind}")


MOUTHS = {kind: _mouth(kind) for kind in ("o", "open", "yawn", "grin", "wobble")}

# ---------------------------------------------------------------- the parts
head = cut(_head, np.where(HEAD & _under_top & ~TOP_RIM, 1.0, edge(HEAD_ALL)), NECK, "head")
tuft = cut(CLEAN, edge(TUFT), TUFT_ROOT, "tuft")
ear_l = cut(_ears, np.where(EAR_L & _under_top & ~TOP_RIM, 1.0, edge(EAR_L_ALL)), EAR_L_ROOT, "ear_l")
ear_r = cut(_ears, edge(EAR_R_ALL), EAR_R_ROOT, "ear_r")
tail = cut(_tail, edge(TAIL_ALL), TAIL_ROOT, "tail")
torso = cut(_torso, np.where(_firm, 1.0, edge(TORSO_ALL)), BODY_BASE, "torso")
torso_up = cut(_torso_up, np.where(_firm & TORSO_UP_ALL, 1.0, edge(TORSO_UP_ALL)), BODY_BASE, "torso_up")
# (Where a leg runs into the body it fades in over JOINT units; its soft outside edge does not.)
arm_l = cut(_arms, edge(ARM_L_ALL) * np.where(SOLID, ARM_L_FADE, 1.0), SHOULDER_L, "arm_l")
arm_r = cut(_arms, np.where(KNEE_END, 1.0, edge(ARM_R_ALL)), SHOULDER_R, "arm_r")
hoof_l = cut(CLEAN, np.where(HOOF_L & _front & ~HOOF_RIM, 1.0, edge(HOOF_L_ALL)), SHOULDER_L, "hoof_l")
hoof_r = cut(CLEAN, np.where(HOOF_R & _front & ~HOOF_RIM, 1.0, edge(HOOF_R)), SHOULDER_R, "hoof_r")
twig = cut(_twig, np.where(KNEE_TWIG | (TWIG & _front), 1.0, edge(TWIG_ALL)), GRIP, "twig")
# With the twig out of her hooves (she puts it away to fish), her front legs and hooves have no bit
# of its stem, and the twig is on its own, its stem whole.
arm_l_bare = cut(_arms_bare, edge(ARM_L_ALL & ~STEM_BITS) * np.where(SOLID, ARM_L_FADE, 1.0), SHOULDER_L, "arm_l_bare")
arm_r_bare = cut(_arms_bare, np.where(KNEE_END, 1.0, edge(ARM_R_ALL & ~STEM_BITS)), SHOULDER_R, "arm_r_bare")
hoof_l_bare = cut(CLEAN, np.where(HOOF_L & _front & ~HOOF_RIM & ~STEM_BITS, 1.0, edge(HOOF_L_ALL & ~STEM_BITS)) * _off_twig, SHOULDER_L,
                  "hoof_l_bare")
hoof_r_bare = cut(CLEAN, np.where(HOOF_R & _front & ~HOOF_RIM & ~STEM_BITS, 1.0, edge(HOOF_R & ~STEM_BITS)) * _off_twig, SHOULDER_R,
                  "hoof_r_bare")
twig_loose = cut(_loose, LOOSE, GRIP, "twig_loose")
# The bare hooves carry the belly's cream round them, and the little shadow they cast on it, past
# their dark outlines, and the bare left front leg carries the belly's cream along its top: resting
# on her belly that is the belly itself. Lifted high (as she flicks the twig away), it would be a
# pale rim over her chest, so it fades out then (`off_belly`). These are where it may be; how much
# of each pixel goes is how pale it is, so none of the dark outlines goes.
# (The middle of the line along the top of her left front leg, read off the picture.)
ARM_L_TOP = [(304.0, 461.0), (316.0, 471.0), (328.0, 480.0), (340.0, 487.0), (352.0, 493.0), (364.0, 499.0), (376.0, 505.0)]


def _hoof_itself(at):
    """A front hoof: what lies inside its dark outline, with the outline."""
    return whole(flood(grown(oval_mask(at), 3) & (LUM < 160), [at[:2]]))


BELLY_RIMS = {
    "hoof_l_bare": grown(HOOF_L_ALL, 1) & ~_hoof_itself(HOOF_L_AT),
    "hoof_r_bare": grown(HOOF_R, 1) & ~_hoof_itself(HOOF_R_AT),
    "arm_l_bare": grown(ARM_L_ALL, 1) & (poly(beside(ARM_L_TOP, 1.0) + [(384.0, 430.0), (296.0, 430.0)]) > 0.5),
}
_rimless = {}


def rimless(part, k):
    """A bare front leg or hoof with the belly's rim along its edge (BELLY_RIMS) faded out by `k`,
    0 to 1 (in eighths)."""
    k = round(clamp(k) * 8) / 8
    if k <= 0 or part.name not in BELLY_RIMS:
        return part
    if (part.name, k) not in _rimless:
        a = np.asarray(part.image, dtype=np.float32).copy()
        x0, y0 = int(part.origin[0]), int(part.origin[1])
        h, w = a.shape[:2]
        pale = np.clip((0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2] - 120.0) / 80.0, 0.0, 1.0)
        a[..., 3] *= 1.0 - k * BELLY_RIMS[part.name][y0:y0 + h, x0:x0 + w] * pale
        _rimless[(part.name, k)] = part.with_image(Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), "RGBA"))
    return _rimless[(part.name, k)]


leg_near = cut(CLEAN, edge(LEG_NEAR_ALL) * np.where(SOLID, LEG_NEAR_FADE, 1.0), HIP_NEAR, "leg_near")
# When the legs she sits on swing far (being carried, falling), the near one fades in over the
# body without it, which has the haunch's spots whole: so where it fades in, it has plain fur,
# not its part of those spots (they would turn with the leg, and smear across the haunch's).
_root_spots = grown(LEG_NEAR & SOLID & (LEG_NEAR_FADE < 1.0) & (LUM > 105) & (LUM < 172) & (YS > 562) & (YS < 645), 1)
_plain = fill_from(CLEAN, LEG_NEAR & SOLID & (LUM >= 172) & (YS > 556) & (YS < 645) & (XS < 310) & ~_root_spots,
                   _root_spots & LEG_NEAR & SOLID & (LEG_NEAR_FADE < 1.0), reach=(2, 4, 8, 16, 32), even=3)
leg_near_loose = cut(_plain, edge(LEG_NEAR_ALL) * np.where(SOLID, LEG_NEAR_FADE, 1.0), HIP_NEAR, "leg_near_loose")
leg_far = cut(_legs, edge(LEG_FAR_ALL), HIP_FAR, "leg_far")

# The legs she stands on, which the picture (where she sits on them) does not show: painted in
# the picture's colours, with its line. Each is drawn from its hip (0, 0) down to its sole.
LEG_YELLOW, LEG_SHADE, LEG_LIGHT = (240, 190, 98), (214, 150, 72), (252, 214, 124)
HOOF_COLOUR, HOOF_LIGHT, HOOF_DARK = (143, 96, 72), (178, 130, 98), (112, 70, 52)
RISE = 96.0                               # how far her body comes up when she stands
STAND_SWITCH = 0.1                        # how far up she is when her legs change over
LEG_LENGTH = FEET[1] - 620.0 + RISE       # from a hip, inside the body, down to the sole (its line reaches 5 further)
HIP_STAND_NEAR = (300.0, 612.5)           # where each leg she stands on comes out of the body: so that the line
HIP_STAND_FAR = (382.0, 613.0)            # round each sole is on the floor, as low as she is when she sits


def risen(stand):
    """How far her body is up (units) when she is `stand` of the way up on her legs. Until her
    legs change over it stays on the floor, so that she never hangs in the air on the legs she
    sits on; then the legs she stands on come out bent under her, and straighten."""
    return RISE * stand if stand >= STAND_SWITCH else 0.0


def painted(left, top, width, height, draw, pivot=(0.0, 0.0), name=""):
    """Something painted on a chibi_art.Canvas, in units, as a part (it turns about `pivot`)."""
    cv = art.Canvas(left, top, width, height, 1.0)
    draw(cv)
    return pa.Part(Image.fromarray(cv.picture(), "RGBA"), (left, top), pivot, name)


def _standing_leg(cv):
    """A leg from the hip down: yellow, a spot on it, shaded at the back, and a brown hoof with
    its toe to the front (to the right)."""
    length = LEG_LENGTH
    ankle = length - 36.0
    leg = spline([(-27, -40), (-27, 0), (-24, ankle * 0.55), (-21, ankle), (21, ankle), (22, ankle * 0.55), (26, 0), (26, -40)], n=6)
    m = cv.mask(leg)
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, LEG_YELLOW)
    cv.gradient(m, LEG_SHADE, LEG_YELLOW, (-24, 0), (-4, 0), alpha=0.9)
    cv.gradient(m, LEG_YELLOW, LEG_LIGHT, (6, 0), (22, 0), alpha=0.6)
    cv.within(m, spline([(-4, 34), (12, 30), (18, 44), (10, 58), (-6, 56), (-10, 44)], n=5), SPOT_COLOUR, alpha=0.75)
    cv.within(m, spline([(-24, 70), (-12, 72), (-10, 86), (-22, 92)], n=5), SPOT_COLOUR, alpha=0.6)
    hoof = spline([(-24, ankle - 2), (24, ankle - 4), (30, length - 14), (28, length), (-25, length), (-26, length - 14)], n=6)
    h = cv.mask(hoof)
    cv.paint(h.grown(cv.units(5.0)), LINE)
    cv.paint(h, HOOF_COLOUR)
    cv.gradient(h, HOOF_LIGHT, HOOF_COLOUR, (0, ankle), (0, ankle + 16), alpha=0.9)
    cv.within(h, [(-26, length - 9), (32, length - 9), (32, length + 2), (-26, length + 2)], HOOF_DARK, alpha=0.5)
    cv.stroke([(-23, ankle - 2), (23, ankle - 4)], LINE, 4.5)


stand_leg_near = painted(-40.0, -46.0, 82.0, LEG_LENGTH + 56.0, _standing_leg, name="stand_leg_near")
stand_leg_far = stand_leg_near.tinted(multiply=(0.84, 0.78, 0.80))

# ---------------------------------------------------------------- soft parts: the ears, the forelock, the tail
_warped = {}


def flopped(part, root, angle, near, far, cells=14):
    """A part bent over about `root`: turned `angle` degrees (clockwise) at `far` units from
    the root and beyond, not at all within `near`, and smoothly more in between. So an ear
    flops from its tip, a tail swishes, and where they join the head or the body nothing moves."""
    if abs(angle) < 0.05:
        return part
    key = (part.name, round(angle * 4))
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


# ---------------------------------------------------------------- the long neck
# The neck bends and stretches: the body is pulled out of shape above NECK_BASE (its middle line
# curving over by `bend` units at the top of the neck, and the neck growing `stretch` units
# longer), and everything above the top of the neck (the head, and the body behind it) goes with
# that top, turned as the neck is there.
NECK_BASE = 480.0                         # below this the body does not bend
NECK_SPAN = NECK_BASE - NECK[1]


def neck_at(t, bend, stretch):
    """The middle of the neck `t` of the way up (0 at its base, 1 at its top): (x, y), and how far
    it is turned there (degrees, clockwise)."""
    x = NECK[0] + bend * t ** 1.5
    y = NECK_BASE - (NECK_SPAN + stretch) * t
    return x, y, math.degrees(math.atan2(1.5 * bend * math.sqrt(max(t, 0.0)), NECK_SPAN + stretch))


def neck_matrix(bend, stretch):
    """Where the top of the neck takes what sits on it."""
    x, y, a = neck_at(1.0, bend, stretch)
    return pa.move(x - NECK[0], y - NECK[1]) @ pa.turn(a, NECK)


def _neck_forward(x, y, bend, stretch):
    t = (NECK_BASE - y) / NECK_SPAN
    if t <= 0:
        return x, y
    if t >= 1:
        return pa.apply(neck_matrix(bend, stretch), (x, y))
    cx, cy, a = neck_at(t, bend, stretch)
    r = math.radians(a)
    return cx + (x - NECK[0]) * math.cos(r), cy + (x - NECK[0]) * math.sin(r)


def necked(part, bend, stretch):
    """The body with its neck bent over and stretched (see neck_at)."""
    if abs(bend) < 0.5 and abs(stretch) < 0.5:
        return part
    key = (part.name, "neck", round(bend), round(stretch))
    if key not in _warped:
        b, s_ = key[2], key[3]

        def source(x, y):
            px, py = x, y
            for _ in range(6):                # (the way back, found by stepping towards it)
                fx, fy = _neck_forward(px, py, b, s_)
                px, py = px - (fx - x), py - (fy - y)
            return px, py

        _warped[key] = part.warped(source, pad=int(abs(b) + abs(s_) + 40), cells=12)
    return _warped[key]


# ---------------------------------------------------------------- one frame
VIEW = (-760.0, -1120.0, 1500.0, 1200.0)  # left, top, width, height of the scene, in units from the feet
DENSITY = 0.38                            # saved pixels per unit: the picture is about two and a half times the size of a frame

BASE = dict(
    x=0.0, y=0.0,                         # where she is, from her usual place (units; up is negative)
    lean=0.0, pivot=None,                 # the whole of her turned (degrees, clockwise), about her feet or about `pivot`
    squash=0.0,                           # squashed down and out, about the floor (0.1: a tenth shorter)
    width=1.0,                            # her width: a card turn squeezes this through 0 (-1: turned round)
    breath=0.0,                           # the body swollen with a breath, 0 to 1
    stand=0.0,                            # 0 sitting, as in the picture; 1 up on her hind legs
    sink=0.0,                             # up on her legs: her body lowered this far, her knees giving
    fold=0.0,                             # 1: sitting with her hind legs folded under her
    loose=0.0,                            # 1: the hind legs she sits on swing far (the body without them is drawn behind them)
    bend=0.0, stretch=0.0,                # the neck bent over at the top (units, to the right) and made longer
    head=0.0, nod=0.0, head_x=0.0,        # the head tipped about the top of the neck (degrees), sunk (units) and moved across
    ear_l=0.0, ear_r=0.0,                 # each ear flopped down (degrees at its tip; negative: pricked up)
    tuft=0.0,                             # the forelock swept over (degrees, clockwise)
    tail=0.0, curl=0.0,                   # the tail turned about its root (degrees, clockwise) and swished further at its tip
    hands=(0.0, 0.0, 0.0),                # both front hooves moved (across, down) and the twig turned (degrees)
    hoof_l=(0.0, 0.0), hoof_r=(0.0, 0.0),  # each front hoof moved on its own (the twig goes with the two of them)
    leg_near=(0.0, 0.0, 0.0), leg_far=(0.0, 0.0, 0.0),  # each hind leg she sits on: moved (across, down) and turned about its hip
    step_near=(0.0, 0.0), step_far=(0.0, 0.0),           # each leg she stands on: its hoof carried across and lifted
    eyes="open",                          # or "half", "closed", "happy", "squint"; or a pair (left, right)
    brow_l=(0.0, 0.0, 0.0), brow_r=(0.0, 0.0, 0.0),  # each brow moved (across, down) and turned
    mouth="smile",                        # the picture's smile; or "o", "open", "yawn", "grin", "wobble"
    twig=1.0,                             # 0: no twig in her hooves
    twig_at=None,                         # with twig 0: the twig on its own all the same, where this matrix from her head puts it (see fish_stow)
    off_belly=0.0,                        # with twig 0: 1 when her front hooves are lifted high off her belly (see BELLY_RIMS)
    twig_front=0.0,                       # 1: the twig and her hooves drawn in front of her face (she holds it up to her mouth)
    still=0.0,                            # 1: nothing stirs on its springs (so that a clip can come round to the picture itself)
    behind=(), before=(),                 # other things to draw, behind her and in front (see things())
)


def _arm(shoulder, hoof, dx, dy):
    """A front leg swung about its shoulder so that its hoof goes (dx, dy): turned, and drawn
    out or drawn in along its length (not across it)."""
    vx, vy = hoof[0] - shoulder[0], hoof[1] - shoulder[1]
    wx, wy = vx + dx, vy + dy
    a = math.degrees(math.atan2(wy, wx) - math.atan2(vy, vx))
    k = math.hypot(wx, wy) / math.hypot(vx, vy)
    n = math.hypot(vx, vy)
    ux, uy = vx / n, vy / n
    along = np.array([[1 + (k - 1) * ux * ux, (k - 1) * ux * uy, 0.0], [(k - 1) * ux * uy, 1 + (k - 1) * uy * uy, 0.0], [0, 0, 1.0]])
    return pa.turn(a, shoulder) @ pa.move(*shoulder) @ along @ pa.move(-shoulder[0], -shoulder[1])


def rig(pose):
    """Where a pose puts each part: a matrix for the floor ("stand"), the whole figure ("root"),
    the body ("chest"), the head ("neck"), and so on."""
    p = {**BASE, **pose}
    q = p["squash"]
    pivot = FEET if p["pivot"] is None else p["pivot"]
    # (Edge on in a card turn she keeps a sliver of her width: pa.Scene cannot draw a part of no width.)
    width = p["width"] if abs(p["width"]) > 0.03 else math.copysign(0.03, p["width"])
    stand = pa.move(p["x"], p["y"]) @ pa.scale(width, 1.0, about=FEET)
    root = stand @ pa.turn(p["lean"], pivot) @ pa.scale(1 + 0.6 * q, 1 - q, about=FEET)
    body = root @ pa.move(0.0, -risen(p["stand"]) + p["sink"])
    chest = body @ pa.scale(1 + 0.012 * p["breath"], 1 + 0.010 * p["breath"], about=BODY_BASE)
    top = chest @ neck_matrix(p["bend"], p["stretch"] + 3.0 * p["breath"])
    neck = top @ pa.move(p["head_x"], p["nod"]) @ pa.turn(p["head"], NECK)
    hx, hy, turn_ = p["hands"]
    (lx, ly), (rx, ry) = p["hoof_l"], p["hoof_r"]
    arm_l_m = chest @ _arm(SHOULDER_L, HOOF_L_AT, hx + lx, hy + ly)
    arm_r_m = chest @ _arm(SHOULDER_R, HOOF_R_AT, hx + rx, hy + ry)
    twig_m = chest @ pa.move(hx + (lx + rx) / 2, hy + (ly + ry) / 2) @ pa.turn(turn_, GRIP)

    def limb(key, about):
        dx, dy, a = p[key]
        return body @ pa.move(dx, dy) @ pa.turn(a, about)

    def standing(key, hip):
        # The hoof goes `reach` across, the leg leaning from its hip. When her body sinks, or is not
        # yet all the way up, or the hoof is lifted, the leg slides up into her body by as much (its
        # top is hidden there), so that the hoof keeps its shape.
        reach, lift = p[key]
        bent = lift + p["sink"] + RISE - risen(p["stand"])
        return body @ pa.move(*hip) @ pa.shear(reach / max(LEG_LENGTH - bent, 20.0)) @ pa.move(0.0, -bent)

    return dict(
        stand=stand, root=root, body=body, chest=chest, top=top, neck=neck,
        tail=body @ pa.turn(p["tail"], TAIL_ROOT),
        arm_l=arm_l_m, arm_r=arm_r_m, twig=twig_m,
        leg_near=limb("leg_near", HIP_NEAR), leg_far=limb("leg_far", HIP_FAR),
        step_near=standing("step_near", HIP_STAND_NEAR), step_far=standing("step_far", HIP_STAND_FAR),
    )


def things(items, m):
    """The other things of a pose, ready to draw: each is (part, matrix, how solid), or a
    function that is given the pose's matrices (see rig()) and returns a list of those, for
    things that are held or that sit on Twiga."""
    for item in items:
        for part, matrix, alpha in (item(m) if callable(item) else [item]):
            # (Nothing that has shrunk or faded to nothing: pa.Scene cannot draw a part of no size.)
            if alpha > 0.004 and abs(matrix[0, 0] * matrix[1, 1] - matrix[0, 1] * matrix[1, 0]) > 1e-6:
                yield part, matrix, min(alpha, 1.0)


def render(pose, density=DENSITY):
    """One frame: Twiga in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    m = rig(p)
    scene = pa.Scene(VIEW, density, FEET, smooth=1 if density >= 1 else 2)
    for part, matrix, alpha in things(p["behind"], m):
        scene.draw(part, matrix, alpha)
    # As she starts to get up, the legs she sits on give way to the legs she stands on (bent
    # under her at first, and straightening as she rises; see risen()): from one frame to the
    # next, as a cartoon does it, with nothing see-through in between.
    standing = 1.0 if p["stand"] >= STAND_SWITCH else 0.0
    sitting = (1.0 - standing) * (1.0 - p["fold"])
    up = standing > 0 or p["fold"] > 0.5 or p["loose"] > 0.5
    scene.draw(flopped(tail, TAIL_ROOT, p["curl"], 12.0, 125.0), m["tail"])
    if standing > 0:
        scene.draw(stand_leg_far, m["step_far"], standing)
        scene.draw(stand_leg_near, m["step_near"], standing)
    if sitting > 0 or p["fold"] > 0:
        scene.draw(leg_far, m["leg_far"], max(sitting, p["fold"]))
    scene.draw(necked(torso_up if up else torso, p["bend"], p["stretch"] + 3.0 * p["breath"]), m["chest"])
    if sitting > 0:
        scene.draw(leg_near_loose if p["loose"] > 0.5 else leg_near, m["leg_near"], sitting)
    bare = p["twig"] <= 0                 # (no twig in her hooves: no bit of its stem on them either)
    scene.draw(rimless(arm_l_bare, p["off_belly"]) if bare else arm_l, m["arm_l"])
    scene.draw(arm_r_bare if bare else arm_r, m["arm_r"])
    front = p["twig_front"] > 0.5

    def held():
        if p["twig"] > 0:
            scene.draw(twig, m["twig"], p["twig"])
        elif p["twig_at"] is not None:    # (the twig on its own, as she puts it away: see fish_stow)
            scene.draw(twig_loose, m["neck"] @ p["twig_at"])
        scene.draw(rimless(hoof_l_bare, p["off_belly"]) if bare else hoof_l, m["arm_l"])
        scene.draw(rimless(hoof_r_bare, p["off_belly"]) if bare else hoof_r, m["arm_r"])
    if not front:
        held()
    # (The ears bend over in their outer part; where they come out from behind the head they stay put.)
    scene.draw(flopped(ear_l, EAR_L_ROOT, -p["ear_l"], 28.0, 115.0), m["neck"])
    scene.draw(flopped(ear_r, EAR_R_ROOT, p["ear_r"], 22.0, 80.0), m["neck"])
    scene.draw(head, m["neck"])
    eyes = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    for key, kind in zip(("l", "r"), eyes):
        if kind != "open":
            scene.draw(LIDS[(kind, key)], m["neck"])
    for key, part in (("l", brow_l), ("r", brow_r)):
        dx, dy, a = p["brow_" + key]
        scene.draw(part, m["neck"] @ pa.move(dx, dy) @ pa.turn(a, BROWS[key]))
    if p["mouth"] != "smile":
        scene.draw(MOUTHS[p["mouth"]], m["neck"])
    if front:                             # (the twig held up to her mouth, in front of her face)
        held()
    scene.draw(flopped(tuft, TUFT_ROOT, p["tuft"], 10.0, 70.0, cells=10), m["neck"])
    for part, matrix, alpha in things(p["before"], m):
        scene.draw(part, matrix, alpha)
    return scene.picture()


# ---------------------------------------------------------------- the things in her clips
# Painted from shapes with chibi_art's Canvas, in the picture's colours and with its dark line,
# each once, as a part with its middle at (0, 0); a clip puts one down with a matrix.
LEAF, LEAF_LIGHT, LEAF_VEIN = (164, 172, 104), (196, 200, 128), (118, 128, 70)
HEART, HEART_SHADE, HEART_LIGHT = (240, 150, 128), (206, 104, 96), (255, 222, 210)
DUST, DUST_SHADE, DUST_LINE = (250, 238, 210), (226, 206, 168), (160, 124, 92)
GOLD = (255, 226, 130)


def prop(half_width, half_height, draw, name):
    """Something painted on a Canvas that reaches `half_width` and `half_height` units each way
    from its middle, as a part."""
    return painted(-half_width, -half_height, 2 * half_width, 2 * half_height, draw, name=name)


def _leaf(cv):
    """One leaf off the twig: pointed, with its middle vein and a short stalk."""
    shape = spline([(0, -42), (14, -24), (17, -2), (10, 20), (0, 30), (-10, 20), (-17, -2), (-14, -24)], n=6)
    m = cv.mask(shape)
    cv.paint(m.grown(cv.units(4.0)), STEM_LINE)
    cv.paint(m, LEAF)
    cv.soft(m, spline([(-3, -36), (8, -20), (10, 0), (4, 16), (2, -10)], n=4), LEAF_LIGHT, blur=3, alpha=0.9)
    cv.stroke(spline([(0, 36), (0, 18), (1, -4), (0, -30)], closed=False, n=4), LEAF_VEIN, 2.6)
    cv.stroke([(0, 30), (-1, 42)], STEM_LINE, 4.5)


def _heart(cv):
    pts = [(0, 40), (-27, 13), (-37, -5), (-30, -24), (-14, -28), (0, -16), (14, -28), (30, -24), (37, -5), (27, 13)]
    m = cv.mask(spline(pts, n=6))
    cv.paint(m.grown(cv.units(4.0)), LINE)
    cv.paint(m, HEART)
    cv.shade(m, HEART_SHADE, depth=8, soft=2)
    cv.soft(m, art.oval(-16, -12, 9, 5, -30), HEART_LIGHT, blur=1.2, alpha=0.95)


leaf = prop(30, 52, _leaf, "leaf")
heart = prop(46, 48, _heart, "heart")
note = prop(50, 60, lambda cv: art.note(cv, -6, 22, 52, LEAF, STEM_LINE), "note")
star = prop(40, 40, lambda cv: art.sparkle(cv, 0, 0, 34, (255, 246, 210), LINE), "star")
puffs = [prop(80, 74, lambda cv, k=k: art.puff(cv, 0, 0, 56, DUST, DUST_LINE, seed=k, shade=DUST_SHADE), f"puff{k}") for k in range(3)]


def put(part, x, y, turn=0.0, size=1.0, alpha=1.0, wide=None):
    """A thing put down with its middle at (x, y), turned and sized: an entry for a pose's
    `behind` or `before`."""
    return (part, pa.move(x, y) @ pa.turn(turn) @ pa.scale(size if wide is None else wide, size), alpha)


def cloud(part, x, y, size, life, strength=1.0):
    """A puff of dust at a moment of its short life (0 to 1): it swells quickly and then thins
    away."""
    swell = smooth(life, 0.0, 0.25) * (1 - 0.4 * smooth(life, 0.3, 1.0))
    return put(part, x, y, 0.0, size * swell, strength * (1 - smooth(life, 0.45, 1.0)))


def fluttering(t, start, x0, y0, drift, fall, spin, life, seed):
    """A leaf let go of at `start` from (x0, y0): it drifts `drift` units across and falls `fall`
    units over `life` seconds, rocking from side to side as leaves do, and fades at the end."""
    u = (t - start) / life
    if not 0 <= u < 1:
        return None
    sway = math.sin(2 * math.pi * (1.6 * u + rnd(seed)))
    x = x0 + drift * u + 34 * sway
    y = y0 + fall * u * (0.7 + 0.3 * u)
    return put(leaf, x, y, spin * u + 40 * sway, 0.9, smooth(u, 0.0, 0.08) * (1 - smooth(u, 0.75, 1.0)))


# ---------------------------------------------------------------- moving her about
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


def chew(t, start, rate_=4.0):
    """The mouth munching: shut and a little open in turn."""
    return "o" if math.sin(2 * math.pi * rate_ * (t - start)) > 0.2 else "smile"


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
    """Follow-through, on springs: the ears flop out as Twiga goes up and fly up as she comes
    down, and trail when her head tips and when she runs; the forelock does the same, quicker;
    the tail swishes after her; and the head sinks and bobs when she lands. A pose's own values
    for these are added to what the springs give."""
    full = [{**BASE, **p} for p in poses]
    side = [math.copysign(1.0, p["width"]) for p in full]
    lift = [p["y"] - risen(p["stand"]) + p["sink"] for p in full]
    vx = [v * s for v, s in zip(rate([p["x"] for p in full], fps, loops), side)]     # (as she feels it: turned round, the other way)
    vy = rate([v + 0.5 * p["nod"] - 0.5 * p["stretch"] for v, p in zip(lift, full)], fps, loops)
    ay = rate(rate(lift, fps, loops), fps, loops)
    tip = rate([p["head"] + p["lean"] + 0.5 * p["bend"] for p in full], fps, loops)  # degrees a second
    out = [dict(p) for p in poses]
    back = [clamp(-0.014 * v, -12, 12) for v in vx]                                  # her nose is to the right: running, things trail to the left
    ears = {k: art.settle([clamp(-0.024 * v, -12, 24) + s * 0.07 * w + b for v, w, b in zip(vy, tip, back)], fps, hz, 0.28, loops)
            for k, s, hz in (("ear_l", -1.0, 3.2), ("ear_r", 1.0, 3.6))}
    lick = art.settle([clamp(0.02 * v - 0.09 * w + 1.2 * b, -18, 18) for v, w, b in zip(vy, tip, back)], fps, 4.4, 0.26, loops)
    curl = art.settle([clamp(0.03 * v + 1.4 * b, -24, 24) for v, b in zip(vy, back)], fps, 2.2, 0.3, loops)
    sink = art.settle([clamp(-v / 420.0, -30, 60) for v in ay], fps, 3.3, 0.42, loops)   # a weight on a spring, shaken by the body
    for i, (o, p) in enumerate(zip(out, full)):
        k = 1.0 - p["still"]     # 0 where the clip says nothing may stir (so that it comes round to the picture itself)
        o["ear_l"] = p["ear_l"] + k * ears["ear_l"][i]
        o["ear_r"] = p["ear_r"] + k * ears["ear_r"][i]
        o["tuft"] = p["tuft"] + k * lick[i]
        o["curl"] = p["curl"] + k * curl[i]
        o["nod"] = p["nod"] + k * clamp(sink[i], -6, 14)
    # The eyes never jump between open and shut: a frame with the lids half way comes between.
    shut = ("closed", "happy", "squint")
    eyes = [p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"]) for p in full]
    for i, o in enumerate(out):
        if i == 0 and not loops:
            continue
        o["eyes"] = tuple("half" if (was == "open" and now in shut) or (was in shut and now == "open") else now
                          for was, now in zip(eyes[i - 1], eyes[i]))
    return out


def swish(t, beats_a_second, size=1.0, lag=0.9):
    """The tail swishing: (turned at its root, swished further at its tip), the tip a little behind."""
    w = 2 * math.pi * beats_a_second * t
    return 5.0 * size * math.sin(w), 12.0 * size * math.sin(w - lag)


def idle(t):
    """Sitting as in the picture: she breathes, blinks and swishes her tail; flicks an ear; tips
    her head to look at her twig and sniffs a leaf; wriggles a hoof; and looks about the other
    way. (The clip comes round to the picture itself.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    calm = smooth(t, 0.0, 0.5) * (1 - smooth(t, 7.5, 8.0))        # nothing moves at the very start and end
    tail, curl = swish(t, 0.5, 0.8 * calm)
    p = dict(breath=breath, tail=tail, curl=curl, still=1.0 - smooth(t, 0.0, 0.4) * (1 - smooth(t, 7.6, 8.0)))
    p["ear_r"] = 12.0 * bump(t, 1.5, 0.08, 0.08, 0.18) - 5.0 * bump(t, 1.75, 0.08, 0.05, 0.2)       # a flick of an ear
    look = bump(t, 2.4, 0.4, 1.2, 0.45)                           # she looks down at her twig, and sniffs a leaf
    p["head"] = 9.0 * look
    p["bend"] = 10.0 * look
    p["hands"] = (4.0 * look, -14.0 * look, -6.0 * look)
    sniff = bump(t, 3.0, 0.06, 0.05, 0.1) + bump(t, 3.3, 0.06, 0.05, 0.1)
    p["nod"] = 3.0 * sniff
    p["brow_l"], p["brow_r"] = (0.0, -3.0 * look, 0.0), (0.0, -3.0 * look, 0.0)
    if 3.15 <= t < 3.75:
        p["eyes"] = "happy"
    p["leg_near"] = (0.0, 0.0, -7.0 * bump(t, 4.6, 0.15, 0.1, 0.2) - 5.0 * bump(t, 5.0, 0.12, 0.05, 0.2))   # a wriggle of a hoof
    p["leg_far"] = (0.0, 0.0, -6.0 * bump(t, 4.8, 0.15, 0.1, 0.2))
    about = bump(t, 5.5, 0.4, 0.9, 0.45)                          # and a look about the other way, an ear cocked
    p["head"] += -7.0 * about
    p["bend"] += -6.0 * about
    p["lean"] = -1.0 * about
    p["ear_l"] = -9.0 * bump(t, 5.9, 0.1, 0.2, 0.25)
    p["tuft"] = 0.0
    e = blink(t, (1.0, 4.3, 7.0))
    if e:
        p["eyes"] = e
    return p


# The app moves a walking buddy 0.55 of its height every second, and its height is that of the
# idle clip's frames: about 655 units, so 360 units a second. A hoof on the floor has to go
# back under her exactly that fast, or it would seem to slip. (main() says so if this is out.)
WALK_SPEED = 360.0                        # units a second
WALK_PERIOD = 0.48                        # seconds for a step with each leg


def step(phase, reach, lift):
    """Where a hoof is in a step, for a walk to the right: (across, how far off the floor). The
    first half on the floor, carried back as Twiga goes forward; then lifted and brought on."""
    phase %= 1.0
    if phase < 0.5:
        return reach * (1 - 4 * phase), 0.0
    v = (phase - 0.5) * 2
    return reach * (2 * smooth(v, 0, 1) - 1), lift * math.sin(math.pi * v)


def walk(t):
    """A toddle to the right (the app turns her round for the other way), up on her hind legs
    with her twig held to her chest: each hoof is still on the floor while it carries her over
    it, her body bobs and rocks a little, and her tail swings."""
    u = t / WALK_PERIOD
    w = 2 * math.pi * u
    reach = WALK_SPEED * WALK_PERIOD / 4
    (nx, nl), (fx, fl) = step(u, reach, 30.0), step(u + 0.5, reach, 30.0)
    return dict(stand=1.0, sink=7.0 * (0.5 + 0.5 * math.cos(2 * w)), lean=1.5 * math.sin(w), head=-2.0 * math.sin(w + 0.6),
                bend=3.0 * math.sin(w), step_near=(nx, nl), step_far=(fx, fl), tail=6.0 * math.sin(w), curl=6.0 * math.sin(w - 1.0),
                hands=(2.0 * math.sin(w), 3.0 * math.cos(2 * w), 4.0 * math.sin(w)))


# Sitting with her legs folded under her: the far hind leg is tucked in, only its hoof showing, and
# she sits that much lower (on the floor, as low as she sits in the picture).
FOLDED = dict(fold=1.0, leg_far=(-34.0, 4.0, -4.0), y=8.0)


def resting(t):
    """Resting, her legs folded under her as giraffes do: she bends her neck down to the twig she
    holds up to her mouth and nibbles at its top leaf, munching happily; looks about, yawns hugely,
    and blinks."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0)
    tail, curl = swish(t, 0.5, 0.6)
    p = dict(FOLDED, breath=breath, tail=tail, curl=curl)
    nibble = bump(t, 0.9, 0.4, 1.3, 0.4)                          # down to the twig for a nibble
    p["bend"] = 20.0 * nibble
    p["head"] = 14.0 * nibble
    p["stretch"] = -10.0 * nibble
    # (The twig comes up and turns so that the tip of its top leaf meets her mouth; while she
    # nibbles it is in front of her face. It goes in front, and back again, while the two are apart.)
    p["hands"] = (-2.5 * nibble, -7.6 * nibble, -14.0 * nibble)
    p["twig_front"] = 1.0 if 0.9 <= t < 3.0 else 0.0
    if 1.1 <= t < 1.35:                                           # her mouth opens as the leaf comes to it
        p["mouth"] = "o"
    if 1.35 <= t < 2.55:                                          # and she nibbles at it, munching
        p["mouth"] = chew(t, 1.35)
        p["eyes"] = "happy"
        p["nod"] = 1.5 * max(0.0, math.sin(2 * math.pi * 4.0 * (t - 1.35)))
    yawn = bump(t, 3.2, 0.4, 0.7, 0.4)                            # a yawn: head back, ears out, mouth as wide as it goes
    if yawn > 0:
        p["head"] += -7.0 * yawn
        p["stretch"] += 10.0 * yawn
        p["ear_l"] = p["ear_r"] = 14.0 * yawn
        p["mouth"] = "yawn" if yawn > 0.35 else ("o" if yawn > 0.1 else "smile")
    if 3.45 <= t < 4.4:
        p["eyes"] = "closed"
    about = bump(t, 4.8, 0.3, 0.5, 0.35)                          # a look to the side
    p["head"] += -6.0 * about
    p["brow_l"], p["brow_r"] = (0.0, -4.0 * about, -4.0 * about), (0.0, -4.0 * about, 4.0 * about)
    p["ear_r"] = p.get("ear_r", 0.0) + 10.0 * bump(t, 5.3, 0.08, 0.06, 0.18)
    e = blink(t, (0.3, 5.6))
    if e:
        p["eyes"] = e
    return p


def asleep(t):
    """Asleep, still sitting up, her legs folded under her and her head bowed low, breathing
    slowly; an ear twitches as she dreams. (The app adds the Zs.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    late = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 0.5) / 4.0)
    return dict(FOLDED, breath=breath, bend=22.0 + 3.0 * late, stretch=-40.0 - 4.0 * late, head=4.0 + 2.0 * late, nod=6.0, eyes="closed",
                ear_l=20.0 - 3.0 * late, ear_r=18.0 - 3.0 * late - 12.0 * bump(t, 2.6, 0.08, 0.06, 0.16), tuft=4.0,
                hands=(4.0, 10.0, 8.0), tail=4.0, curl=10.0 + 3.0 * late, still=1.0)


def happy_hooves(t):
    """The clip shown during every built-in dance move: sat up, bobbing, waving her twig from
    side to side and kicking her hooves, with a happy face."""
    w = 2 * math.pi * t
    kick = math.sin(2 * w)
    tail, curl = swish(t, 2.0, 1.3)
    return dict(y=-6.0 * abs(math.sin(2 * w)), lean=2.5 * math.sin(w), head=-4.0 * math.sin(w + 0.5), bend=8.0 * math.sin(w),
                eyes="happy", mouth="grin", tail=tail, curl=curl,
                hands=(8.0 * math.sin(w), -8.0 - 6.0 * abs(math.sin(2 * w)), 16.0 * math.sin(w)),
                leg_near=(0.0, 0.0, -9.0 * max(0.0, kick)), leg_far=(0.0, 0.0, -9.0 * max(0.0, -kick)))


def carried(t):
    """Picked up: she hangs there, her legs dangling and paddling, her ears and tail drooping, a
    worried face, holding on to her twig."""
    w = 2 * math.pi * t / 0.4
    s, quick = math.sin(w), math.sin(2 * w)
    return dict(squash=-0.03 + 0.008 * math.cos(2 * w), lean=3.0 * s, head=-2.0 * s, mouth="wobble",
                brow_l=(0.0, -6.0, 12.0), brow_r=(0.0, -6.0, -12.0), ear_l=22.0 + 4.0 * quick, ear_r=22.0 - 4.0 * quick,
                tail=18.0, curl=10.0 + 6.0 * quick, tuft=6.0, hands=(0.0, -6.0, 4.0 * s),
                leg_near=(0.0, 4.0, 34.0 + 9.0 * quick), leg_far=(0.0, 4.0, 40.0 - 9.0 * quick), loose=1.0, still=1.0)


def falling(t):
    """Dropping through the air: her ears flung up, her forelock blown back, her tail up behind
    her, her hind legs kicked up, her hooves up with her twig, and her mouth wide open."""
    w = 2 * math.pi * t / 0.12
    s = math.sin(w)
    return dict(y=8.0, squash=-0.04, mouth="open", brow_l=(0.0, -10.0, 0.0), brow_r=(0.0, -10.0, 0.0), head=-3.0,
                ear_l=-26.0 + 4.0 * s, ear_r=-26.0 - 4.0 * s, tuft=-16.0 + 4.0 * s, tail=14.0, curl=12.0 + 6.0 * s,
                hands=(-4.0 - 4.0 * s, -22.0, -10.0 + 4.0 * s), leg_near=(0.0, 0.0, -30.0 - 5.0 * s), leg_far=(0.0, 0.0, -26.0 + 5.0 * s),
                loose=1.0, still=1.0)


# -- Leaf Twirl
def twirl_body(t):
    """What Twiga does in Leaf Twirl (the leaves are put in by leaf_twirl)."""
    up = smooth(t, 0.12, 0.5) * (1 - smooth(t, 3.0, 3.45))       # up on her legs, and down again
    raised = smooth(t, 0.45, 0.8) * (1 - smooth(t, 2.45, 2.8))   # the twig held up high
    p = dict(stand=up, hands=(10.0 * raised, -42.0 * raised, -28.0 * raised), head=-6.0 * raised, mouth="grin" if 0.5 <= t < 2.9 else "smile")
    if 0.55 <= t < 2.95:
        p["eyes"] = "happy"
    if 0.8 <= t < 2.4:                                            # round she goes, twice, stepping on the spot
        u = ramp(t, 0.8, 2.4)
        p["width"] = math.cos(2 * math.pi * 2 * smooth(u, 0.0, 1.0))
        tread = 2 * math.pi * (t - 0.8) / 0.4
        p["step_near"] = (0.0, 18.0 * max(0.0, math.sin(tread)))
        p["step_far"] = (0.0, 18.0 * max(0.0, -math.sin(tread)))
        p["sink"] = 5.0 * abs(math.cos(tread))
        p["hands"] = (p["hands"][0], p["hands"][1], p["hands"][2] + 14.0 * math.sin(tread))
    bow = bump(t, 2.45, 0.2, 0.25, 0.2)                           # a little bow at the end (over her front hoof,
    p["lean"], p["pivot"] = 6.0 * bow, (HIP_STAND_FAR[0] + 12.0, FLOOR)  # which stays on the floor)
    p["head"] += 10.0 * bow
    p["bend"] = 12.0 * bow
    y, squash = hop(t, 3.0, 0.22, 26.0, crouch=0.04, wind=0.12, land=0.25)   # and down she plops
    p["y"], p["squash"] = y, squash
    tail, curl = swish(t, 2.0, 1.0 * up)
    p["tail"], p["curl"] = tail, curl
    e = blink(t, (0.1, 3.6))
    if e:
        p["eyes"] = e
    return p


def leaf_twirl(t):
    """Leaf Twirl, eight beats: she gets up on her hind legs, holds her twig up high and twirls
    round twice, and leaves fly off it and flutter down round her; a little bow, and she plops
    down to sit again."""
    p = twirl_body(t)
    before, behind = [], []
    for k in range(6):
        start = 1.0 + 0.24 * k
        side = 1 if k % 2 else -1
        f = fluttering(t, start, FEET[0] + 120 + side * (40 + 30 * rnd(k)), FLOOR - 860 - 40 * rnd(k, 1), side * (230 + 80 * rnd(k, 2)),
                       640 + 120 * rnd(k, 3), side * 200, 1.7, k)
        if f:
            (before if k % 3 else behind).append(f)
    land = 3.22
    if land <= t < land + 0.45:                                   # a puff of dust as she plops down
        life = ramp(t, land, land + 0.45)
        for side in (-1, 1):
            behind.append(cloud(puffs[1 + (side > 0)], FEET[0] + 20 + side * (230 + 80 * life), FLOOR - 50 - 30 * life, 0.8, life))
    p["before"], p["behind"] = tuple(before), tuple(behind)
    return p


# -- Neck Sway
def neck_sway(t):
    """Neck Sway, eight beats: her long neck sways from side to side on the beat like a reed in
    the wind, her twig swaying the other way, her eyes shut happily, and music notes float up."""
    env = smooth(t, 0.0, 0.35) * (1 - smooth(t, 3.6, 4.0))
    w = 2 * math.pi * t / 1.0
    s = math.sin(w)
    p = dict(bend=36.0 * env * s, stretch=10.0 * env * (0.5 - 0.5 * math.cos(2 * w)), head=-10.0 * env * s, lean=-1.5 * env * s,
             hands=(-6.0 * env * s, -4.0 * env, -14.0 * env * s), mouth="smile")
    if 0.3 <= t < 3.7:
        p["eyes"] = "happy"
    bounce = max(0.0, math.sin(2 * w)) * env
    p["leg_near"], p["leg_far"] = (0.0, 0.0, -6.0 * bounce), (0.0, 0.0, -6.0 * bounce)
    tail, curl = swish(t, 1.0, 1.2 * env)
    p["tail"], p["curl"] = tail, curl
    before = []
    for k in range(6):                                            # a note every beat or so, from one side and then the other
        start = 0.2 + 0.55 * k
        life = (t - start) / 1.0                                  # (the last is gone as the clip comes round)
        if 0 <= life < 1:
            side = 1 if k % 2 else -1
            a = smooth(life, 0.0, 0.15) * (1 - smooth(life, 0.7, 1.0))
            before.append(put(note, FEET[0] + side * (280 + 40 * life) + 25 * math.sin(6 * life), FLOOR - 640 - 220 * life,
                              10 * math.sin(5 * life + k), 1.15, a))
    p["before"] = tuple(before)
    return p


# -- Treetop Snack
CATCH = 1.3                               # when her mouth closes on the leaf
HELD_AT, HELD_TURN = (420.0, 296.0), 78.0  # where the leaf is held in her mouth (its stalk between her lips), and how it is turned


def snack_body(t):
    """What Twiga does in Treetop Snack (the leaf itself is put in by treetop_snack)."""
    tail, curl = swish(t, 1.0 if t < 1.0 else 2.5, 0.8)
    p = dict(tail=tail, curl=curl)
    spot = smooth(t, 0.3, 0.45) * (1 - smooth(t, 1.4, 1.6))      # she has seen it: ears up, brows up, looking up
    p["ear_l"] = p["ear_r"] = -10.0 * spot
    p["brow_l"], p["brow_r"] = (0.0, -6.0 * spot, -6.0 * spot), (0.0, -6.0 * spot, 6.0 * spot)
    reach = smooth(t, 0.55, CATCH) * (1 - smooth(t, 1.5, 2.1))   # up goes her long neck
    p["stretch"] = 80.0 * reach
    p["bend"] = 18.0 * reach
    p["head"] = -12.0 * spot + 6.0 * reach
    p["hands"] = (0.0, 6.0 * reach, 6.0 * reach)
    if 0.75 <= t < CATCH:
        p["mouth"] = "open"
    elif CATCH <= t < 2.65:
        p["mouth"] = chew(t, CATCH + 0.12)
    elif t < 2.85:
        p["nod"] = 8.0 * bump(t, 2.65, 0.06, 0.04, 0.1)          # gulp
    else:
        p["mouth"] = "grin" if t < 3.7 else "smile"
    if CATCH <= t < 3.7:
        p["eyes"] = "happy"
    joy = bump(t, 2.9, 0.15, 0.55, 0.25)                          # delighted: a bounce and a kick
    if joy > 0:
        beat = 2 * math.pi * 4.0 * (t - 2.9)
        p["y"] = -6.0 * joy * abs(math.sin(beat))
        p["leg_near"] = (0.0, 0.0, -10.0 * joy * max(0.0, math.sin(beat)))
        p["leg_far"] = (0.0, 0.0, -10.0 * joy * max(0.0, -math.sin(beat)))
        p["hands"] = (0.0, -10.0 * joy, 10.0 * joy * math.sin(beat / 2))
    e = blink(t, (0.08,))
    if e:
        p["eyes"] = e
    return p


def treetop_snack(t):
    """Treetop Snack, eight beats: a leaf comes drifting down from high above; Twiga spots it,
    stretches her long neck up and snaps it out of the air, munches it up, gulps, and is
    delighted: hearts, a bounce and a kick."""
    p = snack_body(t)
    before = []
    if 0.3 <= t < 0.85:                                           # a twinkle where she sees it
        a = bump(t, 0.3, 0.1, 0.25, 0.2)
        before.append(put(star, FEET[0] + 300, FLOOR - 900, 30 * a, 0.5 + 0.5 * a, a))
    if t < CATCH:
        # The leaf drifts down, rocking, in front of her and to the side of her face (never over
        # it); level with her mouth, which is coming up to meet it, it swings in between her lips.
        u = ramp(t, 0.0, CATCH)
        dx = 210.0 * (1 - smooth(u, 0.78, 1.0)) + 40 * math.sin(2 * math.pi * 1.4 * t) * (1 - u)
        dy = -720.0 * (1 - u) ** 1.5
        turn = lerp(70.0 * math.sin(2 * math.pi * 1.4 * t), HELD_TURN, smooth(u, 0.6, 1.0))

        def drifting(m, dx=dx, dy=dy, turn=turn, a=smooth(t, 0.0, 0.15)):
            x, y = pa.apply(m["neck"], HELD_AT)                  # (where her mouth is in this very frame)
            return [put(leaf, x + dx, y + dy, turn, 0.9, a)]
        before.append(drifting)
    elif t < 2.65:                                                # in her mouth, and smaller with every bite
        bites = min(4, int((t - CATCH) / 0.3))
        size = 0.9 * (1 - 0.2 * bites)
        before.append(lambda m, size=size: [put(leaf, *pa.apply(m["neck"], (HELD_AT[0] - 30 * (0.9 - size), HELD_AT[1])), HELD_TURN, size)])
    for k, (dx, start) in enumerate(((-230, 2.95), (120, 3.12), (-60, 3.3))):
        a = bump(t, start, 0.12, 0.3, 0.25)                       # hearts
        if a > 0:
            rise = 160 * ramp(t, start, start + 0.7)
            before.append(put(heart, FEET[0] + dx, FLOOR - 760 - rise - 30 * k, -12 + 12 * k, 0.75 + 0.15 * (k == 1), a))
    p["before"] = tuple(before)
    return p


# -- Fishing. The app draws the rod, the line, the float, the pond and the catch, the same for
# every buddy: the rod from the grip (below, saved in character.json) up and forward over her,
# and a fist in the colour of the picture there over its handle. So her front hooves stay on
# the grip in every frame. Her twig is put away all the while, out of sight behind her head (see
# fish_stow), so her hooves hold nothing but the rod.
FISH_HOLD = (393.5, 495.5)                # where her hooves hold the rod while she waits for a bite (units)
FISH_REEL = (381.0, 485.0)                # and while she reels in: a little higher, and nearer her body
HOOVES_APART = (11.5, -1.5)               # each hoof's middle that far from the grip: the left one behind it, the right one ahead


def on_rod(p, grip):
    """The pose `p` with her front hooves together on the rod at `grip`, wherever her body is:
    each front leg swings from its shoulder, and is drawn out or in, to reach."""
    back = np.linalg.inv(rig(p)["chest"])
    (lx, ly), (rx, ry) = (pa.apply(back, (grip[0] + s * HOOVES_APART[0], grip[1] + s * HOOVES_APART[1])) for s in (-1, 1))
    return dict(p, hands=(0.0, 0.0, 0.0), hoof_l=(lx - HOOF_L_AT[0], ly - HOOF_L_AT[1]), hoof_r=(rx - HOOF_R_AT[0], ry - HOOF_R_AT[1]))


def fish_hold(t):
    """Fishing, waiting for a bite: sitting as in her picture, her twig put away and the rod in
    her front hooves, she watches the float on the water, her head tipped forward a little; she
    breathes slowly, blinks, flicks an ear and swishes her tail."""
    w = 2 * math.pi * t / 4.0
    tail, curl = swish(t, 0.5, 0.6)
    p = dict(twig=0.0, breath=0.5 - 0.5 * math.cos(w), tail=tail, curl=curl, head=6.0 + 1.5 * math.sin(w - 1.0), bend=7.0,
             brow_l=(0.0, 1.5, 0.0), brow_r=(0.0, 1.5, 0.0))
    p["ear_r"] = 12.0 * bump(t, 2.0, 0.08, 0.08, 0.18) - 5.0 * bump(t, 2.25, 0.08, 0.05, 0.2)   # a flick of an ear
    e = blink(t, (0.9, 3.1))
    if e:
        p["eyes"] = e
    return on_rod(p, FISH_HOLD)


def fish_reel(t):
    """Fishing, reeling in a catch: she leans back with her eyes screwed up, her brows down and
    her mouth set, and pulls in little tugs, two to a turn of the clip, her hooves on the rod."""
    u = (t / 0.4) % 1.0
    tug = smooth(u, 0.0, 0.25) * (1 - smooth(u, 0.3, 1.0))      # a quick pull back, and a slower give
    tail, curl = swish(t, 1.25, 0.8)
    return on_rod(dict(twig=0.0, lean=-4.0 - 2.0 * tug, head=-4.0 - 3.0 * tug, bend=-8.0 - 4.0 * tug, breath=0.6 + 0.4 * tug,
                       eyes="squint", mouth="wobble", brow_l=(0.0, 4.0, 10.0), brow_r=(0.0, 4.0, -10.0), ear_l=8.0, ear_r=8.0,
                       tail=tail, curl=curl), FISH_REEL)


# Putting her twig away to fish (fish_stow), and taking it out again (fish_unstow). Her front legs
# are short and cannot reach round her body, but her head is big, and drawn over everything else:
# so she tucks the twig away behind her head. She looks up, dips the twig and flicks it up with
# both front hooves, and lets go of it under her chin. It flies on up behind her head, and its
# leaves pop up over her forelock, between her ossicones, and stand there a moment; then they sink
# down behind her head, out of sight, and she winks. (Her eyes stay open as she flicks it: shut
# happily, with the twig at her mouth, she would seem to eat it, as she nibbles it in her sit clip.)
# From the moment her hooves let go of it, it goes with her head; once it is hidden it is not drawn
# at all. Then she lowers her head and brings her hooves to where the rod will be, as in the first
# frame of fish_hold. fish_unstow is the same played backwards: she winks, the leaves rise up over
# her head, and the twig drops down from behind her head into her hooves, under her chin; she
# brings it down to her chest, as in her picture.
STOW, STOW_FPS = 1.5, 20                  # how long each takes (s), and frames a second
DIP, FLICK = 18.0, 55.0                   # how far her hooves dip the twig before the flick, and then flick it up (units)
LET_GO = 0.45                             # when her hooves let go of it, at the quickest of the flick (s)
PEAK = 0.8                                # when it is highest, its leaves standing up over her forelock
AWAY = 1.15                               # when it has sunk out of sight behind her head
PEAK_AT = (-28.0, -385.0, -35.0)          # where it is highest, from its place in the picture as her head is (across, down, turned)
AWAY_AT = (-30.0, -236.0, -34.0)          # and where it rests, her head hiding it whole
_firsts = {}


def first_pose(key):
    """The first pose of a looping clip as it is drawn, with what the springs add (every setting)."""
    if key not in _firsts:
        _, clip, seconds, fps, _ = CLIPS[key]
        _firsts[key] = {**BASE, **prepare([clip(i / fps) for i in range(int(round(seconds * fps)))], fps, True)[0]}
    return _firsts[key]


def towards(a, b, u):
    """`a` moved `u` of the way to `b` (numbers, or tuples of them)."""
    if isinstance(a, tuple):
        return tuple(lerp(x, y, u) for x, y in zip(a, b))
    return lerp(a, b, u)


def flick(t):
    """How far up her hooves are (units) as she puts the twig away: they dip a little, then flick
    the twig up, quicker and quicker until she lets go of it under her chin; then they slow to a
    stop, and come down again."""
    start = LET_GO - 0.12                 # (the flick takes 0.12 s)
    if t < start:
        return -DIP * smooth(t, 0.1, start)
    if t < LET_GO:
        return -DIP + (FLICK + DIP) * ((t - start) / 0.12) ** 2
    speed, slow = 2 * (FLICK + DIP) / 0.12, 0.06   # (units a second as she lets go; how long they take to stop)
    if t < LET_GO + slow:
        d = t - LET_GO
        return FLICK + speed * d * (1 - d / (2 * slow))
    return (FLICK + speed * slow / 2) * (1 - smooth(t, LET_GO + slow, 1.25))


def stow_body(t):
    """Twiga as she puts her twig away (fish_stow), but for where the twig is once she has let go of it."""
    end = first_pose("fish_hold")
    e = smooth(t, 0.85, 1.3)                                       # from her picture's pose to the first of fish_hold
    p = {k: towards(BASE[k], end[k], e) for k in ("head", "bend", "stretch", "nod", "breath", "brow_l", "brow_r", "ear_l", "ear_r",
                                                   "tuft", "tail", "curl", "hoof_l", "hoof_r")}
    look = smooth(t, 0.1, 0.38) * (1 - smooth(t, 0.85, 1.25))   # she looks up, where it will go: her head tipped back, her brows up
    p["head"] -= 9.0 * look
    p["bend"] -= 4.0 * look
    p["brow_l"] = (p["brow_l"][0], p["brow_l"][1] - 7.0 * look, p["brow_l"][2])
    p["brow_r"] = (p["brow_r"][0], p["brow_r"][1] - 7.0 * look, p["brow_r"][2])
    p["tuft"] += 8.0 * bump(t, 0.6, 0.12, 0.2, 0.25)              # (the twig pushes her forelock forward a little from behind)
    up = flick(t)
    p["hands"] = (0.1 * up, -up, -0.6 * up)                        # (dipped, the twig tips forward; flicked, it sweeps back)
    p["off_belly"] = smooth(up, 20.0, 55.0)                       # (lifted high, her hooves take no rim of her belly with them)
    if 1.0 <= t < 1.2:
        p["eyes"] = ("happy", "open")     # a wink: there, it is put away
    p["still"] = 1.0 - smooth(t, 0.0, 0.3) * (1 - smooth(t, 1.1, 1.35))   # (so that it begins and ends with nothing stirring)
    return p


def _placed(matrix):
    """Where a matrix that moves and turns the twig puts it: (across, down, turned) of the grip."""
    x, y = pa.apply(matrix, GRIP)
    return x, y, math.degrees(math.atan2(matrix[1, 0], matrix[0, 0]))


def _held(t):
    """Where the twig is in her hooves as she puts it away, from her head (a matrix)."""
    m = rig(stow_body(t))
    return np.linalg.inv(m["neck"]) @ m["twig"]


def _flown(t):
    """Where the twig is once she has let go of it, from her head (a matrix). It flies on up as fast
    as her hooves flicked it, and slows to a stop with its leaves standing up over her forelock (a
    cubic that starts at that speed and ends still); then it sinks down behind her head."""
    def at(where):
        return GRIP[0] + where[0], GRIP[1] + where[1], where[2]
    if t < PEAK:
        start, before = _placed(_held(LET_GO)), _placed(_held(LET_GO - 0.001))
        span = PEAK - LET_GO
        u = (t - LET_GO) / span
        ease, push = 3 * u * u - 2 * u ** 3, u - 2 * u * u + u ** 3
        x, y, a = (s + (e - s) * ease + (s - b) / 0.001 * span * push for s, b, e in zip(start, before, at(PEAK_AT)))
    else:
        x, y, a = towards(at(PEAK_AT), at(AWAY_AT), smooth(t, PEAK, AWAY))
    return pa.move(x - GRIP[0], y - GRIP[1]) @ pa.turn(a, GRIP)


def fish_stow(t):
    """Putting her twig away to fish: she looks up and flicks the twig up behind her head; its
    leaves pop up over her forelock and then sink out of sight behind her head, and she winks; then
    she lowers her head and brings her hooves to where the rod will be."""
    p = stow_body(t)
    if t <= 0.0:
        return p                          # (the picture itself: the twig in her hooves, with the bits of its stem on them)
    p["twig"] = 0.0                       # (from then on the twig on its own, and her bare hooves: held so, they look the same)
    if t < LET_GO:
        p["twig_at"] = _held(t)
    elif t < AWAY:
        p["twig_at"] = _flown(t)
    return p


def fish_unstow(t):
    """Taking her twig out again when she has done: fish_stow played backwards (its last frame is
    the first of fish_stow, the picture itself)."""
    return fish_stow(max(0.0, round(STOW - 1.0 / STOW_FPS - t, 9)))


def fish_walk(t):
    """The walk with her twig put away (she fetches her catch so): the same toddle, her front
    hooves free, a little lower than when they hold the twig, and swinging with her steps."""
    w = 2 * math.pi * t / WALK_PERIOD
    p = walk(t)
    p["twig"] = 0.0
    p["hands"] = (0.0, 10.0 + 3.0 * math.cos(2 * w), 0.0)
    p["hoof_l"], p["hoof_r"] = (7.0 * math.sin(w), 0.0), (-7.0 * math.sin(w), 0.0)
    return p


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, WALK_PERIOD, 25, 1.0),
    "sit": (None, resting, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Happy Hooves", happy_hooves, 1.0, 20, 1.0),
    "dance_leaf_twirl": ("Leaf Twirl", leaf_twirl, 4.0, 20, 0.75),
    "dance_neck_sway": ("Neck Sway", neck_sway, 4.0, 20, 0.75),
    "dance_treetop_snack": ("Treetop Snack", treetop_snack, 4.0, 20, 0.75),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
    "fish_stow": (None, fish_stow, STOW, STOW_FPS, 0.75),
    "fish_unstow": (None, fish_unstow, STOW, STOW_FPS, 0.75),
    "fish_walk": (None, fish_walk, WALK_PERIOD, 25, 1.0),
}
# Clips the app plays once through, not over and over: their springs do not run on from the end
# round to the start, and character.json says "loop": false for them.
ONCE = ("fish_stow", "fish_unstow")
# Points of clips that the app needs, in units from her feet (as VIEW): where her hooves hold the
# fishing rod. build_pack saves each in character.json in the frames' own pixels.
POINTS = {
    "fish_hold": {"grip": (FISH_HOLD[0] - FEET[0], FISH_HOLD[1] - FEET[1])},
    "fish_reel": {"grip": (FISH_REEL[0] - FEET[0], FISH_REEL[1] - FEET[1])},
}

TARGET_HEIGHT = 148                       # how tall Twiga sitting still is on screen, in pixels at 100%
# The sheets are saved as WebP with their colours a little lossy (95 of 100) and how see-through
# each pixel is exact: lossless, a painted picture like this one packs several times larger, for
# a difference that cannot be seen at the size it is shown.
QUALITY = 95

SHOWCASE = [
    # Her picture in the README (docs/twiga.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.12, None),
    ("Happy Hooves (every dance move)", "dance", 0.3, (240, 170, 90)),
    ("Leaf Twirl", "dance_leaf_twirl", 2.4, (150, 200, 100)),
    ("Neck Sway", "dance_neck_sway", 1.6, (230, 190, 100)),
    ("Treetop Snack", "dance_treetop_snack", 1.5, (240, 150, 120)),
    ("Resting", "sit", 2.0, None),
    ("Napping", "sleep", 2.0, None),
]


PARTS = dict(head=head, tuft=tuft, ear_l=ear_l, ear_r=ear_r, tail=tail, torso=torso, torso_up=torso_up, arm_l=arm_l, arm_r=arm_r,
             hoof_l=hoof_l, hoof_r=hoof_r, twig=twig, arm_l_bare=arm_l_bare, arm_r_bare=arm_r_bare, hoof_l_bare=hoof_l_bare,
             hoof_r_bare=hoof_r_bare, twig_loose=twig_loose, leg_near=leg_near, leg_near_loose=leg_near_loose, leg_far=leg_far,
             stand_leg_near=stand_leg_near, brow_l=brow_l, brow_r=brow_r, leaf=leaf, heart=heart, note=note,
             **{f"eyes_{kind}_{key}": part for (kind, key), part in LIDS.items()}, **{f"mouth_{k}": part for k, part in MOUTHS.items()})


def look(folder):
    """Saves every cut-out part on a chequered ground, and Twiga sitting as the frames have it,
    up on her legs and with her legs folded under her, on white, green and black: for looking
    at when the cutting is changed."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, part in PARTS.items():
        w, h = part.image.size
        yy, xx = np.mgrid[0:h, 0:w]
        squares = ((xx // 12 + yy // 12) % 2 * 60 + 150).astype(np.uint8)
        ground = Image.fromarray(np.dstack([squares] * 3 + [np.full_like(squares, 255)]), "RGBA")
        ground.alpha_composite(part.image)
        ground.convert("RGB").save(folder / f"part_{name}.png")
    frames = [Image.fromarray(render(pose, DENSITY), "RGBA") for pose in ({}, dict(stand=1.0), dict(FOLDED))]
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
    print(f"{folder}: {len(PARTS)} parts and standing.png (sitting, up on her legs and with her legs folded, on white, green and black)")


def check():
    """Is Twiga sitting still the picture? Draws the pose with nothing changed at the picture's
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
        path = Path(args[at]) if at < len(args) and not args[at].startswith("--") else PACK.parent.parent / "docs" / "twiga.png"
        art.showcase(path, SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--check" in args:
        check()
        return
    if "--parts" in args:
        look(Path(args[args.index("--parts") + 1]))
        return
    only = [a for a in args if not a.startswith("--")]
    manifest = art.build_pack(PACK, "Twiga", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only,
                              quality=QUALITY, facing="right", points=POINTS, once=ONCE)
    # How fast the app will move her when she walks (see WALK_SPEED).
    sitting = int(render({}, DENSITY)[..., 3].any(axis=1).sum()) / DENSITY
    speed = 0.55 * manifest["height"] * sitting / TARGET_HEIGHT
    if abs(speed - WALK_SPEED) > 0.02 * WALK_SPEED:
        print(f"note: the app will walk Twiga at about {speed:.0f} units a second, and WALK_SPEED is {WALK_SPEED:.0f}: "
              "set it to that and build the walk again, or her hooves will seem to slip")


if __name__ == "__main__":
    main()
