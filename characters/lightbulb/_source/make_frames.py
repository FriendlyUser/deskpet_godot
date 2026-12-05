#!/usr/bin/env python3
"""Draws Lightbulb, the light bulb, and builds every animation in the pack.

    python3 make_frames.py            # writes the clips and character.json into the pack
    python3 make_frames.py --sheet    # also saves sheet.png, every frame on one page
    python3 make_frames.py idle       # only rebuilds the clips named

Godot version: each clip is saved as a sprite sheet (a grid of frames, read left to right,
top to bottom), and how long each frame is shown goes into character.json as "durations", in
milliseconds. (Godot cannot read animated WebP or GIF files.)

Nothing here starts from a picture. Lightbulb is drawn by this script: a pear-shaped glass
bulb on a silver screw base, with a coiled filament glowing inside the glass, stubby arms,
two short legs, and bead eyes, cheeks and a mouth on the glass. The glass is lit from the
filament outwards, with a shine at its top left, and a soft glow surrounds it.

How brightly it shines is part of every pose: off (the glass a cool grey and the filament
dark), dimmed to an orange glimmer, lit as usual, or flared up, when the glow grows and turns
white. So is the colour of its light, warm white unless a dance says otherwise.

Each clip is a small function of time that returns a pose. The arms are not posed by hand
beyond that: a spring carries them, pushed about by how the shoulders move, so they lag
behind a hop and flop when Lightbulb lands. Its hum is made of waves that fit a whole number
of times into each clip, so every clip loops without a jump.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it.
"""
import colorsys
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
# Positions are in units. x = 0 runs up Lightbulb's middle and y = 0 is the floor, with y
# growing downwards as it does on screen. Standing, Lightbulb is about 290 units tall.

SS = 4                                    # drawn this many times larger and averaged down, for smooth edges
X0, Y0, X1, Y1 = -250, -540, 250, 50      # the canvas: room for a jump, a flare and its rays
OUT = 1.0                                 # saved pixels per unit; CLIPS can save a clip smaller
W, H = round((X1 - X0) * OUT), round((Y1 - Y0) * OUT)


def use_density(out):
    """Draws from now on at `out` saved pixels per unit."""
    global OUT, W, H
    OUT = out
    W, H = round((X1 - X0) * OUT), round((Y1 - Y0) * OUT)


# The glass and the base, measured from the middle of the round part of the glass.
R = 90.0                                  # the radius of the round part of the glass
GLASS_TURN = 50.0                         # degrees below its middle where the round part narrows into the neck
NECK, NECK_Y = 34.0, 100.0                # half the width of the neck, and how far down it runs straight
COLLAR_Y, COLLAR_W, COLLAR_H = 103.0, 39.5, 10.0   # the rim of the base, where the glass goes in
THREADS, THREAD_H, THREAD_W = 3, 15.0, 36.0        # the screw thread: its ridges, how tall each is, half its width
BULGE = 4.0                               # how far each ridge stands out
SLANT = 2.2                               # how far the thread climbs from one side to the other
BASE_Y, BASE_W = 168.0, 27.0              # the bottom of the base, and half its width there
TIP_W, TIP_H = 15.0, 12.0                 # the dark contact tip under it
LEGS = 30.0                               # how far the base stands above the floor
SEAT = 12.0                               # and sitting, on its tip

FILAMENT = (0.0, -40.0)                   # the middle of the coil
FIL_LEN, FIL_R, FIL_TURNS = 24.0, 5.4, 7  # half its length, the radius of a coil, and how many coils
WIRES = (7.0, 30.0)                       # where the right of the two wires holding it comes up from,
WIRES_FADE = (-26.0, 6.0)                 # seen clearly down to here, and lost in the glass by here

EYES = (31.0, 10.0)                       # the right eye; the left mirrors it
EYE_RX, EYE_RY = 11.5, 14.5
MOUTH = (0.0, 40.0)
CHEEKS = (55.0, 28.0)
CHEEK_RX, CHEEK_RY = 13.5, 7.5

SHOULDER = (33.0, 118.0)                  # the right one, on the side of the base
ARM, ARM_R, HAND_R = 42.0, 9.5, 12.5      # shoulder to hand, how thick, and the round hand
HIP = 24.0
LEG_W = 11.0

# ---------------------------------------------------------------- colours

INK = (74, 50, 40)                        # the outline: a dark warm brown rather than black
WARM = (255, 208, 96)                     # its light as usual, a warm white, here at full strength
EMBER = (255, 118, 34)                    # a dimmed filament's orange
WHITE = (255, 255, 255)
GLASS_OFF = ((240, 243, 248), (216, 223, 232), (184, 193, 208), (146, 156, 176))   # unlit: shine to rim, and edge
FIL_OFF = (120, 110, 106)
WIRE = (156, 138, 122)
METAL = ((90, 96, 112), (122, 129, 146), (170, 177, 191), (214, 219, 228), (250, 251, 253))   # edge to highlight
TIP = (62, 57, 68)
LIMB = (202, 207, 217)
LEG = (170, 176, 190)
FOOT = (134, 141, 160)
EYE = (44, 28, 22)
MOUTH_IN = (122, 40, 28)
TONGUE = (255, 124, 108)
CHEEK = (255, 128, 104)
SPARK = (255, 252, 222)
SPARK_EDGE = (234, 150, 30)
RAY = (255, 248, 206)
RAY_EDGE = (240, 172, 46)
ZAP = (240, 248, 255)
ZAP_EDGE = (66, 128, 255)
BANG = (255, 212, 52)

LINE = 3.2                                # the edge round each part, in units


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


def move(m, points):
    return np.asarray(points, float) @ m[:2, :2].T + m[:2, 2]


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def deeper(colour, s=0.86):
    """The same colour, more saturated: what the filament glows when the light is that colour."""
    h, _, _ = colorsys.rgb_to_hsv(*(c / 255 for c in colour))
    return rainbow(h, s, 1.0)


def rainbow(h, s=0.72, v=1.0):
    """A colour of the rainbow: h going from 0 to 1 goes once round it, red to red."""
    return tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(h % 1.0, s, v))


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

    def faded(self, paint, top, bottom):
        """Runs paint(layer) and lays it on top, fully there above `top` (y, in units) and
        fading out to nothing by `bottom`."""
        layer = Canvas(self.box)
        paint(layer)
        ys = (np.arange(layer.img.height) + self.box[1]) / (OUT * SS) + Y0
        fade = np.clip((bottom - ys) / (bottom - top), 0, 1)[:, None]
        alpha = np.asarray(layer.img.getchannel("A"), np.float32) * fade
        layer.img.putalpha(Image.fromarray(np.rint(alpha).astype(np.uint8), "L"))
        self.img.alpha_composite(layer.img)

    def haze(self, shape, colour, blur, opacity):
        """A soft light: the shape blurred `blur` units all round its edge. Blurred at the
        saved size and scaled up, which is plenty for something with no edges."""
        small = Image.new("L", (W, H), 0)
        self._fill(ImageDraw.Draw(small), (self.px(shape) + self.box[:2]) / SS, int(255 * min(opacity, 1.0)))
        small = small.filter(ImageFilter.GaussianBlur(blur * OUT))
        # The blur's faint far edge would make every frame bigger for nothing: it goes.
        small = small.point(lambda v: 0 if v < 12 else round((v - 12) * 255 / 243))
        box = small.getbbox()
        if box is None:
            return
        box = (max(box[0] - 1, 0), max(box[1] - 1, 0), min(box[2] + 1, W), min(box[3] + 1, H))
        mask = small.crop(box).resize(((box[2] - box[0]) * SS, (box[3] - box[1]) * SS), Image.BILINEAR)
        light = Image.new("RGBA", mask.size, tuple(colour) + (255,))
        light.putalpha(mask)
        self.img.alpha_composite(light, (box[0] * SS - self.box[0], box[1] * SS - self.box[1]))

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


# ---------------------------------------------------------------- the rig

DEFAULT = dict(eyes=("open", "open"),                        # each: "open", "wide", "happy", "closed", "squint", "dizzy", or 0..1 shut
               look=(0.0, 0.0),                              # the face moved right and down, in units
               mouth="smile",                                # "smile", "open", "grin", "o", "cat", "flat", "wobble"
               arms=(26.0, 26.0), bend=(0.0, 0.0),           # degrees each arm is lifted from hanging straight down
               elbow=False,                                  # True: the arms bend sharply half way, like a robot's
               front=(False, False),                         # an arm drawn in front of the glass, not behind it
               stiff=0.0,                                    # 1: the arms go straight where they are put, no spring
               grip=None,                                    # where the right hand holds a fishing rod, in units:
                                                             # that arm reaches there, whatever the rest does
               legs=((0.0, 0.0), (0.0, 0.0)),                # each leg: degrees swung outwards, units lifted
               seated=False,
               light=1.0,                                    # how brightly it shines: 0 off, 1 as usual, 2 a flare
               tint=None,                                    # the colour of its light, if not warm white
               glow=1.0,                                     # how strongly the air round it glows, as well as `light`
               hum=1.0,                                      # how much the light wavers, as if humming
               rays=0.0, ray_phase=0.0,                      # rays of light round it, 0 to 1, and their shimmer, in turns
               spots=(),                                     # spots of coloured light round it: (x, y, r, colour, alpha),
                                                             # from the middle of the glass
               spin=0.0,                                     # degrees turned round: 90 shows its right side, 180 its back
               tick=0.0, loop=1.0,                           # time in the clip and the clip's length, for the hum
               fx=(),                                        # ("spark", x, y, size, angle), ("zap", x, y, size, angle, alpha),
                                                             # ("bang", x, y, size, angle, alpha) and more: see draw_fx
               squash=0.0, lean=0.0, dx=0.0, dy=0.0)         # the whole mate; dy < 0 is up


def whole(pose):
    """How the whole mate is squashed, leant and moved, about the point between its feet."""
    return (shift(pose["dx"], pose["dy"]) @ turn(pose["lean"])
            @ stretch(1 + 0.7 * pose["squash"], 1 - pose["squash"]))


def centre(pose):
    """The middle of the round part of the glass, before the whole mate is moved."""
    return 0.0, -((SEAT if pose["seated"] else LEGS) + BASE_Y)


def wave(pose, hz, phase):
    """A waver that fits a whole number of times into the clip, so the clip loops."""
    loop = max(pose["loop"], 1e-6)
    n = max(1, round(hz * loop))
    return math.sin(2 * math.pi * n * pose["tick"] / loop + phase)


def level(pose):
    """How brightly it shines, with its hum."""
    hum = 0.018 * pose["hum"] * (wave(pose, 4.3, 0.7) + 0.6 * wave(pose, 7.1, 2.0))
    return max(0.0, pose["light"] * (1 + hum))


def light_colour(pose):
    """The colour of its light: warm white unless the pose gives one, turning orange as it dims."""
    return mix(EMBER, pose["tint"] or WARM, smooth(level(pose) / 0.8))


def glass_outline(cx, cy):
    """The glass, all the way round: a ball narrowing smoothly into a straight neck, which
    goes on down into the base."""
    a0 = math.radians(GLASS_TURN)
    arc = np.radians(np.linspace(-90, GLASS_TURN, 48))
    p0 = np.array([R * math.cos(a0), R * math.sin(a0)])
    p1 = p0 + np.array([-math.sin(a0), math.cos(a0)]) * 20
    p3 = np.array([NECK, NECK_Y])
    p2 = p3 - (0.0, 16.0)
    u = np.linspace(0, 1, 20)[1:, None]
    right = np.concatenate([np.stack([R * np.cos(arc), R * np.sin(arc)], 1),
                            (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * p3,
                            [(NECK, COLLAR_Y + 8)]])
    left = right[::-1] * (-1, 1)
    return np.concatenate([right, left[:-1]]) + (cx, cy)


def filament(pose):
    """The coil: a spring of fine wire seen a little from one side, sagging a touch in the
    middle, as a line in body units (before the whole mate is moved)."""
    cx, cy = centre(pose)
    s = np.linspace(-FIL_LEN, FIL_LEN, FIL_TURNS * 20 + 1)
    k = math.pi * FIL_TURNS / FIL_LEN                       # how far round a coil goes per unit along it
    view = math.radians(32 + pose["spin"])
    x = s * math.cos(view) + FIL_R * np.sin(k * s) * math.sin(view)
    y = -FIL_R * np.cos(k * s) + 2.5 * (1 - (s / FIL_LEN) ** 2)
    return np.stack([cx + FILAMENT[0] + x, cy + FILAMENT[1] + y], 1)


def draw_glow(c, pose, m):
    """A haze of light round the glass, which grows and whitens as it flares."""
    lit = level(pose) * pose["glow"]
    if lit <= 0.02:
        return
    cx, cy = centre(pose)
    flare = min(max(lit - 1.0, 0.0), 1.2)
    size = (1 + 0.2 * flare) * (1 + 0.012 * pose["hum"] * wave(pose, 2.6, 0.4))
    colour = mix(light_colour(pose), WHITE, 0.45 * min(flare, 1.0))
    shape = oval(cx, cy + 14, R * 1.04 * size, R * 1.16 * size, n=72)
    c.haze(move(m, shape), colour, 20 + 10 * flare, min(0.52 * min(lit, 1.0) ** 0.7 + 0.25 * flare, 0.85))


def draw_rays(c, pose, m):
    """Rays of light standing out all round the glass, for a flare: slim wedges, pale gold
    edged in a deeper gold so they show on a white desktop too. None point straight up,
    where a "!" goes, or down into the floor; their lengths shimmer."""
    amount = pose["rays"]
    if amount <= 0.01:
        return
    cx, cy = centre(pose)
    count = 14
    for k in range(count):
        a = math.radians(360 * (k + 0.5) / count - 90)
        if math.sin(a) > 0.42 or math.sin(a) < -0.92:
            continue
        long = (1.0 if k % 2 == 0 else 0.62) * (1 + 0.14 * math.sin(2 * math.pi * pose["ray_phase"] + 2.1 * k))
        r0 = R * 1.15
        r1 = r0 + R * 0.6 * long * amount
        half = (5.5 + 3.5 * long) * min(1.0, 0.4 + amount)
        ca, sa = math.cos(a), math.sin(a)
        wedge = soften([(cx + r0 * ca - half * sa, cy + r0 * sa + half * ca), (cx + r1 * ca, cy + r1 * sa),
                        (cx + r0 * ca + half * sa, cy + r0 * sa - half * ca)], [3, 2, 3])
        shape = move(m, wedge)
        lo, hi = shape.min(0), shape.max(0)

        def paint(layer, shape=shape):
            layer.fill(shape, RAY_EDGE)
            layer.fill(inset(shape, 1.8), RAY)
        c.inside(None, paint, min(1.0, 0.3 + amount), area=(*lo, *hi))


def draw_spots(c, pose, m):
    """Spots of coloured light thrown round it, as a disco light throws them."""
    if not pose["spots"]:
        return
    cx, cy = centre(pose)
    mx, my = move(m, [(cx, cy)])[0]
    for x, y, r, colour, alpha in pose["spots"]:
        if r < 1 or alpha <= 0.02:
            continue
        x, y = mx + x, my + y

        def paint(layer, x=x, y=y, r=r, colour=colour):
            # Rings laid one inside the other, each more solid than the last: a soft edge.
            layer.fill(oval(x, y, r * 1.75), colour + (56,))
            layer.fill(oval(x, y, r * 1.35), colour + (120,))
            layer.fill(oval(x, y, r), colour + (255,))
            layer.fill(oval(x, y, r * 0.55), mix(colour, WHITE, 0.7) + (255,))
        c.inside(None, paint, alpha, area=(x - r * 1.8, y - r * 1.8, x + r * 1.8, y + r * 1.8))


def draw_glass(c, pose, m):
    """The glass: warm white and lit from the filament out, a little deeper in colour
    towards its edge where the glass is thicker, cool grey when it is off, and whiter as it
    flares. Inside it, the filament on its two wires, and a shine on top."""
    cx, cy = centre(pose)
    lit = level(pose)
    tint = light_colour(pose)
    dim = 1 - smooth(lit / 0.8)                             # a dim filament tints the glass more deeply
    bright = [np.array(mix(WHITE, tint, f), np.float32) for f in (0.05 + 0.45 * dim, 0.3 + 0.35 * dim, 0.64 + 0.2 * dim)]
    edge_on = np.array(mix(tint, INK, 0.2), np.float32)
    edge_off = np.array(GLASS_OFF[3], np.float32)
    flare = min(max(lit - 1.0, 0.0), 1.0)
    lx, ly = cx + FILAMENT[0], cy + FILAMENT[1]             # where the light comes from
    sx, sy = cx - R * 0.4, cy - R * 0.45                    # and where the shine is, when it is off
    m_inv = np.linalg.inv(m)

    def colours(x, y, depth):
        # Back into the bulb's own units, so the light stays put as it moves.
        bx = x * m_inv[0, 0] + y * m_inv[0, 1] + m_inv[0, 2]
        by = x * m_inv[1, 0] + y * m_inv[1, 1] + m_inv[1, 2]
        d = np.hypot(bx - lx, by - ly) / R
        on = ramp([(0.0, bright[0]), (0.45, bright[1]), (1.3, bright[2])], d)
        off = ramp([(0.0, GLASS_OFF[0]), (0.7, GLASS_OFF[1]), (1.6, GLASS_OFF[2])], np.hypot(bx - sx, by - sy) / R)
        amount = np.clip(lit * (2.6 - 1.2 * d), 0, 1)[..., None]
        rgb = off + (on - off) * amount
        rim = ((1 - depth) ** 2)[..., None] * 0.6
        rgb = rgb + (edge_off + (edge_on - edge_off) * min(lit, 1.0) - rgb) * rim
        if flare > 0:
            rgb = rgb + (255 - rgb) * flare * 0.8 * (1 - 0.6 * rim)
        return rgb
    glass = move(m, glass_outline(cx, cy))
    c.part([glass], colours, edge=16)
    if lit > 0.03:                                          # the light round the filament
        coil = move(m, filament(pose))
        mid = coil.mean(0)
        span = max(float(np.ptp(coil[:, 0])) / 2, 6.0)
        c.haze(oval(mid[0], mid[1], span * 1.05, 10, tilt=pose["lean"]), mix(deeper(tint), WHITE, 0.25 + 0.5 * flare),
               11 + 6 * flare, min(1.0, 0.3 + 0.65 * lit))
    c.inside(move(m, inset(glass_outline(cx, cy), LINE)), lambda layer: draw_inside(layer, pose, m))


def draw_inside(c, pose, m):
    cx, cy = centre(pose)
    lit = level(pose)
    tint = light_colour(pose)
    turned = math.cos(math.radians(pose["spin"]))
    coil = filament(pose)

    def wires(layer):
        # The two wires the coil hangs on, coming up from the neck. Through the glass they
        # are seen clearly only near the coil.
        for end, side in ((coil[0], -1), (coil[-1], 1)):
            foot = (cx + side * WIRES[0] * turned, cy + WIRES[1])
            layer.fill(move(m, ribbon(dense([end, foot], 2.0, closed=False), 1.5)), WIRE)
    top, bottom = (float(move(m, [(cx, cy + y)])[0][1]) for y in WIRES_FADE)
    c.faded(wires, top, bottom)
    # The coil: dark when off, orange when dim, and golden with a white-hot middle when lit.
    glowing = smooth(lit / 0.3)
    hot = smooth((lit - 0.3) / 0.6)
    outer = mix(FIL_OFF, mix(EMBER, mix(deeper(tint), WHITE, 0.3 * min(max(lit - 1.0, 0.0), 1.0)), hot), glowing)
    c.fill(move(m, ribbon(coil, 3.8)), mix(outer, INK, 0.3))
    c.fill(move(m, ribbon(coil, 2.4)), outer)
    if glowing > 0:
        c.fill(move(m, ribbon(coil, 1.1)), mix(outer, (255, 253, 236), hot))
    # A shine at the top left, and a fainter one low on the right.
    a = np.radians(np.linspace(198, 246, 24))
    arc = np.stack([cx + R * 0.79 * np.cos(a), cy + R * 0.79 * np.sin(a)], 1)
    c.fill(move(m, ribbon(arc, 9.0 * np.sin(np.linspace(0.12, math.pi - 0.12, 24)) ** 0.7)), WHITE)
    c.fill(move(m, oval(cx - R * 0.17, cy - R * 0.8, 4.4, 3.4, tilt=-12)), WHITE)
    a = np.radians(np.linspace(14, 48, 18))
    arc = np.stack([cx + R * 0.86 * np.cos(a), cy + R * 0.86 * np.sin(a)], 1)
    c.fill(move(m, ribbon(arc, 4.0 * np.sin(np.linspace(0.15, math.pi - 0.15, 18)))), mix(WHITE, tint, 0.15))


def base_side(side, phase):
    """One side of the screw base (1 the right), top to bottom, from the middle of the round
    part of the glass: the rim, the thread's ridges, and the rounded bottom."""
    top = COLLAR_Y
    pts = [(COLLAR_W - 3.0, top), (COLLAR_W, top + 3.0), (COLLAR_W, top + COLLAR_H - 2.0), (COLLAR_W - 2.5, top + COLLAR_H)]
    y0 = top + COLLAR_H + 0.5
    ys = np.linspace(y0, y0 + THREADS * THREAD_H, THREADS * 18 + 1)
    f = ((ys - y0 - side * SLANT + phase) / THREAD_H) % 1.0
    pts += list(zip(THREAD_W + BULGE * np.sin(np.pi * f) ** 0.6, ys))
    y1 = ys[-1]
    a = np.linspace(0, math.pi / 2, 10)[1:]
    pts += list(zip(BASE_W + (THREAD_W - BASE_W) * np.cos(a), y1 + (BASE_Y - y1) * np.sin(a)))
    p = np.array(pts)
    p[:, 0] *= side
    return p


def draw_base(c, pose, m):
    """The screw base: silver, rounded like a can, with the light catching the top of each
    ridge of the thread, the glow warming its rim, and a dark tip underneath. When it spins,
    the thread turns as a screw does."""
    cx, cy = centre(pose)
    phase = THREAD_H * ((pose["spin"] / 360.0) % 1.0)
    tint, lit = light_colour(pose), min(level(pose), 1.5)
    m_inv = np.linalg.inv(m)

    def back(x, y):
        return (x * m_inv[0, 0] + y * m_inv[0, 1] + m_inv[0, 2] - cx,
                x * m_inv[1, 0] + y * m_inv[1, 1] + m_inv[1, 2] - cy)

    def tip_colours(x, y):
        bx, _ = back(x, y)
        return ramp([(-1.1, mix(TIP, INK, 0.3)), (-0.45, mix(TIP, WHITE, 0.3)), (0.1, TIP), (1.1, mix(TIP, INK, 0.4))],
                    bx / TIP_W)
    tip = soften([(-TIP_W, BASE_Y - 4), (TIP_W, BASE_Y - 4), (TIP_W * 0.45, BASE_Y + TIP_H),
                  (-TIP_W * 0.45, BASE_Y + TIP_H)], [0, 0, 7, 7]) + (cx, cy)
    c.part([move(m, tip)], tip_colours)

    y0 = COLLAR_Y + COLLAR_H + 0.5

    def colours(x, y):
        bx, by = back(x, y)
        u = bx / THREAD_W
        rgb = ramp([(-1.2, METAL[0]), (-0.85, METAL[1]), (-0.5, METAL[3]), (-0.28, METAL[4]), (0.05, METAL[3]),
                    (0.45, METAL[2]), (0.9, METAL[1]), (1.2, METAL[0])], u)
        v = ((by - y0 - SLANT * u - 1.8 * (1 - u * u) + phase) / THREAD_H) % 1.0
        rgb = rgb + np.where(by > y0, 20 * np.cos(np.pi * v), 0.0)[..., None]
        warm = (np.clip(1 - (by - COLLAR_Y) / 46, 0, 1) * 0.24 * lit)[..., None]
        return rgb + (np.array(tint, np.float32) - rgb) * warm
    shell = np.concatenate([base_side(1, phase), base_side(-1, phase)[::-1]]) + (cx, cy)
    c.part([move(m, shell)], colours)

    def grooves(layer):
        us = np.linspace(-1.15, 1.15, 36)
        for k in range(-1, THREADS + 1):
            y = y0 + k * THREAD_H - phase + SLANT * us + 1.8 * (1 - us * us)
            line = np.stack([cx + us * THREAD_W, cy + y], 1)
            layer.fill(move(m, ribbon(line, 1.8)), mix(METAL[0], INK, 0.45))
            layer.fill(move(m, ribbon(line + (0, 2.3), 1.2)), mix(METAL[4], tint, 0.15 * min(lit, 1.0)))
    threaded = soften([(-60, y0 + 0.5), (60, y0 + 0.5), (60, BASE_Y + 20), (-60, BASE_Y + 20)], 0) + (cx, cy)
    c.inside(move(m, inset(shell, LINE)), lambda layer: layer.inside(move(m, threaded), grooves))
    # The crimp where the rim meets the thread.
    us = np.linspace(-1, 1, 30)
    crimp = np.stack([cx + us * (COLLAR_W - 2.5), cy + COLLAR_Y + COLLAR_H + 1.6 * (1 - us * us)], 1)
    c.fill(move(m, ribbon(crimp, 2.2)), INK)


def draw_face(c, pose, m):
    cx, cy = centre(pose)
    spin = math.radians(pose["spin"])
    if math.cos(spin) < 0.1:                                # turned away
        return
    face = m @ shift(cx + pose["look"][0] + 0.8 * R * math.sin(spin), cy + pose["look"][1]) @ stretch(math.cos(spin), 1)
    inner = move(m, inset(glass_outline(cx, cy), LINE))

    def local(pts):
        return move(face, pts)

    def cheeks(layer):
        for side in (-1, 1):
            layer.fill(local(oval(side * CHEEKS[0], CHEEKS[1], CHEEK_RX, CHEEK_RY)), CHEEK)
    c.inside(inner, cheeks, 0.5)

    def features(layer):
        for side, state in zip((-1, 1), pose["eyes"]):
            draw_eye(layer, local, side * EYES[0], EYES[1], state)
        draw_mouth(layer, local, pose["mouth"])
    c.inside(inner, features)


def draw_eye(c, local, cx, cy, state):
    rx, ry = EYE_RX, EYE_RY
    us = np.linspace(-1, 1, 25)
    if state == "closed":                                   # asleep: a line curving down
        line = [(cx + u * rx * 1.15, cy + ry * (0.05 + 0.4 * (1 - u * u))) for u in us]
        c.fill(local(ribbon(line, [1.6 + 2.6 * math.sqrt(1 - u * u) for u in us])), INK)
        return
    if state == "happy":                                    # ^ ^
        line = [(cx + u * rx * 1.15, cy + ry * (0.45 - 0.9 * (1 - u * u) ** 0.85)) for u in us]
        c.fill(local(ribbon(line, [2.0 + 3.0 * math.sqrt(1 - u * u) for u in us])), INK)
        return
    if state == "dizzy":                                    # a swirl
        t = np.linspace(0, 3.2 * math.pi, 60)
        r = rx * 0.95 * t / t[-1]
        line = np.stack([cx + r * np.cos(t), cy + r * np.sin(t) * 1.1], 1)
        c.fill(local(ribbon(line, 2.6)), INK)
        return
    if state == "squint":                                   # > <
        side = 1 if cx < 0 else -1
        line = [(cx - side * rx, cy - ry * 0.6), (cx + side * rx * 0.8, cy), (cx - side * rx, cy + ry * 0.6)]
        c.fill(local(ribbon(dense(line, 1.0, closed=False), 4.2)), INK)
        return
    shut = state if isinstance(state, float) else 0.0
    if state == "wide":
        rx, ry = rx * 1.2, ry * 1.2
    c.fill(local(oval(cx, cy, rx * (1 + 0.08 * shut), max(ry * (1 - shut), 1.4))), EYE)
    if shut < 0.4:                                          # two shines
        c.fill(local(oval(cx - rx * 0.28, cy - ry * 0.38, rx * 0.36, ry * 0.3 * (1 - shut))), (255, 255, 255))
        c.fill(local(oval(cx + rx * 0.3, cy + ry * 0.35, rx * 0.15, ry * 0.12 * (1 - shut))), (255, 255, 255))


def draw_mouth(c, local, mouth):
    cx, cy = MOUTH
    us = np.linspace(-1, 1, 25)
    if mouth == "smile":
        line = [(cx + u * 13, cy + 7 * (1 - u * u)) for u in us]
        c.fill(local(ribbon(line, [1.6 + 2.2 * math.sqrt(1 - u * u) for u in us])), INK)
        return
    if mouth == "cat":                                      # :3, a w
        line = [(cx + u * 14, cy + 4 * abs(math.sin(math.pi * u)) + 1.5 * (1 - u * u)) for u in us]
        c.fill(local(ribbon(line, 2.6)), INK)
        return
    if mouth == "flat":
        c.fill(local(ribbon([(cx - 9, cy + 3), (cx + 9, cy + 3)], 2.8)), INK)
        return
    if mouth == "wobble":                                   # "ow ow ow": a wavy line
        pts = [(cx + u * 15, cy + 3 + 2.6 * math.sin(3 * math.pi * u)) for u in np.linspace(-1, 1, 25)]
        c.fill(local(ribbon(pts, 2.6)), INK)
        return
    if mouth == "o":
        c.fill(local(oval(cx, cy + 6, 6.5, 8.0)), INK)
        c.fill(local(oval(cx, cy + 6, 4.2, 5.6)), MOUTH_IN)
        return
    # Open: a D, flat along the top, with a tongue; "grin" is wider.
    hw, depth = (14.0, 16.0) if mouth == "open" else (19.0, 19.0)
    top = [(cx + u * hw, cy - 1 + 1.5 * (1 - u * u)) for u in us]
    bottom = [(cx + u * hw * 0.98, cy - 1 + depth * (1 - u * u) ** 0.65) for u in us[::-1]]
    lip = np.array(top + bottom[1:-1])
    c.fill(local(lip), INK)
    c.fill(local(inset(lip, 1.8)), MOUTH_IN)
    c.fill(local(oval(cx + 1, cy + depth * 0.68, hw * 0.55, depth * 0.28)), TONGUE)
    c.fill(local(ribbon(dense([(cx - hw * 0.92, cy - 0.5), (cx + hw * 0.92, cy - 0.5)], 1.0, closed=False), 2.4)), INK)


def shoulder(pose, side):
    cx, cy = centre(pose)
    return cx + side * SHOULDER[0] * math.cos(math.radians(pose["spin"])), cy + SHOULDER[1]


def capsule(a, b, r):
    """A straight bar of half-width r from a to b (round ends go on separately)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    n = np.array([-d[1], d[0]]) / max(float(np.hypot(*d)), 1e-9) * r
    return np.array([a + n, b + n, b - n, a - n])


def arm_line(side, lift, bend, start, turned=1.0):
    """The middle of the arm on one side, from the shoulder out, curving by `bend` degrees along
    its length, and which way it runs at each point along it."""
    n = 12
    theta = np.radians(lift + bend * np.linspace(0, 1, n))
    heading = np.stack([side * np.sin(theta) * turned, np.cos(theta)], 1)
    steps = (heading[:-1] + heading[1:]) / 2 * ARM / (n - 1)
    return np.array(start, float) + np.concatenate([[(0.0, 0.0)], np.cumsum(steps, 0)]), heading


def hand_at(side, lift, bend, start):
    """The middle of the hand of an arm posed so (not turned, not bent at an elbow)."""
    line, heading = arm_line(side, lift, bend, start)
    return line[-1] + heading[-1] * 3


def reach(side, start, target):
    """The lift and bend that put the middle of the hand of the arm starting at `start` on
    `target` (both in the bulb's own units). How far the hand is from the shoulder depends
    only on how far the arm bends, curling the hand up like an elbow, and the lift swings
    that round, so the bend is found first. (As Ember's arm does.)"""
    v = np.asarray(target, float) - start
    far = float(np.hypot(*v))
    lo, hi = 0.0, 120.0
    assert np.hypot(*hand_at(side, 0.0, hi, (0.0, 0.0))) <= far <= ARM + 3, f"the hand cannot reach {far:.1f} units"
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if np.hypot(*hand_at(side, 0.0, mid, (0.0, 0.0))) > far else (lo, mid)
    bend = (lo + hi) / 2
    h = hand_at(side, 0.0, bend, (0.0, 0.0))
    return math.degrees(math.atan2(side * v[0], v[1]) - math.atan2(side * h[0], h[1])), bend


def arm_shapes(side, lift, bend, start, turned=1.0, elbow=False):
    """The arm on one side (-1 left, 1 right): a stubby tube with a round hand, curving by
    `bend` degrees along its length, or with `elbow`, bending sharply half way, as a robot's
    would. `turned` narrows it from side to side as the bulb turns round."""
    if elbow:
        t1, t2 = math.radians(lift), math.radians(lift + bend)
        h1 = np.array([side * math.sin(t1) * turned, math.cos(t1)])
        h2 = np.array([side * math.sin(t2) * turned, math.cos(t2)])
        s = np.array(start, float)
        e = s + h1 * ARM / 2
        hand = e + h2 * (ARM / 2 + 3)
        return [capsule(s, e, ARM_R), capsule(e, e + h2 * ARM / 2, ARM_R), oval(*s, ARM_R), oval(*e, ARM_R),
                oval(*hand, HAND_R)]
    line, heading = arm_line(side, lift, bend, start, turned)
    along = np.gradient(line, axis=0)
    across = np.stack([-along[:, 1], along[:, 0]], 1)
    across /= np.maximum(np.hypot(across[:, 0], across[:, 1]), 1e-9)[:, None]
    tube = np.concatenate([line + across * ARM_R, (line - across * ARM_R)[::-1]])
    return [tube, oval(*line[0], ARM_R), oval(*(line[-1] + heading[-1] * 3), HAND_R)]


def arms(pose, m):
    """Both arms, each as (whether it is drawn in front of the bulb, its shapes)."""
    out = []
    spin = math.radians(pose["spin"])
    for a, side in enumerate((-1, 1)):
        lift, bend = pose["arms"][a], pose["bend"][a]
        if side == 1 and pose["grip"] is not None:
            # Holding the fishing rod: the hand goes exactly to the grip, however the bulb moves.
            lift, bend = reach(side, shoulder(pose, side), move(np.linalg.inv(m), [pose["grip"]])[0])
        # In front: when the pose says so, when it reaches across the glass, or when the
        # bulb has turned this arm's side towards us.
        front = pose["front"][a] or lift + 0.5 * bend > 178 or -side * math.sin(spin) > 0.3
        shapes = arm_shapes(side, lift, bend, shoulder(pose, side), math.cos(spin), pose["elbow"])
        out.append((front, [move(m, s) for s in shapes]))
    return out


def draw_legs(c, pose, m):
    if pose["seated"]:
        return
    turned = math.cos(math.radians(pose["spin"]))
    hip_y = -LEGS - 12
    for side, (swing, lift) in zip((-1, 1), pose["legs"]):
        length = LEGS + 12 - lift
        place = m @ shift(side * HIP * turned, hip_y) @ turn(-side * swing * turned)
        shape = soften([(-LEG_W, -4), (LEG_W, -4), (LEG_W + 2, length), (-LEG_W - 2, length)], [0, 0, 11, 11])
        c.part([move(place, shape)], LEG)
        # A darker sole at the bottom.
        sole = soften([(-LEG_W - 2, length - 7), (LEG_W + 2, length - 7), (LEG_W + 2, length), (-LEG_W - 2, length)],
                      [0, 0, 11, 11])
        c.inside(move(place, inset(shape, LINE)), lambda layer, sole=move(place, sole): layer.fill(sole, FOOT))


def draw_seated_feet(c, pose, m):
    turned = math.cos(math.radians(pose["spin"]))
    for side, (swing, lift) in zip((-1, 1), pose["legs"]):
        x, y = side * (HIP + 12) * turned, -7 - lift
        c.part([move(m, oval(x, y, 17, 12.5, tilt=side * (12 + swing)))], FOOT)
        c.stroke(move(m, oval(x, y, 8.5, 5.5, tilt=side * (12 + swing))), 1.2, mix(FOOT, INK, 0.35))


def bang(x, y, size, angle):
    """An exclamation mark standing on (x, y): a bar that narrows downwards, and a dot."""
    s = size
    bar = soften([(-0.2 * s, -s), (0.2 * s, -s), (0.09 * s, -0.33 * s), (-0.09 * s, -0.33 * s)], [0.12 * s, 0.12 * s, 0.06 * s, 0.06 * s])
    dot = oval(0, -0.11 * s, 0.11 * s)
    m = shift(x, y) @ turn(angle)
    return [move(m, bar), move(m, dot)]


def draw_fx(c, fx):
    for kind, *args in fx:
        if kind == "spark":
            x, y, size, angle = args
            if size < 1:
                continue
            c.fill(star(x, y, size + 2.2, angle, 0.3), SPARK_EDGE)
            c.fill(star(x, y, size, angle, 0.22), SPARK)
        elif kind == "colour-spark":                        # a sparkle in a colour of its own
            x, y, size, angle, colour = args
            if size < 1:
                continue
            c.fill(star(x, y, size + 2.2, angle, 0.3), mix(colour, INK, 0.45))
            c.fill(star(x, y, size, angle, 0.22), mix(colour, WHITE, 0.35))
        elif kind == "zap":                                 # a little blue-white spark of electricity
            x, y, size, angle, alpha = args
            if size < 2 or alpha <= 0.02:
                continue
            place = shift(x, y) @ turn(angle) @ stretch(size, size)
            bolt = move(place, [(0.0, 0.0), (0.36, -0.17), (0.3, 0.07), (0.66, -0.1), (0.58, 0.14), (1.0, 0.02)])
            fork = move(place, [(0.33, 0.0), (0.5, 0.26), (0.46, 0.36)])
            middle = bolt.mean(0)
            c.haze(oval(*middle, size * 0.5), (140, 186, 255), 7, 0.7 * alpha)

            def paint(layer, bolt=bolt, fork=fork, size=size):
                for line, wide in ((bolt, 1.0), (fork, 0.75)):
                    layer.stroke(line, max(4.0, size * 0.2) * wide, ZAP_EDGE)
                for line, wide in ((bolt, 1.0), (fork, 0.75)):
                    layer.stroke(line, max(1.8, size * 0.085) * wide, ZAP)
                layer.fill(star(*bolt[-1], size * 0.32, 15, 0.3), ZAP_EDGE)
                layer.fill(star(*bolt[-1], size * 0.21, 15, 0.22), ZAP)
            lo, hi = bolt.min(0) - size * 0.4, bolt.max(0) + size * 0.4
            c.inside(None, paint, alpha, area=(*lo, *hi))
        elif kind == "bang":                                # "!" for a bright idea
            x, y, size, angle, alpha = args
            if size < 2 or alpha <= 0.02:
                continue
            shapes = bang(x, y, size, angle)

            def paint(layer, shapes=shapes):
                layer.part(shapes, BANG)
                # A paler cap on the bar: the two rounded corners at its top, joined up.
                layer.fill(inset(shapes[0], LINE + 0.5)[:len(shapes[0]) // 2], mix(BANG, WHITE, 0.5))
            lo, hi = np.min([s.min(0) for s in shapes], 0) - 4, np.max([s.max(0) for s in shapes], 0) + 4
            c.inside(None, paint, alpha, area=(*lo, *hi))
        elif kind == "ping":                                # little lines standing out round something
            x, y, r, length, alpha = args
            if alpha <= 0.02:
                continue
            for a in (-165, -128, -90, -52, -15):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                line = [(x + r * ca, y + r * sa), (x + (r + length) * ca, y + (r + length) * sa)]

                def paint(layer, line=line):
                    layer.stroke(line, 5.4, INK)
                    layer.stroke(line, 2.6, BANG)
                c.inside(None, paint, alpha, area=(min(line[0][0], line[1][0]) - 4, min(line[0][1], line[1][1]) - 4,
                                                   max(line[0][0], line[1][0]) + 4, max(line[0][1], line[1][1]) + 4))


def render(pose):
    """The pose, drawn."""
    pose = {**DEFAULT, **pose}
    c = Canvas()
    m = whole(pose)
    draw_glow(c, pose, m)
    draw_rays(c, pose, m)
    draw_spots(c, pose, m)
    draw_legs(c, pose, m)
    limbs = arms(pose, m)
    for front, shapes in limbs:
        if not front:
            c.part(shapes, LIMB)
    draw_glass(c, pose, m)
    draw_base(c, pose, m)
    draw_face(c, pose, m)
    for front, shapes in limbs:
        if front:
            c.part(shapes, LIMB)
    if pose["seated"]:
        draw_seated_feet(c, pose, m)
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


def animate(clip, seconds, fps, step=None):
    """Samples clip(t) through one turn of the loop and lets the arms swing, and returns the
    frames as (pose, milliseconds). The hum never stops, so every frame is one of its own.

    The clip is sampled about 500 times a second, a whole number of times to each frame (at 10,
    20 or 25 frames a second, exactly 500)."""
    if step is None:
        step = 1 / (fps * max(1, round(500 / fps)))
    n = int(round(seconds / step))
    poses = [{**DEFAULT, **clip(i * step), "tick": i * step, "loop": seconds} for i in range(n)]
    lifts = np.array([p["arms"] for p in poses], np.float64)
    targets = lifts.copy()
    stiff = np.array([p["stiff"] for p in poses], np.float64)[:, None]
    omega = 2 * math.pi * ARM_HZ
    blur = np.exp(-0.5 * (np.arange(-24, 25) * step / 0.012) ** 2)
    blur /= blur.sum()

    def smoothed(a):
        return np.stack([np.convolve(np.tile(a[:, k], 3), blur, "same")[n:2 * n] for k in range(a.shape[1])], 1)

    for a, side in enumerate((-1, 1)):
        root = np.array([move(whole(p), [shoulder(p, side)])[0] for p in poses])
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
    # A stiff arm (a robot's) goes where it is put, with only a little of the spring's bounce.
    lifts = lifts * (1 - stiff) + targets * stiff

    every = int(round(1 / fps / step))
    assert abs(every * step - 1 / fps) < 1e-9, "the frame rate has to divide the sampling rate, or the loop drifts"
    frames = []
    for k, i in enumerate(range(0, n, every)):
        # Whole milliseconds that add up to the loop's length: at 15 frames a second, 67, 66, 67...
        ms = round(1000 * (k + 1) / fps) - round(1000 * k / fps)
        frames.append(({**poses[i], "arms": (round(float(lifts[i, 0]), 1), round(float(lifts[i, 1]), 1))}, ms))
    return frames


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease(t, a=0.0, b=1.0):
    """0 before a, 1 after b, gliding between."""
    return smooth((t - a) / (b - a))


def bump(t, start, rise, hold, fall):
    """0, gliding up to 1 over `rise`, staying for `hold`, gliding back over `fall`."""
    return ease(t, start, start + rise) * (1 - ease(t, start + rise + hold, start + rise + hold + fall))


def blink(t, at):
    """The eyes for a blink that starts at `at`: quick to shut, a little slower to open."""
    for until, lids in ((0.05, 0.6), (0.15, 1.0), (0.20, 0.65)):
        if at <= t < at + until:
            return (lids, lids)
    return None


OPEN, WIDE, HAPPY, CLOSED = ("open", "open"), ("wide", "wide"), ("happy", "happy"), ("closed", "closed")
SQUINT = ("squint", "squint")
MIDDLE = -(LEGS + BASE_Y)               # the middle of the round part of the glass, standing
TOP = MIDDLE - R                        # the top of the glass, standing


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


def flare_burst(t, start, length, dy=0.0, count=10, size=14.0, seed=0.0, spread=80.0):
    """Sparkles thrown out from all round the glass of the standing bulb (moved `dy` down, or
    up if negative), growing and fading."""
    u = (t - start) / length
    if not 0 <= u <= 1:
        return ()
    out = []
    for i in range(count):
        a = 2 * math.pi * (i / count) + seed
        r = R * 1.08 + spread * u ** 0.6 * (0.8 + 0.2 * math.sin(3.1 * i + seed))
        s = size * math.sin(math.pi * min(1.0, u * 1.25)) * (0.7 + 0.3 * math.cos(2.3 * i))
        x, y = r * math.cos(a), MIDDLE + dy + r * math.sin(a) * 1.08 + 24 * u * u
        if y > -20:
            continue                                        # not into the floor
        out.append(("spark", round(x, 1), round(y, 1), round(s, 1), round(30 * u + 15 * i)))
    return tuple(out)


def zap(x, y, size, angle, alpha=1.0):
    return (("zap", round(x, 1), round(y, 1), size, angle, alpha),)


# ---------------------------------------------------------------- the clips

def idle(t):
    """Stands about, glowing, with a faint hum. Blinks and looks about; then its light
    flickers off and on, which it looks up at in surprise, and it glows up happily."""
    eyes = blink(t, 0.7) or blink(t, 4.45) or OPEN
    right = bump(t, 1.2, 0.25, 0.65, 0.25)
    left = bump(t, 2.4, 0.25, 0.45, 0.25)
    look = (9 * right - 9 * left, -4 * left)
    light, mouth, fx = 1.0, "smile", ()
    if 3.35 <= t < 3.45 or 3.55 <= t < 3.65:               # off...
        light = 0.0
    elif 3.45 <= t < 3.55:                                 # ...on, off...
        light, fx = 0.75, zap(60, MIDDLE + 84, 32, -24)
    elif 3.65 <= t < 3.75:                                 # ...and on again
        fx = zap(-62, MIDDLE + 80, 33, 204)
    startled = bump(t, 3.65, 0.06, 0.55, 0.3)
    glowing = bump(t, 4.75, 0.3, 0.45, 0.4)
    if startled > 0.3:
        eyes, mouth = WIDE, "o"
    if glowing > 0.35:
        eyes, mouth = HAPPY, "grin"
    look = (look[0], look[1] - 7 * startled)
    return dict(eyes=eyes, mouth=mouth, look=(round(look[0], 1), round(look[1], 1)), light=light + 0.45 * glowing,
                squash=-0.05 * startled - 0.02 * glowing + 0.006 * math.sin(2 * math.pi * 12 * t / 6.0),
                dy=-5 * startled, lean=1.2 * right - 1.2 * left,
                arms=(26 + 34 * startled + 30 * glowing, 26 + 34 * startled + 30 * glowing),
                fx=fx + flare_burst(t, 4.95, 0.7, count=7, size=9, seed=0.5, spread=45))


def walk(t):
    """A waddle on stubby legs: rocks from foot to foot, lifting the free one, arms swinging
    the other way."""
    u = 2 * math.pi * t / 0.5
    side = math.sin(u)
    left, right = max(0.0, side), max(0.0, -side)
    return dict(look=(6.0, 0.0), lean=1.5 + 4.0 * side, dy=-5.0 * abs(side), dx=2.0 * side,
                squash=0.025 * math.cos(u) ** 2,
                legs=((4 * left, 12 * left ** 0.8), (4 * right, 12 * right ** 0.8)),
                arms=(30 + 16 * side, 30 - 16 * side))


def glow_bop(t):
    """Shown during every built-in dance move, which adds its own body motion on top: arms
    up, a big grin, and the glow pulsing brighter on every beat, with a twinkle."""
    u = 2 * math.pi * t / 1.0
    beat = (t % 0.5) / 0.5
    pulse = math.exp(-beat * 5)
    return dict(eyes=HAPPY, mouth="grin", arms=(140 + 12 * math.sin(u), 140 - 12 * math.sin(u)),
                light=1.1 + 0.6 * pulse, glow=1.0 + 0.15 * pulse,
                fx=burst(beat, 0.0, 0.6, (0, TOP - 10), 70, count=4, size=10, seed=0.4 if t % 1 < 0.5 else 1.2))


CHIN, CHIN_BEND = 200.0, 22.0           # the right arm, its hand on its chin
THINK = dict(eyes=(0.2, 0.2), look=(-7.0, -7.0), mouth="flat", lean=-3.0, light=0.3, hum=0.4,
             arms=(24.0, CHIN), bend=(0.0, CHIN_BEND))


def bright_idea(t):
    """Four beats. It stands thinking, a hand on its chin and its light dim; then *ping*: a
    "!" pops up over it and it flares up brilliantly with rays and sparkles, jumps with its
    arms up, lands, and settles back down to think again."""
    ping = 0.75
    if t < ping:                                           # thinking, tapping its chin
        tap = math.sin(2 * math.pi * t / 0.375)
        dawn = ease(t, 0.45, ping)                         # the idea coming
        return dict(THINK, light=0.3 + 0.04 * math.sin(2 * math.pi * t / 0.75) + 0.12 * dawn,
                    bend=(0.0, CHIN_BEND + 8 * tap * (1 - dawn)), eyes=(0.2 * (1 - dawn), 0.2 * (1 - dawn)),
                    look=(-7 + 7 * dawn, -7.0))
    since = t - ping
    pop = min(1.0, since / 0.08)
    size = 64 * (0.5 + 0.5 * pop + 0.18 * math.sin(math.pi * min(1.0, since / 0.2)))
    fade = 1 - ease(t, 1.42, 1.62)
    sparkle = flare_burst(t, ping + 0.02, 0.7, count=12, size=15, seed=0.3, spread=90) \
        + flare_burst(t, ping + 0.3, 0.55, dy=-30, count=8, size=11, seed=0.9, spread=60)
    if t < 0.92:                                           # the idea: eyes wide, a crouch for the jump
        u = ease(t, ping, 0.9)
        pose = dict(eyes=WIDE, mouth="o", light=2.0, rays=ease(t, ping, ping + 0.1), ray_phase=2 * since,
                    squash=0.1 * u, arms=(24 + 40 * u, CHIN - 136 * ease(t, ping, ping + 0.06)), bend=(0.0, CHIN_BEND * (1 - u)),
                    look=(0.0, -4.0))
        dy = 0.0
    elif t < 1.37:                                         # the jump
        u = (t - 0.92) / 0.45
        dy = -48 * math.sin(math.pi * u)
        pose = dict(eyes=HAPPY, mouth="grin", light=2.0, rays=1.0, ray_phase=2 * since, dy=dy,
                    squash=-0.07 * math.sin(math.pi * u) + 0.1 * (1 - ease(u, 0, 0.15)), arms=(145.0, 145.0))
    else:                                                  # landing, and settling back to think
        u = (t - 1.37) / 0.63
        land = math.sin(math.pi * min(1.0, u / 0.25)) * (1 - ease(u, 0, 0.5))
        dim = ease(u, 0.12, 0.85)
        back = ease(u, 0.15, 0.85)
        pose = dict(eyes=HAPPY if u < 0.4 else (0.2 * back, 0.2 * back), mouth="grin" if u < 0.25 else ("smile" if u < 0.6 else "flat"),
                    light=2.0 - 1.7 * dim, rays=1 - ease(u, 0.0, 0.45), ray_phase=2 * since, squash=0.09 * land,
                    arms=(145 - 121 * back, 145 + (CHIN - 145) * ease(u, 0.2, 0.9)), bend=(0.0, CHIN_BEND * ease(u, 0.5, 0.95)),
                    look=(-7.0 * back, -7.0 * back), lean=-3.0 * back, hum=1 - 0.6 * back)
        dy = 0.0
    top = TOP + dy - 16
    fx = (("ping", 2.0, round(top - size * 0.55, 1), round(size * 0.62, 1), round(10 + 8 * pop, 1),
           round(1 - ease(since, 0.1, 0.25), 2)),) if since < 0.25 else ()
    fx += (("bang", 2.0, round(top, 1), round(size, 1), 6.0, round(fade, 2)),) if fade > 0 else ()
    pose["fx"] = fx + sparkle
    return pose


ROBOT = {   # left arm, right arm, their bends at the elbow, lean, dx, look, squash: one robot pose a half-beat
    "rest": (26, 26, 0, 0, 0, 0, 0, 0.0),
    "left": (92, 20, 88, 0, -4, -6, -6, 0.0),
    "right": (20, 92, 0, 88, 4, 6, 6, 0.0),
    "low": (90, 90, -90, -90, 0, 0, 0, 0.06),
    "up": (138, 138, 0, 0, 0, 0, 0, -0.04),
    "point_l": (128, 34, 40, 0, -3, -4, -5, -0.02),
    "point_r": (34, 128, 0, 40, 3, 4, 5, -0.02),
    "goal": (92, 92, 88, 88, 0, 0, 0, 0.0),
}
FLICKER_MOVES = ["left", "right", "low", "up", "point_l", "point_r", "goal", "rest"]
# The light, frame by frame through each half-beat (20 frames a second): 0 off, z back on
# with a zap, 1 on.
FLICKER_LIGHT = ["0z111", "0z0z1", "0z111", "0z0z1", "0z0z0", "z1111", "11111", "11111"]
ZAPS = [(64, 72, 32, -20), (-68, 62, 33, 200), (64, -72, 30, -48), (-60, -78, 31, 228),
        (78, 18, 33, -6), (-80, 8, 32, 186), (40, -96, 30, -70), (-42, -94, 30, 250)]


def flicker(t):
    """Four beats of a jerky robot dance: on every half-beat it snaps into a new pose, and
    its light stutters off and on in time, with little sparks of electricity. Then it
    finishes with its arms up and its light steady, and drops back to rest."""
    frame = int(t * 20 + 1e-6)
    k, j = divmod(frame - 1, 5)                            # the moves land a frame after each half-beat
    if frame == 0:
        k, j = 7, 4
    name = FLICKER_MOVES[k]
    la, ra, lb, rb, lean, dx, look, squash = ROBOT[name]
    state = FLICKER_LIGHT[k][j]
    light = {"0": 0.0, "z": 1.15, "1": 1.0}[state]
    fx = ()
    if state == "z":
        x, y, size, angle = ZAPS[(k * 2 + j) % len(ZAPS)]
        fx = zap(x, MIDDLE + y, size, angle)
    pose = dict(eyes=OPEN, mouth="flat", arms=(la, ra), bend=(lb, rb), elbow=name != "rest", lean=lean, dx=dx,
                look=(look, 0.0), squash=squash, light=light, stiff=0.85, fx=fx, hum=0.5)
    if name == "goal":
        pose.update(eyes=HAPPY, mouth="grin", light=1.15)
    if name == "rest":                                     # back to rest, the spring easing the arms down
        pose.update(stiff=0.0, mouth="smile")
    return pose


def disco_spots(t, hue, pulse):
    """Ten spots of coloured light on two rings round the bulb, turning opposite ways, once
    round each in a loop, twinkling."""
    out = []
    for k in range(10):
        ring = k % 2
        a = 2 * math.pi * (k / 10 + (t / 4.0) * (1 if ring == 0 else -1))
        rx, ry = (132.0, 104.0) if ring == 0 else (104.0, 128.0)
        twinkle = 0.5 + 0.5 * math.sin(2 * math.pi * 2 * t + 1.7 * k)
        out.append((round(rx * math.cos(a), 1), round(ry * math.sin(a) + 6, 1), round(8.5 + 3.0 * pulse + 1.5 * twinkle, 1),
                    rainbow(hue + k / 10 + 0.5, 0.7, 1.0), round(0.55 + 0.4 * twinkle, 2)))
    return tuple(out)


def disco_glow(t):
    """Eight beats, swaying and spinning while its light goes smoothly round the rainbow and
    throws spots of coloured light all round it, like a disco light."""
    hue = (t / 4.0) % 1.0
    beat = (t % 0.5) / 0.5
    pulse = math.exp(-beat * 4)
    pose = dict(eyes=HAPPY, mouth="grin", tint=rainbow(hue), light=1.2 + 0.25 * pulse, spots=disco_spots(t, hue, pulse))
    if t < 1.0 or 2.0 <= t < 3.0:                          # sway, and point up on the second go
        s = math.sin(2 * math.pi * t)
        pointing = 2.0 <= t < 3.0
        pose.update(lean=6 * s, dx=10 * s, look=(5 * s, 0.0), squash=0.03 * abs(math.sin(2 * math.pi * t)) ** 2)
        if pointing:
            up = bump(t, 2.0, 0.12, 0.26, 0.12) - bump(t, 2.5, 0.12, 0.26, 0.12)
            pose.update(arms=(70 + 75 * max(-up, 0) - 40 * max(up, 0), 70 + 75 * max(up, 0) - 40 * max(-up, 0)),
                        eyes=OPEN if abs(up) > 0.5 else HAPPY)
        else:
            pose.update(arms=(70 + 40 * s, 70 - 40 * s))
    else:                                                  # spin round, one way and then the other
        start = 1.0 if t < 2.0 else 3.0
        u = (t - start) / 1.0
        way = 1 if start == 1.0 else -1
        pose.update(spin=way * 360 * ease(u, 0.05, 0.85), dy=-16 * math.sin(math.pi * u), squash=-0.03 * math.sin(math.pi * u),
                    arms=(70 + 30 * math.sin(math.pi * u), 70 + 30 * math.sin(math.pi * u)))
    return pose


def carried(t):
    """Picked up: eyes wide, a little "o", arms flailing, legs pedalling, the light
    flickering nervously."""
    u = 2 * math.pi * t / 0.4
    frame = int(round(t * 20)) % 8
    light = (1.0, 0.55, 1.05, 0.2, 0.9, 1.0, 0.4, 1.0)[frame]
    return dict(eyes=WIDE, mouth="o", squash=-0.04, lean=1.5 * math.sin(u), light=light, hum=0.0,
                arms=(100 + 30 * math.sin(u), 100 - 30 * math.sin(u)),
                legs=((6 + 8 * math.sin(u + 1.0), 4 + 4 * math.sin(u + 1.0)), (6 - 8 * math.sin(u + 1.0), 4 - 4 * math.sin(u + 1.0))),
                fx=zap(74, MIDDLE - 40, 30, -40, 1.0) if frame == 4 else ())


def falling(t):
    """Dropped: arms up, legs trailing, eyes wide, mouth open in alarm."""
    u = 2 * math.pi * t / 0.24
    return dict(eyes=WIDE, mouth="open", squash=-0.06, light=1.1 + 0.1 * math.sin(u),
                arms=(140 + 8 * math.sin(u), 140 + 8 * math.sin(u + 1.6)),
                legs=((10 + 4 * math.sin(u), 6), (10 + 4 * math.sin(u + 2.0), 6)))


SITTING = dict(seated=True, arms=(38.0, 38.0))


def sitting(t):
    """Sat down with its feet out in front, its glow calm. Blinks and waggles its feet."""
    eyes = blink(t, 1.4) or blink(t, 3.6) or OPEN
    waggle = 9 * math.sin(2 * math.pi * (t - 2.0) / 0.45) * bump(t, 2.0, 0.12, 0.66, 0.12)
    return dict(SITTING, eyes=eyes, light=0.92, legs=((round(waggle, 1), 0.0), (round(-waggle, 1), 0.0)),
                mouth="cat" if 2.0 < t < 3.0 else "smile", lean=1.0 * math.sin(2 * math.pi * t / 5.0))


def asleep(t):
    """Dozing where it sits, eyes shut, dimmed to a faint orange glow in its filament. The
    app adds the breathing and the Zs."""
    breath = math.sin(2 * math.pi * t / 4.0)
    return dict(SITTING, eyes=CLOSED, mouth="o" if breath > 0.3 else "smile", light=0.2 + 0.04 * breath, hum=0.4,
                lean=2.0, arms=(30.0, 30.0), look=(0.0, 3.0))


# Where the right hand holds the fishing rod, in units (from the point between the feet, up
# negative). The app draws the rod, the line, the float and the pond, and the rod's handle runs
# from here back past the base. Waiting, the arm is held out from the side of the base; reeling
# in, it is pulled in a little higher and nearer.
HOLD_GRIP = (72.0, -96.0)
REEL_GRIP = (60.0, -108.0)


def fishing(t):
    """Waiting for a bite by the pond, the fishing rod held out over the water in its right hand:
    hums softly at a calm, steady glow, watches the float with a blink now and then, and its
    light swells a little as it breathes."""
    breath = math.sin(2 * math.pi * t / 2.0)
    eyes = blink(t, 1.3) or blink(t, 3.1) or OPEN
    return dict(eyes=eyes, look=(9.0, 4.0), mouth="smile", grip=HOLD_GRIP, squash=0.01 * breath,
                light=0.95 + 0.04 * breath, hum=0.6, arms=(22 + 3 * breath, 80.0))


def reeling(t):
    """Reeling in a catch: leant back, eyes squeezed shut and mouth set, it tugs on the rod
    twice a loop, its light flaring with each pull."""
    u = (t % 0.4) / 0.4
    pull = ease(u, 0.0, 0.3) * (1 - ease(u, 0.45, 1.0))
    return dict(eyes=SQUINT, look=(5.0, 2.0), mouth="flat", grip=REEL_GRIP, lean=-4.0 - 2.5 * pull,
                squash=0.02 * pull, light=1.05 + 0.3 * pull, glow=1.0 + 0.15 * pull, hum=0.3,
                legs=((5.0, 0.0), (5.0, 0.0)), arms=(45 + 25 * pull, 80.0))


CLIPS = {
    # key: file name (without the grid size and the ending), name in the Dance move menu, the
    # clip, its length, frames a second (the length times the frames a second has to be a whole
    # number, so a loop is exactly as long as it should be), and saved pixels per unit (the
    # fishing clips are shown for a long while as a buddy waits for a bite, so they are kept
    # small in memory, as every other buddy's are)
    "idle": ("idle", None, idle, 6.0, 10, 1.0),
    "walk": ("walk", None, walk, 0.5, 20, 1.0),
    "sit": ("sit", None, sitting, 5.0, 10, 1.0),
    "sleep": ("sleep", None, asleep, 4.0, 10, 1.0),
    "dance": ("dance", "Glow Bop", glow_bop, 1.0, 20, 1.0),
    "dance_bright_idea": ("dance_bright_idea", "Bright Idea", bright_idea, 2.0, 20, 0.9),
    "dance_flicker": ("dance_flicker", "Flicker", flicker, 2.0, 20, 0.9),
    "dance_disco_glow": ("dance_disco_glow", "Disco Glow", disco_glow, 4.0, 20, 0.8),
    "drag": ("drag", None, carried, 0.40, 20, 1.0),
    "fall": ("fall", None, falling, 0.24, 25, 1.0),
    "fish_hold": ("fish_hold", None, fishing, 4.0, 10, 0.75),
    "fish_reel": ("fish_reel", None, reeling, 0.8, 15, 0.75),
}

SHEET_COLUMNS = 10                      # frames across a sprite sheet; more frames start a new row
SHEET_FORMAT = "webp"                   # "webp" (small; see save_clip) or "png" (exact, about six times the size)


def save_clip(stem, images):
    """Saves a clip's frames as one picture: a sprite sheet with the grid size in its name
    (idle_10x6.webp). Returns the file name and the grid.

    Lightbulb is all soft glow, which PNG stores badly, so the sheets are WebP pictures, a
    little lossy in their colours and exact in their transparency. (These are single
    pictures; it is animated WebP Godot cannot read.)"""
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
    """Renders one clip: its frames cropped to what they use, their timings, where the feet are
    in the cropped frames, and the clip's points there: "grip", where the hand holds the
    fishing rod, if it does."""
    _, _, clip, seconds, fps, density = CLIPS[key]
    timeline = animate(clip, seconds, fps)
    use_density(density)
    images = render_all([pose for pose, _ in timeline], density)
    used = np.max([im[..., 3] for im in images], axis=0) > 0
    ys, xs = np.nonzero(used.any(axis=1))[0], np.nonzero(used.any(axis=0))[0]
    assert xs[0] > 0 and ys[0] > 0 and xs[-1] < W - 1 and ys[-1] < H - 1, f"{key} runs off the canvas"
    x0, y0, x1, y1 = max(xs[0] - 2, 0), max(ys[0] - 2, 0), xs[-1] + 3, ys[-1] + 3
    anchor = [round(-X0 * OUT - x0, 1), round(-Y0 * OUT - y0, 1)]
    points = {}
    grips = {pose["grip"] for pose, _ in timeline} - {None}
    if grips:
        assert len(grips) == 1, f"{key} moves its grip, but the app draws the rod in one place"
        gx, gy = grips.pop()
        points["grip"] = [float(round(anchor[0] + gx * OUT, 1)), float(round(anchor[1] + gy * OUT, 1))]
    return [Image.fromarray(im[y0:y1, x0:x1], "RGBA") for im in images], [ms for _, ms in timeline], anchor, points


def main():
    previous = json.loads((PACK / "character.json").read_text()) if (PACK / "character.json").exists() else {}
    # (The mouth, in heights forward of the middle and up from the feet, is where a treat is eaten;
    # the face in each fishing clip, there and how far it reaches, is kept clear of the rod. Both are
    # set by hand in character.json and kept from it, as is anything that puts right where its hat
    # sits or how it looks in a colour variant: see docs/MAKING_CHARACTERS.md.)
    manifest = {"name": "Lightbulb", "height": 150, "facing": "right", "mouth": previous.get("mouth", [0.0, 0.48]),
                **{key: previous[key] for key in ("faces", "hats", "hatWidth", "hatUnder", "skin", "mainColour") if key in previous},
                "removeBackground": False, "clips": {}}
    use_density(1.0)
    standing = render({})[..., 3].any(axis=1).sum()            # how tall the mate is standing still, in saved pixels
    rows, pixels = [], 0
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    old = json.loads((PACK / "character.json").read_text()) if (PACK / "character.json").exists() else {"clips": {}}
    for key, (file, name, _, _, _, density) in CLIPS.items():
        if only and key not in only:
            if key in old["clips"]:
                manifest["clips"][key] = old["clips"][key]
            continue
        images, durations, anchor, points = build(key)
        file, columns, grid_rows = save_clip(file, images)
        entry = {"file": file, "columns": columns, "rows": grid_rows, "count": len(images), "durations": durations,
                 "anchor": anchor}
        if density != 1.0:
            entry["scale"] = round(1 / density, 4)              # saved smaller: drawn back up to full size
        if name:
            entry["name"] = name
        # The app draws the fishing rod from "grip", in the frames' own pixels like the anchor.
        entry.update(points)
        manifest["clips"][key] = entry
        if key == "idle":
            # The app makes the idle clip, at its tallest, `height` pixels high. Its glow-up
            # reaches above where it stands still, so allow for it.
            manifest["height"] = round(150 * (images[0].height - 4) / standing)
        rows.append(images)
        pixels += len(images) * images[0].width * images[0].height
        print(f"{file}: {len(images)} frames of {images[0].width}x{images[0].height}, {sum(durations) / 1000:.2f}s, "
              f"{(PACK / file).stat().st_size // 1024} KB" + "".join(f", {k} {v}" for k, v in points.items()))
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
