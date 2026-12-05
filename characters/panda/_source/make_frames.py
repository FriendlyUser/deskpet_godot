#!/usr/bin/env python3
"""Draws Panda and builds every animation in its pack.

    python3 make_frames.py                # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet        # also saves sheet.png, frames of every clip on one page
    python3 make_frames.py walk drag      # rebuilds only the clips named
    python3 make_frames.py --turn         # saves turn.png: the model standing, seen from eight sides
    python3 make_frames.py --compare      # saves compare.png: the model beside the picture it follows
    python3 make_frames.py --showcase     # draws docs/panda.png, its picture in the README
    python3 make_frames.py --look walk 0 0.16 0.32    # saves look.png: those moments of a clip, side by side

No picture is cut up here. Panda is a model in three dimensions, described by this script as
a handful of solids, and drawn afresh for every frame: for each pixel, a straight line is
followed from the eye into the scene until it meets the model, and the pixel is painted by
what it met there and how the light falls on it. The numbers that give the model its shape
were fitted to the four views of reference.webp (from the front, the back, and three-quarters
on from the front and from behind) until the model drawn from each of those four places lay
on top of its view: by fit_model.py, beside this script, and then by eye.

Most of its parts are given by their cross-sections: at each point along a part's axis, how
wide it is and how deep in front and behind. Its head, its body and its arms are made that
way, which is what lets the head be wide at the cheeks and flat underneath, and the body a
pear that is fuller in front, at the belly, than behind.

Because it is a real solid seen from a real place, it can turn right round, look about, nod,
open its mouth, sit down and roll over, and what is painted on it turns with it.

Each clip is a small function of time that returns a pose. Its ears, its arms and its tail
are not posed by hand beyond that: springs carry them, pushed about by how the rest of it
moves, so they lag behind a hop and swing when it lands. Each pose is then stood on the floor
of the picture, so that nothing sinks below it.

The sheets, their .import files and character.json are written by build_pack in
tools/chibi_art.py, as for the other buddies. Needs numpy and pillow. This folder starts with
"_", so the app does not load anything from it.
"""
import json
import math
import multiprocessing
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
F = np.float32

# ---------------------------------------------------------------- sizes
# Positions are in units. x is to our right, y is up from the floor and z is towards us;
# x = 0, z = 0 is between its feet. Standing, Panda is about 285 units tall to the tops of its
# ears, and a unit is a pixel of a frame saved at full size.

# This can be set from outside for a quick look at a change, which is rougher but several times
# faster: PANDA_SS=1 python3 make_frames.py walk. Build without it to keep.
SS = int(os.environ.get("PANDA_SS", 3))                    # drawn this many times larger and averaged down, for smooth edges
DENSITY = 1.0                            # saved pixels per unit, for a clip saved at full size
X0, Y0, X1, Y1 = -330, -50, 330, 520     # the sheet it is drawn on, in units across and up from the anchor

# The eye: in front of it and a little above, looking a little down, as in the picture it was
# fitted to, so the far foot is seen a little higher than the near one.
CAM_UP, CAM_FAR, CAM_DOWN = 215.0, 900.0, 7.0 # how high the eye is, how far from its middle, and how far it looks down (degrees)

# The head: wide at the cheeks, domed above them and flat underneath, and nearly as deep as it
# is wide. Its outline above and below its widest height is a "superellipse": 2 is an oval,
# more is squarer.
HEAD = (0.0, 196.0, 9.0)                 # its middle: the height at which it is widest
HEAD_RX, HEAD_FRONT, HEAD_BACK = 66.5, 65.0, 67.0 # half as wide, and how deep in front of its middle and behind
HEAD_UP, HEAD_DOWN = 75.0, 44.0          # how far it goes above its middle, and below
HEAD_N_UP, HEAD_N_DOWN = 2.05, 2.1       # how square its outline is above the middle and below
HEAD_SQUARE = 2.45                       # and how square it is seen from above
NECK = (0.0, 166.0, 0.0)                 # the head turns, nods and tips about this

# What is on its face, in the head's own measurements (from its middle): across and up.
PATCH = (31.5, 15.0, 17.0, 22.5, 39.0)   # each black eye patch: out from the middle, up, half as wide, half as tall, and
                                         # how far its top leans towards the middle, in degrees
EYE = (28.0, 15.0)                       # an eye: how far out from the middle, and up
EYE_R, PUPIL_R = 11.2, 8.0               # the pale ring round an eye and the dark of it: how big
GLINT = (3.1, 3.5, 2.7)                  # the glint in an eye: to our right of its middle, above it, and how big
LID_LINE = 1.5                           # the pale line a shut eye makes: half as thick
# The muzzle is a soft bump on the front of its face; the nose sits on top of it.
MUZZLE = (0.0, -4.0, 19.0, 19.5)         # across, up, half as wide, half as tall
MUZZLE_OUT, MUZZLE_DEEP = 21.0, 20.0     # how far it stands out from the face, and half as deep as it is
NOSE = (0.0, 0.5, 7.6, 5.4, 6.0)         # across, up, half as wide, half as tall, half as deep
NOSE_OUT = 4.0                           # how far the nose stands out from the muzzle
# Its mouth, shut, is a line down from its nose that parts into two curves, like a "w".
MOUTH_Y = -15.5                          # how high the curves hang from
SMILE = (9.0, 3.6, 0.85)                 # each curve: half as wide, how far it hangs down, half as thick as its line
# Open, it is a hollow under its nose, with a chin that drops below it.
GAPE = (15.0, 19.0, 17.0)                # the hollow, wide open: half as wide, half as tall, how deep
CHIN = (0.0, -21.0, 17.0, 9.0, 12.0, 15.0)   # the chin: across, up, half as wide, half as tall, half as deep; how far it drops

# An ear: a thick round disc that stands on a corner of its head, hollowed a little in front.
EAR_AT = (50.0, 57.0, -9.0)              # its middle, from the head's middle: out, up, forward
EAR_R, EAR_THICK = 21.5, 14.0            # half as wide, and half as thick from front to back
EAR_LEAN = (46.0, -8.0)                  # degrees it leans outwards, and backwards
EAR_DISH = (14.0, 6.0)                   # the hollow in its front: half as wide, and how deep

# The body: at each of these heights it is so wide, so deep in front and so deep behind. Its
# top is hidden by the head. White, but for the black that goes over its shoulders.
BODY_AT = (26.0, 31.0, 40.0, 54.0, 72.0, 92.0, 115.0, 138.0, 158.0, 176.0)
BODY_WIDE = (0.0, 19.0, 38.5, 59.0, 67.0, 62.5, 59.5, 60.0, 48.5, 45.0)
BODY_FRONT = (0.0, 37.0, 53.0, 66.0, 75.0, 79.0, 67.5, 50.0, 27.5, 23.0)
BODY_BACK = (0.0, 28.5, 47.5, 53.5, 63.0, 63.5, 56.5, 50.5, 50.0, 35.5)
BELLY = (0.0, 92.0, 0.0)                 # the middle of its belly: its body swells and squashes about this
# The black over its shoulders comes down to a line that is highest in the middle of its chest
# and of its back, and lowest under its arms: how high the line is under its arms, how much
# higher in the middle of its chest and of its back, and how soft its edge is, in units.
YOKE = (106.0, 26.0, 29.0, 1.6)

# The arms: thick and soft, oval across, each ending in a round paw with three stubby fingers
# and a thumb. Along each, from the shoulder to the end of the paw, it is so thick (from its
# inside to its outside) and so wide (from front to back).
SHOULDER = (43.5, 147.5, -0.5)
ARM_OUT, ARM_FORWARD = 41.0, -7.0        # degrees out from straight down that an arm hangs, and forwards
ARM_ROLL, ARM_BENT = 4.0, 18.0           # how far its outer side is turned to the front, and how far it is bent at the elbow, as it hangs
ARM_LONG = 102.0
ARM_AT = (0.0, 0.3, 0.62, 0.86, 1.0)     # how far along, as a share of its length
ARM_CAP = 15.0                           # how far the shoulder is rounded over above where the arm turns
ARM_END = (13.0, 13.0)                   # how far from its end the paw is rounded over: in its thickness, and in its width
ARM_THICK = (13.0, 20.0, 17.5, 16.0, 15.0) # half as thick
ARM_WIDE = (18.0, 20.5, 18.5, 17.5, 19.5) # half as wide
ARM_JOIN = 10.0                          # how far an arm runs into the body at the shoulder; lower down there is a crease between them
# Its fingers are stubby round points side by side on the end of the paw: how many, how far
# apart, how long, and how thick. Its thumb is one more, on the front edge of the paw: how far
# along the arm, how long, and how thick at the root and at the tip.
FINGERS = (3, 10.0, 3.2, 5.0)
THUMB = (0.78, 6.0, 5.6, 4.2)
ELBOW = 0.45                             # the share of the way along at which an arm bends

# The legs: short and thick, each from under its belly down to a foot, which is the top half
# of an egg, flat on the floor, a little longer in front than behind.
HIP = (0.0, 54.0, 0.0)                   # what is above its feet leans and bows about this
LEG = (39.0, 40.0, -7.5)                 # where a leg leaves the body: out from the middle, up, forward
LEG_R = (28.0, 21.0)                     # half as thick, at the top and at the ankle
FOOT = (40.5, 0.0, 2.0)                  # where the middle of a foot's sole is: out from the middle, above the floor, in front
FOOT_R = (20.5, 17.5, 32.0)              # half as wide, how tall, half as long
FOOT_OUT = 5.0                           # degrees its toes are turned outwards
ANKLE = (0.0, 14.0, -4.0)                # where a leg meets its foot, in the foot's own measurements
# The pads under a foot, which show when it sits: the big one (forward of the middle, half as
# wide, half as long) and three toes (how far apart, forward of the middle, how big).
PAD = (-3.0, 12.5, 11.0)
TOES = (10.5, 17.0, 4.6)
# The lines between its toes, on the front of each foot: how far apart, and half as thick.
TOE_LINES = (8.0, 0.55)

# Its tail: a round tuft low on its back.
TAIL = (0.0, 62.0, 12.5, 11.5, 10.5)     # across, up, half as wide, half as tall, half as deep
TAIL_IN = -3.0                           # how far it is sunk into its back

# The line drawn round it: how thick, in units. And the line drawn wherever one part of it is in
# front of another: how thick, how much nearer the part in front must be for there to be one, in
# units, and how dark it is, 0 to 1.
LINE_WIDE = 2.1
LINE_INSIDE = (1.5, 7.0, 0.85)



# ---------------------------------------------------------------- colours
# Each colour is two or three, 0..1: what it is where the light falls full on it, what it
# goes where it turns away, and, for some, what it is half way between (without one, it
# goes straight from the one to the other). They follow the picture it was fitted to: its
# black is that picture's charcoal, and its white a little brighter than there, to stand out
# on a desktop. How the light falls follows it too: see `shade` below.

def rgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255


WHITE = (rgb(246, 245, 240), rgb(170, 177, 194), rgb(224, 225, 227))    # its white fur: its shade is a cool grey
BLACK = (rgb(84, 88, 95), rgb(38, 41, 49), rgb(56, 60, 67))             # its black fur, which is charcoal where the light falls on it
EAR_IN = (rgb(66, 67, 74), rgb(32, 33, 38))                             # the hollow of an ear
NOSE_INK = (rgb(70, 71, 78), rgb(24, 24, 29))                           # its nose
PADS = (rgb(128, 124, 128), rgb(78, 76, 82))                            # the pads under its feet
EYE_RING = (rgb(238, 238, 234), rgb(206, 208, 214))                     # the pale ring round each eye
PUPIL_INK = rgb(24, 24, 29)                                             # the dark of its eyes
GLINT_INK = rgb(255, 255, 255)                                          # and the glint in them
LID_INK = rgb(196, 198, 204)                                            # the line a shut eye makes, on the black of its patch
SEAM = rgb(58, 58, 66)                                                  # the line of its mouth, and the lines between its toes
INK = rgb(34, 34, 40)                                                   # the line drawn round it
MOUTH = (rgb(150, 44, 62), rgb(86, 22, 44))
TONGUE = (rgb(244, 132, 150), rgb(196, 90, 120))
BAMBOO = (rgb(142, 196, 84), rgb(70, 124, 62), rgb(112, 168, 76))       # a stick of bamboo
BAMBOO_RING = rgb(74, 118, 58)                                          # the rings round it
BAMBOO_PITH = (rgb(232, 236, 190), rgb(170, 180, 130))                  # and what is inside, where it has been bitten off
LEAF = (rgb(104, 184, 74), rgb(46, 118, 60))
SPARK = rgb(255, 214, 60)
SPARK_LIGHT = rgb(255, 246, 180)
BUBBLE = rgb(190, 232, 255)
DUST = rgb(236, 232, 224)

# The light stays where it is as Panda turns: it is fixed to the picture, not to it.
# These are directions as we see them: to our right, up, and towards us.
LIGHT = (0.36, 0.70, 0.62)               # the way to the light
# A surface begins to be lit when it faces the light by the first of these, and is lit by
# the second; after that it goes on getting lighter, from this share of full.
TURN = (-0.30, 0.34, 0.50)
SHUT_IN = (0.15, 0.60)                   # how open to the light a place must be to be lit at all, and to be fully lit
CREASE_TINT = (0.84, 0.87, 0.94)         # what is left of the light in a tight crease, which goes bluer as well as darker
CREASE_FROM = 0.35                       # and how shut in a place must be before that begins
SHADOW = 0.34                            # how much of the light a shadow thrown by another part takes away
# A sheen on its edges: how far a surface must be turned from us for it to begin and to be
# full, the same for how far it must face up and to the right, and how strong it is.
RIM = (0.50, 0.70, 0.20, 0.80, 0.85)
RIM_WAY = (0.60, 0.80)                   # the way those edges face, as we see them: up and to the right
RIM_LIGHT = rgb(86, 90, 104)             # the sheen itself, laid over what is there as a screen: it shows on black fur




# ---------------------------------------------------------------- turning things

def rx(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Frame:
    """Where a part is: a point p of the part is at M p + t in the room."""

    def __init__(self, M=None, t=(0, 0, 0)):
        self.M = np.eye(3) if M is None else np.asarray(M, float)
        self.t = np.asarray(t, float)

    def then(self, M=None, t=(0, 0, 0), about=None):
        """This frame with a part moved inside it: turned (or stretched) by M about a point
        of this frame, then moved by t."""
        M = np.eye(3) if M is None else np.asarray(M, float)
        t = np.asarray(t, float)
        if about is not None:
            about = np.asarray(about, float)
            t = t + about - M @ about
        return Frame(self.M @ M, self.M @ t + self.t)

    def at(self, p):
        return self.M @ np.asarray(p, float) + self.t

    def way(self, v):
        return self.M @ np.asarray(v, float)

    def ready(self):
        """Made ready to be asked about a great many points at once."""
        inv = np.linalg.inv(self.M)
        self.inv = [[F(v) for v in row] for row in inv]
        self.t32 = [F(v) for v in self.t]
        # A step of 1 in the room is at least this long in the part, so a distance
        # measured in the part is at least this share of it in the room.
        self.shrink = F(1.0 / max(np.linalg.svd(inv, compute_uv=False).max(), 1e-6))
        return self

    def local(self, x, y, z):
        i, t = self.inv, self.t32
        dx, dy, dz = x - t[0], y - t[1], z - t[2]
        return (i[0][0] * dx + i[0][1] * dy + i[0][2] * dz,
                i[1][0] * dx + i[1][1] * dy + i[1][2] * dz,
                i[2][0] * dx + i[2][1] * dy + i[2][2] * dz)


# ---------------------------------------------------------------- solids
# Each of these says how far a point is from the surface of a solid: less than nothing
# inside it. They need not be exact, but they must be nearly so close to the surface, and
# must never say much further than it is.

class Lathe:
    """A solid given by its cross-sections along an axis: at each place along it, an oval
    so wide (half its width, across x) and so deep in front of the axis (z > 0) and behind
    it. The three are given as functions of the place along the axis.

    How far a point is from it is looked up, not worked out: the solid is first made
    round, by measuring forwards and backwards in "depths" instead of units, and how far
    every point of a fine grid is from the outline of that round solid is worked out once
    and kept. That is exact for a round solid, and close for an oval one."""

    CELL = 0.5                           # how fine the grid is, in units
    EASE = 10.0                          # its front and its back run into each other over this far each side of its middle
    ROOM = 18.0                          # how far beyond the solid the grid goes: further than anything asks about its surroundings

    def __init__(self, start, end, wide, front, back=None, square=2.0):
        cell = self.CELL
        self.square = square                                # how square it is seen from its end: 2 is an oval, more is squarer
        t = np.linspace(start, end, max(8, int(round((end - start) / (2 * cell))) + 1))
        w = np.maximum(np.asarray(wide(t), float), 0.0)
        # How deep it is for its width, in front and behind, at each place along it.
        self.at0, self.per, self.count = F(start), F((len(t) - 1) / (end - start)), len(t)
        fat = np.nonzero(w >= 0.2 * w.max())[0]              # where it is too thin to say, it is as its nearest fat part

        def share(depth):
            ratio = np.asarray(depth(t), float) / np.maximum(w, 1e-9)
            ratio = ratio[np.clip(np.arange(len(t)), fat[0], fat[-1])]
            return np.clip(ratio, 0.25, 4.0).astype(np.float32)
        self.front = share(front)
        self.back = self.front if back is None else share(back)
        # The outline, closed along the axis, and the grid of how far each point is from it.
        ox, oy = np.concatenate([[0.0], w, [0.0]]), np.concatenate([[t[0]], t, [t[-1]]])
        rr = np.arange(0.0, w.max() + self.ROOM + cell, cell)
        tt = np.arange(start - self.ROOM, end + self.ROOM + cell, cell)
        R, T = np.meshgrid(rr, tt)
        best = np.full(R.shape, np.inf)
        ax, ay, bx, by = ox[:-1], oy[:-1], ox[1:], oy[1:]
        for i in range(0, len(ax), 24):
            ex, ey = (bx - ax)[i:i + 24], (by - ay)[i:i + 24]
            px, py = R[..., None] - ax[i:i + 24], T[..., None] - ay[i:i + 24]
            along = np.clip((px * ex + py * ey) / np.maximum(ex * ex + ey * ey, 1e-12), 0.0, 1.0)
            best = np.minimum(best, np.hypot(px - along * ex, py - along * ey).min(axis=-1))
        inside = (T >= t[0]) & (T <= t[-1]) & (R < np.interp(T, t, w))
        grid = np.where(inside, -best, best).astype(np.float32)
        self.grid, self.wide_, self.high = grid.ravel(), len(rr), len(tt)
        self.low, self.per_cell = F(tt[0]), F(1 / cell)
        self.r_max, self.t_max = F(rr[-1]), F(tt[-1])

    def deep(self, t, z):
        """How deep it is for its width at each point's place along the axis."""
        u = np.clip((t - self.at0) * self.per, 0.0, F(self.count - 1.001))
        i = u.astype(np.int32)
        part = u - i
        front = self.front[i] + (self.front[i + 1] - self.front[i]) * part
        if self.back is self.front:
            return front
        back = self.back[i] + (self.back[i + 1] - self.back[i]) * part
        return back + (front - back) * glide(z * F(0.5 / self.EASE) + F(0.5))

    def far(self, x, t, z, deep=None):
        c = self.deep(t, z) if deep is None else deep
        zs = z / c
        if self.square == 2.0:
            r = np.sqrt(x * x + zs * zs)
        else:
            n = F(self.square)
            r = (np.abs(x) ** n + np.abs(zs) ** n) ** (1 / n)
        u, v = r * self.per_cell, (t - self.low) * self.per_cell
        iu = np.clip(u.astype(np.int32), 0, self.wide_ - 2)
        iv = np.clip(v.astype(np.int32), 0, self.high - 2)
        fu, fv = np.clip(u - iu, 0.0, 1.0), np.clip(v - iv, 0.0, 1.0)
        i = iv * self.wide_ + iu
        g = self.grid
        d = (g[i] * (1 - fu) + g[i + 1] * fu) * (1 - fv) + (g[i + self.wide_] * (1 - fu) + g[i + self.wide_ + 1] * fu) * fv
        # Off the grid: what was looked up is for the nearest point of the grid's edge, and
        # the solid is at least that far from there and the point is further off still,
        # at right angles or more to it.
        out_r, out_t = np.maximum(r - self.r_max, 0.0), np.maximum(np.maximum(self.low - t, t - self.t_max), 0.0)
        d = np.where((out_r > 0) | (out_t > 0), np.sqrt(d * d + out_r * out_r + out_t * out_t), d)
        return d * np.minimum(c, F(1.0))


def spline(at, values):
    """A smooth curve through some values at some places, as a function."""
    at, values = np.asarray(at, float), np.asarray(values, float)
    n = len(at)
    h = np.diff(at)
    A = np.zeros((n, n))
    rhs = np.zeros(n)
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        rhs[i] = 3 * ((values[i + 1] - values[i]) / h[i] - (values[i] - values[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, rhs)

    def curve(t):
        t = np.clip(np.asarray(t, float), at[0], at[-1])
        i = np.clip(np.searchsorted(at, t, side="right") - 1, 0, n - 2)
        dt = t - at[i]
        b = (values[i + 1] - values[i]) / h[i] - h[i] * (2 * c[i] + c[i + 1]) / 3
        d = (c[i + 1] - c[i]) / (3 * h[i])
        return values[i] + b * dt + c[i] * dt * dt + d * dt ** 3
    return curve


def egg(x, y, z, rx_, ry_, rz_):
    """A ball stretched to these three sizes."""
    k0 = np.sqrt((x / rx_) ** 2 + (y / ry_) ** 2 + (z / rz_) ** 2)
    k1 = np.sqrt((x / (rx_ * rx_)) ** 2 + (y / (ry_ * ry_)) ** 2 + (z / (rz_ * rz_)) ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, F(1e-6))


def rod(x, y, z, a, b, r1, r2):
    """A rod from a to b with round ends, r1 thick at a and r2 at b."""
    bax, bay, baz = (F(v) for v in (b[0] - a[0], b[1] - a[1], b[2] - a[2]))
    l2 = bax * bax + bay * bay + baz * baz
    rr = F(r1 - r2)
    a2 = l2 - rr * rr
    il2 = F(1.0) / l2
    pax, pay, paz = x - F(a[0]), y - F(a[1]), z - F(a[2])
    yy = pax * bax + pay * bay + paz * baz
    zz = yy - l2
    cx, cy, cz = pax * l2 - bax * yy, pay * l2 - bay * yy, paz * l2 - baz * yy
    x2 = cx * cx + cy * cy + cz * cz
    y2, z2 = yy * yy * l2, zz * zz * l2
    k = np.sign(rr) * rr * rr * x2
    d1 = np.sqrt(x2 + z2) * il2 - F(r2)
    d2 = np.sqrt(x2 + y2) * il2 - F(r1)
    d3 = (np.sqrt(x2 * a2 * il2) + yy * rr) * il2 - F(r1)
    return np.where(np.sign(zz) * a2 * z2 > k, d1, np.where(np.sign(yy) * a2 * y2 < k, d2, d3))


def melt(a, b, k):
    """The nearer of two solids, run together where they meet over about k."""
    h = np.clip(F(0.5) + F(0.5) * (b - a) / F(k), 0.0, 1.0)
    return a * h + b * (1 - h) - F(k) * h * (1 - h)


def glide(a):
    """0 below 0, 1 above 1, gliding between."""
    a = np.clip(a, 0.0, 1.0)
    return a * a * (3 - 2 * a)


def below(d, ease):
    """How far below a level something is, given how far down it is from it (d): nothing
    above the level, d below it, and coming on gradually over `ease` each side of it."""
    return np.where(d > ease, d, np.where(d < -ease, 0.0, (d + ease) ** 2 / (4 * ease)))





def head_outline(y):
    """How wide the head is at each height, as a share of its widest."""
    y = np.asarray(y, float)
    n = np.where(y > 0, HEAD_N_UP, HEAD_N_DOWN)
    return np.clip(1 - (np.abs(y) / np.where(y > 0, HEAD_UP, HEAD_DOWN)) ** n, 0.0, 1.0) ** (1 / n)


def head_front(y, x=0.0):
    """How far forward the front of the head is at a height, so far out from the middle, in
    the head's own measurements."""
    across = float(head_outline(y))
    if across <= 1e-6:
        return 0.0
    return HEAD_FRONT * across * max(0.0, 1 - (abs(x) / (HEAD_RX * across)) ** HEAD_SQUARE) ** (1 / HEAD_SQUARE)


def arm_outline(values, end):
    """An arm's thickness or width at each place along it: the values given, rounded over
    above the shoulder and again over the last `end` of the paw."""
    curve = spline(np.array(ARM_AT) * ARM_LONG, values)

    def outline(t):
        t = np.asarray(t, float)
        above = np.clip(-t / ARM_CAP, 0.0, 1.0)
        beyond = np.clip((t - (ARM_LONG - end)) / end, 0.0, 1.0)
        return curve(t) * np.sqrt(np.clip(1 - above * above, 0.0, 1.0) * np.clip(1 - beyond * beyond, 0.0, 1.0))
    return outline


def digits():
    """Its fingers and its thumb: each a stubby round point, as (root, tip, how thick at
    each), in an arm's own measurements (its thickness, how far along it, its width). The
    fingers stand side by side on the end of the paw; the thumb is on its front edge."""
    count, apart, long_, thick = FINGERS
    out = []
    for i in range(count):
        z = (i - 0.5 * (count - 1)) * apart
        out.append(((0.0, ARM_LONG - 2.0 * long_, z), (0.0, ARM_LONG - thick + long_, 1.04 * z), thick + 0.5, thick))
    at, long_, thick, fine = THUMB
    t = at * ARM_LONG
    wide = float(spline(np.array(ARM_AT) * ARM_LONG, ARM_WIDE)(t))
    out.append(((0.0, t, wide - 1.1 * thick), (0.0, t + 0.8 * long_, wide - 0.6 * thick + 0.5 * long_), thick, fine))
    return out


def body_side(values, y):
    """One of the body's measurements at a height."""
    return float(spline(BODY_AT, values)(y))


SOLIDS, MADE_FROM = {}, {}


def shapes():
    """The solids whose shape is the same in every pose. Each is made once, and made again
    only if the numbers it is made from have been changed."""
    def make(name, numbers, build):
        if MADE_FROM.get(name) != (numbers, Lathe.CELL):
            SOLIDS[name], MADE_FROM[name] = build(), (numbers, Lathe.CELL)
    make("head", (HEAD_RX, HEAD_FRONT, HEAD_BACK, HEAD_UP, HEAD_DOWN, HEAD_N_UP, HEAD_N_DOWN, HEAD_SQUARE),
         lambda: Lathe(-HEAD_DOWN, HEAD_UP, lambda y: HEAD_RX * head_outline(y), lambda y: HEAD_FRONT * head_outline(y),
                       lambda y: HEAD_BACK * head_outline(y), square=HEAD_SQUARE))
    make("body", (BODY_AT, BODY_WIDE, BODY_FRONT, BODY_BACK),
         lambda: Lathe(BODY_AT[0], BODY_AT[-1], spline(BODY_AT, BODY_WIDE), spline(BODY_AT, BODY_FRONT), spline(BODY_AT, BODY_BACK)))
    make("arm", (ARM_LONG, ARM_AT, ARM_THICK, ARM_WIDE, ARM_CAP, ARM_END),
         lambda: Lathe(-ARM_CAP, ARM_LONG, arm_outline(ARM_THICK, ARM_END[0]), arm_outline(ARM_WIDE, ARM_END[1])))
    return SOLIDS


# What a surface is: the numbers the painter is given for each pixel.
BODY_M, HEAD_M, NOSE_M, MOUTH_M, TONGUE_M, EAR_M, ARM_M, LEG_M, SOLE_M, TAIL_M, CANE_M, PITH_M, LEAF_M = range(13)
NOWHERE = F(1e5)
CANE_R, CANE_RINGS = 0.125, 0.42          # a stick of bamboo, for a stick one long each way from its middle: half as thick, and how far apart its rings are


class Model:
    """Panda in one pose: where each of its parts is, and how far any point is from it."""

    def __init__(self, pose):
        shapes()
        p = dict(BASE, **pose)
        self.pose = p
        # The whole of it: squashed about the floor, tipped about a point above the floor,
        # turned to face somewhere, and put down.
        s = p["squash"]
        stretch = np.diag([1 + 0.55 * s, 1 - s, 1 + 0.55 * s])
        tip = rz(-p["lean"]) @ rx(p["tip"])
        ground = Frame(ry(p["yaw"]), (p["x"], p["y"], p["z"])).then(tip, about=(0, p["pivot"], 0))
        root = ground.then(stretch)
        # What is above its feet. `rock` leans it as we see it, whichever way it faces, so
        # it is a turn about our line of sight, put into the terms of the frame it is in.
        turn_ = np.linalg.inv(root.M) @ rz(-p["rock"]) @ root.M @ rz(-p["sway"]) @ rx(p["bow"]) @ ry(p["twist"])
        # Sunk down over its feet, the whole of what is above them comes down, and its legs
        # are as much shorter.
        upper = root.then(turn_, t=(0, -p["crouch"], 0), about=HIP)
        breath = 1 + 0.03 * p["breath"]
        fat = p["plump"]
        self.body = upper.then(np.diag([breath * (1 + 0.5 * fat), 1 - 0.3 * fat, breath * (1 + 0.5 * fat)]), about=BELLY).ready()
        self.upper, self.ground = upper, ground
        hs = p["head_squash"]
        head = upper.then(ry(p["head_yaw"]) @ rz(-p["head_tilt"]) @ rx(p["head_nod"]), about=NECK)
        self.head = head.then(t=HEAD).then(np.diag([1 + 0.5 * hs, 1 - hs, 1 + 0.5 * hs])).ready()
        self.gape = float(p["mouth"])
        # Where the things on its face are, front to back: each on the front of what is behind it.
        self.muzzle_z = head_front(MUZZLE[1]) + MUZZLE_OUT - MUZZLE_DEEP
        self.nose_z = self.muzzle_z + MUZZLE_DEEP * math.sqrt(max(0.0, 1 - ((NOSE[1] - MUZZLE[1]) / MUZZLE[3]) ** 2)) + NOSE_OUT - NOSE[4]
        self.lip_z = self.muzzle_z + MUZZLE_DEEP * math.sqrt(max(0.0, 1 - ((MOUTH_Y - MUZZLE[1]) / MUZZLE[3]) ** 2))
        g = self.gape
        self.hole = (3.5 + (GAPE[0] - 3.5) * g, 1.5 + (GAPE[1] - 1.5) * g)         # the hollow of its mouth: half as wide, half as tall
        self.hole_y = MOUTH_Y + 1.0 - self.hole[1]                                # and how high its middle is: its top stays under the nose
        self.chin_y = CHIN[1] - CHIN[5] * g

        # The ears: each a frame at its middle, a disc that faces forwards.
        self.ears = []
        for side, (out, back) in zip((-1, 1), p["ears"]):
            at = (side * EAR_AT[0], EAR_AT[1], EAR_AT[2])
            self.ears.append(self.head.then(rz(-side * (EAR_LEAN[0] + out)) @ rx(-(EAR_LEAN[1] + back)), t=at).ready())

        # The arms: each a frame at its shoulder, its own axis running down the arm.
        self.arms, self.bends, self.palms, self.palm_ways = [], [], [], []
        self.digits = digits()
        for side, key in ((-1, "arm_l"), (1, "arm_r")):
            raised, forward, across, bent, rolled = p[key]
            turn_ = ry(-side * across) @ rx(-(ARM_FORWARD + forward)) @ rz(side * (ARM_OUT + raised)) @ ry(-side * (ARM_ROLL + rolled))
            sh = (side * SHOULDER[0], SHOULDER[1], SHOULDER[2])
            # In the arm's own measurements x is its thickness, outwards; y runs back up
            # the arm, so "along the arm" is -y; z is its width, forwards.
            frame = upper.then(turn_ @ np.diag([side, 1.0, 1.0]), t=sh).ready()
            self.arms.append(frame)
            bend = math.tan(math.radians(ARM_BENT + bent)) / ((1 - ELBOW) * ARM_LONG)
            self.bends.append(F(bend))
            # The middle of its paw, on the side of it that is towards its body.
            self.palms.append(frame.at((-0.6 * ARM_THICK[3], -0.86 * ARM_LONG, bend * ((0.86 - ELBOW) * ARM_LONG) ** 2)))
            self.palm_ways.append(frame.way((-1.0, 0.0, 0.0)) / np.linalg.norm(frame.way((-1.0, 0.0, 0.0))))

        # The legs: each from where it leaves the body down to its foot, wherever that is.
        self.feet, self.hips, self.ankles = [], [], []
        for side, (out, up, fwd, toes, splay) in zip((-1, 1), (p["foot_l"], p["foot_r"])):
            at = (side * (FOOT[0] + out), FOOT[1] + up, FOOT[2] + fwd)
            foot = ground.then(ry(side * (FOOT_OUT + splay)) @ rx(-toes), t=at).ready()
            self.feet.append(foot)
            self.hips.append(upper.at((side * LEG[0], LEG[1], LEG[2])))
            self.ankles.append(foot.at(ANKLE))

        swing, lift = p["tail"]
        back = body_side(BODY_BACK, TAIL[1])
        self.tail = self.body.then(t=(TAIL[0] + swing, TAIL[1] + lift, -back - TAIL[4] + TAIL_IN)).ready()
        self.things = []
        for kind, at, size_, turn_, roll_, left in p["things"]:
            self.things.append((kind, Frame(ry(turn_) @ rz(roll_) * size_, at).ready(), size_, left))

        # Balls that between them hold all of it, for knowing which pixels to look at and
        # which points a part could matter to.
        self.head_ball = (self.head.at((0, 0.5 * (HEAD_UP - HEAD_DOWN), 6.0)), (0.5 * (HEAD_UP + HEAD_DOWN) + 30.0) * (1 + abs(hs)) + CHIN[5] * g)
        self.face_ball = (self.head.at((0, MUZZLE[1] - 6.0 * g, self.muzzle_z + 6.0)), max(MUZZLE[2], MUZZLE_DEEP) + 14.0 + 12.0 * g)
        self.bounds = [(self.body.at((0, 0.5 * (BODY_AT[0] + BODY_AT[-1]), 0)), (0.5 * (BODY_AT[-1] - BODY_AT[0]) + 12.0) * (1 + abs(s) + abs(fat))),
                       self.head_ball]
        self.ear_balls = [(e.at((0, 0, 0)), EAR_R + 4.0) for e in self.ears]
        self.arm_balls = [(a.at((0, -ARM_LONG * 0.5, 0.4 * float(b) * ((1 - ELBOW) * ARM_LONG) ** 2)),
                           ARM_LONG * 0.62 + FINGERS[2] + 14 + 0.6 * float(b) * ((1 - ELBOW) * ARM_LONG) ** 2) for a, b in zip(self.arms, self.bends)]
        self.leg_balls = []
        for foot, hip in zip(self.feet, self.hips):
            toe = foot.at((0, 0.5 * FOOT_R[1], 2.0))
            self.leg_balls.append((0.5 * (toe + hip), 0.5 * float(np.linalg.norm(toe - hip)) + max(FOOT_R) + 8.0))
        self.tail_ball = (self.tail.at((0, 0, 0)), max(TAIL[2:]) + 4.0)
        self.bounds += self.ear_balls + self.arm_balls + self.leg_balls + [self.tail_ball]
        self.bounds += [(f.at((0, 0, 0)), 1.25 * size_) for _, f, size_, _ in self.things]

    # ---- how far a point is from it

    def far(self, x, y, z, what=False):
        """How far each point is from the surface; with `what`, also which part is nearest
        there, as one of the numbers above."""
        kind = np.zeros(x.shape, np.int8) if what else None

        # The body.
        bx, by, bz = self.body.local(x, y, z)
        best = SOLIDS["body"].far(bx, by, bz) * self.body.shrink
        if what:
            self.body_at = (bx, by, bz)
            kind[...] = BODY_M

        def take(d, m, soft=None):
            nonlocal best
            if what:
                kind[d < best] = m
            best = np.minimum(best, d) if soft is None else melt(best, d, soft)

        def close(ball, margin=0.0):
            """Which points are near enough to a ball for what is inside it to matter."""
            centre, reach = ball
            dx, dy, dz = x - F(centre[0]), y - F(centre[1]), z - F(centre[2])
            return dx * dx + dy * dy + dz * dz < (np.maximum(best, 0) + F(reach + margin)) ** 2

        def near_to(ball, margin=0.0):
            """The same, whatever else is nearer: for parts that are run together with others."""
            centre, reach = ball
            dx, dy, dz = x - F(centre[0]), y - F(centre[1]), z - F(centre[2])
            return dx * dx + dy * dy + dz * dz < F(reach + margin) ** 2

        # The head: its muzzle is a bump run into the front of it. Open, its mouth is a
        # hollow under its nose, and its chin drops below that.
        hx, hy, hz = self.head.local(x, y, z)
        face = SOLIDS["head"].far(hx, hy, hz)
        g = self.gape
        front = near_to(self.face_ball, 12.0)
        wall = None
        if front.any():
            fx_, fy_, fz_ = hx[front], hy[front], hz[front]
            bump_ = egg(fx_ - F(MUZZLE[0]), fy_ - F(MUZZLE[1]), fz_ - F(self.muzzle_z), F(MUZZLE[2]), F(MUZZLE[3]), F(MUZZLE_DEEP))
            whole = melt(face[front], bump_, 9.0)
            if g > 0.01:
                chin = egg(fx_ - F(CHIN[0]), fy_ - F(self.chin_y), fz_ - F(self.lip_z - CHIN[4] + 1.0), F(CHIN[2]), F(CHIN[3]), F(CHIN[4]))
                whole = melt(whole, chin, 7.0)
            face[front] = whole
        skull = face * self.head.shrink
        best = np.maximum(best, -skull - F(1.0))            # the top of the body stops where the head begins
        head_d = skull
        if g > 0.01 and front.any():
            hole = egg(fx_, fy_ - F(self.hole_y), fz_ - F(self.lip_z + 1.0), F(self.hole[0]), F(self.hole[1]), F(GAPE[2]))
            wall = np.zeros(x.shape, bool)
            wall[front] = -hole > whole
            head_d = skull.copy()
            head_d[front] = np.maximum(whole, -hole) * self.head.shrink
            tongue = np.full(x.shape, NOWHERE)
            lie = egg(fx_, fy_ - F(self.hole_y - 0.55 * self.hole[1]), fz_ - F(self.lip_z - 5.0), F(0.72 * self.hole[0]), F(0.42 * self.hole[1] + 0.6), F(9.0))
            tongue[front] = np.maximum(lie, whole + F(1.2)) * self.head.shrink
        if what:
            self.head_at = (hx, hy, hz)
            mine = head_d < best
            kind[mine] = HEAD_M
            if wall is not None:
                kind[mine & wall] = MOUTH_M
        best = np.minimum(best, head_d)
        if wall is not None:
            take(tongue, TONGUE_M)

        # Its nose: wider at the top than at the bottom.
        near = close(self.face_ball)
        if near.any():
            nx_, ny_, nz_ = hx[near] - F(NOSE[0]), hy[near] - F(NOSE[1]), hz[near] - F(self.nose_z)
            d = np.full(x.shape, NOWHERE)
            wide = F(NOSE[2]) * np.clip(1 + F(0.34 / NOSE[3]) * ny_, 0.55, 1.4)
            d[near] = egg(nx_, ny_, nz_, wide, F(NOSE[3]), F(NOSE[4])) * F(0.8) * self.head.shrink
            take(d, NOSE_M, 1.2)

        # Its ears: discs, each hollowed a little in front, grown out of its head.
        ears = np.full(x.shape, NOWHERE)
        for frame, ball_ in zip(self.ears, self.ear_balls):
            near = close(ball_, 8.0)
            if near.any():
                ex, ey, ez = frame.local(x[near], y[near], z[near])
                disc = egg(ex, ey, ez, F(EAR_R), F(EAR_R), F(EAR_THICK))
                dish = egg(ex, ey - F(1.0), ez - F(EAR_THICK), F(EAR_DISH[0]), F(EAR_DISH[0]), F(EAR_DISH[1]))
                ears[near] = np.minimum(ears[near], np.maximum(disc, -dish) * frame.shrink)
        if what:
            kind[ears < best] = EAR_M
        best = np.minimum(best, melt(head_d, ears, 3.0))

        arms = np.full(x.shape, NOWHERE)
        join = np.full(x.shape, F(1.5))                     # how far an arm and the body run together where they meet
        for frame, ball_, bend in zip(self.arms, self.arm_balls, self.bends):
            near = close(ball_, 6.0)
            if not near.any():
                continue
            ax, ay, az = frame.local(x[near], y[near], z[near])
            t = -ay
            if bend:
                # Bent at the elbow: beyond it, the arm is carried forwards, more the further along.
                az = az - bend * np.maximum(t - F(ELBOW * ARM_LONG), 0.0) ** 2
            d = SOLIDS["arm"].far(ax, t, az)
            for root, tip, thick, fine in self.digits:      # its fingers and its thumb grow out of the paw
                d = melt(d, rod(ax, t, az, root, tip, thick, fine), 1.6)
            d = d * F(0.96)
            arms[near] = np.minimum(arms[near], d * frame.shrink)
            # At the shoulder the arm runs smoothly out of the body; further down there is a crease between them.
            join[near] = np.maximum(join[near], F(1.5) + F(ARM_JOIN - 1.5) * (1 - glide(t / F(0.4 * ARM_LONG))))
        take(arms, ARM_M, join)

        # Its legs, each run into its foot; a foot is flat underneath.
        for foot, hip, ankle, ball_ in zip(self.feet, self.hips, self.ankles, self.leg_balls):
            near = close(ball_)
            if not near.any():
                continue
            xn, yn, zn = x[near], y[near], z[near]
            fx_, fy_, fz_ = foot.local(xn, yn, zn)
            both = melt(rod(xn, yn, zn, hip, ankle, LEG_R[0], LEG_R[1]), egg(fx_, fy_, fz_ - F(0.12 * FOOT_R[2]), F(FOOT_R[0]), F(FOOT_R[1]), F(FOOT_R[2])), 7.0)
            d = np.full(x.shape, NOWHERE)
            d[near] = np.maximum(both, -fy_)
            if what:
                mine = d < best
                under = np.zeros(x.shape, bool)
                under[near] = -fy_ > both
            take(d, LEG_M, 2.5)
            if what:
                kind[mine & under] = SOLE_M

        near = close(self.tail_ball)
        if near.any():
            tx, ty, tz = self.tail.local(x[near], y[near], z[near])
            d = np.full(x.shape, NOWHERE)
            d[near] = egg(tx, ty, tz, F(TAIL[2]), F(TAIL[3]), F(TAIL[4])) * self.tail.shrink
            take(d, TAIL_M, 2.0)

        for what_, frame, size_, left in self.things:
            if what_ == "bamboo":
                # A stick, one long each way from its middle (less at the top, where it has
                # been bitten off), with a leaf or two near the top of it.
                cx, cy, cz = frame.local(x, y, z)
                top = F(2 * left - 1)
                stick = rod(cx, cy, cz, (0, -1, 0), (0, max(float(top), -0.98), 0), CANE_R, CANE_R)
                cut = cy - top
                d = np.maximum(stick, cut)
                if what:
                    mine = d * frame.shrink < best
                    kind[mine] = CANE_M
                    kind[mine & (cut > stick)] = PITH_M
                best = np.minimum(best, d * frame.shrink)
                if left > 0.8:
                    for side, at in ((1, 0.46), (-1, 0.2)):
                        take(egg(cx - F(side * 0.2), cy - F(at + 0.06), cz, F(0.2), F(0.055), F(0.03)) * frame.shrink * F(0.6), LEAF_M)
        return (best, kind) if what else best


BASE = dict(
    x=0.0, y=0.0, z=0.0,                 # where it is: across, up off the floor, and towards us
    yaw=0.0,                             # which way it faces, in degrees: 0 is straight at us, 90 is side on, facing right
    lean=0.0, tip=0.0, pivot=0.0,        # the whole of it leant to our right, and tipped forwards, about a point this high
    squash=0.0,                          # shorter and wider (positive), or taller and thinner
    sway=0.0, bow=0.0, twist=0.0,        # what is above its feet: leant to its own left, bowed forwards, turned on its hips
    rock=0.0,                            # and leant to our right as we see it, whichever way it faces
    crouch=0.0,                          # sunk down over its feet, in units: its legs are so much shorter
    breath=0.0, plump=0.0,               # its body swollen with a breath, and squashed out fat
    head_yaw=0.0, head_nod=0.0, head_tilt=0.0,   # its head turned to our right of its body, nodded down, tipped to our right
    head_squash=0.0,                     # its head squashed shorter and wider
    mouth=0.0,                           # how far its mouth is open, 0 to 1
    eyes=((0.0, 0.0), (0.0, 0.0)),       # for each eye, how far its upper lid is down and its lower lid up, 0 to 1
    look=(0.0, 0.0), pupil=1.0,          # where the darks of its eyes have gone to, in units right and up, and how big they are
    ears=((0.0, 0.0), (0.0, 0.0)),       # each ear swung outwards and backwards, in degrees
    arm_l=(0.0, 0.0, 0.0, 0.0, 0.0),     # each arm: raised out sideways, swung forwards, brought across its front, bent
    arm_r=(0.0, 0.0, 0.0, 0.0, 0.0),     # at the elbow, and rolled about its own length, in degrees
    foot_l=(0.0, 0.0, 0.0, 0.0, 0.0),    # each foot: moved out, up and forwards, in units; its toes tipped up, and
    foot_r=(0.0, 0.0, 0.0, 0.0, 0.0),    # turned outwards, in degrees
    tail=(0.0, 0.0),                     # its tail swung to its left and lifted, in units
    things=(),                           # solid things beside it: (what, where, how big, turned, rolled, how much is left of it)
    fx=(),                               # flat things drawn over it or behind it
    flash=0.0,                           # how far the whole of it is lit to white, 0 to 1
)
# A clip may also set `still`: 1 stops the springs at that moment, and less slows them.
# `springs` takes it out of the pose again.




# ---------------------------------------------------------------- drawing

class Eye:
    """Where we look from: a point in front of it and above, looking a little down at a point
    on the line it stands on."""

    def __init__(self, up=None, far=None, down=None):
        up, far, down = (CAM_UP if up is None else up), (CAM_FAR if far is None else far), (CAM_DOWN if down is None else down)
        a = math.radians(down)
        self.at = np.array([0.0, up, far])
        self.ahead = np.array([0.0, -math.sin(a), -math.cos(a)])
        self.across = np.array([1.0, 0.0, 0.0])
        self.above = np.array([0.0, math.cos(a), -math.sin(a)])
        self.far = far
        # The pack's anchor, which the app puts on the floor of the desktop, is the point
        # between its feet. Everything is measured from there. (Seen from a little above,
        # the fronts of its feet are lower in the picture than that: see `stand`.)
        self.floor = (0.0, 0.0)
        self.floor = self.flat((0.0, 0.0, 0.0))[:2]

    def flat(self, point):
        """Where a point of the room is seen, in units across and up from straight ahead
        (a unit being what a unit of the room looks like at its middle), and how deep."""
        v = np.asarray(point, float) - self.at
        deep = v @ self.ahead
        return self.far * (v @ self.across) / deep, self.far * (v @ self.above) / deep, deep

    def seen(self, point):
        """Where a point of the room is on the sheet: across and up from the anchor."""
        x, y, deep = self.flat(point)
        return x - self.floor[0], y - self.floor[1], deep

    def lines(self, sx, sy):
        """The lines of sight through these places on the sheet, as directions one long."""
        fx, fy = sx + F(self.floor[0]), sy + F(self.floor[1])
        d = [self.ahead[i] * self.far + self.across[i] * fx + self.above[i] * fy for i in range(3)]
        k = 1 / np.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
        return (d[0] * k).astype(np.float32), (d[1] * k).astype(np.float32), (d[2] * k).astype(np.float32)


EYE_ = None


def eye():
    global EYE_
    if EYE_ is None:
        EYE_ = Eye()
    return EYE_


def seen(point):
    return eye().seen(point)




class Coat:
    """What the surface is painted with at each of some points: its colour in full light,
    half way, and in shade; how strongly the warm light on its edges shows on it; and how
    much of it is ink, which the light does not change."""

    def __init__(self, n):
        self.lit, self.mid, self.dark = (np.zeros((n, 3), np.float32) for _ in range(3))
        self.rim, self.ink = np.zeros(n, np.float32), np.zeros(n, np.float32)
        self.left = np.ones(n, np.float32)                  # how much of the dim light on its upper left edges it takes

    def stops(self, colours):
        lit, dark = colours[0], colours[1]
        return lit, (colours[2] if len(colours) > 2 else dark + (lit - dark) * F(0.45)), dark

    def fill(self, where, colours, rim=0.0):
        self.lit[where], self.mid[where], self.dark[where] = self.stops(colours)
        self.rim[where] = rim

    def lay(self, amount, colours, rim=0.0, ink=0.0):
        """Lays a colour over what is there, as much as `amount` says at each point. A
        single colour is ink: it is the same in light and shade."""
        if isinstance(colours, np.ndarray):
            colours, ink = (colours, colours), 1.0
        a = amount[:, None]
        for mine, theirs in zip((self.lit, self.mid, self.dark), self.stops(colours)):
            mine += (theirs - mine) * a
        self.rim += (rim - self.rim) * amount
        self.ink += (ink - self.ink) * amount




def paint(model, x, y, z):
    """What the surface is painted with at these points, and how deep in its mouth each is."""
    _, kind = model.far(x, y, z, what=True)
    n = len(x)
    coat = Coat(n)
    deep = np.ones(n, np.float32)
    coat.fill((kind == BODY_M) | (kind == HEAD_M), WHITE, 0.25)
    coat.fill((kind == EAR_M) | (kind == ARM_M) | (kind == LEG_M) | (kind == TAIL_M) | (kind == SOLE_M), BLACK, 1.0)
    coat.fill(kind == NOSE_M, NOSE_INK, 1.0)
    coat.fill(kind == MOUTH_M, MOUTH)
    coat.fill(kind == TONGUE_M, TONGUE)
    coat.fill(kind == CANE_M, BAMBOO, 0.6)
    coat.fill(kind == PITH_M, BAMBOO_PITH)
    coat.fill(kind == LEAF_M, LEAF, 0.4)
    amount = np.zeros(n, np.float32)

    def edge(inside, soft):
        """1 inside a shape, 0 outside, gliding over `soft` units: `inside` is how far in."""
        return glide(inside / F(soft) + F(0.5))

    def lay(where, a, colours, rim=0.0):
        amount[:] = 0
        amount[where] = a
        coat.lay(amount, colours, rim)

    # The black over its shoulders: it comes down to a line that is highest in the middle of
    # its chest and of its back, and lowest under its arms.
    bx, by, bz = model.body_at
    body = kind == BODY_M
    if body.any():
        front = bz[body] / np.maximum(np.hypot(bx[body], bz[body]), F(1e-6))          # 1 in the middle of its chest, -1 in the middle of its back
        line = F(YOKE[0]) + np.where(front > 0, F(YOKE[1]), F(YOKE[2])) * front * front
        lay(body, edge(by[body] - line, YOKE[3]), BLACK, 1.0)

    # What is on its face: the patches round its eyes, its eyes, and the line of its mouth.
    hx, hy, hz = model.head_at
    face = (kind == HEAD_M) & (hz > 0)
    look, big = model.pose["look"], model.pose["pupil"]
    lean = math.radians(PATCH[4])
    for side, (upper, lower) in zip((-1, 1), model.pose["eyes"]):
        near = face & (np.abs(hx - side * PATCH[0]) < PATCH[3] + 3) & (np.abs(hy - PATCH[1]) < PATCH[3] + 3)
        if not near.any():
            continue
        # The patch: an oval whose top leans towards the middle of its face.
        dx, dy = hx[near] - F(side * PATCH[0]), hy[near] - F(PATCH[1])
        ex = dx * F(math.cos(lean)) + dy * F(side * math.sin(lean))
        ey = dy * F(math.cos(lean)) - dx * F(side * math.sin(lean))
        f = np.sqrt((ex / F(PATCH[2])) ** 2 + (ey / F(PATCH[3])) ** 2)
        lay(near, edge((1 - f) * F(PATCH[2]), 1.3), BLACK, 1.0)
        # The eye: a pale ring, the dark of it, and a glint.
        dx, dy = hx[near] - F(side * EYE[0]), hy[near] - F(EYE[1])
        inside = F(EYE_R) - np.sqrt(dx * dx + dy * dy)
        ring = edge(inside, 0.8)
        lay(near, ring, EYE_RING, 0.0)
        px_, py_ = F(look[0]), F(look[1])
        dark = ring * edge(F(PUPIL_R * big) - np.sqrt((dx - px_) ** 2 + (dy - py_) ** 2), 0.7)
        lay(near, dark, PUPIL_INK)
        lay(near, dark * edge(F(GLINT[2] * math.sqrt(big)) - np.sqrt((dx - px_ - F(GLINT[0])) ** 2 + (dy - py_ - F(GLINT[1])) ** 2), 0.6), GLINT_INK)
        lay(near, dark * edge(F(0.42 * GLINT[2]) - np.sqrt((dx - px_ + F(0.9 * GLINT[0])) ** 2 + (dy - py_ + F(1.1 * GLINT[1])) ** 2), 0.5) * F(0.55), GLINT_INK)
        if upper > 0.02 or lower > 0.02:
            # Lids: black fur, the same as the patch round the eye, drawn down over it from
            # above or up from below, with one pale line along the lid's edge. Shut from
            # above, that line sags, as a sleeping eye does; shut from below, as when it
            # smiles, it is an arch.
            arc = np.sqrt(np.clip(1 - (dx / F(EYE_R + 0.8)) ** 2, 0.0, 1.0))
            tall = F(EYE_R + 0.8)
            top = tall * (F(1 - 2 * upper) * arc + F(0.25 * upper) * (1 - arc)) if upper > 0.02 else tall * 2 + 0 * arc
            low = -tall * (F(1 - 2 * lower) * arc + F(0.25 * lower) * (1 - arc)) if lower > 0.02 else -tall * 2 + 0 * arc
            whole = edge(inside + F(1.2), 0.9)
            lay(near, whole * np.maximum(edge(dy - top, 0.6), edge(low - dy, 0.6)), BLACK, 1.0)
            line = np.maximum(edge(F(LID_LINE) - np.abs(dy - top), 0.6), edge(F(LID_LINE) - np.abs(dy - low), 0.6))
            shut = max(upper, lower)
            lay(near, edge(inside + F(0.4), 0.9) * line * np.clip(arc * 2.5, 0.0, 1.0) * F(0.25 + 0.75 * shut), LID_INK)
    # The line of its mouth: down from its nose, and then, if its mouth is shut, away to each
    # side in a curve.
    near = face & (np.abs(hx) < 2 * SMILE[0] + 3) & (hy < NOSE[1]) & (hy > MOUTH_Y - SMILE[1] - 3)
    if near.any():
        mx, my = hx[near], hy[near]
        down = edge(F(SMILE[2]) - np.abs(mx), 0.6) * edge(F(NOSE[1] - 0.5 * NOSE[3]) - my, 0.8) * edge(my - F(MOUTH_Y - (0.3 if model.gape < 0.01 else -1.0)), 0.8)
        lay(near, down, SEAM)
        if model.gape < 0.01:
            u = (np.abs(mx) - F(SMILE[0])) / F(SMILE[0])
            v = (my - F(MOUTH_Y)) / F(SMILE[1])
            ring = np.abs(np.sqrt(u * u + v * v) - 1) * F(min(SMILE[0], SMILE[1]))
            lay(near, edge(F(SMILE[2]) - ring, 0.6) * (v <= 0.12), SEAM)
    if model.gape >= 0.01:
        # Inside its mouth it gets darker the further back it goes.
        inside = (kind == MOUTH_M) | (kind == TONGUE_M)
        deep[inside] = np.clip(1.0 - (model.lip_z - hz[inside]) / F(2.2 * GAPE[2]), 0.45, 1.0)

    # The hollow of each ear.
    ear = kind == EAR_M
    for frame in model.ears:
        if not ear.any():
            break
        ex, ey, ez = frame.local(x[ear], y[ear], z[ear])
        lay(ear, edge(F(EAR_DISH[0] - 1.0) - np.sqrt(ex * ex + (ey - 1) ** 2), 2.5) * (ez > 0), EAR_IN, 0.3)

    # Under its feet, the pads; and on the front of each, the lines between its toes.
    for foot in model.feet:
        sole = kind == SOLE_M
        if sole.any():
            fx_, fy_, fz_ = foot.local(x[sole], y[sole], z[sole])
            mine = fy_ < 2.0
            pad = edge((1 - np.sqrt((fx_ / F(PAD[1])) ** 2 + ((fz_ - F(PAD[0])) / F(PAD[2])) ** 2)) * F(PAD[2]), 1.2)
            for k in (-1, 0, 1):
                toe = F(TOES[2]) - np.sqrt((fx_ - F(k * TOES[0])) ** 2 + (fz_ - F(TOES[1] - 2.5 * abs(k))) ** 2)
                pad = np.maximum(pad, edge(toe, 1.0))
            lay(sole, pad * mine, PADS, 0.3)
        leg = kind == LEG_M
        if leg.any():
            fx_, fy_, fz_ = foot.local(x[leg], y[leg], z[leg])
            line = edge(F(TOE_LINES[1]) - np.abs(np.abs(fx_) - F(TOE_LINES[0])), 0.5)
            line = line * edge(fz_ - F(0.62 * FOOT_R[2]), 3.0) * edge(F(0.62 * FOOT_R[1]) - fy_, 3.0) * (fy_ > -0.5)
            lay(leg, line * F(0.8), SEAM)

    # A stick of bamboo has a ring round it every so often.
    cane = kind == CANE_M
    for what_, frame, size_, left in model.things:
        if what_ == "bamboo" and cane.any():
            cx, cy, cz = frame.local(x[cane], y[cane], z[cane])
            mine = cx * cx + cz * cz < (2 * CANE_R) ** 2
            off = np.abs((cy + 1) / F(CANE_RINGS) - np.round((cy + 1) / F(CANE_RINGS))) * F(CANE_RINGS * size_)
            lay(cane, edge(F(0.8) - off, 0.6) * mine * F(0.85), BAMBOO_RING)
    return coat, deep




class Sheet:
    """A grid of pixels to draw on: where its top left corner is, in units across and up
    from the anchor, how many pixels there are to a unit, and how many across and down."""

    def __init__(self, left, top, per, wide, high):
        self.left, self.top, self.per, self.wide, self.high = left, top, per, wide, high

    def places(self, rows, cols, step=1):
        """Where the middles of these pixels are (or of blocks of `step` pixels)."""
        return (self.left + (cols.astype(np.float32) + 0.5) * F(step / self.per),
                self.top - (rows.astype(np.float32) + 0.5) * F(step / self.per))




def meet(model, view, sheet):
    """Finds what each pixel of a sheet sees: follows its line of sight from the eye, a
    step at a time, each step as long as the nearest surface is far, until it is on a
    surface or has gone past them all. Gives the pixels that met the model (their rows and
    columns), the lines of sight through them, and how far along each the model is.

    It is done twice. First for blocks of pixels, each as a cone as wide as the block,
    stopped as soon as anything is inside the cone: no pixel of a block can meet anything
    nearer than that, and a block whose cone meets nothing is all background. Then for the
    pixels of the blocks that are left, each starting where its block's cone stopped."""
    block = 4
    wide, high = -(-sheet.wide // block), -(-sheet.high // block)
    todo = np.zeros((high, wide), bool)
    near, far_ = 1e9, -1e9
    per = sheet.per / block
    for centre, r in model.bounds:
        cx, cy, deep = view.seen(centre)
        if deep - r < 1:
            continue
        near, far_ = min(near, deep - r), max(far_, deep + r)
        big = r * view.far / (deep - r) * 1.02 + 1 / per
        c0, c1 = int(max(0, (cx - big - sheet.left) * per)), int(min(wide, (cx + big - sheet.left) * per + 1))
        r0, r1 = int(max(0, (sheet.top - cy - big) * per)), int(min(high, (sheet.top - cy + big) * per + 1))
        if c0 >= c1 or r0 >= r1:
            continue
        xs = sheet.left + (np.arange(c0, c1, dtype=np.float32) + 0.5) / per - cx
        ys = sheet.top - (np.arange(r0, r1, dtype=np.float32) + 0.5) / per - cy
        todo[r0:r1, c0:c1] |= xs[None, :] ** 2 + ys[:, None] ** 2 < big * big
    if near > far_:
        none = np.zeros(0, np.int64)
        return none, none, (np.zeros(0, np.float32),) * 3, np.zeros(0, np.float32)
    far_ = far_ * 1.15
    ex, ey, ez = (F(v) for v in view.at)

    def walk(dx, dy, dz, t, cone, most):
        """Steps each line on from t. With `cone`, a line stops when the model is within
        that share of how far along it is; without, when it is on the model."""
        live = np.arange(len(dx))
        hit = np.zeros(len(dx), bool)
        for step in range(most + 240):
            tl = t[live]
            d = model.far(ex + dx[live] * tl, ey + dy[live] * tl, ez + dz[live] * tl)
            reach = tl * cone if cone else fine
            on = d < reach
            hit[live[on]] = True
            go = ~on
            t[live[go]] = tl[go] + np.maximum(d[go], fine * F(0.5)) * F(0.86)
            live = live[go]
            live = live[t[live] < far_]
            # A line that skims along a surface gets on very slowly. After `most` steps
            # only those are left, and they are given a good many more; a block's cone is
            # not: it is taken to have met something, which costs only a little time.
            if not len(live) or (cone and step >= most):
                break
        hit[live] = True
        return hit

    fine = F(0.5 / sheet.per)
    rows, cols = np.nonzero(todo)
    lines = view.lines(*sheet.places(rows, cols, block))
    t = np.full(len(rows), F(max(near, 1.0)))
    cone = F(0.76 * block / sheet.per / view.far * 1.08)
    found = walk(*lines, t, cone, 80)
    start = np.zeros((high, wide), np.float32)
    start[rows[found], cols[found]] = np.maximum(t[found] * (1 - 1.5 * cone), max(near, 1.0))
    start = np.repeat(np.repeat(start, block, axis=0), block, axis=1)[:sheet.high, :sheet.wide]
    rows, cols = np.nonzero(start)
    lines = view.lines(*sheet.places(rows, cols))
    t = start[rows, cols]
    hit = walk(*lines, t, None, 72)
    return rows[hit], cols[hit], tuple(v[hit] for v in lines), t[hit]





def shade(coat, right, up, facing, towards, open_, sun):
    """The colours of a surface as the light falls on it. For each point: how far it faces
    to our right and up, as we see it; how squarely it faces us (1) or is turned edge on
    (0); how far it faces the light; how open it is to the light (1) or shut in, in a
    crease or under something (0); and how much of the light reaches it past whatever
    stands in the way.

    It is soft: there is no line between light and shade. A surface comes into the light
    gradually as it turns to it, and goes from its shade colour, which is bluer as well as
    darker, through its half-way colour to its lit one. A place that is shut in, or in a
    shadow, goes to its shade colour too, and a tight crease darker and bluer still. Then
    a sheen is laid over the edges that face up and to the right, which is what gives its
    black fur a shape."""
    lit = glide((towards - TURN[0]) / (TURN[1] - TURN[0])) * (TURN[2] + (1 - TURN[2]) * np.clip(towards, 0.0, 1.0))
    lit = lit * glide((open_ - SHUT_IN[0]) / (SHUT_IN[1] - SHUT_IN[0])) * sun
    lit = lit[:, None]
    colour = np.where(lit < 0.45, coat.dark + (coat.mid - coat.dark) * (lit / F(0.45)), coat.mid + (coat.lit - coat.mid) * ((lit - F(0.45)) / F(0.55)))
    colour = colour + (coat.lit - colour) * coat.ink[:, None]             # ink is the same in light and shade
    tight = glide(open_ / F(CREASE_FROM))[:, None]
    colour = colour * (np.array(CREASE_TINT, np.float32) + (1 - np.array(CREASE_TINT, np.float32)) * tight)
    flat = np.maximum(np.sqrt(right * right + up * up), F(1e-6))
    away = 1 - facing
    seen_ = glide((open_ - F(0.25)) / F(0.35)) * coat.rim * (1 - coat.ink)
    sheen = RIM[4] * glide((away - RIM[0]) / (RIM[1] - RIM[0])) * glide(((right * RIM_WAY[0] + up * RIM_WAY[1]) / flat - RIM[2]) / (RIM[3] - RIM[2])) * seen_
    return 1 - (1 - colour) * (1 - RIM_LIGHT * sheen[:, None])


def evened(values, pixel, times, wide, high):
    """Values worked out for some pixels of the picture, each evened out with those of its
    neighbours that have one, so many times over: what is left of the grain of working
    them out one point to a pixel."""
    sheet = np.zeros((high + 2, wide + 2), np.float32)
    have = np.zeros((high + 2, wide + 2), np.float32)
    at = (pixel // wide + 1, pixel % wide + 1)
    sheet[at], have[at] = values, 1.0
    for _ in range(times):
        for axis in (0, 1):
            sheet = sheet * 2 + np.roll(sheet, 1, axis) + np.roll(sheet, -1, axis)
            have = have * 2 + np.roll(have, 1, axis) + np.roll(have, -1, axis)
        keep = have > 0
        sheet[keep] /= have[keep]
        have = keep.astype(np.float32)
    return sheet[at]


NOTHING = F(1e6)                         # how deep a pixel is that shows nothing


def nearest_within(deep, reach):
    """For each pixel, how deep the nearest thing is that shows within `reach` pixels of it."""
    r = int(math.ceil(reach))
    high, wide = deep.shape
    padded = np.pad(deep, r, constant_values=NOTHING)
    out = deep.copy()
    for dy in range(-r, r + 1):
        span = int(math.sqrt(max(0.0, reach * reach - dy * dy)))
        for dx in range(-span, span + 1):
            if dx or dy:
                np.minimum(out, padded[r + dy:r + dy + high, r + dx:r + dx + wide], out=out)
    return out


OUT = DENSITY                            # how many pixels to a unit the picture being drawn has: `render` sets it


def render(pose, density=DENSITY, ss=None, view=None, lines=True):
    """One pose as a picture: its colours times how solid each pixel is, and how solid."""
    global OUT
    ss = ss or SS
    view = view or eye()
    OUT = density
    wide, high = int(round((X1 - X0) * density)), int(round((Y1 - Y0) * density))
    sheet = Sheet(X0, Y1, density * ss, wide * ss, high * ss)
    model = Model(pose)
    rows, cols, (dx, dy, dz), t = meet(model, view, sheet)
    px, py, pz = F(view.at[0]) + dx * t, F(view.at[1]) + dy * t, F(view.at[2]) + dz * t

    # Which way the surface faces there.
    e = F(0.45)
    n = np.zeros((len(px), 3), np.float32)
    for kx, ky, kz in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)):
        d = model.far(px + e * kx, py + e * ky, pz + e * kz)
        n += d[:, None] * np.array([kx, ky, kz], np.float32)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    nx, ny, nz = n[:, 0], n[:, 1], n[:, 2]
    facing = np.clip(-(nx * dx + ny * dy + nz * dz), 0.0, 1.0)      # 1 where it faces us squarely, 0 at its edge
    # The light is fixed to the picture: its direction as we see it, and so in the room.
    light = np.asarray(LIGHT) / np.linalg.norm(LIGHT)
    lx, ly, lz = (F(v) for v in view.across * light[0] + view.above * light[1] - view.ahead * light[2])
    towards = nx * lx + ny * ly + nz * lz

    # How shut away from the light it is, which changes slowly from place to place, is
    # worked out for one point of each pixel of the finished picture and used for all of
    # that pixel's points: the one nearest the pixel's middle.
    pixel = (rows // ss) * wide + cols // ss
    off = (rows % ss - (ss - 1) / 2) ** 2 + (cols % ss - (ss - 1) / 2) ** 2
    order = np.lexsort((off, pixel))
    first = order[np.concatenate([[True], pixel[order][1:] != pixel[order][:-1]])] if len(order) else order
    which = np.searchsorted(pixel[first], pixel)
    qx, qy, qz, mx, my, mz = px[first], py[first], pz[first], nx[first], ny[first], nz[first]
    # In a crease, or under something: how much nearer something else is than it would
    # be on open ground, a little way out from the surface.
    hollow = np.zeros(len(first), np.float32)
    for reach_, weight in ((2.2, 0.25), (5.0, 0.35), (15.0, 0.5)):
        d = model.far(qx + mx * F(reach_), qy + my * F(reach_), qz + mz * F(reach_))
        hollow += F(weight) * np.clip(1 - d / F(reach_), 0.0, 1.0)
    open_ = evened(1 - np.clip(hollow, 0.0, 1.0), pixel[first], 1, wide, high)[which]
    # In shadow: a line is followed from the point towards the light, and the nearer it
    # passes to anything on the way, the deeper the shadow.
    sun = np.ones(len(first), np.float32)
    lit_ = np.nonzero(towards[first] > TURN[0])[0]
    sx_, sy_, sz_ = qx[lit_] + mx[lit_] * F(1.2), qy[lit_] + my[lit_] * F(1.2), qz[lit_] + mz[lit_] * F(1.2)
    along = np.full(len(lit_), F(5.0))                     # not from right beside it: small things throw no shadow at their feet
    shade_ = np.ones(len(lit_), np.float32)
    before = np.full(len(lit_), F(1e3))
    for _ in range(14):
        d = model.far(sx_ + lx * along, sy_ + ly * along, sz_ + lz * along)
        # How near the line came to anything between this step and the last one: from
        # the two distances, which says more than either does, and leaves no bands.
        d = np.maximum(d, 0.0)
        back = np.minimum(d * d / (2 * np.maximum(before, F(1e-3))), F(0.6) * d)
        near = np.sqrt(np.maximum(d * d - back * back, 0.0))
        shade_ = np.minimum(shade_, F(5.0) * near / np.maximum(along - back, F(1e-3)))
        before = d
        along = along + np.clip(d, 2.0, 16.0)
    sun[lit_] = np.clip(shade_, 0.0, 1.0)
    sun = evened(sun, pixel[first], 2, wide, high)[which]

    coat, deep = paint(model, px, py, pz)
    colour = shade(coat, nx, ny * F(view.above[1]) + nz * F(view.above[2]), facing, towards, open_, F(1 - SHADOW) + F(SHADOW) * glide(sun))
    colour *= deep[:, None]
    flash = model.pose["flash"]
    if flash:
        colour += (1 - colour) * F(flash)

    out = np.zeros((high * ss, wide * ss, 4), np.float32)
    if lines and len(rows):
        # The lines. One goes round the whole of it: every pixel that shows nothing, but is
        # within a line's width of one that shows something, is ink. And one is drawn
        # wherever a part of it is in front of another: on the part behind, where
        # something a good deal nearer shows within a line's width. (A surface seen nearly
        # edge on gets deeper quickly from pixel to pixel with nothing in front of it, so
        # the more edge on it is, the more is asked.)
        r0, r1 = max(0, int(rows.min()) - 3 * ss - int(LINE_WIDE * density * ss)), min(high * ss, int(rows.max()) + 3 * ss + int(LINE_WIDE * density * ss) + 1)
        c0, c1 = max(0, int(cols.min()) - 3 * ss - int(LINE_WIDE * density * ss)), min(wide * ss, int(cols.max()) + 3 * ss + int(LINE_WIDE * density * ss) + 1)
        depth = np.full((r1 - r0, c1 - c0), NOTHING, np.float32)
        depth[rows - r0, cols - c0] = t
        inside = nearest_within(depth, LINE_INSIDE[0] * density * ss)
        jump = (depth - inside)[rows - r0, cols - c0]
        slope = np.sqrt(np.clip(1 - facing * facing, 0.0, 1.0)) / np.maximum(facing, F(0.08))
        line = glide((jump - F(LINE_INSIDE[1]) - F(1.6 * LINE_INSIDE[0]) * slope) / F(2.5)) * F(LINE_INSIDE[2])
        colour = colour + (INK - colour) * line[:, None]
        ring = (depth >= NOTHING) & (nearest_within(depth, LINE_WIDE * density * ss) < NOTHING)
        part = out[r0:r1, c0:c1]
        part[ring, :3] = INK
        part[ring, 3] = 1.0
    out[rows, cols, :3] = np.clip(colour, 0.0, 1.0)
    out[rows, cols, 3] = 1.0
    img = out.reshape(high, ss, wide, ss, 4).mean(axis=(1, 3))
    return effects(img, model)


def kinds(pose, view, sheet):
    """What each pixel of a sheet shows, without the light: 0 nothing, 1 white fur, 2 black
    fur, 3 the pale of its eyes and the glints in them. Nothing here calls this. It is what
    the model is compared with its picture by, a view at a time, when its shape is fitted:
    by fit_model.py, beside this script."""
    model = Model(pose)
    rows, cols, (dx, dy, dz), t = meet(model, view, sheet)
    coat, _ = paint(model, F(view.at[0]) + dx * t, F(view.at[1]) + dy * t, F(view.at[2]) + dz * t)
    out = np.zeros((sheet.high, sheet.wide), np.int8)
    bright = coat.lit.mean(axis=1)
    out[rows, cols] = np.where(bright > 0.85, 1, np.where(bright > 0.6, 3, 2)).astype(np.int8)
    return out


def to_image(img):
    """A picture as `render` gives it, as one that can be saved."""
    return Image.fromarray(to_bytes(img), "RGBA")


def to_bytes(img):
    """The same as bytes: red, green, blue and how solid, each 0 to 255. A pixel that is
    all but clear is made quite clear, so that a glow does not make its frame any larger."""
    a = np.clip(img[..., 3:], 0.0, 1.0)
    a = np.where(a < 4.0 / 255, 0.0, a)
    rgb_ = np.where(a > 1e-4, img[..., :3] / np.maximum(a, 1e-4), 0)
    return (np.dstack([np.clip(rgb_, 0, 1), a]) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- flat things
# Stars, a glow, dust, a bubble and so on are not solid: they are painted flat, straight on
# to the finished picture, in front of Panda or behind it. Where they are is in units
# across and up from the anchor, as `seen` gives them.

def stamp(img, x, y, reach, shade, alpha=1.0, back=False):
    """Paints something on the picture: shade(u, v) gives its colour and how solid it is at
    each point, u units right of its middle and v up."""
    high, wide = img.shape[:2]
    x0, x1 = max(0, int((x - reach - X0) * OUT)), min(wide, int((x + reach - X0) * OUT) + 2)
    y0, y1 = max(0, int((Y1 - y - reach) * OUT)), min(high, int((Y1 - y + reach) * OUT) + 2)
    if x0 >= x1 or y0 >= y1 or alpha <= 0.003:
        return
    u = (X0 + (np.arange(x0, x1, dtype=np.float32) + 0.5) / OUT - x)[None, :]
    v = (Y1 - (np.arange(y0, y1, dtype=np.float32) + 0.5) / OUT - y)[:, None]
    colour, cover = shade(u + 0 * v, v + 0 * u)
    cover = np.clip(cover, 0.0, 1.0) * F(alpha)
    piece = np.dstack([np.broadcast_to(colour, cover.shape + (3,)) * cover[..., None], cover])
    part = img[y0:y1, x0:x1]
    part[...] = part + piece * (1 - part[..., 3:]) if back else piece + part * (1 - piece[..., 3:])


def solid(d):
    """How solid a pixel is, from how far inside a shape it is, in units."""
    return np.clip(d * OUT + 0.5, 0.0, 1.0)


def turned(u, v, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return u * c + v * s, -u * s + v * c


def star_(size, rot=0.0):
    def shade(u, v):
        a, b = turned(u, v, rot)
        r = np.hypot(a, b) / size
        body = solid((1 - ((np.abs(a) / size) ** 0.6 + (np.abs(b) / size) ** 0.6)) * size * 0.45)
        colour = SPARK + (SPARK_LIGHT - SPARK) * np.clip(1.5 - 2.4 * r, 0, 1)[..., None]
        colour = colour + (1 - colour) * np.clip(1 - r / 0.28, 0, 1)[..., None]
        halo = 0.38 * np.exp(-(r / 0.55) ** 2)
        return np.where(body[..., None] > 0.4, colour, SPARK_LIGHT), np.maximum(body, halo)
    return shade


def glow_(size):
    def shade(u, v):
        r = np.hypot(u, v) / size
        colour = SPARK_LIGHT + (1 - SPARK_LIGHT) * np.clip(1 - r / 0.35, 0, 1)[..., None]
        return colour, 0.85 * np.exp(-(r / 0.42) ** 2) * np.clip(1.7 - 1.7 * r, 0, 1)
    return shade


def bubble_(size):
    def shade(u, v):
        r = np.hypot(u, v) / size
        disc = solid((1 - r) * size)
        glint = np.exp(-(((u + 0.4 * size) / (0.2 * size)) ** 2 + ((v - 0.42 * size) / (0.13 * size)) ** 2))
        glint = glint + 0.6 * np.exp(-(((u - 0.45 * size) / (0.1 * size)) ** 2 + ((v + 0.42 * size) / (0.07 * size)) ** 2))
        colour = BUBBLE + (1 - BUBBLE) * np.clip(glint + 0.3 * r ** 5, 0, 1)[..., None]
        return colour, np.maximum(disc * (0.20 + 0.60 * r ** 5), np.clip(glint, 0, 1) * 0.95 * disc)
    return shade


def dust_(size):
    def shade(u, v):
        cover = np.zeros_like(u)
        light = np.zeros_like(u)
        for cx, cy, r in ((0, -0.05, 0.45), (-0.4, -0.16, 0.32), (0.4, -0.14, 0.34), (-0.1, 0.22, 0.32), (0.26, 0.14, 0.27)):
            d = np.hypot(u / size - cx, v / size - cy) / r
            a = np.clip((1 - d) * 3.2, 0, 1)
            light = np.where(a > cover, np.clip(0.6 + 0.5 * (v / size - cy) / r, 0, 1), light)
            cover = np.maximum(cover, a)
        return DUST * (0.74 + 0.26 * light)[..., None], cover * 0.9
    return shade


def pom_(size, rot=0.0):
    def shade(u, v):
        cover = np.zeros_like(u)
        for k in range(8):
            a, b = turned(u, v, rot + 45.0 * k)
            t = np.clip((a - 0.42 * size) / (0.58 * size), 0.02, 0.98)
            wide = (0.15 if k % 2 == 0 else 0.10) * size * np.sin(np.pi * t) ** 0.6
            cover = np.maximum(cover, solid(wide - np.abs(b)) * (a > 0.42 * size) * (a < size))
        r = np.hypot(u, v) / size
        return SPARK + (SPARK_LIGHT - SPARK) * np.clip(1.7 - 1.5 * r, 0, 1)[..., None], cover
    return shade


def crumb_(size, rot=0.0, green=False):
    """A bit of bamboo: of its skin, or of what is inside it."""
    def shade(u, v):
        a, b = turned(u, v, rot)
        return (BAMBOO[0] if green else BAMBOO_PITH[0]), solid(size - np.hypot(a * 0.85, b * 1.25))
    return shade


def pop_(size, open_=0.0):
    """A bubble bursting: its rim as a ring that opens out and breaks into eight pieces,
    each of them shorter the further it has gone."""
    def shade(u, v):
        r = np.hypot(u, v)
        ring = solid(1.7 - np.abs(r - size * (1 + 0.55 * open_)))
        a = (np.arctan2(v, u) / (2 * np.pi) * 8) % 1.0 - 0.5
        piece = solid((0.5 * (1 - 0.7 * open_) - np.abs(a)) * r * (2 * np.pi / 8))
        return BUBBLE + (1 - BUBBLE) * F(0.5), ring * piece
    return shade


FLAT = dict(star=star_, glow=glow_, bubble=bubble_, dust=dust_, pom=pom_, crumb=crumb_, pop=pop_)


def effects(img, model):
    for name, x, y, opts in model.pose["fx"]:
        opts = dict(opts)
        alpha, back, size = opts.pop("alpha", 1.0), opts.pop("back", False), opts.pop("size", 10.0)
        if size > 0.2:
            stamp(img, x, y, size * (2.0 if name == "pop" else 1.25) + 2, FLAT[name](size, **opts), alpha, back)
    return img



# ---------------------------------------------------------------- timing

def bump(t, start, length):
    """0 -> 1 -> 0 over [start, start + length], smooth."""
    u = (t - start) / length
    return math.sin(math.pi * u) ** 2 if 0 <= u <= 1 else 0.0


def ramp(t, start, length):
    """0 before start, 1 after start + length, smooth in between."""
    u = min(1.0, max(0.0, (t - start) / length))
    return u * u * (3 - 2 * u)


def hold(t, start, end, fade=0.2):
    """1 between start and end, easing in and out over `fade` at each end."""
    return ramp(t, start, fade) * (1 - ramp(t, end - fade, fade))


def settle(t, start, freq=3.2, decay=5.0):
    """A wobble that starts at `start` with a kick and dies away: for things that land."""
    u = t - start
    return math.exp(-decay * u) * math.sin(2 * math.pi * freq * u) if u >= 0 else 0.0


def kick(t, start, decay=6.0):
    """1 at `start`, dying away after it; 0 before."""
    return math.exp(-decay * (t - start)) if t >= start else 0.0


def blink(t, *starts):
    """How far the lids are down for blinks that start at the times given. A blink lasts a
    quarter of whatever the times are in: seconds, or beats in a dance, where it is an
    eighth of a second."""
    for s in starts:
        u = (t - s) / 0.25
        if 0 <= u < 1:
            return (0.55, 1.0, 1.0, 0.5)[int(u * 4)]
    return 0.0


def lids(upper=0.0, lower=0.0):
    return ((upper, lower), (upper, lower))


OPEN, SHUT, HAPPY = lids(), lids(1, 0), lids(0, 1)
REST = (0.0, 0.0, 0.0, 0.0, 0.0)         # an arm hanging at its side


def arm(raised=0.0, forward=0.0, across=0.0, bent=0.0, rolled=0.0):
    return (raised, forward, across, bent, rolled)


def mix(a, b, k):
    """Part way from one tuple of numbers to another."""
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def where(pose, part, point):
    """Where a point of one of its parts is in a pose: in the room, and on the sheet. That
    is before the springs have swung anything and before the pose is stood on the floor;
    flat things placed by it are moved with the pose when it is stood (see `stood`)."""
    m = Model(pose)
    at = getattr(m, part).at(point)
    return at, seen(at)





def belly(across=0.0, up=0.0):
    """A point on the front of its belly, in its body's own measurements."""
    y = BELLY[1] + up
    deep, wide = body_side(BODY_FRONT, y), body_side(BODY_WIDE, y)
    return (across, y, deep * math.sqrt(max(0.0, 1 - (across / wide) ** 2)))


REACHES = {}
SPRING_MOST = 2000.0                     # the hardest pull a spring is given, in units a second, a second


def reach(side, target, rolled=0.0, bent=None, start=None):
    """How to hold an arm so that its paw is at a point (in the measurements of its body
    above the hips; side is -1 for the arm on our left): found by trying, from a coarse
    net of ways of holding it down to a fine one, or from `start`, a way of holding it
    that is known to be close."""
    key = (side, tuple(round(float(v), 2) for v in target), rolled, bent, start)
    if key not in REACHES:
        target_ = np.asarray(target, float)

        def miss(a):
            m = Model({"arm_l" if side < 0 else "arm_r": a})
            palm = np.linalg.inv(m.upper.M) @ (m.palms[0 if side < 0 else 1] - m.upper.t)
            return float(np.linalg.norm(palm - target_))
        if start is not None:
            at = tuple(start[:4])
            value, step = miss(arm(*at, rolled)), 4.0
        else:
            value, at = min(((miss(arm(r, f, c, b, rolled)), (r, f, c, b)) for r in range(-30, 150, 30) for f in range(-30, 120, 30)
                             for c in range(0, 100, 25) for b in ((bent,) if bent is not None else (0, 25, 50))), key=lambda v: v[0])
            step = 15.0
        while step > 0.05:
            moved = False
            for i in range(4 if bent is None else 3):
                for d in (step, -step):
                    trial = list(at)
                    trial[i] += d
                    if i == 3 and not 0 <= trial[3] <= 60:
                        continue
                    v = miss(arm(*trial, rolled))
                    if v < value - 1e-4:
                        value, at, moved = v, tuple(trial), True
            if not moved:
                step *= 0.5
        REACHES[key] = arm(*[round(v, 2) for v in at], rolled)
    return REACHES[key]


HULL = {}


def hull():
    """Points on the outside of each of its parts, in the part's own measurements: enough
    of them to find the lowest thing we see of it, however it is turned or tipped."""
    if not HULL:
        around = np.linspace(0, 2 * math.pi, 16, endpoint=False)
        HULL["body"] = np.array([(body_side(BODY_WIDE, y) * math.sin(a), y, body_side(BODY_FRONT if math.cos(a) > 0 else BODY_BACK, y) * math.cos(a))
                                 for y in np.linspace(BODY_AT[0], BODY_AT[-1], 12) for a in around])
        k = 2 / HEAD_SQUARE

        def bent(v):
            return math.copysign(abs(v) ** k, v)
        HULL["head"] = np.array([(HEAD_RX * float(head_outline(y)) * bent(math.sin(a)), y,
                                  (HEAD_FRONT if math.cos(a) > 0 else HEAD_BACK) * float(head_outline(y)) * bent(math.cos(a)))
                                 for y in np.linspace(-HEAD_DOWN, HEAD_UP, 12) for a in around])
        HULL["ear"] = np.array([(EAR_R * math.cos(a), EAR_R * math.sin(a), 0.0) for a in around])
        thick, wide = arm_outline(ARM_THICK, ARM_END[0]), arm_outline(ARM_WIDE, ARM_END[1])
        HULL["arm"] = np.array([(float(thick(t)) * math.cos(a), t, float(wide(t)) * math.sin(a)) for t in np.linspace(0, ARM_LONG, 9) for a in around[::2]]
                               + [tip for _, tip, _, _ in digits()])
        HULL["foot"] = np.array([(FOOT_R[0] * math.cos(a), 0.0, 0.12 * FOOT_R[2] + FOOT_R[2] * math.sin(a)) for a in around]
                                + [(0.0, FOOT_R[1], 0.12 * FOOT_R[2])])
        HULL["tail"] = np.array([(TAIL[2] * i, TAIL[3] * j, TAIL[4] * k_) for i, j, k_ in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, -1))])
        HULL["round"] = np.array([(0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0)], float)
    return HULL


def low_points(model, feet=False):
    """Points on the outside of it, in the room: all of them, or only those of its feet."""
    h = hull()

    def put(frame, points):
        return points @ frame.M.T + frame.t
    out = [put(foot, h["foot"]) for foot in model.feet]
    if feet:
        return np.concatenate(out)
    out += [put(model.body, h["body"]), put(model.head, h["head"]), put(model.tail, h["tail"])]
    if model.gape > 0.01:
        out.append(put(model.head, np.array([(0.0, model.chin_y - CHIN[3], model.lip_z)])))
    out += [put(ear, h["ear"]) for ear in model.ears]
    for frame, bend in zip(model.arms, model.bends):
        points = h["arm"].copy()
        points[:, 2] += float(bend) * np.maximum(points[:, 1] - ELBOW * ARM_LONG, 0.0) ** 2
        points[:, 1] *= -1
        out.append(put(frame, points))
    for hip, ankle in zip(model.hips, model.ankles):
        out += [hip + LEG_R[0] * h["round"], ankle + LEG_R[1] * h["round"]]
    for kind, frame, size_, left in model.things:
        out.append(put(frame, np.array([(0.0, -1.0, 0.0), (0.0, 2 * left - 1.0, 0.0)])))
    return np.concatenate(out)


def lowest(points, view):
    """How low the lowest of some points of the room is in the picture, in units up from
    the anchor, and how far it would have to be lifted in the room to be on the line."""
    v = points - view.at
    deep = v @ view.ahead
    up = view.far * (v @ view.above) / deep - view.floor[1]
    i = int(np.argmin(up))
    return float(up[i]), float(-up[i] * deep[i] / view.far / view.above[1])


def stand(pose, lift=None):
    """A pose with it stood on the floor of the picture, which is the line the app puts the
    pack's anchor on. Seen from a little above, the fronts of its feet are lower in the
    picture than the point between them, by more or less as it turns. So the whole of it
    is lifted until the lowest point of its feet, as they are when it stands at rest facing
    that way, is on the line: a foot that is then picked up, or the farther foot of a
    walk, stays as high in the picture as it should be. If anything is still below the
    line after that (its feet stuck out in front as it sits, say), it is lifted until
    that is on the line instead. The line drawn round it is allowed for. A hop (`y`) is on
    top of all this. A clip in which a paw has to stay at one point of the picture (the
    fishing clips) gives the lift itself, the same for all its frames."""
    view = eye()
    given = lift is not None
    at_rest = dict(yaw=pose.get("yaw", 0.0), y=0.0)
    for key in ("foot_l", "foot_r"):                        # with its toes pointing the way they do in this pose
        at_rest[key] = (0.0, 0.0, 0.0, 0.0, pose.get(key, BASE[key])[4])
    if not given:
        lift = lowest(low_points(Model(at_rest), feet=True), view)[1] + LINE_WIDE

    def lifted(by):
        # Solid things a clip has placed beside it were placed before it was stood, and go up with it.
        q = dict(pose, y=by)
        if pose.get("things"):
            q["things"] = [(kind, (at[0], at[1] + by, at[2])) + tuple(rest) for kind, at, *rest in pose["things"]]
        return q
    for _ in range(0 if given else 3):
        low, more = lowest(low_points(Model(lifted(lift))), view)
        if low > LINE_WIDE - 0.25:
            break
        lift += more + LINE_WIDE
    lift = round(lift, 2)
    q = lifted(lift)
    q["y"] = lift + pose.get("y", 0.0)
    return q


def stood(pose, lift=None):
    """A pose stood on the floor, and the flat things a clip has placed on it moved with it:
    they were placed before it was stood, so they go by as far as standing it has moved
    its shoulders in the picture. Dust is on the floor, and stays there."""
    q = stand(pose, lift)
    if q.get("fx"):
        a, b = seen(Model(pose).upper.at(NECK)), seen(Model(q).upper.at(NECK))
        q["fx"] = [(name, x, y, opts) if name == "dust" else (name, x + b[0] - a[0], y + b[1] - a[1], opts) for name, x, y, opts in q["fx"]]
    return q


def neat(pose):
    """A pose with its numbers rounded, so that two moments that look the same are the
    same, and the app is given one frame for them, not two."""
    def tidy(v):
        if isinstance(v, (bool, str)):
            return v
        if isinstance(v, (int, float, np.floating, np.integer)):
            return round(float(v), 2)
        if isinstance(v, dict):
            return tuple(sorted((k, tidy(x)) for k, x in v.items()))
        if isinstance(v, (tuple, list, np.ndarray)):
            return tuple(tidy(x) for x in v)
        return v
    out = {}
    for key, value in pose.items():
        value = tidy(value)
        if key == "eyes":
            value = tuple(tuple(round(x * 10) / 10 for x in eye_) for eye_ in value)
        if key == "fx":
            value = tuple((n, x, y, dict(o)) for n, x, y, o in value)
        out[key] = value
    return out





def springs(poses, fps, loop):
    """Adds what trails after it to each pose. Its ears, its arms and its tail are weights
    on springs, pulled by how its head, its shoulders and its hips are speeding up: the
    ears trail a little behind a nod or a jerk of the head and splay when it lands, the
    arms float up as it drops and flop when it lands, and its tail wags after its hips."""
    n = len(poses)
    if n < 3:
        return [{k: v for k, v in p.items() if k != "still"} for p in poses]
    models = [Model(p) for p in poses]

    def pull(points, frames):
        """How each point is speeding up, in its own part's directions: from where it is
        and where it has been, never from where it is going, so nothing stirs before
        what sets it off."""
        points = np.array(points)
        if loop:
            a = (points - 2 * np.roll(points, 1, axis=0) + np.roll(points, 2, axis=0)) * fps * fps
        else:
            a = np.zeros_like(points)
            a[2:] = (points[2:] - 2 * points[1:-1] + points[:-2]) * fps * fps
        out = []
        for acc, f in zip(a, frames):
            axes = f.M / np.maximum(np.linalg.norm(f.M, axis=0, keepdims=True), 1e-9)
            out.append(axes.T @ acc)
        return np.array(out)
    head = pull([m.head.at((0, HEAD_UP, 0)) for m in models], [m.head for m in models])
    chest = pull([m.upper.at((0, SHOULDER[1], 0)) for m in models], [m.upper for m in models])
    hips = pull([m.upper.at(HIP) for m in models], [m.upper for m in models])
    sub = 6
    dt = 1.0 / (fps * sub)

    def run(drive, freq, damp, give, most, least=None):
        # A landing pulls ten times harder than anything else does. Were the spring given
        # all of that it would only be thrown against its stop and stick there, so what
        # drives it is limited; what comes out of it is limited too, but seldom has to be.
        drive = np.clip(drive, -SPRING_MOST, SPRING_MOST)
        w = 2 * math.pi * freq
        x = v = 0.0
        out = np.zeros(n)
        for lap in range(3 if loop else 1):
            for i in range(n):
                for _ in range(sub):
                    v += (-w * w * x - 2 * damp * w * v - give * w * w * drive[i]) * dt
                    x += v * dt
                out[i] = x
        return np.clip(out, -most if least is None else least, most)
    # Its ears are small and stiff: they give a little, and come together less than they splay.
    ear_x, ear_y, ear_z = run(head[:, 0], 4.0, 0.32, 0.0022, 10), run(head[:, 1], 4.4, 0.34, 0.0015, 4, -8), run(head[:, 2], 4.0, 0.32, 0.0022, 10)
    arm_y, arm_z = run(chest[:, 1], 2.6, 0.30, 0.0034, 20), run(chest[:, 2], 2.4, 0.30, 0.0028, 14)
    tail_x, tail_y = run(hips[:, 0], 3.0, 0.26, 0.0022, 6), run(hips[:, 1], 3.2, 0.30, 0.0016, 4)
    done = []
    for i, p in enumerate(poses):
        still = p.get("still", 0.0)
        q = dict(p)
        q.pop("still", None)

        def snap(v, by=0.5):
            v = round(v * (1 - still) / by) * by
            return 0.0 if abs(v) < 2 * by else v
        (lo, lb), (ro, rb) = p.get("ears", ((0.0, 0.0), (0.0, 0.0)))
        q["ears"] = ((lo - snap(ear_x[i]) - snap(ear_y[i]), lb - snap(ear_z[i])), (ro + snap(ear_x[i]) - snap(ear_y[i]), rb - snap(ear_z[i])))
        for key in ("arm_l", "arm_r"):
            a = p.get(key, REST)
            free = 1 - min(1.0, (abs(a[1]) + abs(a[2])) / 60.0)        # an arm that is doing something is not left to swing
            q[key] = (a[0] + snap(arm_y[i]) * free, a[1] - snap(arm_z[i]) * free) + tuple(a[2:])
        swing, lift = p.get("tail", (0.0, 0.0))
        q["tail"] = (swing + snap(tail_x[i], 0.25), lift + snap(tail_y[i], 0.25))
        done.append(q)
    return done


# ---------------------------------------------------------------- the clips
#
# Each is given the time in seconds and returns a pose: only what differs from BASE, which
# lists every setting. "Left" and "right" are as we see them when it faces us.

FACING = 20.0                            # how far round to our right it stands when it is doing nothing
IDLE_TALL = 306.0                        # how tall the idle clip comes out, in units: the app walks it 0.55 of this a second
BUBBLE_AT = (-0.62, -0.30)               # where the middle of a bubble is from the corner of its mouth, as shares of the bubble's size


def in_body(pose, point):
    """A point of the room, in the measurements of its body above the hips in a pose."""
    m = Model(pose)
    return np.linalg.inv(m.upper.M) @ (np.asarray(point, float) - m.upper.t)


def lips(pose, across=0.0, out=2.0):
    """A point just in front of its mouth in a pose: in the room, and on the sheet."""
    m = Model(pose)
    at = m.head.at((across, MOUTH_Y - 2.0, m.lip_z + out))
    return at, seen(at)


def on_belly(side, lifted=0.0):
    """An arm with its paw flat on its belly, or lifted off it by so much (0 to 1)."""
    x, y, z = belly(side * 30.0, -2.0 + 9.0 * lifted)
    return reach(side, (x + side * 8.0 * lifted, y, z + 3.0 + 20.0 * lifted), bent=22.0)


# Sat down, its bottom is on the floor and its feet are stuck out in front, their soles
# towards us: how far out each is, how high, how far forward, how far its toes are tipped up,
# and how far they are turned out.
SIT_DOWN = BODY_AT[0] - 3.0
SOLES = (9.0, 24.0, 60.0, 66.0, 8.0)


def on_heel(side, toes, splay):
    """A foot stuck out in front as in SOLES, with its toes tipped up and turned out this
    far instead: it turns about its heel, which stays where it is, as a foot resting on its
    heel does. Turned about its middle, its heel would dip, and the whole of Panda would be
    lifted to keep it on the floor."""
    def heel(toes_, splay_):
        return ry(side * (FOOT_OUT + splay_)) @ rx(-toes_) @ np.array([0.0, 0.0, -0.88 * FOOT_R[2]])
    d = heel(SOLES[3], SOLES[4]) - heel(toes, splay)
    return (SOLES[0] + side * d[0], SOLES[1] + d[1], SOLES[2] + d[2], toes, splay)


def sitting():
    """Sat down: the whole of what is above its feet comes down until its bottom is on the
    floor, its belly spreads a little, and its feet stick out in front."""
    return dict(yaw=FACING, crouch=SIT_DOWN, plump=0.05, foot_l=SOLES, foot_r=SOLES, arm_l=arm(-8, 10, 0, 10), arm_r=arm(-8, 10, 0, 10))


def beat_(u):
    """A thump on the beat that is not a jolt: up quickly, away slowly. u is how far through
    the beat, 0 to 1."""
    u = u % 1.0
    return float(glide(u / 0.14)) if u < 0.14 else math.exp(-4.6 * (u - 0.14))


def idle(t):
    """Standing about, which the app breathes for it. Something to one side catches its
    eye; its tummy rumbles and it gives it a pat; it has a great yawn, smacks its lips and
    shifts its weight from one foot to the other. The quiet things come first, and the
    yawn is a treat."""
    p = dict(yaw=FACING)
    up = blink(t, 1.2, 4.21)
    look, nod, turn_, tilt = [0.0, 0.0], 0.0, 0.0, 0.0

    # Its eyes go first, then its head follows them round, and its shoulders a little.
    eyes, head = hold(t, 1.7, 3.75, 0.16), hold(t, 1.85, 4.0, 0.5)
    look[0] -= 3.4 * eyes * (1 - 0.8 * head)
    look[1] += 1.6 * hold(t, 2.7, 3.3, 0.16)
    turn_ -= 34 * head
    tilt -= 5 * head
    p.update(twist=-8 * hold(t, 1.95, 4.05, 0.6), sway=-1.5 * head)
    up = max(up, blink(t, 1.87))

    u = t - 4.5                          # its tummy rumbles
    if 0 <= u < 2.6:
        # The rumble and the pats go three times a second, a whole number of the frames
        # the clip is sampled at, so each shake and each pat is drawn the same.
        rumble = -math.sin(2 * math.pi * 3 * u) * hold(u, 0.0, 0.75, 0.12)
        down, pat = hold(u, 0.12, 2.3, 0.32), hold(u, 0.85, 2.3, 0.3)
        taps = min(1.0, max(0.0, 1.6 * math.sin(2 * math.pi * 3 * (u - 1.125)))) * hold(u, 1.05, 2.1, 0.1)
        nod += 13 * down
        look[1] -= 2.6 * down * (1 - pat)
        tilt += 4 * pat
        p.update(plump=0.07 * rumble + 0.03 * taps, x=0.8 * rumble, bow=3 * down,
                 arm_l=mix(REST, mix(on_belly(-1, 1.0), on_belly(-1), taps), pat))
        if pat > 0.55:
            p["eyes"] = HAPPY

    u = t - 7.15                         # a yawn
    if 0 <= u < 2.85:
        wide = ramp(u, 0.05, 0.8) * (1 - ramp(u, 1.5, 0.5))
        out = ramp(u, 0.2, 0.75) * (1 - ramp(u, 1.5, 0.7))
        smack = bump(u, 2.12, 0.22) + bump(u, 2.44, 0.22)
        nod -= 9 * wide - 3 * smack
        tilt += 5 * wide
        up = max(up, ramp(u, 0.1, 0.4) * (1 - ramp(u, 1.7, 0.4)), 0.35 * hold(u, 1.9, 2.8, 0.25))
        p.update(mouth=0.95 * wide + 0.14 * smack, squash=-0.035 * out, arm_l=arm(34 * out, -14 * out, 0, 8 * out),
                 arm_r=arm(44 * out, -14 * out, 0, 5 * out), twist=5 * out, ears=((5 * wide, 0), (5 * wide, 0)))

    shift = hold(t, 9.1, 9.95, 0.4)      # it shifts its weight
    p["sway"] = p.get("sway", 0.0) + 2.5 * shift
    p["foot_l"] = (0, 3.5 * bump(t, 9.15, 0.5), 0, 6 * bump(t, 9.15, 0.5), 0)
    p.setdefault("ears", ((0.0, 0.0), (-10 * bump(t, 0.5, 0.2) - 7 * bump(t, 0.74, 0.2), 0.0)))
    p.setdefault("eyes", lids(min(1.0, up)))
    p.update(look=tuple(look), head_nod=nod, head_yaw=turn_, head_tilt=tilt)
    return p


def walk(t):
    """One stride (two steps) of a waddle, turned to go to our right. With a walk clip the
    app adds no motion of its own, so all of it is here. Each foot stays where it is put
    on the floor while it carries Panda over it, going back exactly as fast as the app
    moves the mate forward, and is then picked up and swung through, already going back
    again as it comes down. Its body rocks over the foot that is down, its head stays more
    upright than the rest of it, and its arms swing against its feet."""
    period, yaw = 0.64, 62.0
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # The app moves the mate 0.55 of the idle clip's height a second, so that is how fast
    # the floor of the picture goes back under it, and how long a stride is in the picture.
    stride = 0.55 * IDLE_TALL * period / 2
    p = dict(yaw=yaw, head_yaw=-16.0, look=(1.8, 0.0))
    for key, side, start in (("foot_l", -1, 0.0), ("foot_r", 1, 0.5)):
        # The nearer foot looks larger than the farther one, and what it does looks larger
        # too: so that both go back at the floor's speed in the picture, the nearer one
        # takes shorter strides in the room than the farther one.
        mine = stride * eye().flat((0.0, 0.0, FOOT[2] * c - side * FOOT[0] * s))[2] / eye().far
        u = (t / period + start) % 1.0
        if u < 0.5:                      # down, and going back: a whole stride in half the time
            along, up, toes = mine * (0.5 - 2 * u), 0.0, 0.0
        else:                            # picked up, swung through, and going back again as it comes down
            v = (u - 0.5) / 0.5
            along = mine * (-4 * v ** 3 + 6 * v * v - v - 0.5)
            up, toes = 13 * math.sin(math.pi * v) ** 1.2, 22 * math.sin(math.pi * v) * (1 - 1.6 * v)
        p[key] = (side * along * c, up, along * s, toes, -FOOT_OUT)       # its toes point the way it faces as it goes
    ph = 2 * math.pi * t / period
    over = -math.sin(ph + 0.5)           # which foot its weight is over: -1 the left, which is down first, 1 the right
    landed = (2 * t / period) % 1.0      # how long it is since a foot came down, as a share of a step
    # It gives as each foot comes down, and rises over the foot as it passes over it. Each
    # arm swings against the foot on its own side, and its tail wags behind.
    p.update(rock=3.4 * over, crouch=2.5 * math.exp(-7 * landed) - 3.0 * abs(math.sin(ph)) ** 1.3, plump=0.03 * math.exp(-7 * landed),
             twist=7 * math.cos(ph), head_tilt=-2.5 * over, head_nod=1.5 * math.cos(2 * ph), bow=3.0,
             arm_l=arm(2 + 5 * max(0, -over), -30 * math.cos(ph), 0, 6), arm_r=arm(2 + 5 * max(0, over), 30 * math.cos(ph), 0, 6))
    return p


def sit(t):
    """Sat down with its feet out in front of it, soles towards us. It blinks, wiggles its
    toes, looks about, and gives a contented sigh."""
    p = dict(sitting(), eyes=lids(blink(t, 1.2, 3.87, 8.55)))
    wig = hold(t, 2.0, 3.5, 0.25)
    a, b = math.sin(2 * math.pi * 2.0 * t), math.sin(2 * math.pi * 2.0 * t + 2.2)
    p["foot_l"] = on_heel(-1, SOLES[3] + 7 * a * wig, SOLES[4] + 6 * a * wig)
    p["foot_r"] = on_heel(1, SOLES[3] + 7 * b * wig, SOLES[4] + 6 * b * wig)
    eyes, head = hold(t, 4.3, 6.3, 0.16), hold(t, 4.45, 6.5, 0.5)
    p.update(look=(3.2 * eyes * (1 - 0.8 * head), -2.4 * wig), head_yaw=30 * head, head_tilt=4 * head, head_nod=7 * wig)
    sigh = hold(t, 6.9, 8.2, 0.4)
    if sigh > 0:
        p.update(breath=1.6 * bump(t, 6.9, 0.8), plump=0.05 + 0.04 * ramp(t, 7.4, 0.5) * sigh, head_tilt=5 * sigh, head_nod=4 * sigh,
                 mouth=0.12 * bump(t, 7.3, 0.7), eyes=HAPPY if sigh > 0.5 else lids(0, 0.3))
    return p


def sleep(t):
    """Asleep sitting up, slumped, its head sunk to one side. Its belly goes out and in as
    it breathes, its mouth a little open, with a bubble at the corner of it that grows as
    it breathes out. An ear twitches as it dreams. The app adds the Zs."""
    b = 0.5 + 0.5 * math.cos(2 * math.pi * t / 4.0)             # 0 breathed out, 1 breathed in, which is how the nap begins
    p = dict(sitting(), eyes=SHUT, bow=7.0 - 2.5 * b, head_nod=13.0 - 4 * b, head_tilt=9.0, head_yaw=-6.0, breath=2.4 * b, plump=0.05 + 0.03 * (1 - b),
             mouth=0.10 + 0.07 * (1 - b), arm_l=arm(-10 + 3 * b, 8, 0, 12), arm_r=arm(-10 + 3 * b, 8, 0, 12), still=1.0,
             foot_l=on_heel(-1, 58.0, 16.0), foot_r=on_heel(1, 54 + 10 * bump(t, 2.5, 0.3), 16.0),
             ears=((8.0 + 2 * b, 4.0), (9.0 + 2 * b - 10 * bump(t, 1.2, 0.22) - 6 * bump(t, 1.46, 0.2), 4.0)))
    _, (x, y, _) = lips(p, -1.5 * SMILE[0])
    size = 4.5 + 10.0 * (1 - b)
    p["fx"] = [("bubble", x + BUBBLE_AT[0] * size, y + BUBBLE_AT[1] * size, dict(size=size))]
    return p


def bop(t):
    """What it does during the built-in dance moves, which add their own bounces, leans and
    spins: two beats. It dips on each beat and turns its shoulders one way and then the
    other, its arms flapping, its head rocking the other way to its shoulders."""
    b = t / 0.5
    hit = beat_(b)
    side = 1 if int(b) % 2 == 0 else -1
    swing = side * (0.25 + 0.75 * hit)
    return dict(yaw=FACING - 8, crouch=6 * hit, squash=0.025 * hit, twist=11 * swing, head_yaw=-7 * swing, head_tilt=6 * swing, head_nod=5 * hit - 2,
                arm_l=arm(4 + 24 * hit * (side > 0), 10, 0, 8), arm_r=arm(4 + 24 * hit * (side < 0), 10, 0, 8),
                eyes=HAPPY if side > 0 else OPEN, mouth=(0.34 if side > 0 else 0.12) * (0.35 + 0.65 * hit), look=(0, 0) if side > 0 else (2.4 * hit, 0.8))


def belly_drum(t):
    """Eight beats. It drums on its belly, one paw and then the other, the belly wobbling
    from each smack; the drumming doubles into a roll; then both paws come down at once,
    it crouches, and jumps for joy in a burst of stars, and lands in a puff of dust. Clip
    dances get no motion from the app, so the bounces and the jump are drawn in."""
    b = t / 0.5
    # When each paw lands, in beats. In the roll the paw on our right comes two frames after
    # the one on our left, so that every smack falls on a frame.
    hits = [(0.5 * k, "lr"[k % 2]) for k in range(1, 8)] + [(4 + 0.5 * k, "l") for k in range(4)] + [(4.2 + 0.5 * k, "r") for k in range(4)]
    hits += [(6.0, "l"), (6.0, "r")]
    front = ramp(b, 0.0, 0.45) * (1 - ramp(b, 6.08, 0.25))     # how far its arms are brought round to its belly
    roll = hold(b, 4.0, 6.0, 0.3)
    pulse = beat_(b) if b < 6 else 0.0
    side = 1 if int(b) % 2 == 0 else -1
    on = ramp(b, 0.0, 0.5) * (1 - ramp(b, 7.5, 0.5))         # it starts and ends standing as it does in the idle clip
    p = dict(yaw=FACING + (10.0 - FACING) * on, eyes=HAPPY if b > 0.25 else OPEN, crouch=4 * pulse + 3 * roll,
             twist=4 * side * (0.3 + 0.7 * pulse) * (1 - roll) * on, head_nod=4 * pulse + 3 * roll, head_tilt=4 * side * (0.3 + 0.7 * pulse) * (1 - roll) * on,
             mouth=(0.22 + 0.22 * pulse + 0.22 * roll) * ramp(b, 0.0, 0.4), x=1.4 * roll * math.sin(2 * math.pi * 8 * t))
    wobble, fx = 0.0, []
    for key, way in (("l", -1), ("r", 1)):
        mine = [h for h, s in hits if s == key]
        before = max([h for h in mine if h <= b], default=None)
        after = min([h for h in mine if h > b], default=None)
        up = 0.0                         # how far the paw is off the belly
        if after is not None:
            start = before if before is not None else after - 1.0
            u = (b - start) / (after - start)
            up = math.sin(math.pi * min(1.0, u)) ** 0.7
        elif before is not None:
            up = min(1.0, (b - before) * 3)
        p["arm_" + key] = mix(REST, mix(on_belly(way), on_belly(way, 1.0), up), front)
        for h in mine:
            age = (b - h) * 0.5
            if age >= 0:
                # A wobble slow enough for the frames to show: out, back past where it was, and still.
                strong = 0.6 if h == 6.0 else (0.55 if h < 4 else 0.4)
                wobble += strong * math.exp(-5 * age) * math.cos(2 * math.pi * 3.2 * age)
                if age < 0.13:
                    _, (x, y, _) = where(p, "body", belly(way * 30.0, 0.0))
                    k = age / 0.13
                    fx.append(("pom", x, y, dict(size=(11 + 12 * k) * (1.35 if h == 6.0 else 1), alpha=1 - k * k, rot=30.0 * (key == "l") + 22.0 * h)))
    p["plump"] = 0.10 * wobble
    if b >= 6.0:
        # Down, up, over the top, and down again.
        leap0, land = 6.28, 7.2
        u = (b - leap0) / (land - leap0)
        air = math.sin(math.pi * u) if 0 <= u <= 1 else 0.0
        thud = kick(b, land, 5.0) if b >= land else 0.0
        up = ramp(b, leap0 - 0.1, 0.3) * (1 - ramp(b, land, 0.6))
        p.update(crouch=12 * bump(b, 5.95, 0.5) + 12 * thud * math.cos(2 * math.pi * 1.5 * (b - land)),
                 squash=0.07 * bump(b, 5.95, 0.5) - 0.06 * air + 0.09 * thud,
                 y=74 * air, twist=0.0, head_tilt=0.0, x=0.0, head_nod=-8 * up + 8 * thud, mouth=0.25 * (1 - ramp(b, 7.5, 0.4)) + 0.6 * up,
                 plump=p["plump"] + (0.08 * math.exp(-10 * (b - land)) * math.cos(2 * math.pi * 1.6 * (b - land)) if b >= land else 0.0),
                 arm_l=mix(p["arm_l"], arm(98, -6, 0, 0), up), arm_r=mix(p["arm_r"], arm(90, -6, 0, 0), up),
                 foot_l=(2 * air, 0, 0, -22 * air, 8 * air), foot_r=(2 * air, 0, 0, -22 * air, 8 * air))
        if b > 7.7:
            p["eyes"] = lids(blink(b, 7.72))
        if 0 <= u < 1.3:
            _, (cx, cy, _) = where(p, "head", (0, 0.5 * HEAD_UP, 0))
            for k in range(9):
                rnd = random.Random(40 + k)
                a = 2 * math.pi * k / 9 + 0.3
                far = (80 + 85 * min(1.0, u * 1.1) ** 0.6) * rnd.uniform(0.8, 1.15)
                fx.append(("star", cx + far * math.cos(a) * 1.05, cy + far * math.sin(a) * 0.8 - 30 * u * u,
                           dict(size=rnd.uniform(9, 16) * (1 - 0.45 * u), alpha=min(1.0, 2.6 * (1.3 - u)), rot=40.0 * u + 20 * k, back=k % 3 == 0)))
        if 0 <= b - land < 0.55:
            k = (b - land) / 0.55
            for way in (-1, 1):
                fx.append(("dust", way * (78 + 40 * k), 2 + 8 * k, dict(size=16 + 16 * k, alpha=0.9 * (1 - k))))
    p["fx"] = fx
    return p


def tick_tock(t):
    """Eight beats. Both arms up, and the whole of it rocks from side to side, tick, tock:
    its weight goes over one foot and the other comes off the floor, its head lagging a
    little behind its shoulders and its eyes going ahead of them, while a light gathers at
    each paw. Then it spins right round with a hop and the light goes off in a ring of
    stars."""
    b = t / 0.5
    go = 6.0
    up = ramp(b, 0.0, 0.8) * (1 - ramp(b, 7.25, 0.6))

    def tick(b):
        """Which side it is over, -1 to 1. Each beat it swings across in under half a beat,
        gently at first, goes a little past and rocks back; and it comes upright as it
        crouches for the hop."""
        if b < 1:
            return 0.0
        if b >= go - 0.3:
            return (1.0 if int(go - 1.001) % 2 == 0 else -1.0) * (1 - float(glide((b - go + 0.3) / 0.45)))
        k = int(b - 1)
        new = 1.0 if k % 2 == 0 else -1.0
        old = 0.0 if k == 0 else -new
        return old + (new - old) * float(glide((b - 1 - k) / 0.45)) + new * 0.15 * settle(b, k + 1.45, 2.0, 4.0)
    s, late = tick(b), tick(b - 0.12)
    u = (b - go - 0.15) / 1.05
    air = math.sin(math.pi * u) if 0 <= u <= 1 else 0.0
    spin = 360 * float(glide((b - go - 0.1) / 1.2)) if b >= go else 0.0
    thud = kick(b, go + 1.2, 5.5) if b >= go + 1.2 else 0.0
    throw = hold(b, go, 7.3, 0.3) if b >= go else 0.0
    on = ramp(b, 0.0, 0.6) * (1 - ramp(b, 7.4, 0.6))         # it starts and ends standing as it does in the idle clip
    # Its weight comes down on the foot it rocks on to, and it gives a little under it.
    beat = (b - 1) % 1.0
    dip = float(glide(beat / 0.42)) * math.exp(-4 * max(0.0, beat - 0.42)) * up if 1 <= b < go - 0.3 else 0.0
    face = hold(b, go, 7.8, 0.35) if b >= go else 0.0      # its joy at the burst, which lasts until it has landed
    p = dict(yaw=FACING + (8.0 - FACING) * on + spin, rock=10.0 * s * up, head_tilt=6.5 * late * up, twist=-4 * s * up,
             look=(3.0 * s * up * (1 - throw), 1.2 * up),
             arm_l=arm(84 * up + 9 * s * up + 14 * throw, -4 * up, 0, 0), arm_r=arm(84 * up - 9 * s * up + 14 * throw, -4 * up, 0, 0),
             foot_l=(0, 7 * max(0.0, s) * up, 0, 10 * max(0.0, s) * up - 20 * air, 0),
             foot_r=(0, 7 * max(0.0, -s) * up, 0, 10 * max(0.0, -s) * up - 20 * air, 0),
             y=50 * air, crouch=3.5 * dip + 9 * bump(b, go - 0.3, 0.5) + 10 * thud * math.cos(2 * math.pi * 1.4 * (b - go - 1.2)),
             squash=0.02 * dip + 0.05 * bump(b, go - 0.3, 0.5) - 0.05 * air + 0.08 * thud,
             tail=(4 * (tick(b - 0.3) - s) * up, 0.0),     # its tail trails behind each swing
             mouth=max(0.16 * up * (1 - ramp(b, go, 0.3)), 0.8 * face), head_nod=-6 * throw, eyes=HAPPY if face > 0.5 else lids(blink(b, 7.6)),
             flash=0.5 * kick(b, go + 0.15, 9.0) if b >= go + 0.15 else 0.0)
    fx = []
    charge = min(1.0, max(0.0, (b - 0.8) / 5.0))
    m = Model(p)
    tips = [seen(a.at((0, -ARM_LONG - 4, 0))) for a in m.arms]
    if 0.8 < b < go + 0.3:
        fade = 1 - ramp(b, go + 0.05, 0.25)
        for k, (x, y, z) in enumerate(tips):
            fx.append(("glow", x, y + 4, dict(size=(16 + 26 * charge) * (1 + 0.08 * math.sin(2 * math.pi * 3 * t + k)), alpha=fade, back=True)))
            fx.append(("star", x, y + 4, dict(size=8 + 11 * charge, rot=150.0 * t + 45 * k, alpha=fade)))
            for j in range(2):           # a twinkle or two left behind where the paw has been
                age = (t * 5 + 0.5 * j + 0.3 * k) % 1.0
                rnd = random.Random(int(t * 5 + 0.5 * j + 0.3 * k) * 7 + j + 3 * k)
                fx.append(("star", x - 18 * s * age + rnd.uniform(-22, 22), y + 6 - 50 * age + rnd.uniform(-12, 12),
                           dict(size=6.5 * (1 - age) * (0.5 + charge), rot=rnd.uniform(0, 90), alpha=fade * (1 - age))))
    burst = (b - go - 0.15) / 1.5
    if 0 <= burst < 1:
        cx, cy, _ = seen(m.head.at((0, HEAD_UP, 0)))
        fx.append(("glow", cx, cy, dict(size=36 + 84 * (1 - burst), alpha=(1 - burst) ** 2, back=True)))
        for k in range(12):
            rnd = random.Random(900 + k)
            a = 2 * math.pi * k / 12 + 0.2
            far = (45 + 115 * burst ** 0.55) * rnd.uniform(0.75, 1.1)
            fx.append(("star", cx + far * math.cos(a) * 1.2, cy + far * math.sin(a) * 0.7 - 50 * burst * burst,
                       dict(size=rnd.uniform(10, 18) * (1 - 0.5 * burst), rot=rnd.uniform(0, 90) + 120 * burst,
                            alpha=min(1.0, 3 * (1 - burst)), back=k % 3 == 0)))
    p["fx"] = fx
    return p


CANE = 34.0                              # how big the stick of bamboo is: half as long
HOLDING = arm(0, 52, 34, 26, 0)          # an arm held out in front with a stick upright in its paw
NIBBLE = 7.0                             # how far its head is nodded down over a stick it is eating
GNAW = (-0.66, -0.58, 0.48)              # the way a stick it is eating points away from its mouth, in its body's own directions


def stick_way(v):
    """How far a stick must be turned and rolled to point a way in the room."""
    v = np.asarray(v, float) / np.linalg.norm(v)
    roll = math.degrees(math.acos(max(-1.0, min(1.0, v[1]))))
    return (math.degrees(math.atan2(v[2], -v[0])) if roll > 0.05 else 0.0), roll


def gnawing(side, left):
    """How it holds an arm to have its paw on a stick it is eating, of which so much is
    left: the paw on our left holds it lower down than the other, and both come up to its
    mouth as it gets shorter."""
    mouth = in_body(dict(head_nod=NIBBLE), lips(dict(head_nod=NIBBLE))[0])
    way = np.array(GNAW) / np.linalg.norm(GNAW)
    along = (17.0 + 1.15 * CANE * left) if side < 0 else (15.0 + 0.40 * CANE * left)
    at = mouth + way * along + np.array([side * 4.0, -6.0, 0.0])
    return reach(side, (round(at[0], 1), round(at[1], 1), round(at[2], 1)), bent=38.0)


def bamboo_snack(t):
    """Eight beats. It brings a stick of bamboo out from behind its back and tosses it from
    paw to paw, the stick turning over in the air and its head and eyes following it all
    the way; then it throws it high, catches it in both paws, and eats it: three quick
    bites, each shorter than the last, bits flying, and a gulp."""
    b = t / 0.5
    flights = [(1.2, 2.4, "l", "r"), (2.9, 4.1, "r", "l"), (4.6, 5.8, "l", "m")]       # leaves a paw, lands, from, to
    bites = (6.1, 6.5, 6.9, 7.2)                                                     # when it bites: the last is the last of it
    p = dict(yaw=FACING + (10.0 - FACING) * ramp(b, 0.0, 0.5) * (1 - ramp(b, 7.5, 0.5)))     # it starts and ends standing as it does in the idle clip
    fetch = bump(b, 0.0, 0.9) if b < 0.45 else (1 - ramp(b, 0.45, 0.55))      # its paw goes behind its back for it
    eat = ramp(b, 5.25, 0.55) * (1 - ramp(b, 7.3, 0.55))                      # how far its paws are brought up to its mouth
    left = 1.0 - 0.28 * sum(ramp(b, at, 0.06) for at in bites[:3])             # how much of the stick is left
    busy = {"l": ramp(b, 0.5, 0.5) * (1 - ramp(b, 5.0, 0.5)), "r": ramp(b, 1.4, 0.6) * (1 - ramp(b, 3.5, 0.7))}
    for key, side in (("l", -1), ("r", 1)):
        a = mix(REST, HOLDING, busy[key])
        throw = sum(-0.5 * bump(b, s - 0.42, 0.42) + 1.0 * bump(b, s - 0.12, 0.5) for s, e, src, dst in flights if src == key)
        give = sum(bump(b, e - 0.05, 0.5) for s, e, src, dst in flights if dst == key)
        a = (a[0] + 20 * throw, a[1] + 50 * throw - 12 * give, a[2], a[3] - 14 * throw + 10 * give, a[4])
        p["arm_" + key] = mix(a, gnawing(side, left), eat) if eat > 0 else a
    if b < 1.0:
        p["arm_l"] = mix(p["arm_l"], arm(6, -58, 0, 10), fetch)
        p["twist"] = -9 * fetch
    wait = hold(b, 5.0, 5.86, 0.3)                           # its head back and its mouth open, waiting for it to come down
    # The whole of it takes part: it sinks as it winds up for a throw, rises with it, gives
    # under a catch and rocks towards the paw that makes it.
    wind = sum(bump(b, s - 0.42, 0.42) for s, e, src, dst in flights)
    rise = sum(bump(b, s - 0.12, 0.5) for s, e, src, dst in flights)
    catch = sum((-1 if dst == "l" else 1) * bump(b, e - 0.05, 0.5) for s, e, src, dst in flights if dst != "m")
    p.update(mouth=0.5 * wait, head_nod=-16 * wait + NIBBLE * eat, squash=0.02 * wind - 0.02 * rise, bow=-3 * wait,
             crouch=6 * wind - 3 * rise + 4 * abs(catch) + 5 * bump(b, 5.75, 0.5), rock=2.5 * catch)

    def held(key, pose):
        """Where a stick is that stands upright in a paw."""
        m = Model(pose)
        i = 0 if key == "l" else 1
        return m.palms[i] + m.palm_ways[i] * (CANE_R * CANE + 1.0) + np.array([0.0, 0.2 * CANE, 0.0])

    def gnawed(pose, left_):
        """Where a stick is that it is eating, and which way it points: its top is at its mouth."""
        m = Model(pose)
        way = m.upper.M @ (np.array(GNAW) / np.linalg.norm(GNAW))
        way /= np.linalg.norm(way)
        return lips(pose)[0] + way * CANE * (2 * left_ - 1), stick_way(-way)
    stick = None                         # where it is, turned, rolled, and how much is left of it
    for s, e, src, dst in flights:
        if s <= b < e:
            u = (b - s) / (e - s)
            a0 = held(src, p)
            if dst == "m":               # up high, and down into both paws in front of its mouth
                a1, (turn1, roll1) = gnawed(p, 1.0)
                at = a0 + (a1 - a0) * u
                at[1] += 190.0 * 4 * u * (1 - u) * (1 - 0.2 * u)
                stick = (at, turn1 * u, (roll1 + 720.0) * float(glide(u)), 1.0)
            else:
                at = a0 + (held(dst, p) - a0) * u
                at[1] += 170.0 * 4 * u * (1 - u)
                stick = (at, 12.0, (360.0 if dst == "r" else -360.0) * u, 1.0)
    if stick is None and b < flights[-1][0]:
        key = "l"
        for s, e, src, dst in flights:
            if b >= e and dst in "lr":
                key = dst
        stick = (held(key, p), 0.0, -8.0 if key == "l" else 8.0, 1.0)
    elif stick is None and b < bites[-1]:
        at, (turn_, roll_) = gnawed(p, left)
        stick = (at, turn_, roll_, left)
    fx = []
    if b >= flights[-1][1]:
        # It bites: its mouth opens before each bite and snaps shut on it, its head darting
        # at the stick, and it chews in between. Then a gulp that goes down into its belly.
        gape = max(ramp(b, at - 0.24, 0.16) * (1 - ramp(b, at - 0.03, 0.06)) for at in bites)
        snap = sum(kick(b, at, 9.0) for at in bites if b >= at)
        chew = b - bites[-1]
        munch = max(0.0, math.sin(2 * math.pi * 2.4 * (chew - 0.05))) * (0.05 < chew < 0.46)
        gulp = bump(chew, 0.46, 0.3)
        p.update(mouth=0.62 * gape + 0.18 * munch, head_squash=0.04 * snap + 0.03 * munch,
                 head_nod=p["head_nod"] + 5 * snap + 4 * munch + 8 * gulp - 3 * bump(chew, 0.36, 0.2),
                 eyes=HAPPY, plump=0.05 * bump(chew, 0.55, 0.3), breath=1.5 * bump(chew, 0.5, 0.35),
                 head_tilt=3 * math.sin(2 * math.pi * 2.4 * chew) * (0 < chew < 0.46))
        if chew > 0.74:
            p["eyes"] = lids(blink(chew, 0.76))
        _, (mx, my, _) = lips(p)
        for i, at in enumerate(bites):
            age = (b - at) / 0.9
            if 0.03 < age < 1:
                for k in range(3):
                    rnd = random.Random(60 + 7 * i + k)
                    fx.append(("crumb", mx + rnd.uniform(-60, 60) * age ** 0.6, my + rnd.uniform(8, 40) * age - 120 * age * age,
                               dict(size=rnd.uniform(2.8, 4.6), rot=rnd.uniform(0, 180) + 300 * age, alpha=1 - age ** 3, green=k != 1)))
    if stick is not None and b >= 0.42:
        at, turn_, roll_, left_ = stick
        if b < flights[-1][1]:           # its head and its eyes follow the stick
            x, y, _ = seen(at)
            hx, hy, _ = seen(where(p, "head", (0, 10, 0.8 * HEAD_FRONT))[0])
            dx, dy = x - hx, y - hy
            far = math.hypot(dx, dy) + 1e-6
            k = min(1.0, far / 160)
            p["look"] = (3.2 * dx / far * k, 2.6 * dy / far * k)
            p["head_yaw"] = 20 * dx / far * k
            p["head_nod"] = p["head_nod"] - 13 * max(0.0, dy / far) * k * (1 - wait)
            p["head_tilt"] = 4 * dx / far * k
        p["things"] = [("bamboo", tuple(float(v) for v in at), CANE, float(turn_), float(roll_), float(left_))]
    p["fx"] = fx
    return p


def nod_off(t):
    """An action, seven and a half seconds. It yawns, its eyelids sink, its head nods lower
    each time and it goes to sleep where it stands, tipping slowly over with a bubble
    growing at its mouth. The bubble bursts; it starts awake with a hop, shakes its head,
    and grins. It starts and ends standing as in the idle clip."""
    wake = 4.75
    p = dict(yaw=FACING)
    if t < 1.6:
        wide = ramp(t, 0.1, 0.65) * (1 - ramp(t, 1.15, 0.45))
        out = hold(t, 0.2, 1.55, 0.5)
        p.update(mouth=0.92 * wide, head_nod=-12 * wide, squash=-0.03 * wide,
                 arm_l=arm(42 * out, -8 * out, 0, 8 * out), arm_r=arm(50 * out, -8 * out, 0, 5 * out),
                 eyes=lids(max(ramp(t, 0.15, 0.35) * (1 - ramp(t, 1.3, 0.3)), 0.25 * ramp(t, 1.3, 0.3))))
    elif t < wake:
        # Dropping off: each nod goes lower and its lids come back up less.
        u = t - 1.6
        nod = (0.5 - 0.5 * math.cos(2 * math.pi * u / 0.9)) if u < 1.8 else 0.0
        deep, asleep = ramp(u, 0.0, 1.8), ramp(u, 1.7, 0.4)
        breath = (0.5 - 0.5 * math.cos(2 * math.pi * (u - 1.9) / 1.3)) if u > 1.9 else 0.0
        over = ramp(u, 1.9, 1.25) ** 2
        p.update(eyes=lids(min(1.0, 0.25 + 0.5 * deep + 0.45 * nod * (1 - asleep) + asleep)),
                 head_nod=4 * deep + 15 * nod * (0.5 + 0.5 * deep) * (1 - asleep) + 14 * asleep + 2 * breath,
                 head_tilt=6 * asleep + 2 * math.sin(2 * math.pi * u / 2.4) * (1 - asleep),
                 sway=1.6 * math.sin(2 * math.pi * u / 2.6) * (1 - asleep) + 7.0 * over, bow=2 * deep + 3 * asleep, breath=1.4 * breath,
                 mouth=0.12 * asleep + 0.05 * breath, arm_l=arm(-2 * asleep, 5 * asleep), arm_r=arm(-2 * asleep, 5 * asleep),
                 ears=((5 * asleep, 3 * asleep), (5 * asleep, 3 * asleep)))
        if asleep > 0.5:
            _, (x, y, _) = lips(p, -1.5 * SMILE[0])
            size = 4.0 + 13.0 * ramp(u, 2.0, 1.1) * (1 + 0.04 * math.sin(2 * math.pi * 3 * u))
            burst = (t - wake + 0.15) / 0.2                 # it bursts on its sleeping face, just before it starts awake
            if burst <= 0:
                p["fx"] = [("bubble", x + BUBBLE_AT[0] * size, y + BUBBLE_AT[1] * size, dict(size=size))]
            else:
                p["fx"] = [("pop", x + BUBBLE_AT[0] * size, y + BUBBLE_AT[1] * size, dict(size=size, open_=burst, alpha=1 - burst * burst))]
    else:
        # Pop! Wide awake with a hop, a shake of the head, and a sheepish grin.
        u = t - wake
        hop = math.sin(math.pi * min(1.0, u / 0.38))
        # It shakes its head: four turns a second, dying away, its shoulders following a
        # little and late, its ears flung out and trailing behind the turn, eyes screwed shut.
        fade = ramp(u, 0.75, 0.1) * math.exp(-2.4 * max(0.0, u - 0.75)) * (1 - ramp(u, 1.4, 0.15))
        shake = math.sin(2 * math.pi * 4.0 * (u - 0.75)) * fade
        whip = math.cos(2 * math.pi * 4.0 * (u - 0.75)) * fade
        late = math.sin(2 * math.pi * 4.0 * (u - 0.81)) * fade
        grin = hold(u, 1.5, 2.65, 0.22)
        startled = u < 0.74
        fling = 1 - ramp(u, 0.22, 0.55)
        shut = max(blink(u, 1.38), hold(u, 0.76, 1.5, 0.1)) if not startled else 0.0
        p.update(y=42 * hop, squash=-0.05 * hop + 0.09 * kick(u, 0.38, 7.0) * (u >= 0.38), sway=7.0 * (1 - ramp(u, 0.0, 0.18)),
                 arm_l=arm(52 * fling), arm_r=arm(52 * fling), foot_l=(0, 0, 0, -16 * hop, 0), foot_r=(0, 0, 0, -16 * hop, 0),
                 pupil=0.66 if startled else 1.0, mouth=0.42 * (1 - ramp(u, 0.4, 0.3)) + 0.22 * grin, head_yaw=30 * shake, twist=4 * late, head_tilt=4 * grin,
                 ears=((5 * abs(whip), 8 * whip), (5 * abs(whip), -8 * whip)), head_nod=-5 * hop + 3 * grin,
                 eyes=HAPPY if grin > 0.5 else lids(0, 0.5) if grin > 0.15 else lids(shut))
    return p


def dangle(t):
    """Picked up: it hangs there, swinging a little, eyes wide and its mouth open, arms out,
    its feet hanging down and paddling. It is held a little above the floor of the picture,
    so that its toes, pointed down, stay inside it."""
    ph = 2 * math.pi * t / 0.8
    s = math.sin(ph)
    return dict(yaw=14.0, y=14.0, pivot=290.0, lean=4.0 * s, squash=-0.05, pupil=0.72, mouth=0.22, head_nod=7.0, head_tilt=-3 * s, look=(0, -2.4),
                arm_l=arm(40 + 9 * math.sin(ph + 0.6), 6), arm_r=arm(40 + 9 * math.sin(ph + 2.4), 6),
                foot_l=(0, -10 + 5 * math.sin(2 * ph), 0, -26 + 16 * math.sin(2 * ph), 4),
                foot_r=(0, -10 - 5 * math.sin(2 * ph), 0, -26 - 16 * math.sin(2 * ph), 4), tail=(3 * s, 0.0), free=1.0)


def falling(t):
    """Dropping through the air: arms flung up and fluttering, mouth wide open, its ears
    pressed back, feet kicking."""
    ph = 2 * math.pi * t / 0.32
    s, c = math.sin(ph), math.cos(ph)
    return dict(yaw=14.0, squash=-0.08, pupil=0.6, mouth=0.92, head_nod=-9.0, arm_l=arm(100 + 8 * s, -8 + 5 * c), arm_r=arm(100 - 8 * s, -8 - 5 * c),
                foot_l=(3, -4 + 5 * s, 6 * c, -24, 8), foot_r=(3, -4 - 5 * s, -6 * c, -24, 8), plump=-0.03, still=1.0,
                ears=((7 + 3 * s, 7.0 + 3 * c), (7 - 3 * s, 7.0 - 3 * c)), free=1.0)


# Fishing: turned to our right, both paws out in front of it, one behind the other, on the
# rod, which the app draws. The nearer paw is on the grip: a point of the room that it does
# not leave, whatever the rest of Panda does.
FISHING = 60.0                           # how far round to our right it stands to fish
FISH_PAWS = ((-12.0, 109.0, 72.0), (5.0, 102.0, 63.0))      # where its paws are, in its body's own measurements: the nearer one, and the farther
GRIPS = {}


def grip_at():
    """Where the grip is, in the room (before the pose is stood on the floor)."""
    if "at" not in GRIPS:
        m = Model(dict(yaw=FISHING))
        GRIPS["at"] = tuple(m.upper.at(point) for point in FISH_PAWS)
    return GRIPS["at"]


def on_rod(pose):
    """A fishing pose with its paws put on the rod, wherever the pose has taken its shoulders."""
    near, far_ = grip_at()
    first = {side: reach(side, FISH_PAWS[i], bent=30.0) for i, side in ((0, -1), (1, 1))}
    out = dict(pose)
    for key, side, at in (("arm_l", -1, near), ("arm_r", 1, far_)):
        target = in_body(pose, at)
        out[key] = reach(side, tuple(round(float(v), 1) for v in target), bent=30.0, start=first[side])
    out["level"] = 1.0                                      # every frame is lifted to the floor by the same: see `level`
    return out


def fish_hold(t):
    """Fishing, waiting for a bite: four seconds. It breathes, blinks, watches its float,
    and now and then its tail wags; its paws stay where they are on the rod."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    peek = hold(t, 2.3, 3.3, 0.3)                           # a look at us, and back to the float
    return on_rod(dict(yaw=FISHING, breath=1.6 * breath, crouch=1.2 * breath, head_yaw=-8.0 - 14 * peek, head_nod=3.0 - 2 * breath, head_tilt=3 * peek,
                       look=(2.6 - 4.4 * peek, -1.2 + 1.2 * peek), eyes=lids(blink(t, 0.9, 2.2, 3.4)), bow=2.0,
                       tail=(4 * math.sin(2 * math.pi * 2.5 * t) * hold(t, 0.2, 1.4, 0.2), 0.0),
                       ears=((0.0, 0.0), (-9 * bump(t, 1.6, 0.2) - 6 * bump(t, 1.84, 0.2), 0.0))))


def fish_reel(t):
    """Fishing, reeling in: 0.8 seconds with two tugs. It leans back, digs its heels in and
    heaves, its eyes screwed up with the effort."""
    tug = max(0.0, math.sin(2 * math.pi * t / 0.4)) ** 0.8
    return on_rod(dict(yaw=FISHING, bow=-7.0 - 5 * tug, crouch=5.0 + 3 * tug, squash=0.015 * tug, head_yaw=-8.0, head_nod=4.0 - 5 * tug,
                       look=(2.6, -1.0), eyes=lids(0.25 + 0.2 * tug, 0.35 + 0.25 * tug), mouth=0.2 + 0.2 * tug, twist=-3 * tug,
                       foot_l=(0, 0, 4.0, 5 * tug, 0), foot_r=(0, 0, 4.0, 5 * tug, 0), ears=((3 * tug, 5 * tug), (3 * tug, 5 * tug))))


def petted(t):
    """Being petted: a loop of 1.6 seconds, two strokes. It shuts its eyes in a smile and
    leans into the hand, its head pressed down a little by each stroke and tipping from
    one side to the other, its ears flattened, its paws paddling and its tail wagging.
    The app adds the hearts."""
    ph = 2 * math.pi * t / 0.8
    press = 0.5 - 0.5 * math.cos(ph)
    side = math.sin(2 * math.pi * t / 1.6)
    return dict(yaw=FACING, eyes=HAPPY, mouth=0.22 + 0.14 * press, head_nod=3 + 5 * press, head_tilt=7 * side, head_squash=0.035 * press,
                crouch=3 * press, plump=0.03 * press, rock=2.5 * side, twist=3 * side,
                ears=((7 + 6 * press, 4 * press), (7 + 6 * press, 4 * press)),
                arm_l=arm(8 + 8 * max(0.0, side), 12 + 7 * math.sin(2 * ph), 0, 10), arm_r=arm(8 + 8 * max(0.0, -side), 12 - 7 * math.sin(2 * ph), 0, 10),
                tail=(5 * math.sin(2 * math.pi * t / 0.4), 1.0), still=0.6)


def cupped(side):
    """How it holds an arm to have its paw up under its chin, to one side: both paws held
    up for a treat, like two fists, which leaves its mouth to be seen."""
    mouth = in_body({}, lips({})[0])
    return reach(side, (round(mouth[0] + side * 20.0, 1), round(mouth[1] - 40.0, 1), round(mouth[2] - 10.0, 1)))


def treat(t):
    """Eating a treat, which the app draws at its mouth: 2.5 seconds, which is as long as
    the app takes over it. The treat drops in over the first 0.45 seconds, and Panda looks
    up at it, its mouth opening and its paws coming up for it; it bites at 0.8, 1.2 and 1.6
    seconds, its mouth snapping shut each time and chewing in between; then it swallows,
    and is very pleased, which is when the app's hearts come out. It ends as it began."""
    bites = (0.8, 1.2, 1.6)
    coming = ramp(t, 0.02, 0.2) * (1 - ramp(t, 0.36, 0.2))    # it looks up at the treat as it comes down
    paws = ramp(t, 0.15, 0.4) * (1 - ramp(t, 1.72, 0.4))
    gape = max(max(ramp(t, at - 0.26, 0.16) * (1 - ramp(t, at - 0.03, 0.05)) for at in bites), 0.9 * ramp(t, 0.22, 0.2) * (1 - ramp(t, 0.77, 0.05)))
    snap = sum(kick(t, at, 16.0) for at in bites if t >= at)
    chew = t - bites[-1]
    munch = max(0.0, math.sin(2 * math.pi * 5.0 * (chew - 0.04))) * (0.04 < chew < 0.44) if chew > 0 else 0.0
    gulp = bump(chew, 0.44, 0.24) if chew > 0 else 0.0
    glad = hold(t, 1.82, 2.4, 0.12)
    p = dict(yaw=FACING, mouth=0.66 * gape + 0.16 * munch + 0.2 * glad, head_squash=0.04 * snap + 0.025 * munch,
             head_nod=-8 * coming + 4 * snap + 3 * munch + 7 * gulp - 3 * glad, head_tilt=4 * glad * math.sin(2 * math.pi * 2.5 * (t - 1.8)),
             look=(0.0, 2.6 * coming - 1.6 * paws * (1 - glad)), crouch=2 * snap + 2.5 * glad * abs(math.sin(2 * math.pi * 2.5 * (t - 1.8))),
             plump=0.05 * bump(chew, 0.5, 0.3) if chew > 0 else 0.0, breath=1.4 * bump(chew, 0.46, 0.34) if chew > 0 else 0.0,
             arm_l=mix(REST, cupped(-1), paws), arm_r=mix(REST, cupped(1), paws),
             tail=(4 * glad * math.sin(2 * math.pi * 5 * t), 0.0))
    p["eyes"] = HAPPY if glad > 0.5 or 0.0 < chew < 0.44 else lids(blink(t, 2.42))
    return p


# ---------------------------------------------------------------- the pack

CLIPS = {
    # key: (menu name or None, the clip, how long it is in seconds, frames a second, how large it is saved)
    "idle": (None, idle, 10.0, 12, 1.0),
    "walk": (None, walk, 0.64, 25, 1.0),
    "sit": (None, sit, 9.0, 12, 1.0),
    "sleep": (None, sleep, 4.0, 10, 1.0),
    "dance": ("Panda Bop", bop, 1.0, 20, 1.0),
    "dance_belly_drum": ("Belly Drum", belly_drum, 4.0, 20, 0.75),
    "dance_tick_tock": ("Tick Tock", tick_tock, 4.0, 20, 0.75),
    "dance_bamboo_snack": ("Bamboo Snack", bamboo_snack, 4.0, 20, 0.75),
    "action_nod_off": ("Nod Off", nod_off, 7.5, 20, 0.75),
    "drag": (None, dangle, 0.8, 20, 1.0),
    "fall": (None, falling, 0.32, 25, 1.0),
    "react_pet": (None, petted, 1.6, 20, 1.0),
    "react_eat": (None, treat, 2.5, 20, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 1.0),
    "fish_reel": (None, fish_reel, 0.8, 15, 1.0),
}
ONCE = ("action_nod_off",)               # played once through, and ending as the idle clip begins
SHOWCASE = [
    # The picture in the README (docs/panda.png): name, clip, the moment shown (s), the colour of the ring it stands on.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.08, None),
    ("Belly Drum", "dance_belly_drum", 1.3, (255, 214, 96)),
    ("Tick Tock", "dance_tick_tock", 2.2, (140, 200, 255)),
    ("Bamboo Snack", "dance_bamboo_snack", 1.75, (150, 220, 120)),
    ("Nod Off", "action_nod_off", 4.5, None),
    ("Fishing", "fish_hold", 0.0, None),
    ("Napping", "sleep", 1.0, None),
]
HEIGHT = 150                             # how tall it stands on screen at 100%, in pixels
QUALITY = 94                             # of the saved sheets' colours; how see-through each pixel is, is kept exact
VIEW = (X0, -Y1, X1 - X0, Y1 - Y0)       # the sheet as build_pack wants it: left, top, width and height, measured downwards
FACE = 0.14                              # how far its eyes and its mouth reach from the middle of its face, in heights: the rod is kept clear of that
# The four views of reference.webp: the box each is in, which way Panda faces in it, where the
# point between its feet is in the box, and how many of the picture's pixels there are to a unit.
VIEWS = (((20, 130, 385, 630), 26.0, 185.0, 474.0, 1.550), ((380, 130, 740, 630), 0.0, 180.0, 463.0, 1.510),
         ((735, 130, 1085, 630), 182.0, 175.0, 463.0, 1.510), ((1075, 130, 1376, 630), 224.0, 148.0, 472.0, 1.502))

WAITING, DRAWN = [], {}


def ready(poses, fps, loops):
    """What is done to the poses of a clip before they are drawn: the springs, the floor,
    and the rounding. (build_pack calls it with every pose of a clip at once, which the
    springs need.)"""
    free = any(p.get("free") for p in poses)                # a clip in which it is held up or falling is not stood on the floor
    lift = level() if any(p.get("level") for p in poses) else None
    poses = springs([{k: v for k, v in p.items() if k not in ("free", "level")} for p in poses], fps, loops)
    if not loops:
        # An action ends standing exactly as the idle clip begins, so that nothing jumps
        # when the app goes back to that.
        poses[-1] = springs([idle(0.0)] * 3, fps, False)[0]
    if not free:
        poses = [stood(pose, lift) for pose in poses]
    poses = [neat(pose) for pose in poses]
    WAITING.extend(poses)
    return poses


def name_of(pose):
    return repr(sorted(pose.items()))


def draw(job):
    pose, density = job
    return to_bytes(render(dict(pose), density))


def draw_all(jobs):
    """Draws every frame, on all the processor's cores where the system can fork."""
    shapes()                                                # made here once, not again by each of the workers
    if len(jobs) < 2:
        return [draw(job) for job in jobs]
    try:
        ctx = multiprocessing.get_context("fork")
    except ValueError:                                      # Windows: one at a time
        return [draw(job) for job in jobs]
    with ctx.Pool() as pool:
        return pool.map(draw, jobs, chunksize=1)


def drawn(pose, density):
    """A pose as a picture, for build_pack, which asks for the frames of a clip one after
    another: the first time it asks, every frame of the clip is drawn, all at once."""
    name = (name_of(pose), density)
    if name not in DRAWN:
        DRAWN.clear()
        jobs = {}
        for q in WAITING + [pose]:
            jobs.setdefault((name_of(q), density), (q, density))
        WAITING.clear()
        for key, image in zip(jobs, draw_all(list(jobs.values()))):
            DRAWN[key] = image
    return DRAWN[name]


def standing():
    """Stood as the idle clip begins."""
    return neat(stood(springs([idle(0.0)] * 3, 12, False)[0]))


LEVEL = []


def level():
    """How far the fishing clips are lifted to stand on the floor: every frame of both by
    the same, which is the most that any of them needs, so that the paw stays at one point
    of the picture and the app can hang the rod from it."""
    if not LEVEL:
        lifts = []
        for key in ("fish_hold", "fish_reel"):
            _, clip, seconds, fps, _ = CLIPS[key]
            lifts += [stand({k: v for k, v in clip(i / fps).items() if k != "level"})["y"] for i in range(int(round(seconds * fps)))]
        LEVEL.append(max(lifts))
    return LEVEL[0]


def grips():
    """Where the paw is on the rod in each fishing clip, for build_pack: in units across
    and down from the point between its feet."""
    x, y, _ = seen(np.asarray(grip_at()[0]) + np.array([0.0, level(), 0.0]))
    return {key: {"grip": (x, -y)} for key in ("fish_hold", "fish_reel")}


def finish(manifest):
    """Adds to character.json what build_pack does not know: where its mouth is, for a
    treat, and where its face is in each fishing clip, for the rod. Both are measured in
    heights, a height being how tall the idle clip is."""
    idle_ = manifest["clips"].get("idle")
    if not idle_:
        return
    with Image.open(PACK / idle_["file"]) as im:
        tall = (im.height / idle_["rows"] - 4) / DENSITY
    if abs(tall - IDLE_TALL) > 0.01 * IDLE_TALL:
        print(f"  the idle clip is {tall:.1f} units tall: set IDLE_TALL to that and build the walk again, or its feet will slip")
    x, y, _ = lips(standing(), 0.0, 0.0)[1]
    manifest["mouth"] = [round(x / tall, 3), round(y / tall, 3)]
    faces = {}
    for key in ("fish_hold", "fish_reel"):
        # The middle of its face in every frame of the clip, and a round that takes all of them in.
        _, clip, seconds, fps, _ = CLIPS[key]
        at = np.array([seen(Model(stood({k: v for k, v in clip(i / fps).items() if k != "level"}, level())).head.at((0.0, 2.0, HEAD_FRONT)))[:2]
                       for i in range(int(round(seconds * fps)))])
        middle = (at.min(axis=0) + at.max(axis=0)) / 2
        wide = float(np.linalg.norm(at - middle, axis=1).max())
        faces[key] = [round(float(middle[0]) / tall, 3), round(float(middle[1]) / tall, 3), round(FACE + wide / tall, 3)]
    manifest["faces"] = faces
    order = ["name", "height", "facing", "mouth", "faces", "hats", "hatWidth", "hatUnder", "skin", "mainColour", "removeBackground", "clips"]
    manifest = {key: manifest[key] for key in order if key in manifest}
    (PACK / "character.json").write_text(json.dumps(manifest, indent=2) + "\n")


def moments(path, key, times):
    """Moments of a clip side by side, with its springs and stood on the floor, as the pack has them."""
    _, clip, seconds, fps, _ = CLIPS[key]
    poses = ready([clip(i / fps) for i in range(max(1, int(round(seconds * fps))))], fps, key not in ONCE)
    WAITING.clear()
    shots = draw_all([(poses[min(len(poses) - 1, int(round(float(t) * fps)))], DENSITY) for t in times])
    box = (int(-190 - X0), int(Y1 - 420), int(190 - X0), int(Y1 + 30))
    page = Image.new("RGBA", (len(shots) * (box[2] - box[0]), box[3] - box[1]), (120, 160, 130, 255))
    for k, shot in enumerate(shots):
        page.alpha_composite(Image.fromarray(shot, "RGBA").crop(box), (k * (box[2] - box[0]), 0))
    ImageDraw.Draw(page).line((0, Y1 - 420 - 0 + 0, 0, 0), fill=(0, 0, 0, 0))
    ImageDraw.Draw(page).line((0, 420, page.width, 420), fill=(255, 255, 255, 90))
    page.convert("RGB").save(path)
    print(path)


def turn_sheet(path):
    """The model standing, seen from eight sides: for looking at when its shape is changed."""
    shots = draw_all([(stand(dict(yaw=45.0 * k)), DENSITY) for k in range(8)])
    box = (int(-170 - X0), int(Y1 - 300), int(170 - X0), int(Y1 + 20))
    page = Image.new("RGBA", (4 * (box[2] - box[0]), 2 * (box[3] - box[1])), (150, 152, 156, 255))
    for k, shot in enumerate(shots):
        page.alpha_composite(Image.fromarray(shot, "RGBA").crop(box), ((k % 4) * (box[2] - box[0]), (k // 4) * (box[3] - box[1])))
    page.convert("RGB").save(path)
    print(path)


def compare(path):
    """The four views of the picture it follows, and under each the model drawn from the
    same side, as large."""
    picture = Image.open(HERE / "reference.webp").convert("RGB")
    wide = sum(box[2] - box[0] for box, *_ in VIEWS)
    high = max(box[3] - box[1] for box, *_ in VIEWS)
    page = Image.new("RGB", (wide, 2 * high), tuple(picture.getpixel((4, 4))))
    x = 0
    for box, yaw, ax, ay, per in VIEWS:
        page.paste(picture.crop(box), (x, 0))
        shot = to_image(render(stand(dict(yaw=yaw)), per)).convert("RGBA")
        page.paste(shot, (int(round(x + ax + X0 * per)), int(round(high + ay - Y1 * per))), shot)
        x += box[2] - box[0]
    page.save(path)
    print(path)


def main():
    args = sys.argv[1:]
    options = ("--sheet", "--turn", "--compare", "--showcase", "--look")
    if "--look" in args:
        rest = args[args.index("--look") + 1:]
        if not rest or rest[0] not in CLIPS:
            sys.exit(f"--look wants a clip and some moments in seconds: --look walk 0 0.16 0.32; the clips are: {', '.join(CLIPS)}")
        return moments(HERE / "look.png", rest[0], rest[1:] or [0.0])
    only = [a for a in args if not a.startswith("--")]
    for name in only:
        if name not in CLIPS:
            sys.exit(f"no clip called {name}; there are: {', '.join(CLIPS)}")
    for option in args:
        if option.startswith("--") and option not in options:
            sys.exit(f"no option called {option}; there are {', '.join(options)}")
    if "--turn" in args:
        return turn_sheet(HERE / "turn.png")
    if "--compare" in args:
        return compare(HERE / "compare.png")
    import chibi_art
    if "--showcase" in args:
        return chibi_art.showcase(PACK.parent.parent / "docs" / "panda.png", SHOWCASE, CLIPS, lambda pose, density: to_bytes(render(dict(pose), density)),
                                  VIEW, standing(), prepare=lambda poses, fps, loops: ready(poses, fps, loops), tall=300)
    manifest = chibi_art.build_pack(PACK, "Panda", CLIPS, drawn, VIEW, DENSITY, standing(), HEIGHT, prepare=ready, only=only,
                                    sheet=HERE / "sheet.png" if "--sheet" in args else None, quality=QUALITY, facing="right",
                                    points=grips(), once=ONCE)
    finish(manifest)


if __name__ == "__main__":
    main()


