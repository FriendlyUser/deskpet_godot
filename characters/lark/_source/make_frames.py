#!/usr/bin/env python3
"""Makes Lark, the bard, from the picture of them, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py fish_hold fish_reel fish_stow fish_unstow fish_walk   # the fishing clips
    python3 make_frames.py --showcase  # draws docs/lark.png, the picture in the README

Quick looks while changing things (each takes the picture to write as its last word):

    python3 make_frames.py --check                   # is the first idle frame still the picture? (numbers)
    python3 make_frames.py --still out.png           # Lark at rest, large, on white, green and black
    python3 make_frames.py --frames walk out.png     # every frame of one clip on one page
    python3 make_frames.py --parts out.png           # every part by itself

Lark's look is a picture the project's author made with an AI image generator: reference.webp,
beside this script. Nothing of Lark is drawn from scratch. The script cuts the picture into parts
(the head, the two arms, the lute, the cape...), paints in what each part covered, and moves,
turns and bends the parts frame by frame like a cut-out puppet, with tools/puppet_art.py. Only
what the picture cannot give is painted here, in the picture's colours: eyelids and lashes, other
mouths, the lute's face under the strumming hand, the seat of the trousers, the belly and the far
arm for fishing (when the lute is put away), and the music notes and sparks (those with
tools/chibi_art.py, which also builds the sheets).

At rest Lark is the picture: the first frame of the idle clip has every part where the picture
has it (--check compares the two).

Needs numpy and pillow. This folder starts with "_", so the app does not load anything from it.
"""
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))

import chibi_art as art  # noqa: E402
import puppet_art as pa  # noqa: E402
from chibi_art import bump, clamp, lerp, ribbon, rnd, spline, turned  # noqa: E402

PICTURE = pa.load(HERE / "reference.webp")
W, H = PICTURE.size                           # 960 x 1110: everything below is measured in its pixels ("units")
RGB = np.asarray(PICTURE.convert("RGB")).astype(np.int16)
DATA = pa.as_array(PICTURE)                   # the picture as numbers from 0 to 1

FEET = (505.0, 1092.0)                        # the point of the picture that stands on the floor
VIEW = (-600.0, -1408.0, 1200.0, 1456.0)      # the scene round it: left, top, width, height
DENSITY = 0.375                               # saved pixels per unit
TARGET_HEIGHT = 160                           # how tall Lark standing still is on screen, in pixels at 100%
QUALITY = 92                                  # how the sheets' colours are saved (None: lossless, four times the size)

# Colours taken from the picture.
INK = (40, 8, 6)                              # its outlines: a dark red-brown
HAIR_DARK = (44, 34, 37)
LASH = (36, 6, 10)
TEETH = (251, 240, 238)
MOUTH_DARK = (88, 26, 28)
TONGUE = (196, 98, 92)
NOTE_COLOURS = ((240, 196, 104), (92, 196, 184), (236, 140, 112))    # its gold, its teal, a warm red
SPARK_COLOURS = ((255, 232, 150), (255, 255, 255), (130, 226, 208))
NOTE_LINE = (52, 20, 22)


# ---------------------------------------------------------------- which pixel is which part

def joined(mask):
    """The separate patches of a yes/no array: a list of (pixels, label) with the largest first,
    and an array giving each pixel the label of its patch (0 where the array says no)."""
    h, w = mask.shape
    parent = [0]
    before, rows = [], []
    for y in range(h):
        edges = np.flatnonzero(np.diff(np.concatenate(([False], mask[y], [False])).astype(np.int8)))
        runs, k = [], 0
        for a, b in zip(edges[::2].tolist(), edges[1::2].tolist()):
            label = 0
            while k < len(before) and before[k][1] <= a:
                k += 1
            j = k
            while j < len(before) and before[j][0] < b:
                other = before[j][2]
                while parent[other] != other:
                    other = parent[other]
                if label == 0:
                    label = other
                elif other != label:
                    parent[max(other, label)] = min(other, label)
                    label = min(other, label)
                j += 1
            if label == 0:
                label = len(parent)
                parent.append(label)
            runs.append((a, b, label))
        rows.append(runs)
        before = runs
    names, counts = {}, {}
    out = np.zeros((h, w), np.int32)
    for y, runs in enumerate(rows):
        for a, b, label in runs:
            while parent[label] != label:
                label = parent[label]
            n = names.setdefault(label, len(names) + 1)
            out[y, a:b] = n
            counts[n] = counts.get(n, 0) + b - a
    return sorted(((c, n) for n, c in counts.items()), reverse=True), out


def polygon(points):
    return pa.mask_polygon((W, H), points) > 0.5


def wider(mask, by=1):
    return pa.grow(mask.astype(np.float32), by) > 0.5


# The parts, the one on top first. Each is found from the picture's own lines: its dark outlines
# (green at most LINE) divide the figure into patches, and a patch goes to the part whose rough
# shape below holds most of it. So the shapes need not follow the outlines closely.
ORDER = ["collar", "earring_r", "head_front", "earring_l", "strum_fore", "strum_upper", "lute", "fret_fore",
         "bell", "gem", "silver_bell", "sash_end", "trunk", "leg_r", "leg_l", "head_back", "skirt", "cape"]
Z = {name: i for i, name in enumerate(ORDER)}
LINE = 24
ROUGH = {
    "collar": [[(468, 528), (545, 530), (545, 560), (500, 596), (462, 590)]],
    "earring_r": [[(600, 446), (619, 446), (620, 474), (601, 474)], [(592, 506), (632, 506), (632, 546), (592, 546)]],
    "head_front": [[(80, 15), (700, 15), (800, 230), (790, 470), (712, 478), (708, 545), (660, 545), (655, 445), (640, 440),
                    (598, 452), (575, 498), (545, 530), (478, 553), (430, 569), (380, 569), (330, 561), (300, 550),
                    (278, 532), (262, 492), (250, 492), (250, 600), (150, 620), (80, 480)]],
    "earring_l": [[(262, 524), (294, 524), (294, 560), (262, 560)], [(270, 552), (296, 552), (296, 590), (270, 590)]],
    "strum_fore": [[(258, 700), (300, 692), (345, 700), (372, 738), (395, 756), (395, 796), (380, 824), (335, 825), (290, 790),
                    (262, 760), (250, 720)]],
    "strum_upper": [[(315, 598), (352, 598), (352, 700), (300, 700), (262, 712), (240, 745), (235, 690), (270, 640)]],
    "lute": [[(210, 770), (235, 705), (330, 688), (480, 686), (640, 600), (700, 568), (700, 520), (760, 498), (840, 512), (848, 590),
              (815, 640), (750, 640), (716, 622), (690, 628), (660, 648), (560, 712), (512, 742), (498, 770), (484, 800),
              (470, 835), (462, 870), (440, 905), (400, 930), (330, 935), (250, 900), (215, 830)]],
    "fret_fore": [[(585, 660), (650, 645), (716, 618), (722, 690), (700, 735), (630, 742), (590, 725)]],
    "bell": [[(545, 838), (590, 838), (592, 900), (545, 900)]],
    "silver_bell": [[(636, 942), (676, 942), (680, 992), (636, 992)]],
    "sash_end": [[(590, 850), (628, 852), (700, 900), (692, 945), (640, 947), (588, 872)]],
    "trunk": [[(355, 556), (480, 528), (545, 530), (610, 560), (640, 600), (655, 690), (650, 750), (560, 760), (560, 790),
               (610, 830), (625, 850), (630, 930), (560, 950), (500, 940), (470, 880), (455, 850), (440, 880), (330, 720),
               (345, 640), (352, 600)]],
    "leg_r": [[(450, 845), (500, 838), (560, 900), (640, 920), (650, 1000), (668, 1095), (580, 1098), (540, 1010), (506, 990),
               (500, 955), (478, 890)]],
    "leg_l": [[(285, 915), (330, 925), (440, 884), (428, 928), (432, 958), (480, 968), (482, 990), (460, 1005), (455, 1066),
               (370, 1068), (360, 1000), (300, 990)]],
    "head_back": [[(540, 440), (660, 440), (665, 610), (535, 610), (535, 530)], [(262, 548), (355, 560), (355, 625), (262, 625)]],
    "skirt": [[(442, 884), (470, 880), (500, 950), (500, 964), (434, 956), (430, 928)]],
    "cape": [[(0, 0), (W, 0), (W, H), (0, H)]],
}
# Where no line parts two parts, a patch is cut in two: the pixels of the second part inside the
# shape go to the first (the hair behind the jaw, from the hair beside the face).
CUTS = {
    ("head_back", "head_front"): [[(250, 490), (264, 490), (280, 530), (300, 550), (330, 562), (330, 620), (250, 620)]],
}
# The same, lines and all: under the chin the neck's lines run on from the chin's.
CUTS_WITH_LINES = {
    ("trunk", "head_front"): [[(408, 572.5), (430, 570.5), (436, 569), (441, 567.5), (445, 565), (449, 562.5), (453, 560),
                               (457, 557.5), (462, 554.5), (466, 552), (470, 550), (475, 548), (478, 548), (480, 600), (408, 600)]],
}
# And these shapes are taken as they are.
EXACT = {
    "earring_r": [[(610, 470), (629, 500), (611, 518), (594, 498)]],
    "earring_l": [[(259, 553), (272, 552), (274, 584), (261, 586)]],
    "gem": [[(521, 842), (532, 842), (538, 858), (538, 876), (528, 884), (516, 878), (514, 862)]],
}
# How far (pixels) a part reaches into the lines round it, where that is not six.
INTO_LINES = {"strum_fore": 5, "earring_r": 4, "earring_l": 4, "bell": 4, "gem": 3, "silver_bell": 4}


def find_figure():
    """The figure, yes or no, and its soft edge. The picture's background is a neutral near-black
    and its outline a dark red-brown with far less green in it, so green tells them apart. (A
    plain tolerance round the background's colour, as in puppet_art.figure_mask, either eats the
    outline, the hair and the trousers or keeps the floor shadow.) The floor shadow is the
    background's colour, only darker, and goes with it."""
    r, g = RGB[..., 0], RGB[..., 1]
    plain = (g >= 8) & (RGB.max(axis=2) <= 28) & (r - g <= 12)
    seeds = [(2, 2), (W - 3, 2), (2, H - 3), (W - 3, H - 3), (W // 2, 2), (2, H // 2), (W - 3, H // 2), (W // 2, H - 3),
             (640, 850)]                             # the last: a patch of background shut in by the cape and the sash
    inside = ~pa.flood(plain, seeds)
    patches, which = joined(inside)
    inside = which == patches[0][1]                  # specks round the figure go
    edge = np.clip((10.0 - g) / 5.0, 0.0, 1.0) * wider(inside)
    return inside, np.maximum(inside.astype(np.float32), edge)


def find_parts():
    """Which part each pixel of the figure belongs to (its place in ORDER; -1 outside the figure)."""
    line = (RGB[..., 1] <= LINE) & INSIDE
    _, patch = joined(~line & INSIDE)
    want = np.full((H, W), len(ORDER) - 1, np.int32)
    for name in reversed(ORDER):
        for points in ROUGH.get(name, []):
            want[polygon(points)] = Z[name]
    votes = np.zeros((patch.max() + 1, len(ORDER)), np.int64)
    np.add.at(votes, (patch.ravel(), want.ravel()), 1)
    out = votes.argmax(axis=1)[patch]
    out[patch == 0] = -1
    for (to, source), shapes in CUTS.items():
        for points in shapes:
            out[polygon(points) & (patch > 0) & (out == Z[source])] = Z[to]
    exact = np.zeros((H, W), bool)
    for name in ORDER:
        for points in EXACT.get(name, []):
            taken = polygon(points) & INSIDE & ~exact
            out[taken] = Z[name]
            exact |= taken
    # The lines: each goes to the top-most part it runs along, so that a part keeps its outline
    # when it moves and the part underneath has none of it.
    todo = line & ~exact
    for name in ORDER:
        mine = out == Z[name]
        for _ in range(INTO_LINES.get(name, 6)):
            ring = wider(mine) & todo
            if not ring.any():
                break
            out[ring] = Z[name]
            todo &= ~ring
            mine |= ring
    while todo.any():                                # the middle of the thickest lines
        for name in ORDER:
            ring = wider(out == Z[name]) & todo
            out[ring] = Z[name]
            todo &= ~ring
    for (to, source), shapes in CUTS_WITH_LINES.items():
        for points in shapes:
            out[polygon(points) & (out == Z[source])] = Z[to]
    # A part also takes the pixel next to its outline from the part underneath: there the picture
    # blends the line into what is beside it, and left behind it would show as a faint line where
    # the part used to be. (Not the head from the scarf, which gets a dark edge of its own.)
    for name in ORDER:
        ring = wider(out == Z[name]) & (out > Z[name])
        if name == "head_front":
            ring &= out != Z["trunk"]
        out[ring] = Z[name]
    # The soft edge outside the figure belongs to whichever part it is the edge of.
    for _ in range(2):
        for name in ORDER:
            ring = wider(out == Z[name]) & (out < 0) & (SOFT > 0)
            out[ring] = Z[name]
    return out


INSIDE, SOFT = find_figure()
PART_OF = find_parts()
LINES = wider((RGB[..., 1] <= LINE) & INSIDE)


# ---------------------------------------------------------------- cutting, and painting in

def own(name):
    return PART_OF == Z[name]


def above(name):
    """The pixels of the parts drawn on top of this one."""
    return INSIDE & (PART_OF >= 0) & (PART_OF < Z[name])


def under(*names):
    """The pixels of the named parts."""
    return np.isin(PART_OF, [Z[n] for n in names]) & INSIDE


def carried_on(name, where, far=(2, 4, 8, 16, 32), only=None):
    """The picture (as numbers) with a part's own colours carried on over the mask `where`: what
    is painted of it where another part covers it. `name` is a part, or a mask of the pixels to
    take colours from. Only plain colours are used (not lines, nor the pixels next to another
    part's outline; `only`, a mask, narrows them further): each pixel takes the blend of the
    nearest of them, and whatever is too far for that their average.
    (puppet_art.fill_in does the same, but leaves a pixel as it was in the picture when the part
    is small and far away, which here would paint a piece of the face into the hair behind it.)"""
    mine = own(name) if isinstance(name, str) else name
    known = (pa.shrink(mine.astype(np.float32), 2) > 0.5) & ~LINES
    if only is not None:
        known &= only
    ys, xs = np.nonzero(where)
    pad = 3 * far[-1] + 2
    x0, y0, x1, y1 = max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, W), min(ys.max() + pad, H)
    have = known[y0:y1, x0:x1].astype(np.float32)
    rgb = DATA[y0:y1, x0:x1, :3] * have[..., None]
    out = np.empty_like(rgb)
    out[:] = DATA[..., :3][known].mean(axis=0)
    done = have > 0.5
    out[done] = rgb[done]
    for r in far:
        weight, colour = pa.blur(have, r), pa.blur(rgb, r)
        ok = (weight > 0.004) & ~done
        out[ok] = colour[ok] / weight[ok, None]
        done |= ok
    whole = DATA.copy()
    whole[y0:y1, x0:x1, :3] = out
    return whole


def flat(colour):
    """The picture's size in one colour, as numbers."""
    data = DATA.copy()
    data[..., :3] = np.array(colour) / 255.0
    return data


def painted(data, paint):
    """A picture (as numbers) with a Paint laid over it."""
    layer = paint.part()
    x0, y0 = int(layer.origin[0]), int(layer.origin[1])
    top = pa.as_array(layer.image)
    h, w = top.shape[:2]
    out = data.copy()
    out[y0:y0 + h, x0:x0 + w, :3] = top[..., :3] * top[..., 3:] + out[y0:y0 + h, x0:x0 + w, :3] * (1.0 - top[..., 3:])
    return out


def beside(points, offset):
    """The line through the points moved `offset` to its right (as one goes along it)."""
    p = np.array(points, float)
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], axis=1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return [tuple(q) for q in p + n * np.asarray(offset, float).reshape(-1, 1)]


def part(name, pivot=None, hidden=()):
    """Cuts a part out. Where the picture shows it, its pixels are the picture's own, so at rest
    nothing differs. Under the parts on top of it it carries on: four pixels everywhere, in its
    own nearest colours, so that no chink opens where two parts meet; and over each mask of
    `hidden`, a list of (mask, the picture as numbers to take those pixels from). Its edge is
    soft only where it is the edge of the whole figure."""
    mine, over = own(name), above(name)
    data = DATA.copy()
    more = wider(mine, 4) & over
    if more.any():
        data[more] = carried_on(name, more, far=(2, 4, 8))[more]
    for mask, colours in hidden:
        mask = mask & over
        data[mask] = colours[mask]
        more = more | mask
    data[..., 3] = 1.0
    return pa.Part.cut(pa.as_image(data), np.maximum(mine * SOFT, more), pivot, name=name)


# The joints, where the picture has them.
NECK = (455.0, 566.0)
SHOULDER, ELBOW, HAND = (338.0, 612.0), (268.0, 705.0), (356.0, 782.0)      # the strumming arm
HIP_L, HIP_R = (418.0, 885.0), (556.0, 885.0)
FOOT_L, FOOT_R = (412.0, 1058.0), (622.0, 1088.0)
PELVIS, WAIST = (488.0, 880.0), (470.0, 800.0)
STRINGS = (0.880, -0.475)                     # the way the lute's strings run (towards the pegs)
ACROSS = (0.475, 0.880)                       # and across them: the way a strum goes down

# For fishing the lute is put away (see lute_away and belly): with a last strum Lark shrinks it into
# their hands with a twist, and it is gone in a burst of sparks and notes. The far arm, whose hand
# holds the lute's neck in the picture, then joins the strumming hand on the rod, or both hang free.
HANDS_MEET = (520.0, 711.0)                   # the point of the lute between the two hands, which it shrinks towards
TWIST = -50.0                                 # how far it turns as it goes (degrees clockwise: so anticlockwise, the neck rising)
FAR_SHOULDER = (598.0, 638.0)                 # the far shoulder, under the scarf, where its upper arm turns
FAR_ELBOW, FAR_HAND = (595.0, 728.0), (683.0, 640.0)   # its forearm (fret_fore), from the elbow to the hand
FAR_UPPER = 112.0                             # how long the upper arm is, shoulder to elbow
FAR_FORE = math.dist(FAR_ELBOW, FAR_HAND)     # and the forearm, elbow to hand
FAR_REACH = (12.0, -6.0)                      # where the far hand holds the rod: just behind the near one


def lute_under_the_arm():
    """The lute where the strumming arm covers it: its face, its edge and binding, the sound hole
    and its rosette, and the strings on their way from the bridge."""
    shape = polygon([(236, 752), (241, 739), (249, 729), (262, 719), (282, 708), (304, 699), (328, 694), (352, 691),
                     (420, 700), (430, 830), (300, 840), (240, 800)])
    hidden = shape & under("strum_fore", "strum_upper")
    r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
    wood = (r >= 165) & (g >= 118) & (g <= 186) & (b >= 78) & (b <= 140) & polygon(
        [(250, 720), (430, 705), (470, 760), (430, 880), (300, 880), (240, 800)])
    data = carried_on("lute", hidden, only=wood)
    p = pa.Paint((215, 675, 440, 845))
    cream, band, dark = (206, 172, 146), (100, 63, 50), (52, 14, 5)
    # the edge of the body, from where it goes under the elbow to where it comes out by the neck
    edge = spline([(220, 790), (224, 765), (234, 746), (246, 732), (262, 719.5), (282, 708.5), (304, 700), (328, 695), (350, 693),
                   (380, 692)], closed=False, n=8)
    for offset, width, colour in ((19.5, 21.0, band), (0.0, 6.0, INK), (5.5, 5.0, cream), (9.0, 2.0, dark), (30.0, 2.0, dark)):
        p.line(beside(edge, offset), colour, width)
    gone = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(np.array(edge), axis=0).T))])
    p.line(beside(edge, 19.5 + 4.5 * np.sin(gone * 2 * math.pi / 34.0 + 1.0)), (214, 181, 158), 3.2)    # the wavy inlay
    # the carved patch below the sound hole (only its top is ever seen)
    top = spline([(322, 816), (338, 806), (356, 809), (372, 805), (392, 812), (404, 808)], closed=False, n=6)
    p.polygon(top + [(404, 840), (322, 840)], (112, 74, 56))
    p.line(top, dark, 2.5)
    # the five strings, through where the picture has them either side of the hand
    strings = []
    for at_304, at_402 in zip((790.0, 798.0, 808.0, 817.0, 826.0), (741.0, 749.0, 758.0, 766.0, 775.0)):
        slope = (at_402 - at_304) / 98.0
        strings.append([(292.0, at_304 - 12.0 * slope), (424.0, at_304 + 120.0 * slope)])
    for string in strings:                            # the dark edge each has on the wood
        p.line(string, (150, 108, 78), 4.6)
    # the rosette, from the outside in, and the hole
    cx, cy = 385.0, 771.0
    p.ellipse(cx, cy, 43.6, 43.6, (75, 40, 12))
    p.ellipse(cx, cy, 41.4, 41.4, (213, 178, 146))
    for k in range(16):
        a = math.radians(k * 22.5 + 8.0)
        p.line([(cx + 36.5 * math.cos(a), cy + 36.5 * math.sin(a)), (cx + 41.8 * math.cos(a), cy + 41.8 * math.sin(a))],
               (84, 46, 16), 3.0)
    p.ellipse(cx, cy, 37.0, 37.0, (70, 35, 6))
    p.ellipse(cx, cy, 35.2, 35.2, (219, 185, 150))
    p.ellipse(cx, cy, 31.4, 31.4, (30, 4, 2))
    p.ellipse(cx, cy, 29.6, 29.6, (55, 36, 36))
    for string in strings:
        p.line(string, (226, 198, 168), 2.8)
    return hidden, painted(data, p)


def neck_under_the_chin():
    """The trunk under the head: the neck goes on up under the chin, in the chin's shadow, with
    the dark of the hair behind it to one side."""
    hidden = polygon([(436, 500), (476, 500), (480, 566), (408, 573), (408, 566), (432, 562)]) & under("head_front")
    data = carried_on("trunk", hidden, only=polygon([(436, 560), (480, 546), (482, 598), (434, 598)]))
    p = pa.Paint((400, 495, 490, 580))
    p.polygon([(400, 495), (436, 495), (434, 580), (400, 580)], HAIR_DARK)
    p.line([(434, 572), (435, 545), (438, 498)], INK, 4.0)
    return hidden, painted(data, p)


def scarf_under_the_chin():
    """Where the chin's line and the scarf's ran together the head has the line: the scarf keeps
    a dark edge of its own there."""
    hidden = wider(own("trunk"), 4) & under("head_front") & ~polygon([(408, 500), (480, 500), (480, 580), (408, 580)])
    return hidden, flat(INK)


def face_behind_the_collar():
    """The jaw where the collar stands in front of it: skin, and the line of the jaw carried through."""
    hidden = polygon([(466, 512), (552, 512), (552, 532.5), (541, 537.5), (478, 553), (466, 556)]) & under("collar")
    data = carried_on("head_front", hidden, only=polygon([(380, 480), (560, 440), (560, 520), (480, 556), (380, 570)]))
    p = pa.Paint((460, 505, 560, 565))
    p.line([(468, 555.5), (478, 551.5), (510, 544), (541, 536), (552, 527)], (38, 5, 5), 4.4)
    return hidden, painted(data, p)


def hair_behind_the_jaw():
    """The hair that hangs behind the head, carried on under the jaw and behind the shoulders."""
    shape = polygon([(252, 462), (275, 515), (300, 538), (350, 550), (430, 554), (480, 543), (545, 512), (598, 440), (662, 440),
                     (664, 618), (252, 628)])
    hidden = shape & under("head_front", "earring_l", "earring_r", "trunk", "collar")
    return hidden, carried_on("head_back", hidden, far=(2, 4, 8, 16))


def cape_behind_the_body():
    """The cape where the body hides it: cloth down to its hem, and the gold of the hem carried on."""
    right = polygon([(540, 590), (720, 590), (720, 760), (655, 812), (606, 836), (556, 853), (540, 853)])
    left = polygon([(224, 856), (243, 806), (290, 806), (268, 866), (258, 902), (250, 902)])
    hidden = (right | left) & under(*[n for n in ORDER if n not in ("cape", "head_front", "earring_l", "earring_r", "collar")])
    cloth = polygon([(560, 640), (760, 640), (760, 810), (600, 815)]) | polygon([(200, 840), (270, 840), (270, 960), (200, 960)])
    data = carried_on("cape", hidden, only=cloth)
    p = pa.Paint((540, 800, 640, 870))
    hem = [(552, 849.5), (580, 839.5), (606, 830.5), (622, 823)]
    p.line(hem, (160, 126, 94), 11.0)
    p.line(beside(hem, -6.0), (32, 14, 8), 2.4)
    p.line(beside(hem, 6.3), (30, 5, 2), 3.2)
    return hidden, painted(data, p)


def skirt_behind_the_legs():
    """The panel that hangs behind the legs, carried on under them with its hem."""
    shape = polygon([(392, 878), (545, 878), (545, 976), (500, 960), (432, 934), (392, 919)])
    hidden = shape & under("leg_l", "leg_r", "trunk", "lute", "gem", "bell")
    data = carried_on("skirt", hidden, only=polygon([(436, 890), (480, 890), (492, 936), (436, 926)]))
    p = pa.Paint((385, 900, 550, 985))
    hem = [(392, 922.0), (432, 937.5), (460, 944.5), (500, 957.5), (545, 973.5)]
    p.line(hem, (123, 86, 66), 9.0)
    p.line(beside(hem, -5.4), (36, 27, 23), 2.2)
    p.line(beside(hem, 5.6), (28, 6, 0), 3.0)
    return hidden, painted(data, p)


def arm_inside_the_bracer():
    """The strumming arm where its bracer covers it: skin along the bracer's rim."""
    hidden = polygon([(262, 708), (290, 692), (322, 686), (352, 694), (352, 718), (318, 714), (292, 720), (274, 732)]) & under("strum_fore")
    return hidden, carried_on("strum_upper", hidden, far=(2, 4, 8, 16), only=polygon([(240, 650), (330, 640), (350, 700), (250, 740)]))


LEG_TOPS = {
    "leg_l": [(292, 922), (296, 900), (310, 882), (335, 868), (370, 858), (405, 854), (435, 858), (450, 870), (452, 888)],
    "leg_r": [(459, 856), (456, 840), (470, 826), (500, 818), (540, 815), (585, 820), (618, 835), (640, 860), (648, 895), (643, 927)],
}


def top_of_a_leg(name):
    """A leg above where the picture shows it, up into the hip: the trouser carried on, with an
    outline round the top, so that a leg swung out from under the lute still has an edge."""
    top = LEG_TOPS[name]
    shape = polygon(top + [(top[-1][0], top[-1][1] + 60), (top[0][0] + 30, top[0][1] + 60)])
    data = carried_on(name, shape & above(name))
    p = pa.Paint((min(x for x, _ in top) - 12, min(y for _, y in top) - 12, max(x for x, _ in top) + 12, max(y for _, y in top) + 70))
    p.line(spline(top, closed=False, n=8), INK, 5.0)
    return shape, painted(data, p)


def seat_of_the_trousers():
    """The seat of the trousers, which the picture never shows: drawn only when Lark sits, between
    the legs and under the lute, in the trousers' own colours and with their outline."""
    edge = spline([(352, 900), (372, 876), (430, 862), (560, 860), (622, 874), (646, 904), (640, 944), (600, 968), (500, 974),
                   (404, 972), (360, 946)], n=8)
    shape = polygon(edge)
    data = carried_on(own("leg_l") | own("leg_r"), shape, only=polygon([(290, 900), (650, 900), (650, 990), (290, 990)]))
    p = pa.Paint((340, 850, 660, 985))
    p.line(edge, INK, 5.0, closed=True)
    data = painted(data, p)
    data[..., 3] = 1.0
    return pa.Part.cut(pa.as_image(data), wider(shape, 2).astype(np.float32), name="seat")


def strip(points, width):
    """A band `width` wide along a line, as a polygon."""
    return beside(points, width / 2.0) + beside(points, -width / 2.0)[::-1]


# The body under the lute: the near side from the armpit to the hip, round the top of the
# trousers, and up the far side of the black top (where the far arm hung). And the sash round
# the waist, which comes out from under the lute where the picture shows it, with its rope.
TORSO = [(357, 636), (353, 690), (349, 740), (346, 786), (344, 838), (330, 858), (312, 876), (298, 896), (330, 902),
         (400, 896), (470, 902), (500, 860), (505, 800), (560, 762), (568, 700), (566, 640), (520, 630), (440, 632)]
NEAR_SIDE = [(357, 632), (353, 690), (349, 740), (346, 786), (344, 838), (330, 858), (312, 876), (298, 898)]
FAR_SIDE = [(566, 636), (568, 700), (562, 762)]
SASH_TOP = [(346, 786), (380, 782), (420, 776), (460, 770), (500, 764)]
SASH_BOTTOM = [(344, 838), (380, 834), (420, 828), (460, 822), (500, 816)]
ROPE = [(346, 800), (380, 796), (420, 790), (460, 784), (500, 777)]


def belly():
    """The body where the lute covers it, for when the lute is put away: the black top
    down to the waist, closing its V under the chest; the sash round the waist, with its folds and
    its rope (pale, twisted with a blue thread); the top of the trousers below it; and the
    outlines of the near side and of the far side of the top."""
    shape = polygon(TORSO) & ~own("trunk")
    dark = RGB.max(axis=2) < 80
    data = carried_on("trunk", shape, only=dark & (polygon([(360, 640), (440, 640), (440, 696), (360, 696)])
                                                   | polygon([(495, 712), (556, 712), (556, 760), (495, 760)])))
    sash = polygon(SASH_TOP + SASH_BOTTOM[::-1])
    r, g = RGB[..., 0], RGB[..., 1]
    cloth = (r - g > 25) & (r > 70) & polygon([(495, 750), (562, 750), (562, 832), (495, 832)])
    data[sash] = carried_on(cloth, sash, far=(2, 4, 8, 16, 32, 64))[sash]
    trousers = polygon([(290, 836), (500, 812), (500, 910), (290, 910)]) & ~sash
    data[trousers] = carried_on(own("leg_l") | own("leg_r"), trousers,
                                only=polygon([(300, 880), (470, 880), (470, 960), (300, 960)]))[trousers]
    p = pa.Paint((290, 600, 600, 915))
    for line in ([(447, 690), (458, 708), (470, 722)], [(497, 690), (484, 708), (472, 722)]):     # the V's gold trim
        p.line(line, (168, 136, 100), 3.2)
    p.polygon(strip([(350, 791), (420, 782), (498, 770)], 7.0), (140, 92, 84), alpha=0.55)     # the light along the sash
    for fold in ([(352, 826), (392, 816), (440, 812), (470, 806)], [(380, 806), (420, 800), (452, 796)],
                 [(452, 830), (476, 818), (498, 812)]):
        p.line(fold, (74, 36, 38), 2.6)
    p.line(SASH_TOP, INK, 4.4)
    p.line(SASH_BOTTOM, INK, 4.4)
    p.line(ROPE, INK, 16.0)
    p.line(ROPE, (168, 158, 158), 11.0)
    twist = spline(ROPE, closed=False, n=8)
    for k in range(0, len(twist) - 2, 3):
        (x0, y0), (x1, y1) = twist[k], twist[min(k + 3, len(twist) - 1)]
        d = 3.0 if (k // 3) % 2 == 0 else -3.0
        p.line([(x0, y0 - d), (x1, y1 + d)], (62, 90, 112), 1.8)
    p.line(NEAR_SIDE, INK, 5.0)
    p.line(FAR_SIDE, INK, 5.0)
    return shape | sash, painted(data, p)


def trimmed(piece, points):
    """A part with what lies inside a polygon (in the picture) taken away, its edge soft."""
    x0, y0 = int(piece.origin[0]), int(piece.origin[1])
    data = pa.as_array(piece.image)
    h, w = data.shape[:2]
    data[..., 3] *= 1.0 - pa.mask_polygon((W, H), points)[y0:y0 + h, x0:x0 + w]
    return piece.with_image(pa.as_image(data))


def bare_trunk():
    """The trunk for when the lute is put away: the belly painted in, and no shadow of the
    strumming arm (which is raised to the rod, or hangs free). Its near side is cut clean along
    its outline: the picture's sliver of the top between the arm and the lute (with a speck of
    their lines) is painted over as the top, the outline drawn on over it, and nothing is left
    beyond it, where scraps would be specks beside the body."""
    covered = wider(own("trunk"), 25) & under("bell", "gem", "sash_end", "silver_bell")
    trunk = part("trunk", hidden=[(covered, carried_on("trunk", covered, far=(2, 4, 8, 16))), belly(),
                                  scarf_under_the_chin(), neck_under_the_chin()])
    trunk = trimmed(trunk, [(352.0, 612.0)] + beside(NEAR_SIDE, 2.4) + [(180.0, 910.0), (180.0, 612.0)])
    sliver = polygon([(344, 670), (380, 670), (380, 710), (344, 710)]) & own("trunk")
    dark = RGB.max(axis=2) < 80
    top = carried_on("trunk", sliver, only=dark & polygon([(360, 640), (440, 640), (440, 696), (360, 696)]))
    side = NEAR_SIDE[:3]
    p = pa.Paint((330, 620, 380, 750))
    p.line(side, INK, 5.0)
    over = sliver | polygon(strip(side, 5.6))
    return trimmed(trunk.over(pa.Part.cut(pa.as_image(painted(top, p)), over.astype(np.float32))),
                   beside(side, 2.4) + [(300.0, 750.0), (300.0, 620.0)])


# The cape's front edge on the far side, where it turns back: the dark line inside its gold band,
# from under the far shoulder down to below the far hand, where the picture shows it.
CAPE_EDGE = [(586, 562), (604, 590), (622, 620), (647, 660), (675, 704), (696, 738)]


def bare_cape():
    """The cape's far end for when the lute is put away: where the lute's neck and the far arm
    covered it, cloth up to its front edge, and the edge carried on up under the shoulder as the
    picture shows it below the far hand: a dark line, the gold band, the paler fold outside it
    and its outline. Beyond that there is no cape."""
    hidden, colours = cape_behind_the_body()
    beyond = polygon(beside(CAPE_EDGE, -24.0) + [(780, 780), (780, 560), (600, 560)])
    p = pa.Paint((580, 560, 740, 760))
    p.line(CAPE_EDGE, (34, 20, 18), 3.0)
    p.line(beside(CAPE_EDGE, -3.6), (160, 123, 90), 6.0)
    p.line(beside(CAPE_EDGE, -7.6), (62, 70, 58), 1.6)
    p.line(beside(CAPE_EDGE, -15.0), (68, 115, 109), 12.0)
    p.line(beside(CAPE_EDGE, -22.4), (30, 30, 32), 3.6)
    bands = wider(polygon(strip(beside(CAPE_EDGE, -12.0), 26.0)), 1) & under(*[n for n in ORDER if n != "cape"])
    cape = part("cape", hidden=[((hidden & ~beyond) | bands, painted(colours, p))])
    middle = int(400 - cape.origin[0])
    return pa.Part(cape.image.crop((middle, 0, cape.image.width, cape.image.height)), (400.0, cape.origin[1]),
                   (640.0, 640.0), "cape_r")


# The cape's near edge, from under the strumming arm down to where the picture shows its corner
CAPE_NEAR_EDGE = [(340, 630), (324, 670), (302, 716), (278, 762), (254, 804), (234, 838), (222, 860)]


def bare_cape_near():
    """The cape's near end for when the lute is put away. The picture shows only its corner,
    below the lute's bowl: where the bowl and the strumming arm covered it, cloth from that
    corner up behind the near side of the body to under the arm, with an outline along its edge
    and a pale trim inside it like the corner's."""
    inner = beside(CAPE_NEAR_EDGE, -2.0)              # (the outline is drawn just inside the edge)
    cloth = polygon(CAPE_NEAR_EDGE + [(212, 884), (262, 934), (330, 934), (400, 900), (400, 600), (352, 600)])
    hidden = cloth & under(*[n for n in ORDER if n != "cape"])
    r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
    teal = (g > r + 15) & (b > r) & polygon([(200, 850), (300, 850), (300, 1000), (200, 1000)])
    colours = carried_on("cape", hidden, far=(2, 4, 8, 16, 32, 64), only=teal)
    p = pa.Paint((200, 600, 360, 880))
    p.line(beside(CAPE_NEAR_EDGE, -6.0), (128, 150, 140), 2.6, alpha=0.8)
    p.line(inner, INK, 4.0)
    cape = part("cape", hidden=[(hidden, painted(colours, p))])
    middle = int(400 - cape.origin[0])
    return pa.Part(cape.image.crop((0, 0, middle, cape.image.height)), cape.origin, (245.0, 850.0), "cape_l")


def rounded(piece, a, b, back, r):
    """A limb that the picture shows cut off square at its end b (where something covered it),
    rounded off instead: `piece` as far as `back` short of b, along the bone from a to b, and
    there a round end of radius r, outlined, in the colour of the skin just short of it."""
    length = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    cx, cy = b[0] - back * dx, b[1] - back * dy
    end = [(cx + r * (dx * math.cos(t) + dy * math.sin(t)), cy + r * (dy * math.cos(t) - dx * math.sin(t)))
           for t in np.linspace(-math.pi / 2, math.pi / 2, 15)]
    keep = pa.Paint(piece.box)
    keep.polygon([(end[0][0] - 300 * dx - 300 * dy, end[0][1] - 300 * dy + 300 * dx)] + end
                 + [(end[-1][0] - 300 * dx + 300 * dy, end[-1][1] - 300 * dy - 300 * dx)], (0, 0, 0))
    data = pa.as_array(piece.image)
    ys, xs = np.mgrid[0:data.shape[0], 0:data.shape[1]]
    x, y = xs + piece.origin[0] + 0.5 - cx, ys + piece.origin[1] + 0.5 - cy
    along, across = x * dx + y * dy, np.abs(y * dx - x * dy)
    near = ((along > -4.0) & (along < 0.0) & (across < 0.8 * r) & (data[..., 3] > 0.9)
            & (data[..., 0] > data[..., 1] + 0.08) & (data[..., 0] > data[..., 2] + 0.08))   # (skin: not its outline nor a bracer)
    colour = tuple(int(v) for v in np.rint(data[..., :3][near].mean(axis=0) * 255))
    image = piece.image.copy()
    image.putalpha(ImageChops.multiply(image.getchannel("A"), keep.part().image.getchannel("A")))
    cap = pa.Paint(piece.box)
    cap.polygon(end, colour)
    cap.line(end, INK, 4.5)
    return piece.with_image(image).over(cap)


def far_upper_arm(upper):
    """The far upper arm, for when the lute is put away. The picture never shows it, so it is
    the strumming arm's upper arm (`upper`), armband and all, a little darker as it is further
    away (and drawn mirrored: see lute_away), with a round elbow."""
    return rounded(upper.tinted((0.86, 0.86, 0.86)), SHOULDER, ELBOW, 12.0, 27.0)


def far_forearm(forearm):
    """The far forearm, off the lute's neck: as the picture has it (`forearm`), without the scraps
    of the cape at its edge, and with a round elbow where the cape cut it off. (The top of its
    glove, where the fingers round the lute's neck were, is hidden behind the strumming hand on
    the rod. Hanging free, the hand gets its fingers back: see far_hand.)"""
    data = pa.as_array(forearm.image)
    r, g, b = data[..., 0], data[..., 1], data[..., 2]
    data[..., 3] *= ~((g > r + 0.03) & (b > r + 0.03))                # (skin, glove, bracer and lines are all redder)
    return rounded(forearm.with_image(pa.as_image(data)), FAR_HAND, FAR_ELBOW, 14.0, 33.0)


# The far hand's fingers lie over the lute's neck in the picture, so they were cut with the lute: a
# rough shape round them. And the edge of the far glove where the neck ran under it, whose line
# went with the lute too.
FAR_FINGERS = [(641, 650), (641, 628), (647, 607), (659, 596), (677, 588), (697, 585), (713, 591), (721, 606), (720, 623),
               (716, 634), (700, 640), (684, 646), (668, 652), (660, 656)]
GLOVE_EDGE = [(657.5, 639.0), (655.5, 650.0), (653.5, 660.0), (651.5, 670.0)]


def far_fingers():
    """The far hand's fingers, taken back from the lute: the patches of skin inside FAR_FINGERS
    that the neck round them does not reach (flooded in from the edge of the shape, with the dark
    lines as walls), their outline, and the ends of the lines between them that run on into the
    glove."""
    shape, lute = polygon(FAR_FINGERS), own("lute")
    dark = RGB[..., 1] <= 40
    rim = shape & ~(pa.shrink(shape.astype(np.float32), 1) > 0.5)
    ys, xs = np.nonzero(rim & lute & ~dark)
    neck = pa.flood(shape & lute & ~dark, list(zip(xs.tolist(), ys.tolist())))
    patches, which = joined(shape & lute & ~dark & ~neck)
    skin = np.isin(which, [n for count, n in patches if count >= 60])  # (not the specks of the neck shut in by its lines)
    fingers = wider(skin, 3) & shape & lute & ~neck
    fingers &= wider(pa.shrink(fingers.astype(np.float32), 1) > 0.5)   # (without the specks of the neck along the edge)
    fingers |= shape & lute & dark & wider(own("fret_fore"), 2) & wider(skin, 7)
    data = DATA.copy()
    data[..., 3] = 1.0
    return pa.Part.cut(pa.as_image(data), fingers.astype(np.float32), name="far_fingers")


def together(*pieces):
    """Parts laid one on another, the first at the back, in a box that holds them all."""
    x0, y0 = min(p.box[0] for p in pieces), min(p.box[1] for p in pieces)
    x1, y1 = max(p.box[2] for p in pieces), max(p.box[3] for p in pieces)
    out = pa.Part(Image.new("RGBA", (int(math.ceil(x1 - x0)), int(math.ceil(y1 - y0)))), (x0, y0), pieces[0].pivot, pieces[0].name)
    for piece in pieces:
        out = out.over(piece)
    return out


def far_hand(forearm):
    """The far forearm for when the arm hangs free (`forearm`, from far_forearm), with its hand
    whole: the fingers taken back from the lute, and the glove's edge along the neck outlined,
    as nothing covers it now. What the forearm carried on beyond that edge, under the neck, goes."""
    edge = beside(GLOVE_EDGE, 1.0)
    forearm = trimmed(forearm, edge + [(x - 24.0, y) for x, y in edge[::-1]])
    p = pa.Paint((640, 630, 670, 680))
    p.line(GLOVE_EDGE, INK, 4.0)
    return together(forearm, far_fingers(), p.part())


def bare_hand(hand):
    """The strumming hand for when the lute is put away: as the picture has it (`hand`), but
    without the bits of the strings between and beyond its fingertips (pale, and a stub with a
    dark edge), which would show above the fist on the rod."""
    data = pa.as_array(hand.image)
    fingers = np.arange(data.shape[1])[None, :] + hand.origin[0] > 370.0
    rgb = data[..., :3]
    data[..., 3] *= ~(fingers & (rgb.min(axis=2) > 0.41) & (rgb.max(axis=2) - rgb.min(axis=2) < 0.16))
    hand = hand.with_image(pa.as_image(data))
    return trimmed(trimmed(hand, [(391.5, 743.5), (430.0, 743.5), (430.0, 758.5), (391.5, 758.5)]),
                   [(389.5, 769.5), (430.0, 769.5), (430.0, 782.5), (389.5, 782.5)])


def cut_parts():
    """Every part of the puppet, by name."""
    p = {}
    cape = part("cape", hidden=[cape_behind_the_body()])
    middle = int(400 - cape.origin[0])                # its two ends hang apart: a part each
    p["cape_l"] = pa.Part(cape.image.crop((0, 0, middle, cape.image.height)), cape.origin, (245.0, 850.0), "cape_l")
    p["cape_r"] = pa.Part(cape.image.crop((middle, 0, cape.image.width, cape.image.height)), (400.0, cape.origin[1]),
                          (640.0, 640.0), "cape_r")
    p["head_back"] = part("head_back", NECK, [hair_behind_the_jaw()])
    p["skirt"] = part("skirt", hidden=[skirt_behind_the_legs()])
    p["seat"] = seat_of_the_trousers()
    p["leg_l"] = part("leg_l", HIP_L, [top_of_a_leg("leg_l")])
    p["leg_r"] = part("leg_r", HIP_R, [top_of_a_leg("leg_r")])
    covered = wider(own("trunk"), 25) & under("lute", "fret_fore", "strum_upper", "strum_fore", "bell", "gem", "sash_end", "silver_bell")
    in_shadow = wider(own("trunk"), 25) & under("strum_upper")      # under the arm the top is in the arm's shadow
    p["trunk"] = part("trunk", hidden=[(covered, carried_on("trunk", covered, far=(2, 4, 8, 16))), (in_shadow, flat(INK)),
                                       scarf_under_the_chin(), neck_under_the_chin()])
    p["sash_end"] = part("sash_end", (600.0, 852.0))
    p["silver_bell"] = part("silver_bell", (655.0, 948.0))
    p["gem"] = part("gem", (527.0, 843.0))
    p["bell"] = part("bell", (562.0, 843.0))
    p["fret_fore"] = part("fret_fore", (600.0, 720.0))
    p["lute"] = part("lute", (390.0, 790.0), [lute_under_the_arm()])
    p["strum_upper"] = part("strum_upper", SHOULDER, [arm_inside_the_bracer()])
    p["strum_fore"] = part("strum_fore", ELBOW)
    p["earring_l"] = part("earring_l", (277.0, 529.0))
    p["head_front"] = part("head_front", NECK, [face_behind_the_collar()])
    p["earring_r"] = part("earring_r", (611.0, 453.0))
    p["collar"] = part("collar")
    return p


P = cut_parts()
_bare = {}


def bare_parts():
    """The parts for when the lute is put away, made the first time they are wanted (see belly).
    Under the lute in its place they are the picture, so they stand in from the moment it moves."""
    if not _bare:
        _bare.update(trunk=bare_trunk(), cape_r=bare_cape(), cape_l=bare_cape_near(), hand=bare_hand(P["strum_fore"]),
                     far_upper=far_upper_arm(P["strum_upper"]), far_fore=far_forearm(P["fret_fore"]))
        _bare["far_hand"] = far_hand(_bare["far_fore"])
    return _bare


_blends = {}


def blended(one, other, u):
    """Part `one` turned into part `other` as u goes from 0 to 1: each pixel's colour and how
    solid it is go from the one's to the other's. For what the picture shows a little
    differently from how it is drawn with the lute away: the far forearm, whose round elbow comes
    in as it leaves the lute's neck, the trunk, whose scraps beside the near side go, and the
    strumming hand, whose bits of string go."""
    u = round(clamp(u), 2)
    if u <= 0.0 or u >= 1.0:
        return other if u >= 1.0 else one
    key = (one.name, id(one), id(other), u)
    if key not in _blends:
        x0, y0 = min(one.box[0], other.box[0]), min(one.box[1], other.box[1])
        x1, y1 = max(one.box[2], other.box[2]), max(one.box[3], other.box[3])
        size = (int(x1 - x0), int(y1 - y0))
        a, b = Image.new("RGBA", size), Image.new("RGBA", size)
        a.paste(one.image, (int(one.origin[0] - x0), int(one.origin[1] - y0)))
        b.paste(other.image, (int(other.origin[0] - x0), int(other.origin[1] - y0)))
        a, b = pa.as_array(a), pa.as_array(b)
        solid = a[..., 3:] * (1.0 - u) + b[..., 3:] * u
        colour = (a[..., :3] * a[..., 3:] * (1.0 - u) + b[..., :3] * b[..., 3:] * u) / np.maximum(solid, 1e-6)
        _blends[key] = pa.Part(pa.as_image(np.concatenate([colour, solid], axis=2)), (x0, y0), one.pivot, one.name)
    return _blends[key]


# ---------------------------------------------------------------- other faces
# At rest the face is the picture's. For a blink, a song or a nap, the eyes or the mouth are
# covered with the skin beside them and new ones painted, with lines like the picture's.

EYE_R = dict(
    cover=[(424, 416), (430, 398), (446, 382), (470, 366), (500, 358), (532, 356), (556, 362), (560, 372), (552, 392), (543, 410),
           (532, 424), (518, 432), (480, 438), (446, 436), (432, 428)],
    half_cover=[(424, 416), (430, 398), (446, 382), (470, 366), (500, 358), (532, 356), (556, 362), (560, 372), (558, 378),
                (545, 386), (520, 393), (490, 401), (460, 408), (432, 413)],
    half=[(432, 411), (460, 406), (490, 399), (520, 391), (545, 384), (556, 376)],
    closed=[(434, 418), (455, 430), (480, 435), (505, 432), (528, 423), (545, 406), (554, 389)],
    happy=[(434, 422), (458, 404), (488, 393), (518, 390), (543, 397), (556, 410)],
    squeezed=[(548, 376), (500, 392), (448, 409), (498, 418), (544, 428)],
    width=10.0)
EYE_L = dict(
    cover=[(251, 436), (252, 420), (262, 410), (282, 404), (305, 403), (325, 406), (342, 416), (350, 430), (350, 448), (345, 462),
           (330, 472), (305, 476), (282, 471), (266, 458), (256, 446)],
    half_cover=[(251, 436), (252, 420), (262, 410), (282, 404), (305, 403), (325, 406), (342, 416), (350, 430), (350, 440),
                (325, 434), (300, 430), (275, 430), (253, 436)],
    half=[(253, 434), (275, 429), (300, 428), (325, 432), (348, 439)],
    closed=[(255, 440), (268, 456), (286, 467), (306, 471), (326, 467), (342, 455), (349, 441)],
    happy=[(255, 449), (270, 433), (290, 425), (310, 425), (330, 433), (348, 447)],
    squeezed=[(266, 421), (306, 433), (342, 444), (306, 454), (270, 465)],
    width=8.5)
MOUTH_COVER = [(356, 514), (372, 507), (400, 498), (440, 486), (462, 477), (480, 478), (480, 492), (470, 508), (452, 524),
               (428, 536), (400, 538), (378, 532), (362, 524)]
MOUTH_AT, MOUTH_TURN = (420.0, 511.0), -18.0

_skin = []
_faces = {}


def skin_over(points):
    """The face's skin carried over a shape (an eye, the mouth), as a part to lay over the head."""
    if not _skin:
        r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
        plain = (r >= 115) & (r <= 175) & (g >= 70) & (g <= 125) & (b >= 55) & (b <= 105) & (r - g >= 30) & (g - b <= 30)
        face = polygon([(250, 330), (560, 300), (600, 440), (560, 500), (430, 566), (300, 548), (262, 490), (250, 420)])
        features = polygon(EYE_L["cover"]) | polygon(EYE_R["cover"]) | polygon(MOUTH_COVER)
        _skin.append(plain & face & ~wider(LINES, 2) & ~wider(features, 3))
    shape = polygon(points)
    colours = carried_on("head_front", shape, only=_skin[0])
    return pa.Part.cut(pa.as_image(colours), pa.feather(pa.grow(shape.astype(np.float32), 1), 2.0))


def brush(paint, points, width, colour=LASH, taper=0.3):
    """A line of the picture's kind: thick in the middle, drawn to a point at each end."""
    paint.polygon(ribbon(spline(points, closed=False, n=8), width, width, taper=taper), colour)


def eyes_paint(kind):
    """The lids over both eyes: `half` way down, `closed`, `happy` (closed in an arch), or
    `squeezed` (screwed shut, > <, with the effort of reeling in)."""
    layers = [skin_over(eye["half_cover" if kind == "half" else "cover"]) for eye in (EYE_L, EYE_R)]
    p = pa.Paint((240, 345, 570, 485))
    for eye in (EYE_L, EYE_R):
        brush(p, eye[kind], eye["width"])
    if kind == "closed":                              # two lashes at the outer end of the nearer eye
        a, b = np.array(EYE_R[kind][-1], float), np.array(EYE_R[kind][-2], float)
        way = (a - b) / np.linalg.norm(a - b)
        for turn_by, far in ((40.0, 9.0), (75.0, 7.0)):
            d = np.array(turned([tuple(way * far)], turn_by)[0])
            brush(p, [tuple(a + way * 2.0 - d * 0.1), tuple(a + way * 2.0 + d * 0.5), tuple(a + way * 2.0 + d)], 3.0, taper=0.6)
    return layers + [p]


def mouth_paint(kind):
    """Another mouth, over the picture's grin: `smile` (shut), `o`, `sing` or `shout` (open)."""
    layers = [skin_over(MOUTH_COVER)]
    box = (350, 465, 495, 550)
    p = pa.Paint(box)
    cx, cy = MOUTH_AT
    if kind == "smile":
        brush(p, [(366, 517), (385, 523), (410, 524), (435, 516), (455, 502), (467, 487)], 5.0, INK, taper=0.25)
        p.ellipse(468, 485, 4.2, 3.6, INK)
        return layers + [p]
    rx, ry = {"o": (9.5, 10.5), "sing": (19.0, 13.5), "shout": (25.0, 19.0)}[kind]
    p.ellipse(cx, cy, rx + 2.6, ry + 2.6, INK, turn_by=MOUTH_TURN)
    p.ellipse(cx, cy, rx, ry, MOUTH_DARK, turn_by=MOUTH_TURN)
    layers.append(p)
    if kind != "o":
        # the tongue low in the mouth and the teeth along the top, both kept inside the mouth
        inside = pa.Paint(box).ellipse(cx, cy, rx, ry, (0, 0, 0), turn_by=MOUTH_TURN)
        q = pa.Paint(box)
        tx, ty = turned([(cx, cy + ry * 0.62)], MOUTH_TURN, (cx, cy))[0]
        q.ellipse(tx, ty, rx * 0.62, ry * 0.5, TONGUE, turn_by=MOUTH_TURN)
        q.polygon(turned([(cx - rx - 2, cy - ry - 2), (cx + rx + 2, cy - ry - 2), (cx + rx + 2, cy - ry * 0.5), (cx - rx - 2, cy - ry * 0.5)],
                         MOUTH_TURN, (cx, cy)), TEETH)
        q.image.putalpha(ImageChops.multiply(q.image.getchannel("A"), inside.image.getchannel("A")))
        layers.append(q)
    return layers


def head_with(eyes="open", mouth="grin"):
    """The head with a face: the picture's own (open eyes, the grin) or others painted over it."""
    key = (eyes, mouth)
    if key not in _faces:
        head = P["head_front"]
        for layer in (eyes_paint(eyes) if eyes != "open" else []) + (mouth_paint(mouth) if mouth != "grin" else []):
            head = head.over(layer)
        _faces[key] = head
    return _faces[key]


# ---------------------------------------------------------------- the rig, and drawing a pose

DEFAULT = dict(
    x=0.0, y=0.0,                      # the whole of Lark moved (units of the picture; up is less)
    lean=0.0, squash=0.0,              # tipped (degrees, clockwise) and squashed (0.1: a tenth shorter) about the feet
    hips=(0.0, 0.0),                   # the body moved over the feet, which stay where they are
    sway=0.0, breath=0.0,              # the body tipped about the hips; the chest swollen (0.01: one part in a hundred)
    head=0.0, nod=(0.0, 0.0),          # the head tipped about the neck, and moved
    eyes="open", mouth="grin",         # open, half, closed, happy, squeezed; grin, smile, o, sing, shout
    strum=0.0, slide=0.0,              # the strumming hand: across the strings (down is more), and along them
    away=0.0,                          # the lute: 0 in the hands, 1 put away (out of sight); see lute_away
    grip=None,                         # with the lute away, both hands on a fishing rod, here in the scene,
    swing=0.0,                         # or with no grip, the arms hanging free, swung forwards (degrees)
    foot_l=(0.0, 0.0), foot_r=(0.0, 0.0),   # each foot moved from where it stands
    sit=0.0,                           # 0 standing, 1 sat on the floor with the legs out to the sides
    # what hangs, bent or swung by this much: set by the springs (see prepare), and a clip can add its own
    locs_l=(0.0, 0.0), locs_r=(0.0, 0.0), top=0.0, cape_l=(0.0, 0.0), cape_r=(0.0, 0.0), tassels=0.0,
    ear_l=0.0, ear_r=0.0, bell=0.0, sash=(0.0, 0.0),
    fx=())                             # notes and sparks: see effects()

SEAT = 88.0                                               # how far the hips come down to sit
SIT_L, SIT_R = (326.0, 1018.0), (704.0, 1020.0)          # and where the feet go then (the legs lie on the floor)
SAME = np.eye(3)


def tidy(m):
    """A matrix that all but leaves things where they are is made to do exactly that, so that at
    rest the parts are put down pixel for pixel."""
    return SAME if np.abs(m - SAME).max() < 1e-9 else m


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def spin(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def limb(root, tip, root_to, tip_to):
    """The matrix for a leg in one piece: it takes `root` to `root_to` and `tip` to `tip_to`,
    turning the leg and making it longer or shorter along its length (and a little fatter as it
    shortens, as baggy trousers are when a knee bends inside them)."""
    a0 = math.atan2(tip[1] - root[1], tip[0] - root[0])
    a1 = math.atan2(tip_to[1] - root_to[1], tip_to[0] - root_to[0])
    longer = math.dist(root_to, tip_to) / math.dist(root, tip)
    fatter = clamp(longer ** -0.5, 0.8, 1.25)
    return pa.move(*root_to) @ spin(a1) @ np.diag([longer, fatter, 1.0]) @ spin(-a0) @ pa.move(-root[0], -root[1])


def two_bones(shoulder, elbow, hand, hand_to):
    """An arm of two bones, shoulder to elbow to hand: the angle (degrees) the upper one turns about
    the shoulder and the lower one turns in all for the hand to be at `hand_to`, and where the
    elbow goes. The elbow keeps the side it bends to."""
    a, b = math.dist(shoulder, elbow), math.dist(elbow, hand)
    d = clamp(math.dist(shoulder, hand_to), abs(a - b) + 1.0, a + b - 1.0)
    side = 1.0 if (elbow[0] - shoulder[0]) * (hand[1] - shoulder[1]) - (elbow[1] - shoulder[1]) * (hand[0] - shoulder[0]) > 0 else -1.0
    inner = math.acos(clamp((a * a + d * d - b * b) / (2 * a * d), -1.0, 1.0))
    upper = math.atan2(hand_to[1] - shoulder[1], hand_to[0] - shoulder[0]) - side * inner
    elbow_to = (shoulder[0] + a * math.cos(upper), shoulder[1] + a * math.sin(upper))
    upper_was = math.atan2(elbow[1] - shoulder[1], elbow[0] - shoulder[0])
    lower_was = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
    lower = math.atan2(hand_to[1] - elbow_to[1], hand_to[0] - elbow_to[0])
    return math.degrees(upper - upper_was), math.degrees(lower - lower_was), elbow_to


def laid(a, b, a_to, b_to, mirrored=False, across=None):
    """The matrix that lays the bone from a to b along the one from a_to to b_to: turned and
    scaled (both ways alike, so the part keeps its shape, unless `across` says how much it is
    scaled across the bone), and if `mirrored`, flipped over."""
    k = math.dist(a_to, b_to) / math.dist(a, b)
    w = k if across is None else across
    return (pa.move(*a_to) @ spin(math.atan2(b_to[1] - a_to[1], b_to[0] - a_to[0])) @ pa.scale(k, -w if mirrored else w)
            @ spin(-math.atan2(b[1] - a[1], b[0] - a[0])) @ pa.move(-a[0], -a[1]))


def far_elbow_for(hand):
    """Where the far elbow goes for the far hand to be at `hand` (in the picture), the elbow out
    ahead of it, as when both hands hold the rod."""
    d = clamp(math.dist(FAR_SHOULDER, hand), abs(FAR_UPPER - FAR_FORE) + 1.0, FAR_UPPER + FAR_FORE - 1.0)
    ux, uy = (hand[0] - FAR_SHOULDER[0]) / d, (hand[1] - FAR_SHOULDER[1]) / d
    on = (FAR_UPPER * FAR_UPPER - FAR_FORE * FAR_FORE + d * d) / (2.0 * d)
    out = math.sqrt(max(FAR_UPPER * FAR_UPPER - on * on, 0.0))
    return (FAR_SHOULDER[0] + ux * on + uy * out, FAR_SHOULDER[1] + uy * on - ux * out)


def lute_away(chest, pose, strings):
    """Where the hands go when the lute is being put away or is away, and the matrices of what
    moves with them (in the scene). `away` runs from 0 (the lute in the hands, as in the picture)
    to 1 (out of sight). On the way the lute shrinks into the hands with a twist, towards where
    they are to hold the rod (`grip`), and the hands go with it, the strumming hand on its strings
    (at `strings`, where the strum puts it) and the far hand on its neck. The far forearm turns
    from the neck to the rod, its elbow coming out ahead, and the far upper arm (the strumming
    arm's, mirrored: see far_upper_arm) follows the elbow from behind the body. With the lute away
    and no grip, the hands hang free, swung forwards by `swing` degrees (the far one backwards).
    Returns where the strumming hand goes (in the picture, before the chest moves it) and the
    matrices."""
    a = pose["away"]
    across = FAR_UPPER / math.dist(SHOULDER, ELBOW)  # the far upper arm, as long as it is, a little thinner
    if pose["grip"] is None:                         # nothing in the hands: they hang at the sides
        near, far = math.radians(4.0 + pose["swing"]), math.radians(-4.0 - pose["swing"])
        elbow = (FAR_SHOULDER[0] + FAR_UPPER * math.sin(far), FAR_SHOULDER[1] + FAR_UPPER * math.cos(far))
        hand = (elbow[0] + FAR_FORE * math.sin(far + 0.3), elbow[1] + FAR_FORE * math.cos(far + 0.3))
        return ((SHOULDER[0] + 216.0 * math.sin(near), SHOULDER[1] + 216.0 * math.cos(near)),
                {"far_upper": chest @ laid(SHOULDER, ELBOW, FAR_SHOULDER, elbow, mirrored=True, across=across),
                 "far_fore": chest @ laid(FAR_ELBOW, FAR_HAND, elbow, hand)})
    back = np.linalg.inv(chest)
    near_to = pa.apply(back, pose["grip"])
    far_to = pa.apply(back, (pose["grip"][0] + FAR_REACH[0], pose["grip"][1] + FAR_REACH[1]))
    mid = ((near_to[0] + far_to[0]) / 2.0, (near_to[1] + far_to[1]) / 2.0)
    lute = (pa.move(lerp(HANDS_MEET[0], mid[0], a), lerp(HANDS_MEET[1], mid[1], a)) @ pa.turn(TWIST * a)
            @ pa.scale(1.0 - a) @ pa.move(-HANDS_MEET[0], -HANDS_MEET[1]))

    def on_the_lute(point, to):                      # a hand on the lute, which ends at `to` as the lute goes
        x, y = pa.apply(lute, point)
        return (x + a * (to[0] - mid[0]), y + a * (to[1] - mid[1]))
    hand = on_the_lute(FAR_HAND, far_to)
    # the far forearm turns (anticlockwise, through upright) from the lute's neck to the rod
    start = math.atan2(FAR_HAND[1] - FAR_ELBOW[1], FAR_HAND[0] - FAR_ELBOW[0])
    elbow_to = far_elbow_for(far_to)
    end = math.atan2(far_to[1] - elbow_to[1], far_to[0] - elbow_to[0])
    end -= TAU if end > start else 0.0
    way = lerp(start, end, a)
    elbow = (hand[0] - FAR_FORE * math.cos(way), hand[1] - FAR_FORE * math.sin(way))
    return on_the_lute(strings, near_to), {
        "lute": chest @ lute,
        "far_upper": chest @ laid(SHOULDER, ELBOW, FAR_SHOULDER, elbow, mirrored=True, across=across),
        "far_fore": tidy(chest @ laid(FAR_ELBOW, FAR_HAND, elbow, hand))}


def bodies(pose):
    """The matrices of the rig for a pose: the floor, the chest (which carries the lute, the cape
    and the arm on its neck), the head, each leg and the two halves of the strumming arm (and,
    with the lute put away, what lute_away moves)."""
    m = {}
    sq, sit = pose["squash"], pose["sit"]
    floor = pa.move(pose["x"], pose["y"]) @ pa.scale(1.0 / math.sqrt(1.0 - sq), 1.0 - sq, FEET)
    root = floor @ pa.turn(pose["lean"], FEET)
    hx, hy = pose["hips"]
    chest = root @ pa.move(hx, hy + SEAT * sit) @ pa.turn(pose["sway"], PELVIS) @ pa.scale(1.0 + pose["breath"], 1.0 + pose["breath"], WAIST)
    m["chest"] = tidy(chest)
    m["head"] = tidy(chest @ pa.move(*pose["nod"]) @ pa.turn(pose["head"], NECK))
    for side, hip, foot, seat in (("l", HIP_L, FOOT_L, SIT_L), ("r", HIP_R, FOOT_R, SIT_R)):
        fx, fy = pose["foot_" + side]
        to = (lerp(foot[0], seat[0], sit) + fx, lerp(foot[1], seat[1], sit) + fy)
        m["leg_" + side] = tidy(limb(hip, foot, pa.apply(chest, hip), pa.apply(floor, to)))    # (the feet do not lean)
    # the strumming arm: the hand goes across the strings, and the arm follows it
    s, far = pose["strum"], pose["slide"]
    target = (HAND[0] + ACROSS[0] * s + STRINGS[0] * far, HAND[1] + ACROSS[1] * s + STRINGS[1] * far)
    if pose["away"] > 0.0:                            # or the lute is going (or gone), and the hands with it
        target, moved = lute_away(chest, pose, target)
        m.update(moved)
    up, low, elbow_to = two_bones(SHOULDER, ELBOW, HAND, target)
    m["strum_upper"] = tidy(chest @ pa.turn(up, SHOULDER))
    m["strum_fore"] = tidy(chest @ pa.move(elbow_to[0] - ELBOW[0], elbow_to[1] - ELBOW[1]) @ pa.turn(low, ELBOW))
    return m


JAW = ((490.0, 250.0), (532.0, 268.0), (550.0, 288.0), (561.0, 316.0), (570.0, 350.0))    # the left of the face, going down: y, x


def swinging_hair(pose):
    """Where the hair of the head comes from when the locs swing: for a point of the bent head,
    the point of the head as it is in the picture. The face does not move; a loc moves more the
    lower it hangs and the further it is from the face; `top` lifts the crown."""
    (lx, ly), (rx, ry), top = pose["locs_l"], pose["locs_r"], pose["top"]
    if not (lx or ly or rx or ry or top):
        return None

    def source(x, y):
        dx = dy = 0.0
        if x < 420 and y > 280:
            edge = float(np.interp(y, [j[0] for j in JAW], [j[1] for j in JAW])) - 6.0
            w = ease((edge - x) / 50.0) * clamp((y - 280.0) / 320.0) ** 1.4
            dx += lx * w
            dy += ly * w
        if x > 520 and y > 240:
            edge = 652.0 if y < 445 else max(652.0 - (y - 445.0) * 1.3, 540.0)
            w = ease((x - edge) / 55.0) * clamp((y - 240.0) / 300.0) ** 1.4
            dx += rx * w
            dy += ry * w
        if y < 300 and top:
            dy += top * clamp((300.0 - y) / 270.0) ** 1.5
        return (x - dx, y - dy)
    return source


def hung(piece, by, start, length, power, tips=0.0, tips_power=4.0):
    """A hanging part bent by (dx, dy) at its far end, and its very end by `tips` more."""
    dx, dy = by
    if dx or dy:
        piece = piece.bent(dx=dx, dy=dy, start=start, length=length, power=power)
    if tips:
        piece = piece.bent(dx=tips, start=start, length=length, power=tips_power)
    return piece


def effects(fx, density):
    """The notes and sparks of a pose, drawn from shapes with chibi_art: a list of ("note", x, y,
    size, colour, how solid, double or not, tilt) and ("spark", x, y, size, colour, how solid,
    turn), placed in the picture's units. (Its canvas counts three of them as one of its own, so
    that the outlines come out as heavy as the picture's.)"""
    k = 3.0
    cv = art.Canvas(VIEW[0] / k, VIEW[1] / k, VIEW[2] / k, VIEW[3] / k, density * k)
    for item in fx:
        x, y = (item[1] - FEET[0]) / k, (item[2] - FEET[1]) / k
        if item[0] == "note":
            art.note(cv, x, y, item[3] / k, item[4], NOTE_LINE, alpha=item[5], double=item[6], tilt=item[7])
        else:
            art.sparkle(cv, x, y, item[3] / k, item[4], NOTE_LINE, alpha=item[5], rot=item[6])
    return cv.picture()


def render(pose, density=DENSITY, smooth=2):
    """Draws a pose: the parts put down back to front, each by its matrix."""
    pose = {**DEFAULT, **pose}
    m = bodies(pose)
    chest, head = m["chest"], m["head"]
    away = pose["away"]                               # the lute put away (see lute_away), or on its way
    bare = bare_parts() if away > 0.0 else {}
    free = away >= 1.0 and pose["grip"] is None       # nothing in the hands, which hang at the sides
    leaving = clamp(away / 0.2)                       # how far the far arm (and the trunk) have gone over to their looks for it
    sc = pa.Scene(VIEW, density, FEET, smooth=smooth)
    sc.draw(hung(bare.get("cape_r", P["cape_r"]), pose["cape_r"], 640.0, 320.0, 1.6, pose["tassels"]), chest)
    sc.draw(hung(bare.get("cape_l", P["cape_l"]), pose["cape_l"], 845.0, 140.0, 1.4, pose["tassels"], 3.0), chest)
    back, front = P["head_back"], head_with(pose["eyes"], pose["mouth"])
    swing = swinging_hair(pose)
    if swing is not None:
        back, front = back.warped(swing, pad=40), front.warped(swing, pad=40)
    sc.draw(back, head)
    sc.draw(P["skirt"], chest)
    if pose["sit"] > 0.5:
        sc.draw(P["seat"], chest)
    sc.draw(P["leg_l"], m["leg_l"])
    sc.draw(P["leg_r"], m["leg_r"])
    if bare:                                          # the far upper arm comes out from behind the body
        sc.draw(bare["far_upper"], m["far_upper"], alpha=leaving)
        if free:                                      # and hanging free, the whole far arm is behind it, the hand
            sc.draw(bare["far_hand"], m["far_fore"])  # whole (it shows beside the sash as it swings forwards)
    sc.draw(blended(P["trunk"], bare["trunk"], leaving) if bare else P["trunk"], chest)
    sx, sy = pose["sash"]
    sc.draw(hung(P["sash_end"], pose["sash"], 850.0, 100.0, 1.5), chest)
    sc.draw(P["silver_bell"], tidy(chest @ pa.move(sx * 0.92, sy * 0.92) @ pa.turn(-sx * 0.9, P["silver_bell"].pivot)))
    sc.draw(P["gem"], tidy(chest @ pa.turn(pose["bell"] * 0.7, P["gem"].pivot)))
    sc.draw(P["bell"], tidy(chest @ pa.turn(pose["bell"], P["bell"].pivot)))
    if not bare:
        sc.draw(P["fret_fore"], chest)
        sc.draw(P["lute"], chest)
    else:
        if not free:
            sc.draw(blended(P["fret_fore"], bare["far_fore"], leaving), m["far_fore"])
        if away < 1.0:                                # shrinking into the hands, and fading as it goes
            sc.draw(P["lute"], m["lute"], alpha=clamp((0.92 - away) / 0.27))
    sc.draw(P["strum_upper"], m["strum_upper"])
    sc.draw(blended(P["strum_fore"], bare["hand"], leaving) if bare else P["strum_fore"], m["strum_fore"])
    sc.draw(P["earring_l"], tidy(head @ pa.turn(pose["ear_l"], P["earring_l"].pivot)))
    sc.draw(front, head)
    sc.draw(P["earring_r"], tidy(head @ pa.turn(pose["ear_r"], P["earring_r"].pivot)))
    sc.draw(P["collar"], chest)
    if pose["fx"]:
        sc.place(effects(pose["fx"], density))
    return sc.picture()


# ---------------------------------------------------------------- follow-through
# What hangs is left behind when Lark moves, swings past and settles: each thing has a weight on a
# spring that chases the point it hangs from, and is bent by how far the weight is from that point.

HANGING = {
    # what: the point it hangs from, whether that is on the head, how fast its spring swings
    # (times a second), how soon it settles, how far its end may be thrown (units)
    "locs": ((440.0, 300.0), True, 2.1, 0.32, 26.0),
    "cape": ((580.0, 700.0), False, 1.5, 0.36, 60.0),
    "tassels": ((640.0, 850.0), False, 2.9, 0.22, 26.0),
    "ear": ((611.0, 453.0), True, 3.2, 0.2, 14.0),
    "bell": ((562.0, 843.0), False, 2.6, 0.2, 16.0),
    "sash": ((600.0, 852.0), False, 1.9, 0.3, 26.0),
}


def prepare(poses, fps, loops):
    """Works out the follow-through of a clip's poses (see HANGING), and adds it to whatever the
    clip itself asks of the locs, the cape and the rest."""
    poses = [{**DEFAULT, **p} for p in poses]
    for p in poses:
        m = bodies(p)
        for name, (point, on_head, _, _, _) in HANGING.items():
            p["_" + name] = pa.apply(m["head" if on_head else "chest"], point)
        p["_tip"] = p["lean"] + p["sway"]
    springs = {}
    for name, (_, _, hz, damping, _) in HANGING.items():
        for axis in (0, 1):
            springs[f"_{name}{axis}"] = (lambda p, i, key="_" + name, axis=axis: p[key][axis], hz, damping)
    out = art.follow(poses, fps, loops, springs)
    as_the_picture = bool(poses[0].get("rest"))       # a clip that starts as the picture: nothing is bent then
    n = len(out)
    for i, p in enumerate(out):
        calm = (0.0, 0.5, 0.85, 1.0)[min(i, n - i, 3)] if as_the_picture else 1.0

        def lag(name):
            far = HANGING[name][4]
            return (clamp(p[f"_{name}0"] - p["_" + name][0], -far, far) * calm, clamp(p[f"_{name}1"] - p["_" + name][1], -far, far) * calm)

        def more(key, dx, dy):
            p[key] = (p[key][0] + dx, p[key][1] + dy)

        tip = p["_tip"] * calm                        # tipped over, what hangs swings round to hang straight down
        hx, hy = lag("locs")
        up = max(-hy, 0.0)                            # thrown up, the locs and the cape spread
        more("locs_l", hx - 0.9 * (tip + p["head"] * calm) - 0.5 * up, hy * 0.6)
        more("locs_r", hx - 0.9 * (tip + p["head"] * calm) + 0.5 * up, hy * 0.6)
        p["top"] += clamp(hy * 0.25, -8.0, 8.0)
        cx, cy = lag("cape")
        up = max(-cy, 0.0)
        more("cape_r", cx - 1.2 * tip + 0.6 * up, cy * 0.7)
        more("cape_l", cx * 0.6 - 0.6 * tip - 0.4 * up, cy * 0.5)
        p["tassels"] += lag("tassels")[0]
        swing = clamp(-lag("ear")[0] * 1.6 - 0.8 * (tip + p["head"] * calm), -28.0, 28.0)
        p["ear_r"] += swing
        p["ear_l"] += swing
        p["bell"] += clamp(-lag("bell")[0] * 1.5 - 0.8 * tip, -30.0, 30.0)
        sx, sy = lag("sash")
        more("sash", sx - 0.5 * tip, min(sy, 0.0) * 0.5)
    return out


# ---------------------------------------------------------------- the clips
# Each is a function of time (seconds) that returns a pose: only what differs from DEFAULT.

BEAT = 0.5                                    # one beat at the app's usual 120 beats a minute
TAU = 2 * math.pi
NOTES_AT = (812.0, 548.0)                     # where the notes leave the lute, by its pegs
STRUM = 24.0                                  # how far the hand goes either side of the strings in a full strum


def strum(u, down=0.3):
    """The strumming hand through one strum (u from 0 to 1): quickly down across the strings
    (-1 above them to 1 below), then back up for the next."""
    u %= 1.0
    return -1.0 + 2.0 * ease(u / down) if u < down else 1.0 - 2.0 * ease((u - down) / (1.0 - down))


def blink(t, at, half=0.1, shut=0.1):
    """The eyes through a blink that starts at `at`: nothing unless it is under way."""
    u = t - at
    if 0.0 <= u < half or half + shut <= u < 2 * half + shut:
        return "half"
    return "closed" if half <= u < half + shut else None


def note(k, age, origin=NOTES_AT, rise=270.0, drift=44.0, size=46.0):
    """One note on its way up from the lute: `age` from 0 (just played) to 1 (gone)."""
    x = origin[0] + drift * (0.9 * math.sin(age * 4.0 + k * 2.1) + 0.5 * (k % 3 - 1)) + 26.0 * age
    y = origin[1] - rise * (1.0 - (1.0 - age) ** 1.6)
    solid = clamp(age / 0.12) * clamp((1.0 - age) / 0.35)
    return ("note", x, y, size * (0.9 + 0.25 * rnd(k, 3)), NOTE_COLOURS[k % 3], solid, k % 2 == 1, -14.0 + 22.0 * math.sin(age * 5.0 + k))


def notes_round(t, length, count, life, **how):
    """Notes for a clip that goes round: `count` of them in every `length` seconds, each lasting
    `life` seconds, so that the end of the clip meets its beginning."""
    ages = [((t - k * length / count) % length) / life for k in range(count)]
    return tuple(note(k, age, **how) for k, age in enumerate(ages) if age < 1.0)


def notes_from(t, starts, life, **how):
    """Notes played at the given moments."""
    return tuple(note(k, (t - at) / life, **how) for k, at in enumerate(starts) if 0.0 <= t - at < life)


def burst(t, at, life, centre, far, count=10, size=46.0):
    """Sparks flung out from a point at the moment `at`."""
    u = (t - at) / life
    if not 0.0 <= u < 1.0:
        return ()
    out = []
    for k in range(count):
        a = TAU * (k + 0.5 * rnd(k, 1)) / count
        d = far * (0.35 + 0.65 * rnd(k, 2)) * (1.0 - (1.0 - u) ** 2.2)
        out.append(("spark", centre[0] + d * math.cos(a), centre[1] + d * math.sin(a) * 0.8 + 60.0 * u * u,
                    size * (0.6 + 0.6 * rnd(k, 5)) * (1.0 - 0.5 * u), SPARK_COLOURS[k % 3], clamp((1.0 - u) / 0.4), 40.0 * u + 30.0 * k))
    return tuple(out)


def idle(t):
    """Stands with the lute, breathing, the weight going from one foot to the other and back;
    blinks; and once in the six seconds plays a little riff, eyes shut, nodding along. It starts
    as the picture itself."""
    w = TAU * t / 6.0
    playing = bump(t, 2.5, 0.25, 1.45, 0.3)
    k = (t - 2.7) / 0.4
    strumming = 0.0 <= k < 4.0
    hit = math.exp(-5.0 * (k % 1.0)) if strumming else 0.0
    return dict(rest=t == 0.0, breath=0.012 * math.sin(TAU * t / 3.0),
                hips=(7.0 * math.sin(w), 1.5 * (1.0 - math.cos(2 * w)) + 6.0 * hit), sway=-1.0 * math.sin(w),
                head=1.5 * math.sin(w) + 1.0 * math.sin(2 * w) + 3.0 * playing * math.sin(TAU * (t - 2.7) / 0.8), nod=(0.0, 5.0 * hit),
                strum=(0.8 * STRUM * strum(k) if strumming else -0.8 * STRUM) * playing, slide=3.0 * playing,
                eyes=blink(t, 1.2) or blink(t, 5.1) or ("happy" if 2.9 <= t < 4.3 else "open"),
                fx=notes_from(t, (2.7, 3.1, 3.5, 3.9), 1.3))


WALK_SPEED = 590.0                            # how fast the app moves a walking Lark: units a second
STRIDE, ON_FLOOR = 0.6, 0.4                   # two steps, in seconds; the share of it a foot is down


def stepping(q, lift=34.0):
    """One foot through a stride (q from 0 to 1): set down ahead, it stays where it is on the floor
    while the body goes on over it (so here it moves back under Lark at walking speed), then is
    picked up and swung forward."""
    reach = WALK_SPEED * STRIDE * ON_FLOOR / 2.0
    if q < ON_FLOOR:
        return (reach - 2.0 * reach * q / ON_FLOOR, 0.0)
    s = (q - ON_FLOOR) / (1.0 - ON_FLOOR)
    return (-reach + 2.0 * reach * (s - math.sin(TAU * s) / TAU), -lift * math.sin(math.pi * s) ** 1.2)


def walk(t):
    """Steps along to the right, playing as it goes: each foot stays where it lands while the body
    travels over it, and the body rises between footfalls and leans the way it is going."""
    p = (t / STRIDE) % 1.0
    a = TAU * p
    rise = abs(math.sin(a))                           # 0 as a foot comes down, 1 in the middle of a step
    return dict(foot_r=stepping(p), foot_l=stepping((p + 0.5) % 1.0), lean=2.5, hips=(0.0, 10.0 - 16.0 * rise),
                sway=1.2 * math.sin(a), head=-2.0 * math.sin(a + 0.5), nod=(0.0, 3.0 * (1.0 - rise)),
                strum=0.7 * STRUM * strum(2.0 * p + 0.1, 0.4), slide=2.0)


# Sat on the floor, the ends of the cape and the sash lie on it, turned up and outwards.
SAT = dict(sit=1.0, cape_l=(-26.0, -14.0), cape_r=(40.0, -14.0), sash=(26.0, -8.0))


def sitting(t):
    """Sat on the floor with the legs out to the sides and the lute on the lap, playing slowly
    and rocking a little; in the middle of it sings a line, eyes shut."""
    w = TAU * t / 5.0
    singing = 1.9 <= t < 3.7
    u = t / 1.25
    return dict(SAT, breath=0.012 * math.sin(2 * w), sway=1.6 * math.sin(w), head=3.0 * math.sin(w - 0.5) + (2.0 if singing else 0.0),
                nod=(0.0, 3.0 * math.exp(-4.0 * (u % 1.0))), strum=0.75 * STRUM * strum(u, 0.36), slide=2.0,
                eyes="happy" if singing else (blink(t, 0.7) or blink(t, 4.4) or "open"),
                mouth=("sing" if (t * 2.5) % 1.0 < 0.6 else "o") if singing else "grin",
                fx=notes_from(t, (1.9, 2.5, 3.1), 1.5, origin=(NOTES_AT[0], NOTES_AT[1] + SEAT), rise=240.0))


def asleep(t):
    """Dozing where it sat, arms round the lute and the head sunk to one side: slow breaths.
    (The app adds the Zs.)"""
    b = math.sin(TAU * t / 4.0)
    return dict(SAT, breath=0.016 * b, sway=-2.0 - 0.4 * b, head=-7.0 - 1.0 * b, nod=(-4.0, 14.0 - 2.0 * b), eyes="closed",
                mouth="o" if 1.2 <= t < 2.8 else "smile", strum=10.0, slide=-4.0)


def strum_along(t):
    """Strum Along: a strum and a bounce on every beat, swaying one way on one beat and the other
    on the next, a foot tapping, singing every other beat."""
    u = (t / BEAT) % 1.0
    first = t < BEAT
    swing = math.sin(TAU * t / 1.0)
    hit = math.exp(-5.0 * u)
    tap = (0.0, -18.0 * math.sin(math.pi * u) ** 2)
    return dict(strum=STRUM * strum(u), slide=3.0 * math.sin(math.pi * u), hips=(-9.0 * swing, 14.0 * hit - 4.0 * math.sin(math.pi * u)),
                sway=3.0 * swing, head=5.0 * math.sin(TAU * t - 0.7), nod=(0.0, 6.0 * hit),
                foot_r=tap if first else (0.0, 0.0), foot_l=(0.0, 0.0) if first else tap,
                eyes="happy" if first else "open", mouth="sing" if first and u < 0.7 else "grin", fx=notes_round(t, 1.0, 2, 0.95))


def ballad(t):
    """Ballad: slow and swaying, eyes closed, singing, one soft strum to a beat (down, then up)."""
    w = TAU * t / 2.0
    u = (t / BEAT) % 1.0
    down = int(t / BEAT) % 2 == 0
    return dict(strum=(-0.6 if down else 0.6) * STRUM * math.cos(math.pi * u), slide=2.0,
                hips=(12.0 * math.sin(w), 3.0 * (1.0 - math.cos(2 * w))), sway=-3.2 * math.sin(w), lean=1.2 * math.sin(w),
                head=6.5 * math.sin(w - 0.6), nod=(0.0, 3.0 + 2.0 * math.cos(2 * w)), breath=0.01 * math.sin(2 * w),
                eyes="closed", mouth="sing" if (t % 1.0) < 0.62 else "o", fx=notes_round(t, 2.0, 3, 1.7, rise=300.0, drift=54.0))


def jig(t):
    """Jig: a hop on every beat, kicking one foot out and then the other, strumming twice a beat;
    squashes as it lands."""
    u = (t / BEAT) % 1.0
    side = 1.0 if t < BEAT else -1.0
    air = 0.72                                        # the share of each beat spent off the floor
    hop = math.sin(math.pi * u / air) if u < air else 0.0
    land = math.sin(math.pi * (u - air) / (1.0 - air)) if u >= air else 0.0
    kick, tuck = (side * 105.0 * hop, -62.0 * hop), (-side * 12.0 * hop, -26.0 * hop)
    return dict(y=-84.0 * hop, squash=0.06 * land - 0.035 * hop, hips=(0.0, 16.0 * land),
                foot_r=kick if side > 0 else tuck, foot_l=tuck if side > 0 else kick,
                lean=-3.0 * side * hop, sway=3.5 * side * hop, head=6.0 * side * hop, nod=(0.0, 4.0 * land),
                strum=0.9 * STRUM * strum((t / (BEAT / 2)) % 1.0, 0.4), slide=2.0,
                eyes="happy" if u < air else "open", mouth="sing" if 0.1 < u < air else "grin")


def grand_finale(t):
    """Grand Finale: quick strums, sinking lower and lower; a leap with one great strum at the top
    of it, in a burst of notes and sparks; a landing that squashes; and a bow."""
    fx = ()
    if t < 0.9:                                       # six quick strums, winding up
        build = ease(t / 0.9)
        pose = dict(strum=0.8 * STRUM * strum(t / 0.15, 0.4), slide=2.0, hips=(0.0, 36.0 * build),
                    head=3.0 * build + 1.5 * math.sin(TAU * t / 0.3), nod=(0.0, 6.0 * build), sway=1.5 * math.sin(TAU * t / 0.3) * build,
                    eyes="half" if t > 0.3 else "open")
    else:
        fx = burst(t, 1.15, 0.55, (640.0, 560.0), 330.0) + notes_from(t, (1.12, 1.16, 1.2, 1.24), 0.72, origin=(700.0, 420.0),
                                                                      rise=250.0, drift=120.0, size=52.0)
        if t < 1.5:                                   # the leap
            u = (t - 0.9) / 0.6
            hop = math.sin(math.pi * u) ** 0.85
            pose = dict(y=-225.0 * hop, squash=-0.07 * math.sin(math.pi * min(u * 2.0, 1.0)), hips=(0.0, 36.0 * (1.0 - ease(u / 0.2))),
                        foot_l=(-46.0 * hop, -40.0 * hop), foot_r=(58.0 * hop, -66.0 * hop), head=-6.0 * hop, lean=-2.0 * hop,
                        strum=STRUM * (-1.0 + 2.0 * ease((u - 0.38) / 0.16)), slide=4.0, eyes="happy", mouth="shout")
        else:                                         # down, and a bow
            u = (t - 1.5) / 0.5
            give = math.sin(math.pi * min(u * 2.6, 1.0))
            bow = math.sin(math.pi * ease((u - 0.2) / 0.8)) if u > 0.2 else 0.0
            pose = dict(squash=0.08 * give, hips=(0.0, 20.0 * give + 14.0 * bow), head=9.0 * bow, nod=(-4.0 * bow, 18.0 * bow),
                        sway=3.0 * bow, strum=STRUM * (1.0 - 1.8 * ease(u / 0.7)), eyes="happy", mouth="grin" if u < 0.25 else "smile")
    pose["fx"] = fx
    return pose


def carried(t):
    """Picked up: hangs from the hand that holds it, legs dangling and kicking, everything that
    hangs swinging, the mouth a round O."""
    u = TAU * t / 0.4
    return dict(squash=-0.03, lean=3.5 * math.sin(u), sway=3.0 * math.sin(u + 1.0), head=-4.0 * math.sin(u + 0.5),
                foot_l=(-12.0 + 30.0 * math.sin(u), -30.0 - 10.0 * math.cos(u)),
                foot_r=(14.0 + 30.0 * math.sin(u + 2.4), -34.0 - 10.0 * math.cos(u + 2.4)), strum=-12.0, mouth="o")


def falling(t):
    """Dropped: legs flailing, mouth wide, the locs, the cape and all that hangs streaming up."""
    w, c = math.sin(TAU * t / 0.24), math.cos(TAU * t / 0.24)
    return dict(squash=-0.05, head=3.0 * w, sway=1.5 * c,
                foot_l=(-34.0 + 16.0 * w, -52.0 - 12.0 * c), foot_r=(40.0 - 16.0 * w, -44.0 + 12.0 * c), strum=-18.0, mouth="shout",
                locs_l=(-12.0 + 3.0 * w, -20.0), locs_r=(12.0 - 3.0 * w, -20.0), top=-5.0,
                cape_r=(34.0 + 6.0 * w, -78.0 - 6.0 * c), cape_l=(-22.0 - 5.0 * w, -52.0 + 5.0 * c), tassels=6.0 * c,
                sash=(16.0 + 4.0 * w, -34.0), bell=18.0 * w, ear_l=10.0 * w, ear_r=-10.0 * w)


# Fishing. The app draws the rod, its line and the catch, from the point where the hands hold the
# rod (the grip, which character.json gives for each clip). The hands stay on it in every frame
# while the body moves round them. (Lark's arms are short: the strumming hand reaches about 233
# units from its shoulder, and both grips are within it in every frame.)
HOLD_GRIP = (575.0, 700.0)                    # where the hands hold the rod waiting for a bite (units of the picture, the feet at FEET),
REEL_GRIP = (535.0, 672.0)                    # and reeling in: higher, and nearer the body, which leans back


def fish_hold(t):
    """Fishing, waiting for a bite: the lute put away, both hands on the rod, leaning a little
    towards the water and looking down at it with a calm smile; slow breaths and two blinks.
    (Shown with no rod too, as Lark picks up a catch: the hands then hold nothing.)"""
    w = TAU * t / 4.0
    return dict(away=1.0, grip=HOLD_GRIP, hips=(18.0 + 2.5 * math.sin(w), 1.5 * (1.0 - math.cos(w))), sway=3.5 + 0.7 * math.sin(w),
                breath=0.012 * math.sin(2 * w), head=4.0 + 1.2 * math.sin(w + 0.8), nod=(2.0, 5.0 + 1.5 * math.sin(w + 0.4)),
                eyes=blink(t, 1.0) or blink(t, 3.1) or "open", mouth="smile")


def fish_reel(t):
    """Reeling in a catch: leaning back from the hips, the eyes screwed shut and the teeth set,
    with a tug twice in the loop (a quick pull back, then easing forward again)."""
    u = (t / 0.4) % 1.0
    pull = ease(u / 0.3) if u < 0.3 else 1.0 - ease((u - 0.3) / 0.7)
    return dict(away=1.0, grip=REEL_GRIP, sway=-3.0 - 2.6 * pull, hips=(4.0 - 5.0 * pull, 6.0 + 4.0 * pull), head=-3.0 - 4.0 * pull,
                nod=(-5.0 * pull, 2.0 * pull), breath=0.012 * pull, eyes="squeezed", mouth="grin")


# Putting the lute away and taking it out again: each is played once, the first as Lark starts
# fishing and the second when the player stops. The app draws no rod in either, and switches
# straight from one clip to the next, so each starts and ends exactly as the clip beside it.
STOW = 1.5                                    # how long each takes (seconds)
VANISH = (HOLD_GRIP[0] + FAR_REACH[0] / 2.0, HOLD_GRIP[1] + FAR_REACH[1] / 2.0)    # where the lute goes: between the hands
FADE = (0.95, 1.2)                            # the notes and sparks fade out between these moments (seconds), before the last frames


def leaning_in(k, **pose):
    """A pose k of the way (0 to 1) into fish_hold's first: moved over and tipped towards the
    water, the head bent to it. The pose's own hips, nod, sway, head and breath are added."""
    hold = fish_hold(0.0)
    for key in ("hips", "nod"):
        own = pose.get(key, (0.0, 0.0))
        pose[key] = (hold[key][0] * k + own[0], hold[key][1] * k + own[1])
    for key in ("sway", "head", "breath"):
        pose[key] = hold[key] * k + pose.get(key, 0.0)
    return pose


HANGS = ("locs_l", "locs_r", "top", "cape_l", "cape_r", "tassels", "ear_l", "ear_r", "bell", "sash")
_held = {}


def as_held(pose, k):
    """The pose with what hangs swung k of the way (0 to 1) to where it is in fish_hold's first
    frame. There the springs have been swinging round the loop, and what hangs is a little behind
    the body; a clip played once starts and ends with them at rest. So that fish_stow ends, and
    fish_unstow starts, exactly as fish_hold's first frame, they swing it so themselves."""
    if not _held:
        _, clip, seconds, fps, _ = CLIPS["fish_hold"]
        swung = prepare([clip(i / fps) for i in range(int(round(seconds * fps)))], fps, True)[0]
        still = prepare([clip(0.0)], fps, False)[0]
        for key in HANGS:
            a, b = swung[key], still[key]
            _held[key] = tuple(u - v for u, v in zip(a, b)) if isinstance(a, tuple) else a - b
    for key, by in _held.items():
        own = pose.get(key, DEFAULT[key])
        pose[key] = tuple(u + k * v for u, v in zip(own, by)) if isinstance(by, tuple) else own + k * by
    return pose


def sparkling(t, at, centre, notes=2):
    """The burst of sparks that the lute goes out (or comes back) in, at the moment `at`, with a
    few notes flying up out of its far side (beside the head, not across the face)."""
    side = (centre[0] + 150.0, centre[1] - 20.0)
    return burst(t, at, 0.55, centre, 230.0, count=12, size=42.0) + tuple(
        note(k + 3, (t - at - 0.05 * k) / 0.9, origin=side, rise=240.0, drift=40.0)
        for k in range(notes) if 0.0 <= t - at - 0.05 * k < 0.9)


def fading(fx, t):
    """The notes and sparks at the moment t, faded out over FADE. The last frames are held still
    and must look just like the clip that comes next, so nothing may be left of them by then. (A
    note that simply stopped being drawn would blink out.)"""
    k = 1.0 - ease((t - FADE[0]) / (FADE[1] - FADE[0]))
    return tuple(item[:5] + (item[5] * k,) + item[6:] for item in fx) if k > 0.0 else ()


def fish_stow(t):
    """Puts the lute away to go fishing (once through): one last strum, with notes; then Lark
    shrinks the lute into their hands with a twist until it is gone in a burst of sparks, and
    leans towards the water, the hands where the rod will be. The notes and sparks fade away as
    Lark settles. It starts as the picture (idle's first frame) and ends as fish_hold's first
    frame, held for the last frames."""
    if t >= 1.25:
        return as_held(fish_hold(0.0), 1.0)
    lift = ease(t / 0.22) * (1.0 - ease((t - 0.24) / 0.1))      # drawn up above the strings,
    down = ease((t - 0.24) / 0.1)                                # then down across them
    dip = bump(t, 0.24, 0.1, 0.0, 0.35)                          # the body giving with the strum
    pose = leaning_in(ease((t - 0.42) / 0.8), hips=(0.0, 12.0 * dip - 6.0 * lift), head=2.5 * dip - 3.5 * lift, nod=(0.0, 5.0 * dip))
    pose.update(away=ease((t - 0.38) / 0.42), grip=HOLD_GRIP, strum=STRUM * (-1.4 * ease(t / 0.22) + 2.6 * down),
                eyes="happy" if 0.12 <= t < 0.75 else "open", mouth="grin" if t < 0.8 else "smile",
                fx=fading(notes_from(t, (0.3, 0.36, 0.44), 1.1) + sparkling(t, 0.62, VANISH), t))
    return as_held(pose, ease((t - 0.9) / 0.35))


def fish_unstow(t):
    """Takes the lute out again when fishing is over (once through): the hands come up from where
    the rod was (it is put away by then), the lute grows out of them with a twist in a burst of
    sparks, and Lark strums it, with notes, and stands as in the picture, the notes fading away.
    It starts as fish_hold's first frame and ends as idle's (the picture), held for the last
    frames."""
    if t >= 1.25:
        return {}
    up = math.sin(math.pi * clamp(t / 0.45))                     # the hands raised as the lute comes
    strum = STRUM * (-0.8 * ease((t - 0.62) / 0.12) + 1.6 * ease((t - 0.76) / 0.1)) * (1.0 - ease((t - 0.9) / 0.3))
    dip = bump(t, 0.76, 0.1, 0.0, 0.35)
    pose = leaning_in(1.0 - ease((t - 0.1) / 0.85), hips=(0.0, 9.0 * dip), head=2.0 * dip, nod=(0.0, 4.0 * dip))
    pose.update(away=1.0 - ease((t - 0.16) / 0.42), grip=(HOLD_GRIP[0], HOLD_GRIP[1] - 28.0 * up), strum=strum,
                eyes="happy" if 0.16 <= t < 0.98 else "open", mouth="smile" if t < 0.16 else "grin",
                fx=fading(sparkling(t, 0.16, (VANISH[0], VANISH[1] - 24.0)) + notes_from(t, (0.82, 0.9), 1.0), t))
    return as_held(pose, 1.0 - ease(t / 0.35))


def fish_walk(t):
    """Walking with the lute put away and nothing in the hands (to fetch a catch, and back): the
    same steps as walk, the arms hanging free and swinging, each with the other leg."""
    pose = walk(t)
    del pose["strum"], pose["slide"]
    pose.update(away=1.0, swing=16.0 * math.cos(TAU * t / STRIDE))
    return pose


CLIPS = {
    # key: name in the Dance move menu, the clip, its length in seconds, frames a second, pixels (1: full)
    "idle": (None, idle, 6.0, 10, 1.0),
    "walk": (None, walk, 0.6, 20, 1.0),
    "sit": (None, sitting, 5.0, 10, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Strum Along", strum_along, 1.0, 20, 1.0),
    "dance_ballad": ("Ballad", ballad, 2.0, 20, 1.0),
    "dance_jig": ("Jig", jig, 1.0, 20, 1.0),
    "dance_grand_finale": ("Grand Finale", grand_finale, 2.0, 20, 1.0),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
    "fish_stow": (None, fish_stow, STOW, 20, 0.75),
    "fish_unstow": (None, fish_unstow, STOW, 20, 0.75),
    "fish_walk": (None, fish_walk, 0.6, 20, 1.0),
}
ONCE = ("fish_stow", "fish_unstow")           # the clips played once through, not over and over
# The points of the clips that character.json gives the app (in units from the feet): where the
# hands hold the fishing rod.
POINTS = {key: {"grip": (x - FEET[0], y - FEET[1])} for key, (x, y) in (("fish_hold", HOLD_GRIP), ("fish_reel", REEL_GRIP))}

SHOWCASE = [
    # The picture in the README (docs/lark.png): name, clip, the moment shown (s), and the colour
    # of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.15, None),
    ("Strum Along (every dance move)", "dance", 0.1, (236, 186, 84)),
    ("Ballad", "dance_ballad", 0.5, (70, 190, 180)),
    ("Grand Finale", "dance_grand_finale", 1.25, (230, 120, 90)),
    ("Napping", "sleep", 1.0, None),
]


# ---------------------------------------------------------------- quick looks

def poses_of(key):
    """Every pose of a clip, follow-through and all."""
    _, clip, seconds, fps, _ = CLIPS[key]
    return prepare([clip(i / fps) for i in range(max(1, int(round(seconds * fps))))], fps, key not in ONCE)


def check():
    """Compares the first frame of the idle clip, drawn at the picture's own size, with the picture."""
    frame = render(poses_of("idle")[0], 1.0, smooth=1)
    x0, y0 = int(-VIEW[0] - FEET[0]), int(-VIEW[1] - FEET[1])
    got = frame[y0:y0 + H, x0:x0 + W].astype(np.int16)
    outside = frame.copy()
    outside[y0:y0 + H, x0:x0 + W] = 0
    solid = got[..., 3] == 255
    colour = np.abs(got[..., :3] - RGB).max(axis=2)
    alpha = np.abs(got[..., 3] - np.rint(SOFT * 255).astype(np.int16))
    print(f"the figure: {int(solid.sum())} pixels of the picture's {W * H}")
    print(f"colour inside it: differs by at most {int(colour[solid].max())} of 255 ({int((colour[solid] > 1).sum())} pixels by more than 1)")
    print(f"its edge (how see-through): differs by at most {int(alpha.max())} of 255 from the mask")
    print(f"drawn outside the picture's frame: {int(outside[..., 3].astype(bool).sum())} pixels")


def page(images, path, columns, grounds=((255, 255, 255),), gap=6):
    """Pictures in rows of `columns`, all cut to the box that holds whatever any of them draws,
    on each ground in turn, saved."""
    boxes = [im.getbbox() for im in images]
    box = (max(min(b[0] for b in boxes) - gap, 0), max(min(b[1] for b in boxes) - gap, 0),
           max(b[2] for b in boxes) + gap, max(b[3] for b in boxes) + gap)
    images = [im.crop(box) for im in images]
    w, h = images[0].size
    columns = min(columns, len(images))
    rows = -(-len(images) // columns)
    out = Image.new("RGBA", (columns * w, rows * h * len(grounds)))
    for g, ground in enumerate(grounds):
        out.paste(tuple(ground) + (255,), (0, g * rows * h, out.width, (g + 1) * rows * h))
        for i, im in enumerate(images):
            out.alpha_composite(im, ((i % columns) * w, g * rows * h + (i // columns) * h))
    out.convert("RGB").save(path)
    print(f"{path}: {out.width}x{out.height}")


def main():
    args = sys.argv[1:]
    last = Path(args[-1]) if args and args[-1].endswith(".png") else Path(tempfile.gettempdir()) / "lark.png"
    if "--showcase" in args:
        art.showcase(PACK.parent.parent / "docs" / "lark.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
    elif "--check" in args:
        check()
    elif "--still" in args:
        page([Image.fromarray(render({}, 1.0), "RGBA")], last, 1, ((255, 255, 255), (0, 255, 0), (13, 13, 13)))
    elif "--frames" in args:
        key = args[args.index("--frames") + 1]
        page([Image.fromarray(render(p), "RGBA") for p in poses_of(key)], last, 10, ((255, 255, 255), (30, 32, 52)))
    elif "--parts" in args:
        tiles = []
        for piece in list(P.values()) + [head_with("closed", "sing")]:
            tile = Image.new("RGBA", (W, H))
            tile.alpha_composite(piece.image, (int(piece.origin[0]), int(piece.origin[1])))
            tiles.append(tile.resize((W // 3, H // 3), Image.LANCZOS))
        page(tiles, last, 7, ((200, 200, 200),), gap=0)
    else:
        only = [a for a in args if not a.startswith("--")]
        art.build_pack(PACK, "Lark", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only, quality=QUALITY,
                       points=POINTS, once=ONCE)


if __name__ == "__main__":
    main()
