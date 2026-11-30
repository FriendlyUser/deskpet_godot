#!/usr/bin/env python3
"""Draws Jester, the court jester, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/jester.png, the picture in the README
    python3 make_frames.py --still out.png idle:0 walk:0.1    # moments of clips, side by side

Jester is a cheeky chibi court jester. His look follows an AI-generated reference picture supplied by the
project's author: a large head in a snug hood, red on his right and sunflower yellow on his
left, with three fat floppy points (a tall purple one curling over on top, a red one and a
yellow one out to the sides), each ending in a golden bell; a purple band with gold studs round
his face, tufts of brown hair, big green eyes, confident brows, a smirk, pink cheeks and a small
purple diamond painted under one eye; a white ruff of petals with a gold bead on every tip; a
tunic of red and yellow diamonds with a jagged hem and a purple belt; one yellow sleeve and one
red; purple gloves; one purple leg and one yellow; purple shoes with gold soles and curled toes
that end in a bell; and his marotte, a stick topped with a striped ball. Every frame is drawn
from shapes by this script, with the drawing tools in tools/chibi_art.py: no pixels of the
reference picture are used, and the picture is not in the repository.

Each clip is a function of time that returns a pose; render() draws a pose. The points of his
hood, his ruff and the hem of his tunic follow his movements on springs, and the bells give off
a glint when they swing hard enough to ring.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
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
import chibi_art as art                                         # noqa: E402
from chibi_art import bump, clamp, lerp, mix, oval, ramp, rnd, smooth, spline, turn  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (58, 24, 44)                       # the outline: a deep wine-brown
LW = 3.4                                  # how bold the outline round a part is, in units
SKIN, SKIN_SHADE, SKIN_LINE = (255, 228, 208), (244, 186, 168), (150, 70, 66)
BLUSH = (255, 124, 136)
HAIR, HAIR_SHADE, HAIR_LIGHT = (150, 84, 54), (104, 52, 40), (206, 138, 92)
RED, RED_SHADE, RED_LIGHT = (232, 54, 68), (176, 26, 66), (255, 140, 130)
YEL, YEL_SHADE, YEL_LIGHT = (255, 208, 64), (236, 148, 40), (255, 244, 176)
VIO, VIO_SHADE, VIO_LIGHT = (132, 80, 208), (88, 46, 152), (190, 154, 250)
GOLD, GOLD_SHADE, GOLD_LIGHT = (250, 190, 58), (196, 120, 30), (255, 246, 190)
TEAL = (40, 184, 176)
IRIS, IRIS_DARK, IRIS_LIGHT, IRIS_RIM = (58, 190, 112), (14, 96, 66), (170, 246, 170), (10, 62, 52)
LASH = (52, 24, 36)
BROW = (112, 54, 38)
MOUTH = (126, 46, 54)
WOOD, WOOD_LIGHT = (170, 112, 124), (222, 172, 168)
WHITE, WHITE_SHADE = (255, 253, 248), (212, 206, 234)
BALL_COLOURS = ((150, 96, 232), (64, 176, 240), (124, 210, 84))   # violet, sky blue, apple green
PEEL, PEEL_SHADE, PEEL_TIP, PEEL_IN = (255, 222, 88), (224, 164, 48), (104, 70, 40), (255, 248, 212)
STAR, STAR_LINE = (255, 226, 96), (190, 120, 40)
DUST, DUST_LINE, DUST_SHADE = (240, 232, 224), (150, 124, 120), (214, 200, 196)
CONFETTI = (RED, YEL, VIO, TEAL, (124, 210, 84))

# ---------------------------------------------------------------- the figure (units; feet at 0, 0)
HIP_Y = -62.0
HIPS = (-16.0, 16.0)                      # his near hip (on our left) and his far one
THIGH, SHIN = 25.0, 24.0
ANKLE = 15.0                              # how far the ankle is above the sole
SHOULDER_N, SHOULDER_F = (-33.0, -127.0), (33.0, -127.0)
UPPER, FORE = 28.0, 25.0
NECK = (0.0, -146.0)
HEAD = (0.0, -226.0)                      # the middle of his hood
RUFF = (0.0, -139.0)
REST_F = (-47.0, -93.0)                   # his near hand, holding the marotte in front of him
REST_B = (42.0, -89.0)                    # his far hand, on his hip
HIP_F = (-42.0, -89.0)                    # his near hand on his other hip, when it is free
MAR_REST = 29.0                           # how the marotte leans in his hand, degrees
SEAT_DROP = 40.0                          # how far he comes down to sit on the floor

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0, crouch=0.0, flip=False, sx=1.0,
    pivot=(0.0, 0.0),                     # what the body leans and squashes about
    tilt=0.0, nod=0.0,                    # the head turned (degrees) and moved down
    face=(0.0, 0.0),                      # his features moved a little, as if his head turned
    eyes="open", look=(0.0, 0.0), lid=0.0, brows=(0.0, 0.0), frown=0.0, mouth="smirk",
    front_hand=None, back_hand=None,      # where his wrists are (None: at rest)
    front_grip="hold", back_grip="fist",
    front_elbow=None, back_elbow=None,    # which way an elbow bends, -1 to 1 (None: outwards)
    feet=((-21.0, 0.0), (21.0, 0.0)), toes=(0.0, 0.0),
    foot_turn=(-1.0, 1.0),                # which way each shoe points: -1 left, 1 right
    knees=(1.0, -1.0),                    # which way each knee bends: 1 left, -1 right
    seated=False,                         # seated cross-legged
    cap_n=0.0, cap_m=0.0, cap_f=0.0,      # the points of the hood swinging (springs), degrees
    collar=0.0,                           # the ruff swinging (spring), degrees
    skirt=0.0, flare=0.0,                 # the hem of the tunic swung sideways, and lifted
    flop=0.0,                             # the top point flopped over his eyes (asleep), 0 to 1
    marotte=dict(hand="front", angle=MAR_REST),   # the marotte in a hand: hand, angle, spin, talk
    tucked=False,                         # the marotte hung on his belt instead
    ball=None,                            # (colour, dx, dy): a ball resting on his near hand
    ball_b=None,                          # (colour, dx, dy): one on his far hand
    props=(),                             # draw(cv): things drawn with him, in his own units
    front=(), back=(),                    # things in front of and behind him, in the scene
    ring=True,                            # the bells glint when they swing hard enough to ring
    gone=False,
)

VIEW = (-430.0, -600.0, 860.0, 620.0)     # left, top, width, height of the scene, in units
DENSITY = 0.86
HEIGHT = 208                              # "height" in character.json: how tall the app draws idle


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


def rim2(cv, m, parts, depth=2.4, alpha=0.8, inset=2.4):
    """A band of light inside the lit edge, in each part's own light colour."""
    lx, ly = cv.light
    inner = m.moved(-lx * cv.units(inset), -ly * cv.units(inset))
    band = (m & inner) - m.moved(-lx * cv.units(inset + depth), -ly * cv.units(inset + depth))
    for part, colour in parts:
        cv.paint(band & part, colour, alpha)


def part(cv, shape, colour, shade=None, light=None, depth=6.0, soft=0.0, width=LW, rim=2.2):
    """One part of him: the flat colour, a shadow away from the light, a band of light on the
    lit edge, and the outline last, so that the shading never thins it. Returns its mask."""
    m = cv.fill(shape, colour)
    if shade is not None:
        cv.shade(m, shade, depth=depth, soft=soft)
    if light is not None:
        cv.rim(m, light, depth=rim, alpha=0.8, inset=width / 2 + 0.5)
    if width > 0:
        cv.stroke(shape, LINE, width, closed=True)
    return m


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


def bend2(a, length_a, length_b, target, outward):
    """Two-bone reach, as art.bend(), but `outward` may be anything from -1 to 1, so an elbow
    can swing from one side to the other without a jump (in between, the limb is seen end on
    and looks shorter)."""
    ax, ay = a
    tx, ty = target
    dx, dy = tx - ax, ty - ay
    d = math.hypot(dx, dy)
    reach = (length_a + length_b) * 0.999
    if d > reach:
        tx, ty = ax + dx * reach / d, ay + dy * reach / d
        dx, dy, d = tx - ax, ty - ay, reach
    d = max(d, abs(length_a - length_b) + 1e-3)
    along = (length_a ** 2 - length_b ** 2 + d * d) / (2 * d)
    up = math.sqrt(max(length_a ** 2 - along ** 2, 0.0))
    ux, uy = dx / d, dy / d
    return (ax + ux * along - outward * uy * up, ay + uy * along + outward * ux * up), (tx, ty)


def keys(t, frames):
    """The value at time t of something told where to be at certain times: `frames` is a list
    of (time, value), a value being a number or a pair; it eases from each to the next."""
    if t <= frames[0][0]:
        return frames[0][1]
    for (t0, v0), (t1, v1) in zip(frames, frames[1:]):
        if t < t1:
            u = smooth(t, t0, t1)
            if isinstance(v0, tuple):
                return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
            return lerp(v0, v1, u)
    return frames[-1][1]


# ---------------------------------------------------------------- bells, balls and the marotte
def draw_bell(cv, x, y, r, tilt=0.0, glint=0.0, seed=0):
    """A round golden jingle bell hanging from (x, y - r)."""
    cv.push(rotate=tilt, about=(x, y - r))
    cv.stroke(oval(x, y - r * 1.02, r * 0.28, r * 0.28, n=12), LINE, max(1.4, r * 0.24), closed=True)
    shape = oval(x, y, r, r * 0.95, n=30)
    m = cv.fill(shape, GOLD)
    cv.shade(m, GOLD_SHADE, depth=r * 0.5)
    cv.within(m, oval(x + r * 0.30, y - r * 0.40, r * 0.36, r * 0.22, 32), GOLD_LIGHT)
    cv.stroke([(x - r * 0.66, y + r * 0.28), (x + r * 0.66, y + r * 0.28)], LINE, r * 0.17)
    cv.paint(cv.mask(oval(x, y + r * 0.58, r * 0.18, r * 0.16, n=10)), LINE)
    cv.stroke(shape, LINE, max(1.8, r * 0.30), closed=True)
    cv.pop()
    if glint > 0.05:
        for k in range(2):
            a = math.radians(360 * rnd(seed, k) + 120 * k)
            d = r * (1.7 + 0.5 * rnd(seed, k + 3))
            art.sparkle(cv, x + d * math.cos(a), y + d * math.sin(a), r * (0.6 + 0.35 * rnd(seed, k + 5)) * glint,
                        (255, 250, 214), LINE, min(1.0, glint * 1.4), rot=40 * rnd(seed, k + 7))


def draw_bead(cv, x, y, r):
    """A gold bead (on the tips of his ruff)."""
    shape = oval(x, y, r, r, n=20)
    m = cv.fill(shape, GOLD)
    cv.shade(m, GOLD_SHADE, depth=r * 0.5)
    cv.within(m, oval(x + r * 0.28, y - r * 0.34, r * 0.34, r * 0.24, 30), GOLD_LIGHT)
    cv.stroke(shape, LINE, max(1.6, r * 0.42), closed=True)


def draw_ball(cv, x, y, colour, r=12.5, spin=0.0):
    """A juggling ball: two colours, with a seam and a shine."""
    shape = oval(x, y, r, r, n=30)
    m = cv.fill(shape, colour)
    a = math.radians(spin)
    seam = [(x + r * 1.2 * math.cos(a + 0.6), y + r * 1.2 * math.sin(a + 0.6)),
            (x + r * 0.15 * math.cos(a + 2.2), y + r * 0.15 * math.sin(a + 2.2)),
            (x + r * 1.2 * math.cos(a + 3.6), y + r * 1.2 * math.sin(a + 3.6))]
    band = art.ribbon(spline(seam, closed=False, n=6), r * 0.55, r * 0.55)
    cv.within(m, band, mix(colour, (255, 255, 255), 0.6))
    cv.shade(m, mix(colour, (30, 10, 60), 0.38), depth=r * 0.42)
    cv.within(m, oval(x + r * 0.32, y - r * 0.40, r * 0.30, r * 0.20, 30), (255, 255, 255), alpha=0.9)
    cv.stroke(shape, LINE, 2.8, closed=True)


MAR_UP, MAR_DOWN, MAR_R = 29.0, 34.0, 14.0     # the stick above and below the hand; the ball


def draw_marotte(cv, x, y, angle=0.0, spin=0.0, talk=0.0):
    """His marotte, held at (x, y) and leaning `angle` degrees: a turned stick with a gold cap
    on its foot, and on top a ball in red, yellow and teal gores with a gold band round its
    middle and a gold knob. `spin` turns the ball on its stick; `talk` draws the little lines
    of something chattering away."""
    cv.push(rotate=angle, about=(x, y))
    stick = [(x, y + MAR_DOWN), (x, y - MAR_UP)]
    cv.stroke(stick, LINE, 10.0)
    cv.stroke(stick, WOOD, 5.0)
    cv.stroke([(x + 1.0, y + MAR_DOWN - 2), (x + 1.0, y - MAR_UP)], WOOD_LIGHT, 1.5, alpha=0.9)
    foot = oval(x, y + MAR_DOWN + 2.5, 5.0, 4.4, n=16)
    part(cv, foot, GOLD, GOLD_SHADE, depth=2.2, width=2.2)
    cx, cy, r = x, y - MAR_UP - MAR_R + 1, MAR_R
    collar = [(x - 5.5, y - MAR_UP + 4), (x + 5.5, y - MAR_UP + 4), (x + 4.2, y - MAR_UP - 2), (x - 4.2, y - MAR_UP - 2)]
    part(cv, collar, GOLD, GOLD_SHADE, depth=2.0, width=2.2)
    knob = oval(cx, cy - r - 1.5, 3.6, 3.4, n=14)
    part(cv, knob, GOLD, GOLD_SHADE, depth=1.6, width=2.0)
    # The ball. Its gores run from pole to pole; the upper half is a colour on from the lower.
    shape = oval(cx, cy, r, r, n=36)
    m = cv.fill(shape, TEAL)
    colours = (RED, YEL, TEAL)
    for half, sign in ((0, -1.0), (1, 1.0)):
        for k in range(6):
            a0 = math.radians((spin + 60.0 * k) % 360.0 - 180.0)
            a1 = a0 + math.radians(60.0)
            lo, hi = max(a0, -math.pi / 2), min(a1, math.pi / 2)
            if hi <= lo:
                continue
            gore = []
            for i in range(9):
                v = i / 8
                gore.append((cx + r * math.sin(lo) * math.sqrt(1 - v * v), cy + sign * r * v))
            for i in range(8, -1, -1):
                v = i / 8
                gore.append((cx + r * math.sin(hi) * math.sqrt(1 - v * v), cy + sign * r * v))
            cv.within(m, gore, colours[(k + half) % 3])
    cv.shade(m, (70, 20, 70), depth=r * 0.45, alpha=0.32)
    band = [(cx - r - 1, cy - 2.0), (cx, cy - 0.6), (cx + r + 1, cy - 2.0), (cx + r + 1, cy + 1.6), (cx, cy + 3.0), (cx - r - 1, cy + 1.6)]
    cv.within(m, band, LINE)
    cv.within(m, [(cx - r - 1, cy - 1.0), (cx, cy + 0.4), (cx + r + 1, cy - 1.0), (cx + r + 1, cy + 0.6), (cx, cy + 2.0), (cx - r - 1, cy + 0.6)], GOLD)
    cv.within(m, oval(cx + r * 0.34, cy - r * 0.46, r * 0.30, r * 0.19, 32), (255, 255, 255), alpha=0.9)
    cv.stroke(shape, LINE, 2.8, closed=True)
    if talk > 0.05:
        for k, a in enumerate((-18.0, 22.0, 62.0)):
            d0, d1 = r + 5.0, r + 5.0 + (6.0 + 3.0 * (k % 2)) * talk
            sa, ca = math.sin(math.radians(a)), math.cos(math.radians(a))
            cv.stroke([(cx + d0 * sa, cy - d0 * ca), (cx + d1 * sa, cy - d1 * ca)], LINE, 4.6)
            cv.stroke([(cx + d0 * sa, cy - d0 * ca), (cx + d1 * sa, cy - d1 * ca)], (255, 246, 190), 2.2)
    cv.pop()


def draw_peel(cv, x, y, rot=0.0, alpha=1.0):
    """A banana peel lying open on the floor at (x, y): three flaps splayed out, cream inside,
    and the stalk end standing up in the middle."""
    cv.push(rotate=rot, about=(x, y - 10))
    for ang, length, lift in ((-70, 40, 0.34), (68, 40, 0.34), (8, 22, -0.5)):
        a = math.radians(ang)
        tip = (x + length * math.sin(a), y - 4 - length * math.cos(a) * lift)
        mid = (x + length * 0.5 * math.sin(a), y - 15 - length * 0.4 * math.cos(a) * lift)
        path = spline([(x, y - 14), mid, tip], closed=False, n=6)
        m = cv.mask(art.ribbon(path, 19, 8, taper=0.0, taper_end=0.25))
        cv.paint(m.grown(cv.units(2.8)), LINE, alpha)
        cv.paint(m, PEEL, alpha)
        cv.shade(m, PEEL_SHADE, depth=4.5, alpha=alpha)
        cv.paint(cv.mask(art.ribbon(path[2:-1], 8, 2.5, taper=0.2, taper_end=0.3)) & m, PEEL_IN, alpha)
        cv.paint(cv.mask(oval(tip[0], tip[1], 3.4, 2.8, n=10)), PEEL_TIP, alpha)
    stalk = [(x - 8, y - 9), (x - 5, y - 24), (x - 2, y - 31), (x + 4, y - 31), (x + 6, y - 23), (x + 8, y - 9)]
    m = cv.mask(stalk)
    cv.paint(m.grown(cv.units(2.8)), LINE, alpha)
    cv.paint(m, PEEL, alpha)
    cv.shade(m, PEEL_SHADE, depth=3.5, alpha=alpha)
    cv.paint(cv.mask([(x - 2.6, y - 28), (x + 4.4, y - 28), (x + 4, y - 31), (x - 2, y - 31)]), PEEL_TIP, alpha)
    cv.pop()


def star(cv, x, y, r, alpha=1.0, rot=0.0):
    """A five-pointed yellow star (seeing stars)."""
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(rot + 36 * i - 90)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    m = cv.mask(pts)
    cv.paint(m.grown(cv.units(2.0)), STAR_LINE, alpha)
    cv.paint(m, STAR, alpha)
    cv.paint(cv.mask(oval(x - r * 0.18, y - r * 0.2, r * 0.18, r * 0.12, -30)) & m, (255, 255, 230), alpha)


def dust(cv, x, y, r, alpha=1.0, seed=0):
    art.puff(cv, x, y, r, DUST, DUST_LINE, alpha=alpha, seed=seed, shade=DUST_SHADE)


def confetti(cv, t, start, cx, alpha=1.0, count=18, spread=240.0, top=-380.0):
    """Paper confetti fluttering down from a burst at `start`."""
    age = t - start
    if age < 0:
        return
    for i in range(count):
        fall = age * (60 + 50 * rnd(i, 2))
        x = cx + (rnd(i, 1) - 0.5) * spread * smooth(age, 0.0, 0.4) + 14 * math.sin(3 * age + 6 * rnd(i, 4))
        y = top + 120 * rnd(i, 3) + fall - 80 * math.exp(-age * 5) * rnd(i, 5)
        w, h = 7.0, 3.8 + 3.0 * abs(math.sin(5 * age + 7 * rnd(i, 6)))
        a = 360 * rnd(i, 7) + 300 * age
        pts = [turn(x + dx, y + dy, a, (x, y)) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        cv.paint(cv.mask(pts), CONFETTI[i % len(CONFETTI)], alpha)


def sparkles(cv, pts, size, alpha, rot=0.0):
    for k, (x, y) in enumerate(pts):
        art.sparkle(cv, x, y, size * (0.7 + 0.3 * (k % 2)), (255, 248, 200), LINE, alpha, rot=rot + 20 * k)


# ---------------------------------------------------------------- his legs
def draw_shoe(cv, fx, fy, toe=0.0, turn_=1.0, near=True):
    """A purple shoe with a gold sole, a cuff in two points at the ankle, and a long toe that
    curls up and back into a little bell. (fx, fy) is the floor under his ankle. `turn_` is
    which way it points: 1 to the right, -1 to the left, and in between it is turning (at 0 it
    is seen from the front). `toe` tips it about the heel (negative lifts the toe)."""
    s = clamp(turn_, -1.0, 1.0)
    face = 1.0 if s >= 0 else -1.0
    heel = (fx - 8 * s, fy)
    cv.push(rotate=toe * face, about=heel)
    colour = VIO if near else mix(VIO, VIO_SHADE, 0.22)

    def P(x, y):
        return (fx + s * x + (1 - abs(s)) * clamp(x, -9.0, 9.0), fy + y)
    # The toe's curl, behind the shoe.
    curl = spline([P(24, -5), P(34, -5.5), P(41, -11), P(41, -19), P(36, -23), P(32, -20)], closed=False, n=6)
    cv.paint(cv.mask(art.ribbon(curl, 9.5 + 2 * 2.6, 3.4 + 2 * 2.6)), LINE)
    cm = cv.mask(art.ribbon(curl, 9.5, 3.4))
    cv.paint(cm, colour)
    cv.shade(cm, VIO_SHADE, depth=2.6)
    body = spline([P(-10, 0), P(-11.5, -9), P(-12.5, -21)], closed=False, n=5) + [P(-1, -14.5)] + \
        spline([P(11, -20.5), P(12.5, -11), P(22, -8.5), P(31, -7), P(35, -3.5), P(29, 0.5), P(8, 1), P(-10, 0)], closed=False, n=5)
    m = cv.fill(body, colour)
    cv.shade(m, VIO_SHADE, depth=4.5)
    cv.within(m, oval(*P(9, -9), 7.0 * max(abs(s), 0.4), 2.2, -8 * face), VIO_LIGHT, alpha=0.85)
    sole = [P(-14, -3.4), P(8, -2.6), P(38, -3.6), P(38, 4), P(-14, 4)]
    cv.within(m, sole, GOLD)
    cv.within(m, art.ribbon([P(-14, -3.4), P(8, -2.6), P(38, -3.6)], 1.3, 1.3), LINE, alpha=0.85)
    cv.stroke(body, LINE, LW - 0.4, closed=True)
    bx, by = P(32, -18)
    cv.pop()
    return turn(bx, by, toe * face, heel)


def draw_leg(cv, hip, foot, near, colour, shade, light, toe=0.0, turn_=1.0, knee=-1.0):
    knee_at, ankle = bend2(hip, THIGH, SHIN, (foot[0], foot[1] - ANKLE), knee)
    art.limb(cv, [hip, knee_at, ankle], 20.0 if near else 19.0, colour, LINE, 3.0, 16.0, shade=shade, light=light)
    bell = draw_shoe(cv, ankle[0], ankle[1] + ANKLE, toe, turn_, near)
    draw_bell(cv, bell[0], bell[1] + 1.5, 4.6)


def draw_crossed_legs(cv, p):
    """Sitting cross-legged: knees out, shins crossed in front of him. His far foot is tucked
    under his near knee, with its toe peeping out; his near foot rests in front."""
    hy = HIP_Y + p["crouch"]
    bell = draw_shoe(cv, -24.0, 0.0, 5.0, -1.0, near=False)
    draw_bell(cv, bell[0], bell[1] + 1.5, 4.6)
    for hip, knee, ankle, width, colour, shade, light in (
            ((14.0, hy), (50.0, -27.0), (-20.0, -11.0), 18.0, YEL, YEL_SHADE, YEL_LIGHT),
            ((-14.0, hy), (-50.0, -25.0), (22.0, -9.0), 19.0, VIO, VIO_SHADE, VIO_LIGHT)):
        art.limb(cv, [hip, knee], width, colour, LINE, 3.0, width, shade=shade, light=light)
        art.limb(cv, [knee, ankle], width, colour, LINE, 3.0, 15.5, shade=shade, light=light)
    bell = draw_shoe(cv, 24.0, 4.0, -6.0, 1.0, near=True)
    draw_bell(cv, bell[0], bell[1] + 1.5, 4.6)


# ---------------------------------------------------------------- his arms
def arm_geo(p, side):
    """An arm of pose p: (shoulder, elbow, wrist, middle of the hand, the forearm's angle), in
    the units of his upper body. Left alone, the elbow bends outwards: below the shoulder when
    the hand is up, and beside him when it is down."""
    sh = SHOULDER_N if side == "front" else SHOULDER_F
    target = p[side + "_hand"] or (REST_F if side == "front" else REST_B)
    o = p[side + "_elbow"]
    if o is None:
        o = clamp((target[1] - sh[1]) / 18.0, -1.0, 1.0) * (1.0 if side == "front" else -1.0)
    elbow, wrist = bend2(sh, UPPER, FORE, target, o)
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(ux, uy) or 1.0
    ux, uy = ux / d, uy / d
    return sh, elbow, wrist, (wrist[0] + ux * 7.0, wrist[1] + uy * 7.0), math.degrees(math.atan2(uy, ux))


def hand_at(p, side):
    """Where the middle of a hand is for pose p, in his own units (the hands come down with
    him when he crouches or sits)."""
    q = {**BASE, **p}
    hand = arm_geo(q, side)[3]
    return (hand[0], hand[1] + q["crouch"])


def to_scene(p, point):
    """Where a point of his (in his own units) is in the scene, for a pose that is not squashed."""
    q = {**BASE, **p}
    x, y = turn(point[0], point[1], q["lean"], q["pivot"])
    return (x + q["x"], y + q["y"])


ARM_COLOURS = {"front": (YEL, YEL_SHADE, YEL_LIGHT), "back": (RED, RED_SHADE, RED_LIGHT)}


def draw_arm(cv, p, side):
    """A sleeve (his near one yellow, his far one red) with a gold cuff, and a purple glove."""
    colour, shade, light = ARM_COLOURS[side]
    sh, elbow, wrist, hand, angle = arm_geo(p, side)
    art.limb(cv, [sh, elbow, wrist], 19.0, colour, LINE, 3.0, 15.5, shade=shade, light=light)
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    art.hand(cv, hand[0], hand[1], 9.2, VIO, LINE, VIO_SHADE, kind=p[side + "_grip"], angle=angle, line_width=2.6)
    cv.paint(cv.mask(oval(hand[0] + 2.4, hand[1] - 3.0, 3.0, 1.9, 30, n=12)), VIO_LIGHT, 0.9)
    # The cuff: a gold band round the wrist.
    a = (wrist[0] - ux * 3.2, wrist[1] - uy * 3.2)
    b = (wrist[0] + ux * 1.6, wrist[1] + uy * 1.6)
    h = 9.4
    cuff = [(a[0] - uy * h, a[1] + ux * h), (b[0] - uy * h, b[1] + ux * h), (b[0] + uy * h, b[1] - ux * h), (a[0] + uy * h, a[1] - ux * h)]
    part(cv, cuff, GOLD, GOLD_SHADE, GOLD_LIGHT, depth=2.4, width=2.4, rim=1.2)


def draw_forearm(cv, p, side):
    """The end of an arm again, over his ruff and his head. His arms come out from under his
    ruff, whose petals lie over his shoulders and elbows, but a hand held up is in front of
    him: so the arm is drawn once before the ruff and the head, and once more after them from
    the middle of the forearm on. A hand that is down by his waist has the tips of the petals
    hanging over its forearm, so there only the cuff and the glove are drawn again (over the
    stick of the marotte it holds)."""
    _, elbow, wrist, _, _ = arm_geo(p, side)
    tx, ty = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(tx, ty) or 1.0
    tx, ty = tx / d, ty / d
    start = lerp(0.5, 0.86, smooth(wrist[1], -116.0, -100.0))
    mx, my = lerp(elbow[0], wrist[0], start), lerp(elbow[1], wrist[1], start)
    zone = [(mx - ty * 40, my + tx * 40), (mx - ty * 40 + tx * 70, my + tx * 40 + ty * 70),
            (mx + ty * 40 + tx * 70, my - tx * 40 + ty * 70), (mx + ty * 40, my - tx * 40)]
    cv.clip = cv.mask(zone)
    draw_arm(cv, p, side)
    cv.clip = None


# ---------------------------------------------------------------- his body
def hem_points(p):
    """The jagged hem of his tunic, from our left to our right: five points and the notches
    between them. It swings sideways (`skirt`) and lifts and opens when he drops (`flare`)."""
    sk, fl = p["skirt"], p["flare"]
    tips = [(-46.0, -52.0), (-22.0, -49.0), (0.0, -47.5), (22.0, -49.0), (46.0, -52.0)]
    notches = [(-33.0, -63.0), (-11.0, -62.0), (11.0, -62.0), (33.0, -63.0)]
    out = []
    for i in range(5):
        x, y = tips[i]
        out.append((x * (1 + 0.14 * fl) + sk, y - 8 * fl - 4 * fl * abs(x) / 44))
        if i < 4:
            x, y = notches[i]
            out.append((x * (1 + 0.10 * fl) + sk * 0.75, y - 6 * fl))
    return out


def draw_body(cv, p):
    """The tunic: red and yellow diamonds, a jagged hem and a purple belt with a gold buckle."""
    left = spline([(-24.0, -136.0), (-31.0, -124.0), (-32.0, -104.0), (-33.0, -84.0)], closed=False, n=6)
    right = spline([(33.0, -84.0), (32.0, -104.0), (31.0, -124.0), (24.0, -136.0)], closed=False, n=6)
    shape = left + hem_points(p) + right
    m = cv.fill(shape, YEL)
    # The diamonds: the hem's points are the bottoms of a row of yellow ones.
    reds = []
    for row in range(4):
        cy = -47.5 - 28.0 * row
        for col in range(-3, 3):
            cx = 11.0 + 22.0 * col + p["skirt"] * (0.6 if row == 0 else 0.3 if row == 1 else 0.0)
            reds.append([(cx, cy - 14.0), (cx + 11.0, cy), (cx, cy + 14.0), (cx - 11.0, cy)])
    rm = many(cv, reds) & m
    cv.paint(rm, RED)
    ym = m - rm
    shade2(cv, m, [(rm, RED_SHADE), (ym, YEL_SHADE)], depth=8, soft=1.0)
    rim2(cv, m, [(rm, RED_LIGHT), (ym, YEL_LIGHT)], depth=2.0, alpha=0.75)
    # The shadow his ruff casts, and the one under his belt.
    cv.soft(m, oval(0, -122, 44, 16), mix(RED_SHADE, LINE, 0.35), blur=4, alpha=0.5)
    belt = spline([(-36.0, -85.5), (0.0, -82.0), (36.0, -85.5)], closed=False, n=8)
    cv.within(m, art.ribbon([(x, y + 7.0) for x, y in belt], 6.0, 6.0), mix(RED_SHADE, LINE, 0.4), alpha=0.45)
    # The belt, and its buckle.
    cv.within(m, art.ribbon(belt, 13.4, 13.4), LINE)
    bm = cv.mask(art.ribbon(belt, 9.0, 9.0)) & m
    cv.paint(bm, VIO)
    cv.shade(bm, VIO_SHADE, depth=3.2)
    cv.within(bm, art.ribbon([(x, y - 2.6) for x, y in belt], 1.6, 1.6), VIO_LIGHT, alpha=0.85)
    cv.stroke(shape, LINE, LW, closed=True)
    buckle = [(-4.0, -90.0), (10.0, -90.0), (10.0, -75.0), (-4.0, -75.0)]
    g = part(cv, buckle, GOLD, GOLD_SHADE, GOLD_LIGHT, depth=2.6, width=2.4, rim=1.2)
    hole = [(0.0, -86.0), (6.0, -86.0), (6.0, -79.0), (0.0, -79.0)]
    cv.within(g, hole, VIO_SHADE)
    cv.stroke(hole, LINE, 1.6, closed=True)


RUFF_PETALS = (188.0, 158.0, 127.0, 99.0, 72.0, 45.0, 18.0, -8.0)   # clockwise from our right


def draw_ruff(cv, p):
    """His ruff: white petals lying over his shoulders (seen a little from above, so the ring
    of them is an ellipse), each with a gold bead on its tip."""
    cx, cy = RUFF
    sw = p["collar"]

    def at(r, deg):
        a = math.radians(deg)
        return (cx + 60.0 * r * math.cos(a), cy + 35.0 * r * math.sin(a) + 3.0 * r)
    cv.fill(oval(cx, cy - 3, 24, 9, n=30), WHITE_SHADE, line=LINE, width=2.6)
    for k, deg in sorted(enumerate(RUFF_PETALS), key=lambda item: -abs(item[1] - 90.0)):
        tip_deg = deg + sw * (0.7 + 0.3 * math.sin(1.7 * k))
        root, tip = at(0.16, deg), at(1.0, tip_deg)
        ax, ay = tip[0] - root[0], tip[1] - root[1]
        length = math.hypot(ax, ay)
        nx, ny = -ay / length, ax / length
        half = lerp(9.0, 12.5, max(0.0, math.sin(math.radians(deg))))   # the ones in front are seen full on

        def on(along, across):
            return (root[0] + ax * along + nx * half * across, root[1] + ay * along + ny * half * across)
        shape = spline([on(0.0, -0.5), on(0.30, -0.92), on(0.62, -0.95), on(0.86, -0.55), tip], closed=False, n=6) + \
            spline([tip, on(0.86, 0.55), on(0.62, 0.95), on(0.30, 0.92), on(0.0, 0.5)], closed=False, n=6)[1:]
        m = cv.fill(shape, WHITE)
        cv.shade(m, WHITE_SHADE, depth=4.5, soft=0.6)
        cv.brush(spline([on(0.05, 0.0), on(0.45, 0.06), on(0.8, 0.0)], closed=False, n=5), WHITE_SHADE, 2.4, 0.6, taper=0.1, alpha=0.95)
        cv.stroke(shape, LINE, 2.8, closed=True)
        bead = on(1.0 + 3.0 / length, 0.0)
        draw_bead(cv, bead[0], bead[1] + 1.0, 4.6)


# ---------------------------------------------------------------- the head
POINTS = {
    # name: its root (from the middle of the hood), the direction of each length (degrees: 0 up,
    # 90 to our right), the lengths, its width at the root, how its bell hangs (from its tip)
    "near": ((-42.0, -28.0), (-27.0, -27.0, -82.0, -126.0, -148.0), (24.0, 27.0, 23.0, 29.0, 26.0), 76.0, (0.0, 9.0)),
    "far": ((43.0, -35.0), (29.0, 29.0, 82.0, 135.0, 163.0), (23.0, 23.0, 21.0, 24.0, 24.0), 70.0, (0.0, 9.0)),
    "mid": ((2.0, -50.0), (-5.0, -5.0, -39.0, -88.0), (22.0, 32.0, 26.0, 30.0), 76.0, (-8.0, 3.0)),
}
POINT_COLOURS = {"near": (RED, RED_SHADE, RED_LIGHT), "far": (YEL, YEL_SHADE, YEL_LIGHT), "mid": (VIO, VIO_SHADE, VIO_LIGHT)}
FLOPPED = ((2.0, -50.0), (2.0, -90.0), (27.0, -119.0), (58.0, -98.0), (66.0, -52.0))   # the top point over his eyes


def point_path(hx, hy, name, swing, flop=0.0):
    root, angles, lengths, _, _ = POINTS[name]
    x, y = hx + root[0], hy + root[1]
    pts = [(x, y)]
    for i, (a, length) in enumerate(zip(angles, lengths)):
        a += swing * (0.25 + 0.5 * max(0, i - 1))       # (its first length is inside the hood)
        x += length * math.sin(math.radians(a))
        y -= length * math.cos(math.radians(a))
        pts.append((x, y))
    if name == "mid" and flop > 0:
        return [(lerp(a[0], hx + b[0], flop), lerp(a[1], hy + b[1], flop)) for a, b in zip(pts, FLOPPED)]
    return pts


def horn(path, w0, w1, plump=0.7):
    """A tapering tube along a path, as art.ribbon(), but plump: it keeps its width for longer
    before it narrows to its tip."""
    p = np.array(path, float)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    u = s / max(s[-1], 1e-6)
    width = w1 + (w0 - w1) * (1 - u) ** plump
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    left, right = p + n * (width / 2)[:, None], p - n * (width / 2)[:, None]
    return [tuple(q) for q in left] + [tuple(q) for q in right[::-1]]


def draw_point(cv, hx, hy, name, swing, glint=0.0, seed=0, flop=0.0):
    """A point of the hood: a fat horn of cloth that tapers and curls over, with a bell."""
    colour, shade, light = POINT_COLOURS[name]
    _, _, _, root_w, hang = POINTS[name]
    pts = point_path(hx, hy, name, swing, flop)
    path = spline(pts, closed=False, n=10)
    shape = horn(path, lerp(root_w, root_w * 0.84, flop), 5.0)
    m = cv.fill(shape, colour)
    cv.shade(m, shade, depth=9, soft=1.2)
    cv.rim(m, light, depth=3.2, alpha=0.85, inset=LW / 2 + 0.6)
    gx, gy = path[int(len(path) * 0.5)]
    cv.soft(m, oval(gx + cv.light[0] * root_w * 0.16, gy + cv.light[1] * root_w * 0.16, root_w * 0.22, root_w * 0.10,
                    math.degrees(math.atan2(path[int(len(path) * 0.55)][1] - path[int(len(path) * 0.45)][1],
                                            path[int(len(path) * 0.55)][0] - path[int(len(path) * 0.45)][0]))),
            light, blur=3.5, alpha=0.55)
    # A fold along it, where the cloth creases as it bends.
    fold = path[int(len(path) * 0.42):int(len(path) * 0.82)]
    cv.brush(fold, shade, 3.0, 0.8, taper=0.3, alpha=0.75)
    cv.stroke(shape, LINE, LW, closed=True)
    tx, ty = pts[-1]
    hx_, hy_ = lerp(hang[0], 0.0, flop), lerp(hang[1], 9.0, flop)
    draw_bell(cv, tx + hx_, ty + hy_, 9.0, tilt=-swing * 0.3, glint=glint, seed=seed)


def hood_shape(hx, hy):
    return spline([(hx + 2, hy - 80), (hx + 42, hy - 71), (hx + 69, hy - 44), (hx + 78, hy - 4), (hx + 72, hy + 36),
                   (hx + 52, hy + 64), (hx + 22, hy + 78), (hx - 10, hy + 80), (hx - 42, hy + 70), (hx - 66, hy + 46),
                   (hx - 78, hy + 6), (hx - 72, hy - 36), (hx - 46, hy - 68)], n=8)


def face_shape(hx, hy, grow=0.0):
    pts = [(4, -42), (40, -33), (58, -8), (61, 20), (52, 46), (32, 64), (6, 72), (-20, 66), (-42, 48), (-53, 22),
           (-52, -8), (-36, -33)]
    cx, cy = 4.0, 18.0
    return spline([(hx + cx + (x - cx) * (1 + grow), hy + cy + (y - cy) * (1 + grow)) for x, y in pts], n=8)


BAND = ((-49.0, 12.0), (-45.0, -13.0), (-27.0, -34.0), (6.0, -41.0), (38.0, -35.0), (55.0, -15.0), (61.0, 9.0))


def draw_head(cv, p):
    hx, hy = HEAD
    cv.push(rotate=p["tilt"], about=NECK, move=(0, p["nod"]))
    glint = p.get("_jingle", 0.0)
    seed = p.get("_i", 0)
    # The points of the hood, behind it: far, top, near.
    draw_point(cv, hx, hy, "far", p["cap_f"], glint, seed)
    draw_point(cv, hx, hy, "mid", p["cap_m"], glint, seed + 1, p["flop"])
    draw_point(cv, hx, hy, "near", p["cap_n"], glint, seed + 2)
    # The hood: red on his right (our left), yellow on his left.
    hood = hood_shape(hx, hy)
    m = cv.fill(hood, RED)
    seam = spline([(hx + 9, hy - 92), (hx + 11, hy - 70), (hx + 14, hy - 40), (hx + 14, hy + 40), (hx + 12, hy + 92)], closed=False, n=6)
    yellow = cv.mask(seam + [(hx + 140, hy + 92), (hx + 140, hy - 92)]) & m
    cv.paint(yellow, YEL)
    red = m - yellow
    shade2(cv, m, [(red, RED_SHADE), (yellow, YEL_SHADE)], depth=10, soft=1.5)
    # The gloss on its crown, and the light on its lit edge.
    cv.soft(yellow, oval(hx + 44, hy - 46, 20, 11, 42), YEL_LIGHT, blur=5, alpha=0.75)
    cv.soft(red, oval(hx - 22, hy - 62, 20, 8, -14), RED_LIGHT, blur=5, alpha=0.5)
    rim2(cv, m, [(red, RED_LIGHT), (yellow, YEL_LIGHT)], depth=3.0, alpha=0.85)
    cv.within(yellow, oval(hx + 58, hy - 30, 3.2, 8.5, -32, n=16), (255, 255, 236), alpha=0.9)
    cv.within(m, art.ribbon(seam[:14], 2.2, 1.6), LINE, alpha=0.85)
    cv.within(m, art.ribbon(seam[-7:], 1.6, 2.2), LINE, alpha=0.85)
    # The edge of the hood round his face is in shadow.
    inner = cv.mask(face_shape(hx, hy, 0.085))
    cv.paint(inner & red, RED_SHADE)
    cv.paint(inner & yellow, YEL_SHADE)
    cv.stroke(hood, LINE, LW + 0.2, closed=True)
    # The face.
    face = face_shape(hx, hy)
    fm = cv.fill(face, SKIN)
    cv.shade(fm, SKIN_SHADE, depth=6, soft=2.5)
    fx, fy = p["face"]
    cv.soft(fm, oval(hx + 6 + fx * 0.5, hy - 20 + fy * 0.5, 62, 22), mix(SKIN_SHADE, RED_SHADE, 0.22), blur=5, alpha=0.7)   # under his hair
    draw_features(cv, p, hx, hy)
    cv.stroke(face, SKIN_LINE, 2.8, closed=True)
    # His hair, peeping out under the band: brown tufts, and one down each side of his face.
    hx2, hy2 = hx + fx * 0.5, hy + fy * 0.5
    tufts = [(-52, 10), (-48, -16), (-28, -36), (6, -43), (38, -37), (57, -16), (62, 8),
             (57, 20), (51, -4), (43, 1), (37, -15), (27, -3), (20, -18), (8, 1), (-1, -17), (-12, -3), (-21, -17),
             (-30, 0), (-38, -12), (-46, 24)]
    cv.clip = fm
    hair = [(hx2 + x, hy2 + y) for x, y in tufts]
    hm = cv.fill(hair, HAIR)
    cv.shade(hm, HAIR_SHADE, depth=4.5)
    for (ax, ay), (bx, by) in (((-26, -24), (-30, -6)), ((3, -27), (7, -6)), ((24, -25), (27, -9)), ((41, -21), (43, -5))):
        cv.brush(spline([(hx2 + ax, hy2 + ay), (hx2 + (ax + bx) / 2 - 1.5, hy2 + (ay + by) / 2), (hx2 + bx, hy2 + by)], closed=False, n=5),
                 HAIR_LIGHT, 3.4, 0.6, taper=0.2, alpha=0.85)
    cv.stroke(hair, LINE, 2.4, closed=True)
    cv.clip = None
    draw_brows(cv, p, hx, hy)
    # The band round his face: purple, with a light edge and gold studs.
    band = spline([(hx + x, hy + y) for x, y in BAND], closed=False, n=8)
    for (ex, ey) in (band[0], band[-1]):
        cv.paint(cv.mask(oval(ex, ey, 6.2 + 2.8, 6.2 + 2.8, n=20)), LINE)
    cv.paint(cv.mask(art.ribbon(band, 12.4 + 5.6, 12.4 + 5.6)), LINE)
    bm = cv.mask(art.ribbon(band, 12.4, 12.4)) | cv.mask(oval(band[0][0], band[0][1], 6.2, 6.2, n=20)) | \
        cv.mask(oval(band[-1][0], band[-1][1], 6.2, 6.2, n=20))
    cv.paint(bm, VIO)
    cv.shade(bm, VIO_SHADE, depth=4.0)
    cv.paint(cv.mask(art.ribbon([(x, y - 3.2) for x, y in band[3:-3]], 2.4, 2.4, taper=0.1)) & bm, VIO_LIGHT, 0.9)
    for u in (0.07, 0.24, 0.41, 0.59, 0.76, 0.93):
        sx, sy = band[int(round(u * (len(band) - 1)))]
        stud = oval(sx, sy + 0.6, 3.0, 3.0, n=14)
        g = cv.fill(stud, GOLD)
        cv.within(g, oval(sx + 0.8, sy - 0.5, 1.2, 0.9, n=8), GOLD_LIGHT)
        cv.stroke(stud, LINE, 1.7, closed=True)
    if p["flop"] >= 0.5:
        # Flopped over, it rises behind the hood and comes down in front of it: the part that
        # has come over is drawn again, in front.
        cv.clip = cv.mask([(hx + 38, hy - 200), (hx + 200, hy - 200), (hx + 200, hy + 60), (hx + 38, hy + 60)])
        draw_point(cv, hx, hy, "mid", p["cap_m"], glint, seed + 1, p["flop"])
        cv.clip = None
    if p.get("_head_ball"):
        (bx, by), colour = p["_head_ball"]
        draw_ball(cv, hx + bx, hy + by, colour)
    cv.pop()


def draw_eye(cv, x, y, rx, ry, kind="open", look=(0.0, 0.0), lid=0.0, far=False):
    """A big glossy eye centred on (x, y): a green iris with a dark rim, darker at the top and
    glowing at the bottom, two shines, a heavy upper lash with a flick at the outer corner and
    a crease above it. `kind` is open, wide, half, closed, happy or squint; `lid` lowers the
    upper lid; `far` is the eye on the far side of his face, a little narrower."""
    sgn = 1 if far else -1                     # which way the outer corner is
    if kind == "closed":
        pts = [(x - rx + 2 * rx * i / 12, y + ry * 0.22 + ry * 0.36 * math.sin(math.pi * i / 12)) for i in range(13)]
        cv.brush(pts, LASH, rx * 0.34, rx * 0.26, taper=0.15)
        cv.brush([(x + sgn * rx * 0.92, y + ry * 0.30), (x + sgn * rx * 1.28, y + ry * 0.10)], LASH, rx * 0.2, 0.0, taper=0)
        return
    if kind == "happy":
        pts = [(x - rx + 2 * rx * i / 12, y + ry * 0.40 - ry * 0.58 * math.sin(math.pi * i / 12)) for i in range(13)]
        cv.brush(pts, LASH, rx * 0.36, rx * 0.36, taper=0.18)
        return
    if kind == "squint":
        pts = [(x + sgn * rx * 0.8, y - ry * 0.55), (x - sgn * rx * 0.7, y), (x + sgn * rx * 0.8, y + ry * 0.55)]
        cv.brush(pts, LASH, rx * 0.34, rx * 0.30, taper=0.1)
        return
    grow = 1.12 if kind == "wide" else 1.0
    rx, ry = rx * grow, ry * grow
    drop = {"half": 0.42, "wide": -0.05}.get(kind, 0.0) + lid
    slant = 3.0 * sgn
    white = art.turned(spline([(x - rx, y + ry * 0.05), (x - rx * 0.78, y - ry * 0.72), (x, y - ry), (x + rx * 0.80, y - ry * 0.70),
                               (x + rx, y + ry * 0.08), (x + rx * 0.62, y + ry * 0.78), (x, y + ry), (x - rx * 0.64, y + ry * 0.76)], n=8),
                       slant, (x, y))
    wm = cv.mask(white)
    cv.paint(wm, (255, 255, 255))
    lx, ly = look
    ix, iy = x + lx * rx * 0.30, y + ly * ry * 0.22 + ry * 0.07
    irx, iry = rx * 0.84, ry * 0.88
    cv.paint(cv.mask(oval(ix, iy, irx, iry)) & wm, IRIS_RIM)
    im = cv.mask(oval(ix, iy, irx * 0.84, iry * 0.86)) & wm
    cv.gradient(im, IRIS_DARK, IRIS, (ix, iy - iry * 0.9), (ix, iy + iry * 0.5))
    cv.paint(cv.mask(oval(ix, iy + iry * 0.50, irx * 0.60, iry * 0.30)) & im, IRIS_LIGHT, 0.8)
    cv.paint(cv.mask(oval(ix, iy - iry * 0.04, irx * 0.40, iry * 0.46)) & im, (8, 30, 30))
    # The shadow the upper lid casts.
    cv.paint(cv.mask(oval(x, y - ry * (1.05 - drop * 1.6), rx * 1.2, ry * 0.52)) & wm, IRIS_RIM, 0.38)
    size = 1.15 if kind == "wide" else 1.0
    cv.paint(cv.mask(oval(ix - irx * 0.36, iy - iry * 0.40, irx * 0.36 * size, iry * 0.28 * size, -20)) & wm, (255, 255, 255))
    cv.paint(cv.mask(oval(ix + irx * 0.40, iy + iry * 0.36, irx * 0.17, iry * 0.14)) & wm, (255, 255, 255), 0.95)
    lid_y = y - ry * (1.0 - drop * 1.6)
    if drop > 0.02:
        # A lowered lid covers the top of the eye with skin.
        cover = [(x - rx * 1.2, y - ry * 1.4), (x + rx * 1.2, y - ry * 1.4), (x + rx * 1.2, lid_y + ry * 0.05),
                 (x, lid_y - ry * 0.12), (x - rx * 1.2, lid_y + ry * 0.05)]
        cv.paint(cv.mask(cover) & wm.grown(cv.units(1.5)), SKIN)
    top = [(x - rx * 1.04, lid_y + ry * 0.38), (x - rx * 0.62, lid_y + ry * 0.02), (x, lid_y - ry * 0.06),
           (x + rx * 0.62, lid_y + ry * 0.04), (x + rx * 1.06, lid_y + ry * 0.42)]
    top = art.turned(spline(top, closed=False, n=6), slant, (x, y))
    if far:
        cv.brush(top, LASH, rx * 0.22, rx * 0.50, taper=0.2, taper_end=0.0)
        corner, tip = top[-1], (top[-1][0] + rx * 0.36, top[-1][1] - ry * 0.16)
    else:
        cv.brush(top, LASH, rx * 0.50, rx * 0.22, taper=0.0, taper_end=0.2)
        corner, tip = top[0], (top[0][0] - rx * 0.36, top[0][1] - ry * 0.16)
    cv.brush([corner, tip], LASH, rx * 0.30, 0.0, taper=0.0)
    if drop < 0.2:
        crease = art.turned([(x - rx * 0.6, lid_y - ry * 0.16), (x, lid_y - ry * 0.26), (x + rx * 0.6, lid_y - ry * 0.14)], slant, (x, y))
        cv.brush(spline(crease, closed=False, n=5), SKIN_LINE, rx * 0.10, rx * 0.10, taper=0.35, alpha=0.6)
    low = art.turned([(x - rx * 0.55, y + ry * 0.92), (x, y + ry * 1.02), (x + rx * 0.55, y + ry * 0.92)], slant, (x, y))
    cv.brush(spline(low, closed=False, n=5), LASH, rx * 0.10, rx * 0.10, taper=0.4, alpha=0.6)


def draw_features(cv, p, hx, hy):
    cv.skin = SKIN
    fx, fy = p["face"]
    ex_n, ex_f, ey = hx - 18 + fx, hx + 41 + fx * 0.85, hy + 26 + fy
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    looks = p["look"] if isinstance(p["look"][0], tuple) else (p["look"], p["look"])
    if kinds[0] == "spiral" or kinds[1] == "spiral":
        for ex, r in ((ex_n, 15.0), (ex_f, 13.0)):
            pts = [(ex + r * (k / 30) * math.cos(k * 0.62 + p.get("_spin", 0.0)), ey + r * 1.1 * (k / 30) * math.sin(k * 0.62 + p.get("_spin", 0.0)))
                   for k in range(31)]
            cv.brush(pts, LASH, 3.0, 3.0, taper=0.1)
    else:
        draw_eye(cv, ex_n, ey, 15.5, 18.0, kinds[0], looks[0], p["lid"], far=False)
        draw_eye(cv, ex_f, ey - 0.5, 13.5, 17.0, kinds[1], looks[1], p["lid"], far=True)
    # Rosy cheeks with a little shine, and the diamond painted under his near eye.
    for cx_, rx in ((hx - 37 + fx, 10.0), (hx + 53 + fx * 0.8, 6.5)):
        cv.paint(cv.mask(oval(cx_, ey + 17, rx, 6.0, n=24)).blurred(cv.units(2.2)), BLUSH, 0.6)
        cv.brush([(cx_ - rx * 0.45, ey + 16.5), (cx_ - rx * 0.05, ey + 14.5)], (255, 255, 255), 2.2, 2.2, taper=0.3, alpha=0.85)
    dx, dy = hx - 19 + fx, ey + 29
    diamond = [(dx, dy - 8.5), (dx + 5.0, dy), (dx, dy + 8.5), (dx - 5.0, dy)]
    dm = cv.fill(diamond, VIO)
    cv.within(dm, [(dx, dy - 8.5), (dx + 5.0, dy), (dx, dy)], VIO_LIGHT, alpha=0.8)
    cv.stroke(diamond, VIO_SHADE, 1.5, closed=True)
    # The nose: a small curve with a touch of pink; and the mouth, with the line of his lip.
    nx, ny = hx + 22 + fx, ey + 15
    cv.paint(cv.mask(oval(nx - 1.5, ny + 0.5, 3.6, 2.8, n=14)).blurred(cv.units(1.2)), BLUSH, 0.5)
    cv.brush(spline([(nx - 1, ny - 5), (nx + 3.6, ny + 1), (nx - 1.5, ny + 3)], closed=False, n=4), SKIN_LINE, 2.2, 1.3, taper=0.3)
    mx, my = hx + 14 + fx, ey + 29
    if p["mouth"] == "flat":                           # (cross: a short line, a little turned down)
        cv.brush(spline([(mx - 6, my + 3.0), (mx + 3, my + 0.5), (mx + 12, my + 2.5)], closed=False, n=5), MOUTH, 2.6, 2.6, taper=0.2)
    elif p["mouth"] == "grit":                         # (straining: his teeth clenched)
        x, y = mx + 3, my + 2
        shape = spline([(x - 11, y - 2.5), (x, y - 4.0), (x + 11, y - 3.0), (x + 12, y + 3.0), (x, y + 4.5), (x - 10.5, y + 3.5)], n=6)
        m = cv.fill(shape, WHITE)
        cv.within(m, [(x - 14, y - 6), (x + 14, y - 6), (x + 14, y - 2.2), (x - 14, y - 1.6)], mix(WHITE, WHITE_SHADE, 0.6))
        cv.brush([(x - 10, y + 0.3), (x, y + 0.5), (x + 11, y + 0.1)], MOUTH, 1.5, 1.5, taper=0.2)
        for k in (-5.5, 0.0, 5.5):
            cv.brush([(x + k, y - 3.4), (x + k + 0.3, y + 3.8)], MOUTH, 1.1, 1.1, taper=0.0, alpha=0.5)
        cv.stroke(shape, MOUTH, 2.4, closed=True)
    else:
        art.mouth(cv, mx + (0 if p["mouth"] == "smirk" else 3), my, p["mouth"], 30 if p["mouth"] in ("smile", "smirk") else 24, MOUTH)
    if p["mouth"] in ("smile", "smirk"):
        cv.brush([(mx - 2, my + 9.5), (mx + 7, my + 9.0)], SKIN_SHADE, 2.0, 2.0, taper=0.4)


def draw_brows(cv, p, hx, hy):
    fx, fy = p["face"]
    by = hy + 3.0 + fy + 3 * p["frown"]
    tilt = 15 + 14 * p["frown"]
    art.brow(cv, hx - 20 + fx, by - p["brows"][0] * 6, 28, tilt - p["brows"][0] * 12, BROW, 6.4, far=False, arch=0.16)
    art.brow(cv, hx + 43 + fx * 0.85, by + 0.5 - p["brows"][1] * 6, 23, tilt - p["brows"][1] * 12, BROW, 5.6, far=True, arch=0.16)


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

        def legs():
            if p["seated"]:
                draw_crossed_legs(cv, p)
            else:
                hip_y = HIP_Y + p["crouch"]
                (nx, ny), (fx, fy) = p["feet"]
                draw_leg(cv, (HIPS[1], hip_y), (fx, fy), False, YEL, YEL_SHADE, YEL_LIGHT, p["toes"][1], p["foot_turn"][1], p["knees"][1])
                draw_leg(cv, (HIPS[0], hip_y), (nx, ny), True, VIO, VIO_SHADE, VIO_LIGHT, p["toes"][0], p["foot_turn"][0], p["knees"][0])

        cv.push(move=(0.0, p["crouch"]))             # everything above his hips comes down with them
        if p["tucked"]:
            draw_marotte(cv, 15.0, -84.0, 116.0)     # hung on his belt, behind his far hip
        cv.pop()
        if not p["seated"]:
            legs()
        cv.push(move=(0.0, p["crouch"]))
        draw_body(cv, p)
        if p["seated"]:                              # cross-legged, his legs are in front of his tunic
            cv.pop()
            legs()
            cv.push(move=(0.0, p["crouch"]))
        # His arms come out from under his ruff; their ends are drawn again over everything,
        # so a hand can be held up in front of him.
        draw_arm(cv, p, "back")
        draw_arm(cv, p, "front")
        draw_ruff(cv, p)
        draw_head(cv, p)
        mar = p["marotte"]
        for side, held in (("back", p["ball_b"]), ("front", p["ball"])):
            hand = arm_geo(p, side)[3]
            if mar is not None and mar.get("hand", "front") == side:
                draw_marotte(cv, hand[0], hand[1], mar.get("angle", MAR_REST), mar.get("spin", 0.0), mar.get("talk", 0.0))
            draw_forearm(cv, p, side)
            if held is not None:
                colour, dx, dy = held
                draw_ball(cv, hand[0] + dx, hand[1] + dy, colour)
        cv.pop()
        for item in p["props"]:
            item(cv)
        cv.pop()
        cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- moving him about
SEAT = dict(seated=True, crouch=SEAT_DROP)
SWAP = dict(marotte=None, tucked=True)     # both hands free: the marotte hangs on his belt


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def walk_feet(t, period=0.5, stride=34.0, lift=8.0, apart=10.0):
    feet = []
    for base, off in ((-apart, 0.0), (apart, 0.5)):
        f = (t / period + off) % 1.0
        if f < 0.5:
            x, y = stride / 2 - stride * (f / 0.5), 0.0
        else:
            u = (f - 0.5) / 0.5
            x, y = -stride / 2 + stride * (u * u * (3 - 2 * u)), -lift * math.sin(math.pi * u)
        feet.append((base + x, y))
    return tuple(feet)


# ---- idle
TOSS, CAUGHT, TOSS_BACK, CAUGHT_BACK = 2.55, 3.15, 3.8, 4.4     # the marotte thrown from hand to hand
FAR_HOLD = -22.0                                                # how it leans in his far hand


def idle_hands(t):
    """Where his wrists are while he throws the marotte across and back, and how it leans in
    the hand that has it."""
    near = keys(t, [(2.25, REST_F), (2.5, (-47.0, -86.0)), (2.62, (-52.0, -102.0)), (3.0, (-47.0, -96.0)), (4.2, (-52.0, -98.0)),
                    (4.4, (-52.0, -98.0)), (4.52, (-46.0, -84.0)), (4.9, REST_F)])
    far = keys(t, [(2.6, REST_B), (3.05, (54.0, -98.0)), (3.15, (54.0, -98.0)), (3.27, (50.0, -86.0)), (3.5, (57.0, -112.0)),
                   (3.62, (57.0, -112.0)), (3.76, (52.0, -88.0)), (3.88, (56.0, -102.0)), (4.5, REST_B)])
    lean = keys(t, [(2.25, MAR_REST), (2.5, 52.0), (2.55, 40.0)]) if t < 3.0 else \
        keys(t, [(4.4, -MAR_REST * 0.3), (4.52, 44.0), (4.9, MAR_REST)])
    lean_far = keys(t, [(3.15, FAR_HOLD), (3.27, -40.0), (3.5, -8.0), (3.62, -8.0), (3.76, -36.0), (3.8, FAR_HOLD)])
    return near, far, lean, lean_far


def idle(t):
    """Standing as in his portrait, a hand on his hip and his marotte in the other. He blinks;
    shakes his head to ring his bells; tosses the marotte, spinning, across to his other hand,
    shows it off, and tosses it back; winks; and makes a small bow. (The app adds the
    breathing.)"""
    sway, swing = math.sin(2 * math.pi * t / 4.0), math.cos(2 * math.pi * t / 4.0)
    near, far, lean, lean_far = idle_hands(t)
    p = dict(eyes=blink(t, (0.9, 4.95, 7.7)) or "open", mouth="smirk", tilt=1.2 * swing, front_hand=near, back_hand=far,
             marotte=dict(hand="front", angle=lean + 2.0 * sway))
    shake = bump(t, 1.35, 0.1, 0.55, 0.15)
    if shake > 0:
        w = math.sin(2 * math.pi * 3.5 * (t - 1.35))
        p.update(tilt=p["tilt"] + 10 * w * shake, y=-3 * abs(w) * shake, eyes="happy", mouth="grin")
    # The marotte in the air, between his hands.
    for t0, t1, a0, a1, frm, to in ((TOSS, CAUGHT, 40.0, FAR_HOLD + 360.0, "front", "back"),
                                    (TOSS_BACK, CAUGHT_BACK, FAR_HOLD, -MAR_REST * 0.3 - 360.0, "back", "front")):
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0)
            n0, f0, _, _ = idle_hands(t0)
            n1, f1, _, _ = idle_hands(t1)
            g0 = hand_at(dict(front_hand=n0, back_hand=f0), frm)
            g1 = hand_at(dict(front_hand=n1, back_hand=f1), to)
            pos = (lerp(g0[0], g1[0], u), lerp(g0[1], g1[1], u) - 24 * 4 * u * (1 - u))
            p["marotte"] = None
            p["front_grip"], p["back_grip"] = "open", "open"
            p["props"] = (lambda cv, pos=pos, a=lerp(a0, a1, u): draw_marotte(cv, pos[0], pos[1], a),)
            p["look"] = (clamp(pos[0] / 50.0, -1, 1), 0.8)
            p["nod"] = 2.0
            p["mouth"] = "o"
            p["brows"] = (0.6, 0.6)
    if CAUGHT <= t < TOSS_BACK:
        p["marotte"] = dict(hand="back", angle=lean_far)
        p["back_grip"] = "hold"
        show = bump(t, CAUGHT, 0.1, 0.35, 0.15)
        p.update(look=(0.7, 0.35), mouth="grin", eyes="happy" if show > 0.5 else p["eyes"], tilt=p["tilt"] + 5 * show)
    if 2.6 < t < 4.5 and p["marotte"] is None:
        p["tilt"] = p["tilt"] - 2.0
    if CAUGHT_BACK <= t < CAUGHT_BACK + 0.35:
        p.update(eyes="happy", mouth="grin")
    wink = bump(t, 5.3, 0.1, 0.5, 0.12)
    if wink > 0.3:
        p.update(eyes=("happy", "open"), mouth="grin", tilt=p["tilt"] + 5 * wink)
        p["front"] = (lambda cv, a=wink: art.sparkle(cv, -62, -214, 11 * a, (255, 248, 200), LINE, a, rot=30 * t),)
    bow = bump(t, 6.1, 0.45, 0.4, 0.55)
    if bow > 0:
        p.update(lean=12 * bow, nod=5 * bow, back_hand=(lerp(REST_B[0], 4, bow), lerp(REST_B[1], -106, bow)),
                 front_hand=(lerp(REST_F[0], -68, bow), lerp(REST_F[1], -116, bow)),
                 feet=((-21 - 12 * bow, -16 * bow * (1 - bow)), (21.0, 0.0)), toes=(-8 * bow, 0.0), back_grip="round" if bow > 0.4 else "fist")
        p["marotte"] = dict(hand="front", angle=lerp(MAR_REST + 2.0 * sway, -34, bow))
        if bow > 0.5:
            p["eyes"] = "closed"
    return p


def walk(t, period=0.5):
    """A prancing skip: knees up high, a bounce on every step, his marotte carried like a
    sceptre and his free arm swinging wide."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    rise = 5 * abs(s)
    feet = tuple((x, y + min(rise, 2.0) if y == 0.0 else y) for x, y in walk_feet(t, period, 38.0, 17.0))
    return dict(feet=feet, y=-rise, squash=0.04 * (1 - abs(s)) ** 4 - 0.02 * abs(s),
                lean=5.0, tilt=3 * s, face=(3.0, 0.0), look=(0.4, 0.0),
                mouth="grin" if abs(s) > 0.7 else "smile", foot_turn=(1.0, 1.0), knees=(-1.0, -1.0),
                front_hand=(-44 + 9 * c, -100 - 6 * max(0.0, c)), marotte=dict(hand="front", angle=18 + 12 * c),
                back_hand=(46 - 13 * c, -92 - 10 * max(0.0, -c)), back_grip="round",
                toes=(-14 * max(0.0, -c), -14 * max(0.0, c)))


# ---- sitting: a puppet show
SIT_HOLD = (80.0, -140.0)                  # his far hand, holding the marotte up to talk to
SIT_LAP = (-50.0, -84.0)                   # his near hand, on his knee


def sitting(t):
    """Sat cross-legged, his marotte held up for a puppet show. It chatters at him (he
    listens, eyebrows up), says something funny (he laughs, holding his belly), turns to us and
    nods, and he answers it."""
    p = dict(SEAT, back_hand=SIT_HOLD, back_grip="hold", front_hand=SIT_LAP, front_grip="round",
             look=(0.8, -0.15), mouth="smile", brows=(0.4, 0.4), face=(2.0, 0.0),
             tilt=1.0 * math.cos(2 * math.pi * t / 3.0))
    mar = dict(hand="back", angle=-6.0 + 1.5 * math.sin(2 * math.pi * t / 3.0), spin=0.0, talk=0.0)
    chatter = bump(t, 0.5, 0.1, 1.3, 0.1)
    if chatter > 0:
        yak = math.sin(2 * math.pi * 3.2 * t)
        mar["talk"] = abs(yak) * chatter
        mar["angle"] = -6 + 9 * yak * chatter
        mar["spin"] = 30 * yak * chatter
        p["back_hand"] = (SIT_HOLD[0], SIT_HOLD[1] - 4 * abs(yak) * chatter)
        p["brows"] = (0.8, 0.8)
    laugh = bump(t, 2.15, 0.1, 0.8, 0.15)
    if laugh > 0:
        p.update(eyes="happy", mouth="open", brows=(0.2, 0.2), squash=-0.03 * abs(math.sin(2 * math.pi * 5 * t)) * laugh,
                 tilt=-7 * laugh, front_hand=(lerp(SIT_LAP[0], -6, laugh), lerp(SIT_LAP[1], -94, laugh)))
        mar["angle"] = -6 + 5 * math.sin(2 * math.pi * 5 * t) * laugh
    turn_ = bump(t, 3.3, 0.2, 0.8, 0.2)
    if turn_ > 0:
        mar["spin"] = 180 * smooth(t, 3.3, 3.6) - 180 * smooth(t, 4.2, 4.5)
        mar["angle"] = lerp(-6, 6, turn_) + 12 * math.sin(2 * math.pi * 2.5 * (t - 3.5)) * bump(t, 3.5, 0.1, 0.5, 0.1)
        p["look"] = (0.1, 0.0)
        p["mouth"] = "grin"
        if turn_ > 0.6:
            p["front"] = (lambda cv, a=turn_: art.sparkle(cv, 128, -212, 11 * a, (255, 248, 200), LINE, a, rot=40 * t),)
    answer = bump(t, 4.6, 0.1, 0.8, 0.15)
    if answer > 0:
        p["mouth"] = "open" if math.sin(2 * math.pi * 3 * t) > 0 else "smile"
        p["tilt"] = 5 * answer
        p["front_hand"] = (lerp(SIT_LAP[0], -62, answer), lerp(SIT_LAP[1], -122, answer) + 4 * math.sin(2 * math.pi * 2 * t))
        p["front_grip"] = "open"
        mar["angle"] = -6 - 8 * answer
    p["eyes"] = blink(t, (1.95, 5.75)) or p.get("eyes", "open")
    p["marotte"] = mar
    return p


def asleep(t):
    """Asleep sitting up, his head on one side and the top point of his hood flopped over his
    eyes; his marotte on the floor beside him. Now and then a bell gives a tinkle. (The app
    adds the breathing and the Zs.)"""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    drift = math.sin(2 * math.pi * t / 4.0)
    tink = bump(t, 2.3, 0.08, 0.1, 0.4)
    p = dict(SEAT, eyes="closed", mouth="o", tilt=9.0 + 1.2 * drift, nod=4 + 3 * breath, lean=-3.0, flop=1.0,
             front_hand=(-50.0, -84.0), back_hand=(50.0, -86.0), front_grip="round", back_grip="round",
             cap_n=-6.0, cap_f=6.0 + 10 * tink, cap_m=4.0 * drift, marotte=None, brows=(-0.3, -0.3))
    p["front"] = (lambda cv: draw_marotte(cv, 104, -7, 82),)
    if tink > 0.05:
        p["props"] = (lambda cv, a=tink: art.sparkle(cv, 138, -206, 10 * a, (255, 250, 214), LINE, a, rot=40 * t),)
    return p


# ---- the dances
def dance(t):
    """The clip shown during every built-in dance move (Jingle Jig): a hop on every beat, his
    marotte shaken in the air and then his other arm flung up, a kick, bells ringing."""
    w = 2 * math.pi * t
    s = math.sin(w)
    hop = s ** 2
    up_n, up_f = max(0.0, s), max(0.0, -s)
    return dict(y=-13 * hop, squash=0.05 * (1 - hop) ** 6 - 0.03 * hop, lean=4 * s, tilt=-7 * s,
                eyes="happy", mouth="open",
                front_hand=(lerp(-44, -76, up_n), lerp(-98, -150, up_n)), back_hand=(lerp(44, 77, up_f), lerp(-96, -152, up_f)),
                back_grip="open" if up_f > 0.5 else "round",
                marotte=dict(hand="front", angle=lerp(MAR_REST, -16, up_n) + 9 * math.sin(4 * w) * up_n),
                feet=((-21 + 14 * up_f, -13 * up_f), (21 + 14 * up_n, -13 * up_n)), toes=(-18 * up_f, -18 * up_n),
                knees=(1.0 - 2.0 * up_f, -1.0))


# ---- Juggling Act
T_THROW = 0.3                              # a throw every this many seconds, hand by hand
T_START = 0.2
FLIGHT = 0.75                              # seconds a ball is in the air between the hands
JUGGLE_L = (-74.0, -126.0)                 # where his hands juggle: wide apart, to clear his hood
JUGGLE_R = (74.0, -128.0)
BALL_R = 12.5
HIGH_AT = 2.05                             # ball 0 thrown high...
TOP_AT = 2.85                              # ...lands on top of his head...
FLICK_AT = 3.4                             # ...is bounced up off it...
CATCH_AT = 3.8                             # ...and caught again
HEAD_BALL = (31.0, -89.0)                  # where it sits, from the middle of his hood


def throw_time(n):
    return T_START + n * T_THROW


def juggle_hands(t):
    """Where his hands are: a little scoop before each throw."""
    l_dip = r_dip = 0.0
    for n in range(6):
        d = 8 * bump(t, throw_time(n) - 0.12, 0.1, 0.0, 0.1)
        if n % 2 == 0:
            l_dip += d
        else:
            r_dip += d
    l_dip += 8 * bump(t, HIGH_AT - 0.14, 0.12, 0.0, 0.1)
    return (JUGGLE_L[0], JUGGLE_L[1] + l_dip), (JUGGLE_R[0], JUGGLE_R[1] + r_dip)


def head_ball_world():
    return (HEAD[0] + HEAD_BALL[0], HEAD[1] + HEAD_BALL[1])


def ball_place(b, t, hands):
    """Where ball b is at time t (in his units), and whether it sits on his head. The near
    hand starts with balls 0 and 2 (2 beside it), the far hand with ball 1; ball b is thrown at
    throws b and b + 3 (the near hand throws the even ones), so after six throws every ball is
    back where it began, as the loop needs."""
    lh, rh = hands
    held_l, held_l2, held_r = (lh[0] + 2, lh[1] - BALL_R - 3), (lh[0] - 14, lh[1] - 6), (rh[0] - 2, rh[1] - BALL_R - 3)
    if b == 0 and t >= HIGH_AT:
        top = head_ball_world()
        if t < TOP_AT:
            u = (t - HIGH_AT) / (TOP_AT - HIGH_AT)
            return (lerp(held_l[0], top[0], u), lerp(held_l[1], top[1], u) - 170 * 4 * u * (1 - u)), False
        if t < FLICK_AT:
            return (HEAD_BALL[0] + 2.0 * math.sin(2 * math.pi * 2.5 * t), HEAD_BALL[1]), True
        if t < CATCH_AT:
            u = (t - FLICK_AT) / (CATCH_AT - FLICK_AT)
            return (lerp(top[0], held_l[0], u), lerp(top[1], held_l[1], u) - 70 * 4 * u * (1 - u)), False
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
            peak = 286.0 if n % 2 == 0 else 246.0           # crossing balls pass at different heights
            return (lerp(frm[0], to[0], u), lerp(frm[1], to[1], u) - peak * 4 * u * (1 - u)), False
        place = to
    return place, False


def juggling(t):
    """Juggling Act, eight beats: three balls in a cascade over his head; then one thrown high
    comes down and sits on top of his hood, and he looks up at it cross-eyed with his arms
    spread, ta-da; a nod bounces it off, and he catches it."""
    hands = juggle_hands(t)
    beat = math.sin(2 * math.pi * t / 0.5)
    p = dict(SWAP, front_hand=hands[0], back_hand=hands[1], front_grip="round", back_grip="round",
             eyes="open", mouth="smile", look=(0.1, -0.8), face=(0.0, -1.5), brows=(0.3, 0.3),
             y=-2.0 * abs(beat), tilt=1.5 * beat, front_elbow=1.0, back_elbow=-1.0)
    if HIGH_AT <= t < TOP_AT:
        up = smooth(t, HIGH_AT, HIGH_AT + 0.3)
        p["look"] = (0.2, -0.95 * up)
        p["mouth"] = "o"
    spread = smooth(t, TOP_AT - 0.1, TOP_AT + 0.15) * (1 - smooth(t, FLICK_AT + 0.05, CATCH_AT - 0.05))
    if spread > 0:
        p["front_hand"] = (lerp(hands[0][0], -68, spread), lerp(hands[0][1], -162, spread))
        p["back_hand"] = (lerp(hands[1][0], 70, spread), lerp(hands[1][1], -164, spread))
        p["front_elbow"], p["back_elbow"] = lerp(1.0, -1.0, spread), lerp(-1.0, 1.0, spread)
        p["front_grip"] = p["back_grip"] = "open" if spread > 0.5 else "round"
        p["mouth"] = "grin"
        p["lean"] = 2.0 * math.sin(2 * math.pi * 1.25 * (t - TOP_AT)) * spread
        p["tilt"] = 0.0
        p["y"] = 0.0
        if t < FLICK_AT:
            p["look"] = ((0.75, -0.9), (-0.6, -0.9))       # cross-eyed, up at it
            p["brows"] = (0.9, 0.9)
    nod = bump(t, FLICK_AT - 0.08, 0.08, 0.0, 0.2)
    if nod > 0:
        p["nod"] = 6 * nod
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
        p["front"] = (lambda cv, a=a: sparkles(cv, [(-134, -150), (138, -160), (-150, -330), (140, -340)], 11, a, rot=50 * t),)
    return p


# ---- Cartwheels
ARMS_UP = ((-72.0, -152.0), (72.0, -152.0))
WHEELS = ((0.45, 0.0, 130.0, 1), (1.65, 130.0, 0.0, -1))     # start, from x, to x, which way round


def cartwheels(t):
    """Cartwheels, eight beats: arms up, a crouch and a spring, a cartwheel through the air to
    one side with his arms and legs out like the spokes of a wheel, and a landing; another back
    again; and a bow with his arms out, ta-da."""
    p = dict(SWAP, eyes="happy", mouth="grin", pivot=(0.0, -150.0))
    ready = bump(t, 0.12, 0.2, 0.03, 0.1) + bump(t, 1.38, 0.15, 0.03, 0.09)
    p["crouch"] = 14 * ready
    p["squash"] = 0.0
    up = smooth(t, 0.0, 0.3) * (1 - smooth(t, 2.5, 2.8))
    p["front_grip"] = p["back_grip"] = "open" if up > 0.3 else "fist"
    p["front_hand"] = (lerp(HIP_F[0], ARMS_UP[0][0], up), lerp(HIP_F[1], ARMS_UP[0][1], up) + 16 * ready)
    p["back_hand"] = (lerp(REST_B[0], ARMS_UP[1][0], up), lerp(REST_B[1], ARMS_UP[1][1], up) + 16 * ready)
    for start, x0, x1, turns in WHEELS:
        u = ramp(t, start, start + 0.8)
        if 0.0 < u < 1.0:
            e = smooth(u, 0.0, 1.0)
            air = math.sin(math.pi * u)
            p["x"] = lerp(x0, x1, e)
            p["y"] = -150 * air
            p["lean"] = 360 * e if turns > 0 else 360 * (1 - e)    # (a whole turn, and the same turn back)
            p["squash"] = -0.05 * air                              # stretched out as he flies
            p["feet"] = ((-21 - 18 * air, -4 - 6 * air), (21 + 18 * air, -4 - 6 * air))
            p["knees"] = (1.0 - air, -1.0 + air)
            p["mouth"] = "open"
        elif u >= 1.0 and t < start + 1.05:
            land = bump(t, start + 0.8, 0.04, 0.0, 0.2)
            p["x"] = x1
            p["pivot"] = (0.0, 0.0)
            p["squash"] = 0.12 * land
    if 1.25 <= t <= 1.65:
        p["x"], p["lean"] = 130.0, 360.0
    if t >= 2.5:
        tada = bump(t, 2.6, 0.2, 0.6, 0.4)
        bow = bump(t, 3.0, 0.25, 0.25, 0.35)
        p["front_hand"] = (lerp(HIP_F[0], -78, tada), lerp(HIP_F[1], -134, tada))
        p["back_hand"] = (lerp(REST_B[0], 78, tada), lerp(REST_B[1], -136, tada))
        p["front_grip"] = p["back_grip"] = "open" if tada > 0.3 else "fist"
        p["lean"] = 11 * bow
        p["pivot"] = (0.0, 0.0)
        p["nod"] = 4 * bow
        p["eyes"] = "closed" if bow > 0.5 else "happy"
        if tada > 0.2:
            p["front"] = (lambda cv, a=tada: sparkles(cv, [(-140, -160), (150, -170), (-150, -330), (150, -345)], 12, a, rot=60 * t),)
        p["feet"] = ((-21 - 9 * bow, -14 * bow * (1 - bow)), (21.0, 0.0))
    # A trail of little stars behind him in the air.
    trail = []
    for start, x0, x1, turns in WHEELS:
        for k in range(1, 5):
            u = ramp(t - 0.03 * k, start, start + 0.8)
            if 0.05 < u < 0.95:
                e = smooth(u, 0.0, 1.0)
                trail.append((lerp(x0, x1, e), -150 - 150 * math.sin(math.pi * u), k))
    if trail:
        p["back"] = (lambda cv, tr=tuple(trail): [art.sparkle(cv, x, y, 10 - 1.6 * k, (255, 236, 160), None, 0.9 - 0.18 * k, rot=30 * k)
                                                for x, y, k in tr],)
    return p


# ---- Banana Slip
PEEL_AT = 100.0                           # where the peel lands, in front of him
SLIP_X = 84.0                             # where he ends up sitting
LOST, BONK, REGAINED = 2.0, 3.0, 3.55     # the marotte flies out of his hand, lands on his head, is caught
BONK_AT = (SLIP_X - 20.0, -306.0 + SEAT_DROP + 6.0)     # the top of his hood, where its ball lands
SAT_HANDS = ((-44.0, -80.0), (46.0, -82.0))
SAT_FEET, SAT_TOES = ((-50.0, 0.0), (50.0, 0.0)), (-40.0, -40.0)
MAR_UP_HAND = (-60.0, -118.0)             # his near hand, holding the marotte up beside him


def banana_body(t):
    """Where he is and what he does in Banana Slip (without the things round him)."""
    p = dict(eyes="open", mouth="smirk")
    # Sat down with a bump: his legs out to both sides, heels on the floor and toes in the air.
    sat = dict(x=SLIP_X, crouch=SEAT_DROP, feet=SAT_FEET, toes=SAT_TOES, knees=(0.4, -0.4))
    stood = dict(crouch=0.0, pivot=(0.0, 0.0), feet=((-21.0, 0.0), (21.0, 0.0)), toes=(0.0, 0.0))
    if t < 0.9:                                            # a wave to us
        wave_ = bump(t, 0.05, 0.2, 0.45, 0.2)
        p.update(back_hand=(lerp(REST_B[0], 74, wave_) + 7 * math.sin(2 * math.pi * 3 * t) * wave_, lerp(REST_B[1], -150, wave_)),
                 back_grip="open" if wave_ > 0.4 else "fist", eyes="happy" if wave_ > 0.4 else "open", mouth="grin",
                 tilt=4 * wave_)
    elif t < 1.95:                                         # strutting proudly, chin up, not looking
        u = ramp(t, 0.9, 1.95)
        period = 0.52
        w = 2 * math.pi * (t - 0.9) / period
        turn_ = smooth(t, 0.9, 1.0)
        p.update(x=SLIP_X * 0.76 * u, feet=walk_feet(t - 0.9, period, 30.0 * turn_, 13.0, lerp(21.0, 10.0, turn_)),
                 y=-4 * abs(math.sin(w)), lean=-5.0 * turn_, tilt=-8.0 * turn_, foot_turn=(lerp(-1.0, 1.0, turn_), 1.0),
                 knees=(lerp(1.0, -1.0, turn_), -1.0), eyes="closed" if turn_ > 0.5 else "open", mouth="smirk", brows=(0.5, 0.5),
                 front_hand=(lerp(REST_F[0], -46, turn_), lerp(REST_F[1], -108, turn_)),
                 marotte=dict(hand="front", angle=lerp(MAR_REST, 8.0, turn_) + 4 * math.sin(w)),
                 back_hand=(lerp(REST_B[0], 46 - 10 * math.cos(w), turn_), lerp(REST_B[1], -92, turn_)))
    elif t < 2.55:                                         # the slip
        u = smooth(t, 1.95, 2.55)
        p.update(x=SLIP_X * 0.76 + SLIP_X * 0.24 * u, pivot=(0.0, -40.0),
                 lean=-80 * math.sin(math.pi * 0.5 * u) * (1 - smooth(t, 2.3, 2.55)),
                 y=-56 * math.sin(math.pi * u), eyes="wide", mouth="o", brows=(1.0, 1.0),
                 front_hand=(-66.0, -150.0 + 20 * u), back_hand=(70.0, -146.0), front_grip="open", back_grip="open",
                 feet=((20.0 + 22 * u, -22 * u), (40.0 + 8 * u, -16 * u)), toes=(-50 * u, -44 * u), foot_turn=(1.0, 1.0),
                 knees=(-1.0, -1.0), flare=0.6 * math.sin(math.pi * u))
        if t < LOST:
            p["marotte"] = dict(hand="front", angle=8.0)
            p["front_grip"] = "hold"
        if t > 2.36:                                       # his legs come down either side of him
            land = smooth(t, 2.36, 2.55)
            (nx, ny), (fx, fy) = p["feet"]
            p.update(crouch=lerp(0, SEAT_DROP, land), foot_turn=(lerp(1.0, -1.0, land), 1.0), knees=(lerp(-1.0, 0.4, land), lerp(-1.0, -0.4, land)),
                     feet=((lerp(nx, SAT_FEET[0][0], land), lerp(ny, 0.0, land)), (lerp(fx, SAT_FEET[1][0], land), lerp(fy, 0.0, land))),
                     toes=(lerp(p["toes"][0], SAT_TOES[0], land), lerp(p["toes"][1], SAT_TOES[1], land)))
    else:
        p.update(sat)
        p["squash"] = 0.1 * bump(t, 2.55, 0.03, 0.0, 0.2) + 0.07 * bump(t, BONK, 0.03, 0.0, 0.15)
        p["front_hand"], p["back_hand"] = SAT_HANDS
        p["front_grip"], p["back_grip"] = "round", "round"
        got = smooth(t, 3.3, REGAINED)                     # his hand comes up, and the marotte drops into it
        if t < 4.3:                                        # seeing stars
            p.update(eyes="spiral", mouth="wavy", tilt=8 * math.sin(2 * math.pi * 0.9 * (t - 2.55)), _spin=-6 * t,
                     nod=7 * bump(t, BONK, 0.03, 0.02, 0.2),
                     front_hand=(lerp(SAT_HANDS[0][0], MAR_UP_HAND[0], got), lerp(SAT_HANDS[0][1], MAR_UP_HAND[1], got)
                                 + 9 * bump(t, REGAINED, 0.05, 0.0, 0.2)),
                     front_grip="open" if 0.3 < got and t < REGAINED else "round")
        elif t < 5.3:                                      # it jingles at him; he glares at it
            p.update(eyes="half", mouth="flat", frown=1.0, front_hand=MAR_UP_HAND, look=(-0.9, -0.1), tilt=-4.0, face=(-2.0, 0.0))
        elif t < 6.3:                                      # and he laughs too
            p.update(eyes="happy", mouth="open", front_hand=MAR_UP_HAND, back_hand=(8.0, -96.0), tilt=5.0)
            p["squash"] = -0.03 * abs(math.sin(2 * math.pi * 5 * t)) * bump(t, 5.3, 0.1, 0.8, 0.1)
        elif t < 7.05:                                     # a spring up onto his feet
            hop = math.sin(math.pi * smooth(t, 6.45, 7.0))
            up = smooth(t, 6.45, 6.8)
            ready = bump(t, 6.3, 0.1, 0.02, 0.1)             # he gathers himself first
            p.update(crouch=SEAT_DROP * (1 - up), y=-70 * hop, pivot=(0.0, 0.0), eyes="happy", mouth="grin",
                     back_hand=(lerp(SAT_HANDS[1][0], 74, up), lerp(SAT_HANDS[1][1], -148, up) + 8 * ready), back_grip="open",
                     front_hand=(lerp(MAR_UP_HAND[0], -72, up), lerp(MAR_UP_HAND[1], -150, up) + 8 * ready), flare=0.5 * hop,
                     feet=((lerp(SAT_FEET[0][0], -21.0, up), 0.0), (lerp(SAT_FEET[1][0], 21.0, up), 0.0)),
                     toes=(SAT_TOES[0] * (1 - up), SAT_TOES[1] * (1 - up)), knees=(lerp(0.4, 1.0, up), lerp(-0.4, -1.0, up)),
                     nod=4 * ready)
            p["squash"] = 0.05 * ready + 0.09 * bump(t, 6.98, 0.03, 0.0, 0.07)
        elif t < 8.7:                                      # a jig with the marotte, back to where he began
            u = ramp(t, 7.05, 8.7)
            w = 2 * math.pi * (t - 7.05) * 2.0
            hop = abs(math.sin(w / 2))
            kick_n, kick_f = max(0.0, math.sin(w / 2)), max(0.0, -math.sin(w / 2))
            p.update(stood, x=lerp(SLIP_X, 0.0, smooth(u, 0.0, 1.0)), y=-12 * hop, knees=(1.0, -1.0),
                     eyes="happy", mouth="open", front_hand=(-72.0, -148.0 - 6 * hop), back_hand=REST_B, back_grip="fist",
                     feet=((-21 + 14 * kick_f, -12 * kick_f), (21 + 14 * kick_n, -12 * kick_n)), toes=(-18 * kick_f, -18 * kick_n),
                     tilt=-6 * math.sin(w / 2), lean=3 * math.sin(w / 2))
        else:                                              # ta-da, and a bow
            tada = bump(t, 8.7, 0.2, 0.5, 0.3)
            bow = bump(t, 9.1, 0.25, 0.25, 0.3)
            rest = smooth(t, 9.6, 9.95)
            p.update(stood, x=0.0, knees=(1.0, -1.0),
                     back_hand=(lerp(REST_B[0], 78, tada), lerp(REST_B[1], -136, tada)), back_grip="open" if tada > 0.5 else "fist",
                     front_hand=(lerp(REST_F[0], -74, 1 - rest), lerp(REST_F[1], -146, 1 - rest)),
                     eyes="closed" if bow > 0.5 else "happy", mouth="grin", lean=11 * bow, nod=4 * bow)
    return p


def banana_slip(t):
    """Banana Slip, ten seconds: he waves to us, and a banana peel drops in front of him; he
    struts off, nose in the air, and steps on it. Up go his feet and away flies his marotte;
    down he sits, and it comes down on his head. He sees stars, and it drops into his hand and
    jingles at him; he glares at it, then laughs too, springs up, and dances a jig with it back
    to where he began. Ta-da, confetti, and a bow."""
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
        x = lerp(PEEL_AT, 246, u)
        y = -150 * math.sin(math.pi * u) * (1 - u * 0.2)
        front.append(lambda cv, x=x, y=y, u=u: draw_peel(cv, x, y, rot=-560 * u))
    elif 2.85 <= t < 4.2:
        a = 1 - smooth(t, 3.6, 4.2)
        back.append(lambda cv, a=a: draw_peel(cv, 246, 0.0, rot=0.0, alpha=a))
    # The bump on landing.
    if 2.5 <= t < 3.0:
        a = 1 - smooth(t, 2.55, 3.0)
        front.append(lambda cv, a=a: (dust(cv, SLIP_X - 44, -22, 20 + 12 * (1 - a), alpha=a, seed=3),
                                      dust(cv, SLIP_X + 96, -20, 15 + 10 * (1 - a), alpha=a, seed=4)))
    # The marotte: out of his hand when he slips, up, down onto his head, and into his hand.
    held = dict(hand="front", angle=-14.0)
    if LOST <= t < BONK:
        u = (t - LOST) / (BONK - LOST)
        q = banana_body(LOST)
        g0 = to_scene(q, hand_at(q, "front"))
        g1 = (BONK_AT[0], BONK_AT[1] - MAR_R - (MAR_UP + MAR_R))        # ball down, on his hood
        pos = (lerp(g0[0], g1[0], u) - 46 * math.sin(math.pi * u) * (1 - u), lerp(g0[1], g1[1], u) - 104 * 4 * u * (1 - u))
        front.append(lambda cv, pos=pos, a=lerp(8.0, 540.0, u): draw_marotte(cv, pos[0], pos[1], a))
    elif BONK <= t < REGAINED:
        u = (t - BONK) / (REGAINED - BONK)
        q = banana_body(REGAINED)
        g0 = (BONK_AT[0], BONK_AT[1] - MAR_R - (MAR_UP + MAR_R))
        g1 = to_scene(q, hand_at(q, "front"))
        pos = (lerp(g0[0], g1[0], u) - 30 * math.sin(math.pi * u), lerp(g0[1], g1[1], u) - 46 * 4 * u * (1 - u))
        front.append(lambda cv, pos=pos, a=lerp(180.0, 346.0, u): draw_marotte(cv, pos[0], pos[1], a))
        if u < 0.35:
            a = 1 - u / 0.35
            front.append(lambda cv, a=a: star(cv, BONK_AT[0] - 6, BONK_AT[1] - 4, 10 + 12 * (1 - a), a, rot=20.0))
    elif REGAINED <= t:
        if t < 4.3:
            held["angle"] = -14 + 10 * math.exp(-5 * (t - REGAINED)) * math.cos(2 * math.pi * 3 * (t - REGAINED))
        elif t < 5.3:
            yak = math.sin(2 * math.pi * 4 * t)
            held.update(angle=-14 + 10 * yak, talk=abs(yak), spin=40 * yak)
        elif t < 6.3:
            held["angle"] = -14 + 6 * math.sin(2 * math.pi * 5 * t)
        elif t < 8.7:
            held["angle"] = -14 + 12 * math.sin(2 * math.pi * 2 * (t - 7.05)) * smooth(t, 6.9, 7.2)
        else:
            held["angle"] = lerp(-14.0, MAR_REST, smooth(t, 9.5, 9.95))
        p["marotte"] = held
        p["front_grip"] = "hold"
    if LOST <= t < REGAINED:
        p["marotte"] = None
    # Stars round his head.
    if 2.6 <= t < 4.3:
        a = smooth(t, 2.6, 2.8) * (1 - smooth(t, 4.0, 4.3))
        hx, hy = SLIP_X + HEAD[0], HEAD[1] + SEAT_DROP - 62
        for k in range(3):
            ph = 2 * math.pi * (k / 3 + 0.9 * (t - 2.6))
            sx_, sy_ = hx + 84 * math.cos(ph), hy + 20 * math.sin(ph)
            item = (lambda cv, sx_=sx_, sy_=sy_, a=a, k=k: star(cv, sx_, sy_, 12 + 2 * (k % 2), a, rot=80 * t + 40 * k))
            (back if math.sin(ph) < 0 else front).append(item)
    # Jingling at him: little notes from the marotte.
    if 4.3 <= t < 5.3:
        for k in range(2):
            ph = (t * 1.6 + k * 0.5) % 1.0
            front.append(lambda cv, ph=ph, k=k: art.note(cv, -40 - 22 * k - 10 * ph, -170 - 60 * ph, 15, VIO, LINE, alpha=1 - ph ** 2))
    # Confetti for the ta-da.
    if t >= 8.75:
        front.append(lambda cv: confetti(cv, t, 8.75, 0.0, alpha=1 - smooth(t, 9.6, 9.95)))
    p["front"], p["back"] = tuple(front), tuple(back)
    return p


def carried(t):
    """Picked up: legs kicking, arms waving, his marotte flailing, bells ringing, a nervous
    grin."""
    w = 2 * math.pi * t / 0.2
    s = math.sin(w)
    return dict(eyes="wide", mouth="grin", brows=(1.0, 1.0),
                front_hand=(-72.0, -148.0 + 9 * s), back_hand=(74.0, -148.0 - 9 * s),
                back_grip="open", marotte=dict(hand="front", angle=-12.0 + 14 * s), lean=3 * math.sin(w / 2),
                feet=((-20 + 7 * s, -12 - 7 * max(0.0, s)), (21 - 7 * s, -12 - 7 * max(0.0, -s))),
                toes=(-16 * max(0.0, s), -16 * max(0.0, -s)), cap_n=12 * s, cap_f=-12 * s, skirt=3 * s)


def falling(t):
    """Dropping through the air: arms up, eyes wide, the points of his hood streaming up and
    the hem of his tunic lifting."""
    w = 2 * math.pi * t / 0.12
    s = math.sin(w)
    return dict(eyes="wide", mouth="o", front_hand=(-70.0, -152.0 + 3 * s), back_hand=(72.0, -154.0 - 3 * s),
                back_grip="open", marotte=dict(hand="front", angle=-20.0 + 4 * s),
                feet=((-22.0, -9.0 + 2 * s), (22.0, -5.0 - 2 * s)), toes=(10.0, 8.0),
                cap_n=52.0 + 6 * s, cap_f=-52.0 - 6 * s, cap_m=34.0 + 4 * s, brows=(1.0, 1.0), flare=1.0 + 0.12 * s, collar=4 * s)


# ---- fishing
# The app draws the rod, its line and float, the pond and the catch, the same for every buddy:
# the rod's handle is in his hand at the grip of each clip (FISH_POINTS, saved in
# character.json), and it is drawn over him. His near arm is too short to reach across him to
# the rod, so he fishes with his far hand, the other on his hip, and his marotte hangs on his belt.
HOLD_GRIP = (56.0, -116.0)                 # the middle of his far hand while he waits, in the scene
REEL_GRIP = (50.0, -122.0)                 # and while he reels in: a little higher, and nearer to him
FISH_POINTS = {"fish_hold": {"grip": HOLD_GRIP}, "fish_reel": {"grip": REEL_GRIP}}


def from_scene(p, point):
    """Where a point of the scene is in the units of his upper body (those of front_hand and
    back_hand), for pose p: what render() does to him, undone."""
    q = {**BASE, **p}
    px, py = q["pivot"]
    x, y = turn(point[0] - q["x"], point[1] - q["y"], -q["lean"], (px, py))
    s = q["squash"]
    return (px + (x - px) / (1 + 0.6 * s), py + (y - py) / (1 - s) - q["crouch"])


def holding(p, side, point):
    """Where to put a wrist of pose p (its front_hand or back_hand) so that the middle of that
    hand is at `point` in the scene, however the rest of him moves."""
    q = {**BASE, **p}
    hx, hy = from_scene(q, point)
    wx, wy = hx, hy
    for _ in range(12):
        q[side + "_hand"] = (wx, wy)
        mx, my = arm_geo(q, side)[3]
        wx, wy = wx + hx - mx, wy + hy - my
    return (wx, wy)


def slow_blink(t, times):
    """A blink over three frames: half shut, shut, half shut."""
    for b in times:
        if b <= t < b + 0.1:
            return "closed"
        if b - 0.1 <= t < b or b + 0.1 <= t < b + 0.2:
            return "half"
    return None


def fish_hold(t):
    """Fishing, waiting for a bite: he stands as he always does, holding the rod out over the
    water in his far hand, the other hand on his hip, and watches the float. He breathes
    slowly, blinks now and then, and the points of his hood sway a little."""
    breath = math.sin(2 * math.pi * t / 2.0)
    sway = math.sin(2 * math.pi * t / 4.0)
    p = dict(SWAP, front_hand=HIP_F, front_grip="fist", back_grip="hold", back_elbow=1.0,
             eyes=slow_blink(t, (1.15, 3.15)) or "open", look=(0.75, 0.55), lid=0.12, face=(3.0, 1.5),
             mouth="smirk", tilt=3.0 + 1.5 * sway, nod=1.5 + breath, squash=0.008 * breath,
             cap_n=4.0 * math.sin(2 * math.pi * (t / 4.0 + 0.2)), cap_m=3.0 * sway, cap_f=-4.0 * math.sin(2 * math.pi * (t / 4.0 + 0.45)))
    p["back_hand"] = holding(p, "back", HOLD_GRIP)
    return p


def fish_reel(t):
    """Reeling in a catch: he leans back, braced, his eyes squeezed shut and his teeth set,
    and hauls on the rod in small tugs, his other arm out behind him. (His bells do not glint:
    on tugs this small and quick a glint would only be a speck.)"""
    u = (t / 0.4) % 1.0
    pull = smooth(u, 0.0, 0.3) * (1 - smooth(u, 0.3, 1.0))      # a quick tug, and easing off
    p = dict(SWAP, lean=-5.0 - 2.5 * pull, crouch=5.0 + 2.0 * pull, tilt=-4.0 - 2.0 * pull, nod=1.0, ring=False,
             eyes="squint", mouth="grit", frown=1.0, brows=(-0.3, -0.3),
             back_grip="hold", back_elbow=1.0, front_grip="open", front_elbow=1.0,
             front_hand=(-80.0 - 4 * pull, -122.0 - 6 * pull),
             feet=((-30.0, 0.0), (22.0, 0.0)))
    p["back_hand"] = holding(p, "back", REEL_GRIP)
    return p


def prepare(poses, fps, loops):
    """Follow-through: the points of the hood, the ruff and the hem of the tunic swing after
    his movements, and the bells glint while they swing fast enough to ring (unless the pose
    says ring=False)."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    vl = art.motion(poses, "lean", fps, loops)
    vt = art.motion(poses, "tilt", fps, loops)
    for i, (p, a, b, c, d) in enumerate(zip(poses, vx, vy, vl, vt)):
        p["_vx"], p["_vy"], p["_vr"] = a, b, c + d
        p["_i"] = i

    def target(base, k_v, most=64.0):
        return lambda p, i: clamp(p.get(base, 0.0) + 0.05 * p["_vx"] + k_v * p["_vy"] - 0.16 * p["_vr"] - 0.5 * p.get("tilt", 0.0),
                                  -most, most)
    springs = {
        "cap_n": (target("cap_n", 0.07), 2.4, 0.24),
        "cap_m": (target("cap_m", 0.05), 2.0, 0.24),
        "cap_f": (target("cap_f", -0.07), 2.8, 0.24),
        "collar": (lambda p, i: clamp(p.get("collar", 0.0) - 0.04 * p["_vr"] + 0.02 * p["_vx"], -12.0, 12.0), 3.0, 0.3),
        "skirt": (lambda p, i: clamp(p.get("skirt", 0.0) - 0.03 * p["_vx"] + 0.02 * p["_vr"], -8.0, 8.0), 2.6, 0.3),
        "flare": (lambda p, i: clamp(p.get("flare", 0.0) + 0.0022 * p["_vy"], -0.3, 1.2), 3.0, 0.4),
    }
    out = art.follow(poses, fps, loops, springs)
    speeds = [abs(a) + abs(b) + abs(c) for a, b, c in zip(art.motion(out, "cap_n", fps, loops), art.motion(out, "cap_m", fps, loops),
                                                          art.motion(out, "cap_f", fps, loops))]
    for p, s in zip(out, speeds):
        p["_jingle"] = clamp((s - 170.0) / 260.0) if p.get("ring", True) else 0.0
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
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
}

SHOWCASE = [
    # The picture in the README (docs/jester.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.1, None),
    ("Jingle Jig (every dance move)", "dance", 0.25, (240, 190, 70)),
    ("Juggling Act", "dance_juggling_act", 0.65, (130, 90, 220)),
    ("Cartwheels", "dance_cartwheels", 0.72, (230, 70, 90)),
    ("Banana Slip", "dance_banana_slip", 2.25, (250, 210, 90)),
    ("Puppet show", "sit", 1.1, None),
    ("Napping", "sleep", 2.0, None),
]


def still(out, moments, density=1.5, paper=(44, 46, 84)):
    """Saves moments of clips ("idle:2.7", or "stand" for him standing still) side by side as
    one picture, for a quick look while changing things."""
    tiles, cache = [], {}
    for moment in moments:
        if moment == "stand":
            pose = {}
        else:
            key, _, at = moment.partition(":")
            _, clip, seconds, fps, _ = CLIPS[key]
            if key not in cache:
                cache[key] = prepare([clip(i / fps) for i in range(max(1, int(round(seconds * fps))))], fps, True)
            pose = cache[key][min(len(cache[key]) - 1, int(round(float(at or 0) * fps)))]
        tiles.append(Image.fromarray(render(pose, density), "RGBA"))
    boxes = [tile.getbbox() or (0, 0, 1, 1) for tile in tiles]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    page = Image.new("RGBA", (sum(b[2] - b[0] + 16 for b in boxes), bottom - top + 16), paper + (255,))
    x = 8
    for tile, b in zip(tiles, boxes):
        page.alpha_composite(tile.crop((b[0], top, b[2], bottom)), (x, 8))
        x += b[2] - b[0] + 16
    page.save(out)
    print(f"{out}: {page.width}x{page.height}")


def main():
    args = sys.argv[1:]
    if "--showcase" in args:
        art.showcase(PACK.parent.parent / "docs" / "jester.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--still" in args:
        rest = args[args.index("--still") + 1:]
        still(rest[0], rest[1:] or ["stand"])
        return
    only = [a for a in args if not a.startswith("--")]
    art.build_pack(PACK, "Jester", CLIPS, render, VIEW, DENSITY, {}, 200, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in args else None, points=FISH_POINTS)
    # The app draws the idle clip HEIGHT pixels tall (the hood's points and a hop included), which
    # makes Jester standing still about 200 pixels: the size he has always been.
    manifest_path = PACK / "character.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest["height"] != HEIGHT:
        manifest["height"] = HEIGHT
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
