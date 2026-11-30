"""Hana, the anime girl: a picture puppet.

    python3 make_frames.py                 # every clip and character.json
    python3 make_frames.py idle dance      # only the clips named
    python3 make_frames.py --showcase      # draws docs/hana.png, her picture in the README
    python3 make_frames.py --check         # compares her standing still with the picture, and prints how far apart they are
    python3 make_frames.py --parts DIR     # saves every cut-out part, and her on three grounds, into DIR

Her look is `reference.webp`, a picture supplied by the app's author. This script cuts that
picture into parts (the head with its hair and bun, the two locks of hair that hang down, the
arm that makes the peace sign in two pieces, the other arm, the body in its dress, and each
leg), paints in what each part covered, and moves, turns and bends the parts frame by frame,
like a cut-out puppet. Standing still she is the picture itself. Eyelids, other mouths, the
legs she walks on and the things in her clips (hearts, sparkles, music notes) are painted here.

The kit is tools/puppet_art.py (masks, parts, matrices, bends) and tools/chibi_art.py (the
springs, the shapes for effects, and the builder that writes the sheets and character.json).
Everything is measured in the picture's own pixels, from its top-left corner. See README.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art          # noqa: E402
import puppet_art as pa          # noqa: E402

# ------------------------------------------------------------------------- the picture
PICTURE = pa.load(HERE / "reference.webp")
SIZE = PICTURE.size
RGB = np.asarray(PICTURE.convert("RGB")).astype(np.int16)
LUM = (RGB * np.array([0.299, 0.587, 0.114])).sum(axis=2)
RED, GREEN, BLUE = RGB[..., 0], RGB[..., 1], RGB[..., 2]
# Her dress is a dark teal (and so is its lace); her skin, her hair and every line of them are
# warm. This tells the two apart where an arm or a leg lies over the dress.
TEAL = ((GREEN - RED >= 8) & (BLUE - RED >= 8)).astype(np.float32)
# Her skin (not its lines): for painting skin under what covered it.
SKIN = ((RED > 150) & (RED - BLUE > 50) & (GREEN > 90)).astype(np.float32)
# Her hair: a warm dark brown, with lighter brown where the light catches it.
HAIR = ((LUM < 120) & (RED >= BLUE - 2) & (RED - BLUE < 45)).astype(np.float32)

# The background is a flat navy, darker towards the shadow on the floor under her feet. A pixel
# is background if its colour lies on the way from the one to the other (within GROUND_TOL).
NAVY = np.array([36.0, 43.0, 64.0])
SHADOW = np.array([18.0, 25.0, 39.0])
GROUND_TOL = 8.0
WAIST_Y = 870                               # above this, background shut in by her hair or arms is background too


def poly(points):
    return pa.mask_polygon(SIZE, points)


def soften(mask):
    """A mask with one more row of pixels round it, part see-through: a soft edge that leaves
    every pixel of the mask itself solid (so a part laid where the picture has it is the
    picture, to the pixel)."""
    p = np.pad(mask, 1, mode="edge")
    h, w = mask.shape
    out = np.zeros_like(mask)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            out += p[dy:dy + h, dx:dx + w]
    return np.maximum(mask, out / 9.0)


def with_line(mask, darker_than, reach=3):
    """The mask with the dark line that runs along its edge added (the pixels darker than
    `darker_than` within `reach` pixels of it), so that a part keeps the whole of its outline."""
    return np.maximum(mask, (LUM < darker_than) * (pa.grow(mask, reach) > 0.5)).astype(np.float32)


def joined(mask, seed):
    """The pixels of a mask that are joined to the one at `seed` (so: without stray specks)."""
    return pa.mask_flood(Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), "L"), seed, 10)


def box_of(mask, pad=0):
    ys, xs = np.nonzero(mask > 0.5)
    return (max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0),
            min(int(xs.max()) + pad + 1, SIZE[0]), min(int(ys.max()) + pad + 1, SIZE[1]))


def figure():
    """The figure without its background. A flood from the border goes through every pixel
    whose colour lies between the navy and the shadow; what it cannot reach is the figure, but
    for the background her hair, her arms and her fingers shut in above the waist (her skirt's
    outer layer is a thin gauze nearly the colour of the background: inside the skirt, what
    looks like background is the skirt)."""
    rgb = RGB.astype(np.float32)
    way = NAVY - SHADOW
    t = np.clip(((rgb - SHADOW) * way).sum(axis=2) / (way * way).sum(), 0.0, 1.15)
    ground = np.sqrt(((rgb - (SHADOW + t[..., None] * way)) ** 2).sum(axis=2)) <= GROUND_TOL
    h, w = ground.shape
    seeds = [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3), (w // 2, 2), (2, h // 2), (w - 3, h // 2), (w // 2, h - 3)]
    outside = pa.flood(ground, seeds)
    # Background shut in above the waist goes too, unless it is only a speck (a few pixels of
    # her bodice are nearly the colour of the background).
    shut_in = (ground & ~outside & (np.arange(h)[:, None] < WAIST_Y)).astype(np.float32)
    outside |= pa.grow(pa.shrink(shut_in, 2), 2) > 0.5
    inside = joined((~outside).astype(np.float32), (450, 600))
    # The gauze along the hem of her skirt is only a little darker than the background, and its
    # faint outer line has gaps the flood gets in by: below the waist, the figure is closed
    # over anything narrower than about 16 pixels, which gives the hem back its smooth edge.
    closed = pa.shrink(pa.grow(inside, 8), 8)
    skirt = np.arange(h)[:, None] >= WAIST_Y + 60
    return np.where(skirt, np.maximum(inside, closed), inside).astype(np.float32)


INSIDE = figure()
# The figure is cut one pixel wider than that, and the ring that adds takes the colour of the
# outline beside it: a dark line all round, on any wallpaper.
FIGURE = pa.grow(INSIDE, 1)
BASE = pa.as_array(pa.fill_in(PICTURE, INSIDE, reach=(2, 4)))


def fill(layer, source, target, reach=(2, 4, 8, 16, 32, 64)):
    """Paints the pixels of `target` in `layer` (an RGBA array) with the colours of the pixels
    of `source` nearest them: what a part covered, continued underneath it. (Anything too far
    from them for pa.fill_in to reach takes their average colour.)"""
    if not (target > 0.5).any() or not (source > 0.5).any():
        return layer
    x0, y0, x1, y1 = box_of(target, pad=max(reach) + 8)
    known = source[y0:y1, x0:x1] > 0.5
    piece = BASE[y0:y1, x0:x1].copy()
    if known.any():
        piece[~known, :3] = piece[known, :3].mean(axis=0)
    got = pa.as_array(pa.fill_in(pa.as_image(piece), known.astype(np.float32), reach))
    where = target[y0:y1, x0:x1] > 0.5
    layer[y0:y1, x0:x1][where] = got[where]
    return layer


def lay(layer, paint, clip=None):
    """Lays a pa.Paint over a layer (an RGBA array), inside the mask `clip` if one is given."""
    part = paint.part()
    x0, y0 = int(part.origin[0]), int(part.origin[1])
    top = pa.as_array(part.image)
    h, w = top.shape[:2]
    x1, y1 = min(x0 + w, SIZE[0]), min(y0 + h, SIZE[1])
    top = top[:y1 - y0, :x1 - x0]
    a = top[..., 3:4]
    if clip is not None:
        a = a * clip[y0:y1, x0:x1, None]
    layer[y0:y1, x0:x1, :3] = layer[y0:y1, x0:x1, :3] * (1 - a) + top[..., :3] * a
    return layer


# ------------------------------------------------------------------------------ cutting
# Polygons in the picture's pixels. Where a part ends at the edge of the figure the polygon
# is drawn wide and the figure's own edge decides; where it meets another part it follows
# the dark line between them.
FACE_EDGE = [(296, 664), (306, 668), (316, 674), (326, 684), (338, 694), (352, 702)]   # above the fingers of the peace sign
CHIN = FACE_EDGE + [(370, 711), (390, 717), (410, 722), (430, 725), (450, 726), (470, 725), (490, 721), (510, 715),
                    (530, 708), (550, 700), (570, 690), (590, 680), (606, 670), (620, 660)]
P_FORE_L = [(258, 760), (262, 724), (268, 700), (272, 688), (278, 678), (290, 668)] + FACE_EDGE + [
    (356, 712), (352, 730), (346, 748), (344, 768), (348, 784), (358, 802), (366, 820), (373, 838), (384, 852),
    (396, 862), (392, 892), (340, 892), (290, 868), (284, 810)]                       # the forearm and the hand
P_UPPER_L = [(346, 748), (370, 732), (404, 732), (412, 760), (408, 800), (404, 840), (402, 862), (396, 862), (384, 852),
             (373, 838), (366, 820), (358, 802), (348, 784), (344, 768)]              # the upper arm, from the shoulder to the elbow
P_ARM_R = [(512, 778), (540, 772), (566, 774), (588, 780), (600, 800), (596, 840), (580, 880), (552, 910), (520, 934),
           (500, 958), (486, 990), (460, 1000), (420, 996), (396, 976), (396, 940), (412, 926), (440, 916), (466, 898),
           (488, 876), (500, 852), (506, 820), (506, 795)]                            # the other arm, from below the shoulder
P_STRAND_L = [(150, 440), (262, 440), (262, 470), (264, 520), (262, 570), (258, 610), (260, 660), (268, 690),
              (286, 712), (286, 740), (240, 740), (190, 720), (150, 640)]            # the locks that hang on her right (our left)
P_STRAND_R = [(578, 548), (612, 540), (640, 548), (648, 600), (652, 660), (660, 720), (660, 830), (600, 830),
              (590, 770), (582, 720), (576, 680), (574, 630), (574, 590)]            # and on her left
P_HEAD = [(80, 0), (820, 0), (820, 650), (660, 660)] + CHIN[::-1] + [(240, 730), (80, 730)]
P_LEG_F = [(400, 1040), (420, 1046), (446, 1046), (470, 1038), (490, 1040), (490, 1130), (400, 1130)]
P_LEG_B = [(500, 1028), (512, 1022), (530, 1008), (548, 996), (600, 990), (620, 1090), (530, 1090), (510, 1050)]

MASKS = {}                                  # name -> the pixels of the picture that are that part's own


def cut_masks():
    """Which pixels of the picture are whose."""
    taken = np.zeros(SIZE[::-1], np.float32)

    def take(name, mask):
        mask = np.clip(mask * FIGURE - taken, 0.0, 1.0)
        mask = (mask > 0.5).astype(np.float32)
        MASKS[name] = mask
        np.maximum(taken, mask, out=taken)
        return mask

    # Not the dress: judged by the colours of BASE, in which the ring round the figure has the
    # colour of the line beside it (in the picture it is background, which is as blue as the dress).
    b = np.rint(BASE[..., :3] * 255.0)
    warm = 1.0 - ((b[..., 1] - b[..., 0] >= 8) & (b[..., 2] - b[..., 0] >= 8)).astype(np.float32)

    def limb(outline, seed):
        # (Pixels half in its polygon count: two limbs that meet along one line share it out.)
        inside = (poly(outline) > 0.25).astype(np.float32)
        return joined(with_line(inside * warm * FIGURE, 70, 2) * warm, seed)

    take("fore_l", limb(P_FORE_L, (320, 800)))
    take("upper_l", limb(P_UPPER_L, (385, 790)))
    take("arm_r", limb(P_ARM_R, (540, 830)))
    take("strand_l", poly(P_STRAND_L) * (1 - SKIN))
    take("strand_r", poly(P_STRAND_R) * (1 - SKIN) * (1 - (poly([(560, 540), (600, 540), (600, 680), (560, 680)]) * (LUM > 120))))
    take("head", poly(P_HEAD))
    take("leg_f", limb(P_LEG_F, (440, 1075)))
    take("leg_b", limb(P_LEG_B, (565, 1035)))
    take("body", np.ones_like(taken))
    left = np.clip(FIGURE - taken, 0, 1)
    if left.sum() > 40:
        sys.exit(f"{int(left.sum())} pixels of the figure belong to no part")


cut_masks()

# Where things turn (the picture's pixels).
NECK = (478.0, 722.0)                       # the head, at the top of her neck
SHOULDER_L = (392.0, 760.0)                 # the arm that makes the peace sign (her right; on our left)
ELBOW_L = (372.0, 852.0)
SHOULDER_R = (550.0, 785.0)                 # the other arm, hanging by her side with its hand on her skirt
HIP_F = (446.0, 900.0)                      # the leg she stands on, turns at her hip (under her skirt)
KNEE_B = (528.0, 992.0)                     # the leg she kicks up behind her, turns at its knee (under her skirt)
WAIST = (462.0, 868.0)
FEET = (444.0, 1111.0)                      # under the sole of the shoe she stands on: the floor

LINE = (40, 16, 12)                         # the picture's outline, where it is not coloured
SKIN_LINE = (96, 36, 24)                    # the reddish line round her skin
TEAL_LINE = (14, 30, 38)                    # the line round her dress


def disc(centre, radius):
    yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]]
    return ((xx - centre[0]) ** 2 + (yy - centre[1]) ** 2 <= radius * radius).astype(np.float32)


def rim(mask, width):
    """The band `width` pixels wide just inside the edge of a mask."""
    return np.clip(mask - pa.shrink(mask, width), 0.0, 1.0)


def flat(layer, mask, colour, alpha=1.0):
    a = (mask * alpha)[..., None]
    layer[..., :3] = layer[..., :3] * (1 - a) + np.array(colour[:3], np.float32) / 255.0 * a
    return layer


def bright(mask, least):
    """The pixels of a mask that are not line: for taking a part's flat colours from."""
    return mask * (LUM > least)


LAYERS, SHAPES = {}, {}                     # name -> the layer's picture (RGBA array) and its mask
ORDER = ("leg_b", "leg_f", "body", "strand_l", "arm_r", "upper_l", "head", "strand_r", "fore_l")

# What the parts in front hid, painted in on the parts behind (polygons; each is cut to what
# the part in front covers).
NECK_UNDER = [(449, 676), (506, 676), (509, 732), (447, 732)]                        # her neck, up under her chin
BEHIND_ARM_R = [(500, 772), (522, 772), (529, 800), (532, 860), (560, 872), (605, 878), (640, 1010), (380, 1010),
                (380, 772)]                                                           # her dress, behind the arm on her skirt
BEHIND_UPPER_L = [(398, 760), (436, 760), (436, 884), (388, 872), (385, 840), (389, 800)]   # her bodice, behind her upper arm
UPPER_UNDER_FORE = [(346, 766), (350, 786), (360, 804), (368, 822), (374, 840), (386, 854), (398, 864), (396, 882),
                    (368, 882), (346, 862), (336, 830), (336, 790)]                   # her upper arm, under her forearm
LEG_F_UP = [(420, 986), (470, 986), (472, 1050), (418, 1050)]                        # each leg, up under her skirt
LEG_B_UP = [(500, 990), (538, 972), (560, 988), (556, 1016), (512, 1034)]


def build_layers():
    m = MASKS

    def layer_of(name, *hidden, least=60):
        """A part's picture and shape: its own pixels, what is hidden of it (each of `hidden`
        is a mask, or a mask and the pixels to take its colours from), and a few pixels more
        beneath everything in front of it, so that no gap opens where two parts meet."""
        after = ORDER[ORDER.index(name) + 1:]
        front = np.clip(sum(m[n] for n in after), 0, 1) if after else np.zeros_like(m[name])
        whole = m[name].copy()
        hidden = [(h, None) if not isinstance(h, tuple) else h for h in hidden]
        for mask, _ in hidden:
            whole = np.clip(whole + mask * front, 0, 1)
        tuck = pa.grow(whole, 3) * front * pa.grow(FIGURE, 2)
        layer = BASE.copy()
        colours = bright(m[name], least)
        fill(layer, colours, tuck, reach=(2, 4, 8, 16))
        for mask, source in hidden:
            fill(layer, colours if source is None else source, pa.grow(mask * front, 3) * front, reach=(3, 6, 12, 24, 48, 96))
        return layer, np.clip(whole + tuck, 0, 1), front

    # The hand that makes the peace sign, and the hanging locks of hair: as they are.
    for name in ("fore_l", "strand_r", "strand_l"):
        LAYERS[name], SHAPES[name] = BASE.copy(), soften(m[name])

    # The head goes on a little way under the lock of hair in front of it and the hand.
    layer, shape, front = layer_of("head")
    LAYERS["head"], SHAPES["head"] = layer, soften(shape)

    # The upper arm goes on under the forearm, to the elbow, with its outline.
    under = poly(UPPER_UNDER_FORE)
    layer, shape, front = layer_of("upper_l", (under, SKIN * m["upper_l"]))
    lay(layer, pa.Paint((330, 770, 410, 890)).line([(348, 778), (341, 806), (341, 836), (350, 860), (370, 874), (396, 876)],
                                                   SKIN_LINE, 4.0), clip=under * front)
    LAYERS["upper_l"], SHAPES["upper_l"] = layer, soften(shape)

    # The arm on her skirt: as it is.
    layer, shape, front = layer_of("arm_r")
    LAYERS["arm_r"], SHAPES["arm_r"] = layer, soften(shape)

    # The body: her neck up under her chin, her shoulders under the tops of her arms, and her
    # dress behind both arms.
    near_neck = poly([(430, 690), (530, 690), (530, 790), (430, 790)])
    near_r = poly([(470, 740), (620, 740), (620, 1010), (380, 1010), (380, 740)])
    near_l = poly([(360, 730), (450, 730), (450, 880), (360, 880)])
    # Each shoulder is a round joint under the top of its arm, with a line round it, so that
    # when the arm swings it turns in its socket.
    ball_r = disc(SHOULDER_R, 30) * (1 - poly(BEHIND_ARM_R))
    ball_l = disc(SHOULDER_L, 30) * (1 - poly(BEHIND_UPPER_L))
    layer, shape, front = layer_of(
        "body",
        (poly(NECK_UNDER), SKIN * m["body"] * near_neck),
        (ball_r, SKIN * m["arm_r"] * disc(SHOULDER_R, 40)),
        (poly(BEHIND_ARM_R), bright(m["body"], 30) * TEAL * near_r),
        (ball_l, SKIN * m["upper_l"] * disc(SHOULDER_L, 40)),
        (poly(BEHIND_UPPER_L), bright(m["body"], 30) * TEAL * near_l))
    neck = poly(NECK_UNDER) * front
    lines = pa.Paint((430, 670, 530, 740))
    lines.line([(451, 676), (450, 704), (449, 732)], SKIN_LINE, 3.5).line([(504, 676), (506, 704), (508, 732)], SKIN_LINE, 3.5)
    lay(layer, lines, clip=neck)
    for ball, at in ((ball_r, SHOULDER_R), (ball_l, SHOULDER_L)):
        flat(layer, rim(disc(at, 30), 3) * ball * front, SKIN_LINE)
    # The sides of her bodice, behind each arm, with their line.
    sides = pa.Paint((370, 750, 550, 890))
    sides.line([(400, 752), (391, 790), (386, 830), (387, 872)], TEAL_LINE, 5.0)
    sides.line([(520, 766), (527, 800), (531, 840), (533, 866)], TEAL_LINE, 5.0)
    lay(layer, sides, clip=(poly(BEHIND_UPPER_L) + poly(BEHIND_ARM_R)) * front)
    LAYERS["body"], SHAPES["body"] = layer, soften(shape)

    # The legs go on up under her skirt.
    for name, up in (("leg_f", LEG_F_UP), ("leg_b", LEG_B_UP)):
        layer, shape, front = layer_of(name, (poly(up), SKIN * m[name]))
        hidden = poly(up) * front
        flat(layer, rim(np.clip(m[name] + hidden, 0, 1), 3) * hidden, SKIN_LINE)
        LAYERS[name], SHAPES[name] = layer, soften(shape)


# -------------------------------------------------------------------------------- parts
PARTS, FACE = {}, {}
PIVOTS = {"head": NECK, "strand_l": (226.0, 446.0), "strand_r": (606.0, 548.0), "fore_l": ELBOW_L, "upper_l": SHOULDER_L,
          "arm_r": SHOULDER_R, "body": WAIST, "leg_f": HIP_F, "leg_b": KNEE_B}


def make_parts():
    for name, layer in LAYERS.items():
        PARTS[name] = pa.Part.cut(pa.as_image(layer), SHAPES[name], pivot=PIVOTS[name], name=name)


build_layers()
make_parts()


# --------------------------------------------------------------------------------- face
# Pieces to lay over the picture's face: an eye or the mouth painted out in the skin round it,
# and another drawn in its place in the picture's own line colours.
LASH = (34, 12, 8)                          # the dark brown of her lashes
LIP_LINE = (96, 32, 26)
MOUTH_IN = (138, 48, 52)
TONGUE = (226, 122, 120)
SKINLIKE = SKIN * (1 - HAIR) * (LUM > 150)        # (not the shaded skin along the brows and lashes)

EYE_L = [(260, 500), (272, 486), (295, 476), (325, 474), (352, 479), (373, 492), (383, 514), (381, 545), (373, 568),
         (353, 583), (322, 587), (295, 583), (277, 571), (265, 549), (258, 522)]     # her right eye (on our left), lashes and all
EYE_R = [(458, 506), (469, 489), (494, 472), (528, 468), (561, 472), (586, 484), (602, 496), (600, 513), (591, 536),
         (577, 559), (552, 571), (520, 573), (491, 567), (471, 553), (460, 530)]
MOUTH = [(356, 612), (380, 604), (420, 598), (460, 594), (502, 592), (516, 601), (510, 622), (492, 646), (463, 663),
         (430, 674), (400, 674), (378, 664), (364, 644), (356, 626)]
LIDS = {   # the line of the lashes when the eye is: shut (curving down, asleep), glad (arched up, a happy squint), half shut
    "l": {"shut": [(268, 524), (288, 542), (318, 551), (348, 545), (372, 528)],
          "glad": [(270, 548), (292, 527), (320, 519), (348, 525), (371, 545)],
          "half": [(264, 528), (290, 520), (322, 518), (352, 522), (377, 532)],
          "wing": (268, 524, -1)},
    "r": {"shut": [(466, 520), (494, 538), (528, 546), (562, 538), (592, 518)],
          "glad": [(467, 540), (497, 517), (530, 510), (563, 517), (591, 537)],
          "half": [(462, 524), (494, 514), (530, 512), (564, 515), (596, 520)],
          "wing": (592, 518, 1)},
}


def stroke(points, width, end=None, taper=0.22):
    """A brush stroke through the points, as a shape."""
    return art.ribbon(art.spline(points, closed=False, n=8), width, end, taper)


def face_piece(name, cover, shapes, keep=None):
    """`cover` (a polygon) painted in the skin round it, then `shapes` (points and a colour
    each) drawn on it. `keep`, a mask, is left as the picture has it (the lower part of a half
    shut eye)."""
    hole = poly(cover)
    layer = BASE.copy()
    fill(layer, SKINLIKE * (1 - pa.grow(hole, 3)) * MASKS["head"], pa.grow(hole, 3), reach=(4, 8, 16, 32, 64, 128))
    if keep is not None:
        layer = layer * (1 - keep[..., None]) + BASE * keep[..., None]
    x0, y0, x1, y1 = box_of(hole, pad=10)
    paint = pa.Paint((x0, y0, x1, y1))
    for points, colour in shapes:
        paint.polygon(points, colour)
    lay(layer, paint)
    shape = pa.feather(pa.grow(hole, 1), 1.5)
    return pa.Part.cut(pa.as_image(layer), shape, pivot=NECK, name=name)


def make_face():
    face = {}
    for side, eye in (("l", EYE_L), ("r", EYE_R)):
        lid = LIDS[side]
        wx, wy, out = lid["wing"]
        for kind in ("shut", "glad"):
            line = lid[kind]
            lashes = [(stroke(line, 9.0, taper=0.2), LASH)]
            if kind == "shut":                   # a flick of lashes at the outer corner
                end = line[0] if out < 0 else line[-1]
                lashes.append((stroke([end, (end[0] + 16 * out, end[1] - 6), (end[0] + 24 * out, end[1] - 14)], 6.0, 1.0, taper=0.0), LASH))
            face[f"{kind}_{side}"] = face_piece(f"{kind}_{side}", eye, lashes)
        # Half shut: the lid comes down to its line, and the eye shows below it.
        line = art.spline(lid["half"], closed=False, n=8)
        below = poly(line + [(line[-1][0] + 30, 640), (line[0][0] - 30, 640)]) * pa.shrink(poly(eye), 1)
        below = pa.shrink(below, 4)
        lashes = [(stroke(lid["half"], 11.0, taper=0.15), LASH)]
        end = lid["half"][0] if out < 0 else lid["half"][-1]
        lashes.append((stroke([end, (end[0] + 14 * out, end[1] - 8)], 6.0, 1.5, taper=0.0), LASH))
        face[f"half_{side}"] = face_piece(f"half_{side}", eye, lashes, keep=below)
    face["mouth_smile"] = face_piece("mouth_smile", MOUTH, [
        (stroke([(378, 618), (402, 636), (436, 646), (470, 640), (494, 624), (504, 610)], 7.0, taper=0.3), LIP_LINE)])
    face["mouth_o"] = face_piece("mouth_o", MOUTH, [(art.oval(436, 634, 17.0, 20.0), LIP_LINE), (art.oval(436, 634.5, 12.5, 15.5), MOUTH_IN),
                                                     (art.oval(436, 643, 8.5, 5.5), TONGUE)])
    face["mouth_cry"] = face_piece("mouth_cry", MOUTH, [(art.oval(436, 636, 26.0, 30.0), LIP_LINE), (art.oval(436, 636.5, 21.0, 25.0), MOUTH_IN),
                                                         (art.oval(436, 651, 13.0, 8.0), TONGUE)])
    face["mouth_kiss"] = face_piece("mouth_kiss", MOUTH, [
        (stroke([(430, 622), (440, 628), (436, 634)], 5.5, taper=0.2), LIP_LINE),
        (stroke([(436, 634), (442, 640), (430, 648)], 5.5, taper=0.2), LIP_LINE)])
    face["mouth_small"] = face_piece("mouth_small", MOUTH, [
        (art.spline([(408, 622), (436, 628), (466, 620), (458, 640), (436, 650), (416, 640)], n=8), LIP_LINE),
        (art.spline([(413, 626), (436, 631), (461, 624), (454, 637), (436, 645), (419, 637)], n=8), MOUTH_IN),
        (art.spline([(424, 640), (436, 636), (449, 639), (444, 644), (436, 645), (428, 644)], n=6), TONGUE)])
    return face


FACE.update(make_face())


# ------------------------------------------------------------------------------- things
# Painted from shapes with chibi_art's Canvas, in colours that go with the picture and with its
# dark line, each once, as a part with its middle at (0, 0); a clip puts one down with a matrix.
HEART, HEART_SHADE, HEART_LIGHT = (246, 124, 150), (212, 82, 116), (255, 214, 226)
GOLD, GOLD_LINE = (255, 222, 132), (150, 104, 40)
NOTE, NOTE_LINE = (120, 200, 196), (20, 58, 62)


def painted(left, top, width, height, draw, pivot=(0.0, 0.0), name=""):
    """Something painted on a chibi_art.Canvas, in units, as a part (it turns about `pivot`)."""
    cv = art.Canvas(left, top, width, height, 1.0)
    draw(cv)
    return pa.Part(Image.fromarray(cv.picture(), "RGBA"), (left, top), pivot, name)


def prop(half_width, half_height, draw, name):
    return painted(-half_width, -half_height, 2 * half_width, 2 * half_height, draw, name=name)


def _heart(cv):
    pts = [(0, 40), (-27, 13), (-37, -5), (-30, -24), (-14, -28), (0, -16), (14, -28), (30, -24), (37, -5), (27, 13)]
    m = cv.mask(art.spline(pts, n=6))
    cv.paint(m.grown(cv.units(4.0)), LINE)
    cv.paint(m, HEART)
    cv.shade(m, HEART_SHADE, depth=8, soft=2)
    cv.soft(m, art.oval(-16, -12, 9, 5, -30), HEART_LIGHT, blur=1.2, alpha=0.95)


heart = prop(46, 48, _heart, "heart")
note = prop(50, 60, lambda cv: art.note(cv, -6, 22, 52, NOTE, NOTE_LINE), "note")
notes = prop(64, 64, lambda cv: art.note(cv, 0, 22, 50, NOTE, NOTE_LINE, double=True), "notes")
star = prop(40, 40, lambda cv: art.sparkle(cv, 0, 0, 34, GOLD, GOLD_LINE), "star")
twinkle = prop(30, 30, lambda cv: art.sparkle(cv, 0, 0, 26, (255, 255, 255), (150, 170, 220)), "twinkle")


def put(part, x, y, turn=0.0, size=1.0, alpha=1.0):
    """A thing put down with its middle at (x, y) of the picture, turned and sized: an entry
    for a pose's `behind` or `before`."""
    return (part, pa.move(x, y) @ pa.turn(turn) @ pa.scale(size, size), alpha)


# The legs she walks on: the one she stands on, carried on straight up under her skirt by
# repeating one row of its shin (`CLEAN_ROW`, below the shadow the hem casts on it), so that
# however her skirt flies up there is no seam in it; and the same leg again behind it, a
# little further back and a little darker (the leg she kicks up behind her in the picture
# would not do to stand on).
BACK_STEP = 58.0                            # how far behind the other it is, across
CLEAN_ROW = 1068                            # the row of the shin that is carried on up
CLEAN_TOP = 930                             # as far as that
CLEAN_SLANT = 0.15                          # the shin leans a little: each row up starts this much further left


def make_more_parts():
    leg = PARTS["leg_f"]
    old = np.asarray(leg.image)
    ox, oy = int(leg.origin[0]), int(leg.origin[1])
    pad = int(math.ceil(CLEAN_SLANT * (CLEAN_ROW - CLEAN_TOP))) + 2
    out = np.zeros((oy + old.shape[0] - CLEAN_TOP, old.shape[1] + pad, 4), np.uint8)
    r0 = CLEAN_ROW - oy
    out[CLEAN_ROW - CLEAN_TOP:, pad:] = old[r0:]
    for y in range(CLEAN_TOP, CLEAN_ROW):
        dx = int(round(CLEAN_SLANT * (CLEAN_ROW - y)))
        out[y - CLEAN_TOP, pad - dx:pad - dx + old.shape[1]] = old[r0]
    clean = pa.Part(Image.fromarray(out, "RGBA"), (ox - pad, CLEAN_TOP), HIP_F, "leg_f_stand")
    PARTS["leg_f_stand"] = clean
    back = clean.tinted(multiply=(0.86, 0.84, 0.86))
    PARTS["leg_b_stand"] = pa.Part(back.image, (back.origin[0] + BACK_STEP, back.origin[1]),
                                   (HIP_F[0] + BACK_STEP, HIP_F[1]), "leg_b_stand")


make_more_parts()
LAYERS.clear()                              # (large, and not needed again)
SHAPES.clear()

# ------------------------------------------------------------------------------ fishing
# When she fishes (the app draws the rod, its line, the float and the catch), the hand that
# makes the peace sign is closed round the rod's handle: the two fingers it holds up are taken
# off along her knuckles, and a line closes the hand there. The fingers hid the edge of her chin
# (and the line along it came away with them), so her head has that line drawn in. For reeling
# in, her eyes squeeze shut and her teeth are set.
KNUCKLES = [(266, 737), (279, 730), (290, 727.5), (300, 726.5), (310, 724.5), (320, 723.5), (332, 723),
            (342, 723.5), (356, 728)]                                                 # where the fist is cut, and closed
FINGERS_UP = KNUCKLES + [(362, 640), (240, 640), (240, 737)]                        # what goes
FINGERTIP = [(262, 668), (286, 668), (286, 700), (262, 700)]                        # a fingertip that was cut with her head
BESIDE_UPPER = [(320, 700), (420, 700), (420, 722), (400, 724), (386, 730), (376, 739), (368, 749), (361, 763), (356, 775),
                (352, 782), (347, 787), (343, 795), (339.5, 806), (339, 836), (343, 852), (320, 860)]   # beside her upper arm
JAW = [(286, 655), (296, 664), (306, 670.5), (318, 678.5), (330, 687), (342, 695), (354, 702.5), (368, 709)]
JAW_RIM = [(298.5, 660.3), (308.5, 666.8), (320.5, 674.8), (332.5, 683.3), (344.5, 691.3)]   # the light just inside it
JAW_LINE = (70, 20, 12)                     # the dark red-brown line along her chin
JAW_SHADE = (48, 30, 44)                    # and the darker shade outside it, towards the background
JAW_LIGHT = (244, 186, 148)
TEETH, TEETH_LINE = (250, 247, 242), (178, 138, 136)


def local_mask(part, points):
    """A polygon of the picture, as a mask of a part's own pixels."""
    ox, oy = part.origin
    return pa.mask_polygon(part.image.size, [(x - ox, y - oy) for x, y in points])


def make_fishing_parts():
    fore = PARTS["fore_l"]
    data = pa.as_array(fore.image)
    hand = data[..., 3].copy()                                     # the hand as it was, fingers and all
    data[..., 3] *= 1.0 - local_mask(fore, FINGERS_UP)
    line = pa.as_array(pa.Paint(fore.box).line(KNUCKLES, LINE, 5.0).part().image)
    line[..., 3] *= hand                                           # (not out past the sides of the hand)
    PARTS["fist_l"] = pa.Part(Image.alpha_composite(pa.as_image(data), pa.as_image(line)), fore.origin, ELBOW_L, "fist_l")

    # Her upper arm without what was painted beside it, under her forearm (it shows when her
    # elbow opens as she pulls on the rod): only the arm, to its line.
    upper = PARTS["upper_l"]
    data = pa.as_array(upper.image)
    data[..., 3] *= 1.0 - local_mask(upper, BESIDE_UPPER)
    PARTS["upper_fist"] = upper.with_image(pa.as_image(data))

    head = PARTS["head"]
    data = pa.as_array(head.image)
    data[..., 3] *= 1.0 - local_mask(head, FINGERTIP)
    out = [(x - 1.6, y + 2.4) for x, y in JAW]                    # a little further out from her face
    jaw = pa.Paint((270, 640, 385, 725)).polygon(stroke(JAW_RIM, 6.0), JAW_LIGHT)
    jaw.line(out, JAW_SHADE, 8.0).line(JAW, JAW_LINE, 4.5)
    PARTS["head_jaw"] = head.with_image(pa.as_image(data)).over(jaw)


def make_fishing_face():
    face = {}
    # Squeezed shut: a ">" and a "<" of lashes, their points towards her nose.
    for side, eye, (outer_top, mid_top, point, mid_low, outer_low) in (
            ("l", EYE_L, ((272, 506), (314, 519), (352, 533), (314, 548), (276, 562))),
            ("r", EYE_R, ((594, 498), (548, 512), (500, 527), (546, 543), (590, 558)))):
        lashes = [(art.ribbon(art.spline([outer_top, mid_top, point], closed=False, n=8), 11.0, taper=0.45, taper_end=0.0), LASH),
                  (art.ribbon(art.spline([outer_low, mid_low, point], closed=False, n=8), 11.0, taper=0.45, taper_end=0.0), LASH),
                  (art.oval(point[0], point[1], 5.5, 5.5), LASH)]
        face[f"squeeze_{side}"] = face_piece(f"squeeze_{side}", eye, lashes)
    # Set: her teeth clenched, in a mouth pressed wide.
    face["mouth_set"] = face_piece("mouth_set", MOUTH, [
        (art.spline([(398, 620), (436, 615), (474, 620), (479, 633), (474, 646), (436, 651), (398, 646), (393, 633)], n=6), LIP_LINE),
        (art.spline([(404, 625), (436, 621), (468, 625), (472, 633), (468, 641), (436, 645), (404, 641), (400, 633)], n=6), TEETH),
        (stroke([(403, 633), (436, 634), (469, 633)], 2.6, taper=0.1), TEETH_LINE),
        (stroke([(422, 624), (422, 643)], 2.2, taper=0.0), TEETH_LINE),
        (stroke([(450, 624), (450, 643)], 2.2, taper=0.0), TEETH_LINE)])
    return face


make_fishing_parts()
FACE.update(make_fishing_face())
FISTED = {"fore_l": "fist_l", "upper_l": "upper_fist", "head": "head_jaw"}  # the parts a pose with `fist` draws instead

# -------------------------------------------------------------------------------- poses
VIEW = (-560.0, -1200.0, 1080.0, 1300.0)    # left, top, width, height of the scene, in the picture's pixels, from her feet
DENSITY = 0.32                              # frame pixels to one pixel of the picture

REST = dict(
    x=0.0, y=0.0,             # the whole of her moved (y < 0 is up)
    squash=0.0,               # squashed about her feet (and wider, to keep her volume); below 0 stretched
    lean=0.0,                 # leaning over from her feet, degrees (to the right above 0)
    width=1.0,                # how wide: -1 turns her round (mirrored), passing through 0 is a card turn
    sink=0.0,                 # her body lowered over her legs (pixels of the picture): sat down on the floor at SIT_DOWN
    body=0.0,                 # her body turned about her waist, degrees clockwise
    breath=0.0,               # 0 to 1: her chest filled
    head=0.0, head_x=0.0, head_y=0.0,   # her head tipped (degrees clockwise) and moved
    arm_l=0.0,                # the peace-sign arm turned at the shoulder, degrees clockwise (below 0 raises the hand)
    fore=0.0,                 # its forearm turned at the elbow
    arm_r=0.0,                # the other arm turned at the shoulder (below 0 swings it out behind her)
    legs="kick",              # "kick": as in the picture, one leg kicked up behind her; "stand": both legs to stand on
    leg_f=0.0, leg_b=0.0,     # each leg turned, under the skirt (degrees clockwise: forward, to the left): the one she
                              # stands on and a leg to stand on behind it at the hip, the one kicked up behind her at its knee
    lift_f=0.0, lift_b=0.0,   # and lifted
    step_x=0.0,               # both legs moved across, under the skirt (sat down, her feet peep out at one side)
    strand_l=0.0, strand_r=0.0,   # the hanging locks of hair: their ends pushed sideways (pixels)
    skirt=0.0,                # the hem of her skirt pushed sideways (pixels)
    flare=0.0,                # her skirt flared out (0 to 1: a twirl)
    eyes="open",              # "open", "half", "shut", "glad", "wink" (her left eye glad), "squeeze", or a pair (left, right)
    mouth="grin",             # "grin" (the picture's), "smile", "small", "o", "kiss", "cry", "set" (teeth clenched)
    fore_back=False,          # the peace-sign hand drawn behind her head (when it is lowered behind her hair)
    fist=False,               # that hand closed into a fist round a fishing rod (and her chin's edge drawn in)
    behind=(), before=(),     # things drawn behind her and in front of her: put(...) entries
    smear=(),                 # widths drawn and laid over each other, faint: the blur of a spin
)
SLACK = 1.5                                 # the soft parts stay exactly as drawn until they are moved more than this


def slack(v):
    """A displacement of a soft part, less the little that is ignored (so that standing
    still she is the picture to the pixel, whatever the springs are still doing)."""
    return 0.0 if abs(v) <= SLACK else v - math.copysign(SLACK, v)


def matrices(pose):
    """Where every part goes for a pose: name -> matrix (and the pose with everything in it)."""
    p = {**REST, **pose}
    s = p["squash"]
    w = p["width"]
    whole = (pa.move(p["x"], p["y"]) @ pa.shear(-math.tan(math.radians(p["lean"])), 0.0, FEET)
             @ pa.scale((1.0 + 0.7 * s) * w, 1.0 - s, FEET))
    body = whole @ pa.move(0.0, p["sink"]) @ pa.turn(p["body"], WAIST)
    # A breath fills her chest: it grows a little, from the waist up, and what is joined to it
    # (her head, her arms) rides up on it without growing.
    swell = (0.012 * p["breath"], 0.02 * p["breath"])
    chest = body @ pa.scale(1.0 + swell[0], 1.0 + swell[1], WAIST)

    def riding(at):
        return body @ pa.move(swell[0] * (at[0] - WAIST[0]), swell[1] * (at[1] - WAIST[1]))

    head = riding(NECK) @ pa.move(p["head_x"], p["head_y"]) @ pa.turn(p["head"], NECK)
    upper = riding(SHOULDER_L) @ pa.turn(p["arm_l"], SHOULDER_L)
    legs = whole                                # (sat down or curtsying, her knees bend under her skirt: her feet stay put)
    m = {
        "body": chest, "head": head, "strand_l": head, "strand_r": head,
        "upper_l": upper, "fore_l": upper @ pa.turn(p["fore"], ELBOW_L),
        "arm_r": riding(SHOULDER_R) @ pa.turn(p["arm_r"], SHOULDER_R),
        "leg_f": legs @ pa.move(p["step_x"], -p["lift_f"]) @ pa.turn(p["leg_f"], HIP_F),
        "leg_b": legs @ pa.move(0.0, -p["lift_b"]) @ pa.turn(p["leg_b"], KNEE_B),
        "leg_f_stand": legs @ pa.move(p["step_x"], -p["lift_f"]) @ pa.turn(p["leg_f"], HIP_F),
        "leg_b_stand": legs @ pa.move(p["step_x"], -p["lift_b"]) @ pa.turn(p["leg_b"], PARTS["leg_b_stand"].pivot),
    }
    return m, p


def on_part(pose, name, point):
    """Where a point of the picture on a part is, for a pose."""
    m, _ = matrices(pose)
    return pa.apply(m[name], point)


HEM_DROP = 190.0                            # from the waist to the hem of her skirt, about


def skirted(part, p):
    """The body with its skirt swung sideways and flared out: below the waist each point is
    pushed more the further down it is."""
    push, flare = slack(p["skirt"]), p["flare"]
    if not push and flare < 0.01:
        return part
    cx, top = WAIST[0], WAIST[1] - 10.0

    def source(x, y):
        t = art.clamp((y - top) / HEM_DROP, 0.0, 1.4)
        if t <= 0.0:
            return (x, y)
        widen = 1.0 + 0.55 * flare * t ** 1.4
        lift = 46.0 * flare * t ** 2
        return (cx + (x - push * t * t - cx) / widen, y + lift)

    return part.warped(source, pad=int(abs(push) * 2 + 140 * flare) + 4)


def draw(pose, density, smooth=2):
    """One pose as a frame (an RGBA array of the whole view)."""
    m, p = matrices(pose)
    scene = pa.Scene(VIEW, density, FEET, smooth=smooth)
    for part, matrix, alpha in p["behind"]:
        scene.draw(part, matrix, alpha)
    legs = ("leg_b", "leg_f") if p["legs"] == "kick" else ("leg_b_stand", "leg_f_stand")
    order = legs + ORDER[2:]
    if p["fore_back"]:
        order = tuple(n for n in order if n != "fore_l")
        order = order[:order.index("head")] + ("fore_l",) + order[order.index("head"):]
    eyes = p["eyes"]
    if isinstance(eyes, str):
        eyes = {"wink": ("open", "glad")}.get(eyes, (eyes, eyes))
    for name in order:
        part = PARTS[FISTED.get(name, name) if p["fist"] else name]
        if name == "body":
            part = skirted(part, p)
        elif name == "strand_l" and slack(p["strand_l"]):
            part = part.bent(dx=slack(p["strand_l"]), start=500.0, length=210.0)
        elif name == "strand_r" and slack(p["strand_r"]):
            part = part.bent(dx=slack(p["strand_r"]), start=650.0, length=150.0)
        scene.draw(part, np.round(m[name], 9))
        if name == "head":
            for side, kind in zip("lr", eyes):
                if kind != "open":
                    scene.draw(FACE[f"{kind}_{side}"], np.round(m["head"], 9))
            if p["mouth"] != "grin":
                scene.draw(FACE["mouth_" + p["mouth"]], np.round(m["head"], 9))
    for part, matrix, alpha in p["before"]:
        scene.draw(part, matrix, alpha)
    return scene.picture()


def render(pose, density=DENSITY, smooth=2):
    """What chibi_art.build_pack asks for: the frame for a pose. A pose with `smear` is drawn
    once for each of its widths as well, and those pictures are laid over each other, faint,
    behind the pose itself: the blur of a spin."""
    widths = pose.get("smear", ())
    if not widths:
        return draw(pose, density, smooth)
    plain = {**pose, "smear": (), "behind": (), "before": ()}
    total = None
    for wd in widths:
        frame = draw({**plain, "width": wd}, density, smooth).astype(np.float32)
        frame[..., :3] *= frame[..., 3:4] / 255.0
        total = frame if total is None else total + frame
    total *= 0.8 / len(widths)
    alpha = total[..., 3:4]
    blur = np.zeros_like(total)
    np.divide(total[..., :3] * 255.0, alpha, out=blur[..., :3], where=alpha > 0)
    blur[..., 3:4] = alpha
    out = Image.fromarray(np.clip(np.rint(blur), 0, 255).astype(np.uint8), "RGBA")
    out.alpha_composite(Image.fromarray(draw({**pose, "smear": ()}, density, smooth), "RGBA"))
    out = np.array(out)
    out[out[..., 3] == 0] = 0
    return out



# ---------------------------------------------------------------------------- animation
def ease(u):
    u = art.clamp(u)
    return u * u * (3.0 - 2.0 * u)


def track(t, keys):
    """A value that passes through `keys`: (time, value) or (time, value, how it gets there),
    where how is "smooth" (easing out of the last key and into this one, the default), "in"
    (gathering speed), "out" (losing it: a settle) or "line"."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0, *_), (t1, v1, *how) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-9)
            kind = how[0] if how else "smooth"
            u = ease(u) if kind == "smooth" else u * u if kind == "in" else 1.0 - (1.0 - u) ** 2 if kind == "out" else u
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def blink(t, starts, fps):
    """Eyes for a blink that starts at each of `starts`: half shut, shut, half shut."""
    for start in starts:
        k = int(math.floor((t - start) * fps + 1e-6))
        if 0 <= k < 3:
            return ("half", "shut", "half")[k]
    return "open"


def breathing(t, period):
    return 0.5 - 0.5 * math.cos(2.0 * math.pi * t / period)


def bump(t, a, up, hold, down):
    return art.bump(t, a, up, hold, down)


def rising(part, t, start, life, x, y, drift=40.0, climb=260.0, size=1.0, turn=0.0, seed=0):
    """A thing that pops up at (x, y) at `start` and floats up and away over `life` seconds,
    swaying, growing in and fading out: an entry for `before`, or nothing."""
    u = (t - start) / life
    if not 0.0 <= u < 1.0:
        return ()
    grow = ease(u / 0.18)
    fade = 1.0 - ease((u - 0.65) / 0.35)
    sway = drift * math.sin(2.0 * math.pi * (0.8 * u + 0.37 * art.rnd(seed, 1)))
    return (put(part, x + sway, y - climb * u, turn + 14.0 * math.sin(2.0 * math.pi * u + seed), size * (0.4 + 0.6 * grow),
                round(fade, 3)),)


# Where things are in the picture, for the clips.
HAND = (300.0, 712.0)                       # the peace sign
MOUTH_AT = (436.0, 634.0)
HEAD_TOP = (430.0, 120.0)
WIGGLE = 9.0                                # how far the peace sign wags at the elbow, degrees


def idle(t):
    """Stands as the picture has her, one foot kicked up behind her: she breathes, blinks and
    swings her kicked-up foot; wags her peace sign with a wink; tips her head to one side with a
    happy squint, and back. Begins and ends as the picture itself."""
    b = breathing(t, 3.0)
    wag = bump(t, 1.3, 0.15, 1.1, 0.25)
    tip = bump(t, 3.4, 0.35, 0.8, 0.45)
    pose = dict(breath=b, head_y=-3.0 * b, eyes=blink(t, (0.6, 5.0), 10),
                leg_b=5.0 * math.sin(2.0 * math.pi * t / 3.0) ** 3,
                fore=-WIGGLE * wag * math.sin(2.0 * math.pi * (t - 1.3) / 0.5) - 3.0 * tip,
                head=-6.0 * tip + 1.5 * wag, head_x=-6.0 * tip, arm_r=-3.0 * tip + 1.5 * math.sin(2.0 * math.pi * t / 6.0),
                lean=-1.2 * tip)
    if 1.4 <= t < 2.5:
        pose["eyes"] = "wink"
    if 3.6 <= t < 4.6:
        pose.update(eyes="glad", mouth="grin")
    return pose


# Walking: up on both legs, a quick little step after step to the left (the app turns her round
# for the other way). Each foot on the floor goes back under her exactly as fast as the app moves
# her forward, so it does not slide.
SOLE = 211.0                                # from her hip to the sole of her shoe, across the floor
WALK_SPEED = 0.55                           # the app walks her this many times the height of her idle clip a second
IDLE_TALL = 1069.0                          # the height of her idle clip, in the picture's pixels (a note is printed if it changes)
STRIDE = 0.5                                # seconds for two steps


def leg_reaching(ahead):
    """How far to turn a straight leg (degrees clockwise) to put its sole `ahead` of her hip
    (ahead is to the left), and how far that lifts the sole off the floor."""
    a = math.asin(art.clamp(ahead / SOLE, -1.0, 1.0))
    return math.degrees(a), SOLE * (1.0 - math.cos(a))


def walk(t):
    u = (t / STRIDE) % 1.0
    reach = WALK_SPEED * IDLE_TALL * STRIDE / 4.0                     # how far a foot goes either side of her hip
    pose = dict(legs="stand", lean=-2.5, strand_l=12.0, strand_r=12.0)
    drop = 0.0
    for side, phase in (("f", u), ("b", (u + 0.5) % 1.0)):
        if phase < 0.5:                          # on the floor, going back under her
            ahead, lift = reach * (1.0 - 4.0 * phase), 0.0
        else:                                    # lifted, coming forward
            v = (phase - 0.5) / 0.5
            ahead, lift = -reach * math.cos(math.pi * v), 30.0 * math.sin(math.pi * v) ** 0.8
        turn, rise = leg_reaching(ahead)
        pose["leg_" + side] = turn
        pose["lift_" + side] = lift - rise
        if phase < 0.5:
            drop = rise                          # her hip comes down as far as her foot on the floor rose
    pose["y"] = drop
    pose["lift_f"] += drop
    pose["lift_b"] += drop
    step = 4.0 * math.pi * u
    pose.update(head=1.6 * math.sin(step - 0.8), head_y=2.0 * math.sin(step), arm_r=8.0 * math.sin(2.0 * math.pi * u),
                fore=-4.0 * math.sin(2.0 * math.pi * u + 0.6), skirt=10.0 * math.sin(2.0 * math.pi * u - 0.9),
                breath=0.5 + 0.3 * math.sin(step))
    return pose


# Sat on the floor: her skirt spread round her, her feet peeping out under its hem.
SAT = dict(sink=78.0, flare=0.62, legs="stand", leg_f=-10.0, leg_b=-10.0, step_x=56.0, squash=0.02)


def sitting(t):
    """Sat on the floor with her skirt spread round her: she sways and hums a tune with her eyes
    happily shut, music notes floating up; wags her peace sign with a wink; and looks about."""
    b = breathing(t, 3.0)
    hum = bump(t, 1.2, 0.3, 2.6, 0.4)
    sway = math.sin(2.0 * math.pi * (t - 1.2) / 1.3) * hum
    wag = bump(t, 5.2, 0.15, 1.0, 0.25)
    look = bump(t, 7.0, 0.3, 0.6, 0.4)
    pose = dict(SAT, breath=b, head_y=-2.0 * b, eyes=blink(t, (0.5, 4.6), 10),
                head=7.0 * sway - 5.0 * look, head_x=8.0 * sway - 6.0 * look, lean=2.0 * sway, body=1.5 * sway,
                arm_r=3.0 * sway, fore=-WIGGLE * wag * math.sin(2.0 * math.pi * (t - 5.2) / 0.5) + 6.0 * hum,
                leg_f=SAT["leg_f"] + 6.0 * math.sin(2.0 * math.pi * t / 2.0) * (1 - hum),
                leg_b=SAT["leg_b"] - 6.0 * math.sin(2.0 * math.pi * t / 2.0 + 1.0) * (1 - hum))
    if hum > 0.5:
        pose.update(eyes="glad", mouth="smile")
        before = ()
        for k, start in enumerate((1.5, 2.3, 3.1)):
            before += rising(note if k % 2 == 0 else notes, t, start, 1.4, 560.0 + 30 * k, 520.0, size=0.9, seed=k)
        pose["before"] = before
    if 5.3 <= t < 6.3:
        pose["eyes"] = "wink"
    return pose


def asleep(t):
    """Asleep where she sits, her head tipped over on to her hand, her eyes shut and smiling,
    breathing slowly; the locks of her hair stir as she breathes. The app adds the Zs."""
    b = breathing(t, 4.0)
    return dict(SAT, breath=b, eyes="shut", mouth="smile", head=-13.0 + 1.5 * b, head_x=-6.0, head_y=18.0 - 4.0 * b,
                arm_l=4.0, fore=4.0 - 2.0 * b, lean=-2.0, body=-1.5, arm_r=2.0 * b,
                strand_l=-3.0 * b, strand_r=3.0 * b)


def peace_sign(t):
    """Peace Sign: a bounce on every beat, her peace sign pumped up on the beat and her other arm
    swinging, her head bobbing from side to side, a happy squint on the beat. Also shown during
    the built-in moves (which add their own motion), so it is a short, simple loop."""
    since = ((t + 0.25) % 0.5) - 0.25                                # seconds from the beat
    beat = math.cos(math.pi * since / 0.5) ** 4
    side = math.sin(2.0 * math.pi * t)
    pose = dict(y=-16.0 * beat, squash=0.03 * (1.0 - beat) - 0.015, head=5.0 * side, head_x=6.0 * side,
                fore=-14.0 * beat + 4.0, arm_l=-6.0 * beat, arm_r=-10.0 * side, lean=1.5 * side, leg_b=-8.0 * beat,
                skirt=-8.0 * side, breath=beat)
    if abs(since) < 0.08:
        pose["eyes"] = "glad"
    return pose


def twirl(t):
    """Twirl: up on her toes, she spins round twice on the spot with her skirt flaring out and
    sparkles all round; curtsies; and comes back up with a wink and her peace sign."""
    pose = dict(legs="stand")
    if t < 0.5:                                      # a little hop up on to both feet
        u = t / 0.5
        hop = math.sin(math.pi * u)
        pose.update(y=-34.0 * hop, squash=0.05 * art.bump(u, 0.15, 0.1, 0.0, 0.15) - 0.03 * hop, eyes="glad",
                    fore=-8.0 * u, arm_r=-14.0 * ease(u))
        if u < 0.5:
            pose["legs"] = "kick"
        return pose
    if t < 2.5:                                      # two turns
        u = (t - 0.5) / 2.0
        turned = 720.0 * (u - math.sin(2.0 * math.pi * u) / (2.0 * math.pi))
        rate = 720.0 * (1.0 - math.cos(2.0 * math.pi * u)) / 2.0
        fast = min(1.0, rate / 500.0)
        width = math.cos(math.radians(turned))
        width = math.copysign(max(abs(width), 0.02), width)
        step = rate / 20.0
        pose.update(width=width, flare=0.9 * fast, y=-10.0 * math.sin(math.pi * u), arm_r=-14.0 - 26.0 * fast,
                    fore=-8.0 - 10.0 * fast, arm_l=-8.0 * fast, eyes="glad", strand_l=-18.0 * fast, strand_r=18.0 * fast,
                    head=3.0 * math.sin(2.0 * math.pi * u))
        if step > 6.0:
            pose["smear"] = tuple(round(math.cos(math.radians(turned + step * (k - 3) / 3.0)), 3) for k in range(7))
        before = ()
        for k in range(5):
            a = math.radians(turned * 0.7 + 72.0 * k)
            r = 300.0 + 40.0 * math.sin(3.0 * a)
            x, y = FEET[0] + r * math.cos(a), 900.0 - 260.0 * k / 4.0 + 20.0 * math.sin(a)
            alpha = round(art.clamp(2.5 * fast) * (0.55 + 0.45 * math.sin(a)), 3)
            before += (put(star if k % 2 else twinkle, x, y, turned * 0.5, 1.0 + 0.3 * (k % 3), alpha),)
        pose["before"] = before
        return pose
    if t < 3.3:                                      # a curtsy
        u = (t - 2.5) / 0.8
        bow = math.sin(math.pi * u)
        pose.update(sink=22.0 * bow, head=-8.0 * bow, head_y=10.0 * bow, lean=-3.0 * bow, eyes="shut" if 0.2 < u < 0.8 else "half",
                    mouth="smile", arm_r=-14.0 * (1.0 - ease(u * 2.0)), fore=-8.0 * (1.0 - ease(u * 2.0)), flare=0.25 * bow,
                    leg_f=4.0 * bow, leg_b=-6.0 * bow)
        return pose
    u = (t - 3.3) / 0.7                              # up again, back on one foot, with a wink
    wag = math.sin(2.0 * math.pi * u * 1.5) * (1.0 - u)
    pose.update(legs="kick", fore=-WIGGLE * wag, head=-3.0 * math.sin(math.pi * u), eyes="wink" if u < 0.8 else "open")
    return pose


def blown_kiss(t):
    """Blown Kiss: she sways from side to side; brings her hand to her lips for a kiss with her
    eyes shut; throws it out to us with a wink, and hearts float up from her hand."""
    pose = {}
    if t < 1.6:                                      # swaying to the beat
        side = math.sin(2.0 * math.pi * t / 0.8)
        pose.update(head=6.0 * side, head_x=7.0 * side, lean=2.0 * side, skirt=-10.0 * side, arm_r=-6.0 * side,
                    fore=-6.0 * side, leg_b=4.0 * side, eyes="glad" if abs(side) > 0.9 else "open")
        return pose
    if t < 2.4:                                      # her hand to her lips
        u = ease((t - 1.6) / 0.35)
        pose.update(fore=34.0 * u, arm_l=8.0 * u, head=-4.0 * u, head_x=-4.0 * u, eyes="half" if u < 0.6 else "shut",
                    mouth="kiss" if u > 0.5 else "grin", breath=u)
        return pose
    if t < 3.2:                                      # and out to us
        u = (t - 2.4) / 0.8
        out = ease(u / 0.3)
        pose.update(fore=34.0 - 56.0 * out + 10.0 * ease((u - 0.3) / 0.7), arm_l=8.0 - 16.0 * out + 8.0 * ease((u - 0.3) / 0.7),
                    head=-4.0 + 8.0 * out - 4.0 * ease((u - 0.4) / 0.6), eyes="wink", mouth="kiss" if u < 0.3 else "grin",
                    lean=-2.0 * math.sin(math.pi * u), breath=1.0 - u)
    else:
        u = (t - 3.2) / 0.8
        pose.update(fore=-12.0 * (1.0 - ease(u)), head=0.0, eyes="open" if u > 0.3 else "wink")
    before = ()
    for k, start in enumerate((2.5, 2.75, 3.0)):
        before += rising(heart, t, start, 1.2 - 0.15 * k, 230.0 - 40.0 * k, 690.0 - 30.0 * k, drift=30.0, climb=300.0,
                         size=0.8 + 0.25 * (k == 1), turn=-14.0 + 12.0 * k, seed=k)
    pose["before"] = before
    return pose


def happy_hop(t):
    """Happy Hop: four hops on the spot, from one foot to the other, kicking the other up behind
    her; her skirt bouncing, her arms swinging, and music notes on the last."""
    k = int(t / 0.5) % 4
    u = (t % 0.5) / 0.5
    hop = math.sin(math.pi * u)
    land = art.bump(u, 0.0, 0.0, 0.0, 0.18) + art.bump(u, 1.0, 0.12, 0.0, 0.0)
    left = k % 2 == 0
    pose = dict(legs="stand", y=-48.0 * hop, squash=0.05 * land - 0.03 * hop, lean=(-3.0 if left else 3.0) * hop,
                head=(5.0 if left else -5.0) * hop, head_x=(4.0 if left else -4.0) * hop, skirt=(10.0 if left else -10.0) * hop,
                arm_r=(-16.0 if left else 8.0) * hop, fore=(-14.0 if left else 6.0) * hop, eyes="glad" if hop > 0.6 else "open",
                breath=hop)
    kick = 34.0 * hop
    if left:
        pose.update(leg_b=-kick, lift_b=30.0 * hop, leg_f=4.0 * hop)
    else:
        pose.update(leg_f=-kick, lift_f=30.0 * hop, leg_b=4.0 * hop, step_x=0.0)
    if k == 3:
        pose["before"] = rising(notes, t, 1.5, 0.5, 560.0, 420.0, climb=120.0, size=0.9, seed=4)
    pose["before"] = pose.get("before", ()) + rising(note, t, 0.1, 1.6, 230.0, 500.0, climb=280.0, size=0.8, seed=2)
    return pose


def carried(t):
    """Picked up: she dangles, her feet paddling, her free arm waving, her skirt and her hair
    swinging under her; surprised, but not unhappy."""
    a = 2.0 * math.pi * t / 0.4
    return dict(legs="stand", mouth="o", lean=3.0 * math.sin(a), head=-3.5 * math.sin(a + 0.6), squash=-0.02,
                leg_f=10.0 + 14.0 * math.sin(a), leg_b=-10.0 + 14.0 * math.sin(a + 2.6),
                lift_f=10.0 + 8.0 * math.sin(a + 1.0), lift_b=10.0 - 8.0 * math.sin(a + 1.0),
                arm_r=-22.0 + 10.0 * math.sin(a + 0.8), fore=-16.0 + 14.0 * math.sin(a + 1.6),
                skirt=-14.0 * math.sin(a - 0.8), strand_l=8.0 * math.sin(a - 1.0), strand_r=8.0 * math.sin(a - 1.2))


def falling(t):
    """Dropped: her mouth wide, her arms flung up, her legs apart, her skirt and her hair blown
    up round her."""
    a = 2.0 * math.pi * t / 0.24
    return dict(legs="stand", mouth="cry", squash=-0.04 + 0.012 * math.sin(a), head=-2.0 + 2.0 * math.sin(a),
                leg_f=12.0 + 5.0 * math.sin(a), leg_b=-12.0 + 5.0 * math.sin(a + 2.0), lift_f=6.0, lift_b=12.0,
                arm_r=-48.0 + 5.0 * math.sin(a + 1.0), arm_l=-12.0, fore=-26.0 + 6.0 * math.sin(a + 0.5),
                flare=0.7 + 0.08 * math.sin(a + 1.0), strand_l=-16.0 + 3.0 * math.sin(a), strand_r=16.0 + 3.0 * math.sin(a + 1.0))


# Fishing: the app draws the rod from the "grip" of each clip (see GRIPS), so her fist stays on
# it in every frame, whatever the rest of her does.
FIST = (312.0, 745.0)                       # the middle of her fist, as the picture has her hand
GRIPS = {"fish_hold": FIST,                 # where her fist holds the rod while she waits: where the picture has it
         "fish_reel": (342.0, 752.0)}       # and while she reels in, leaning back: closer in to her


def holding(pose, at):
    """The pose with the arm that makes the peace sign turned at the shoulder and the elbow so
    that the middle of her fist is at `at` (the picture's pixels), however the rest of her has
    moved; of the two ways the elbow could bend, the one nearer the picture's."""
    m, _ = matrices({**pose, "arm_l": 0.0, "fore": 0.0})
    tx, ty = pa.apply(np.linalg.inv(m["upper_l"]), at)           # where `at` is, as the picture has her arm
    (sx, sy), (ex, ey), (hx, hy) = SHOULDER_L, ELBOW_L, FIST
    upper, lower = math.hypot(ex - sx, ey - sy), math.hypot(hx - ex, hy - ey)
    reach = math.hypot(tx - sx, ty - sy)
    if not abs(upper - lower) < reach < upper + lower:
        sys.exit(f"her fist cannot reach {at}")
    bend = math.acos((upper * upper + reach * reach - lower * lower) / (2.0 * upper * reach))
    best = None
    for side in (1.0, -1.0):
        a = math.atan2(ty - sy, tx - sx) + side * bend
        elbow = (sx + upper * math.cos(a), sy + upper * math.sin(a))
        arm = math.degrees(a - math.atan2(ey - sy, ex - sx))
        fore = math.degrees(math.atan2(ty - elbow[1], tx - elbow[0]) - math.atan2(hy - ey, hx - ex)) - arm
        arm, fore = (arm + 180.0) % 360.0 - 180.0, (fore + 180.0) % 360.0 - 180.0
        if best is None or abs(arm) + abs(fore) < abs(best[0]) + abs(best[1]):
            best = (arm, fore)
    return {**pose, "arm_l": round(best[0], 3), "fore": round(best[1], 3)}


def fish_hold(t):
    """Fishing, waiting for a bite: she stands as in the picture, one foot kicked up behind her
    and swinging slowly, with the rod (drawn by the app) in the hand that made the peace sign,
    now a fist round its handle, and her other hand on her skirt. She breathes calmly and watches
    the float, her head tipped a little towards the water and her eyes lowered; blinks; looks up
    along the line for a moment, blinks, and looks back down."""
    b = breathing(t, 4.0)
    look = bump(t, 1.9, 0.3, 1.0, 0.4)                               # looks up along the line
    sway = math.sin(2.0 * math.pi * t / 4.0)
    pose = dict(fist=True, mouth="smile", breath=b, body=0.8 * sway, lean=0.4 * sway,
                head=-4.0 + 3.5 * look + 1.0 * sway, head_x=-3.0 + 2.5 * look, head_y=4.0 - 2.5 * b - 3.0 * look,
                leg_b=5.0 * math.sin(2.0 * math.pi * t / 2.0), arm_r=1.5 * math.sin(2.0 * math.pi * t / 4.0 + 0.6))
    if look > 0.5:
        pose["eyes"] = blink(t, (2.6,), 10)
    else:
        pose["eyes"] = "shut" if 1.0 <= t < 1.1 else "half"
    return holding(pose, GRIPS["fish_hold"])


def fish_reel(t):
    """Fishing, reeling in a catch: up on both feet and braced, she leans back and pulls in
    small, quick tugs, two to the loop, her eyes squeezed shut and her teeth set, the rod (drawn
    by the app, bent) in her fist; her other arm swings back with each tug."""
    u = (t / 0.4) % 1.0
    tug = math.sin(math.pi * u ** 0.6)                               # quickly back, and slowly forward again
    pose = dict(fist=True, legs="stand", eyes="squeeze", mouth="set", breath=0.5 + 0.5 * tug,
                lean=5.0 + 3.5 * tug, body=3.0 + 2.5 * tug, head=2.0 + 2.5 * tug, head_x=-2.0, head_y=2.0 * tug,
                squash=0.012 * tug, arm_r=-6.0 - 8.0 * tug,
                leg_f=10.0, leg_b=-6.0,              # her front foot forward and the other back,
                lift_f=-4.2, lift_b=0.8)             # moved so that, turned, both soles are on the floor
    return holding(pose, GRIPS["fish_reel"])


def prepare(poses, fps, loops):
    """Follow-through: the hanging locks of her hair and the hem of her skirt are on springs, so
    they start late, swing past and settle after whatever she does."""
    for p in poses:
        p["_side"] = p.get("x", 0.0) + 9.0 * p.get("lean", 0.0) + 4.0 * p.get("body", 0.0) + 0.8 * p.get("head_x", 0.0)
        p["_down"] = p.get("y", 0.0) + p.get("sink", 0.0)
    side, down, nod = art.motion(poses, "_side", fps, loops), art.motion(poses, "_down", fps, loops), art.motion(poses, "head", fps, loops)
    for p, a, b, c in zip(poses, side, down, nod):
        p["_vs"], p["_vd"], p["_vh"] = a, b, c
    springs = {
        "strand_l": (lambda p, i: art.clamp(p.get("strand_l", 0.0) - 0.05 * p["_vs"] - 0.4 * p["_vh"] + 0.02 * p["_vd"], -30.0, 30.0), 2.4, 0.3),
        "strand_r": (lambda p, i: art.clamp(p.get("strand_r", 0.0) - 0.05 * p["_vs"] - 0.4 * p["_vh"] - 0.02 * p["_vd"], -30.0, 30.0), 2.6, 0.3),
        "skirt": (lambda p, i: art.clamp(p.get("skirt", 0.0) - 0.06 * p["_vs"], -40.0, 40.0), 2.0, 0.35),
    }
    out = art.follow(poses, fps, loops, springs)
    for p in out:
        for key in ("strand_l", "strand_r", "skirt"):
            p[key] = round(p[key], 1)
        for key in ("_side", "_down", "_vs", "_vd", "_vh"):
            p.pop(key, None)
    return out


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 6.0, 10, 1.0),
    "walk": (None, walk, STRIDE, 24, 1.0),
    "sit": (None, sitting, 8.0, 10, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Peace Sign", peace_sign, 1.0, 20, 1.0),
    "dance_twirl": ("Twirl", twirl, 4.0, 20, 0.75),
    "dance_blown_kiss": ("Blown Kiss", blown_kiss, 4.0, 20, 0.75),
    "dance_happy_hop": ("Happy Hop", happy_hop, 2.0, 20, 0.75),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
}

SHOWCASE = [
    # The picture in the README (docs/hana.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.1, None),
    ("Twirl", "dance_twirl", 1.5, (255, 170, 210)),
    ("Blown Kiss", "dance_blown_kiss", 2.9, (255, 140, 170)),
    ("Happy Hop", "dance_happy_hop", 0.25, (150, 220, 210)),
    ("Sitting", "sit", 2.0, None),
    ("Napping", "sleep", 2.0, None),
]

TARGET_HEIGHT = 162                       # how tall build_pack makes her standing still, bun to shoe, in pixels on screen at 100%
QUALITY = 95                              # the sheets' colours are saved a little lossily (losslessly they would be several times larger)


# ------------------------------------------------------------------------------- checks
def check():
    """Compares the first frame of the idle clip, drawn at the picture's own size, with the
    picture: inside the figure they should be the same, give or take a rounding."""
    _, clip, seconds, fps, _ = CLIPS["idle"]
    pose = prepare([clip(i / fps) for i in range(int(round(seconds * fps)))], fps, True)[0]
    frame = render(pose, 1.0, smooth=1)
    x0, y0 = -int(round(FEET[0] + VIEW[0])), -int(round(FEET[1] + VIEW[1]))
    got = frame[y0:y0 + SIZE[1], x0:x0 + SIZE[0]].astype(np.int16)
    differs = np.abs(got[..., :3] - RGB).max(axis=2)
    ring = (FIGURE > 0.5) & (INSIDE < 0.5)
    for name, region in (("inside the figure", INSIDE > 0.5),
                         ("the ring one pixel wide round it (background in the picture, painted in the colour of the outline)", ring)):
        d, solid = differs[region], got[..., 3][region] == 255
        print(f"{name}: {int(region.sum())} pixels, {int((~solid).sum())} not solid, {int((d > 1).sum())} differ by more than 1 "
              f"(of 255), the most {int(d.max())}, on average {d.mean():.3f}")
    beyond = FIGURE < 0.5
    print(f"beyond that: {int((got[..., 3][beyond] > 0).sum())} pixels drawn, all part see-through (the soft edge), "
          f"and {int((got[..., 3][pa.grow(FIGURE, 1) < 0.5] > 0).sum())} more than a pixel out")
    tall = np.nonzero(frame[..., 3].any(axis=1))[0]
    print(f"standing, she is {tall[-1] - tall[0] + 1} pixels of the picture tall")
    manifest = PACK / "character.json"
    if manifest.exists():
        # The app shows the idle clip, as tall as its frames are (less their margin), `height` pixels high.
        pack = json.loads(manifest.read_text())
        with Image.open(PACK / pack["clips"]["idle"]["file"]) as sheet:
            on_screen = pack["height"] / (sheet.height // pack["clips"]["idle"]["rows"] - 4) * DENSITY
        print(f"in the pack as built (height {pack['height']}), that is {(tall[-1] - tall[0] + 1) * on_screen:.1f} pixels on screen at 100%")


def save_parts(folder):
    """Every part on its own, and her standing, walking and sitting on a white, a bright green
    and a nearly black ground, to look at."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, part in {**PARTS, **FACE}.items():
        part.image.save(folder / f"{name}.png")
    poses = [("standing", CLIPS["idle"][1](0.0))]
    for key, label, moment in (("walk", "walking", 0.1), ("sit", "sitting", 0.5), ("dance_twirl", "twirling", 1.0)):
        if key in CLIPS:
            poses.append((label, CLIPS[key][1](moment)))
    for label, pose in poses:
        frame = Image.fromarray(render(pose, 0.5), "RGBA")
        page = Image.new("RGBA", (frame.width * 3, frame.height))
        for k, ground in enumerate(((255, 255, 255), (40, 220, 60), (14, 14, 18))):
            tile = Image.new("RGBA", frame.size, ground + (255,))
            tile.alpha_composite(frame)
            page.paste(tile, (k * frame.width, 0))
        page.convert("RGB").save(folder / f"_{label}.png")
    print(f"saved {len(PARTS) + len(FACE)} parts and {len(poses)} poses in {folder}")



def main():
    if "--showcase" in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        path = Path(args[0]) if args else PACK.parent.parent / "docs" / "hana.png"
        art.showcase(path, SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--check" in sys.argv:
        check()
        return
    if "--parts" in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        save_parts(args[0] if args else "parts")
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    # (Points are given from her feet, as VIEW is.)
    points = {key: {"grip": (x - FEET[0], y - FEET[1])} for key, (x, y) in GRIPS.items()}
    manifest = art.build_pack(PACK, "Hana", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only,
                              quality=QUALITY, facing="left", points=points)
    if not only or "idle" in only:
        # The walk is made for the speed the app moves her at, which goes by the height of the idle clip.
        idle_clip = manifest["clips"]["idle"]
        with Image.open(PACK / idle_clip["file"]) as sheet:
            tall = (sheet.height // idle_clip["rows"] - 4) / DENSITY
        if abs(tall - IDLE_TALL) > 0.01 * IDLE_TALL:
            print(f"note: the idle clip is now {tall:.0f} pixels of the picture tall; set IDLE_TALL to that and build walk again, "
                  f"or her feet will slide as she walks")


if __name__ == "__main__":
    main()
