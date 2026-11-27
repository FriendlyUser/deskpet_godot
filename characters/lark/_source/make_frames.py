#!/usr/bin/env python3
"""Draws Lark, the bard, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py --sheet     # also saves sheet.png, every frame on one page
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py --preview   # only draws preview.png: a few poses side by side

Nothing here starts from a picture. Lark is drawn by this script, with the drawing kit in
characters/_chibi: a girl with a copper bob and one braid, freckles and blue eyes, a teal
bard's cap with a long cream feather tipped in scarlet, a cream blouse with puffed sleeves
under a laced teal vest, a plum skirt with a gold hem, striped stockings and brown boots. She
carries a honey-coloured lute with a red ribbon on its neck, and plays it.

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
from chibi import (arc, bend, blink, bump, burst, capsule, ease, kick, mix, move, notes_rising, oval,  # noqa: E402
                   point, ribbon, shade, shift, smooth, soften, spline, stretch, turn)

# ---------------------------------------------------------------- colours

INK = (66, 34, 52)                         # a deep plum-brown rather than black
SKIN = (255, 228, 210)
SKIN_SH = (244, 190, 168)
HAIR = (214, 104, 54)
HAIR_SH = (164, 64, 40)
HAIR_HI = (250, 168, 112)
HAT = (40, 136, 140)
HAT_SH = (26, 94, 104)
HAT_HI = (92, 186, 186)
GOLD = (240, 190, 84)
GOLD_SH = (196, 132, 48)
FEATHER = (255, 248, 232)
FEATHER_SH = (226, 212, 196)
SCARLET = (226, 64, 58)
BLOUSE = (255, 246, 230)
BLOUSE_SH = (230, 212, 196)
VEST = (40, 136, 140)
VEST_SH = (26, 94, 104)
LACE = (120, 70, 44)
SKIRT = (120, 58, 108)
SKIRT_SH = (86, 38, 80)
STOCK_A = (255, 244, 226)
STOCK_B = (120, 58, 108)
BOOT = (138, 84, 52)
BOOT_SH = (100, 58, 36)
CUFF = (198, 146, 98)
BELT = (122, 74, 44)
WOOD = (232, 168, 92)                       # the lute's face
WOOD_SH = (196, 126, 64)
BOWL = (186, 104, 48)                       # its back, seen round the edge
NECK = (104, 58, 36)
NECK_SH = (74, 40, 26)
STRING = (255, 240, 210)
RIBBON = (220, 52, 58)
RIBBON_SH = (160, 30, 44)
FRECKLE = (214, 140, 100)

k.configure(box=(-320, -600, 320, 40), ink=INK, line=3.2, out=0.8)

FACE = k.Face(eye_x=37.0, eye_y=24.0, eye_rx=18.5, eye_ry=24.0, turned=5.0, mouth_y=60.0, brow_y=-12.0,
              blush=(57.0, 48.0, 13.0, 7.0), skin=SKIN, iris=((34, 76, 168), (118, 196, 248)), pupil=(24, 30, 72),
              lash=INK, cheek=(255, 118, 118), brow=(150, 68, 42), mouth_in=(150, 44, 60), tongue=(244, 128, 136))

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

def head_shape():
    return spline([(0, -95), (62, -76), (92, -24), (93, 22), (82, 56), (52, 82), (0, 93), (-52, 82), (-82, 56),
                   (-93, 22), (-92, -24), (-62, -76)], n=10)


def back_hair():
    return spline([(0, -114), (72, -96), (110, -52), (120, 0), (117, 46), (124, 82), (138, 102), (112, 106), (92, 92),
                   (60, 86), (0, 82), (-60, 86), (-92, 92), (-112, 106), (-136, 100), (-124, 82), (-118, 46),
                   (-120, 0), (-110, -52), (-72, -96)], n=8)


def lock(top, tip, width, lean):
    """One lock of the fringe: from `top` (where it leaves the cap) to its point at `tip`,
    `width` across at the top and curving `lean` units sideways on the way."""
    (tx, ty), (px, py) = top, tip
    mx, my = (tx + px) / 2 + lean, (ty + py) / 2
    return spline([(tx - width / 2, ty), (mx - width * 0.42, my), (px, py), (mx + width * 0.42, my - 2),
                   (tx + width / 2, ty)], n=6)


def bangs():
    """The hair over her forehead and down the sides of her face: a cap of hair and the locks
    of the fringe, drawn as one."""
    cap = spline([(-100, -6), (-94, -66), (-54, -106), (0, -116), (54, -106), (94, -66), (102, -6), (78, -40),
                  (0, -60), (-78, -40)], n=8)
    locks = [lock((-84, -56), (-96, 74), 26, -6), (lock((-66, -60), (-74, 6), 30, -8)),
             lock((-44, -64), (-48, -2), 30, -6), lock((-22, -66), (-24, 8), 30, -4), lock((0, -66), (-2, -6), 28, 2),
             lock((22, -66), (26, 6), 30, 5), lock((44, -64), (52, -4), 30, 7), lock((66, -60), (76, 10), 30, 8),
             lock((86, -54), (98, 70), 26, 6)]
    return [cap] + locks


def hair_strands():
    """Darker lines down the locks of the fringe."""
    return [[(-24, -50), (-24, -22)], [(24, -50), (26, -18)], [(-46, -48), (-48, -16)], [(46, -48), (50, -18)],
            [(88, -30), (92, 10), (94, 46)], [(-86, -30), (-90, 10), (-92, 50)]]


def hat_shapes(pose):
    """The cap's crown and its band, in the head's units."""
    dx, dy, a = pose["hat"]
    m = shift(dx, dy) @ turn(8 + a, about=(10, -86))
    crown = spline([(-98, -70), (-94, -112), (-58, -146), (2, -162), (70, -156), (122, -128), (148, -96), (144, -72),
                    (122, -62), (40, -66), (-40, -64)], n=10)
    band = spline([(-98, -74), (-30, -62), (40, -64), (120, -70), (124, -58), (40, -50), (-30, -48), (-100, -60)], n=6)
    return m, move(m, crown), move(m, band)


FEATHER_ROOT = (-60.0, -78.0)


def feather_spine(pose):
    """The feather's quill, from the brooch on the cap's band up and back over her head."""
    m = head(pose) @ hat_shapes(pose)[0]
    spine = spline([FEATHER_ROOT, (-88, -116), (-122, -152), (-166, -174), (-212, -172)], closed=False, n=9)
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


def boot_shape(ankle, angle):
    """A boot round the ankle at `ankle` (its sole 24 units below), toe to the right."""
    m = shift(*ankle) @ turn(angle)
    boot = soften([(-12, -4), (11, -4), (12, 10), (26, 13), (30, 20), (26, 24), (-13, 24), (-14, 14)],
                  [6, 4, 6, 8, 6, 4, 6, 6], n=6)
    cuff = soften([(-14, -10), (14, -10), (15, 0), (-15, 0)], 3, n=4)
    return move(m, boot), move(m, cuff)


def skirt_shape(pose):
    """The skirt, from her waist to its hem, flaring out as it swings."""
    flare = pose["flare"] + (0.35 if pose["seated"] else 0.0)
    hem_y = -64.0 + (SEAT * 0.55 if pose["seated"] else 0.0)
    half = 58.0 + 26.0 * flare
    top = [(-31, WAIST_Y - 4), (31, WAIST_Y - 4)]
    hem = []
    for i in range(11):
        u = i / 10
        x = half - 2 * half * u
        hem.append((x, hem_y + 3.5 * math.sin(u * math.pi * 5) - 10 * flare * math.sin(u * math.pi)))
    return spline(top + [(46 + 10 * flare, (WAIST_Y + hem_y) / 2)] + hem + [(-46 - 10 * flare, (WAIST_Y + hem_y) / 2)], n=6), hem


def torso_shapes():
    blouse = soften([(-35, -160), (35, -160), (31, -122), (27, -98), (-27, -98), (-31, -122)], [12, 12, 6, 4, 4, 6], n=6)
    vest = soften([(-33, -148), (-11, -150), (0, -122), (11, -150), (33, -148), (29, -100), (-29, -100)],
                  [8, 3, 2, 3, 8, 4, 4], n=6)
    collar = spline([(-17, -166), (-8, -160), (0, -164), (8, -160), (17, -166), (14, -156), (0, -150), (-14, -156)], n=4)
    return blouse, vest, collar


# ---------------------------------------------------------------- drawing

def draw_lute(c, pose):
    m = lute_m(pose)
    body_ = spline([(-74, 0), (-66, -36), (-36, -50), (0, -47), (30, -31), (52, -12), (58, 0), (52, 12), (30, 31),
                    (0, 47), (-36, 50), (-66, 36)], n=10)
    neck = soften([(46, -8), (150, -7), (150, 7), (46, 8)], 2, n=3)
    pegbox = soften([(146, -9), (166, -11), (192, 2), (186, 13), (146, 9)], 4, n=4)
    # pegs: little knobs either side of the pegbox
    for i in range(3):
        x = 158 + 10 * i
        c.part([move(m, oval(x, -12 + 4 * i, 4.5, 3.5))], NECK_SH, line=1.8)
        c.part([move(m, oval(x + 2, 13 - 2 * i, 4.5, 3.5))], NECK_SH, line=1.8)
    c.part([move(m, pegbox)], NECK_SH, line=2.6)
    c.part([move(m, neck)], NECK, line=2.6, shadow=NECK_SH)
    for x in (70, 92, 112, 130):
        c.stroke(move(m, [(x, -6), (x, 6)]), 1.4, (214, 190, 150))
    c.part([move(m, body_)], BOWL, line=3.0)
    face = k.inset(body_, 6.0)
    c.fill(move(m, face), WOOD)
    c.over([move(m, face)], WOOD_SH, clip=[move(m, k.inset(body_, 6.0) + (8, 10))], alpha=0.0)
    c.over([move(m, oval(-18, 22, 46, 18, tilt=-8))], WOOD_SH, alpha=0.35, clip=[move(m, face)])
    # the rosette: a dark hole with a ring of fretwork round it
    c.part([move(m, oval(-2, 0, 15, 15))], (74, 40, 30), line=2.0)
    for i in range(8):
        a = i * math.pi / 4
        c.stroke(move(m, [(-2 + 8 * math.cos(a), 8 * math.sin(a)), (-2 + 13 * math.cos(a), 13 * math.sin(a))]), 1.4, GOLD)
    c.stroke(move(m, arc(-2, 0, 18, 18, 0, 360, n=40)), 1.6, GOLD_SH)
    # the bridge, and the strings running from it up the neck
    c.part([move(m, soften([(-56, -14), (-48, -14), (-48, 14), (-56, 14)], 2, n=3))], NECK, line=1.8)
    for s in (-4.5, -1.5, 1.5, 4.5):
        c.stroke(move(m, [(-52, s), (150, s * 0.8)]), 0.9, STRING)
    # a shine on the bowl's edge
    c.over([move(m, ribbon(spline([(-60, -30), (-34, -44), (0, -43)], closed=False, n=6), [2, 4, 2]))],
           (255, 236, 200), alpha=0.7)


def draw_ribbon(c, pose):
    """The red bow tied where the lute's neck meets the pegbox, its two ends trailing."""
    m = lute_m(pose)
    knot = point(m, (148, 0))
    off = pose["ribbon"]
    for side, (dx, dy) in ((-1, (-6, 34)), (1, (8, 38))):
        tail = spline([(0, 0), (dx * 0.3, dy * 0.35), (dx * 0.7 + side * 4, dy * 0.7), (dx, dy)], closed=False, n=6)
        tail = bend(tail, (0, 0), off, 40) + knot
        c.part([ribbon(tail, np.linspace(7, 9, len(tail)))], RIBBON, line=2.0)
    for side in (-1, 1):
        loop = spline([(0, 0), (side * 9, -9), (side * 16, -4), (side * 13, 5), (side * 4, 3)], n=5)
        c.part([move(turn(-20 + 30 * side), loop) + knot], RIBBON, line=2.0, shadow=RIBBON_SH)
    c.part([oval(knot[0], knot[1], 4.5, 4.5)], RIBBON_SH, line=2.0)


def draw_feather(c, pose):
    spine, root = feather_spine(pose)
    spine = bend(spine, root, pose["feather"], 150)
    n = len(spine)
    u = np.linspace(0, 1, n)
    widths = 5 + 44 * np.sin(np.pi * np.clip(u * 1.04, 0, 1)) ** 0.75 * (1 - 0.3 * u)
    plume = ribbon(spine, widths)
    c.part([plume], FEATHER, line=2.6, shadow=FEATHER_SH)
    # the scarlet tip
    tip_from = int(n * 0.62)
    c.over([ribbon(spine[tip_from:], widths[tip_from:] - 3)], SCARLET, clip=[k.inset(plume, 2.4)])
    # its barbs, slanting back from the quill
    along = np.gradient(spine, axis=0)
    along /= np.maximum(np.hypot(along[:, 0], along[:, 1]), 1e-9)[:, None]
    across = np.stack([-along[:, 1], along[:, 0]], 1)
    for i in range(3, n - 3, 2):
        for side in (-1, 1):
            a = spine[i]
            b = a + across[i] * side * widths[i] * 0.44 - along[i] * 10
            c.stroke([a, b], 1.1, shade(FEATHER_SH, 0.12) if i < tip_from else shade(SCARLET, 0.25), alpha=0.75)
    c.stroke(spine[: n - 2], 1.6, shade(FEATHER_SH, 0.2))


def draw_braid(c, pose):
    m = head(pose)
    root = BRAID_ROOT
    off = pose["braid"]
    links = braid_links()
    for i, (x, y, rx, ry, tilt) in enumerate(links):
        centre = bend(np.array([(x, y)]), root, off, 120)[0]
        c.part([move(m, oval(centre[0], centre[1], rx, ry, tilt=tilt))], HAIR, line=2.6, shadow=HAIR_SH)
        c.stroke(move(m, [(centre[0] - rx * 0.5, centre[1] - ry * 0.2), (centre[0] + rx * 0.4, centre[1] + ry * 0.35)]),
                 1.2, HAIR_SH)
    # the ribbon round its end, and the tuft below it
    x, y = bend(np.array([(-86, 196)]), root, off, 120)[0]
    tuft = spline([(x - 7, y - 4), (x + 7, y - 4), (x + 10, y + 12), (x + 4, y + 22), (x, y + 14), (x - 5, y + 22),
                   (x - 10, y + 10)], n=4)
    c.part([move(m, tuft)], HAIR, line=2.4, shadow=HAIR_SH)
    c.part([move(m, soften([(x - 10, y - 10), (x + 10, y - 10), (x + 10, y - 1), (x - 10, y - 1)], 3, n=3))],
           HAT, line=2.0)


def draw_head(c, pose):
    m = head(pose)
    c.part([move(m, back_hair())], HAIR, shadow=HAIR_SH)


def draw_face(c, pose):
    m = head(pose)
    c.part([move(m, head_shape())], SKIN)
    # the fringe's shadow on her forehead: the fringe again, a little lower
    c.over([move(m, s + (3, 9)) for s in bangs()], SKIN_SH, alpha=0.7, clip=[move(m, k.inset(head_shape(), 3.0))])
    k.draw_blush(c, m, FACE, pose["blush"])
    for side, x in ((-1, -26), (1, 32)):
        for j, (fx, fy) in enumerate(((0, 0), (8, -3), (5, 6))):
            c.over([move(m, oval(x + side * fx, 44 + fy, 1.8, 1.6))], FRECKLE, alpha=0.9)
    eyes = pose["eyes"]
    for side, state in ((-1, eyes[0]), (1, eyes[1])):
        k.draw_eye(c, m, FACE, side, state, pose["look"])
    k.draw_mouth(c, m, FACE, pose["mouth"], pose["open"])


def draw_fringe(c, pose):
    m = head(pose)
    c.part([move(m, s) for s in bangs()], HAIR, shadow=HAIR_SH)
    for strand in hair_strands():
        c.taper(move(m, spline(strand, closed=False, n=5)), 1.6, 0.6, HAIR_SH)
    # the shine across the top of the fringe
    for x0, x1, y in ((-66, -30, -72), (-12, 30, -80), (44, 76, -68)):
        c.over([move(m, ribbon(spline([(x0, y + 4), ((x0 + x1) / 2, y), (x1, y + 4)], closed=False, n=6), [2, 6, 2]))],
               HAIR_HI, alpha=0.9)
    k.draw_brows(c, m, FACE, pose["brows"])


def draw_hat(c, pose):
    hm = head(pose)
    m, crown, band = hat_shapes(pose)
    c.part([move(hm, crown)], HAT, shadow=HAT_SH)
    c.over([move(hm, ribbon(spline([(-60, -118), (-10, -138), (50, -140)], closed=False, n=8), [3, 9, 3]))], HAT_HI,
           alpha=0.8, clip=[move(hm, crown)])
    c.part([move(hm, band)], GOLD, line=2.6, shadow=GOLD_SH)
    brooch = point(hm @ m, (-62, -66))
    c.part([oval(brooch[0], brooch[1], 9, 9)], GOLD, line=2.4, shadow=GOLD_SH)
    c.part([oval(brooch[0] + 0.5, brooch[1], 4.2, 4.2)], SCARLET, line=1.6)


def draw_legs(c, pose):
    m = whole(pose)
    if pose["seated"]:
        # sitting on her heels: just the toes of her boots peep out from under the skirt
        for side in (-1, 1):
            boot, _ = boot_shape((side * 30 + 8, -24.0), 0.0)
            c.part([move(m, boot)], BOOT, shadow=BOOT_SH)
        return
    for side in (-1, 1):
        hip, ankle = leg_ends(pose, side)
        leg = capsule(hip, ankle, 10.5, 9.5)
        c.part([move(m, leg)], STOCK_A)
        # stripes round the stocking
        d = np.array(ankle) - np.array(hip)
        length = math.hypot(*d)
        ang = math.degrees(math.atan2(d[1], d[0])) - 90
        lm = shift(*hip) @ turn(ang)
        stripes = [soften([(-14, y), (14, y), (14, y + 6), (-14, y + 6)], 1, n=2) for y in np.arange(8, length, 12)]
        c.over([move(m @ lm, s) for s in stripes], STOCK_B, clip=[move(m, k.inset(leg, 3.0))])
        boot, cuff = boot_shape(ankle, -0.6 * pose["legs"][0 if side < 0 else 1][0])
        c.part([move(m, boot)], BOOT, shadow=BOOT_SH)
        c.part([move(m, cuff)], CUFF, line=2.6)


def draw_skirt(c, pose):
    m = body(pose) if not pose["seated"] else whole(pose) @ shift(0, hips_drop(pose))
    shape, hem = skirt_shape(pose)
    c.part([move(m, shape)], SKIRT, shadow=SKIRT_SH)
    # pleats
    for x in (-28, -10, 8, 26):
        c.stroke(move(m, spline([(x * 0.6, WAIST_Y + 4), (x * 0.95, (WAIST_Y + hem[5][1]) / 2), (x * 1.35, hem[5][1] - 8)],
                                closed=False, n=5)), 1.4, SKIRT_SH)
    # the gold hem
    hem_line = np.array(hem)
    band = ribbon(spline(hem_line[::-1], closed=False, n=4) + (0, -5), 9.0)
    c.over([move(m, band)], GOLD, clip=[move(m, k.inset(shape, 2.6))])
    c.part([move(m, soften([(-31, WAIST_Y - 6), (31, WAIST_Y - 6), (31, WAIST_Y + 3), (-31, WAIST_Y + 3)], 2, n=3))],
           BELT, line=2.6)
    c.part([move(m, soften([(-6, WAIST_Y - 8), (6, WAIST_Y - 8), (6, WAIST_Y + 5), (-6, WAIST_Y + 5)], 2, n=3))],
           GOLD, line=2.0)


def draw_torso(c, pose):
    m = body(pose)
    blouse, vest, collar = torso_shapes()
    c.part([move(m, capsule((0, -184), (0, -156), 10))], SKIN, shadow=SKIN_SH)
    c.part([move(m, blouse)], BLOUSE, shadow=BLOUSE_SH)
    c.part([move(m, vest)], VEST, shadow=VEST_SH)
    # the lacing up the front of the vest
    for y in (-140, -128, -116):
        c.stroke(move(m, [(-9, y - 3), (9, y + 5)]), 1.6, LACE)
        c.stroke(move(m, [(9, y - 3), (-9, y + 5)]), 1.6, LACE)
    for side in (-1, 1):
        c.stroke(move(m, spline([(side * 12, -148), (side * 3, -126), (side * 2, -104)], closed=False, n=5)), 2.0, GOLD)
    c.part([move(m, collar)], BLOUSE, line=2.4, shadow=BLOUSE_SH)


def arm_targets(pose):
    """Where her hands are: one on the strings, one on the neck (in the body's units)."""
    lm_ = lute_m(pose)
    bm = body(pose)
    inv = np.linalg.inv(bm)
    strum = pose["strum"]
    on_strings = point(inv @ lm_, (-6 + 3 * strum, 10 + 15 * strum))
    on_neck = point(inv @ lm_, (112 + pose["fret"], 1))
    return on_strings, on_neck


def draw_arm(c, pose, side):
    m = body(pose)
    shoulder = (side * SHOULDER_X, SHOULDER_Y)
    strings, neck = arm_targets(pose)
    target = strings if side < 0 else neck
    elbow, hand = reach(shoulder, target, UPPER, FORE, -side * 0.9 if side < 0 else 1.0)
    sleeve = capsule(shoulder, elbow, 11.5, 10.0)
    puff = oval(shoulder[0] + side * 4, shoulder[1] + 4, 16, 14)
    cuff = oval(elbow[0], elbow[1], 10.5, 8.5, tilt=math.degrees(math.atan2(elbow[1] - shoulder[1], elbow[0] - shoulder[0])) + 90)
    fore = capsule(elbow, hand, 7.5, 6.5)
    c.part([move(m, fore)], SKIN, shadow=SKIN_SH)
    c.part([move(m, sleeve), move(m, puff)], BLOUSE, shadow=BLOUSE_SH)
    c.part([move(m, cuff)], BLOUSE, line=2.4, shadow=BLOUSE_SH)
    flick = pose["flick"] * 14 if side < 0 else 0.0
    hand_shape = oval(hand[0], hand[1], HAND_R, HAND_R * 0.9, tilt=flick)
    thumb = oval(hand[0] + side * 3, hand[1] - 8, 4.5, 6, tilt=-20 * side)
    c.part([move(m, hand_shape), move(m, thumb)], SKIN, shadow=SKIN_SH)


def render(pose):
    """The pose, drawn."""
    pose = {**DEFAULT, **pose}
    c = k.Canvas()
    draw_feather(c, pose)
    draw_head(c, pose)
    draw_legs(c, pose)
    draw_skirt(c, pose)
    draw_torso(c, pose)
    draw_braid(c, pose)
    draw_face(c, pose)
    draw_fringe(c, pose)
    draw_hat(c, pose)
    draw_lute(c, pose)
    draw_ribbon(c, pose)
    draw_arm(c, pose, 1)
    draw_arm(c, pose, -1)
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
