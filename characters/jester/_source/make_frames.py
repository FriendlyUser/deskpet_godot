#!/usr/bin/env python3
"""Draws Jester, the court jester, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/jester.png, the picture in the README

Jester is an original character made for Buddy Studio Desktop: a cheerful, acrobatic court
jester in red and sunflower yellow, worn the old way, one colour on each side and swapped over
from top to bottom. He wears a hood with three floppy points, each with a golden bell, a
violet band across his forehead, a cream ruff of rounded points with a little bell on each, a
tunic of red and yellow diamonds with a dagged hem and a violet belt, puffed sleeves, hose of
two colours, and violet shoes whose toes curl up into a bell. He has green eyes, rosy cheeks, a
painted violet diamond under one eye, and a grin. He juggles, turns cartwheels, and carries a
marotte: a stick with a tiny jester's head on top, who talks back. Nothing here starts from a
picture: every frame is drawn by this script, with the drawing tools in tools/chibi_art.py.

Each clip is a function of time that returns a pose; render() draws a pose. The points of his
hood and his ruff follow his movements on springs, and the bells give off a glint when they
swing hard enough to ring.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bend, bump, clamp, lerp, mix, oval, ramp, rnd, smooth, spline, turn  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (64, 30, 46)                       # the outline: a deep wine-brown
SKIN, SKIN_SHADE, SKIN_LINE = (255, 229, 210), (242, 188, 170), (156, 82, 74)
BLUSH = (255, 128, 140)
HAIR, HAIR_SHADE, HAIR_LIGHT = (150, 80, 50), (106, 52, 38), (210, 140, 92)
RED, RED_SHADE, RED_LIGHT = (228, 52, 72), (172, 26, 60), (255, 136, 136)
YEL, YEL_SHADE, YEL_LIGHT = (255, 206, 70), (232, 146, 44), (255, 240, 164)
VIO, VIO_SHADE, VIO_LIGHT = (128, 80, 206), (86, 48, 152), (186, 152, 248)
GOLD, GOLD_SHADE, GOLD_LIGHT = (250, 192, 64), (190, 120, 34), (255, 244, 186)
IRIS, IRIS_DARK = (62, 182, 116), (18, 84, 62)
WOOD, WOOD_SHADE, WOOD_LIGHT = (200, 136, 76), (146, 90, 50), (236, 186, 128)
WHITE, WHITE_SHADE = (255, 252, 246), (226, 214, 228)
BALL_COLOURS = ((128, 80, 206), (64, 168, 236), (124, 206, 84))   # violet, sky blue, apple green
PEEL, PEEL_SHADE, PEEL_LIGHT, PEEL_TIP = (255, 220, 84), (222, 162, 46), (255, 244, 170), (104, 70, 40)
STAR, STAR_LINE = (255, 226, 96), (190, 120, 40)
DUST, DUST_LINE, DUST_SHADE = (240, 232, 224), (150, 124, 120), (214, 200, 196)
CONFETTI = (RED, YEL, VIO, (64, 168, 236), (124, 206, 84))

# ---------------------------------------------------------------- the figure (units; feet at 0, 0)
HIP_Y = -44.0
THIGH, SHIN = 21.0, 19.0
SHOULDER_Y = -104.0
UPPER, FORE = 24.0, 22.0
NECK = (6.0, -120.0)
HEAD = (8.0, -182.0)

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0, crouch=0.0, flip=False, sx=1.0,
    pivot=(0.0, 0.0),                     # what the body leans and squashes about
    tilt=0.0, nod=0.0,                    # the head turned (degrees) and moved down
    eyes="open", look=(0.0, 0.0), lid=0.0, brows=(0.0, 0.0), frown=0.0, mouth="smile",
    front_hand=None, back_hand=None, front_grip="round", back_grip="round",
    front_elbow=1, back_elbow=1, back_front=False,
    feet=((-14.0, 0.0), (14.0, 0.0)), toes=(0.0, 0.0),
    seated=False, legs_out=False,         # seated cross-legged, or sat with the legs out in front
    cap_n=0.0, cap_m=0.0, cap_f=0.0,      # the points of the hood swinging (springs), degrees
    collar=0.0,                           # the collar swinging (spring), degrees
    flop=0.0,                             # the middle point flopped over his eyes (asleep), 0 to 1
    marotte=None,                         # dict: the marotte in his far hand (see draw_marotte)
    ball=None,                            # (colour, dx, dy): a ball resting on his near hand
    ball_b=None,                          # (colour, dx, dy): one on his far hand
    props=(),                             # draw(cv): things drawn with him, in his own units
    front=(), back=(),                    # things in front of and behind him, in the scene
    gone=False,
)

VIEW = (-430.0, -600.0, 860.0, 620.0)     # left, top, width, height of the scene, in units
DENSITY = 0.86


def drop(p):
    return p["crouch"] * 0.85


def front_shoulder(p):
    return (-30.0, SHOULDER_Y + drop(p))


def back_shoulder(p):
    return (28.0, SHOULDER_Y - 2 + drop(p))


def hand_rest(side, p):
    sx, sy = front_shoulder(p) if side == "front" else back_shoulder(p)
    return (sx - 6, sy + 40) if side == "front" else (sx + 8, sy + 40)


def head_centre(p):
    return (HEAD[0], HEAD[1] + drop(p))


# ---------------------------------------------------------------- helpers
def shade2(cv, m, parts, depth, soft=0.0):
    """A shadow on the side away from the light, as cv.shade() draws it, but in the shade of
    each part's own colour: `parts` is a list of (mask, colour)."""
    lx, ly = cv.light
    band = m - m.moved(lx * cv.units(depth), ly * cv.units(depth))
    if soft:
        band = band.blurred(cv.units(soft)) & m
    for part, colour in parts:
        cv.paint(band & part, colour)


def rim2(cv, m, parts, depth=2.4, alpha=0.75, inset=1.2):
    lx, ly = cv.light
    inner = m.moved(-lx * cv.units(inset), -ly * cv.units(inset))
    band = (m & inner) - m.moved(-lx * cv.units(inset + depth), -ly * cv.units(inset + depth))
    for part, colour in parts:
        cv.paint(band & part, colour, alpha)


def many(cv, polygons):
    """One mask holding many filled shapes (faster than joining a mask for each)."""
    shapes = [cv.px(poly) for poly in polygons if len(poly) >= 3]
    if not shapes:
        return art.Mask(np.zeros((0, 0), np.uint8), 0, 0)
    xs = [x for s in shapes for x, _ in s]
    ys = [y for s in shapes for _, y in s]
    x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
    x1, y1 = min(cv.W, int(max(xs)) + 2), min(cv.H, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0:
        return art.Mask(np.zeros((0, 0), np.uint8), x0, y0)
    img = Image.new("L", (x1 - x0, y1 - y0), 0)
    d = ImageDraw.Draw(img)
    for s in shapes:
        d.polygon([(x - x0, y - y0) for x, y in s], fill=255)
    return art.Mask(np.array(img), x0, y0)


# ---------------------------------------------------------------- bells, balls and the marotte
def draw_bell(cv, x, y, r, tilt=0.0, glint=0.0, seed=0):
    """A round golden jingle bell hanging from (x, y - r)."""
    cv.push(rotate=tilt, about=(x, y - r))
    cv.stroke(oval(x, y - r * 1.02, r * 0.30, r * 0.30, n=14), LINE, max(1.4, r * 0.22), closed=True)
    m = cv.fill(oval(x, y, r, r * 0.94, n=30), GOLD, line=LINE, width=max(1.6, r * 0.26))
    cv.shade(m, GOLD_SHADE, depth=r * 0.46)
    cv.within(m, oval(x - r * 0.34, y - r * 0.36, r * 0.36, r * 0.22, -30), GOLD_LIGHT)
    cv.stroke([(x - r * 0.62, y + r * 0.30), (x + r * 0.62, y + r * 0.30)], LINE, r * 0.16)
    cv.paint(cv.mask(oval(x, y + r * 0.56, r * 0.17, r * 0.15, n=10)), LINE)
    cv.pop()
    if glint > 0.05:
        for k in range(2):
            a = math.radians(360 * rnd(seed, k) + 120 * k)
            d = r * (1.6 + 0.5 * rnd(seed, k + 3))
            art.sparkle(cv, x + d * math.cos(a), y + d * math.sin(a), r * (0.55 + 0.35 * rnd(seed, k + 5)) * glint,
                        (255, 250, 214), LINE, min(1.0, glint * 1.4), rot=40 * rnd(seed, k + 7))


def draw_ball(cv, x, y, colour, r=10.0, spin=0.0):
    """A juggling ball: two colours, with a seam and a shine."""
    m = cv.fill(oval(x, y, r, r, n=30), colour, line=LINE, width=2.6)
    a = math.radians(spin)
    seam = [(x + r * 1.2 * math.cos(a + 0.6), y + r * 1.2 * math.sin(a + 0.6)),
            (x + r * 0.15 * math.cos(a + 2.2), y + r * 0.15 * math.sin(a + 2.2)),
            (x + r * 1.2 * math.cos(a + 3.6), y + r * 1.2 * math.sin(a + 3.6))]
    band = art.ribbon(spline(seam, closed=False, n=6), r * 0.55, r * 0.55)
    cv.within(m, band, mix(colour, (255, 255, 255), 0.55))
    cv.shade(m, mix(colour, (20, 10, 40), 0.35), depth=r * 0.42)
    cv.within(m, oval(x - r * 0.36, y - r * 0.38, r * 0.30, r * 0.20, -30), (255, 255, 255), alpha=0.9)


def draw_marotte(cv, x, y, angle=0.0, talk=0.0, eyes="open", tilt=0.0, lying=False):
    """The marotte, held at (x, y): a turned wooden stick with a tiny jester's head on top in
    the opposite colours to his, with its own three points and bells, and a ruff. `talk` opens
    its mouth; `tilt` turns its head (to look, nod or laugh)."""
    cv.push(rotate=angle, about=(x, y))
    # The stick, from below the hand up to the head.
    stick = [(x, y + 16), (x, y - 50)]
    cv.stroke(stick, LINE, 9.0)
    cv.stroke(stick, WOOD, 5.0)
    cv.stroke([(x + 1.4, y + 14), (x + 1.4, y - 48)], WOOD_SHADE, 1.6, alpha=0.8)
    knob = cv.fill(oval(x, y + 18, 5.5, 5.0, n=16), GOLD, line=LINE, width=2.0)
    cv.shade(knob, GOLD_SHADE, depth=2.5)
    hx, hy = x, y - 70
    cv.push(rotate=tilt, about=(x, y - 52))
    # The ruff: little points, red and yellow by turns.
    for k in range(5):
        a = math.radians(200 - 40 * k + 90)
        tip = (hx + 17 * math.cos(a) * 1.05, y - 50 + 6 + 7 * math.sin(a) * 0.4 + 6)
        base_a, base_b = (hx + 7 * math.cos(a - 0.5), y - 54), (hx + 7 * math.cos(a + 0.5), y - 54)
        cv.fill([base_a, tip, base_b], RED if k % 2 == 0 else YEL, line=LINE, width=1.8)
    # Its points (yellow, violet, red: the opposite of his) and their bells.
    for k, (ang, colour) in enumerate(((-62, YEL), (-8, VIO), (58, RED))):
        root = (hx + 9 * math.sin(math.radians(ang)), hy - 9)
        pts = [root]
        px_, py_ = root
        for i, length in enumerate((10, 9)):
            a2 = ang + (34 if ang > 0 else -34) * i + (20 if ang == -8 else 0) * i * -1
            px_ += length * math.sin(math.radians(a2))
            py_ -= length * math.cos(math.radians(a2))
            pts.append((px_, py_))
        path = spline(pts, closed=False, n=6)
        cv.paint(cv.mask(art.ribbon(path, 13, 4.5)), LINE)
        cv.paint(cv.mask(art.ribbon(path, 9, 1.8)), colour)
        draw_bell(cv, pts[-1][0], pts[-1][1] + 3.4, 3.4)
    # Its head.
    m = cv.fill(oval(hx, hy, 14, 13.5, n=30), SKIN, line=LINE, width=2.4)
    cv.shade(m, SKIN_SHADE, depth=4)
    band = art.ribbon(spline([(hx - 13, hy - 4), (hx, hy - 9.5), (hx + 13, hy - 4)], closed=False, n=6), 4.6, 4.6)
    cv.within(m, band, VIO)
    for ex in (hx - 4.5, hx + 5.0):
        if eyes == "happy":
            cv.brush(spline([(ex - 2.6, hy + 1.2), (ex, hy - 1.6), (ex + 2.6, hy + 1.2)], closed=False, n=4), LINE, 1.6, 1.6, taper=0.2)
        elif eyes == "closed":
            cv.brush(spline([(ex - 2.6, hy - 0.4), (ex, hy + 1.6), (ex + 2.6, hy - 0.4)], closed=False, n=4), LINE, 1.5, 1.5, taper=0.2)
        else:
            cv.paint(cv.mask(oval(ex, hy, 1.9, 2.5, n=12)), LINE)
            cv.paint(cv.mask(oval(ex - 0.6, hy - 0.9, 0.7, 0.7, n=8)), (255, 255, 255))
    for cx_ in (hx - 8.5, hx + 9.0):
        cv.paint(cv.mask(oval(cx_, hy + 4.5, 2.8, 1.8, n=12)), BLUSH, 0.6)
    if talk > 0.05:
        mo = cv.fill(oval(hx + 0.5, hy + 6.0 + 1.5 * talk, 3.4, 1.0 + 3.2 * talk, n=16), (150, 40, 60), line=LINE, width=1.4)
        cv.within(mo, oval(hx + 0.5, hy + 7.5 + 2.8 * talk, 2.4, 1.2 * talk + 0.4), (255, 130, 150))
    else:
        cv.brush(spline([(hx - 3.5, hy + 5.0), (hx + 0.5, hy + 7.2), (hx + 4.5, hy + 5.0)], closed=False, n=4), LINE, 1.4, 1.4, taper=0.3)
    cv.pop()
    cv.pop()


def draw_peel(cv, x, y, rot=0.0, alpha=1.0, flat=1.0):
    """A banana peel lying open: three floppy yellow flaps with brown tips."""
    cv.push(rotate=rot, about=(x, y - 6))
    for k, (ang, length) in enumerate(((-58, 26), (6, 22), (64, 26))):
        a = math.radians(ang)
        tip = (x + length * math.sin(a), y - 6 - length * math.cos(a) * 0.45 * flat - 2)
        mid = (x + length * 0.55 * math.sin(a), y - 10 - length * 0.55 * math.cos(a) * 0.6 * flat)
        flap = art.ribbon(spline([(x, y - 6), mid, tip], closed=False, n=6), 13, 6, taper=0.0, taper_end=0.3)
        m = cv.mask(flap)
        cv.paint(m.grown(cv.units(2.4)), LINE, alpha)
        cv.paint(m, PEEL if k != 1 else mix(PEEL, PEEL_SHADE, 0.3), alpha)
        cv.shade(m, PEEL_SHADE, depth=4, alpha=alpha)
        cv.paint(cv.mask(oval(tip[0], tip[1], 3.4, 2.6, n=10)), PEEL_TIP, alpha)
    stem = cv.fill(oval(x, y - 10, 7, 9, n=20), PEEL, line=LINE, width=2.4)
    cv.shade(stem, PEEL_SHADE, depth=3)
    cv.paint(cv.mask(oval(x, y - 18, 2.8, 2.6, n=10)), PEEL_TIP, alpha)
    cv.pop()


def star(cv, x, y, r, alpha=1.0, rot=0.0):
    """A five-pointed yellow star (seeing stars)."""
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(rot + 36 * i - 90)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    m = cv.mask(pts)
    cv.paint(m.grown(cv.units(1.8)), STAR_LINE, alpha)
    cv.paint(m, STAR, alpha)
    cv.paint(cv.mask(oval(x - r * 0.18, y - r * 0.2, r * 0.18, r * 0.12, -30)) & m, (255, 255, 230), alpha)


def dust(cv, x, y, r, alpha=1.0, seed=0):
    art.puff(cv, x, y, r, DUST, DUST_LINE, alpha=alpha, seed=seed, shade=DUST_SHADE)


def confetti(cv, t, start, cx, alpha=1.0, count=16, spread=220.0, top=-360.0):
    """Paper confetti fluttering down from a burst at `start`."""
    age = t - start
    if age < 0:
        return
    for i in range(count):
        fall = age * (60 + 50 * rnd(i, 2))
        x = cx + (rnd(i, 1) - 0.5) * spread * smooth(age, 0.0, 0.4) + 14 * math.sin(3 * age + 6 * rnd(i, 4))
        y = top + 120 * rnd(i, 3) + fall - 80 * math.exp(-age * 5) * rnd(i, 5)
        w, h = 6.0, 3.4 + 2.6 * abs(math.sin(5 * age + 7 * rnd(i, 6)))
        a = 360 * rnd(i, 7) + 300 * age
        pts = [turn(x + dx, y + dy, a, (x, y)) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        cv.paint(cv.mask(pts), CONFETTI[i % len(CONFETTI)], alpha)


# ---------------------------------------------------------------- his parts
def draw_shoe(cv, fx, fy, toe=0.0, near=True, mirror=False):
    """A violet shoe whose long toe curls up and back into a little bell. `mirror` points it
    the other way (a foot tucked under him)."""
    s = -1.0 if mirror else 1.0
    cv.push(rotate=toe * s, about=(fx - 10 * s, fy))
    colour = VIO if near else mix(VIO, VIO_SHADE, 0.35)

    def P(x, y):
        return (fx + s * x, fy + y)
    body = spline([P(-12, -1), P(-11, -11), P(0, -14), P(12, -11), P(22, -7), P(30, -5), P(26, 0), P(0, 1)], n=6)
    m = cv.fill(body, colour, line=LINE, width=3.0)
    cv.shade(m, VIO_SHADE, depth=4)
    cv.within(m, [P(-6, -11), P(10, -11.5), P(10, -9), P(-6, -8.5)], VIO_LIGHT, alpha=0.7)
    curl = spline([P(18, -6), P(30, -5), P(39, -10), P(40, -19), P(34, -22), P(31, -18)], closed=False, n=6)
    cv.paint(cv.mask(art.ribbon(curl, 15.0, 7.0, taper=0.0, taper_end=0.0)), LINE)
    cm = cv.mask(art.ribbon(curl, 9.0, 2.0, taper=0.0, taper_end=0.0))
    cv.paint(cm, colour)
    cv.shade(cm, VIO_SHADE, depth=2.5)
    cv.paint(cv.mask(art.ribbon(spline([P(-12, -3), P(0, -2), P(24, -3)], closed=False, n=5), 2.2, 2.2)), GOLD, 0.95)
    bx, by = P(32, -15)
    cv.pop()
    return turn(bx, by, toe * s, (fx - 10 * s, fy))


def draw_leg(cv, hip, foot, near, colour, shade, light, toe=0.0, outward=-1):
    knee, ankle = bend(hip, THIGH, SHIN, (foot[0], foot[1] - 9), outward=outward)
    art.limb(cv, [hip, knee, ankle], 14.5 if near else 13.5, colour, LINE, 3.0, 11.5, shade=shade, light=light if near else None)
    bell = draw_shoe(cv, ankle[0], ankle[1] + 9, toe, near)
    draw_bell(cv, bell[0], bell[1] + 2.0, 4.4)


def draw_crossed_legs(cv, p):
    """Sitting cross-legged: knees out, each foot tucked in front of the other shin."""
    hy = HIP_Y + p["crouch"]
    # The far leg (yellow): out to the right, its foot tucked under, pointing left.
    hip_f, knee_f, ankle_f = (16.0, hy), (46.0, -14.0), (2.0, -9.0)
    art.limb(cv, [hip_f, knee_f, ankle_f], 13.5, YEL, LINE, 3.0, 11.5, shade=YEL_SHADE)
    bell = draw_shoe(cv, ankle_f[0], ankle_f[1] + 8, -6.0, near=False, mirror=True)
    draw_bell(cv, bell[0], bell[1] + 2.0, 4.0)
    # The near leg (red): out to the left, its foot crossed in front, pointing right.
    hip_n, knee_n, ankle_n = (-12.0, hy), (-42.0, -12.0), (14.0, -7.0)
    art.limb(cv, [hip_n, knee_n, ankle_n], 14.5, RED, LINE, 3.0, 12.0, shade=RED_SHADE, light=RED_LIGHT)
    bell = draw_shoe(cv, ankle_n[0], ankle_n[1] + 7, -4.0, near=True)
    draw_bell(cv, bell[0], bell[1] + 2.0, 4.4)


def draw_legs_out(cv, p):
    """Sat on the floor with the legs out in front (after slipping over)."""
    hy = HIP_Y + p["crouch"]
    (fx, fy), (bx, by) = p["feet"]
    ft, bt = p["toes"]
    draw_leg(cv, (22.0, hy), (bx, by), False, YEL, YEL_SHADE, YEL_LIGHT, toe=bt, outward=-1)
    draw_leg(cv, (0.0, hy), (fx, fy), True, RED, RED_SHADE, RED_LIGHT, toe=ft, outward=-1)


def arm_geometry(shoulder, target, outward):
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward=outward)
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(ux, uy) or 1.0
    ux, uy = ux / d, uy / d
    hand = (wrist[0] + ux * 8.0, wrist[1] + uy * 8.0)
    return elbow, wrist, hand, math.degrees(math.atan2(uy, ux))


def draw_arm(cv, shoulder, target, near, colour, shade, light, cuff, grip="round", outward=1):
    """A sleeve puffed at the shoulder, a pointed cuff in the other colour, and a hand."""
    elbow, wrist, hand, angle = arm_geometry(shoulder, target, outward)
    art.limb(cv, [shoulder, elbow, wrist], 13.0, colour, LINE, 3.0, 11.0, shade=shade, light=light if near else None)
    # The cuff: three little points round the wrist, towards the hand.
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for k in (-1, 0, 1):
        bx, by = wrist[0] - ux * 2 + (-uy) * k * 6.0, wrist[1] - uy * 2 + ux * k * 6.0
        tip = (bx + ux * 9 + (-uy) * k * 2.0, by + uy * 9 + ux * k * 2.0)
        cv.fill([(bx - uy * 3.6, by + ux * 3.6), tip, (bx + uy * 3.6, by - ux * 3.6)], cuff, line=LINE, width=1.8)
    art.hand(cv, hand[0], hand[1], 7.6, SKIN, SKIN_LINE, SKIN_SHADE, kind=grip, angle=angle, line_width=2.4)
    # The puff at the shoulder, over the top of the arm.
    sx, sy = shoulder
    ax, ay = lerp(sx, elbow[0], 0.3), lerp(sy, elbow[1], 0.3)
    arm_a = math.degrees(math.atan2(elbow[1] - sy, elbow[0] - sx))
    puff = oval(ax, ay, 13.5, 11.0, arm_a, n=36)
    m = cv.fill(puff, colour, line=LINE, width=3.0)
    cv.shade(m, shade, depth=6, soft=1.5)
    if light is not None:
        cv.rim(m, light, depth=2.2, alpha=0.75)
    for k in (-0.45, 0.45):
        a = math.radians(arm_a + 90)
        c0 = (ax + math.cos(a) * 12 * k + math.cos(math.radians(arm_a)) * -10, ay + math.sin(a) * 12 * k + math.sin(math.radians(arm_a)) * -10)
        c1 = (ax + math.cos(a) * 9 * k + math.cos(math.radians(arm_a)) * 10, ay + math.sin(a) * 9 * k + math.sin(math.radians(arm_a)) * 10)
        cv.brush(spline([c0, (ax + math.cos(a) * 14 * k, ay + math.sin(a) * 14 * k), c1], closed=False, n=5), shade, 2.2, 0.6,
                 taper=0.3, alpha=0.9)
    return hand, angle


def tunic_shape(p):
    top = SHOULDER_Y + drop(p)
    hem = top + 64
    left = spline([(-26, top - 6), (-36, top + 14), (-38, top + 40), (-44, hem - 6)], closed=False, n=6)
    zig = [(-48, hem + 5), (-34, hem - 3), (-22, hem + 9), (-8, hem - 1), (6, hem + 10), (20, hem - 1), (32, hem + 9),
           (46, hem - 2)]
    right = spline([(44, hem - 10), (40, top + 40), (38, top + 14), (28, top - 6)], closed=False, n=6)
    return left + zig + right + [(0, top - 10)], top, hem


def draw_body(cv, p):
    """The tunic: red and yellow diamonds, a dagged hem and a violet belt with a gold buckle."""
    shape, top, hem = tunic_shape(p)
    m = cv.fill(shape, YEL, line=LINE, width=3.2)
    # The diamonds: a check, turned on its corner.
    w, h = 26.0, 30.0
    reds = []
    for a in range(-12, 13):
        for b in range(-12, 13):
            if (a + b) % 2:
                continue
            corners = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]
            pts = [((u + v) / 2 * w + 4, (u - v) / 2 * h + top + 26) for u, v in corners]
            if all(-60 < x < 60 and top - 20 < y < hem + 20 for x, y in pts) or \
                    any(-60 < x < 60 and top - 20 < y < hem + 20 for x, y in pts):
                reds.append(pts)
    rm = many(cv, reds) & m
    cv.paint(rm, RED)
    ym = m - rm
    shade2(cv, m, [(rm, RED_SHADE), (ym, YEL_SHADE)], depth=11, soft=2)
    rim2(cv, m, [(rm, RED_LIGHT), (ym, YEL_LIGHT)], depth=2.0, alpha=0.7)
    # The belt.
    by = top + 44
    belt = art.ribbon(spline([(-42, by - 2), (2, by + 3), (44, by - 2)], closed=False, n=8), 9.0, 9.0)
    bm = cv.mask(belt) & m
    cv.paint(bm, VIO)
    cv.shade(bm, VIO_SHADE, depth=3)
    cv.stroke(spline([(-42, by - 6.5), (2, by - 1.5), (44, by - 6.5)], closed=False, n=8), LINE, 1.6, alpha=0.9)
    cv.stroke(spline([(-42, by + 2.5), (2, by + 7.5), (44, by + 2.5)], closed=False, n=8), LINE, 1.6, alpha=0.9)
    buckle = cv.fill([(6, by - 4), (16, by - 3), (16, by + 9), (6, by + 8)], GOLD, line=LINE, width=2.0)
    cv.within(buckle, [(8.6, by - 1), (13.4, by - 0.5), (13.4, by + 5.6), (8.6, by + 5.2)], VIO)
    # The shadow under the collar.
    cv.soft(m, oval(4, top - 6, 46, 12), mix(RED_SHADE, LINE, 0.3), blur=6, alpha=0.55)


def draw_collar(cv, p):
    """A cream ruff of rounded points round his neck, a little gold bell on each, lying over
    his shoulders (seen a little from above, so the ring is an ellipse)."""
    top = SHOULDER_Y + drop(p)
    cx, cy = 6.0, top - 6
    sw = p["collar"]
    petals = []
    for k, deg in enumerate((176, 150, 124, 98, 72, 46, 20)):
        a = math.radians(deg + sw * (0.6 + 0.4 * math.sin(1.7 * k)))
        a0, a1 = math.radians(deg - 16), math.radians(deg + 16)
        base0 = (cx + 24 * math.cos(a0), cy + 8 * math.sin(a0))
        base1 = (cx + 24 * math.cos(a1), cy + 8 * math.sin(a1))
        tip = (cx + 60 * math.cos(a), cy + 29 * math.sin(a) + 9)
        side0 = (cx + 47 * math.cos(a - 0.22), cy + 23 * math.sin(a - 0.22) + 6)
        side1 = (cx + 47 * math.cos(a + 0.22), cy + 23 * math.sin(a + 0.22) + 6)
        petals.append((deg, base0, side0, tip, side1, base1))
    ring = oval(cx, cy, 28, 10, n=36)
    cv.fill(ring, WHITE_SHADE, line=LINE, width=2.6)
    for deg, base0, side0, tip, side1, base1 in sorted(petals, key=lambda item: -abs(item[0] - 98)):
        pts = spline([base0, side0, tip, side1, base1], n=6)
        m = cv.fill(pts, WHITE, line=LINE, width=2.6)
        cv.shade(m, WHITE_SHADE, depth=6, soft=1)
        cv.stroke(spline([(lerp(base0[0], base1[0], 0.5), lerp(base0[1], base1[1], 0.5)),
                          (lerp(side0[0], side1[0], 0.5), lerp(side0[1], side1[1], 0.5)), tip], closed=False, n=4),
                  WHITE_SHADE, 1.6, alpha=0.9)
        draw_bell(cv, tip[0], tip[1] + 4.6, 4.6, tilt=sw * 0.6)


# ---------------------------------------------------------------- the head
POINTS = {
    # name: root (from the head's middle), its first direction (degrees: 0 up, 90 right), how
    # much each length bends on from the one before, the lengths, the width at the root
    "near": ((-44.0, -80.0), -48.0, -42.0, (36.0, 34.0, 30.0), 32.0),
    "far": ((50.0, -82.0), 50.0, 40.0, (34.0, 32.0, 28.0), 30.0),
    "mid": ((4.0, -98.0), -6.0, -34.0, (38.0, 32.0, 28.0), 30.0),
}
POINT_COLOURS = {"near": (RED, RED_SHADE, RED_LIGHT), "far": (YEL, YEL_SHADE, YEL_LIGHT), "mid": (VIO, VIO_SHADE, VIO_LIGHT)}


def point_path(hx, hy, name, swing, flop=0.0):
    root, th, bend_, lengths, _ = POINTS[name]
    x, y = hx + root[0], hy + root[1]
    pts = [(x, y)]
    if name == "mid" and flop > 0:
        # Flopped forward over his eyes: over his brow and down in front of his face.
        flopped = [(x, y), (x + 34, y - 4), (x + 56, y + 34), (x + 46, y + 104)]
        normal = point_path(hx, hy, name, swing, 0.0)
        return [(lerp(a[0], b[0], flop), lerp(a[1], b[1], flop)) for a, b in zip(normal, flopped)]
    for i, length in enumerate(lengths):
        a = th + bend_ * i + swing * (0.45 + 0.55 * i)
        x += length * math.sin(math.radians(a))
        y -= length * math.cos(math.radians(a))
        pts.append((x, y))
    return pts


def draw_point(cv, hx, hy, name, swing, glint=0.0, seed=0, flop=0.0):
    colour, shade, light = POINT_COLOURS[name]
    root_w = POINTS[name][4]
    pts = point_path(hx, hy, name, swing, flop)
    path = spline(pts, closed=False, n=10)
    cv.paint(cv.mask(art.ribbon(path, root_w + 6, 12.0)), LINE)
    m = cv.mask(art.ribbon(path, root_w, 6.5))
    cv.paint(m, colour)
    cv.shade(m, shade, depth=9, soft=2)
    cv.rim(m, light, depth=2.6, alpha=0.75)
    # A crease along it.
    crease = path[2:int(len(path) * 0.8)]
    if len(crease) > 2:
        cv.brush(crease, shade, 2.4, 0.6, taper=0.2, alpha=0.7)
    tx, ty = pts[-1]
    draw_bell(cv, tx, ty + 7.0, 8.0, tilt=-swing * 0.3, glint=glint, seed=seed)


def hood_shape(hx, hy):
    return spline([(hx - 70, hy + 40), (hx - 82, hy + 2), (hx - 78, hy - 48), (hx - 50, hy - 86), (hx + 4, hy - 104),
                   (hx + 56, hy - 92), (hx + 82, hy - 58), (hx + 90, hy - 14), (hx + 84, hy + 28), (hx + 64, hy + 52),
                   (hx + 20, hy + 64), (hx - 32, hy + 60)], n=8)


def face_shape(hx, hy):
    return spline([(hx - 4, hy - 60), (hx + 40, hy - 52), (hx + 62, hy - 24), (hx + 65, hy + 8), (hx + 54, hy + 34),
                   (hx + 34, hy + 50), (hx + 12, hy + 56), (hx - 12, hy + 53), (hx - 38, hy + 40), (hx - 56, hy + 16),
                   (hx - 63, hy - 16), (hx - 50, hy - 46)], n=8)


def draw_head(cv, p):
    hx, hy = head_centre(p)
    cv.push(rotate=p["tilt"], about=(NECK[0], NECK[1] + drop(p)), move=(0, p["nod"]))
    glint = p.get("_jingle", 0.0)
    seed = p.get("_i", 0)
    # The points of the hood, behind it: far, middle, near.
    draw_point(cv, hx, hy, "far", p["cap_f"], glint, seed)
    if p["flop"] < 0.5:
        draw_point(cv, hx, hy, "mid", p["cap_m"], glint, seed + 1, p["flop"])
    draw_point(cv, hx, hy, "near", p["cap_n"], glint, seed + 2)
    # The hood: red on his right (our left), yellow on his left.
    hood = hood_shape(hx, hy)
    m = cv.fill(hood, RED, line=LINE, width=3.4)
    yellow = cv.mask([(hx + 4, hy - 130), (hx + 140, hy - 130), (hx + 140, hy + 100), (hx + 22, hy + 100), (hx + 14, hy - 40)]) & m
    cv.paint(yellow, YEL)
    red = m - yellow
    shade2(cv, m, [(red, RED_SHADE), (yellow, YEL_SHADE)], depth=11, soft=2)
    rim2(cv, m, [(red, RED_LIGHT), (yellow, YEL_LIGHT)], depth=2.6, alpha=0.8)
    cv.brush(spline([(hx + 4, hy - 102), (hx + 10, hy - 76), (hx + 14, hy - 52)], closed=False, n=6), LINE, 2.0, 1.2, taper=0.1, alpha=0.8)
    # The face.
    face = face_shape(hx, hy)
    fm = cv.fill(face, SKIN, line=SKIN_LINE, width=3.0)
    cv.shade(fm, SKIN_SHADE, depth=8, soft=3)
    cv.soft(fm, oval(hx + 4, hy - 44, 70, 16), mix(SKIN_SHADE, RED_SHADE, 0.2), blur=6, alpha=0.6)   # under the band
    draw_features(cv, p, hx, hy)
    # His fringe, peeping out under the band: chestnut, in soft points.
    fringe = [(hx - 62, hy - 26), (hx - 46, hy - 52), (hx, hy - 66), (hx + 44, hy - 58), (hx + 66, hy - 30),
              (hx + 60, hy - 20), (hx + 50, hy - 32), (hx + 38, hy - 21), (hx + 27, hy - 37), (hx + 12, hy - 22),
              (hx + 2, hy - 40), (hx - 12, hy - 24), (hx - 22, hy - 40), (hx - 36, hy - 23), (hx - 44, hy - 36), (hx - 58, hy - 16)]
    hm = cv.fill(fringe, HAIR, line=LINE, width=2.6)
    cv.shade(hm, HAIR_SHADE, depth=5)
    for a, b, c in (((hx - 30, hy - 46), (hx - 33, hy - 36), (hx - 36, hy - 28)), ((hx + 6, hy - 50), (hx + 9, hy - 38), (hx + 12, hy - 27)),
                    ((hx + 34, hy - 46), (hx + 37, hy - 34), (hx + 38, hy - 25))):
        cv.brush(spline([a, b, c], closed=False, n=5), HAIR_LIGHT, 3.0, 0.6, taper=0.2, alpha=0.8)
    draw_brows(cv, p, hx, hy)
    # The band across his brow, violet with gold studs.
    band = spline([(hx - 62, hy - 16), (hx - 46, hy - 46), (hx - 4, hy - 62), (hx + 42, hy - 54), (hx + 64, hy - 24)], closed=False, n=8)
    cv.paint(cv.mask(art.ribbon(band, 18.0, 18.0)), LINE)
    bm = cv.mask(art.ribbon(band, 12.5, 12.5))
    cv.paint(bm, VIO)
    cv.shade(bm, VIO_SHADE, depth=4)
    cv.rim(bm, VIO_LIGHT, depth=1.6, alpha=0.8)
    for u in (0.12, 0.31, 0.5, 0.69, 0.88):
        sx, sy = band[int(u * (len(band) - 1))]
        stud = [(sx, sy - 4.2), (sx + 3.2, sy), (sx, sy + 4.2), (sx - 3.2, sy)]
        g = cv.fill(stud, GOLD, line=LINE, width=1.4)
        cv.within(g, [(sx - 0.8, sy - 2.6), (sx + 0.8, sy - 1.2), (sx - 0.4, sy - 0.4)], GOLD_LIGHT)
    if p["flop"] >= 0.5:
        draw_point(cv, hx, hy, "mid", p["cap_m"], glint, seed + 1, p["flop"])
    if p.get("_head_ball"):
        (bx, by), colour = p["_head_ball"]
        draw_ball(cv, hx + bx, hy + by, colour)
    cv.pop()


def draw_features(cv, p, hx, hy):
    cv.skin = SKIN
    eye_y = hy + 10
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    looks = p["look"] if isinstance(p["look"][0], tuple) else (p["look"], p["look"])
    if kinds[0] == "spiral" or kinds[1] == "spiral":
        for ex, r in ((hx - 12, 13.0), (hx + 40, 10.5)):
            pts = [(ex + r * (k / 30) * math.cos(k * 0.62 + p.get("_spin", 0.0)), eye_y + r * 1.1 * (k / 30) * math.sin(k * 0.62 + p.get("_spin", 0.0)))
                   for k in range(31)]
            cv.brush(pts, LINE, 2.6, 2.6, taper=0.1)
    else:
        art.eye(cv, hx - 12, eye_y, 14.0, 17.5, kinds[0], looks[0], IRIS, IRIS_DARK, LINE, p["lid"], far=False, slant=-3)
        art.eye(cv, hx + 40, eye_y - 1, 11.0, 16.5, kinds[1], looks[1], IRIS, IRIS_DARK, LINE, p["lid"], far=True, slant=3)
    # Rosy cheeks, and the painted diamond under his near eye.
    for cx_, rx in ((hx - 32, 11.0), (hx + 56, 7.0)):
        cv.paint(cv.mask(oval(cx_, eye_y + 24, rx, 6.0, n=24)).blurred(cv.units(2.5)), BLUSH, 0.55)
    dx, dy = hx - 16, eye_y + 30
    dm = cv.fill([(dx, dy - 7.5), (dx + 4.6, dy), (dx, dy + 7.5), (dx - 4.6, dy)], VIO, line=LINE, width=1.6)
    cv.within(dm, [(dx - 1, dy - 4.5), (dx + 1.2, dy - 1.5), (dx - 1.6, dy - 0.8)], VIO_LIGHT)
    # The nose: a small curve.
    nx, ny = hx + 22, eye_y + 18
    cv.brush(spline([(nx - 1, ny - 5), (nx + 4, ny + 1), (nx - 1, ny + 3)], closed=False, n=4), SKIN_LINE, 2.0, 1.2, taper=0.3, alpha=0.9)
    art.mouth(cv, hx + 20, eye_y + 33, p["mouth"], 19, SKIN_LINE)


def draw_brows(cv, p, hx, hy):
    by = hy + 10 - 25 + 3 * p["frown"]
    tilt = 16 * p["frown"]
    art.brow(cv, hx - 13, by - p["brows"][0] * 6, 20, 6 + p["brows"][0] * 10 + tilt, HAIR, 4.2, far=False, arch=0.2)
    art.brow(cv, hx + 42, by - 2 - p["brows"][1] * 6, 15, 8 + p["brows"][1] * 10 + tilt, HAIR, 3.6, far=True, arch=0.2)


# ---------------------------------------------------------------- the whole picture
def render(pose, density=DENSITY):
    """One frame: Jester in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    cv.skin = SKIN
    for item in p["back"]:
        item(cv)
    if not p["gone"]:
        q = p["squash"]
        flip = -1.0 if p["flip"] else 1.0
        cv.push(move=(p["x"], p["y"]), about=p["pivot"], scale=(flip * p["sx"], 1.0))
        cv.push(rotate=p["lean"], about=p["pivot"], scale=(1 + q * 0.6, 1 - q))
        fs, bs = front_shoulder(p), back_shoulder(p)
        front_t = p["front_hand"] or hand_rest("front", p)
        back_t = p["back_hand"] or hand_rest("back", p)
        mar = p["marotte"]

        def far_arm():
            _, _, hand, angle = arm_geometry(bs, back_t, p["back_elbow"])
            if mar is not None:
                draw_marotte(cv, hand[0] + 1, hand[1] - 2, mar.get("angle", 0.0), mar.get("talk", 0.0), mar.get("eyes", "open"),
                             mar.get("tilt", 0.0))
            draw_arm(cv, bs, back_t, p["back_front"], RED, RED_SHADE, RED_LIGHT, YEL, p["back_grip"], p["back_elbow"])
            if p["ball_b"] is not None:
                colour, dx, dy = p["ball_b"]
                draw_ball(cv, hand[0] + dx, hand[1] + dy, colour)

        if not p["back_front"]:
            far_arm()
        if p["seated"]:
            draw_crossed_legs(cv, p)
        elif p["legs_out"]:
            draw_legs_out(cv, p)
        else:
            hip_y = HIP_Y + p["crouch"]
            (fx, fy), (bx, by) = p["feet"]
            ft, bt = p["toes"]
            draw_leg(cv, (10.0, hip_y), (bx, by), False, YEL, YEL_SHADE, YEL_LIGHT, toe=bt)
            draw_leg(cv, (-12.0, hip_y), (fx, fy), True, RED, RED_SHADE, RED_LIGHT, toe=ft)
        draw_body(cv, p)
        draw_collar(cv, p)
        draw_head(cv, p)
        if p["back_front"]:
            far_arm()
        _, _, hand, _ = arm_geometry(fs, front_t, p["front_elbow"])
        draw_arm(cv, fs, front_t, True, YEL, YEL_SHADE, YEL_LIGHT, RED, p["front_grip"], p["front_elbow"])
        if p["ball"] is not None:
            colour, dx, dy = p["ball"]
            draw_ball(cv, hand[0] + dx, hand[1] + dy, colour)
        for item in p["props"]:
            item(cv)
        cv.pop()
        cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- moving him about
REST_F = (-36.0, -64.0)
REST_B = (36.0, -66.0)
SEAT = dict(seated=True, crouch=32.0)


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def walk_feet(t, period=0.5, stride=34.0, lift=8.0):
    feet = []
    for base, off in ((-14.0, 0.0), (14.0, 0.5)):
        f = (t / period + off) % 1.0
        if f < 0.5:
            x, y = stride / 2 - stride * (f / 0.5), 0.0
        else:
            u = (f - 0.5) / 0.5
            x, y = -stride / 2 + stride * (u * u * (3 - 2 * u)), -lift * math.sin(math.pi * u)
        feet.append((base + x, y))
    return tuple(feet)


def hand_at(p, side):
    """Where a hand is for pose p (in his own units), as the arm can reach."""
    q = {**BASE, **p}
    if side == "front":
        return arm_geometry(front_shoulder(q), q["front_hand"] or hand_rest("front", q), q["front_elbow"])[2]
    return arm_geometry(back_shoulder(q), q["back_hand"] or hand_rest("back", q), q["back_elbow"])[2]


def sparkles(cv, pts, size, alpha, rot=0.0):
    for k, (x, y) in enumerate(pts):
        art.sparkle(cv, x, y, size * (0.7 + 0.3 * (k % 2)), (255, 248, 200), LINE, alpha, rot=rot + 20 * k)


# ---- idle
IDLE_BALL = BALL_COLOURS[0]
IDLE_HAND = (-26.0, -76.0)


def idle_ball(t):
    """Where the ball he plays with in idle is, above his near hand, and the hand's own dip."""
    dip = -6 * bump(t, 2.45, 0.12, 0.0, 0.12) + 7 * bump(t, 3.68, 0.06, 0.0, 0.18) - 4 * bump(t, 3.9, 0.08, 0.0, 0.08) \
        + 5 * bump(t, 4.45, 0.05, 0.0, 0.15)
    rise = 0.0
    if 2.57 <= t < 3.7:
        u = (t - 2.57) / 1.13
        rise = 200 * 4 * u * (1 - u)
    elif 3.96 <= t < 4.47:
        u = (t - 3.96) / 0.51
        rise = 70 * 4 * u * (1 - u)
    return rise, dip


def idle(t):
    """Standing about. He blinks; shakes his head to ring his bells; tosses a ball high,
    watches it all the way and catches it, and again a little one; winks; and makes a small
    bow. (The app adds the breathing.)"""
    rise, dip = idle_ball(t)
    p = dict(eyes=blink(t, (1.0, 4.9, 7.7)) or "open", mouth="smile", front_hand=(IDLE_HAND[0], IDLE_HAND[1] + dip),
             front_grip="round", ball=(IDLE_BALL, 1.0, -11.0 - rise))
    shake = bump(t, 1.35, 0.1, 0.55, 0.15)
    if shake > 0:
        w = math.sin(2 * math.pi * 3.5 * (t - 1.35))
        p.update(tilt=11 * w * shake, y=-3 * abs(w) * shake, eyes="happy", mouth="grin")
    if rise > 0:
        top = clamp(rise / 200)
        p["look"] = (0.05, -0.2 - 0.8 * top)
        p["tilt"] = -7 * top
        p["mouth"] = "o" if top > 0.6 else "smile"
    if 3.7 <= t < 4.0 or 4.47 <= t < 4.75:
        p["eyes"], p["mouth"] = "happy", "grin"
    wink = bump(t, 5.2, 0.1, 0.55, 0.12)
    if wink > 0.3:
        p.update(eyes=("happy", "open"), mouth="grin", tilt=5 * wink)
        p["front"] = (lambda cv, a=wink: art.sparkle(cv, -40, -230, 10 * a, (255, 248, 200), LINE, a, rot=30 * t),)
    bow = bump(t, 6.05, 0.45, 0.45, 0.55)
    if bow > 0:
        p.update(lean=13 * bow, nod=4 * bow, back_hand=(lerp(REST_B[0], 66, bow), lerp(REST_B[1], -84, bow)), back_elbow=-1,
                 front_hand=(lerp(IDLE_HAND[0], 0, bow), lerp(IDLE_HAND[1] + dip, -96, bow)),
                 feet=((-14 - 10 * bow, -2 * bow), (14.0, 0.0)), toes=(-10 * bow, 0.0))
        if bow > 0.5:
            p["eyes"] = "closed"
    return p


def walk(t, period=0.5):
    """A prancing skip: knees up high, a bounce on every step, arms swinging wide."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(feet=walk_feet(t, period, 36.0, 15.0), y=-6 * abs(s), lean=5.0, tilt=3 * s, mouth="grin" if abs(s) > 0.7 else "smile",
                front_hand=(-40 + 12 * c, -70 - 8 * max(0.0, c)), back_hand=(42 - 12 * c, -72 - 8 * max(0.0, -c)),
                toes=(-12 * max(0.0, -c), -12 * max(0.0, c)))


# ---- sitting: a puppet show
def sitting(t):
    """Sat cross-legged with his marotte. It chatters at him (he listens, eyebrows up), says
    something funny (he laughs, holding his belly), turns to us and nods, and he answers it."""
    p = dict(SEAT, back_front=True, back_hand=(72.0, -64.0), back_grip="hold", back_elbow=-1, front_hand=(-30.0, -36.0),
             look=(0.7, -0.4), mouth="smile", brows=(0.4, 0.4))
    mar = dict(angle=18.0, talk=0.0, eyes="open", tilt=-22.0)
    chatter = bump(t, 0.6, 0.1, 1.3, 0.1)
    if chatter > 0:
        mar["talk"] = abs(math.sin(2 * math.pi * 3.2 * t)) * chatter
        mar["tilt"] = -22 + 6 * math.sin(2 * math.pi * 1.6 * t) * chatter
        p["back_hand"] = (72.0, -64.0 - 4 * abs(math.sin(2 * math.pi * 1.6 * t)) * chatter)
        p["brows"] = (0.8, 0.8)
    laugh = bump(t, 2.2, 0.1, 0.8, 0.15)
    if laugh > 0:
        p.update(eyes="happy", mouth="open", brows=(0.2, 0.2), y=-2.5 * abs(math.sin(2 * math.pi * 5 * t)) * laugh,
                 tilt=-6 * laugh, front_hand=(lerp(-30, -4, laugh), lerp(-36, -62, laugh)))
        mar["eyes"] = "happy"
        mar["talk"] = 0.5 * laugh
    turn_ = bump(t, 3.3, 0.2, 0.8, 0.2)
    if turn_ > 0:
        mar["angle"] = lerp(18, 20, turn_)
        mar["tilt"] = lerp(-22, -4, turn_) + 10 * math.sin(2 * math.pi * 2 * (t - 3.3)) * turn_
        mar["eyes"] = "happy" if 3.6 < t < 4.1 else "open"
        p["look"] = (0.2, -0.1)
    answer = bump(t, 4.4, 0.1, 0.9, 0.15)
    if answer > 0:
        p["mouth"] = "open" if math.sin(2 * math.pi * 3 * t) > 0 else "smile"
        p["tilt"] = 5 * answer
        p["front_hand"] = (lerp(-30, -50, answer), lerp(-36, -78, answer) + 4 * math.sin(2 * math.pi * 2 * t))
        p["front_grip"] = "open"
        p["look"] = (0.8, -0.3)
        mar["tilt"] = -22 - 6 * answer
    p["eyes"] = blink(t, (1.9, 5.6)) or p.get("eyes", "open")
    p["marotte"] = mar
    return p


def asleep(t):
    """Asleep sitting up, his head on one side and the middle point of his hood flopped over
    his eyes; his marotte asleep on the floor beside him. Now and then a bell gives a tinkle.
    (The app adds the breathing and the Zs.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    tink = bump(t, 2.3, 0.08, 0.1, 0.4)
    p = dict(SEAT, eyes="closed", mouth="o", tilt=9.0, nod=3 + 3 * breath, lean=-3.0, flop=1.0, front_hand=(-18.0, -40.0),
             back_hand=(22.0, -42.0), cap_n=-6.0, cap_f=6.0 + 10 * tink)
    p["front"] = (lambda cv: draw_marotte(cv, 92, -14, 78, 0.0, "closed", 0.0),)
    if tink > 0.05:
        p["props"] = (lambda cv, a=tink: art.sparkle(cv, 150, -200, 9 * a, (255, 250, 214), LINE, a, rot=40 * t),)
    return p


# ---- the dances
def dance(t):
    """The clip shown during every built-in dance move: a hop on every beat, one arm flung up
    and then the other, a kick, bells ringing."""
    w = 2 * math.pi * t
    hop = math.sin(w) ** 2
    up_n, up_f = max(0.0, math.sin(w)), max(0.0, -math.sin(w))
    return dict(y=-12 * hop, squash=0.05 * (1 - hop) ** 6 - 0.03 * hop, lean=4 * math.sin(w), tilt=-7 * math.sin(w),
                eyes="happy", mouth="open", back_front=True,
                front_hand=(lerp(-42, -76, up_n), lerp(-68, -136, up_n)), back_hand=(lerp(42, 82, up_f), lerp(-70, -138, up_f)),
                front_elbow=-1, back_elbow=-1, front_grip="open" if up_n > 0.5 else "round", back_grip="open" if up_f > 0.5 else "round",
                feet=((-14 + 16 * up_n, -12 * up_n), (14 + 16 * up_f, -12 * up_f)), toes=(-18 * up_n, -18 * up_f))


# ---- Juggling Act
T_THROW = 0.3                              # a throw every this many seconds, hand by hand
T_START = 0.2
FLIGHT = 0.75                              # seconds a ball is in the air between the hands
JUGGLE_L = (-34.0, -82.0)                  # where his hands juggle (his near hand is on our left)
JUGGLE_R = (46.0, -84.0)
HIGH_AT = 2.05                             # ball 0 thrown high...
TOP_AT = 2.85                              # ...lands on top of his head...
FLICK_AT = 3.4                             # ...is bounced up off it...
CATCH_AT = 3.8                             # ...and caught again
HEAD_BALL = (28.0, -111.0)                 # where it sits, from the middle of his head


def throw_time(n):
    return T_START + n * T_THROW


def juggle_hands(t):
    """Where his hands are: a little scoop before each throw."""
    l_dip = r_dip = 0.0
    for n in range(6):
        d = 7 * bump(t, throw_time(n) - 0.12, 0.1, 0.0, 0.1)
        if n % 2 == 0:
            l_dip += d
        else:
            r_dip += d
    l_dip += 7 * bump(t, HIGH_AT - 0.14, 0.12, 0.0, 0.1)
    return (JUGGLE_L[0], JUGGLE_L[1] + l_dip), (JUGGLE_R[0], JUGGLE_R[1] + r_dip)


def head_ball_world():
    return (HEAD[0] + HEAD_BALL[0], HEAD[1] + HEAD_BALL[1])


def ball_place(b, t, hands):
    """Where ball b is at time t (in his units), and whether it sits on his head. The near
    hand starts with balls 0 and 2 (2 beside it), the far hand with ball 1; ball b is thrown at
    throws b and b + 3 (the near hand throws the even ones), so after six throws every ball is
    back where it began, as the loop needs."""
    lh, rh = hands
    held_l, held_l2, held_r = (lh[0] + 1, lh[1] - 11), (lh[0] - 9, lh[1] - 6), (rh[0] + 1, rh[1] - 11)
    if b == 0 and t >= HIGH_AT:
        top = head_ball_world()
        if t < TOP_AT:
            u = (t - HIGH_AT) / (TOP_AT - HIGH_AT)
            return (lerp(held_l[0], top[0], u), lerp(held_l[1], top[1], u) - 260 * 4 * u * (1 - u)), False
        if t < FLICK_AT:
            return (HEAD_BALL[0] + 2.0 * math.sin(2 * math.pi * 2.5 * t), HEAD_BALL[1]), True
        if t < CATCH_AT:
            u = (t - FLICK_AT) / (CATCH_AT - FLICK_AT)
            return (lerp(top[0], held_l[0], u), lerp(top[1], held_l[1], u) - 90 * 4 * u * (1 - u)), False
        return held_l, False
    place = {0: held_l, 1: held_r, 2: held_l2}[b]
    for n in range(b, 6, 3):
        at = throw_time(n)
        if t < at:
            break
        frm = place
        to = held_r if n % 2 == 0 else (held_l2 if n == 5 else held_l)
        if t < at + FLIGHT:
            u = (t - at) / FLIGHT
            peak = 285.0 if n % 2 == 0 else 235.0           # crossing balls pass at different heights
            return (lerp(frm[0], to[0], u), lerp(frm[1], to[1], u) - peak * 4 * u * (1 - u)), False
        place = to
    return place, False


def juggling(t):
    """Juggling Act, eight beats: three balls in a cascade; then one thrown high comes down and
    sits on top of his head, and he looks up at it cross-eyed with his arms spread, ta-da; a
    nod bounces it off, and he catches it."""
    hands = juggle_hands(t)
    p = dict(back_front=True, front_hand=hands[0], back_hand=hands[1], front_grip="round", back_grip="round",
             eyes="open", mouth="smile", look=(0.1, -0.7))
    if HIGH_AT <= t < TOP_AT:
        up = smooth(t, HIGH_AT, HIGH_AT + 0.3)
        p["look"] = (0.2, -0.95 * up)
        p["mouth"] = "o"
    spread = smooth(t, TOP_AT - 0.1, TOP_AT + 0.15) * (1 - smooth(t, FLICK_AT + 0.05, CATCH_AT - 0.05))
    if spread > 0:
        p["front_hand"] = (lerp(hands[0][0], -72, spread), lerp(hands[0][1], -112, spread))
        p["back_hand"] = (lerp(hands[1][0], 78, spread), lerp(hands[1][1], -114, spread))
        p["front_elbow"], p["back_elbow"] = -1, -1
        p["mouth"] = "grin"
        p["lean"] = 2.0 * math.sin(2 * math.pi * 1.25 * (t - TOP_AT)) * spread
        if t < FLICK_AT:
            p["look"] = ((0.75, -0.85), (-0.6, -0.85))       # cross-eyed, up at it
            p["brows"] = (0.8, 0.8)
    nod = bump(t, FLICK_AT - 0.08, 0.08, 0.0, 0.2)
    if nod > 0:
        p["nod"] = 5 * nod
        p["tilt"] = 6 * nod
    if FLICK_AT <= t < CATCH_AT + 0.15:
        p.update(eyes="happy", mouth="open")
    hands_now = (hand_at(p, "front"), hand_at(p, "back"))
    props = []
    for b in range(3):
        pos, on_head = ball_place(b, t, hands_now)
        if on_head:
            p["_head_ball"] = (pos, BALL_COLOURS[b])
        else:
            props.append(lambda cv, pos=pos, b=b: draw_ball(cv, pos[0], pos[1], BALL_COLOURS[b], spin=200 * t + 90 * b))
    p["props"] = tuple(props)
    if spread > 0.6 and t < FLICK_AT:
        a = (spread - 0.6) / 0.4
        p["front"] = (lambda cv, a=a: sparkles(cv, [(-110, -150), (120, -160), (-80, -250), (96, -270)], 10, a, rot=50 * t),)
    return p


# ---- Cartwheels
def cartwheels(t):
    """Cartwheels, eight beats: arms up, a spring, a cartwheel through the air to one side and
    a landing; another back again; and a bow with his arms out, ta-da."""
    p = dict(eyes="happy", mouth="grin", pivot=(0.0, -130.0))
    ready = bump(t, 0.0, 0.25, 0.05, 0.1) + bump(t, 1.3, 0.12, 0.05, 0.1)
    p["crouch"] = 10 * ready
    for start, x0, x1, turns in ((0.4, 0.0, 130.0, 1), (1.6, 130.0, 0.0, -1)):
        u = ramp(t, start, start + 0.8)
        if 0.0 < u < 1.0:
            e = smooth(u, 0.0, 1.0)
            p["x"] = lerp(x0, x1, e)
            p["y"] = -165 * math.sin(math.pi * u)
            p["lean"] = 360 * turns * e
            p["front_hand"], p["back_hand"] = (-56.0, -150.0), (60.0, -150.0)
            p["front_elbow"], p["back_elbow"] = -1, -1
            p["feet"] = ((-26.0, -6.0), (26.0, -6.0))
            p["front_grip"] = p["back_grip"] = "open"
            p["mouth"] = "open"
        elif u >= 1.0 and t < start + 1.0:
            land = bump(t, start + 0.8, 0.04, 0.0, 0.18)
            p["x"] = x1
            p["squash"] = 0.1 * land
            p["front_hand"], p["back_hand"] = (-60.0, -120.0), (64.0, -120.0)
            p["front_elbow"], p["back_elbow"] = -1, -1
    if t < 0.4:
        a = smooth(t, 0.0, 0.3)
        p["front_hand"], p["back_hand"] = (lerp(REST_F[0], -50, a), lerp(REST_F[1], -146, a)), (lerp(REST_B[0], 54, a), lerp(REST_B[1], -146, a))
        p["front_elbow"], p["back_elbow"] = -1, -1
    elif 1.2 <= t < 1.6:
        p["x"] = 130.0
        a = smooth(t, 1.2, 1.5)
        p["front_hand"], p["back_hand"] = (lerp(-60, -50, a), lerp(-120, -146, a)), (lerp(64, 54, a), lerp(-120, -146, a))
        p["front_elbow"], p["back_elbow"] = -1, -1
    if t >= 2.6:
        tada = bump(t, 2.6, 0.2, 0.6, 0.4)
        bow = bump(t, 3.0, 0.25, 0.25, 0.35)
        p["front_hand"] = (lerp(REST_F[0], -74, tada), lerp(REST_F[1], -120, tada))
        p["back_hand"] = (lerp(REST_B[0], 78, tada), lerp(REST_B[1], -122, tada))
        p["front_elbow"], p["back_elbow"] = -1, -1
        p["front_grip"] = p["back_grip"] = "open" if tada > 0.5 else "round"
        p["lean"] = 10 * bow
        p["pivot"] = (0.0, 0.0)
        p["nod"] = 3 * bow
        p["eyes"] = "closed" if bow > 0.5 else "happy"
        if tada > 0.2:
            p["front"] = (lambda cv, a=tada: sparkles(cv, [(-120, -150), (130, -160), (-90, -280), (110, -300)], 12, a, rot=60 * t),)
        p["feet"] = ((-14 - 8 * bow, -2 * bow), (14.0, 0.0))
    # A trail of little stars behind him in the air.
    trail = []
    for start, x0, x1, turns in ((0.4, 0.0, 130.0, 1), (1.6, 130.0, 0.0, -1)):
        for k in range(1, 5):
            u = ramp(t - 0.03 * k, start, start + 0.8)
            if 0.05 < u < 0.95:
                e = smooth(u, 0.0, 1.0)
                trail.append((lerp(x0, x1, e), -130 - 165 * math.sin(math.pi * u), k))
    if trail:
        p["back"] = (lambda cv, tr=tuple(trail): [art.sparkle(cv, x, y, 9 - 1.6 * k, (255, 236, 160), None, 0.9 - 0.18 * k, rot=30 * k)
                                                for x, y, k in tr],)
    return p


# ---- Banana Slip
PEEL_AT = 96.0                            # where the peel lands, in front of him


def banana_body(t):
    """Where he is and what he does in Banana Slip (without the things round him)."""
    p = dict(eyes="open", mouth="smile")
    if t < 0.9:                                            # a wave to us
        wave_ = bump(t, 0.05, 0.2, 0.5, 0.15)
        p.update(front_hand=(lerp(REST_F[0], -76, wave_) + 6 * math.sin(2 * math.pi * 3 * t) * wave_, lerp(REST_F[1], -134, wave_)),
                 front_elbow=-1, front_grip="open" if wave_ > 0.4 else "round", eyes="happy" if wave_ > 0.4 else "open", mouth="grin")
    elif t < 1.95:                                         # strutting proudly, chin up, not looking
        u = ramp(t, 0.9, 1.95)
        period = 0.52
        w = 2 * math.pi * (t - 0.9) / period
        p.update(x=64 * u, feet=walk_feet(t - 0.9, period, 30.0, 12.0), y=-4 * abs(math.sin(w)), lean=-4.0, tilt=-8.0,
                 eyes="half", mouth="smirk", front_hand=(-40 + 10 * math.cos(w), -70), back_hand=(44 - 10 * math.cos(w), -72))
    elif t < 2.55:                                         # the slip
        u = smooth(t, 1.95, 2.55)
        p.update(x=64 + 18 * u, pivot=(0.0, -40.0), lean=-80 * math.sin(math.pi * 0.5 * u) * (1 - 0.35 * smooth(t, 2.35, 2.55)),
                 y=-60 * math.sin(math.pi * u), eyes="wide", mouth="o", brows=(1.0, 1.0),
                 front_hand=(-60.0, -150.0 + 20 * u), back_hand=(70.0, -140.0), front_elbow=-1, back_elbow=-1,
                 front_grip="open", back_grip="open", feet=((20.0 + 20 * u, -20 * u), (40.0, -14 * u)), toes=(-30 * u, -20 * u))
        if t > 2.4:
            land = smooth(t, 2.4, 2.55)
            p.update(legs_out=True, crouch=lerp(0, 34, land), feet=((46.0, -10.0), (62.0, -14.0)))
    else:
        p.update(x=82.0, legs_out=True, crouch=34.0, feet=((46.0, -6.0), (62.0, -8.0)), toes=(-20.0, -18.0), pivot=(0.0, -40.0))
        bump_ = bump(t, 2.55, 0.03, 0.0, 0.2)
        p["squash"] = 0.1 * bump_
        if t < 4.3:                                        # seeing stars
            p.update(eyes="spiral", mouth="wavy", tilt=8 * math.sin(2 * math.pi * 0.9 * (t - 2.55)),
                     front_hand=(-34.0, -34.0), back_hand=(40.0, -36.0), _spin=-6 * t)
        elif t < 5.3:                                      # the marotte laughs at him; he glares
            p.update(eyes="half", mouth="flat", frown=1.0, back_front=True, back_hand=(70.0, -84.0), back_grip="hold", back_elbow=-1,
                     front_hand=(-32.0, -34.0), look=(0.8, -0.3), tilt=4.0)
        elif t < 6.3:                                      # and he laughs too
            p.update(eyes="happy", mouth="open", back_front=True, back_hand=(70.0, -84.0), back_grip="hold", back_elbow=-1,
                     front_hand=(-6.0, -60.0), y=-3 * abs(math.sin(2 * math.pi * 5 * t)), tilt=-5.0)
        elif t < 7.05:                                     # a spring up onto his feet
            u = smooth(t, 6.3, 7.05)
            hop = math.sin(math.pi * smooth(t, 6.45, 7.0))
            crouch = 34 * (1 - smooth(t, 6.45, 6.8))
            p.update(legs_out=t < 6.6, crouch=crouch, y=-70 * hop, eyes="happy", mouth="grin", back_front=True,
                     back_hand=(74.0, -108.0), back_grip="hold", back_elbow=-1, front_hand=(-74.0, -128.0), front_elbow=-1,
                     feet=((-14.0, 0.0), (14.0, 0.0)) if t >= 6.6 else ((46.0, -6.0), (62.0, -8.0)))
            p["squash"] = 0.08 * bump(t, 6.98, 0.03, 0.0, 0.07)
        elif t < 8.7:                                      # a jig with the marotte, back to where he began
            u = ramp(t, 7.05, 8.7)
            w = 2 * math.pi * (t - 7.05) * 2.0
            hop = abs(math.sin(w / 2))
            kick_n, kick_f = max(0.0, math.sin(w / 2)), max(0.0, -math.sin(w / 2))
            p.update(x=lerp(82.0, 0.0, smooth(u, 0.0, 1.0)), y=-11 * hop, eyes="happy", mouth="open", back_front=True,
                     back_hand=(72.0, -100.0 - 8 * hop), back_grip="hold", back_elbow=-1, front_hand=(-20.0, -58.0), front_grip="round",
                     feet=((-14 + 16 * kick_n, -12 * kick_n), (14 + 16 * kick_f, -12 * kick_f)), toes=(-18 * kick_n, -18 * kick_f),
                     tilt=-6 * math.sin(w / 2), lean=3 * math.sin(w / 2))
        else:                                              # ta-da, and a bow
            tada = bump(t, 8.7, 0.2, 0.5, 0.3)
            bow = bump(t, 9.1, 0.25, 0.25, 0.3)
            p.update(x=0.0, back_front=True, back_hand=(lerp(72, 76, tada), lerp(-100, -118, tada)), back_grip="hold", back_elbow=-1,
                     front_hand=(lerp(-20, -74, tada), lerp(-58, -118, tada)), front_elbow=-1, front_grip="open" if tada > 0.5 else "round",
                     eyes="closed" if bow > 0.5 else "happy", mouth="grin", lean=10 * bow, nod=3 * bow, pivot=(0.0, 0.0))
            if t > 9.65:
                rest = smooth(t, 9.65, 9.95)
                p["back_hand"] = (lerp(76, REST_B[0], rest), lerp(-122, REST_B[1], rest))
                p["front_hand"] = (lerp(-74, REST_F[0], rest), lerp(-118, REST_F[1], rest))
                p["back_front"] = rest < 0.5
    return p


def banana_slip(t):
    """Banana Slip, about ten seconds: he waves to us, and a banana peel drops in front of him;
    he struts off, nose in the air, and steps on it. Up go his feet, down he sits, and he sees
    stars. His marotte pops up and laughs at him; he glares at it, then laughs too, springs up,
    and dances a jig with it back to where he began. Ta-da, and a bow."""
    p = banana_body(t)
    front, back = [], []
    # The peel: drops in, is stood on, shoots off, lies there, and fades away.
    if 0.45 <= t < 0.85:
        u = smooth(t, 0.45, 0.85)
        front.append(lambda cv, u=u: draw_peel(cv, PEEL_AT, lerp(-260, 0, u * u), rot=200 * (1 - u)))
    elif 0.85 <= t < 1.95:
        back.append(lambda cv: draw_peel(cv, PEEL_AT, 0.0))
        if t < 1.15:
            a = 1 - smooth(t, 0.85, 1.15)
            back.append(lambda cv, a=a: dust(cv, PEEL_AT, -20, 12 + 8 * (1 - a), alpha=a, seed=2))
    elif 1.95 <= t < 2.85:
        u = (t - 1.95) / 0.9
        x = lerp(PEEL_AT, 250, u)
        y = -170 * math.sin(math.pi * u) * (1 - u * 0.2)
        front.append(lambda cv, x=x, y=y, u=u: draw_peel(cv, x, y, rot=-560 * u))
    elif 2.85 <= t < 4.2:
        a = 1 - smooth(t, 3.6, 4.2)
        back.append(lambda cv, a=a: draw_peel(cv, 250, 0.0, rot=0.0, alpha=a))
    # The bump on landing.
    if 2.5 <= t < 3.0:
        a = 1 - smooth(t, 2.55, 3.0)
        front.append(lambda cv, a=a: (dust(cv, 40, -26, 20 + 12 * (1 - a), alpha=a, seed=3), dust(cv, 130, -22, 15 + 10 * (1 - a), alpha=a, seed=4)))
    # Stars round his head.
    if 2.6 <= t < 4.3:
        a = smooth(t, 2.6, 2.8) * (1 - smooth(t, 4.0, 4.3))
        hx, hy = 82 + HEAD[0], HEAD[1] + 34 * 0.85 - 70
        for k in range(3):
            ph = 2 * math.pi * (k / 3 + 0.9 * (t - 2.6))
            sx_, sy_ = hx + 74 * math.cos(ph), hy + 18 * math.sin(ph)
            item = (lambda cv, sx_=sx_, sy_=sy_, a=a, k=k: star(cv, sx_, sy_, 11 + 2 * (k % 2), a, rot=80 * t + 40 * k))
            (back if math.sin(ph) < 0 else front).append(item)
    # The marotte: pops up at 4.2 in his far hand, and is put away again at the end.
    if 4.2 <= t < 9.7:
        mar = dict(angle=16.0, talk=0.0, eyes="happy", tilt=0.0)
        if t < 5.3:
            mar["talk"] = abs(math.sin(2 * math.pi * 4 * t))
            mar["tilt"] = -16 + 8 * math.sin(2 * math.pi * 4 * t)
        elif t < 6.3:
            mar["talk"] = 0.6 * abs(math.sin(2 * math.pi * 5 * t))
            mar["tilt"] = 6 * math.sin(2 * math.pi * 3 * t)
        elif t < 8.7:
            mar["tilt"] = 12 * math.sin(2 * math.pi * 2 * (t - 7.05))
            mar["eyes"] = "happy"
        else:
            mar["tilt"] = 8.0
        p["marotte"] = mar
    for at, where in ((4.2, (130, -150)), (9.7, (76, -170))):
        age = t - at
        if 0 <= age < 0.35:
            a = 1 - smooth(age, 0.1, 0.35)
            x, y = where
            front.append(lambda cv, a=a, x=x, y=y, age=age: (dust(cv, x, y, 16 + 30 * smooth(age, 0, 0.15), alpha=a, seed=7),
                                                            art.sparkle(cv, x + 24, y - 26, 10 * a, (255, 248, 200), LINE, a)))
    # Laughing at him: little notes of laughter from the marotte.
    if 4.3 <= t < 5.3:
        for k in range(2):
            ph = (t * 1.6 + k * 0.5) % 1.0
            front.append(lambda cv, ph=ph, k=k: art.note(cv, 170 + 20 * k + 10 * ph, -230 - 60 * ph, 14, VIO, LINE, alpha=1 - ph ** 2))
    # Confetti for the ta-da.
    if t >= 8.75:
        front.append(lambda cv: confetti(cv, t, 8.75, 0.0, alpha=1 - smooth(t, 9.6, 9.95)))
    p["front"], p["back"] = tuple(front), tuple(back)
    return p


def carried(t):
    """Picked up: legs kicking, arms waving, bells ringing, a nervous grin."""
    w = 2 * math.pi * t / 0.2
    return dict(eyes="wide", mouth="grin", brows=(1.0, 1.0), back_front=True,
                front_hand=(-74.0, -128.0 + 10 * math.sin(w)), back_hand=(80.0, -128.0 - 10 * math.sin(w)), front_elbow=-1, back_elbow=-1,
                front_grip="open", back_grip="open", lean=3 * math.sin(w / 2),
                feet=((-12 + 6 * math.sin(w), -12 - 6 * max(0.0, math.sin(w))), (16 - 6 * math.sin(w), -12 - 6 * max(0.0, -math.sin(w)))),
                toes=(-16 * max(0.0, math.sin(w)), -16 * max(0.0, -math.sin(w))), cap_n=12 * math.sin(w), cap_f=-12 * math.sin(w))


def falling(t):
    """Dropping through the air: arms up, eyes wide, the points of his hood streaming up."""
    w = 2 * math.pi * t / 0.12
    return dict(eyes="wide", mouth="o", back_front=True, front_hand=(-72.0, -140.0 + 3 * math.sin(w)), back_hand=(78.0, -140.0 - 3 * math.sin(w)),
                front_elbow=-1, back_elbow=-1, front_grip="open", back_grip="open", feet=((-16.0, -8.0), (18.0, -4.0)),
                cap_n=40.0 + 6 * math.sin(w), cap_f=-40.0 - 6 * math.sin(w), cap_m=30.0, brows=(1.0, 1.0))


def prepare(poses, fps, loops):
    """Follow-through: the points of the hood and the collar swing after his movements, and
    the bells glint while they swing fast enough to ring."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    vl = art.motion(poses, "lean", fps, loops)
    vt = art.motion(poses, "tilt", fps, loops)
    for i, (p, a, b, c, d) in enumerate(zip(poses, vx, vy, vl, vt)):
        p["_vx"], p["_vy"], p["_vr"] = a, b, c + d
        p["_i"] = i

    def target(base, k_v, hz_cap=70.0):
        return lambda p, i: clamp(p.get(base, 0.0) + 0.05 * p["_vx"] + k_v * p["_vy"] - 0.18 * p["_vr"] - 0.5 * p.get("tilt", 0.0),
                                  -hz_cap, hz_cap)
    springs = {
        "cap_n": (target("cap_n", 0.06), 2.4, 0.22),
        "cap_m": (target("cap_m", 0.05), 2.0, 0.22),
        "cap_f": (target("cap_f", -0.06), 2.8, 0.22),
        "collar": (lambda p, i: clamp(p.get("collar", 0.0) - 0.04 * p["_vr"] + 0.02 * p["_vx"], -12.0, 12.0), 3.0, 0.3),
    }
    out = art.follow(poses, fps, loops, springs)
    speeds = [abs(a) + abs(b) + abs(c) for a, b, c in zip(art.motion(out, "cap_n", fps, loops), art.motion(out, "cap_m", fps, loops),
                                                          art.motion(out, "cap_f", fps, loops))]
    for p, s in zip(out, speeds):
        p["_jingle"] = clamp((s - 170.0) / 260.0)
    return out


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Jingle Jig", dance, 1.0, 20, 1.0),
    "dance_juggling_act": ("Juggling Act", juggling, 4.0, 20, 0.65),
    "dance_cartwheels": ("Cartwheels", cartwheels, 4.0, 20, 0.62),
    "dance_banana_slip": ("Banana Slip", banana_slip, 10.0, 12, 0.58),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
}

SHOWCASE = [
    # The picture in the README (docs/jester.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.12, None),
    ("Jingle Jig (every dance move)", "dance", 0.25, (240, 190, 70)),
    ("Juggling Act", "dance_juggling_act", 0.65, (130, 90, 220)),
    ("Cartwheels", "dance_cartwheels", 0.66, (230, 70, 90)),
    ("Banana Slip", "dance_banana_slip", 2.25, (250, 210, 90)),
    ("Puppet show", "sit", 2.6, None),
    ("Napping", "sleep", 2.0, None),
]


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "jester.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    art.build_pack(PACK, "Jester", CLIPS, render, VIEW, DENSITY, {}, 200, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
