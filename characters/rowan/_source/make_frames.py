"""Rowan, the hooded swordsman: a picture puppet.

    python3 make_frames.py                 # every clip and character.json
    python3 make_frames.py idle dance      # only the clips named
    python3 make_frames.py fish_hold fish_reel fish_stow fish_unstow fish_walk   # the fishing clips
    python3 make_frames.py --showcase      # draws docs/rowan.png, the picture in the README
    python3 make_frames.py --check         # compares him standing still with the picture, and prints how far apart they are

His look is `reference.jpg`, a picture supplied by the app's author (made with an AI image
generator). This script cuts that picture into parts (the head in its hood, the sword in his
fist, the forearm that holds it, the other forearm, the body, each leg, the cape in two
halves and its back, the point of the hood, a lock of hair), paints in what each part covered,
and moves, turns and bends the parts frame by frame, like a cut-out puppet. Standing still he
is the picture itself. Eyelids, other mouths, his back, the cloth he polishes with, his fist
and his sword each on their own (to put the sword away to fish) and the effects (light on the
blade, wind, sparks, a sleeper's bubble) are painted here.

The kit is tools/puppet_art.py (masks, parts, matrices, bends) and tools/chibi_art.py (the
springs, the shapes for effects, and the builder that writes the sheets and character.json).
Everything is measured in the picture's own pixels, from its top-left corner. See README.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art          # noqa: E402
import puppet_art as pa          # noqa: E402

# ------------------------------------------------------------------------- the picture
PICTURE = pa.load(HERE / "reference.jpg")
SIZE = PICTURE.size
RGB = np.asarray(PICTURE.convert("RGB")).astype(np.int16)
LUM = (RGB * np.array([0.299, 0.587, 0.114])).sum(axis=2)
GROUND = 15                                 # the picture's background is this grey, give or take a level or two
RED, GREEN, BLUE = RGB[..., 0], RGB[..., 1], RGB[..., 2]
# The wine red of the hood and the tunic (not their dark lines): for cutting steel and leather away from them.
REDDISH = ((RED - GREEN >= 28) & (BLUE - GREEN >= 2) & (RED >= 70)).astype(np.float32)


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


def without_spurs(mask, core):
    """`mask` without whatever sticks out of it thinner than five pixels (bits of some other
    line it has caught), except that every pixel of `core` stays."""
    opened = pa.grow(pa.shrink(mask, 2), 2)
    return np.maximum(core, mask * (opened > 0.5)).astype(np.float32)


def joined(mask, seed):
    """The pixels of a mask that are joined to the one at `seed` (so: without stray specks)."""
    return pa.mask_flood(Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), "L"), seed, 10)


def box_of(mask, pad=0):
    ys, xs = np.nonzero(mask > 0.5)
    return (max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0),
            min(int(xs.max()) + pad + 1, SIZE[0]), min(int(ys.max()) + pad + 1, SIZE[1]))


def figure():
    """The figure without its background. The picture is a JPEG, so its dark outline is
    followed by a row of pixels darker than the background; those count as background too."""
    clipped = Image.fromarray(np.maximum(RGB, GROUND).astype(np.uint8), "RGB")
    mask = pa.figure_mask(clipped, tolerance=9, background=(GROUND,) * 3)
    return joined(mask, (500, 800))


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
    a = top[..., 3:4]
    if clip is not None:
        a = a * clip[y0:y0 + h, x0:x0 + w, None]
    layer[y0:y0 + h, x0:x0 + w, :3] = layer[y0:y0 + h, x0:x0 + w, :3] * (1 - a) + top[..., :3] * a
    return layer


# ------------------------------------------------------------------------------ cutting
# Polygons in the picture's pixels. Where a part ends at the edge of the figure the polygon
# is drawn wide and the figure's own edge decides; where it meets another part it follows
# the dark line between them.
P_SWORD = [(50, 60), (95, 60), (175, 135), (230, 300), (268, 395), (279, 430), (292, 455), (303, 480), (307, 497),
           (314, 501), (326, 495), (333, 489), (335, 468), (345, 462), (356, 465), (359, 480), (356, 500), (358, 513),
           (350, 524), (340, 520), (333, 524), (325, 534), (320, 543), (336, 546), (348, 556), (355, 572), (357, 590),
           (356, 610), (351, 628), (352, 640), (360, 652), (368, 660), (374, 668), (375, 694), (355, 700), (328, 697),
           (300, 640), (262, 628), (240, 590), (150, 600), (150, 520), (60, 200)]
P_PATCH_L = [(433, 608), (455, 603), (480, 609), (510, 622), (531, 637), (538, 660), (537, 674), (520, 676), (490, 676),
             (477, 674), (476, 690), (466, 696), (448, 693), (451, 675), (449, 650), (443, 628)]
P_FOREARM = [(350, 566), (365, 571), (385, 584), (405, 597), (422, 606), (430, 611), (440, 611), (448, 625), (451, 650),
             (453, 675), (448, 693), (420, 692), (400, 682), (380, 670), (362, 657), (350, 645), (340, 620), (335, 590),
             (340, 566)]
HOOD_EDGE = [(277, 432), (278, 465), (290, 505), (312, 545), (343, 580), (385, 609), (425, 632), (455, 646)]   # hidden by the sword arm
HOOD_UNDER = [(485, 653), (515, 652), (533, 653)]                                  # and by the shoulder plate
P_HEAD = [(235, 225), (255, 330), (274, 400)] + HOOD_EDGE + HOOD_UNDER + [
    (545, 665), (560, 676), (580, 688), (598, 696), (612, 692), (630, 686), (650, 680), (670, 675), (690, 670),
    (710, 664), (740, 656), (765, 648), (790, 636),                                # the lower edge of the cowl
    (830, 620), (880, 420), (890, 380), (890, 300), (830, 80), (430, 60), (235, 180)]
P_TIP = [(303, 206), (283, 212), (230, 232), (228, 260), (264, 310), (292, 331), (299, 338), (307, 300), (323, 270),
         (334, 247), (319, 228)]                                                     # the point of his hood
P_STRAND = [(768, 300), (794, 311), (835, 344), (892, 380), (890, 406), (840, 403), (816, 397), (800, 385), (792, 362),
            (787, 343), (779, 322)]                                                  # the lock of hair that flicks out
P_CUFF_R = [(662, 712), (705, 716), (738, 742), (752, 760), (752, 790), (742, 806), (738, 803), (726, 797), (710, 791),
            (693, 786), (676, 787), (670, 775), (666, 750)]
P_OFF_FORE = [(670, 790), (682, 780), (735, 795), (742, 806), (716, 831), (703, 851), (702, 866), (688, 869), (681, 852),
              (670, 842)]
P_TORSO = [(428, 702), (432, 715), (445, 728), (478, 745), (470, 770), (471, 800), (478, 815), (480, 830), (478, 848),
           (463, 870), (455, 900), (452, 908), (480, 920), (510, 933), (538, 943), (562, 948), (585, 951), (592, 935),
           (600, 923), (612, 932), (642, 944), (670, 933), (698, 916), (709, 905), (700, 880), (692, 862), (694, 850),
           (698, 825), (702, 806), (742, 806), (756, 790), (756, 756), (742, 736), (718, 712), (722, 700), (710, 686),
           (696, 666), (690, 650), (600, 645), (520, 640), (470, 625), (440, 610), (446, 628), (449, 650), (451, 675),
           (448, 693)]
P_LEG_L = [(456, 905), (452, 950), (451, 982), (441, 995), (439, 1008), (441, 1016), (410, 1030), (405, 1160),
           (500, 1160), (514, 1090), (534, 1074), (533, 1048), (543, 1040),
           (542, 1028), (540, 1012), (547, 990), (562, 953), (575, 890), (470, 870)]
P_LEG_R = [(600, 925), (601, 940), (606, 965), (615, 990), (618, 1012), (620, 1030), (620, 1062), (630, 1070),
           (640, 1150), (760, 1150), (760, 1100), (735, 1040), (722, 1000),
           (715, 998), (700, 960), (694, 930), (700, 880), (600, 880)]
CAPE_EDGE = [(396, 700), (409, 680), (425, 653), (440, 633)]                     # its edge behind the sword arm
P_CAPE_L = [(230, 700)] + CAPE_EDGE + [(470, 650), (512, 700), (512, 1026), (470, 1020), (442, 1018), (412, 1012),
                                       (382, 994), (350, 984), (340, 1000), (348, 1075), (300, 1095), (230, 1095)]
CAPE_HEM = [(442, 1014), (470, 1018), (500, 1022), (540, 1029), (563, 1031), (592, 1024), (620, 1014), (660, 990),
            (700, 966), (742, 976)]             # the hem of the cape, behind his legs
P_CAPE_R = [(640, 700), (850, 700), (850, 1070), (760, 1070), (742, 1000), (742, 984), (700, 975), (640, 1008)]
P_CAPE_MID = [(520, 700), (650, 700), (715, 900), (715, 972), (700, 975), (620, 1016), (592, 1026), (563, 1033),
              (540, 1031), (500, 1024), (442, 1016), (440, 900)]

MASKS = {}                                  # name -> the pixels of the picture that are that part's own


def cut_masks():
    """Which pixels of the picture are whose, from the front part to the back."""
    taken = np.zeros(SIZE[::-1], np.float32)

    def take(name, mask):
        mask = np.clip(mask * FIGURE - taken, 0.0, 1.0)
        mask = (mask > 0.5).astype(np.float32)
        MASKS[name] = mask
        np.maximum(taken, mask, out=taken)
        return mask

    for name, outline, inside in (("sword", P_SWORD, (180, 300)), ("patch_l", P_PATCH_L, (495, 650)), ("forearm", P_FOREARM, (400, 640))):
        core = joined(poly(outline) * (1 - REDDISH) * FIGURE, inside)
        take(name, without_spurs(with_line(core, 58, 2), core))
    take("tip", poly(P_TIP))
    take("strand", poly(P_STRAND) * (1 - REDDISH))
    take("head", poly(P_HEAD))
    take("cuff_r", with_line(poly(P_CUFF_R), 50))
    take("off_fore", with_line(poly(P_OFF_FORE), 42, 2))
    take("torso", with_line(poly(P_TORSO), 50))
    take("leg_l", with_line(poly(P_LEG_L), 45))
    take("leg_r", with_line(poly(P_LEG_R), 45))
    take("cape_l", poly(P_CAPE_L))
    take("cape_r", poly(P_CAPE_R))
    take("cape_mid", poly(P_CAPE_MID))
    left = np.clip(FIGURE - taken, 0, 1)
    if left.sum() > 40:
        sys.exit(f"{int(left.sum())} pixels of the figure belong to no part")
    MASKS["cape_mid"] = np.clip(MASKS["cape_mid"] + left, 0, 1)

    # A part that swings right away from the one behind it takes the soft edge of its own
    # outline along: the row or two of the other part's pixels that its dark line shows in.
    for fronts, backs in ((("sword", "forearm"), ("head", "cape_l")), (("off_fore",), ("torso", "cape_r"))):
        for back in backs:
            for front in fronts:
                near = pa.grow(MASKS[front], 3) * MASKS[back]
                if not near.any():
                    continue
                plain = fill(BASE.copy(), MASKS[back] * (LUM > 45) * (1 - near), near, reach=(3, 6, 12))
                ghost = near * (np.abs(plain[..., :3] - BASE[..., :3]).max(axis=2) > 0.1)
                ghost = without_spurs(np.clip(MASKS[front] + ghost, 0, 1), MASKS[front]) * ghost
                MASKS[front] = np.clip(MASKS[front] + ghost, 0, 1)
                MASKS[back] = np.clip(MASKS[back] - ghost, 0, 1)


cut_masks()

# Where things turn (the picture's pixels).
GRIP = (314.0, 586.0)                       # the sword, in his fist
SHOULDER = (480.0, 645.0)                   # the sword arm, under the shoulder plate
ELBOW = (712.0, 780.0)                      # the other forearm, inside its cuff
HAND = (688.0, 835.0)                       # the middle of its hand (on his hip in the picture)
NECK = (592.0, 652.0)
HIP_L, HIP_R = (502.0, 915.0), (655.0, 915.0)
FEET = (585.0, 1146.0)

LINE = (45, 37, 36)                         # the picture's outline, where it is not coloured
HOOD_LINE = (62, 28, 35)
GLOVE = (67, 62, 66)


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
ORDER = ("cape_mid", "cape_l", "cape_r", "leg_l", "leg_r", "torso", "off_fore", "cuff_r", "head", "tip", "strand",
         "forearm", "patch_l", "sword")
FIXED_ON = {"torso": ("cuff_r", "patch_l")}  # parts in front that never move against the one behind


def build_layers():
    m = MASKS
    ys, xs = np.mgrid[0:SIZE[1], 0:SIZE[0]]

    def layer_of(name, *hidden, least=45):
        """A part's picture and shape: its own pixels, what is hidden of it (each of `hidden`
        is a mask, or a mask and the pixels to take its colours from), and a few pixels more
        beneath everything in front of it, so that no gap opens where two parts meet."""
        after = ORDER[ORDER.index(name) + 1:]
        fixed = FIXED_ON.get(name, ())
        front = np.clip(sum(m[n] for n in after if n not in fixed), 0, 1) if after else np.zeros_like(m[name])
        kept = np.clip(sum(m[n] for n in fixed), 0, 1) if fixed else np.zeros_like(m[name])
        whole = np.clip(m[name] + kept, 0, 1)
        hidden = [(h, None) if not isinstance(h, tuple) else h for h in hidden]
        for mask, _ in hidden:
            whole = np.clip(whole + mask * front, 0, 1)
        tuck = pa.grow(whole, 3) * front
        layer = BASE.copy()
        colours = bright(m[name], least)
        fill(layer, colours, tuck, reach=(2, 4, 8, 16))
        for mask, source in hidden:
            fill(layer, colours if source is None else source, pa.grow(mask * front, 3) * front, reach=(3, 6, 12, 24, 48, 96))
        return layer, np.clip(whole + tuck, 0, 1), front

    # The sword and his fist, the shoulder plate, the cuff, the point of his hood and the lock
    # of hair that flicks out: as they are.
    for name in ("sword", "patch_l", "cuff_r", "tip", "strand"):
        LAYERS[name], SHAPES[name] = BASE.copy(), soften(m[name])

    # The forearm goes on under the fist (a round wrist) and under the shoulder plate.
    wrist = np.clip(disc(GRIP, 30) + poly([(352, 562), (356, 650), (322, 616), (322, 558)]), 0, 1) * m["sword"]
    elbow = np.clip(disc(SHOULDER, 30) + poly([(446, 611), (482, 616), (482, 676), (446, 694)]), 0, 1) * m["patch_l"]
    layer, shape, front = layer_of("forearm", wrist,
                                   (elbow, bright(m["forearm"], 70) * poly([(418, 600), (452, 600), (452, 700), (418, 700)])))
    shape = joined(shape, (400, 640))            # (without the specks of it that would be left under the pommel)
    flat(layer, wrist, GLOVE)
    flat(layer, rim(shape, 3) * shape * front, LINE)
    LAYERS["forearm"], SHAPES["forearm"] = layer, soften(shape)

    # The head: the hood's edge goes on behind the sword arm, and the hood a little way under
    # its point and under the lock of hair.
    loose = np.clip(m["tip"] + m["strand"], 0, 1)
    behind_arm = poly(P_HEAD) * np.clip(m["sword"] + m["forearm"] + m["patch_l"], 0, 1)
    near = poly([(230, 200), (560, 200), (560, 700), (230, 700)])
    layer, shape, front = layer_of("head", pa.grow(m["head"], 8) * loose, (behind_arm, bright(m["head"], 45) * REDDISH * near))
    lay(layer, pa.Paint((250, 420, 560, 690)).line(HOOD_EDGE + HOOD_UNDER, HOOD_LINE, 5.0), clip=behind_arm)
    LAYERS["head"], SHAPES["head"] = layer, soften(shape)

    # His other forearm goes on up into its cuff (with a line round its end, for when it is
    # drawn in front of the cuff).
    under = np.clip(disc(ELBOW, 26) + poly([(674, 790), (742, 806), (738, 780), (690, 768)]), 0, 1)
    layer, shape, front = layer_of("off_fore", (under, bright(m["off_fore"], 50) * (LUM < 80)), least=50)
    flat(layer, rim(shape, 3) * shape * front, LINE)
    LAYERS["off_fore"], SHAPES["off_fore"] = layer, soften(shape)

    # The body: under the cowl, and where the hand rests on his hip (there the belt and the
    # edge of the tunic go on).
    grey = (np.abs(RED - GREEN) < 12) & (np.abs(GREEN - BLUE) < 12) & (LUM > 60) & (LUM < 110)
    hip = poly([(668, 786), (706, 798), (701, 825), (697, 850), (694, 866), (668, 866)]) * m["off_fore"]
    belt = poly([(660, 809), (702, 807), (698, 848), (660, 846)])
    layer, shape, front = layer_of(
        "torso", (poly(P_TORSO) * m["head"], m["torso"] * grey * poly([(450, 640), (720, 640), (720, 780), (450, 780)])),
        (hip, m["torso"] * REDDISH * poly([(640, 770), (712, 770), (712, 910), (640, 910)])))
    fill(layer, bright(m["torso"], 60) * belt * (1 - REDDISH), hip * belt, reach=(3, 6, 12, 24))
    lines = pa.Paint((640, 770, 730, 880))
    lines.line([(664, 808), (703, 806)], LINE, 4.0).line([(664, 847), (698, 849)], LINE, 4.0)
    lines.line([(706, 798), (701, 825), (697, 850), (693, 866)], HOOD_LINE, 4.5)
    lay(layer, lines, clip=hip)
    LAYERS["torso"], SHAPES["torso"] = layer, soften(shape)

    # The legs go on up under the tunic, to a round top about the hip.
    for name, outline, hip_at in (("leg_l", P_LEG_L, HIP_L), ("leg_r", P_LEG_R, HIP_R)):
        layer, shape, front = layer_of(name, (poly(outline) * disc(hip_at, 62) * m["torso"], bright(m[name], 85) * (ys < 1005)))
        LAYERS[name], SHAPES[name] = layer, soften(shape)

    # The cape: its halves go on behind him, and the back of it joins them. What is hidden of
    # each has a line round it (its hem behind his legs, its edges), for when it swings into view.
    hems = pa.Paint((380, 940, 760, 1050)).line(CAPE_HEM, LINE, 4.5)
    for name, outline in (("cape_l", P_CAPE_L), ("cape_r", P_CAPE_R), ("cape_mid", P_CAPE_MID)):
        layer, shape, front = layer_of(name, poly(outline), least=44)
        hidden = shape * front
        lay(layer, hems, clip=hidden)
        flat(layer, rim(shape, 4) * hidden, LINE)
        LAYERS[name], SHAPES[name] = layer, soften(shape)


# --------------------------------------------------------------------------------- face
# Pieces to lay over the picture's face: its eye or its mouth painted out in the skin round it,
# and another drawn in its place in the picture's own line.
FACE_LINE = (56, 34, 22)
SKINLIKE = ((RED > 215) & (GREEN > 180) & (BLUE > 150) & (RED - BLUE > 18)).astype(np.float32)
HAIRLIKE = ((BLUE - RED > 12) & (LUM < 150)).astype(np.float32)

EYE_L = [(426, 462), (432, 446), (446, 438), (466, 432), (492, 429), (520, 431), (545, 439), (564, 449), (586, 466),
         (589, 497), (576, 524), (558, 549), (530, 557), (498, 557), (468, 550), (449, 536), (436, 512), (428, 486)]
EYE_R = [(646, 500), (652, 482), (670, 467), (694, 458), (716, 459), (740, 466), (760, 474), (770, 500), (768, 532),
         (756, 558), (730, 574), (702, 579), (676, 575), (657, 560), (648, 534)]
EYE_STRAND = [(690, 451), (700, 440), (728, 440), (737, 455), (742, 472), (746, 486), (750, 500), (742, 500), (722, 484),
              (704, 468)]                   # the lock of hair that crosses his eye (the lashes show through it)
MOUTH = [(539, 564), (560, 561), (600, 573), (645, 589), (647, 600), (635, 613), (600, 619), (570, 613), (547, 599),
         (539, 580)]
LIDS = {   # the line of the lashes when the eye is: shut, shut in a smile, half shut, squeezed shut
    "l": {"shut": [(441, 503), (456, 522), (478, 534), (505, 539), (532, 535), (553, 524), (569, 506)],
          "glad": [(442, 522), (458, 503), (480, 492), (506, 488), (532, 492), (553, 503), (568, 521)],
          "half": [(437, 487), (455, 480), (480, 477), (510, 477), (540, 481), (562, 490), (578, 503)],
          "squeeze": [(456, 466), (512, 486), (566, 503), (514, 519), (460, 536)]},
    "r": {"shut": [(655, 522), (668, 543), (687, 555), (708, 558), (730, 551), (746, 537), (755, 518)],
          "glad": [(655, 541), (668, 522), (688, 511), (708, 508), (730, 513), (746, 524), (756, 540)],
          "half": [(652, 511), (668, 500), (690, 495), (714, 496), (736, 502), (756, 513)],
          "squeeze": [(756, 492), (705, 508), (656, 523), (704, 538), (754, 554)]},
}


def stroke(points, width, end=None, taper=0.22):
    """A brush stroke through the points, as a shape."""
    return art.ribbon(art.spline(points, closed=False, n=8), width, end, taper)


def face_piece(name, cover, shapes):
    """`cover` (a polygon) painted in the skin round it, then `shapes` (points and a colour
    each) drawn on it. Hair that hangs over the place stays in front."""
    hole = poly(cover)
    layer = BASE.copy()
    fill(layer, SKINLIKE * (1 - pa.grow(hole, 3)), pa.grow(hole, 3), reach=(4, 8, 16, 32, 64, 128))
    x0, y0, x1, y1 = box_of(hole, pad=6)
    paint = pa.Paint((x0, y0, x1, y1))
    for points, colour in shapes:
        paint.polygon(points, colour)
    lay(layer, paint)
    flat(layer, poly(EYE_STRAND) * (1 - HAIRLIKE), (78, 82, 112))
    shape = pa.feather(hole, 2.0) * (1 - HAIRLIKE)
    return pa.Part.cut(pa.as_image(layer), shape, pivot=NECK, name=name)


def make_face():
    face = {}
    for side, eye in (("l", EYE_L), ("r", EYE_R)):
        for kind in ("shut", "glad"):
            line = LIDS[side][kind]
            lashes = [(stroke(line, 8.5, taper=0.18), FACE_LINE)]
            if kind == "shut":                   # two lashes at the outer end
                (ax, ay), (bx, by) = line[-2], line[-1]
                lashes.append((stroke([(ax + 4, ay - 2), (ax + 14, ay + 9)], 4.5, 1.5, taper=0.0), FACE_LINE))
                lashes.append((stroke([(bx - 6, by + 4), (bx + 5, by + 12)], 4.5, 1.5, taper=0.0), FACE_LINE))
            face[f"{kind}_{side}"] = face_piece(f"{kind}_{side}", eye, lashes)
        # Half shut: the lid comes down to its line, and the eye shows below it.
        line = art.spline(LIDS[side]["half"], closed=False, n=8)
        top = [pt for pt in eye if pt[1] < min(line[0][1], line[-1][1]) + 2]
        lid = sorted(top, key=lambda pt: pt[0]) + [(x, y + 7) for x, y in line[::-1]]
        face[f"half_{side}"] = face_piece(f"half_{side}", lid, [(stroke(LIDS[side]["half"], 9.0, taper=0.15), FACE_LINE)])
        # Squeezed shut, with a strain: the lashes in a point towards his nose, each half a stroke
        # of its own so that the point stays sharp.
        line = LIDS[side]["squeeze"]
        face[f"squeeze_{side}"] = face_piece(f"squeeze_{side}", eye, [(stroke(line[:3], 9.0, taper=0.3), FACE_LINE),
                                                                     (stroke(line[2:], 9.0, taper=0.3), FACE_LINE)])
    inside, tongue = (126, 52, 54), (222, 128, 126)
    face["mouth_o"] = face_piece("mouth_o", MOUTH, [(art.oval(597, 596, 12.5, 14.5), FACE_LINE), (art.oval(597, 596.5, 8.5, 10.5), inside)])
    face["mouth_open"] = face_piece("mouth_open", MOUTH, [
        (art.spline([(566, 580), (598, 584), (630, 592), (622, 610), (600, 617), (578, 610)], n=8), FACE_LINE),
        (art.spline([(571, 584), (598, 588), (624, 595), (618, 607), (600, 612), (581, 606)], n=8), inside),
        (art.spline([(588, 604), (600, 600), (614, 604), (608, 610), (598, 611)], n=6), tongue)])
    face["mouth_cry"] = face_piece("mouth_cry", MOUTH, [(art.oval(596, 595, 17.0, 20.5), FACE_LINE), (art.oval(596, 595.5, 12.5, 16.0), inside),
                                                        (art.oval(596, 604, 8.0, 6.0), tongue)])
    face["mouth_small"] = face_piece("mouth_small", MOUTH, [(stroke([(580, 594), (590, 599), (602, 600), (614, 596)], 5.0), FACE_LINE)])
    face["mouth_smile"] = face_piece("mouth_smile", MOUTH, [(stroke([(566, 584), (580, 597), (600, 602), (620, 598), (632, 588)], 6.0), FACE_LINE)])
    return face


# -------------------------------------------------------------------------------- parts
PARTS, FACE = {}, {}
PIVOTS = {"tip": (318.0, 270.0), "strand": (780.0, 318.0), "sword": GRIP, "forearm": SHOULDER, "patch_l": SHOULDER,
          "cuff_r": ELBOW, "off_fore": ELBOW, "head": NECK, "torso": (585.0, 900.0), "leg_l": HIP_L, "leg_r": HIP_R,
          "cape_l": (470.0, 690.0), "cape_r": (700.0, 730.0), "cape_mid": (585.0, 700.0)}

# His back, for when he turns round: the picture does not show it, so it is painted here in
# the picture's colours (the hood's own red, spread over where his face is; the cape's greys).
HOOD_BACK = [(277, 432), (285, 400), (300, 330), (303, 214), (350, 165), (420, 128), (500, 112), (580, 112), (660, 135),
             (720, 175), (770, 240), (800, 320), (812, 400), (815, 480), (812, 560), (800, 625), (790, 636), (765, 648),
             (740, 656), (710, 664), (690, 670), (650, 680), (612, 692), (598, 696), (580, 688), (560, 676), (533, 653),
             (455, 646), (425, 632), (385, 609), (343, 580), (312, 545), (290, 505), (278, 465)]
CAPE_BACK = [(455, 652), (530, 640), (650, 640), (722, 660), (748, 720), (778, 820), (806, 930), (812, 1004), (770, 1040),
             (722, 1012), (664, 1042), (604, 1016), (540, 1044), (478, 1014), (420, 1044), (362, 1010), (316, 1046),
             (300, 960), (330, 850), (378, 760), (424, 690)]
CAPE_FOLDS = [((722, 1012), (690, 730), (770, 1040)), ((604, 1016), (596, 720), (664, 1042)),      # a dip of the hem, where its
              ((478, 1014), (500, 720), (540, 1044)), ((362, 1010), (430, 740), (420, 1044))]      # fold ends, the point beside it
CAPE_GREY, CAPE_DARK = (81, 78, 84), (56, 51, 58)
CLOTH = (236, 230, 220)

# The grip of the sword runs through his fist. Its middle line, as the picture shows it below the
# fist, passes HILT (level with GRIP) and runs along HILT_AX, from the guard towards the pommel.
HILT, HILT_AX = (308.6, 586.0), (0.4165, 0.9091)
P_FIST = [(262, 566), (272, 562), (291, 562), (299, 559), (301, 547), (306, 540), (318, 536), (340, 535), (366, 542),
          (368, 600), (352, 610), (336, 615), (322, 618), (306, 624), (290, 628), (274, 623), (263, 611), (259, 590)]
FINGER_LINES = ([(298, 581), (312, 580), (322, 575)], [(304, 608), (318, 604), (328, 598)])


def on_hilt(along, across=0.0):
    """A point of the sword's grip: `along` it from HILT towards the pommel, `across` it to the right."""
    return (HILT[0] + HILT_AX[0] * along + HILT_AX[1] * across, HILT[1] + HILT_AX[1] * along - HILT_AX[0] * across)


def hand_and_blade():
    """His sword hand on its own and the sword on its own, for when he puts the sword away: the
    fist without the grip that runs through it (painted over in the glove's grey, with the lines
    between the fingers carried on and a line where it was cut from the grip), and the sword
    with its grip carried on through where the fist was, wrapped as it is below the fist."""
    sword = MASKS["sword"]
    fist = poly(P_FIST) * sword
    band = poly([on_hilt(-44, -14), on_hilt(-44, 14), on_hilt(80, 14), on_hilt(80, -14)]) * sword
    hidden = band * fist                                # the grip, where the fist covers it
    # The sword: under the fist, the grip as it is 38 pixels further down it (76 near the guard),
    # without the scraps of the glove beside the grip below the fist.
    ys, xs = np.mgrid[0:SIZE[1], 0:SIZE[0]]
    along = (xs - HILT[0]) * HILT_AX[0] + (ys - HILT[1]) * HILT_AX[1]
    layer = BASE.copy()
    for shift, where in ((38.0, along > -6.0), (76.0, along <= -6.0)):
        dx, dy = int(round(HILT_AX[0] * shift)), int(round(HILT_AX[1] * shift))
        take = (hidden > 0.5) & where
        layer[take] = BASE[np.clip(ys[take] + dy, 0, SIZE[1] - 1), np.clip(xs[take] + dx, 0, SIZE[0] - 1)]
    beside = poly([on_hilt(16, 14.5), on_hilt(16, 60), on_hilt(76, 60), on_hilt(76, 14.5)])
    blade = joined(np.clip(sword * (1 - fist) * (1 - beside) + hidden, 0, 1), (180, 300))
    blade_part = pa.Part.cut(pa.as_image(layer), soften(blade), pivot=GRIP, name="blade")
    # The fist: where the grip showed through it, the glove's grey (the fingertips stay as they are).
    layer = BASE.copy()
    skin = ((RED > 200) & (GREEN > 170)).astype(np.float32)
    tips = pa.grow(skin * fist, 2)
    gap = hidden * (1 - tips)
    glove = fist * (1 - pa.grow(band, 1)) * (LUM > 48) * (1 - skin)
    fill(layer, glove, pa.grow(gap, 1) * fist * (1 - tips), reach=(3, 6, 12, 24))
    lines = pa.Paint((250, 520, 380, 660))
    for points in FINGER_LINES:
        lines.line(points, LINE, 3.0)
    lay(layer, lines, clip=gap)
    flat(layer, rim(fist, 3) * pa.grow(sword * (1 - fist) * pa.grow(band, 2), 2) * fist, LINE)
    return pa.Part.cut(pa.as_image(layer), soften(fist), pivot=GRIP, name="fist"), blade_part


def make_parts():
    for name, layer in LAYERS.items():
        PARTS[name] = pa.Part.cut(pa.as_image(layer), SHAPES[name], pivot=PIVOTS[name], name=name)

    # The back of his hood: its own red spread over where his face and hair are, made smooth,
    # with a line round it, a seam down the middle and a fold at each side.
    m = MASKS
    shape = poly(HOOD_BACK) * (SHAPES["head"] >= 1)
    layer = LAYERS["head"].copy()
    red = bright(m["head"], 45) * REDDISH * pa.shrink(poly(HOOD_BACK), 6)
    fill(layer, red, shape * (1 - red), reach=(4, 8, 16, 32, 64, 128))
    even = pa.blur(layer[..., :3] * shape[..., None], 18) / np.maximum(pa.blur(shape, 18), 1e-3)[..., None]
    painted = (shape * (1 - red)) > 0.5
    layer[painted, :3] = even[painted]
    flat(layer, rim(shape, 5) * (1 - m["head"] * REDDISH), HOOD_LINE)
    folds = pa.Paint((280, 100, 830, 710))
    folds.line(art.spline([(548, 118), (566, 300), (590, 520), (600, 690)], closed=False), HOOD_LINE, 4.0, alpha=0.75)
    folds.polygon(stroke([(470, 640), (520, 600), (560, 520)], 5.0), HOOD_LINE, alpha=0.6)
    folds.polygon(stroke([(730, 650), (680, 610), (640, 530)], 5.0), HOOD_LINE, alpha=0.6)
    lay(layer, folds, clip=shape)
    PARTS["hood_back"] = pa.Part.cut(pa.as_image(layer), soften(shape), pivot=NECK, name="hood_back")

    # The cape, hanging down his back: a fold runs up from each dip of its hem, dark on one side.
    cape = pa.Paint((280, 620, 830, 1060))
    outline = art.spline(CAPE_BACK[:8], closed=False, n=6) + CAPE_BACK[8:17] + art.spline(CAPE_BACK[16:] + CAPE_BACK[:1], closed=False, n=6)
    cape.polygon(outline, CAPE_GREY)
    for dip, top, point in CAPE_FOLDS:
        towards = (dip[0] + 0.55 * (point[0] - dip[0]), dip[1] + 0.55 * (point[1] - dip[1]))
        cape.polygon([dip, top, towards], CAPE_DARK, alpha=0.75)
    cape.line(outline, LINE, 5.0, closed=True)
    for dip, top, _ in CAPE_FOLDS:
        cape.line([dip, top], LINE, 3.5, alpha=0.8)
    PARTS["cape_back"] = cape.part(pivot=(585.0, 660.0), name="cape_back")

    # A cloth for polishing the blade, in the hand that rests on his hip: a rag, its corners hanging.
    cloth = pa.Paint((622, 800, 762, 930))
    rag = art.spline([(640, 842), (662, 822), (700, 816), (734, 828), (746, 852), (738, 880), (722, 890), (716, 916), (700, 896),
                      (678, 900), (664, 920), (656, 892), (640, 872)], n=6)
    cloth.polygon(rag, CLOTH).line(rag, LINE, 4.0, closed=True)
    cloth.polygon(stroke([(660, 840), (672, 862), (664, 886)], 3.5), LINE, alpha=0.55)
    cloth.polygon(stroke([(722, 834), (730, 858), (720, 880)], 3.5), LINE, alpha=0.55)
    PARTS["cloth"] = cloth.part(pivot=ELBOW, name="cloth")

    # His sword hand without the sword, and the sword without his hand (to put it away: see stowing).
    PARTS["fist"], PARTS["blade"] = hand_and_blade()


build_layers()
make_parts()
FACE.update(make_face())
LAYERS.clear()                              # (large, and not needed again)
SHAPES.clear()
MASKS.clear()

# -------------------------------------------------------------------------------- poses
VIEW = (-900.0, -1400.0, 1760.0, 1500.0)    # left, top, width, height of the scene, in the picture's pixels, from his feet
DENSITY = 0.31                              # frame pixels to one pixel of the picture
WAIST = (585.0, 905.0)
ARM_AXIS = math.degrees(math.atan2(GRIP[1] - SHOULDER[1], GRIP[0] - SHOULDER[0]))   # which way the forearm points in the picture
OFF_AXIS = math.degrees(math.atan2(HAND[1] - ELBOW[1], HAND[0] - ELBOW[0]))         # and the other forearm, to the middle of its hand
BLADE = (-0.4358, -0.9000)                  # which way the blade points in the picture, from the grip
BLADE_UP = 25.8                             # `sword` for a blade that stands upright; BLADE_UP + 90 points it ahead
TIP_AT = 562.0                              # how far along it the point is

REST = dict(
    x=0.0, y=0.0,             # the whole of him moved (y < 0 is up)
    squash=0.0,               # squashed about his feet (and wider, to keep his volume); below 0 stretched
    lean=0.0,                 # leaning over from his feet, degrees (to the right above 0)
    turn=0.0,                 # turned round: 0 faces us, 90 is edge on, 180 is his back
    crouch=0.0,               # his body lowered over his legs, pixels of the picture
    hips=0.0,                 # his hips lowered (with `crouch` the same: sat down)
    body=0.0,                 # his body turned about his waist, degrees clockwise
    breath=0.0,               # 0 to 1: his chest filled
    head=0.0, head_x=0.0, head_y=0.0,
    arm=0.0,                  # the sword arm turned about the shoulder, degrees clockwise (below 0 lowers it)
    reach=1.0,                # how long the forearm looks: 1 as drawn, less as it points at us, below 0 across him
    sword=0.0,                # the sword turned in his hand, degrees clockwise from where the picture has it
    hand="sword",             # what that hand holds: "sword", or "none" (his empty fist: the sword is put away or thrown)
    fist=0.0,                 # his empty fist turned in his hand, degrees clockwise
    thrown=None,              # the sword in the air: (x, y, turned, behind): where its grip is (the picture's pixels),
    #                           how far it is turned (as `sword`), and 1 if it is behind him (see stowing)
    off=0.0,                  # the other forearm turned about its elbow
    off_len=1.0,              # and how long it looks (less as it points at us)
    leg_l=0.0, leg_r=0.0,     # each leg turned about its hip
    lift_l=0.0, lift_r=0.0,   # and lifted
    leg_len=1.0,              # how long his legs look (less as they point at us)
    cape_l=0.0, cape_r=0.0,   # each half of the cape: its hem pushed sideways (pixels)
    flare_l=0.0, flare_r=0.0, # and thrown outwards about where it hangs from (degrees)
    cape_y=0.0,               # the hems lifted
    cape_drop=1.0,            # how long the cape hangs (less when it lies on the floor)
    tip=0.0, strand=0.0,      # the point of his hood and the loose lock of hair, bent up or down (pixels at the end)
    eyes="open",              # "open", "half", "shut", "glad" (shut in a smile), "wink" (one of them shut in a smile)
    #                           or "squeeze" (squeezed shut, straining)
    mouth="grin",             # "grin" (the picture's), "o", "open", "cry", "small", "smile"
    over=(),                  # parts drawn after the sword, in this order (his other hand, when it is on the blade)
    fx=(), fx_back=(),        # effects in front of him and behind
    smear=(),                 # turns (degrees, added to `turn`) drawn and laid over each other: the blur of a spin
)
BACK_ORDER = ("cape_mid", "leg_l", "leg_r", "torso", "cape_back", "forearm", "sword", "hood_back", "tip")


def axis_scale(k, about, degrees):
    """Stretches by k along the direction `degrees` (and not across it)."""
    return pa.turn(degrees, about) @ pa.scale(k, 1.0, about) @ pa.turn(-degrees, about)


CAPE_CORNER = {"cape_l": (512.0, 1024.0), "cape_r": (640.0, 1006.0)}     # where each half's hem ends, under him
CAPE_HANGS = 330.0                          # how far down a half of the cape the bend reaches its full size
CAPE_INSIDE = (62, 57, 64)
SLACK = 1.5                                 # the soft parts stay exactly as drawn until they are moved more than this
SMEAR = 0.8                                 # how strong the blur of a spin is


def slack(v):
    """A displacement of a soft part, less the little that is ignored (so that standing
    still he is the picture to the pixel, whatever the springs are still doing)."""
    return 0.0 if abs(v) <= SLACK else v - math.copysign(SLACK, v)


def on_cape(p, name, point):
    """Where a point of a half of the cape is once the half is bent (before it is turned):
    what Part.bent does, worked the other way round."""
    x, y = point
    push, lift = slack(p[name]), slack(p["cape_y"])
    below = y - (PIVOTS[name][1] + 20.0)
    if below <= 0.0:
        return point
    if abs(lift) < 1e-6:
        s = below / CAPE_HANGS
    else:
        s = (-CAPE_HANGS + math.sqrt(max(CAPE_HANGS ** 2 + 4.0 * lift * below, 0.0))) / (2.0 * lift)
    t = min(s, 1.5) ** 2
    return (x + push * t, y - lift * t)


def matrices(pose):
    """Where every part goes for a pose: name -> matrix (and the pose with everything in it)."""
    p = {**REST, **pose}
    s = p["squash"]
    c = math.cos(math.radians(p["turn"]))
    c = math.copysign(max(abs(c), 0.3), c)                           # side on he is still a third as wide
    whole = (pa.move(p["x"], p["y"]) @ pa.shear(-math.tan(math.radians(p["lean"])), 0.0, FEET)
             @ pa.scale((1.0 + 0.7 * s) * c, 1.0 - s, FEET))
    body = whole @ pa.move(0.0, p["crouch"]) @ pa.turn(p["body"], WAIST)
    # A breath fills his chest: it grows a little, from the waist up, and what is joined to it
    # (his head, his arms, the cape) rides up on it without growing.
    swell = (0.014 * p["breath"], 0.022 * p["breath"])
    chest = body @ pa.scale(1.0 + swell[0], 1.0 + swell[1], WAIST)

    def riding(at):
        return body @ pa.move(swell[0] * (at[0] - WAIST[0]), swell[1] * (at[1] - WAIST[1]))

    reach = p["reach"] if abs(p["reach"]) > 0.04 else (0.04 if p["reach"] >= 0 else -0.04)
    swing = pa.turn(p["arm"], SHOULDER) @ axis_scale(reach, SHOULDER, ARM_AXIS)
    hand = pa.apply(swing, GRIP)
    head = riding(NECK) @ pa.move(p["head_x"], p["head_y"]) @ pa.turn(p["head"], NECK)
    legs = whole @ pa.move(0.0, p["hips"])
    off = riding(ELBOW) @ pa.turn(p["off"], ELBOW)
    if p["off_len"] != 1.0:
        off = off @ axis_scale(p["off_len"], ELBOW, OFF_AXIS)
    cape = {"cape_l": pa.turn(p["flare_l"], PIVOTS["cape_l"]) @ pa.scale(1.0, p["cape_drop"], PIVOTS["cape_l"]),
            "cape_r": pa.turn(-p["flare_r"], PIVOTS["cape_r"]) @ pa.scale(1.0, p["cape_drop"], PIVOTS["cape_r"])}
    # The back of the cape is drawn up as far as its halves are (thrown out, or blown upwards).
    top = PIVOTS["cape_mid"][1]
    short = min((pa.apply(cape[n], on_cape(p, n, CAPE_CORNER[n]))[1] - top) / (pa.apply(cape[n], CAPE_CORNER[n])[1] - top) / p["cape_drop"]
                for n in cape)
    short = art.clamp(short, 0.1, 1.0)
    flare = p["flare_l"] + p["flare_r"]
    back = PARTS["cape_back"].pivot
    m = {
        "torso": chest, "cuff_r": chest, "patch_l": chest,
        "cape_back": riding(back) @ pa.scale(1.0 + 0.006 * flare, 1.0 - 0.0015 * flare, back),
        "cape_mid": riding(PIVOTS["cape_mid"]) @ pa.scale(1.0, p["cape_drop"] * short, PIVOTS["cape_mid"]),
        "cape_l": riding(PIVOTS["cape_l"]) @ cape["cape_l"], "cape_r": riding(PIVOTS["cape_r"]) @ cape["cape_r"],
        "leg_l": legs @ pa.move(0.0, -p["lift_l"]) @ pa.turn(p["leg_l"], HIP_L) @ pa.scale(1.0, p["leg_len"], HIP_L),
        "leg_r": legs @ pa.move(0.0, -p["lift_r"]) @ pa.turn(p["leg_r"], HIP_R) @ pa.scale(1.0, p["leg_len"], HIP_R),
        "off_fore": off, "cloth": off,
        "head": head, "tip": head, "strand": head, "hood_back": head,
        "forearm": riding(SHOULDER) @ swing,
        "sword": riding(SHOULDER) @ pa.move(hand[0] - GRIP[0], hand[1] - GRIP[1]) @ pa.turn(p["sword"], GRIP),
        "fist": riding(SHOULDER) @ pa.move(hand[0] - GRIP[0], hand[1] - GRIP[1]) @ pa.turn(p["fist"], GRIP),
    }
    if p["thrown"] is not None:                  # (the sword in the air goes by itself, not with him)
        x, y, turned, _ = p["thrown"]
        m["blade"] = pa.move(x - GRIP[0], y - GRIP[1]) @ pa.turn(turned, GRIP)
    return m, p


def on_blade(pose, along, across=0.0):
    """A point of the blade as a pose has it: `along` from the grip towards the point, `across` to its right-hand edge."""
    m, _ = matrices(pose)
    return pa.apply(m["sword"], (GRIP[0] + BLADE[0] * along - BLADE[1] * across, GRIP[1] + BLADE[1] * along + BLADE[0] * across))


def on_head(pose, point):
    m, _ = matrices(pose)
    return pa.apply(m["head"], point)


# ------------------------------------------------------------------------------ effects
# Drawn from shapes with chibi_art, over (or under) the puppet: light on the blade, the trail
# of a cut, wind, sparks, dust, the bubble of a sleeper. Places are in the picture's pixels.
GLOW, WIND, DUST = (176, 208, 250), (214, 228, 246), (206, 202, 212)


def at(x, y):
    return x - FEET[0], y - FEET[1]


def fx_glint(cv, x, y, r, alpha=1.0):
    """A glint of light: a four-pointed star in a soft glow."""
    x, y = at(x, y)
    cv.paint(cv.mask(art.oval(x, y, r * 0.75, r * 0.75, n=24)).blurred(cv.units(r * 0.35)), GLOW, 0.55 * alpha)
    art.sparkle(cv, x, y, r, (255, 255, 255), alpha=alpha)
    art.sparkle(cv, x, y, r * 0.55, (255, 255, 255), alpha=alpha, rot=45)


def fx_spark(cv, x, y, r, alpha=1.0, colour=(255, 255, 255), rot=0.0):
    x, y = at(x, y)
    art.sparkle(cv, x, y, r, colour, alpha=alpha, rot=rot)


def light(cv, colour, draw_it):
    """Lays `colour` over the effects through a mask that `draw_it` draws (with a pen, in
    shades of grey: how strong the light is there). Pieces drawn one after another replace
    each other where they meet, so no seams show between them."""
    mask = Image.new("L", cv.img.size, 0)
    draw_it(ImageDraw.Draw(mask))
    layer = Image.new("RGBA", cv.img.size, tuple(colour) + (0,))
    layer.putalpha(mask)
    cv.img.alpha_composite(layer)


def fx_trail(cv, quads):
    """The light a fast blade leaves: `quads` are four corners and how strong, oldest first."""
    def draw_it(pen):
        for corners, alpha in quads:
            pen.polygon(cv.px([at(*c) for c in corners]), fill=int(round(255 * alpha)))
    light(cv, GLOW, draw_it)


def fx_slash(cv, points, alphas):
    """The path of the blade's point, as a thin bright line that fades towards where it began."""
    pts = cv.px([at(*q) for q in points])

    def draw_it(pen):
        for a, b, alpha in zip(pts, pts[1:], alphas):
            pen.line([a, b], fill=int(round(255 * alpha)), width=max(1, round(cv.units(7.0))))
    light(cv, (255, 255, 255), draw_it)


def fx_wind(cv, points, w0, w1, alpha=1.0, taper=0.3, taper_end=0.3):
    """A streak of wind along the points, `w0` wide at its start and `w1` at its end: pale
    blue with a white core, and a darker edge so that it shows on a pale wallpaper too."""
    pts = art.spline([at(*q) for q in points], closed=False, n=6)
    cv.brush(pts, (120, 150, 204), w0 + 9.0, w1 + 7.0, taper=taper, taper_end=taper_end, alpha=0.6 * alpha)
    cv.brush(pts, WIND, w0, w1, taper=taper, taper_end=taper_end, alpha=0.9 * alpha)
    cv.brush(pts, (255, 255, 255), w0 * 0.4, w1 * 0.4, taper=taper, taper_end=taper_end, alpha=alpha)


def fx_puff(cv, x, y, r, alpha=1.0, seed=0):
    x, y = at(x, y)
    art.puff(cv, x, y, r, color=DUST, line=(120, 112, 124), alpha=alpha, seed=seed)


def fx_bubble(cv, x, y, r):
    x, y = at(x, y)
    ring = art.oval(x, y, r, r, n=40)
    cv.paint(cv.mask(ring), (196, 222, 250), 0.42)
    cv.stroke(ring, (120, 156, 208), 3.2, closed=True, alpha=0.9)
    cv.stroke(art.arc(x, y, r * 0.62, r * 0.62, 200, 262, n=8), (255, 255, 255), max(2.0, r * 0.16), alpha=0.95)


EFFECTS = {"glint": fx_glint, "spark": fx_spark, "trail": fx_trail, "slash": fx_slash, "wind": fx_wind, "puff": fx_puff,
           "bubble": fx_bubble}


def effects(items, density):
    cv = art.Canvas(VIEW[0], VIEW[1], VIEW[2], VIEW[3], density)
    for kind, *values in items:
        EFFECTS[kind](cv, *values)
    return cv.picture()


# -------------------------------------------------------------------------------- frames
def cape_lining(m, p):
    """The inside of the cape between its two halves, for when they are thrown apart: a dark
    shape from behind his back down to a hem that sags from one half's end to the other's.
    At each side it runs on a little way under the half, so no gap can open between them."""
    def under(name, x, heights):
        return [pa.apply(m[name], on_cape(p, name, (x, y))) for y in heights]

    left, right = under("cape_l", CAPE_CORNER["cape_l"][0], (CAPE_CORNER["cape_l"][1],))[0], under("cape_r", CAPE_CORNER["cape_r"][0], (CAPE_CORNER["cape_r"][1],))[0]
    top = [pa.apply(m["torso"], (478.0, 740.0)), pa.apply(m["torso"], (692.0, 750.0))]
    sag = 0.5 * (p["flare_l"] + p["flare_r"])
    hem = art.spline([left] + [(left[0] + (right[0] - left[0]) * u, left[1] + (right[1] - left[1]) * u + sag * 4.0 * u * (1.0 - u))
                              for u in (0.25, 0.5, 0.75)] + [right], closed=False, n=6)
    shape = (top + under("cape_r", 676.0, (770.0, 840.0, 910.0, 975.0)) + hem[::-1]
             + under("cape_l", 478.0, (1000.0, 920.0, 840.0, 760.0)))
    xs, ys = [q[0] for q in shape], [q[1] for q in shape]
    paint = pa.Paint((math.floor(min(xs)) - 6, math.floor(min(ys)) - 6, math.ceil(max(xs)) + 6, math.ceil(max(ys)) + 6))
    return paint.polygon(shape, CAPE_INSIDE).line(hem, LINE, 4.5)


def draw(pose, density, smooth=2):
    """One pose as a frame (an RGBA array of the whole view)."""
    m, p = matrices(pose)
    scene = pa.Scene(VIEW, density, FEET, smooth=smooth)
    if p["fx_back"]:
        scene.place(effects(p["fx_back"], density))
    back = math.cos(math.radians(p["turn"])) < 0.0
    if not back and p["flare_l"] + p["flare_r"] > 1.0:
        scene.draw(cape_lining(m, p))
    order = BACK_ORDER if back else tuple(n for n in ORDER if n not in p["over"]) + tuple(p["over"])
    if p["hand"] != "sword":                     # the sword out of his hand: his empty fist in its place,
        order = tuple("fist" if n == "sword" else n for n in order)
        if p["thrown"] is not None:              # and the sword in the air, behind him or in front
            order = ("blade",) + order if p["thrown"][3] else order + ("blade",)
    for name in order:
        part = PARTS[name]
        if name in ("cape_l", "cape_r") and (slack(p[name]) or slack(p["cape_y"])):
            part = part.bent(dx=slack(p[name]), dy=-slack(p["cape_y"]), start=PIVOTS[name][1] + 20.0, length=CAPE_HANGS)
        elif name == "tip" and slack(p["tip"]):
            part = part.bent(dy=slack(p["tip"]), start=332.0, length=-94.0, along="x")
        elif name == "strand" and slack(p["strand"]):
            part = part.bent(dy=slack(p["strand"]), start=776.0, length=106.0, along="x")
        scene.draw(part, np.round(m[name], 9))
        if name == "head":
            eyes = {"open": (), "half": ("half_l", "half_r"), "shut": ("shut_l", "shut_r"), "glad": ("glad_l", "glad_r"),
                    "wink": ("glad_r",), "squeeze": ("squeeze_l", "squeeze_r")}[p["eyes"]]
            for piece in eyes + (() if p["mouth"] == "grin" else ("mouth_" + p["mouth"],)):
                scene.draw(FACE[piece], np.round(m["head"], 9))
    if p["fx"]:
        scene.place(effects(p["fx"], density))
    return scene.picture()


def render(pose, density=DENSITY, smooth=2):
    """What chibi_art.build_pack asks for: the frame for a pose. A pose with `smear` is drawn
    once for each of its turns as well, and those pictures are laid over each other, faint,
    behind the pose itself: the blur of a spin."""
    turns = pose.get("smear", ())
    if not turns:
        return draw(pose, density, smooth)
    plain = {**pose, "smear": (), "fx": (), "fx_back": ()}
    total = None
    for extra in turns:
        frame = draw({**plain, "turn": pose.get("turn", 0.0) + extra}, density, smooth).astype(np.float32)
        frame[..., :3] *= frame[..., 3:4] / 255.0
        total = frame if total is None else total + frame
    total *= SMEAR / len(turns)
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
    (gathering speed: a swing that lands hard), "out" (losing it: a settle) or "line"."""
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
    """Eyes for a blink that starts at each of `starts`: shut for a frame, half open for the next."""
    for start in starts:
        k = int(math.floor((t - start) * fps + 1e-6))
        if 0 <= k < 2:
            return ("shut", "half")[k]
    return "open"


def breathing(t, period):
    return 0.5 - 0.5 * math.cos(2.0 * math.pi * t / period)


def trail(pose_at, t, loop, span, least=24.0, steps=25, strength=0.85, inner=300.0):
    """The light the blade leaves when it has swung at least `least` degrees in the last
    `span` seconds, as two effects: the path of its outer end (from `inner` along the blade to
    the point) to draw behind him, and the path of the point itself, a thin line, to draw in
    front. `pose_at(t)` is the clip's pose at a time, without its effects."""
    poses = [pose_at((t - span * (1.0 - i / (steps - 1.0))) % loop) for i in range(steps)]
    swung = sum(abs((b["sword"] - a["sword"] + 180.0) % 360.0 - 180.0) for a, b in zip(poses, poses[1:]))
    if swung < least:
        return (), ()
    lines = [tuple((round(x, 1), round(y, 1)) for x, y in (on_blade(p, inner), on_blade(p, TIP_AT - 6.0))) for p in poses]
    fade = [round(strength * ((i + 1.0) / (steps - 1.0)) ** 1.6, 3) for i in range(steps - 1)]
    quads = tuple(((a0, a1, b1, b0), f) for ((a0, a1), (b0, b1)), f in zip(zip(lines, lines[1:]), fade))
    return (("trail", quads),), (("slash", tuple(line[1] for line in lines), tuple(fade)),)


# Where the sword is held: the arm's turn, the forearm's length, the sword's turn in the hand.
HIGH = dict(arm=0.0, reach=1.0, sword=0.0)                        # as the picture has it
AHEAD = dict(arm=-75.0, reach=1.0, sword=BLADE_UP + 82.0)         # levelled ahead of him, from the hip
UPRIGHT = dict(arm=8.0, reach=1.0, sword=BLADE_UP)                # thrust straight up
SALUTE = dict(arm=6.0, reach=-0.72, sword=BLADE_UP)               # upright before his face, the arm across him
LAP = dict(arm=-100.0, reach=1.0, sword=BLADE_UP + 96.0)          # across his lap


def hold(a, b, u):
    """Between two ways of holding the sword."""
    return {k: a[k] + (b[k] - a[k]) * u for k in ("arm", "reach", "sword")}


def idle_sword(t):
    """Now and then he levels the sword ahead of him, and brings it back up."""
    if t < 2.8 or t >= 4.5:
        return dict(HIGH)
    if t < 3.0:                                  # the blade tips back first
        u = ease((t - 2.8) / 0.2)
        return dict(arm=5.0 * u, reach=1.0, sword=-10.0 * u)
    if t < 3.2:                                  # the cut down, gathering speed
        u = ((t - 3.0) / 0.2) ** 1.6
        return dict(arm=5.0 + (AHEAD["arm"] - 11.0) * u, reach=1.0, sword=-10.0 + (AHEAD["sword"] + 18.0) * u)
    if t < 3.5:                                  # it runs a little past, and settles
        u = ease((t - 3.2) / 0.3)
        return dict(arm=AHEAD["arm"] - 6.0 * (1 - u), reach=1.0, sword=AHEAD["sword"] + 8.0 * (1 - u))
    if t < 4.0:
        return dict(AHEAD)
    u = (t - 4.0) / 0.5                          # and back up, a little past and home
    lift = ease(min(u / 0.7, 1.0))
    past = math.sin(math.pi * art.clamp((u - 0.55) / 0.45)) if u > 0.55 else 0.0
    return dict(arm=AHEAD["arm"] * (1 - lift) + 4.0 * past, reach=1.0, sword=AHEAD["sword"] * (1 - lift) - 7.0 * past)


def idle_pose(t):
    out = art.bump(t, 3.0, 0.22, 0.8, 0.45)                           # how far into levelling the sword he is
    glance = art.bump(t, 1.2, 0.3, 0.7, 0.35)
    slow = math.sin(2.0 * math.pi * t / 6.0)                           # (every sway starts from the picture, at t = 0)
    pose = dict(breath=breathing(t, 3.0), eyes=blink(t, (0.6, 5.3), 10),
                head=3.2 * glance - 1.8 * out + 0.6 * slow, head_x=5.0 * glance, head_y=-4.0 * breathing(t, 3.0),
                lean=1.6 * out - 1.0 * art.bump(t, 2.8, 0.2, 0.0, 0.2) + 0.4 * slow, crouch=12.0 * out, off=2.0 * slow,
                cape_l=9.0 * slow, cape_r=7.0 * slow, tip=5.0 * math.sin(4.0 * math.pi * t / 6.0),
                strand=-4.0 * math.sin(4.0 * math.pi * t / 6.0), **idle_sword(t))
    if 2.9 <= t < 4.0:
        pose["eyes"] = "half"
    if 4.4 <= t < 5.0:
        pose["eyes"] = "wink"
    return pose


def idle(t):
    """Stands as the picture has him, breathing; blinks, and looks about. Now and then he
    levels the sword ahead of him, a glint runs along the blade, and he brings it back up with
    a wink."""
    pose = idle_pose(t)
    pose["fx_back"], pose["fx"] = trail(idle_pose, t, 6.0, 0.1, strength=0.6, inner=400.0)
    if 3.45 <= t < 4.0:                          # a glint runs along the blade
        u = (t - 3.45) / 0.5
        x, y = on_blade(pose, 110.0 + 430.0 * u, 12.0)
        pose["fx"] += (("glint", round(x, 1), round(y, 1), round(30.0 + 34.0 * math.sin(math.pi * u), 1), 1.0),)
    return pose


SOLE = {"l": (-55.0, 234.0), "r": (51.0, 221.0)}      # the middle of each sole, from its hip (the picture's pixels)
WALK_SPEED = 0.55                           # the app walks him this many times the height of his idle clip a second
IDLE_TALL = 1094.0                          # the height of his idle clip, in the picture's pixels (a note is printed if it changes)


def leg_reaching(side, ahead):
    """How far to turn a leg (degrees) to put its sole `ahead` of where it is in the picture,
    and how far that lifts the sole off the floor."""
    dx, dy = SOLE[side]
    turn = math.acos(art.clamp((dx + ahead) / math.hypot(dx, dy), -1.0, 1.0)) - math.atan2(dy, dx)
    return math.degrees(turn), dy - (dx * math.sin(turn) + dy * math.cos(turn))


def walk(t):
    """One stride to the right. Each foot in turn is planted and goes back under him exactly
    as fast as the app moves him forward, so it does not slide; then it lifts and comes
    forward. He bobs (lowest as the feet change over) and leans into it, the sword and his
    free arm swing, and the cape streams behind."""
    u = (t / 0.5) % 1.0
    reach = WALK_SPEED * IDLE_TALL * 0.25 / 2.0                       # how far a foot goes either side of where it stands
    pose = dict(lean=3.4, cape_l=-34.0, cape_r=-30.0, tip=-4.0, strand=-3.0)
    for side, phase in (("l", u), ("r", (u + 0.5) % 1.0)):
        if phase < 0.5:                          # on the floor, going back under him
            ahead, step = reach * (1.0 - 4.0 * phase), 0.0
            pose["y"] = 228.0 * (1.0 - math.sqrt(1.0 - (ahead / 228.0) ** 2))       # a straight leg at a slant reaches less far down
        else:                                    # lifted, coming forward
            v = (phase - 0.5) / 0.5
            ahead, step = -reach * math.cos(math.pi * v), 34.0 * math.sin(math.pi * v) ** 0.8
        pose["leg_" + side], rise = leg_reaching(side, ahead)
        pose["lift_" + side] = step - rise       # (and `y`, below, sets it on the floor)
    pose["lift_l"] += pose["y"]
    pose["lift_r"] += pose["y"]
    step = 4.0 * math.pi * u
    pose.update(head=1.4 * math.sin(step - 0.9), arm=2.5 * math.sin(step), sword=3.5 * math.sin(step - 0.5),
                off=6.0 * math.sin(2.0 * math.pi * u))
    return pose


# Sat on the floor: his body lowered, his legs out to either side, the cape gathered on the
# floor behind him, the sword across his lap and his other hand on the blade.
SAT = dict(crouch=166.0, hips=166.0, leg_l=64.0, leg_r=-64.0, leg_len=0.8, cape_drop=0.7, cape_l=-50.0, cape_r=44.0,
           over=("off_fore", "cuff_r"), **LAP)
POLISHING = ("cloth", "off_fore", "cuff_r")   # the cloth under his hand, both over the blade


def sitting(t):
    """Sat with the sword across his lap: now and then he polishes the blade with a cloth,
    then tips it up to see it shine."""
    polish = art.bump(t, 1.2, 0.3, 2.2, 0.3)
    rub = math.sin(2.0 * math.pi * (t - 1.2) / 0.6) * polish
    admire = art.bump(t, 3.9, 0.25, 0.45, 0.3)
    pose = dict(SAT, over=POLISHING, breath=breathing(t, 2.5), eyes=blink(t, (0.5,), 10), off=-4.0 + 11.0 * rub,
                head=1.5 * math.sin(2 * math.pi * t / 5.0) + 4.0 * polish - 3.0 * admire, head_y=5.0 * polish,
                body=0.6 * rub, arm=LAP["arm"] + 9.0 * admire, sword=LAP["sword"] - 16.0 * admire)
    if polish > 0.5:
        pose.update(eyes="half", mouth="smile")
    if admire > 0.4:
        pose["eyes"] = "glad"
    if 4.0 <= t < 4.6:
        u = (t - 4.0) / 0.6
        x, y = on_blade(pose, 150.0 + 380.0 * u, 10.0)
        pose["fx"] = (("glint", round(x, 1), round(y, 1), round(30.0 + 36.0 * math.sin(math.pi * u), 1), 1.0),)
    return pose


def asleep(t):
    """Asleep where he sits, his head sunk in his hood and rising with his breath, a bubble
    growing and shrinking at his nose. The app adds the Zs."""
    b = breathing(t, 4.0)
    pose = dict(SAT, breath=b, eyes="shut", mouth="small", head=7.0 - 1.2 * b, head_y=34.0 - 6.0 * b, head_x=4.0,
                off=-4.0, tip=7.0 - 2.0 * b, strand=3.0)
    r = 7.0 + 25.0 * b ** 1.3
    x, y = on_head(pose, (636.0 + 0.8 * r, 574.0 + 0.45 * r))
    pose["fx"] = (("bubble", round(x, 1), round(y, 1), round(r, 1)),)
    return pose


def burst(t, start, length, centre, reach, count=6, size=26.0, seed=0, fan=(0.0, 360.0)):
    """Sparks flying out from a point and fading, in the directions from fan[0] to fan[1]
    (degrees, clockwise from the right)."""
    if not start <= t < start + length:
        return ()
    u = (t - start) / length
    out = []
    for i in range(count):
        a = math.radians(fan[0] + (fan[1] - fan[0]) * (i + 0.37 * art.rnd(seed, i)) / count)
        d = reach * (0.35 + 0.65 * u) * (0.7 + 0.5 * art.rnd(seed, i + 20))
        out.append(("spark", round(centre[0] + d * math.cos(a), 1), round(centre[1] + d * math.sin(a), 1),
                    round(size * (0.6 + 0.6 * art.rnd(seed, i + 40)) * (1.0 - 0.6 * u), 1), round(1.0 - u ** 2, 2),
                    (255, 255, 255) if i % 3 else (255, 232, 160), round(40.0 * art.rnd(seed, i + 60), 1)))
    return tuple(out)


def swing_pose(t):
    since = ((t + 0.5) % 1.0) - 0.5                                   # seconds from the beat
    hop = math.cos(math.pi * since / 0.24) ** 2 if abs(since) < 0.12 else 0.0
    land = art.bump(t, 0.11, 0.04, 0.0, 0.12)
    gather = art.bump(t, 0.76, 0.08, 0.0, 0.06)                       # he gathers himself for the cut back up
    cut = track(t, [(0.0, 0.0), (0.4, 0.0), (0.5, 1.0, "in"), (0.78, 1.0), (0.94, 0.0)])
    up = BLADE_UP
    pose = dict(
        sword=track(t, [(0.0, up), (0.18, up + 2.0), (0.38, up - 62.0), (0.5, up + 116.0, "in"), (0.56, up + 122.0, "out"),
                        (0.64, up + 108.0), (0.78, up + 110.0), (0.94, up - 7.0, "in"), (1.0, up, "out")]),
        arm=track(t, [(0.0, 8.0), (0.18, 8.0), (0.38, 10.0), (0.5, -78.0, "in"), (0.56, -81.0, "out"), (0.64, -74.0),
                      (0.78, -75.0), (0.94, 10.0, "in"), (1.0, 8.0, "out")]),
        lean=track(t, [(0.0, 0.0), (0.2, 0.0), (0.38, -4.0), (0.5, 6.0, "in"), (0.78, 5.0), (0.94, 0.0)]),
        crouch=track(t, [(0.0, 0.0), (0.2, 4.0), (0.38, 14.0), (0.52, 30.0, "in"), (0.78, 27.0), (0.92, 0.0)]),
        x=track(t, [(0.0, 0.0), (0.2, 0.0), (0.38, -8.0), (0.5, 14.0, "in"), (0.78, 14.0), (0.95, 0.0)]),
        head=track(t, [(0.0, -2.0), (0.2, 0.0), (0.38, -3.0), (0.5, 4.0, "in"), (0.78, 3.0), (0.94, -2.0), (1.0, -2.0)]),
        y=-36.0 * hop, squash=0.05 * land + 0.035 * gather - 0.03 * hop,
        leg_l=6.0 * cut - 3.0 * hop, leg_r=-6.0 * cut + 3.0 * hop, off=-10.0 * hop + 4.0 * cut)
    if t < 0.16 or t >= 0.92:
        pose.update(eyes="glad", mouth="open")
    elif 0.2 <= t < 0.44:
        pose.update(eyes="half")
    elif 0.44 <= t < 0.64:
        pose.update(mouth="open")
    elif t >= 0.64:
        pose.update(eyes="half")
    return pose


def sword_swing(t):
    """Sword Swing: on the beat the sword is thrust up with a shout and a hop; he draws it back
    over his shoulder; then a cut down across himself that leaves a trail of light and runs a
    little past; and an upward cut brings it back."""
    pose = swing_pose(t)
    pose["fx_back"], pose["fx"] = trail(swing_pose, t, 1.0, 0.07, least=40.0, strength=0.85, inner=360.0)
    if 0.5 <= t < 0.72:                          # the cut lands: sparks off the point of the blade
        pose["fx"] += burst(t, 0.5, 0.22, on_blade(pose, TIP_AT - 10.0), 120.0, count=6, size=40.0, seed=3, fan=(170.0, 370.0))
    return pose


def ring(turned, height, across, strength, sweep=160.0, width=46.0):
    """A ring of wind round him as he spins: an arc trailing behind where the blade is, thick
    at the blade and thinning away. Returns (in front, behind): the part of it on his far
    side is drawn behind him."""
    start, n = 180.0 - turned, 24             # the blade starts out to the left of the picture
    runs = []                                    # (in front?, [how far along, point] ...)
    for i in range(n + 1):
        a = math.radians(start + sweep * i / n)
        near = math.sin(a) >= 0.0
        item = (i / n, (round(FEET[0] + across * math.cos(a), 1), round(height + 0.13 * across * math.sin(a), 1)))
        if runs and runs[-1][0] == near:
            runs[-1][1].append(item)
        else:
            runs.append((near, ([runs[-1][1][-1]] if runs else []) + [item]))
    front, back = [], []
    for near, run in runs:
        if len(run) < 3:
            continue
        u0, u1 = run[0][0], run[-1][0]
        item = ("wind", tuple(q for _, q in run), round(width * (1.0 - u0) ** 0.7, 1), round(width * (1.0 - u1) ** 0.7, 1),
                round(strength, 2), 0.25 if u0 == 0.0 else 0.0, 0.0)
        (front if near else back).append(item)
    return tuple(front), tuple(back)


COILED = dict(arm=-52.0, reach=1.0, sword=-72.0)                    # drawn back at his side, level
SWEPT = dict(arm=-30.0, reach=1.0, sword=-64.0)                     # held straight out, for the turns


def whirlwind(t):
    """Whirlwind: he crouches with the sword drawn back while the wind gathers; spins round
    twice with the blade held out and his cape thrown wide; and comes out of it with the
    sword thrust high in a burst of sparks."""
    if t < 0.5:
        u = t / 0.5
        down = ease(u * 1.3)
        front, back = [], []
        for i in range(5):                       # streaks of wind winding in towards him (below his face, when in front)
            a = 360.0 * (i / 5.0 + 0.6 * u)
            r = 560.0 * (1.0 - u) + 230.0
            pts = [(FEET[0] + r * math.cos(math.radians(a + d)), 980.0 - 70.0 * i + 0.22 * r * math.sin(math.radians(a + d)))
                   for d in (0.0, 14.0, 28.0, 42.0, 56.0)]
            item = ("wind", tuple((round(x, 1), round(y, 1)) for x, y in pts), 36.0, 14.0,
                    round(min(1.0, 2.5 * u) * (1.0 - ease((u - 0.8) / 0.2)), 2))
            (back if math.sin(math.radians(a + 28.0)) < 0 else front).append(item)
        return dict(hold(HIGH, COILED, down), crouch=46.0 * down, squash=0.03 * down, lean=-3.0 * down, head=3.0 * down,
                    x=6.0 * u * math.cos(2.0 * math.pi * t / 0.1), eyes="half", fx=tuple(front), fx_back=tuple(back),
                    flare_l=6.0 * u, flare_r=6.0 * u, tip=-6.0 * u)
    if t < 1.4:
        u = (t - 0.5) / 0.9
        turned = 720.0 * (u - math.sin(2.0 * math.pi * u) / (2.0 * math.pi))
        rate = 720.0 * (1.0 - math.cos(2.0 * math.pi * u)) / 0.9          # degrees a second
        fast = min(1.0, rate / 700.0)
        go = ease(u * 5.0)
        step = rate / 20.0
        front, back = ring(turned, 752.0, 770.0, fast)
        front2, back2 = ring(turned + 170.0, 965.0, 440.0, 0.8 * fast, sweep=130.0, width=34.0)
        puffs = tuple(("puff", FEET[0] + side * (150.0 + 60.0 * u), FEET[1] - 32.0, 34.0, round(0.7 * math.sin(math.pi * u), 2), k)
                      for k, side in enumerate((-1.0, 1.0)))
        return dict(hold(COILED, SWEPT, go), turn=turned, smear=tuple(round(step * (k - 4) / 9.0, 1) for k in range(9)) if step > 12.0 else (),
                    crouch=46.0 - 26.0 * go, squash=0.03 * (1.0 - go), lean=-3.0 * (1.0 - go), y=-24.0 * math.sin(math.pi * u),
                    flare_l=6.0 + 30.0 * fast, flare_r=6.0 + 30.0 * fast, cape_y=34.0 * fast, tip=-6.0 - 10.0 * fast,
                    strand=-8.0 * fast, eyes="half", mouth="open", fx=front + front2 + puffs, fx_back=back + back2)
    u = (t - 1.4) / 0.6
    rise = ease(u / 0.3)
    home = ease((u - 0.62) / 0.38)
    held = hold(hold(SWEPT, UPRIGHT, rise), HIGH, home)
    pose = dict(held, crouch=20.0 * (1.0 - rise), y=-34.0 * math.sin(math.pi * min(u / 0.5, 1.0)),
                squash=0.05 * art.bump(u, 0.5, 0.06, 0.0, 0.16) - 0.03 * math.sin(math.pi * min(u / 0.5, 1.0)),
                flare_l=10.0 * (1.0 - rise), flare_r=10.0 * (1.0 - rise))
    pose["fx"] = burst(t, 1.5, 0.45, on_blade(dict(UPRIGHT, y=-30.0), TIP_AT - 30.0), 210.0, count=10, size=58.0, seed=7)
    if u < 0.62:
        pose.update(eyes="glad", mouth="open")
    return pose


BOWING = dict(arm=-100.0, reach=1.0, sword=-94.0)                   # swept down and out to his side


def salute_sword(t):
    if t < 0.1:
        return dict(HIGH)
    if t < 0.4:                                  # across to stand before his face
        u = (t - 0.1) / 0.3
        return hold(HIGH, SALUTE, ease(u) + 0.08 * math.sin(math.pi * u) * u)
    if t < 1.04:
        return dict(SALUTE)
    if t < 1.4:                                  # down and out to his side
        return hold(SALUTE, BOWING, ease((t - 1.04) / 0.36))
    if t < 1.56:
        return dict(BOWING)
    u = (t - 1.56) / 0.36                        # and back up, a little past and home
    return hold(BOWING, HIGH, ease(u) + 0.06 * math.sin(math.pi * art.clamp(u)))


def salute_pose(t):
    bow = art.bump(t, 1.04, 0.3, 0.2, 0.3)
    stand = art.bump(t, 0.3, 0.1, 0.5, 0.2)                           # drawn up straight for the salute
    pose = dict(salute_sword(t), body=6.0 * bow, crouch=26.0 * bow, head=7.5 * bow - 1.5 * stand,
                head_y=30.0 * bow - 4.0 * stand, head_x=8.0 * bow, squash=0.02 * art.bump(t, 0.34, 0.05, 0.0, 0.12) - 0.012 * stand,
                off=62.0 * bow, breath=stand, tip=5.0 * bow)
    if bow > 0.3:
        pose["over"] = ("off_fore",)             # his hand comes over his heart
    if 0.28 <= t < 1.0:
        pose["eyes"] = "shut" if t >= 0.4 else "half"
    elif 1.0 <= t < 1.6:
        pose.update(eyes="shut", mouth="smile")
    elif 1.68 <= t < 1.94:
        pose["eyes"] = "wink"
    return pose


def knights_salute(t):
    """Knight's Salute: the sword brought upright before his face, a glint running up the
    blade; then swept down and out to his side as he bows, his other hand on his heart; and
    back up with a wink."""
    pose = salute_pose(t)
    pose["fx_back"], pose["fx"] = trail(salute_pose, t, 2.0, 0.07, least=18.0, strength=0.6, inner=400.0)
    if 0.5 <= t < 0.95:
        u = (t - 0.5) / 0.45
        x, y = on_blade(pose, 120.0 + 420.0 * u, 0.0)
        pose["fx"] += (("glint", round(x, 1), round(y, 1), round(30.0 + 36.0 * math.sin(math.pi * u), 1), 1.0),)
    return pose


def carried(t):
    """Picked up: he dangles, legs kicking, his free arm waving, the sword wagging, and the cape
    swinging under him."""
    a = 2.0 * math.pi * t / 0.4
    return dict(mouth="o", lean=3.0 * math.sin(a), head=-3.5 * math.sin(a + 0.6), squash=-0.02,
                leg_l=6.0 + 15.0 * math.sin(a), leg_r=-6.0 + 15.0 * math.sin(a + 2.6),
                lift_l=14.0 + 10.0 * math.sin(a + 1.0), lift_r=14.0 - 10.0 * math.sin(a + 1.0), arm=-16.0 + 8.0 * math.sin(a + 0.8),
                sword=12.0 + 14.0 * math.sin(a + 1.6), off=-36.0 + 18.0 * math.sin(a + 2.0), over=("off_fore", "cuff_r"),
                cape_l=-20.0 * math.sin(a - 0.8), cape_r=-20.0 * math.sin(a - 0.8), tip=6.0 * math.sin(a - 1.0),
                strand=4.0 * math.sin(a - 1.2))


def falling(t):
    """Dropped: mouth wide, his free arm flung out, legs apart, the cape and the point of his
    hood streaming up above him."""
    a = 2.0 * math.pi * t / 0.24
    return dict(mouth="cry", squash=-0.04 + 0.012 * math.sin(a), head=-2.0 + 2.0 * math.sin(a), leg_l=10.0 + 5.0 * math.sin(a),
                leg_r=-10.0 + 5.0 * math.sin(a + 2.0), lift_l=6.0, lift_r=12.0, arm=5.0 + 3.0 * math.sin(a + 1.0),
                sword=7.0 * math.sin(a), off=-64.0 + 9.0 * math.sin(a + 0.5), over=("off_fore", "cuff_r"),
                flare_l=60.0 + 5.0 * math.sin(a), flare_r=56.0 + 5.0 * math.sin(a + 1.0), cape_y=70.0 + 12.0 * math.sin(a + 2.0),
                tip=-18.0 + 3.0 * math.sin(a), strand=-12.0 + 2.0 * math.sin(a + 1.0))


# Fishing. The app draws the rod, its line and float, the pond and the catch (the same for
# every buddy) from the point where the rod is held, the "grip" of each clip: the rod runs on
# ahead of it and up, and a little way back past it, and a fist is drawn on it there. First he
# puts his sword away on his back (see stowing). Then his free hand holds the rod out in front of
# him, from under its sleeve, well out to his side. It has to be that far out: the app raises the
# rod nearly upright as he lands a catch and as he takes the rod up again (70 to 88 degrees above
# level), and from there it still passes clear of his face. His sword hand cannot reach the rod
# out there (his arm would have to be about 1.7 times as long), so it hangs empty at his side.
HOLD_GRIP = (774.7, 787.6)                  # where his free hand holds the rod while he waits for a bite
REEL_GRIP = (734.2, 762.5)                  # and while he reels in: higher, and nearer him
ARM_DOWN, OFF_DOWN = -108.0, -24.0          # `arm` and `off` for his arms hanging at his sides


def solve(pose, keys, error, steps=8):
    """The pose with the numbers `keys` changed so that `error(pose)` (a pair of numbers, a
    distance across and down) comes as near nothing as they can bring it."""
    p = dict(pose)
    for _ in range(steps):
        e = np.array(error(p))
        if np.abs(e).max() < 1e-3:
            break
        slopes = [(np.array(error({**p, k: p.get(k, REST[k]) + 0.01})) - e) / 0.01 for k in keys]
        step = np.linalg.lstsq(np.array(slopes).T, -e, rcond=None)[0]
        for k, d in zip(keys, step):
            p[k] = p.get(k, REST[k]) + float(d)
    return p


def on_hand(pose):
    m, _ = matrices(pose)
    return pa.apply(m["off_fore"], HAND)


def angling(pose, grip):
    """A pose with the sword put away, his empty sword hand hanging at his side (unless the pose
    says otherwise), and his free hand on the rod at `grip`: its forearm turned up from his hip,
    and as long as it needs to look (up to a tenth longer or shorter, as he leans and tugs)."""
    pose = dict(dict(arm=ARM_DOWN, reach=1.0), **pose)
    pose.setdefault("fist", pose["arm"] + 10.0)
    pose["hand"] = "none"
    pose = solve(pose, ("off",), lambda p: np.subtract(on_hand(p), grip))     # (first the turn alone: the nearest way up)
    return solve(pose, ("off", "off_len"), lambda p: np.subtract(on_hand(p), grip))


def fishing(t):
    """Fishing, waiting for a bite: his sword put away, he holds the rod out over the pond in his
    free hand, the other hanging at his side. He breathes slowly, his head bent a little towards
    the float, and blinks; for a moment he leans in and lowers his eyes to look closer at it; the
    cape stirs, and his hanging arm with it."""
    b = breathing(t, 4.0)
    slow = math.sin(2.0 * math.pi * t / 4.0)
    look = art.bump(t, 1.7, 0.4, 0.7, 0.5)                               # a closer look at the float
    pose = dict(breath=b, eyes=blink(t, (0.8, 3.5), 10), mouth="smile",
                head=4.0 + 2.5 * look + 0.6 * slow, head_x=4.0 + 3.0 * look, head_y=-3.0 * b + 2.0 * look,
                lean=0.8 * look, cape_l=6.0 * slow, cape_r=5.0 * slow, tip=4.0 * math.sin(4.0 * math.pi * t / 4.0),
                strand=-3.0 * math.sin(4.0 * math.pi * t / 4.0), arm=ARM_DOWN + 1.5 * slow)
    if look > 0.5:
        pose["eyes"] = "half"
    return angling(pose, HOLD_GRIP)


def reeling(t):
    """Reeling in a catch: he leans back, eyes squeezed shut and teeth set, and hauls on the rod
    in short tugs, his head and shoulders jerking back with each and his hanging arm swinging."""
    def tugging(u):                                                      # (two tugs a loop)
        u %= 1.0
        return ease(u / 0.25) if u < 0.25 else 1.0 - ease((u - 0.25) / 0.75)
    u = t / 0.4
    tug, late = tugging(u), tugging(u - 0.12)                            # (the hanging arm swings a little after him)
    pose = dict(lean=-4.0 - 1.0 * tug, body=-2.5 - 1.0 * tug, crouch=10.0 + 6.0 * tug, head=-6.0 - 4.0 * tug, head_x=-8.0,
                head_y=3.0 * tug, breath=0.6 + 0.4 * tug, eyes="squeeze", mouth="grin", arm=ARM_DOWN + 3.0 - 6.0 * late)
    return angling(pose, REEL_GRIP)


# Putting the sword away to fish (fish_stow), and taking it out again (fish_unstow). It is too
# long to hang at his side (it would reach below his feet), so it goes in a scabbard on his back,
# under the cape, its hilt behind his hood. He tosses it up with a flick of his wrist; it turns
# over above his head and drops point first behind him into the scabbard, out of sight, and he
# winks. Meanwhile his empty hand drops to his side, and his free hand comes up off his hip to
# where the rod will be, as in the first frame of fish_hold. fish_unstow is fish_stow played
# backwards: the sword springs up out of the scabbard over his head and drops into his raised
# hand, which gives with it.
STOW, STOW_FPS = 1.6, 20                    # how long each takes (seconds), and frames a second
LET_GO, IN = 0.40, 1.00                     # when the sword leaves his hand, and when it drops into the scabbard
TOP_Y = -40.0                               # how high its grip goes (his hood's top is at 110)
SETTLED = 1.35                              # when he is still in the first pose of fish_hold, to the end
SPIN_IN = 250.0                             # how fast the sword turns as it drops into the scabbard (degrees a second)
SHEATHED = (520.0, 300.0, BLADE_UP + 180.0)  # its grip in the scabbard (out of sight), and how far it is turned: point down
NUMBERS = ("x", "y", "lean", "crouch", "body", "breath", "head", "head_x", "head_y", "cape_l", "cape_r", "cape_y", "tip", "strand")
_firsts = {}


def first_pose(key):
    """The first pose of a looping clip as it is drawn, with what the springs add."""
    if key not in _firsts:
        _, clip, seconds, fps, _ = CLIPS[key]
        _firsts[key] = prepare([clip(i / fps) for i in range(int(round(seconds * fps)))], fps, True)[0]
    return _firsts[key]


def stow_body(t):
    """Rowan as he puts his sword away (fish_stow), but for the sword once it has left his hand."""
    start, end = first_pose("idle"), first_pose("fish_hold")
    if t >= SETTLED:
        return dict(end)
    home = ease((t - 0.5) / (SETTLED - 0.5))                          # from his picture's pose to the first of fish_hold
    p = {k: start.get(k, REST[k]) + (end.get(k, REST[k]) - start.get(k, REST[k])) * home for k in NUMBERS}
    dip = art.bump(t, 0.02, 0.26, 0.0, 0.14)                          # he dips before the toss
    watch = art.bump(t, 0.3, 0.2, 0.3, 0.25)                          # and watches the sword go up
    land = art.bump(t, IN - 0.02, 0.06, 0.0, 0.16)                    # it lands in the scabbard on his back
    p["crouch"] += 10.0 * dip + 8.0 * land
    p["lean"] -= 1.5 * dip
    p["head"] += 2.0 * dip - 7.0 * watch
    p["head_y"] += -6.0 * watch + 3.0 * land
    if t < LET_GO:                                                    # the toss: the sword dips back, then flicks up
        p.update(arm=track(t, [(0.0, 0.0), (0.26, -16.0), (LET_GO, 24.0, "in")]), reach=1.0,
                 sword=track(t, [(0.0, 0.0), (0.26, -14.0), (LET_GO, 22.0, "in")]))
    else:                                                             # then his empty hand drops to his side
        p.update(hand="none", arm=track(t, [(LET_GO, 24.0), (LET_GO + 0.08, 30.0, "out"), (1.25, end["arm"])]),
                 reach=track(t, [(LET_GO + 0.08, 1.0), (1.25, end["reach"])]),
                 fist=track(t, [(LET_GO, 22.0), (1.25, end["fist"])]))
    p["off"] = track(t, [(0.55, 0.0), (1.3, end["off"])])            # and his free hand comes up off his hip to the rod
    p["off_len"] = track(t, [(0.55, 1.0), (1.3, end["off_len"])])
    p["eyes"] = "half" if 0.12 <= t < 0.3 else "wink" if IN <= t < IN + 0.22 else "open"
    p["mouth"] = "grin" if t < IN else "smile"
    return p


def turned_in_hand(t):
    """How far the sword in his hand is turned, all told (degrees), at a moment of the toss."""
    m, _ = matrices(stow_body(t))
    return math.degrees(math.atan2(m["sword"][1, 0], m["sword"][0, 0]))


def flight(t):
    """Where the sword is in the air (from LET_GO to IN): (x, y, turned) of its grip, as `thrown`
    has it, and when it is highest. It leaves his hand where the toss has it, rises to TOP_Y and
    drops into the scabbard at SHEATHED: across at an even speed, up and down as a thrown thing
    goes. It turns as fast as the flick turned it as it leaves his hand, then slower: so it lies
    level at the top (well above his hood) and is upright, point down, as it drops behind him."""
    m, _ = matrices(stow_body(LET_GO - 1e-6))
    x0, y0 = pa.apply(m["sword"], GRIP)
    turned = turned_in_hand(LET_GO - 1e-6)
    x1, y1, turned1 = SHEATHED
    up, down = math.sqrt(y0 - TOP_Y), math.sqrt(y1 - TOP_Y)
    top = (down * LET_GO + up * IN) / (up + down)                     # when it is highest (both ways under the same pull)
    pull = (y0 - TOP_Y) / (top - LET_GO) ** 2
    u = (t - LET_GO) / (IN - LET_GO)
    start = (turned - turned_in_hand(LET_GO - 0.01)) / 0.01 * (IN - LET_GO)     # how fast it turns, at first and at the end
    end = SPIN_IN * (IN - LET_GO)
    turn = ((2 * u ** 3 - 3 * u ** 2 + 1) * turned + (u ** 3 - 2 * u ** 2 + u) * start + (3 * u ** 2 - 2 * u ** 3) * turned1
            + (u ** 3 - u ** 2) * end)
    return x0 + (x1 - x0) * u, TOP_Y + pull * (t - top) ** 2, turn, top


def fish_stow(t):
    """Putting the sword away to fish: a flick of his wrist tosses it up; it turns over above his
    head and drops point first behind him into the scabbard on his back, and he winks. His empty
    hand drops to his side, and his free hand comes up to where the rod will be."""
    p = stow_body(t)
    if LET_GO <= t < IN:
        x, y, turned, top = flight(t)
        p["thrown"] = (round(x, 2), round(y, 2), round(turned, 2), 1 if t >= top else 0)
    return p


def fish_unstow(t):
    """Taking the sword out again when he has done: fish_stow played backwards (its last frame
    is the first of fish_stow, his picture)."""
    return fish_stow(max(0.0, round(STOW - 1.0 / STOW_FPS - t, 9)))


def fish_walk(t):
    """The walk with his sword put away (he walks to his catch and back so): the same steps,
    his arms hanging free and swinging with them, each with the leg on the other side."""
    pose = walk(t)
    swing = math.cos(2.0 * math.pi * ((t / 0.5) % 1.0))
    arm = ARM_DOWN + 12.0 * swing
    pose.update(hand="none", arm=arm, reach=1.0, fist=arm + 10.0, off=OFF_DOWN - 10.0 * swing)
    return pose


def prepare(poses, fps, loops):
    """Follow-through: the cape, the point of his hood and the loose lock of hair hang on
    springs, so they start late, swing past and settle after whatever he does."""
    for p in poses:
        p["_side"] = p.get("x", 0.0) + 7.9 * p.get("lean", 0.0) + 4.0 * p.get("body", 0.0)     # his shoulders, sideways
        p["_down"] = p.get("y", 0.0) + p.get("crouch", 0.0)                                       # and how low they are
    side, down, nod = art.motion(poses, "_side", fps, loops), art.motion(poses, "_down", fps, loops), art.motion(poses, "head", fps, loops)
    for p, a, b, c in zip(poses, side, down, nod):
        p["_vs"], p["_vd"], p["_vh"] = a, b, c
    springs = {
        "cape_l": (lambda p, i: art.clamp(p.get("cape_l", 0.0) - 0.11 * p["_vs"], -120.0, 120.0), 1.5, 0.35),
        "cape_r": (lambda p, i: art.clamp(p.get("cape_r", 0.0) - 0.11 * p["_vs"], -120.0, 120.0), 1.7, 0.35),
        "cape_y": (lambda p, i: art.clamp(p.get("cape_y", 0.0) + 0.10 * p["_vd"], -12.0, 130.0), 1.8, 0.45),
        "tip": (lambda p, i: art.clamp(p.get("tip", 0.0) - 0.05 * p["_vd"] + 0.35 * p["_vh"], -24.0, 24.0), 2.8, 0.3),
        "strand": (lambda p, i: art.clamp(p.get("strand", 0.0) - 0.04 * p["_vd"] - 0.3 * p["_vh"], -18.0, 18.0), 3.4, 0.3),
    }
    out = art.follow(poses, fps, loops, springs)
    for p in out:
        for key in ("cape_l", "cape_r", "cape_y", "tip", "strand"):
            p[key] = round(p[key], 1)
    return out


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 6.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 5.0, 10, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Sword Swing", sword_swing, 1.0, 20, 1.0),
    "dance_whirlwind": ("Whirlwind", whirlwind, 2.0, 20, 1.0),
    "dance_knights_salute": ("Knight's Salute", knights_salute, 2.0, 20, 1.0),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fishing, 4.0, 10, 0.75),
    "fish_reel": (None, reeling, 0.8, 15, 0.75),
    "fish_stow": (None, fish_stow, STOW, STOW_FPS, 0.75),
    "fish_unstow": (None, fish_unstow, STOW, STOW_FPS, 0.75),
    "fish_walk": (None, fish_walk, 0.5, 20, 1.0),
}
# Clips the app plays once through, not over and over: their springs do not run on from the end
# round to the start, and character.json says "loop": false for them.
ONCE = ("fish_stow", "fish_unstow")
# Points of a clip that the app draws things at, from his feet: where his free hand holds the rod.
POINTS = {"fish_hold": {"grip": at(*HOLD_GRIP)}, "fish_reel": {"grip": at(*REEL_GRIP)}}

SHOWCASE = [
    # The picture in the README (docs/rowan.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.15, None),
    ("Sword Swing", "dance", 0.5, (150, 190, 255)),
    ("Whirlwind", "dance_whirlwind", 0.95, (200, 170, 255)),
    ("Knight's Salute", "dance_knights_salute", 0.7, (255, 214, 120)),
    ("Napping", "sleep", 2.0, None),
]

TARGET_HEIGHT = 167                       # how tall build_pack makes him standing still, sword and all, in pixels on screen at 100%:
#                                           that puts his body, feet to the top of his hood, at 160 of them (--check prints it)
QUALITY = 95                              # the sheets' colours are saved a little lossily (lossless, they come to about 20 MB): see README.md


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
    rows = []                                    # the rows of the picture his body is in, without the sword and the arm that holds it
    for name in ORDER:
        if name not in ("sword", "forearm"):
            solid = np.nonzero(np.asarray(PARTS[name].image)[..., 3].max(axis=1) > 127)[0]
            rows += [PARTS[name].origin[1] + solid[0], PARTS[name].origin[1] + solid[-1]]
    tall = np.nonzero(frame[..., 3].any(axis=1))[0]
    with_sword, body = tall[-1] - tall[0] + 1, max(rows) - min(rows) + 1
    print(f"standing, he is {with_sword} pixels of the picture tall with the sword and {body:.0f} without")
    manifest = PACK / "character.json"
    if manifest.exists():
        # The app shows the idle clip, as tall as its frames are (less their margin), `height` pixels high.
        pack = json.loads(manifest.read_text())
        with Image.open(PACK / pack["clips"]["idle"]["file"]) as sheet:
            on_screen = pack["height"] / (sheet.height // pack["clips"]["idle"]["rows"] - 4) * DENSITY
        print(f"in the pack as built (height {pack['height']}), that is {with_sword * on_screen:.1f} and {body * on_screen:.1f} pixels "
              f"on screen at 100%")


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "rowan.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--check" in sys.argv:
        check()
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    manifest = art.build_pack(PACK, "Rowan", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only, quality=QUALITY,
                              points=POINTS, once=ONCE)
    if not only or "idle" in only:
        # The walk is made for the speed the app moves him at, which goes by the height of the idle clip.
        idle = manifest["clips"]["idle"]
        with Image.open(PACK / idle["file"]) as sheet:
            tall = (sheet.height // idle["rows"] - 4) / DENSITY
        if abs(tall - IDLE_TALL) > 0.01 * IDLE_TALL:
            print(f"note: the idle clip is now {tall:.0f} pixels of the picture tall; set IDLE_TALL to that and build walk again, "
                  f"or his feet will slide as he walks")


if __name__ == "__main__":
    main()
