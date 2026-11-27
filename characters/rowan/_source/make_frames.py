#!/usr/bin/env python3
"""Draws Rowan, the swordsman, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py --sheet     # also saves sheet.png, every frame on one page
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py --preview   # only draws preview.png: a few poses side by side

Nothing here starts from a picture. Rowan is drawn by this script, with the drawing kit in
characters/_chibi: a boy with spiky chestnut hair and a cowlick that will not lie down, amber
eyes and a plaster on his cheek, a long crimson scarf, a navy tunic under a riveted steel
breastplate with a rowan leaf on it, a steel shoulder guard, leather bracers and brown boots.
He carries a steel sword with a sapphire in its gold cross-guard, and an empty scabbard rides
at his belt.

Each clip is a small function of time that returns a pose. The ends of his scarf and his
cowlick hang on springs: when he hops, spins or swings they are left behind, swing back and
settle. His sword hand goes where the clip says and his arm follows it; the sword is drawn
behind him, between his body and his head, or in front of his face, as the move needs.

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
from chibi import (arc, bend, blink, bump, burst, capsule, ease, move, oval, point, ribbon,  # noqa: E402
                   shift, smooth, soften, spline, stretch, turn)

# ---------------------------------------------------------------- colours
# Each colour is a Tone from the kit: the colour itself and the colours it goes in shadow,
# in deep shadow, in the light, along the rim of light, and its edge. The kit works out any
# not given here.

INK = (40, 34, 58)

k.configure(box=(-400, -640, 400, 70), ink=INK, line=3.0, out=0.8)

T = k.Tone
SKIN = T((255, 226, 204), shadow=(246, 186, 166), deep=(228, 146, 138), light=(255, 242, 228), rim=(255, 236, 226),
         edge=(160, 84, 72))
ON_SKIN = (240, 178, 180)                  # what a shadow cast on his skin multiplies it by
HAIR = T((136, 80, 48), shadow=(94, 50, 40), deep=(62, 30, 34), light=(204, 142, 92), rim=(230, 188, 152),
         edge=(46, 24, 28))
HAIR_UNDER = T((92, 50, 38), shadow=(66, 34, 34), edge=(40, 20, 26))   # the layer of spikes behind
SCARF = T((212, 50, 60), shadow=(158, 28, 54), deep=(112, 16, 46), light=(252, 116, 110), edge=(86, 14, 36))
TUNIC = T((52, 82, 150), light=(112, 142, 198), edge=(22, 30, 66))
STEEL = T((210, 220, 236), shadow=(130, 142, 174), deep=(86, 94, 130), light=(255, 255, 255), rim=(228, 242, 255),
          edge=(52, 58, 90))
LEATHER = T((134, 84, 50), light=(190, 138, 96), edge=(60, 34, 28))
STRAP = T((102, 60, 40), edge=(48, 26, 24))
SHEATH = T((120, 52, 48), light=(176, 100, 90), edge=(54, 22, 26))
STITCH = (230, 196, 150)
TROUSERS = T((74, 68, 88), light=(118, 112, 136), edge=(30, 26, 42))
BOOT = T((126, 78, 48), light=(186, 134, 94), edge=(58, 32, 26))
CUFF = T((172, 118, 76), edge=(84, 50, 32))
GOLD = T((242, 194, 88), shadow=(208, 136, 58), deep=(162, 94, 44), light=(255, 242, 180), rim=(255, 248, 216),
         edge=(118, 66, 30))
GEM = T((70, 146, 236), shadow=(36, 90, 190), deep=(24, 52, 140), light=(170, 214, 255), edge=(18, 34, 90))
BLADE = T((236, 242, 252), shadow=(164, 178, 204), deep=(110, 122, 156), light=(255, 255, 255), rim=(232, 244, 255),
          edge=(58, 64, 96))
GRIP = T((98, 58, 38), edge=(44, 24, 20))
PLASTER = T((252, 236, 208), shadow=(236, 210, 184), edge=(176, 132, 104))
BERRY = (226, 58, 50)
WIND = (214, 236, 255)

FACE = k.Face(eye_x=37.0, eye_y=26.0, eye_rx=17.5, eye_ry=23.0, turned=5.0, mouth_y=60.0, brow_y=-4.0,
              blush=(56.0, 48.0, 12.0, 6.0), skin=SKIN.base, skin_shadow=SKIN.shadow,
              iris=((138, 74, 20), (252, 202, 92)), glint=(255, 228, 160), pupil=(60, 28, 14), lash=(46, 30, 40),
              cheek=(255, 130, 118), brow=HAIR.shadow, mouth_in=(146, 42, 50), tongue=(240, 126, 128), flicks=1)

# ---------------------------------------------------------------- his shape
# Standing, in units: the floor is y = 0, and he is about 370 units tall to the tip of his
# hair.

HEAD = (0.0, -258.0)
NECK_Y = -168.0
SHOULDER_Y = -152.0
SHOULDER_X = 34.0
WAIST_Y = -102.0
HIP_Y = -88.0
HIP_X = 16.0
UPPER, FORE, HAND_R = 27.0, 25.0, 10.5
CROUCH = 36.0
SEAT = 54.0

REST_SWORD = (30.0, -112.0, -52.0)     # sword hand (body units) and the blade's angle: resting on his shoulder
REST_OFF = (-42.0, -104.0)             # the other hand: a fist on his hip

DEFAULT = dict(eyes=("open", "open"), look=(0.0, 0.0), mouth="smile", open=1.0, brows="soft", blush=0.7,
               tilt=0.0, nod=0.0, sway=0.0,
               sword=REST_SWORD,                       # hand x, y (body units) and the blade's angle (0 points right, -90 up)
               layer="mid",                            # the sword: "back" (behind him), "mid" (behind his head), "front"
               glow=0.0,                               # how brightly the blade shines
               off=REST_OFF,                           # where the other hand is
               legs=((0.0, 0.0), (0.0, 0.0)), crouch=0.0, seated=False,
               spin=0.0, smear=0.0,                    # degrees turned round (0 faces us), and the blur of a fast turn
               scarf=(0.0, 0.0), ahoge=(0.0, 0.0),     # spring offsets (set by `animate`)
               fx=(), fx_back=(),
               squash=0.0, lean=0.0, dx=0.0, dy=0.0)


# ---------------------------------------------------------------- the rig

def whole(pose):
    turned = math.cos(math.radians(pose["spin"]))
    return (shift(pose["dx"], pose["dy"]) @ turn(pose["lean"])
            @ stretch((1 + 0.6 * pose["squash"]) * turned, 1 - pose["squash"]))


def hips_drop(pose):
    return SEAT if pose["seated"] else CROUCH * pose["crouch"]


def body(pose):
    return whole(pose) @ shift(0, hips_drop(pose)) @ turn(pose["sway"], about=(0, WAIST_Y))


def head(pose):
    return body(pose) @ turn(pose["tilt"], about=(0, NECK_Y)) @ shift(HEAD[0], HEAD[1] + pose["nod"])


def facing_away(pose):
    return math.cos(math.radians(pose["spin"])) < 0


def sword_m(pose):
    x, y, a = pose["sword"]
    return body(pose) @ shift(x, y) @ turn(a)


# ---------------------------------------------------------------- parts

def unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.hypot(*v)), 1e-9)


def offset_line(points, by):
    """A line moved `by` units to one side of itself (to the left of the way it runs)."""
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return p + n * by


def head_shape():
    return spline([(0, -95), (62, -76), (92, -24), (93, 20), (84, 54), (54, 80), (0, 93), (-54, 80), (-84, 54),
                   (-93, 20), (-92, -24), (-62, -76)], n=10)


SPIKES = [(-100, 50), (-122, 6), (-104, -16), (-132, -58), (-96, -72), (-114, -114), (-64, -104), (-58, -150),
          (-18, -118), (8, -156), (34, -116), (78, -140), (78, -100), (124, -104), (102, -62), (132, -28), (104, -10),
          (124, 30), (100, 48), (90, 76), (0, 82), (-90, 76)]
SPIKE_CUTS = [10, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 10, 12, 12, 12]
TIPS = [p for p, cut in zip(SPIKES, SPIKE_CUTS) if cut == 3]


def back_hair():
    return soften(SPIKES, SPIKE_CUTS, n=6)


def under_hair():
    """A darker layer of spikes behind the rest, showing between them."""
    return move(turn(9.0, about=(0, -10)) @ stretch(0.97, 0.97, about=(0, -10)), back_hair())


def spike(top, tip, width, lean):
    """One spiky lock of his fringe, from `top` down to a sharp point at `tip`."""
    (tx, ty), (px, py) = top, tip
    mx, my = (tx + px) / 2 + lean, (ty + py) / 2
    return soften([(tx - width / 2, ty), (mx - width * 0.36, my), (px, py), (mx + width * 0.36, my - 2), (tx + width / 2, ty)],
                  [6, 14, 2, 14, 6], n=6)


FRINGE = [((-86, -50), (-100, 34), 26, -8), ((-64, -58), (-78, -2), 30, -10), ((-40, -62), (-48, -8), 30, -8),
          ((-16, -64), (-12, 16), 30, -2), ((8, -64), (18, -6), 28, 5), ((32, -62), (46, 2), 30, 8),
          ((58, -58), (76, -6), 30, 10), ((84, -50), (100, 32), 26, 8)]


def bangs():
    cap = spline([(-98, -4), (-94, -64), (-54, -106), (0, -118), (54, -106), (94, -64), (100, -4), (76, -40), (0, -60),
                  (-76, -40)], n=8)
    return [cap] + [spike(*f) for f in FRINGE]


AHOGE_ROOT = (16.0, -112.0)


def ahoge_spine(pose):
    spine = spline([AHOGE_ROOT, (26, -146), (14, -176), (-10, -184)], closed=False, n=6)
    return bend(spine, AHOGE_ROOT, pose["ahoge"], 70)


def ahoge(pose):
    spine = ahoge_spine(pose)
    return ribbon(spine, np.linspace(16, 3, len(spine)))


def leg_ends(pose, side):
    drop = hips_drop(pose)
    swing, lift = pose["legs"][0 if side < 0 else 1]
    hip = (side * HIP_X, HIP_Y + drop)
    rest = (side * (HIP_X + 3), -24.0)
    length = math.hypot(rest[0] - hip[0], rest[1] - hip[1])
    a = math.radians(swing)
    return hip, (hip[0] - length * math.sin(a), hip[1] + length * math.cos(a) - lift)


def boot_shapes(ankle, angle, flip=1):
    """A boot round the ankle at `ankle` (toe to the right, or the left with flip -1): its
    move, the boot and its turned-down cuff."""
    m = shift(*ankle) @ turn(angle) @ stretch(flip, 1)
    boot = soften([(-13, -8), (12, -8), (13, 10), (27, 13), (31, 20), (27, 24), (-14, 24), (-15, 12)],
                  [6, 4, 6, 8, 6, 4, 6, 6], n=6)
    cuff = soften([(-16, -17), (16, -17), (17, -4), (-17, -4)], [3, 3, 5, 5], n=4)
    return m, move(m, boot), move(m, cuff)


def tunic_shape():
    return soften([(-36, -162), (36, -162), (34, -120), (42, -70), (14, -66), (0, -78), (-14, -66), (-42, -70),
                   (-34, -120)], [12, 12, 6, 6, 3, 2, 3, 6, 6], n=6)


def plate_shape():
    return soften([(-31, -166), (31, -166), (33, -138), (25, -116), (0, -110), (-25, -116), (-33, -138)], [10, 10, 8, 10, 8, 10, 8], n=6)


def tasset(side):
    """A small steel plate hanging from his belt over one hip."""
    return soften([(side * 13, -103), (side * 37, -103), (side * 39, -84), (side * 12, -86)], [3, 3, 7, 7], n=4)


def emblem():
    """A rowan leaf and a cluster of its berries, raised on his breastplate: shapes for the
    leaflets and the berries, and the leaf's stem."""
    leaflets = [oval(0, -151, 2.2, 4.4, n=12)]
    for y in (-145.5, -140.5, -135.5):
        for side in (-1, 1):
            leaflets.append(oval(side * 4.6, y - 1.0, 4.0, 1.9, tilt=side * -28, n=12))
    berries = [oval(-2.8, -128.5, 2.4, 2.4, n=12), oval(2.8, -128.5, 2.4, 2.4, n=12), oval(0, -124.5, 2.4, 2.4, n=12)]
    stem = [(0, -153), (0, -131)]
    return leaflets, berries, stem


SCARF_KNOT = (-24.0, -160.0)


# ---------------------------------------------------------------- drawing

def metal(c, shapes, line=None):
    """Polished steel: a strong gradient, crisp shadow and a bright rim."""
    c.paint(shapes, STEEL, line=line, form=0.55, cel=0.9, core=0.5, rim=1.0, soft=0.3)


def rivet(c, at, r=2.0, colour=STEEL):
    x, y = at
    c.paint([oval(x, y, r, r, n=12)], colour, line=1.0, form=0, cel=0.7, core=0, rim=0, weight=0, soft=0.2)
    c.over([oval(x - r * 0.35, y - r * 0.35, r * 0.4, r * 0.4, n=8)], (255, 255, 255), alpha=0.9)


def draw_scabbard(c, pose):
    m = body(pose) if not pose["seated"] else whole(pose) @ shift(0, hips_drop(pose))
    am = m @ shift(-24, -100) @ turn(152)
    sheath = move(am, soften([(0, -12), (96, -10), (108, 0), (96, 10), (0, 12)], [3, 5, 3, 5, 3], n=4))
    c.paint([sheath], SHEATH, cel=0.9, core=0.3, rim=0.8)
    for y in (-8.0, 8.0):
        for s in k.dashes([(16, y * 0.98), (84, y * 0.86)], 3.0, 2.4):
            c.stroke(move(am, s), 0.9, STITCH, alpha=0.75)
    for x0, x1 in ((44, 52),):
        c.paint([move(am, soften([(x0, -12), (x1, -12), (x1, 12), (x0, 12)], 2, n=3))], GOLD, line=1.8, form=0.3,
                cel=0.8, core=0, rim=0.5, weight=0.3)
    c.paint([move(am, spline([(84, -11), (100, -6), (113, 0), (100, 6), (84, 11)], n=4))], GOLD, line=2.2, form=0.3,
            cel=0.8, core=0, rim=0.6)
    c.paint([move(am, oval(114, 0, 3.6, 3.6, n=12))], GOLD, line=1.4, form=0, cel=0.6, core=0, rim=0, weight=0)
    locket = move(am, soften([(-5, -15), (14, -15), (14, 15), (-5, 15)], 3, n=3))
    c.paint([locket], GOLD, line=2.2, form=0.3, cel=0.8, core=0, rim=0.6)
    c.stroke(move(am, [(9, -12), (9, 12)]), 1.0, GOLD.deep, alpha=0.8)
    c.paint([move(am, oval(3, 0, 3.4, 3.4, n=12))], GEM, line=1.2, form=0.3, cel=0.8, core=0, rim=0.5, weight=0)


def draw_sword(c, pose):
    m = sword_m(pose)
    blade = soften([(22, -12), (160, -11), (192, 0), (160, 11), (22, 12)], [2, 8, 1, 8, 2], n=4)
    bl = move(m, blade)
    if pose["glow"] > 0:
        c.glow(bl, (150, 210, 255), 18 * pose["glow"], min(1.0, 0.7 * pose["glow"]))
    c.paint([bl], BLADE, line=2.6, form=0, cel=0, core=0, rim=0, weight=0.3)
    inner = [k.inset(bl, 2.6)]
    # the two bevels either side of the ridge: the one facing the light bright, the other dull
    normal = np.asarray(point(m, (0, -1))) - np.asarray(point(m, (0, 0)))
    upper_lit = float(np.dot(normal, k.LIGHT_DIR)) > 0
    dull = [(18, 0), (196, 0), (196, 16), (18, 16)] if upper_lit else [(18, 0), (196, 0), (196, -16), (18, -16)]
    c.over([move(m, dull)], BLADE.shadow, clip=inner)
    c.soft([move(m, [(150, -3), (196, 0), (150, 3)])], BLADE.shadow, alpha=0.5, blur=1.0, clip=inner)
    # the fuller, a groove down the middle of the blade, and the ridge running on to the point
    fuller = move(m, soften([(30, -2.8), (122, -2.2), (132, 0), (122, 2.2), (30, 2.8)], [1.5, 2, 1, 2, 1.5], n=3))
    c.paint([fuller], T(BLADE.deep, edge=BLADE.edge), line=0.9, form=0, cel=0.6, core=0, rim=0, weight=0, soft=0.2)
    c.stroke(move(m, [(132, 0), (186, 0)]), 1.0, BLADE.deep, alpha=0.8)
    bright = -7.0 if upper_lit else 7.0
    c.stroke(move(m, [(32, bright), (154, bright * 0.95)]), 1.8, (255, 255, 255), alpha=0.95)
    c.stroke(move(m, [(26, -bright * 1.35), (150, -bright * 1.3)]), 0.9, BLADE.light, alpha=0.7)
    # the grip, wrapped in leather
    grip = move(m, soften([(-18, -6.2), (14, -6.2), (14, 6.2), (-18, 6.2)], 2, n=3))
    c.paint([grip], GRIP, line=2.2, cel=0.8, core=0, rim=0.5)
    for x in range(-16, 12, 5):
        c.stroke(move(m, [(x, -5.6), (x + 4, 5.6)]), 1.2, GRIP.light, alpha=0.8)
        c.stroke(move(m, [(x + 4, -5.6), (x, 5.6)]), 0.8, GRIP.edge, alpha=0.6)
    # the cross-guard, its ends curling forward, with a sapphire at its middle
    guard = move(m, spline([(13, -6), (13, -26), (15, -35), (22, -39), (30, -36), (31, -31), (26, -31), (23, -27), (24, -6),
                            (24, 6), (23, 27), (26, 31), (31, 31), (30, 36), (22, 39), (15, 35), (13, 26), (13, 6)], n=4))
    c.paint([guard], GOLD, line=2.4, form=0.35, cel=0.8, core=0.3, rim=0.7)
    c.stroke(move(m, [(18.5, -24), (18.5, -10)]), 1.0, GOLD.deep, alpha=0.7)
    c.stroke(move(m, [(18.5, 10), (18.5, 24)]), 1.0, GOLD.deep, alpha=0.7)
    c.paint([move(m, oval(18.5, 0, 6.0, 6.0, n=16))], GEM, line=1.6, form=0.45, cel=1.0, core=0, rim=0.8, weight=0.2)
    gx, gy = point(m, (17, -1.8))
    c.over([k.star(gx, gy, 3.4, 45)], (255, 255, 255), alpha=0.95)
    # the pommel
    c.paint([move(m, oval(-25, 0, 9.5, 9.5))], GOLD, line=2.4, form=0.4, cel=0.8, core=0.3, rim=0.7)
    c.paint([move(m, oval(-25, 0, 3.8, 3.8, n=14))], GEM, line=1.2, form=0.4, cel=0.8, core=0, rim=0.5, weight=0)
    if pose["glow"] > 0.4:
        tip = point(m, (168, -5))
        c.over([k.star(tip[0], tip[1], 16 * pose["glow"], 20)], (255, 255, 255), alpha=min(1.0, pose["glow"]))


def draw_back_hair(c, pose):
    m = head(pose)
    c.paint([move(m, under_hair())], HAIR_UNDER, form=0.2, cel=0.8, core=0.3, rim=0.6)
    hair = [move(m, back_hair())]
    c.paint(hair, HAIR, form=0.35, cel=1.0, core=0.4, rim=1.0)
    c.darken([move(m, oval(0, 8, 104, 96))], (176, 140, 170), alpha=0.65, blur=7.0, clip=hair)
    for i, (x, y) in enumerate(TIPS):
        a = np.array((x, y)) * 0.52
        b = np.array((x, y)) * 0.86
        mid = (a + b) / 2 + np.array((-y, x)) * 0.04
        c.taper(move(m, spline([a, mid, b], closed=False, n=6)), 1.8, 0.4, HAIR.deep, alpha=0.85)
        if i % 2 == 0:
            c.taper(move(m, spline([a * 0.95 + (-3, -2), mid * 0.97 + (-3, -2)], closed=False, n=4)), 1.4, 0.3, HAIR.light,
                    alpha=0.6)


def draw_legs(c, pose):
    m = whole(pose)
    if pose["seated"]:
        drop = hips_drop(pose)
        legs = [((16, HIP_Y + drop), (56, -26), (-8, -14), -1), ((-16, HIP_Y + drop), (-56, -26), (12, -18), 1)]
        for hip, knee, ankle, flip in legs:
            c.paint([move(m, capsule(hip, knee, 12, 11)), move(m, capsule(knee, ankle, 11, 10))], TROUSERS, cel=0.9,
                    core=0.3)
            c.darken([move(m, oval(*knee, 8, 5))], (180, 160, 200), alpha=0.5, blur=2.0)
            draw_boot(c, m, ankle, 0.0, flip)
        return
    for side in (-1, 1):
        hip, ankle = leg_ends(pose, side)
        leg = move(m, capsule(hip, ankle, 11.5, 10.5))
        c.paint([leg], TROUSERS, cel=0.9, core=0.3)
        knee = np.add(hip, np.subtract(ankle, hip) * 0.5)
        c.taper(move(m, [knee + (-6, -2), knee + (0, 1), knee + (6, -1)]), 0.6, 0.6, TROUSERS.deep, mid=1.6, alpha=0.8)
        draw_boot(c, m, ankle, -0.6 * pose["legs"][0 if side < 0 else 1][0])


def draw_boot(c, m, ankle, angle, flip=1):
    bm, boot, cuff = boot_shapes(ankle, angle, flip)
    bm = m @ bm
    boot, cuff = move(m, boot), move(m, cuff)
    c.paint([boot], BOOT, cel=0.9, core=0.3)
    c.over([move(bm, soften([(-17, 18.5), (33, 18.5), (33, 27), (-17, 27)], 1, n=2))], BOOT.deep, clip=[k.inset(boot, 2.4)])
    # a strap across the instep, with a gold buckle
    c.over([move(bm, soften([(-14, 3), (14, 6), (14, 11), (-14, 8)], 1, n=2))], STRAP.base, clip=[k.inset(boot, 2.4)])
    c.paint([move(bm, soften([(-1, 2), (6, 3), (6, 11), (-1, 10)], 1.2, n=2))], GOLD, line=1.2, form=0, cel=0.6, core=0,
            rim=0, weight=0)
    c.soft([move(bm, oval(21, 14, 4.6, 2.4, tilt=10))], BOOT.light, alpha=0.8, blur=0.8)
    c.paint([cuff], CUFF, line=2.4, cel=0.8, core=0, rim=0.6)
    for s in k.dashes([(-14, -6), (14, -6)], 2.4, 2.0):
        c.stroke(move(bm, s), 0.8, STITCH, alpha=0.7)


def draw_torso(c, pose):
    m = body(pose)
    hm = head(pose)
    neck = move(m, capsule((0, -184), (0, -156), 10.5))
    c.paint([neck], SKIN, form=0.2, cel=0.8, core=0, rim=0.5)
    c.darken([move(hm, oval(0, 98, 36, 13))], ON_SKIN, alpha=0.95, blur=2.0, clip=[neck])
    # the tunic, with an embroidered gold hem
    tunic = move(m, tunic_shape())
    c.paint([tunic], TUNIC, form=0.35, cel=0, core=0)
    hem = spline([(-42, -72), (-14, -68), (0, -80), (14, -68), (42, -72)], closed=False, n=6)
    inside = [k.inset(tunic, 2.8)]
    c.over([move(m, ribbon(hem, 8))], GOLD.base, clip=inside)
    c.stroke(move(m, hem + (0, -4.6)), 0.9, TUNIC.edge, alpha=0.6)
    spots, angles = k.along(hem, 8.0)
    for j, ((x, y), a) in enumerate(zip(spots, angles)):
        if j % 2:
            c.over([move(m, move(shift(x, y) @ turn(a), [(-2.6, 0), (0, -2.3), (2.6, 0), (0, 2.3)]))], GOLD.deep, clip=inside)
    for x in (-24, 24):
        c.taper(move(m, [(x * 0.9, -108), (x * 1.1, -88), (x * 1.3, -72)]), 0.6, 1.0, TUNIC.shadow, mid=2.4, alpha=0.9,
                clip=inside)
    c.cel([tunic], core=0.35)
    # steel plates over his hips
    for side in (-1, 1):
        t = move(m, tasset(side))
        metal(c, [t], line=2.4)
        c.stroke(move(m, [(side * 15, -88.5), (side * 36, -87)]), 1.4, GOLD.base, alpha=0.95)
        rivet(c, point(m, (side * 25, -98)), 1.8, GOLD)
    # the breastplate, a rowan leaf and its berries raised on it
    plate = move(m, plate_shape())
    metal(c, [plate])
    c.stroke(move(m, k.closed(k.inset(plate_shape(), 3.0))), 1.4, GOLD.base, alpha=0.9)
    c.taper(move(m, [(0.8, -162), (0.8, -136), (0.8, -114)]), 1.0, 1.0, STEEL.shadow, mid=1.8, alpha=0.85)
    c.taper(move(m, [(-1.6, -160), (-1.6, -138), (-1.6, -116)]), 0.6, 0.6, (255, 255, 255), mid=1.4, alpha=0.8)
    c.soft([move(m, ribbon(spline([(-22, -158), (-25, -142), (-19, -124)], closed=False, n=6), [2, 6.5, 2]))],
           (255, 255, 255), alpha=0.85, blur=0.7, clip=[plate])
    leaflets, berries, stem = emblem()
    c.stroke(move(m, stem), 1.2, GOLD.deep)
    c.paint([move(m, s) for s in leaflets], GOLD, line=1.0, form=0.3, cel=0.7, core=0, rim=0, weight=0, soft=0.2)
    c.paint([move(m, s) for s in berries], T(BERRY), line=1.0, form=0.3, cel=0.7, core=0, rim=0, weight=0, soft=0.2)
    for x, y in ((-23, -159), (23, -159), (-27, -134), (27, -134)):
        rivet(c, point(m, (x, y)), 1.9)
    # the belt and its buckle, and a pouch on his hip
    belt = move(m, soften([(-35, -110), (35, -110), (35, -99), (-35, -99)], 2, n=3))
    c.paint([belt], LEATHER, line=2.6, cel=0.8, core=0, rim=0.6)
    c.stroke(move(m, [(-34, -107.4), (34, -107.4)]), 0.8, STITCH, alpha=0.6)
    c.stroke(move(m, [(-34, -101.6), (34, -101.6)]), 0.8, STITCH, alpha=0.6)
    buckle = move(m, spline([(0, -115), (9, -111), (10, -104.5), (9, -98), (0, -94), (-9, -98), (-10, -104.5), (-9, -111)],
                            n=4))
    c.paint([buckle], GOLD, line=2.2, form=0.35, cel=0.8, core=0.3, rim=0.6)
    c.stroke(move(m, k.closed(spline([(0, -110), (5, -108), (5.6, -104.5), (5, -101), (0, -99), (-5, -101), (-5.6, -104.5),
                                      (-5, -108)], n=4))), 1.0, GOLD.deep, alpha=0.8)
    c.paint([move(m, oval(0, -104.5, 2.6, 2.6, n=12))], GEM, line=1.0, form=0.3, cel=0.7, core=0, rim=0, weight=0)
    pouch = move(m, soften([(18, -101), (37, -101), (38, -80), (19, -79)], [3, 3, 8, 8], n=4))
    c.paint([pouch], LEATHER, line=2.4, cel=0.9, core=0.3, rim=0.6)
    flap = move(m, spline([(17, -103), (38, -103), (37, -92), (28, -88), (18, -92)], n=4))
    c.paint([flap], LEATHER, line=2.0, cel=0.6, core=0, rim=0.6, weight=0.3)
    c.paint([move(m, oval(28, -90.5, 2.4, 2.4, n=12))], GOLD, line=1.2, form=0, cel=0.6, core=0, rim=0, weight=0)


def draw_scarf(c, pose):
    """The wrap round his neck, and its two ends, which stream out behind him: crimson, with
    a fringe."""
    m = body(pose)
    hm = head(pose)
    knot = SCARF_KNOT
    off = pose["scarf"]
    for length, side, width in ((112, -1, 20), (88, 1, 18)):
        tail = spline([knot, (knot[0] - 14, knot[1] + length * 0.3), (knot[0] - 24 + side * 6, knot[1] + length * 0.66),
                       (knot[0] - 30 + side * 10, knot[1] + length)], closed=False, n=8)
        tail = bend(tail, knot, (off[0] * (1.1 if side < 0 else 0.9), off[1]), length)
        widths = np.linspace(width, width * 0.8, len(tail))
        shape = move(m, ribbon(tail, widths))
        # the fringe at its end
        end = tail[-1]
        run = unit(tail[-1] - tail[-2])
        across = np.array([-run[1], run[0]])
        w = widths[-1]
        for j in np.linspace(-0.4, 0.4, 5):
            a = end + across * j * w
            c.taper(move(m, [a - run * 2, a + run * 7.5 + across * j * 2]), 2.2, 1.0, SCARF.shadow)
        c.paint([shape], SCARF, form=0.3, cel=0, core=0, rim=0.9)
        inside = [k.inset(shape, 2.8)]
        n = len(tail)
        c.taper(move(m, offset_line(tail[1:int(n * 0.7)], width * 0.12)), 0.5, 0.6, SCARF.deep, mid=1.8, alpha=0.7,
                clip=inside)
        c.cel([shape], core=0.3)
    wrap = move(m, spline([(-38, -178), (0, -170), (38, -178), (40, -160), (0, -150), (-40, -160)], n=6))
    c.paint([wrap], SCARF, form=0.3, cel=0.9, core=0.3, rim=0.9)
    for pts in ([(-30, -166), (0, -159), (30, -166)], [(-24, -160), (2, -155), (26, -159)]):
        c.taper(move(m, spline(pts, closed=False, n=6)), 0.5, 0.5, SCARF.deep, mid=1.8, alpha=0.8)
    c.soft([move(m, ribbon(spline([(-30, -175), (-4, -169), (20, -172)], closed=False, n=6), [2, 5, 2]))], SCARF.light,
           alpha=0.8, blur=0.7)
    c.darken([move(hm, oval(4, 100, 60, 14))], (200, 170, 210), alpha=0.6, blur=3.0, clip=[wrap])
    c.paint([move(m, oval(knot[0], knot[1] + 2, 11, 9))], SCARF, line=2.6, form=0.3, cel=0.9, core=0.3, rim=0.8)
    c.taper(move(m, [(knot[0] - 6, knot[1] - 2), (knot[0], knot[1] + 2), (knot[0] + 6, knot[1] + 6)]), 0.5, 0.5,
            SCARF.deep, mid=1.6, alpha=0.8)


def draw_face(c, pose):
    m = head(pose)
    for side in (-1, 1):
        ear = move(m, oval(side * 90, 22, 11, 15))
        c.paint([ear], SKIN, form=0.2, cel=0.8, core=0, rim=0.6)
        c.taper(move(m, arc(side * 90, 22, 5, 8, 200 if side > 0 else -20, 340 if side > 0 else 160, n=10)), 0.6, 0.6,
                SKIN.edge, mid=1.6, alpha=0.8)
        c.soft([move(m, oval(side * 89, 24, 4, 6))], SKIN.deep, alpha=0.5, blur=1.2)
    face = move(m, head_shape())
    c.paint([face], SKIN, form=0.16, cel=0.5, core=0, rim=0.8, weight=0.5)
    c.darken([move(m, s + (4, 11)) for s in bangs()], ON_SKIN, alpha=0.85, blur=1.6, clip=[face])
    k.draw_blush(c, m, FACE, pose["blush"], lines=False)
    # a plaster on his cheek
    pm = m @ turn(-24, about=(-56, 46))
    plaster = move(pm, soften([(-71, 40), (-41, 40), (-41, 52.5), (-71, 52.5)], 4, n=3))
    c.paint([plaster], PLASTER, line=2.0, form=0, cel=0.8, core=0, rim=0.5, weight=0.3, soft=0.4)
    c.over([move(pm, soften([(-62, 41.5), (-50, 41.5), (-50, 51), (-62, 51)], 2, n=2))], PLASTER.shadow)
    for dx in (-4, 0, 4):
        for dy in (44, 48.5):
            c.over([move(pm, oval(-56 + dx, dy, 0.8, 0.8, n=6))], (214, 172, 146))
    eyes = pose["eyes"]
    for side, state in ((-1, eyes[0]), (1, eyes[1])):
        k.draw_eye(c, m, FACE, side, state, pose["look"])
    k.draw_nose(c, m, FACE)
    k.draw_mouth(c, m, FACE, pose["mouth"], pose["open"])


def draw_fringe(c, pose):
    m = head(pose)
    tuft = move(m, ahoge(pose))
    c.paint([tuft], HAIR, line=2.8, form=0.35, cel=0.9, core=0.3, rim=1.0)
    spine = ahoge_spine(pose)
    c.taper(move(m, offset_line(spine[:-2], -2.0)), 1.6, 0.4, HAIR.deep, alpha=0.8)
    shapes = [move(m, s) for s in bangs()]
    c.paint(shapes, HAIR, form=0.4, cel=0.8, core=0.35, rim=1.0)
    for i, (top, tip, w, lean) in enumerate(FRINGE):
        tx, ty = top
        px, py = tip
        dark = [(tx + w * 0.12, ty + 4), ((tx + px) / 2 + lean * 0.5 + w * 0.06, (ty + py) / 2),
                (tx + (px - tx) * 0.8 + lean * 0.2, ty + (py - ty) * 0.8)]
        c.taper(move(m, spline(dark, closed=False, n=6)), 1.7, 0.4, HAIR.deep, alpha=0.85)
        if i % 2:
            light = [(tx - w * 0.2, ty + 10), ((tx + px) / 2 + lean * 0.4 - w * 0.16, (ty + py) / 2 - 4)]
            c.taper(move(m, spline(light, closed=False, n=5)), 1.4, 0.3, HAIR.light, alpha=0.7)
    k.shine(c, m, shapes, (2, 46), (98, 88), 224, 316, width=7.0, teeth=8, colour=(232, 178, 132), alpha=0.6)
    k.draw_brows(c, m, FACE, pose["brows"])


def draw_back_of_head(c, pose):
    """Seen from behind, partway through a turn: hair all over."""
    m = head(pose)
    c.paint([move(m, under_hair())], HAIR_UNDER, form=0.2, cel=0.8, core=0.3, rim=0.6)
    hair = [move(m, back_hair()), move(m, oval(0, 6, 96, 90))]
    c.paint(hair, HAIR, form=0.35, cel=1.0, core=0.4, rim=1.0)
    for x in (-50, -10, 30, 64):
        c.taper(move(m, spline([(x * 0.6, -90), (x, -20), (x * 1.1, 60)], closed=False, n=6)), 2.2, 0.6, HAIR.deep, alpha=0.85)
    k.shine(c, m, hair, (0, 10), (84, 82), 205, 335, width=8.0, teeth=9, colour=(232, 178, 132), alpha=0.6)


def draw_arm(c, pose, side):
    m = body(pose)
    shoulder = (side * SHOULDER_X, SHOULDER_Y)
    if side > 0:
        hx, hy, _ = pose["sword"]
        target = (hx, hy)
    else:
        target = pose["off"]
    elbow, hand = k.reach(shoulder, target, UPPER, FORE, -1.0 if side > 0 else 1.0)
    u = unit(np.subtract(elbow, shoulder))
    q = np.array([-u[1], u[0]])
    c.paint([move(m, capsule(shoulder, elbow, 12, 10.5))], TUNIC, cel=0.9, core=0.3)
    if side > 0:
        # the steel guard over his sword arm's shoulder, in three plates, the top one trimmed with gold
        for dx, dy, rx, ry, tilt in ((48, 19, 12, 7.5, 26), (44, 10, 16, 10, 22)):
            metal(c, [move(m, oval(side * dx, SHOULDER_Y + dy, rx, ry, tilt=side * tilt))], line=2.4)
        top = move(m, oval(side * 38, SHOULDER_Y - 2, 20, 15, tilt=side * 18))
        metal(c, [top])
        pm = m @ shift(side * 38, SHOULDER_Y - 2) @ turn(side * 18)
        c.stroke(move(pm, arc(0, 0, 16.5, 11.5, 20, 160, n=16)), 1.6, GOLD.base, alpha=0.95)
        for a in (215, 325):
            rivet(c, point(pm, (13 * math.cos(math.radians(a)), 9 * math.sin(math.radians(a)))), 1.8)
    else:
        # a band of gold round the sleeve
        band = move(m, ribbon([np.asarray(shoulder) + u * 20 - q * 11, np.asarray(shoulder) + u * 20 + q * 11], 3.6))
        c.paint([band], GOLD, line=1.4, form=0, cel=0.6, core=0, rim=0.4, weight=0)
    # a leather bracer on the forearm, strapped on
    d = unit(np.subtract(hand, elbow))
    p = np.array([-d[1], d[0]])
    wrist = np.asarray(hand) - d * 6
    bracer = move(m, capsule(elbow, wrist, 9.8, 8.8))
    c.paint([bracer], LEATHER, cel=0.9, core=0.3, rim=0.7)
    for f in (0.3, 0.72):
        at = np.asarray(elbow) + (wrist - np.asarray(elbow)) * f
        c.paint([move(m, ribbon([at - p * 10, at + p * 10], 3.4))], STRAP, line=1.2, form=0, cel=0.6, core=0, rim=0,
                weight=0)
        c.over([move(m, oval(*(at + p * 5), 1.6, 1.6, n=8))], GOLD.base)
    # the fist
    fist = move(m, oval(hand[0] + d[0] * 2, hand[1] + d[1] * 2, HAND_R, HAND_R * 0.92))
    c.paint([fist], SKIN, line=2.6, form=0.2, cel=0.8, core=0, rim=0.6)
    knuckles = [np.asarray(hand) + d * 2 + p * o - d * 1.5 for o in (-4.5, 0, 4.5)]
    for kk in knuckles:
        c.taper(move(m, [kk - p * 1.8, kk + d * 1.2, kk + p * 1.8]), 0.5, 0.5, SKIN.edge, mid=1.2, alpha=0.7)


def render_one(pose):
    c = k.Canvas()
    away = facing_away(pose)
    k.draw_fx(c, pose["fx_back"])
    sin_t = math.sin(math.radians(pose["spin"]))
    layer = pose["layer"] if pose["spin"] == 0 else ("back" if sin_t > 0 else "front")
    if layer == "back":
        draw_sword(c, pose)
    draw_scabbard(c, pose)
    if not away:
        draw_back_hair(c, pose)
    draw_legs(c, pose)
    draw_torso(c, pose)
    draw_scarf(c, pose)
    draw_arm(c, pose, -1)
    if layer == "mid":
        draw_sword(c, pose)
    if away:
        draw_back_of_head(c, pose)
    else:
        draw_face(c, pose)
        draw_fringe(c, pose)
    if layer == "front":
        draw_sword(c, pose)
    draw_arm(c, pose, 1)
    k.draw_fx(c, pose["fx"])
    return c.finish()


def render(pose):
    """The pose, drawn (several moments of a fast turn averaged, for its blur)."""
    pose = {**DEFAULT, **pose}
    if pose["smear"] <= 0:
        return render_one(pose)
    n = 5
    acc = None
    for i in range(n):
        sub = {**pose, "spin": pose["spin"] - pose["smear"] * i / (n - 1)}
        im = render_one(sub).astype(np.float32)
        a = im[..., 3:4] / 255.0
        pre = np.concatenate([im[..., :3] * a, a], axis=2)
        acc = pre if acc is None else acc + pre
    acc /= n
    alpha = acc[..., 3:4]
    rgb = np.where(alpha > 1e-4, acc[..., :3] / np.maximum(alpha, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)], axis=2).astype(np.uint8)


# ---------------------------------------------------------------- movement

SPRINGS = [
    # key, what it hangs from, how fast it swings back (per second), how soon it settles,
    # how hard his movement throws it about, and how far it may go (units)
    ("scarf", lambda p: point(body(p), SCARF_KNOT), 1.8, 0.28, 1.0, 84.0),
    ("ahoge", lambda p: point(head(p), (14.0, -170.0)), 3.4, 0.22, 0.5, 32.0),
]

BEAT = 0.5
OPEN, HAPPY, WIDE, CLOSED, NARROW = ("open", "open"), ("happy", "happy"), ("wide", "wide"), ("closed", "closed"), \
    ("narrow", "narrow")
RAISED = (78.0, -178.0, -72.0)          # the sword held up beside his head
FORWARD = (66.0, -128.0, -8.0)          # held out in front, pointing the way he faces
SALUTE = (12.0, -150.0, -90.0)          # upright before his face
GUARD = (50.0, -192.0, -52.0)            # held up at his shoulder, for a twirl


def blend(a, b, u):
    u = smooth(u)
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def idle(t):
    """Stands at ease with his sword on his shoulder: blinks, a look about, and now and then a
    twirl of the sword, finished with a glint and a wink."""
    eyes = blink(t, 0.9) or blink(t, 5.0) or OPEN
    glance = bump(t, 1.5, 0.25, 0.7, 0.3)
    pose = dict(eyes=eyes, look=(0.7 * glance, 0.0), tilt=3 * glance, sway=1.5 * math.sin(2 * math.pi * t / 3.0))
    if 2.6 <= t < 4.4:
        out = ease(t, 2.6, 2.85) * (1 - ease(t, 3.9, 4.2))
        spin_u = ease(t, 2.9, 3.6)
        x, y, a = blend(REST_SWORD, GUARD, out)
        pose.update(sword=(x, y, a + 360 * spin_u), layer="front", eyes=NARROW if t < 3.7 else eyes, mouth="smirk",
                    off=blend(REST_OFF, (-36, -126), out))
        if t >= 3.75:
            glint = bump(t, 3.75, 0.1, 0.15, 0.25)
            pose.update(glow=1.1 * glint, eyes=("open", "wink") if t < 4.35 else eyes, mouth="grin")
    return pose


def walk(t):
    """One stride, marching, the sword riding on his shoulder and his scarf streaming behind."""
    a = 2 * math.pi * t / 0.5
    swing = 22 * math.sin(a)
    return dict(legs=((swing, 9 * max(0.0, -math.cos(a))), (-swing, 9 * max(0.0, math.cos(a)))),
                dy=-6 * abs(math.sin(a)), lean=3.0, sway=1.5 * math.sin(a),
                sword=(REST_SWORD[0], REST_SWORD[1] - 2 * abs(math.sin(a)), REST_SWORD[2]),
                off=(-42 - 8 * math.sin(a), -108 + 3 * math.cos(a)), scarf=(-26.0, -10.0), mouth="smile")


LAP = (48.0, -76.0, 180.0)              # sitting: the sword across his lap


def sitting(t):
    """Sat cross-legged with his sword across his lap, polishing the blade now and then."""
    eyes = blink(t, 0.7) or blink(t, 4.2) or OPEN
    polish = bump(t, 1.8, 0.2, 1.6, 0.2)
    rub = math.sin(2 * math.pi * (t - 1.8) / 0.4) if 1.8 <= t < 3.8 else 0.0
    pose = dict(seated=True, sword=LAP, off=(-40 + 18 * rub * polish, -82), eyes=eyes, mouth="smile",
                tilt=-3 + 2 * math.sin(2 * math.pi * t / 2.5), look=(0.0, 0.5 * polish))
    if polish > 0.5:
        pose.update(mouth="cat", eyes=("happy", "happy") if t < 3.0 else eyes)
    if 3.85 <= t < 4.4:
        tip = point(body({**DEFAULT, **pose}), (LAP[0] - 150, LAP[1] - 4))
        pose["fx"] = (("spark", round(tip[0], 1), round(tip[1], 1), round(18 * math.sin(math.pi * (t - 3.85) / 0.55), 1), 20,
                       (255, 255, 255), 1.0),)
    return pose


def asleep(t):
    """Dozing where he sits, the sword across his lap, a bubble growing and shrinking at his nose
    as he breathes. The app adds the breathing and the Zs."""
    breath = (t % 4.0) / 4.0
    size = 3 + 15 * math.sin(math.pi * breath) ** 1.3
    pose = dict(seated=True, sword=LAP, off=(-38, -82), eyes=CLOSED, mouth="o", open=0.7, nod=10.0, tilt=-10.0,
                sway=-2.0, blush=1.0)
    nose = point(head({**DEFAULT, **pose}), (18, 46))
    pose["fx"] = (("bubble", round(nose[0] + size * 0.8, 1), round(nose[1] + 2, 1), round(size, 1), 1.0),)
    return pose


def carried(t):
    """Picked up: eyes wide, legs kicking, sword and free arm waving."""
    u = 2 * math.pi * t / 0.4
    return dict(eyes=WIDE, mouth="o", brows="up", lean=3 * math.sin(u), sway=4 * math.sin(u + 1.0),
                legs=((26 * math.sin(u), 6 + 4 * math.sin(u)), (-26 * math.sin(u), 6 - 4 * math.sin(u))),
                sword=(62.0, -150.0, -60 + 24 * math.sin(u)), layer="front", off=(-52.0, -164.0 + 8 * math.sin(u)),
                scarf=(0.0, -16.0))


def falling(t):
    """Dropped: mouth open, sword and arm up, his scarf and cowlick streaming above him."""
    u = 2 * math.pi * t / 0.24
    return dict(eyes=WIDE, mouth="open", brows="up", legs=((18 + 6 * math.sin(u), 10), (-12 + 6 * math.sin(u + 2), 12)),
                sword=(72.0, -176.0, -80.0), layer="front", off=(-56.0, -174.0), scarf=(14.0, -52.0), ahoge=(0.0, -16.0))


def sword_swing(t):
    """Sword Swing: up beside his head on the first beat with a shout, a slash down to point
    ahead on the second, the free fist pumping."""
    if t < 0.32:
        sword, up = RAISED, 1.0
    elif t < 0.5:
        sword, up = blend(RAISED, FORWARD, (t - 0.32) / 0.18), 1 - smooth((t - 0.32) / 0.18)
    elif t < 0.82:
        sword, up = FORWARD, 0.0
    else:
        sword, up = blend(FORWARD, RAISED, (t - 0.82) / 0.18), smooth((t - 0.82) / 0.18)
    first = t < 0.5
    return dict(sword=sword, layer="front", off=blend((-42.0, -104.0), (-46.0, -158.0), up),
                eyes=HAPPY if first else OPEN, mouth="shout" if first else "grin", brows="soft" if first else "frown",
                dy=-10 * k.kick(t, BEAT, 7.0), squash=0.03 * k.kick(t, BEAT, 7.0), sway=4 * math.sin(2 * math.pi * t / 1.0),
                lean=2 * math.sin(2 * math.pi * t / 1.0), legs=((6 * up, 0.0), (-6 * up, 0.0)))


def ring(phi_deg, behind, sweep=120, rx=262.0, ry=44.0, y=-150.0, alpha=0.85):
    """The ring of wind the blade's point leaves as he turns: an arc ending where the point is,
    split into the part in front of him and the part behind."""
    front, back = [], []
    for part in range(6):
        a0 = phi_deg - sweep * (part + 1) / 6
        a1 = phi_deg - sweep * part / 6
        pts = [(rx * math.cos(math.radians(a)), y + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)]
        mid = math.sin(math.radians((a0 + a1) / 2))
        fade = alpha * (1 - part / 6)
        streak = ("streak", pts, 12 * (1 - part / 7), WIND, round(fade, 2))
        (back if mid < 0 else front).append(streak)
    return tuple(front), tuple(back)


def whirlwind(t):
    """Whirlwind: he crouches with the sword drawn back while the wind gathers, spins round
    twice with the blade held out, leaving a ring of wind, and comes out of it facing us with
    the sword held high in a burst of sparks."""
    if t < 0.5:
        u = t / 0.5
        gather = []
        for i in range(5):
            a = 2 * math.pi * (i / 5 + u * 0.6)
            r = 150 * (1 - u) + 40
            gather.append(("streak", [(-60 + r * math.cos(a + d), -110 + 0.4 * r * math.sin(a + d)) for d in np.linspace(0, 0.9, 6)],
                           8, WIND, round(0.7 * u, 2)))
        return dict(crouch=0.5 * smooth(u * 2), sword=(-22.0, -100.0, 160.0), layer="back", off=(40.0, -128.0),
                    eyes=NARROW, brows="frown", mouth="firm", glow=0.9 * u, fx=tuple(gather), scarf=(6.0, 0.0))
    if t < 1.4:
        u = (t - 0.5) / 0.9
        turns = 720 * (u - math.sin(2 * math.pi * u) / (2 * math.pi))
        speed = 720 * (1 - math.cos(2 * math.pi * u)) / 0.9          # degrees a second
        front, back = ring(turns, behind=None)
        puffs = tuple(("puff", round(x, 1), -4.0, 12.0, round(0.5 * math.sin(math.pi * u), 2)) for x in (-60, 60))
        return dict(spin=turns, smear=min(speed / 20 * 0.8, 70), crouch=0.3, dy=-16 * math.sin(math.pi * u),
                    sword=(70.0, -142.0, 0.0), off=(-40.0, -120.0), eyes=NARROW, brows="frown", mouth="shout", glow=0.9,
                    fx=front + puffs, fx_back=back, scarf=(-30.0, -24.0))
    u = (t - 1.4) / 0.6
    pose = dict(sword=RAISED, layer="front", off=(-46.0, -160.0), eyes=HAPPY, mouth="grin", glow=1.2 * (1 - smooth(u)),
                dy=-12 * math.sin(math.pi * min(u * 2, 1.0)),
                fx=burst(t, 1.4, 0.45, point(body({**DEFAULT, "sword": RAISED}), (RAISED[0] + 50, RAISED[1] - 170)), 110,
                         count=10, size=18, colours=((255, 255, 255), (190, 226, 255), (255, 230, 150))))
    if u > 0.6:
        # into the crouch the clip starts with, so it loops
        back_u = (u - 0.6) / 0.4
        pose.update(sword=blend(RAISED, (-22.0, -100.0, 160.0), back_u), layer="back" if back_u > 0.5 else "front",
                    crouch=0.0, off=blend((-46.0, -160.0), (40.0, -128.0), back_u), eyes=NARROW if back_u > 0.5 else HAPPY)
    return pose


def knights_salute(t):
    """Knight's Salute: the sword raised upright before his face, a glint running up the blade,
    then swept down and out as he bows with his hand on his heart, and back on his shoulder
    with a grin and a wink."""
    if t < 0.35:
        u = t / 0.35
        return dict(sword=blend(REST_SWORD, SALUTE, u), layer="front", off=blend(REST_OFF, (-40.0, -104.0), u),
                    eyes=NARROW, mouth="firm", brows="frown")
    if t < 1.0:
        glint = bump(t, 0.55, 0.12, 0.1, 0.3)
        return dict(sword=SALUTE, layer="front", eyes=CLOSED if t > 0.45 else NARROW, mouth="firm", brows="frown",
                    glow=0.9 * glint)
    if t < 1.45:
        u = (t - 1.0) / 0.45
        out = (66.0, -100.0, 52.0)
        return dict(sword=blend(SALUTE, out, u), layer="front", off=blend(REST_OFF, (-4.0, -140.0), u),
                    nod=12 * smooth(u), tilt=-6 * smooth(u), lean=-3 * smooth(u), eyes=CLOSED, mouth="smile")
    if t < 1.75:
        u = (t - 1.45) / 0.3
        return dict(sword=blend((66.0, -100.0, 52.0), REST_SWORD, u), layer="front" if u < 0.6 else "mid",
                    off=blend((-4.0, -140.0), REST_OFF, u), nod=12 * (1 - smooth(u)), tilt=-6 * (1 - smooth(u)),
                    eyes=("open", "wink"), mouth="grin",
                    fx=burst(t, 1.55, 0.4, (110.0, -300.0), 60, count=6, size=14, colours=((255, 255, 255), (255, 230, 150))))
    return dict(eyes=("open", "wink") if t < 1.85 else OPEN, mouth="grin",
                fx=burst(t, 1.55, 0.4, (110.0, -300.0), 60, count=6, size=14, colours=((255, 255, 255), (255, 230, 150))))


CLIPS = {
    "idle": ("idle", None, idle, 6.0, 10),
    "walk": ("walk", None, walk, 0.5, 20),
    "sit": ("sit", None, sitting, 5.0, 10),
    "sleep": ("sleep", None, asleep, 4.0, 10),
    "dance": ("dance", "Sword Swing", sword_swing, 1.0, 20),
    "dance_whirlwind": ("dance_whirlwind", "Whirlwind", whirlwind, 2.0, 20),
    "dance_knights_salute": ("dance_knights_salute", "Knight's Salute", knights_salute, 2.0, 20),
    "drag": ("drag", None, carried, 0.4, 20),
    "fall": ("fall", None, falling, 0.24, 25),
}


def main():
    k.make_pack(PACK, HERE, "Rowan", 162, CLIPS, render, DEFAULT, SPRINGS)


# ---------------------------------------------------------------- preview

def preview(poses, name="preview.png"):
    images = [Image.fromarray(render(p), "RGBA") for p in poses]
    w, h = images[0].size
    board = Image.new("RGBA", (w * len(images), h), (52, 56, 84, 255))
    for i, im in enumerate(images):
        board.alpha_composite(im, (i * w, 0))
    board.save(HERE / name)


if __name__ == "__main__":
    if "--preview" not in sys.argv:
        main()
    else:
        preview([{}, dict(eyes=("happy", "happy"), mouth="shout", sword=(78, -178, -72), layer="front", off=(-40, -150)),
                 dict(eyes=("narrow", "narrow"), brows="frown", mouth="firm", sword=(14, -150, -90), layer="front", off=(-20, -130)),
                 dict(seated=True, sword=(46, -66, 180), off=(-30, -62), eyes=("closed", "closed"), mouth="o", nod=8, tilt=-8),
                 dict(spin=130, sword=(70, -140, 0)),
                 dict(eyes=("wide", "wide"), mouth="open", brows="up", legs=((30, 10), (-20, 14)), dy=-40, sword=(60, -150, -60))])
