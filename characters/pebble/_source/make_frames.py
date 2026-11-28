#!/usr/bin/env python3
"""Draws Pebble, the little penguin, and builds every animation in its pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/pebble.png, the picture in the README
    python3 make_frames.py --preview       # a quick look: Pebble standing, large and small (saved in the temp folder)

Pebble is a plump, egg-shaped penguin in slate blue-grey, with a tuft of three feathers, very
large glossy eyes in a white heart-shaped face, and a chunky brick-red knitted scarf fastened
at the front with a big button. It treasures a smooth stone (penguins give each other pebbles
as presents, hence the name).

Its look follows an AI-generated reference picture supplied by the project's author. That picture is not in
the repository and no pixel of it is used: every frame is drawn from shapes by this script,
with the drawing tools in tools/chibi_art.py (and a few helpers of its own, below, for the
feathers and the knitting).

Each clip is a function of time that returns a pose; render() draws a pose. The tuft, the
tails of the scarf and the flippers follow its movements on springs.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bump, clamp, lerp, mix, oval, ramp, rnd, smooth, spline, turn  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (24, 26, 50)                       # the outline: nearly black, a touch of navy
BODY, BODY_SHADE, BODY_DEEP = (92, 110, 146), (62, 74, 110), (46, 54, 88)
BODY_LIGHT, BODY_RIM, GLOSS = (124, 146, 178), (172, 194, 212), (228, 244, 244)
FEATHER, FEATHER_LIGHT = (52, 62, 98), (150, 172, 198)
BELLY, BELLY_SHADE, BELLY_DEEP = (247, 250, 253), (196, 204, 228), (160, 168, 204)
BLUSH = (255, 158, 158)
BEAK, BEAK_SHADE, BEAK_LIGHT = (248, 156, 62), (208, 104, 46), (255, 226, 150)
MOUTH, TONGUE = (150, 50, 62), (240, 124, 134)
FEET, FEET_SHADE, FEET_LIGHT, CLAW = (240, 152, 80), (196, 100, 54), (255, 198, 128), (255, 236, 204)
EYE, IRIS, IRIS_LIGHT = (18, 20, 42), (104, 122, 164), (168, 190, 226)
SCARF, SCARF_SHADE, SCARF_DEEP, SCARF_LIGHT = (206, 80, 70), (158, 48, 50), (112, 32, 40), (236, 126, 104)
BUTTON, BUTTON_SHADE, BUTTON_LIGHT = (190, 84, 68), (140, 48, 46), (240, 150, 122)
PEBBLE, PEBBLE_SHADE, PEBBLE_LIGHT, PEBBLE_BAND = (176, 170, 172), (122, 114, 132), (232, 228, 226), (250, 248, 244)
FISH, FISH_SHADE, FISH_LIGHT, FISH_FIN = (150, 196, 226), (92, 136, 186), (232, 246, 252), (238, 132, 96)
SNOW, SNOW_SHADE, SNOW_LINE = (250, 252, 255), (204, 216, 242), (112, 128, 178)
HEART, HEART_SHADE = (255, 112, 142), (214, 66, 104)
BUBBLE = (196, 226, 255)
TWIG = (104, 74, 60)

# ---------------------------------------------------------------- the figure (units; the floor at y = 0)
# One plump body, head and all: an egg, widest low down. x = 0 is its middle.
BODY_PTS = [(0, -223), (36, -217), (59, -201), (73, -177), (80, -147), (83, -112), (84, -76), (79, -47),
            (63, -28), (34, -18), (0, -16), (-34, -18), (-63, -28), (-79, -47), (-84, -76), (-83, -112),
            (-80, -147), (-73, -177), (-59, -201), (-36, -217)]
HEAD_Y = -157.0                           # the height of the eyes
BEAK_Y = HEAD_Y + 16
FACE_R = 82.0                             # the head, as a ball, for turning the face
EYE_RX, EYE_RY = 18.5, 20.0
NEAR_ROOT, FAR_ROOT = (-78.0, -104.0), (78.0, -104.0)   # where the flippers join the body
FLIPPER_LEN = 62.0
REST_FLIP = 13.0                          # degrees out from the body, hanging
NEAR_FOOT, FAR_FOOT = (-27.0, -22.5), (34.0, -22.5)     # the heels (they are under the body)
SCARF_W = 93.0                            # the scarf reaches this far each side: further than the body

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0, flip=False,
    pivot=(0.0, 0.0),                     # what the body leans and squashes about
    turn=0.3,                             # which way the face looks: -1 left, 0 at us, 1 right
    face_rot=0.0,                         # the face turned within the body (lying down, say)
    eyes="open", look=(0.0, 0.0),         # look moves the eyes a little (x, y), -1 to 1
    beak=0.0,                             # how far the beak is open, 0 to 1
    near=REST_FLIP, far=REST_FLIP,        # flippers: degrees out from hanging down (180 is straight up)
    wing=0.0,                             # added to both flippers: their lag behind a hop (a spring)
    near_foot=NEAR_FOOT, far_foot=FAR_FOOT,
    near_toe=0.0, far_toe=0.0,            # feet turned (degrees; negative lifts the toes, out to the side)
    feet_follow=False,                    # the feet lean with the body (lying down); otherwise they stay flat
    seated=False,
    tuft=0.0, tuft_len=1.0, scarf=0.0,    # the tuft's swing and stretch, the scarf's swing (springs)
    sx=1.0,                               # the whole of it squeezed across (-1: turned round)
    scarf_on=True,
    far_front=False,                      # the far flipper comes round in front of the body
    held=None,                            # draw(cv, x, y): something in a flipper (the far one, if it is in front)
    bubble=0.0,                           # a sleepy bubble at the beak, 0 to 1
    front=(), back=(),                    # things in front of and behind it
)

VIEW = (-340.0, -460.0, 680.0, 480.0)     # left, top, width, height of the scene, in units
DENSITY = 1.0                             # saved pixels per unit


# ---------------------------------------------------------------- drawing helpers of its own
def many(cv, shapes):
    """The mask of many small shapes at once (each a list of points). Feathers and stitches
    are painted this way, all in one go, which is far quicker than one by one."""
    polys = [cv.px(s) for s in shapes if len(s) >= 3]
    if not polys:
        return art.Mask(np.zeros((0, 0), np.uint8), 0, 0)
    xs = [x for poly in polys for x, _ in poly]
    ys = [y for poly in polys for _, y in poly]
    x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
    x1, y1 = min(cv.W, int(max(xs)) + 2), min(cv.H, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0:
        return art.Mask(np.zeros((0, 0), np.uint8), x0, y0)
    img = Image.new("L", (x1 - x0, y1 - y0), 0)
    d = ImageDraw.Draw(img)
    for poly in polys:
        d.polygon([(x - x0, y - y0) for x, y in poly], fill=255)
    return art.Mask(np.array(img), x0, y0)


def quill(a, b, width=2.6, bend=0.16):
    """A feather stroke from a to b: a little curved, and drawn out to a point at b."""
    (ax, ay), (bx, by) = a, b
    mx, my = (ax + bx) / 2 - (by - ay) * bend, (ay + by) / 2 + (bx - ax) * bend
    return art.ribbon(spline([a, (mx, my), b], closed=False, n=4), width, width * 0.5, taper=0.2, taper_end=0.6)


def dash(a, b, width=1.5):
    """A stitch: a short straight line from a to b, as a shape."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / d * width / 2, (bx - ax) / d * width / 2
    return [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]


def leaf(path, width):
    """A feather of the tuft along a path: narrow where it grows from, plump, then a point."""
    return art.ribbon(path, width, width * 0.85, taper=0.22, taper_end=0.7)


def along(path):
    """For a path, a function giving the point `s` units along it and `d` units to its side,
    and the path's length. (Past the end it carries straight on.)"""
    pts = np.array(path, float)
    seg = np.maximum(np.linalg.norm(np.diff(pts, axis=0), axis=1), 1e-9)
    cum = np.concatenate([[0.0], np.cumsum(seg)])

    def at(s, d=0.0):
        i = min(max(int(np.searchsorted(cum, s, side="right")) - 1, 0), len(seg) - 1)
        u = (s - cum[i]) / seg[i]
        tx, ty = (pts[i + 1] - pts[i]) / seg[i]
        x, y = pts[i] + (pts[i + 1] - pts[i]) * u
        return (float(x - ty * d), float(y + tx * d))
    return at, float(cum[-1])


def outlined(cv, m, color, width=2.6, alpha=1.0):
    """Paints a mask in its colour with the outline round it."""
    cv.paint(m.grown(cv.units(width)), LINE, alpha)
    cv.paint(m, color, alpha)


# ---------------------------------------------------------------- parts
def face_layout(p):
    """Where the eyes and the beak are for the way the face is turned: (x, how wide) each."""
    th = 0.55 * p["turn"]
    out = {}
    for name, off in (("near", -0.45), ("far", 0.45)):
        phi = th + off
        out[name] = (FACE_R * math.sin(phi), clamp(0.45 + 0.6 * math.cos(phi), 0.35, 1.0))
    out["beak"] = (FACE_R * 1.02 * math.sin(th), max(0.55, math.cos(th)))
    return out


def body_mask(cv):
    return cv.mask(spline(BODY_PTS, n=8))


# The darker strokes that make the slate coat look feathered, and a few light ones where the
# light falls: (from, to), in the body's own units. Those over the white front are hidden by it.
FEATHERS = [((-71, -84), (-70, -66)), ((-64, -70), (-62, -53)), ((-74, -60), (-70, -43)), ((-66, -45), (-60, -31)),
            ((-55, -38), (-46, -29)), ((-72, -124), (-74, -110)), ((-50, -200), (-59, -187)), ((-61, -184), (-68, -169)),
            ((-39, -208), (-48, -199)), ((-70, -164), (-74, -149)), ((-30, -27), (-18, -22)), ((-8, -24), (6, -21)),
            ((74, -62), (71, -46)), ((70, -42), (62, -32)), ((50, -29), (38, -23))]
FEATHERS_LIGHT = [((52, -199), (61, -186)), ((63, -181), (69, -166)), ((71, -160), (75, -144)), ((20, -214), (32, -208))]


def draw_body(cv, p):
    """The egg, its feathers, and the white front. Returns the masks of the body and the white."""
    pts = spline(BODY_PTS, n=8)
    m = cv.fill(pts, BODY, line=LINE, width=4.6)
    cv.gradient(m, BODY_LIGHT, BODY, (34, -224), (-6, -120), alpha=0.85)
    cv.shade(m, BODY_SHADE, depth=17, soft=2.5)
    cv.shade(m, BODY_DEEP, depth=6, soft=1.5, alpha=0.55)
    cv.rim(m, BODY_RIM, depth=3.6, alpha=0.8, inset=1.6)
    # Shine on the top of the head (the white front, painted later, goes over it).
    cv.soft(m, oval(39, -197, 17, 7.5, -34), GLOSS, blur=3, alpha=0.5)
    cv.within(m, oval(40, -198, 12.5, 4.8, -34), GLOSS, alpha=0.95)
    cv.within(m, oval(56, -182, 3.2, 2.4, -40), GLOSS, alpha=0.9)
    lay = face_layout(p)
    nx, nw = lay["near"]
    fx, fw = lay["far"]
    bx, _ = lay["beak"]
    mid = (nx + fx) / 2
    cv.push(rotate=p["face_rot"], about=(bx * 0.6, HEAD_Y))
    # Feathers: the fixed ones, and a little fan on the forehead that comes down to a point
    # between the eyes.
    fan = [((mid + d, HEAD_Y - 33 + abs(d) * 0.35), (mid + d * 0.42, HEAD_Y - 15 + abs(d) * 0.2)) for d in (-13, -6.5, 0, 6.5, 13)]
    cv.pop()
    cv.paint(many(cv, [quill(a, b) for a, b in FEATHERS]) & m, FEATHER, 0.62)
    cv.paint(many(cv, [quill(a, b, 2.2) for a, b in FEATHERS_LIGHT]) & m, FEATHER_LIGHT, 0.6)
    cv.push(rotate=p["face_rot"], about=(bx * 0.6, HEAD_Y))
    cv.paint(many(cv, [quill(a, b, 2.2, 0.0) for a, b in fan]) & m, FEATHER, 0.5)
    # The white front: a face shaped like a heart (a round lobe about each eye, with the slate
    # coming down to a point between them), running down into a big white belly.
    left, right = nx - 33 * nw - 1, fx + 33 * fw + 1
    face = cv.mask(oval(nx - 1, HEAD_Y + 1, 33 * nw, 35, n=44)) | cv.mask(oval(fx + 1, HEAD_Y + 1, 33 * fw, 35, n=44))
    face = face | cv.mask(oval((left + right) / 2, HEAD_Y + 28, (right - left) / 2, 20.5, n=44))
    cv.pop()
    belly = oval(bx * 0.75, -83, 65, 60, n=52)
    face = (face | cv.mask(belly)) & m
    cv.paint(face, BELLY)
    cv.shade(face, BELLY_SHADE, depth=11, soft=3.5)
    cv.shade(face, BELLY_SHADE, depth=5, soft=3, alpha=0.55, away=(-cv.light[0], cv.light[1]))
    cv.soft(face, oval(bx * 0.75 - 6, -26, 56, 18), BELLY_DEEP, blur=9, alpha=0.4)
    # Fluff where the slate meets the white, low on the shadow side.
    ex = bx * 0.75
    fluff = [((ex - 66 + 2.2 * k, -74 + 13 * k), (ex - 55 + 2.6 * k, -66 + 13.5 * k)) for k in range(4)]
    cv.paint(many(cv, [quill(a, b, 2.4, -0.1) for a, b in fluff]) & m, BODY_SHADE, 0.8)
    return m, face


def draw_tuft(cv, p):
    """Three feathers on top of the head, swinging on a spring: a small one to each side and
    a tall one between them."""
    lay = face_layout(p)
    bx = 2 + lay["beak"][0] * 0.2
    for dx, length, ang, curl, w in ((-8, 27, -64, 40, 12.5), (9, 25, 50, -24, 12.0), (0, 37, -16, 26, 15.5)):
        length *= p["tuft_len"]
        a = ang + p["tuft"] * (1.25 if dx == 0 else 1.0)
        base = (bx + dx, -215)
        mid = (base[0] + length * 0.55 * math.sin(math.radians(a)), base[1] - length * 0.55 * math.cos(math.radians(a)))
        a2 = a + curl + p["tuft"] * 0.5
        tip = (mid[0] + length * 0.5 * math.sin(math.radians(a2)), mid[1] - length * 0.5 * math.cos(math.radians(a2)))
        path = spline([base, mid, tip], closed=False, n=7)
        m = cv.mask(leaf(path, w))
        outlined(cv, m, mix(BODY, BODY_LIGHT, 0.35), 2.8)
        cv.shade(m, BODY_SHADE, depth=w * 0.34)
        at, total = along(path)
        cv.brush([at(total * u, -w * 0.12) for u in (0.2, 0.4, 0.6, 0.8)], BODY_RIM, 2.0, 0.6, taper=0.3, taper_end=0.5, alpha=0.75)


def peng_eye(cv, x, y, rx, ry, kind, look, near):
    """A very large glossy eye: dark, with a blue-grey iris showing below, a big shine and a
    small one, a couple of sparkles, and lashes at its outer corner."""
    side = -1.0 if near else 1.0          # which way the outer corner is
    if kind in ("closed", "happy"):       # a curve: down for sleep, up for a smile
        up = -1.0 if kind == "happy" else 1.0
        y0 = y + ry * (0.34 if kind == "happy" else 0.02)
        pts = [(x - rx + 2 * rx * i / 12, y0 + up * ry * 0.50 * math.sin(math.pi * i / 12)) for i in range(13)]
        cv.brush(pts, EYE, rx * 0.40, rx * 0.40, taper=0.2)
        if kind == "closed":              # lashes on the lid
            for k, dx in enumerate((1.0, 0.72)):
                bx_, by_ = x + side * rx * dx, y0 + ry * (0.04 + 0.26 * k)
                cv.brush([(bx_, by_), (bx_ + side * rx * 0.34, by_ + ry * 0.22)], EYE, rx * 0.2, 0.3, taper=0.0, taper_end=0.0)
        return
    if kind == "squint":                  # > <
        pts = [(x + side * rx * 0.78, y - ry * 0.56), (x - side * rx * 0.62, y), (x + side * rx * 0.78, y + ry * 0.56)]
        cv.brush(pts, EYE, rx * 0.40, rx * 0.34, taper=0.1)
        return
    grow = 1.1 if kind in ("wide", "sparkle") else 1.0
    rx, ry = rx * grow, ry * grow
    lx, ly = look
    x, y = x + lx * rx * 0.24, y + ly * ry * 0.13
    m = cv.mask(oval(x, y, rx, ry, n=48))
    # Lashes: three flicks at the outer corner, behind the eye (not when the lid is lowered).
    for deg, reach in ((200, 0.19), (217, 0.22), (235, 0.18)) if kind != "half" else ():
        a = math.radians(deg)
        c, s = -side * math.cos(a), math.sin(a)
        root = (x + rx * 0.9 * c, y + ry * 0.9 * s)
        tip = (x + rx * (1.0 + reach) * c, y + ry * (1.0 + reach) * s - ry * 0.10)
        cv.brush([root, tip], EYE, rx * 0.22, 0.3, taper=0.0, taper_end=0.0)
    cv.paint(m, EYE)
    # The iris: dark at the top (under the lid), blue-grey below, round a big pupil.
    px_, py_ = x + lx * rx * 0.10, y + ry * 0.07 + ly * ry * 0.08
    iris = cv.mask(oval(px_, py_, rx * 0.86, ry * 0.86, n=44)) & m
    cv.gradient(iris, mix(EYE, IRIS, 0.25), IRIS, (px_, py_ - ry * 0.5), (px_, py_ + ry * 0.8))
    cv.paint(cv.mask(oval(px_, py_ + ry * 0.50, rx * 0.66, ry * 0.32)) & iris, IRIS_LIGHT, 0.75)
    cv.paint(cv.mask(oval(px_, py_ - ry * 0.10, rx * 0.63, ry * 0.65, n=36)) & iris, EYE)
    cv.paint(cv.mask(oval(px_, py_ - ry * 0.62, rx * 0.95, ry * 0.42)) & iris, EYE, 0.55)
    gx, gy = px_ + lx * rx * 0.06, py_ + ly * ry * 0.05
    if kind == "sparkle":
        art.sparkle(cv, gx - rx * 0.26, gy - ry * 0.34, rx * 0.72, (255, 255, 255))
        art.sparkle(cv, gx + rx * 0.40, gy + ry * 0.36, rx * 0.34, (255, 255, 255))
    else:
        cv.paint(cv.mask(oval(gx - rx * 0.33, gy - ry * 0.42, rx * 0.38, ry * 0.31, -28, n=28)) & m, (255, 255, 255))
        cv.paint(cv.mask(oval(gx + rx * 0.42, gy - ry * 0.02, rx * 0.15, ry * 0.14, n=20)) & m, (255, 255, 255), 0.95)
    for dx, dy, r in ((0.26, 0.52, 0.085), (0.50, 0.34, 0.06)):
        cv.paint(cv.mask(oval(gx + rx * dx, gy + ry * dy, rx * r, rx * r, n=12)) & m, (255, 255, 255), 0.9)
    if kind == "half":                    # sleepy or knowing: the lid comes down
        lid = [(x - rx * 1.3, y - ry * 1.4), (x + rx * 1.3, y - ry * 1.4), (x + rx * 1.3, y - ry * 0.12), (x - rx * 1.3, y - ry * 0.12)]
        cv.paint(cv.mask(lid) & m.grown(cv.units(1.0)), BELLY)
        cv.brush(spline([(x - rx * 1.04, y - ry * 0.02), (x, y - ry * 0.18), (x + rx * 1.04, y - ry * 0.02)], closed=False, n=5),
                 EYE, rx * 0.30, rx * 0.30, taper=0.2)


def draw_eyes(cv, p, face_m):
    lay = face_layout(p)
    bx, _ = lay["beak"]
    cv.push(rotate=p["face_rot"], about=(bx * 0.6, HEAD_Y))
    eyes = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    looks = p["look"] if isinstance(p["look"][0], tuple) else (p["look"], p["look"])
    for (name, near), kind, look in zip((("near", True), ("far", False)), eyes, looks):
        ex, ew = lay[name]
        side = -1 if near else 1
        cv.soft(face_m, oval(ex + side * 9 * ew, HEAD_Y + 25, 10.5 * ew, 5.5, n=24), BLUSH, blur=3.2, alpha=0.62)
        peng_eye(cv, ex, HEAD_Y, EYE_RX * ew, EYE_RY, kind, look, near)
    cv.pop()


def draw_beak(cv, p):
    """A small orange beak, wide and short, pointing at us and a little to the side the face
    is turned. Open, the lower half drops and shows a pink mouth. Then the sleepy bubble."""
    lay = face_layout(p)
    bx, s = lay["beak"]
    open_ = p["beak"]
    cv.push(rotate=p["face_rot"], about=(bx * 0.6, HEAD_Y))
    x, y = bx + 3 * p["turn"], BEAK_Y

    def P(dx, dy):
        return (x + dx * s, y + dy)
    drop = 14 * open_
    lower = spline([P(-13.5, -0.5), P(-6, 3.2 + drop * 0.5), P(2.5, 9.5 + drop), P(10, 3.4 + drop * 0.5), P(15, -0.5)], n=6)
    lm = cv.fill(lower, BEAK_SHADE, line=LINE, width=3.0)
    cv.shade(lm, mix(BEAK_SHADE, LINE, 0.3), depth=2.6)
    if open_ > 0.04:
        im = cv.fill(spline([P(-10.5, 0), P(-5, 1.6 + drop * 0.45), P(2.5, 6 + drop * 0.86), P(8.5, 1.8 + drop * 0.45), P(12.5, 0)], n=6), MOUTH)
        cv.within(im, oval(x + 2.5 * s, y + 5.5 + drop * 0.86, 6.5 * s, 2.6 + 3.4 * open_), TONGUE)
    upper = spline([P(-15.5, -0.5), P(-8, -7.6), P(2.5, -10), P(11.5, -6.6), P(17, -0.8), P(9.5, 2.0 - 0.4 * drop),
                    P(2, 3.4 - 0.6 * drop), P(-7, 2.2 - 0.4 * drop)], n=6)
    m = cv.fill(upper, BEAK, line=LINE, width=3.0)
    cv.shade(m, BEAK_SHADE, depth=3.0, alpha=0.8)
    cv.within(m, oval(x + 4.5 * s, y - 5.6, 6.2 * s, 2.3, 10), BEAK_LIGHT, alpha=0.95)
    if p["bubble"] > 0:
        r = 3 + 15 * p["bubble"]
        cx, cy = bx + 13 + r * 0.8, BEAK_Y + 5 + r * 0.2
        bm = cv.mask(oval(cx, cy, r, r * 0.95))
        cv.paint(bm, BUBBLE, 0.55)
        cv.shade(bm, mix(BUBBLE, IRIS, 0.5), depth=r * 0.22, alpha=0.5)
        cv.stroke(oval(cx, cy, r, r * 0.95), mix(BUBBLE, LINE, 0.6), 2.2, closed=True)
        cv.paint(cv.mask(oval(cx - r * 0.36, cy - r * 0.38, r * 0.27, r * 0.17, -32)) & bm, (255, 255, 255), 0.95)
        cv.paint(cv.mask(oval(cx + r * 0.36, cy + r * 0.40, r * 0.10, r * 0.08)) & bm, (255, 255, 255), 0.8)
    cv.pop()


FLIPPER = [(-10, -2), (-17, 13), (-20, 32), (-16, 50), (-6, 62), (5, 61), (12, 49), (14, 30), (12, 12), (9, -2)]


def flipper_pts(root, angle, side):
    """The outline of a flipper hanging from `root`, turned `angle` degrees out from the body
    (side -1: the near one, on the left; +1: the far one)."""
    rx, ry = root
    a = angle * (-side)
    shape = FLIPPER if side < 0 else [(-x, y) for x, y in FLIPPER]
    return [turn(rx + x, ry + y, a, root) for x, y in shape]


def flipper_tip(root, angle, side, along_=0.92):
    return turn(root[0], root[1] + FLIPPER_LEN * along_, angle * (-side), root)


def draw_flipper(cv, root, angle, side, behind=False):
    """A stubby flipper, with a few feather strokes down it (darker if it is behind the body)."""
    pts = spline(flipper_pts(root, angle, side), n=5)
    m = cv.fill(pts, mix(BODY, BODY_SHADE, 0.3) if behind else BODY, line=LINE, width=4.0)
    cv.shade(m, BODY_SHADE, depth=8, soft=1.2)
    cv.rim(m, BODY_RIM, depth=2.8, alpha=0.75, inset=1.4)
    rx, ry = root
    strokes = [((-side * dx0 + rx, ry + y0), (-side * dx1 + rx, ry + y1)) for dx0, y0, dx1, y1 in
               ((-6, 22, -8, 36), (2, 30, 1, 45), (-9, 40, -8, 52))]
    strokes = [(turn(*a, angle * (-side), root), turn(*b, angle * (-side), root)) for a, b in strokes]
    cv.paint(many(cv, [quill(a, b, 2.4, 0.08) for a, b in strokes]) & m, FEATHER, 0.6)
    return m


def draw_foot(cv, cx, cy, toe=0.0, near=True, flat=0.62):
    """An orange foot seen from the front, its heel at (cx, cy): three plump toes fanned out,
    each with a little pale claw. `toe` swings it out to the side about the heel (negative
    lifts the toes); `flat` is how much we look down on it (seated, we see more of the sole)."""
    side = -1.0 if near else 1.0
    aim = side * (24.0 - toe)             # degrees from straight down, out to its own side
    cv.push(about=(cx, cy), scale=(1.0, flat))

    def at(deg, r, across=0.0):
        a = math.radians(deg)
        return (cx + r * math.sin(a) + across * math.cos(a), cy + r * math.cos(a) - across * math.sin(a))
    toes, claws, creases = [], [], []
    for k, length in ((-1, 22.5), (0, 26.5), (1, 22.5)):
        deg = aim + 33 * k
        toes.append(art.ribbon([at(deg, 2), at(deg, length * 0.6), at(deg, length)], 12.5, 13.5))
        toes.append(oval(*at(deg, length), 6.75, 6.75, n=20))
        claws.append([at(deg, length + 2.5, -3.1), at(deg, length + 7.0, -2.5), at(deg, length + 11.8), at(deg, length + 7.0, 2.5),
                      at(deg, length + 2.5, 3.1)])
    for k in (-0.5, 0.5):                 # the creases between the toes
        creases.append(dash(at(aim + 33 * k, 12.5), at(aim + 33 * k, 21.0), 2.2))
    toes.append(oval(*at(aim, 7), 11.5, 10.5, n=24))
    m, cm, lm = many(cv, toes), many(cv, claws), many(cv, creases)
    cv.pop()
    outlined(cv, m, FEET if near else mix(FEET, FEET_SHADE, 0.22), 3.0)
    cv.shade(m, FEET_SHADE, depth=3.6, soft=0.8)
    cv.rim(m, FEET_LIGHT, depth=2.2, alpha=0.85, inset=1.0)
    cv.paint(lm & m, mix(FEET_SHADE, LINE, 0.45), 0.9)
    outlined(cv, cm, CLAW, 1.7)


# ---------------------------------------------------------------- the scarf
def band_y(x, v):
    """The height of the scarf at x: v = 0 along its top edge, 1 along its bottom. It dips at
    the front, as a ring round a ball does seen from a little above."""
    k = 1 - (x / SCARF_W) ** 2
    return lerp(-140 + 18 * k, -105 + 13 * k, v)


def band_pt(a, v):
    """A point of the scarf: `a` is the angle round the body (0 at the front)."""
    x = SCARF_W * math.sin(a)
    return (x, band_y(x, v))


def button_place(p):
    """Where the scarf's button is, and how wide it looks, for the way Pebble is turned."""
    a = clamp(-0.84 + 0.55 * p["turn"], -1.2, 1.2)
    x = SCARF_W * 0.94 * math.sin(a)
    return x, band_y(x, 0.57), clamp(0.36 + 0.9 * math.cos(a), 0.6, 1.0), a


def knit(cv, m, at, columns, start, stop, step, half, width=1.5, alpha=0.55):
    """Knitting on the mask `m`: columns of little V stitches. `at(s, d)` gives the point `s`
    along the cloth and `d` across it; `columns` are the d of each column's middle, `half` how
    far a V reaches each side of it."""
    dark, light = [], []
    n = int((stop - start) / step)
    for d in columns:
        for i in range(n + 1):
            s = start + i * step
            for sgn in (-1, 1):
                dark.append(dash(at(s, d + sgn * half), at(s + step * 0.62, d), width))
                light.append(dash(at(s + step * 0.3, d + sgn * half), at(s + step * 0.92, d), width * 0.8))
    cv.paint(many(cv, light) & m, SCARF_LIGHT, alpha * 0.55)
    cv.paint(many(cv, dark) & m, SCARF_SHADE, alpha)


def draw_tail(cv, start, length, swing, front, shadow_on):
    """One hanging end of the scarf: knitted, with a row of tassels."""
    width = 20.0
    mid = turn(start[0], start[1] + length * 0.5, swing * 0.62, start)
    end = turn(start[0], start[1] + length, swing, start)
    path = spline([start, mid, end], closed=False, n=8)
    at, total = along(path)
    shape = art.ribbon(path, width, width * 0.96)
    if shadow_on is not None:               # its shadow on the belly
        cv.paint(cv.mask(shape).moved(-cv.units(3.0), cv.units(2.5)) & shadow_on, BELLY_DEEP, 0.5)
    # Tassels, hanging from under the hem and swinging a little later than the tail.
    strands = []
    for k, d in enumerate((-7.2, -2.4, 2.4, 7.2)):
        a0 = at(total - 2, d)
        a1 = at(total + 10.5 + 1.5 * (k % 2), d * 1.28 - swing * 0.05)
        strands.append((a0, a1))
    cv.paint(many(cv, [dash(a, b, 7.4) for a, b in strands] + [oval(b[0], b[1], 3.7, 3.7, n=12) for _, b in strands]), LINE)
    cv.paint(many(cv, [dash(a, b, 3.4) for a, b in strands] + [oval(b[0], b[1], 1.7, 1.7, n=10) for _, b in strands]),
             SCARF if front else SCARF_SHADE)
    m = cv.fill(shape, SCARF if front else mix(SCARF, SCARF_SHADE, 0.45), line=LINE, width=3.6)
    knit(cv, m, at, (-5.0, 5.0), 3.0, total - 9.0, 6.4, 3.6)
    cv.paint(many(cv, [dash(at(2, 0), at(total - 6, 0), 1.3), dash(at(total - 5.2, -width), at(total - 5.2, width), 1.6)]) & m,
             SCARF_DEEP, 0.55)
    cv.shade(m, SCARF_SHADE, depth=5.5, alpha=0.6)
    cv.rim(m, SCARF_LIGHT, depth=2.0, alpha=0.7)


def draw_scarf_tails(cv, p, face_m):
    bx, by, _, _ = button_place(p)
    draw_tail(cv, (bx + 11, by + 3), 53.0, p["scarf"] * 0.85 - 7, False, face_m)
    draw_tail(cv, (bx - 3, by + 4), 67.0, p["scarf"] + 3, True, face_m)


def draw_scarf_band(cv, p, body_m):
    """The scarf round the neck: a chunky knitted band, ribbed along both edges, and the big
    button with its stitched cross that fastens it."""
    lim = 1.42
    top = [band_pt(lerp(-lim, lim, i / 16), 0.0) for i in range(17)]
    bottom = [band_pt(lerp(lim, -lim, i / 16), 1.0) for i in range(17)]
    band = spline(top + bottom, n=4)
    cv.paint(cv.mask(band).moved(-cv.units(2.0), cv.units(5.5)) & body_m, BODY_DEEP, 0.42)   # its shadow on the body
    m = cv.fill(band, SCARF, line=LINE, width=4.2)
    cv.gradient(m, SCARF_LIGHT, SCARF, (20, -142), (0, -112), alpha=0.45)
    # The stitches slide round with the body as it turns.
    slide = (0.55 * p["turn"]) % 0.074

    def at(s, v):
        return band_pt(s, v)
    knit(cv, m, at, (0.335, 0.665), -1.36 + slide, 1.36, 0.074, 0.13, width=1.5)
    ribs = [dash(band_pt(-1.36 + slide + 0.045 * i, v0), band_pt(-1.36 + slide + 0.045 * i, v1), 1.3)
            for i in range(61) for v0, v1 in ((0.02, 0.15), (0.85, 0.98))]
    cv.paint(many(cv, ribs) & m, SCARF_SHADE, 0.6)
    for v, a in ((0.17, 0.7), (0.5, 0.45), (0.83, 0.7)):
        cv.paint(cv.line_mask([band_pt(lerp(-1.5, 1.5, i / 24), v) for i in range(25)], 1.5) & m, SCARF_DEEP, a)
    cv.shade(m, SCARF_SHADE, depth=7, soft=1.0, alpha=0.62)
    cv.soft(m, oval(-SCARF_W, -122, 16, 30), SCARF_DEEP, blur=6, alpha=0.45)      # it goes round the back
    cv.soft(m, oval(SCARF_W + 6, -112, 12, 22), SCARF_DEEP, blur=6, alpha=0.3)
    cv.rim(m, SCARF_LIGHT, depth=2.6, alpha=0.85, inset=1.4)
    # The loop of scarf the button holds, and the button.
    bx, by, bw, _ = button_place(p)
    lm = cv.fill(oval(bx - 1.5 * bw, by - 2.5, 17.5 * bw, 16.5, -12, n=36), SCARF, line=LINE, width=3.6)
    cv.paint(many(cv, [dash(turn(bx + 15.5 * bw * math.cos(a), by - 2.5 + 14.5 * math.sin(a), 0, (bx, by)),
                            (bx + 19 * bw * math.cos(a), by - 2.5 + 18 * math.sin(a)), 1.4)
                       for a in [math.radians(18 * i) for i in range(20)]]) & lm, SCARF_SHADE, 0.7)
    cv.shade(lm, SCARF_SHADE, depth=5, alpha=0.6)
    cv.rim(lm, SCARF_LIGHT, depth=2.2, alpha=0.8)
    r = 12.5
    bm = cv.fill(oval(bx, by, r * bw, r, n=36), BUTTON, line=LINE, width=3.4)
    cv.shade(bm, BUTTON_SHADE, depth=4.5)
    cv.paint(cv.line_mask(oval(bx, by, r * 0.66 * bw, r * 0.66, n=28), 1.7, closed=True) & bm, BUTTON_SHADE)   # its raised rim
    cv.paint(cv.line_mask(art.arc(bx, by, r * 0.82 * bw, r * 0.82, -100, 10, n=12), 2.0) & bm, BUTTON_LIGHT, 0.95)
    cv.paint(cv.line_mask(art.arc(bx, by, r * 0.50 * bw, r * 0.50, 70, 190, n=10), 1.4) & bm, BUTTON_LIGHT, 0.6)
    for a in (40, -40):                   # the stitched cross
        s0, s1 = turn(bx - 5.4 * bw, by, a, (bx, by)), turn(bx + 5.4 * bw, by, a, (bx, by))
        cv.stroke([s0, s1], LINE, 3.6)
    for a in (40, -40):
        s0, s1 = turn(bx - 5.0 * bw, by, a, (bx, by)), turn(bx + 5.0 * bw, by, a, (bx, by))
        cv.stroke([s0, s1], SCARF_DEEP, 1.7)


# ---------------------------------------------------------------- things in the scene
def draw_pebble(cv, x, y, r=12.0, rot=-12.0, shine=0.0):
    """Pebble's treasure: a smooth grey stone with a white band round it and a shine."""
    shape = [turn(x + dx * r, y + dy * r, rot, (x, y)) for dx, dy in
             ((-1.0, 0.05), (-0.72, -0.60), (-0.05, -0.80), (0.66, -0.64), (1.0, -0.05), (0.74, 0.58), (0.0, 0.76), (-0.70, 0.62))]
    m = cv.fill(spline(shape, n=6), PEBBLE, line=LINE, width=3.0)
    band = [turn(x + dx * r, y + dy * r, rot, (x, y)) for dx, dy in ((-1.1, -0.04), (0.0, 0.20), (1.1, 0.10))]
    cv.paint(cv.mask(art.ribbon(spline(band, closed=False, n=6), r * 0.3, r * 0.24)) & m, PEBBLE_BAND)
    cv.shade(m, PEBBLE_SHADE, depth=r * 0.34, alpha=0.9)
    cv.rim(m, PEBBLE_LIGHT, depth=r * 0.13, alpha=0.8, inset=1.0)
    cv.within(m, oval(*turn(x + r * 0.30, y - r * 0.42, rot, (x, y)), r * 0.30, r * 0.13, rot + 16), (255, 255, 255), alpha=0.95)
    for dx, dy in ((-0.5, -0.28), (-0.2, 0.52), (0.52, 0.42)):
        cv.within(m, oval(*turn(x + dx * r, y + dy * r, rot, (x, y)), r * 0.07, r * 0.06, n=8), PEBBLE_SHADE, alpha=0.8)
    if shine > 0:
        art.sparkle(cv, x + r * 0.85, y - r * 0.95, 4 + 6.5 * shine, (255, 255, 255), LINE, alpha=shine, rot=24 * shine)
        art.sparkle(cv, x - r * 1.05, y - r * 0.35, 2 + 4 * shine, (255, 250, 214), LINE, alpha=shine, rot=-20 * shine)


def draw_fish(cv, x, y, size=1.0, rot=0.0, flap=0.0):
    """A plump silver-blue fish with coral fins, nose to the left."""
    s = size
    cv.push(rotate=rot, about=(x, y))

    def P(dx, dy):
        return (x + dx * s, y + dy * s)
    tail = [P(19, 0), P(35, -12 - 3 * flap), P(31, 0), P(35, 12 - 3 * flap)]
    tm = cv.fill(spline(tail, n=4), FISH_FIN, line=LINE, width=2.8)
    cv.shade(tm, mix(FISH_FIN, LINE, 0.35), depth=2.5 * s)
    cv.fill(spline([P(-6, -9), P(4, -17), P(12, -8)], n=4), FISH_FIN, line=LINE, width=2.6)        # the fin on its back
    m = cv.fill(spline([P(-25, 0), P(-11, -11.5), P(11, -9.5), P(24, 0), P(11, 9.5), P(-11, 10.5)], n=6), FISH, line=LINE, width=3.0)
    cv.within(m, spline([P(-26, 2), P(-8, 5), P(12, 3), P(26, 1), P(12, 12), P(-12, 13)], n=5), FISH_LIGHT, alpha=0.9)   # a pale belly
    cv.shade(m, FISH_SHADE, depth=3.6 * s, alpha=0.85)
    scales = [art.arc(x + dx * s, y + dy * s, 3.6 * s, 4.2 * s, -70, 70, n=7) for dx, dy in ((-2, -3), (5, -3), (12, -2.5), (1.5, 2), (8.5, 2))]
    cv.paint(many(cv, [art.ribbon(a, 1.2 * s) for a in scales]) & m, FISH_SHADE, 0.75)
    cv.within(m, oval(x - 3 * s, y - 6.4 * s, 12 * s, 1.9 * s, -5), (255, 255, 255), alpha=0.85)
    cv.stroke(spline([P(-10, -7.5), P(-12.5, 0), P(-10, 7.5)], closed=False, n=4), LINE, 1.7 * s, alpha=0.75)
    cv.fill(spline([P(-5, 3), P(2, 9.5), P(4, 3.5)], n=3), FISH_FIN, line=LINE, width=2.0)         # a little fin at its side
    cv.paint(cv.mask(oval(x - 17 * s, y - 2.2 * s, 3.3 * s, 3.3 * s, n=14)), LINE)
    cv.paint(cv.mask(oval(x - 17.8 * s, y - 3.1 * s, 1.2 * s, 1.2 * s, n=10)), (255, 255, 255))
    cv.pop()


def heart(cv, x, y, size, alpha=1.0, rot=0.0):
    s = size
    pts = [(0, 0.95), (-0.62, 0.30), (-0.86, -0.12), (-0.70, -0.55), (-0.32, -0.66), (0, -0.36),
           (0.32, -0.66), (0.70, -0.55), (0.86, -0.12), (0.62, 0.30)]
    pts = [turn(x + px * s, y + py * s, rot, (x, y)) for px, py in pts]
    m = cv.mask(spline(pts, n=5))
    cv.paint(m.grown(cv.units(2.0)), LINE, alpha)
    cv.paint(m, HEART, alpha)
    cv.shade(m, HEART_SHADE, depth=s * 0.2, alpha=alpha)
    cv.paint(cv.mask(oval(*turn(x - s * 0.40, y - s * 0.28, rot, (x, y)), s * 0.22, s * 0.13, rot - 30)) & m, (255, 226, 232), alpha)


def snowflake(cv, x, y, r, alpha=1.0, rot=0.0):
    """A snowflake: three crossed strokes; a big one gets little branches."""
    arms = []
    for k in range(6):
        a = math.radians(rot + 60 * k)
        c, s = math.cos(a), math.sin(a)
        arms.append(((x, y), (x + r * c, y + r * s)))
        if r >= 8:
            for sg in (-1, 1):
                b = math.radians(rot + 60 * k + sg * 50)
                arms.append(((x + r * 0.58 * c, y + r * 0.58 * s), (x + r * 0.58 * c + r * 0.34 * math.cos(b), y + r * 0.58 * s + r * 0.34 * math.sin(b))))
    w = max(0.9, r * 0.18)
    cv.paint(many(cv, [dash(a, b, w + 2.4) for a, b in arms] + [oval(x, y, w / 2 + 1.6, w / 2 + 1.6, n=10)]), SNOW_LINE, alpha * 0.9)
    cv.paint(many(cv, [dash(a, b, w) for a, b in arms] + [oval(x, y, w * 0.8, w * 0.8, n=10)]), SNOW, alpha)


def exclaim(cv, x, y, size, alpha=1.0):
    s = size
    bar = [(x - 0.10 * s, y - 0.95 * s), (x + 0.16 * s, y - 0.95 * s), (x + 0.07 * s, y - 0.18 * s), (x - 0.04 * s, y - 0.18 * s)]
    m = cv.mask(spline(bar, n=3)) | cv.mask(oval(x, y + 0.06 * s, 0.11 * s, 0.10 * s))
    cv.paint(m.grown(cv.units(2.4)), LINE, alpha)
    cv.paint(m, (255, 236, 150), alpha)
    cv.rim(m, (255, 255, 255), depth=1.6, alpha=alpha)


def snow_puff(cv, x, y, r, alpha=1.0, seed=0):
    art.puff(cv, x, y, r, SNOW, SNOW_LINE, alpha=alpha, seed=seed, shade=SNOW_SHADE)


def draw_snow_buddy(cv, x, grow, face, alpha=1.0, size=1.0):
    """The little snow penguin Pebble builds: a heap of snow that grows into an egg like
    Pebble's own body, and then gets pebble eyes, a beak, a tuft of twigs and a scarf of its
    own."""
    if grow <= 0 or alpha <= 0 or size <= 0.02:
        return
    sy = lerp(0.16, 0.43, grow) * size
    sx = lerp(0.56, 0.48, grow) * size
    pts = [(x + px * sx, (py + 11) * sy) for px, py in BODY_PTS]
    m = cv.mask(spline(pts, n=6))
    cv.paint(m.grown(cv.units(3.0)), SNOW_LINE, alpha)
    cv.paint(m, SNOW, alpha)
    cv.shade(m, SNOW_SHADE, depth=9, soft=2, alpha=alpha)
    cv.rim(m, (255, 255, 255), depth=2.5, alpha=0.9 * alpha)
    cv.paint(many(cv, [oval(x + dx * sx, dy * sy, 1.5, 1.5, n=8) for dx, dy in ((-40, -60), (30, -30), (-20, -150), (48, -110))]) & m,
             SNOW_SHADE, alpha)
    if face <= 0:
        return
    top = 211 * sy
    s = smooth(face, 0.0, 1.0) * size
    # Its scarf: a band of Pebble's own red, with one short end.
    band_at = -top * 0.44
    half = 84 * sx * 1.08
    band = [(x - half, band_at - 5 * s), (x, band_at - 1 * s), (x + half, band_at - 5 * s), (x + half, band_at + 5 * s),
            (x, band_at + 9 * s), (x - half, band_at + 5 * s)]
    cv.fill([(x - half * 0.60, band_at + 4 * s), (x - half * 0.26, band_at + 5 * s), (x - half * 0.30, band_at + 24 * s), (x - half * 0.72, band_at + 22 * s)],
            mix(SCARF, SCARF_SHADE, 0.3), line=LINE, width=2.4 * s)
    bm = cv.fill(spline(band, n=4), SCARF, line=LINE, width=2.6 * s)
    cv.shade(bm, SCARF_SHADE, depth=3, alpha=0.7)
    cv.fill(oval(x - half * 0.44, band_at + 3.5 * s, 5.2 * s, 5.2 * s, n=16), BUTTON_LIGHT, line=LINE, width=2.2 * s)
    for ex in (x - 13 * size, x + 17 * size):
        em = cv.mask(oval(ex, -top * 0.68, 6.2 * s, 7.2 * s, n=20))
        cv.paint(em, (52, 50, 76), alpha)
        cv.paint(cv.mask(oval(ex - 2 * s, -top * 0.68 - 2.6 * s, 2.2 * s, 1.8 * s, n=12)) & em, (255, 255, 255), alpha)
    bk = [(x - 3 * size, -top * 0.585), (x + 14 * size, -top * 0.57), (x + 5 * size, -top * 0.50)]
    bk = [(x + (bx_ - x) * s, -top * 0.57 + (by_ + top * 0.57) * s) for bx_, by_ in bk]
    cv.fill(spline(bk, n=3), BEAK, line=LINE, width=2.4)
    for dx, ang in ((-4, -28), (2, 2), (8, 32)):
        bx_, by_ = x + dx * size, -top + 3
        tip = (bx_ + 15 * s * math.sin(math.radians(ang)), by_ - 15 * s * math.cos(math.radians(ang)))
        cv.stroke([(bx_, by_), tip], LINE, 4.6 * s, alpha=alpha)
        cv.stroke([(bx_, by_), tip], TWIG, 2.4 * s, alpha=alpha)


# ---------------------------------------------------------------- the whole picture
def render(pose, density=DENSITY):
    """One frame: Pebble in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    q = p["squash"]
    flip = -1.0 if p["flip"] else 1.0
    near, far = p["near"] + p["wing"], p["far"] + p["wing"]
    (fx, fy), (bx, by) = p["near_foot"], p["far_foot"]
    loose = not p["seated"] and not p["feet_follow"]
    cv.push(move=(p["x"], p["y"]), about=p["pivot"], scale=(flip * p["sx"], 1.0))
    if loose:                             # standing: the feet stay flat on the floor while the body leans
        draw_foot(cv, bx, by, p["far_toe"], near=False)
        draw_foot(cv, fx, fy, p["near_toe"], near=True)
    cv.push(rotate=p["lean"], about=p["pivot"], scale=(1 + q * 0.6, 1 - q))
    if not p["far_front"]:
        draw_flipper(cv, FAR_ROOT, far, 1, behind=True)
    if p["feet_follow"] and not p["seated"]:
        draw_foot(cv, bx, by, p["far_toe"], near=False)
        draw_foot(cv, fx, fy, p["near_toe"], near=True)
    body_m, face_m = draw_body(cv, p)
    draw_tuft(cv, p)
    draw_eyes(cv, p, face_m)
    if p["scarf_on"]:
        draw_scarf_tails(cv, p, face_m)
    if p["seated"]:                       # sat down, the feet stick out in front
        draw_foot(cv, bx, by, p["far_toe"], near=False, flat=0.8)
        draw_foot(cv, fx, fy, p["near_toe"], near=True, flat=0.8)
    # The flippers in front go under the scarf, but one that holds something comes over it.
    holder = None if p["held"] is None else ("far" if p["far_front"] else "near")
    if p["far_front"] and holder != "far":
        draw_flipper(cv, FAR_ROOT, far, 1)
    if holder != "near":
        draw_flipper(cv, NEAR_ROOT, near, -1)
    if p["scarf_on"]:
        draw_scarf_band(cv, p, body_m)
    if holder is not None:
        root, angle, side = (FAR_ROOT, far, 1) if holder == "far" else (NEAR_ROOT, near, -1)
        draw_flipper(cv, root, angle, side)
        p["held"](cv, *flipper_tip(root, angle, side))
    draw_beak(cv, p)
    cv.pop()
    cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- moving it about
SEAT = dict(seated=True, y=8.0, squash=0.035, lean=-3.0, near_foot=(-25.0, -24.0), far_foot=(33.0, -25.0),
            near_toe=-14.0, far_toe=-14.0)
LIE = 76.0                                # degrees over, lying on its belly
LIE_PIVOT = (0.0, -100.0)                 # what it tips over about
STRETCH = -0.14                           # lying, it is longer and flatter


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def hop(t, start, air, height, crouch=0.07, wind=0.16, land=0.2):
    """A hop that leaves the floor at `start` and lands `air` seconds later: (how far up,
    squash). It crouches first, stretches on the way up and squashes again as it lands."""
    if start - wind <= t < start:
        return 0.0, crouch * math.sin(math.pi * 0.5 * (t - start + wind) / wind) ** 2 * (1.0 if t < start - 0.03 else 0.6)
    if start <= t < start + air:
        u = (t - start) / air
        return -height * 4 * u * (1 - u), -0.6 * crouch * math.sin(math.pi * u) ** 0.7 * (1 - 0.5 * u)
    if start + air <= t < start + air + land:
        v = (t - start - air) / land
        return 0.0, 1.15 * crouch * (1 - v) ** 2 * math.cos(math.pi * 0.5 * v)
    return 0.0, 0.0


def lying_y(lean, squash=0.0):
    """How far to move it down (or up) so that, leaned over `lean` degrees (and squashed), it
    rests on the floor: on its belly and on the scarf, which is thicker than the body there."""
    px_, py_ = LIE_PIVOT
    outline = spline(BODY_PTS, n=4) + [band_pt(a, v) for a in (-1.42, -1.1, 1.1, 1.42) for v in (0.0, 0.5, 1.0)]
    pts = [(px_ + (x - px_) * (1 + squash * 0.6), py_ + (y - py_) * (1 - squash)) for x, y in outline]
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
    x, y = turn(bx + 3 * q["turn"] + 4, BEAK_Y + 2, q["face_rot"], (bx * 0.6, HEAD_Y))
    return to_world(q, x, y)


def holding_pebble(shine=0.0):
    return lambda cv, x, y, s=shine: draw_pebble(cv, x - 8, y - 4, 14.0, rot=12.0, shine=s)


def idle(t):
    """Standing about, its scarf and tuft stirring. Blinks, looks round to one side, bounces
    twice for joy with its flippers out, and tilts its head, curious. (The app adds the
    breathing.)"""
    p = dict(scarf=2.6 * math.sin(2 * math.pi * t / 4.0), tuft=2.2 * math.sin(2 * math.pi * (t / (8 / 3) + 0.2)),
             near=REST_FLIP + 1.5 * math.sin(2 * math.pi * (t / 4.0 + 0.4)), far=REST_FLIP + 1.5 * math.sin(2 * math.pi * (t / 4.0 + 0.1)))
    look = bump(t, 1.7, 0.4, 0.8, 0.4)
    eyes_first = bump(t, 1.62, 0.2, 1.1, 0.25)            # the eyes go first, and the head follows
    p["turn"] = 0.3 - 0.62 * look
    p["lean"] = -3.5 * look
    p["look"] = (-0.7 * (eyes_first - look), 0.0)
    y1, q1 = hop(t, 3.3, 0.4, 13)
    y2, q2 = hop(t, 3.8, 0.4, 11, wind=0.1)
    joy = bump(t, 3.2, 0.1, 1.0, 0.15)
    if joy > 0:
        up = clamp(-(y1 + y2) / 12)
        p["y"], p["squash"] = y1 + y2, q1 + q2
        p["near"] = p["far"] = REST_FLIP + (22 + 48 * up) * joy
        p["eyes"], p["beak"] = "happy", 0.5 * joy
        p["near_toe"] = p["far_toe"] = -16 * up
    tilt = bump(t, 5.2, 0.4, 1.3, 0.45)
    p["lean"] += 9 * tilt
    p["turn"] += 0.2 * tilt
    p["far"] += 16 * tilt
    if tilt > 0.4:
        p["eyes"], p["look"] = "wide", (0.4, -0.4)
    e = blink(t, (1.2, 4.7, 7.2))
    if e:
        p["eyes"] = e
    return p


def walk(t, period=0.5):
    """A waddle: rocking from foot to foot over flat feet, flippers out for balance."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(lean=7.5 * s, y=-3.5 * abs(s), squash=0.03 * math.cos(2 * w), turn=0.45 + 0.05 * s,
                near=28 + 14 * s, far=28 - 14 * s,
                near_foot=(NEAR_FOOT[0] + 7 * c, NEAR_FOOT[1] - 8 * max(0.0, s)),
                far_foot=(FAR_FOOT[0] - 7 * c, FAR_FOOT[1] - 8 * max(0.0, -s)),
                near_toe=-20 * max(0.0, s), far_toe=-20 * max(0.0, -s))


def sitting(t):
    """Sat down with its feet out in front, holding its pebble: it looks at it, holds it up to
    admire it (it sparkles), polishes it on its belly, and kicks its feet. (The app adds the
    breathing.)"""
    up = bump(t, 1.4, 0.5, 1.3, 0.5)
    shine = bump(t, 1.8, 0.3, 0.9, 0.3)
    p = dict(SEAT, turn=0.2 - 0.1 * up, look=(0.3 - 0.1 * up, 0.8 - 0.25 * up), far_front=True, far=lerp(-40, -92, up),
             near=REST_FLIP + 16 * up, held=holding_pebble(shine))
    p["lean"] = SEAT["lean"] - 3.0 * up
    if 2.0 < t < 3.0:
        p["eyes"], p["beak"] = "sparkle", 0.25
    polish = bump(t, 3.9, 0.15, 0.7, 0.15)
    if polish > 0:
        rub = math.sin(2 * math.pi * 4 * t)
        p["far"] += 9 * rub * polish
        p["lean"] += 1.5 * rub * polish
        p["eyes"] = "happy"
    kick = bump(t, 4.9, 0.2, 0.7, 0.2)
    k1, k2 = max(0.0, math.sin(2 * math.pi * 2.5 * t)) * kick, max(0.0, -math.sin(2 * math.pi * 2.5 * t)) * kick
    p["near_toe"] = SEAT["near_toe"] - 20 * k1
    p["far_toe"] = SEAT["far_toe"] - 20 * k2
    p["near_foot"] = (SEAT["near_foot"][0], SEAT["near_foot"][1] - 4 * k1)
    p["far_foot"] = (SEAT["far_foot"][0], SEAT["far_foot"][1] - 4 * k2)
    if kick > 0.3:
        p["eyes"], p["beak"] = "happy", 0.3 * kick
        p["look"] = (0.0, 0.0)
    e = blink(t, (0.8, 5.6))
    if e:
        p["eyes"] = e
    return p


def asleep(t):
    """Asleep sitting up, hugging its pebble, nodding a little, a sleepy bubble swelling and
    shrinking at its beak. The app adds the breathing and the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    late = 0.5 - 0.5 * math.cos(2 * math.pi * (t - 0.5) / 4.0)
    return dict(SEAT, eyes="closed", lean=-7.0 + 2.2 * breath, turn=0.15, bubble=0.22 + 0.78 * breath, far_front=True,
                far=-42.0 - 4 * late, near=REST_FLIP - 4 + 3 * late, held=holding_pebble(), tuft=-16.0 + 4 * late, look=(0.0, 0.3),
                squash=SEAT["squash"] + 0.012 * (1 - breath))


def dance(t):
    """The clip shown during every built-in dance move: a hop on every beat, flippers flapping
    up, a happy face."""
    w = 2 * math.pi * t
    beat = (t % 0.5) / 0.5                                # 0 on the floor, the hop, 1 back down
    air = clamp((beat - 0.16) / 0.68)
    up = 4 * air * (1 - air) if 0 < air < 1 else 0.0
    squash = 0.075 * math.cos(math.pi * 0.5 * beat / 0.16) ** 2 if beat < 0.16 else (
        0.075 * math.sin(math.pi * 0.5 * (beat - 0.84) / 0.16) ** 2 if beat > 0.84 else -0.045 * math.sin(math.pi * air))
    flap = 0.5 - 0.5 * math.cos(2 * math.pi * clamp((beat - 0.08) / 0.92))
    return dict(y=-15 * up, squash=squash, lean=5.5 * math.sin(w), turn=0.3 + 0.12 * math.sin(w),
                eyes="happy", beak=0.3 + 0.3 * up, near=26 + 92 * flap, far=26 + 92 * flap,
                near_foot=(NEAR_FOOT[0], NEAR_FOOT[1] - 5 * up * max(0.0, math.sin(w))),
                far_foot=(FAR_FOOT[0], FAR_FOOT[1] - 5 * up * max(0.0, -math.sin(w))),
                near_toe=-18 * up, far_toe=-18 * up)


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
        p.update(squash=0.10 * math.sin(math.pi * u) ** 2, lean=-6 * math.sin(2 * math.pi * u), eyes="sparkle",
                 near=lerp(REST_FLIP, 64, smooth(u, 0, 1)), far=lerp(REST_FLIP, 64, smooth(u, 0, 1)), turn=lerp(0.3, 0.45, u),
                 beak=0.3 * u)
        return p
    p["pivot"] = LIE_PIVOT
    p["feet_follow"] = True
    if t < 0.95:                                          # the hop and the flop
        u = smooth(t, 0.5, 0.95)
        p.update(lean=LIE * u, squash=STRETCH * u, y=lerp(0.0, lying_y(LIE, STRETCH), u) - 36 * math.sin(math.pi * u), face_rot=-48 * u,
                 turn=lerp(0.45, 0.85, u), near=lerp(64, 24, u), far=lerp(64, -30, smooth(u, 0.0, 0.7)), eyes="happy", beak=0.3 + 0.2 * u,
                 near_toe=-30 * math.sin(math.pi * u), far_toe=-30 * math.sin(math.pi * u))
    elif t < 3.3:                                         # sliding there, turning round, sliding back
        speed = abs(slide_x(t + 0.02) - slide_x(t - 0.02)) / 0.04
        bounce = bump(t, 0.95, 0.04, 0.0, 0.22)           # it lands with a bounce
        p.update(lean=LIE + 2 * math.sin(2 * math.pi * 3 * t) - 4 * bounce, squash=STRETCH + 0.06 * bounce,
                 y=lying_y(LIE, STRETCH + 0.06 * bounce), face_rot=-48, turn=0.85,
                 near=24 + 8 * math.sin(2 * math.pi * 4 * t), far=-30.0, eyes="happy", beak=0.55,
                 near_toe=-25 * math.sin(2 * math.pi * 4 * t), far_toe=25 * math.sin(2 * math.pi * 4 * t))
        if 2.0 <= t < 2.45:
            p["sx"] = math.cos(math.pi * smooth(t, 2.0, 2.45))
            p["eyes"] = "sparkle"
        elif t >= 2.45:
            p["sx"] = -1.0
        going = -1.0 if t >= 2.2 else 1.0                 # which way it is moving
        if speed > 25:
            k = min(1.0, speed / 150)
            for i, h in enumerate((-22, -52, -84)):
                x0 = p["x"] - going * (132 + 18 * (i % 2))
                back.append(lambda cv, x0=x0, h=h, k=k, g=going: (
                    cv.brush([(x0, h), (x0 - g * 64 * k, h)], SNOW_LINE, 7.0, 3.0, taper=0.0, taper_end=0.5, alpha=0.9 * k),
                    cv.brush([(x0 - g * 2, h), (x0 - g * 60 * k, h)], SNOW, 3.4, 1.0, taper=0.0, taper_end=0.5, alpha=k)))
            for i in range(3):
                ph = (t * 5 + i / 3) % 1.0
                sx_ = p["x"] - going * (112 + 45 * ph)
                front.append(lambda cv, sx_=sx_, ph=ph, k=k, i=i: snow_puff(cv, sx_, -12 - 30 * ph, (11 + 14 * ph) * k,
                                                                             alpha=(1 - ph ** 2) * k, seed=i))
    else:                                                 # up again, turning back round, ta-da
        u = smooth(t, 3.3, 3.75)
        land = bump(t, 3.75, 0.03, 0.0, 0.2)
        p.update(lean=LIE * (1 - u), squash=STRETCH * (1 - u) + 0.07 * land, y=lerp(lying_y(LIE, STRETCH), 0.0, u) - 32 * math.sin(math.pi * u),
                 face_rot=-48 * (1 - u),
                 turn=lerp(0.85, 0.3, u), sx=-math.cos(math.pi * smooth(t, 3.4, 3.7)), eyes="happy", beak=0.5 * (1 - smooth(t, 3.85, 4.0)))
        if u >= 1:
            p["pivot"], p["feet_follow"] = (0.0, 0.0), False
        ta = bump(t, 3.55, 0.15, 0.1, 0.2)
        p["near"], p["far"] = lerp(24, REST_FLIP, u) + 120 * ta, lerp(-30, REST_FLIP, smooth(u, 0.3, 1.0)) + 120 * ta
        if t > 3.92:
            p["eyes"] = "open"
        if ta > 0.05:
            front.append(lambda cv, a=ta: (art.sparkle(cv, -78, -252, 13 * a, (255, 240, 170), LINE, a),
                                           art.sparkle(cv, 84, -262, 10 * a, (255, 240, 170), LINE, a, rot=20),
                                           art.sparkle(cv, 112, -206, 6 * a, (255, 255, 255), LINE, a, rot=-15)))
    p["front"], p["back"] = tuple(front), tuple(back)
    return p


def fish_body(t):
    beat = 0.5 - 0.5 * math.cos(4 * math.pi * t)          # a little bob on every beat
    p = dict(turn=0.3 + 0.35 * smooth(t, 0.3, 0.7) * (1 - smooth(t, 2.2, 2.6)))
    ready = smooth(t, 0.5, 1.0) * (1 - smooth(t, 1.38, 1.55))
    up = smooth(t, 0.2, 0.45) * (1 - smooth(t, 1.3, 1.5))
    p["look"] = (0.5 * up, -0.7 * up)
    p["eyes"] = "open" if t < 0.3 else ("wide" if t < 0.9 else ("sparkle" if t < 1.4 else ("happy" if t < 3.6 else "open")))
    p["beak"] = max(ready, 0.35 * bump(t, 1.38, 0.05, 0.6, 0.2))
    p["near"] = p["far"] = REST_FLIP + 58 * ready + 3 * beat
    y, q = hop(t, 1.12, 0.38, 20, crouch=0.08, wind=0.2)
    start = 0.05 * bump(t, 0.3, 0.06, 0.0, 0.2)           # a start of surprise at the "!"
    p["y"] = y - 4 * bump(t, 0.3, 0.06, 0.0, 0.16)
    p["lean"] = -6 * ready
    p["squash"] = q - start + 0.012 * beat + 0.06 * bump(t, 2.22, 0.06, 0.0, 0.16)
    party = bump(t, 2.45, 0.15, 0.85, 0.3)
    if party > 0:
        p["lean"] += 6.5 * math.sin(2 * math.pi * 2 * (t - 2.45)) * party
        p["near"] = lerp(p["near"], -30 + 10 * math.sin(2 * math.pi * 3 * t), party)
        p["far"] = lerp(p["far"], 48, party)
        p["beak"] = max(p["beak"], 0.25 * party)
        p["y"] = p["y"] - 5 * abs(math.sin(2 * math.pi * 2 * (t - 2.45))) * party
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
        front.append(lambda cv, a=see: exclaim(cv, 80, -262, 38 * (0.6 + 0.4 * a), a))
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
    for k, (hx, hy, start) in enumerate(((-44, -250, 2.45), (34, -272, 2.7), (88, -240, 2.95))):
        a = bump(t, start, 0.15, 0.45, 0.3)
        if a > 0:
            rise = 40 * ramp(t, start, start + 0.9)
            front.append(lambda cv, hx=hx, hy=hy, a=a, rise=rise, k=k: heart(cv, hx + 6 * math.sin(4 * rise / 40 + k), hy - rise,
                                                                           (15 + 4 * (k % 2)) * (0.6 + 0.4 * a), a, rot=-10 + 10 * k))
    p["front"] = tuple(front)
    return p


BUDDY_X = 168.0                           # where the snow penguin is built


def snow_body(t):
    beat = 0.5 - 0.5 * math.cos(4 * math.pi * t)          # a little bob on every beat
    p = dict(turn=0.25, near=30.0 + 3 * beat, far=30.0 + 3 * beat, squash=0.012 * beat)
    wonder = smooth(t, 0.1, 0.5) * (1 - smooth(t, 1.3, 1.5))
    if t < 1.5:
        p.update(look=(0.1 * wonder, -0.9 * wonder), eyes="sparkle" if t > 0.6 else "open", beak=0.3 * smooth(t, 0.3, 0.6),
                 lean=-3 * wonder)
    for start in (1.6, 2.3):                              # hops to catch flakes
        y, q = hop(t, start + 0.05, 0.36, 18, wind=0.14)
        h = bump(t, start, 0.2, 0.0, 0.25)
        if h > 0 or y or q:
            p["y"] = y
            p["squash"] = q
            p["lean"] = -8 * h
            p["beak"] = 0.9 * (1 - smooth(t, start + 0.17, start + 0.26))
            p["look"] = (0.2, -0.8)
            p["near"] = p["far"] = 30 + 40 * h
    if 1.95 < t < 2.3 or 2.65 < t < 3.0:
        p["eyes"] = "happy"
    if 3.0 <= t < 3.8:                                    # a big flake lands on the beak: cross-eyed
        p.update(eyes="wide", look=((0.8, 0.7), (-0.8, 0.7)), turn=0.3)
    if 3.8 <= t < 4.3:                                    # aah... CHOO
        wind = bump(t, 3.8, 0.15, 0.0, 0.05)
        choo = bump(t, 3.95, 0.05, 0.1, 0.2)
        p.update(lean=-7 * wind + 11 * choo, eyes="squint", beak=0.25 * wind + choo, squash=-0.04 * wind + 0.07 * choo,
                 near=30 + 30 * wind + 50 * choo, far=30 + 30 * wind + 50 * choo)
    build = bump(t, 4.4, 0.3, 2.6, 0.4)                   # leaning over to build it
    if build > 0:
        p["lean"] = p.get("lean", 0.0) + 14 * build
        p["turn"] = lerp(p["turn"], 0.8, build)
        pat = 0.0
        for start in (4.7, 5.15, 5.6, 6.05):
            pat = max(pat, bump(t, start, 0.12, 0.0, 0.18))
        p["far"] = lerp(30, 96 - 26 * pat, build)
        p["squash"] = p.get("squash", 0.0) + 0.03 * pat * build
        p["look"] = (0.6 * build, 0.4 * build)
        if 6.3 < t < 7.2:
            p["eyes"] = "sparkle"
    hug = bump(t, 7.3, 0.35, 0.9, 0.4)                    # a cuddle: leaning on it and patting its head
    if hug > 0:
        p["x"] = 18 * hug
        p["lean"] = lerp(p.get("lean", 0.0), 12, hug)
        p["turn"] = lerp(p["turn"], 0.7, hug)
        p["eyes"] = "happy"
        p["beak"] = 0.3 * hug
        p["far"] = lerp(p.get("far", 30.0), 124 - 9 * max(0.0, math.sin(2 * math.pi * 2 * (t - 7.65))), hug)   # pat, pat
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
    together a little snow penguin like itself, cuddles up to it and pats its head, and waves
    goodbye as it melts into a glitter of snowflakes."""
    p = snow_body(t)
    front, back = [], []
    snow = smooth(t, 0.0, 1.0) * (1 - smooth(t, 8.6, 9.9))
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
            fx, fy = bx + 1, lerp(by - 100, by - 17, land)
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
        front.append(lambda cv, a=a: (art.sparkle(cv, BUDDY_X - 34, -112, 10 * a, (255, 255, 255), SNOW_LINE, a),
                                      art.sparkle(cv, BUDDY_X + 36, -98, 7 * a, (255, 255, 255), SNOW_LINE, a, rot=25)))
    hug = bump(t, 7.3, 0.35, 0.9, 0.4)
    for k, (hx, start) in enumerate(((60, 7.55), (112, 7.85), (84, 8.15))):
        a = bump(t, start, 0.15, 0.4, 0.3) * (hug > 0.2)
        if a > 0:
            rise = 36 * ramp(t, start, start + 0.85)
            front.append(lambda cv, hx=hx, a=a, rise=rise, k=k: heart(cv, hx, -250 - rise - 14 * k, 12 + 3 * (k == 1), a, rot=-12 + 12 * k))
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
    return dict(eyes="squint", beak=0.75, near=72 + 46 * math.sin(w), far=72 - 46 * math.sin(w), lean=3.5 * math.sin(w / 2),
                squash=-0.03 + 0.015 * math.cos(w),
                near_foot=(NEAR_FOOT[0] + 4 * math.sin(w), NEAR_FOOT[1] + 3 - 5 * max(0.0, math.sin(w))),
                far_foot=(FAR_FOOT[0] - 4 * math.sin(w), FAR_FOOT[1] + 3 - 5 * max(0.0, -math.sin(w))),
                near_toe=-8 - 22 * math.sin(w), far_toe=-8 + 22 * math.sin(w), scarf=6 * math.sin(w / 2 + 1), tuft=5 * math.sin(w / 2))


def falling(t):
    """Dropping through the air: flippers up and fluttering, eyes wide, beak open, the ends of
    the scarf blown out sideways and the tuft streaming up."""
    w = 2 * math.pi * t / 0.12
    return dict(eyes="wide", beak=0.85, near=134 + 10 * math.sin(w), far=134 - 10 * math.sin(w), squash=-0.05,
                near_foot=(NEAR_FOOT[0], NEAR_FOOT[1] + 5), far_foot=(FAR_FOOT[0], FAR_FOOT[1] + 5),
                near_toe=10 + 8 * math.sin(w), far_toe=10 - 8 * math.sin(w), tuft=9 * math.sin(w), tuft_len=1.22,
                scarf=62 + 8 * math.sin(w), look=(0.0, 0.5))


# In two clips some pictures are held for longer than a frame: character.json lists each
# picture once with how long it stays (the app shows a clip from those timings). The runs below
# are how many frames each picture of the clip lasts; they keep the timings the pack has always
# had, so nothing that plays Pebble's clips needs to change.
HOLDS = {
    "idle": [1] * 5 + [2] + [1] * 3 + [2, 2, 3] + [1] * 33 + [2] + [1] * 28,
    "sit": [10, 2, 5] + [1] * 9 + [10] + [1] * 9 + [2] + [1] * 25,
}


def held(clip, fps, runs):
    """The clip, with its poses marked where a picture is to stay as it was (see HOLDS)."""
    starts, i = set(), 0
    for n in runs:
        starts.add(i)
        i += n

    def marked(t):
        p = clip(t)
        p["_same"] = int(round(t * fps)) not in starts
        return p
    marked.__doc__ = clip.__doc__
    return marked


def prepare(poses, fps, loops):
    """Follow-through: the tuft bobs, the scarf's tails swing and the flippers lag after its
    movements. Then the pictures that are held (see HOLDS) are made the same as the one before."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    vl = art.motion(poses, "lean", fps, loops)
    for p, a, b, c in zip(poses, vx, vy, vl):
        p["_vx"], p["_vy"], p["_vl"] = a, b, c
    springs = {
        "tuft": (lambda p, i: p.get("tuft", 0.0) - 0.05 * p["_vx"] * p.get("sx", 1.0) - 0.14 * p["_vl"], 3.2, 0.3),
        "tuft_len": (lambda p, i: p.get("tuft_len", 1.0) + clamp(0.0016 * p["_vy"], -0.25, 0.3), 3.0, 0.3),
        "scarf": (lambda p, i: clamp(p.get("scarf", 0.0) - 0.8 * p.get("lean", 0.0) + 0.05 * p["_vx"] * p.get("sx", 1.0)
                                     - 0.14 * p["_vl"] + 0.05 * p["_vy"], -80.0, 150.0), 1.6, 0.4),
        "wing": (lambda p, i: clamp(0.07 * p["_vy"], -14.0, 14.0), 3.0, 0.4),
    }
    out = art.follow(poses, fps, loops, springs)
    for i in range(1, len(out)):
        if out[i].get("_same"):
            out[i] = out[i - 1]
    return out


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, held(idle, 10, HOLDS["idle"]), 8.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, held(sitting, 12, HOLDS["sit"]), 6.0, 12, 1.0),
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

TARGET_HEIGHT = 144                       # how tall Pebble standing still is on screen, in pixels at 100%


def preview(path):
    """Pebble standing, large, and at the sizes it is on a desktop, on a light and a dark ground."""
    big = Image.fromarray(render({}, 3.0), "RGBA")
    big = big.crop(big.getbbox())
    small = Image.fromarray(render({}, 1.0), "RGBA")
    small = small.crop(small.getbbox())
    page = Image.new("RGBA", (big.width + 60 + 2 * 260, big.height + 40), (236, 232, 224, 255))
    page.paste(Image.new("RGBA", (260, page.height), (30, 32, 52, 255)), (page.width - 260, 0))
    page.alpha_composite(big, (20, 20))
    for k, x in enumerate((big.width + 60, big.width + 320)):
        y = 20
        for tall in (210, 180, 150):
            s = small.resize((round(small.width * tall / small.height), tall), Image.LANCZOS)
            page.alpha_composite(s, (x + (240 - s.width) // 2, y))
            y += tall + 20
    page.convert("RGB").save(path)
    print(f"{path}: {page.width}x{page.height}")


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "pebble.png", SHOWCASE, CLIPS, render, VIEW, {}, prepare=prepare)
        return
    if "--preview" in sys.argv:
        preview(Path(tempfile.gettempdir()) / "pebble_preview.png")   # not in the project, so Godot does not import it
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    art.build_pack(PACK, "Pebble", CLIPS, render, VIEW, DENSITY, {}, TARGET_HEIGHT, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
