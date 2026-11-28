#!/usr/bin/env python3
"""Draws Gorilla, the big gentle gorilla, and builds every animation in its pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, every frame, on dark and light
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/gorilla.png, the picture in the README
    python3 make_frames.py --preview OUT   # draws a few poses side by side into OUT (a .png)

Gorilla is an original character made for Buddy Studio Desktop: a big, gentle, friendly chibi
gorilla. Its fur is charcoal black, with a silver saddle on its back (it is a silverback), and
its face, chest, palms and soles are a lighter grey. It has a broad flat nose, a heavy brow over
kind brown eyes, a wide mouth, little round ears, a tuft on top of its head, and big strong
arms, longer than its legs, so it stands on its knuckles. It likes bananas. Nothing here
starts from a picture: every frame is drawn by this script, with the drawing tools in
tools/chibi_art.py.

Each clip is a function of time that returns a pose; render() draws a pose. The tuft on its
head follows its movements on a spring. Dark fur vanishes on a dark desktop, so every furry
part has a band of cool light along its lit edge and a fainter one along the other, and parts
cast soft shadows on the parts behind them.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import json
import math
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
ROOT = PACK.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bend, bump, clamp, lerp, mix, oval, ramp, smooth, spline, turn  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (24, 21, 33)                       # the outline: a deep blue-black
FUR, FUR_SHADE, FUR_DEEP = (62, 61, 73), (42, 41, 52), (28, 27, 36)
FUR_LIGHT = (146, 150, 180)               # the band of light along its lit edge
FUR_KICK = (100, 104, 136)                # the fainter band along the other edge
FUR_SHEEN = (98, 98, 118)                 # strands of fur catching the light
SILVER, SILVER_SHADE, SILVER_LIGHT = (188, 190, 206), (140, 142, 164), (232, 234, 244)
SKIN, SKIN_SHADE, SKIN_LIGHT = (156, 147, 156), (122, 113, 128), (196, 188, 196)
SKIN_DARK, SKIN_DARK_SHADE = (100, 93, 108), (76, 70, 86)       # the backs of its hands and feet
BROW, BROW_LIGHT = (112, 103, 118), (150, 142, 154)
NOSE, NOSE_LIGHT, NOSTRIL = (90, 82, 98), (134, 126, 140), (34, 26, 38)
IRIS, IRIS_DARK, IRIS_GLOW = (138, 82, 44), (66, 36, 22), (214, 150, 86)
MOUTH_IN, TONGUE, TEETH = (112, 38, 56), (236, 120, 134), (252, 248, 238)
BLUSH = (238, 128, 146)
BANANA, BANANA_SHADE, BANANA_LIGHT, BANANA_TIP = (255, 214, 66), (230, 160, 40), (255, 242, 168), (104, 72, 42)
FRUIT, FRUIT_SHADE = (255, 246, 212), (238, 216, 160)
VINE, VINE_SHADE, VINE_LIGHT = (100, 140, 62), (68, 102, 46), (156, 196, 100)
LEAF, LEAF_SHADE, LEAF_LIGHT, LEAF_VEIN = (110, 182, 76), (70, 132, 54), (178, 226, 124), (60, 112, 48)
BOOM, BOOM_EDGE = (255, 236, 160), (212, 120, 44)
DUST, DUST_LINE, DUST_SHADE = (234, 222, 202), (152, 130, 114), (212, 198, 178)
SPARK = (255, 246, 196)

LW = 3.0                                  # how far the outline stands out round a part, in units

# ---------------------------------------------------------------- the figure (units; feet at 0, 0)
# x = 0 runs up the middle of it, y = 0 is the floor, and negative y is up. Its body is posed in
# three dimensions, roughly: a point of it is so far forward, up and out to its left (the far
# side) from the middle of its hips, standing upright; the body bends forward `pitch` degrees
# about its hips, and we see it from `yaw` degrees round to its right (0 face on, 90 side on).
THIGH, SHIN = 30.0, 27.0
UPPER, FORE = 52.0, 50.0                  # its arms: much longer than its legs
HAND_OFF = 15.0                           # from the wrist to the middle of the hand
SHOULDER = (4.0, 96.0, 56.0)              # forward, up, out to the side
HIP_JOINT = (2.0, -2.0, 26.0)
NECK = (14.0, 108.0)
HEAD_UP = 50.0                            # from the neck up to the middle of the head
HEAD_LEAN = 0.7                           # how much the head goes forward as the body bends over

# The body, standing upright and seen from the side we see it from: big shoulders, a round
# belly, the back on the left. (0, 0) is the middle of the hips.
TORSO = [(-4, -132), (28, -128), (52, -114), (66, -92), (67, -62), (60, -30), (48, -2), (28, 18), (0, 24),
         (-28, 18), (-50, 2), (-62, -26), (-70, -62), (-68, -96), (-52, -120), (-30, -131)]

BASE = dict(
    x=0.0, y=0.0, flip=False,             # the whole figure moved (or turned round)
    rot=0.0, rot_about=(0.0, 0.0),        # the whole figure turned (degrees) about a point
    hip=(0.0, -62.0),                     # where the middle of its hips is
    pitch=0.0,                            # degrees its body bends forward (50 on its knuckles)
    yaw=48.0,                             # degrees its body is turned to our right (90: side on)
    roll=0.0,                             # degrees its body leans over to the right
    squash=0.0,                           # positive: shorter and wider
    turn=0.35,                            # which way its face looks: -1 left, 0 at us, 1 right
    tilt=0.0, nod=0.0, head=(0.0, 0.0),   # its head tipped (degrees), dropped, and moved
    eyes="open", look=(0.0, 0.0),         # look moves the eyes a little, -1 to 1 each way
    brows=0.0, worry=0.0,                 # brows raised (negative: lowered), and their inner ends up
    mouth="smile", cheeks=0.0, blush=0.5, # cheeks: puffed out (chewing), 0 to 1
    near_hand=None, far_hand=None,        # where the middle of each hand goes (None: hanging)
    near_grip="relaxed", far_grip="relaxed",
    near_angle=None, far_angle=None,      # which way the fingers point (degrees; None: along the arm)
    near_elbow=1, far_elbow=1,            # which way the elbows bend (1 or -1)
    far_front=False,                      # its far arm in front of its body
    far_hand_over=False,                  # its far hand over its near hand and what that holds
    near_over=False,                      # its near arm in front of its head
    near_foot=(-24.0, 0.0), far_foot=(26.0, -2.0),
    near_toe=0.0, far_toe=0.0,            # feet tipped (degrees; negative lifts the toes)
    legs_out=False,                       # sitting with its legs out in front of it, soles to us
    tuft=0.0,                             # the tuft on its head swinging (a spring)
    near_item=None, far_item=None,        # draw(cv, x, y, angle): something held in a hand
    sweat=0.0,                            # a bead of sweat by its head, 0 to 1
    props=(), front=(), back=(),          # more to draw: with it (in its own units), in front, behind
)

VIEW = (-380.0, -600.0, 760.0, 640.0)     # left, top, width, height of the scene, in units
DENSITY = 0.95                            # saved pixels per unit
HEIGHT = 172                              # how tall it is on screen standing on its knuckles, at 100%


# ---------------------------------------------------------------- where its joints are
def body_point(p, f, u, s=0.0):
    """Where a point of its body (forward, up, out to its far side, from the middle of its hips
    standing upright) is in the picture, for pose p."""
    q = p["squash"]
    f, u, s = f * (1 + 0.5 * q), u * (1 - q), s * (1 + 0.5 * q)
    ph, th = math.radians(p["pitch"]), math.radians(p["yaw"])
    f2 = f * math.cos(ph) + u * math.sin(ph)
    u2 = u * math.cos(ph) - f * math.sin(ph)
    hx, hy = p["hip"]
    return turn(hx + f2 * math.sin(th) + s * math.cos(th), hy - u2, p["roll"], (hx, hy))


def torso_turn(p):
    """How far the outline of the body is turned in the picture (degrees) and how much its
    length is foreshortened, for how far it bends forward and is turned."""
    ph, th = math.radians(p["pitch"]), math.radians(p["yaw"])
    a, b = math.sin(ph) * math.sin(th), math.cos(ph)
    return math.degrees(math.atan2(a, b)), math.hypot(a, b)


def rig(p):
    """Where its joints are: shoulders, hips and the middle of its head."""
    sf, su, ss = SHOULDER
    hf, hu, hs = HIP_JOINT
    nx, ny = body_point(p, NECK[0], NECK[1])
    dx, dy = turn(2.0, -HEAD_UP, HEAD_LEAN * p["pitch"] + 0.5 * p["roll"])
    hx, hy = nx + dx + p["head"][0], ny + dy + p["nod"] + p["head"][1]
    return dict(near_shoulder=body_point(p, sf, su, -ss), far_shoulder=body_point(p, sf, su, ss),
                near_hip=body_point(p, hf, hu, -hs), far_hip=body_point(p, hf, hu, hs), head=(hx, hy))


# ---------------------------------------------------------------- drawing helpers
def union(masks):
    out = None
    for m in masks:
        if m.empty:
            continue
        out = m if out is None else out | m
    return out if out is not None else art.Mask(np.zeros((0, 0), np.uint8), 0, 0)


def outlined(cv, shapes, colour, width=LW, line=LINE):
    """Shapes that belong together, filled as one, with one outline round the lot. Returns
    the mask of the whole."""
    for pts in shapes:
        cv.stroke(pts, line, 2 * width, closed=True)
    m = union([cv.mask(pts) for pts in shapes])
    cv.paint(m, colour)
    return m


def edge(cv, m, colour, direction, depth=2.4, inset=1.0, alpha=0.8):
    """A band of colour just inside the edge of a shape that faces `direction` (a unit vector
    in the picture)."""
    dx, dy = direction
    k = cv.units(1.0)
    inner = m.moved(-dx * inset * k, -dy * inset * k)
    band = (m & inner) - m.moved(-dx * (inset + depth) * k, -dy * (inset + depth) * k)
    cv.paint(band, colour, alpha)


def fur_light(cv, m, depth=2.8, kick=2.0, alpha=0.9):
    """The two bands of light on dark fur: the cool rim on the lit side (upper right), and a
    fainter one on the far side, so its outline shows on a dark desktop too."""
    lx, ly = cv.light
    edge(cv, m, FUR_LIGHT, (lx, ly), depth, 1.0, alpha)
    edge(cv, m, FUR_KICK, (-0.85, 0.53), kick, 1.0, alpha * 0.75)


def fur_shade(cv, m, depth=14.0, soft=3.0):
    cv.shade(m, FUR_SHADE, depth=depth, soft=soft)


def strands(cv, m, strokes, colour, width=2.4, alpha=0.7):
    """Short tapered strokes of fur, kept inside the mask."""
    old = cv.clip
    cv.clip = m
    for pts in strokes:
        cv.brush(spline(pts, closed=False, n=5) if len(pts) > 2 else pts, colour, width, 0.4, taper=0.2, taper_end=0.6,
                 alpha=alpha)
    cv.clip = old


def fur_marks(cv, m, marks, colour, alpha=0.7, width=2.6):
    """Little clumps of fur, kept inside the mask: each mark is (x, y, the way the hair lies
    in degrees, how long), drawn as two short curved strokes side by side."""
    old = cv.clip
    cv.clip = m
    for x, y, angle, length in marks:
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        for k, side in ((0, -1.0), (1, 1.0)):
            ox, oy = x + vx * side * length * 0.22, y + vy * side * length * 0.22
            pts = [(ox - ux * length * 0.5, oy - uy * length * 0.5),
                   (ox + vx * side * length * 0.12, oy + vy * side * length * 0.12),
                   (ox + ux * length * 0.5 + vx * side * length * 0.05, oy + uy * length * 0.5 + vy * side * length * 0.05)]
            cv.brush(spline(pts, closed=False, n=5), colour, width * (1.0 if k else 0.8), 0.3, taper=0.15, taper_end=0.7,
                     alpha=alpha)
    cv.clip = old


def cast(cv, m, dx=-3.0, dy=6.0, blur=4.0, alpha=0.5, colour=FUR_DEEP):
    """The soft shadow a part casts on whatever is already drawn behind it (down and to the
    left, away from the light)."""
    if m.empty:
        return
    sh = m.moved(cv.units(dx), cv.units(dy)).blurred(cv.units(blur))
    h, w = sh.a.shape
    x0, y0 = max(0, sh.x0), max(0, sh.y0)
    x1, y1 = min(cv.W, sh.x0 + w), min(cv.H, sh.y0 + h)
    if x1 <= x0 or y1 <= y0:
        return
    under = np.array(cv.img.crop((x0, y0, x1, y1)))[..., 3]
    cv.paint(sh & art.Mask(under, x0, y0), colour, alpha)


def resample(points, step):
    """The points of a closed outline, spaced `step` units apart along it."""
    p = np.array(points + points[:1], float)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    n = max(8, int(s[-1] / step))
    at = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(at, s, p[:, 0]), np.interp(at, s, p[:, 1])], 1), s[-1]


def tufted(points, tufts, step=1.5):
    """A closed outline with tufts of fur standing out of it. Each tuft is (where along the
    outline, 0 to 1; how wide, in units; how tall; how far its tip leans along the outline)."""
    pts, total = resample(points, step)
    n = len(pts)
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    tangent = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-9)
    normal = np.stack([tangent[:, 1], -tangent[:, 0]], 1) * (1 if area > 0 else -1)
    out = pts.copy()
    s = np.arange(n) * (total / n)
    for at, width, height, lean in tufts:
        centre = (at % 1.0) * total
        d = (s - centre + total / 2) % total - total / 2
        u = np.clip(1 - np.abs(d) / (width / 2), 0, 1) ** 1.6
        out += normal * (height * u)[:, None] + tangent * (lean * height * u)[:, None]
    return [tuple(q) for q in out]


def tube(points, profile, caps=True):
    """A soft tube along the points (a smooth curve through them), its width along its length
    given by `profile`: (u, width) pairs, u from 0 at its start to 1 at its end."""
    path = np.array(spline(points, closed=False, n=10) if len(points) > 2 else points, float)
    if len(path) == 2:
        path = np.stack([np.linspace(path[0, 0], path[1, 0], 12), np.linspace(path[0, 1], path[1, 1], 12)], 1)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    u = s / max(s[-1], 1e-6)
    us, ws = zip(*profile)
    width = np.interp(u, us, ws)
    d = np.gradient(path, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    left = path + nrm * (width / 2)[:, None]
    right = path - nrm * (width / 2)[:, None]
    out = [tuple(q) for q in left]
    if caps:                                  # a round end
        a0 = math.atan2(nrm[-1, 1], nrm[-1, 0])
        r = width[-1] / 2
        out += [(path[-1, 0] + r * math.cos(a0 - math.pi * k / 8), path[-1, 1] + r * math.sin(a0 - math.pi * k / 8)) for k in range(1, 8)]
    out += [tuple(q) for q in right[::-1]]
    if caps:
        a0 = math.atan2(-nrm[0, 1], -nrm[0, 0])
        r = width[0] / 2
        out += [(path[0, 0] + r * math.cos(a0 - math.pi * k / 8), path[0, 1] + r * math.sin(a0 - math.pi * k / 8)) for k in range(1, 8)]
    return out


def towards(a, b, d):
    """The point `d` units from a towards b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    return (a[0] + dx / n * d, a[1] + dy / n * d)


def angle_of(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def turned(points, degrees, about):
    return [turn(x, y, degrees, about) for x, y in points]


# ---------------------------------------------------------------- hands and feet
def draw_hand(cv, x, y, angle, kind, near=True):
    """A big hand at (x, y), its fingers pointing along `angle` (degrees; 90 is straight down).
    knuckle: curled up with its knuckles on the floor; fist; hold (round something); open (the
    palm to us, fingers spread); back (the back of it to us, fingers a little curled, as for
    drumming); relaxed (hanging, fingers loosely curled)."""
    cv.push(rotate=angle, about=(x, y))
    s = 1.0 if near else -1.0               # which side the thumb is on (the near hand's is on top)
    dark = SKIN_DARK if near else mix(SKIN_DARK, SKIN_DARK_SHADE, 0.35)
    light = SKIN if near else mix(SKIN, SKIN_SHADE, 0.3)
    if kind in ("knuckle", "fist", "hold"):
        # The fist: the back of the hand, the curled fingers, the thumb along its side.
        body = spline([(x - 14, y - 15), (x + 6, y - 16), (x + 15, y - 11), (x + 18, y), (x + 15, y + 11), (x + 6, y + 16),
                       (x - 14, y + 15), (x - 17, y)], n=6)
        m = outlined(cv, [body], dark, 2.6)
        cv.shade(m, SKIN_DARK_SHADE, depth=8, soft=1.5)
        # The fingers, curled under: pads of lighter skin across the end, with creases.
        pads = cv.mask(oval(x + 13, y, 6, 15.5, n=30)) & m
        cv.paint(pads, light)
        cv.shade(pads, SKIN_SHADE, depth=3)
        for k in (-1, 0, 1):
            yy = y + k * 7.6
            cv.stroke([(x + 6, yy), (x + 18, yy)], LINE, 1.6, alpha=0.85)
        thumb = spline([(x - 10, y - s * 13), (x + 2, y - s * 17), (x + 10, y - s * 15), (x + 7, y - s * 10), (x - 6, y - s * 9)], n=5)
        tm = outlined(cv, [thumb], dark, 2.0)
        cv.shade(tm, SKIN_DARK_SHADE, depth=3)
        if kind == "knuckle":
            cv.paint(cv.mask([(x + 16, y - 18), (x + 22, y - 18), (x + 22, y + 18), (x + 16, y + 18)]) & m, mix(light, SKIN_SHADE, 0.4))
    elif kind in ("open", "back"):
        palm_col = light if kind == "open" else dark
        fingers = []
        for k, (dy, ln) in enumerate(((-9.5, 15), (-3, 17), (3.5, 16.5), (10, 13))):
            a = math.radians(dy * 1.2 * (1 if kind == "open" else 0.6))
            bx, by = x + 9, y + dy
            tip = (bx + ln * math.cos(a), by + ln * math.sin(a))
            if kind == "back":
                tip = (bx + ln * 0.8 * math.cos(a), by + ln * 0.8 * math.sin(a) + 2)
            fingers.append(tube([(bx, by), tip], [(0, 7.2), (1, 6.6)]))
        thumb_tip = (x + 6, y - s * 22) if kind == "open" else (x + 8, y - s * 17)
        fingers.append(tube([(x - 4, y - s * 9), thumb_tip], [(0, 8.5), (1, 7.0)]))
        palm = spline([(x - 13, y - 13), (x + 6, y - 14), (x + 12, y - 6), (x + 12, y + 8), (x + 5, y + 14), (x - 13, y + 13),
                       (x - 16, y)], n=6)
        m = outlined(cv, fingers + [palm], palm_col, 2.4)
        cv.shade(m, SKIN_SHADE if kind == "open" else SKIN_DARK_SHADE, depth=6, soft=1.2)
        if kind == "open":
            cv.stroke(spline([(x - 6, y - 8), (x + 1, y - 1), (x + 3, y + 8)], closed=False, n=4), SKIN_SHADE, 1.8)
        else:
            for k in (-1, 0, 1):
                cv.stroke([(x + 6, y + k * 6.5 - 1), (x + 10, y + k * 6.5 - 1)], LINE, 1.4, alpha=0.6)
    else:                                       # relaxed: a mitten, fingers loosely curled
        body = spline([(x - 14, y - 14), (x + 8, y - 15), (x + 19, y - 8), (x + 21, y + 3), (x + 14, y + 13), (x - 14, y + 14),
                       (x - 17, y)], n=6)
        m = outlined(cv, [body], dark, 2.6)
        cv.shade(m, SKIN_DARK_SHADE, depth=7, soft=1.5)
        cv.paint(cv.mask(oval(x + 12, y + 5, 9, 9, n=24)) & m, light, 0.9)
        for k in (-1, 0, 1):
            cv.stroke([(x + 10, y + k * 6.5 - 2), (x + 19, y + k * 6.0)], LINE, 1.5, alpha=0.75)
    cv.pop()


def draw_foot(cv, x, y, toe=0.0, near=True):
    """A big flat foot, standing: the heel at (x, y) and the toes pointing right, the lighter
    sole along its bottom. `toe` tips it about the heel."""
    cv.push(rotate=toe, about=(x, y))
    dark = SKIN_DARK if near else mix(SKIN_DARK, SKIN_DARK_SHADE, 0.4)
    top = spline([(x - 4, y - 2), (x - 2, y - 17), (x + 14, y - 22), (x + 32, y - 17), (x + 44, y - 10), (x + 48, y - 2),
                  (x + 40, y + 1), (x + 6, y + 1)], n=6)
    m = outlined(cv, [top], dark, 2.6)
    cv.shade(m, SKIN_DARK_SHADE, depth=6, soft=1.2)
    cv.paint(cv.mask([(x - 8, y - 5), (x + 52, y - 5), (x + 52, y + 4), (x - 8, y + 4)]) & m, SKIN if near else SKIN_SHADE)
    for tx in (31, 38):
        cv.stroke([(x + tx, y - 13 + (tx - 31) * 0.5), (x + tx + 3, y - 4)], LINE, 1.5, alpha=0.75)
    cv.pop()


def draw_sole(cv, x, y, angle=0.0, near=True):
    """A foot seen from underneath (sitting with its legs out): the light sole, toes up, with
    pads, and the big toe on the inside."""
    cv.push(rotate=angle, about=(x, y))
    s = 1.0 if near else -1.0               # which side the big toe is on
    back = mix(SKIN_DARK, SKIN_DARK_SHADE, 0.0 if near else 0.4)
    rim = spline([(x - 17, y + 16), (x - 20, y - 6), (x - 14, y - 24), (x, y - 30), (x + 14, y - 24), (x + 20, y - 6),
                  (x + 17, y + 16), (x, y + 22)], n=6)
    toes = [oval(x + dx, y - 27 + abs(dx) * 0.25, 6.0, 6.5, n=20) for dx in (-12.5, -4.5, 3.5)]
    big = oval(x + s * 15, y - 16, 7.5, 9.0, -s * 25, n=20)
    m = outlined(cv, [rim] + toes + [big], back, 2.6)
    sole = cv.mask(spline([(x - 13, y + 13), (x - 15, y - 6), (x - 9, y - 19), (x + 3, y - 21), (x + 12, y - 15), (x + 14, y - 2),
                           (x + 12, y + 14), (x, y + 18)], n=6))
    cv.paint(sole, SKIN if near else mix(SKIN, SKIN_SHADE, 0.3))
    cv.shade(sole, SKIN_SHADE, depth=5, soft=1.2)
    for t in toes + [big]:
        pm = cv.mask(t)
        cv.paint(pm, SKIN_LIGHT if near else SKIN)
        cv.shade(pm, SKIN_SHADE, depth=2.5)
    cv.stroke(spline([(x - 9, y + 2), (x, y + 5), (x + 9, y + 2)], closed=False, n=4), SKIN_SHADE, 1.8)
    cv.pop()


# ---------------------------------------------------------------- arms and legs
def arm_geometry(shoulder, hand, angle, outward):
    """Where the elbow, wrist and hand go for a hand wanted at `hand`, its fingers pointing
    along `angle` (None: on along the forearm)."""
    if angle is None:
        guess = towards(hand, shoulder, HAND_OFF)
        elbow, wrist = bend(shoulder, UPPER, FORE, guess, outward)
        angle = angle_of(elbow, wrist)
    a = math.radians(angle)
    target = (hand[0] - HAND_OFF * math.cos(a), hand[1] - HAND_OFF * math.sin(a))
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward)
    return elbow, wrist, (wrist[0] + HAND_OFF * math.cos(a), wrist[1] + HAND_OFF * math.sin(a)), angle


def hang(side, shoulder):
    """Where a hand hangs when it is doing nothing: down beside it, a little out."""
    sx, sy = shoulder
    return (sx - 10, sy + 110) if side == "near" else (sx + 20, sy + 106)


def arm_shapes(shoulder, elbow, wrist):
    """The outline of an arm: a big round shoulder, a thick upper arm, a thicker forearm,
    and the long hair at the back of the elbow."""
    upper = tube([shoulder, elbow], [(0, 46), (1, 34)])
    fore = tube([elbow, wrist], [(0, 35), (0.35, 40), (1, 31)])
    a = angle_of(shoulder, elbow)
    cap = oval(*towards(shoulder, elbow, 8), 31, 26, a, n=36)
    # A tuft of hair at the elbow, on the outside of the bend.
    ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
    fx, fy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    side = 1.0 if (ux * fy - uy * fx) > 0 else -1.0
    out_x, out_y = -uy * side, ux * side               # pointing away from the inside of the bend
    ex, ey = elbow
    tip = (ex + out_x * 21 - ux * 4, ey + out_y * 21 - uy * 4)
    tuft = spline([(ex + ux * 14 + out_x * 13, ey + uy * 14 + out_y * 13), tip, (ex - ux * 10 + out_x * 12, ey - uy * 10 + out_y * 12),
                   (ex, ey)], n=5)
    return [upper, fore, cap, tuft]


def draw_arm(cv, p, side, r, shadow=True):
    near = side == "near"
    shoulder = r[side + "_shoulder"]
    hand = p[side + "_hand"] or hang(side, shoulder)
    elbow, wrist, hand_at, angle = arm_geometry(shoulder, hand, p[side + "_angle"], p[side + "_elbow"])
    grip = p[side + "_grip"]
    item = p[side + "_item"]
    shapes = arm_shapes(shoulder, elbow, wrist)
    if shadow and near:
        cast(cv, union([cv.mask(s) for s in shapes]), alpha=0.55)
    draw_hand(cv, hand_at[0], hand_at[1], angle, grip, near)
    colour = FUR if near else mix(FUR, FUR_SHADE, 0.35)
    m = outlined(cv, shapes, colour)
    fur_shade(cv, m, depth=13)
    if near:
        fur_light(cv, m)
        # Clumps of fur: on the forearm the hair runs up towards the elbow.
        fa = angle_of(wrist, elbow)
        ua = angle_of(elbow, shoulder)
        marks = [(*towards(elbow, wrist, 16), fa, 14), (*towards(elbow, wrist, 34), fa, 13), (*towards(shoulder, elbow, 22), ua + 180, 14)]
        fur_marks(cv, m, marks, FUR_SHEEN, 0.75)
    else:
        edge(cv, m, FUR_KICK, cv.light, 2.2, 1.0, 0.55)
    if item is not None:                     # what it holds goes over its arm, its fingers round it
        item(cv, hand_at[0], hand_at[1], angle)
        draw_hand(cv, hand_at[0], hand_at[1], angle, grip, near)
    return hand_at[0], hand_at[1], angle


def leg_geometry(hip, foot):
    """Where the knee and the ankle go for a foot standing at `foot` (the knee bends forward)."""
    ankle = (foot[0] + 8, foot[1] - 12)
    knee, ankle = bend(hip, THIGH, SHIN, ankle, outward=-1)
    return knee, ankle


def draw_leg(cv, p, side, r):
    near = side == "near"
    hip = r[side + "_hip"]
    foot = p[side + "_foot"]
    colour = FUR if near else mix(FUR, FUR_SHADE, 0.4)
    if p["legs_out"]:
        # Sitting: the leg runs out towards us and the sole of the foot faces us.
        knee = lerp(hip[0], foot[0], 0.5) + 2, lerp(hip[1], foot[1], 0.5) - 8
        shapes = [tube([hip, knee, (foot[0] - 2, foot[1] + 8)], [(0, 40), (0.5, 33), (1, 28)])]
        m = outlined(cv, shapes, colour)
        fur_shade(cv, m, depth=12)
        if near:
            fur_light(cv, m)
        else:
            edge(cv, m, FUR_KICK, cv.light, 2.2, 1.0, 0.55)
        draw_sole(cv, foot[0], foot[1], p[side + "_toe"], near)
        return
    knee, ankle = leg_geometry(hip, foot)
    draw_foot(cv, foot[0], foot[1], p[side + "_toe"], near)
    shapes = [tube([hip, knee, ankle], [(0, 38), (0.5, 31), (1, 27)]),
              tufted(oval(ankle[0], ankle[1] - 2, 17, 11, n=28), [(0.25, 8, 4, 0.3), (0.4, 8, 4, 0.3)])]
    m = outlined(cv, shapes, colour)
    fur_shade(cv, m, depth=12)
    if near:
        hx, hy = towards(hip, knee, 6)
        cv.paint(cv.mask(oval(hx - 9, hy - 4, 15, 13, n=24)).blurred(cv.units(3)) & m, SILVER_SHADE, 0.55)
        fur_light(cv, m)
    else:
        edge(cv, m, FUR_KICK, cv.light, 2.2, 1.0, 0.55)


# ---------------------------------------------------------------- the body
def chest_x(p):
    """How far right of the middle of its body its chest is, for the way it is turned."""
    return 34 * math.sin(math.radians(p["yaw"])) - 2


def draw_torso(cv, p):
    ang, k = torso_turn(p)
    hx, hy = p["hip"]
    q = p["squash"]
    cv.push(rotate=ang + p["roll"], about=(hx, hy), scale=(1 + 0.5 * q, k * (1 - q)))
    pts = [(hx + x, hy + y) for x, y in TORSO]
    outline = tufted(spline(pts, n=8), [(0.76, 12, 3.5, 0.7), (0.80, 12, 3.5, 0.7), (0.84, 12, 3.5, 0.7), (0.57, 12, 3.5, -0.7),
                                        (0.61, 12, 3.5, -0.7)])
    m = outlined(cv, [outline], FUR, 3.2)
    cx = hx + chest_x(p)
    # A rounder, softer belly.
    cv.soft(m, oval(cx + 8, hy - 30, 46, 34), mix(FUR, FUR_SHEEN, 0.45), blur=9, alpha=0.8)
    fur_shade(cv, m, depth=24, soft=5)
    # The silver saddle: a band along its back, from behind the shoulders down to the rump,
    # broadest in the small of the back, with a ragged edge where it meets the black. The more
    # it bends over, the more of its back we see.
    show = 0.45 + 0.55 * clamp(p["pitch"] / 55.0)
    back = [(hx + x, hy + y) for x, y in ((-40, -126), (-60, -108), (-70, -78), (-67, -46), (-58, -18), (-44, 2))]
    path = spline(back, closed=False, n=8)
    inner = []
    count = len(path) - 1
    for i in range(count, -1, -1):
        x, y = path[i]
        u = i / count
        depth = 26 * show * math.sin(math.pi * (0.06 + 0.88 * u)) ** 0.8
        # Clumps of silver hair pointing down into the black, every few units.
        spike = 9 * show * max(0.0, math.sin(math.pi * 9 * u)) ** 3
        inner.append((x + depth + spike, y + spike * 0.45))
    saddle = cv.mask(path + inner) & m
    cv.paint(saddle.blurred(cv.units(1.2)) & saddle, SILVER)
    cv.gradient(saddle, SILVER, SILVER_SHADE, (hx - 70, hy - 60), (hx - 40, hy - 60), alpha=0.6)
    edge(cv, saddle, SILVER_LIGHT, (-0.8, -0.6), 3.0, 1.2, 0.9)
    strands(cv, saddle, [[(hx - 60, hy - 92), (hx - 54, hy - 76), (hx - 50, hy - 64)],
                         [(hx - 62, hy - 52), (hx - 56, hy - 38), (hx - 52, hy - 28)],
                         [(hx - 52, hy - 112), (hx - 44, hy - 102)]], SILVER_SHADE, 2.2, 0.7)
    # The bare chest: two broad, lighter grey pads.
    chest = union([cv.mask(oval(cx - 15, hy - 80, 25, 19, 8, n=36)), cv.mask(oval(cx + 20, hy - 82, 19, 18, -8, n=36))]) & m
    cv.paint(chest, SKIN)
    cv.shade(chest, SKIN_SHADE, depth=8, soft=1.5)
    cv.rim(chest, SKIN_LIGHT, depth=2.2, alpha=0.8)
    cv.stroke(spline([(cx + 4, hy - 92), (cx + 3, hy - 80), (cx + 5, hy - 68)], closed=False, n=4), LINE, 2.0, alpha=0.6)
    fur_light(cv, m, depth=3.2, kick=2.4)
    # Fur: clumps catching the light on its shoulders and belly, darker ones down its side.
    fur_marks(cv, m, [(hx - 18, hy - 116, 160, 15), (hx + 4, hy - 120, 140, 15), (hx + 26, hy - 112, 120, 14),
                      (hx + 46, hy - 98, 105, 13), (hx + 50, hy - 40, 95, 14), (hx + 42, hy - 14, 105, 13),
                      (hx + 18, hy - 24, 100, 12)], FUR_SHEEN, 0.7)
    fur_marks(cv, m, [(hx - 30, hy - 60, 100, 15), (hx - 22, hy - 30, 95, 14), (hx - 10, hy - 2, 90, 12)], FUR_DEEP, 0.6)
    cv.pop()
    return m


# ---------------------------------------------------------------- the head
HEAD_PTS = [(0, -66), (22, -63), (42, -50), (55, -28), (61, -2), (61, 22), (52, 42), (30, 56), (0, 61), (-30, 56), (-52, 42),
            (-61, 22), (-62, -2), (-56, -28), (-44, -50), (-24, -63)]


def face_layout(p):
    """Where its features are across its face, for the way its face is turned: (x, how wide)."""
    th = math.radians(34 * p["turn"])
    out = {}
    for name, off, r in (("near", -24, 54), ("far", 24, 54), ("nose", 0, 58), ("mouth", 0, 60), ("muzzle", 0, 52)):
        a = th + math.radians(off)
        out[name] = (r * math.sin(a), max(0.35, math.cos(a)))
    out["ears"] = (-62 * math.cos(th), 62 * math.cos(th))
    return out


def gorilla_eye(cv, x, y, rx, ry, kind, look, near):
    """A kind brown eye: dark and glossy, a warm glow low in it, and two shines."""
    if kind == "closed":                  # asleep: a curve, like a smile upside down
        pts = [(x - rx * 1.1 + 2.2 * rx * i / 10, y + ry * 0.1 + ry * 0.36 * math.sin(math.pi * i / 10)) for i in range(11)]
        cv.brush(pts, LINE, rx * 0.42, rx * 0.42, taper=0.22)
        return
    if kind == "happy":                   # ^ ^
        pts = [(x - rx * 1.1 + 2.2 * rx * i / 10, y + ry * 0.35 - ry * 0.55 * math.sin(math.pi * i / 10)) for i in range(11)]
        cv.brush(pts, LINE, rx * 0.44, rx * 0.44, taper=0.22)
        return
    if kind == "squint":                  # > <
        s = 1 if near else -1
        pts = [(x - s * rx * 0.8, y - ry * 0.55), (x + s * rx * 0.7, y), (x - s * rx * 0.8, y + ry * 0.55)]
        cv.brush(pts, LINE, rx * 0.44, rx * 0.38, taper=0.1)
        return
    grow = 1.14 if kind == "wide" else 1.0
    rx, ry = rx * grow, ry * grow
    lx, ly = look
    m = cv.mask(oval(x, y, rx, ry, n=40))
    cv.paint(m.grown(cv.units(1.8)), LINE)
    ix, iy = x + lx * rx * 0.28, y + ly * ry * 0.20
    cv.gradient(m, IRIS_DARK, IRIS, (ix, iy - ry * 0.6), (ix, iy + ry * 1.0))
    cv.paint(cv.mask(oval(ix, iy + ry * 0.52, rx * 0.66, ry * 0.36)) & m, IRIS_GLOW, 0.6)
    cv.paint(cv.mask(oval(ix, iy - ry * 0.02, rx * 0.5, ry * 0.52)) & m, (28, 14, 10))
    cv.paint(cv.mask(oval(ix - rx * 0.30, iy - ry * 0.36, rx * 0.36, ry * 0.28, -25)) & m, (255, 255, 255))
    cv.paint(cv.mask(oval(ix + rx * 0.34, iy + ry * 0.38, rx * 0.16, ry * 0.12)) & m, (255, 255, 255), 0.9)
    if kind == "half":                    # sleepy or knowing: the lid comes down
        lid = [(x - rx * 1.4, y - ry * 1.5), (x + rx * 1.4, y - ry * 1.5), (x + rx * 1.4, y - ry * 0.05), (x - rx * 1.4, y - ry * 0.05)]
        cv.paint(cv.mask(lid) & m.grown(cv.units(1.9)), SKIN)
        cv.brush(spline([(x - rx * 1.1, y + ry * 0.02), (x, y - ry * 0.1), (x + rx * 1.1, y + ry * 0.02)], closed=False, n=5),
                 LINE, rx * 0.3, rx * 0.3, taper=0.2)


def draw_mouth(cv, x, y, kind, w):
    """Its wide mouth, `w` units across, at (x, y)."""
    if kind in ("smile", "flat", "munch", "proud"):
        if kind == "smile":
            pts = [(x - w * 0.5, y - w * 0.10), (x - w * 0.2, y + w * 0.10), (x + w * 0.2, y + w * 0.10), (x + w * 0.5, y - w * 0.12)]
        elif kind == "proud":
            pts = [(x - w * 0.45, y - w * 0.04), (x - w * 0.1, y + w * 0.08), (x + w * 0.25, y + w * 0.06), (x + w * 0.5, y - w * 0.14)]
        elif kind == "flat":
            pts = [(x - w * 0.36, y), (x + w * 0.36, y + w * 0.02)]
        else:                                # munch: a wobbly line, chewing
            pts = [(x - w * 0.30, y + w * 0.02), (x - w * 0.1, y + w * 0.08), (x + w * 0.1, y), (x + w * 0.3, y + w * 0.06)]
        cv.brush(spline(pts, closed=False, n=6), LINE, w * 0.085, w * 0.085, taper=0.25)
        if kind in ("smile", "proud"):        # little tucks at the corners
            for sx_ in (-1, 1):
                cx_, cy_ = pts[0] if sx_ < 0 else pts[-1]
                cv.brush([(cx_ - sx_ * w * 0.04, cy_ - w * 0.08), (cx_ + sx_ * w * 0.02, cy_ + w * 0.04)], LINE, w * 0.05, w * 0.03, taper=0.3)
        return
    if kind == "sheepish":                   # an embarrassed grin, teeth together
        pts = spline([(x - w * 0.46, y - w * 0.06), (x, y - w * 0.04), (x + w * 0.48, y - w * 0.12), (x + w * 0.36, y + w * 0.1),
                      (x, y + w * 0.16), (x - w * 0.36, y + w * 0.1)], n=6)
        cv.fill(pts, TEETH, line=LINE, width=w * 0.075)
        cv.stroke(spline([(x - w * 0.42, y + w * 0.04), (x, y + w * 0.06), (x + w * 0.42, y)], closed=False, n=5), LINE, w * 0.04)
        for k in (-0.2, 0.0, 0.2):
            cv.stroke([(x + w * k, y - w * 0.04), (x + w * k, y + w * 0.13)], LINE, w * 0.03, alpha=0.6)
        return
    if kind in ("o", "snore"):
        r = w * (0.16 if kind == "o" else 0.13)
        m = cv.fill(oval(x, y + w * 0.06, r, r * 1.2), MOUTH_IN, line=LINE, width=w * 0.07)
        cv.within(m, oval(x, y + w * 0.06 + r * 0.6, r * 0.7, r * 0.45), TONGUE)
        return
    # The open ones: a wide rounded D with a tongue, teeth along the top (and canines for a roar).
    depth = {"grin": 0.34, "open": 0.62, "roar": 0.72, "bite": 0.55, "big": 0.46}.get(kind, 0.4)
    width = w * (1.12 if kind in ("big", "roar") else 1.0)
    hw = width / 2
    pts = spline([(x - hw, y - w * 0.10), (x - hw * 0.5, y - w * 0.14), (x + hw * 0.5, y - w * 0.14), (x + hw, y - w * 0.12),
                  (x + hw * 0.62, y + w * depth * 0.72), (x, y + w * depth), (x - hw * 0.62, y + w * depth * 0.7)], n=6)
    if kind == "roar":
        pts = spline([(x - hw * 0.9, y - w * 0.2), (x, y - w * 0.28), (x + hw * 0.9, y - w * 0.2), (x + hw, y + w * 0.2),
                      (x + hw * 0.5, y + w * depth), (x - hw * 0.5, y + w * depth), (x - hw, y + w * 0.2)], n=6)
    m = cv.fill(pts, MOUTH_IN, line=LINE, width=w * 0.08)
    cv.within(m, oval(x + w * 0.04, y + w * depth * 0.92, hw * 0.6, w * 0.2), TONGUE)
    top = y - w * (0.26 if kind == "roar" else 0.14)
    if kind in ("grin", "big", "bite"):         # a row of front teeth
        cv.within(m, [(x - hw, top - 4), (x + hw, top - 4), (x + hw, y + w * 0.05), (x - hw, y + w * 0.05)], TEETH)
        cv.stroke([(x - hw * 0.8, y + w * 0.05), (x + hw * 0.8, y + w * 0.05)], LINE, 1.2, alpha=0.4)
    if kind == "roar":                          # little canines, top and bottom
        bottom = y + w * depth
        for fx in (x - hw * 0.55, x + hw * 0.55):
            cv.within(m, [(fx - w * 0.07, top - 2), (fx + w * 0.07, top - 2), (fx, top + w * 0.13)], TEETH)
        for fx in (x - hw * 0.42, x + hw * 0.42):
            cv.within(m, [(fx - w * 0.06, bottom + 2), (fx + w * 0.06, bottom + 2), (fx, bottom - w * 0.11)], TEETH)


def draw_ear(cv, x, y, near):
    m = outlined(cv, [oval(x, y, 15, 16, n=32)], FUR if near else mix(FUR, FUR_SHADE, 0.3), 2.6)
    inner = cv.mask(oval(x + (2 if near else -2), y + 1, 8.5, 10, n=24))
    cv.paint(inner, SKIN_SHADE)
    cv.shade(inner, mix(SKIN_SHADE, LINE, 0.3), depth=4)
    fur_light(cv, m, depth=2.2, kick=1.6)


def draw_tuft(cv, x, y, swing):
    """Three locks of fur on top of its head, swinging on a spring."""
    locks = []
    for dx, length, ang, w in ((-10, 18, -34, 13.0), (10, 17, 30, 12.0), (0, 26, -4, 15.0)):
        a = ang + swing
        base = (x + dx, y + 8)
        mid = (base[0] + length * 0.55 * math.sin(math.radians(a)), base[1] - length * 0.55 * math.cos(math.radians(a)))
        a2 = a - 26 * (1 if dx <= 0 else -0.7)
        tip = (mid[0] + length * 0.5 * math.sin(math.radians(a2)), mid[1] - length * 0.5 * math.cos(math.radians(a2)))
        locks.append(art.ribbon(spline([base, mid, tip], closed=False, n=6), w, 0.6, taper=0.0, taper_end=0.15))
    m = outlined(cv, locks, FUR, 2.6)
    edge(cv, m, FUR_LIGHT, cv.light, 2.4, 1.0, 0.9)
    return m


def draw_head(cv, p, cx, cy):
    """The head, with its middle at (cx, cy): a big round dome with a light grey face."""
    lay = face_layout(p)
    cv.push(rotate=p["tilt"], about=(cx, cy + 46))
    nx_, fx_ = lay["ears"]
    draw_ear(cv, cx + fx_ + 4, cy + 4, False)
    draw_ear(cv, cx + nx_ - 4, cy + 4, True)
    mx, mw = lay["muzzle"]
    skull = tufted(spline([(cx + x, cy + y) for x, y in HEAD_PTS], n=8), [(0.86, 10, 4, 0.5), (0.9, 10, 4, 0.5),
                                                                          (0.62, 10, 4, -0.5), (0.58, 10, 4, -0.5)])
    m = outlined(cv, [skull], FUR, 3.2)
    cv.paint(m & cv.mask(oval(cx - 6, cy - 30, 60, 40)), mix(FUR, FUR_SHEEN, 0.25), 0.6)
    fur_shade(cv, m, depth=16, soft=4)
    # The face: two rounded lobes round the eyes, running down into a wide muzzle.
    ex_n, ew_n = lay["near"]
    ex_f, ew_f = lay["far"]
    ey = cy - 2
    puff = p["cheeks"]
    face = union([cv.mask(oval(cx + ex_n - 1, ey + 3, 22 * ew_n + 2, 23, n=40)),
                  cv.mask(oval(cx + ex_f + 1, ey + 3, 22 * ew_f + 2, 23, n=40)),
                  cv.mask(oval(cx + mx + 1, cy + 28, 44 * (0.86 + 0.14 * mw) + 3 * puff, 30 + 2 * puff, n=48))]) & m
    cv.paint(face, SKIN)
    cv.soft(face, oval(cx + mx + 4, cy + 32, 36, 18), mix(SKIN, SKIN_LIGHT, 0.5), blur=6, alpha=0.7)
    cv.shade(face, SKIN_SHADE, depth=10, soft=2.5)
    cv.rim(face, SKIN_LIGHT, depth=2.0, alpha=0.6)
    if puff > 0.01:                          # cheeks puffed out, chewing: round and shiny
        for sx_, w_ in ((-1, ew_n), (1, ew_f)):
            bx = cx + mx + sx_ * 27 * (0.75 + 0.25 * w_)
            cm = cv.mask(oval(bx, cy + 30, (11 + 4 * puff) * (0.7 + 0.3 * w_), 10 + 3 * puff, n=28))
            cv.paint(cm.grown(cv.units(1.6)), SKIN_SHADE, 0.7 * puff)
            cv.paint(cm, mix(SKIN, SKIN_LIGHT, 0.5), puff)
            cv.paint(cv.mask(oval(bx - 3 + sx_ * 2, cy + 25, 4 * puff, 2.6 * puff, -20)), (255, 255, 255), 0.7 * puff)
    # Blush.
    for ex, w_, side in ((ex_n, ew_n, -1), (ex_f, ew_f, 1)):
        cv.paint(cv.mask(oval(cx + ex + side * 9 * w_, ey + 20, 9 * w_, 5.5, n=24)).blurred(cv.units(2.5)) & face, BLUSH,
                 0.5 * p["blush"])
    fur_light(cv, m, depth=3.2, kick=2.2)
    fur_marks(cv, m - face, [(cx - 34, cy - 44, 125, 14), (cx - 12, cy - 52, 105, 14), (cx + 12, cy - 52, 80, 14),
                             (cx + 34, cy - 42, 60, 13), (cx - 50, cy - 14, 110, 12), (cx + 52, cy - 12, 75, 12)], FUR_SHEEN, 0.65)
    draw_tuft(cv, cx - 4 + 10 * p["turn"], cy - 64, p["tuft"])
    # The eyes, under a heavy brow.
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    looks = p["look"] if isinstance(p["look"][0], tuple) else (p["look"], p["look"])
    for (ex, ew), kind, look, near in (((ex_n, ew_n), kinds[0], looks[0], True), ((ex_f, ew_f), kinds[1], looks[1], False)):
        gorilla_eye(cv, cx + ex, ey + 2, 11.5 * ew, 13.5, kind, look, near)
    draw_brow(cv, p, cx, ey, lay)
    # The nose: broad and flat, with big nostrils.
    nx, nw = lay["nose"]
    ny = cy + 16
    nose = spline([(cx + nx + dx * nw, ny + dy) for dx, dy in ((-9, -9), (9, -9), (16, -1), (14, 5), (7, 8), (0, 6), (-7, 8),
                                                               (-14, 5), (-16, -1))], n=6)
    nm = cv.fill(nose, NOSE, line=LINE, width=2.4)
    cv.within(nm, oval(cx + nx - 2 * nw, ny - 5, 8 * nw, 3), NOSE_LIGHT, alpha=0.9)
    for sx_ in (-1, 1):
        cv.paint(cv.mask(oval(cx + nx + sx_ * 7.5 * nw, ny + 3, 4.6 * nw, 3.0, -sx_ * 22, n=16)), NOSTRIL)
    mo_x, mo_w = lay["mouth"]
    draw_mouth(cv, cx + mo_x + 1, cy + 36, p["mouth"], 44 * (0.8 + 0.2 * mo_w))
    cv.pop()


def draw_brow(cv, p, cx, ey, lay):
    """The heavy brow over its eyes: a thick ridge, two arches meeting in the middle. `brows`
    raises it; `worry` lifts the inner ends (or lowers them, below 0)."""
    ex_n, ew_n = lay["near"]
    ex_f, ew_f = lay["far"]
    up = 6 * p["brows"]
    w = 3.0 * p["worry"]
    mid = (cx + (ex_n + ex_f) / 2, ey - 13 - up - 2 * w)
    pts = [(cx + ex_n - 17 * ew_n, ey - 8 - up * 0.6), (cx + ex_n - 4 * ew_n, ey - 18 - up + w), (mid[0] - 4, mid[1] - 1),
           mid, (mid[0] + 4, mid[1] - 1), (cx + ex_f + 3 * ew_f, ey - 17 - up + w), (cx + ex_f + 16 * ew_f, ey - 7 - up * 0.6)]
    path = spline(pts, closed=False, n=6)
    cv.paint(cv.mask(art.ribbon(path, 9, 9, taper=0.25)).blurred(cv.units(2.0)).moved(0, cv.units(4)), SKIN_SHADE, 0.7)
    shape = art.ribbon(path, 10.5, 10.5, taper=0.22)
    m = cv.mask(shape)
    cv.paint(m.grown(cv.units(1.4)), LINE)
    cv.paint(m, BROW)
    cv.paint(cv.mask(art.ribbon([(x, y - 2.2) for x, y in path], 3.2, 3.2, taper=0.3)) & m, BROW_LIGHT, 0.9)


# ---------------------------------------------------------------- bananas, the vine and the rest
BANANA_LEN = 78.0                         # a banana, from its stalk to its tip, in units
SPLIT = 0.34                              # where along it the peel splits into three


def banana_line(x, y, angle, length=BANANA_LEN, curve=58.0):
    """The middle line of a banana whose middle is at (x, y), pointing along `angle` (from
    its stalk to its tip), curving `curve` degrees from end to end."""
    pts = [(0.0, 0.0)]
    n = 16
    for i in range(n):
        a = math.radians(angle + curve * (0.5 - (i + 0.5) / n))
        px, py = pts[-1]
        pts.append((px + length / n * math.cos(a), py + length / n * math.sin(a)))
    mx, my = pts[n // 2]
    return [(x + px - mx, y + py - my) for px, py in pts]


def banana_width(u):
    """How wide a banana is along its length (u from its stalk to its tip)."""
    if u < 0.1:
        return 6.0
    return 6.0 + 17.0 * math.sin(math.pi * clamp((u - 0.06) / 0.98)) ** 0.7


def strip(line, u0, u1, scale=1.0, shift=0.0):
    """The outline of the part of a banana between u0 and u1 along it (`shift` moves it
    sideways, as a part of its width, for a strip of peel)."""
    p = np.array(line)
    n = len(p) - 1
    d = np.gradient(p, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    left, right = [], []
    for i in range(n + 1):
        u = i / n
        if u < u0 - 1e-6 or u > u1 + 1e-6:
            continue
        w = banana_width(u) * scale
        c = p[i] + nrm[i] * shift * banana_width(u)
        left.append(tuple(c + nrm[i] * w / 2))
        right.append(tuple(c - nrm[i] * w / 2))
    return left + right[::-1]


def banana(cv, x, y, angle, peel=(0.0, 0.0, 0.0), bite=0.0, size=1.0, alpha=1.0):
    """A banana with its middle at (x, y), pointing along `angle`. `peel` says how far each of
    its three strips of peel is pulled down (0 to 1; near, middle, far); `bite` how much of the
    fruit is eaten, from the tip down (0 to 1)."""
    line = banana_line(x, y, angle, BANANA_LEN * size)
    if max(peel) <= 0.0:
        outline = strip(line, 0.0, 1.0, size)
        m = cv.mask(outline)
        cv.paint(m.grown(cv.units(2.4)), LINE, alpha)
        cv.paint(m, BANANA, alpha)
        cv.shade(m, BANANA_SHADE, depth=5 * size, alpha=alpha)
        cv.paint(cv.mask(strip(line, 0.2, 0.85, 0.24 * size, -0.12)) & m, BANANA_LIGHT, alpha * 0.9)
        cv.stroke(line[3:14], BANANA_SHADE, 1.2 * size, alpha=0.6 * alpha)
        for u in (0.0, 1.0):
            tx, ty = line[0] if u == 0 else line[-1]
            cv.paint(cv.mask(oval(tx, ty, 3.2 * size, 3.2 * size, n=12)), BANANA_TIP, alpha)
        return
    # Peeled: the base of the peel, the fruit, and the three strips hanging down.
    base = line[int(len(line) * SPLIT)]
    top_u = SPLIT + (1.0 - SPLIT) * (1.0 - bite)
    strips = []
    for k, (amount, shift, side) in enumerate(zip(peel, (-0.28, 0.0, 0.28), (-1, 0, 1))):
        closed = strip(line, SPLIT - 0.04, 1.0, 0.42 * size, shift)
        a = smooth(amount, 0.0, 1.0)
        turn_by = side * 152 * a if side else 0.0
        pts = turned(closed, turn_by, base) if side else closed
        if not side:                         # the middle strip folds down towards us
            flat = math.cos(math.pi * a)
            pts = [(base[0] + (px - base[0]) * flat, base[1] + (py - base[1]) * flat) for px, py in pts]
            if a > 0.5:
                pts = turned(pts, 8.0, base)
        strips.append((k, pts, a))
    behind = [s for s in strips if s[2] > 0.5 and s[0] != 1]
    front = [s for s in strips if s not in behind]
    for _, pts, a in behind:
        sm = cv.mask(pts)
        cv.paint(sm.grown(cv.units(2.2)), LINE, alpha)
        cv.paint(sm, mix(BANANA, BANANA_SHADE, 0.35), alpha)
        cv.paint(sm & cv.mask(strip(line, 0.0, 1.0, 0.25 * size)), FRUIT_SHADE, alpha * 0.6)
    if top_u > SPLIT + 0.02:
        fruit = strip(line, SPLIT - 0.02, top_u, 0.78 * size)
        fm = cv.mask(fruit)
        if bite > 0.02:                      # the bitten end: a row of tooth marks
            tx, ty = line[int(round(top_u * (len(line) - 1)))]
            ang = math.radians(angle)
            for j in (-1, 0, 1):
                bx = tx + math.cos(ang) * 1.5 - math.sin(ang) * j * 5.2
                by = ty + math.sin(ang) * 1.5 + math.cos(ang) * j * 5.2
                fm = fm - cv.mask(oval(bx, by, 3.8 * size, 3.8 * size, n=14))
        cv.paint(fm.grown(cv.units(2.2)), LINE, alpha)
        cv.paint(fm, FRUIT, alpha)
        cv.shade(fm, FRUIT_SHADE, depth=4 * size, alpha=alpha)
    lower = strip(line, 0.0, SPLIT + 0.02, size)
    lm = cv.mask(lower)
    cv.paint(lm.grown(cv.units(2.4)), LINE, alpha)
    cv.paint(lm, BANANA, alpha)
    cv.shade(lm, BANANA_SHADE, depth=4 * size, alpha=alpha)
    tx, ty = line[0]
    cv.paint(cv.mask(oval(tx, ty, 3.2 * size, 3.2 * size, n=12)), BANANA_TIP, alpha)
    for _, pts, a in front:
        sm = cv.mask(pts)
        cv.paint(sm.grown(cv.units(2.2)), LINE, alpha)
        cv.paint(sm, BANANA, alpha)
        cv.shade(sm, BANANA_SHADE, depth=3 * size, alpha=alpha)


def strip_end(x, y, angle, k, amount, size=1.0):
    """Where the loose end of strip k of a banana's peel is (0 near, 1 middle, 2 far), pulled
    down `amount` (0 to 1), for a banana with its middle at (x, y) pointing along `angle`."""
    line = banana_line(x, y, angle, BANANA_LEN * size)
    base = line[int(len(line) * SPLIT)]
    tip = line[-1]
    side = (-1, 0, 1)[k]
    a = smooth(amount, 0.0, 1.0)
    if side:
        return turn(tip[0], tip[1], side * 152 * a, base)
    flat = math.cos(math.pi * a)
    ex, ey = base[0] + (tip[0] - base[0]) * flat, base[1] + (tip[1] - base[1]) * flat
    return turn(ex, ey, 8.0, base) if a > 0.5 else (ex, ey)


def peel_only(cv, x, y, angle, alpha=1.0):
    """An empty banana peel: three strips hanging from its stalk end."""
    banana(cv, x, y, angle, peel=(1.0, 1.0, 1.0), bite=1.0, alpha=alpha)


def leaf(cv, x, y, size, angle, alpha=1.0, colour=LEAF):
    """A jungle leaf, its stalk at (x, y), pointing along `angle`."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    L, W = 26 * size, 9 * size
    pts = spline([(x, y), (x + ux * L * 0.3 + vx * W, y + uy * L * 0.3 + vy * W), (x + ux * L * 0.75 + vx * W * 0.7, y + uy * L * 0.75 + vy * W * 0.7),
                  (x + ux * L, y + uy * L), (x + ux * L * 0.75 - vx * W * 0.7, y + uy * L * 0.75 - vy * W * 0.7),
                  (x + ux * L * 0.3 - vx * W, y + uy * L * 0.3 - vy * W)], n=6)
    m = cv.mask(pts)
    cv.paint(m.grown(cv.units(2.0)), LINE, alpha)
    cv.paint(m, colour, alpha)
    cv.paint(m - m.moved(cv.units(vx * 3 * size), cv.units(vy * 3 * size)), LEAF_SHADE, alpha * 0.8)
    cv.stroke([(x + ux * 3, y + uy * 3), (x + ux * L * 0.85, y + uy * L * 0.85)], LEAF_VEIN, 1.4 * size, alpha=alpha * 0.9)
    cv.paint(cv.mask(oval(x + ux * L * 0.4 + vx * W * 0.35, y + uy * L * 0.4 + vy * W * 0.35, L * 0.18, W * 0.2, angle)) & m,
             LEAF_LIGHT, alpha * 0.8)


VINE_LEAVES = [(0.08, 1, 1.0), (0.2, -1, 1.1), (0.33, 1, 0.9), (0.46, -1, 1.15), (0.6, 1, 1.0), (0.73, -1, 0.95), (0.86, 1, 1.1),
               (0.95, -1, 0.9)]


def vine(cv, top, bottom, sway=0.0, alpha=1.0, fade=(-560.0, -420.0)):
    """A leafy jungle vine hanging from `top` (out of sight above) to `bottom`, the end it is
    held by; `sway` bends it. It fades away towards the top, between the heights in `fade`."""
    layer = art.Canvas(*VIEW, cv.density)
    layer.m = cv.m.copy()
    (x0, y0), (x1, y1) = top, bottom
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    pts = [(x0 + dx * u + nx * sway * math.sin(math.pi * u) * (1 - 0.3 * u), y0 + dy * u + ny * sway * math.sin(math.pi * u) * (1 - 0.3 * u))
           for u in np.linspace(0, 1, 9)]
    path = spline(pts, closed=False, n=8)
    layer.paint(layer.mask(art.ribbon(path, 15, 13)), LINE)
    m = layer.mask(art.ribbon(path, 9.5, 8.0))
    layer.paint(m, VINE)
    layer.shade(m, VINE_SHADE, depth=3.5)
    layer.paint(layer.mask(art.ribbon([(px + 1.5, py) for px, py in path], 2.2, 2.0)) & m, VINE_LIGHT, 0.8)
    for k in range(18):                       # the twist of the stem
        u = (k + 0.5) / 18
        px, py = path[int(u * (len(path) - 1))]
        layer.stroke([(px - 4, py - 3), (px + 4, py + 3)], VINE_SHADE, 1.4, alpha=0.8)
    for u, side, s in VINE_LEAVES:
        i = int(u * (len(path) - 1))
        px, py = path[i]
        qx, qy = path[min(i + 1, len(path) - 1)]
        a = math.degrees(math.atan2(qy - py, qx - px))
        leaf(layer, px, py, s, a + side * 62 + 0.4 * sway, colour=LEAF if side > 0 else mix(LEAF, LEAF_SHADE, 0.25))
    # A curl of tendril at the bottom.
    bx, by = path[-1]
    curl = [(bx + 9 * math.cos(a) - 9, by + 6 + 9 * math.sin(a) * 0.8) for a in np.linspace(0, 1.6 * math.pi, 10)]
    layer.stroke(curl, LINE, 4.6)
    layer.stroke(curl, VINE, 2.2)
    # Fade it towards the top, and lay it on the picture.
    img = np.array(layer.img)
    ys = (np.arange(layer.H)[:, None] / layer.k) + layer.top
    a = np.clip((ys - fade[0]) / (fade[1] - fade[0]), 0, 1) * alpha
    img[..., 3] = (img[..., 3] * a).astype(np.uint8)
    cv.img.alpha_composite(Image.fromarray(img, "RGBA"))


def boom(cv, x, y, r, alpha=1.0, spread=38.0):
    """A ring of sound going out from a beat on its chest: an arc either side."""
    if alpha <= 0.02:
        return
    w = 1.0 - 0.4 * clamp((r - 30) / 90)
    for a0 in (180.0, 0.0):
        pts = art.arc(x, y, r, r * 1.15, a0 - spread, a0 + spread, n=16)
        cv.stroke(pts, BOOM_EDGE, 8.0 * w, alpha=alpha)
        cv.stroke(pts, BOOM, 4.2 * w, alpha=alpha)


def dust(cv, x, y, r, alpha=1.0, seed=0):
    """A puff of dust."""
    art.puff(cv, x, y, r, DUST, DUST_LINE, alpha=alpha, seed=seed, shade=DUST_SHADE)


def sparkles(cv, pts, size, alpha, rot=0.0):
    for k, (x, y) in enumerate(pts):
        art.sparkle(cv, x, y, size * (0.7 + 0.3 * (k % 2)), SPARK, LINE, alpha, rot=rot + 20 * k)


def sweat_drop(cv, x, y, size, alpha=1.0):
    """A bead of sweat (being carried makes it a little nervous)."""
    s = size
    pts = spline([(x, y - s), (x + s * 0.55, y + s * 0.2), (x, y + s * 0.75), (x - s * 0.55, y + s * 0.2)], n=6)
    m = cv.mask(pts)
    cv.paint(m.grown(cv.units(1.8)), LINE, alpha)
    cv.paint(m, (170, 220, 255), alpha)
    cv.paint(cv.mask(oval(x - s * 0.15, y + s * 0.1, s * 0.16, s * 0.28, -20)), (255, 255, 255), alpha)


def exclaim(cv, x, y, size, alpha=1.0):
    """A "!" over its head."""
    s = size
    bar = [(x - 0.11 * s, y - 0.95 * s), (x + 0.16 * s, y - 0.95 * s), (x + 0.07 * s, y - 0.2 * s), (x - 0.04 * s, y - 0.2 * s)]
    m = cv.mask(spline(bar, n=3)) | cv.mask(oval(x, y + 0.05 * s, 0.11 * s, 0.10 * s))
    cv.paint(m.grown(cv.units(2.2)), BOOM_EDGE, alpha)
    cv.paint(m, BOOM, alpha)


# ---------------------------------------------------------------- the whole picture
def render(pose, density=DENSITY):
    """One frame: Gorilla in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    flip = -1.0 if p["flip"] else 1.0
    cv.push(rotate=p["rot"], about=p["rot_about"])
    cv.push(move=(p["x"], p["y"]), scale=(flip, 1.0))
    r = rig(p)
    if not p["far_front"] and not p["far_hand_over"]:
        draw_arm(cv, p, "far", r)
    if not p["legs_out"]:
        draw_leg(cv, p, "far", r)
    draw_torso(cv, p)
    if p["legs_out"]:
        draw_leg(cv, p, "far", r)
    draw_leg(cv, p, "near", r)
    if p["far_front"] or p["far_hand_over"]:
        far_hand = draw_arm(cv, p, "far", r)
    if not p["near_over"]:
        draw_arm(cv, p, "near", r)
    if p["far_hand_over"]:                   # (its fingers on what its near hand holds)
        draw_hand(cv, *far_hand, p["far_grip"], False)
    hx, hy = r["head"]
    cast(cv, cv.mask(turned(oval(hx + 4, hy + 8, 56, 56), p["tilt"], (hx, hy + 46))), dx=-4, dy=10, blur=6, alpha=0.5)
    draw_head(cv, p, hx, hy)
    if p["sweat"] > 0.02:
        sx_, sy_ = turn(hx - 58, hy - 30, p["tilt"], (hx, hy + 46))
        sweat_drop(cv, sx_, sy_ + 10 * (1 - p["sweat"]), 9.0, p["sweat"])
    if p["near_over"]:
        draw_arm(cv, p, "near", r)
    for item in p["props"]:
        item(cv)
    cv.pop()
    cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- moving it about
KNUCKLES = dict(hip=(-58.0, -70.0), pitch=50.0, yaw=62.0, near_hand=(16.0, -17.0), far_hand=(72.0, -19.0), near_angle=90.0,
                far_angle=90.0, near_grip="knuckle", far_grip="knuckle", near_foot=(-86.0, 0.0), far_foot=(-58.0, -3.0),
                turn=0.4)
STAND = dict(hip=(-4.0, -64.0), pitch=0.0, yaw=32.0, near_foot=(-30.0, 0.0), far_foot=(24.0, -2.0), turn=0.3)
SIT = dict(hip=(-10.0, -30.0), pitch=-6.0, yaw=34.0, legs_out=True, near_foot=(22.0, -20.0), far_foot=(70.0, -26.0),
           near_toe=-12.0, far_toe=8.0)


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def between(a, b, u):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))


def resolved(p):
    """The pose with its hands and their angles filled in where they were left to hang."""
    q = {**BASE, **p}
    r = rig(q)
    out = dict(p)
    for side in ("near", "far"):
        shoulder = r[side + "_shoulder"]
        hand = q[side + "_hand"] or hang(side, shoulder)
        _, _, _, angle = arm_geometry(shoulder, hand, q[side + "_angle"], q[side + "_elbow"])
        out[side + "_hand"], out[side + "_angle"] = hand, angle
    return out


def blend(a, b, u):
    """A pose part of the way from a to b: numbers and points move smoothly, anything else
    switches half way."""
    if u <= 0.0:
        return dict(a)
    if u >= 1.0:
        return dict(b)
    a, b = resolved(a), resolved(b)
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k, BASE[k]), b.get(k, BASE[k])
        if isinstance(va, bool) or isinstance(vb, bool):
            out[k] = vb if u >= 0.5 else va
        elif isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[k] = lerp(va, vb, u)
        elif (isinstance(va, tuple) and isinstance(vb, tuple) and len(va) == len(vb) == 2
              and all(isinstance(v, (int, float)) for v in va + vb)):
            out[k] = between(va, vb, u)
        else:
            out[k] = vb if u >= 0.5 else va
    return out


def hand_at(p, side):
    """Where a hand really is for pose p, as far as the arm reaches (in its own units), and
    which way it points."""
    q = {**BASE, **p}
    r = rig(q)
    shoulder = r[side + "_shoulder"]
    _, _, at, angle = arm_geometry(shoulder, q[side + "_hand"] or hang(side, shoulder), q[side + "_angle"], q[side + "_elbow"])
    return at, angle


def head_at(p):
    return rig({**BASE, **p})["head"]


def mouth_at(p):
    """Where the middle of its mouth is for pose p (in its own units)."""
    q = {**BASE, **p}
    hx, hy = rig(q)["head"]
    mo_x = face_layout(q)["mouth"][0]
    return turn(hx + mo_x + 1, hy + 40, q["tilt"], (hx, hy + 46))


def chest_at(p, side=0.0):
    """The middle of its chest (side -1: the near pad, 1: the far one), in its own units."""
    q = {**BASE, **p}
    return body_point(q, 50.0, 80.0, 26.0 * side)


def scene(p, pt):
    """A point in its own units, in the scene (moved and turned as the whole figure is)."""
    q = {**BASE, **p}
    x, y = pt
    return turn(x * (-1 if q["flip"] else 1) + q["x"], y + q["y"], q["rot"], q["rot_about"])


# ---- idle
def idle(t):
    """Standing on its knuckles, blinking. It looks about, scratches its head, gives its chest
    two gentle pats with a proud little smile, and glances at us. (The app adds the breathing.)"""
    p = dict(KNUCKLES)
    look_l = bump(t, 0.9, 0.3, 0.5, 0.25)
    look_r = bump(t, 1.95, 0.25, 0.45, 0.3)
    p["turn"] = 0.4 - 1.0 * look_l + 0.5 * look_r
    p["look"] = (-0.8 * look_l + 0.8 * look_r, -0.15 * look_r)
    p["tilt"] = -5 * look_l + 4 * look_r
    # Scratching its head: it rocks back onto its far hand and scratches the top of its head.
    s = bump(t, 2.95, 0.45, 1.05, 0.45)
    if s > 0:
        body = blend(KNUCKLES, dict(KNUCKLES, pitch=34.0, hip=(-62.0, -70.0), yaw=58.0, near_foot=(-90.0, 0.0)), s)
        p.update({k: body[k] for k in ("pitch", "hip", "yaw", "near_foot")})
        hx, hy = head_at(p)
        reach = smooth(s, 0.0, 1.0)
        wiggle = clamp((s - 0.85) / 0.15)
        target = (hx - 26 + 4 * math.sin(2 * math.pi * 5 * t) * wiggle, hy - 52 + 3 * math.cos(2 * math.pi * 5 * t) * wiggle)
        floor = KNUCKLES["near_hand"]
        p["near_hand"] = (lerp(floor[0], target[0], reach) - 12 * math.sin(math.pi * reach), lerp(floor[1], target[1], reach))
        p["near_angle"] = lerp(90.0, -40.0, reach)
        p["near_grip"] = "back" if reach > 0.4 else "knuckle"
        p["near_elbow"] = -1
        p["near_over"] = reach > 0.3
        p["tilt"] = -9 * s
        p["turn"] = lerp(0.4, 0.25, s)
        if 3.35 < t < 3.95:
            p.update(eyes="open", look=(-0.3, -0.9), mouth="o", worry=0.6, brows=0.4)
        elif 3.95 <= t < 4.45:
            p.update(eyes="happy", mouth="smile", blush=0.9)
    # Two gentle pats on its chest, and a proud little smile.
    c = bump(t, 5.0, 0.4, 0.95, 0.45)
    if c > 0:
        body = blend(KNUCKLES, dict(KNUCKLES, pitch=16.0, hip=(-64.0, -64.0), yaw=50.0, near_foot=(-84.0, 0.0)), c)
        p.update({k: body[k] for k in ("pitch", "hip", "yaw", "near_foot")})
        pat = max(bump(t, 5.45, 0.07, 0.03, 0.14), bump(t, 5.85, 0.07, 0.03, 0.14))
        cx, cy = chest_at(p, -0.6)
        target = (cx - 8 - 16 * (1 - pat), cy + 4)
        reach = smooth(c, 0.0, 1.0)
        floor = KNUCKLES["near_hand"]
        p["near_hand"] = between(floor, target, reach)
        p["near_angle"] = lerp(90.0, -10.0, reach)
        p["near_grip"] = "back" if reach > 0.4 else "knuckle"
        p["near_elbow"] = 1
        p.update(tilt=-6 * c, nod=-3 * c, turn=lerp(0.4, 0.3, c))
        if 5.35 < t < 6.3:
            p.update(eyes="happy", mouth="proud", brows=0.3, blush=0.8)
    # A glance at us.
    g = bump(t, 6.9, 0.2, 0.55, 0.3)
    if g > 0:
        p["turn"] = lerp(p["turn"], 0.0, g)
        p["look"] = (0.0, 0.0)
        p["brows"] = 0.5 * g
        p["mouth"] = "smile"
        p["tilt"] = 4 * g
    p["eyes"] = blink(t, (0.55, 2.55, 7.25)) or p.get("eyes", "open")
    return p


# ---- walking
STRIDE = 48.0                             # how far a hand or foot moves back under it while planted


def limb_step(phase, stride=STRIDE, lift=10.0, stance=0.6):
    """Where a planted hand or foot is, back and forth under it, and how high it is lifted:
    on the ground for `stance` of each step, moving back as the body goes on, then swung
    forward again."""
    f = phase % 1.0
    if f < stance:
        return stride / 2 - stride * (f / stance), 0.0
    u = (f - stance) / (1 - stance)
    return -stride / 2 + stride * smooth(u, 0.0, 1.0), lift * math.sin(math.pi * u)


def walk(t, period=0.5):
    """A rolling knuckle-walk: the near hand and the far foot step together, then the far hand
    and the near foot, the body rolling from side to side."""
    ph = t / period
    p = dict(KNUCKLES, turn=0.55, mouth="smile", look=(0.3, 0.0))
    nh, nh_up = limb_step(ph, lift=12.0)
    fh, fh_up = limb_step(ph + 0.5, lift=12.0)
    nf, nf_up = limb_step(ph + 0.5, lift=8.0)
    ff, ff_up = limb_step(ph, lift=8.0)
    p["near_hand"] = (KNUCKLES["near_hand"][0] + nh, KNUCKLES["near_hand"][1] - nh_up)
    p["far_hand"] = (KNUCKLES["far_hand"][0] + fh, KNUCKLES["far_hand"][1] - fh_up)
    p["near_foot"] = (KNUCKLES["near_foot"][0] + nf, -nf_up)
    p["far_foot"] = (KNUCKLES["far_foot"][0] + ff, KNUCKLES["far_foot"][1] - ff_up)
    p["near_toe"], p["far_toe"] = -10 * (nf_up / 8.0), -10 * (ff_up / 8.0)
    w = 2 * math.pi * ph
    p["y"] = -3.0 * abs(math.sin(w))
    p["roll"] = 3.5 * math.sin(w)
    p["hip"] = (KNUCKLES["hip"][0], KNUCKLES["hip"][1] - 2.0 * math.cos(2 * w))
    p["nod"] = 2.0 * math.cos(2 * w)
    p["tilt"] = -2.0 * math.sin(w)
    return p


# ---- sitting with a banana
SIT_HOLD = (-2.0, -74.0)                  # where its near hand holds the banana, sitting
SIT_REST_FAR = (74.0, -40.0)              # its far hand resting on its knee
PEEL_AT = ((1.0, 1.3), (1.45, 1.75), (1.9, 2.2))    # when each strip is pulled down
BITES = ((2.7, 0.3), (3.7, 0.6), (6.3, 1.0))          # when it bites, and how much is gone after
HOLD_TIP = -66.0                          # which way the banana points, held up (degrees)


def banana_in_hand(peel=(0.0, 0.0, 0.0), bite=0.0, tip=HOLD_TIP, alpha=1.0):
    """A banana held in a fist, sticking up out of it."""
    def draw(cv, x, y, angle, peel=peel, bite=bite, tip=tip, alpha=alpha):
        banana(cv, *held_middle((x, y), tip), tip, peel, bite, alpha=alpha)
    return draw


def held_middle(hand, tip):
    """The middle of a banana held in a fist at `hand`, pointing along `tip`."""
    a = math.radians(tip)
    return hand[0] + math.cos(a) * BANANA_LEN * 0.22, hand[1] + math.sin(a) * BANANA_LEN * 0.22


def fruit_top(hand, tip, bite):
    """Where the top of the fruit is, for a banana held at `hand` pointing along `tip` with
    `bite` of it eaten."""
    a = math.radians(tip)
    reach = BANANA_LEN * (0.22 + SPLIT + (1 - SPLIT) * (1 - bite) - 0.5) + 4
    return hand[0] + math.cos(a) * reach, hand[1] + math.sin(a) * reach


def to_mouth(p, tip, bite):
    """Where its hand goes to put the top of the banana to its mouth."""
    mx, my = mouth_at(p)
    tx, ty = fruit_top((0.0, 0.0), tip, bite)
    return mx - tx - 2, my - ty + 4


def sitting(t):
    """Sitting with its legs out, peeling a banana: it pulls down the peel, takes two bites,
    offers us one, pops the rest in, throws the peel over its shoulder and fetches another
    banana from behind its back. (The app adds the breathing.)"""
    p = dict(SIT, near_hand=SIT_HOLD, near_grip="hold", near_angle=-30.0, far_hand=SIT_REST_FAR, far_grip="relaxed",
             far_angle=70.0, look=(0.5, 0.6), turn=0.45, mouth="smile")
    peel = [smooth(t, a, b) for a, b in PEEL_AT]
    bite = 0.0
    for at, amount in BITES:
        if t >= at:
            bite = amount
    tip = HOLD_TIP
    front = []
    # Peeling: the far hand comes across, takes the end of each strip in turn and pulls it down.
    pf = bump(t, 0.72, 0.26, 1.24, 0.36)
    if pf > 0:
        mid = held_middle(SIT_HOLD, tip)
        target = strip_end(*mid, tip, 0, 0.0)
        for k, (a, b) in enumerate(PEEL_AT):
            if t >= a:
                target = strip_end(*mid, tip, k, ramp(t, a, b))
            if k + 1 < len(PEEL_AT) and b <= t < PEEL_AT[k + 1][0]:      # back up to the next one
                u = smooth(t, b, PEEL_AT[k + 1][0])
                target = between(strip_end(*mid, tip, k, 1.0), strip_end(*mid, tip, k + 1, 0.0), u)
        reach = smooth(pf, 0.0, 1.0)
        p["far_hand"] = between(SIT_REST_FAR, (target[0] + 6, target[1] - 2), reach)
        p["far_grip"] = "hold" if pf > 0.6 else "relaxed"
        p["far_angle"] = lerp(70.0, 200.0, reach)
        p["far_hand_over"] = reach > 0.25
        p["far_front"] = True
        p["far_elbow"] = 1
        p.update(look=(0.1, 0.8), mouth="o" if t < 2.2 else "smile", turn=0.45, brows=0.3)
    if 2.18 < t < 2.5:
        p.update(eyes="happy", mouth="big")
        a = bump(t, 2.18, 0.08, 0.14, 0.1)
        top = fruit_top(SIT_HOLD, tip, 0.0)
        front.append(lambda cv, a=a, top=top: sparkles(cv, [(top[0] + 22, top[1] - 14), (top[0] - 24, top[1] - 4)], 9, a))
    # Two bites, munching each.
    for at, amount in BITES[:2]:
        lift = bump(t, at - 0.34, 0.26, 0.12, 0.32)
        if lift > 0:
            before = amount - 0.3
            eat_tip = lerp(HOLD_TIP, -72.0, lift)
            target = to_mouth(p, eat_tip, before)
            p["near_hand"] = between(SIT_HOLD, target, lift)
            tip = eat_tip
            p["near_over"] = lift > 0.3
            if at - 0.2 < t < at:
                p["mouth"] = "bite"
            p["look"] = (0.2, 0.7)
        chew = bump(t, at, 0.06, 0.48, 0.12)
        if chew > 0:
            p.update(mouth="munch", cheeks=chew * (0.75 + 0.25 * math.sin(2 * math.pi * 6 * t)), eyes="happy", blush=0.9)
    # Holding it out to us: "want some?"
    offer = bump(t, 4.55, 0.4, 0.95, 0.4)
    if offer > 0:
        p["near_hand"] = between(SIT_HOLD, (40.0, -92.0), offer)
        tip = lerp(HOLD_TIP, -78.0, offer)
        p["turn"] = lerp(0.45, 0.0, offer)
        p["look"] = (0.0, 0.0)
        p["tilt"] = 9 * offer
        p["brows"] = 0.7 * offer
        p["mouth"] = "smile"
        p["blush"] = 0.5 + 0.4 * offer
    # The rest goes in at once.
    gulp = bump(t, 5.95, 0.32, 0.05, 0.25)
    if gulp > 0:
        eat_tip = lerp(HOLD_TIP, -76.0, gulp)
        target = to_mouth(p, eat_tip, 0.6)
        p["near_hand"] = between(SIT_HOLD, target, gulp)
        tip = eat_tip
        p["near_over"] = gulp > 0.3
        p["mouth"] = "bite" if 6.1 < t < 6.3 else p["mouth"]
        p["look"] = (0.2, 0.6)
    if 6.3 <= t < 7.05:
        p.update(mouth="munch", cheeks=0.8 + 0.2 * math.sin(2 * math.pi * 6 * t), eyes="happy", blush=0.9)
    # Over its shoulder goes the peel...
    toss = bump(t, 6.4, 0.22, 0.0, 0.3)
    if toss > 0:
        p["near_hand"] = between(SIT_HOLD, (-58.0, -150.0), toss)
        p["near_angle"] = lerp(-30.0, -120.0, toss)
        tip = lerp(HOLD_TIP, -150.0, toss)
        p["near_grip"] = "hold" if t < 6.62 else "open"
    if 6.62 <= t < 7.2:
        u = ramp(t, 6.62, 7.2)
        px, py = lerp(-70, -180, u), -170 - 110 * math.sin(math.pi * min(1.0, u * 1.2)) + 40 * u
        front.append(lambda cv, px=px, py=py, u=u: peel_only(cv, px, py, -100 - 500 * u, alpha=1 - smooth(u, 0.55, 1.0)))
    # ...and from behind its back comes another banana.
    fetch = bump(t, 7.05, 0.3, 0.05, 0.45)
    if fetch > 0:
        p["near_hand"] = between(SIT_HOLD, (-78.0, -60.0), fetch)
        p["near_angle"] = lerp(-30.0, 40.0, fetch)
        p["near_grip"] = "hold"
        p["turn"] = lerp(p["turn"], 0.0, fetch)
        p["look"] = (-0.7 * fetch, 0.2)
    if 7.55 <= t < 8.0:
        a = bump(t, 7.6, 0.1, 0.1, 0.2)
        top = fruit_top(SIT_HOLD, HOLD_TIP, 0.0)
        front.append(lambda cv, a=a, top=top: sparkles(cv, [(top[0] + 20, top[1] - 12), (top[0] - 20, top[1] + 2)], 10, a, rot=40 * t))
    if t >= 7.25:                              # the new one: whole again
        peel, bite = [0.0, 0.0, 0.0], 0.0
    if not 6.62 <= t < 7.25:                  # (between the two its hand is empty)
        p["near_item"] = banana_in_hand(tuple(peel), bite, tip)
    p["eyes"] = blink(t, (0.35, 3.3, 5.7)) or p.get("eyes", "open")
    p["front"] = tuple(front)
    return p


# ---- asleep
def asleep(t):
    """Sitting slumped with its arms folded, its head nodding, mouth open. (The app adds the
    breathing and the Zs.)"""
    sink = smooth(t, 0.0, 2.6) * (1 - smooth(t, 2.85, 3.35))
    return dict(SIT, pitch=10.0, hip=(-12.0, -30.0), eyes="closed", mouth="snore", turn=0.25, near_hand=(30.0, -74.0),
                near_angle=-10.0, near_grip="relaxed", far_hand=(-18.0, -64.0), far_angle=160.0, far_grip="relaxed", far_front=True,
                near_elbow=1, far_elbow=-1, nod=6 + 9 * sink, tilt=6 + 5 * sink, head=(4 * sink, 0.0), blush=0.6)


# ---- the dance for every built-in move
def dance(t):
    """A bouncing groove: knees bobbing, fists pumping on the beat in turn, a big grin."""
    w = 2 * math.pi * t
    down = (math.cos(2 * w) + 1) / 2                     # low on each beat
    pump_n = max(0.0, math.cos(w)) ** 2                  # the near fist up on the first beat...
    pump_f = max(0.0, -math.cos(w)) ** 2                 # ...the far one on the second
    p = dict(STAND, hip=(STAND["hip"][0], STAND["hip"][1] + 9 * down), squash=0.05 * down, eyes="happy", mouth="big",
             near_grip="fist", far_grip="fist", near_elbow=-1, far_elbow=1, far_front=True, roll=4 * (pump_f - pump_n),
             tilt=-7 * (pump_f - pump_n), nod=4 * down, blush=0.9, turn=0.3 + 0.1 * (pump_f - pump_n))
    p["near_hand"] = (lerp(-60, -92, pump_n), lerp(-106, -206, pump_n) + 6 * down)
    p["far_hand"] = (lerp(78, 108, pump_f), lerp(-108, -208, pump_f) + 6 * down)
    p["near_angle"] = lerp(20.0, -95.0, pump_n)
    p["far_angle"] = lerp(160.0, -85.0, pump_f)
    p["near_foot"] = (STAND["near_foot"][0], -8 * pump_f)
    p["far_foot"] = (STAND["far_foot"][0], STAND["far_foot"][1] - 8 * pump_n)
    p["near_toe"], p["far_toe"] = -10 * pump_f, -10 * pump_n
    return p


# ---- Chest Drum
DRUM_HITS = (0.5, 0.65, 0.8, 0.95, 1.1, 1.22)   # when each hand hits its chest (near hand first)
TALL = dict(STAND, hip=(-8.0, -66.0), pitch=-6.0, yaw=34.0, turn=0.3)


def chest_drum(t):
    """Chest Drum, four beats: it rises up tall and drums its chest, booms going out, then
    throws its arms wide in a proud, open-mouthed roar, grins, and drops back onto its knuckles."""
    rise = smooth(t, 0.0, 0.34) * (1 - smooth(t, 1.72, 2.0))
    p = blend(KNUCKLES, TALL, rise)
    p["y"] = -10 * bump(t, 0.24, 0.08, 0.0, 0.1) - 6 * bump(t, 1.86, 0.05, 0.0, 0.09)
    p["squash"] = 0.07 * bump(t, 1.93, 0.03, 0.0, 0.07)
    front = []
    if 0.3 <= t < 1.36:                                   # drumming
        q = dict(p)
        come = smooth(t, 0.3, 0.42)
        for side, sgn in (("near", -1.0), ("far", 1.0)):
            hit = 0.0
            for k, at in enumerate(DRUM_HITS):
                if (k % 2 == 0) == (side == "near"):
                    hit = max(hit, bump(t, at - 0.075, 0.075, 0.0, 0.075))
            cx, cy = chest_at(q, 0.75 * sgn)
            target = (cx + sgn * (4 + 26 * (1 - hit)), cy + 4 - 16 * (1 - hit))
            start = p[side + "_hand"] if isinstance(p.get(side + "_hand"), tuple) else target
            p[side + "_hand"] = between(start, target, come)
            p[side + "_angle"] = lerp(-60.0, -10.0, hit) if side == "near" else lerp(-120.0, -170.0, hit)
            p[side + "_grip"] = "back"
            p[side + "_elbow"] = 1 if side == "near" else -1
        p["far_front"] = True
        thud = max(bump(t, at, 0.0, 0.02, 0.08) for at in DRUM_HITS)
        p.update(eyes="half", brows=-0.6, worry=-0.8, mouth="o", tilt=-4.0 - 2 * thud, nod=-2.0 + 2 * thud, squash=0.025 * thud)
        for k, at in enumerate(DRUM_HITS):
            age = t - at
            if 0 <= age < 0.42:
                cx, cy = chest_at(q, 0.0)
                front.append(lambda cv, cx=cx, cy=cy, age=age: boom(cv, cx, cy, 84 + 150 * age, 1 - smooth(age, 0.1, 0.36), spread=28))
    elif 1.36 <= t < 1.75:                                # the roar
        u = smooth(t, 1.36, 1.48)
        p["near_hand"] = between(p.get("near_hand") or (-40, -120), (-96.0, -214.0), u)
        p["far_hand"] = between(p.get("far_hand") or (60, -120), (112.0, -218.0), u)
        p.update(near_grip="fist", far_grip="fist", near_angle=-120.0, far_angle=-60.0, near_elbow=-1, far_elbow=-1, eyes="squint",
                 mouth="roar", brows=0.2, tilt=-8.0, nod=-4.0, y=-8 * u)
        if t >= 1.58:
            p.update(eyes="happy", mouth="big", brows=0.5, blush=1.0)
        a = bump(t, 1.42, 0.06, 0.2, 0.12)
        cx, cy = chest_at(p, 0.0)
        front.append(lambda cv, a=a, cx=cx, cy=cy: boom(cv, cx, cy - 20, 100 + 60 * (1 - a), a, spread=40))
        front.append(lambda cv, a=a: sparkles(cv, [(-130, -270), (160, -280), (-90, -330), (120, -340)], 13, a, rot=60 * t))
    else:
        if t >= 1.75:
            p.update(eyes="happy", mouth="big", blush=0.9)
        if t < 0.3:
            p.update(eyes="half" if t > 0.15 else "open", brows=-0.4 * rise)
    p["front"] = tuple(front)
    return p


# ---- Banana Juggle
T0, DT, FLIGHT = 0.25, 0.25, 0.6            # first throw, time between throws, flight between the hands
THROWS = 9                                  # the last is the high one, into its mouth
JUGGLE = dict(TALL, near_elbow=1, far_elbow=1, far_front=True, near_grip="hold", far_grip="hold", turn=0.25)
J_NEAR, J_FAR = (-72.0, -124.0), (96.0, -126.0)    # where its hands juggle
J_PEAK = 228.0                              # how high a banana goes over the hands
HIGH_PEAK, HIGH_FLIGHT = 232.0, 0.88        # the last throw
SKY_FROM = -660.0                           # where a new banana falls from (out of sight above)
SKY_LAND = 0.55                             # when it lands in its near hand


def jhands(t):
    """Where its hands are while it juggles: a scoop down and a flick up for each throw."""
    n_dip = f_dip = 0.0
    for n in range(THROWS):
        at = T0 + n * DT
        d = 10 * bump(t, at - 0.14, 0.1, 0.0, 0.04) - 12 * bump(t, at - 0.04, 0.04, 0.0, 0.1)
        if n % 2 == 0:
            n_dip += d
        else:
            f_dip += d
    n_dip += 8 * bump(t, SKY_LAND - 0.03, 0.03, 0.0, 0.12)
    return (J_NEAR[0], J_NEAR[1] + n_dip), (J_FAR[0], J_FAR[1] + f_dip)


def juggle_body(t):
    """Gorilla itself while it juggles (without the bananas)."""
    hands = jhands(t)
    p = dict(JUGGLE, near_hand=hands[0], far_hand=hands[1], near_angle=-60.0, far_angle=-120.0, look=(0.0, -0.9),
             eyes="open", mouth="smile")
    last = T0 + (THROWS - 1) * DT
    catch = last + HIGH_FLIGHT
    if t >= last - 0.1:
        u = smooth(t, last, last + 0.3)
        p["look"] = (0.1, -1.0)
        p["mouth"] = "open" if t > last + 0.4 else "smile"
        p["tilt"] = -6 * u
    hop = bump(t, catch - 0.18, 0.16, 0.0, 0.2)
    p["y"] = -18 * hop
    p["squash"] = 0.06 * bump(t, catch + 0.17, 0.03, 0.0, 0.1)
    if catch - 0.02 <= t < catch + 0.75:
        p.update(mouth="munch", cheeks=0.8 + 0.2 * math.sin(2 * math.pi * 6 * t), eyes="happy", look=(0.0, 0.0), blush=1.0, tilt=0.0)
    if t >= catch + 0.75:
        p.update(look=(0.2, -1.0), eyes="open", mouth="smile")
    return p


def juggle_mouth(t):
    """Where its mouth is while it juggles, at time t."""
    return mouth_at(juggle_body(t))


def flight(frm, to, u, peak):
    """A point part way (u) along an arc from frm to to, rising `peak` units in the middle."""
    return (lerp(frm[0], to[0], u), lerp(frm[1], to[1], u) - peak * 4 * u * (1 - u))


HELD_NEAR, HELD_FAR = 30.0, 150.0           # which way a banana lies in each hand (degrees)


def juggle_bananas(t, hands):
    """Where each banana is, in its own units: (x, y, angle) or (x, y, angle, opacity), or
    ("mouth", x, y, angle, how much is left) for the one going into its mouth. The near hand
    starts with one, the far hand with one, and the third falls from the sky."""
    nh, fh = hands
    out = []
    # The one from the sky.
    for start in (4.0 + SKY_LAND, SKY_LAND):           # this one, and the next loop's
        if t < start - 0.75 or t >= start:
            continue
        u = (t - (start - 0.75)) / 0.75
        y = lerp(SKY_FROM, nh[1] - 6, u * u)
        out.append((lerp(nh[0] + 30, nh[0] + 4, u), y, 200 * (1 - u) + HELD_NEAR, smooth(y, -560.0, -500.0)))
    # Every throw: from which hand to which, and when.
    for n in range(THROWS):
        at = T0 + n * DT
        frm = "near" if n % 2 == 0 else "far"
        to = "far" if frm == "near" else "near"
        if n == THROWS - 1:
            land = at + HIGH_FLIGHT
            if at <= t < land:
                u = (t - at) / HIGH_FLIGHT
                start = nh
                mx, my = juggle_mouth(land)
                x, y = flight(start, (mx + 4, my - 10), u, HIGH_PEAK)
                out.append((x, y, HELD_NEAR + 720 * u - 650 * u * u + 20))
            elif land <= t < land + 0.25:
                mx, my = juggle_mouth(t)
                k = 1 - smooth(t, land, land + 0.25)
                out.append(("mouth", mx + 6 * k, my - 4, -80.0, k))
            continue
        land = at + FLIGHT
        if at <= t < land:
            u = (t - at) / FLIGHT
            start = nh if frm == "near" else fh
            end = fh if to == "far" else nh
            a0 = HELD_NEAR if frm == "near" else HELD_FAR
            a1 = HELD_FAR if to == "far" else HELD_NEAR
            spin = 360 if frm == "near" else -360
            out.append((*flight(start, end, u, J_PEAK if frm == "near" else J_PEAK - 30), lerp(a0, a1 + spin, u)))
    # What is in each hand: count throws and catches up to now.
    count = {"near": 1, "far": 1}
    if t >= SKY_LAND:
        count["near"] += 1
    for n in range(THROWS):
        at = T0 + n * DT
        frm = "near" if n % 2 == 0 else "far"
        to = "far" if frm == "near" else "near"
        if t >= at:
            count[frm] -= 1
        if n < THROWS - 1 and t >= at + FLIGHT:
            count[to] += 1
    for side, h, a in (("near", nh, HELD_NEAR), ("far", fh, HELD_FAR)):
        for j in range(count[side]):
            out.append((h[0] + (6 if j else 0) * (1 if side == "far" else -1), h[1] - 8 - 7 * j, a + 12 * j))
    return out


def banana_juggle(t):
    """Banana Juggle, eight beats: a banana falls from the sky into its hand and it juggles
    three in a cascade over its head; the last one goes up high and it hops and catches it in
    its mouth, munches it happily, and looks up for the next one."""
    p = juggle_body(t)
    hands = (hand_at(p, "near")[0], hand_at(p, "far")[0])
    props = []
    for b in juggle_bananas(t, hands):
        if b[0] == "mouth":
            _, x, y, a, k = b
            props.append(lambda cv, x=x, y=y, a=a, k=k: banana(cv, x, y + 30 * (1 - k), a, size=0.4 + 0.6 * k))
        else:
            x, y, a = b[:3]
            alpha = b[3] if len(b) > 3 else 1.0
            props.append(lambda cv, x=x, y=y, a=a, alpha=alpha: banana(cv, x, y, a, alpha=alpha))
    p["props"] = tuple(props)
    catch = T0 + (THROWS - 1) * DT + HIGH_FLIGHT
    a = bump(t, catch + 0.05, 0.1, 0.3, 0.2)
    if a > 0:
        p["front"] = (lambda cv, a=a: sparkles(cv, [(-70, -300), (90, -310), (110, -230)], 12, a, rot=50 * t),)
    return p


# ---- Vine Swing
PIVOT = (0.0, -640.0)                     # where the vine hangs from, far out of sight above
GRAB = -268.0                             # how high its hands hold the vine
HANG = dict(STAND, hip=(40.0, GRAB + 196.0), pitch=-6.0, yaw=30.0, near_hand=(0.0, GRAB), near_angle=-95.0, near_grip="hold",
            near_elbow=-1, near_over=True, far_hand=(118.0, GRAB + 66.0), far_angle=-50.0, far_grip="open", far_elbow=-1,
            far_front=False, near_foot=(50.0, GRAB + 236.0), far_foot=(84.0, GRAB + 226.0), near_toe=-30.0, far_toe=-24.0,
            turn=0.3, tilt=8.0, eyes="happy", mouth="big")


def swing_angle(t):
    """How far the vine is swung from hanging straight down (degrees; negative: out to the right)."""
    if t < 0.95:
        return 0.0
    if t < 1.45:
        return -15 * math.sin(0.5 * math.pi * smooth(t, 0.95, 1.45))
    if t < 2.35:
        return lerp(-15, 19, smooth(t, 1.45, 2.35))
    if t < 2.6:
        return lerp(19, 8, smooth(t, 2.35, 2.6))
    return 8.0


def vine_end(t):
    """Where the bottom of the vine is (in the scene)."""
    drop = smooth(t, 0.0, 0.42)
    bounce = 10 * bump(t, 0.4, 0.06, 0.0, 0.2)
    up = smooth(t, 2.95, 3.75)
    grab = (PIVOT[0] + 2, GRAB + 6)
    y = lerp(-560.0, grab[1], drop) + bounce
    if t >= 2.6:
        y = lerp(grab[1] - 10, -600.0, up)
    x, yy = grab[0], y
    if 0.95 <= t < 2.6:
        x, yy = turn(grab[0], grab[1], swing_angle(t), PIVOT)
    return x, yy


def vine_swing(t):
    """Vine Swing, eight beats: a leafy vine drops in from above; it looks up, grins, grabs it,
    swings out and back across, lets go and lands with a thump and a puff of dust, grins, and
    the vine goes back up."""
    back, front = [], []
    if t < 0.62:                                           # it sees the vine come down
        p = dict(KNUCKLES)
        see = smooth(t, 0.12, 0.32)
        p.update(turn=lerp(0.4, 0.3, see), look=(0.3 * see, -0.9 * see), brows=0.8 * see, eyes="wide" if t < 0.45 else "open",
                 mouth="o" if t < 0.45 else "big")
        a = bump(t, 0.2, 0.06, 0.2, 0.1)
        if a > 0:
            front.append(lambda cv, a=a: exclaim(cv, 120, -260, 34 * (0.6 + 0.4 * a), a))
    elif t < 0.95:                                         # up it goes and grabs it
        u = smooth(t, 0.62, 0.86)
        p = blend(KNUCKLES, HANG, u)
        crouch = bump(t, 0.8, 0.08, 0.0, 0.07)
        lift = smooth(t, 0.86, 0.95)
        p["y"] = -lift * 30 + 8 * crouch
        p.update(eyes="happy", mouth="big")
    elif t < 2.58:                                         # swinging
        p = dict(HANG)
        a = swing_angle(t)
        p["rot"], p["rot_about"] = a, PIVOT
        tuck = 0.5 + 0.5 * math.sin(2 * math.pi * (t - 0.95) / 1.4)
        p["near_foot"] = (HANG["near_foot"][0] + 18 * tuck, HANG["near_foot"][1] - 16 * tuck)
        p["far_foot"] = (HANG["far_foot"][0] + 18 * tuck, HANG["far_foot"][1] - 16 * tuck)
        p["turn"] = 0.3 - 0.012 * a
        p["mouth"] = "big"
        p["eyes"] = "happy" if abs(a) > 8 else "wide"
        p["y"] = -30.0
    elif t < 2.86:                                         # let go: drops and lands
        u = smooth(t, 2.58, 2.84)
        p = blend(HANG, KNUCKLES, u)
        p["rot"], p["rot_about"] = 8.0 * (1 - u), PIVOT
        p["y"] = lerp(-30.0, 0.0, u) - 20 * math.sin(math.pi * u)
        p.update(eyes="wide", mouth="o")
    else:                                                  # thump, and a grin
        p = dict(KNUCKLES)
        thump = bump(t, 2.84, 0.03, 0.0, 0.18)
        p["squash"] = 0.12 * thump
        p["hip"] = (KNUCKLES["hip"][0], KNUCKLES["hip"][1] + 8 * thump)
        grin = bump(t, 2.95, 0.15, 0.6, 0.25)
        p.update(eyes="happy" if grin > 0.3 else "open", mouth="big" if grin > 0.3 else "smile", blush=0.5 + 0.5 * grin,
                 turn=lerp(0.4, 0.05, grin), brows=0.4 * grin)
        age = t - 2.84
        if age < 0.65:                                     # dust thrown up all round
            a = 1 - smooth(age, 0.2, 0.65)
            spread = smooth(age, 0.0, 0.45)
            for k, (dx, r) in enumerate(((-112, 22), (-60, 17), (70, 18), (122, 24))):
                side = 1 if dx > 0 else -1
                front.append(lambda cv, dx=dx, r=r, k=k, a=a, spread=spread, side=side:
                             dust(cv, dx + side * 44 * spread, -16 - 16 * spread, r * (0.7 + 0.6 * spread), a, k + 3))
    # The vine, and leaves shaken off it.
    vx, vy = vine_end(t)
    if t < 0.95:
        sway = 18 * math.sin(2 * math.pi * 1.4 * t) * (1 - smooth(t, 0.4, 0.95))
    elif t < 2.6:
        sway = -0.8 * (swing_angle(t + 0.05) - swing_angle(t - 0.05)) / 0.1 * 0.12
    else:
        sway = 14 * math.sin(2 * math.pi * 1.6 * (t - 2.6)) * (1 - smooth(t, 2.6, 3.7))
    back.append(lambda cv, vx=vx, vy=vy, sway=sway: vine(cv, PIVOT, (vx, vy), sway))
    for k in range(4):
        start = 1.0 + 0.32 * k
        age = t - start
        if 0 <= age < 1.2:
            x0, y0 = turn(PIVOT[0], -430 + 40 * k, swing_angle(start), PIVOT)
            lx = x0 + 60 * math.sin(2.5 * age + k) * (0.4 + age)
            ly = y0 + 160 * age
            front.append(lambda cv, lx=lx, ly=ly, age=age, k=k: leaf(cv, lx, ly, 0.8, 360 * age + 90 * k, alpha=1 - smooth(age, 0.8, 1.2)))
    p["back"] = tuple(back)
    p["front"] = tuple(front)
    return p


# ---- being carried, and falling
def carried(t):
    """Being carried: hanging calmly, its long arms dangling and swaying, a sheepish grin."""
    w = 2 * math.pi * t / 0.8
    return dict(STAND, hip=(-4.0, -70.0), pitch=2.0, yaw=30.0, roll=3 * math.sin(w), eyes="open", look=(0.0, -0.3),
                mouth="sheepish", worry=1.0, brows=0.5, blush=1.0, tilt=4 * math.sin(w + 0.6), turn=0.15, sweat=1.0,
                near_hand=(-46 + 9 * math.sin(w - 0.9), -44 + 3 * math.cos(w)), far_hand=(48 + 9 * math.sin(w - 0.9), -46 - 3 * math.cos(w)),
                near_angle=95.0 + 10 * math.sin(w - 1.2), far_angle=85.0 + 10 * math.sin(w - 1.2),
                near_foot=(-24.0 + 4 * math.sin(w - 0.5), -8.0), far_foot=(26.0 + 4 * math.sin(w - 0.5), -10.0), near_toe=24.0, far_toe=20.0)


def falling(t):
    """Dropping through the air: arms and legs spread wide, eyes wide."""
    w = 2 * math.pi * t / 0.24
    s, c = math.sin(w), math.cos(w)
    return dict(STAND, hip=(-4.0, -92.0), yaw=30.0, eyes="wide", mouth="o", brows=1.0, tuft=-30.0, roll=2 * s,
                near_hand=(-112.0 + 4 * c, -206.0 + 5 * s), far_hand=(128.0 - 4 * c, -210.0 - 5 * s), near_grip="open",
                far_grip="open", near_angle=-130.0 + 8 * s, far_angle=-50.0 - 8 * s, near_elbow=-1, far_elbow=-1, far_front=False,
                near_foot=(-84.0 + 3 * s, -52.0 + 4 * c), far_foot=(84.0 + 3 * s, -58.0 - 4 * c), near_toe=-50.0 + 8 * c,
                far_toe=30.0 - 8 * c)


# ---------------------------------------------------------------- follow-through
def prepare(poses, fps, loops):
    """Follow-through: the tuft on its head sways after the head's movements."""
    heads = [scene(p, head_at(p)) for p in poses]
    n = len(poses)
    for i, p in enumerate(poses):
        a = heads[(i - 1) % n] if (loops or i > 0) else heads[i]
        b = heads[(i + 1) % n] if (loops or i < n - 1) else heads[i]
        p["_vx"], p["_vy"] = (b[0] - a[0]) * fps / 2, (b[1] - a[1]) * fps / 2
    springs = {
        "tuft": (lambda p, i: clamp(p.get("tuft", 0.0) - 0.05 * p["_vx"] + 0.02 * p["_vy"] - 0.6 * p.get("tilt", 0.0)
                                    - 0.5 * p.get("rot", 0.0), -45.0, 45.0), 3.0, 0.3),
    }
    out = art.follow(poses, fps, loops, springs)
    for p in out:
        p["tuft"] = round(p["tuft"] * 2) / 2          # still frames stay the same, so they are saved once
    return out


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 8.0, 10, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Gorilla Groove", dance, 1.0, 20, 1.0),
    "dance_chest_drum": ("Chest Drum", chest_drum, 2.0, 20, 0.7),
    "dance_banana_juggle": ("Banana Juggle", banana_juggle, 4.0, 20, 0.7),
    "dance_vine_swing": ("Vine Swing", vine_swing, 4.0, 20, 0.7),
    "drag": (None, carried, 0.8, 10, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
}


# ---------------------------------------------------------------- building the pack
_JOB = None                               # (poses, density): the clip being drawn, for the workers


def _draw_frame(i):
    poses, density = _JOB
    return render(poses[i], density)


def render_all(poses, density):
    """Every pose drawn, shared out over every processor there is. Each frame is drawn on
    its own, so the result is the same however the work is shared out."""
    global _JOB
    _JOB = (poses, density)
    workers = min(os.cpu_count() or 1, len(poses))
    try:
        context = multiprocessing.get_context("fork")
    except ValueError:                    # (no fork on this system: one at a time)
        context = None
    if workers > 1 and context is not None:
        with context.Pool(workers) as pool:
            return pool.map(_draw_frame, range(len(poses)), chunksize=1)
    return [_draw_frame(i) for i in range(len(poses))]


def build_clip(key, base_density):
    """Draws one clip: its frames (a frame the same as the one before is kept once and shown
    for longer), their durations in ms, and the anchor (where its feet are) in the frames."""
    _, clip, seconds, fps, factor = CLIPS[key]
    count = max(1, int(round(seconds * fps)))
    poses = prepare([clip(i / fps) for i in range(count)], fps, True)
    density = base_density * factor
    images = render_all(poses, density)
    frames, durations = [], []
    step = round(1000 / fps)
    for image in images:
        if frames and np.array_equal(frames[-1], image):
            durations[-1] += step
        else:
            frames.append(image)
            durations.append(step)
    durations[-1] += round(seconds * 1000) - sum(durations)
    anchor = (-VIEW[0] * density, -VIEW[1] * density)
    frames, anchor, edge_ = art.crop(frames, anchor)
    if edge_:
        print(f"note: {key} reaches the edge of the picture, so something in it is cut off")
    return frames, durations, anchor, density


def build(only=(), sheet=None):
    """Draws every clip (or only those named) and writes the sheets, their .import files and
    character.json into the pack."""
    manifest_path = PACK / "character.json"
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"clips": {}}
    manifest = {"name": "Gorilla", "height": old.get("height", HEIGHT), "facing": "right", "removeBackground": False, "clips": {}}
    drawn = []
    total = 0.0
    for key, (menu, _, _, _, factor) in CLIPS.items():
        if only and key not in only:
            if key in old.get("clips", {}):
                manifest["clips"][key] = old["clips"][key]
            continue
        frames, durations, anchor, density = build_clip(key, DENSITY)
        for old_file in PACK.glob(f"{key}_*.webp"):     # (only its own: "dance" must not take "dance_chest_drum")
            if re.fullmatch(re.escape(key) + r"_\d+x\d+\.webp", old_file.name):
                old_file.unlink()
                (old_file.parent / (old_file.name + ".import")).unlink(missing_ok=True)
        file, columns, rows = art.save_sheet(PACK / key, frames)
        (PACK / (file.name + ".import")).write_text('[remap]\n\nimporter="keep"\n')
        entry = {"file": file.name, "columns": columns, "rows": rows, "count": len(frames), "durations": durations, "anchor": anchor}
        if abs(factor - 1.0) > 1e-6:
            entry["scale"] = round(1.0 / factor, 4)
        if menu:
            entry["name"] = menu
        manifest["clips"][key] = entry
        if key == "idle":
            # The app makes the idle clip, at its tallest, `height` pixels high; standing still
            # on its knuckles it is to be HEIGHT of them.
            standing = render(KNUCKLES, density)[..., 3].any(axis=1).sum()
            manifest["height"] = round(HEIGHT * (frames[0].shape[0] - 4) / standing)
        mb = sum(f.shape[0] * f.shape[1] * 4 for f in frames) / 1e6
        total += mb
        drawn.append((key, frames))
        print(f"{file.name}: {len(frames)} frames of {frames[0].shape[1]}x{frames[0].shape[0]}, {sum(durations) / 1000:.2f} s, "
              f"{file.stat().st_size // 1024} KB, {mb:.1f} MB unpacked")
    print(f"these clips: {total:.1f} MB once the app has unpacked them")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    if sheet is not None and drawn:
        save_contact_sheet(sheet, drawn)


def save_contact_sheet(path, drawn, cell=150, columns=20):
    """Every frame of every clip on one page, each clip on a dark desktop and a light one by
    turns."""
    lines = sum(-(-len(frames) // columns) for _, frames in drawn)
    page = Image.new("RGBA", (columns * cell, lines * cell), (40, 44, 64, 255))
    line = 0
    for k, (_, frames) in enumerate(drawn):
        band = -(-len(frames) // columns)
        if k % 2:
            page.paste((236, 236, 240, 255), (0, line * cell, columns * cell, (line + band) * cell))
        for i, f in enumerate(frames):
            thumb = Image.fromarray(f, "RGBA")
            thumb.thumbnail((cell - 4, cell - 4), Image.LANCZOS)
            page.alpha_composite(thumb, ((i % columns) * cell + (cell - thumb.width) // 2,
                                         (line + i // columns) * cell + (cell - thumb.height) // 2))
        line += band
    page.convert("RGB").save(path)
    print(f"{path}: {page.width}x{page.height}")


SHOWCASE = [
    # The picture in the README (docs/gorilla.png), drawn by the app itself with
    # tools/showcase.gd: clip, the moment shown (s), and its label.
    ("idle", 0.0, "Idle"),
    ("dance", 0.02, "Gorilla Groove"),
    ("dance_chest_drum", 1.62, "Chest Drum"),
    ("dance_banana_juggle", 0.8, "Banana Juggle"),
    ("dance_vine_swing", 2.0, "Vine Swing"),
    ("sit", 2.3, "Snack time"),
]


def showcase():
    """Draws docs/gorilla.png with the app's own renderer (tools/showcase.gd), under a
    virtual screen if there is no screen."""
    godot = shutil.which("godot") or shutil.which("godot4")
    if godot is None:
        sys.exit("--showcase needs Godot on the PATH (as godot or godot4)")
    cmd = [godot, "--rendering-driver", "opengl3", "--resolution", "1880x700", "--path", str(ROOT), "-s", "tools/showcase.gd", "--",
           "gorilla", str(ROOT / "docs" / "gorilla.png")] + [f"{clip}:{at}:{label}" for clip, at, label in SHOWCASE]
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") and shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24"] + cmd
    subprocess.run(cmd, check=True)


def preview(out, poses, density=0.8):
    """Draws `poses` side by side, on a dark desktop and on a light one, for checking the look."""
    frames = [Image.fromarray(render(pz, density), "RGBA") for pz in poses]
    boxes = [f.getbbox() for f in frames]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    frames = [f.crop((x0 - 8, y0 - 8, x1 + 8, y1 + 8)) for f in frames]
    w, h = frames[0].size
    page = Image.new("RGBA", (w * len(frames), h * 2), (40, 44, 64, 255))
    page.paste((236, 236, 240, 255), (0, h, page.width, 2 * h))
    for i, f in enumerate(frames):
        page.alpha_composite(f, (i * w, 0))
        page.alpha_composite(f, (i * w, h))
    page.convert("RGB").save(out)
    print(out, page.size)


def main():
    if "--showcase" in sys.argv:
        showcase()
        return
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        preview(out, [KNUCKLES, dance(0.0), sitting(1.5), chest_drum(1.5)])
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    unknown = [a for a in only if a not in CLIPS]
    if unknown:
        sys.exit(f"no such clip: {', '.join(unknown)} (the clips are {', '.join(CLIPS)})")
    build(only, sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
