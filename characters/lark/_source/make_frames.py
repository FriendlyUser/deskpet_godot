#!/usr/bin/env python3
"""Draws Lark, the bard, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py --sheet     # also saves sheet.png, every frame on one page
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py --preview   # only draws preview.png: a few poses side by side
    python3 make_frames.py --showcase  # draws docs/lark.png, the picture in the README

Quick looks while changing things (each takes the picture to write as its next word):

    python3 make_frames.py --still out.png           # the standing pose, large
    python3 make_frames.py --frames walk out.png     # ten frames of one clip (--all: every frame)
    python3 make_frames.py --small out.png           # a few moments at the size the app shows
                                                     # them, on a light, a dark and a blue desktop

Lark's look follows an AI-generated reference picture supplied by the project's author. The picture itself
is not used: every frame is drawn here from shapes (curves through points, ovals, ribbons),
with the drawing kit in characters/_chibi, and the picture is not in the repository.

Lark is a chibi bard with deep brown skin, big amber eyes under bold brows and a wide grin; a
mass of black locs, thick as rope, piled on top and falling round the face, three of them
with gold cuffs; an engraved silver headband; gold drop earrings; a teal cloak with gold trim
(a cowl round the shoulders and a short cape behind, gold tassels along its hem); a black
sleeveless top; a silver band on one arm, silver bracers and black fingerless gloves; a
rust-red sash and a beaded cord hung with a blue gem and little bells; loose dark trousers
with gold curls, gathered at the calf; and sandals. They carry a honey-gold lute (dark
binding, a carved rosette, a long dark neck, a pegbox with six pegs) and play it.

Each clip is a small function of time that returns a pose. The locs, the cape, its tassels,
the earrings, the charms and the sash hang on springs: when Lark hops, leans or sways they
are left behind, swing back and settle, and when the head or the body tips they swing round
to hang straight down again (see `settled`). The hands are placed on the lute (one on the neck, one on the strings) and the
arms follow them, so whatever the lute does, Lark keeps playing it; the feet are placed on
the floor and the knees bend to reach them.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent / "_chibi"))

import chibi as k  # noqa: E402
from chibi import (arc, bend, blink, bump, burst, capsule, move, notes_rising, oval, point, ribbon,  # noqa: E402
                   shift, smooth, soften, spline, stretch, turn)

# ---------------------------------------------------------------- colours
# Each colour is a Tone from the kit: the colour itself and the colours it goes in shadow,
# in deep shadow, in the light, along the rim of light, and its edge. Most are given in full
# here: the shadows are warm and the edges nearly black, for bold outlines.

INK = (30, 18, 24)                          # the line round the whole figure: a warm near-black
BOX = (-300, -600, 300, 40)                 # the sheet, in units
LINE = 3.2                                  # the edge round each part, in units
OUT = 0.83                                  # saved pixels per unit

k.configure(box=BOX, ink=INK, line=LINE, out=OUT)

T = k.Tone
SKIN = T((138, 84, 58), shadow=(102, 56, 44), deep=(76, 38, 36), light=(170, 110, 76), rim=(204, 146, 104),
         edge=(46, 22, 22))
ON_SKIN = (180, 140, 144)                   # what a shadow cast on skin multiplies it by
HAIR = T((62, 56, 62), shadow=(42, 37, 46), deep=(26, 22, 30), light=(112, 104, 110), rim=(148, 138, 142),
         edge=(16, 12, 18))
UNDER = T((40, 35, 44), shadow=(28, 24, 32), deep=(20, 16, 24), light=(60, 54, 60), rim=(84, 78, 84),
          edge=(16, 12, 18))                # the hair in the shadow of the rest
SILVER = T((190, 194, 206), shadow=(128, 132, 156), deep=(90, 92, 120), light=(242, 244, 250), rim=(255, 255, 255),
           edge=(44, 42, 60))
ENGRAVED = (98, 100, 128)                   # lines cut into the silver
GOLD = T((244, 194, 84), shadow=(208, 138, 54), deep=(162, 94, 40), light=(255, 238, 164), rim=(255, 248, 208),
         edge=(76, 42, 22))
TEAL = T((30, 134, 130), shadow=(18, 94, 102), deep=(12, 64, 80), light=(88, 190, 172), rim=(150, 226, 204),
         edge=(10, 36, 46))
FOLD = (150, 190, 208)                      # what a fold in the cloak multiplies it by
BLACK = T((54, 48, 58), shadow=(36, 31, 42), deep=(24, 20, 30), light=(92, 84, 94), rim=(126, 116, 124),
          edge=(14, 10, 16))                # the top and the gloves
TROUSER = T((66, 54, 60), shadow=(44, 35, 46), deep=(30, 23, 34), light=(102, 86, 88), rim=(134, 116, 112),
            edge=(18, 12, 18))
PATTERN = (192, 142, 66)                    # the gold curls on the trousers
SASH = T((156, 66, 50), shadow=(112, 40, 42), deep=(80, 26, 36), light=(204, 106, 74), rim=(236, 150, 110),
         edge=(54, 18, 20))
CORD = (222, 228, 236)
BEAD = (96, 178, 118)
GEM = T((62, 168, 228), shadow=(36, 110, 192), deep=(24, 74, 150), light=(176, 232, 255), rim=(226, 248, 255),
        edge=(14, 38, 84))
SOLE = T((208, 162, 104), shadow=(164, 114, 76), edge=(60, 34, 24))
STRAP = (44, 32, 36)
WOOD = T((234, 178, 96), shadow=(198, 132, 68), deep=(158, 96, 52), light=(255, 222, 152), rim=(255, 238, 194),
         edge=(70, 36, 22))
INLAY = (176, 112, 56)                      # the scrolls let into the lute's face
BOWL = T((168, 98, 50), shadow=(124, 66, 40), deep=(92, 44, 32), light=(214, 146, 86), edge=(60, 30, 20))
BINDING = (74, 40, 30)
NECK = T((106, 58, 46), shadow=(76, 38, 36), deep=(54, 26, 28), light=(156, 98, 74), rim=(190, 136, 104),
         edge=(40, 20, 18))
PEG = T((240, 216, 168), shadow=(204, 162, 110), edge=(70, 40, 24))
FRET = (232, 204, 152)
STRING = (255, 242, 212)
LASH = (24, 14, 18)
TEETH = (255, 252, 244)
MOUTH = (112, 30, 40)
TONGUE = (220, 112, 112)
NOTE_COLOURS = ((255, 212, 96), (96, 214, 196), (255, 150, 120))

CRISP = 0.4                                 # how soft the edge of a shadow is, in units (the kit's own is 0.9)

# ---------------------------------------------------------------- Lark's shape
# Standing, in units: the floor is y = 0 and the top of the hair is about 455 units up.

HEAD = (-4.0, -298.0)                       # the middle of the head
HEAD_SIZE = 0.93                            # the head and hair below are drawn this much smaller than their units
HEAD_TILT = -8.0                            # the head is carried a little on one side
NECK_Y = -212.0
SHOULDER_Y = -196.0
SHOULDER_X = 47.0
WAIST_Y = -134.0
HIP_Y = -104.0
HIP_X = 24.0
FOOT = (36.0, -21.0)                        # where an ankle is, standing
UPPER, FORE, HAND_R = 44.0, 40.0, 12.5
THIGH, SHIN = 45.0, 42.0
CROUCH = 40.0                               # how far the hips drop when the knees are fully bent
SEAT = 74.0                                 # and when sitting cross-legged

LIDS = 0.13                                 # how far the lids are lowered when the eyes are open: a knowing look

DEFAULT = dict(eyes=(LIDS, LIDS), look=(0.0, 0.0), mouth="grin", open=1.0, brows="bold", blush=1.0,
               face=-5.0,                             # how far the face is turned: units to the right
               tilt=0.0, nod=0.0,                     # the head: degrees tipped right, units dropped forward
               sway=0.0, hip=0.0,                     # degrees the shoulders tip (bending at the waist); hips moved right
               strum=0.0, flick=0.0,                  # the strumming hand: -1 above the strings to 1 below
               fret=0.0,                              # the hand on the neck, sliding along it (units)
               lute=(0.0, 0.0, 0.0),                  # the lute moved right, down and turned (degrees)
               fling=(0.0, 0.0, 0.0),                 # the strumming hand flung out to (x, y) by the body: 0..1 of the way
               legs=((0.0, 0.0), (0.0, 0.0)),         # each foot: units moved right, units lifted
               knees=(1, -1), toes=(-1, 1),           # which way each knee bends and each foot points
               droop=0.0,                             # degrees the toes hang down, when the feet are off the floor
               crouch=0.0, seated=False, flare=0.0,   # knees bent 0..1, sitting cross-legged, the cape lifting
               band=(0.0, 0.0, 0.0),                  # the headband moved and tipped on the head
               splay=(0.0, 0.0),                      # the locs thrown out to their own sides, and down (units)
               # spring offsets (set by `animate`; a clip can add to them)
               locs=(0.0, 0.0), locs2=(0.0, 0.0), top=(0.0, 0.0), cloak=(0.0, 0.0), tassel=(0.0, 0.0),
               ear=(0.0, 0.0), charm=(0.0, 0.0), sash=(0.0, 0.0),
               # how far round (degrees) what hangs has swung to hang straight (set by `settled`; None: all the way)
               hang_locs=None, hang_ear=None, hang_cloak=None, hang_charm=None,
               fx=(),
               squash=0.0, lean=0.0, dx=0.0, dy=0.0)  # the whole of Lark, about the point between the feet


# ---------------------------------------------------------------- the rig

def whole(pose):
    return (shift(pose["dx"], pose["dy"]) @ turn(pose["lean"])
            @ stretch(1 + 0.6 * pose["squash"], 1 - pose["squash"]))


def hips_drop(pose):
    return SEAT if pose["seated"] else CROUCH * pose["crouch"]


def body(pose):
    """The body above the hips: dropped as the knees bend, and bent at the waist."""
    return whole(pose) @ shift(pose["hip"], hips_drop(pose)) @ turn(pose["sway"], about=(0, WAIST_Y))


def head(pose):
    """The head, with (0, 0) at its middle."""
    return (body(pose) @ turn(HEAD_TILT + pose["tilt"], about=(0, NECK_Y))
            @ shift(HEAD[0], HEAD[1] + pose["nod"]) @ stretch(HEAD_SIZE, HEAD_SIZE))


def tipped(pose, with_head=False):
    """How far the body (or the head) is tipped over from upright, in degrees clockwise."""
    return pose["lean"] + pose["sway"] + (pose["tilt"] if with_head else 0.0)


def hung(pose, key):
    """The sine of how far round what hangs from the head or the body has swung to hang
    straight down again. In a clip it gets there late and swings past (see `settled`); in a
    pose drawn on its own it is there already."""
    there = pose[key]
    if there is None:
        there = tipped(pose, key in ("hang_locs", "hang_ear"))
    return math.sin(math.radians(there))


LUTE_AT = (-54.0, -126.0)
LUTE_TURN = -29.0


def lute_m(pose):
    """The lute's place: (0, 0) is the middle of its face, +x runs up its neck."""
    dx, dy, a = pose["lute"]
    return body(pose) @ shift(LUTE_AT[0] + dx, LUTE_AT[1] + dy) @ turn(LUTE_TURN + a)


FLOOR = -3.0                                # cloth and tassels come no lower than this: they rest on the floor
SLACK = 8.0                                 # hair and cloth can be thrown up, but stretch no further down than this


def held(offset, by=1.0):
    """A spring's offset for something that cannot stretch: free to fly up, held short going down."""
    return np.array((offset[0], min(offset[1], SLACK * by)), float)


def hang(root, offset, length, gravity=16.0):
    """Where something on a thread `length` long ends up, hung from `root` and swung by a
    spring's `offset`: its end, and how far it is turned (degrees) from hanging straight."""
    vx, vy = offset[0], gravity + offset[1]
    n = math.hypot(vx, vy)
    if n < 1e-6:
        vx, vy, n = 0.0, 1.0, 1.0
    return (root[0] + vx / n * length, root[1] + vy / n * length), -math.degrees(math.atan2(vx, vy))


# ---------------------------------------------------------------- shapes

def unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.hypot(*v)), 1e-9)


def offset_line(points, by):
    """A line moved `by` units to one side of itself (to the left of the way it runs)."""
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return p + n * by


def lengths(points):
    """How far along the line each of its points is, in units."""
    p = np.asarray(points, float)
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])


def rope(points, w0, w1=None, bumps=0.0, pitch=15.0, tip=True, both=False):
    """A thick strand along a line: `w0` wide at its start and `w1` at its end, its edge
    swelling and thinning every `pitch` units (like twisted rope), its far end rounded off
    (and its start too, with `both`)."""
    p = np.asarray(points, float)
    s = lengths(p)
    u = s / max(s[-1], 1e-6)
    w = w0 + ((w0 if w1 is None else w1) - w0) * u
    if bumps:
        w = w * (1 + bumps * np.cos(2 * np.pi * s / pitch))
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    across = np.stack([-d[:, 1], d[:, 0]], 1)
    left, right = p + across * w[:, None] / 2, p - across * w[:, None] / 2
    if not tip:
        return np.concatenate([left, right[::-1]])
    a0 = math.atan2(across[-1, 1], across[-1, 0])
    a = np.linspace(a0, a0 - math.pi, 9)[1:-1]
    cap = p[-1] + (w[-1] / 2) * np.stack([np.cos(a), np.sin(a)], 1)
    if not both:
        return np.concatenate([left, cap, right[::-1]])
    b0 = math.atan2(across[0, 1], across[0, 0])
    b = np.linspace(b0 + math.pi, b0, 9)[1:-1]
    start = p[0] + (w[0] / 2) * np.stack([np.cos(b), np.sin(b)], 1)
    return np.concatenate([left, cap, right[::-1], start])


def curl(cx, cy, r, turns=1.4, start=0.0, side=1, n=22):
    """A spiral, wound in from `r` to nothing: embroidery, inlay, engraving."""
    out = []
    for i in range(n):
        u = i / (n - 1)
        a = math.radians(start) + side * u * turns * 2 * math.pi
        out.append((cx + r * (1 - 0.86 * u) * math.cos(a), cy + r * (1 - 0.86 * u) * math.sin(a)))
    return np.array(out)


def drop_shape(cx, cy, w, h):
    """A teardrop hanging from (cx, cy): a point at the top, round at the bottom."""
    return spline([(cx, cy), (cx + w * 0.5, cy + h * 0.58), (cx + w * 0.36, cy + h * 0.9), (cx, cy + h),
                   (cx - w * 0.36, cy + h * 0.9), (cx - w * 0.5, cy + h * 0.58)], n=5)


def head_shape():
    return spline([(0, -95), (62, -77), (92, -26), (93, 20), (80, 54), (48, 81), (0, 94), (-48, 81), (-80, 54),
                   (-93, 20), (-92, -26), (-62, -77)], n=10)


# ---------------------------------------------------------------- the locs
# Each loc is a line from its root to its free end, in the head's units: (layer, points, how
# freely it swings 0..1, which spring swings it, where along it a gold cuff sits or None).
#
# They are laid like the slates of a roof, each row over the roots of the one below. Layers,
# back to front: "back" hangs behind the face and shoulders; "side" hangs beside the face,
# over the ends of the headband; "dome" flows out over the top of the head to each side;
# "pile" lies across the very top; "front" falls over the headband onto the brow.

LOCS = [
    # behind, on the left of the picture: down to the jaw
    ("back", [(-96, -40), (-142, -6), (-153, 44), (-143, 84)], 1.0, "locs", None),
    ("back", [(-90, -10), (-122, 38), (-121, 82), (-109, 108)], 1.0, "locs2", None),
    ("back", [(-70, 20), (-93, 60), (-92, 99)], 0.9, "locs", None),
    # and on the right, behind the ear: they stand out further
    ("back", [(96, -44), (143, -16), (160, 28), (154, 62)], 1.0, "locs2", 0.72),
    ("back", [(92, -14), (127, 24), (134, 62), (126, 90)], 1.0, "locs", None),
    ("back", [(74, 24), (101, 58), (101, 92)], 0.9, "locs2", None),
    # beside the face
    ("side", [(-84, -92), (-125, -58), (-140, -8), (-136, 42), (-126, 80)], 0.9, "locs2", 0.8),
    ("side", [(-70, -86), (-104, -58), (-119, -12), (-115, 34), (-105, 70)], 0.85, "locs", None),
    ("side", [(76, -88), (110, -66), (125, -28), (123, 6)], 0.7, "locs2", None),
    ("side", [(60, -92), (92, -74), (108, -44), (110, -14)], 0.5, "locs", None),
    # out over the top of the head to each side
    ("dome", [(-40, -112), (-91, -119), (-133, -91), (-152, -45), (-148, -2)], 0.6, "locs", None),
    ("dome", [(40, -110), (93, -113), (135, -85), (156, -41), (154, 0)], 0.6, "locs2", None),
    ("dome", [(-30, -100), (-78, -101), (-117, -71), (-131, -29), (-127, 14)], 0.6, "locs2", None),
    ("dome", [(30, -98), (81, -97), (119, -65), (135, -23), (133, 16)], 0.6, "locs", None),
    # across the very top
    ("pile", [(62, -116), (41, -158), (-20, -169), (-81, -151), (-120, -116)], 0.3, "top", None),
    ("pile", [(-22, -124), (9, -160), (61, -165), (106, -143), (131, -108)], 0.3, "top", None),
    ("pile", [(32, -110), (0, -142), (-50, -147), (-97, -125), (-126, -85)], 0.3, "top", None),
    ("pile", [(8, -114), (50, -140), (93, -133), (126, -101), (142, -62)], 0.3, "top", None),
    ("pile", [(62, -100), (34, -126), (-8, -136), (-52, -128), (-88, -104)], 0.2, "top", None),
    # over the headband: three at the brow on one side, a long one down the other
    ("front", [(-44, -122), (-79, -101), (-98, -63), (-100, -22)], 0.5, "locs", None),
    ("front", [(24, -124), (57, -105), (76, -71), (81, -31), (79, 2), (74, 22)], 0.6, "locs2", 0.84),
    ("front", [(-20, -128), (-52, -112), (-71, -82), (-73, -47)], 0.45, "locs2", None),
    ("front", [(-2, -126), (-28, -104), (-42, -76), (-42, -49)], 0.45, "locs", None),
]
LOC_WIDTH = (24.0, 20.0)                    # at the root, at the end
LOC_PITCH = 15.0                            # the length of one turn of a loc's twist


def locs_placed(pose):
    """Every loc in its place for this pose: swung by its spring, and hanging straight down
    however the head is tipped. Returns dicts with the loc's line, shape and layer."""
    m = head(pose)
    lean = hung(pose, "hang_locs")
    out = []
    for n, (layer, ctrl, swing, key, cuff) in enumerate(LOCS):
        pts = move(m, spline(ctrl, closed=False, n=6))
        long_ = lengths(pts)[-1]
        off = held(pose[key]) * swing
        off = off + (lean * long_ * 0.8 * swing, 0.0)
        off = off + (math.copysign(pose["splay"][0], ctrl[-1][0]) * swing, pose["splay"][1] * swing)
        pts = bend(pts, pts[0], off, max(long_, 50.0), power=1.5)
        out.append(dict(layer=layer, pts=pts, cuff=cuff, n=n,
                        shape=rope(pts, *LOC_WIDTH, bumps=0.085, pitch=LOC_PITCH, both=True)))
    return out


def draw_loc(c, loc):
    """One loc: a rope of hair with a dark edge, and a patch of light on each turn of its twist
    where it faces the light."""
    shape, pts = loc["shape"], loc["pts"]
    c.paint([shape], HAIR, line=2.8, form=0.25, cel=0.9, core=0.35, rim=0.8, weight=0.5, soft=CRISP)
    inner = [k.inset(shape, 2.8)]
    s = lengths(pts)
    d = np.gradient(pts, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    across = np.stack([-d[:, 1], d[:, 0]], 1)
    lit = np.array(k.LIGHT_DIR)
    w = LOC_WIDTH[0] + (LOC_WIDTH[1] - LOC_WIDTH[0]) * s / max(s[-1], 1e-6)
    for j, at in enumerate(np.arange(LOC_PITCH, s[-1] - 4.0, LOC_PITCH)):
        i = min(int(np.searchsorted(s, at)), len(pts) - 1)
        # the light on this turn (larger on some than on others), towards the side that faces the light
        a = pts[i] + across[i] * float(across[i] @ lit) * w[i] * 0.26
        big = 0.75 + 0.45 * abs(math.sin(j * 2.3 + loc["n"] * 1.7))
        c.soft([oval(a[0], a[1], 5.4 * big, 2.8 * big, tilt=math.degrees(math.atan2(d[i][1], d[i][0])), n=14)], HAIR.light,
               alpha=0.95, blur=0.5, clip=inner)
    if loc["cuff"]:
        i = min(max(int(np.searchsorted(s, loc["cuff"] * s[-1])), 1), len(pts) - 2)
        p, t, q = pts[i], d[i], across[i]
        band = soften(ribbon([p - t * 5.5, p + t * 5.5], w[i] + 2.5), 2.5, n=3)
        c.paint([band], GOLD, line=2.2, form=0.3, cel=0.8, core=0.3, rim=0.6, weight=0.3, soft=CRISP)
        for o in (-3.0, 3.0):
            c.stroke([p + t * o - q * w[i] * 0.4, p + t * o + q * w[i] * 0.4], 1.0, GOLD.deep, alpha=0.9)


# ---------------------------------------------------------------- the cape

HEM = 9                                     # tassels along the cape's hem


def cape_parts(pose):
    """The cape behind: the function that puts its points in place (swung by its spring and
    hanging straight), its outline, and the points along its hem (in the body's units)."""
    m = body(pose)
    flare = pose["flare"]
    seated = pose["seated"]
    tall = 0.66 if seated else 1.0
    wide = 1.16 if seated else 1.0
    top = -204.0

    def y_(y):
        return top + (y - top) * tall

    left = [(-50, top), (-78 * wide, y_(-170)), ((-98 - 12 * flare) * wide, y_(-120)),
            ((-112 - 26 * flare) * wide, y_(-72 - 26 * flare))]
    right = [(56, top), (88 * wide, y_(-172)), ((112 + 12 * flare) * wide, y_(-124)),
             ((130 + 26 * flare) * wide, y_(-78 - 26 * flare))]
    (lx, ly), (rx, ry) = left[-1], right[-1]
    hem = []
    for i in range(13):
        u = i / 12
        sag = (20.0 - 16.0 * flare) * tall * math.sin(math.pi * u)
        hem.append((lx + (rx - lx) * u, ly + (ry - ly) * u + sag + 3.5 * math.sin(u * math.pi * 6)))
    root = point(m, (0.0, top))
    off = held(pose["cloak"]) + (hung(pose, "hang_cloak") * 110.0, 0.0)

    def place(points):
        placed = bend(move(m, points), root, off, 150.0, power=1.4)
        placed[:, 1] = np.minimum(placed[:, 1], FLOOR)
        return placed

    outline = np.concatenate([spline(left, closed=False, n=7), spline(hem, closed=False, n=4)[1:-1],
                              spline(right, closed=False, n=7)[::-1]])
    return place, outline, hem


def draw_cape(c, pose):
    place, outline, hem = cape_parts(pose)
    cape = place(outline)
    c.paint([cape], TEAL, form=0.35, cel=0.8, core=0.3, rim=0.9, soft=CRISP)
    inner = [k.inset(cape, LINE)]
    # folds fanning from the shoulders to the hem
    for x0, x1 in ((-40, -84), (-22, -44), (30, 58), (46, 100)):
        y1 = hem[6][1] - 4
        fold = spline([(x0, -196), ((x0 + x1) / 2, (-196 + y1) / 2 - 6), (x1, y1)], closed=False, n=7)
        c.darken([place(ribbon(fold, [2.0, 7.0, 11.0]))], FOLD, alpha=0.85, blur=1.2, clip=inner)
        c.soft([place(ribbon(fold + (9.0, 0.0), [1.0, 3.5, 5.0]))], TEAL.light, alpha=0.4, blur=1.4, clip=inner)
    # the gold border, a thin line inside it, and a curl in each corner
    def within(by):
        """The cape's outline drawn `by` units in towards its middle (its corners stay corners)."""
        mid = np.array((8.0, -136.0))
        away = outline - mid
        return k.closed(mid + away * (1 - by / np.maximum(np.hypot(away[:, 0], away[:, 1]), 1e-9))[:, None])

    c.stroke(place(within(10.0)), 3.6, GOLD.base)
    c.stroke(place(within(7.6)), 1.0, GOLD.deep, alpha=0.8)
    c.stroke(place(within(15.5)), 1.2, GOLD.shadow, alpha=0.9)
    for (hx, hy), side in ((hem[1], 1), (hem[-2], -1)):
        c.stroke(place(curl(hx + side * 12, hy - 30, 10.0, 1.3, 90, side)), 2.0, GOLD.base)
        c.stroke(place(curl(hx + side * 30, hy - 22, 6.5, 1.1, 200, -side)), 1.7, GOLD.base)
    c.cel([cape], core=0.3, soft=CRISP, alpha=0.5)
    # the tassels: a gold drop on a thread, each a little pendulum
    line = place(spline(hem, closed=False, n=4))
    s = lengths(line)
    swing = np.asarray(pose["tassel"], float) + 0.5 * np.asarray(pose["cloak"], float)
    for j in range(HEM):
        at = s[-1] * (0.04 + 0.92 * j / (HEM - 1))
        i = int(np.searchsorted(s, at))
        top = line[min(i, len(line) - 1)]
        top = (top[0], min(top[1], FLOOR - 14.0))
        end, a = hang(top, swing * (0.8 + 0.4 * math.sin(j * 1.9)), 7.0)
        c.stroke([top, end], 1.8, GOLD.edge)
        m = shift(*end) @ turn(a)
        c.paint([move(m, drop_shape(0, -2, 9.0, 13.0))], GOLD, line=1.8, form=0.3, cel=0.8, core=0, rim=0.6,
                weight=0.3, soft=CRISP)
        c.over([move(m, oval(-1.4, 5.0, 1.3, 2.0, n=10))], GOLD.rim)


# ---------------------------------------------------------------- legs

def leg_joints(pose, side):
    """Hip, knee and ankle of one leg, in the whole body's units (side -1 is the leg on the
    left of the picture). The foot is put where the pose says, and the knee bends to reach it."""
    i = 0 if side < 0 else 1
    dx, lift = pose["legs"][i]
    hip = (side * HIP_X + pose["hip"], HIP_Y + hips_drop(pose))
    knee, ankle = k.reach(hip, (side * FOOT[0] + dx, FOOT[1] - lift), THIGH, SHIN, pose["knees"][i])
    return np.array(hip), np.array(knee), np.array(ankle)


def draw_foot(c, m, ankle, toe, angle=0.0):
    """A sandalled foot round the ankle at `ankle`, its toe pointing right (toe 1) or left (-1)."""
    fm = m @ shift(*ankle) @ turn(angle) @ stretch(toe, 1)
    sole = move(fm, soften([(-13, 15), (31, 15), (35, 22), (-14, 22)], [3, 5, 4, 4], n=4))
    foot = move(fm, spline([(-9, -8), (8, -8), (11, 3), (24, 8), (32, 13), (30, 17), (-11, 17), (-12, 6)], n=6))
    c.paint([sole], SOLE, line=2.6, form=0.2, cel=0.7, core=0, rim=0.5, weight=0.4, soft=CRISP)
    c.paint([foot], SKIN, line=2.6, form=0.2, cel=0.8, core=0, rim=0.6, weight=0.4, soft=CRISP)
    inner = [k.inset(foot, 2.2)]
    for strap in ([(-12, -1), (12, -1)], [(7, 1), (16, 17)], [(21, 6), (25, 17)]):
        c.over([move(fm, ribbon(strap, 4.8))], STRAP, clip=inner)


def trouser_leg(hip, knee, ankle):
    """One loose trouser leg, from the hip to where it is gathered at the calf: its shape and
    the calf's place."""
    calf = knee + (ankle - knee) * 0.56
    line = spline([hip, knee, calf], closed=False, n=8)
    return ribbon(line, [46.0, 52.0, 53.0, 46.0, 30.0]), calf


def draw_trousers(c, m, legs):
    """The trousers, drawn as one: `legs` is (hip, knee, ankle, side) for each leg."""
    shapes, calves = [], []
    for hip, knee, ankle, side in legs:
        shape, calf = trouser_leg(hip, knee, ankle)
        shapes.append(move(m, shape))
        calves.append(calf)
    mid = (legs[0][0] + legs[1][0]) / 2
    shapes.append(move(m, oval(mid[0], mid[1] + 2, 39, 25)))
    c.paint(shapes, TROUSER, form=0.3, cel=0.9, core=0.35, rim=0.9, soft=CRISP)
    inner = [k.inset(s, LINE) for s in shapes]
    for (hip, knee, ankle, side), calf in zip(legs, calves):
        d = unit(calf - knee)
        q = np.array([-d[1], d[0]])
        # gold curls embroidered round the knee, a row of dots above the cuff
        c.stroke(move(m, curl(knee[0] + side * 3, knee[1] + 2, 11.0, 1.3, 200, side)), 2.2, PATTERN, alpha=0.95)
        c.stroke(move(m, curl(knee[0] - side * 12, knee[1] + 17, 6.5, 1.1, 20, -side)), 1.8, PATTERN, alpha=0.95)
        c.stroke(move(m, curl(knee[0] + side * 12, knee[1] - 20, 6.0, 1.0, 120, side)), 1.8, PATTERN, alpha=0.9)
        for o in (-13, -6.5, 0, 6.5, 13):
            c.over([move(m, oval(*(calf - d * 12 + q * o), 1.9, 1.9, n=10))], PATTERN, clip=inner)
        # gathers: folds running up from the cuff, and one from the hip
        for o in (-8, 3, 11):
            a = calf - d * 4 + q * o
            c.taper(move(m, [a, a - d * 15 + q * o * 0.5]), 2.2, 0.5, TROUSER.deep, alpha=0.8, clip=inner)
        c.taper(move(m, spline([hip + (side * 4, 6), (hip + knee) / 2 + (side * 9, 0), knee + (side * 13, -6)],
                               closed=False, n=6)), 0.6, 0.6, TROUSER.deep, mid=2.6, alpha=0.7, clip=inner)
        # the cuff the cloth is gathered into: dark, with a gold edge
        cuff = move(m, ribbon([calf - d * 5, calf + d * 5], 30.0))
        c.paint([cuff], BLACK, line=2.6, form=0.2, cel=0.8, core=0, rim=0.6, weight=0.4, soft=CRISP)
        c.stroke(move(m, [calf - d * 1.0 - q * 11.5, calf - d * 1.0 + q * 11.5]), 2.0, GOLD.base)
    c.cel(shapes, core=0.3, soft=CRISP, alpha=0.45)


def draw_legs(c, pose):
    m = whole(pose)
    if pose["seated"]:
        draw_crossed_legs(c, pose)
        return
    legs = []
    for side in (-1, 1):
        hip, knee, ankle = leg_joints(pose, side)
        legs.append((hip, knee, ankle, side))
        i = 0 if side < 0 else 1
        lift = pose["legs"][i][1]
        shin = move(m, capsule(knee + (ankle - knee) * 0.5, ankle, 10.0, 8.5))
        c.paint([shin], SKIN, line=2.8, form=0.2, cel=0.8, core=0, rim=0.6, soft=CRISP)
        toe = pose["toes"][i]
        draw_foot(c, m, ankle, toe, toe * (min(abs(lift), 22.0) * 1.2 + pose["droop"]))
    draw_trousers(c, m, legs)


def draw_crossed_legs(c, pose):
    """Sitting cross-legged: each knee out to its side, each shin folded across in front,
    a foot tucked in under the other knee."""
    m = whole(pose)
    y = HIP_Y + SEAT
    for side in (1, -1):                      # the leg on the left of the picture lies in front
        hip = np.array((side * 20.0, y + 2))
        knee = np.array((side * 78.0, -22.0))
        ankle = np.array((-side * 20.0, -13.0))
        draw_foot(c, m, ankle + (-side * 8, -8), -side, -side * 18.0)
        thigh = move(m, ribbon(spline([hip, (hip + knee) / 2 + (0, -7), knee], closed=False, n=6), [46, 46, 40]))
        shin = move(m, rope(spline([knee + (-side * 4, 2), (knee + ankle) / 2 + (side * 6, 8), ankle], closed=False, n=6),
                            40, 28, tip=True))
        cap = move(m, oval(knee[0] - side * 4, knee[1] - 1, 22, 21))
        c.paint([thigh, shin, cap], TROUSER, form=0.3, cel=0.9, core=0.35, rim=0.9, soft=CRISP)
        inner = [k.inset(s, LINE) for s in (thigh, shin, cap)]
        c.stroke(move(m, curl(knee[0] - side * 12, knee[1] - 2, 11.0, 1.3, 200, side)), 2.2, PATTERN, alpha=0.95)
        c.stroke(move(m, curl(knee[0] - side * 34, knee[1] + 8, 6.5, 1.1, 20, -side)), 1.8, PATTERN, alpha=0.95)
        d = unit(ankle - knee)
        q = np.array([-d[1], d[0]])
        for o in (-9, -3, 3, 9):
            c.over([move(m, oval(*(ankle - d * 14 + q * o), 1.9, 1.9, n=10))], PATTERN, clip=inner)
        c.taper(move(m, spline([hip + (side * 10, -8), (hip + knee) / 2 + (0, -1), knee + (-side * 22, 6)],
                               closed=False, n=6)), 0.6, 0.6, TROUSER.deep, mid=2.6, alpha=0.8, clip=inner)
    lap = move(m, oval(0, y + 4, 40, 22))
    c.paint([lap], TROUSER, form=0.3, cel=0.6, core=0, rim=0, soft=CRISP)


# ---------------------------------------------------------------- body

def draw_torso(c, pose):
    m = body(pose)
    hm = head(pose)
    neck = move(m, capsule((0, -226), (0, -202), 13.5))
    c.paint([neck], SKIN, form=0.2, cel=0.8, core=0, rim=0.5, soft=CRISP)
    c.darken([move(hm, oval(4, 100, 40, 15))], ON_SKIN, alpha=0.95, blur=2.0, clip=[neck])
    # the black sleeveless top, a strip of teal between two gold lines down its front
    top = move(m, soften([(-43, -208), (43, -208), (40, -170), (35, -126), (-35, -126), (-40, -170)],
                         [16, 16, 6, 5, 5, 6], n=6))
    c.paint([top], BLACK, form=0.3, cel=0.9, core=0.35, rim=0.9, soft=CRISP)
    inner = [k.inset(top, LINE)]
    c.over([move(m, ribbon([(8, -206), (6, -126)], 11.0))], TEAL.shadow, clip=inner)
    for x in (2.5, 13.5):
        c.stroke(move(m, [(x, -206), (x - 2, -126)]), 1.8, GOLD.base)
    for y in range(-190, -130, 12):
        c.over([move(m, oval(8 - (y + 206) * 0.025, y, 2.0, 2.0, n=10))], GOLD.light, clip=inner)
    c.cel([top], core=0.3, soft=CRISP, alpha=0.5)
    # its collar, standing at the neck, edged with gold
    for side in (-1, 1):
        collar = move(m, soften([(side * 4, -200), (side * 17, -222), (side * 27, -216), (side * 20, -196)], 3, n=3))
        c.paint([collar], BLACK, line=2.2, form=0.2, cel=0.7, core=0, rim=0.5, weight=0.3, soft=CRISP)
        c.stroke(move(m, [(side * 5.5, -201), (side * 17.5, -220)]), 1.6, GOLD.base)


def draw_sash(c, pose):
    """The rust-red sash and its knot, the teal tail of the tunic hanging in front, and the
    beaded cord with its charms: a blue gem and little bells."""
    m = body(pose)
    lean = hung(pose, "hang_charm")
    swing = held(pose["sash"]) + (lean * 30.0, 0.0)
    # the tunic's tail: teal, pointed, edged with gold (sitting, it lies in the lap)
    root = point(m, (18, -126))
    tail = soften([(4, -128), (33, -128), (37, -86), (21, -70), (5, -86)], [2, 2, 5, 4, 5], n=4)
    if pose["seated"]:
        tail = move(stretch(1.0, 0.6, about=(18, -128)), tail)
    tail_w = bend(move(m, tail), root, swing, 48.0)
    c.paint([tail_w], TEAL, line=2.8, form=0.3, cel=0.8, core=0.3, rim=0.8, soft=CRISP)
    c.stroke(bend(move(m, k.closed(k.inset(tail, 6.0))), root, swing, 48.0), 2.2, GOLD.base)
    if not pose["seated"]:
        c.stroke(bend(move(m, curl(20, -92, 6.0, 1.2, 180, 1)), root, swing, 48.0), 1.6, GOLD.base)
    # the sash
    band = move(m, soften([(-38, -146), (38, -146), (40, -122), (-40, -122)], 6, n=4))
    c.paint([band], SASH, form=0.3, cel=0.9, core=0.3, rim=0.8, soft=CRISP)
    for y0, y1 in ((-139, -137), (-131, -130)):
        c.taper(move(m, spline([(-36, y0), (0, y1 + 2), (36, y0)], closed=False, n=6)), 0.6, 0.6, SASH.deep, mid=2.2,
                alpha=0.8, clip=[k.inset(band, LINE)])
    # its knot on the hip, and two ends that swing
    knot = point(m, (33, -134))
    for dx, dy, wd in ((2, 34, 9.0), (13, 28, 8.0)):
        end = spline([(0, 0), (dx * 0.3, dy * 0.4), (dx, dy)], closed=False, n=6)
        end = bend(end + knot, knot, swing, 36.0)
        c.paint([rope(end, wd, wd + 3.0, tip=False)], SASH, line=2.2, form=0.2, cel=0.8, core=0, rim=0.6, weight=0.3,
                soft=CRISP)
    c.paint([oval(knot[0], knot[1], 8.0, 7.0)], SASH, line=2.4, form=0.3, cel=0.8, core=0, rim=0.6, soft=CRISP)
    # the cord, slung under the sash, with green beads along it
    cord = move(m, spline([(-38, -126), (-14, -113), (12, -112), (38, -124)], closed=False, n=8))
    c.stroke(cord, 4.6, INK)
    c.stroke(cord, 2.6, CORD)
    for (x, y) in k.along(cord, 9.0)[0][1::2]:
        c.over([oval(x, y, 2.6, 2.6, n=12)], BEAD)
    # the charms, each a pendulum on its own thread
    charm = np.asarray(pose["charm"], float) + (lean * 14.0, 0.0)
    for x, long_, kind, w in ((2, 9.0, "bell", 0.8), (14, 13.0, "gem", 1.0), (25, 8.0, "bell", 1.15),
                              (-9, 12.0 if pose["seated"] else 30.0, "silver", 1.3)):
        top = point(m, (x, -112.5 - 0.012 * (x - 6) ** 2))
        end, a = hang(top, charm * w, long_)
        c.stroke([top, end], 1.5, INK if kind != "silver" else (150, 154, 170))
        hm_ = shift(*end) @ turn(a)
        if kind == "gem":
            c.paint([move(hm_, drop_shape(0, -2, 11.0, 15.0))], GEM, line=2.0, form=0.4, cel=0.8, core=0.3, rim=0.8,
                    weight=0.3, soft=CRISP)
            c.over([move(hm_, oval(-1.6, 4.5, 1.6, 2.6, tilt=20, n=10))], (255, 255, 255), alpha=0.95)
        else:
            tone = GOLD if kind == "bell" else SILVER
            bell = move(hm_, spline([(0, -2), (4.4, 1), (5.6, 7), (4.2, 10), (-4.2, 10), (-5.6, 7), (-4.4, 1)], n=5))
            c.paint([bell], tone, line=1.9, form=0.3, cel=0.8, core=0, rim=0.6, weight=0.3, soft=CRISP)
            c.stroke(move(hm_, [(-3.2, 7.2), (3.2, 7.2)]), 1.2, tone.edge, alpha=0.9)
            c.over([move(hm_, oval(-1.6, 2.6, 1.1, 1.6, n=8))], tone.rim)


def draw_cowl(c, pose):
    """The cloak round the shoulders: a deep fold of teal, edged with gold."""
    m = body(pose)
    hm = head(pose)
    cowl = move(m, spline([(-66, -190), (-52, -214), (-27, -229), (-15, -212), (0, -203), (15, -212), (27, -229),
                           (52, -214), (68, -190), (50, -175), (17, -165), (-11, -163), (-42, -172)], n=6))
    c.paint([cowl], TEAL, form=0.35, cel=0.9, core=0.3, rim=0.9, soft=CRISP)
    inner = [k.inset(cowl, LINE)]
    # the fold where it is thrown across, and the shadow under it
    fold = spline([(50, -216), (20, -196), (-14, -184), (-50, -186)], closed=False, n=8)
    c.darken([move(m, ribbon(fold + (0, 5), [3.0, 9.0, 10.0, 4.0]))], FOLD, alpha=0.9, blur=1.0, clip=inner)
    c.taper(move(m, fold), 1.0, 1.0, TEAL.edge, mid=2.4, alpha=0.85, clip=inner)
    c.soft([move(m, ribbon(fold + (-2, -6), [1.0, 4.5, 4.0, 1.0]))], TEAL.light, alpha=0.55, blur=1.2, clip=inner)
    # gold along its lower edge, and a row of little diamonds above
    edge = spline([(63, -188), (48, -180), (17, -170.5), (-11, -168.5), (-41, -177), (-61, -189)], closed=False, n=8)
    c.stroke(move(m, edge), 3.2, GOLD.base)
    c.stroke(move(m, offset_line(edge, -1.9)), 0.9, GOLD.deep, alpha=0.8)
    spots, angles = k.along(offset_line(edge, 6.5), 9.5)
    for (x, y), a in zip(spots, angles):
        c.over([move(m, move(shift(x, y) @ turn(a), [(-3.0, 0), (0, -2.4), (3.0, 0), (0, 2.4)]))], GOLD.base, clip=inner)
    c.cel([cowl], core=0.3, soft=CRISP, alpha=0.45)
    # the shadow the head casts on the shoulders
    c.darken([move(hm, oval(6, 104, 76, 20))], (176, 160, 196), alpha=0.6, blur=4.0, clip=[cowl])


# ---------------------------------------------------------------- arms

def arm_targets(pose):
    """Where the hands are: one on the strings, one on the neck (in the body's units)."""
    lm_ = lute_m(pose)
    inv = np.linalg.inv(body(pose))
    strum = pose["strum"]
    on_strings = np.array(point(inv @ lm_, (2 + 3 * strum, 6 + 17 * strum)))
    fx_, fy_, far = pose["fling"]
    on_strings = tuple(on_strings + (np.array((fx_, fy_)) - on_strings) * far)
    on_neck = point(inv @ lm_, (150 + pose["fret"], 3))
    return on_strings, on_neck


def arm_joints(pose, side):
    """Shoulder, elbow and hand of one arm, in the body's units: the hand on the strings (side
    -1) or on the neck (side 1)."""
    shoulder = (side * SHOULDER_X, SHOULDER_Y)
    strings, neck = arm_targets(pose)
    target = strings if side < 0 else neck
    elbow, hand = k.reach(shoulder, target, UPPER, FORE, 0.9 if side < 0 else 1.0)
    return np.array(shoulder), np.array(elbow), np.array(hand)


def draw_upper_arm(c, pose, side):
    """The bare arm above the elbow; on the strumming arm, a band of engraved silver."""
    m = body(pose)
    shoulder, elbow, _ = arm_joints(pose, side)
    arm = move(m, capsule(shoulder, elbow, 13.5, 12.0))
    c.paint([arm], SKIN, form=0.25, cel=0.9, core=0.3, rim=0.8, soft=CRISP)
    if side < 0:
        u = unit(elbow - shoulder)
        q = np.array([-u[1], u[0]])
        at = shoulder + u * 27
        band = move(m, ribbon([at - q * 14.5, at + q * 14.5], 9.0))
        c.paint([band], SILVER, line=2.2, form=0.3, cel=0.8, core=0, rim=0.6, weight=0.3, soft=CRISP)
        c.stroke(move(m, [at - q * 11, at + q * 11]), 1.1, ENGRAVED, alpha=0.9)


def draw_forearm(c, pose, side):
    """The arm below the elbow in its silver bracer, and the palm of its black glove."""
    m = body(pose)
    _, elbow, hand = arm_joints(pose, side)
    d = unit(hand - elbow)
    p = np.array([-d[1], d[0]])
    wrist = hand - d * 9
    c.paint([move(m, capsule(elbow, wrist, 12.0, 10.5))], SKIN, form=0.25, cel=0.9, core=0.3, rim=0.8, soft=CRISP)
    # the bracer: silver, a dark line cut along each edge, a scroll between
    a, b = elbow + d * 11, wrist + d * 1
    bracer = move(m, ribbon([a, b], [27.0, 24.0]))
    c.paint([bracer], SILVER, line=2.4, form=0.35, cel=0.9, core=0.3, rim=0.8, soft=CRISP)
    inner = [k.inset(bracer, 2.4)]
    for at, half in ((a + d * 3.4, 12.0), (b - d * 3.4, 10.5)):
        c.stroke(move(m, [at - p * half, at + p * half]), 1.2, ENGRAVED, alpha=0.9)
    mid = (a + b) / 2
    c.stroke(move(m, curl(mid[0], mid[1], 4.6, 1.1, 30, 1, n=14)), 1.2, ENGRAVED, alpha=0.9)
    c.soft([move(m, ribbon([a + d * 5 - p * 6.5 * side, b - d * 5 - p * 5.5 * side], 3.0))], (255, 255, 255), alpha=0.75,
           blur=0.6, clip=inner)
    # the glove's palm
    palm = [move(m, oval(hand[0], hand[1], HAND_R, HAND_R * 0.92)), move(m, ribbon([wrist - d * 1, hand], 20.0))]
    c.paint(palm, BLACK, line=2.6, form=0.25, cel=0.8, core=0, rim=0.7, soft=CRISP)


def draw_fingers(c, pose, side):
    """The bare fingers past the end of the glove: curled over the lute's neck (side 1), or
    brushing the strings (side -1)."""
    if side > 0:
        lm_ = lute_m(pose)
        x = 150 + pose["fret"]
        tips = [move(lm_, oval(x - 10 + 6.6 * i, -6.5 - (1 if i in (1, 2) else 0), 4.3, 5.6, tilt=8, n=14)) for i in range(4)]
        c.paint(tips, SKIN, line=2.2, form=0.2, cel=0.6, core=0, rim=0.6, weight=0.3, soft=CRISP)
        return
    m = body(pose)
    _, elbow, hand = arm_joints(pose, side)
    d = unit(hand - elbow)
    p = np.array([-d[1], d[0]])
    flick = pose["flick"]
    a = math.radians(26 * flick)
    d2 = d * math.cos(a) + p * math.sin(a)                 # the fingers flick as the hand strums
    tips = [move(m, capsule(hand + d * 6 + p * o, hand + d * 6 + p * o + d2 * (9.5 - abs(o) * 0.25), 4.2, 3.8, n=8))
            for o in (-7.5, -2.5, 2.5, 7.5)]
    thumb = move(m, capsule(hand - p * 9 - d * 2, hand - p * 13 + d * 7, 4.4, 3.8, n=8))
    c.paint(tips + [thumb], SKIN, line=2.2, form=0.2, cel=0.6, core=0, rim=0.6, weight=0.3, soft=CRISP)


# ---------------------------------------------------------------- the lute

LUTE_BODY = [(-66, 0), (-60, -33), (-36, -49), (-4, -48), (26, -34), (48, -17), (62, -8), (62, 8), (48, 17), (26, 34),
             (-4, 48), (-36, 49), (-60, 33)]
NUT = 178.0                                 # where the neck ends and the pegbox begins


def draw_lute(c, pose):
    m = lute_m(pose)
    body_ = spline(LUTE_BODY, n=10)
    # its shadow on Lark
    c.darken([move(m, body_) + (8, 10)], (170, 150, 190), alpha=0.5, blur=4.0)
    # the pegbox, bent back a little, its scroll, and three pegs on each side
    pm = m @ shift(NUT - 2, 0) @ turn(-9)
    for i in range(3):
        x = 11 + 11 * i
        for side in (-1, 1):
            stem = move(pm, ribbon([(x, side * 6), (x + 1.5, side * 15)], 3.4))
            knob = move(pm, oval(x + 2, side * 17.5, 5.0, 4.2, tilt=side * 10))
            c.paint([stem, knob], PEG, line=1.9, form=0.2, cel=0.7, core=0, rim=0.5, weight=0.3, soft=CRISP)
    pegbox = move(pm, spline([(0, -9), (20, -10.5), (38, -9.5), (47, -11), (54, -4), (51, 5), (42, 8), (36, 9.5),
                              (20, 10.5), (0, 9)], n=5))
    c.paint([pegbox], NECK, line=2.6, form=0.3, cel=0.8, core=0.3, rim=0.7, soft=CRISP)
    c.stroke(move(pm, curl(45.5, -2.5, 4.6, 1.1, 150, 1, n=12)), 1.3, NECK.deep)
    for i in range(3):
        for side in (-1, 1):
            c.over([move(pm, oval(11 + 11 * i, side * 4.6, 1.5, 1.5, n=8))], GOLD.base)
    # the neck, its fingerboard, frets and the dots set in it
    neck = move(m, soften([(54, -8.6), (NUT, -7.4), (NUT, 7.4), (54, 8.6)], 2, n=3))
    c.paint([neck], NECK, line=2.6, form=0.2, cel=0.8, core=0, rim=0.7, soft=CRISP)
    c.over([move(m, soften([(60, -5.6), (NUT - 1, -5.0), (NUT - 1, 5.0), (60, 5.6)], 1.5, n=3))], NECK.deep, alpha=0.85)
    for x in (78, 98, 116, 132, 146, 158, 168):
        c.stroke(move(m, [(x, -5.4), (x, 5.4)]), 1.3, FRET)
    for x in (88, 124):
        c.over([move(m, oval(x, 0, 1.7, 1.7, n=10))], FRET)
    c.stroke(move(m, [(NUT - 1, -6.4), (NUT - 1, 6.4)]), 2.6, PEG.base)
    # the bowl behind, its ribs showing round the edge
    bowl = move(m, body_ * 1.02 + (-3, 8))
    c.paint([bowl], BOWL, line=3.0, form=0.2, cel=0.8, core=0.3, rim=0.6, soft=CRISP)
    lower = body_[body_[:, 1] > 6]
    lower = lower[np.argsort(lower[:, 0])]
    for f in (0.4, 0.75):
        c.taper(move(m, lower * 1.02 + (-3 * f, 8 * f)), 1.1, 1.1, BOWL.deep, mid=1.7, alpha=0.9, clip=[k.inset(bowl, 1.5)])
    # the face: honey-gold wood with a grain, and a dark binding round its edge
    face = move(m, body_)
    c.paint([face], WOOD, line=3.0, form=0.35, cel=0, core=0, rim=0.8)
    inside = [move(m, k.inset(body_, 3.0))]
    for i, y in enumerate(range(-42, 46, 9)):
        grain = [(x, y + 1.6 * math.sin(x / 17 + i)) for x in range(-70, 66, 6)]
        c.taper(move(m, grain), 0.8, 0.8, WOOD.shadow, mid=1.3, alpha=0.3, clip=inside)
    c.stroke(move(m, k.closed(k.inset(body_, 5.2))), 4.4, BINDING)
    c.stroke(move(m, k.closed(k.inset(body_, 8.6))), 1.1, GOLD.light, alpha=0.9)
    # scrolls let into the wood below the bridge, and a leaf each side of the rosette
    for cx, cy, r, st, sd in ((-38, 24, 9.0, 150, 1), (-22, 32, 6.0, 330, -1), (-38, -24, 9.0, 210, -1),
                              (-22, -32, 6.0, 30, 1)):
        c.stroke(move(m, curl(cx, cy, r, 1.25, st, sd, n=16)), 1.9, INLAY, alpha=0.95)
    # the rosette: a carved knot of gold over a dark hole, in a ring of gold
    hole = move(m, oval(12, 0, 16.5, 16.5))
    c.over([move(m, oval(12, 0, 21.0, 21.0))], WOOD.shadow, alpha=0.7)
    c.over([hole], (58, 30, 26))
    c.soft([move(m, oval(8, -5, 13, 12))], (30, 14, 14), alpha=0.6, blur=1.5, clip=[hole])
    for r0 in (0, 45):
        knot = [(12 + 14.5 * math.cos(math.radians(r0 + 90 * j)), 14.5 * math.sin(math.radians(r0 + 90 * j)))
                for j in range(4)]
        c.stroke(move(m, knot + [knot[0]]), 1.7, GOLD.light)
    c.stroke(move(m, arc(12, 0, 6.0, 6.0, 0, 360, n=24)), 1.5, GOLD.light)
    c.stroke(move(m, arc(12, 0, 18.4, 18.4, 0, 360, n=48)), 2.6, GOLD.base)
    c.stroke(move(m, arc(12, 0, 21.0, 21.0, 0, 360, n=48)), 1.0, BINDING)
    # the bridge, and the strings running from it up the neck
    bridge = move(m, spline([(-49, -19), (-42, -18), (-40, -9), (-41, 9), (-42, 18), (-49, 19), (-47, 0)], n=4))
    c.paint([bridge], NECK, line=1.9, form=0, cel=0.7, core=0, rim=0.5, weight=0.3, soft=CRISP)
    for s in (-4.8, -1.6, 1.6, 4.8):
        c.stroke(move(m, [(-44, s), (NUT, s * 0.8)]), 0.95, STRING)
        c.stroke(move(m, [(-12, s * 0.97), (40, s * 0.92)]), 1.3, (255, 255, 255), alpha=0.5)
    # the light on its varnish, and its shading
    c.soft([move(m, ribbon(spline([(-56, -22), (-38, -38), (-10, -41)], closed=False, n=8), [1.0, 5.0, 1.0]))],
           (255, 250, 230), alpha=0.9, blur=0.6, clip=inside)
    c.soft([move(m, oval(34, -22, 5.5, 2.2, tilt=-32))], (255, 250, 230), alpha=0.65, blur=0.8, clip=inside)
    c.cel([face], alpha=0.85, core=0.3, soft=CRISP)


# ---------------------------------------------------------------- the head

def face_of(pose):
    """Where the features are, for the way the face is turned."""
    return k.Face(eye_x=38.0, eye_y=15.0, eye_rx=19.5, eye_ry=22.5, turned=pose["face"], mouth_y=58.0, brow_y=-16.0,
                  blush=(60.0, 45.0, 13.0, 7.0), skin=SKIN.base, skin_shadow=SKIN.shadow,
                  iris=((152, 78, 12), (255, 198, 62)), glint=(255, 218, 104), pupil=(48, 22, 10), lash=LASH,
                  cheek=(222, 86, 62), brow=LASH, mouth_in=MOUTH, tongue=TONGUE, flicks=1)


def draw_brows(c, m, f, brows):
    """Bold brows: "bold" (sure of itself: the inner ends low), "up" (surprised), "frown"
    (set), "soft" (lost in a song: the inner ends raised)."""
    if not brows:
        return
    for side in (-1, 1):
        cx, y = side * f.eye_x + f.turned, f.brow_y
        if brows == "up":
            pts = [(cx - side * 15, y - 7), (cx, y - 14), (cx + side * 17, y - 8)]
        elif brows == "frown":
            pts = [(cx - side * 16, y + 8), (cx, y), (cx + side * 17, y - 6)]
        elif brows == "soft":
            pts = [(cx - side * 15, y - 9), (cx, y - 8), (cx + side * 17, y - 1)]
        else:
            pts = [(cx - side * 17, y + 5), (cx - side * 2, y - 4), (cx + side * 19, y - 5)]
        c.taper(move(m, spline(pts, closed=False, n=6)), 9.0, 2.8, f.brow)


def draw_mouth(c, m, f, mouth, open_=1.0):
    """The mouth: "grin" (all teeth, one corner higher), "smile", "smirk", "firm", "sing", "open"
    (laughing), "shout", "o"."""
    x, y = f.turned * 0.9 - 1, f.mouth_y
    line = (48, 20, 24)
    if mouth == "smile":
        c.taper(move(m, spline([(x - 19, y - 5), (x - 8, y + 4), (x + 8, y + 4.5), (x + 21, y - 7)], closed=False, n=7)),
                2.2, 2.2, line, mid=3.8)
        return
    if mouth == "smirk":
        c.taper(move(m, spline([(x - 15, y + 1), (x - 2, y + 4), (x + 12, y), (x + 20, y - 8)], closed=False, n=7)),
                2.2, 2.2, line, mid=3.8)
        return
    if mouth == "firm":
        c.taper(move(m, [(x - 12, y + 2), (x, y), (x + 12, y + 1)]), 2.2, 2.2, line, mid=3.6)
        return
    teeth_only = mouth == "grin"
    if mouth == "grin":
        shape = spline([(x - 23, y - 8), (x - 9, y - 4), (x + 8, y - 4), (x + 24, y - 11), (x + 19, y + 4 * open_),
                        (x + 7, y + 11 * open_), (x - 8, y + 11 * open_), (x - 19, y + 3 * open_)], n=7)
    elif mouth == "o":
        shape = oval(x, y + 2, 6.5, 7.5 * open_)
    elif mouth == "sing":
        shape = spline([(x - 12, y - 6), (x, y - 8), (x + 12, y - 6), (x + 11, y + 8 * open_), (x, y + 15 * open_),
                        (x - 11, y + 8 * open_)], n=8)
    elif mouth == "shout":
        shape = spline([(x - 21, y - 9), (x, y - 7), (x + 21, y - 10), (x + 15, y + 12 * open_), (x, y + 19 * open_),
                        (x - 15, y + 12 * open_)], n=8)
    else:  # "open": a laugh, flat on top
        shape = spline([(x - 21, y - 7), (x, y - 5), (x + 22, y - 9), (x + 14, y + 9 * open_), (x, y + 14 * open_),
                        (x - 14, y + 9 * open_)], n=8)
    c.paint([move(m, shape)], T(TEETH if teeth_only else MOUTH, edge=line), line=2.4, form=0, cel=0, core=0, rim=0,
            weight=0.3)
    inner = [move(m, k.inset(shape, 2.4))]
    if teeth_only:
        # the line where the teeth meet, and the shade at the corners of the mouth
        c.taper(move(m, spline([(x - 20, y - 1), (x - 6, y + 3.5), (x + 8, y + 3.5), (x + 21, y - 3)], closed=False, n=7)),
                0.8, 0.8, (176, 150, 150), mid=1.5, clip=inner)
        for cx in (x - 22, x + 23):
            c.soft([move(m, oval(cx, y - 2, 5, 9))], (190, 160, 160), alpha=0.7, blur=1.2, clip=inner)
        return
    if mouth != "o":
        c.over([move(m, oval(x + 1, y + 13 * open_, 11, 7 * open_))], TONGUE, clip=inner)
        c.over([move(m, [(x - 24, y - 12), (x + 24, y - 12), (x + 24, y - 1.5), (x - 24, y - 1.5)])], TEETH, clip=inner)
    c.darken([move(m, [(x - 24, y - 12), (x + 24, y - 12), (x + 24, y - 4), (x - 24, y - 4)])], (150, 110, 120),
             alpha=0.3, blur=1.0, clip=inner)


def band_shapes(pose):
    """The headband's move (in the head's units), the line along its middle, and its shape."""
    dx, dy, a = pose["band"]
    bm = shift(dx, dy) @ turn(a)
    mid = move(bm, spline([(-99, -24), (-66, -42), (-4, -51), (62, -43), (99, -25)], closed=False, n=8))
    return mid, ribbon(mid, 22.0)


def draw_ear(c, pose):
    m = head(pose)
    ear = move(m, oval(93, 20, 12.5, 17.5, tilt=8))
    c.paint([ear], SKIN, line=2.8, form=0.2, cel=0.7, core=0, rim=0.6, soft=CRISP)
    c.over([move(m, spline([(92, 10), (98, 16), (97, 26), (91, 29), (93, 20)], n=4))], SKIN.shadow)


def draw_earrings(c, pose):
    """A gold drop in each ear: a ring, a diamond and a bead, each a little pendulum."""
    m = head(pose)
    lean = hung(pose, "hang_ear")
    for (x, y), w in (((-93, 48), 1.25), ((98, 35), 1.0)):
        root = point(m, (x, y))
        swing = np.asarray(pose["ear"], float) * w + (lean * 12.0, 0.0)
        end, a = hang(root, swing, 6.0, gravity=14.0)
        c.stroke(arc(root[0], root[1] + 2.5, 4.2, 4.2, 0, 360, n=18), 2.0, GOLD.edge)
        c.stroke(arc(root[0], root[1] + 2.5, 4.2, 4.2, 0, 360, n=18), 1.1, GOLD.base)
        dm = shift(*end) @ turn(a)
        drop = move(dm, [(0, 0), (6.6, 9.5), (0, 20), (-6.6, 9.5)])
        bead = move(dm, oval(0, 23.5, 3.2, 3.2, n=12))
        c.paint([drop, bead], GOLD, line=1.9, form=0.3, cel=0.8, core=0, rim=0.6, weight=0.3, soft=CRISP)
        c.over([move(dm, oval(-1.5, 7.0, 1.2, 2.4, tilt=20, n=8))], GOLD.rim)


def draw_face(c, pose, shadows):
    """The face. `shadows` are the shapes (the headband, the locs in front) that shade it."""
    m = head(pose)
    f = face_of(pose)
    face = move(m, head_shape())
    c.paint([face], SKIN, form=0.2, cel=0.55, core=0, rim=0.8, weight=0.5, soft=CRISP)
    c.soft([move(m, oval(-34 + f.turned, -6, 34, 26))], SKIN.light, alpha=0.35, blur=9.0, clip=[face])
    c.darken([s + (4, 10) for s in shadows], ON_SKIN, alpha=0.9, blur=1.4, clip=[face])
    # a warm flush on the cheeks, and two beauty spots under each eye
    k.draw_blush(c, m, f, pose["blush"] * 0.55, lines=False)
    for side in (-1, 1):
        for dx, dy in ((0, 0), (5.5, 2.5)):
            c.over([move(m, oval(side * (f.eye_x + 14 + dx) + f.turned, 42 + dy, 1.5, 1.5, n=8))], SKIN.deep, alpha=0.8)
    eyes = pose["eyes"]
    for side, state in ((-1, eyes[0]), (1, eyes[1])):
        k.draw_eye(c, m, f, side, state, pose["look"])
    # a hint of a nose
    nx, ny = f.turned * 1.1 + 1, f.mouth_y - 21
    c.soft([move(m, oval(nx + 2, ny + 1, 3.6, 2.5))], SKIN.deep, alpha=0.85, blur=0.8)
    c.over([move(m, oval(nx - 2, ny - 2.2, 1.9, 1.3))], SKIN.rim, alpha=0.7)
    draw_mouth(c, m, f, pose["mouth"], pose["open"])
    draw_brows(c, m, f, pose["brows"])


def draw_band(c, pose):
    """The headband: silver, a line cut along each edge, a running scroll between them and a
    diamond in the middle."""
    m = head(pose)
    mid, band = band_shapes(pose)
    bd = move(m, band)
    c.paint([bd], SILVER, line=2.8, form=0.4, cel=0.8, core=0.3, rim=0.8, soft=CRISP)
    inner = [k.inset(bd, 2.8)]
    for by in (-7.2, 7.2):
        c.stroke(move(m, offset_line(mid, by)), 1.3, ENGRAVED, alpha=0.95)
    spots, angles = k.along(mid, 17.0)
    centre = len(spots) // 2
    for j, ((x, y), a) in enumerate(zip(spots, angles)):
        sm = m @ shift(x, y) @ turn(a)
        if j == centre:
            c.over([move(sm, [(-6.5, 0), (0, -5.2), (6.5, 0), (0, 5.2)])], ENGRAVED, clip=inner)
            c.over([move(sm, [(-3.4, 0), (0, -2.7), (3.4, 0), (0, 2.7)])], SILVER.light, clip=inner)
        else:
            c.stroke(move(sm, curl(0, 0, 4.6, 1.0, 180 if j % 2 else 0, 1 if j < centre else -1, n=12)), 1.3, ENGRAVED,
                     alpha=0.95)
    # the shine of polished metal
    c.soft([move(m, ribbon(offset_line(mid, 3.6)[5:15], [0.5, 3.4, 0.5]))], (255, 255, 255), alpha=0.9, blur=0.5, clip=inner)
    c.soft([move(m, ribbon(offset_line(mid, 3.6)[23:30], [0.5, 2.6, 0.5]))], (255, 255, 255), alpha=0.7, blur=0.5, clip=inner)


def draw_head(c, pose, locs):
    """The whole head but for the locs behind it: hair, ear, face, headband, the pile of locs
    on top, the ones that fall in front, and the earrings."""
    m = head(pose)
    base = move(m, spline([(0, -150), (84, -128), (126, -66), (124, 4), (104, 50), (66, 70), (-66, 70), (-104, 50),
                           (-124, 4), (-126, -66), (-84, -128)], n=8))
    c.paint([base], UNDER, form=0.2, cel=0.6, core=0, rim=0, soft=CRISP)
    draw_ear(c, pose)
    _, band = band_shapes(pose)
    front = [loc for loc in locs if loc["layer"] == "front"]
    draw_face(c, pose, [move(m, band)] + [loc["shape"] for loc in front])
    # the hair above the headband
    cap = move(m, spline([(-100, -30), (-106, -82), (-72, -130), (0, -148), (72, -130), (106, -82), (100, -32),
                          (62, -50), (-2, -58), (-66, -48)], n=8))
    c.paint([cap], UNDER, form=0, cel=0, core=0, rim=0)
    draw_band(c, pose)
    for layer in ("side", "dome", "front", "pile"):
        for loc in locs:
            if loc["layer"] == layer:
                draw_loc(c, loc)
    draw_earrings(c, pose)


def render(pose):
    """The pose, drawn."""
    pose = {**DEFAULT, **pose}
    c = k.Canvas()
    locs = locs_placed(pose)
    draw_cape(c, pose)
    for loc in locs:
        if loc["layer"] == "back":
            draw_loc(c, loc)
    draw_legs(c, pose)
    draw_torso(c, pose)
    draw_sash(c, pose)
    draw_upper_arm(c, pose, 1)
    draw_upper_arm(c, pose, -1)
    draw_cowl(c, pose)
    draw_head(c, pose, locs)
    draw_forearm(c, pose, 1)                # the palm on the neck lies behind it, the fingers over it
    draw_lute(c, pose)
    draw_fingers(c, pose, 1)
    draw_forearm(c, pose, -1)               # the strumming arm lies over the lute
    draw_fingers(c, pose, -1)
    k.draw_fx(c, pose["fx"])
    return c.finish()


# ---------------------------------------------------------------- movement

SPRINGS = [
    # key, what it hangs from, how fast it swings back (per second), how soon it settles,
    # how hard Lark's movement throws it about, and how far it may go (units)
    ("locs", lambda p: point(head(p), (-112.0, 30.0)), 1.9, 0.30, 1.1, 46.0),
    ("locs2", lambda p: point(head(p), (112.0, 20.0)), 2.3, 0.27, 1.1, 42.0),
    ("top", lambda p: point(head(p), (0.0, -150.0)), 3.4, 0.30, 0.6, 14.0),
    ("cloak", lambda p: point(body(p), (0.0, -90.0)), 1.5, 0.36, 1.3, 60.0),
    ("tassel", lambda p: point(body(p), (0.0, -56.0)), 2.7, 0.20, 1.1, 22.0),
    ("ear", lambda p: point(head(p), (96.0, 36.0)), 3.1, 0.18, 0.7, 9.0),
    ("charm", lambda p: point(body(p), (14.0, -112.0)), 2.5, 0.20, 0.7, 18.0),
    ("sash", lambda p: point(body(p), (24.0, -110.0)), 1.9, 0.30, 0.8, 26.0),
]

BEAT = 0.5                                   # one beat at the app's usual 120 beats a minute
OPEN, HAPPY, WIDE, CLOSED = (LIDS, LIDS), ("happy", "happy"), ("wide", "wide"), ("closed", "closed")
NOTES_AT = (128.0, -236.0)                   # where the notes leave the lute, by its pegs, standing


def strum_at(u, sharp=0.75):
    """The strumming hand through one strum: struck at u = 0 (from above the strings to below),
    drawn back up for the next by u = `sharp`."""
    return 1 - 2 * smooth(min(u / sharp, 1.0))


def idle(t):
    """Stands about with the lute: the weight shifting from foot to foot, blinks, a glance
    aside, and now and then a little riff, sung along to with a tapping foot."""
    eyes = blink(t, 1.0) or blink(t, 4.9) or OPEN
    shift_ = math.sin(2 * math.pi * t / 6.0)
    glance = bump(t, 1.5, 0.25, 0.8, 0.3)
    riff = bump(t, 2.9, 0.15, 1.5, 0.3)
    beat = 0.38
    u = ((t - 2.9) / beat) % 1.0 if 2.9 <= t < 4.5 else 1.0
    bob = riff * k.kick(t - 2.9, beat, 5.0) if t >= 2.9 else 0.0
    pose = dict(eyes=eyes, look=(0.8 * glance, 0.0), face=-5 + 7 * glance,
                hip=5 * shift_, sway=-2.0 * shift_ + 3 * riff * math.sin(2 * math.pi * t / (2 * beat)),
                tilt=2.5 * math.sin(2 * math.pi * t / 6.0 + 0.7) + 5 * glance + 4 * riff * math.sin(2 * math.pi * t / (2 * beat)),
                crouch=0.04 + 0.03 * math.sin(2 * math.pi * t / 3.0) + 0.1 * bob, nod=3 * bob,
                legs=((0.0, 0.0), (0.0, 7 * riff * max(0.0, math.sin(2 * math.pi * (t - 2.9) / beat + 2.4)))),
                strum=strum_at(u) * riff - 0.6 * (1 - riff), flick=0.7 * riff * (1 - u),
                fret=-9 * riff * (int(t / (2 * beat)) % 2))
    if riff > 0.5:
        pose.update(eyes=HAPPY if (t % (2 * beat)) < 0.5 else eyes, mouth="sing" if (t % beat) < 0.25 else "open", open=0.85,
                    fx=notes_rising(t - 2.9, 1.6, 2, NOTES_AT[0], NOTES_AT[1], rise=120, drift=22, size=19,
                                    colours=NOTE_COLOURS))
    return pose


def step(p, reach_=22.0, lift=15.0):
    """One foot through a stride (p from 0 to 1): planted and carried back under the body for
    the first half, lifted and swung forward for the second."""
    if p < 0.5:
        return (reach_ - 4 * reach_ * p, 0.0)
    u = (p - 0.5) / 0.5
    return (-reach_ + 2 * reach_ * smooth(u), lift * math.sin(math.pi * u))


def walk(t):
    """One stride: the feet step, the knees give at each footfall, and Lark looks where they
    are going, plucking at the strings."""
    p = (t / 0.6) % 1.0
    a = 2 * math.pi * p
    fall = abs(math.cos(a))                           # 1 as a foot comes down, 0 in the middle of a step
    return dict(legs=(step(p), step((p + 0.5) % 1.0)), knees=(-1, -1), toes=(1, 1), face=4.0,
                crouch=0.02 + 0.13 * fall, dy=-5.0 * (1 - fall), lean=3.0, hip=2.0 * math.sin(a),
                sway=2.0 * math.sin(a), tilt=-2.0 * math.sin(a + 0.6), strum=-0.3 + 0.35 * math.sin(2 * a),
                flick=0.4 * math.sin(2 * a), cloak=(-12.0, -2.0), locs=(-4.0, 0.0), locs2=(-4.0, 0.0), sash=(-4.0, 0.0))


def sitting(t):
    """Sat cross-legged with the lute across the lap, strumming slowly, eyes half shut and
    content; then a verse, sung with the eyes closed."""
    singing = 2.0 < t < 3.6
    eyes = HAPPY if singing else (blink(t, 0.8) or (0.3, 0.3))
    u = (t / 1.25) % 1.0
    rock = math.sin(2 * math.pi * t / 2.5)
    return dict(seated=True, lute=(8.0, -4.0, 5.0), eyes=eyes, mouth="sing" if singing else "smile",
                open=0.6 + 0.3 * abs(math.sin(2 * math.pi * t / 0.8)), brows="soft" if singing else "bold",
                strum=strum_at(u, 0.9) * 0.85, flick=0.6 * (1 - u), sway=2.5 * rock, tilt=3.5 * rock,
                nod=1.5 * k.kick(t, 1.25, 4.0),
                fx=notes_rising(t, 5.0, 2, NOTES_AT[0] - 10, NOTES_AT[1] + SEAT, rise=110, drift=22, size=17,
                                colours=NOTE_COLOURS) if 2.0 < t < 4.4 else ())


def asleep(t):
    """Dozing cross-legged, hugging the lute, the head sunk on one side and the headband
    slipping. The app adds the breathing and the Zs."""
    breath = math.sin(2 * math.pi * t / 4.0)
    return dict(seated=True, lute=(12.0, -8.0, 16.0), eyes=CLOSED, brows="soft", mouth="o" if breath > 0.2 else "smile",
                open=0.7, nod=10.0 + 1.5 * breath, tilt=-10.0 + 1.5 * breath, sway=-4.0 - 0.6 * breath,
                band=(0.0, 4.0, -3.0), strum=0.4, fret=-26.0, face=-7.0)


def carried(t):
    """Picked up: eyes wide, a little "o", legs kicking, the lute clutched close, everything
    that hangs swinging."""
    u = 2 * math.pi * t / 0.4
    return dict(eyes=WIDE, mouth="o", brows="up", lean=4 * math.sin(u), sway=5 * math.sin(u + 1.0), tilt=3 * math.sin(u + 2.0),
                legs=((-6 + 12 * math.sin(u), -6 + 6 * math.sin(u)), (6 + 12 * math.sin(u + 2.2), -6 - 6 * math.sin(u))),
                droop=34.0, flare=0.15, strum=-0.8, lute=(4.0, -8.0, 8.0), fret=-10.0)


def falling(t):
    """Dropped: mouth open, legs flailing, the locs, the cape and all that hangs streaming up."""
    u = 2 * math.pi * t / 0.24
    w = math.sin(u)
    return dict(eyes=WIDE, mouth="shout", brows="up", flare=1.0, tilt=3 * w,
                legs=((-8 + 7 * w, 18 + 6 * w), (10 - 7 * w, 12 - 6 * w)), strum=-1.0, lute=(0.0, -10.0, 10.0),
                droop=20.0, splay=(40.0, -84.0), locs=(8.0 * w, 5.0 * w), locs2=(-8.0 * w, -5.0 * w), top=(0.0, -18.0),
                cloak=(8.0 * w, -80.0),
                tassel=(6.0 * w, -30.0), ear=(0.0, -24.0), charm=(4.0 * w, -30.0), sash=(4.0 * w, -30.0))


def merry_strum(t):
    """Strum Along: a strum and a bounce on every beat, a sway every two, a tapping foot,
    singing on one beat and grinning on the next."""
    u = (t / BEAT) % 1.0
    first = t < BEAT
    swing = math.sin(2 * math.pi * t / 1.0)
    hit = k.kick(t, BEAT, 6.0)
    return dict(strum=strum_at(u), flick=1 - u, sway=5 * swing, hip=-5 * swing, tilt=5 * swing,
                crouch=0.2 * hit, dy=-7 * math.sin(math.pi * u) ** 2, nod=3 * hit,
                legs=((0.0, 0.0), (0.0, 8 * math.sin(math.pi * u) ** 2)), eyes=HAPPY if first else OPEN,
                mouth="sing" if first else "grin", open=0.9,
                fx=notes_rising(t, 1.0, 2, NOTES_AT[0], NOTES_AT[1], rise=130, drift=24, size=19, colours=NOTE_COLOURS))


def ballad(t):
    """Ballad: one slow strum a beat, eyes closed, swaying from foot to foot and singing softly."""
    u = (t / BEAT) % 1.0
    sway = math.sin(2 * math.pi * t / 2.0)
    return dict(strum=-math.cos(math.pi * u), flick=0.5 * math.sin(math.pi * u), sway=7 * sway, hip=-8 * sway,
                tilt=6 * math.sin(2 * math.pi * t / 2.0 - 0.5), lean=1.5 * sway,
                crouch=0.06 + 0.05 * math.cos(4 * math.pi * t / 2.0),
                eyes=CLOSED, brows="soft", mouth="sing", open=0.55 + 0.3 * abs(math.sin(math.pi * t / BEAT)), blush=1.0,
                fret=-10 * (1 + math.sin(2 * math.pi * t / 2.0 + 1.0)),
                fx=notes_rising(t, 2.0, 3, NOTES_AT[0] - 4, NOTES_AT[1], rise=150, drift=26, size=18,
                                colours=((255, 170, 150), (120, 220, 200), (255, 214, 120))))


def jig(t):
    """Jig: a hop on every beat, kicking out one foot and then the other, strumming twice a
    beat; the knees give on each landing."""
    u = (t / BEAT) % 1.0
    side = 1 if t < BEAT else -1
    air = 0.72                                        # the share of each beat spent off the ground
    hop = math.sin(math.pi * u / air) if u < air else 0.0
    land = math.sin(math.pi * (u - air) / (1 - air)) if u >= air else 0.0
    out, up = 38 * hop, 30 * hop
    legs = ((0.0, 7 * hop), (out, up)) if side > 0 else ((-out, up), (0.0, 7 * hop))
    return dict(legs=legs, dy=-28 * hop, crouch=0.3 * land, squash=0.035 * land - 0.03 * hop, flare=0.45 * hop,
                lean=-4 * side * hop, sway=5 * side * hop, tilt=6 * side * hop, hip=-4 * side * hop,
                strum=strum_at((t / (BEAT / 2)) % 1.0, 0.8), flick=0.6, eyes=HAPPY if u < 0.5 else OPEN,
                mouth="open" if u < 0.5 else "grin", open=0.9)


def grand_finale(t):
    """Grand Finale: quick strums building up in a crouch, a leap with the lute held high in a
    burst of sparks and notes, a landing that gives at the knees, and a bow."""
    fx = ()
    sparks = dict(count=10, size=23, colours=((255, 226, 130), (255, 255, 255), (120, 226, 206)))
    if t < 1.0:                                       # two beats of quick strums, winding up
        build = smooth(t / 1.0)
        pose = dict(strum=strum_at((t / (BEAT / 4)) % 1.0, 0.8), flick=0.8, crouch=0.6 * build, nod=4 * build,
                    eyes=("narrow", "narrow") if t > 0.35 else OPEN, brows="frown" if t > 0.35 else "bold",
                    mouth="grin", sway=2.5 * math.sin(2 * math.pi * t / 0.25) * build, lean=2 * build,
                    fret=-18 * build)
    elif t < 1.5:                                     # the leap
        u = (t - 1.0) / 0.5
        hop = math.sin(math.pi * u)
        up = smooth(u * 3.5) * (1 - smooth((u - 0.72) / 0.28))    # the lute swung up beside the head, and back
        pose = dict(strum=1.0, crouch=0.6 * (1 - smooth(u * 3.5)), dy=-78 * hop, flare=0.9 * hop,
                    squash=-0.07 * math.sin(math.pi * min(u * 2.2, 1.0)),
                    legs=((-10 * hop, 24 * hop), (12 * hop, 32 * hop)), lean=2 * (1 - smooth(u * 3)),
                    lute=(137 * up, -55 * up, -51 * up), fret=-18 - 62 * up, fling=(-122.0, -200.0, up),
                    eyes=HAPPY, mouth="shout", open=1.0, tilt=-5 * hop, brows="up")
        fx = burst(t, 1.12, 0.6, (112, -474), 96, **sparks)
        fx += notes_rising(t - 1.1, 0.9, 4, 150, -330, rise=150, drift=30, size=20, colours=NOTE_COLOURS)
    else:                                             # land, and bow
        u = (t - 1.5) / 0.5
        give = math.sin(math.pi * min(u * 2.4, 1.0))
        bow = math.sin(math.pi * smooth((u - 0.18) / 0.82)) if u > 0.18 else 0.0
        pose = dict(strum=-0.6, crouch=0.5 * give, squash=0.07 * give, nod=13 * bow, tilt=5 * bow, lean=4 * bow,
                    sway=5 * bow, fret=-18 * (1 - smooth(u * 2)), eyes=HAPPY, mouth="smile" if u > 0.3 else "open", blush=1.0)
        fx = burst(t, 1.12, 0.6, (112, -474), 96, **sparks)
    pose["fx"] = fx
    return pose


STEP = 1 / 500                               # the kit samples a clip this often to run its springs

HANGING = {
    # what hangs, whether it hangs from the head, how fast it swings round to hang straight
    # (per second), and how soon it settles
    "hang_locs": (True, 1.1, 0.34),
    "hang_ear": (True, 2.2, 0.20),
    "hang_cloak": (False, 0.9, 0.42),
    "hang_charm": (False, 1.9, 0.22),
}
BREEZE = {
    # a little air through whatever is light, in clips slow enough to show it: units, and how
    # far round the breeze's swing each part is (so they do not all move as one)
    "cloak": (2.6, 0.0), "tassel": (2.4, 1.1), "sash": (2.0, 1.7), "charm": (1.5, 2.6), "locs": (1.6, 0.6),
    "locs2": (1.6, 2.0), "ear": (0.9, 3.3),
}


def chase(targets, hz, damping, loops=3):
    """A number following where it is told to be like a weight on a spring: late, swinging
    past, then settling. Run round the loop a few times, so the clip's two ends meet."""
    w = 2 * math.pi * hz
    pos, vel = float(targets[0]), 0.0
    out = np.zeros(len(targets))
    for _ in range(loops):
        for i, target in enumerate(targets):
            vel += (w * w * (target - pos) - 2 * damping * w * vel) * STEP
            pos += vel * STEP
            out[i] = pos
    return out


def settled(clip, seconds):
    """The clip with its follow-through worked out: when the head or the body tips, what hangs
    from it is carried along at first, then swings round to hang straight, a little past, and
    settles (the kit's own springs, further down, add what a hop or a stride throws about).
    Slow clips get a breath of air through the cloak, the tassels and the locs as well."""
    n = int(round(seconds / STEP))
    poses = [{**DEFAULT, **clip(i * STEP)} for i in range(n)]
    for key, (on_head, hz, damping) in HANGING.items():
        for pose, there in zip(poses, chase([tipped(p, on_head) for p in poses], hz, damping)):
            pose[key] = round(float(there), 3)
    gusts = round(seconds / 2.8)                      # whole swings of the breeze in the loop, so that it closes
    for i, pose in enumerate(poses):
        for key, (far, phase) in BREEZE.items() if gusts else ():
            x, y = pose[key]
            pose[key] = (x + far * math.sin(2 * math.pi * gusts * i / n + phase), y)
    return lambda t: poses[int(round(t / STEP)) % n]


CLIPS = {
    # key: (file name without the grid size and ending, name in the Dance move menu, the clip,
    # its length in seconds, frames a second: one that divides 500, the rate clips are sampled at)
    key: (key, label, settled(clip, seconds), seconds, fps) for key, (label, clip, seconds, fps) in {
        "idle": (None, idle, 6.0, 10),
        "walk": (None, walk, 0.6, 20),
        "sit": (None, sitting, 5.0, 10),
        "sleep": (None, asleep, 4.0, 10),
        "dance": ("Strum Along", merry_strum, 1.0, 20),
        "dance_ballad": ("Ballad", ballad, 2.0, 20),
        "dance_jig": ("Jig", jig, 1.0, 20),
        "dance_grand_finale": ("Grand Finale", grand_finale, 2.0, 20),
        "drag": (None, carried, 0.4, 20),
        "fall": (None, falling, 0.24, 25),
    }.items()
}

NAME = "Lark"
HEIGHT = 167                                 # how tall the app shows the idle clip's tallest frame, in pixels at 100%


# ---------------------------------------------------------------- quick looks

def board(images, path, back=(52, 56, 84, 255), gap=0):
    """Pictures side by side on a plain background, saved."""
    w = sum(im.width for im in images) + gap * (len(images) + 1)
    h = max(im.height for im in images) + 2 * gap
    page = Image.new("RGBA", (w, h), back)
    x = gap
    for im in images:
        page.alpha_composite(im, (x, h - gap - im.height))
        x += im.width + gap
    page.save(path)
    return page


def grid(images, path, columns=10, size=0.6, back=(52, 56, 84, 255)):
    """Pictures in rows of `columns`, each drawn at `size` of its own, saved."""
    w, h = round(images[0].width * size), round(images[0].height * size)
    page = Image.new("RGBA", (w * min(columns, len(images)), h * -(-len(images) // columns)), back)
    for i, im in enumerate(images):
        page.alpha_composite(im.resize((w, h), Image.LANCZOS), ((i % columns) * w, (i // columns) * h))
    page.save(path)


def cropped(images, pad=6):
    """The pictures, all cut to the box that holds whatever any of them draws."""
    boxes = [im.getbbox() for im in images]
    box = (max(min(b[0] for b in boxes) - pad, 0), max(min(b[1] for b in boxes) - pad, 0),
           max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad)
    return [im.crop(box) for im in images]


def clip_frames(key, count=None):
    """The poses of one clip, springs and all: every frame, or `count` of them evenly spaced."""
    _, _, clip, seconds, fps = CLIPS[key]
    poses = [pose for pose, _ in k.animate(clip, seconds, fps, DEFAULT, SPRINGS)]
    if count and count < len(poses):
        poses = [poses[int(i * len(poses) / count)] for i in range(count)]
    return poses


def drawn(poses):
    return [Image.fromarray(im, "RGBA") for im in k.render_all(render, poses)]


PREVIEW = [{}, dict(eyes=("happy", "happy"), mouth="sing", strum=0.8, sway=6, tilt=6),
           dict(eyes=("closed", "closed"), brows="soft", mouth="o", seated=True, nod=8, tilt=-6, lute=(12, -8, 16)),
           dict(eyes=("wide", "wide"), mouth="shout", brows="up", legs=((-8, 20), (10, 12)), dy=-40, flare=1.0,
                locs=(0, -40), locs2=(0, -40), cloak=(0, -70)),
           dict(eyes=("happy", "happy"), mouth="open", crouch=0.7, lute=(10, -40, -36)),
           dict(eyes=("narrow", "narrow"), mouth="smirk", brows="frown", locs=(30, 6), locs2=(26, 4), cloak=(-30, 0),
                tassel=(-12, 0), ear=(8, 0), charm=(-10, 0), sash=(-14, 0))]


def small(path):
    """A few moments at the sizes the app shows them (about 150 and 210 pixels tall), on a
    light and on a dark desktop."""
    poses = [{}, clip_frames("walk")[3], clip_frames("dance")[2], clip_frames("dance_jig")[5],
             clip_frames("dance_grand_finale")[24], clip_frames("sit")[25], clip_frames("sleep")[10], clip_frames("fall")[2]]
    images = cropped(drawn(poses))
    tall = images[0].getbbox()
    tall = tall[3] - tall[1]
    rows = []
    for back in ((236, 234, 228, 255), (20, 22, 30, 255), (96, 132, 168, 255)):
        for shown in (150, 210):
            f = shown / tall
            rows.append(board([im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS) for im in images],
                              path, back=back, gap=8))
    page = Image.new("RGBA", (max(r.width for r in rows), sum(r.height for r in rows)), (0, 0, 0, 255))
    y = 0
    for r in rows:
        page.alpha_composite(r, (0, y))
        y += r.height
    page.save(path)


def showcase():
    """The picture in the README (docs/lark.png), drawn the way the other buddies' are: by
    showcase() in tools/chibi_art.py, which wants clips and a `render` of its own kind."""
    sys.path.insert(0, str(PACK.parent.parent / "tools"))
    import chibi_art as art

    def draw(pose, density):
        k.configure(box=BOX, ink=INK, line=LINE, out=density)
        return render(pose)

    def springs(sequence, fps, loops):
        return clip_frames(sequence[0]["clip"])

    clips = {key: (label, (lambda t, key=key: {"clip": key}), seconds, fps, 1.0)
             for key, (_, label, _, seconds, fps) in CLIPS.items()}
    panels = [
        # name, clip, the moment shown (s), and the colour of the ring under a dance
        ("Idle", "idle", 0.0, None),
        ("Walking", "walk", 0.15, None),
        ("Strum Along (every dance move)", "dance", 0.1, (236, 186, 84)),
        ("Ballad", "dance_ballad", 0.5, (70, 190, 180)),
        ("Grand Finale", "dance_grand_finale", 1.25, (230, 120, 90)),
        ("Napping", "sleep", 1.0, None),
    ]
    art.showcase(PACK.parent.parent / "docs" / "lark.png", panels, clips, draw, (BOX[0], BOX[1]), {"clip": "idle"},
                 prepare=springs)
    k.configure(box=BOX, ink=INK, line=LINE, out=OUT)


def main():
    k.make_pack(PACK, HERE, NAME, HEIGHT, CLIPS, render, DEFAULT, SPRINGS)
    # The kit works the height out from how tall the standing pose is in the idle clip's frames.
    # The app (and its tests) have Lark's idle clip `HEIGHT` pixels tall, so that is what is kept.
    manifest = json.loads((PACK / "character.json").read_text())
    manifest["height"] = HEIGHT
    (PACK / "character.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    args = sys.argv[1:]

    def after(flag, otherwise):
        """The word after `flag` on the command line (a file to write), or `otherwise`."""
        i = args.index(flag) + 1
        return args[i] if i < len(args) and not args[i].startswith("--") else otherwise

    if "--still" in args:
        k.configure(box=BOX, ink=INK, line=LINE, out=OUT * 2)
        board(cropped(drawn([{}])), after("--still", HERE / "still.png"), gap=10)
    elif "--frames" in args:
        key = after("--frames", "idle")
        out = args[args.index("--frames") + 2] if len(args) > args.index("--frames") + 2 else HERE / "frames.png"
        every = "--all" in args
        grid(cropped(drawn(clip_frames(key, None if every else 10))), out, size=0.6 if every else 1.0,
             columns=10 if every else 5)
    elif "--small" in args:
        small(after("--small", HERE / "small.png"))
    elif "--preview" in args:
        board(drawn(PREVIEW), after("--preview", HERE / "preview.png"))
    elif "--showcase" in args:
        showcase()
    else:
        main()
