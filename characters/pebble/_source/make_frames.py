#!/usr/bin/env python3
"""Makes Pebble, the little penguin, from its picture, and builds every animation in its pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/pebble.png, the picture in the README
    python3 make_frames.py --check         # is Pebble standing still the picture? (numbers)
    python3 make_frames.py --parts DIR     # saves every cut-out part and a few stills into DIR, to look at

Pebble's look is a picture made by the project's author with an AI image generator:
reference.jpg, next to this script. Pebble is a cut-out puppet of that picture. The script takes
the picture off its background, cuts it into parts (the head, the tuft, the body, each flipper,
each foot, the scarf's band, its knot and its two hanging ends, the two halves of the beak),
paints in what each part covered, and then every frame of every clip is those parts moved,
turned and bent with the tools in tools/puppet_art.py. Standing still, Pebble is the picture.
What the picture does not have is painted by the script in the picture's own colours: eyelids,
the inside of the beak, and the things in its clips (its stone, a fish, hearts, snow, and a
little snow penguin, which is Pebble's own picture turned white and made small).

Everything is measured in the picture's own pixels ("units"), from its top-left corner. Each
clip is a function of time that returns a pose; prepare() adds what follows through on springs
(the tuft, the scarf's ends, the tips of the flippers); render() draws a pose.

Needs numpy and pillow. This folder starts with "_" and holds a .gdignore, so the app and Godot
do not load anything from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
import puppet_art as pa                                         # noqa: E402
from chibi_art import bump, clamp, lerp, ramp, rnd, smooth, spline  # noqa: E402

# ---------------------------------------------------------------- the picture
PICTURE = pa.load(HERE / "reference.jpg")
W, H = PICTURE.size                       # 896 x 1200
RGB = np.asarray(PICTURE.convert("RGB"), dtype=np.float32)
BACKGROUND = np.array([36, 35, 69], np.float32)       # the navy the picture stands on
FLOOR_SHADOW = np.array([21, 22, 42], np.float32)     # the shadow under its feet (the app draws its own)
LINE = (10, 11, 22)                                   # the picture's outline: nearly black, a touch of navy
FEET = (455, 1106)                        # the point of the picture that stands on the floor

# A little smoothing before judging colours: the JPEG's colour noise is strongest in dark lines.
_SMOOTH = pa.blur(RGB, 1)
LUM = 0.3 * RGB[..., 0] + 0.59 * RGB[..., 1] + 0.11 * RGB[..., 2]
# The scarf, the beak and the feet are warm (more red than blue), dark outlines and all; the
# rest of Pebble is cool. That is most of what tells the parts apart.
WARM = (_SMOOTH[..., 0] - _SMOOTH[..., 2]) > 4
RED = (RGB[..., 0] - RGB[..., 1] > 30) & (RGB[..., 1] < 150) & (RGB[..., 0] > 60)
YS, XS = np.mgrid[0:H, 0:W]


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


def figure_alpha():
    """How much of each pixel is Pebble (0 to 1). The background and the floor shadow are
    flooded in from the border; then the edge is made soft from the colours themselves: a pixel
    is as see-through as it is close to the background's colour behind it, but only on the
    outside of the dark outline, so nothing inside the outline is ever see-through."""
    span = BACKGROUND - FLOOR_SHADOW
    along = np.clip(((RGB - FLOOR_SHADOW) @ span) / (span @ span), 0, 1)
    to_shadow = np.abs(RGB - (FLOOR_SHADOW + along[..., None] * span)).max(axis=2)
    to_background = np.abs(RGB - BACKGROUND).max(axis=2)
    # (The shadow's colours are only let through low down, where the shadow is: the outline is
    # nearly the same colour as a darker shadow would be.)
    far = np.where(YS > 990, to_shadow, to_background)
    border = [(x, y) for x in range(0, W, 8) for y in (0, H - 1)] + [(x, y) for y in range(0, H, 8) for x in (0, W - 1)]
    outside = flood(far <= 10, border)
    hard = flood(~outside, [(450, 600)]).astype(np.float32)          # Pebble is one piece; the rest is noise
    inner = pa.shrink(hard, 3) > 0.5
    sure_outside = pa.grow(hard, 3) < 0.5
    band = ~inner & ~sure_outside
    behind = np.asarray(pa.fill_in(PICTURE, sure_outside.astype(np.float32), reach=(2, 4, 8)).convert("RGB"), dtype=np.float32)
    away = np.sqrt(((RGB - behind) ** 2).sum(axis=2))
    whole = 0.75 * np.sqrt(((np.array(LINE, np.float32) - behind) ** 2).sum(axis=2))
    a = np.clip((away - 5.0) / np.maximum(whole - 5.0, 1.0), 0, 1)
    reached = flood(sure_outside | (band & (a < 0.7)), border)
    soft = pa.grow(reached.astype(np.float32), 1) > 0.5
    alpha = np.ones((H, W), np.float32)
    alpha[soft & band] = a[soft & band]
    alpha[sure_outside] = 0.0
    # No specks: only what touches the solid figure stays.
    alpha[alpha < 0.04] = 0.0
    alpha *= pa.grow((alpha >= 0.5).astype(np.float32), 2) > 0.5
    alpha[~flood(alpha > 0, [(450, 600)])] = 0.0
    return alpha


ALPHA = figure_alpha()
SOLID = ALPHA >= 0.999


def carried_on(image, mask, reach=(1, 2, 4, 8)):
    """An RGB array with the colours under `mask` carried on past its edge: for giving the
    figure's soft edge the figure's own colours in place of the background's that are mixed
    into it there. (Worked out at half the size, which is quicker: these colours are never
    seen as they are, only through a soft edge.)"""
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


# The picture with the background's colour taken out of its soft edge.
CLEAN = carried_on(RGB, SOLID)

# ---------------------------------------------------------------- where the parts are
# Read off the picture. Polygons run along the picture's dark lines; where a part is told from
# its neighbour by colour (warm against cool) the polygon only has to say roughly where it is.


def with_line(mask, zone, reach=7):
    """A mask along with the dark line beside it (inside `zone`): the polygon is drawn down the
    middle of the line, and this takes the line's full width."""
    m = mask > 0.5
    near = pa.grow(m.astype(np.float32), reach) > 0.5
    return (m | (near & (LUM < 34) & (zone > 0.5))).astype(np.float32)


def whole(mask):
    """A yes/no mask with its holes filled in."""
    border = [(x, y) for x in range(0, W, 8) for y in (0, H - 1)] + [(x, y) for y in range(0, H, 8) for x in (0, W - 1)]
    return ~flood(~mask, border)


def with_soft_edge(mask):
    """A part told by its colour, along with the soft edge of the figure beside it (where the
    colours are no longer its own)."""
    mine = pa.blur((mask & SOLID).astype(np.float32), 2)
    other = pa.blur((~mask & SOLID).astype(np.float32), 2)
    return mask | ((ALPHA > 0) & ~SOLID & (2 * mine > other))


# The scarf: everything red, and the warm dark lines round and inside it (not the pink cheeks).
# Where it stands out past the body, left and right, its outline is not warm: any dark line
# there is the scarf's.
_scarf_zone = (YS > 480) & (YS < 990) & (XS < 815)
_red = RED & _scarf_zone & (ALPHA > 0.5)
_near_red = pa.grow(_red.astype(np.float32), 8) > 0.5
_past_body = ((XS < 128) | (XS > 763)) & (YS > 488) & (YS < 652)
SCARF = (_red | (_near_red & WARM & (LUM < 110)) | (_near_red & _past_body & (LUM < 40))) & _scarf_zone & (ALPHA > 0)
# (Low down, over the slate, the tips of the tassels have lines that are not warm either.)
SCARF |= (pa.grow(_red.astype(np.float32), 5) > 0.5) & (LUM < 40) & (YS > 880) & (XS > 185) & (XS < 410) & (ALPHA > 0)
SCARF = with_soft_edge(whole(flood(SCARF, [(500, 640)])))            # one piece, no holes
# The two ends that hang from the knot. The left one (as we look at it) lies over the right one.
_SEAM = [(308, 690), (305, 700), (301, 716), (297.5, 732), (295.5, 748), (292.5, 764), (290.5, 780), (288.5, 796),
         (287.5, 812), (286, 828), (286, 844), (288, 860), (287.5, 876), (289.5, 892), (290.5, 902), (291, 912), (294, 924)]
END_L_POLY = [(190, 672), (222, 672), (250, 690)] + _SEAM + [(298, 935), (298, 975), (180, 975)]
END_R_POLY = [(345, 690), (372, 840), (402, 850), (402, 925), (300, 930)] + _SEAM[::-1]
# The knot: the button, and the loop of scarf it sits on.
BUTTON = (278.0, 633.0)
KNOT_POLY = [(236, 578), (245, 560), (262, 548), (280, 544), (300, 548), (325, 552), (350, 556), (369, 572), (366, 584),
             (352, 584), (343, 594), (340, 612), (340, 696), (300, 696), (300, 640), (230, 640), (222, 610), (226, 590)]
# The flippers. Their inner edges: the left flipper's is a thick dark line up from the notch
# where it meets the body, fading out towards the shoulder; the right one's is a thin line.
FLIP_L_POLY = [(30, 600), (198, 600), (197, 668), (196, 700), (195, 730), (192, 752), (181, 777), (169, 802), (158, 826),
               (141, 851), (122, 871), (116, 880), (104, 905), (30, 905)]
FLIP_L_LINE = [(214, 742), (192, 750), (181, 777), (169, 802), (158, 826), (141, 851), (122, 871), (119, 875), (150, 876),
               (214, 800)]                            # where its dark inner line is taken whole
FLIP_R_POLY = [(769, 600), (770, 640), (771.5, 650), (776.5, 700), (780, 750), (779, 800), (773, 850), (768.5, 862),
               (770, 868), (790, 900), (860, 900), (860, 600)]
# The body's own edge where the flippers hide it (the middle of its outline).
SIDE_L = [(114, 596), (110, 640), (107, 690), (108, 740), (111, 790), (115, 830), (121, 871), (125, 886)]
SIDE_R = [(772, 600), (773, 650), (779, 700), (783, 750), (782, 800), (776, 850), (771, 866)]
# The tuft, down to where its feathers run into the head; and the top of the head behind it.
TUFT_POLY = [(383, 169), (392, 174), (403, 186), (418, 192), (440, 201), (470, 209), (495, 211), (506, 208), (522, 197),
             (535, 178), (533, 170), (575, 160), (600, 40), (380, 30), (325, 100), (345, 150), (376, 166)]
DOME = [(372, 169), (400, 162), (425, 158), (455, 156), (485, 158), (510, 164), (538, 175)]    # the middle of its outline
# The head ends under the scarf: this line runs along the middle of the band.
NECK_LINE = [(60, 600), (100, 612), (200, 636), (300, 660), (400, 668), (500, 667), (600, 657), (700, 637), (780, 612),
             (840, 600)]
NECK = (450.0, 620.0)
# The egg's edge where the scarf hides it (the head carries on a little way under the scarf).
EGG_L = [(131, 478), (129, 490), (122, 545), (115, 600), (111, 650)]
EGG_R = [(759, 478), (761, 490), (770, 545), (776, 600), (779, 650)]
# What is hidden of each flipper under the scarf (a rounded shoulder), of each end of the scarf
# under the knot and under the other end, and of each foot under the body (an ankle).
CAP_L = [(91, 648), (89, 620), (95, 590), (112, 570), (135, 560), (160, 560), (182, 570), (196, 590), (200, 615), (199, 676)]
CAP_R = [(769, 656), (766, 625), (771, 600), (785, 588), (800, 590), (811, 605), (813, 630), (808, 664)]
END_L_TOP = [(212, 676), (250, 692), (311, 692), (311, 640), (300, 606), (270, 596), (244, 606), (228, 630)]
END_R_TOP = [(287, 692), (347, 692), (347, 640), (318, 606), (290, 606), (285, 640)]
END_R_UNDER = [(318, 688), (311, 716), (305, 748), (300, 780), (297, 812), (296, 844), (298, 876), (300, 896), (264, 896),
               (262, 876), (260, 844), (261, 812), (264, 780), (269, 748), (275, 716), (282, 688)]
SHADOW_POLY = [(336, 698), (366, 698), (378, 760), (398, 836), (420, 848), (428, 905), (420, 944), (384, 964), (330, 968),
               (292, 956), (280, 930)]              # where the scarf's ends cast their shadow on the belly
# Each leg, from its foot up into the body: the middle of its outline on the left and on the
# right, each from the top down to the foot's upper edge.
LEG_L = ([(304, 958), (297, 1038)], [(368, 964), (375, 1052)])
LEG_R = ([(572, 958), (565, 1040)], [(632, 944), (639, 1021)])
# Where the white belly meets the slate, hidden under the hanging ends of the scarf.
BELLY_EDGE = [(246, 660), (245, 760), (247, 820), (252, 870), (259, 905), (275, 935), (294, 954), (330, 985)]

# The lower edge of the body's outline, where the feet come out from under it.
BODY_BOTTOM = [(200, 990), (215, 1006), (240, 1021), (266, 1031), (300, 1041), (345, 1048), (401, 1055), (450, 1057),
               (510, 1050), (560, 1044), (600, 1032), (640, 1018), (662, 1006), (690, 987), (760, 960)]

FLIPPER_L_PIVOT = (150.0, 612.0)          # the shoulders are under the scarf
FLIPPER_R_PIVOT = (790.0, 612.0)
TUFT_ROOT = (462.0, 198.0)
FOOT_L_PIVOT = (335.0, 1048.0)            # the ankles, just under the body
FOOT_R_PIVOT = (600.0, 1036.0)

_above_neck = poly(NECK_LINE + [(840, 0), (60, 0)]) > 0.5
_fig = ALPHA > 0


def more(mask, by=2):
    """A part that lies over another, a little larger: enough to take the whole of its own
    outline with it, soft edge and all, so that no ghost of the line stays behind on the part
    beneath when it moves."""
    return (pa.grow(mask.astype(np.float32), by) > 0.5) & _fig


# The feet are warm; so is most of their outline, and the rest of it is whatever else there is
# of the figure below the body's own bottom line.
_below_body = poly(shifted(BODY_BOTTOM, 0, 2) + [(760, 1010), (760, 1140), (200, 1140)]) > 0.5
FOOT_L = _fig & WARM & (YS > 1000) & (XS < 470)
FOOT_R = _fig & WARM & (YS > 985) & (XS >= 470)
FOOT_L = whole(with_soft_edge(FOOT_L | (_fig & _below_body & (XS < 470) & (pa.grow(FOOT_L.astype(np.float32), 4) > 0.5))))
FOOT_R = whole(with_soft_edge(FOOT_R | (_fig & _below_body & (XS >= 470) & (pa.grow(FOOT_R.astype(np.float32), 4) > 0.5))))
FEET_BOTH = FOOT_L | FOOT_R
_end_l = SCARF & (poly(END_L_POLY) > 0.5)
# (The left end takes with it the thin dark gap between its own outline and the flipper's.)
_squeezed = (YS > 745) & (YS < 890) & (pa.grow(_end_l.astype(np.float32), 7) > 0.5) & \
    (pa.grow((poly(FLIP_L_POLY) > 0.5).astype(np.float32), 9) > 0.5) & ~(poly(FLIP_L_POLY) > 0.5) & (LUM < 60)
END_L = whole(more(_end_l | (_fig & _squeezed))) & ~FEET_BOTH
# (The right end takes the few stray dark strokes beside it on the white belly, too.)
_end_r = SCARF & (poly(END_R_POLY) > 0.5)
_strays = (LUM < 130) & (XS > 300) & (XS < 410) & (YS > 700) & (YS < 930) & (pa.grow(_end_r.astype(np.float32), 6) > 0.5)
END_R = whole(more(_end_r | (_fig & _strays))) & ~END_L
ENDS = END_L | END_R
BAND = more(SCARF & ~ENDS)                            # the scarf round the neck, with its knot
KNOT = more(SCARF & (YS < 697) & ((poly(KNOT_POLY) > 0.5) | ((XS - BUTTON[0]) ** 2 + (YS - BUTTON[1]) ** 2 < 58.5 ** 2)))
BEAK = more(flood(_fig & WARM & (XS > 425) & (XS < 575) & (YS > 450) & (YS < 548), [(500, 490)]))
TUFT = more(_fig & (poly(TUFT_POLY) > 0.5))
FLIP_L = whole(more(_fig & ~SCARF & (with_line(poly(FLIP_L_POLY), poly(FLIP_L_LINE)) > 0.5))) & ~BAND & ~ENDS
FLIP_R = whole(more(_fig & ~SCARF & (poly(FLIP_R_POLY) > 0.5))) & ~BAND
HEAD = _fig & _above_neck & ~BAND & ~TUFT
BODY = _fig & ~HEAD & ~TUFT & ~FLIP_L & ~FLIP_R & ~ENDS & ~FEET_BOTH


def share_soft_edge(parts):
    """`parts` are yes/no masks that between them hold every solid pixel of the figure once.
    Returns them with the figure's soft outside edge shared out afresh: each soft pixel goes to
    the part whose solid pixels it touches (so that every pixel of that edge is drawn once)."""
    label = np.zeros((H, W), np.int32)
    for i, m in enumerate(parts, 1):
        label[m & SOLID] = i
    for _ in range(8):
        todo = _fig & (label == 0)
        if not todo.any():
            break
        best = np.zeros_like(label)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            best = np.maximum(best, np.roll(label, (dy, dx), axis=(0, 1)))
        label[todo] = best[todo]
    return [label == i for i in range(1, len(parts) + 1)]


HEAD, TUFT, BODY, FLIP_L, FLIP_R, END_L, END_R, FOOT_L, FOOT_R = share_soft_edge(
    [HEAD, TUFT, BODY, FLIP_L, FLIP_R, END_L, END_R, FOOT_L, FOOT_R])
ENDS = END_L | END_R
FEET_BOTH = FOOT_L | FOOT_R

# ---------------------------------------------------------------- cutting, filling in, painting


def fill_from(image, known, region, reach=(2, 4, 8, 16, 32, 64), even=3):
    """The RGB array `image` with the pixels of `region` painted in from the pixels of `known`
    nearest them (blended, further and further off), and then evened out a little (over `even`
    pixels), which takes out the bands that leaves. Returns a new array."""
    ys, xs = np.nonzero(region)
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


LINE_WARM = (30, 8, 9)                    # the dark line round the scarf, the beak and the feet
RIM = (124, 152, 190)                     # the light along Pebble's shaded edge


def feather_in(mask, zone, radius):
    """`mask` with its edge made softer inside the polygon `zone` (where one part runs into the
    next with no line between them)."""
    z = poly(zone, soft=4)
    return mask * (1 - z) + pa.feather(mask, radius) * z


def inside(mask, by=1, zone=None, more_by=4):
    """The pixels of a part that lies on top, all but its outermost ring (and all but a wider
    ring inside the polygon `zone`, where its edge is a soft one). Only there is the part
    beneath painted afresh: under the top part's soft edge it keeps the picture's own pixels,
    so that with everything in its place the picture is exactly as it was."""
    m = pa.shrink(mask.astype(np.float32), by) > 0.5
    if zone is not None:
        m &= (pa.shrink(mask.astype(np.float32), more_by) > 0.5) | ~(poly(zone) > 0.5)
    return m


def tucked(mask, *over):
    """A part's mask (what can be seen of it in the picture) carried on two pixels under the
    parts that lie on top of it, wherever they touch, so that the soft edge of the part on top
    always has something beneath it."""
    on_top = np.zeros_like(mask)
    for m in over:
        on_top |= m
    return mask | ((pa.grow(mask.astype(np.float32), 2) > 0.5) & on_top & SOLID)


TUFT_ROOT_ZONE = [(410, 186), (512, 196), (512, 232), (410, 222)]     # where the feathers run into the head
ARMPIT_ZONE = [(178, 640), (216, 640), (216, 756), (178, 756)]        # where the left flipper runs into the body

# -- the head: carried on behind the tuft (with the line of its top) and under the scarf
_dome_under = TUFT & SOLID & (poly([(366, 172)] + shifted(DOME, 0, -3) + [(546, 177), (548, 240), (366, 240)]) > 0.5)
_head_under = BAND & SOLID & _above_neck & (poly(shifted(EGG_L, -3.5, 0) + shifted(EGG_R, 3.5, 0)[::-1]) > 0.5)
_new = (_dome_under & inside(TUFT, zone=TUFT_ROOT_ZONE, more_by=8)) | (_head_under & inside(BAND))
_head = fill_from(CLEAN, HEAD & (LUM > 34), _new)
_p = pa.Paint((360, 140, 560, 200))
brush(_p, DOME, LINE, 6.0)
_p2 = pa.Paint((95, 470, 800, 670))
brush(_p2, EGG_L, LINE, 7.0)
brush(_p2, EGG_R, LINE, 7.0)
lay(_head, _p, clip=_new)
lay(_head, _p2, clip=_new)
HEAD_ALL = tucked(HEAD, TUFT, BODY) | _dome_under | _head_under

# -- the body: its sides behind the flippers, and its front behind the hanging ends of the scarf
_under_l = FLIP_L & SOLID & (poly(shifted(SIDE_L, -3.5, 0) + [(260, 886), (260, 596)]) > 0.5)
_under_r = FLIP_R & SOLID & (poly([(760, 600)] + shifted(SIDE_R, 3.5, 0) + [(772, 880), (760, 880)]) > 0.5)
_under_ends = ENDS & SOLID
_new_l = _under_l & inside(FLIP_L, zone=ARMPIT_ZONE, more_by=8)
_new_r = _under_r & inside(FLIP_R)
_new_e = _under_ends & inside(END_L | END_R)
_visible = BODY & ~SCARF & ~BAND
_body = fill_from(CLEAN, _visible & (LUM > 30) & (XS < 300), _new_l)
_body = fill_from(_body, _visible & (LUM > 60) & (XS > 600), _new_r, reach=(2, 4, 8))
_slate = fill_from(CLEAN, _visible & (LUM < 110) & (LUM > 30), _new_e)
_white = fill_from(CLEAN, _visible & (LUM > 150), _new_e)
_belly_side = poly(BELLY_EDGE + [(420, 985), (420, 660)], soft=3)[..., None]
_body[_new_e] = (_slate * (1 - _belly_side) + _white * _belly_side)[_new_e]
_p = pa.Paint((95, 590, 270, 900))                    # shading and light on the side behind the left flipper
brush(_p, [(104, 652), (150, 664), (198, 676)], (26, 32, 62), 30.0, alpha=0.55)
brush(_p, shifted(SIDE_L, 9, 0)[1:], RIM, 3.0, 9.0, taper=0.3, alpha=0.75)
_p.soften(4)
for _a, _b in (((132, 716), (128, 742)), ((150, 742), (144, 770)), ((126, 786), (125, 812)), ((166, 800), (158, 826)),
               ((142, 826), (138, 850))):
    brush(_p, [_a, _b], (36, 44, 78), 3.4, 1.0, taper=0.2, taper_end=0.5, alpha=0.7)
brush(_p, SIDE_L, LINE, 7.0)
lay(_body, _p, clip=_new_l)
_p = pa.Paint((755, 590, 800, 890))
brush(_p, SIDE_R, LINE, 6.5)
lay(_body, _p, clip=_new_r)
_p = pa.Paint((225, 660, 345, 990))                   # tufts of down where the white meets the slate
for _k in range(7):
    _y = 700 + 36 * _k
    _x = float(np.interp(_y, [q[1] for q in BELLY_EDGE], [q[0] for q in BELLY_EDGE]))
    brush(_p, [(_x - 7, _y - 9), (_x + 2, _y + 6), (_x + 12, _y + 16)], (70, 82, 120), 3.6, 1.0, taper=0.1, taper_end=0.6, alpha=0.65)
lay(_body, _p, clip=_new_e)
# The dark line where the body meets a foot is one line in the picture, half of it the body's
# and half the foot's. The body takes the whole of it (and the foot keeps its half), so that
# neither is left with a thin line when the foot moves away.
_line = SOLID & (LUM < 60) & (pa.grow(BODY.astype(np.float32), 10) > 0.5) & (((XS > 272) & (XS < 396)) | ((XS > 530) & (XS < 656)))
_line = flood((_line & FEET_BOTH) | (BODY & (pa.grow(FEET_BOTH.astype(np.float32), 1) > 0.5)), [(345, 1046), (600, 1030)] +
              [(int(x), int(y)) for y, x in zip(*np.nonzero(BODY & (pa.grow(FEET_BOTH.astype(np.float32), 1) > 0.5)))][::5])
JOIN = _line & FEET_BOTH
BODY_ALL = tucked(BODY, FLIP_L, FLIP_R, ENDS) | _under_l | _under_r | _under_ends | JOIN

# -- the flippers: a rounded shoulder under the scarf
_cap_l = BAND & SOLID & (poly(CAP_L) > 0.5)
_cap_r = BAND & SOLID & (poly(CAP_R) > 0.5)
_new_l, _new_r = _cap_l & inside(BAND), _cap_r & inside(BAND)
_flippers = fill_from(CLEAN, FLIP_L & (LUM > 30), _new_l)
_flippers = fill_from(_flippers, FLIP_R & (LUM > 30), _new_r)
_p = pa.Paint((80, 550, 215, 690))
brush(_p, [(93, 650), (92, 620), (98, 592), (114, 573), (136, 563), (160, 563), (180, 572)], LINE, 7.0, 4.0, taper_end=0.2)
lay(_flippers, _p, clip=_new_l)
_p = pa.Paint((755, 580, 825, 675))
brush(_p, [(806, 662), (810, 630), (808, 606), (799, 593), (785, 591), (774, 601), (769, 625), (771, 656)], LINE, 6.0)
lay(_flippers, _p, clip=_new_r)
FLIP_L_ALL = FLIP_L | _cap_l
FLIP_R_ALL = FLIP_R | _cap_r

# -- the ends of the scarf: carried on up under the knot, and the right one under the left one
_under_knot = pa.shrink(KNOT.astype(np.float32), 3) > 0.5
_end_l_top = _under_knot & ~ENDS & (poly(END_L_TOP) > 0.5)
_end_r_top = _under_knot & ~ENDS & (poly(END_R_TOP) > 0.5)
_end_r_under = END_L & SOLID & (poly(END_R_UNDER) > 0.5)
_ends = fill_from(CLEAN, END_L & SCARF & (LUM > 34), _end_l_top)
_new = _end_r_top | (_end_r_under & inside(END_L))
_end_r = fill_from(CLEAN, END_R & SCARF & (LUM > 34), _new)
# (Under the left end the right one is knitted too: its own stitches, from 27 units along.)
_knitted = _new & (YS > 690) & np.roll(END_R & SCARF & ~_new, -27, axis=1)
_end_r[_knitted] = np.roll(CLEAN, -27, axis=1)[_knitted]
_end_r[_new] *= 0.82                                  # it is in the other one's shadow there
END_L_ALL = END_L | _end_l_top
END_R_ALL = tucked(END_R, END_L) | _end_r_top | _end_r_under

# -- the feet: a short leg each, up into the body. (In the picture the feet come straight out
# from under the body. A leg is the foot's own colour, darker towards the top where the body
# shades it, with the foot's outline carried up its sides; the foot's upper edge is opened
# where the leg joins it, which the body's own line hides when the foot is in its place.)
_feet = CLEAN.copy()
_legs = {}
for _key, _foot, (_left, _right) in (("l", FOOT_L, LEG_L), ("r", FOOT_R, LEG_R)):
    _shape = poly([(_left[0][0] - 4, _left[0][1] - 4), (_left[1][0] - 4, _left[1][1] + 8), (_right[1][0] + 4, _right[1][1] + 8),
                   (_right[0][0] + 4, _right[0][1] - 4)]) > 0.5
    _new = _leg = _shape & BODY_ALL & SOLID
    _feet = fill_from(_feet, _foot & ~JOIN & (LUM > 75), _new, reach=(4, 8, 16, 32, 64), even=6)
    _top, _bottom = _left[0][1], _right[1][1]
    _x_left = np.interp(YS, [_left[0][1], _left[1][1]], [_left[0][0], _left[1][0]])
    _x_right = np.interp(YS, [_right[0][1], _right[1][1]], [_right[0][0], _right[1][0]])
    _across = (XS - _x_left) / (_x_right - _x_left)
    _round = 1.0 - 0.22 * np.clip(2 * _across - 1.15, -1, 1) ** 2          # rounded: darker at its sides, most on the left
    _feet[_new] *= (np.interp(YS, [_top, _bottom], [0.70, 0.97]) * _round)[_new][:, None]
    _p = pa.Paint((int(_left[0][0]) - 30, int(_top) - 20, int(_right[1][0]) + 30, int(_bottom) + 20))
    brush(_p, _left, LINE_WARM, 7.0)
    brush(_p, _right, LINE_WARM, 7.0)
    lay(_feet, _p, clip=_new)
    _legs[_key] = _leg

# ---------------------------------------------------------------- the parts
BODY_PIVOT = (455.0, 1050.0)              # the body swells and settles about its base
head = cut(_head, edge(HEAD_ALL), NECK, "head")
_tuft_mask = feather_in(edge(TUFT), TUFT_ROOT_ZONE, 3)
tuft = cut(CLEAN, _tuft_mask, TUFT_ROOT, "tuft")
# (Along the line it shares with the feet the body's edge is not softened: under a soft edge
# the feet would have to keep the picture's dark pixels, and that would leave a line across
# each ankle.)
_hard = (pa.grow(JOIN.astype(np.float32), 2) > 0.5) & FEET_BOTH & SOLID
body = cut(_body, np.where(_hard, BODY_ALL.astype(np.float32), edge(BODY_ALL)), BODY_PIVOT, "body")
# (Laid over the flippers; the body under it has the same pixels, so it leaves the soft outside edge to the body.)
band = cut(CLEAN, soften(BAND) * SOLID, BODY_PIVOT, "band")
knot = cut(CLEAN, edge(KNOT), BUTTON, "knot")
_flip_l_mask = feather_in(edge(FLIP_L_ALL), ARMPIT_ZONE, 3)
flipper_l = cut(_flippers, _flip_l_mask, FLIPPER_L_PIVOT, "flipper_l")
flipper_r = cut(_flippers, edge(FLIP_R_ALL), FLIPPER_R_PIVOT, "flipper_r")
# The line of the left flipper's inner edge near the shoulder, which the picture does not have
# (there the flipper runs into the body): laid over the flipper once it has lifted away.
flipper_l_line = brush(pa.Paint((170, 600, 215, 775)), [(196, 612), (196, 690), (195, 730), (191, 758)], LINE, 6.5, 6.0,
                       taper=0.0, taper_end=0.12).part(FLIPPER_L_PIVOT, "flipper_l_line")
end_l = cut(_ends, edge(END_L_ALL), BUTTON, "end_l")
end_r = cut(_end_r, edge(END_R_ALL), BUTTON, "end_r")
foot_l = cut(_feet, edge(tucked(FOOT_L, BODY) | _legs["l"]), FOOT_L_PIVOT, "foot_l")
foot_r = cut(_feet, edge(tucked(FOOT_R, BODY) | _legs["r"]), FOOT_R_PIVOT, "foot_r")
# With no leg, and their upper edges as the picture has them: for when it sits, feet out in front.
foot_l_bare = cut(CLEAN, edge(tucked(FOOT_L, BODY)), FOOT_L_PIVOT, "foot_l_bare")
foot_r_bare = cut(CLEAN, edge(tucked(FOOT_R, BODY)), FOOT_R_PIVOT, "foot_r_bare")
# The belly without the shadow that the scarf's ends cast on it, to lay over the body when the
# ends have flown up or swung far away (the shadow in the picture would be left behind).
_shadow = (poly(SHADOW_POLY) > 0.5) | ENDS
_shadow &= BODY_ALL & SOLID & ~BAND & (_belly_side[..., 0] > 0.5)
_lit = fill_from(_body, _visible & (LUM > 150) & ~(pa.grow(_shadow.astype(np.float32), 6) > 0.5), _shadow,
                 reach=(8, 16, 32, 64), even=8)
belly_lit = cut(_lit, pa.feather(pa.shrink(_shadow.astype(np.float32), 5), 5) * ~BAND, BODY_PIVOT, "belly_lit")

# ---------------------------------------------------------------- the face
# At rest the picture's face is untouched. What it can do besides is painted here, once: each
# eye half shut, shut, smiling, screwed up or with its lid lowered a little (a patch of the face
# with no eye in it, and the lid's line drawn on that in the lashes' own colour), and the beak
# open (its lower half is a part of its own, and the inside of the mouth is painted behind it).
LASH = (22, 10, 14)
EYES = {  # the middle of each eye, half its width and height, and which side its outer corner is on
    "l": dict(cx=353.0, cy=436.0, rx=67.0, ry=71.0, side=-1),
    "r": dict(cx=631.0, cy=434.0, rx=61.0, ry=70.0, side=1),
}


def _eye_mask(e):
    zone = ((XS - e["cx"]) / (e["rx"] * 1.5)) ** 2 + ((YS - e["cy"]) / (e["ry"] * 1.3)) ** 2 < 1
    return whole(flood(zone & (LUM < 170), [(e["cx"], e["cy"])]))


_eye_masks = {k: _eye_mask(e) for k, e in EYES.items()}
_eyes_wide = {k: pa.grow(m.astype(np.float32), 10) > 0.5 for k, m in _eye_masks.items()}
_no_eyes = fill_from(_head, HEAD & (LUM > 120) & ~_eyes_wide["l"] & ~_eyes_wide["r"], _eyes_wide["l"] | _eyes_wide["r"],
                     reach=(2, 4, 8, 16, 32, 64), even=4)


def _eye_point(e, s, v):
    """A point of an eye: s runs from -1 at its outer corner to 1 at its inner one, v from -1
    at its top to 1 at its bottom."""
    return (e["cx"] - e["side"] * s * e["rx"], e["cy"] + v * e["ry"])


def _lid(key, kind):
    """One eye in another state, as a part to lay over the head."""
    e = EYES[key]
    image = _no_eyes.copy()
    wide = _eyes_wide[key]
    box = (int(e["cx"] - 2.0 * e["rx"]), int(e["cy"] - 1.6 * e["ry"]), int(e["cx"] + 2.0 * e["rx"]), int(e["cy"] + 1.6 * e["ry"]))
    p = pa.Paint(box)
    steps = [i / 8 - 1 for i in range(17)]

    def arc(v_of_s, w, w_end=None, taper=0.3):
        brush(p, [_eye_point(e, s, v_of_s(s)) for s in steps], LASH, w, w_end, taper=taper, taper_end=taper, curved=False)

    mask = wide
    if kind == "closed":                  # asleep, or the middle of a blink: a curve that hangs down, with lashes
        arc(lambda s: 0.20 + 0.34 * (1 - s * s), 19.0, taper=0.4)
        brush(p, [_eye_point(e, -0.90, 0.24), _eye_point(e, -1.16, 0.10), _eye_point(e, -1.38, -0.08)], LASH, 12.0, 1.5, taper_end=0.5)
        for s0, v0, s1, v1 in ((-0.80, 0.34, -1.02, 0.60), (-0.50, 0.46, -0.66, 0.74)):
            brush(p, [_eye_point(e, s0, v0), _eye_point(e, s1, v1)], LASH, 8.0, 1.0, taper_end=0.6)
    elif kind == "happy":                 # a smile: a curve that arches up
        arc(lambda s: 0.30 - 0.52 * (1 - s * s) ** 0.9, 20.0, taper=0.4)
    elif kind == "squint":                # screwed up tight: > <
        brush(p, [_eye_point(e, -0.86, -0.50), _eye_point(e, 0.60, 0.04), _eye_point(e, -0.86, 0.56)], LASH, 17.0, taper=0.25,
              taper_end=0.25, curved=False)
    elif kind == "half":                  # the lid half way down: the top of the eye is covered
        def line(s):
            return -0.10 - 0.08 * (1 - s * s)
        arc(line, 17.0, taper=0.15)
        brush(p, [_eye_point(e, -0.93, -0.08), _eye_point(e, -1.16, -0.18), _eye_point(e, -1.38, -0.30)], LASH, 12.0, 1.5, taper_end=0.5)
        above = poly([_eye_point(e, s, line(s) + 0.04) for s in (-1.8, *steps, 1.8)] + [_eye_point(e, 1.8, -1.8), _eye_point(e, -1.8, -1.8)])
        mask = wide & (above > 0.5)
        image = np.where(mask[..., None], image, _head)        # below the lid the eye is the picture's
    elif kind == "low":                   # the lid lowered a little, across the top of the eye: a calm look down
        reach = 0.8                       # (it meets the eye's outline this far out each way)

        def line(s):
            u = min(max(s / reach, -1.0), 1.0)
            return -0.64 - 0.06 * (1 - u * u)
        across = [reach * s for s in steps]
        brush(p, [_eye_point(e, s, line(s)) for s in across], LASH, 15.0, taper=0.12, taper_end=0.12, curved=False)
        brush(p, [_eye_point(e, -0.97 * reach, line(-reach) + 0.02), _eye_point(e, -reach - 0.2, line(-reach) - 0.06),
                  _eye_point(e, -reach - 0.38, line(-reach) - 0.18)], LASH, 11.0, 1.5, taper_end=0.5)
        above = poly([_eye_point(e, s, line(s) + 0.04) for s in (-1.8, *across, 1.8)] + [_eye_point(e, 1.8, -1.8), _eye_point(e, -1.8, -1.8)])
        mask = wide & (above > 0.5)
        image = np.where(mask[..., None], image, _head)
    lay(image, p)
    return cut(image, soften(pa.grow(mask.astype(np.float32), 6) > 0.5, 3), NECK, f"{kind}_{key}")


LIDS = {(kind, key): _lid(key, kind) for kind in ("half", "closed", "happy", "squint", "low") for key in ("l", "r")}

# The beak: the dark line between its halves, read off the picture (the lower edge of the line).
MOUTH_LINE = [(436, 499), (444, 502.5), (450, 505.5), (456, 507.5), (462, 509.5), (468, 511.5), (474, 512.5), (480, 513.5),
              (486, 514.5), (492, 516.5), (498, 518.5), (504, 520.5), (510, 522.5), (516, 524.5), (522, 526.5), (528, 525.5),
              (534, 521.5), (540, 516.5), (546, 510.5), (552, 506.5), (558, 504.5), (566, 500)]
BEAK_CORNERS = (438.0, 564.0)
_lower = BEAK & (poly(MOUTH_LINE + [(566, 560), (436, 560)]) > 0.5)
beak_lower = cut(_head, soften(_lower), NECK, "beak_lower")
beak_upper = cut(_head, soften(BEAK & ~_lower), NECK, "beak_upper")
MOUTH = (76, 20, 26)                      # the inside of the beak
TONGUE = (222, 112, 108)
GAPE = 30.0                               # how far the lower half drops when the beak is wide open (units)


def beak_drop(x, gape):
    """How far the lower half of the beak has dropped at x: all of `gape` in the middle, nothing
    at the corners, where it is hinged."""
    x0, x1 = BEAK_CORNERS
    return gape * math.sin(math.pi * min(max((x - x0) / (x1 - x0), 0.0), 1.0)) ** 0.75


def open_mouth(gape):
    """The inside of the open beak: the dark gap between the line of the mouth and the lower
    half where it has dropped to, with a little tongue when it is wide."""
    box = (430, 490, 572, 590)
    line = MOUTH_LINE[1:-1]
    shape = [(x, y - 3.0) for x, y in line] + [(x, y + beak_drop(x, gape) + 3.0) for x, y in line][::-1]
    inside_ = pa.Paint(box).polygon(shape, MOUTH)
    if gape > 10:
        inside_.ellipse(507, 521 + gape, 25, 2 + 0.3 * gape, TONGUE)
        hole = pa.Paint(box).polygon(shape, (255, 255, 255))
        inside_.image.putalpha(ImageChops.multiply(inside_.image.getchannel("A"), hole.image.getchannel("A")))
    return inside_.part(NECK, "mouth")

# ---------------------------------------------------------------- soft parts: the tuft and the scarf's ends


def swayed_tuft(left, middle, right, stretch=1.0):
    """The tuft with each of its three feathers turned about the root (degrees, clockwise), and
    all of them drawn out longer or shorter. Where they grow from nothing moves, so it stays
    joined to the head; between the feathers one turn shades into the next."""
    if abs(left) < 0.02 and abs(middle) < 0.02 and abs(right) < 0.02 and abs(stretch - 1.0) < 0.002:
        return tuft
    rx, ry = TUFT_ROOT

    def source(x, y):
        dx, dy = x - rx, y - ry
        r = math.hypot(dx, dy)
        if r < 1.0 or dy > 30:
            return (x, y)
        way = math.degrees(math.atan2(dx, -dy))               # 0 is straight up
        to_left, to_right = smooth(-way, 24, 38), smooth(way, 22, 36)
        angle = left * to_left + right * to_right + middle * (1 - to_left - to_right)
        far = smooth(r, 18, 120)
        a = math.radians(-angle * far)
        k = 1.0 / (1.0 + (stretch - 1.0) * far)
        c, s = math.cos(a) * k, math.sin(a) * k
        return (rx + dx * c - dy * s, ry + dx * s + dy * c)

    reach = max(abs(left), abs(middle), abs(right))
    return tuft.warped(source, pad=int(4 + 3.2 * reach + 190 * max(stretch - 1.0, 0.0)), cells=12)


def hung(part, swing, tassels, top, hem, bottom, ripple=0.0, phase=0.0):
    """An end of the scarf swung sideways: held at `top`, pushed over by `swing` units at
    `bottom`, more and more the further down; the tassels below `hem` by `tassels` units more.
    `ripple` adds a wave along it (for when it streams in the wind)."""
    if abs(swing) < 0.05 and abs(tassels) < 0.05 and abs(ripple) < 0.05:
        return part

    def source(x, y):
        t = min(max((y - top) / (bottom - top), 0.0), 1.2)
        u = min(max((y - hem) / (bottom - hem), 0.0), 1.2)
        return (x - swing * t ** 1.6 - tassels * u ** 1.4 - ripple * t * math.sin(7.0 * t + phase), y)

    room = int(abs(swing) * 1.4 + abs(tassels) * 1.3 + abs(ripple) * 1.2) + 4
    return part.warped(source, pad=room, cells=12)


def flexed(part, pivot, bend):
    """A flipper with its tip bent sideways by `bend` units (it lags behind a flap)."""
    if abs(bend) < 0.05:
        return part
    return part.bent(dx=bend, start=pivot[1] + 70, length=230, power=1.8)


# ---------------------------------------------------------------- one frame
VIEW = (-1000.0, -1400.0, 2300.0, 1500.0)   # left, top, width, height of the scene, in units from the feet
DENSITY = 0.245                           # saved pixels per unit: the picture is about four times the size of a frame

BASE = dict(
    x=0.0, y=0.0,                         # where it stands, from its usual place (units; up is negative)
    lean=0.0, pivot=None,                 # the whole of it turned (degrees, clockwise), about its feet or about `pivot`
    squash=0.0,                           # squashed down and out, about the floor (0.1: a tenth shorter)
    width=1.0,                            # its width: a card turn squeezes this through 0 (-1: turned round)
    breath=0.0,                           # the body swollen with a breath, 0 to 1
    head=0.0, nod=0.0, head_x=0.0,        # the head tipped about the neck (degrees), sunk (units) and moved across
    eyes="open",                          # or "half", "closed", "happy", "squint", "low"; or a pair (left, right)
    beak=0.0,                             # the beak open, 0 to 1
    flipper_l=0.0, flipper_r=0.0,         # each flipper swung out and up from where it hangs (degrees; negative: in, over the belly)
    flex_l=0.0, flex_r=0.0,               # their tips bent (units): springs give them this, lagging behind a flap
    shoulder_l=(0.0, 0.0), shoulder_r=(0.0, 0.0),   # the shoulders moved (they are hidden under the scarf)
    front_l=False, front_r=False,         # a flipper brought in front of the hanging ends of the scarf
    grip_r=None,                          # or a point of the scene (units): the right flipper's hand is held there, whatever
                                          # the rest does (it is turned to reach, and its shoulder slid a little: see reach())
    foot_l=(0.0, 0.0, 0.0), foot_r=(0.0, 0.0, 0.0),  # each foot moved (across, down) and turned (degrees)
    feet_follow=False,                    # the feet lean and squash with the body (in the air, lying down)
    feet_front=False,                     # the feet out in front of the body (sitting)
    tuft=(0.0, 0.0, 0.0), tuft_long=1.0,  # the three feathers turned (degrees), and drawn out
    scarf=(0.0, 0.0), tassels=(0.0, 0.0),  # the two ends swung (units at the bottom), and their tassels further
    scarf_turn=0.0, ripple=0.0, ripple_at=0.0,  # both ends turned about the knot (degrees), and rippling
    shade=1.0,                            # how much of the ends' shadow on the belly is left (it goes when they fly up)
    hang=1.0,                             # how much the scarf's ends hang plumb when it leans (0 lying down and in the air)
    still=0.0,                            # 1: nothing stirs on its springs (so that a clip can come round to the picture itself)
    behind=(), between=(), before=(),     # other things to draw: behind it, under its flippers' tips, in front (see things())
    in_beak=(),                           # ... and held in the beak
)


# The right flipper's "hand": the middle of it, a little way up from its tip. In the fishing
# clips it holds the rod there, and the app draws a fist over it.
HAND_R = (797.0, 852.0)


def reach(chest, grip, shoulder, flex):
    """How the right flipper holds its hand at `grip` (a point of the scene) when the body is
    where `chest` puts it: the flipper turned to point there, and its shoulder (hidden under the
    scarf) slid along it by the little that is left over. Returns (the shoulder moved, the
    flipper's turn as `flipper_r`). `flex` is the pose's flex_r, which bends the tip aside."""
    bent = min(max((HAND_R[1] - (FLIPPER_R_PIVOT[1] + 70)) / 230, 0.0), 1.5) ** 1.8     # (as flexed() bends it)
    hx, hy = HAND_R[0] - flex * bent, HAND_R[1]
    qx, qy = pa.apply(np.linalg.inv(chest), grip)          # the grip, as the body sees it
    px, py = FLIPPER_R_PIVOT
    dx, dy = qx - px - shoulder[0], qy - py - shoulder[1]
    far = math.hypot(dx, dy)
    slide = far - math.hypot(hx - px, hy - py)
    turned = (math.degrees(math.atan2(dy, dx) - math.atan2(hy - py, hx - px)) + 180.0) % 360.0 - 180.0
    return (shoulder[0] + slide * dx / far, shoulder[1] + slide * dy / far), -turned


def rig(pose):
    """Where a pose puts each part: a matrix for the feet's floor ("stand"), the whole figure
    ("root"), the body ("chest"), the head ("neck"), each flipper and the scarf's ends."""
    p = {**BASE, **pose}
    q = p["squash"]
    pivot = FEET if p["pivot"] is None else p["pivot"]
    # (Edge on in a card turn it keeps a sliver of its width: pa.Scene cannot draw a part of no width.)
    width = p["width"] if abs(p["width"]) > 0.03 else math.copysign(0.03, p["width"])
    stand = pa.move(p["x"], p["y"]) @ pa.scale(width, 1.0, about=FEET)
    root = stand @ pa.turn(p["lean"], pivot) @ pa.scale(1 + 0.6 * q, 1 - q, about=FEET)
    chest = root @ pa.scale(1 + 0.014 * p["breath"], 1 + 0.008 * p["breath"], about=BODY_PIVOT)
    shoulder_r, flipper_r = p["shoulder_r"], p["flipper_r"]
    if p["grip_r"] is not None:
        shoulder_r, flipper_r = reach(chest, p["grip_r"], shoulder_r, p["flex_r"])
    return dict(
        stand=stand, root=root, chest=chest,
        ground=root if p["feet_follow"] else stand @ pa.scale(1 + 0.3 * q, 1.0, about=FEET),
        neck=chest @ pa.move(p["head_x"], p["nod"]) @ pa.turn(p["head"], NECK),
        arm_l=chest @ pa.move(*p["shoulder_l"]) @ pa.turn(p["flipper_l"], FLIPPER_L_PIVOT),
        arm_r=chest @ pa.move(*shoulder_r) @ pa.turn(-flipper_r, FLIPPER_R_PIVOT),
        tie=chest @ pa.turn(p["scarf_turn"], BUTTON),
    )


def things(items, m):
    """The other things of a pose, ready to draw: each is (part, matrix, how solid), or a
    function that is given the pose's matrices (see rig()) and returns a list of those, for
    things that are held or that sit on Pebble."""
    for item in items:
        for part, matrix, alpha in (item(m) if callable(item) else [item]):
            # (Nothing that has shrunk or faded to nothing: pa.Scene cannot draw a part of no size.)
            if alpha > 0.004 and abs(matrix[0, 0] * matrix[1, 1] - matrix[0, 1] * matrix[1, 0]) > 1e-6:
                yield part, matrix, min(alpha, 1.0)


def render(pose, density=DENSITY):
    """One frame: Pebble in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    m = rig(p)
    scene = pa.Scene(VIEW, density, FEET, smooth=1 if density >= 1 else 2)
    for part, matrix, alpha in things(p["behind"], m):
        scene.draw(part, matrix, alpha)

    def feet(right, left):
        for part, (dx, dy, a) in ((right, p["foot_r"]), (left, p["foot_l"])):
            scene.draw(part, m["ground"] @ pa.move(dx, dy) @ pa.turn(a, part.pivot))

    if not p["feet_front"]:
        feet(foot_r, foot_l)
    scene.draw(head, m["neck"])
    eyes = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    for key, kind in zip(("l", "r"), eyes):
        if kind != "open":
            scene.draw(LIDS[(kind, key)], m["neck"])
    scene.draw(swayed_tuft(*p["tuft"], stretch=p["tuft_long"]), m["neck"])
    scene.draw(body, m["chest"])
    if p["shade"] < 0.995:
        scene.draw(belly_lit, m["chest"], 1.0 - p["shade"])
    if p["feet_front"]:
        feet(foot_r_bare, foot_l_bare)

    def flipper(side):
        if side == "r":
            scene.draw(flexed(flipper_r, FLIPPER_R_PIVOT, -p["flex_r"]), m["arm_r"])
            return
        scene.draw(flexed(flipper_l, FLIPPER_L_PIVOT, p["flex_l"]), m["arm_l"])
        # Near the shoulder the picture runs this flipper into the body, with no line between
        # them. As it lifts away from the body, the line of its inner edge is drawn in.
        lifted = smooth(abs(p["flipper_l"]), 4.0, 20.0)
        if lifted > 0:
            scene.draw(flexed(flipper_l_line, FLIPPER_L_PIVOT, p["flex_l"]), m["arm_l"], lifted)

    if not p["front_r"]:
        flipper("r")
    if not p["front_l"]:
        flipper("l")
    ends = (hung(end_r, p["scarf"][1], p["tassels"][1], 692, 866, 925, p["ripple"], p["ripple_at"] + 1.3),
            hung(end_l, p["scarf"][0], p["tassels"][0], 692, 902, 966, p["ripple"], p["ripple_at"]))
    if p["front_l"] or p["front_r"]:      # the ends, then what the flipper holds and the flipper over them, then the scarf over its shoulder
        for part in ends:
            scene.draw(part, m["tie"])
        for part, matrix, alpha in things(p["between"], m):
            scene.draw(part, matrix, alpha)
        if p["front_r"]:
            flipper("r")
        if p["front_l"]:
            flipper("l")
        scene.draw(band, m["chest"])
    else:
        for part, matrix, alpha in things(p["between"], m):
            scene.draw(part, matrix, alpha)
        scene.draw(band, m["chest"])
        for part in ends:
            scene.draw(part, m["tie"])
    scene.draw(knot, m["chest"])

    # The beak goes over the scarf (when the head sinks into it). Open, its lower half drops,
    # hinged at the corners, and the inside of the mouth shows behind it.
    gape = GAPE * p["beak"]
    if gape > 0.3:
        scene.draw(open_mouth(gape), m["neck"])
        for part, matrix, alpha in things(p["in_beak"], m):
            scene.draw(part, matrix, alpha)
        scene.draw(beak_lower.warped(lambda x, y: (x, y - beak_drop(x, gape)), pad=int(gape) + 3, cells=10), m["neck"])
    else:
        scene.draw(beak_lower, m["neck"])
    scene.draw(beak_upper, m["neck"])

    for part, matrix, alpha in things(p["before"], m):
        scene.draw(part, matrix, alpha)
    return scene.picture()


# ---------------------------------------------------------------- the things in its clips
# Painted from shapes with chibi_art's Canvas, in the picture's colours and with its dark line,
# each once, as a part with its middle at (0, 0); a clip puts one down with a matrix.
SNOW, SNOW_SHADE, SNOW_LINE = (250, 252, 255), (206, 218, 244), (118, 134, 182)
HEART, HEART_SHADE = (240, 96, 112), (190, 56, 80)
STONE, STONE_SHADE, STONE_LIGHT, STONE_BAND = (142, 154, 178), (84, 94, 132), (190, 200, 216), (238, 242, 248)
FISH, FISH_SHADE, FISH_LIGHT, FISH_FIN = (142, 184, 214), (84, 122, 170), (230, 244, 250), (232, 124, 92)
BUBBLE = (190, 222, 250)
WARM_LIGHT = (240, 240, 212)              # the pale light along Pebble's lit edge


def prop(half_width, half_height, draw, name):
    """Something painted on a Canvas that reaches `half_width` and `half_height` units each way
    from its middle, as a part."""
    cv = art.Canvas(-half_width, -half_height, 2 * half_width, 2 * half_height, 1.0)
    draw(cv)
    return pa.Part(Image.fromarray(cv.picture(), "RGBA"), (-half_width, -half_height), (0.0, 0.0), name)


def _stone(cv):
    """Pebble's treasure: a smooth stone with a pale band round it."""
    shape = spline([(-74, 6), (-58, -36), (-14, -56), (36, -50), (70, -18), (72, 18), (46, 48), (-6, 56), (-52, 44)], n=8)
    m = cv.fill(shape, STONE, line=LINE, width=6.0)
    cv.gradient(m, STONE_LIGHT, STONE, (34, -56), (-20, 30), alpha=0.9)
    cv.soft(m, art.oval(-30, 36, 56, 22, 14), STONE_SHADE, blur=9, alpha=0.8)
    cv.paint(cv.mask(art.ribbon(spline([(-80, -10), (-34, 8), (18, 6), (78, -14)], closed=False, n=8), 15, 11)) & m, STONE_BAND, 0.92)
    cv.shade(m, STONE_SHADE, depth=9, soft=3.0, alpha=0.5)
    cv.shade(m, RIM, depth=3.2, soft=1.0, alpha=0.55)
    cv.rim(m, WARM_LIGHT, depth=4.0, alpha=0.75, inset=3.0)
    cv.soft(m, art.oval(26, -30, 22, 8, -24), (255, 255, 255), blur=1.5, alpha=0.95)
    cv.within(m, art.oval(52, -9, 5, 4), (255, 255, 255), alpha=0.9)
    for x, y in ((-40, -16), (-8, 34), (34, 26)):
        cv.within(m, art.oval(x, y, 3.2, 2.6), STONE_SHADE, alpha=0.6)


def _fish(cv):
    """A plump silver-blue fish with coral fins, nose to the left."""
    def P(x, y):
        return (x * 4.2, y * 4.2)
    tail = cv.fill(spline([P(19, 0), P(35, -12), P(31, 0), P(35, 12)], n=5), FISH_FIN, line=LINE, width=5.5)
    cv.shade(tail, art.mix(FISH_FIN, LINE, 0.4), depth=9, soft=3)
    cv.fill(spline([P(-6, -9), P(4, -17), P(12, -8)], n=5), FISH_FIN, line=LINE, width=5.5)          # the fin on its back
    m = cv.fill(spline([P(-25, 0), P(-11, -11.5), P(11, -9.5), P(24, 0), P(11, 9.5), P(-11, 10.5)], n=8), FISH, line=LINE, width=6.0)
    cv.gradient(m, FISH_LIGHT, FISH, P(0, 12), P(0, -2), alpha=0.9)                                    # a pale belly
    cv.shade(m, FISH_SHADE, depth=13, soft=4, alpha=0.7)
    scales = [art.arc(x * 4.2, y * 4.2, 15, 18, -70, 70, n=7) for x, y in ((-2, -3), (5, -3), (12, -2.5), (1.5, 2), (8.5, 2))]
    for sc in scales:
        cv.paint(cv.mask(art.ribbon(sc, 4.0)) & m, FISH_SHADE, 0.6)
    cv.soft(m, art.oval(-12, -27, 46, 7, -5), (255, 255, 255), blur=2, alpha=0.9)
    cv.stroke(spline([P(-10, -7.5), P(-12.5, 0), P(-10, 7.5)], closed=False, n=5), LINE, 4.0, alpha=0.7)
    cv.fill(spline([P(-5, 3), P(2, 9.5), P(4, 3.5)], n=4), FISH_FIN, line=LINE, width=4.5)             # a little fin at its side
    cv.paint(cv.mask(art.oval(-71, -9, 13.5, 13.5)), LINE)
    cv.paint(cv.mask(art.oval(-74, -13, 5, 5)), (255, 255, 255))


def _heart(cv):
    pts = [(0, 54), (-36, 17), (-50, -7), (-41, -32), (-19, -38), (0, -21), (19, -38), (41, -32), (50, -7), (36, 17)]
    m = cv.mask(spline(pts, n=6))
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, HEART)
    cv.shade(m, HEART_SHADE, depth=10, soft=3)
    cv.soft(m, art.oval(-22, -16, 13, 7, -30), (255, 228, 232), blur=1.5, alpha=0.95)


def _flake(r):
    def draw(cv):
        arms = []
        for k in range(6):
            a = math.radians(60 * k)
            c, s = math.cos(a), math.sin(a)
            arms.append([(0, 0), (r * c, r * s)])
            if r >= 30:                                       # a big one gets little branches
                for side in (-1, 1):
                    b = math.radians(60 * k + side * 50)
                    arms.append([(r * 0.58 * c, r * 0.58 * s), (r * 0.58 * c + r * 0.34 * math.cos(b), r * 0.58 * s + r * 0.34 * math.sin(b))])
        w = max(3.6, r * 0.17)
        for arm in arms:
            cv.stroke(arm, SNOW_LINE, w + 5.0)
        cv.paint(cv.mask(art.oval(0, 0, w / 2 + 4.5, w / 2 + 4.5)), SNOW_LINE)
        for arm in arms:
            cv.stroke(arm, SNOW, w)
        cv.paint(cv.mask(art.oval(0, 0, w * 0.9, w * 0.9)), SNOW)
    return draw


def _bubble(cv):
    """The sleepy bubble at its beak."""
    ring = art.oval(0, 0, 60, 58)
    m = cv.mask(ring)
    cv.paint(m, BUBBLE, 0.5)
    cv.shade(m, (120, 160, 214), depth=14, soft=4, alpha=0.45)
    cv.stroke(ring, (70, 96, 150), 5.0, closed=True, alpha=0.9)
    cv.soft(m, art.oval(-22, -24, 17, 10, -32), (255, 255, 255), blur=1.5, alpha=0.95)
    cv.within(m, art.oval(22, 24, 6, 5), (255, 255, 255), alpha=0.8)


def _exclaim(cv):
    bar = [(-12, -66), (16, -66), (7, 10), (-4, 10)]
    m = cv.mask(spline(bar, n=4)) | cv.mask(art.oval(0, 40, 13, 12))
    cv.paint(m.grown(cv.units(5.0)), LINE)
    cv.paint(m, (255, 226, 130))
    cv.rim(m, (255, 255, 240), depth=3.5)


def _heap(cv):
    """A heap of snow, to pat into shape."""
    shape = spline([(-150, 96), (-140, 30), (-96, -40), (-30, -84), (40, -80), (104, -34), (142, 34), (150, 96)], closed=False, n=8)
    m = cv.mask(shape + [(150, 100), (-150, 100)])
    cv.paint(m.grown(cv.units(5.5)), SNOW_LINE)
    cv.paint(m, SNOW)
    cv.shade(m, SNOW_SHADE, depth=26, soft=9)
    cv.rim(m, (255, 255, 255), depth=6)
    for x, y in ((-70, 20), (40, -30), (84, 50)):
        cv.within(m, art.oval(x, y, 5, 4), SNOW_SHADE)


def _streak(cv):
    """A streak of sprayed snow behind a slide."""
    cv.brush([(-150, 0), (150, 0)], SNOW_LINE, 13.0, 26.0, taper=0.5, taper_end=0.0, alpha=0.85)
    cv.brush([(-136, 0), (144, 0)], SNOW, 5.0, 16.0, taper=0.5, taper_end=0.0)


stone = prop(92, 74, _stone, "stone")
fish = prop(160, 84, _fish, "fish")
heart = prop(64, 66, _heart, "heart")
flake = prop(26, 26, _flake(17), "flake")
big_flake = prop(54, 54, _flake(44), "big_flake")
bubble = prop(68, 66, _bubble, "bubble")
exclaim = prop(34, 80, _exclaim, "exclaim")
heap = prop(166, 110, _heap, "heap")
streak = prop(160, 22, _streak, "streak")
star = prop(46, 46, lambda cv: art.sparkle(cv, 0, 0, 40, (255, 255, 255), SNOW_LINE), "star")
gold_star = prop(46, 46, lambda cv: art.sparkle(cv, 0, 0, 40, (255, 240, 170), LINE), "gold_star")
puffs = [prop(100, 92, lambda cv, k=k: art.puff(cv, 0, 0, 70, SNOW, SNOW_LINE, seed=k, shade=SNOW_SHADE), f"puff{k}") for k in range(3)]

SNOWMAN_SIZE = 0.42


def _snowman():
    """The little snow penguin of Snow Day: Pebble's own picture turned to snow (its lines pale
    blue, its eyes coal), all but its scarf and its beak, and made small."""
    light = (LUM / 255.0)[..., None]
    snow = np.array(SNOW_LINE, np.float32) + (255.0 - np.array(SNOW_LINE, np.float32)) * light ** 0.42
    coal = np.array((46, 50, 78), np.float32) + (np.array((206, 214, 236), np.float32) - np.array((46, 50, 78), np.float32)) * light
    own = (SCARF | BEAK)[..., None]
    eyes = (_eye_masks["l"] | _eye_masks["r"])[..., None]
    rgb = np.where(own, CLEAN, np.where(eyes, coal, snow))
    rgb = carried_on(rgb, SOLID)
    whole_ = Image.fromarray(np.clip(np.rint(np.dstack([rgb, ALPHA * 255.0])), 0, 255).astype(np.uint8), "RGBA")
    size = (int(round(W * SNOWMAN_SIZE)), int(round(H * SNOWMAN_SIZE)))
    small = whole_.resize(size, Image.LANCZOS)
    return pa.Part(small, (-FEET[0] * SNOWMAN_SIZE, -FEET[1] * SNOWMAN_SIZE), (0.0, 0.0), "snowman")


snowman = _snowman()


def cloud(part, x, y, size, life, strength=1.0):
    """A puff of snow at a moment of its short life (0 to 1): it swells quickly and then shrinks
    away, fading only at the very end (snow stays white; it does not thin out like smoke)."""
    swell = smooth(life, 0.0, 0.2) * (1 - 0.75 * smooth(life, 0.3, 1.0))
    return put(part, x, y, 0.0, size * swell, strength * (1 - smooth(life, 0.8, 1.0)))


def put(part, x, y, turn=0.0, size=1.0, alpha=1.0, wide=None):
    """A thing put down with its middle at (x, y), turned and sized: an entry for a pose's
    `behind`, `between`, `before` or `in_beak`."""
    return (part, pa.move(x, y) @ pa.turn(turn) @ pa.scale(size if wide is None else wide, size), alpha)


# ---------------------------------------------------------------- moving it about
def hop(t, start, air, height, crouch=0.07, wind=0.16, land=0.2):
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
    """Follow-through, on springs: the three feathers of the tuft trail behind the head's
    movements and are drawn out as it drops; the ends of the scarf hang plumb when Pebble leans
    and swing on after it stops, their tassels later still; the tips of the flippers bend
    behind a flap; and the head and the flippers sink and bob when it lands. A pose's own
    values for these are added to what the springs give."""
    full = [{**BASE, **p} for p in poses]
    side = [math.copysign(1.0, p["width"]) for p in full]
    vx = rate([p["x"] for p in full], fps, loops)
    vy = rate([p["y"] for p in full], fps, loops)
    ay = rate(vy, fps, loops)
    lean = [math.radians(v) for v in rate([p["lean"] * p["hang"] for p in full], fps, loops)]
    tip = [math.radians(v) for v in rate([p["head"] for p in full], fps, loops)]
    top = [(a * b + 940 * c + 440 * d + e) for a, b, c, d, e in zip(vx, side, lean, tip, rate([p["head_x"] for p in full], fps, loops))]
    out = [dict(p) for p in poses]

    feathers = [art.settle([clamp(-0.011 * gain * v, -16, 16) for v in top], fps, hz, 0.28, loops)
                for gain, hz in ((1.25, 2.5), (1.0, 3.0), (1.15, 3.5))]
    longer = art.settle([clamp(0.0004 * v, -0.2, 0.28) for v in vy], fps, 3.0, 0.3, loops)
    plumb = [clamp(4.6 * p["lean"] * p["hang"] - 0.03 * (a * b + 470 * c), -90, 90) for p, a, b, c in zip(full, vx, side, lean)]
    ends = [art.settle(plumb, fps, hz, 0.3, loops) for hz in (1.6, 1.35)]
    late = [art.settle(plumb, fps, hz, 0.3, loops) for hz in (1.1, 0.95)]
    sink = art.settle([clamp(-v / 420.0, -30, 60) for v in ay], fps, 3.3, 0.42, loops)   # a weight on a spring, shaken by the body
    bend = {k: art.settle([clamp(-0.045 * v, -28, 28) for v in rate([p[k] for p in full], fps, loops)], fps, 5.0, 0.45, loops)
            for k in ("flipper_l", "flipper_r")}
    for i, (o, p) in enumerate(zip(out, full)):
        still = p["still"]       # 1 where the clip says nothing may stir (so that it comes round to the picture itself)
        k = 1.0 - still
        o["tuft"] = tuple(p["tuft"][j] + k * feathers[j][i] for j in range(3))
        o["tuft_long"] = p["tuft_long"] + k * longer[i]
        o["scarf"] = tuple(p["scarf"][j] + k * ends[j][i] for j in range(2))
        o["tassels"] = tuple(p["tassels"][j] + k * 0.8 * (late[j][i] - ends[j][i]) for j in range(2))
        o["nod"] = p["nod"] + k * clamp(sink[i], -8, 20)
        o["flipper_l"] = p["flipper_l"] - k * 1.1 * clamp(sink[i], -10, 16)
        o["flipper_r"] = p["flipper_r"] - k * 1.1 * clamp(sink[i], -10, 16)
        o["flex_l"] = p["flex_l"] + k * bend["flipper_l"][i]
        o["flex_r"] = p["flex_r"] + k * bend["flipper_r"][i]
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
    """Standing about: it breathes, its tuft and the ends of its scarf stir, it blinks; it tips
    its head to one side, hops twice for joy with its flippers out, and tips its head the other
    way, curious. (The clip comes round to the picture itself.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    a = 2 * math.pi * t / 8.0
    p = dict(breath=breath, nod=-2.5 * breath, flipper_l=2.5 * breath, flipper_r=2.0 * breath,
             tuft=(1.8 * math.sin(2 * a), 1.3 * math.sin(3 * a), -1.6 * math.sin(2 * a)),
             scarf=(6.0 * math.sin(a) * math.sin(2 * a), 4.5 * math.sin(2 * a)),
             still=1.0 - smooth(t, 0.0, 0.4) * (1 - smooth(t, 7.6, 8.0)))
    aside = bump(t, 1.7, 0.4, 0.8, 0.4)                   # a look to one side
    p["head"] = -5.5 * aside
    p["lean"] = -1.6 * aside
    p["flipper_r"] += 9 * aside
    y1, q1 = hop(t, 3.3, 0.4, 54, crouch=0.09, wind=0.3)  # a crouch, and two hops for joy
    y2, q2 = hop(t, 3.8, 0.4, 46, wind=0.1)
    p["y"], p["squash"] = y1 + y2, q1 + q2
    up = clamp(-(y1 + y2) / 50)
    out = smooth(t, 3.25, 3.4) * (1 - smooth(t, 4.3, 4.5))           # its flippers: pressed in for the crouch, out from the take-off
    for side in ("flipper_l", "flipper_r"):
        p[side] += (14 + 34 * up) * out - 5 * bump(t, 3.0, 0.2, 0.05, 0.1)
    glee = bump(t, 3.05, 0.1, 1.25, 0.15)                 # its face, from the crouch to the last landing
    if glee > 0:
        p["eyes"], p["beak"] = "happy", 0.45 * glee
    curious = bump(t, 5.2, 0.4, 1.3, 0.45)                # head on one side, a flipper lifted
    p["head"] += 7.0 * curious
    p["lean"] += 2.2 * curious
    p["flipper_l"] += 13 * curious
    e = blink(t, (1.2, 6.1, 7.3))
    if e:
        p["eyes"] = e
    return p


# The app moves a walking buddy 0.55 of its height every second, and its height is that of the
# idle clip's frames: 1171 units with the hops in it, so 644 units a second. A foot on the floor
# has to go back under the body exactly that fast, or it would seem to slip.
WALK_SPEED = 644.0                        # units a second
WALK_PERIOD = 0.5                         # seconds for a step with each foot
STRIDE = WALK_SPEED * WALK_PERIOD / 4     # how far each foot goes forward and back (units)


def walk(t):
    """A waddle to the right, sideways as a penguin seen from the front must go: the foot in
    front steps out, the body rocks over it, the other foot is brought up to it. Each foot is
    flat and still on the floor while the other is lifted, and the flippers are out for balance."""
    w = 2 * math.pi * t / WALK_PERIOD
    s = math.sin(w)
    # The body lifts as it rocks over each foot, and sinks a little when its feet are far apart.
    rise = 12 * abs(s) - 10 * max(0.0, -math.cos(w)) ** 2

    def foot(phase):                      # the first half on the floor, going back; then lifted, swinging forward
        phase %= 1.0
        if phase < 0.5:
            return (STRIDE * (1 - 4 * phase) - 10, rise, 0.0)
        u = (phase - 0.5) * 2
        return (STRIDE * (2 * smooth(u, 0, 1) - 1) - 10, rise - 36 * math.sin(math.pi * u), 9 * math.sin(math.pi * u))

    return dict(lean=3.0 - 5.5 * s, y=-rise, squash=0.022 * math.cos(2 * w), head=1.9 * s, nod=1.5 * math.cos(2 * w),
                flipper_l=17 - 11 * s, flipper_r=17 + 11 * s, foot_l=foot(t / WALK_PERIOD), foot_r=foot(t / WALK_PERIOD + 0.5),
                scarf=(-16.0, -12.0), tuft=(-3.0, -4.0, -5.0))


# Sat down on its bottom, feet out in front.
SEAT = dict(y=46.0, squash=0.05, feet_front=True, foot_l=(-44.0, -46.0, 15.0), foot_r=(36.0, -46.0, -13.0))
BEAK_TIP = (506.0, 524.0)                 # the middle of the beak's front edge
HOLD = (70.0, 922.0)                      # where the left flipper holds a thing: just past its tip
FLOOR = float(FEET[1])


def held(part, turn=0.0, size=1.0, at=HOLD, arm="arm_l"):
    """Something held in a flipper (the left one, unless told): its middle a little way past
    the flipper's tip, wherever that goes."""
    return lambda m: [put(part, *pa.apply(m[arm], at), turn, size)]


def sitting(t):
    """Sat down with its smooth stone: it holds it against its belly and looks at it, lifts it
    up beside its head to admire it (it twinkles), brings it back and polishes it on its belly,
    then wriggles its feet, pleased."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0)
    up = smooth(t, 1.3, 1.95) * (1 - smooth(t, 3.2, 3.85))        # the stone lifted up
    p = dict(SEAT, breath=breath, front_l=True, flipper_l=lerp(-47, 112, up), shoulder_l=(lerp(40.0, 0.0, up), 0.0),
             flipper_r=3 + 2 * breath, head=-2.5 - 5.0 * up, nod=7.0 - 9.0 * up - 2.0 * breath, lean=-1.5 * up)
    before = []
    if up > 0.9:
        p["beak"] = 0.35 * bump(t, 2.05, 0.2, 0.75, 0.3)   # oh!
        x, y = pa.apply(rig(p)["arm_l"], HOLD)
        for dx, dy, size, part, lag in ((-84, -70, 1.25, gold_star, 0.0), (86, -44, 0.9, star, 0.22), (-40, 86, 0.8, gold_star, 0.42)):
            a = bump(t, 2.05 + lag, 0.15, 0.25, 0.3)
            if a > 0:
                before.append(put(part, x + dx, y + dy, 40 * a, size * (0.45 + 0.55 * a), a))
    polish = bump(t, 3.95, 0.15, 0.75, 0.15)                     # rubbed on its belly
    if polish > 0:
        rub = math.sin(2 * math.pi * 4 * t)
        p["flipper_l"] += 7 * rub * polish
        p["lean"] += 1.2 * rub * polish
        p["nod"] += 2 * polish
    wriggle = bump(t, 4.95, 0.15, 0.5, 0.2)                      # its feet
    k = math.sin(2 * math.pi * 3 * t) * wriggle
    p["foot_l"] = (SEAT["foot_l"][0], SEAT["foot_l"][1] - 9 * max(k, 0), SEAT["foot_l"][2] + 16 * k)
    p["foot_r"] = (SEAT["foot_r"][0], SEAT["foot_r"][1] - 9 * max(-k, 0), SEAT["foot_r"][2] + 16 * k)
    p["beak"] = max(p.get("beak", 0.0), 0.3 * wriggle)
    # A smile from the polishing to the end of the wriggle; then its eyes open again, in steps.
    p["eyes"] = "happy" if 3.95 <= t < 5.62 else ("closed" if t < 5.7 else ("half" if t < 5.79 else "open")) if t >= 3.95 else "open"
    e = blink(t, (0.75,))
    if e:
        p["eyes"] = e
    p["between"] = (held(stone, turn=lerp(-10.0, 16.0, up)),)
    p["before"] = tuple(before)
    return p


def asleep(t):
    """Asleep sitting up, hugging its stone, its head sunk into its scarf and nodding as it
    breathes, a sleepy bubble swelling and shrinking at its beak. (The app adds the Zs.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    late = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 0.5) / 4.0)
    size = 0.25 + 0.75 * breath
    return dict(SEAT, breath=breath, eyes="closed", head=4.5 - 1.5 * late, nod=30.0 - 7.0 * breath, lean=1.0 - 1.0 * late,
                front_l=True, flipper_l=-50.0 - 3 * late, shoulder_l=(40.0, 0.0), flipper_r=-5.0 + 3 * late,
                tuft=(5.0, 7.0 - 2 * late, 9.0 - 3 * late), tuft_long=0.96, between=(held(stone, turn=-8.0),),
                before=(lambda m: [put(bubble, *pa.apply(m["neck"], (560 + 46 * size, 508 + 16 * size)), 0.0, size)],))


def dance(t):
    """The clip shown during every built-in dance move: a hop on every beat, flippers flapping
    up, a happy face."""
    w = 2 * math.pi * t
    beat = (t % 0.5) / 0.5                                # 0 on the floor, the hop, 1 back down
    air = clamp((beat - 0.16) / 0.68)
    up = 4 * air * (1 - air) if 0 < air < 1 else 0.0
    squash = 0.075 * math.cos(math.pi * 0.5 * beat / 0.16) ** 2 if beat < 0.16 else (
        0.075 * math.sin(math.pi * 0.5 * (beat - 0.84) / 0.16) ** 2 if beat > 0.84 else -0.045 * math.sin(math.pi * air))
    flap = 0.5 - 0.5 * math.cos(2 * math.pi * clamp((beat - 0.08) / 0.92))
    return dict(y=-60 * up, squash=squash, lean=5.0 * math.sin(w), head=-2.5 * math.sin(w), eyes="happy", beak=0.3 + 0.35 * up,
                flipper_l=14 + 62 * flap, flipper_r=14 + 62 * flap,
                foot_l=(0.0, -10 * up * max(0.0, math.sin(w)), -9 * up), foot_r=(0.0, -10 * up * max(0.0, -math.sin(w)), 9 * up))


def carried(t):
    """Picked up: eyes screwed shut, beak open ("eek!"), flippers flapping, feet paddling."""
    w = 2 * math.pi * t / 0.2
    s, slow = math.sin(w), math.sin(w / 2)
    return dict(eyes="squint", beak=0.75, flipper_l=64 + 42 * s, flipper_r=64 - 42 * s, lean=3.5 * slow, head=-2.0 * slow,
                squash=-0.03 + 0.012 * math.cos(w), feet_follow=True,
                foot_l=(6 * s, 14 - 14 * max(0.0, s), 10 + 16 * s), foot_r=(-6 * s, 14 - 14 * max(0.0, -s), -10 + 16 * s),
                scarf=(24 * math.sin(w / 2 + 1), 30 * math.sin(w / 2 + 0.6)), tuft=tuple(5 * math.sin(w / 2 + k) for k in (0.0, 0.5, 1.0)),
                hang=0.0, shade=0.6)


def falling(t):
    """Dropping through the air: flippers up and fluttering, beak open, the ends of the scarf
    blown out sideways and the tuft streaming up."""
    w = 2 * math.pi * t / 0.12
    s = math.sin(w)
    return dict(beak=0.85, flipper_l=128 + 10 * s, flipper_r=128 - 10 * s, squash=-0.05, feet_follow=True,
                foot_l=(0.0, 20.0, 12 + 8 * s), foot_r=(0.0, 20.0, -12 + 8 * s), tuft=(4 * s, -5 * s, 6 * s), tuft_long=1.24 + 0.04 * s,
                scarf_turn=74 + 7 * s, ripple=13.0, ripple_at=-w, hang=0.0, shade=0.0, nod=-6.0)


# -- Belly Slide
LIE = 80.0                                # degrees over, lying on its side
LIE_PIVOT = (450.0, 640.0)                # what it tips over about
LONG = -0.12                              # lying, it is a little longer and flatter
SLIDE = 400.0                             # how far the slide goes
_rim = pa.grow((BODY | HEAD | BAND).astype(np.float32), 1) > 0.5
_rim &= ~(pa.shrink((BODY | HEAD | BAND).astype(np.float32), 2) > 0.5)
RIM_POINTS = np.array([(x, y, 1.0) for y, x in zip(*np.nonzero(_rim))][::23], dtype=float).T   # points round the body's edge


def lying_y(lean, squash):
    """How far down to move it so that, tipped over `lean` degrees about LIE_PIVOT (and
    squashed), the lowest point of its body rests on the floor."""
    q = pa.turn(lean, LIE_PIVOT) @ pa.scale(1 + 0.6 * squash, 1 - squash, about=FEET)
    return FLOOR - float((q @ RIM_POINTS)[1].max())


def slide_x(t):
    if t < 0.5:
        return 0.0
    if t < 0.95:
        return 150 * smooth(t, 0.5, 0.95)
    if t < 2.0:
        u = (t - 0.95) / 1.05
        return 150 + (SLIDE - 150) * (1 - (1 - u) ** 2)
    if t < 2.45:
        return SLIDE
    if t < 3.3:
        return SLIDE * (1 - smooth(t, 2.45, 3.3))
    return 0.0


def belly_slide(t):
    """Belly Slide, eight beats: a crouch and a wiggle to get ready, a hop and a flop down, a
    long slide with the snow spraying, a spin round, a slide back, and up again, ta-da!"""
    p = dict(x=slide_x(t), hang=0.0)
    before, behind = [], []
    if t < 0.5:                                           # getting ready
        u = t / 0.5
        out = lerp(0, 56, smooth(u, 0, 1))
        p.update(squash=0.10 * math.sin(math.pi * u) ** 2, lean=-5 * math.sin(2 * math.pi * u), flipper_l=out, flipper_r=out,
                 eyes="happy" if u > 0.3 else "open", beak=0.35 * u, hang=1.0)
        return p
    speed = (slide_x(t + 0.02) - slide_x(t - 0.02)) / 0.04
    p.update(pivot=LIE_PIVOT, feet_follow=True, eyes="happy", shade=0.0)
    if t < 0.95:                                          # the hop and the flop
        u = smooth(t, 0.5, 0.95)
        p.update(lean=LIE * u, squash=LONG * u, y=lying_y(LIE * u, LONG * u) * smooth(u, 0.15, 0.85) - 150 * math.sin(math.pi * u),
                 flipper_l=lerp(56, 46, u), flipper_r=lerp(56, -12, smooth(u, 0.0, 0.7)), beak=0.35 + 0.2 * u,
                 foot_l=(0.0, 0.0, -26 * math.sin(math.pi * u)), foot_r=(0.0, 0.0, 26 * math.sin(math.pi * u)),
                 scarf_turn=-30 * u, shade=1.0 - u)
    elif t < 3.3:                                         # sliding there, turning round, sliding back
        bounce = bump(t, 0.95, 0.04, 0.0, 0.22)           # it lands with a bounce
        kick = math.sin(2 * math.pi * 4 * t)
        p.update(lean=LIE + 1.5 * math.sin(2 * math.pi * 3 * t) - 4 * bounce, squash=LONG - 0.07 * bounce,
                 y=lying_y(LIE, LONG - 0.07 * bounce), flipper_l=48 + 16 * kick, flipper_r=-12.0, beak=0.55,
                 foot_l=(0.0, 0.0, 14 * kick), foot_r=(0.0, 0.0, -14 * kick),
                 scarf_turn=-30 - 34 * (1 - smooth(abs(speed), 60, 500)), ripple=5 * smooth(abs(speed), 100, 600), ripple_at=-9 * t)
        if 2.0 <= t < 2.45:                               # round it goes, kicking up snow on both sides
            v = smooth(t, 2.0, 2.45)
            p["width"] = math.cos(math.pi * v)
            p["y"] -= 46 * math.sin(math.pi * v)
            life = ramp(t, 2.0, 2.5)
            for k, side in enumerate((-1, 1)):
                before.append(cloud(puffs[k], FEET[0] + p["x"] + side * (250 + 200 * life), FLOOR - 50 - 60 * life, 1.2, life))
        elif t >= 2.45:
            p["width"] = -1.0
        if abs(speed) > 100:                              # snow sprays up behind
            k = min(1.0, abs(speed) / 600)
            way = 1.0 if speed > 0 else -1.0
            tail = FEET[0] + p["x"] - way * 470           # where its feet are
            for i, h in enumerate((70, 210, 360)):
                long = 0.5 + 0.5 * k
                behind.append(put(streak, tail - way * (160 * long + 20 + 50 * (i % 2)), FLOOR - h, 0.0, long, min(1.0, 2.5 * k), wide=way * long))
            for i in range(3):
                ph = (t * 5 + i / 3) % 1.0
                before.append(cloud(puffs[i], tail - way * (30 + 190 * ph), FLOOR - 30 - 130 * ph, 1.1 * k, ph))
    else:                                                 # up again, turning back round, ta-da
        u = smooth(t, 3.3, 3.7)
        land = bump(t, 3.7, 0.03, 0.0, 0.2)
        ta = bump(t, 3.5, 0.13, 0.1, 0.2)
        p.update(lean=LIE * (1 - u), squash=LONG * (1 - u) + 0.07 * land,
                 y=lying_y(LIE * (1 - u), LONG * (1 - u)) * smooth(1 - u, 0.15, 0.85) - 130 * math.sin(math.pi * u),
                 width=-math.cos(math.pi * smooth(t, 3.38, 3.66)), beak=0.5 * (1 - smooth(t, 3.78, 3.93)),
                 flipper_l=lerp(48, 0, u) + 118 * ta, flipper_r=lerp(-12, 0, smooth(u, 0.3, 1.0)) + 118 * ta,
                 scarf_turn=-64 * (1 - u), shade=u, hang=u)
        if u >= 1:
            p.update(pivot=None, feet_follow=False)
        if t > 3.88:
            p["eyes"] = "open"
        if ta > 0.05:
            for dx, dy, size, turn in ((-380, -1010, 1.3, 0.0), (330, -1060, 1.0, 20.0), (470, -800, 0.7, -15.0)):
                before.append(put(gold_star, FEET[0] + dx, FLOOR + dy, turn + 30 * ta, size * ta, ta))
    p["before"], p["behind"] = tuple(before), tuple(behind)
    return p


# -- Fish Snack
def fish_body(t):
    beat = 0.5 - 0.5 * math.cos(4 * math.pi * t)          # a little bob on every beat
    ready = smooth(t, 0.5, 1.0) * (1 - smooth(t, 1.38, 1.55))
    see = smooth(t, 0.3, 0.5) * (1 - smooth(t, 1.3, 1.5))
    y, q = hop(t, 1.12, 0.38, 82, crouch=0.08, wind=0.2)
    p = dict(head=7.0 * see, nod=-3.0 * see, lean=-4.0 * ready, y=y - 16 * bump(t, 0.3, 0.06, 0.0, 0.16),
             squash=q - 0.05 * bump(t, 0.3, 0.06, 0.0, 0.2) + 0.012 * beat + 0.06 * bump(t, 2.22, 0.06, 0.0, 0.16),
             beak=max(ready, 0.45 * bump(t, 1.38, 0.05, 0.55, 0.2)), flipper_l=56 * ready + 3 * beat, flipper_r=56 * ready + 3 * beat,
             eyes="happy" if 1.5 <= t < 3.65 else "open")
    party = bump(t, 2.45, 0.15, 0.85, 0.3)
    if party > 0:
        sway = math.sin(2 * math.pi * 2 * (t - 2.45))
        p["lean"] += 6.0 * sway * party
        p["head"] -= 3.0 * sway * party
        p["y"] -= 20 * abs(sway) * party
        p["front_l"] = True                               # a pat on the belly
        p["shoulder_l"] = (40.0 * party, 0.0)
        p["flipper_l"] = lerp(p["flipper_l"], -44 + 9 * math.sin(2 * math.pi * 3 * t), party)
        p["flipper_r"] = lerp(p["flipper_r"], 44.0, party)
        p["beak"] = max(p["beak"], 0.25 * party)
    return p


def fish_snack(t):
    """Fish Snack, eight beats: a fish comes flying in; Pebble spots it ("!"), opens wide, hops
    and catches it, gulps it down, and is very happy about it: hearts, a wiggle and a pat on
    its belly."""
    p = fish_body(t)
    before, in_beak = [], []
    see = bump(t, 0.3, 0.12, 0.55, 0.2)
    if see > 0:
        before.append(put(exclaim, FEET[0] + 330, FLOOR - 1040, 8.0, 0.6 + 0.4 * see, see))
    if 0.45 <= t < 1.38:                                  # tossed up from the right, turning over and over
        before_catch = 1.38 - t
        u = 1 - before_catch / 0.93
        bx, by = pa.apply(rig(fish_body(1.38))["neck"], BEAK_TIP)
        # (It is caught at the top of its flight, coming in level from the side, below the eye.)
        before.append(put(fish, bx + 40 + 760 * before_catch, by + 430 * before_catch ** 2, -720 * u, 0.8 * smooth(u, -0.12, 0.1)))
    elif 1.38 <= t < 2.3:                                 # caught, crosswise in its beak; then down it goes
        gulp = smooth(t, 2.0, 2.3)
        wag = 10 * math.sin(2 * math.pi * 5 * t) * (1 - gulp)
        in_beak.append(lambda m, gulp=gulp, wag=wag: [put(fish, *pa.apply(m["neck"], (BEAK_TIP[0] + 40 * (1 - gulp), BEAK_TIP[1] - 4 + 8 * gulp)),
                                                           wag + 6 - 96 * gulp, 0.8 * (1 - 0.8 * gulp))])
    for k, (dx, dy, start) in enumerate(((-250, -1010, 2.45), (120, -1100, 2.7), (360, -960, 2.95))):
        a = bump(t, start, 0.15, 0.45, 0.3)
        if a > 0:
            rise = 160 * ramp(t, start, start + 0.9)
            before.append(put(heart, FEET[0] + dx + 24 * math.sin(rise / 40 + k), FLOOR + dy - rise, -10 + 10 * k,
                              (0.75 + 0.2 * (k % 2)) * (0.6 + 0.4 * a), a))
    p["before"], p["in_beak"] = tuple(before), tuple(in_beak)
    return p


# -- Snow Day
SNOWMAN_X = FEET[0] + 620.0               # where the snow penguin is built
CATCHES = (1.6, 2.3)                      # when it hops to catch a flake
PATS = (4.7, 5.15, 5.6, 6.05)             # when it pats the heap of snow
MADE = 6.55                               # when the heap turns into the snow penguin
GONE = 9.1                                # when the snow penguin goes


def snow_body(t):
    beat = 0.5 - 0.5 * math.cos(4 * math.pi * t)          # a little bob on every beat
    p = dict(flipper_l=4.0 + 3 * beat, flipper_r=4.0 + 3 * beat, squash=0.012 * beat)
    wonder = smooth(t, 0.1, 0.5) * (1 - smooth(t, 1.3, 1.5))
    if t < 1.5:                                           # looking up at the first flakes
        p.update(nod=-7 * wonder, head=-3 * wonder, beak=0.3 * smooth(t, 0.3, 0.6) * wonder, lean=-2 * wonder)
    for start in CATCHES:                                 # hops to catch flakes
        y, q = hop(t, start + 0.05, 0.36, 76, wind=0.25)
        h = bump(t, start, 0.2, 0.0, 0.25)
        if h > 0 or y or q:
            p.update(y=y, squash=q, lean=-5 * h, nod=-6 * h, beak=0.9 * (1 - smooth(t, start + 0.17, start + 0.26)),
                     flipper_l=4 + 44 * h, flipper_r=4 + 44 * h)
    if 1.95 < t < 2.3 or 2.65 < t < 3.0:
        p["eyes"] = "happy"
    if 3.0 <= t < 3.8:                                    # a big flake lands on its beak: it looks down its beak at it
        p.update(eyes="half", head=2.0, nod=3.0 * smooth(t, 3.25, 3.4))
    if 3.8 <= t < 4.3:                                    # aah... CHOO
        wind = bump(t, 3.8, 0.15, 0.0, 0.05)
        choo = bump(t, 3.95, 0.05, 0.1, 0.2)
        p.update(lean=-5 * wind + 7 * choo, nod=-9 * wind + 22 * choo, head=-4 * wind + 4 * choo, eyes="squint", beak=0.3 * wind + choo,
                 squash=-0.04 * wind + 0.07 * choo, flipper_l=4 + 30 * wind + 60 * choo, flipper_r=4 + 30 * wind + 60 * choo)
    build = bump(t, 4.4, 0.3, 2.6, 0.4)                   # leaning over to build it
    if build > 0:
        pat = max(bump(t, start, 0.12, 0.0, 0.18) for start in PATS)
        p["lean"] = p.get("lean", 0.0) + 7 * build
        p["head"] = p.get("head", 0.0) + 4 * build
        p["flipper_r"] = lerp(4, 62 - 28 * pat, build)
        p["squash"] = p.get("squash", 0.0) + 0.03 * pat * build
        if MADE < t < 7.35:
            p["eyes"] = "happy"
    hug = bump(t, 7.3, 0.35, 0.9, 0.4)                    # a cuddle: leaning on it and patting its head
    if hug > 0:
        p["x"] = 80 * hug
        p["lean"] = lerp(p.get("lean", 0.0), 9.0, hug)
        p["head"] = lerp(p.get("head", 0.0), 6.0, hug)
        p["eyes"] = "happy"
        p["beak"] = 0.3 * hug
        p["flipper_r"] = lerp(p.get("flipper_r", 4.0), 92 - 12 * max(0.0, math.sin(2 * math.pi * 2 * (t - 7.65))), hug)   # pat, pat
    bye = bump(t, 8.7, 0.2, 0.7, 0.2)
    if bye > 0:
        p["flipper_l"] = lerp(4, 118 + 22 * math.sin(2 * math.pi * 3 * t), bye)
        p["head"] = p.get("head", 0.0) - 4 * bye
        p["beak"] = max(p.get("beak", 0.0), 0.3 * bye)
        if 9.3 < t < 9.72:                                # (it has watched the snow penguin go, wide-eyed)
            p["eyes"] = "happy"
    e = blink(t, (0.75, 4.5))
    if e:
        p["eyes"] = e
    return p


def snow_day(t):
    """Snow Day, ten seconds: snow starts to fall; Pebble looks up, hops to catch flakes in its
    beak, looks down its beak at one that lands there and sneezes it off; pats together a
    little snow penguin with a scarf of its own, cuddles up to it and pats its head, and waves
    goodbye as it goes in a puff of glittering snow."""
    p = snow_body(t)
    before, behind = [], []
    snow = smooth(t, 0.0, 1.0) * (1 - smooth(t, 8.6, 9.9))    # it comes on, and at the end the flakes dwindle away
    if snow > 0:
        span = 1300.0
        for i in range(22):
            fall = (t * (190 + 120 * rnd(i, 2)) + rnd(i, 3) * span) % span
            x = FEET[0] - 540 + 1440 * rnd(i, 1) + 40 * math.sin(1.4 * t + 6 * rnd(i, 4))
            a = min(1.0, 2.5 * snow) * smooth(fall, 0, 160) * (1 - smooth(fall, span - 160, span))
            (before if i % 3 == 0 else behind).append(put(flake, x, FLOOR - 1340 + fall, 40 * t + 60 * rnd(i, 6),
                                                          (0.8 + 0.7 * rnd(i, 5)) * (0.4 + 0.6 * snow), a))
    for start in CATCHES:                                 # the flake each hop is for: down it comes, and snap
        if start - 0.35 <= t < start + 0.24:
            u = ramp(t, start - 0.35, start + 0.22)
            bx, by = pa.apply(rig(snow_body(start + 0.22))["neck"], BEAK_TIP)
            before.append(put(big_flake, bx + 60 * (1 - u), by - 6 - 470 * (1 - u), 200 * u, 0.62))
    if 3.0 <= t < 4.6:                                    # the big flake on its beak, and the sneeze
        if t < 3.95:
            drop = smooth(t, 3.0, 3.3)
            before.append(lambda m, drop=drop: [put(big_flake, *pa.apply(m["neck"], (BEAK_TIP[0] - 2, lerp(60.0, 452.0, drop))), 30 * t, 0.8)])
        else:
            u = smooth(t, 3.95, 4.6)
            bx, by = pa.apply(rig(snow_body(4.0))["neck"], BEAK_TIP)
            before.append(cloud(puffs[0], bx + 110 + 200 * u, by - 20 - 50 * u, 1.0, ramp(t, 3.95, 4.6)))
            before.append(put(big_flake, bx + 120 + 520 * u, by - 80 - 400 * u, 300 * u, 0.8, 1 - u))
    grow = 0.0
    for k, start in enumerate(PATS):
        if t >= start + 0.1:
            grow = (k + smooth(t, start + 0.1, start + 0.3)) / 4
        if start + 0.1 <= t < start + 0.5:
            behind.append(cloud(puffs[k % 3], SNOWMAN_X + 90 - 40 * k, FLOOR - 90 - 60 * k, 0.6, ramp(t, start + 0.1, start + 0.5)))
    if 0 < grow and t < MADE:                             # a heap of snow that grows with every pat
        size = lerp(0.35, 1.0, grow)
        tall = size * (0.8 + 0.6 * grow)
        behind.append(put(heap, SNOWMAN_X, FLOOR - 98 * tall, 0.0, tall, wide=size))
    elif MADE <= t < GONE:                                # ... and is a snow penguin when the puff of snow clears
        pop = 1 + 0.14 * bump(t, MADE, 0.02, 0.0, 0.3)
        less = 1 - 0.15 * smooth(t, GONE - 0.15, GONE)
        behind.append(put(snowman, SNOWMAN_X, FLOOR, 0.0, pop * less, wide=less / pop))
    if MADE - 0.15 <= t < MADE + 0.4:                     # the puff of snow it is made in
        before.append(cloud(puffs[1], SNOWMAN_X, FLOOR - 170, 2.4, ramp(t, MADE - 0.15, MADE + 0.4)))
    if GONE - 0.15 <= t < GONE + 0.45:                    # ... and the one it goes in
        before.append(cloud(puffs[2], SNOWMAN_X, FLOOR - 215, 2.7, ramp(t, GONE - 0.15, GONE + 0.45)))
    for dx, dy, size, lag in ((-170, -470, 1.0, 0.0), (180, -420, 0.75, 0.12), (40, -580, 0.6, 0.25)):
        a = bump(t, MADE + 0.1 + lag, 0.1, 0.25, 0.3)
        if a > 0:
            before.append(put(star, SNOWMAN_X + dx, FLOOR + dy, 30 * a, size * a, a))
    hug = bump(t, 7.3, 0.35, 0.9, 0.4)
    for k, (dx, start) in enumerate(((240, 7.55), (460, 7.85), (350, 8.15))):
        a = bump(t, start, 0.15, 0.4, 0.3) * (hug > 0.2)
        if a > 0:
            rise = 150 * ramp(t, start, start + 0.85)
            before.append(put(heart, FEET[0] + dx, FLOOR - 1020 - rise - 56 * k, -12 + 12 * k, 0.7 + 0.15 * (k == 1), a))
    if GONE - 0.1 <= t < 9.9:                             # the snow penguin goes up in glitter
        u = ramp(t, GONE - 0.1, 9.9)
        for i in range(9):
            x = SNOWMAN_X - 120 + 240 * rnd(i, 7) + 40 * math.sin(6 * u + i)
            before.append(put(star, x, FLOOR - 80 - 370 * rnd(i, 8) - 450 * u, 90 * u, (0.35 + 0.3 * rnd(i, 9)) * (1 - u * 0.5), 1 - u))
    p["before"], p["behind"] = tuple(before), tuple(behind)
    return p


# -- Fishing. The app draws the rod, its line and float, the pond and the catch, the same for
# every buddy: the rod runs forward and up from the clip's "grip", and a fist is drawn over its
# handle there. Pebble holds it in its right flipper, the one on the side it faces, hanging at
# its side with the hand on the grip in every frame (grip_r and reach() see to that).
HOLD_GRIP = (766.0, 821.0)                # where the hand is while it waits for a bite (units, in the picture)
REEL_GRIP = (732.0, 790.0)                # ... and while it reels in, leaning back: a little higher, nearer its middle


def fishing(t):
    """Fishing, waiting for a bite: it stands holding the rod, breathing slowly, its head tipped
    towards the water and its lids a little lowered, watching the float; the tuft and the ends of
    its scarf stir in the breeze, and it blinks."""
    a = 2 * math.pi * t / 4.0
    breath = 0.5 - 0.5 * math.cos(a)
    look = 0.5 - 0.5 * math.cos(a + 0.9)
    p = dict(breath=breath, nod=5.0 - 2.5 * breath, head=3.5 + 1.2 * look, lean=0.8 + 0.3 * breath, eyes="low",
             flipper_l=2.5 * breath, flipper_r=-8.0, shoulder_r=(-4.0, -34.0), grip_r=HOLD_GRIP,
             tuft=(1.6 * math.sin(a), 1.2 * math.sin(2 * a + 1.0), -1.4 * math.sin(a + 0.6)),
             scarf=(5.0 * math.sin(a + 0.4), 3.5 * math.sin(a + 1.5)))
    e = blink(t, (2.3,))
    if e:
        p["eyes"] = e
    return p


def reeling(t):
    """Reeling in a catch: leaning back, its eyes screwed up and its beak open with the effort,
    the left flipper out for balance and the right foot braced, it tugs twice a loop: a quick
    pull back, and easing forward again."""
    u = (t % 0.4) / 0.4
    tug = smooth(u, 0.0, 0.25) * (1 - smooth(u, 0.3, 1.0))
    return dict(lean=-4.5 - 2.0 * tug, head=-2.0 - 1.5 * tug, nod=2.0 + 3.0 * tug, squash=0.012 * tug, eyes="squint",
                beak=0.12 + 0.18 * tug, flipper_l=22.0 + 14.0 * tug, flipper_r=-8.0, shoulder_r=(-4.0, -34.0),
                grip_r=REEL_GRIP, foot_r=(14.0, 0.0, -5.0), tuft=(-2.0, -2.5, -3.0))


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Flipper Flap", dance, 1.0, 20, 1.0),
    "dance_belly_slide": ("Belly Slide", belly_slide, 4.0, 20, 0.75),
    "dance_fish_snack": ("Fish Snack", fish_snack, 4.0, 20, 0.7),
    "dance_snow_day": ("Snow Day", snow_day, 10.0, 12, 0.65),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fishing, 4.0, 10, 0.75),
    "fish_reel": (None, reeling, 0.8, 15, 0.75),
}
# Points of a clip saved in character.json, from the feet (as VIEW): where the right flipper
# holds the fishing rod, which the app draws from there.
POINTS = {"fish_hold": {"grip": (HOLD_GRIP[0] - FEET[0], HOLD_GRIP[1] - FEET[1])},
          "fish_reel": {"grip": (REEL_GRIP[0] - FEET[0], REEL_GRIP[1] - FEET[1])}}

SHOWCASE = [
    # The picture in the README (docs/pebble.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.1, None),
    ("Flipper Flap (every dance move)", "dance", 0.25, (120, 170, 230)),
    ("Belly Slide", "dance_belly_slide", 1.3, (90, 190, 220)),
    ("Fish Snack", "dance_fish_snack", 1.6, (240, 150, 90)),
    ("Snow Day", "dance_snow_day", 8.0, (180, 200, 250)),
    ("Napping", "sleep", 2.0, None),
]

TARGET_HEIGHT = 144                       # how tall Pebble standing still is on screen, in pixels at 100%
# The sheets are saved as WebP with their colours a little lossy (95 of 100) and how see-through
# each pixel is exact: lossless, a painted picture like this one makes the pack 20 MB on disk
# instead of 8, for a difference that cannot be seen at the size it is shown.
QUALITY = 95


def look(folder):
    """Saves every cut-out part on a chequered ground, and Pebble standing as the frames have
    it, on white, green and black: for looking at when the cutting is changed."""
    folder.mkdir(parents=True, exist_ok=True)
    named = dict(head=head, tuft=tuft, body=body, band=band, knot=knot, flipper_l=flipper_l, flipper_r=flipper_r, end_l=end_l,
                 end_r=end_r, foot_l=foot_l, foot_r=foot_r, belly_lit=belly_lit, beak_lower=beak_lower, beak_upper=beak_upper,
                 stone=stone, fish=fish, snowman=snowman, **{f"eyes_{kind}_{key}": part for (kind, key), part in LIDS.items()})
    for name, part in named.items():
        w, h = part.image.size
        yy, xx = np.mgrid[0:h, 0:w]
        squares = ((xx // 12 + yy // 12) % 2 * 60 + 150).astype(np.uint8)
        ground = Image.fromarray(np.dstack([squares] * 3 + [np.full_like(squares, 255)]), "RGBA")
        ground.alpha_composite(part.image)
        ground.convert("RGB").save(folder / f"part_{name}.png")
    frame = Image.fromarray(render({}, DENSITY), "RGBA")
    frame = frame.crop(frame.getbbox())
    page = Image.new("RGB", (3 * (frame.width + 20), frame.height + 20))
    for k, colour in enumerate(((255, 255, 255), (0, 230, 60), (16, 16, 18))):
        ground = Image.new("RGBA", (frame.width + 20, frame.height + 20), colour + (255,))
        ground.alpha_composite(frame, (10, 10))
        page.paste(ground.convert("RGB"), (k * (frame.width + 20), 0))
    page.save(folder / "standing.png")
    print(f"{folder}: {len(named)} parts and standing.png")


def check():
    """Is Pebble standing still the picture? Draws the pose with nothing changed at the picture's
    own size, compares it with the picture inside the figure, and says whether the idle clip
    starts in that very pose."""
    frame = render({}, 1.0)
    x0, y0 = int(-VIEW[0] - FEET[0]), int(-VIEW[1] - FEET[1])     # where the picture's corner is in the frame
    outside = frame.copy()
    outside[y0:y0 + H, x0:x0 + W] = 0
    full = frame[y0:y0 + H, x0:x0 + W]
    alpha = full[..., 3].astype(np.float32) / 255.0
    shown = full[..., :3].astype(np.float32) * alpha[..., None] + BACKGROUND * (1.0 - alpha[..., None])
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
        art.showcase(PACK.parent.parent / "docs" / "pebble.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--check" in args:
        check()
        return
    if "--parts" in args:
        look(Path(args[args.index("--parts") + 1]))
        return
    only = [a for a in args if not a.startswith("--")]
    art.build_pack(PACK, "Pebble", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only, quality=QUALITY,
                   points=POINTS)


if __name__ == "__main__":
    main()
