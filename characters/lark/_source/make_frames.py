#!/usr/bin/env python3
"""Draws Lark, the bard, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py --sheet     # also saves sheet.png, every frame on one page
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py --preview   # only draws preview.png: a few poses side by side

Nothing here starts from a picture. Lark is drawn by this script, with the drawing kit in
characters/_chibi: a girl with a copper bob and one braid, freckles and blue eyes, a teal
bard's cap with a gold band and two feathers (a long cream plume tipped in scarlet and a small
barred one), a cream blouse with lace at the throat and puffed sleeves slashed to show teal, a
laced teal bodice trimmed with gold, a plum skirt over a lace petticoat, striped stockings and
laced boots. She carries a honey-coloured lute (a carved rosette, a strap over her shoulder, a
red ribbon on its neck), and plays it.

Each clip is a small function of time that returns a pose. Her braid, the feather and the
ribbon hang on springs: when she hops, leans or sways they are left behind, swing back and
settle. Her hands are placed on the lute (one on the neck, one on the strings) and her arms
follow them, so whatever the lute does, she keeps playing it.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it.
"""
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
# in deep shadow, in the light, along the rim of light, and its edge. The kit works out any
# not given here.

INK = (66, 34, 52)                         # a deep plum-brown rather than black

k.configure(box=(-320, -600, 320, 40), ink=INK, line=3.0, out=0.8)

T = k.Tone
SKIN = T((255, 229, 212), shadow=(248, 192, 180), deep=(232, 150, 150), light=(255, 244, 234), rim=(255, 238, 230),
         edge=(170, 90, 82))
ON_SKIN = (240, 178, 186)                  # what a shadow cast on her skin multiplies it by
HAIR = T((224, 112, 58), shadow=(178, 66, 52), deep=(128, 38, 46), light=(255, 180, 116), rim=(255, 212, 170),
         edge=(104, 34, 40))
HAT = T((38, 134, 140), light=(98, 194, 186), edge=(20, 48, 70))
GOLD = T((246, 198, 92), shadow=(214, 140, 60), deep=(170, 96, 46), light=(255, 242, 180), rim=(255, 248, 214),
         edge=(126, 70, 32))
GEM = T((232, 52, 72), shadow=(170, 24, 64), deep=(118, 14, 56), light=(255, 150, 150), edge=(96, 16, 40))
FEATHER = T((255, 250, 238), shadow=(226, 208, 222), deep=(196, 170, 200), edge=(128, 90, 108))
SCARLET = T((230, 66, 60), shadow=(178, 36, 60), deep=(130, 22, 54), light=(255, 136, 112), edge=(104, 22, 38))
PHEASANT = T((222, 160, 84), edge=(100, 56, 30))   # the little barred feather beside the plume
BAR = (122, 66, 40)
BLOUSE = T((255, 249, 238), shadow=(228, 212, 228), deep=(198, 178, 208), edge=(128, 96, 118))
VEST = T((36, 128, 134), light=(86, 180, 172), edge=(18, 44, 64))
LACE = (112, 58, 40)                        # the laces up the front of her bodice
SKIRT = T((128, 60, 114), light=(186, 116, 160), edge=(60, 22, 58))
PETTICOAT = T((255, 244, 236), shadow=(230, 206, 222), edge=(132, 92, 118))
STOCK_A = (255, 246, 232)
STOCK_B = (128, 60, 114)
BOOT = T((140, 84, 52), light=(198, 142, 100), edge=(66, 34, 30))
CUFF = T((210, 156, 104), edge=(98, 56, 36))
LEATHER = T((134, 80, 48), light=(188, 134, 94), edge=(64, 32, 28))   # belt, strap and pouch
STITCH = (232, 196, 150)
WOOD = T((238, 174, 98), shadow=(210, 134, 74), deep=(172, 98, 60), light=(255, 218, 156), edge=(112, 60, 34))
BOWL = T((180, 98, 48), edge=(84, 40, 28))
RIB = (136, 68, 36)
NECK = T((110, 62, 40), light=(160, 106, 74), edge=(52, 26, 22))
FRET = (226, 202, 160)
STRING = (255, 242, 214)
RIBBON = T((222, 54, 60), shadow=(168, 30, 54), deep=(120, 18, 48), light=(255, 130, 120), edge=(96, 18, 36))
FRECKLE = (218, 140, 104)

FACE = k.Face(eye_x=37.0, eye_y=24.0, eye_rx=18.5, eye_ry=24.0, turned=5.0, mouth_y=60.0, brow_y=-12.0,
              blush=(57.0, 48.0, 13.0, 7.0), skin=SKIN.base, skin_shadow=SKIN.shadow,
              iris=((30, 70, 164), (112, 194, 250)), glint=(150, 226, 255), pupil=(22, 28, 70), lash=(72, 30, 44),
              cheek=(255, 118, 118), brow=(156, 70, 44), mouth_in=(150, 44, 60), tongue=(244, 128, 136))

# ---------------------------------------------------------------- her shape
# Standing, in units: the floor is y = 0, and she is about 380 units tall to the top of her
# cap (the feather reaches higher).

HEAD = (0.0, -262.0)                        # the middle of her head
NECK_Y = -168.0
SHOULDER_Y = -152.0
SHOULDER_X = 33.0
WAIST_Y = -102.0
HIP_Y = -88.0
HIP_X = 15.0
UPPER, FORE, HAND_R = 27.0, 24.0, 10.0
CROUCH = 34.0                               # how far her hips drop when her knees are fully bent
SEAT = 50.0                                 # and when she sits on her heels

DEFAULT = dict(eyes=("open", "open"), look=(0.0, 0.0), mouth="smile", open=1.0, brows=None, blush=1.0,
               tilt=0.0, nod=0.0,                     # the head: degrees tipped right, units dropped forward
               sway=0.0,                              # degrees her shoulders tip, bending at the waist
               strum=0.0, flick=0.0,                  # the strumming hand: -1 above the strings to 1 below
               fret=0.0,                              # the hand on the neck, sliding along it (units)
               lute=(0.0, 0.0, 0.0),                  # the lute moved right, down and turned (degrees)
               legs=((0.0, 0.0), (0.0, 0.0)),         # each leg: degrees swung back, units lifted
               crouch=0.0, seated=False, flare=0.0,   # knees bent 0..1, sitting on her heels, skirt flaring out
               hat=(0.0, 0.0, 0.0),                   # the cap moved and tipped on her head
               braid=(0.0, 0.0), feather=(0.0, 0.0), ribbon=(0.0, 0.0),   # spring offsets (set by `animate`)
               fx=(),
               squash=0.0, lean=0.0, dx=0.0, dy=0.0)  # the whole of her, about the point between her feet


# ---------------------------------------------------------------- the rig

def whole(pose):
    return (shift(pose["dx"], pose["dy"]) @ turn(pose["lean"])
            @ stretch(1 + 0.6 * pose["squash"], 1 - pose["squash"]))


def hips_drop(pose):
    return SEAT if pose["seated"] else CROUCH * pose["crouch"]


def body(pose):
    """Her body above the hips: dropped as her knees bend, and bent at the waist."""
    return whole(pose) @ shift(0, hips_drop(pose)) @ turn(pose["sway"], about=(0, WAIST_Y))


def head(pose):
    """Her head, with (0, 0) at its middle."""
    return (body(pose) @ turn(pose["tilt"], about=(0, NECK_Y)) @ shift(HEAD[0], HEAD[1] + pose["nod"])
            @ turn(0.0))


LUTE_AT = (-24.0, -112.0)
LUTE_TURN = -27.0


def lute_m(pose):
    """The lute's place: (0, 0) is the middle of its face, +x runs up its neck."""
    dx, dy, a = pose["lute"]
    return body(pose) @ shift(LUTE_AT[0] + dx, LUTE_AT[1] + dy) @ turn(LUTE_TURN + a)


def reach(shoulder, target, upper, fore, bend_side):
    """Where the elbow goes for the hand to reach `target` (or get as near as it can)."""
    sx, sy = shoulder
    tx, ty = target
    d = math.hypot(tx - sx, ty - sy)
    d_ok = min(max(d, abs(upper - fore) + 1e-3), upper + fore - 1e-3)
    a = math.atan2(ty - sy, tx - sx)
    cos_s = (upper * upper + d_ok * d_ok - fore * fore) / (2 * upper * d_ok)
    s = math.acos(max(-1.0, min(1.0, cos_s)))
    e_a = a + bend_side * s
    elbow = (sx + upper * math.cos(e_a), sy + upper * math.sin(e_a))
    ex, ey = tx - elbow[0], ty - elbow[1]
    el = max(math.hypot(ex, ey), 1e-6)
    hand = (elbow[0] + ex / el * fore, elbow[1] + ey / el * fore)
    return elbow, hand


# ---------------------------------------------------------------- parts

def mirror(shape):
    """The shape flipped left to right about x = 0."""
    return np.asarray(shape, float)[::-1] * (-1, 1)


def unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.hypot(*v)), 1e-9)


def offset_line(points, by):
    """A line moved `by` units to one side of itself (to the left of the way it runs)."""
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return p + n * by


def forked(points, widths, depth):
    """A ribbon (see k.ribbon) with its end cut in a V `depth` units deep."""
    shape = ribbon(points, widths)
    n = len(points)
    end = np.asarray(points[-1], float)
    back = unit(end - np.asarray(points[-2], float))
    return np.concatenate([shape[:n], [end - back * depth], shape[n:]])


def head_shape():
    return spline([(0, -95), (62, -76), (92, -24), (93, 22), (82, 56), (52, 82), (0, 93), (-52, 82), (-82, 56),
                   (-93, 22), (-92, -24), (-62, -76)], n=10)


def lock(top, tip, width, lean):
    """One lock of hair: from `top` to its point at `tip`, `width` across at the top and
    curving `lean` units sideways on the way."""
    (tx, ty), (px, py) = top, tip
    mx, my = (tx + px) / 2 + lean, (ty + py) / 2
    return spline([(tx - width / 2, ty), (mx - width * 0.42, my), (px, py), (mx + width * 0.42, my - 2),
                   (tx + width / 2, ty)], n=6)


BACK_LOCKS = [((100, 36), (140, 104), 36, 8), ((84, 58), (112, 112), 34, 4), ((60, 66), (76, 106), 30, 2),
              ((-100, 36), (-138, 100), 36, -8), ((-84, 58), (-110, 110), 34, -4), ((-60, 66), (-74, 104), 30, -2)]


def back_hair():
    """The hair behind her face: a bob to her jaw, its ends in points that flick out."""
    mass = spline([(0, -114), (72, -96), (110, -52), (121, 0), (118, 46), (108, 80), (60, 86), (0, 84), (-60, 86),
                   (-108, 80), (-118, 46), (-121, 0), (-110, -52), (-72, -96)], n=8)
    return [mass] + [lock(*b) for b in BACK_LOCKS]


FRINGE = [((-86, -56), (-100, 80), 28, -8), ((-66, -60), (-78, 4), 30, -8), ((-46, -64), (-52, -8), 28, -6),
          ((-26, -66), (-30, 14), 32, -5), ((-4, -66), (-6, -2), 28, 1), ((16, -66), (18, 10), 30, 4),
          ((36, -66), (46, -10), 28, 6), ((58, -62), (70, 12), 32, 8), ((76, -58), (90, -12), 24, 8),
          ((88, -54), (102, 76), 28, 8)]


def bangs():
    """The hair over her forehead and down the sides of her face: a cap of hair and the locks
    of the fringe, drawn as one."""
    cap = spline([(-102, -6), (-96, -66), (-56, -108), (0, -118), (56, -108), (96, -66), (104, -6), (80, -40),
                  (0, -60), (-80, -40)], n=8)
    return [cap] + [lock(*f) for f in FRINGE]


def hat_shapes(pose):
    """The cap's move (in the head's units), and its crown and band, moved."""
    dx, dy, a = pose["hat"]
    m = shift(dx, dy) @ turn(8 + a, about=(10, -86))
    crown = spline([(-98, -70), (-94, -112), (-58, -146), (2, -162), (70, -156), (122, -128), (148, -96), (144, -72),
                    (122, -62), (40, -66), (-40, -64)], n=10)
    band = spline([(-98, -74), (-30, -62), (40, -64), (120, -70), (124, -58), (40, -50), (-30, -48), (-100, -60)], n=6)
    return m, move(m, crown), move(m, band)


FEATHER_ROOT = (-60.0, -78.0)


def feather_spine(pose):
    """The plume's quill, from the brooch on the cap's band up and back over her head."""
    m = head(pose) @ hat_shapes(pose)[0]
    spine = spline([FEATHER_ROOT, (-88, -116), (-122, -152), (-166, -174), (-212, -172)], closed=False, n=9)
    return move(m, spine), point(m, FEATHER_ROOT)


def pheasant_spine(pose):
    """The little barred feather's quill: shorter, and standing up more."""
    m = head(pose) @ hat_shapes(pose)[0]
    spine = spline([FEATHER_ROOT, (-70, -114), (-82, -150), (-102, -182)], closed=False, n=8)
    return move(m, spine), point(m, FEATHER_ROOT)


def braid_links():
    """The braid: links from behind her ear down over her shoulder, in the head's units."""
    links = []
    for i in range(6):
        t = i / 5
        x = -92 + 6 * t
        y = 64 + 22 * i
        links.append((x, y, 13 - 2.4 * t, 14 - 1.4 * t, 18 if i % 2 else -18))
    return links


BRAID_ROOT = (-92.0, 60.0)


def leg_ends(pose, side):
    """Hip and ankle of one leg, in the whole body's units (side -1 is the leg on the left)."""
    drop = hips_drop(pose)
    swing, lift = pose["legs"][0 if side < 0 else 1]
    hip = (side * HIP_X, HIP_Y + drop)
    rest = (side * (HIP_X + 3), -24.0)
    length = math.hypot(rest[0] - hip[0], rest[1] - hip[1])
    a = math.radians(swing)
    # a swung leg goes back (to the left of the picture, as she faces right) and up
    ankle = (hip[0] - length * math.sin(a), hip[1] + length * math.cos(a) - lift)
    return hip, ankle


def boot_shapes(ankle, angle):
    """A laced boot round the ankle at `ankle` (its sole 24 units below), toe to the right:
    its move, the boot, and its turned-down cuff."""
    m = shift(*ankle) @ turn(angle)
    boot = soften([(-12, -6), (11, -6), (12, 10), (26, 13), (30, 20), (26, 24), (-13, 24), (-14, 14)],
                  [6, 4, 6, 8, 6, 4, 6, 6], n=6)
    cuff = spline([(-15, -15), (0, -13), (15, -15), (16, -4), (9, 1), (3, -3), (-3, 1), (-9, -3), (-16, -4)], n=4)
    return m, move(m, boot), move(m, cuff)


def skirt_m(pose):
    return body(pose) if not pose["seated"] else whole(pose) @ shift(0, hips_drop(pose))


def skirt_shape(pose, longer=0.0, wider=0.0):
    """The skirt (or, longer and wider, the petticoat under it), from her waist to its hem,
    flaring out as it swings: the shape and the points along its hem."""
    flare = pose["flare"] + (0.35 if pose["seated"] else 0.0)
    hem_y = -64.0 + longer + (SEAT * 0.55 if pose["seated"] else 0.0)
    half = 58.0 + wider + 26.0 * flare
    top = [(-31, WAIST_Y - 4), (31, WAIST_Y - 4)]
    hem = []
    for i in range(11):
        u = i / 10
        x = half - 2 * half * u
        hem.append((x, hem_y + 3.5 * math.sin(u * math.pi * 5) - 10 * flare * math.sin(u * math.pi)))
    side = 46 + wider + 10 * flare
    return spline(top + [(side, (WAIST_Y + hem_y) / 2)] + hem + [(-side, (WAIST_Y + hem_y) / 2)], n=6), hem


def torso_shapes():
    """Her blouse, the two halves of her bodice (laced together down the front) and the
    blouse's collar, in the body's units."""
    blouse = soften([(-35, -160), (35, -160), (31, -122), (27, -98), (-27, -98), (-31, -122)], [12, 12, 6, 4, 4, 6], n=6)
    half = soften([(-34, -146), (-13, -151), (-6, -138), (-5, -99), (-30, -99)], [8, 3, 3, 2, 4], n=6)
    collar = spline([(-17, -166), (-8, -160), (0, -164), (8, -160), (17, -166), (14, -156), (0, -150), (-14, -156)], n=4)
    return blouse, half, mirror(half), collar


def jabot():
    """The ruffles of lace down the front of her blouse, top tier last."""
    tiers = []
    for y, w, h in ((-146, 8.5, 11), (-153, 10.0, 11), (-160, 11.5, 11)):
        tiers.append(spline([(-w * 0.45, y), (w * 0.45, y), (w, y + h), (w * 0.66, y + h - 3.2), (w * 0.33, y + h),
                             (0, y + h - 3.2), (-w * 0.33, y + h), (-w * 0.66, y + h - 3.2), (-w, y + h)], n=4))
    return tiers


LUTE_BODY = [(-74, 0), (-66, -36), (-36, -50), (0, -47), (30, -31), (52, -12), (58, 0), (52, 12), (30, 31), (0, 47),
             (-36, 50), (-66, 36)]


def lute_body():
    return spline(LUTE_BODY, n=10)


# ---------------------------------------------------------------- drawing

def draw_lute(c, pose):
    m = lute_m(pose)
    body_ = lute_body()
    # its shadow on her
    c.darken([move(m, body_) + (8, 10)], (196, 164, 206), alpha=0.55, blur=4.0)
    # the neck, its fingerboard, frets and the dots set in it
    neck = move(m, soften([(46, -8.5), (150, -7.5), (150, 7.5), (46, 8.5)], 2, n=3))
    c.paint([neck], NECK, line=2.6, cel=0.8, core=0, rim=0.6)
    c.over([move(m, soften([(56, -6), (150, -5.5), (150, 5.5), (56, 6)], 1.5, n=3))], NECK.shadow, alpha=0.8)
    for x in (70, 92, 112, 130):
        c.stroke(move(m, [(x, -5.6), (x, 5.6)]), 1.4, FRET)
    for x in (81, 121):
        c.over([move(m, oval(x, 0, 1.7, 1.7, n=10))], FRET)
    # the pegbox, bent back, and its pegs
    pegbox = move(m, soften([(146, -9), (166, -11), (192, 2), (186, 13), (146, 9)], 4, n=4))
    for i in range(3):
        x = 158 + 10 * i
        for y in (-12 + 4 * i, 13 - 2 * i):
            peg = move(m, oval(x + (2 if y > 0 else 0), y, 4.6, 3.6))
            c.paint([peg], NECK, line=1.8, form=0, cel=0.8, core=0, rim=0.5, weight=0.3)
    c.paint([pegbox], T(NECK.shadow, edge=NECK.edge), line=2.6, cel=0.7, core=0, rim=0.5)
    # the bowl behind, its ribs showing round the edge
    bowl = move(m, body_ * 1.02 + (-3, 8))
    c.paint([bowl], BOWL, line=3.0, cel=0.8, core=0.3, rim=0.6)
    lower = body_[body_[:, 1] > 6]
    lower = lower[np.argsort(lower[:, 0])]
    for f in (0.4, 0.75):
        c.taper(move(m, lower * 1.02 + (-3 * f, 8 * f)), 1.1, 1.1, RIB, mid=1.6, alpha=0.9, clip=[k.inset(bowl, 1.5)])
    # the face: honey wood with a grain, a line of inlay round its edge
    face = move(m, body_)
    c.paint([face], WOOD, line=3.0, form=0.3, cel=0, core=0, rim=0.7)
    inside = [move(m, k.inset(body_, 3.0))]
    for i, y in enumerate(range(-40, 44, 8)):
        grain = [(x, y + 1.6 * math.sin(x / 17 + i)) for x in range(-76, 60, 6)]
        c.taper(move(m, grain), 0.8, 0.8, WOOD.shadow, mid=1.2, alpha=0.32, clip=inside)
    c.stroke(move(m, k.closed(k.inset(body_, 5.5))), 1.4, NECK.base, alpha=0.85)
    c.stroke(move(m, k.closed(k.inset(body_, 7.4))), 1.0, GOLD.light, alpha=0.8)
    # the rosette: a carved star over a dark hole, in a ring of gold
    c.over([move(m, oval(-2, 0, 19.5, 19.5))], WOOD.shadow, alpha=0.6)
    c.over([move(m, oval(-2, 0, 15, 15))], (62, 32, 26))
    c.soft([move(m, oval(-6, -5, 12, 11))], (30, 14, 12), alpha=0.6, blur=1.5, clip=[move(m, oval(-2, 0, 15, 15))])
    for r0 in (0, 30):
        tri = [(-2 + 13.5 * math.cos(math.radians(r0 + 120 * j)), 13.5 * math.sin(math.radians(r0 + 120 * j))) for j in range(3)]
        c.stroke(move(m, tri + [tri[0]]), 1.5, WOOD.light)
    c.stroke(move(m, arc(-2, 0, 5.5, 5.5, 0, 360, n=24)), 1.3, WOOD.light)
    c.stroke(move(m, arc(-2, 0, 17.0, 17.0, 0, 360, n=48)), 2.2, GOLD.base)
    c.stroke(move(m, arc(-2, 0, 19.4, 19.4, 0, 360, n=48)), 0.9, GOLD.deep)
    for j in range(12):
        a = math.radians(j * 30 + 15)
        c.over([move(m, oval(-2 + 17 * math.cos(a), 17 * math.sin(a), 1.0, 1.0, n=8))], GOLD.deep)
    # the bridge, and the strings running from it up the neck
    bridge = move(m, spline([(-58, -17), (-50, -17), (-48, -10), (-49, 10), (-48, 17), (-58, 17), (-56, 0)], n=4))
    c.paint([bridge], NECK, line=1.8, form=0, cel=0.7, core=0, rim=0.5, weight=0.3)
    for s in (-4.5, -1.5, 1.5, 4.5):
        c.stroke(move(m, [(-52, s), (150, s * 0.78)]), 0.9, STRING)
        c.stroke(move(m, [(-24, s * 0.96), (30, s * 0.9)]), 1.3, (255, 255, 255), alpha=0.55)
    # the light on its varnish, and its shading
    c.soft([move(m, ribbon(spline([(-64, -24), (-44, -40), (-14, -43)], closed=False, n=8), [1.0, 4.5, 1.0]))],
           (255, 248, 226), alpha=0.85, blur=0.6)
    c.soft([move(m, oval(26, -26, 5, 2.2, tilt=-30))], (255, 248, 226), alpha=0.6, blur=0.8)
    c.cel([face], alpha=0.8, core=0.3)


def draw_ribbon(c, pose):
    """The red bow tied where the lute's neck meets the pegbox, its two ends trailing."""
    m = lute_m(pose)
    knot = point(m, (148, 0))
    off = pose["ribbon"]
    for side, (dx, dy) in ((-1, (-6, 36)), (1, (8, 40))):
        tail = spline([(0, 0), (dx * 0.3, dy * 0.35), (dx * 0.7 + side * 4, dy * 0.7), (dx, dy)], closed=False, n=6)
        tail = bend(tail, (0, 0), off, 40) + knot
        c.paint([forked(tail, np.linspace(7, 9.5, len(tail)), 4.5)], RIBBON, line=2.0, cel=0.8, core=0, rim=0.6,
                weight=0.3)
    for side in (-1, 1):
        loop = spline([(0, 0), (side * 9, -9), (side * 17, -4), (side * 14, 6), (side * 4, 3)], n=5)
        c.paint([move(turn(-20 + 30 * side), loop) + knot], RIBBON, line=2.0, cel=0.8, core=0.3, rim=0.6, weight=0.3)
    c.paint([oval(knot[0], knot[1], 4.8, 4.8)], RIBBON, line=2.0, form=0, cel=0.6, core=0, rim=0)


def draw_feathers(c, pose):
    # the little barred feather, behind the plume
    spine, root = pheasant_spine(pose)
    spine = bend(spine, root, np.asarray(pose["feather"]) * 0.6, 110)
    n = len(spine)
    u = np.linspace(0, 1, n)
    widths = 4 + 19 * np.sin(np.pi * np.clip(u * 1.05, 0, 1)) ** 0.6 * (1 - 0.25 * u)
    vane = ribbon(spine, widths)
    c.paint([vane], PHEASANT, line=2.2, form=0.3, cel=0, core=0, rim=0.6)
    run = np.gradient(spine, axis=0)
    run /= np.maximum(np.hypot(run[:, 0], run[:, 1]), 1e-9)[:, None]
    across = np.stack([-run[:, 1], run[:, 0]], 1)
    for i in range(3, n - 2, 4):
        a = spine[i]
        w = widths[i] * 0.55
        chevron = [a + across[i] * w - run[i] * 5, a, a - across[i] * w - run[i] * 5]
        c.taper(chevron, 2.4, 2.4, BAR, mid=3.0, alpha=0.9, clip=[k.inset(vane, 1.4)])
    c.cel([vane], core=0.3)
    c.taper(spine[: n - 2], 1.8, 0.6, PHEASANT.edge)
    # the plume: cream, tipped in scarlet
    spine, root = feather_spine(pose)
    spine = bend(spine, root, pose["feather"], 150)
    n = len(spine)
    u = np.linspace(0, 1, n)
    widths = 5 + 46 * np.sin(np.pi * np.clip(u * 1.04, 0, 1)) ** 0.75 * (1 - 0.3 * u)
    plume = ribbon(spine, widths)
    c.paint([plume], FEATHER, line=2.6, form=0.3, cel=0, core=0, rim=0.8)
    tip_from = int(n * 0.6)
    inner = [k.inset(plume, 2.4)]
    c.over([ribbon(spine[tip_from - 3:], np.concatenate([widths[tip_from - 3:tip_from] * 0.6, widths[tip_from:]]) + 4)],
           SCARLET.base, alpha=0.45, clip=inner)
    c.over([ribbon(spine[tip_from:], widths[tip_from:] + 4)], SCARLET.base, clip=inner)
    run = np.gradient(spine, axis=0)
    run /= np.maximum(np.hypot(run[:, 0], run[:, 1]), 1e-9)[:, None]
    across = np.stack([-run[:, 1], run[:, 0]], 1)
    for i in range(2, n - 2):
        for side in (-1, 1):
            a = spine[i]
            b = a + across[i] * side * widths[i] * 0.46 - run[i] * 11
            red = i >= tip_from
            c.stroke([a, b], 1.0, SCARLET.deep if red else FEATHER.deep, alpha=0.55)
    c.cel([plume], core=0.35)
    c.taper(spine[: n - 2], 2.4, 0.7, FEATHER.edge)


def draw_braid(c, pose):
    m = head(pose)
    root = BRAID_ROOT
    off = pose["braid"]
    for i, (x, y, rx, ry, tilt) in enumerate(braid_links()):
        cx, cy = bend(np.array([(x, y)]), root, off, 120)[0]
        link = move(m, oval(cx, cy, rx, ry, tilt=tilt))
        c.paint([link], HAIR, line=2.6, form=0.35, cel=0.9, core=0.3, rim=0.9)
        s = 1 if tilt > 0 else -1
        c.taper(move(m, spline([(cx - rx * 0.6, cy - ry * 0.35 * s), (cx, cy + 1), (cx + rx * 0.55, cy + ry * 0.4 * s)],
                               closed=False, n=5)), 0.6, 0.6, HAIR.deep, mid=1.8, alpha=0.8)
        c.soft([move(m, oval(cx - rx * 0.3, cy - ry * 0.45, rx * 0.35, ry * 0.16, tilt=tilt))], HAIR.light, alpha=0.8, blur=0.6)
    # the gold clasp round its end, the tuft below it, and a little teal bow
    x, y = bend(np.array([(-86, 196)]), root, off, 120)[0]
    tuft = spline([(x - 7, y - 4), (x + 7, y - 4), (x + 11, y + 12), (x + 5, y + 24), (x + 1, y + 15), (x - 5, y + 24),
                   (x - 11, y + 10)], n=4)
    c.paint([move(m, tuft)], HAIR, line=2.4, form=0.3, cel=0.8, core=0, rim=0.8)
    c.taper(move(m, [(x - 2, y), (x - 3, y + 16)]), 1.4, 0.4, HAIR.deep, alpha=0.8)
    c.taper(move(m, [(x + 3, y), (x + 4, y + 14)]), 1.4, 0.4, HAIR.deep, alpha=0.8)
    clasp = move(m, soften([(x - 10, y - 11), (x + 10, y - 11), (x + 10, y - 1), (x - 10, y - 1)], 3, n=3))
    c.paint([clasp], GOLD, line=2.0, form=0.3, cel=0.9, core=0, rim=0.6, weight=0.3)
    c.stroke(move(m, [(x - 9, y - 6), (x + 9, y - 6)]), 1.0, GOLD.deep, alpha=0.8)
    for side in (-1, 1):
        loop = spline([(x, y - 6), (x + side * 8, y - 13), (x + side * 13, y - 8), (x + side * 9, y - 2)], n=4)
        c.paint([move(m, loop)], HAT, line=1.8, form=0, cel=0.7, core=0, rim=0.5, weight=0.2)


def draw_back_hair(c, pose):
    m = head(pose)
    shapes = [move(m, s) for s in back_hair()]
    c.paint(shapes, HAIR, form=0.3, cel=1.0, core=0.4, rim=1.0)
    # the hair nearest her head is in its shadow
    c.darken([move(m, oval(0, 6, 104, 96))], (176, 132, 160), alpha=0.7, blur=7.0, clip=shapes)
    for (top, tip, w, lean) in BACK_LOCKS:
        tx, ty = top
        px, py = tip
        strand = [(tx, ty - 26), ((tx + px) / 2 + lean * 0.6, (ty + py) / 2), (px - (px - tx) * 0.12, py - 10)]
        c.taper(move(m, spline(strand, closed=False, n=6)), 1.6, 0.5, HAIR.deep, alpha=0.85)
    for side in (-1, 1):
        c.taper(move(m, spline([(side * 104, -60), (side * 116, -10), (side * 114, 40)], closed=False, n=6)), 1.8, 0.5,
                HAIR.deep, alpha=0.7)


def draw_face(c, pose):
    m = head(pose)
    face = move(m, head_shape())
    c.paint([face], SKIN, form=0.16, cel=0.5, core=0, rim=0.8, weight=0.5)
    # the shadow her fringe casts on her forehead and cheeks
    c.darken([move(m, s + (4, 11)) for s in bangs()], ON_SKIN, alpha=0.85, blur=1.6, clip=[face])
    k.draw_blush(c, m, FACE, pose["blush"])
    for side, x in ((-1, -26), (1, 32)):
        for fx, fy, r in ((0, 0, 1.9), (8, -3, 1.6), (5, 6, 1.7), (-6, 4, 1.4)):
            c.over([move(m, oval(x + side * fx, 44 + fy, r, r * 0.85, n=10))], FRECKLE, alpha=0.85)
    eyes = pose["eyes"]
    for side, state in ((-1, eyes[0]), (1, eyes[1])):
        k.draw_eye(c, m, FACE, side, state, pose["look"])
    k.draw_nose(c, m, FACE)
    k.draw_mouth(c, m, FACE, pose["mouth"], pose["open"])


def draw_fringe(c, pose):
    m = head(pose)
    shapes = [move(m, s) for s in bangs()]
    c.paint(shapes, HAIR, form=0.4, cel=0.8, core=0.35, rim=1.0)
    for i, (top, tip, w, lean) in enumerate(FRINGE):
        tx, ty = top
        px, py = tip
        dark = [(tx + w * 0.14, ty + 4), ((tx + px) / 2 + lean * 0.7 + w * 0.08, (ty + py) / 2),
                (tx + (px - tx) * 0.8 + lean * 0.3, ty + (py - ty) * 0.8)]
        c.taper(move(m, spline(dark, closed=False, n=6)), 1.7, 0.4, HAIR.deep, alpha=0.85)
        if i % 2 == 0:
            light = [(tx - w * 0.2, ty + 10), ((tx + px) / 2 + lean * 0.5 - w * 0.18, (ty + py) / 2 - 4)]
            c.taper(move(m, spline(light, closed=False, n=5)), 1.4, 0.3, HAIR.light, alpha=0.7)
    # the ring of light across her fringe
    k.shine(c, m, shapes, (4, 46), (98, 86), 224, 316, width=7.0, teeth=8, colour=(255, 206, 156), alpha=0.6)
    k.draw_brows(c, m, FACE, pose["brows"])


def draw_hat(c, pose):
    hm = head(pose)
    m, crown, band = hat_shapes(pose)
    am = hm @ m
    # its shadow on her hair and brow
    c.darken([move(hm, band) + (3, 11)], ON_SKIN, alpha=0.8, blur=3.0)
    cr = move(hm, crown)
    c.paint([cr], HAT, form=0.42, cel=1.0, core=0.4)
    for fold in ([(-28, -150), (-44, -118), (-58, -82)], [(30, -158), (26, -124), (22, -86)],
                 [(96, -144), (108, -114), (116, -84)]):
        c.taper(move(am, spline(fold, closed=False, n=6)), 0.5, 0.8, HAT.shadow, mid=2.8, alpha=0.85, clip=[cr])
    c.soft([move(am, ribbon(spline([(-64, -116), (-16, -140), (44, -145)], closed=False, n=8), [2, 10, 2]))], HAT.light,
           alpha=0.8, blur=1.2, clip=[cr])
    # the gold band, embroidered with a row of diamonds
    bd = move(hm, band)
    c.paint([bd], GOLD, line=2.6, form=0.3, cel=0, core=0, rim=0.6)
    middle = spline([(-96, -66), (-30, -55.5), (40, -57), (122, -64)], closed=False, n=8)
    spots, angles = k.along(middle, 10.5)
    for j, ((x, y), a) in enumerate(zip(spots, angles)):
        if j % 2:
            c.over([move(am, move(shift(x, y) @ turn(a), [(-3.2, 0), (0, -2.8), (3.2, 0), (0, 2.8)]))], GOLD.deep)
        else:
            c.over([move(am, oval(x, y, 1.3, 1.3, n=8))], GOLD.light)
    c.cel([bd], core=0.3)
    # the brooch the feathers are pinned with
    bx, by = point(am, (-62, -66))
    c.paint([oval(bx, by, 10.5, 10.5)], GOLD, line=2.4, form=0.3, cel=0.8, core=0, rim=0.6)
    for j in range(10):
        a = math.radians(j * 36)
        c.over([oval(bx + 8.2 * math.cos(a), by + 8.2 * math.sin(a), 1.3, 1.3, n=8)], GOLD.light if j % 2 else GOLD.deep)
    c.paint([oval(bx + 0.5, by, 5.6, 5.6)], GEM, line=1.6, form=0.4, cel=1.0, core=0, rim=0.8, weight=0.2)
    c.over([k.star(bx - 1.6, by - 2.0, 3.4, 45)], (255, 255, 255), alpha=0.95)


def draw_legs(c, pose):
    m = whole(pose)
    if pose["seated"]:
        # sitting on her heels: just the toes of her boots peep out from under the skirt
        for side in (-1, 1):
            _, boot, _ = boot_shapes((side * 30 + 8, -24.0), 0.0)
            c.paint([move(m, boot)], BOOT, cel=0.9, core=0.3)
        return
    sm = skirt_m(pose)
    shape, _ = skirt_shape(pose)
    for side in (-1, 1):
        hip, ankle = leg_ends(pose, side)
        leg = move(m, capsule(hip, ankle, 10.5, 9.0))
        c.paint([leg], T(STOCK_A), form=0.3, cel=0, core=0, rim=0.8)
        # stripes round the stocking
        d = np.array(ankle) - np.array(hip)
        length = math.hypot(*d)
        ang = math.degrees(math.atan2(d[1], d[0])) - 90
        lm = m @ shift(*hip) @ turn(ang)
        stripes = [move(lm, soften([(-14, y), (14, y + 1.5), (14, y + 7.5), (-14, y + 6)], 1, n=2))
                   for y in np.arange(8, length, 12.5)]
        c.over(stripes, STOCK_B, clip=[k.inset(leg, 2.6)])
        c.cel([leg], core=0.3)
        # the skirt's shadow across the tops of her legs
        c.darken([move(sm, shape) + (2, 9)], (186, 150, 196), alpha=0.9, blur=2.5, clip=[leg])
        bm, boot, cuff = boot_shapes(ankle, -0.6 * pose["legs"][0 if side < 0 else 1][0])
        bm = m @ bm
        boot, cuff = move(m, boot), move(m, cuff)
        c.paint([boot], BOOT, cel=0.9, core=0.3)
        c.over([move(bm, soften([(-16, 18.5), (32, 18.5), (32, 27), (-16, 27)], 1, n=2))], BOOT.deep,
               clip=[k.inset(boot, 2.4)])
        for y in (-1, 5):
            c.stroke(move(bm, [(-7, y), (6, y + 5)]), 1.4, LEATHER.edge, alpha=0.9)
            c.stroke(move(bm, [(6, y), (-7, y + 5)]), 1.4, LEATHER.edge, alpha=0.9)
        c.soft([move(bm, oval(20, 14, 4.5, 2.4, tilt=10))], BOOT.light, alpha=0.8, blur=0.8)
        c.paint([cuff], CUFF, line=2.4, cel=0.8, core=0, rim=0.6)
        for x in (-7, 7):
            c.over([move(bm, oval(x, -9, 1.8, 1.8, n=10))], GOLD.base)


def draw_skirt(c, pose):
    m = skirt_m(pose)
    # the petticoat, its lace edge peeping out below
    pet, pet_hem = skirt_shape(pose, longer=8.0, wider=3.0)
    edge_line = spline(pet_hem, closed=False, n=4)
    spots, _ = k.along(edge_line, 7.5)
    scallops = [oval(x, y, 4.4, 4.4, n=12) for x, y in spots]
    c.paint([move(m, pet)] + [move(m, s) for s in scallops], PETTICOAT, line=2.4, form=0, cel=0.7, core=0, rim=0)
    for x, y in spots:
        c.over([move(m, oval(x, y - 2.0, 1.3, 1.3, n=8))], PETTICOAT.shadow)
    # the skirt: plum, pleated, with an embroidered gold hem
    shape, hem = skirt_shape(pose)
    sk = move(m, shape)
    c.paint([sk], SKIRT, form=0.35, cel=0, core=0, rim=1.0)
    hem_y = hem[5][1]
    for x in (-30, -12, 6, 24):
        fold = spline([(x * 0.55, WAIST_Y + 2), (x * 0.95, (WAIST_Y + hem_y) / 2), (x * 1.38, hem_y - 4)], closed=False, n=6)
        c.darken([move(m, ribbon(fold, [1.5, 4.5, 6.5]))], (186, 150, 200), alpha=0.85, blur=1.5, clip=[sk])
        c.soft([move(m, ribbon(fold + (5.5, 0), [1, 3, 4]))], SKIRT.light, alpha=0.35, blur=1.4, clip=[sk])
    line = spline(np.array(hem[::-1]), closed=False, n=4) + (0, -5)
    band = move(m, ribbon(line, 9.5))
    c.over([band], GOLD.base, clip=[k.inset(sk, 2.6)])
    c.stroke(move(m, line + (0, -5.4)), 1.0, SKIRT.edge, alpha=0.7)
    spots, angles = k.along(line, 9.0)
    for j, ((x, y), a) in enumerate(zip(spots, angles)):
        if j % 2:
            c.over([move(m, move(shift(x, y) @ turn(a), [(-3.0, 0), (0, -2.6), (3.0, 0), (0, 2.6)]))], GOLD.deep,
                   clip=[k.inset(sk, 2.6)])
        else:
            c.over([move(m, oval(x, y, 1.2, 1.2, n=8))], GOLD.light, clip=[k.inset(sk, 2.6)])
    c.cel([sk], core=0.35)


def draw_torso(c, pose):
    m = body(pose)
    hm = head(pose)
    blouse, left, right, collar = torso_shapes()
    neck = move(m, capsule((0, -186), (0, -154), 10.5))
    c.paint([neck], SKIN, form=0.2, cel=0.8, core=0, rim=0.5)
    c.darken([move(hm, oval(0, 98, 36, 13))], ON_SKIN, alpha=0.95, blur=2.0, clip=[neck])
    bl = move(m, blouse)
    c.paint([bl], BLOUSE)
    # the bodice, trimmed with gold
    halves = [move(m, left), move(m, right)]
    c.paint(halves, VEST, form=0.35, cel=0, core=0)
    for h in (left, right):
        c.stroke(move(m, k.closed(k.inset(h, 3.4))), 1.6, GOLD.base, alpha=0.95)
        for x, y in k.along(k.closed(k.inset(h, 3.4)), 6.0)[0][::2]:
            c.over([move(m, oval(x, y, 0.9, 0.9, n=6))], GOLD.light)
    for side in (-1, 1):
        seam = spline([(side * 22, -146), (side * 18, -122), (side * 17, -101)], closed=False, n=5)
        c.taper(move(m, seam), 1.2, 1.2, VEST.shadow, alpha=0.9)
    c.cel(halves, core=0.3)
    # laced up the front through gold eyelets, tied in a bow
    ys = (-134, -124, -114)
    for y0, y1 in zip(ys, ys[1:]):
        c.stroke(move(m, [(-7, y0), (7, y1)]), 1.7, LACE)
        c.stroke(move(m, [(7, y0), (-7, y1)]), 1.7, LACE)
    for y in ys:
        for x in (-7, 7):
            c.paint([move(m, oval(x, y, 2.4, 2.4, n=12))], GOLD, line=1.2, form=0, cel=0.6, core=0, rim=0, weight=0)
    for side in (-1, 1):
        loop = spline([(0, -108), (side * 7, -114), (side * 11, -110), (side * 6, -105)], n=4)
        c.paint([move(m, loop)], T(LACE), line=1.4, form=0, cel=0.5, core=0, rim=0, weight=0)
        c.taper(move(m, [(0, -107), (side * 4, -98), (side * 3, -92)]), 1.8, 1.0, LACE)
    # the collar, and the lace at her throat with a gold pin
    c.paint([move(m, collar)], BLOUSE, line=2.4)
    for tier in jabot():
        c.paint([move(m, tier)], BLOUSE, line=2.0, form=0.2, cel=0.7, core=0, rim=0.4, weight=0.3)
    c.paint([move(m, oval(0, -157, 3.6, 3.6, n=16))], GOLD, line=1.4, form=0, cel=0.7, core=0, rim=0, weight=0)
    c.over([move(m, oval(-0.8, -158, 1.2, 1.2, n=8))], (255, 255, 255))
    # the belt, its buckle, and a pouch on her hip
    belt = move(m, soften([(-31, WAIST_Y - 6), (31, WAIST_Y - 6), (31, WAIST_Y + 3), (-31, WAIST_Y + 3)], 2, n=3))
    c.paint([belt], LEATHER, line=2.6, cel=0.8, core=0, rim=0.6)
    c.stroke(move(m, [(-30, WAIST_Y - 1.5), (30, WAIST_Y - 1.5)]), 0.8, STITCH, alpha=0.6)
    buckle = move(m, soften([(-7, WAIST_Y - 9), (7, WAIST_Y - 9), (7, WAIST_Y + 6), (-7, WAIST_Y + 6)], 2.5, n=3))
    c.paint([buckle], GOLD, line=2.0, form=0.3, cel=0.8, core=0, rim=0.6, weight=0.3)
    c.over([move(m, soften([(-3.5, WAIST_Y - 5), (3.5, WAIST_Y - 5), (3.5, WAIST_Y + 2), (-3.5, WAIST_Y + 2)], 1, n=2))],
           LEATHER.shadow)
    c.stroke(move(m, [(-3.5, WAIST_Y - 1.5), (4, WAIST_Y - 1.5)]), 1.4, GOLD.light)
    pouch = move(m, soften([(16, WAIST_Y - 2), (36, WAIST_Y - 3), (38, WAIST_Y + 22), (18, WAIST_Y + 24)], [3, 3, 7, 7], n=4))
    c.paint([pouch], LEATHER, line=2.4, cel=0.9, core=0.3, rim=0.6)
    flap = move(m, spline([(15, WAIST_Y - 4), (38, WAIST_Y - 5), (37, WAIST_Y + 7), (27, WAIST_Y + 12), (17, WAIST_Y + 8)], n=4))
    c.paint([flap], LEATHER, line=2.0, cel=0.6, core=0, rim=0.6, weight=0.3)
    for s in k.dashes(spline([(18, WAIST_Y + 5), (27, WAIST_Y + 9), (35, WAIST_Y + 4)], closed=False, n=6), 2.4, 2.0):
        c.stroke(move(m, s), 0.8, STITCH, alpha=0.8)
    c.paint([move(m, oval(27, WAIST_Y + 7, 2.6, 2.6, n=12))], GOLD, line=1.2, form=0, cel=0.6, core=0, rim=0, weight=0)
    # the shadow her head casts on her shoulders and collar
    c.darken([move(hm, oval(6, 104, 74, 20))], (200, 176, 214), alpha=0.6, blur=4.0)


def draw_strap(c, pose):
    """The lute's strap, over her shoulder and across her front."""
    a = point(body(pose), (24, -160))
    b = point(lute_m(pose), (-68, -8))
    mid = ((a[0] + b[0]) / 2 + 3, (a[1] + b[1]) / 2 + 8)
    path = spline([a, mid, b], closed=False, n=10)
    c.paint([ribbon(path, 8.0)], LEATHER, line=2.2, form=0.2, cel=0.8, core=0, rim=0.5)
    for side in (-1, 1):
        for s in k.dashes(offset_line(path, side * 2.3), 2.6, 2.2):
            c.stroke(s, 0.8, STITCH, alpha=0.8)


def arm_targets(pose):
    """Where her hands are: one on the strings, one on the neck (in the body's units)."""
    lm_ = lute_m(pose)
    bm = body(pose)
    inv = np.linalg.inv(bm)
    strum = pose["strum"]
    on_strings = point(inv @ lm_, (-6 + 3 * strum, 10 + 15 * strum))
    on_neck = point(inv @ lm_, (112 + pose["fret"], 1))
    return on_strings, on_neck


def arm_joints(pose, side):
    """Shoulder, elbow and hand of one arm, in the body's units: the hand on the strings (side
    -1) or on the neck (side 1)."""
    shoulder = (side * SHOULDER_X, SHOULDER_Y)
    strings, neck = arm_targets(pose)
    target = strings if side < 0 else neck
    elbow, hand = reach(shoulder, target, UPPER, FORE, -side * 0.9 if side < 0 else 1.0)
    return shoulder, elbow, hand


def draw_upper_arm(c, pose, side):
    """The sleeve above the elbow and the puff at the shoulder, slashed to show teal beneath."""
    m = body(pose)
    shoulder, elbow, _ = arm_joints(pose, side)
    u = unit(np.subtract(elbow, shoulder))
    q = np.array([-u[1], u[0]])
    sleeve = move(m, capsule(shoulder, elbow, 11.5, 10.0))
    centre = np.array((shoulder[0] + side * 4, shoulder[1] + 4))
    puff = move(m, oval(centre[0], centre[1], 16.5, 14.5))
    c.paint([sleeve, puff], BLOUSE, cel=0.9, core=0.3)
    ang = math.degrees(math.atan2(u[1], u[0]))
    slits = [move(m, oval(*(centre + q * o + u * 1.5), 7.5, 2.1, tilt=ang, n=16)) for o in (-7.5, 0, 7.5)]
    c.paint(slits, VEST, line=1.4, form=0, cel=0.5, core=0, rim=0, weight=0)
    band = move(m, ribbon([np.asarray(shoulder) + u * 15 - q * 12.5, np.asarray(shoulder) + u * 15 + q * 12.5], 4.2))
    c.paint([band], GOLD, line=1.6, form=0, cel=0.6, core=0, rim=0.4, weight=0)


def draw_forearm(c, pose, side):
    """The sleeve below the elbow, the lace at the wrist and the hand."""
    m = body(pose)
    _, elbow, hand = arm_joints(pose, side)
    d = unit(np.subtract(hand, elbow))
    p = np.array([-d[1], d[0]])
    wrist = np.asarray(hand) - d * 7
    c.paint([move(m, capsule(elbow, wrist, 9.5, 8.0))], BLOUSE, line=2.6, cel=0.9, core=0.3)
    flick = pose["flick"] * 14 if side < 0 else 0.0
    hand_ = [move(m, oval(hand[0], hand[1], HAND_R, HAND_R * 0.9, tilt=flick)),
             move(m, oval(hand[0] + side * 3, hand[1] - 8, 4.5, 6, tilt=-20 * side))]
    c.paint(hand_, SKIN, line=2.6, form=0.2, cel=0.8, core=0, rim=0.6)
    for o in (-3.0, 2.0):
        q = np.asarray(hand) + d * 3 + p * o
        c.taper(move(m, [q - d * 2.5 - p * 1.0, q + d * 3.5]), 1.1, 0.4, SKIN.edge, alpha=0.75)
    frill = [move(m, oval(*(wrist + p * o + d * 1.5), 4.2, 4.2, n=14)) for o in (-8, -4, 0, 4, 8)]
    c.paint(frill, BLOUSE, line=2.0, form=0, cel=0.6, core=0, rim=0)


def render(pose):
    """The pose, drawn."""
    pose = {**DEFAULT, **pose}
    c = k.Canvas()
    draw_feathers(c, pose)
    draw_back_hair(c, pose)
    draw_legs(c, pose)
    draw_skirt(c, pose)
    draw_torso(c, pose)
    draw_braid(c, pose)
    draw_face(c, pose)
    draw_fringe(c, pose)
    draw_hat(c, pose)
    draw_strap(c, pose)
    draw_upper_arm(c, pose, 1)              # the arm on the neck: its shoulder behind the lute
    draw_lute(c, pose)
    draw_ribbon(c, pose)
    draw_forearm(c, pose, 1)
    draw_forearm(c, pose, -1)               # the strumming arm lies over the lute
    draw_upper_arm(c, pose, -1)
    k.draw_fx(c, pose["fx"])
    return c.finish()


# ---------------------------------------------------------------- movement

SPRINGS = [
    # key, what it hangs from, how fast it swings back (per second), how soon it settles,
    # how hard her movement throws it about, and how far it may go (units)
    ("braid", lambda p: point(head(p), (-88.0, 140.0)), 2.0, 0.30, 0.9, 64.0),
    ("feather", lambda p: feather_spine(p)[1], 2.4, 0.26, 0.8, 70.0),
    ("ribbon", lambda p: point(lute_m(p), (148.0, 0.0)), 3.0, 0.30, 0.6, 26.0),
]

BEAT = 0.5                                   # one beat at the app's usual 120 beats a minute
OPEN, HAPPY, WIDE, CLOSED = ("open", "open"), ("happy", "happy"), ("wide", "wide"), ("closed", "closed")
NOTE_COLOURS = ((255, 214, 92), (120, 200, 255), (255, 150, 196))
STRINGS_AT = (-10.0, -150.0)                 # roughly where the notes leave the lute, standing


def strum_at(u, sharp=0.75):
    """The strumming hand through one strum: struck at u = 0 (from above the strings to below),
    drawn back up for the next by u = `sharp`."""
    return 1 - 2 * smooth(min(u / sharp, 1.0))


def idle(t):
    """Stands about with her lute: a gentle sway, blinks, a glance aside, and now and then a
    little riff, sung along to."""
    eyes = blink(t, 1.0) or blink(t, 4.7) or OPEN
    glance = bump(t, 1.6, 0.25, 0.8, 0.3)
    riff = bump(t, 2.9, 0.15, 1.5, 0.3)
    u = ((t - 2.9) / 0.38) % 1.0 if 2.9 <= t < 4.5 else 1.0
    pose = dict(eyes=eyes, look=(0.7 * glance, 0.0), tilt=4 * glance + 3 * riff * math.sin(2 * math.pi * t / 0.76),
                sway=2.0 * math.sin(2 * math.pi * t / 3.0) + 3 * riff * math.sin(2 * math.pi * t / 0.76),
                strum=strum_at(u) * riff - 0.6 * (1 - riff), flick=0.6 * riff * (1 - u), fret=-8 * riff * (int(t / 0.76) % 2))
    if riff > 0.5:
        pose.update(eyes=HAPPY if (t % 0.76) < 0.5 else eyes, mouth="sing" if (t % 0.38) < 0.25 else "open",
                    open=0.8, fx=notes_rising(t - 2.9, 1.6, 2, STRINGS_AT[0] + 40, STRINGS_AT[1] - 30, rise=110, size=19,
                                              colours=NOTE_COLOURS))
    return pose


def walk(t):
    """One stride: her legs step, she bobs, and plucks at the strings as she goes."""
    a = 2 * math.pi * t / 0.6
    swing = 22 * math.sin(a)
    return dict(legs=((swing, 8 * max(0.0, -math.cos(a))), (-swing, 8 * max(0.0, math.cos(a)))),
                dy=-5 * abs(math.sin(a)), lean=2.0, sway=1.5 * math.sin(a), tilt=1.5 * math.sin(a),
                strum=-0.4 + 0.3 * math.sin(2 * a), mouth="smile")


def sitting(t):
    """Sat on her heels with the lute on her lap, strumming slowly, eyes half shut and content."""
    eyes = blink(t, 0.8) or ("happy", "happy") if 2.0 < t < 3.6 else (blink(t, 0.8) or (0.35, 0.35))
    u = (t / 1.25) % 1.0
    return dict(seated=True, lute=(6.0, 14.0, 6.0), eyes=eyes, mouth="sing" if 2.0 < t < 3.6 else "smile", open=0.6,
                strum=strum_at(u, 0.9) * 0.8, sway=2.5 * math.sin(2 * math.pi * t / 2.5), tilt=-4 + 3 * math.sin(2 * math.pi * t / 2.5),
                fx=notes_rising(t, 5.0, 2, 30, -110, rise=90, size=16, colours=NOTE_COLOURS) if 2.0 < t < 4.4 else ())


def asleep(t):
    """Dozing on her heels, hugging her lute, her cap slipped down over her eyes. The app adds
    the breathing and the Zs."""
    breath = math.sin(2 * math.pi * t / 4.0)
    return dict(seated=True, lute=(10.0, 4.0, 12.0), eyes=CLOSED, mouth="o" if breath > 0.2 else "smile", open=0.7,
                nod=8.0, tilt=-9.0 + 1.5 * breath, sway=-3.0, hat=(4.0, 18.0, -6.0), strum=0.4, blush=1.0)


def carried(t):
    """Picked up: eyes wide, a little "o", legs kicking, her lute clutched to her."""
    u = 2 * math.pi * t / 0.4
    return dict(eyes=WIDE, mouth="o", brows="up", lean=3 * math.sin(u), sway=4 * math.sin(u + 1.0),
                legs=((24 * math.sin(u), 6 + 4 * math.sin(u)), (-24 * math.sin(u), 6 - 4 * math.sin(u))),
                flare=0.3, strum=-0.8, lute=(4.0, -6.0, 6.0), braid=(-4.0, -14.0))


def falling(t):
    """Dropped: mouth open, skirt flying up, her braid and feather streaming above her."""
    u = 2 * math.pi * t / 0.24
    return dict(eyes=WIDE, mouth="open", brows="up", flare=0.9, legs=((16 + 6 * math.sin(u), 10), (-10 + 6 * math.sin(u + 2), 12)),
                strum=-1.0, lute=(0.0, -10.0, 10.0), braid=(10.0, -46.0), feather=(16.0, -26.0), hat=(0.0, -10.0, 6.0))


def merry_strum(t):
    """Strum Along: a strum on every beat, a sway every two, singing on one beat and grinning
    on the next."""
    u = (t / BEAT) % 1.0
    first = t < BEAT
    return dict(strum=strum_at(u), flick=1 - u, sway=5 * math.sin(2 * math.pi * t / 1.0), tilt=4 * math.sin(2 * math.pi * t / 1.0),
                dy=-9 * k.kick(t, BEAT, 7.0), squash=0.03 * k.kick(t, BEAT, 7.0), eyes=HAPPY if first else OPEN,
                mouth="sing" if first else "grin", open=0.9,
                fx=notes_rising(t, 1.0, 2, STRINGS_AT[0] + 30, STRINGS_AT[1] - 20, rise=120, size=19, colours=NOTE_COLOURS))


def ballad(t):
    """Ballad: one slow strum a beat, eyes closed, swaying to it and singing softly."""
    u = (t / BEAT) % 1.0
    sway = math.sin(2 * math.pi * t / 2.0)
    return dict(strum=-math.cos(math.pi * u), sway=7 * sway, tilt=6 * sway, lean=1.5 * sway, eyes=CLOSED, mouth="sing",
                open=0.55 + 0.3 * abs(math.sin(math.pi * t / BEAT)), blush=1.0,
                fx=notes_rising(t, 2.0, 3, STRINGS_AT[0] + 20, STRINGS_AT[1] - 30, rise=150, drift=40, size=18,
                                colours=((255, 170, 210), (200, 170, 255), (255, 214, 120))))


def jig(t):
    """Jig: a hop on every beat, kicking out one foot and then the other, strumming twice a beat."""
    u = (t / BEAT) % 1.0
    side = 1 if t < BEAT else -1
    hop = math.sin(math.pi * min(u / 0.7, 1.0)) if u < 0.7 else 0.0
    kick_ = hop
    legs = ((-34 * kick_ if side > 0 else 6 * kick_, 22 * kick_ if side > 0 else 4 * kick_),
            (6 * kick_ if side > 0 else -34 * kick_, 4 * kick_ if side > 0 else 22 * kick_))
    return dict(legs=legs, dy=-26 * hop, squash=-0.04 * hop + 0.05 * (1 - hop) * (u > 0.7), flare=0.5 * hop,
                lean=4 * side * hop, sway=-4 * side * hop, strum=strum_at((t / (BEAT / 2)) % 1.0, 0.8), flick=0.6,
                eyes=HAPPY if u < 0.5 else WIDE, mouth="grin", tilt=5 * side * hop)


def grand_finale(t):
    """Grand Finale: quick strums building up as she crouches, then a leap with the lute held
    high in a burst of sparks and notes, and a little bow."""
    fx = ()
    if t < 1.0:                                       # two beats of quick strums, winding up
        build = t / 1.0
        pose = dict(strum=strum_at((t / (BEAT / 4)) % 1.0, 0.8), flick=0.8, crouch=0.45 * smooth(build),
                    eyes=("narrow", "narrow") if t > 0.4 else OPEN, mouth="firm" if t > 0.4 else "smile",
                    sway=2 * math.sin(2 * math.pi * t / 0.25), dy=0.0)
    elif t < 1.5:                                     # the leap
        u = (t - 1.0) / 0.5
        hop = math.sin(math.pi * u)
        pose = dict(strum=1.0, crouch=0.45 * (1 - smooth(u * 3)), dy=-70 * hop, flare=0.8 * hop,
                    legs=((14 * hop, 16 * hop), (-18 * hop, 22 * hop)),
                    lute=(14 * hop, -46 * hop, -38 * hop), eyes=HAPPY, mouth="shout", open=1.0, tilt=-6 * hop)
        fx = burst(t, 1.12, 0.6, (60, -330), 140, count=10, size=23, colours=((255, 230, 140), (255, 255, 255), (140, 210, 255)))
        fx += notes_rising(t - 1.1, 0.9, 4, 40, -260, rise=140, drift=60, size=20, colours=NOTE_COLOURS)
    else:                                             # land, and bow
        u = (t - 1.5) / 0.5
        bow = math.sin(math.pi * min(u * 1.2, 1.0))
        pose = dict(strum=-0.6, nod=12 * bow, tilt=-8 * bow, lean=-3 * bow, eyes=HAPPY, mouth="smile", blush=1.0,
                    squash=0.06 * (1 - u) * (u < 0.3))
        fx = burst(t, 1.12, 0.6, (60, -330), 140, count=10, size=23, colours=((255, 230, 140), (255, 255, 255), (140, 210, 255)))
    pose["fx"] = fx
    return pose


CLIPS = {
    # key: file name (without the grid size and ending), name in the Dance move menu, the clip,
    # its length in seconds, frames a second (one that divides 500, the rate clips are sampled at)
    "idle": ("idle", None, idle, 6.0, 10),
    "walk": ("walk", None, walk, 0.6, 20),
    "sit": ("sit", None, sitting, 5.0, 10),
    "sleep": ("sleep", None, asleep, 4.0, 10),
    "dance": ("dance", "Strum Along", merry_strum, 1.0, 20),
    "dance_ballad": ("dance_ballad", "Ballad", ballad, 2.0, 20),
    "dance_jig": ("dance_jig", "Jig", jig, 1.0, 20),
    "dance_grand_finale": ("dance_grand_finale", "Grand Finale", grand_finale, 2.0, 20),
    "drag": ("drag", None, carried, 0.4, 20),
    "fall": ("fall", None, falling, 0.24, 25),
}


# ---------------------------------------------------------------- preview

def preview(poses, name="preview.png"):
    images = [Image.fromarray(render(p), "RGBA") for p in poses]
    w, h = images[0].size
    board = Image.new("RGBA", (w * len(images), h), (52, 56, 84, 255))
    for i, im in enumerate(images):
        board.alpha_composite(im, (i * w, 0))
    board.save(HERE / name)


def main():
    k.make_pack(PACK, HERE, "Lark", 160, CLIPS, render, DEFAULT, SPRINGS)


if __name__ == "__main__":
    if "--preview" not in sys.argv:
        main()
    else:
        preview([{}, dict(eyes=("happy", "happy"), mouth="sing", strum=0.8, sway=6, tilt=6),
                 dict(eyes=("closed", "closed"), mouth="o", seated=True, nod=6, tilt=-8),
                 dict(eyes=("wide", "wide"), mouth="open", brows="up", legs=((30, 10), (-20, 14)), dy=-40, flare=0.6),
                 dict(eyes=("happy", "happy"), mouth="grin", crouch=0.7, lute=(10, -40, -40)),
                 dict(eyes=("narrow", "narrow"), mouth="smirk", feather=(30, 20), braid=(-20, -10), ribbon=(-14, 6))])
