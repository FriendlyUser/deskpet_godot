#!/usr/bin/env python3
"""Draws Frankie, the stitched-together little monster, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/frankie.png, the picture in the README
    python3 make_frames.py --preview OUT   # draws a few poses side by side into OUT (a .png)
    python3 make_frames.py --preview OUT walk          # eight moments of a clip
    python3 make_frames.py --preview OUT sit 2.0 3.2   # the moments named, in seconds
        (add --big for twice the size, --small for the size he is on a desktop, on a light
        and a dark background)

Frankie's look follows an AI-generated reference picture supplied by the project's author. The
picture itself is not used: no pixel of it is in these frames and it is not in the repository. Every
frame is drawn from shapes by this script, with the drawing tools in tools/chibi_art.py.

He is a chibi monster made of spare parts, and very pleased about it: a big square head with
a flat top, pale green skin, a mop of black hair cut in a jagged fringe, a scar stapled right
across his forehead and another sewn up one cheek, thick eyebrows, big green eyes, a pink
button nose and rosy cheeks, pink ears, and four steel bolts (one at each temple and one
each side of his neck); a ragged olive-green coat with notched lapels, sewn-on patches and
a torn hem, over a brown waistcoat and a striped shirt; baggy charcoal trousers with ragged
ends; and big scuffed boots. He stands with one hand up, waving.

Each clip is a function of time that returns a pose; render() draws a pose. The tails of his
coat and the tuft of his hair follow his movements on springs.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bend, bump, clamp, lerp, mix, oval, ramp, rnd, smooth, spline, turn, wave  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (58, 32, 30)                       # the outline: a dark warm brown
SKIN, SKIN_SHADE, SKIN_DEEP, SKIN_LIGHT = (203, 216, 170), (160, 184, 138), (126, 152, 112), (232, 240, 204)
BLUSH = (240, 140, 124)
EAR_IN = (240, 164, 138)
NOSE, NOSE_SHADE, NOSE_LIGHT = (240, 142, 126), (206, 100, 96), (255, 206, 190)
HAIR, HAIR_SHADE, HAIR_LIGHT, HAIR_WARM = (58, 56, 64), (34, 32, 42), (112, 112, 128), (158, 112, 84)
STUBBLE = (128, 134, 122)                 # the shaved side of his head
BROW = (48, 44, 48)
LASH = (46, 28, 30)
IRIS, IRIS_DARK = (112, 178, 92), (34, 82, 50)
MOUTH, MOUTH_IN, TONGUE = (84, 36, 34), (112, 40, 44), (236, 128, 122)
STAPLE, STAPLE_LIGHT = (198, 180, 150), (238, 228, 204)
STEEL, STEEL_SHADE, STEEL_DEEP, STEEL_LIGHT = (176, 182, 196), (122, 128, 150), (88, 92, 114), (240, 242, 250)
COAT, COAT_SHADE, COAT_DEEP, COAT_LIGHT = (104, 126, 84), (74, 96, 68), (54, 72, 56), (152, 166, 110)
COAT_EDGE = (206, 190, 132)               # the worn, paler edge of the cloth
PATCH_TEAL, PATCH_MAUVE, PATCH_MOSS = (88, 132, 130), (128, 108, 116), (138, 128, 78)
VEST, VEST_SHADE, VEST_LIGHT = (140, 94, 62), (104, 66, 46), (184, 132, 90)
SHIRT, SHIRT_SHADE, STRIPE = (238, 228, 212), (204, 190, 186), (158, 146, 162)
CUFF, CUFF_SHADE = (214, 208, 214), (176, 168, 184)
TROUSER, TROUSER_SHADE, TROUSER_LIGHT, TROUSER_SEAM = (78, 78, 88), (52, 52, 64), (112, 112, 124), (140, 138, 146)
BOOT, BOOT_SHADE, BOOT_LIGHT, SOLE, LACE = (108, 102, 92), (74, 70, 68), (200, 170, 126), (58, 48, 48), (64, 52, 50)
BOLT_HOT, GLOW, DEEP = (255, 255, 240), (166, 228, 255), (64, 124, 255)
SMOKE, SMOKE_LINE, SMOKE_SHADE = (226, 226, 234), (120, 118, 138), (192, 192, 208)
FLASH = (214, 240, 255)                   # what the lightning lights him with

# ---------------------------------------------------------------- the figure (units)
# Feet at (0, 0), y downwards. Standing, he is about 300 units tall from his soles to the top
# of his hair, and nearly half of that is his head.
HIP_Y = -60.0
HIPS = (-21.0, 23.0)                      # the hip on our left, and the one on our right
THIGH, SHIN = 16.0, 15.0
ANKLE = 31.0                              # how far above the sole a trouser leg ends
WAIST_Y = -88.0
SHOULDER_Y = -146.0
SHOULDERS = ((-46.0, SHOULDER_Y + 11.0), (48.0, SHOULDER_Y + 11.0))     # where his arms turn
UPPER, FORE = 31.0, 28.0
REACH = UPPER + FORE
NECK = (0.0, -152.0)                      # where his head sits, and what it tips about
HEAD = (0.0, -218.0)                      # the middle of his head
HEM_Y = -53.0                             # the bottom of his coat
SEAT_DROP = 40.0                          # how far he comes down to sit on the floor
BOLTS = ((-66.0, -8.0), (68.0, -8.0))     # the bolts at his temples, from the middle of his head
NECK_BOLTS = ((-55.0, 54.0), (57.0, 56.0))
CROWN = (4.0, -78.0)                      # the top of his head, from its middle

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0,            # the whole figure
    crouch=0.0,                                     # how far the hips drop
    flip=False,                                     # facing the other way
    tilt=0.0, nod=0.0,                              # the head tipped (degrees) and moved down
    head_off=(0.0, 0.0), head_turn=0.0,             # the head moved off his neck, and turned over
    eyes="open", look=(0.0, 0.0), lid=0.0, brows=0.0, mouth="smile",
    knit=0.0,                                       # the eyebrows drawn down in the middle, 0 to 1 (straining)
    hair=0.0,                                       # his hair standing on end, 0 to 1
    left_hand=None, right_hand=None,                # where the wrists are (None: one hanging, the other up in a wave)
    left_grip="round", right_grip="open",
    left_elbow=1, right_elbow=1,                    # which way each elbow points (the waving arm's is down)
    wave=0.0,                                       # the waving hand turned at the wrist, degrees
    feet=((-26.0, 0.0), (27.0, 0.0)),               # the boot on our left, the boot on our right
    toes=(-1, 1),                                   # which way each boot points
    pitch=(0.0, 0.0),                               # each boot tipped, degrees
    seated=False,                                   # sat on the floor, the soles of his boots towards us
    coat=0.0, tuft=0.0,                             # springy parts (set by the springs)
    flash=0.0,                                      # lit by lightning, 0 to 1
    front=(), back=(),                              # things in front of and behind him
)

VIEW = (-250.0, -560.0, 500.0, 580.0)               # left, top, width, height of the scene, in units
DENSITY = 1.0                                       # saved pixels per unit


def drop(p):
    """How far the upper body is lowered by a crouch."""
    return p["crouch"]


def shoulder(side, p):
    x, y = SHOULDERS[0 if side == "left" else 1]
    return (x, y + drop(p))


def hand_rest(side, p):
    """Where a wrist is when it is not told where to be: the hand on our left hangs by his
    side, the one on our right is up beside his head, waving."""
    sx, sy = shoulder(side, p)
    return (sx - 26, sy + 49) if side == "left" else (sx + 36, sy - 19)


# ---------------------------------------------------------------- stitches, patches and ragged edges
def hatch(cv, mask, colour, spacing, width, angle=0.0, alpha=0.25, origin=(0.0, 0.0)):
    """Parallel lines across the mask (the stripes of his shirt, the weave of a patch). They
    are fixed to the part: they start from `origin` and are placed as things are now, so they
    turn with him. `angle` 0 gives upright lines."""
    if mask.empty:
        return
    h, w = mask.a.shape
    ux, uy, _ = np.linalg.inv(cv.m) @ np.array([(mask.x0 + w / 2) / cv.k + cv.left, (mask.y0 + h / 2) / cv.k + cv.top, 1.0])
    stretch = float(min(np.linalg.svd(cv.m[:2, :2], compute_uv=False)))
    reach = math.hypot(w, h) / 2 / cv.k / max(stretch, 0.05) + spacing
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    across = (ux - origin[0]) * c + (uy - origin[1]) * s
    along_ = -(ux - origin[0]) * s + (uy - origin[1]) * c
    img = Image.new("L", (w, h), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    thick = max(1, round(cv.units(width)))
    for k in range(math.floor((across - reach) / spacing), math.ceil((across + reach) / spacing) + 1):
        bx, by = origin[0] + c * k * spacing, origin[1] + s * k * spacing
        (x0, y0), (x1, y1) = cv.px([(bx - s * (along_ - reach), by + c * (along_ - reach)),
                                    (bx - s * (along_ + reach), by + c * (along_ + reach))])
        d.line((x0 - mask.x0, y0 - mask.y0, x1 - mask.x0, y1 - mask.y0), fill=255, width=thick)
    cv.paint(art.Mask(np.array(img), mask.x0, mask.y0) & mask, colour, alpha)


def along(points, spacing, offset=0.5):
    """Points every `spacing` units along a line, with the direction of the line there."""
    out = []
    pts = [tuple(q) for q in points]
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    if total <= 0:
        return out
    count = max(1, int(total / spacing))
    step = total / count
    s, k, walked = step * offset, 0, 0.0
    while s < total and k < len(seg):
        while k < len(seg) and walked + seg[k] < s:
            walked += seg[k]
            k += 1
        if k >= len(seg):
            break
        u = (s - walked) / max(seg[k], 1e-6)
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        d = max(seg[k], 1e-6)
        out.append(((lerp(ax, bx, u), lerp(ay, by, u)), ((bx - ax) / d, (by - ay) / d)))
        s += step
    return out


def stitch(cv, x, y, ux, uy, length, width, colour, within=None, alpha=1.0):
    """One stitch: a short thread centred on (x, y) and lying along (ux, uy)."""
    h = length / 2
    m = cv.line_mask([(x - ux * h, y - uy * h), (x + ux * h, y + uy * h)], width)
    cv.paint(m & within if within is not None else m, colour, alpha)


def seam(cv, points, within=None, spacing=8.0, length=6.0, width=1.5, colour=LINE, line=1.4, alpha=0.9):
    """A sewn-up seam: a thin line with stitches across it."""
    pts = spline(points, closed=False, n=6) if len(points) > 2 else points
    if line:
        m = cv.line_mask(pts, line)
        cv.paint(m & within if within is not None else m, colour, alpha)
    for (x, y), (ux, uy) in along(pts, spacing):
        stitch(cv, x, y, -uy, ux, length, width, colour, within, alpha)


def staples(cv, points, within=None, spacing=11.0):
    """The scar across his forehead: a dark line, held shut with pale metal staples."""
    pts = spline(points, closed=False, n=6)
    m = cv.line_mask(pts, 1.6)
    cv.paint(m & within if within is not None else m, LINE, 0.9)
    for (x, y), (ux, uy) in along(pts, spacing):
        for w, c in ((4.6, LINE), (2.4, STAPLE)):
            stitch(cv, x, y, -uy, ux, 7.4 if c is LINE else 5.4, w, c, within)
        stitch(cv, x - ux * 0.4, y - uy * 0.4, -uy, ux, 3.4, 0.9, STAPLE_LIGHT, within)


def patch(cv, corners, colour, within=None, width=2.0, weave=True):
    """A square of other cloth sewn on: its weave, its shadow, an outline, and stitches over
    its edge."""
    pts = spline(corners, n=3)
    m = cv.mask(pts)
    if within is not None:
        m = m & within
    cv.paint(m, colour)
    (ax, ay), (bx, by) = corners[0], corners[1]
    if weave:
        hatch(cv, m, mix(colour, (255, 255, 255), 0.35), 3.6, 0.8, math.degrees(math.atan2(by - ay, bx - ax)) + 45, 0.3, corners[0])
    cv.shade(m, mix(colour, LINE, 0.32), depth=3.2)
    edge = cv.line_mask(pts, width, closed=True)
    cv.paint(edge & within if within is not None else edge, LINE)
    n = len(corners)
    for i in range(n):                             # two stitches over each side
        (ax, ay), (bx, by) = corners[i], corners[(i + 1) % n]
        d = math.hypot(bx - ax, by - ay) or 1.0
        ux, uy = (bx - ax) / d, (by - ay) / d
        for u in ((0.28, 0.72) if d > 12 else (0.5,)):
            stitch(cv, lerp(ax, bx, u), lerp(ay, by, u), -uy, ux, 6.0, 1.5, LINE, within)
    return m


def ragged(a, b, depth, teeth, seed=0, sway=0.0):
    """The torn edge of some cloth between a and b: a zigzag of `teeth` uneven points
    `depth` units long, hanging on the right of the way from a to b."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1.0
    ux, uy = (bx - ax) / d, (by - ay) / d
    nx, ny = -uy, ux
    pts = [a]
    for i in range(teeth):
        u0 = (i + 0.5 + 0.24 * (rnd(seed, i) - 0.5)) / teeth
        k = depth * (0.6 + 0.6 * rnd(seed, i + 20))
        pts.append((ax + ux * d * u0 + nx * k + sway * 0.12 * k, ay + uy * d * u0 + ny * k))
        if i < teeth - 1:
            u1 = (i + 1) / teeth
            pts.append((ax + ux * d * u1 + nx * depth * 0.12, ay + uy * d * u1 + ny * depth * 0.12))
    pts.append(b)
    return pts


# ---------------------------------------------------------------- drawing the parts
def draw_boot(cv, fx, fy, toe, near, pitch=0.0):
    """A big scuffed boot with its sole at (fx, fy): a round toe cap, a thick sole and three
    laces. `toe` is the way it points (1 right, -1 left)."""
    cv.push(move=(fx, fy), rotate=pitch * toe, about=(0.0, -ANKLE), scale=(toe, 1.0))
    shape = spline([(-16, -35), (15, -35), (16, -22), (23, -21), (31, -15), (34, -6), (31, 1), (-15, 1),
                    (-18, -5), (-17, -18)], n=5)
    colour = BOOT if near else mix(BOOT, BOOT_SHADE, 0.22)
    m = cv.fill(shape, colour, line=LINE, width=3.2)
    cv.shade(m, BOOT_SHADE, depth=6.5)
    cv.within(m, oval(21, -14, 8.5, 5.0, -14), BOOT_LIGHT, alpha=0.85)                # the scuffed toe cap
    cv.within(m, oval(24, -17, 2.6, 1.6, -14), (255, 240, 214), alpha=0.9)
    cv.paint(cv.line_mask(spline([(8, -20), (13, -12), (12, -5.5)], closed=False, n=5), 1.6) & m, LINE, 0.75)     # the toe cap's seam
    cv.within(m, [(-20, -5.4), (38, -5.4), (38, 4), (-20, 4)], SOLE)
    cv.paint(cv.line_mask([(-18, -6.2), (34, -6.2)], 1.7) & m, mix(BOOT_LIGHT, BOOT, 0.4), 0.9)     # the welt
    for y in (-29.5, -24.5, -19.5):                # laces
        lace = [(-9, y), (9, y + 1.6)]
        cv.paint(cv.line_mask(lace, 3.8) & m, LACE)
        cv.paint(cv.line_mask(lace, 1.4) & m, mix(BOOT_LIGHT, BOOT, 0.3), 0.9)
    cv.pop()


def draw_leg(cv, hip, foot, near, toe, pitch=0.0):
    """A boot, and a short baggy trouser leg that ends in rags above it, sewn up the side."""
    knee, ankle = bend(hip, THIGH, SHIN, (foot[0], foot[1] - ANKLE), outward=-toe)
    ux, uy = ankle[0] - knee[0], ankle[1] - knee[1]
    d = math.hypot(ux, uy) or 1.0
    ux, uy = ux / d, uy / d
    fy = ankle[1] + ANKLE
    lift = clamp(-fy / 6.0)
    draw_boot(cv, ankle[0], fy, toe, near, pitch + (math.degrees(math.atan2(uy, ux)) - 90) * 0.5 * lift * toe)
    colour = TROUSER if near else mix(TROUSER, TROUSER_SHADE, 0.25)
    m = art.limb(cv, [hip, knee, ankle], 34.0, colour, LINE, 3.0, 33.0, shade=TROUSER_SHADE,
                 light=TROUSER_LIGHT if near else None, caps=(False, False))
    # The torn end of the trouser leg, hanging over the top of the boot.
    a = (ankle[0] + uy * 19.5, ankle[1] - ux * 19.5)
    b = (ankle[0] - uy * 19.5, ankle[1] + ux * 19.5)
    edge = ragged(a, b, 7.5, 5, seed=4 if near else 9)
    rag = [(a[0] - ux * 5, a[1] - uy * 5)] + edge + [(b[0] - ux * 5, b[1] - uy * 5)]
    rm = cv.fill(rag, colour)
    cv.shade(rm, TROUSER_SHADE, depth=4)
    cv.stroke(edge, LINE, 2.8)
    cv.stroke([rag[0], edge[0]], LINE, 2.8)
    cv.stroke([edge[-1], rag[-1]], LINE, 2.8)
    # A seam sewn up the outside of the leg.
    out = 8.5 * toe
    line = [(q[0] - uy * out, q[1] + ux * out) for q in (lerp_pt(hip, knee, 0.75), knee, lerp_pt(knee, ankle, 0.8))]
    seam(cv, line, within=m, spacing=7.0, length=5.0, width=1.3, colour=TROUSER_SEAM if near else LINE, line=1.2, alpha=0.8)


def lerp_pt(a, b, u):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))


def draw_sole(cv, x, y, near):
    """A boot seen from in front, its sole towards us (sitting with his legs out), and the
    ragged end of the trouser leg behind it."""
    colour = TROUSER if near else mix(TROUSER, TROUSER_SHADE, 0.25)
    rag = ragged((x - 21, y - 2), (x + 21, y - 2), 7.0, 5, seed=4 if near else 9)
    stub = [(x - 20, y - 22), (x - 21, y - 2)] + rag[1:-1] + [(x + 21, y - 2), (x + 20, y - 22)]
    cv.fill(stub, colour, line=LINE, width=2.8)
    upper = spline([(x - 16, y - 20), (x, y - 26), (x + 16, y - 20), (x + 19, y - 2), (x + 16, y + 17), (x, y + 21),
                    (x - 16, y + 17), (x - 19, y - 2)], n=5)
    m = cv.fill(upper, BOOT if near else mix(BOOT, BOOT_SHADE, 0.22), line=LINE, width=3.2)
    cv.shade(m, BOOT_SHADE, depth=5)
    cv.within(m, oval(x + 5, y - 19, 7, 3, -8), BOOT_LIGHT, alpha=0.8)
    sole = spline([(x - 13, y - 13), (x, y - 17), (x + 13, y - 13), (x + 15.5, y + 2), (x + 13, y + 16), (x, y + 19.5),
                   (x - 13, y + 16), (x - 15.5, y + 2)], n=5)
    sm = cv.fill(sole, SOLE, line=LINE, width=2.4)
    cv.shade(sm, mix(SOLE, (0, 0, 0), 0.3), depth=4)
    for k in range(-2, 3):                         # the tread
        cv.paint(cv.line_mask([(x - 12, y + 1 + k * 6.2), (x + 12, y + 1 + k * 6.2)], 2.0) & sm, mix(SOLE, BOOT_LIGHT, 0.32), 0.9)


def draw_hand(cv, x, y, r, angle, kind="round", thumb=1):
    """A hand at (x, y), `r` units across, its fingers pointing along `angle`: round (a loose
    mitten), fist, or open (four fingers spread and a thumb). `thumb` is the side the thumb
    is on (1: clockwise from the fingers)."""
    if kind == "open":
        for k, (off, length) in enumerate(((-33, 0.92), (-11, 1.08), (11, 1.04), (32, 0.86))):
            f = [turn(x + r * 0.35, y, angle + off, (x, y)), turn(x + r * (0.62 + length * 0.78), y, angle + off, (x, y))]
            cv.paint(cv.line_mask(f, r * 0.50 + 5.0), LINE)
            cv.paint(cv.line_mask(f, r * 0.50), SKIN)
        t = [turn(x + r * 0.05, y + thumb * r * 0.55, angle, (x, y)), turn(x + r * 0.55, y + thumb * r * 1.22, angle, (x, y))]
        cv.paint(cv.line_mask(t, r * 0.52 + 5.0), LINE)
        cv.paint(cv.line_mask(t, r * 0.52), SKIN)
    m = cv.fill(oval(x, y, r, r * 0.94, angle), SKIN, line=LINE, width=2.6)
    cv.shade(m, SKIN_SHADE, depth=r * 0.42)
    if kind == "open":
        for off, length in ((-33, 0.92), (-11, 1.08), (11, 1.04), (32, 0.86)):      # the fingers again, over the palm's outline
            f = [turn(x + r * 0.2, y, angle + off, (x, y)), turn(x + r * (0.62 + length * 0.78), y, angle + off, (x, y))]
            cv.paint(cv.line_mask(f, r * 0.50), SKIN)
        t = [turn(x + r * 0.0, y + thumb * r * 0.45, angle, (x, y)), turn(x + r * 0.55, y + thumb * r * 1.22, angle, (x, y))]
        cv.paint(cv.line_mask(t, r * 0.52), SKIN)
        cv.soft(m, oval(x + r * 0.1 * math.cos(math.radians(angle)), y + r * 0.1 * math.sin(math.radians(angle)), r * 0.5, r * 0.4),
                BLUSH, blur=3, alpha=0.4)
    else:
        for k in (-1, 0, 1):                       # the lines between his fingers
            a = turn(x + r * 0.35, y + k * r * 0.34, angle, (x, y))
            b = turn(x + r * 0.92, y + k * r * 0.30, angle, (x, y))
            cv.stroke([a, b], LINE, 1.3, alpha=0.6 if kind == "round" else 0.85)
        tx, ty = turn(x + r * 0.05, y + thumb * r * 0.78, angle, (x, y))
        tm = cv.fill(oval(tx, ty, r * 0.50, r * 0.34, angle + thumb * 28, n=20), SKIN, line=LINE, width=2.2)
        cv.shade(tm, SKIN_SHADE, depth=1.6)
    cv.rim(m, SKIN_LIGHT, depth=1.6, alpha=0.7)
    return m


def arm_geo(p, side):
    """An arm of pose p: (shoulder, elbow, wrist, the middle of the hand, the forearm's angle)."""
    sh = shoulder(side, p)
    target = p[side + "_hand"] or hand_rest(side, p)
    elbow, wrist = bend(sh, UPPER, FORE, target, outward=p[side + "_elbow"])
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(ux, uy) or 1.0
    ux, uy = ux / d, uy / d
    return sh, elbow, wrist, (wrist[0] + ux * 15.0, wrist[1] + uy * 15.0), math.degrees(math.atan2(uy, ux))


def draw_arm(cv, p, side, sleeve=True):
    """A coat sleeve with a patch on it and a torn end, the ragged cuff of his shirt, a wrist
    sewn on with big stitches, and a hand. Without `sleeve`, only the cuff and the hand: they
    are drawn again over his head when the hand is up beside it."""
    near = side == "left"
    sh, elbow, wrist, hand, angle = arm_geo(p, side)
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    nx, ny = -uy, ux
    if sleeve:
        draw_sleeve(cv, sh, elbow, wrist, near, (ux, uy))
    # The shirt cuff: a ragged band of pale cloth sticking out of the sleeve.
    a = (wrist[0] + nx * 12.5 - ux * 1.5, wrist[1] + ny * 12.5 - uy * 1.5)
    b = (wrist[0] - nx * 12.5 - ux * 1.5, wrist[1] - ny * 12.5 - uy * 1.5)
    a2, b2 = (a[0] + ux * 6.5, a[1] + uy * 6.5), (b[0] + ux * 6.5, b[1] + uy * 6.5)
    back = ragged(b, a, 5.5, 4, seed=30 if near else 34)            # its torn inner edge, up over the sleeve
    cuff = [a2] + [a] + back[::-1][1:-1] + [b] + [b2]
    cm = cv.fill(cuff, CUFF, line=LINE, width=2.4)
    cv.shade(cm, CUFF_SHADE, depth=3)
    draw_hand(cv, hand[0], hand[1], 13.0, angle + (p["wave"] if side == "right" else 0.0), p[side + "_grip"],
              thumb=1 if near else -1)
    # The stitches that hold his hand on.
    seam(cv, [(wrist[0] + nx * 11 + ux * 5.5, wrist[1] + ny * 11 + uy * 5.5), (wrist[0] - nx * 11 + ux * 5.5, wrist[1] - ny * 11 + uy * 5.5)],
         spacing=5.6, length=6.0, width=1.5, line=1.4)


def draw_sleeve(cv, sh, elbow, wrist, near, along_):
    """The sleeve of his coat: on our left a teal patch on the upper arm, on our right a mauve
    one on the forearm."""
    ux, uy = along_
    nx, ny = -uy, ux
    colour = COAT if near else mix(COAT, COAT_SHADE, 0.12)
    m = art.limb(cv, [sh, elbow, wrist], 25.0, colour, LINE, 3.0, 24.0, shade=COAT_SHADE, caps=(True, False))
    m = m | cv.mask(oval(sh[0], sh[1], 12.5, 12.5, n=24))
    cv.rim(m, COAT_EDGE if near else COAT_LIGHT, depth=2.0, alpha=0.7)
    if near:
        cx, cy = lerp(sh[0], elbow[0], 0.62), lerp(sh[1], elbow[1], 0.62)
        vx, vy = elbow[0] - sh[0], elbow[1] - sh[1]
        d = math.hypot(vx, vy) or 1.0
        vx, vy = vx / d, vy / d
        corners = [(cx + vx * i * 8.5 - vy * j * 8.0, cy + vy * i * 8.5 + vx * j * 8.0) for i, j in ((-1, -1), (1, -1.05), (1.1, 1), (-1, 1.1))]
        patch(cv, corners, PATCH_TEAL, within=m)
    else:
        cx, cy = lerp(elbow[0], wrist[0], 0.38), lerp(elbow[1], wrist[1], 0.38)
        corners = [(cx + ux * i * 8.0 + nx * j * 8.5, cy + uy * i * 8.0 + ny * j * 8.5) for i, j in ((-1, -1), (1, -1.05), (1.1, 1), (-1, 1.1))]
        patch(cv, corners, PATCH_MAUVE, within=m)
    return m


def draw_neck(cv, p):
    """His short neck, stitched round: all that shows when his head is off."""
    top = NECK[1] + drop(p)
    shape = spline([(-17, top + 12), (-18, top - 2), (-12, top - 10), (0, top - 12), (12, top - 10), (18, top - 2), (17, top + 12)], n=5)
    m = cv.fill(shape, SKIN_SHADE, line=LINE, width=3.0)
    cv.shade(m, SKIN_DEEP, depth=6)
    cv.within(m, oval(0, top - 7, 12, 3.4), SKIN, alpha=0.9)
    seam(cv, [(-17, top - 1), (0, top + 1.5), (17, top - 1)], within=m, spacing=6.5, length=5.5, width=1.4, line=1.3)


def coat_panel(p, side):
    """One front of his coat, from the shoulder to its torn hem (side: -1 our left, 1 our right)."""
    top = SHOULDER_Y + drop(p)
    hem = HEM_Y + drop(p) * 0.92
    sw = p["coat"]
    s = side
    cx = 1.0
    outer = [(cx + s * 21, top - 8), (cx + s * 40, top - 7), (cx + s * 53, top + 1), (cx + s * 57, top + 22), (cx + s * 62, top + 52),
             (cx + s * 69 + sw * 0.5, hem - 14), (cx + s * 73 + sw, hem)]
    inner = [(cx + s * 26 + sw * 0.7, hem + 2), (cx + s * 25, hem - 30), (cx + s * 26, top + 40), (cx + s * 23, top + 12)]
    start, end = (outer[-1], inner[0]) if s > 0 else (inner[0], outer[-1])
    edge = ragged(start, end, 8.5, 5, seed=11 if s < 0 else 17, sway=sw)
    edge = edge if s > 0 else edge[::-1]
    return spline(outer, closed=False, n=6)[:-1] + edge + spline(inner, closed=False, n=5)[1:], edge


def draw_body(cv, p):
    """The seat of his trousers, his striped shirt and brown waistcoat, and his coat hanging
    open over them."""
    top = SHOULDER_Y + drop(p)
    waist = WAIST_Y + drop(p)
    hip = HIP_Y + p["crouch"]
    # The trousers' seat.
    seat = spline([(-37, waist - 2), (39, waist - 2), (43, hip + 4), (38, hip + 15), (12, hip + 17), (1, hip + 10), (-9, hip + 17),
                   (-35, hip + 15), (-41, hip + 4)], n=6)
    tm = cv.fill(seat, TROUSER, line=LINE, width=3.0)
    cv.shade(tm, TROUSER_SHADE, depth=8)
    cv.paint(cv.line_mask(spline([(2, waist + 6), (4, waist + 16), (1.5, hip + 9)], closed=False, n=5), 1.7) & tm, LINE, 0.75)      # the fly
    for side in (-1, 1):
        cv.paint(cv.line_mask([(1 + side * 7, hip + 5), (1 + side * 19, hip)], 1.5) & tm, LINE, 0.5)
    # The shirt: off-white with fine stripes, its collar open at the neck.
    shirt = [(-24, top - 9), (26, top - 9), (24, top + 36), (-22, top + 36)]
    sm = cv.fill(shirt, SHIRT, line=LINE, width=2.6)
    hatch(cv, sm, STRIPE, 6.4, 2.2, 0.0, 0.85, (1.0, top))
    cv.shade(sm, SHIRT_SHADE, depth=5, alpha=0.7)
    for s in (-1, 1):                              # the points of the collar
        point = [(1 + s * 3, top + 4), (1 + s * 20, top - 9), (1 + s * 15, top + 15)]
        c = cv.fill(point, SHIRT, line=LINE, width=2.2)
        hatch(cv, c, STRIPE, 6.0, 1.8, -30.0 * s, 0.6, point[0])
    seam(cv, [(1, top + 6), (1, top + 24)], within=sm, spacing=6.0, length=5.0, width=1.3, line=1.3)
    # The waistcoat: a deep V, two buttons, and two points at the bottom.
    vest = [(-25, top - 2), (-3, top + 31), (5, top + 31), (27, top - 2), (30, waist + 2), (17, waist + 9), (1, waist + 1.5),
            (-15, waist + 9), (-28, waist + 2)]
    vm = cv.fill(vest, VEST, line=LINE, width=3.0)
    cv.shade(vm, VEST_SHADE, depth=8)
    cv.within(vm, [(1, top + 30), (11, top + 30), (11, waist + 12), (1, waist + 12)], VEST_LIGHT, alpha=0.28)     # the lighter front edge
    cv.paint(cv.line_mask([(1, top + 31), (1, waist + 1.5)], 1.8) & vm, LINE, 0.9)
    for by in (top + 40, top + 52):
        cv.stroke(oval(6.5, by, 3.6, 3.6, n=18), LINE, 1.7, closed=True)
        cv.stroke([(9.5, by), (13.0, by)], LINE, 1.6)
    for x, y in ((-14, top + 34), (17, top + 44)):   # a crease or two
        cv.paint(cv.line_mask([(x, y), (x - 2, y + 7)], 1.2) & vm, VEST_SHADE, 0.9)
    # The coat, open down the front, each side from the shoulder to its torn hem.
    for s in (-1, 1):
        shape, edge = coat_panel(p, s)
        m = cv.fill(shape, COAT)
        cv.shade(m, COAT_SHADE, depth=10)
        cv.within(m, [(s * 22, top + 30), (s * 34, top + 34), (s * 36, HEM_Y + drop(p) + 4), (s * 22, HEM_Y + drop(p) + 4)], COAT_DEEP, alpha=0.35)
        if s < 0:                                  # the worn edge down his lit side... which is our left: a pale band
            cv.rim(m, COAT_LIGHT, depth=2.2, alpha=0.6)
        cv.stroke(shape, LINE, 3.2, closed=True)
        # The lapel: a notched fold of the same cloth.
        lapel = [(1 + s * 21, top - 8), (1 + s * 38, top + 7), (1 + s * 31, top + 12), (1 + s * 40, top + 18), (1 + s * 25.5, top + 44),
                 (1 + s * 23, top + 14)]
        lm = cv.fill(lapel, mix(COAT, COAT_LIGHT, 0.22), line=LINE, width=2.8)
        cv.shade(lm, COAT_SHADE, depth=3.5, alpha=0.8)
        # Loose threads along the hem.
        for i, (x, y) in enumerate(edge[1:-1:2]):
            cv.stroke([(x, y - 9), (x - 1, y - 16)], COAT_DEEP, 1.2, alpha=0.7 if i % 2 else 0.0)
        if s < 0:
            patch(cv, [(-56, top + 52), (-41, top + 50), (-39, top + 70), (-55, top + 72)], PATCH_MOSS, within=m)
            for by in (top + 57, top + 74):        # two buttons
                cv.stroke(oval(-31.5, by, 3.4, 3.4, n=18), LINE, 1.7, closed=True)
            seam(cv, [(-49, top + 6), (-46, top + 24)], within=m, spacing=6.5, length=5.5, width=1.4, line=1.3)
        else:
            patch(cv, [(36, top + 56), (55, top + 53), (58, top + 74), (39, top + 77)], COAT_LIGHT, within=m)
            seam(cv, [(47, top + 4), (45, top + 22)], within=m, spacing=6.5, length=5.5, width=1.4, line=1.3)
            for x, y in ((34, top + 86), (40, top + 62), (50, top + 40)):            # darns
                cv.paint(cv.line_mask([(x, y), (x + 5, y - 1)], 1.3) & m, LINE, 0.7)


def draw_bolt(cv, x, y, side, glow=0.0):
    """A steel bolt sticking out of him sideways at (x, y): its shaft, and its round head
    seen nearly edge on."""
    s = side
    shaft = [(x - s * 7, y - 4.6), (x + s * 7, y - 4.6), (x + s * 7, y + 4.6), (x - s * 7, y + 4.6)]
    m = cv.fill(shaft, STEEL_SHADE, line=LINE, width=2.6)
    cv.within(m, [(x - 8, y - 3.4), (x + 8, y - 3.4), (x + 8, y - 0.6), (x - 8, y - 0.6)], STEEL_LIGHT, alpha=0.8)
    head = spline([(x + s * 6, y - 11), (x + s * 13.5, y - 12), (x + s * 16, y - 6), (x + s * 16, y + 6), (x + s * 13.5, y + 12),
                   (x + s * 6, y + 11), (x + s * 4.5, y)], n=5)
    hm = cv.fill(head, STEEL, line=LINE, width=2.8)
    cv.shade(hm, STEEL_SHADE, depth=3.4)
    cv.within(hm, [(x + s * 7.4, y - 13), (x + s * 10.4, y - 13), (x + s * 10.4, y + 13), (x + s * 7.4, y + 13)], STEEL_LIGHT, alpha=0.9)
    cv.within(hm, [(x + s * 12.6, y - 13), (x + s * 13.8, y - 13), (x + s * 13.8, y + 13), (x + s * 12.6, y + 13)], STEEL_DEEP, alpha=0.5)
    if glow > 0:
        cv.paint(hm, BOLT_HOT, 0.75 * glow)


def head_shape(hx, hy):
    """The outline of his head: flat on top, square at the temples, round at the cheeks and jaw."""
    return spline([(hx - 45, hy - 66), (hx, hy - 69), (hx + 45, hy - 66), (hx + 57, hy - 50), (hx + 59, hy - 16), (hx + 61, hy + 16),
                   (hx + 53, hy + 44), (hx + 31, hy + 60), (hx, hy + 65), (hx - 31, hy + 60), (hx - 53, hy + 44), (hx - 61, hy + 16),
                   (hx - 59, hy - 16), (hx - 57, hy - 50)], n=8)


def hair_shape(hx, hy, stand, tuft):
    """His hair: a mop with a jagged fringe. Standing on end (`stand` 0 to 1) the mop becomes
    a crown of spikes."""
    top = []
    spikes = ((-60, -44, 0), (-52, -74, 6), (-38, -80, 10), (-24, -77, 4), (-8, -86, 12), (6, -78, 3), (18, -90, 14), (30, -80, 6),
              (44, -78, 9), (56, -70, 5), (62, -42, 0))
    for i, (x, y, tall) in enumerate(spikes):
        lift = stand * (13 + 1.9 * tall) if 0 < i < len(spikes) - 1 else 0.0
        sway = tuft * (0.5 + 0.06 * tall) * (1 if 0 < i < len(spikes) - 1 else 0)
        top.append((hx + x * (1 + 0.10 * stand) + sway, hy + y - lift))
        if i < len(spikes) - 1:                    # the dip between this lock and the next
            nx_, ny_, _ = spikes[i + 1]
            top.append((hx + (x + nx_) / 2 * (1 + 0.06 * stand), hy + (y + ny_) / 2 + 5 + 9 * stand))
    fringe = [(52, -40), (46, -28), (38, -40), (30, -25), (20, -40), (11, -27), (1, -41), (-9, -27), (-19, -40), (-29, -26),
              (-39, -39), (-48, -27), (-56, -38)]
    return top + [(hx + x, hy + y) for x, y in fringe]


def draw_brow(cv, x, y, side, raise_=0.0, knit=0.0):
    """A thick dark eyebrow, a little arched (side: -1 our left). `knit` draws its inner end
    down, as when he strains."""
    pts = [(x - side * 13, y + 3.0 - raise_ * 1.5 + knit * 4.5), (x - side * 3, y - 2.5 - raise_ * 4 + knit * 5.0),
           (x + side * 13, y - 0.5 - raise_ * 5 - knit * 1.0)]
    cv.brush(spline(pts, closed=False, n=6), LINE, 9.4, 8.0, taper=0.12)
    cv.brush(spline(pts, closed=False, n=6), BROW, 7.0, 5.6, taper=0.14)


def draw_mouth(cv, x, y, kind):
    if kind == "zap":                              # gritted: a zigzag
        pts = [(x - 17 + 34 * i / 6, y + (3.2 if i % 2 else -3.2)) for i in range(7)]
        cv.stroke(pts, LINE, 2.6)
        return
    if kind == "smile":                            # as in his portrait: a wide curve with a dimple at each end
        pts = spline([(x - 21, y - 5), (x - 11, y + 2.5), (x, y + 5), (x + 11, y + 2.5), (x + 21, y - 5)], closed=False, n=6)
        cv.brush(pts, MOUTH, 3.2, 3.2, taper=0.12)
        for s in (-1, 1):
            cv.brush([(x + s * 19, y - 7), (x + s * 23, y - 4)], MOUTH, 2.6, 1.6, taper=0.0)
        return
    art.mouth(cv, x, y - 1, {"laugh": "open"}.get(kind, kind), 38 if kind in ("laugh", "grin") else 30, MOUTH, inside=MOUTH_IN, tongue=TONGUE)


def push_head(cv, p):
    """His head's own space. It tips about his neck; off his neck, it turns about its own middle."""
    ox, oy = p["head_off"]
    cv.push(move=(ox, p["nod"] + oy), rotate=p["tilt"], about=(NECK[0], NECK[1] + drop(p)))
    cv.push(rotate=p["head_turn"], about=(HEAD[0], HEAD[1] + drop(p)))


def draw_head(cv, p):
    """His head: bolts, ears, hair, the scars and the face."""
    hx, hy = HEAD
    hy += drop(p)
    push_head(cv, p)
    glow = p["flash"]
    for (bx, by), s in zip(NECK_BOLTS, (-1, 1)):
        draw_bolt(cv, hx + bx, hy + by, s, glow)
    for (bx, by), s in zip(BOLTS, (-1, 1)):
        draw_bolt(cv, hx + bx, hy + by, s, glow)
    for s in (-1, 1):                              # ears
        ex, ey = hx + s * 62 + 1, hy + 22
        em = cv.fill(oval(ex, ey, 11, 16, s * 8), mix(SKIN, EAR_IN, 0.35), line=LINE, width=3.0)
        cv.within(em, oval(ex + s * 1.5, ey + 1, 6, 10.5, s * 8), EAR_IN, alpha=0.9)
        cv.paint(cv.line_mask(spline([(ex + s * 3, ey - 8), (ex - s * 2, ey), (ex + s * 2, ey + 7)], closed=False, n=5), 1.5) & em, LINE, 0.6)
    m = cv.fill(head_shape(hx, hy), SKIN, line=LINE, width=3.4)
    cv.shade(m, SKIN_SHADE, depth=12)
    cv.within(m, [(hx + 46, hy - 60), (hx + 70, hy - 60), (hx + 70, hy + 4), (hx + 51, hy + 2), (hx + 47, hy - 20)], STUBBLE, alpha=0.9)   # shaved
    cv.soft(m, oval(hx, hy + 62, 46, 9), SKIN_SHADE, blur=5, alpha=0.5)
    cv.rim(m, SKIN_LIGHT, depth=2.6, alpha=0.7)
    for cx, cy, r in ((hx - 37, hy + 34, 12.0), (hx + 33, hy + 34, 12.0)):          # rosy cheeks
        cv.soft(m, oval(cx, cy, r, r * 0.7), BLUSH, blur=4, alpha=0.6)
        for k in (-1, 0, 1):
            cv.paint(cv.line_mask([(cx - 3 + k * 4.5, cy + 3.5), (cx + 1 + k * 4.5, cy - 3)], 1.2) & m, mix(BLUSH, MOUTH, 0.35), 0.6)
    # The scar sewn up his cheek, and a small one by his temple.
    seam(cv, [(hx + 28, hy + 57), (hx + 42, hy + 45), (hx + 53, hy + 30)], within=m, spacing=6.0, length=6.5, width=1.5, line=1.5)
    seam(cv, [(hx + 43, hy - 18), (hx + 45, hy - 6)], within=m, spacing=5.0, length=5.0, width=1.3, line=1.3)
    # The face.
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    eye_y = hy + 11.0
    for ex, kind, far in ((hx - 29, kinds[0], False), (hx + 25, kinds[1], True)):
        art.eye(cv, ex, eye_y, 14.0, 14.6, kind, p["look"], iris=IRIS, iris_dark=IRIS_DARK, lash=LASH, lid=p["lid"], far=far)
    for ex, s in ((hx - 29, -1), (hx + 25, 1)):
        draw_brow(cv, ex, hy - 13, s, p["brows"], p["knit"])
    nm = cv.fill(oval(hx - 2, hy + 25, 7.2, 5.6), NOSE, line=LINE, width=2.2)
    cv.shade(nm, NOSE_SHADE, depth=2.4)
    cv.within(nm, oval(hx - 4, hy + 23, 2.6, 1.6, -20), NOSE_LIGHT, alpha=0.95)
    draw_mouth(cv, hx - 2, hy + 39, p["mouth"])
    # His hair, with its jagged fringe, and the stapled scar across his forehead under it.
    staples(cv, [(hx - 54, hy - 16), (hx - 40, hy - 27), (hx - 20, hy - 31), (hx + 14, hy - 31), (hx + 54, hy - 26)], within=m)
    shape = hair_shape(hx, hy, p["hair"], p["tuft"])
    am = cv.fill(shape, HAIR, line=LINE, width=3.2)
    cv.shade(am, HAIR_SHADE, depth=8)
    for i, (x0, y0, x1, y1, w) in enumerate(((-40, -66, -47, -46, 5.0), (-22, -70, -26, -52, 4.0), (4, -72, 2, -54, 4.4),
                                             (26, -72, 28, -54, 3.8), (-50, -60, -54, -44, 3.6))):
        lift = p["hair"] * 12
        cv.paint(cv.mask(art.ribbon([(hx + x0, hy + y0 - lift), (hx + x1, hy + y1)], w, 0.6, 0.25, 0.0)) & am,
                 HAIR_WARM if i in (0, 4) else HAIR_LIGHT, 0.75)
    cv.pop()
    cv.pop()


# ---------------------------------------------------------------- placing him
def push_figure(cv, p):
    q = p["squash"]
    side = -1.0 if p["flip"] else 1.0
    cv.push(move=(p["x"], p["y"]), rotate=p["lean"], scale=(side * (1 + q * 0.6), 1 - q))


def where(pose, x, y, space="head"):
    """Where a point of his head (measured from its middle) or of his body is in the scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(0, 0, 1, 1, 1.0)
    push_figure(cv, p)
    if space == "head":
        push_head(cv, p)
        return cv.at(HEAD[0] + x, HEAD[1] + drop(p) + y)
    return cv.at(x, y + drop(p))


def hand_of(pose, side="right"):
    """Where the middle of a hand is in the scene, in a pose."""
    p = {**BASE, **pose}
    cv = art.Canvas(0, 0, 1, 1, 1.0)
    push_figure(cv, p)
    return cv.at(*arm_geo(p, side)[3])


def to_figure(pose, x, y):
    """Where a point of the scene is in his own space, before he is moved, leant and squashed:
    the other way round from where()."""
    p = {**BASE, **pose}
    cv = art.Canvas(0, 0, 1, 1, 1.0)
    push_figure(cv, p)
    v = np.linalg.inv(cv.m) @ np.array([x, y, 1.0])
    return float(v[0]), float(v[1])


def light_up(cv, amount):
    """Lit by lightning: everything drawn so far goes pale blue-white, the light parts of him
    most and the outlines least, so he can still be made out."""
    a = np.array(cv.img).astype(np.float32)
    lum = (a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32))[..., None] / 255.0
    k = amount * (0.34 + 0.6 * lum)
    a[..., :3] += (np.array(FLASH, np.float32) - a[..., :3]) * k
    cv.img = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def render(pose, density=DENSITY):
    """One frame: Frankie in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    cv.skin = SKIN
    for item in p["back"]:
        item(cv)
    push_figure(cv, p)
    hip_y = HIP_Y + p["crouch"]
    (lx, ly), (rx, ry) = p["feet"]
    if not p["seated"]:
        draw_leg(cv, (HIPS[1], hip_y), (rx, ry), False, p["toes"][1], p["pitch"][1])
        draw_leg(cv, (HIPS[0], hip_y), (lx, ly), True, p["toes"][0], p["pitch"][0])
    draw_body(cv, p)
    if p["seated"]:                                # his legs out in front of him, soles towards us
        draw_sole(cv, rx, ry - 20, False)
        draw_sole(cv, lx, ly - 20, True)
    draw_arm(cv, p, "right")
    draw_arm(cv, p, "left")
    draw_neck(cv, p)
    draw_head(cv, p)
    # A hand held up beside his head goes in front of it (unless the head is off, and flying past).
    if p["head_off"] == (0.0, 0.0):
        for side in ("right", "left"):
            if arm_geo(p, side)[2][1] < NECK[1] + drop(p) + 14:
                draw_arm(cv, p, side, sleeve=False)
    cv.pop()
    if p["flash"] > 0:
        light_up(cv, p["flash"])
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- things in the scene
def sparkles(cv, places, alpha=1.0):
    """Sparks: four-pointed stars, white-hot with a blue edge. places: (x, y, size, turned)."""
    for x, y, size, rot in places:
        art.sparkle(cv, x, y, size, BOLT_HOT, DEEP, alpha, rot)


def jagged(a, b, seed, wander=0.17, depth=4):
    """A lightning path from a to b: the straight line broken in the middle and pushed
    sideways, again and again."""
    pts = [a, b]
    for level in range(depth):
        nxt = [pts[0]]
        for i, (q0, q1) in enumerate(zip(pts, pts[1:])):
            dx, dy = q1[0] - q0[0], q1[1] - q0[1]
            k = (rnd(seed * 13 + level, i) - 0.5) * 2 * wander
            nxt += [((q0[0] + q1[0]) / 2 - dy * k, (q0[1] + q1[1]) / 2 + dx * k), q1]
        pts = nxt
    return pts


def lightning(cv, a, b, seed, width=5.0):
    """A stroke of lightning from a down to b, with a fork: white-hot, inside a pale blue
    glow that deepens to blue at its edge (so it shows on a light desktop as well as a dark one)."""
    path = jagged(a, b, seed)
    i = len(path) // 3 + int(rnd(seed, 7) * len(path) // 3)
    tip = (path[i][0] + (rnd(seed, 8) - 0.5) * 110, path[i][1] + 30 + 50 * rnd(seed, 9))
    fork = jagged(path[i], tip, seed + 5, 0.2, 3)
    for pts, w in ((path, width), (fork, width * 0.55)):
        m = cv.line_mask(pts, w)
        cv.paint(m.grown(cv.units(4.5)).blurred(cv.units(2.2)), DEEP, 0.75)
        cv.paint(m.grown(cv.units(2.0)).blurred(cv.units(1.0)), GLOW, 0.95)
    for pts, w in ((path, width), (fork, width * 0.55)):
        cv.paint(cv.line_mask(pts, w * 0.62), BOLT_HOT)


def smoke(cv, x, y, r, alpha, seed=0):
    art.puff(cv, x, y, r, SMOKE, SMOKE_LINE, alpha, seed, shade=SMOKE_SHADE)


# ---------------------------------------------------------------- moving him about
L_REST, R_REST = (118.0, 55.0, 1), (-28.0, 41.0, 1)        # an arm's place: angle from the shoulder, reach, elbow
L_OUT, R_OUT = (176.0, 57.0, 1), (4.0, 57.0, -1)            # held straight out to the side
L_UP, R_UP = (238.0, 56.0, 1), (-58.0, 56.0, -1)            # thrown up
R_DOWN = (62.0, 55.0, -1)                                   # the waving arm, hanging like the other
L_LAP, R_LAP = (100.0, 46.0, 1), (80.0, 46.0, -1)           # hands in his lap, sitting


def swing(a, b, u):
    """An arm `u` of the way from one place to another: the wrist goes round the shoulder,
    not through it."""
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], smooth(u, 0.3, 0.7)))


def arms(p, left=None, right=None):
    """Puts his arms where `left` and `right` say (angle, reach, elbow) in the pose p."""
    q = {**BASE, **p}
    for side, arm in (("left", left), ("right", right)):
        if arm is not None:
            sx, sy = shoulder(side, q)
            a = math.radians(arm[0])
            p[side + "_hand"] = (sx + arm[1] * math.cos(a), sy + arm[1] * math.sin(a))
            p[side + "_elbow"] = arm[2]
    return p


def grasp(p, side, at, elbow=1):
    """Puts the middle of a hand exactly at `at`, a point of the scene, however he leans or
    squashes: the wrist goes wherever that needs. This keeps his hand on the fishing rod, which
    the app draws from a point that does not move."""
    q = {**BASE, **p, side + "_elbow": elbow}
    gx, gy = to_figure(q, *at)
    wx, wy = gx, gy
    for _ in range(24):
        q[side + "_hand"] = (wx, wy)
        hx, hy = arm_geo(q, side)[3]
        wx, wy = wx + gx - hx, wy + gy - hy
    p[side + "_hand"], p[side + "_elbow"] = (wx, wy), elbow
    return p


def lean_on(p, degrees, foot):
    """Leans him `degrees` about a point of the floor (under one of his boots) instead of about
    his middle, and puts both boots flat on the floor again."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    fx, fy = foot
    p.update(lean=degrees, x=fx - (c * fx - s * fy), y=fy - (s * fx + c * fy))
    feet = p.get("feet", BASE["feet"])
    p["feet"] = tuple(to_figure(p, x, 0.0) for x, _ in feet)
    p["pitch"] = tuple(-degrees * toe for toe in p.get("toes", BASE["toes"]))
    return p


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


SEAT = dict(seated=True, crouch=SEAT_DROP, feet=((-29.0, 0.0), (31.0, 0.0)))


def idle(t):
    """Standing as in his portrait, one hand up. He blinks; waves, with a laugh; tips his head
    to one side; and a spark goes off at the bolt in his temple, which gives him a start.
    (The app adds the breathing.)"""
    sway = wave(t, 4.0)
    p = dict(eyes=blink(t, (0.8, 3.9, 7.3)) or "open", mouth="smile", tilt=1.0 * sway, coat=2.0 * wave(t, 4.0, 0.2))
    arms(p, (L_REST[0] + 1.5 * sway, L_REST[1], 1))
    # A wave: the hand wags at the wrist while the arm rocks, and he beams.
    waving = bump(t, 1.3, 0.25, 1.2, 0.3)
    if waving > 0:
        wag = math.sin(2 * math.pi * 2.5 * (t - 1.3))
        arms(p, right=(R_REST[0] - 14 * waving + 5 * wag * waving, R_REST[1] + 12 * waving, R_REST[2]))
        p.update(wave=20 * wag * waving, tilt=p["tilt"] + 3 * waving)
        if waving > 0.5:
            p.update(eyes="happy", mouth="laugh")
    # He tips his head to one side, and back.
    tip = bump(t, 4.3, 0.3, 1.1, 0.3)
    if tip > 0:
        p.update(tilt=p["tilt"] - 7 * tip, look=(-0.5 * tip, 0.0))
    # A spark at the bolt in his temple.
    zap = bump(t, 6.2, 0.05, 0.25, 0.1)
    if zap > 0:
        bx, by = where(p, BOLTS[1][0] + 16, BOLTS[1][1])
        k = int((t - 6.2) * 20)
        p["front"] = (lambda cv, bx=bx, by=by, k=k, a=zap: sparkles(
            cv, [(bx + 6 * rnd(k, 1), by - 8 * rnd(k, 2), 15 * a, 40 * k), (bx + 14 - 8 * rnd(k, 3), by + 12 * rnd(k, 4) - 4, 8 * a, 20 * k)], a),)
    start = bump(t, 6.22, 0.06, 0.55, 0.2)
    if start > 0.3:
        p.update(eyes="wide", mouth="o", brows=1.0, hair=0.14 * start, y=-4 * bump(t, 6.22, 0.06, 0.0, 0.2), look=(0.8, -0.3))
    return p


def walk_feet(t, period, lift=13.0, step=7.0):
    """Both boots through a lumbering stride on the spot: one comes up and forward while the
    other is planted."""
    feet = []
    for base, off in ((-26.0, 0.0), (27.0, 0.5)):
        u = (t / period + off) % 1.0
        up = math.sin(math.pi * u / 0.5) if u < 0.5 else 0.0
        feet.append((base + step * math.cos(2 * math.pi * u) * 0.5, -lift * up))
    return tuple(feet)


def walk(t, period=0.6):
    """A monster's lumber: rocking stiffly from boot to boot, picking each one up, both arms
    hanging and swinging, one forward as the other goes back."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    feet = walk_feet(t, period)
    p = dict(feet=feet, pitch=(-12 * clamp(-feet[0][1] / 13), -12 * clamp(-feet[1][1] / 13)), lean=4.0 * s, y=-3.0 * abs(s),
             tilt=-3.0 * s, nod=1.2 * c * c, eyes="open", mouth="smile", right_grip="round")
    return arms(p, (L_REST[0] + 12 * s, L_REST[1], 1), (R_DOWN[0] + 12 * s, R_DOWN[1], -1))


def sitting(t):
    """Sat on the floor with his legs straight out, the soles of his boots towards us, his
    hands in his lap. He blinks, wiggles his boots, looks at one of them, and is pleased."""
    wig = bump(t, 1.6, 0.2, 1.3, 0.3)
    kick = math.sin(2 * math.pi * 2.0 * (t - 1.6)) * wig
    p = dict(SEAT, eyes=blink(t, (0.7, 3.6, 5.3)) or "open", mouth="smile", right_grip="round", tilt=1.5 * wave(t, 6.0),
             feet=((-29.0 - 2.5 * kick, 2.5 * max(0.0, kick)), (31.0 - 2.5 * kick, 2.5 * max(0.0, -kick))))
    if wig > 0.2:
        p.update(look=(0.2 * kick, 0.9), nod=3 * wig, mouth="laugh" if wig > 0.8 else "smile")
    pleased = bump(t, 4.0, 0.2, 0.9, 0.2)
    if pleased > 0.5:
        p.update(eyes="happy", tilt=p["tilt"] + 5 * pleased)
    return arms(p, L_LAP, R_LAP)


def asleep(t):
    """Asleep sitting up, his chin on his chest and his head lolling to one side. The app adds
    the breathing and the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    p = dict(SEAT, eyes="closed", mouth="flat" if breath < 0.55 else "o", right_grip="round", tilt=9.0 + 1.5 * breath, nod=5.0 + 2.5 * breath,
             head_off=(3.0, 0.0), squash=0.012 * breath)
    return arms(p, (L_LAP[0], L_LAP[1] - 1.0 * breath, 1), (R_LAP[0], R_LAP[1] - 1.0 * breath, -1))


def dance(t):
    """The clip shown during every built-in dance move (Monster Bop): his waving arm punches
    up on each beat and the other swings out, his head rocks from side to side, and he laughs
    on one beat and grins on the next."""
    beat = t / 0.5
    hit = math.exp(-5.0 * (beat % 1.0))
    side = 1 if int(beat) % 2 == 0 else -1
    p = dict(y=-9 * hit, squash=0.05 * (1 - hit) ** 5 - 0.02 * hit, tilt=6 * side * (0.3 + 0.7 * hit), nod=2 * hit, lean=2.5 * side * hit,
             eyes="happy" if side > 0 else "open", mouth="laugh" if side > 0 else "grin", wave=16 * side * hit,
             feet=((-26.0, -5 * hit if side > 0 else 0.0), (27.0, -5 * hit if side < 0 else 0.0)))
    return arms(p, swing(L_REST, L_OUT, 0.25 + 0.55 * hit), (R_REST[0] - 30 * hit, R_REST[1] + 18 * hit, R_REST[2]))


def monster_mash(t):
    """Monster Mash, four seconds. Four great stomps, boot by boot, with his arms held out
    stiff at his sides like a monster in an old film; then both arms go up four times with a hop
    and a laugh."""
    beat = t / 0.5
    if beat < 4:
        k = int(beat)
        u = beat - k
        up = math.sin(math.pi * min(1.0, u / 0.8)) ** 0.8 if u < 0.8 else 0.0
        jolt = math.exp(-9 * u) if beat >= 1 else 0.0
        side = 1 if k % 2 == 0 else -1                 # 1: the boot on our left is in the air
        feet = ((-26.0 - 4 * up, -24 * up), (27.0, 0.0)) if side > 0 else ((-26.0, 0.0), (27.0 + 4 * up, -24 * up))
        p = dict(feet=feet, pitch=(-10 * up, 0.0) if side > 0 else (0.0, -10 * up), lean=5.5 * side * up - 2.0 * side * jolt,
                 squash=0.05 * jolt, tilt=-5 * side * up, nod=4 * jolt, eyes="half" if u < 0.8 else "open", brows=-0.4,
                 mouth="flat" if u < 0.8 else "grin", right_grip="round")
        return arms(p, (L_OUT[0] - 6 * up, L_OUT[1], 1), (R_OUT[0] + 6 * up, R_OUT[1], -1))
    u = (beat - 4) % 1.0
    hop = math.sin(math.pi * min(1.0, u / 0.7)) if u < 0.7 else 0.0
    land = math.exp(-10 * (u - 0.7)) if u >= 0.7 else (math.exp(-9 * u) if beat >= 5 else 0.0)
    p = dict(y=-26 * hop, squash=0.07 * land - 0.03 * hop, feet=((-26.0, -6 * hop), (27.0, -6 * hop)), pitch=(8 * hop, 8 * hop),
             tilt=4 * math.sin(2 * math.pi * u) * hop, nod=-2 * hop + 4 * land, eyes="happy", mouth="laugh", left_grip="open",
             wave=14 * math.sin(4 * math.pi * u) * hop)
    return arms(p, swing(L_OUT, L_UP, hop), swing(R_OUT, R_UP, hop))


STRIKE, RELEASE = 1.0, 2.5                           # when the lightning takes hold of him, and lets go
SKY = -520.0                                         # where it comes in from


def its_alive(t):
    """It's Alive!, four seconds. Sparks gather at his bolts and he looks up, worried;
    lightning comes down out of the sky into both of them and he goes rigid, hair on end,
    arms out, lit up and shaking; it lets go, and he stands there smoking and dazed, shakes
    his head, and throws both arms up, delighted."""
    frame = int(round(t * 20))
    if t < STRIKE:
        u = t / STRIKE
        p = dict(eyes="open" if u < 0.3 else "wide", mouth="smile" if u < 0.3 else "o", look=(0.0, -0.9 * smooth(t, 0.25, 0.5)),
                 nod=-2 * smooth(t, 0.25, 0.5), brows=smooth(t, 0.25, 0.5), hair=0.25 * u * u)
        arms(p, swing(L_REST, L_OUT, 0.15 * u), (R_REST[0] + 20 * u, R_REST[1], R_REST[2]))
        stars = []
        for k, (bx, by) in enumerate(BOLTS):
            x, y = where(p, bx + (16 if k else -16), by)
            if u > 0.15:
                stars.append((x + 14 * (rnd(frame, k) - 0.5), y + 16 * (rnd(frame, k + 2) - 0.6), 6 + 14 * u * (0.6 + 0.4 * rnd(frame, k + 4)), 90 * rnd(frame, k + 6)))
            if u > 0.55:
                stars.append((x + 26 * (rnd(frame, k + 8) - 0.5), y + 26 * (rnd(frame, k + 10) - 0.7), 4 + 8 * u * rnd(frame, k + 12), 90 * rnd(frame, k + 14)))
        p["front"] = (lambda cv, stars=stars: sparkles(cv, stars),)
        return p
    if t < RELEASE:
        on = smooth(t, STRIKE, STRIKE + 0.08)
        r = lambda k: rnd(frame, 40 + k) * 2 - 1           # noqa: E731
        p = dict(eyes="wide", mouth="zap", brows=1.0, hair=on * (0.86 + 0.14 * rnd(frame, 30)), x=3.5 * r(1), y=-8 * on + 2.5 * r(2),
                 lean=1.6 * r(3), tilt=2.5 * r(4), feet=((-30.0, -3 - 3 * rnd(frame, 31)), (31.0, -3 - 3 * rnd(frame, 32))),
                 pitch=(10.0, 10.0), left_grip="open", wave=14 * r(5), flash=(1.0 if frame % 3 == 0 else 0.2) * on)
        arms(p, (L_OUT[0] + 5 * r(6), L_OUT[1], 1), (R_OUT[0] - 18 + 5 * r(7), R_OUT[1], -1))
        strokes, stars = [], []
        for k, (bx, by) in enumerate(BOLTS):
            x, y = where(p, bx + (16 if k else -16), by)
            strokes.append(((x + (60 if k else -60) + 40 * r(8 + k), SKY), (x, y), frame * 2 + k))
            stars.append((x, y, 17 + 9 * rnd(frame, 50 + k), 90 * rnd(frame, 52 + k)))
        hx, hy = hand_of(p, "right")
        stars.append((hx + 20 * rnd(frame, 60), hy - 26 - 26 * rnd(frame, 61), 7 + 5 * rnd(frame, 62), 90 * rnd(frame, 63)))
        hx, hy = hand_of(p, "left")
        stars.append((hx - 16 * rnd(frame, 64), hy - 18 - 20 * rnd(frame, 65), 6 + 5 * rnd(frame, 66), 90 * rnd(frame, 67)))

        def draw(cv, strokes=strokes, stars=stars):
            for a, b, seed in strokes:
                lightning(cv, a, b, seed)
            sparkles(cv, stars)
        p["front"] = (draw,)
        return p
    u = t - RELEASE
    dazed = u < 0.7
    shake = 9 * math.sin(2 * math.pi * 5 * (u - 0.7)) * bump(u, 0.7, 0.1, 0.2, 0.1)
    cheer = smooth(u, 1.0, 1.16) * (1 - smooth(u, 1.36, 1.5))
    p = dict(eyes=("half" if u < 0.5 else "closed") if dazed else ("happy" if cheer > 0.3 else "open"),
             mouth="o" if dazed else ("laugh" if cheer > 0.3 else "smile"),
             hair=0.55 * math.exp(-3.2 * u) * (1 + 0.5 * math.cos(2 * math.pi * 3 * u)) if u < 1.2 else 0.0,
             squash=0.06 * math.exp(-6 * u) - 0.03 * cheer, y=-20 * bump(u, 0.98, 0.14, 0.04, 0.2),
             tilt=6 * math.sin(2 * math.pi * 1.2 * u) * (1 - smooth(u, 0.45, 0.7)) + shake, nod=5 * (1 - smooth(u, 0.4, 0.7)),
             left_grip="open" if cheer > 0.2 else "round", wave=14 * math.sin(2 * math.pi * 4 * u) * cheer)
    down = smooth(u, 0.0, 0.35)
    arms(p, swing(swing(L_OUT, L_REST, down), L_UP, cheer), swing(swing((R_OUT[0] - 18, R_OUT[1], -1), R_REST, down), R_UP, cheer))
    puffs = []
    cx, cy = where(dict(p, hair=0.0), *CROWN)
    for k in range(3):
        age = u - 0.14 * k
        if 0 < age < 0.85:
            puffs.append((cx - 26 + 26 * k + 9 * math.sin(5 * age + k), cy - 6 - 62 * age, 9 + 15 * age, 0.9 * (1 - age / 0.85) ** 0.8, k))
    p["front"] = (lambda cv, puffs=puffs: [smoke(cv, x, y, r, a, k) for x, y, r, a, k in puffs],)
    return p


POP, LAND = 0.7, 1.95                                # when his head comes off, and when he catches it


def lose_head(t):
    """Lose His Head, four seconds. A spark fizzes at the bolt in his neck, and his head pops
    clean off: up it goes, turning right over, while the rest of him throws up its hands. It
    comes down, he catches it on his neck with a thump, wobbles, and gives a wave to show
    that all is well."""
    frame = int(round(t * 20))
    if t < POP:
        u = t / POP
        wind = bump(t, 0.25, 0.15, 0.15, 0.15)
        p = dict(squash=0.05 * wind, nod=4 * wind, eyes="open" if u < 0.4 else "wide", mouth="smile" if u < 0.4 else "o",
                 brows=smooth(u, 0.4, 0.6), tilt=2.5 * math.sin(2 * math.pi * 9 * t) * smooth(t, 0.3, 0.5), look=(0.8 * smooth(u, 0.4, 0.6), 0.6))
        if u > 0.35:
            x, y = where(p, NECK_BOLTS[1][0] + 16, NECK_BOLTS[1][1])
            p["front"] = (lambda cv, x=x, y=y, f=frame, a=u: sparkles(cv, [(x + 8 * rnd(f, 1), y + 8 * (rnd(f, 2) - 0.5), 7 + 11 * a * rnd(f, 3), 90 * rnd(f, 4))]),)
        return p
    if t < LAND:
        u = (t - POP) / (LAND - POP)
        rise = 4 * u * (1 - u)
        up = smooth(t, POP, POP + 0.16)
        p = dict(head_off=(8 * math.sin(math.pi * u), -150 * rise), head_turn=360 * smooth(u, 0.0, 1.0), eyes="wide", mouth="o", brows=1.0,
                 hair=0.3 * rise, squash=-0.03 * bump(t, POP, 0.1, 0.0, 0.2), left_grip="open", wave=14 * math.sin(2 * math.pi * 5 * t),
                 feet=((-26.0, -4 * bump(t, POP, 0.1, 0.0, 0.25)), (27.0, -4 * bump(t, POP, 0.1, 0.0, 0.25))))
        return arms(p, swing(L_REST, L_UP, up), swing(R_REST, R_UP, up))
    u = t - LAND
    thump = math.exp(-7 * u)
    waving = smooth(u, 0.7, 0.9) * (1 - smooth(u, 1.6, 1.85))
    wag = math.sin(2 * math.pi * 2.5 * u)
    p = dict(squash=0.09 * thump, nod=7 * thump, tilt=10 * math.exp(-3.6 * u) * math.sin(2 * math.pi * 3.0 * u),
             eyes="closed" if u < 0.3 else ("half" if u < 0.38 else ("happy" if waving > 0.4 else "open")),
             mouth="flat" if u < 0.38 else ("laugh" if waving > 0.4 else "smile"), wave=20 * wag * waving)
    down = smooth(u, 0.08, 0.45)
    right = swing(R_UP, R_REST, down)
    return arms(p, swing(L_UP, L_REST, down), (right[0] - 14 * waving + 5 * wag * waving, right[1] + 12 * waving * down, -1))


def carried(t):
    """Picked up: wide eyes, a little "o", boots kicking and both arms waving."""
    w = 2 * math.pi * t / 0.4
    s = math.sin(w)
    p = dict(eyes="wide", mouth="o", brows=1.0, squash=-0.03, tilt=3 * math.sin(w + 1.2), hair=0.14 + 0.04 * math.sin(2 * w),
             feet=((-26 + 5 * s, -9 - 7 * max(0.0, s)), (27 + 5 * s, -9 - 7 * max(0.0, -s))), pitch=(12 * s, -12 * s),
             left_grip="open", wave=14 * math.sin(2 * w))
    return arms(p, (L_OUT[0] + 30 + 14 * math.sin(w + 0.6), L_OUT[1], 1), (R_REST[0] - 14 + 10 * math.sin(w + 2.2), R_REST[1] + 10, R_REST[2]))


def falling(t):
    """Dropping through the air: arms up, eyes wide, his hair and the tails of his coat
    streaming up."""
    w = 2 * math.pi * t / 0.24
    s = math.sin(w)
    p = dict(eyes="wide", mouth="o", brows=1.0, squash=-0.05, hair=0.5 + 0.06 * s, left_grip="open",
             feet=((-32.0, -9 - 2 * s), (33.0, -6 + 2 * s)), pitch=(14.0, 14.0), wave=6 * s)
    return arms(p, (L_UP[0] + 5 * s, L_UP[1], 1), (R_UP[0] - 5 * s, R_UP[1], -1))


# Where his hand holds the fishing rod, in units from his feet. The app draws the rod, its line,
# the float, the pond and the catch, all from this point, so his hand stays on it in every frame.
# (His arms are short and his shoulders wide: the hand on our left cannot reach across to it.)
GRIPS = {"fish_hold": (86.0, -104.0), "fish_reel": (70.0, -124.0)}


def fish_hold(t):
    """Fishing, waiting for a bite, four seconds: standing as usual, the rod held out in front
    of him in the hand on our right, the other hand hanging at his side. He breathes slowly,
    blinks twice and watches the float, his head tipped towards it."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    p = dict(eyes=blink(t, (1.1, 3.0)) or "open", look=(0.7, 0.55), lid=0.18, mouth="smile", right_grip="fist",
             squash=-0.010 * breath, tilt=3.0 + 1.0 * wave(t, 4.0, 0.1), coat=1.5 * wave(t, 4.0, 0.25))
    arms(p, (L_REST[0] - 2.0 + 2.0 * breath, L_REST[1], 1))
    return grasp(p, "right", GRIPS["fish_hold"])


def fish_reel(t):
    """Fishing, reeling in a catch, 0.8 s: leaning back on his heel with his eyes screwed shut,
    his brows drawn down and his teeth gritted, he hauls on the rod in two small tugs (a big
    one and a smaller one), his other fist clenched and swinging back with each."""
    u = (t / 0.4) % 1.0
    pull = (1.0, 0.6)[int(t / 0.4) % 2] * smooth(u, 0.0, 0.3) * (1 - smooth(u, 0.35, 1.0))
    p = dict(eyes="squint", mouth="zap", brows=-0.5, knit=0.8, right_grip="fist", left_grip="fist",
             feet=((-30.0, 0.0), (29.0, 0.0)), squash=0.02 * pull, tilt=-4.0 - 3.0 * pull)
    lean_on(p, -5.0 - 3.0 * pull, (20.0, 0.0))
    arms(p, (140.0 + 14.0 * pull, 46.0, 1))
    return grasp(p, "right", GRIPS["fish_reel"])


def prepare(poses, fps, loops):
    """Follow-through: the tails of his coat and the locks of his hair trail behind his
    movements and settle after them."""
    vx = art.motion(poses, "x", fps, loops)
    vl = art.motion(poses, "lean", fps, loops)
    vt = art.motion(poses, "tilt", fps, loops)
    for p, a, b, c in zip(poses, vx, vl, vt):
        p["_vx"], p["_vl"], p["_vt"] = a, b, c
    springs = {
        "coat": (lambda p, i: clamp(p.get("coat", 0.0) - 0.07 * p["_vx"] + 0.10 * p["_vl"], -9.0, 9.0), 2.4, 0.3),
        "tuft": (lambda p, i: clamp(p.get("tuft", 0.0) - 0.05 * p["_vx"] - 0.035 * p["_vt"], -7.0, 7.0), 3.2, 0.3),
    }
    return art.follow(poses, fps, loops, springs)


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, 0.6, 20, 1.0),
    "sit": (None, sitting, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Monster Bop", dance, 1.0, 20, 1.0),
    "dance_monster_mash": ("Monster Mash", monster_mash, 4.0, 20, 0.7),
    "dance_its_alive": ("It's Alive!", its_alive, 4.0, 20, 0.62),
    "dance_lose_his_head": ("Lose His Head", lose_head, 4.0, 20, 0.62),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
}

SHOWCASE = [
    # The picture in the README (docs/frankie.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.15, None),
    ("Monster Bop (every dance move)", "dance", 0.05, (150, 190, 110)),
    ("Monster Mash", "dance_monster_mash", 0.2, (190, 140, 90)),
    ("It's Alive!", "dance_its_alive", 1.55, (120, 180, 255)),
    ("Lose His Head", "dance_lose_his_head", 1.2, (170, 200, 130)),
    ("Sitting", "sit", 4.5, None),
    ("Napping", "sleep", 2.0, None),
]

STANDING = {}                             # what "standing still" means, for his height on screen
TARGET_HEIGHT = 176                       # how tall that is to be, in pixels at 100%
HEIGHT = 181                              # which makes his idle clip (a wave and a start included) this tall: the
#                                           `height` in character.json, which the app's tests and documents rely on


def preview(out, poses, density=1.0, small=False):
    """Draws `poses` side by side, for checking the look: on a dark floor, or (`small`) at
    the size he is on a desktop, on a light and a dark background."""
    frames = [Image.fromarray(render(pz, density), "RGBA") for pz in poses]
    boxes = [f.getbbox() or (0, 0, 1, 1) for f in frames]
    top, bottom = max(0, min(b[1] for b in boxes) - 8), min(frames[0].height, max(b[3] for b in boxes) + 8)
    frames = [f.crop((max(0, b[0] - 8), top, min(f.width, b[2] + 8), bottom)) for f, b in zip(frames, boxes)]
    if small:
        k = 0.58 / density
        frames = [f.resize((round(f.width * k), round(f.height * k)), Image.LANCZOS) for f in frames]
    width, height = sum(f.width for f in frames), frames[0].height
    page = Image.new("RGBA", (width, height * (2 if small else 1)), (52, 50, 84, 255))
    if small:
        page.paste((236, 238, 242, 255), (0, 0, width, height))
    x = 0
    for f in frames:
        page.alpha_composite(f, (x, 0))
        if small:
            page.alpha_composite(f, (x, height))
        x += f.width
    page.convert("RGB").save(out)
    print(out, page.size)


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "frankie.png", SHOWCASE, CLIPS, render, VIEW, STANDING, prepare=prepare)
        return
    if "--preview" in sys.argv:
        args = [a for a in sys.argv[sys.argv.index("--preview") + 1:] if not a.startswith("--")]
        out, rest = args[0], args[1:]
        if rest:                                  # moments of a clip, with its springs
            _, clip, seconds, fps, _ = CLIPS[rest[0]]
            count = max(1, int(round(seconds * fps)))
            sequence = prepare([clip(i / fps) for i in range(count)], fps, True)
            times = [float(a) for a in rest[1:]] or [seconds * i / 8 for i in range(8)]
            poses = [sequence[min(count - 1, int(round(t * fps)))] for t in times]
        else:
            poses = [{}, {"eyes": "happy", "mouth": "laugh"}, {"eyes": "wide", "mouth": "zap", "hair": 1.0, "brows": 1.0},
                     {"eyes": "closed", "mouth": "o", "tilt": 8}]
        preview(out, poses, 2.0 if "--big" in sys.argv else 1.0, "--small" in sys.argv)
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    made = art.build_pack(PACK, "Frankie", CLIPS, render, VIEW, DENSITY, STANDING, TARGET_HEIGHT, prepare=prepare, only=only,
                          sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None,
                          points={key: {"grip": grip} for key, grip in GRIPS.items()})
    if made["height"] != HEIGHT:
        print(f"note: character.json now says height {made['height']}, not {HEIGHT}: the idle clip has grown or shrunk, "
              f"so change HEIGHT (and the tests and documents that name it), or TARGET_HEIGHT to bring it back")


if __name__ == "__main__":
    main()
