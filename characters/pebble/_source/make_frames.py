#!/usr/bin/env python3
"""Draws Pebble, the little penguin, and builds every animation in its pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/pebble.png, the picture in the README

Pebble is an original character made for Buddy Studio Desktop: a round, plump little penguin
with big glossy eyes, a tuft of feathers on top, a knitted coral scarf, and a smooth stone it
treasures (penguins give each other pebbles as presents, hence the name). Nothing here starts
from a picture; every frame is drawn by this script, with the drawing tools in
tools/chibi_art.py.

Each clip is a function of time that returns a pose; render() draws a pose. The tuft and the
tails of the scarf follow its movements on springs.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bump, clamp, lerp, mix, oval, ramp, rnd, smooth, spline, turn  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (38, 44, 82)                       # the outline: a deep navy
BODY, BODY_SHADE, BODY_LIGHT, GLOSS = (86, 122, 184), (62, 90, 150), (150, 188, 236), (236, 244, 255)
BELLY, BELLY_SHADE = (255, 251, 243), (214, 220, 242)
BEAK, BEAK_SHADE, BEAK_LIGHT = (255, 184, 70), (230, 130, 44), (255, 228, 156)
MOUTH, TONGUE = (178, 66, 88), (255, 136, 154)
FEET, FEET_SHADE, FEET_LIGHT = (255, 160, 74), (222, 112, 46), (255, 204, 140)
EYE, EYE_LOW = (26, 28, 54), (88, 118, 190)
SCARF, SCARF_SHADE, SCARF_LIGHT, STRIPE = (236, 92, 84), (186, 54, 64), (255, 154, 134), (255, 240, 210)
PEBBLE, PEBBLE_SHADE, PEBBLE_LIGHT = (180, 174, 204), (134, 126, 164), (238, 234, 250)
FISH, FISH_SHADE, FISH_LIGHT, FISH_FIN = (156, 200, 230), (100, 144, 192), (226, 242, 252), (112, 162, 214)
SNOW, SNOW_SHADE, SNOW_LINE = (250, 252, 255), (206, 218, 244), (124, 140, 190)
HEART, HEART_SHADE = (255, 112, 142), (214, 66, 104)
BUBBLE = (196, 226, 255)

# ---------------------------------------------------------------- the figure (units; feet at 0, 0)
# One round body, head and all: an egg, widest low down. x = 0 is its middle, y = 0 the floor.
BODY_PTS = [(0, -224), (46, -215), (76, -192), (93, -154), (99, -112), (98, -72), (90, -40), (70, -18), (38, -8),
            (0, -6), (-38, -8), (-70, -18), (-90, -40), (-98, -72), (-99, -112), (-93, -154), (-76, -192), (-46, -215)]
HEAD_Y = -152.0                           # the height of the eyes
BEAK_Y = HEAD_Y + 17
FACE_R = 94.0                             # the head, as a ball, for turning the face
NEAR_ROOT, FAR_ROOT = (-84.0, -100.0), (84.0, -100.0)   # where the flippers join the body
FLIPPER_LEN = 62.0
REST_FLIP = 14.0                          # degrees out from the body, hanging
NEAR_FOOT, FAR_FOOT = (-26.0, -7.0), (30.0, -8.0)

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0, flip=False,
    pivot=(0.0, 0.0),                     # what the body leans and squashes about
    turn=0.3,                             # which way the face looks: -1 left, 0 at us, 1 right
    face_rot=0.0,                         # the face turned within the body (lying down, say)
    eyes="open", look=(0.0, 0.0),         # look moves the eyes a little (x, y), -1 to 1
    beak=0.0,                             # how far the beak is open, 0 to 1
    near=REST_FLIP, far=REST_FLIP,        # flippers: degrees out from hanging down (180 is straight up)
    near_foot=NEAR_FOOT, far_foot=FAR_FOOT,
    near_toe=0.0, far_toe=0.0,            # feet turned (degrees; negative lifts the toes)
    seated=False,
    tuft=0.0, tuft_len=1.0, scarf=0.0,    # the tuft's swing and stretch, the scarf's swing (springs)
    sx=1.0,                               # the whole of it squeezed across (-1: turned round)
    scarf_on=True,
    held=None,                            # draw(cv, x, y): something in the near flipper
    bubble=0.0,                           # a sleepy bubble at the beak, 0 to 1
    front=(), back=(),                    # things in front of and behind it
)

VIEW = (-340.0, -460.0, 680.0, 480.0)     # left, top, width, height of the scene, in units
DENSITY = 1.0                             # saved pixels per unit


# ---------------------------------------------------------------- parts
def face_layout(p):
    """Where the eyes and the beak are for the way the face is turned: (x, how wide) each."""
    th = 0.55 * p["turn"]
    out = {}
    for name, off in (("near", -0.40), ("far", 0.40)):
        phi = th + off
        out[name] = (FACE_R * math.sin(phi), max(0.3, math.cos(phi)))
    out["beak"] = (FACE_R * 1.02 * math.sin(th), max(0.55, math.cos(th)))
    return out


def body_mask(cv):
    return cv.mask(spline(BODY_PTS, n=8))


def draw_body(cv, p):
    pts = spline(BODY_PTS, n=8)
    m = cv.fill(pts, BODY, line=LINE, width=4.0)
    cv.gradient(m, mix(BODY, BODY_LIGHT, 0.25), BODY, (20, -224), (0, -120), alpha=0.8)
    cv.shade(m, BODY_SHADE, depth=18, soft=3)
    cv.rim(m, BODY_LIGHT, depth=4, alpha=0.8)
    # The white front: a face shaped like a rounded heart, running down into the belly.
    lay = face_layout(p)
    nx, nw = lay["near"]
    fx, fw = lay["far"]
    bx, _ = lay["beak"]
    cv.push(rotate=p["face_rot"], about=(bx * 0.6, HEAD_Y))
    face = cv.mask(oval(nx - 3, HEAD_Y + 4, 36 * nw, 40, n=40)) | cv.mask(oval(fx + 3, HEAD_Y + 4, 36 * fw, 40, n=40))
    face = face | cv.mask(oval(bx * 0.9, HEAD_Y + 26, (fx - nx) * 0.5 + 10, 30, n=40))
    face = face | cv.mask(oval(bx * 0.55, -78, 74, 70, n=48))
    cv.pop()
    face = face & m
    cv.paint(face, BELLY)
    cv.shade(face, BELLY_SHADE, depth=12, soft=3)
    cv.soft(face, oval(bx * 0.5, -40, 60, 30), BELLY_SHADE, blur=10, alpha=0.6)
    # Shine on the top of the head.
    cv.soft(m, oval(34, -196, 24, 11, -32), GLOSS, blur=5, alpha=0.75)
    cv.within(m, oval(40, -199, 9, 4.5, -32), (255, 255, 255), alpha=0.9)
    return m


def draw_tuft(cv, p):
    """Three little feathers on top of the head, swinging on a spring."""
    lay = face_layout(p)
    bx = 4 + lay["beak"][0] * 0.25
    for dx, length, ang, w in ((-9, 22, -32, 9.0), (9, 19, 24, 8.5), (0, 31, -6, 11.0)):
        length *= p["tuft_len"]
        a = ang + p["tuft"]
        base = (bx + dx, -216)
        mid = (base[0] + length * 0.55 * math.sin(math.radians(a)), base[1] - length * 0.55 * math.cos(math.radians(a)))
        a2 = a - 30 * (1 if dx <= 0 else -0.6)
        tip = (mid[0] + length * 0.5 * math.sin(math.radians(a2)), mid[1] - length * 0.5 * math.cos(math.radians(a2)))
        pts = spline([base, mid, tip], closed=False, n=6)
        cv.brush(pts, LINE, w + 6.5, 3.6, taper=0.0, taper_end=0.15)
        cv.brush(pts, BODY, w, 0.8, taper=0.0, taper_end=0.25)


def peng_eye(cv, x, y, rx, ry, kind, look, near):
    """A big glossy eye: dark, with a blue glow at the bottom and two shines."""
    if kind == "closed":                  # asleep: a curve, like a smile upside down
        pts = [(x - rx + 2 * rx * i / 10, y + ry * 0.05 + ry * 0.32 * math.sin(math.pi * i / 10)) for i in range(11)]
        cv.brush(pts, EYE, rx * 0.36, rx * 0.36, taper=0.22)
        return
    if kind == "happy":                   # ^ ^
        pts = [(x - rx + 2 * rx * i / 10, y + ry * 0.30 - ry * 0.55 * math.sin(math.pi * i / 10)) for i in range(11)]
        cv.brush(pts, EYE, rx * 0.38, rx * 0.38, taper=0.22)
        return
    if kind == "squint":                  # > <
        s = 1 if near else -1
        pts = [(x - s * rx * 0.75, y - ry * 0.55), (x + s * rx * 0.65, y), (x - s * rx * 0.75, y + ry * 0.55)]
        cv.brush(pts, EYE, rx * 0.40, rx * 0.34, taper=0.1)
        return
    grow = 1.12 if kind in ("wide", "sparkle") else 1.0
    rx, ry = rx * grow, ry * grow
    lx, ly = look
    x, y = x + lx * rx * 0.30, y + ly * ry * 0.16
    m = cv.mask(oval(x, y, rx, ry, n=40))
    cv.gradient(m, EYE, EYE_LOW, (x, y - ry * 0.1), (x, y + ry * 1.05))
    cv.paint(cv.mask(oval(x, y + ry * 0.62, rx * 0.62, ry * 0.30)) & m, mix(EYE_LOW, (255, 255, 255), 0.25), 0.55)
    if kind == "sparkle":
        art.sparkle(cv, x - rx * 0.22, y - ry * 0.28, rx * 0.70, (255, 255, 255))
        art.sparkle(cv, x + rx * 0.40, y + ry * 0.42, rx * 0.30, (255, 255, 255))
    else:
        cv.paint(cv.mask(oval(x - rx * 0.30, y - ry * 0.34, rx * 0.40, ry * 0.30, -25)) & m, (255, 255, 255))
        cv.paint(cv.mask(oval(x + rx * 0.36, y + ry * 0.40, rx * 0.17, ry * 0.13)) & m, (255, 255, 255), 0.9)
    if kind == "half":                    # sleepy or knowing: the lid comes down
        lid = [(x - rx * 1.3, y - ry * 1.4), (x + rx * 1.3, y - ry * 1.4), (x + rx * 1.3, y - ry * 0.1), (x - rx * 1.3, y - ry * 0.1)]
        cv.paint(cv.mask(lid) & m.grown(cv.units(1.0)), BELLY)
        cv.brush(spline([(x - rx * 1.05, y - ry * 0.02), (x, y - ry * 0.16), (x + rx * 1.05, y - ry * 0.02)], closed=False, n=5),
                 EYE, rx * 0.26, rx * 0.26, taper=0.2)


def draw_face(cv, p):
    lay = face_layout(p)
    bx, bw = lay["beak"]
    cv.push(rotate=p["face_rot"], about=(bx * 0.6, HEAD_Y))
    eyes = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    looks = p["look"] if isinstance(p["look"][0], tuple) else (p["look"], p["look"])
    for (name, near), kind, look in zip((("near", True), ("far", False)), eyes, looks):
        ex, ew = lay[name]
        peng_eye(cv, ex, HEAD_Y, 17 * ew, 21, kind, look, near)
    draw_beak(cv, bx, BEAK_Y, bw, p["beak"], p["turn"])
    if p["bubble"] > 0:
        r = 3 + 15 * p["bubble"]
        cx, cy = bx + 12 + r * 0.8, BEAK_Y + 6 + r * 0.2
        m = cv.mask(oval(cx, cy, r, r * 0.94))
        cv.paint(m, BUBBLE, 0.6)
        cv.stroke(oval(cx, cy, r, r * 0.94), mix(BUBBLE, LINE, 0.55), 2.0, closed=True)
        cv.paint(cv.mask(oval(cx - r * 0.35, cy - r * 0.35, r * 0.25, r * 0.16, -30)), (255, 255, 255), 0.9)
    cv.pop()


def draw_beak(cv, x, y, s, open_, turn_):
    """A small round beak pointing at us and a little to the side the face is turned."""
    x += 3 * turn_

    def P(dx, dy):
        return (x + dx * s, y + dy)
    if open_ > 0.02:
        lower = spline([P(-11, -1), P(12, -1), P(4, 8 + 15 * open_)], n=6)
        lm = cv.fill(lower, BEAK, line=LINE, width=2.8)
        cv.shade(lm, BEAK_SHADE, depth=4)
        inside = spline([P(-8, 0), P(9, 0), P(3.5, 4 + 12 * open_)], n=6)
        im = cv.fill(inside, MOUTH)
        cv.within(im, oval(x + 4 * s, y + 4 + 11 * open_, 7 * s, 4.5 + 2 * open_), TONGUE)
    upper = spline([P(-13, -2), P(-6, -8.5), P(7, -8.5), P(14, -2), P(4, 9 - 3 * open_)], n=6)
    m = cv.fill(upper, BEAK, line=LINE, width=2.8)
    cv.shade(m, BEAK_SHADE, depth=4)
    cv.within(m, oval(x - 2 * s, y - 4, 5 * s, 2.2, -8), BEAK_LIGHT, alpha=0.9)


FLIPPER = [(-8, 0), (-13, 14), (-15, 32), (-12, 49), (-5, 60), (4, 60), (10, 49), (12, 30), (10, 12), (7, 0)]


def flipper_pts(root, angle, side):
    """The outline of a flipper hanging from `root`, turned `angle` degrees out from the body
    (side -1: the near one, on the left; +1: the far one)."""
    rx, ry = root
    a = angle * (-side)
    shape = FLIPPER if side < 0 else [(-x, y) for x, y in FLIPPER]
    return [turn(rx + x, ry + y, a, root) for x, y in shape]


def flipper_tip(root, angle, side, along=0.92):
    return turn(root[0], root[1] + FLIPPER_LEN * along, angle * (-side), root)


def draw_flipper(cv, root, angle, side):
    pts = spline(flipper_pts(root, angle, side), n=5)
    m = cv.fill(pts, BODY, line=LINE, width=3.6)
    cv.shade(m, BODY_SHADE, depth=8)
    cv.rim(m, BODY_LIGHT, depth=2.6, alpha=0.7)
    return m


def draw_foot(cv, cx, cy, toe=0.0, near=True):
    """A webbed orange foot, toes to the right; `toe` turns it about the heel."""
    shape = [(-15, 1), (-11, -6), (2, -8), (14, -7), (22, -4), (18, -1), (24, 2), (18, 4), (21, 7), (6, 8), (-10, 6)]
    pts = [turn(cx + x, cy + y, toe, (cx - 10, cy)) for x, y in shape]
    m = cv.fill(spline(pts, n=4), FEET if near else mix(FEET, FEET_SHADE, 0.35), line=LINE, width=3.2)
    cv.shade(m, FEET_SHADE, depth=4)
    cv.within(m, [turn(cx + x, cy + y, toe, (cx - 10, cy)) for x, y in ((-6, -5), (8, -6.5), (8, -4), (-6, -2.5))], FEET_LIGHT, alpha=0.6)


def scarf_band():
    """The scarf round the body: a band that dips at the front, as a ring round a ball does
    seen from a little above."""
    top = [(x, -128 + 9 * (1 - (x / 102) ** 2)) for x in range(-102, 103, 12)]
    bottom = [(x, -104 + 10 * (1 - (x / 104) ** 2)) for x in range(104, -105, -13)]
    return spline(top + bottom, n=4)


def draw_scarf(cv, p, body_m):
    band = scarf_band()
    m = cv.fill(band, SCARF, line=LINE, width=3.4)
    cv.pattern(m, SCARF_SHADE, spacing=7.0, width=1.6, angle=0.0, alpha=0.35)
    cv.shade(m, SCARF_SHADE, depth=7)
    cv.rim(m, SCARF_LIGHT, depth=2.4, alpha=0.8)
    # The knot, on the near side, and its two tails hanging down, swinging on a spring.
    kx, ky = -46.0, -104.0
    for k, (dx, length, extra) in enumerate(((10, 52, -8), (-4, 62, 6))):
        a = p["scarf"] + extra
        start = (kx + dx, ky + 4)
        mid = turn(start[0] - 4, start[1] + length * 0.5, a * 0.6, start)
        end = turn(start[0] - 2 + 6 * math.sin(math.radians(a)), start[1] + length, a, start)
        path = spline([start, mid, end], closed=False, n=8)
        outline = art.ribbon(path, 19, 16)
        tm = cv.fill(outline, SCARF if k else mix(SCARF, SCARF_SHADE, 0.25), line=LINE, width=3.2)
        cv.pattern(tm, SCARF_SHADE, spacing=6.0, width=1.4, angle=-a * 0.5, alpha=0.35)
        cv.shade(tm, SCARF_SHADE, depth=5)
        # A cream stripe near the end, and a fringe.
        u0, u1 = int(len(path) * 0.62), int(len(path) * 0.76)
        stripe = art.ribbon(path[u0:u1 + 1], 19, 18)
        cv.paint(cv.mask(stripe) & tm, STRIPE)
        ex, ey = path[-1]
        ang = math.atan2(path[-1][1] - path[-3][1], path[-1][0] - path[-3][0])
        nx, ny = -math.sin(ang), math.cos(ang)
        for f in (-6.5, -2, 2.5, 7):
            fx, fy = ex + nx * f, ey + ny * f
            cv.stroke([(fx, fy), (fx + math.cos(ang) * 8, fy + math.sin(ang) * 8)], LINE, 4.4)
            cv.stroke([(fx, fy), (fx + math.cos(ang) * 7, fy + math.sin(ang) * 7)], SCARF, 2.0)
    km = cv.fill(oval(kx, ky, 15, 12, -10, n=28), SCARF, line=LINE, width=3.2)
    cv.pattern(km, SCARF_SHADE, spacing=6.0, width=1.4, angle=20, alpha=0.35)
    cv.shade(km, SCARF_SHADE, depth=5)
    cv.rim(km, SCARF_LIGHT, depth=2, alpha=0.8)


# ---------------------------------------------------------------- things in the scene
def draw_pebble(cv, x, y, r=12.0, rot=-12.0, shine=0.0):
    m = cv.fill(oval(x, y, r, r * 0.76, rot, n=32), PEBBLE, line=LINE, width=3.0)
    cv.shade(m, PEBBLE_SHADE, depth=r * 0.32)
    cv.within(m, oval(x - r * 0.32, y - r * 0.30, r * 0.34, r * 0.17, rot - 10), PEBBLE_LIGHT)
    if shine > 0:
        art.sparkle(cv, x + r * 0.55, y - r * 0.6, 4 + 7 * shine, (255, 255, 255), LINE, alpha=shine, rot=20 * shine)


def draw_fish(cv, x, y, size=1.0, rot=0.0, flap=0.0):
    """A small silver-blue fish, nose to the left."""
    s = size
    cv.push(rotate=rot, about=(x, y))
    tail = [(x + 20 * s, y), (x + 34 * s, y - 11 * s - 3 * flap * s), (x + 31 * s, y), (x + 34 * s, y + 11 * s - 3 * flap * s)]
    cv.fill(spline(tail, n=4), FISH_FIN, line=LINE, width=2.6)
    m = cv.fill(spline([(x - 24 * s, y), (x - 10 * s, y - 11 * s), (x + 12 * s, y - 9 * s), (x + 24 * s, y),
                        (x + 12 * s, y + 9 * s), (x - 10 * s, y + 10 * s)], n=6), FISH, line=LINE, width=2.8)
    cv.shade(m, FISH_SHADE, depth=4 * s)
    cv.within(m, oval(x - 4 * s, y - 4 * s, 13 * s, 3 * s, -6), FISH_LIGHT)
    cv.stroke(spline([(x - 9 * s, y - 7 * s), (x - 12 * s, y), (x - 9 * s, y + 7 * s)], closed=False, n=4), LINE, 1.6 * s, alpha=0.7)
    cv.paint(cv.mask(oval(x - 16 * s, y - 2 * s, 2.6 * s, 2.6 * s, n=12)), LINE)
    cv.pop()


def heart(cv, x, y, size, alpha=1.0, rot=0.0):
    s = size
    pts = [(0, 0.95), (-0.62, 0.30), (-0.86, -0.12), (-0.70, -0.55), (-0.32, -0.66), (0, -0.36),
           (0.32, -0.66), (0.70, -0.55), (0.86, -0.12), (0.62, 0.30)]
    pts = [turn(x + px * s, y + py * s, rot, (x, y)) for px, py in pts]
    m = cv.mask(spline(pts, n=5))
    cv.paint(m.grown(cv.units(1.6)), LINE, alpha)
    cv.paint(m, HEART, alpha)
    cv.paint(cv.mask(oval(x - s * 0.40, y - s * 0.28, s * 0.20, s * 0.13, -30)) & m, (255, 220, 228), alpha)


def snowflake(cv, x, y, r, alpha=1.0, rot=0.0):
    for k in range(3):
        a = math.radians(rot + 60 * k)
        p0 = (x - r * math.cos(a), y - r * math.sin(a))
        p1 = (x + r * math.cos(a), y + r * math.sin(a))
        cv.stroke([p0, p1], SNOW_LINE, max(1.6, r * 0.34), alpha=alpha * 0.9)
    for k in range(3):
        a = math.radians(rot + 60 * k)
        p0 = (x - r * math.cos(a), y - r * math.sin(a))
        p1 = (x + r * math.cos(a), y + r * math.sin(a))
        cv.stroke([p0, p1], SNOW, max(0.8, r * 0.18), alpha=alpha)


def exclaim(cv, x, y, size, alpha=1.0, mark="!"):
    s = size
    if mark == "!":
        bar = [(x - 0.10 * s, y - 0.95 * s), (x + 0.16 * s, y - 0.95 * s), (x + 0.07 * s, y - 0.18 * s), (x - 0.04 * s, y - 0.18 * s)]
        m = cv.mask(spline(bar, n=3)) | cv.mask(oval(x, y + 0.06 * s, 0.11 * s, 0.10 * s))
    else:
        hook = spline([(x - 0.30 * s, y - 0.62 * s), (x, y - 0.92 * s), (x + 0.30 * s, y - 0.66 * s), (x + 0.04 * s, y - 0.34 * s),
                       (x, y - 0.16 * s)], closed=False, n=6)
        m = cv.mask(art.ribbon(hook, 0.16 * s, 0.14 * s)) | cv.mask(oval(x, y + 0.06 * s, 0.10 * s, 0.09 * s))
    cv.paint(m.grown(cv.units(2.2)), LINE, alpha)
    cv.paint(m, (255, 255, 255), alpha)


def snow_puff(cv, x, y, r, alpha=1.0, seed=0):
    art.puff(cv, x, y, r, SNOW, SNOW_LINE, alpha=alpha, seed=seed, shade=SNOW_SHADE)


# ---------------------------------------------------------------- the whole picture
def render(pose, density=DENSITY):
    """One frame: Pebble in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    q = p["squash"]
    flip = -1.0 if p["flip"] else 1.0
    cv.push(move=(p["x"], p["y"]), about=p["pivot"], scale=(flip * p["sx"], 1.0))
    cv.push(rotate=p["lean"], about=p["pivot"], scale=(1 + q * 0.6, 1 - q))
    draw_flipper(cv, FAR_ROOT, p["far"], 1)
    (fx, fy), (bx, by) = p["near_foot"], p["far_foot"]
    if not p["seated"]:
        draw_foot(cv, bx, by, p["far_toe"], near=False)
    body_m = draw_body(cv, p)
    draw_tuft(cv, p)
    draw_face(cv, p)
    if p["scarf_on"]:
        draw_scarf(cv, p, body_m)
    if p["seated"]:
        draw_foot(cv, bx, by, p["far_toe"], near=False)
    draw_foot(cv, fx, fy, p["near_toe"], near=True)
    draw_flipper(cv, NEAR_ROOT, p["near"], -1)
    if p["held"] is not None:
        tx, ty = flipper_tip(NEAR_ROOT, p["near"], -1)
        p["held"](cv, tx, ty)
    cv.pop()
    cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


def draw_snow_buddy(cv, x, grow, face, alpha=1.0, size=1.0):
    """The little snow penguin Pebble builds: a heap of snow that grows into an egg like
    Pebble's own body, and then gets pebble eyes, a beak and a tuft of twigs."""
    if grow <= 0 or alpha <= 0 or size <= 0.02:
        return
    sy = lerp(0.16, 0.42, grow) * size
    sx = lerp(0.50, 0.42, grow) * size
    pts = [(x + px * sx, py * sy) for px, py in BODY_PTS]
    m = cv.mask(spline(pts, n=6))
    cv.paint(m.grown(cv.units(3.0)), SNOW_LINE, alpha)
    cv.paint(m, SNOW, alpha)
    cv.shade(m, SNOW_SHADE, depth=10, soft=2, alpha=alpha)
    cv.rim(m, (255, 255, 255), depth=2.5, alpha=0.9 * alpha)
    if face <= 0:
        return
    top = 224 * sy
    s = smooth(face, 0.0, 1.0) * size
    for ex in (x - 12 * size, x + 16 * size):
        cv.paint(cv.mask(oval(ex, -top * 0.64, 6.0 * s, 7.0 * s, n=20)), (64, 60, 84), alpha)
        cv.paint(cv.mask(oval(ex - 2 * s, -top * 0.64 - 2.5 * s, 2.0 * s, 1.6 * s, n=12)), (255, 255, 255), alpha)
    bk = [(x - 2 * size, -top * 0.50), (x + 13 * size, -top * 0.47), (x + 4 * size, -top * 0.40)]
    bk = [(x + (bx_ - x) * s, -top * 0.47 + (by_ + top * 0.47) * s) for bx_, by_ in bk]
    cv.fill(bk, BEAK, line=LINE, width=2.2)
    for k, (dx, ang) in enumerate(((-4, -24), (2, 4), (8, 30))):
        bx_, by_ = x + dx * size, -top + 3
        tip = (bx_ + 14 * s * math.sin(math.radians(ang)), by_ - 14 * s * math.cos(math.radians(ang)))
        cv.stroke([(bx_, by_), tip], (110, 78, 60), 3.0, alpha=alpha)


# ---------------------------------------------------------------- moving it about
SEAT = dict(seated=True, y=5.0, squash=0.03, lean=-3.0, near_foot=(4.0, -6.0), far_foot=(46.0, -8.0),
            near_toe=-20.0, far_toe=-16.0)
LIE = 76.0                                # degrees over, lying on its belly
LIE_PIVOT = (0.0, -100.0)                 # what it tips over about
STRETCH = -0.14                           # lying, it is longer and flatter


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def lying_y(lean, squash=0.0):
    """How far to move it down (or up) so that, leaned over `lean` degrees (and squashed), it
    rests on the floor."""
    px_, py_ = LIE_PIVOT
    pts = [(px_ + (x - px_) * (1 + squash * 0.6), py_ + (y - py_) * (1 - squash)) for x, y in spline(BODY_PTS, n=4)]
    return -max(turn(x, y, lean, LIE_PIVOT)[1] for x, y in pts) - 1.0


def to_world(p, x, y):
    """Where a point of the body (in its own units, standing) is in the scene for pose p."""
    q = {**BASE, **p}
    px_, py_ = q["pivot"]
    s = q["squash"]
    x1, y1 = px_ + (x - px_) * (1 + s * 0.6), py_ + (y - py_) * (1 - s)
    x2, y2 = turn(x1, y1, q["lean"], q["pivot"])
    k = (-1.0 if q["flip"] else 1.0) * q["sx"]
    return px_ + (x2 - px_) * k + q["x"], y2 + q["y"]


def beak_world(p):
    """Where the tip of the beak is in the scene for pose p."""
    q = {**BASE, **p}
    lay = face_layout(q)
    bx = lay["beak"][0]
    x, y = turn(bx + 3 * q["turn"] + 4, BEAK_Y + 4, q["face_rot"], (bx * 0.6, HEAD_Y))
    return to_world(q, x, y)


def holding_pebble(shine=0.0):
    return lambda cv, x, y, s=shine: draw_pebble(cv, x + 8, y - 4, 13.0, shine=s)


def idle(t):
    """Standing about. Blinks, looks round to one side, bounces twice for joy with its
    flippers out, and tilts its head, curious. (The app adds the breathing.)"""
    p = {}
    look = bump(t, 1.7, 0.35, 0.9, 0.35)
    p["turn"] = 0.3 - 0.6 * look
    p["lean"] = -3 * look
    env = bump(t, 3.2, 0.08, 0.9, 0.08)
    if env > 0:
        h = abs(math.sin(2 * math.pi * (t - 3.25)))          # two hops, half a second each
        p["y"] = -11 * h * env
        p["squash"] = (0.07 * (1 - h) ** 6 - 0.03 * h) * env
        p["near"] = p["far"] = REST_FLIP + 55 * h * env
        p["eyes"], p["beak"] = "happy", 0.45 * env
    tilt = bump(t, 5.2, 0.4, 1.3, 0.45)
    p["lean"] += 9 * tilt
    p["turn"] += 0.2 * tilt
    if tilt > 0.4:
        p["eyes"], p["look"] = "wide", (0.4, -0.4)
    e = blink(t, (1.2, 4.7, 7.2))
    if e:
        p["eyes"] = e
    return p


def walk(t, period=0.5):
    """A waddle: rocking from foot to foot, flippers out for balance."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(lean=7 * s, y=-3 * abs(s), turn=0.45, near=26 + 12 * s, far=26 - 12 * s,
                near_foot=(NEAR_FOOT[0] + 6 * c, NEAR_FOOT[1] - 9 * max(0.0, s)),
                far_foot=(FAR_FOOT[0] - 6 * c, FAR_FOOT[1] - 9 * max(0.0, -s)),
                near_toe=-14 * max(0.0, s), far_toe=-14 * max(0.0, -s))


def sitting(t):
    """Sat down with its feet out in front, holding its pebble: it looks at it, holds it up to
    admire it (it sparkles), polishes it, and kicks its feet. (The app adds the breathing.)"""
    up = bump(t, 1.4, 0.5, 1.3, 0.5)
    shine = bump(t, 1.8, 0.3, 0.9, 0.3)
    p = dict(SEAT, turn=0.15, look=(-0.3, 0.7 - 0.5 * up), near=lerp(-35, -66, up), held=holding_pebble(shine))
    if 2.0 < t < 3.0:
        p["eyes"], p["beak"] = "sparkle", 0.2
    polish = bump(t, 3.9, 0.15, 0.7, 0.15)
    if polish > 0:
        p["near"] += 8 * math.sin(2 * math.pi * 4 * t) * polish
        p["eyes"] = "happy"
    kick = bump(t, 4.9, 0.2, 0.7, 0.2)
    p["near_toe"] = SEAT["near_toe"] - 16 * max(0.0, math.sin(2 * math.pi * 2.5 * t)) * kick
    p["far_toe"] = SEAT["far_toe"] - 16 * max(0.0, -math.sin(2 * math.pi * 2.5 * t)) * kick
    e = blink(t, (0.8, 5.6))
    if e:
        p["eyes"] = e
    return p


def asleep(t):
    """Asleep sitting up, hugging its pebble, a sleepy bubble swelling and shrinking at its
    beak. The app adds the breathing and the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    return dict(SEAT, eyes="closed", lean=-6.0, turn=0.15, bubble=0.25 + 0.75 * breath, near=-32.0,
                held=holding_pebble(), tuft=-14.0, look=(0.0, 0.3))


def dance(t):
    """The clip shown during every built-in dance move: a hop on every beat, flippers flapping
    up, a happy face."""
    w = 2 * math.pi * t
    hop = math.sin(w) ** 2
    return dict(y=-13 * hop, squash=0.06 * (1 - hop) ** 6 - 0.03 * hop, lean=5 * math.sin(w), turn=0.3 + 0.1 * math.sin(w),
                eyes="happy", beak=0.35 + 0.25 * hop, near=30 + 85 * hop, far=30 + 85 * hop,
                near_foot=(NEAR_FOOT[0], NEAR_FOOT[1] - 4 * max(0.0, math.sin(w))),
                far_foot=(FAR_FOOT[0], FAR_FOOT[1] - 4 * max(0.0, -math.sin(w))))


SLIDE = 100.0                             # how far the belly slide goes


def slide_x(t):
    if t < 0.5:
        return 0.0
    if t < 0.95:
        return 40 * smooth(t, 0.5, 0.95)
    if t < 2.0:
        u = (t - 0.95) / 1.05
        return 40 + (SLIDE - 40) * (1 - (1 - u) ** 2)
    if t < 2.45:
        return SLIDE
    if t < 3.3:
        return SLIDE * (1 - smooth(t, 2.45, 3.3))
    return 0.0


def belly_slide(t):
    """Belly Slide, eight beats: a crouch and a wiggle to get ready, a hop and a flop onto its
    belly, a long slide with the snow spraying, a spin round, a slide back, and up again, ta-da!"""
    p = dict(x=slide_x(t))
    front, back = [], []
    if t < 0.5:                                           # getting ready
        u = t / 0.5
        p.update(squash=0.09 * math.sin(math.pi * u), lean=-5 * math.sin(2 * math.pi * u), eyes="sparkle",
                 near=lerp(REST_FLIP, 60, u), far=lerp(REST_FLIP, 60, u), turn=0.45)
        return p
    p["pivot"] = LIE_PIVOT
    if t < 0.95:                                          # the hop and the flop
        u = smooth(t, 0.5, 0.95)
        p.update(lean=LIE * u, squash=STRETCH * u, y=lerp(0.0, lying_y(LIE, STRETCH), u) - 34 * math.sin(math.pi * u), face_rot=-48 * u,
                 turn=lerp(0.45, 0.85, u), near=lerp(60, 22, u), far=lerp(60, 22, u), eyes="happy", beak=0.4 * u)
    elif t < 3.3:                                         # sliding there, turning round, sliding back
        speed = abs(slide_x(t + 0.02) - slide_x(t - 0.02)) / 0.04
        p.update(lean=LIE + 2 * math.sin(2 * math.pi * 3 * t), squash=STRETCH, y=lying_y(LIE, STRETCH), face_rot=-48, turn=0.85,
                 near=22 + 6 * math.sin(2 * math.pi * 4 * t), far=22, eyes="happy", beak=0.55,
                 near_toe=-25 * math.sin(2 * math.pi * 4 * t), far_toe=25 * math.sin(2 * math.pi * 4 * t))
        if 2.0 <= t < 2.45:
            p["sx"] = math.cos(math.pi * smooth(t, 2.0, 2.45))
            p["eyes"] = "sparkle"
        elif t >= 2.45:
            p["sx"] = -1.0
        going = -1.0 if t >= 2.2 else 1.0                 # which way it is moving
        if speed > 25:
            k = min(1.0, speed / 150)
            for i, h in enumerate((-24, -56, -88)):
                x0 = p["x"] - going * (140 + 18 * (i % 2))
                back.append(lambda cv, x0=x0, h=h, k=k, g=going: (cv.stroke([(x0, h), (x0 - g * 64 * k, h)], SNOW_LINE, 6.0, alpha=0.9 * k),
                                                                  cv.stroke([(x0, h), (x0 - g * 64 * k, h)], SNOW, 3.0, alpha=k)))
            for i in range(3):
                ph = (t * 5 + i / 3) % 1.0
                sx_ = p["x"] - going * (125 + 45 * ph)
                front.append(lambda cv, sx_=sx_, ph=ph, k=k, i=i: snow_puff(cv, sx_, -12 - 30 * ph, (11 + 14 * ph) * k,
                                                                             alpha=(1 - ph ** 2) * k, seed=i))
    else:                                                 # up again, turning back round, ta-da
        u = smooth(t, 3.3, 3.75)
        p.update(lean=LIE * (1 - u), squash=STRETCH * (1 - u), y=lerp(lying_y(LIE, STRETCH), 0.0, u) - 30 * math.sin(math.pi * u),
                 face_rot=-48 * (1 - u),
                 turn=lerp(0.85, 0.3, u), sx=-math.cos(math.pi * smooth(t, 3.4, 3.7)), eyes="happy", beak=0.5)
        ta = bump(t, 3.55, 0.15, 0.1, 0.2)
        p["near"] = p["far"] = lerp(22, REST_FLIP, u) + 120 * ta
        if ta > 0.05:
            front.append(lambda cv, a=ta: (art.sparkle(cv, -70, -250, 12 * a, (255, 240, 170), LINE, a),
                                           art.sparkle(cv, 80, -262, 9 * a, (255, 240, 170), LINE, a, rot=20)))
    p["front"], p["back"] = tuple(front), tuple(back)
    return p


def fish_body(t):
    p = dict(turn=0.3 + 0.35 * smooth(t, 0.3, 0.7) * (1 - smooth(t, 2.2, 2.6)))
    ready = smooth(t, 0.5, 1.0) * (1 - smooth(t, 1.38, 1.55))
    up = 1 - smooth(t, 1.3, 1.5)
    p["look"] = (0.5 * up, -0.7 * up)
    p["eyes"] = "wide" if t < 0.9 else ("sparkle" if t < 1.4 else ("happy" if t < 3.6 else "open"))
    p["beak"] = max(ready, 0.35 * bump(t, 1.38, 0.05, 0.6, 0.2))
    p["near"] = p["far"] = REST_FLIP + 55 * ready
    p["y"] = -14 * bump(t, 1.12, 0.22, 0.0, 0.26)
    p["lean"] = -6 * ready
    p["squash"] = 0.05 * bump(t, 0.95, 0.1, 0.0, 0.1) + 0.06 * bump(t, 2.22, 0.06, 0.0, 0.16)
    party = bump(t, 2.45, 0.15, 0.85, 0.3)
    if party > 0:
        p["lean"] += 6 * math.sin(2 * math.pi * 2 * (t - 2.45)) * party
        p["near"] = lerp(p["near"], -30 + 10 * math.sin(2 * math.pi * 3 * t), party)
        p["far"] = lerp(p["far"], 45, party)
        p["beak"] = max(p["beak"], 0.25 * party)
    return p


FISH_FROM = (250.0, -300.0)


def fish_snack(t):
    """Fish Snack, eight beats: a fish comes flying in; it spots it ("!"), opens wide, hops
    and catches it, gulps it down, and is very happy about it: hearts, a wiggle and a pat on
    the belly."""
    p = fish_body(t)
    front = []
    see = bump(t, 0.3, 0.12, 0.55, 0.2)
    if see > 0:
        front.append(lambda cv, a=see: exclaim(cv, 76, -262, 36 * (0.6 + 0.4 * a), a))
    if 0.45 <= t < 1.38:
        u = (t - 0.45) / 0.93
        cx, cy = beak_world(fish_body(1.38))
        x = lerp(FISH_FROM[0], cx + 23, u)
        y = lerp(FISH_FROM[1], cy + 3, u) - 110 * math.sin(math.pi * u)
        front.append(lambda cv, x=x, y=y, u=u: draw_fish(cv, x, y, 1.15, -720 * u, math.sin(20 * u)))
    elif 1.38 <= t < 2.3:
        bx, by = beak_world(p)
        g = smooth(t, 2.0, 2.3)                            # gulp
        front.append(lambda cv, bx=bx, by=by, g=g: draw_fish(cv, bx + 23 * (1 - g), by + 3, 1.15 * (1 - 0.8 * g),
                                                             12 * math.sin(2 * math.pi * 5 * t) * (1 - g),
                                                             math.sin(2 * math.pi * 6 * t)))
    for k, (hx, hy, start) in enumerate(((-40, -246, 2.45), (36, -266, 2.7), (86, -238, 2.95))):
        a = bump(t, start, 0.15, 0.45, 0.3)
        if a > 0:
            rise = 40 * ramp(t, start, start + 0.9)
            front.append(lambda cv, hx=hx, hy=hy, a=a, rise=rise, k=k: heart(cv, hx + 6 * math.sin(4 * rise / 40 + k), hy - rise,
                                                                           15 + 4 * (k % 2), a, rot=-10 + 10 * k))
    p["front"] = tuple(front)
    return p


BUDDY_X = 160.0                           # where the snow penguin is built


def snow_body(t):
    p = dict(turn=0.25, near=30.0, far=30.0)
    wonder = 1 - smooth(t, 1.3, 1.5)
    if t < 1.5:
        p.update(look=(0.1 * wonder, -0.9 * wonder), eyes="sparkle" if t > 0.6 else "open", beak=0.3 * smooth(t, 0.3, 0.6))
    for start in (1.6, 2.3):                              # hops to catch flakes
        h = bump(t, start, 0.2, 0.0, 0.25)
        if h > 0:
            p["y"] = -16 * h
            p["lean"] = -8 * h
            p["beak"] = 0.9 * (1 - smooth(t, start + 0.15, start + 0.22))
            p["look"] = (0.2, -0.8)
    if 1.95 < t < 2.3 or 2.65 < t < 3.0:
        p["eyes"] = "happy"
    if 3.0 <= t < 3.8:                                    # a big flake lands on the beak: cross-eyed
        p.update(eyes="wide", look=((0.8, 0.7), (-0.8, 0.7)), turn=0.3)
    if 3.8 <= t < 4.3:                                    # aah... CHOO
        wind = bump(t, 3.8, 0.15, 0.0, 0.05)
        choo = bump(t, 3.95, 0.05, 0.1, 0.2)
        p.update(lean=-6 * wind + 10 * choo, eyes="squint", beak=0.25 * wind + choo, squash=0.05 * choo)
    build = bump(t, 4.4, 0.3, 2.6, 0.4)                   # leaning over to build it
    if build > 0:
        p["lean"] = p.get("lean", 0.0) + 14 * build
        p["turn"] = lerp(p["turn"], 0.8, build)
        pat = 0.0
        for start in (4.7, 5.15, 5.6, 6.05):
            pat = max(pat, bump(t, start, 0.12, 0.0, 0.18))
        p["far"] = lerp(30, 95 - 22 * pat, build)
        p["look"] = (0.6 * build, 0.4 * build)
        if 6.3 < t < 7.2:
            p["eyes"] = "sparkle"
    hug = bump(t, 7.3, 0.35, 0.9, 0.4)
    if hug > 0:
        p["x"] = 12 * hug
        p["lean"] = 12 * hug
        p["turn"] = lerp(p["turn"], 0.7, hug)
        p["eyes"] = "happy"
        p["beak"] = 0.3 * hug
        p["far"] = lerp(p.get("far", 30.0), 80, hug)
    bye = bump(t, 8.7, 0.2, 0.7, 0.2)
    if bye > 0:
        p["near"] = lerp(30, 125 + 25 * math.sin(2 * math.pi * 3 * t), bye)
        p["turn"] = lerp(p["turn"], 0.6, bye)
        p["beak"] = max(p.get("beak", 0.0), 0.3 * bye)
        if 9.1 < t < 9.7:
            p["eyes"] = "happy"
    return p


def snow_day(t):
    """Snow Day, about ten seconds: snow starts to fall; it watches in wonder, hops to catch
    flakes in its beak, goes cross-eyed at one that lands on its beak and sneezes it off; pats
    together a little snow penguin like itself, gives it a cuddle, and waves goodbye as it
    melts into a glitter of snowflakes."""
    p = snow_body(t)
    front, back = [], []
    snow = smooth(t, 0.2, 1.2) * (1 - smooth(t, 8.4, 9.4))
    if snow > 0:
        for i in range(22):
            speed = 45 + 30 * rnd(i, 2)
            span = 330.0
            yy = (t * speed + rnd(i, 3) * span) % span
            fy = -340 + yy
            fx = -170 + 380 * rnd(i, 1) + 12 * math.sin(1.4 * t + 6 * rnd(i, 4))
            a = snow * smooth(yy, 0, 40) * (1 - smooth(yy, span - 40, span))
            item = (lambda cv, fx=fx, fy=fy, a=a, i=i: snowflake(cv, fx, fy, 4 + 3 * rnd(i, 5), a, rot=40 * t + 60 * rnd(i, 6)))
            (front if i % 3 == 0 else back).append(item)
    if 3.0 <= t < 4.6:                                    # the big flake on the beak, and the sneeze
        bx, by = beak_world(snow_body(3.3))
        land = smooth(t, 3.0, 3.3)
        if t < 3.95:
            fx, fy = bx + 2, lerp(by - 100, by - 13, land)
            front.append(lambda cv, fx=fx, fy=fy: snowflake(cv, fx, fy, 12.0, 1.0, rot=30 * t))
        else:
            u = smooth(t, 3.95, 4.6)
            bx2, by2 = beak_world(p)
            front.append(lambda cv, u=u, bx2=bx2, by2=by2: snow_puff(cv, bx2 + 24 + 50 * u, by2 - 4 - 12 * u, 14 + 18 * u, alpha=1 - u * u))
            front.append(lambda cv, u=u, bx=bx, by=by: snowflake(cv, bx + 30 + 130 * u, by - 20 - 100 * u, 12.0, 1 - u, rot=300 * u))
    grow = 0.0
    for k, start in enumerate((4.7, 5.15, 5.6, 6.05)):
        grow = max(grow, (k + smooth(t, start + 0.1, start + 0.3)) / 4 if t >= start + 0.1 else grow)
        hit = bump(t, start + 0.1, 0.05, 0.0, 0.35)
        if hit > 0:
            back.append(lambda cv, hit=hit, k=k: snow_puff(cv, BUDDY_X + 18 - 8 * k, -24 - 14 * k, 8 + 10 * (1 - hit), alpha=hit, seed=k))
    grow = clamp(grow)
    face = smooth(t, 6.5, 6.9)
    melt = smooth(t, 9.0, 9.3)
    if grow > 0 and melt < 1:
        back.append(lambda cv, g=grow, f=face, m=melt: draw_snow_buddy(cv, BUDDY_X, g, f, 1.0, size=1 - m))
    poof = bump(t, 8.95, 0.1, 0.15, 0.35)
    if poof > 0:
        front.append(lambda cv, a=poof: snow_puff(cv, BUDDY_X, -42, 26 + 10 * a, alpha=a, seed=5))
    if face > 0 and t < 7.2:
        a = bump(t, 6.5, 0.1, 0.3, 0.3)
        front.append(lambda cv, a=a: (art.sparkle(cv, BUDDY_X - 30, -110, 10 * a, (255, 255, 255), SNOW_LINE, a),
                                      art.sparkle(cv, BUDDY_X + 34, -96, 7 * a, (255, 255, 255), SNOW_LINE, a, rot=25)))
    hug = bump(t, 7.3, 0.35, 0.9, 0.4)
    for k, (hx, start) in enumerate(((60, 7.55), (110, 7.85), (82, 8.15))):
        a = bump(t, start, 0.15, 0.4, 0.3) * (hug > 0.2)
        if a > 0:
            rise = 36 * ramp(t, start, start + 0.85)
            front.append(lambda cv, hx=hx, a=a, rise=rise, k=k: heart(cv, hx, -246 - rise - 14 * k, 12 + 3 * (k == 1), a, rot=-12 + 12 * k))
    if 9.0 <= t < 9.9:                                    # the snow penguin goes up in glitter
        u = ramp(t, 9.0, 9.9)
        for i in range(9):
            gx = BUDDY_X - 30 + 60 * rnd(i, 7) + 10 * math.sin(6 * u + i)
            gy = -20 - 90 * rnd(i, 8) - 110 * u
            front.append(lambda cv, gx=gx, gy=gy, u=u, i=i: art.sparkle(cv, gx, gy, (5 + 4 * rnd(i, 9)) * (1 - u * 0.5),
                                                                       (255, 255, 255), SNOW_LINE, 1 - u, rot=90 * u))
    p["front"], p["back"] = tuple(front), tuple(back)
    return p


def carried(t):
    """Picked up: eyes squeezed shut, beak open ("eek!"), flippers flapping, feet paddling."""
    w = 2 * math.pi * t / 0.2
    return dict(eyes="squint", beak=0.7, near=70 + 45 * math.sin(w), far=70 - 45 * math.sin(w), lean=3 * math.sin(w / 2),
                near_foot=(NEAR_FOOT[0] + 4 * math.sin(w), NEAR_FOOT[1] - 4 - 5 * max(0.0, math.sin(w))),
                far_foot=(FAR_FOOT[0] - 4 * math.sin(w), FAR_FOOT[1] - 4 - 5 * max(0.0, -math.sin(w))),
                near_toe=-20 * math.sin(w), far_toe=20 * math.sin(w))


def falling(t):
    """Dropping through the air: flippers up and fluttering, eyes wide, beak open."""
    w = 2 * math.pi * t / 0.12
    return dict(eyes="wide", beak=0.8, near=150 + 8 * math.sin(w), far=150 - 8 * math.sin(w),
                near_foot=(NEAR_FOOT[0], NEAR_FOOT[1] + 2), far_foot=(FAR_FOOT[0], FAR_FOOT[1] + 2),
                near_toe=12, far_toe=12, tuft=8 * math.sin(w))


def prepare(poses, fps, loops):
    """Follow-through: the tuft bobs and the scarf's tails swing after its movements."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    vl = art.motion(poses, "lean", fps, loops)
    for p, a, b, c in zip(poses, vx, vy, vl):
        p["_vx"], p["_vy"], p["_vl"] = a, b, c
    springs = {
        "tuft": (lambda p, i: p.get("tuft", 0.0) - 0.05 * p["_vx"] * p.get("sx", 1.0) - 0.22 * p["_vl"], 3.2, 0.25),
        "tuft_len": (lambda p, i: 1.0 + clamp(0.0016 * p["_vy"], -0.25, 0.3), 3.0, 0.3),
        "scarf": (lambda p, i: clamp(p.get("scarf", 0.0) - 0.8 * p.get("lean", 0.0) + 0.05 * p["_vx"] * p.get("sx", 1.0)
                                     - 0.3 * p["_vl"], -80.0, 80.0), 2.0, 0.3),
    }
    return art.follow(poses, fps, loops, springs)


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Flipper Flap", dance, 1.0, 20, 1.0),
    "dance_belly_slide": ("Belly Slide", belly_slide, 4.0, 20, 0.75),
    "dance_fish_snack": ("Fish Snack", fish_snack, 4.0, 20, 0.7),
    "dance_snow_day": ("Snow Day", snow_day, 10.0, 12, 0.65),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
}

SHOWCASE = [
    # The picture in the README (docs/pebble.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.12, None),
    ("Flipper Flap (every dance move)", "dance", 0.25, (120, 170, 230)),
    ("Belly Slide", "dance_belly_slide", 1.3, (90, 190, 220)),
    ("Fish Snack", "dance_fish_snack", 1.7, (240, 150, 90)),
    ("Snow Day", "dance_snow_day", 8.0, (180, 200, 250)),
    ("Napping", "sleep", 2.0, None),
]


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "pebble.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    art.build_pack(PACK, "Pebble", CLIPS, render, VIEW, DENSITY, {}, 142, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
