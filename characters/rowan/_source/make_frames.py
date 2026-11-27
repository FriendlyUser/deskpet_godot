#!/usr/bin/env python3
"""Draws Rowan, the swordsman, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py --sheet     # also saves sheet.png, every frame on one page
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py --preview   # only draws preview.png: a few poses side by side

Nothing here starts from a picture. Rowan is drawn by this script, with the drawing kit in
characters/_chibi: a boy with spiky chestnut hair and a cowlick that will not lie down, amber
eyes and a plaster on his cheek, a long crimson scarf, a navy tunic under a steel breastplate
and shoulder guard, and brown boots. He carries a plain steel sword with a gold cross-guard,
and an empty scabbard rides at his belt.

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
from chibi import (arc, bend, blink, bump, burst, capsule, ease, move, oval, point, ribbon, shade,  # noqa: E402
                   shift, smooth, soften, spline, stretch, turn)

# ---------------------------------------------------------------- colours

INK = (40, 34, 58)
SKIN = (255, 226, 204)
SKIN_SH = (240, 184, 158)
HAIR = (124, 74, 46)
HAIR_SH = (84, 48, 30)
HAIR_HI = (182, 122, 82)
SCARF = (206, 50, 58)
SCARF_SH = (146, 28, 44)
SCARF_HI = (244, 104, 104)
TUNIC = (50, 80, 146)
TUNIC_SH = (32, 52, 104)
STEEL = (210, 220, 234)
STEEL_SH = (142, 156, 182)
LEATHER = (128, 80, 48)
LEATHER_SH = (90, 54, 32)
TROUSERS = (70, 64, 80)
TROUSERS_SH = (48, 44, 56)
BOOT = (122, 76, 46)
BOOT_SH = (86, 52, 32)
CUFF = (166, 112, 70)
GOLD = (236, 188, 82)
GOLD_SH = (186, 130, 46)
BLADE = (232, 238, 246)
BLADE_SH = (172, 184, 204)
GRIP = (96, 56, 36)
PLASTER = (252, 234, 204)
WIND = (214, 236, 255)

k.configure(box=(-400, -640, 400, 70), ink=INK, line=3.2, out=0.8)

FACE = k.Face(eye_x=37.0, eye_y=26.0, eye_rx=17.5, eye_ry=23.0, turned=5.0, mouth_y=60.0, brow_y=-4.0,
              blush=(56.0, 48.0, 12.0, 6.0), skin=SKIN, iris=((150, 84, 22), (252, 200, 86)), pupil=(64, 30, 14),
              lash=INK, cheek=(255, 130, 118), brow=HAIR_SH, mouth_in=(146, 42, 50), tongue=(240, 126, 128))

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

def head_shape():
    return spline([(0, -95), (62, -76), (92, -24), (93, 20), (84, 54), (54, 80), (0, 93), (-54, 80), (-84, 54),
                   (-93, 20), (-92, -24), (-62, -76)], n=10)


SPIKES = [(-100, 50), (-122, 6), (-104, -16), (-132, -58), (-96, -72), (-114, -114), (-64, -104), (-58, -150),
          (-18, -118), (8, -156), (34, -116), (78, -140), (78, -100), (124, -104), (102, -62), (132, -28), (104, -10),
          (124, 30), (100, 48), (90, 76), (0, 82), (-90, 76)]
SPIKE_CUTS = [10, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 9, 3, 10, 12, 12, 12]


def back_hair():
    return soften(SPIKES, SPIKE_CUTS, n=6)


def spike(top, tip, width, lean):
    """One spiky lock of his fringe, from `top` down to a sharp point at `tip`."""
    (tx, ty), (px, py) = top, tip
    mx, my = (tx + px) / 2 + lean, (ty + py) / 2
    return soften([(tx - width / 2, ty), (mx - width * 0.36, my), (px, py), (mx + width * 0.36, my - 2), (tx + width / 2, ty)],
                  [6, 14, 2, 14, 6], n=6)


def bangs():
    cap = spline([(-98, -4), (-94, -64), (-54, -106), (0, -118), (54, -106), (94, -64), (100, -4), (76, -40), (0, -60),
                  (-76, -40)], n=8)
    locks = [spike((-86, -50), (-100, 34), 26, -8), spike((-64, -58), (-78, -2), 30, -10),
             spike((-40, -62), (-48, -8), 30, -8), spike((-16, -64), (-12, 16), 30, -2), spike((8, -64), (18, -6), 28, 5),
             spike((32, -62), (46, 2), 30, 8), spike((58, -58), (76, -6), 30, 10), spike((84, -50), (100, 32), 26, 8)]
    return [cap] + locks


AHOGE_ROOT = (16.0, -112.0)


def ahoge(pose):
    spine = spline([AHOGE_ROOT, (26, -146), (14, -176), (-10, -184)], closed=False, n=6)
    spine = bend(spine, AHOGE_ROOT, pose["ahoge"], 70)
    return ribbon(spine, np.linspace(16, 3, len(spine)))


def leg_ends(pose, side):
    drop = hips_drop(pose)
    swing, lift = pose["legs"][0 if side < 0 else 1]
    hip = (side * HIP_X, HIP_Y + drop)
    rest = (side * (HIP_X + 3), -24.0)
    length = math.hypot(rest[0] - hip[0], rest[1] - hip[1])
    a = math.radians(swing)
    return hip, (hip[0] - length * math.sin(a), hip[1] + length * math.cos(a) - lift)


def boot_shape(ankle, angle, flip=1):
    m = shift(*ankle) @ turn(angle) @ stretch(flip, 1)
    boot = soften([(-13, -8), (12, -8), (13, 10), (27, 13), (31, 20), (27, 24), (-14, 24), (-15, 12)],
                  [6, 4, 6, 8, 6, 4, 6, 6], n=6)
    cuff = soften([(-15, -16), (15, -16), (16, -4), (-16, -4)], 3, n=4)
    return move(m, boot), move(m, cuff)


def tunic_shape():
    return soften([(-36, -162), (36, -162), (34, -120), (42, -70), (14, -66), (0, -78), (-14, -66), (-42, -70),
                   (-34, -120)], [12, 12, 6, 6, 3, 2, 3, 6, 6], n=6)


def plate_shape():
    return soften([(-31, -166), (31, -166), (33, -138), (25, -116), (0, -110), (-25, -116), (-33, -138)], [10, 10, 8, 10, 8, 10, 8], n=6)


SCARF_KNOT = (-24.0, -160.0)


# ---------------------------------------------------------------- drawing

def draw_scabbard(c, pose):
    m = body(pose) if not pose["seated"] else whole(pose) @ shift(0, hips_drop(pose))
    sheath = soften([(0, -12), (96, -10), (108, 0), (96, 10), (0, 12)], [3, 5, 3, 5, 3], n=4)
    place = shift(-24, -100) @ turn(152)
    c.part([move(m @ place, sheath)], LEATHER, shadow=LEATHER_SH)
    c.part([move(m @ place, soften([(88, -11), (110, 0), (88, 11)], [3, 3, 3], n=3))], GOLD, line=2.2, shadow=GOLD_SH)
    c.part([move(m @ place, soften([(-4, -14), (12, -14), (12, 14), (-4, 14)], 3, n=3))], GOLD, line=2.2, shadow=GOLD_SH)


def draw_sword(c, pose):
    m = sword_m(pose)
    blade = soften([(22, -13), (160, -12), (192, 0), (160, 12), (22, 13)], [2, 8, 1, 8, 2], n=4)
    if pose["glow"] > 0:
        c.glow(move(m, blade), (150, 210, 255), 18 * pose["glow"], min(1.0, 0.7 * pose["glow"]))
    c.part([move(m, blade)], BLADE, line=2.8)
    c.over([move(m, [(20, 0), (162, 0), (192, 0), (160, 13), (20, 14)])], BLADE_SH, clip=[move(m, k.inset(blade, 2.8))])
    c.stroke(move(m, [(34, 0), (140, 0)]), 2.6, BLADE_SH)
    c.stroke(move(m, [(30, -7), (152, -6.5)]), 1.8, (255, 255, 255), alpha=0.9)
    c.part([move(m, soften([(-18, -6.5), (14, -6.5), (14, 6.5), (-18, 6.5)], 2, n=3))], GRIP, line=2.4)
    for x in range(-14, 12, 6):
        c.stroke(move(m, [(x, -6), (x + 5, 6)]), 1.3, shade(GRIP, -0.3))
    c.part([move(m, soften([(12, -33), (25, -33), (25, 33), (12, 33)], [5, 5, 5, 5], n=4))], GOLD, line=2.6, shadow=GOLD_SH)
    c.part([move(m, oval(18.5, 0, 6, 6))], (204, 52, 60), line=1.8)
    c.part([move(m, oval(-25, 0, 9.5, 9.5))], GOLD, line=2.4, shadow=GOLD_SH)
    if pose["glow"] > 0.4:
        tip = point(m, (168, -5))
        c.over([k.star(tip[0], tip[1], 16 * pose["glow"], 20)], (255, 255, 255), alpha=min(1.0, pose["glow"]))


def draw_back_hair(c, pose):
    m = head(pose)
    c.part([move(m, back_hair())], HAIR, shadow=HAIR_SH)


def draw_legs(c, pose):
    m = whole(pose)
    if pose["seated"]:
        drop = hips_drop(pose)
        legs = [((16, HIP_Y + drop), (56, -26), (-8, -14), -1), ((-16, HIP_Y + drop), (-56, -26), (12, -18), 1)]
        for hip, knee, ankle, flip in legs:
            c.part([move(m, capsule(hip, knee, 12, 11)), move(m, capsule(knee, ankle, 11, 10))], TROUSERS, shadow=TROUSERS_SH)
            boot, cuff = boot_shape(ankle, 0.0, flip)
            c.part([move(m, boot)], BOOT, shadow=BOOT_SH)
            c.part([move(m, cuff)], CUFF, line=2.6)
        return
    for side in (-1, 1):
        hip, ankle = leg_ends(pose, side)
        c.part([move(m, capsule(hip, ankle, 11.5, 10.5))], TROUSERS, shadow=TROUSERS_SH)
        boot, cuff = boot_shape(ankle, -0.6 * pose["legs"][0 if side < 0 else 1][0])
        c.part([move(m, boot)], BOOT, shadow=BOOT_SH)
        c.part([move(m, cuff)], CUFF, line=2.6)


def draw_torso(c, pose):
    m = body(pose)
    c.part([move(m, capsule((0, -184), (0, -156), 10.5))], SKIN, shadow=SKIN_SH)
    tunic = tunic_shape()
    c.part([move(m, tunic)], TUNIC, shadow=TUNIC_SH)
    # the gold trim along the hem
    hem = spline([(-42, -72), (-14, -68), (0, -80), (14, -68), (42, -72)], closed=False, n=6)
    c.over([move(m, ribbon(hem, 8))], GOLD, clip=[move(m, k.inset(tunic, 2.8))])
    plate = plate_shape()
    c.part([move(m, plate)], STEEL, shadow=STEEL_SH)
    c.stroke(move(m, [(0, -160), (0, -116)]), 1.6, STEEL_SH)
    c.over([move(m, ribbon(spline([(-22, -156), (-26, -140), (-20, -124)], closed=False, n=6), [3, 7, 3]))],
           (255, 255, 255), alpha=0.85, clip=[move(m, plate)])
    c.part([move(m, soften([(-35, -110), (35, -110), (35, -99), (-35, -99)], 2, n=3))], LEATHER, line=2.6)
    c.part([move(m, soften([(-8, -113), (8, -113), (8, -96), (-8, -96)], 2, n=3))], GOLD, line=2.2, shadow=GOLD_SH)
    c.stroke(move(m, soften([(-4, -109), (4, -109), (4, -100), (-4, -100)], 1, n=2)), 1.4, GOLD_SH)


def draw_scarf(c, pose):
    """The wrap round his neck, and its two ends, which stream out behind him."""
    m = body(pose)
    knot = SCARF_KNOT
    off = pose["scarf"]
    for length, side, width in ((112, -1, 20), (88, 1, 18)):
        tail = spline([knot, (knot[0] - 14, knot[1] + length * 0.3), (knot[0] - 24 + side * 6, knot[1] + length * 0.66),
                       (knot[0] - 30 + side * 10, knot[1] + length)], closed=False, n=8)
        tail = bend(tail, knot, (off[0] * (1.1 if side < 0 else 0.9), off[1]), length)
        widths = np.linspace(width, width * 0.8, len(tail))
        shape = ribbon(tail, widths)
        c.part([move(m, shape)], SCARF, shadow=SCARF_SH)
        end = tail[-1]
        # a frayed end
        for j in (-1, 0, 1):
            c.stroke(move(m, [(end[0] + j * width * 0.28, end[1] - 2), (end[0] + j * width * 0.3, end[1] + 6)]), 2.0, SCARF_SH)
    wrap = spline([(-38, -178), (0, -170), (38, -178), (40, -160), (0, -150), (-40, -160)], n=6)
    c.part([move(m, wrap)], SCARF, shadow=SCARF_SH)
    c.stroke(move(m, spline([(-30, -166), (0, -159), (30, -166)], closed=False, n=6)), 1.6, SCARF_SH)
    c.part([move(m, oval(knot[0], knot[1] + 2, 11, 9))], SCARF, line=2.6, shadow=SCARF_SH)
    c.over([move(m, ribbon(spline([(-30, -176), (-4, -170), (20, -173)], closed=False, n=6), [2, 5, 2]))], SCARF_HI, alpha=0.8)


def draw_face(c, pose):
    m = head(pose)
    for side in (-1, 1):
        ear = oval(side * 90, 22, 11, 15)
        c.part([move(m, ear)], SKIN, shadow=SKIN_SH)
        c.stroke(move(m, arc(side * 90, 22, 5, 8, 200 if side > 0 else -20, 340 if side > 0 else 160, n=10)), 1.4, SKIN_SH)
    c.part([move(m, head_shape())], SKIN)
    c.over([move(m, s + (3, 9)) for s in bangs()], SKIN_SH, alpha=0.7, clip=[move(m, k.inset(head_shape(), 3.0))])
    k.draw_blush(c, m, FACE, pose["blush"], lines=False)
    # a plaster on his cheek
    plaster = move(turn(-24, about=(-56, 46)), soften([(-70, 40), (-42, 40), (-42, 52), (-70, 52)], 4, n=3))
    c.part([move(m, plaster)], PLASTER, line=2.0)
    for dx in (-4, 0, 4):
        c.stroke(move(m @ turn(-24, about=(-56, 46)), [(-56 + dx - 1.5, 43), (-56 + dx + 1.5, 49)]), 0.9, (226, 186, 160))
    eyes = pose["eyes"]
    for side, state in ((-1, eyes[0]), (1, eyes[1])):
        k.draw_eye(c, m, FACE, side, state, pose["look"])
    k.draw_mouth(c, m, FACE, pose["mouth"], pose["open"])


def draw_fringe(c, pose):
    m = head(pose)
    c.part([move(m, ahoge(pose))], HAIR, line=2.8, shadow=HAIR_SH)
    c.part([move(m, s) for s in bangs()], HAIR, shadow=HAIR_SH)
    for x0, x1, y in ((-64, -28, -72), (-14, 26, -82), (40, 74, -70)):
        c.over([move(m, ribbon(spline([(x0, y + 4), ((x0 + x1) / 2, y), (x1, y + 4)], closed=False, n=6), [2, 6, 2]))],
               HAIR_HI, alpha=0.9)
    for strand in ([(-30, -46), (-30, -18)], [(22, -46), (26, -16)], [(-54, -44), (-58, -18)], [(46, -44), (52, -18)]):
        c.taper(move(m, strand), 1.6, 0.6, HAIR_SH)
    k.draw_brows(c, m, FACE, pose["brows"])


def draw_back_of_head(c, pose):
    """Seen from behind, partway through a turn: hair all over."""
    m = head(pose)
    c.part([move(m, back_hair()), move(m, oval(0, 6, 96, 90))], HAIR, shadow=HAIR_SH)
    for x in (-50, -10, 30, 64):
        c.taper(move(m, spline([(x * 0.6, -90), (x, -20), (x * 1.1, 60)], closed=False, n=6)), 2.2, 0.8, HAIR_SH)


def draw_arm(c, pose, side):
    m = body(pose)
    shoulder = (side * SHOULDER_X, SHOULDER_Y)
    if side > 0:
        hx, hy, _ = pose["sword"]
        target = (hx, hy)
    else:
        target = pose["off"]
    elbow, hand = k.reach(shoulder, target, UPPER, FORE, -1.0 if side > 0 else 1.0)
    c.part([move(m, capsule(shoulder, elbow, 12, 10.5))], TUNIC, shadow=TUNIC_SH)
    if side > 0:
        # the steel guard over his sword arm's shoulder
        c.part([move(m, oval(side * 38, SHOULDER_Y - 2, 20, 15, tilt=side * 18))], STEEL, shadow=STEEL_SH)
        c.part([move(m, oval(side * 44, SHOULDER_Y + 10, 16, 10, tilt=side * 22))], STEEL, line=2.6, shadow=STEEL_SH)
        c.over([move(m, ribbon(spline([(side * 26, SHOULDER_Y - 8), (side * 38, SHOULDER_Y - 13), (side * 50, SHOULDER_Y - 8)],
                                      closed=False, n=5), [2, 4, 2]))], (255, 255, 255), alpha=0.8)
    c.part([move(m, capsule(elbow, hand, 9.5, 8.5))], LEATHER, shadow=LEATHER_SH)
    d = np.array(hand) - np.array(elbow)
    d /= max(np.hypot(*d), 1e-6)
    band = np.array(elbow) + d * 7
    c.stroke(move(m, [band - (d[1] * 9, -d[0] * 9), band + (d[1] * 9, -d[0] * 9)]), 1.6, LEATHER_SH)
    fist = oval(hand[0] + d[0] * 2, hand[1] + d[1] * 2, HAND_R, HAND_R * 0.92)
    c.part([move(m, fist)], SKIN, shadow=SKIN_SH)
    c.stroke(move(m, spline([(hand[0] - 5, hand[1] - 3), (hand[0], hand[1] - 5), (hand[0] + 5, hand[1] - 3)], closed=False, n=4)),
             1.3, SKIN_SH)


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
