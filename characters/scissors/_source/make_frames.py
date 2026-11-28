#!/usr/bin/env python3
"""Draws Scissors, the pair of school scissors, and builds every animation in the pack.

    python3 make_frames.py            # writes the clips and character.json into the pack
    python3 make_frames.py --sheet    # also saves sheet.png, every frame on one page
    python3 make_frames.py idle       # only rebuilds the clips named

Godot version: each clip is saved as a sprite sheet (a grid of frames, read left to right,
top to bottom), and how long each frame is shown goes into character.json as "durations", in
milliseconds. (Godot cannot read animated WebP or GIF files.)

Nothing here starts from a picture. Scissors is drawn by this script: a pair of school
scissors standing upright on the rounded points of its two steel blades, which are its legs.
The pivot screw is at its waist, on a round steel plate with a small mouth above it, and over
that the two plastic handles rise to round finger loops, one coral and one teal, which are its
eyes: there is an eye in each hole, with a lid to blink. Two stubby arms come out from the
sides of the handles.

Each half of the scissors (one loop, its handle and the blade on the other side) is one rigid
piece turning about the pivot, as in a real pair, so opening the scissors spreads its eyes
apart and its legs apart together. A quick snip shut is its blink of joy.

Each clip is a small function of time that returns a pose. The arms are not posed by hand
beyond that: a spring carries them, pushed about by how the shoulders move, so they lag
behind a hop and swing when the scissors snips.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it.
"""
import json
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
PACK = HERE.parent

# ---------------------------------------------------------------- sizes
# Positions are in units. x = 0 runs up the middle of Scissors standing still and y = 0 is the
# floor, with y growing downwards as it does on screen. Standing, Scissors is about 250 units
# tall.

SS = 4                                    # drawn this many times larger and averaged down, for smooth edges
X0, Y0, X1, Y1 = -270, -490, 350, 40      # the canvas: room for a jump, flung confetti and a chain of paper dolls
OUT = 1.0                                 # saved pixels per unit; CLIPS can save a clip smaller
W, H = round((X1 - X0) * OUT), round((Y1 - Y0) * OUT)


def use_density(out):
    """Draws from now on at `out` saved pixels per unit."""
    global OUT, W, H
    OUT = out
    W, H = round((X1 - X0) * OUT), round((Y1 - Y0) * OUT)


# The scissors, measured from the middle of the pivot screw with the two halves shut. Each half
# is described as the teal one: its loop is up on the right, and its blade, which points
# straight down while the scissors is shut, is the left leg. The coral half is its mirror image.
BLADE = 124.0                             # from the pivot to the very point of a blade
TIP_R = 7.0                               # how round the point is
BLADE_W = (16.5, 15.0)                    # half the blade's width at the pivot: its spine side and its edge side
HUB_R = 30.0                              # the round steel plate the screw goes through
SCREW_R = 7.5
LOOP = (39.0, -85.0)                      # the middle of the loop
LOOP_RX, LOOP_RY = 43.0, 46.0             # the loop, outside
HOLE_RX, HOLE_RY = 27.0, 30.0             # and the hole in it
LOOP_TILT = 9.0                           # degrees the loop leans outwards
STEM_FOOT, STEM_W = (6.0, -14.0), (12.5, 17.0)   # where the handle starts, under the plate, and half its width there and at the loop
SHOULDER = (31.0, -30.0)                  # where the arm comes out of the handle
ARM, ARM_R, HAND_R = 50.0, 10.0, 13.0      # shoulder to hand, how thick, and the round hand
MOUTH = (0.0, -23.0)                      # on the plate, from the pivot
CHEEKS = (18.5, -9.0)
CHEEK_RX, CHEEK_RY = 7.5, 4.5
PUPIL_RX, PUPIL_RY = 11.5, 14.0
REST = 8.0                                # degrees each half stands open, standing about
SEAT = 0.5                                # sitting, the blades point out towards us and look this much of their length

# ---------------------------------------------------------------- colours

INK = (54, 42, 64)                        # the outline: a deep plum grey rather than black
STEEL = ((92, 100, 122), (134, 143, 164), (176, 184, 201), (210, 216, 229), (234, 238, 246), (255, 255, 255))
CORAL = ((214, 70, 68), (252, 116, 98), (255, 176, 156))    # shadow, colour, light
TEAL = ((10, 130, 134), (30, 184, 177), (140, 234, 224))
WHITE = (255, 255, 255)
EYE_SHADE = (206, 212, 232)               # the white of the eye in the shadow of the loop
EYE = (40, 30, 48)
MOUTH_IN = (124, 38, 46)
TONGUE = (255, 124, 118)
CHEEK = (255, 120, 128)
SPARK = (255, 252, 222)
SPARK_EDGE = (234, 150, 30)
GLINT = (255, 255, 255)
GLINT_EDGE = (84, 140, 232)
PAPER = (253, 252, 247)
PAPER_SHADE = (218, 222, 234)
PAPERS = ((255, 128, 176), (255, 206, 64), (98, 212, 146), (96, 176, 255))   # coloured paper: pink, yellow, mint, sky
DUST = (246, 242, 236)
DUST_EDGE = (168, 158, 170)

LINE = 3.2                                # the edge round each part, in units
LIGHT = np.array([-0.45, -0.68, 0.58]) / np.linalg.norm([-0.45, -0.68, 0.58])   # where the light comes from
SHINE = (LIGHT + (0, 0, 1)) / np.linalg.norm(LIGHT + (0, 0, 1))


# ---------------------------------------------------------------- shapes
# A shape is a closed run of points, close enough together to pass for a curve.

def oval(cx, cy, rx, ry=None, tilt=0.0, n=56):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = np.stack([rx * np.cos(a), (rx if ry is None else ry) * np.sin(a)], 1)
    return move(turn(tilt), pts) + (cx, cy)


def soften(corners, cuts, n=10):
    """A shape with straight sides, with each corner rounded off over `cut` units of the
    two sides that meet there (never more than just under half of either side)."""
    corners = np.asarray(corners, float)
    out = []
    if np.isscalar(cuts):
        cuts = [cuts] * len(corners)
    for i, cut in enumerate(cuts):
        here, before, after = corners[i], corners[i - 1], corners[(i + 1) % len(corners)]
        lb, la = np.hypot(*(before - here)), np.hypot(*(after - here))
        cut = min(cut, 0.48 * lb, 0.48 * la)
        if cut < 0.05:
            out.append(here[None])
            continue
        a = here + (before - here) / lb * cut
        b = here + (after - here) / la * cut
        t = np.linspace(0, 1, n)[:, None]
        out.append((1 - t) ** 2 * a + 2 * (1 - t) * t * here + t ** 2 * b)
    return np.concatenate(out)


def ribbon(points, widths):
    """A line that swells and thins along its length, as a shape."""
    p = np.asarray(points, float)
    half = np.broadcast_to(np.asarray(widths, float), (len(p),))[:, None] / 2
    along = np.gradient(p, axis=0)
    across = np.stack([-along[:, 1], along[:, 0]], 1) / np.maximum(np.hypot(along[:, 0], along[:, 1]), 1e-9)[:, None]
    return np.concatenate([p + across * half, (p - across * half)[::-1]])


def inset(points, by):
    """The same shape, drawn `by` further in all the way round."""
    p = np.asarray(points, float)
    along = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    across = np.stack([-along[:, 1], along[:, 0]], 1)
    across /= np.maximum(np.hypot(across[:, 0], across[:, 1]), 1e-9)[:, None]
    x, y = p[:, 0], p[:, 1]
    clockwise = np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 0
    return p + across * (by if clockwise else -by)


def dense(points, step=6.0, closed=True):
    """The same shape with extra points along its straight sides, so it can bend."""
    p = np.asarray(points, float)
    nxt = np.roll(p, -1, 0) if closed else p[1:]
    cur = p if closed else p[:-1]
    out = []
    for a, b in zip(cur, nxt):
        n = max(1, int(math.ceil(np.hypot(*(b - a)) / step)))
        out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out)


def star(cx, cy, size, angle=0.0, thin=0.2):
    """A four-pointed sparkle."""
    pts = []
    for i in range(16):
        r = size if i % 4 == 0 else (size * thin if i % 2 == 0 else size * thin * 0.75)
        a = math.radians(angle) + i * math.pi / 8
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


# Moving shapes about: a move is a 3x3 matrix, and `a @ b` does b first, then a.

def shift(dx, dy):
    return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], float)


def turn(degrees, about=(0.0, 0.0)):
    """Clockwise on screen, so a positive turn about the feet tips the top to the right."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return shift(*about) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float) @ shift(-about[0], -about[1])


def stretch(sx, sy):
    return np.diag([sx, sy, 1.0])


MIRROR = stretch(-1.0, 1.0)


def move(m, points):
    return np.asarray(points, float) @ m[:2, :2].T + m[:2, 2]


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


# ---------------------------------------------------------------- drawing

class Canvas:
    """A sheet to draw on. Everything is drawn hard-edged at SS times the saved size and
    averaged down at the end, which is where the smooth edges come from. A layer to be
    cut out and laid on top (see `inside`) covers only the part of the frame it needs."""

    def __init__(self, box=None):
        self.box = box or (0, 0, W * SS, H * SS)      # what of the frame it covers, in drawing pixels
        self.img = Image.new("RGBA", (self.box[2] - self.box[0], self.box[3] - self.box[1]), (0, 0, 0, 0))
        self.pen = ImageDraw.Draw(self.img)

    def px(self, points):
        return (np.asarray(points, float) - (X0, Y0)) * (OUT * SS) - self.box[:2]

    @staticmethod
    def _fill(pen, px, colour):
        pen.polygon(np.rint(px).astype(int).flatten().tolist(), fill=colour)

    def fill(self, points, colour):
        self._fill(self.pen, self.px(points), colour)

    def part(self, shapes, colour, line=LINE, edge=0.0, ink=INK):
        """Shapes that belong together, drawn as one: a dark edge round the lot and none
        where they overlap. `colour` can also be a function, see `shaded`."""
        shapes = [self.px(s) for s in shapes]
        for s in shapes:
            self._fill(self.pen, s, ink)
        inner = [inset(s, line * OUT * SS) for s in shapes]
        for s in inner:
            if callable(colour):
                self._shaded(s, colour, edge)
            else:
                self._fill(self.pen, s, colour)

    def shaded(self, points, colour_at, edge=0.0):
        self._shaded(self.px(points), colour_at, edge)

    def _shaded(self, px, colour_at, edge=0.0):
        """A shape filled with colour that changes across it: colour_at(x, y) gets arrays of
        positions in units and gives back an array of colours. With an `edge`, it also gets
        how far in from the shape's edge each position is (see `_depth`)."""
        x0, y0 = np.floor(px.min(0)).astype(int)
        x1, y1 = np.ceil(px.max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.img.width), min(y1, self.img.height)
        if x1 <= x0 or y1 <= y0:
            return
        mask = Image.new("L", (x1 - x0, y1 - y0), 0)
        self._fill(ImageDraw.Draw(mask), px - (x0, y0), 255)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        x = (xx + self.box[0]) / (OUT * SS) + X0
        y = (yy + self.box[1]) / (OUT * SS) + Y0
        rgb = colour_at(x, y, self._depth(mask, edge)) if edge else colour_at(x, y)
        tile = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full(xx.shape, 255, np.float32)]).astype(np.uint8), "RGBA")
        tile.putalpha(mask)
        self.img.alpha_composite(tile, (int(x0), int(y0)))

    @staticmethod
    def _depth(mask, blur):
        """How far into a shape each of its pixels is: 0 at the edge, rising to 1 about `blur`
        units in. Worked out at the saved size and scaled up, which is plenty for shading."""
        pad = int(math.ceil(blur * OUT * 1.5)) + 2
        small = mask.resize((max(1, mask.width // SS), max(1, mask.height // SS)), Image.BOX)
        padded = Image.new("L", (small.width + 2 * pad, small.height + 2 * pad), 0)
        padded.paste(small, (pad, pad))
        soft = padded.filter(ImageFilter.GaussianBlur(blur * OUT / 2))
        soft = soft.crop((pad, pad, pad + small.width, pad + small.height)).resize(mask.size, Image.BILINEAR)
        return np.clip((np.asarray(soft, np.float32) / 255 - 0.5) * 2, 0, 1)

    def stroke(self, points, width, colour=INK):
        """A line of even width with round ends."""
        px = [tuple(p) for p in np.rint(self.px(points)).astype(int).tolist()]
        w = max(1, round(width * OUT * SS))
        self.pen.line(px, fill=colour, width=w, joint="curve")
        for x, y in (px[0], px[-1]):
            self.pen.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=colour)

    def inside(self, shape, paint, opacity=1.0, area=None):
        """Runs paint(layer) and keeps only what falls inside the shape (all of it, with
        no shape), at the given opacity. With no shape, `area` (x0, y0, x1, y1, in units)
        says roughly where the painting goes, so that only that much is drawn."""
        if shape is not None:
            pts = self.px(shape) + self.box[:2]
        elif area is not None:
            pts = (np.array([area[:2], area[2:]], float) - (X0, Y0)) * (OUT * SS)
        else:
            pts = np.array([self.box[:2], self.box[2:]], float)
        lo, hi = pts.min(0), pts.max(0)
        box = (max(int(lo[0]) - 3, self.box[0]), max(int(lo[1]) - 3, self.box[1]),
               min(int(hi[0]) + 4, self.box[2]), min(int(hi[1]) + 4, self.box[3]))
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        layer = Canvas(box)
        paint(layer)
        if shape is None:
            mask = Image.new("L", layer.img.size, int(255 * opacity))
        else:
            mask = Image.new("L", layer.img.size, 0)
            self._fill(ImageDraw.Draw(mask), layer.px(shape), int(255 * opacity))
        layer.img.putalpha(ImageChops.multiply(layer.img.getchannel("A"), mask))
        self.img.alpha_composite(layer.img, (box[0] - self.box[0], box[1] - self.box[1]))

    def finish(self):
        """The drawing at its saved size."""
        # Averaged with each colour weighted by how solid it is, so that the empty space
        # round the edge does not darken it.
        return np.asarray(self.img.convert("RGBa").reduce(SS).convert("RGBA"))


def ramp(stops, t):
    """Colours along a run of (position, colour) stops, for an array of positions."""
    t = np.clip(t, stops[0][0], stops[-1][0])
    out = np.zeros(t.shape + (3,), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        u = np.clip((t - a) / max(b - a, 1e-6), 0, 1)[..., None]
        here = ((t >= a) & (t <= b))[..., None]
        out = np.where(here, np.array(ca, np.float32) + (np.array(cb, np.float32) - np.array(ca, np.float32)) * u, out)
    return out


def local(m):
    """A function turning positions in the frame (arrays of x and y, in units) back into the
    units of whatever `m` placed there."""
    inv = np.linalg.inv(m)
    return lambda x, y: (x * inv[0, 0] + y * inv[0, 1] + inv[0, 2], x * inv[1, 0] + y * inv[1, 1] + inv[1, 2])


# ---------------------------------------------------------------- the rig

DEFAULT = dict(eyes=("open", "open"),                        # the left eye (coral) and the right (teal): "open",
                                                             # "wide", "happy", "closed", "squint", "dizzy", or 0..1 shut
               look=(0.0, 0.0),                              # where the eyes look, in units right and down
               mouth="smile",                                # "smile", "open", "grin", "o", "cat", "flat", "wobble"
               arms=(26.0, 26.0), bend=(0.0, 0.0),           # degrees each arm is lifted from hanging straight down
               front=(False, False),                         # an arm drawn in front of the scissors, not behind it
               stiff=(0.0, 0.0),                             # for each arm, 1: it goes straight where it is put, no spring
               reach=(1.0, 1.0),                             # how far each arm stretches, as a cartoon's does
               legs=(REST, REST),                            # degrees each blade is swung out: the left leg (on the teal
                                                             # half) and the right (on the coral half)
               fore=(1.0, 1.0),                              # how much of its length each blade shows: less pointing at us
               splay=(0.0, 0.0),                             # degrees each blade alone turns out, pointing out towards us
               gleam=None,                                   # a streak of light along a blade: (blade, how far down, strength)
               nod=0.0,                                      # the loops tipped towards us, as in a bow: 0 upright, 0.3 well over
               cheeks=0.4,                                   # how pink its cheeks are
               props=(),                                     # paper and dust: (layer, kind, ...), see draw_props
               fx=(),                                        # sparkles, glints and snips: see draw_fx
               squash=0.0, lean=0.0, dx=0.0, dy=0.0)         # the whole mate; dy < 0 is up


def blade_sides(u, fore=1.0):
    """How far out the spine (negative) and the cutting edge of a blade are, `u` of the way
    from the pivot (0) to where its point starts to round off (1). Pointing out towards us,
    a blade widens a little towards its point, which is nearer."""
    near = 1 + 0.55 * (1 - fore) * u
    spine = -(TIP_R + (BLADE_W[0] - TIP_R) * (1 - u) ** 0.9 + 1.6 * np.sin(np.pi * u))
    edge = TIP_R + (BLADE_W[1] - TIP_R) * (1 - u)
    return spine * near, edge * near


def tip_r(fore):
    return TIP_R * (1 + 0.55 * (1 - fore))


def blade_outline(fore=1.0):
    """A blade in its half's own units: from just above the pivot, hidden by the plate, down
    to a rounded point, with the cutting edge on the right."""
    end = (BLADE - TIP_R) * fore
    u = np.linspace(0, 1, 40)
    spine, edge = blade_sides(u, fore)
    y = -12 + (end + 12) * u
    r = tip_r(fore)
    a = np.linspace(0, math.pi, 17)[1:-1]
    tip = np.stack([r * np.cos(a), end + r * np.sin(a)], 1)
    return np.concatenate([np.stack([edge, y], 1), tip, np.stack([spine, y], 1)[::-1]])


def rig(pose):
    """Where everything goes: the body (the pivot, leant over) and each half, as moves from
    their own units to the frame's. The blades stand on the floor: whichever point is lower
    touches it, unless the pose lifts it with `dy`."""
    lean = pose["lean"]
    left, right = pose["legs"]
    fl, fr = pose["fore"]

    sl, sr = pose["splay"]

    def reach(angle, fore):
        return (BLADE - TIP_R) * fore * math.cos(math.radians(angle)) + tip_r(fore)
    low = max(reach(lean + left + sl, fl), reach(right + sr - lean, fr))
    sq = pose["squash"]
    body = shift(pose["dx"], 0.0) @ stretch(1 + 0.7 * sq, 1 - sq) @ shift(0.0, pose["dy"] - low) @ turn(lean)
    teal = body @ turn(left)
    coral = body @ turn(-right) @ MIRROR
    tip = stretch(1.0, 1.0 - pose["nod"])               # the handles and loops, tipped towards us
    return {"body": body, "half": (coral, teal), "upper": (coral @ tip, teal @ tip),
            "blade": (coral @ turn(sr), teal @ turn(sl)), "fore": (fr, fl)}


def pivot(pose):
    """Where the pivot screw is in the frame."""
    return tuple(move(rig({**DEFAULT, **pose})["body"], [(0.0, 0.0)])[0])


def draw_blade(c, pose, g, i):
    """A blade, i = 0 the right leg (the coral half's) and 1 the left (the teal half's):
    polished steel, darker along its back, with a bright bevel along its cutting edge and a
    soft streak of reflected light across it."""
    m, fore = g["blade"][i], g["fore"][i]
    back = local(m)
    end = (BLADE - TIP_R) * fore
    gleam = pose["gleam"]
    gleam = (gleam[1], gleam[2]) if gleam and gleam[0] == i else None

    def colours(x, y):
        bx, by = back(x, y)
        u = np.clip(by / end, 0, 1)
        spine, edge = blade_sides(u, fore)
        v = (bx - (spine + edge) / 2) / ((edge - spine) / 2)
        rgb = ramp([(-1.2, STEEL[0]), (-0.74, STEEL[1]), (-0.52, STEEL[2]), (-0.3, STEEL[3]), (0.3, STEEL[4]),
                    (0.5, STEEL[2]), (0.6, STEEL[1]), (0.68, STEEL[4]), (0.86, STEEL[5]), (1.2, STEEL[5])], v)
        streak = np.exp(-((u - 0.36 + 0.16 * v) / 0.1) ** 2) * (v < 0.55) * 0.55
        if gleam:                                          # a polished gleam running down it
            streak = np.maximum(streak, np.exp(-((u - gleam[0] + 0.2 * v) / 0.07) ** 2) * gleam[1])
        return rgb + (255 - rgb) * np.clip(streak, 0, 1)[..., None]
    c.part([move(m, blade_outline(fore))], colours)


def stem_axis():
    """The handle's stem: from under the plate up to where it meets its loop."""
    foot = np.array(STEM_FOOT)
    join = np.array(LOOP) + move(turn(LOOP_TILT), [(-5.0, LOOP_RY - 8.0)])[0]
    return foot, join


def handle_outline():
    foot, join = stem_axis()
    d = (join - foot) / np.hypot(*(join - foot))
    n = np.array([-d[1], d[0]])
    stem = soften([foot + n * STEM_W[0], join + n * STEM_W[1], join - n * STEM_W[1], foot - n * STEM_W[0]], [6, 0, 0, 6])
    loop = move(shift(*LOOP) @ turn(LOOP_TILT), oval(0, 0, LOOP_RX, LOOP_RY, n=96))
    return [stem, loop]


def plastic(m, tone):
    """The colour of a glossy plastic handle at each position: its loop shaded round like a
    ring and its stem like a rod, lit from the upper left, with a crisp white shine."""
    back = local(m)
    lin = m[:2, :2]
    foot, join = stem_axis()
    length = float(np.hypot(*(join - foot)))
    d = (join - foot) / length
    n = np.array([-d[1], d[0]])
    ct, st = math.cos(math.radians(LOOP_TILT)), math.sin(math.radians(LOOP_TILT))
    am, bm = (LOOP_RX + HOLE_RX) / 2, (LOOP_RY + HOLE_RY) / 2
    shadow, base, light = (np.array(t, np.float32) for t in tone)

    def colour_at(x, y):
        bx, by = back(x, y)
        qx, qy = bx - LOOP[0], by - LOOP[1]
        lx, ly = qx * ct + qy * st, -qx * st + qy * ct          # in the loop's own (untilted) units
        r_out = np.sqrt((lx / LOOP_RX) ** 2 + (ly / LOOP_RY) ** 2)
        r_in = np.sqrt((lx / HOLE_RX) ** 2 + (ly / HOLE_RY) ** 2)
        u_ring = np.clip(2 * (r_in - 1) / np.maximum((r_in - 1) + (1 - r_out), 1e-3) - 1, -1, 1)
        gx, gy = lx / am ** 2, ly / bm ** 2
        g = np.maximum(np.hypot(gx, gy), 1e-6)
        gx, gy = gx / g, gy / g
        gx, gy = gx * ct - gy * st, gx * st + gy * ct          # back to the half's units
        px, py = bx - foot[0], by - foot[1]
        along = np.clip((px * d[0] + py * d[1]) / length, 0, 1)
        u_stem = np.clip((px * n[0] + py * n[1]) / (STEM_W[0] + (STEM_W[1] - STEM_W[0]) * along), -1, 1)
        w = np.clip((r_out - 0.96) / 0.12, 0, 1)                # 0 on the loop, 1 on the stem below it
        nx = (1 - w) * gx * u_ring + w * n[0] * u_stem
        ny = (1 - w) * gy * u_ring + w * n[1] * u_stem
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        wx, wy = lin[0, 0] * nx + lin[0, 1] * ny, lin[1, 0] * nx + lin[1, 1] * ny
        size = np.maximum(np.sqrt(wx * wx + wy * wy + nz * nz), 1e-6)
        wx, wy, wz = wx / size, wy / size, nz / size
        lit = np.clip(wx * LIGHT[0] + wy * LIGHT[1] + wz * LIGHT[2], 0, 1)
        rgb = ramp([(0.0, shadow * 0.86), (0.3, shadow), (0.62, base), (0.86, base), (1.0, light)], lit)
        spec = np.clip(wx * SHINE[0] + wy * SHINE[1] + wz * SHINE[2], 0, 1) ** 40
        crisp = np.clip((spec - 0.3) / 0.12, 0, 1)
        return rgb + (255 - rgb) * (0.92 * crisp)[..., None]
    return colour_at


def draw_handle(c, pose, g, i):
    m = g["upper"][i]
    c.part([move(m, s) for s in handle_outline()], plastic(m, (CORAL, TEAL)[i]))


def hole_place(g, i):
    return g["upper"][i] @ shift(*LOOP) @ turn(LOOP_TILT)


def draw_eye(c, pose, g, i):
    """The eye in a loop: a white eyeball filling the hole, in the shadow of the loop along
    its top, with a pupil that looks about and a lid in the colour of the loop."""
    place = hole_place(g, i)
    hole = move(place, oval(0, 0, HOLE_RX, HOLE_RY, n=72))
    c.fill(hole, INK)
    inner = inset(hole, LINE * 0.8)
    cx, cy = move(place, [(0.0, 0.0)])[0]
    tone = (CORAL, TEAL)[i]
    lid = mix(tone[1], tone[0], 0.25)
    state = pose["eyes"][i]
    side = -1 if i == 0 else 1
    ry = float(np.ptp(hole[:, 1])) / 2
    rx = float(np.ptp(hole[:, 0])) / 2

    def paint(layer):
        cover = oval(cx, cy, rx + 12, ry + 12)
        if state in ("closed", "happy", "squint"):
            layer.fill(cover, lid)
            lid_shine(layer)
            eye_line(layer, cx, cy + 1, side, state)
            return
        layer.fill(cover, EYE_SHADE)
        layer.fill(move(shift(0, 5.5), inset(hole, LINE * 0.8)), WHITE)
        if state == "dizzy":
            t = np.linspace(0, 3.2 * math.pi, 60)
            r = 13 * t / t[-1]
            layer.fill(ribbon(np.stack([cx + side * r * np.cos(t), cy + 2 + r * np.sin(t) * 1.1], 1), 3.0), INK)
            return
        shut = float(state) if isinstance(state, (int, float)) else 0.0
        if shut > 0.9:                                     # as good as shut: the line of a shut eye
            layer.fill(cover, lid)
            lid_shine(layer)
            eye_line(layer, cx, cy + 1, side, "closed")
            return
        wide = state == "wide"
        sx, sy = (0.86, 0.86) if wide else (1.0, 1.0)
        lx, ly = pose["look"]
        reach_x, reach_y = rx - PUPIL_RX * sx - 3.5, ry - PUPIL_RY * sy - 3.0
        k = math.hypot(lx / max(reach_x, 1), ly / max(reach_y, 1))
        if k > 1:
            lx, ly = lx / k, ly / k
        px, py = cx + lx, cy + 2.0 + ly
        layer.fill(oval(px, py, PUPIL_RX * sx, PUPIL_RY * sy), EYE)
        layer.fill(oval(px - 4.0 * sx, py - 5.0 * sy, 4.6 * sx, 4.0 * sy, tilt=-20), WHITE)
        layer.fill(oval(px + 4.0 * sx, py + 5.0 * sy, 1.9 * sx, 1.7 * sy), WHITE)
        if wide:
            layer.fill(oval(px + 5.0, py - 6.0, 1.4, 1.4), WHITE)
        if shut > 0.02:
            edge = cy - ry + 2 * ry * shut
            xs = np.linspace(cx - rx - 6, cx + rx + 6, 30)
            curve = np.stack([xs, edge + 4.0 * (1 - ((xs - cx) / (rx + 6)) ** 2)], 1)
            layer.fill(np.concatenate([curve, [(cx + rx + 6, cy - ry - 12), (cx - rx - 6, cy - ry - 12)]]), lid)
            lid_shine(layer, edge)
            layer.fill(ribbon(curve, 2.6), INK)

    def lid_shine(layer, until=None):
        # A soft sheen along the top of a lid, as on the loop round it.
        top = cy - ry * 0.55
        if until is not None and until < top + 4:
            return
        xs = np.linspace(cx - rx * 0.5, cx + rx * 0.2, 14)
        arc = np.stack([xs, top - 4 + 7 * ((xs - cx + rx * 0.15) / rx) ** 2], 1)
        layer.fill(ribbon(arc, 3.2 * np.sin(np.linspace(0.2, math.pi - 0.2, 14))), mix(lid, WHITE, 0.45))
    c.inside(inner, paint)


def eye_line(c, cx, cy, side, state):
    """The line of a shut eye: asleep, it curves down; happy, up (^ ^); squeezed, > <."""
    us = np.linspace(-1, 1, 25)
    rx, ry = 15.0, 12.0
    if state == "closed":
        line = [(cx + u * rx, cy - 1 + ry * 0.45 * (1 - u * u)) for u in us]
        c.fill(ribbon(line, [1.8 + 3.0 * math.sqrt(1 - u * u) for u in us]), INK)
    elif state == "happy":
        line = [(cx + u * rx, cy + 5 - ry * 0.85 * (1 - u * u) ** 0.85) for u in us]
        c.fill(ribbon(line, [2.2 + 3.4 * math.sqrt(1 - u * u) for u in us]), INK)
    else:
        line = [(cx - side * rx * 0.8, cy - ry * 0.65), (cx + side * rx * 0.7, cy), (cx - side * rx * 0.8, cy + ry * 0.65)]
        c.fill(ribbon(dense(line, 1.0, closed=False), 4.4), INK)


def draw_plate(c, pose, g):
    """The round steel plate at the pivot, the screw through it, the mouth above the screw
    and two pink cheeks."""
    teal = g["half"][1]
    cx, cy = move(teal, [(0.0, 0.0)])[0]
    plate = move(teal, oval(0, 0, HUB_R, n=96))

    def colours(x, y, depth):
        dx, dy = (x - cx) / HUB_R, (y - cy) / HUB_R
        t = np.clip(0.5 + 0.5 * (0.55 * dx + 0.85 * dy), 0, 1)
        rgb = ramp([(0.0, STEEL[5]), (0.3, STEEL[4]), (0.75, STEEL[3]), (1.0, STEEL[2])], t)
        rim = ((1 - depth) ** 2)[..., None]
        return rgb + (np.array(STEEL[1], np.float32) - rgb) * rim * 0.6
    c.part([plate], colours, edge=6)
    a = np.radians(np.linspace(200, 250, 16))
    arc = np.stack([cx + HUB_R * 0.72 * np.cos(a), cy + HUB_R * 0.72 * np.sin(a)], 1)
    c.fill(ribbon(arc, 4.2 * np.sin(np.linspace(0.15, math.pi - 0.15, 16)) ** 0.7), WHITE)
    # The screw, its slot turning with the teal half.
    screw = move(teal, oval(0, 0, SCREW_R, n=40))

    def screw_colours(x, y):
        return ramp([(0.0, STEEL[5]), (0.55, STEEL[3]), (1.3, STEEL[1])], np.hypot((x - cx) / SCREW_R + 0.35, (y - cy) / SCREW_R + 0.45))
    c.part([screw], screw_colours, line=2.4)
    c.stroke(move(teal @ turn(-35), [(-SCREW_R * 0.55, 0.0), (SCREW_R * 0.55, 0.0)]), 2.2, INK)
    # The face, upright with the body however the halves turn.
    body = g["body"]
    lx, ly = pose["look"]
    face = body @ shift(MOUTH[0] + 0.2 * lx, MOUTH[1] + 0.12 * ly)
    inner = inset(plate, LINE)
    if pose["cheeks"] > 0:
        def cheeks(layer):
            for side in (-1, 1):
                layer.fill(move(body, oval(side * CHEEKS[0] + 0.15 * lx, CHEEKS[1], CHEEK_RX, CHEEK_RY)), CHEEK)
        c.inside(inner, cheeks, pose["cheeks"])
    c.inside(inner, lambda layer: draw_mouth(layer, lambda p: move(face, p), pose["mouth"]))


def draw_mouth(c, local_, mouth):
    us = np.linspace(-1, 1, 25)
    if mouth == "smile":
        line = [(u * 11.5, 6.5 * (1 - u * u)) for u in us]
        c.fill(local_(ribbon(line, [1.6 + 2.2 * math.sqrt(1 - u * u) for u in us])), INK)
        return
    if mouth == "cat":                                      # :3, a w
        line = [(u * 12, 3.5 * abs(math.sin(math.pi * u)) + 1.5 * (1 - u * u)) for u in us]
        c.fill(local_(ribbon(line, 2.5)), INK)
        return
    if mouth == "flat":
        c.fill(local_(ribbon([(-8, 3), (8, 3)], 2.6)), INK)
        return
    if mouth == "wobble":                                   # a wavy line
        pts = [(u * 12.5, 3 + 2.4 * math.sin(3 * math.pi * u)) for u in us]
        c.fill(local_(ribbon(pts, 2.5)), INK)
        return
    if mouth == "o":
        c.fill(local_(oval(0, 6, 5.8, 7.2)), INK)
        c.fill(local_(oval(0, 6, 3.7, 5.0)), MOUTH_IN)
        return
    # Open: a D, flat along the top, with a tongue; "grin" is wider.
    hw, depth = (11.5, 13.0) if mouth == "open" else (14.5, 14.0)
    top = [(u * hw, -1 + 1.5 * (1 - u * u)) for u in us]
    bottom = [(u * hw * 0.98, -1 + depth * (1 - u * u) ** 0.65) for u in us[::-1]]
    lip = np.array(top + bottom[1:-1])
    c.fill(local_(lip), INK)
    c.fill(local_(inset(lip, 1.7)), MOUTH_IN)
    c.fill(local_(oval(1, depth * 0.68, hw * 0.55, depth * 0.28)), TONGUE)
    c.fill(local_(ribbon(dense([(-hw * 0.92, -0.5), (hw * 0.92, -0.5)], 1.0, closed=False), 2.2)), INK)


def shoulder(pose, side):
    """Where an arm comes out of its handle, in the body's units (from the pivot, before the
    lean): side -1 the left arm, on the coral half, and 1 the right, on the teal half."""
    left, right = pose["legs"]
    half = turn(left) if side > 0 else turn(-right) @ MIRROR
    return tuple(move(half @ stretch(1.0, 1.0 - pose["nod"]), [SHOULDER])[0])


def arm_line(side, lift, bend, start, length=ARM):
    """The middle of an arm from its shoulder to its wrist, and which way it heads along it:
    `lift` degrees from hanging straight down (outwards is positive), curving by `bend`."""
    n = 12
    theta = np.radians(lift + bend * np.linspace(0, 1, n))
    heading = np.stack([side * np.sin(theta), np.cos(theta)], 1)
    steps = (heading[:-1] + heading[1:]) / 2 * length / (n - 1)
    line = np.array(start, float) + np.concatenate([[(0.0, 0.0)], np.cumsum(steps, 0)])
    return line, heading


def arm_shapes(side, lift, bend, start, length=ARM):
    """The arm on one side (-1 left, 1 right): a stubby tube with a round hand."""
    line, heading = arm_line(side, lift, bend, start, length)
    along = np.gradient(line, axis=0)
    across = np.stack([-along[:, 1], along[:, 0]], 1)
    across /= np.maximum(np.hypot(across[:, 0], across[:, 1]), 1e-9)[:, None]
    tube = np.concatenate([line + across * ARM_R, (line - across * ARM_R)[::-1]])
    return [tube, oval(*line[0], ARM_R), oval(*(line[-1] + heading[-1] * 3), HAND_R)]


def hand(pose, side):
    """Where a hand is in the frame, with the arms where the pose puts them."""
    p = {**DEFAULT, **pose}
    a = 0 if side < 0 else 1
    line, heading = arm_line(side, p["arms"][a], p["bend"][a], shoulder(p, side), ARM * p["reach"][a])
    return tuple(move(rig(p)["body"], [line[-1] + heading[-1] * 3])[0])


def aim(pose, side, target, elbow=1.0):
    """The lift and bend that put a hand at `target` (in the frame), with the arm bent as much
    as it has to be to get there, its elbow out (1) or in (-1). Use it with `stiff`, so that
    the spring does not carry the hand off."""
    p = {**DEFAULT, **pose}
    a = 0 if side < 0 else 1
    length = ARM * p["reach"][a]
    tx, ty = move(np.linalg.inv(rig(p)["body"]), [target])[0]
    sx, sy = shoulder(p, side)
    d = math.hypot(tx - sx, ty - sy)

    def end(bend):
        line, heading = arm_line(side, 0.0, bend, (0.0, 0.0), length)
        return line[-1] + heading[-1] * 3
    bend = 0.0
    if d < float(np.hypot(*end(0.0))):
        lo, hi = 0.0, 170.0
        for _ in range(20):
            mid = (lo + hi) / 2
            if np.hypot(*end(-elbow * mid)) > d:
                lo = mid
            else:
                hi = mid
        bend = -elbow * (lo + hi) / 2
    hx, hy = end(bend)
    lift = math.degrees(math.atan2(side * (tx - sx), ty - sy) - math.atan2(side * hx, hy))
    if lift < -120:
        lift += 360
    elif lift > 240:
        lift -= 360
    return round(lift, 2), round(bend, 2)


def hold(pose, left=None, right=None, elbows=(1.0, 1.0), front=(True, True), weight=(1.0, 1.0)):
    """Puts the hands at `left` and `right` (in the frame; None leaves an arm be), each
    `weight` of the way from where it hangs, stiffly, so that it stays there."""
    arms_, bends, stiff, fronts = list(pose.get("arms", DEFAULT["arms"])), list(pose.get("bend", DEFAULT["bend"])), \
        list(pose.get("stiff", DEFAULT["stiff"])), list(pose.get("front", DEFAULT["front"]))
    for a, (side, target) in enumerate(((-1, left), (1, right))):
        if target is None or weight[a] <= 0:
            continue
        if weight[a] < 1:
            rest = hand({**pose, "arms": tuple(arms_), "bend": tuple(bends)}, side)
            target = (rest[0] + (target[0] - rest[0]) * weight[a], rest[1] + (target[1] - rest[1]) * weight[a])
        arms_[a], bends[a] = aim(pose, side, target, elbows[a])
        stiff[a] = min(1.0, weight[a] * 1.5)
        fronts[a] = fronts[a] or (front[a] and weight[a] > 0.05)
    return {**pose, "arms": tuple(arms_), "bend": tuple(bends), "stiff": tuple(stiff), "front": tuple(fronts)}


def arms(pose, g):
    """Both arms, each as (whether it is drawn in front of the scissors, its shapes)."""
    out = []
    for a, side in enumerate((-1, 1)):
        lift, bend = pose["arms"][a], pose["bend"][a]
        front = pose["front"][a] or lift < -4 or lift + 0.5 * bend > 172
        shapes = arm_shapes(side, lift, bend, shoulder(pose, side), ARM * pose["reach"][a])
        out.append((front, [move(g["body"], s) for s in shapes]))
    return out


def draw_arm(c, shapes):
    """A stubby steel arm with a round hand, shaded round like a tube."""
    def colours(x, y, depth):
        return ramp([(0.0, STEEL[1]), (0.45, STEEL[3]), (0.8, STEEL[4]), (1.0, STEEL[5])], depth)
    c.part(shapes, colours, edge=7)


# ---------------------------------------------------------------- paper, dust and sparkles

SHEET_W, SHEET_H = 84.0, 62.0             # the sheet of coloured paper it cuts into confetti
SHEET_BANDS = PAPERS                      # its stripes, top to bottom
DOLL_W = 46.0                             # a paper doll, from hand to hand
PAPER_LINE = 2.3                          # the edge round paper, thinner than round Scissors


def rnd(i, k=0):
    """A number from 0 to 1 that is always the same for the same i and k."""
    return (math.sin(i * 127.1 + k * 311.7 + 1.3) * 43758.5453) % 1.0


def doll_shapes(stage=3):
    """A paper doll in its own units, as it is cut from a folded strip: its hands at
    (-DOLL_W / 2, 0) and (DOLL_W / 2, 0), its head up and its feet down. With `stage` below 3
    it is not cut out yet: 0 the plain strip, 1 cut round the head, 2 under the arms."""
    k = DOLL_W / 44.0
    h = 22.0

    def part(points, cuts):
        return soften(np.asarray(points, float), cuts) * k
    if stage < 1:
        return [part([(-h, -22.0), (h, -22.0), (h, 35.0), (-h, 35.0)], 3)]
    head = oval(0, -12.5 * k, 8.8 * k, 8.8 * k, n=32)
    bar = part([(-h, -4.5), (h, -4.5), (h, 4.5), (-h, 4.5)], 3.5)
    if stage < 2:
        return [head, bar, part([(-h, -4.5), (h, -4.5), (h, 35.0), (-h, 35.0)], [0, 0, 3, 3])]
    dress = part([(-7.5, -6.0), (7.5, -6.0), (15.5, 21.0), (-15.5, 21.0)], [3, 3, 4, 4])
    if stage < 3:
        return [head, bar, dress, part([(-9.5, 17.0), (9.5, 17.0), (9.0, 35.0), (-9.0, 35.0)], [0, 0, 3, 3])]
    return [head, bar, dress, part([(-9.5, 17.0), (-2.4, 17.0), (-2.8, 35.0), (-9.0, 35.0)], [0, 0, 3, 3]),
            part([(2.4, 17.0), (9.5, 17.0), (9.0, 35.0), (2.8, 35.0)], [0, 0, 3, 3])]


def chain_panels(points, stage):
    """The dolls of a chain whose hands are at `points`: for each, how it is placed, how
    squeezed it looks (turned away from us) and its shapes in the frame."""
    pts = np.asarray(points, float)
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = b - a
        span = float(np.hypot(*d))
        if span < 0.6:
            continue
        angle = math.degrees(math.atan2(d[1], d[0]))
        if d[0] < 0:                                       # folded back behind the one before
            angle -= 180
        place = shift(*((a + b) / 2)) @ turn(angle) @ stretch(span / DOLL_W, 1)
        out.append((place, span / DOLL_W, [move(place, s) for s in doll_shapes(stage)], d[0] < 0))
    return out


def draw_chain(c, points, stage, alpha, face=True):
    """A chain of paper dolls holding hands, cut from one strip. A doll folded back behind
    the one before is drawn behind it, a shade darker, as the folded strip's layers are; the
    rest are cut from one piece, so where their hands join there is no line."""
    panels = chain_panels(points, stage)
    if not panels:
        return
    allpts = np.concatenate([np.concatenate(p[2]) for p in panels])
    lo, hi = allpts.min(0) - 12, allpts.max(0) + 12

    def paint(layer):
        folded = [p for p in panels if p[3]]
        for k, (place, squeeze, shapes, _) in reversed(list(enumerate(folded))):
            off = np.array([2.4, -2.4]) * (k + 1)               # each layer of the fold a little further back
            layer.part([s + off for s in shapes], mix(PAPER, PAPER_SHADE, 0.5 + 0.3 * k / max(len(folded), 1)), line=PAPER_LINE)
        open_ = [p for p in panels if not p[3]]
        if open_:
            layer.part([s for p in open_ for s in p[2]], PAPER, line=PAPER_LINE)
            for place, squeeze, shapes, _ in open_:
                if squeeze < 0.97:                          # turned a little away from us: in shade
                    for s in shapes:
                        layer.fill(inset(s, PAPER_LINE), mix(PAPER, PAPER_SHADE, min(1.0, (1 - squeeze) * 1.6)))
        if face and stage >= 3:
            for place, squeeze, shapes, back in panels:
                if back or squeeze < 0.55:
                    continue
                pen = mix(PAPER, INK, 0.75)
                k = DOLL_W / 44.0
                for side in (-1, 1):
                    layer.fill(move(place, oval(side * 3.3 * k, -13.5 * k, 1.35, 1.6, n=12)), pen)
                us = np.linspace(-1, 1, 9)
                layer.fill(move(place, ribbon([(u * 3.4 * k, (-9.4 + 1.4 * (1 - u * u)) * k) for u in us], 1.1)), pen)
    c.inside(None, paint, alpha, area=(*lo, *hi))


def sheet_shape(cut):
    """The sheet of coloured paper with its top edge along y = 0, `cut` of it left: snipped
    across the bottom in a zigzag."""
    w, h = SHEET_W / 2, SHEET_H * cut
    if cut > 0.995:
        return soften([(-w, 0.0), (w, 0.0), (w, h), (-w, h)], 2.5)
    xs = np.linspace(w, -w, 11)
    zig = np.stack([xs, h + np.where(np.arange(11) % 2 == 1, -2.6, 1.4)], 1)
    return np.concatenate([soften([(-w, 0.0), (w, 0.0), (w, h - 2)], [2.5, 2.5, 0])[:-1], zig])


def draw_sheet(c, x, y, angle, cut, alpha):
    if cut <= 0.02:
        return
    place = shift(x, y) @ turn(angle)
    shape = move(place, sheet_shape(cut))
    lo, hi = shape.min(0) - 4, shape.max(0) + 4

    def paint(layer):
        layer.part([shape], SHEET_BANDS[0], line=PAPER_LINE)

        def bands(inner):
            band = SHEET_H / len(SHEET_BANDS)
            for k, colour in enumerate(SHEET_BANDS):
                inner.fill(move(place, [(-60, k * band), (60, k * band), (60, (k + 1) * band), (-60, (k + 1) * band)]), colour)
            # A soft sheen across the paper, and a crease where it was folded in its packet.
            sheen = move(place, [(-60, 0), (-28, 0), (-48, 70), (-60, 70)])
            crease = move(place, ribbon([(4, -2), (-2, 70)], 1.4))
            inner.inside(None, lambda glaze: glaze.fill(sheen, WHITE), 0.18, area=(*sheen.min(0), *sheen.max(0)))
            inner.inside(None, lambda glaze: glaze.fill(crease, WHITE), 0.3, area=(*crease.min(0), *crease.max(0)))
        layer.inside(inset(shape, PAPER_LINE), bands)
    c.inside(None, paint, alpha, area=(*lo, *hi))


def confetti_shape(x, y, size, angle, flip):
    w = size * max(abs(math.cos(flip)), 0.16)
    h = size * 0.62
    return move(shift(x, y) @ turn(angle), [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])


def draw_props(c, pose, layer):
    """Paper and dust, each `(layer, kind, ...)`. The layer says what it is drawn over:
    "back" behind Scissors, "mid" between its back blade and the rest of it (so a blade can
    cut through it), "front" in front of it but behind an arm reaching in front, and "top"
    over everything. The kinds:
        ("sheet", x, y, angle, cut, opacity)          the striped sheet, its top edge at (x, y)
        ("chain", points, stage, opacity)             paper dolls holding hands at the points
        ("confetti", x, y, size, angle, flip, colour, opacity)
        ("scrap", x, y, size, angle, opacity)         a trimming of white paper
        ("puff", x, y, radius, opacity, seed)         a puff of dust"""
    for item in pose["props"]:
        if item[0] != layer:
            continue
        kind, args = item[1], item[2:]
        if kind == "sheet":
            draw_sheet(c, *args)
        elif kind == "chain":
            draw_chain(c, *args)
        elif kind == "confetti":
            x, y, size, angle, flip, colour, alpha = args
            if alpha <= 0.02 or size < 1:
                continue
            shape = confetti_shape(x, y, size, angle, flip)

            def paint(layer_, shape=shape, colour=colour):
                layer_.fill(inset(shape, -1.2), mix(colour, INK, 0.55))
                layer_.fill(shape, colour)
            c.inside(None, paint, alpha, area=(x - size, y - size, x + size, y + size))
        elif kind == "scrap":
            x, y, size, angle, alpha = args
            if alpha <= 0.02:
                continue
            shape = move(shift(x, y) @ turn(angle), soften([(-size, -size * 0.3), (size, -size * 0.45), (size * 0.1, size * 0.5)], 1.2))
            c.inside(None, lambda layer_, shape=shape: layer_.part([shape], PAPER, line=1.7), alpha,
                     area=(x - size - 3, y - size - 3, x + size + 3, y + size + 3))
        elif kind == "puff":
            x, y, r, alpha, seed = args
            if alpha <= 0.02 or r < 2:
                continue
            blobs = [oval(x, y - r * 0.15, r * 0.62, r * 0.55, n=28)]
            for k in range(5):
                a = math.pi * (0.1 + 0.2 * k) + 0.3 * rnd(seed, k)
                blobs.append(oval(x - r * 0.62 * math.cos(a), y - r * 0.34 * math.sin(a), r * (0.36 + 0.12 * rnd(seed, k + 5)), n=24))
            c.inside(None, lambda layer_, blobs=blobs: layer_.part(blobs, DUST, line=2.0, ink=DUST_EDGE), alpha,
                     area=(x - r * 1.2, y - r * 1.1, x + r * 1.2, y + r * 0.8))


def draw_fx(c, fx):
    """Sparkles and snips, over everything: ("spark", x, y, size, angle) a golden twinkle,
    ("colour-spark", x, y, size, angle, (r, g, b)) one in a colour, ("glint", x, y, size,
    angle) the white glint of polished steel, and ("snip", x, y, size, angle, opacity), a glint
    with little lines standing out from it, for a snip."""
    for kind, *args in fx:
        if kind == "spark":
            x, y, size, angle = args
            if size < 1:
                continue
            c.fill(star(x, y, size + 2.2, angle, 0.3), SPARK_EDGE)
            c.fill(star(x, y, size, angle, 0.22), SPARK)
        elif kind == "colour-spark":
            x, y, size, angle, colour = args
            if size < 1:
                continue
            c.fill(star(x, y, size + 2.2, angle, 0.3), mix(colour, INK, 0.45))
            c.fill(star(x, y, size, angle, 0.22), mix(colour, WHITE, 0.35))
        elif kind == "glint":
            x, y, size, angle = args
            if size < 1:
                continue
            c.fill(star(x, y, size + 2.0, angle, 0.26), GLINT_EDGE)
            c.fill(star(x, y, size, angle, 0.18), GLINT)
        elif kind == "snip":
            x, y, size, angle, alpha = args
            if size < 1 or alpha <= 0.02:
                continue

            def paint(layer, x=x, y=y, size=size, angle=angle):
                layer.fill(star(x, y, size + 2.0, 45, 0.26), GLINT_EDGE)
                layer.fill(star(x, y, size, 45, 0.18), GLINT)
                for k in (-1, 0, 1):
                    a = math.radians(angle + 38 * k)
                    r0, r1 = size * 1.0 + 3, size * 1.0 + 3 + size * (0.75 if k else 0.95)
                    line = [(x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a))]
                    layer.stroke(line, 4.4, GLINT_EDGE)
                    layer.stroke(line, 1.8, GLINT)
            reach = size * 2.2 + 8
            c.inside(None, paint, alpha, area=(x - reach, y - reach, x + reach, y + reach))


def render(pose):
    """The pose, drawn."""
    pose = {**DEFAULT, **pose}
    c = Canvas()
    g = rig(pose)
    draw_props(c, pose, "back")
    limbs = arms(pose, g)
    for front, shapes in limbs:
        if not front:
            draw_arm(c, shapes)
    draw_blade(c, pose, g, 0)
    draw_props(c, pose, "mid")
    draw_handle(c, pose, g, 0)
    draw_eye(c, pose, g, 0)
    draw_handle(c, pose, g, 1)
    draw_eye(c, pose, g, 1)
    draw_blade(c, pose, g, 1)
    draw_plate(c, pose, g)
    draw_props(c, pose, "front")
    for front, shapes in limbs:
        if front:
            draw_arm(c, shapes)
    draw_props(c, pose, "top")
    draw_fx(c, pose["fx"])
    return c.finish()


def _render_job(job):
    density, pose = job
    use_density(density)
    return render(pose)


def render_all(poses, density):
    """Every pose, drawn, sharing the work out over every processor there is. Each frame is
    drawn on its own, so the result is the same however it is shared out."""
    jobs = [(density, p) for p in poses]
    workers = min(os.cpu_count() or 1, len(jobs))
    if workers > 1:
        with Pool(workers) as pool:
            return pool.map(_render_job, jobs, chunksize=1)
    return [_render_job(j) for j in jobs]


# ---------------------------------------------------------------- movement

ARM_HZ, ARM_DAMPING = 3.6, 0.45         # how fast an arm swings back, and how soon it settles
ARM_PUSH = 0.6                          # how hard the body's movement throws the arms about


def animate(clip, seconds, fps, step=1 / 500):
    """Samples clip(t) through one turn of the loop and lets the arms swing, and returns the
    frames as (pose, milliseconds)."""
    n = int(round(seconds / step))
    poses = [{**DEFAULT, **clip(i * step)} for i in range(n)]
    lifts = np.array([p["arms"] for p in poses], np.float64)
    targets = lifts.copy()
    stiff = np.array([p["stiff"] for p in poses], np.float64)
    omega = 2 * math.pi * ARM_HZ
    blur = np.exp(-0.5 * (np.arange(-24, 25) * step / 0.012) ** 2)
    blur /= blur.sum()

    def smoothed(a):
        return np.stack([np.convolve(np.tile(a[:, k], 3), blur, "same")[n:2 * n] for k in range(a.shape[1])], 1)

    for a, side in enumerate((-1, 1)):
        root = np.array([move(rig(p)["body"], [shoulder(p, side)])[0] for p in poses])
        acc = smoothed((np.roll(root, -1, 0) - 2 * root + np.roll(root, 1, 0)) / step ** 2)
        target = np.radians(targets[:, a])
        angle, speed = target[0], 0.0
        for _ in range(3):
            for i in range(n):
                lifting = (side * math.cos(angle), -math.sin(angle))
                push = -(acc[i, 0] * lifting[0] + acc[i, 1] * lifting[1]) / ARM * ARM_PUSH
                speed += (-omega * omega * (angle - target[i]) - 2 * ARM_DAMPING * omega * speed + push) * step
                angle += speed * step
                lifts[i, a] = math.degrees(angle)
    # An arm put somewhere on purpose (holding something) goes exactly there.
    lifts = lifts * (1 - stiff) + targets * stiff

    every = int(round(1 / fps / step))
    assert abs(every * step - 1 / fps) < 1e-9, "the frame rate has to divide the sampling rate, or the loop drifts"
    frames, ms = [], round(1000 / fps)
    for i in range(0, n, every):
        frames.append(({**poses[i], "arms": (round(float(lifts[i, 0]), 1), round(float(lifts[i, 1]), 1))}, ms))
    return frames


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease(t, a=0.0, b=1.0):
    """0 before a, 1 after b, gliding between."""
    return smooth((t - a) / (b - a))


def bump(t, start, rise, hold_, fall):
    """0, gliding up to 1 over `rise`, staying for `hold_`, gliding back over `fall`."""
    return ease(t, start, start + rise) * (1 - ease(t, start + rise + hold_, start + rise + hold_ + fall))


def blink(t, at):
    """The eyes for a blink that starts at `at`: quick to shut, a little slower to open."""
    for until, lids in ((0.05, 0.6), (0.15, 1.0), (0.20, 0.65)):
        if at <= t < at + until:
            return (lids, lids)
    return None


def snip(t, at, close=0.07, back=0.15, settle=0.14):
    """How far shut a quick snip that starts at `at` has the blades: 0 as they were, 1 shut.
    They snap shut, and spring back a little wider than they were (below 0) before settling."""
    u = t - at
    if u <= 0:
        return 0.0
    if u < close:
        return (u / close) ** 2
    u -= close
    if u < back:
        return 1 - 1.3 * smooth(u / back)
    u -= back
    if u < settle:
        return -0.3 * (1 - smooth(u / settle))
    return 0.0


def flutter(i, age, x0, y0, vx, vy, fall=80.0, drag=4.0, sway=7.0):
    """Where a scrap of paper is `age` seconds after it was let go at (x0, y0) at (vx, vy) a
    second: slowed by the air until it drifts down at `fall` a second, swaying as it goes."""
    e = (1 - math.exp(-drag * age)) / drag
    x = x0 + vx * e + sway * math.sin(7.0 * age + 6.0 * rnd(i, 3)) * min(age * 3, 1.0)
    y = y0 + (vy - fall) * e + fall * age
    return x, y


OPEN, WIDE, HAPPY, CLOSED, SQUINT = ("open", "open"), ("wide", "wide"), ("happy", "happy"), ("closed", "closed"), \
    ("squint", "squint")
PIVOT_Y = float(move(rig(DEFAULT)["body"], [(0.0, 0.0)])[0][1])     # the pivot, standing about
LOOPS_TOP = PIVOT_Y + LOOP[1] - LOOP_RY                              # roughly the top of its loops, standing


def on_blade(pose, i, f, out=0.0):
    """A point `f` of the way down blade i (0 the right leg, 1 the left) from the pivot to its
    point, `out` units towards its back."""
    g = rig({**DEFAULT, **pose})
    return tuple(move(g["blade"][i], [(-out, f * (BLADE - TIP_R) * g["fore"][i])])[0])


def snip_fx(t, at, x, y, angle, size=11.0):
    """The glint and lines of a snip that shuts at `at`, at (x, y)."""
    u = (t - at) / 0.16
    if not 0 <= u <= 1:
        return ()
    return (("snip", round(x, 1), round(y, 1), round(size * (0.55 + 0.45 * math.sin(math.pi * min(1.0, u * 1.6))), 1),
             angle, round(1 - ease(u, 0.55, 1.0), 2)),)


def burst(t, start, length, centre_, spread, count=8, size=12.0, seed=0.0, colours=None):
    """A burst of sparkles thrown out from a point, growing and fading."""
    u = (t - start) / length
    if not 0 <= u <= 1:
        return ()
    out = []
    for i in range(count):
        a = 2 * math.pi * (i / count) + seed
        r = spread * (0.3 + 0.7 * u ** 0.55) * (0.8 + 0.2 * math.sin(3.1 * i + seed))
        s = size * math.sin(math.pi * min(1.0, u * 1.25)) * (0.7 + 0.3 * math.cos(2.3 * i))
        x, y = centre_[0] + r * math.cos(a), centre_[1] + r * math.sin(a) + 30 * u * u
        if colours:
            out.append(("colour-spark", round(x, 1), round(y, 1), round(s, 1), round(30 * u + 15 * i), colours[i % len(colours)]))
        else:
            out.append(("spark", round(x, 1), round(y, 1), round(s, 1), round(30 * u + 15 * i)))
    return tuple(out)


def dust(t, at, x, y, size=1.0, seed=0, layer="back", spread=1.0, length=0.42):
    """Two puffs of dust kicked up either side of (x, y) when it lands at `at`."""
    u = (t - at) / length
    if not 0 <= u <= 1:
        return ()
    r = size * (9 + 13 * u ** 0.6)
    alpha = round(0.95 * (1 - u) ** 1.4, 2)
    return tuple((layer, "puff", round(x + side * spread * (12 + 26 * u ** 0.7), 1), round(y - 4 - 8 * u, 1), round(r, 1), alpha, seed + k)
                 for k, side in enumerate((-1, 1)))


def feet(xl, yl, xr, yr, lean=0.0):
    """The pose of the legs, and where the pivot must be, for the points of the blades to be
    at these places: x along the floor, and y lifted off it (up negative)."""
    reach = BLADE - TIP_R
    a, b = np.array([xl, yl - TIP_R]), np.array([xr, yr - TIP_R])
    mid, d = (a + b) / 2, float(np.hypot(*(b - a)))
    up = np.array([(b - a)[1], -(b - a)[0]]) / max(d, 1e-9)
    if up[1] > 0:
        up = -up
    p = mid + up * math.sqrt(max(reach * reach - d * d / 4, 0.0))
    left = math.degrees(math.atan2(-(a[0] - p[0]), a[1] - p[1]))
    right = math.degrees(math.atan2(b[0] - p[0], b[1] - p[1]))
    return dict(legs=(round(left - lean, 2), round(right + lean, 2)), lean=lean, dx=round(float(p[0]), 2))


# ---------------------------------------------------------------- the clips

def idle(t):
    """Stands on its points, blinking. It looks about, gives a happy little double snip, and
    polishes a blade with one hand until it gleams."""
    eyes = blink(t, 0.55) or blink(t, 2.3) or blink(t, 5.62) or OPEN
    right = bump(t, 0.9, 0.22, 0.55, 0.22)
    left = bump(t, 1.85, 0.22, 0.4, 0.22)
    look = (8 * right - 9 * left, 1.5 - 2.5 * left)
    shut = snip(t, 2.8) + snip(t, 3.12)
    joy = bump(t, 2.7, 0.1, 0.75, 0.25)
    a = REST * (1 - shut)
    pose = dict(eyes=eyes, look=look, legs=(a, a), lean=1.2 * right - 1.2 * left, mouth="smile",
                arms=(26 + 44 * joy, 26 + 44 * joy), dy=-6 * max(shut, 0.0) * joy,
                squash=0.006 * math.sin(2 * math.pi * 3 * t / 6.0))
    if joy > 0.3:
        pose.update(eyes=HAPPY, mouth="grin")
    fx = snip_fx(t, 2.87, -38, -62, 200, size=14) + snip_fx(t, 3.19, 38, -62, -20, size=14)
    # Polishing the right blade with the right hand: it lifts that blade a little, reaches
    # down, rubs it three times, and the blade gleams.
    rub = bump(t, 3.75, 0.3, 1.05, 0.3)
    if rub > 0:
        stroke = math.sin(2 * math.pi * (t - 4.05) / 0.34) * ease(t, 4.0, 4.12) * (1 - ease(t, 4.95, 5.07))
        pose.update(legs=(REST, REST + 5 * rub), reach=(1.0, 1.0 + 0.3 * rub), look=(look[0] + 5 * rub, look[1] + 10 * rub),
                    lean=pose["lean"] + 2.0 * rub, mouth="smile" if t < 4.05 or t > 5.1 else "cat")
        pose = hold(pose, right=on_blade(pose, 0, 0.33 + 0.08 * stroke, out=8.0), weight=(0.0, rub))
        if 4.1 < t < 5.0 and (t - 4.1) % 0.34 < 0.12:
            k = int((t - 4.1) / 0.34)
            x, y = on_blade(pose, 0, 0.52 + 0.08 * k, out=-2.0)
            fx += (("glint", round(x, 1), round(y, 1), round(6.5 * math.sin(math.pi * ((t - 4.1) % 0.34) / 0.12), 1), 15),)
    shine = bump(t, 5.05, 0.06, 0.16, 0.28)
    if shine > 0:
        pose["gleam"] = (0, round(0.1 + 0.9 * ease(t, 5.02, 5.3), 3), round(0.85 * shine, 2))
        x, y = on_blade(pose, 0, 0.6, out=-1.0)
        fx += (("glint", round(x, 1), round(y, 1), round(19 * shine, 1), round(10 + 60 * (t - 5.05), 1)),
               ("glint", round(x + 24, 1), round(y - 26, 1), round(8 * shine, 1), 30),
               ("glint", round(x - 14, 1), round(y + 30, 1), round(6 * shine, 1), 0))
        pose.update(eyes=HAPPY, mouth="grin")
    pose["fx"] = fx
    return pose


STRIDE = 36.0                           # how far each point moves in half a step: the app walks it 0.55 of its height a second
NEAR = 5.0                              # half the gap between the points as they snip together


def walk(t):
    """A snip-snip stride: the front blade swings forward as the scissors opens, and the back
    one is brought up to it as it snips shut, the arms swinging."""
    u = (t % 0.5) / 0.5
    k = (u % 0.5) / 0.5
    swing = smooth(k)
    if u < 0.5:                                            # the right point steps out
        xl, xr, yl, yr = -(NEAR + STRIDE * k), NEAR + STRIDE * swing, 0.0, -11 * math.sin(math.pi * k)
    else:                                                  # the left one is brought up to it
        xl, xr, yl, yr = -(NEAR + STRIDE) + STRIDE * swing, NEAR + STRIDE * (1 - k), -11 * math.sin(math.pi * k), 0.0
    pose = feet(xl, yl, xr, yr, lean=2.0)
    s = math.sin(2 * math.pi * u)
    pose.update(look=(7.0, 0.0), arms=(32 + 16 * s, 32 - 16 * s), squash=0.02 * math.cos(2 * math.pi * u))
    return pose


def sitting(t):
    """Sat down with its blades out in front of it like legs, swinging them, and blinking."""
    eyes = blink(t, 1.2) or blink(t, 3.75) or OPEN
    swing = math.sin(2 * math.pi * t / 1.25)
    up_l, up_r = max(swing, 0.0), max(-swing, 0.0)
    return dict(eyes=eyes, fore=(SEAT * (1 - 0.3 * up_l), SEAT * (1 - 0.3 * up_r)),
                splay=(14 + 5 * swing, 14 - 5 * swing), arms=(38.0, 38.0),
                look=(3 * math.sin(2 * math.pi * t / 5.0), 3.0),
                mouth="cat" if 2.1 < t < 3.2 else "smile", lean=1.2 * math.sin(2 * math.pi * t / 5.0))


def asleep(t):
    """Shut, and asleep on its points, leaning over; the app adds the breathing and the Zs."""
    breath = math.sin(2 * math.pi * t / 4.0)
    lean = 9.0 + 0.8 * breath
    return dict(eyes=CLOSED, mouth="o" if breath > 0.35 else "smile", legs=(0.4, 0.4), lean=lean,
                dx=(BLADE - TIP_R) * math.sin(math.radians(lean)), arms=(12.0 + 2 * breath, 20.0 + 2 * breath),
                look=(0.0, 3.0), cheeks=0.55)


def snip_step(t):
    """Shown during every built-in dance move, which adds its own body motion: snipping shut
    and open again on every beat, arms up, a big grin."""
    p = (t % 0.5) / 0.5
    shut = (2 * p - 1) ** 8                                # 1 on the beat, quickly open again
    a = REST + 11 - (REST + 10.5) * shut
    wave = math.sin(2 * math.pi * t)
    fx = ()
    for beat, side in ((0.0, -1), (0.5, 1), (1.0, -1)):     # the beat at 1.0 is the next time round's first
        fx += snip_fx(t, beat - 0.02, side * 40, -62, 200 if side < 0 else -20, size=13)
    eyes = HAPPY if p < 0.14 or p > 0.94 else OPEN        # each snip is a blink of joy
    return dict(eyes=eyes, look=(4.0, -3.0), mouth="grin", legs=(a, a), arms=(114 + 14 * wave, 114 - 14 * wave),
                front=(True, True), squash=0.035 * shut, fx=fx)


def glide(t, path):
    """Where something is at time t along a path of (time, (x, y), angle) stops, gliding from
    one to the next."""
    if t <= path[0][0]:
        return path[0][1], path[0][2]
    for (t0, p0, a0), (t1, p1, a1) in zip(path, path[1:]):
        if t <= t1:
            u = ease(t, t0, t1)
            return (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u), a0 + (a1 - a0) * u
    return path[-1][1], path[-1][2]


# Paper is held up beside Scissors in front of it. The sheet of Confetti Cut is cut between
# its blades, behind the front one; the folded strip of Paper Chain stays in front of them,
# so that the doll can be seen as it is cut out. Paper goes from in front of Scissors to
# between its blades (and comes out from behind it) beside its right hip, where it covers
# nothing of Scissors, so that nothing jumps in front of anything.

# Confetti Cut: four beats.
CUTS = [0.46 + 0.09 * k for k in range(6)]              # the snips, each shutting 0.04 later
FLING = 1.08                                            # when it flings the confetti up
SHEET_UP = (70.0, -62.0, -16.0)                         # held up: the sheet's top left corner from the pivot, and its tilt
SHEET_HIP = (40.0, 14.0, 0.0)                           # beside its right hip
SHEET_CUT = (-SHEET_W / 2, 30.0, 0.0)                   # between its blades
SHEET_PATH = [(0.2, SHEET_UP), (0.31, SHEET_HIP), (0.44, SHEET_CUT)]
NEW_SHEET_PATH = [(1.6, (-12.0, -6.0, 0.0)), (1.8, SHEET_HIP), (2.0, SHEET_UP)]


def sheet_at(t, pv):
    """The sheet: (top left corner x, y, tilt, how much is left, layer), or None once it is
    all confetti."""
    if t >= NEW_SHEET_PATH[0][0]:
        path, cut = NEW_SHEET_PATH, 1.0
        layer = "back" if t < NEW_SHEET_PATH[1][0] else "front"
    else:
        done = sum(t >= at + 0.04 for at in CUTS)
        if done == len(CUTS):
            return None
        path, cut = SHEET_PATH, 1 - done / len(CUTS)
        layer = "front" if t < SHEET_PATH[1][0] else "mid"
    (x, y), tilt = glide(t, [(when, (px, py), a) for when, (px, py, a) in path])
    if t < 0.2:                                            # waved a little, held up
        y -= 5 * math.sin(math.pi * t / 0.2)
    return pv[0] + x, pv[1] + y, tilt, cut, layer


def corner(sheet, along, down=3.0):
    """A point `along` the top edge of the sheet from its left corner (and a little down)."""
    x, y, tilt = sheet[:3]
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return x + along * c - down * s, y + along * s + down * c


def confetti_cut(t):
    """Four beats. It holds up a sheet of coloured paper, snips it to pieces in a flurry,
    and flings the confetti up to rain down; then it brings out another sheet."""
    pose = dict(eyes=OPEN, mouth="smile", look=(6.0, -2.0), reach=(1.12, 1.2))
    shut = sum(snip(t, at, close=0.04, back=0.04, settle=0.02) for at in CUTS)
    crouch = bump(t, 0.94, 0.1, 0.02, 0.04)
    hop = math.sin(math.pi * min(max((t - FLING) / 0.32, 0.0), 1.0))
    landing = bump(t, FLING + 0.32, 0.04, 0.02, 0.14)
    a = REST + 5 * bump(t, 0.36, 0.08, 0.52, 0.06) - (REST + 5) * min(shut, 1.0)
    if t >= FLING:
        a = REST + 7 * hop
    pose.update(legs=(a, a), dy=-34 * hop, squash=0.1 * crouch + 0.07 * landing - 0.05 * hop)
    pv = pivot(pose)
    sheet = sheet_at(t, pv)
    props, fx = [], []
    if sheet is not None:
        x, y, tilt, cut, layer = sheet
        top = corner(sheet, SHEET_W / 2, 0.0)
        props.append((layer, "sheet", round(top[0], 2), round(top[1], 2), round(tilt, 2), round(cut, 3), 1.0))
        if t < 1.0:                                        # held up, then in both hands to cut
            regrip = ease(t, 0.31, 0.44)
            pose = hold(pose, left=corner(sheet, 7), right=corner(sheet, 7 + (SHEET_W - 14) * regrip),
                        weight=(ease(t, 0.33, 0.44), 1.0))
        else:                                              # a new one, brought out from behind it
            pose = hold(pose, right=corner(sheet, 7), weight=(0.0, 1.0), front=(False, t >= 1.8))
            pose["front"] = (False, t >= 1.8)
            pose["arms"] = (60 - 34 * ease(t, 1.6, 2.0), pose["arms"][1])
        if t < 0.2 or t > 1.85:
            pose.update(eyes=HAPPY, mouth="grin", look=(9.0, -4.0))
        elif t >= 1.6:
            pose.update(eyes=OPEN, mouth="grin", look=(3.0, -11.0 * (1 - ease(t, 1.6, 1.85))))
    if 0.44 <= t < 0.96:
        pose.update(eyes=SQUINT, mouth="grin", look=(0.0, 6.0))
    if 0.94 <= t < FLING:                                  # gathering the bits up
        g = ease(t, 0.94, 1.04)
        pose.update(arms=(26 - 26 * g, 26 - 26 * g), bend=(-24 * g, -24 * g), front=(True, True), eyes=WIDE, mouth="o")
    if FLING <= t < 1.5:                                   # flung up! and it watches it come down
        up = ease(t, FLING, FLING + 0.08)
        pose.update(arms=(112 * up + 26 * (1 - up), 112 * up + 26 * (1 - up)), front=(True, True),
                    eyes=HAPPY if t < FLING + 0.18 else OPEN, mouth="grin", look=(3.0, -11.0))
    if 1.5 <= t < 1.6:                                     # one hand comes down, the other reaches behind it
        u = ease(t, 1.5, 1.6)
        pose.update(arms=(112 - 52 * u, 112 - 152 * u), front=(True, False), eyes=OPEN, mouth="grin", look=(3.0, -11.0))
    props += dust(t, FLING + 0.32, 0, 0, size=0.8, seed=3)
    # The confetti: this time round's and, still coming down, last time's.
    for k, at in enumerate(CUTS):
        top = SHEET_H * (1 - k / len(CUTS))
        bottom = SHEET_H * (1 - (k + 1) / len(CUTS))
        band = SHEET_BANDS[min(int((bottom + top) / 2 / (SHEET_H / len(SHEET_BANDS))), len(SHEET_BANDS) - 1)]
        for j in range(4):
            i = k * 4 + j
            for before in (0.0, 2.0):
                piece = confetti_piece(i, t + before, at + 0.04, (0.0, PIVOT_Y + SHEET_CUT[1] + bottom), j, band)
                if piece:
                    props.append(piece)
        side = 1 if k % 2 else -1
        fx += snip_fx(t, at + 0.04, side * 36, PIVOT_Y + SHEET_CUT[1] + bottom - 4, 200 if side < 0 else -20, size=9)
    fx += burst(t, FLING + 0.04, 0.5, (0, PIVOT_Y - 125), 95, count=8, size=10, seed=0.4, colours=list(SHEET_BANDS))
    pose["props"] = tuple(props)
    pose["fx"] = tuple(fx)
    return pose


def confetti_piece(i, t, born, at, j, colour):
    """One piece of confetti: snipped off at `born` where the cut was, `at`, flying off
    sideways; flung up at FLING with the rest, and raining down."""
    age = t - born
    if age < 0:
        return None
    side = -1 if j < 2 else 1
    x0 = at[0] + (-33, -12, 12, 33)[j] + 6 * (rnd(i, 1) - 0.5)
    y0 = at[1]
    vx, vy = side * (70 + 110 * rnd(i, 2)), -(70 + 110 * rnd(i, 4))
    size = 10.5 + 4.0 * rnd(i, 5)
    spin = 360 * rnd(i, 6) + (200 + 300 * rnd(i, 7)) * age * (1 if rnd(i, 8) > 0.5 else -1)
    flip = 6.0 * rnd(i, 9) + (7 + 6 * rnd(i, 10)) * age
    layer = "top" if i % 3 else "back"
    if t < FLING:
        x, y = flutter(i, age, x0, y0, vx, vy, fall=70.0)
        return (layer, "confetti", round(x, 1), round(min(y, -6.0), 1), round(size, 1), round(spin, 1), round(flip, 2), colour, 1.0)
    fx_, fy = flutter(i, FLING - born, x0, y0, vx, vy, fall=70.0)
    fy = min(fy, -6.0)
    tau = t - FLING
    rise = 0.42
    peak = LOOPS_TOP - 40 - 120 * rnd(i, 11)
    spread = fx_ * 0.8 + 160 * (rnd(i, 12) - 0.5)
    if tau < rise:
        u = 1 - (1 - tau / rise) ** 2
        x, y = fx_ + spread * u, fy + (peak - fy) * u
    else:
        f = tau - rise
        x = fx_ + spread + 10 * math.sin(6.0 * f + 6.0 * rnd(i, 13)) + 18 * f * (rnd(i, 14) - 0.5)
        y = peak + (150 + 50 * rnd(i, 15)) * f * min(1.0, 0.4 + f * 3)
    alpha = 1 - ease(tau, 1.25 + 0.15 * rnd(i, 16), 1.5)
    if alpha <= 0.02 or y > -5:
        return None
    return (layer, "confetti", round(x, 1), round(y, 1), round(size, 1), round(spin, 1), round(flip, 2), colour, round(alpha, 2))


# Paper Chain: eight beats. Where the folded strip is held: its left hand-line (the line the
# dolls' hands will be on), from the pivot.
DOLLS = 4
STRIP_UP = (64.0, -60.0)                                # held up beside it
STRIP_HIP = (40.0, 12.0)                                # beside its right hip
STRIP_CUT = (-DOLL_W / 2, 50.0)                         # in front of its blades
STRIP_SIDE = (80.0, -34.0)                              # held out beside it, to unfold
STRIP_CUTS = [0.6, 0.85, 1.1]                           # the snips round the head, the arms and the legs
UNFOLD = 1.68                                           # when the chain starts to unfold
RELEASE = 3.1                                           # when it lets the dolls go


def chain_points(t, start, angle, opens, wave=0.0, lift=0.0):
    """The hands of a chain of dolls that starts at `start` and heads off at `angle` degrees,
    rippling by `wave`. It is cut from a strip folded like a fan: folded up, every other doll
    lies turned back over the one before, and `opens` says how far each of those is turned
    out again (-1 folded, 1 flat)."""
    pts = [np.array(start, float)]
    for i in range(DOLLS):
        a = math.radians(angle + wave * math.sin(2 * math.pi * (t * 2 - i * 0.22)) - lift * i)
        o = opens[i] if i % 2 else 1.0
        pts.append(pts[-1] + np.array([math.cos(a) * o, math.sin(a)]) * DOLL_W)
    return [tuple(np.round(p, 2)) for p in pts]


def paper_chain(t):
    """Eight beats. It snips a folded strip of paper into a chain of little paper dolls, which
    unfold and dance beside it holding hands, then flutter away; and it brings out another
    strip."""
    pose = dict(eyes=OPEN, mouth="smile", look=(6.0, -1.0), reach=(1.1, 1.18))
    shut = sum(snip(t, at, close=0.05, back=0.08, settle=0.06) for at in STRIP_CUTS)
    a = REST + 4 - (REST + 4) * min(shut, 1.0)
    dance = bump(t, 2.05, 0.1, 0.95, 0.1)
    if 2.1 <= t < RELEASE:                                 # dancing beside its dolls: a snip on every beat
        p = ((t - 2.0) % 0.5) / 0.5
        a = REST + 9 - (REST + 8.5) * (2 * p - 1) ** 8
    pose.update(legs=(a, a), dy=-6 * dance * abs(math.sin(2 * math.pi * t)))
    pv = pivot(pose)

    def at(p):
        return pv[0] + p[0], pv[1] + p[1]
    props, fx = [], []
    stage = sum(t >= c + 0.05 for c in STRIP_CUTS)
    folded = [1.0 if i % 2 == 0 else -1.0 for i in range(DOLLS)]
    if t < 1.3 or t >= 3.5:                                # folded up: held up, brought down, cut
        if t >= 3.5:
            path = [(3.5, (-10.0, -20.0), 0.0), (3.78, STRIP_HIP, 0.0), (4.0, STRIP_UP, -10.0)]
            layer = "back" if t < 3.78 else "front"
        else:
            path = [(0.18, STRIP_UP, -10.0), (0.3, STRIP_HIP, 0.0), (0.44, STRIP_CUT, 0.0)]
            layer = "front"
        (x, y), tilt = glide(t, path)
        if t < 0.18:
            y -= 5 * math.sin(math.pi * t / 0.18)
        start = at((x, y))
        pts = chain_points(t, start, tilt, folded)
        props.append((layer, "chain", tuple(pts), stage if t < 3.5 else 0, 1.0))
        top_l = (start[0] + 6, start[1] - 16)
        top_r = (start[0] + DOLL_W - 6, start[1] - 16)
        regrip = ease(t, 0.3, 0.44) if t < 1.3 else 0.0
        right_hand = (top_l[0] + (top_r[0] - top_l[0]) * regrip, top_l[1] + (top_r[1] - top_l[1]) * regrip)
        pose = hold(pose, left=top_l, right=right_hand,
                    weight=(ease(t, 0.32, 0.44) if t < 1.3 else 0.0, 1.0 if t < 1.3 else ease(t, 3.45, 3.55)),
                    front=(True, not (3.5 <= t < 3.78)))
        if t >= 3.5:
            pose["front"] = (False, t >= 3.78)
        if 0.44 <= t < 1.3:
            cutting = any(0 <= t - c < 0.2 for c in STRIP_CUTS)
            pose.update(eyes=SQUINT if cutting else OPEN, look=(0.0, 9.0), mouth="grin" if cutting else "cat")
        elif t < 0.18 or t > 3.85:
            pose.update(eyes=HAPPY, mouth="grin")
    else:
        (x, y), tilt = glide(t, [(1.3, STRIP_CUT, 0.0), (1.46, STRIP_HIP, 0.0), (1.62, STRIP_SIDE, 0.0)])
        start = at((x, y))
        # Unfolded, the dolls dance: the chain ripples, and squeezes up like a concertina
        # between the beats, the turned dolls showing their folds.
        squeeze = bump(t, 2.1, 0.12, 0.88, 0.3) * (0.5 - 0.5 * math.cos(2 * math.pi * (t - 2.0) / 0.5))
        opens = [1.0 if i % 2 == 0 else
                 math.cos(math.pi * (1 - ease(t, UNFOLD + 0.1 * (i // 2), UNFOLD + 0.1 * (i // 2) + 0.24))) - 0.55 * squeeze
                 for i in range(DOLLS)]
        if t < RELEASE:
            pts = chain_points(t, start, -4.0 * ease(t, UNFOLD, UNFOLD + 0.3), opens, wave=13.0 * dance)
            props.append(("front", "chain", tuple(pts), 3, 1.0))
            left = (start[0] + 6, start[1] - 16) if t < 1.46 else None
            pose["reach"] = (1.1, 1.18 - 0.18 * ease(t, 1.46, 1.62))     # no need to stretch, held out beside it
            pose = hold(pose, left=left, right=(start[0] + 3, start[1]), weight=(1 - ease(t, 1.3, 1.46), 1.0),
                        front=(True, True))
            beat = ((t - 2.0) % 0.5) / 0.5
            joy = t < UNFOLD + 0.45 or (t >= 2.2 and (beat < 0.14 or beat > 0.94))
            pose.update(eyes=WIDE if t < UNFOLD + 0.3 else (HAPPY if joy else OPEN), mouth="o" if t < UNFOLD + 0.3 else "grin",
                        look=(11.0, -2.0))
            if t >= 1.46:
                pose["arms"] = (26 + 80 * ease(t, 1.5, 1.8) + 16 * dance * math.sin(2 * math.pi * (t - 2.0)), pose["arms"][1])
                pose["front"] = (True, True)
            fx += burst(t, UNFOLD + 0.28, 0.5, (start[0] + 2.0 * DOLL_W, start[1] - 6), 80, count=7, size=10, seed=0.9)
        else:                                              # off they go
            tau = t - RELEASE
            drift = (start[0] + 40 * tau + 110 * tau * tau, start[1] - 130 * tau - 150 * tau * tau)
            pts = chain_points(t, drift, -8.0 - 24 * tau, opens, wave=20.0, lift=8 * tau)
            props.append(("front", "chain", tuple(pts), 3, round(1 - ease(tau, 0.22, 0.42), 2)))
            pose.update(eyes=HAPPY, mouth="grin", look=(9.0, -9.0),
                        arms=(106 - 80 * ease(tau, 0.1, 0.4), 70 - 44 * ease(tau, 0.1, 0.4)))
    # Trimmings falling from each snip: the corners beside the head, the bits under the arms,
    # and the notch between the legs.
    for k, c in enumerate(STRIP_CUTS):
        for j in range(2 if k < 2 else 1):
            i = 40 + k * 2 + j
            age = t - c - 0.05
            if 0 <= age < 0.9:
                side = (-1 if j == 0 else 1) if k < 2 else 0
                x0 = pv[0] + side * (DOLL_W / 2 - 7)
                y0 = pv[1] + STRIP_CUT[1] + (-16, 18, 30)[k]
                x, y = flutter(i, age, x0, y0, (side or 0.4) * 70, -50, fall=90.0)
                if y < -4:
                    props.append(("top", "scrap", round(x, 1), round(y, 1), round(5.5 + 2 * rnd(i, 1), 1),
                                  round(200 * age * (side or 1) + 90 * rnd(i), 1), round(1 - ease(age, 0.55, 0.9), 2)))
        fx += snip_fx(t, c + 0.05, pv[0] + (-32, 32, -30)[k], pv[1] + STRIP_CUT[1] + (-14, 14, 32)[k], (200, -20, 200)[k], size=9)
    for beat in (2.5, 3.0):
        fx += snip_fx(t, beat, pv[0] - 38, pv[1] + 72, 200, size=10)
    pose["props"] = tuple(props)
    pose["fx"] = tuple(fx)
    return pose


def scissor_kick(t):
    """Four beats of can-can: high kicks with its blades, one side then the other, a hop on
    each, ending with a snip and a bow."""
    pose = dict(eyes=HAPPY, mouth="grin", arms=(100.0, 100.0), front=(True, True))
    if t < 1.5:
        k, u = int(t / 0.25), (t % 0.25) / 0.25
        high = 54.0 if k < 4 else 64.0
        lift = math.sin(math.pi * u)
        kick = high * lift ** 1.3
        hop = 10 * lift
        if k % 2 == 0:                                     # the right blade kicks up
            pose.update(legs=(REST, REST + kick), lean=-3 * lift, arms=(70 - 20 * lift, 100 + 14 * lift),
                        eyes=("squint", "happy") if kick > 28 else HAPPY)
        else:                                              # and the left
            pose.update(legs=(REST + kick, REST), lean=3 * lift, arms=(100 + 14 * lift, 70 - 20 * lift),
                        eyes=("happy", "squint") if kick > 28 else HAPPY)
        pose.update(dy=-hop, mouth="open" if kick > 28 else "grin")
        x, y = on_blade(pose, 0 if k % 2 == 0 else 1, 1.0)
        pose["fx"] = snip_fx(t, k * 0.25 + 0.11, x + (14 if k % 2 == 0 else -14), y - 8, -40 if k % 2 == 0 else 220,
                             size=10) if k >= 4 else ()
        return pose
    if t < 1.66:                                           # snip! shut, with a hop
        u = (t - 1.5) / 0.16
        shut = smooth(min(u * 2.2, 1.0))
        pose.update(legs=(REST * (1 - shut), REST * (1 - shut)), dy=-18 * math.sin(math.pi * u), eyes=HAPPY, mouth="grin",
                    arms=(100 + 10 * u, 100 + 10 * u),
                    fx=snip_fx(t, 1.55, -40, -64, 200, size=14) + snip_fx(t, 1.55, 40, -64, -20, size=14))
        return pose
    # The bow: one hand to its middle and the other swept out, its loops tipped over towards
    # us, and up again.
    u = ease(t, 1.66, 1.8) * (1 - ease(t, 1.9, 2.0))
    a = REST * ease(t, 1.66, 1.95)
    back = ease(t, 1.9, 2.0)                               # back to how the kicks begin
    pose.update(legs=(a, a), squash=0.05 * u, lean=-5 * u, nod=0.3 * u, eyes=HAPPY, mouth="smile" if u > 0.3 else "grin",
                arms=(110 - 40 * back - 30 * u, 110 - 10 * back - 138 * u), bend=(0.0, -40 * u), look=(0.0, 6 * u),
                front=(True, True))
    pose["props"] = dust(t, 1.64, 0, 0, size=0.9, seed=8, length=0.34)
    pose["fx"] = snip_fx(t, 1.55, -40, -64, 200, size=14) + snip_fx(t, 1.55, 40, -64, -20, size=14)
    return pose


def carried(t):
    """Picked up: blades kicking open and shut, arms waving, eyes wide."""
    u = 2 * math.pi * t / 0.4
    a = REST + 6 + 9 * math.sin(2 * u)
    return dict(eyes=WIDE, mouth="o", squash=-0.03, lean=2.5 * math.sin(u), legs=(a, a + 4 * math.sin(u)),
                arms=(96 + 26 * math.sin(u), 96 - 26 * math.sin(u)), front=(True, True), dy=-6.0)


def falling(t):
    """Dropping through the air: blades spread, arms up, eyes wide."""
    u = 2 * math.pi * t / 0.24
    return dict(eyes=WIDE, mouth="open", squash=-0.05, legs=(21 + 3 * math.sin(u), 21 + 3 * math.sin(u + 1.6)),
                arms=(108 + 6 * math.sin(u), 108 + 6 * math.sin(u + 1.6)), front=(True, True), look=(0.0, -6.0))


CLIPS = {
    # key: file name (without the grid size and the ending), name in the Dance move menu, the
    # clip, its length, frames a second (one that divides 500, the rate the clips are sampled
    # at, so a loop is exactly as long as it should be), and saved pixels per unit
    "idle": ("idle", None, idle, 6.0, 10, 1.1),
    "walk": ("walk", None, walk, 0.5, 20, 1.1),
    "sit": ("sit", None, sitting, 5.0, 10, 1.1),
    "sleep": ("sleep", None, asleep, 4.0, 10, 1.1),
    "dance": ("dance", "Snip Step", snip_step, 1.0, 20, 1.1),
    "dance_confetti_cut": ("dance_confetti_cut", "Confetti Cut", confetti_cut, 2.0, 20, 0.9),
    "dance_paper_chain": ("dance_paper_chain", "Paper Chain", paper_chain, 4.0, 20, 0.8),
    "dance_scissor_kick": ("dance_scissor_kick", "Scissor Kick", scissor_kick, 2.0, 20, 0.95),
    "drag": ("drag", None, carried, 0.40, 20, 1.1),
    "fall": ("fall", None, falling, 0.24, 25, 1.1),
}

SHEET_COLUMNS = 10                      # frames across a sprite sheet; more frames start a new row
SHEET_FORMAT = "webp"                   # "webp" (small; see save_clip) or "png" (exact, about six times the size)


def save_clip(stem, images):
    """Saves a clip's frames as one picture: a sprite sheet with the grid size in its name
    (idle_10x6.webp). Returns the file name and the grid.

    The steel and the glossy plastic are all smooth shading, which PNG stores badly, so the
    sheets are WebP pictures, a little lossy in their colours and exact in their transparency.
    (These are single pictures; it is animated WebP Godot cannot read.)"""
    columns = min(len(images), SHEET_COLUMNS)
    rows = -(-len(images) // columns)
    w, h = images[0].size
    sheet = Image.new("RGBA", (columns * w, rows * h), (0, 0, 0, 0))
    for i, im in enumerate(images):
        sheet.paste(im, ((i % columns) * w, (i // columns) * h))
    file = f"{stem}_{columns}x{rows}.{SHEET_FORMAT}"
    if SHEET_FORMAT == "webp":
        sheet.save(PACK / file, lossless=False, quality=88, alpha_quality=100, method=6, exact=False)
    else:
        sheet.save(PACK / file, compress_level=9)
    return file, columns, rows


def save_import_files():
    """Writes a .import file next to every picture in the pack telling Godot to keep the file
    as it is instead of turning it into a texture. The app reads the pictures itself, and in an
    exported game a kept file is still there to be read."""
    for picture in sorted(f for f in PACK.iterdir() if f.suffix in (".png", ".webp")):
        (PACK / (picture.name + ".import")).write_text('[remap]\n\nimporter="keep"\n')


def build(key):
    """Renders one clip: its frames cropped to what they use, their timings, and where the
    feet are in the cropped frames."""
    _, _, clip, seconds, fps, density = CLIPS[key]
    timeline = animate(clip, seconds, fps)
    use_density(density)
    images = render_all([pose for pose, _ in timeline], density)
    used = np.max([im[..., 3] for im in images], axis=0) > 0
    ys, xs = np.nonzero(used.any(axis=1))[0], np.nonzero(used.any(axis=0))[0]
    assert xs[0] > 0 and ys[0] > 0 and xs[-1] < W - 1 and ys[-1] < H - 1, f"{key} runs off the canvas"
    x0, y0, x1, y1 = max(xs[0] - 2, 0), max(ys[0] - 2, 0), xs[-1] + 3, ys[-1] + 3
    anchor = [round(-X0 * OUT - x0, 1), round(-Y0 * OUT - y0, 1)]
    return [Image.fromarray(im[y0:y1, x0:x1], "RGBA") for im in images], [ms for _, ms in timeline], anchor


HEIGHT = 175                            # how tall Scissors stands at 100%, in screen pixels


def main():
    manifest = {"name": "Scissors", "height": HEIGHT, "facing": "right", "removeBackground": False, "clips": {}}
    base = CLIPS["idle"][5]                                     # the app sizes every clip against the idle one
    use_density(base)
    standing = render({})[..., 3].any(axis=1).sum()            # how tall the mate is standing still, in saved pixels
    rows, pixels = [], 0
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    old = json.loads((PACK / "character.json").read_text()) if (PACK / "character.json").exists() else {"clips": {}}
    for key, (file, name, _, _, _, density) in CLIPS.items():
        if only and key not in only:
            if key in old["clips"]:
                manifest["clips"][key] = old["clips"][key]
            continue
        images, durations, anchor = build(key)
        file, columns, grid_rows = save_clip(file, images)
        entry = {"file": file, "columns": columns, "rows": grid_rows, "count": len(images), "durations": durations,
                 "anchor": anchor}
        if density != base:
            entry["scale"] = round(base / density, 4)           # saved smaller: drawn back up to full size
        if name:
            entry["name"] = name
        manifest["clips"][key] = entry
        if key == "idle":
            # The app makes the idle clip, at its tallest, `height` pixels high. Its snips and
            # its polishing reach beyond where it stands still, so allow for them.
            manifest["height"] = round(HEIGHT * (images[0].height - 4) / standing)
        rows.append(images)
        pixels += len(images) * images[0].width * images[0].height
        print(f"{file}: {len(images)} frames of {images[0].width}x{images[0].height}, {sum(durations) / 1000:.2f}s, "
              f"{(PACK / file).stat().st_size // 1024} KB")
    print(f"these clips: {sum(len(r) for r in rows)} frames, {pixels * 4 / 2 ** 20:.0f} MB once the app has unpacked them")

    if only and "idle" not in only:
        manifest["height"] = old.get("height", manifest["height"])
    (PACK / "character.json").write_text(json.dumps(manifest, indent=2) + "\n")
    written = {clip["file"] for clip in manifest["clips"].values()}
    for stray in sorted(f.name for f in PACK.iterdir() if f.suffix in (".webp", ".png", ".gif") and f.name not in written):
        print(f"note: {stray} was not written by this run; the app will load it as a clip of its own")
    # Godot reads the pictures through its "Keep File" importer (see save_import_files), so
    # every sheet has a small .import file next to it.
    save_import_files()

    if "--sheet" in sys.argv:
        # Every frame, a clip to a band, on a dark desktop and a light one by turns.
        cell = 130
        cols = 20
        lines = sum(-(-len(r) // cols) for r in rows)
        sheet, line = Image.new("RGBA", (cols * cell, lines * cell), (40, 44, 64, 255)), 0
        for k, images in enumerate(rows):
            band = -(-len(images) // cols)
            if k % 2:
                sheet.paste((236, 236, 240, 255), (0, line * cell, cols * cell, (line + band) * cell))
            for i, im in enumerate(images):
                t = im.copy()
                t.thumbnail((cell - 4, cell - 4), Image.LANCZOS)
                sheet.alpha_composite(t, ((i % cols) * cell + (cell - t.width) // 2,
                                          (line + i // cols) * cell + (cell - t.height) // 2))
            line += band
        sheet.save(HERE / "sheet.png")


if __name__ == "__main__":
    main()
