"""Makes a buddy for Buddy Studio Desktop out of one picture, and turns its animations into the
sprite sheets and character.json the app reads.

Used by the scripts that make Sherlock and Dracula (characters/<id>/_source/make_frames.py).
Pebble, Lark, Rowan, Biscuit, Mochi, Twiga, Kibo and Hana are made the same way with another
kit, tools/puppet_art.py, written at the same time; the two do the same job in different ways.
It is not part of the app and is not exported; it needs Python 3, numpy and Pillow:

    pip install numpy pillow

What it does with a picture
---------------------------
The picture is one drawing of the character on plain paper. This kit turns it into a paper
puppet and moves the puppet:

1. lift() takes the figure off the paper (and off the shadow drawn under its feet), with a
   soft edge that carries none of the paper's colour.
2. A Cut splits the figure into parts (a head, an arm, a cape) along the lines of the drawing:
   you give a few points along a line and trace() follows the drawn line between them. A part
   in front owns the line it is drawn with. Cut.sprite() makes a Sprite of each part: where
   the part went behind another, the hidden bit is painted in from the colours and the grain
   of what can be seen, and given the outline it would have had.
3. A frame is a list of Layers, back to front: a sprite, where it is put (matrix(): moved,
   turned about a joint, scaled) and how it is bent (a Warp: parts of it follow joints of
   their own, softly, so a sleeve bends and a cape sways without a seam; a Lid, which closes
   an eye by moving its drawn lashes). Stage.render() draws the layers three times larger
   than the frame is saved and averages down, working out for every pixel where in the
   picture it comes from, so the smallest movement is smooth and nothing snaps from one
   pixel to the next.

Things that are not in the picture (a bat, a puff of smoke, an open mouth) are painted by a
Painter in the picture's own style: its line colour, its soft shading and its grain.

Everything is measured in the picture's own pixels ("picture units"): x to the right, y down.

How an animation is made
------------------------
A clip is a function of time that returns a pose (a dict); the character's script turns a
pose into layers. build_pack() samples every clip thirty times a second, lets cloth and hair
follow through on springs, draws the frames on every processor, rounds their colours a little
(rounded(): it cannot be seen, and halves the files), keeps a frame only when it differs from
the one before, crops the clip, and saves it as a sprite sheet with its timings and the point
between the feet in character.json. It also measures how steadily each clip
moves (steadiness()) and says so, and times every change of frame so that the app, which
draws 30 or 60 times a second, shows each frame for the same time, the first one after the
clip starts again included (timings()). Before it
writes a clip it deletes that clip's old sheet, and when it builds a whole pack it first
deletes every sheet in the folder, so no picture of an older look is ever left behind.
"""
import heapq
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 30                                 # every clip is drawn at this many frames a second
SS = 3                                   # frames are drawn this many times larger than saved
SHEET_COLUMNS = 10                       # frames across a sprite sheet
ROUND = 4                                # saved colours are rounded to the nearest this many of 255
MAX_SIDE = 16383                         # the longest side a WebP picture may have
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


# ---------------------------------------------------------------- numbers
def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def lerp(a, b, u):
    return a + (b - a) * u


def ramp(t, a, b):
    """0 before a, 1 after b, a straight line between."""
    return clamp((t - a) / (b - a)) if b > a else float(t >= b)


def smooth(t, a, b):
    """Like ramp, but easing in and out (its speed is zero at both ends)."""
    u = ramp(t, a, b)
    return u * u * (3 - 2 * u)


def smoother(t, a, b):
    """Like smooth, but gentler still: speed and acceleration are zero at both ends."""
    u = ramp(t, a, b)
    return u * u * u * (u * (u * 6 - 15) + 10)


def bump(t, a, up, hold, down):
    """Rises from a over `up` seconds, holds, and falls again: 0..1..0."""
    return smoother(t, a, a + up) * (1 - smoother(t, a + up + hold, a + up + hold + down))


def rnd(i, k=0):
    """A number from 0 to 1 that is always the same for the same i and k."""
    return (math.sin(i * 127.1 + k * 311.7 + 1.3) * 43758.5453) % 1.0


def wave(t, period, phase=0.0):
    return math.sin(2 * math.pi * (t / period + phase))


def spline(points, closed=False, n=10):
    """A smooth curve through the points (a centripetal Catmull-Rom spline, which never loops
    or overshoots), as a list of points with `n` steps between each pair."""
    pts = [np.array(p, float) for p in points]
    if len(pts) < 3:
        return [tuple(p) for p in pts]
    if closed:
        ctrl = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        ctrl = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(ctrl) - 2):
        p0, p1, p2, p3 = ctrl[i - 1], ctrl[i], ctrl[i + 1], ctrl[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** 0.5
        for t in np.linspace(t1, t2, n, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            c = (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2
            out.append((float(c[0]), float(c[1])))
    if not closed:
        out.append((float(pts[-1][0]), float(pts[-1][1])))
    return out


def stroke_mask(shape, points, width, ss=4):
    """A line through the points, `width` pixels wide with round ends, as a float mask (0..1)
    of the given (height, width)."""
    h, w = shape
    img = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(img)
    pts = [(x * ss, y * ss) for x, y in points]
    d.line(pts, fill=255, width=max(1, round(width * ss)), joint="curve")
    r = width * ss / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return np.asarray(img.reduce(ss), np.float32) / 255.0


# ---------------------------------------------------------------- arrays
def gauss(a, sigma):
    """A float array (2D, or 3D with the channels last) blurred by `sigma` pixels."""
    if sigma <= 0:
        return a.astype(np.float32, copy=True)
    r = max(1, int(sigma * 3 + 0.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
    k /= k.sum()
    out = a.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[axis] = (r, r)
        p = np.pad(out, pad, mode="edge")
        acc = np.zeros_like(out)
        for i, w in enumerate(k):
            sl = [slice(None)] * out.ndim
            sl[axis] = slice(i, i + out.shape[axis])
            acc += w * p[tuple(sl)]
        out = acc
    return out


def grow(mask, r):
    """A boolean mask made `r` pixels larger all round (smaller, if r is negative)."""
    r = int(r)
    if r == 0:
        return mask.copy()
    if r < 0:
        return ~grow(~mask, -r)
    out = mask.copy()
    for axis in (0, 1):
        src = out.copy()
        for k in range(1, r + 1):
            a = [slice(None), slice(None)]
            b = [slice(None), slice(None)]
            a[axis], b[axis] = slice(k, None), slice(None, -k)
            out[tuple(a)] |= src[tuple(b)]
            out[tuple(b)] |= src[tuple(a)]
    return out


def label(mask):
    """Numbers the separate pieces of a boolean mask (pixels that touch, corners included, are
    one piece). Returns an int array (0 where the mask is not) and how many pieces there are."""
    h, w = mask.shape
    edges = np.diff(np.pad(mask.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    runs = []                                    # (row, start, end, id)
    parent = [0]

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    before = []
    for y in range(h):
        row = edges[y]
        starts = np.flatnonzero(row == 1)
        ends = np.flatnonzero(row == -1)
        now = []
        j = 0
        for s_, e_ in zip(starts.tolist(), ends.tolist()):
            mine = len(parent)
            parent.append(mine)
            while j < len(before) and before[j][1] < s_:      # runs above that end before this one starts
                j += 1
            k = j
            while k < len(before) and before[k][0] <= e_:     # runs above that touch this one
                a, b = find(before[k][2]), find(mine)
                if a != b:
                    parent[max(a, b)] = min(a, b)
                k += 1
            now.append((s_, e_, mine))
            runs.append((y, s_, e_, mine))
        before = now
    out = np.zeros((h, w), np.int32)
    names = {}
    for y, s_, e_, mine in runs:
        root = find(mine)
        if root not in names:
            names[root] = len(names) + 1
        out[y, s_:e_] = names[root]
    return out, len(names)


def flood(mask, seeds):
    """The part of a boolean mask that is joined to any of the seed points (x, y)."""
    h, w = mask.shape
    lab, _ = label(mask)
    ids = set()
    for x, y in seeds:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < w and 0 <= y < h and lab[y, x] > 0:
            ids.add(int(lab[y, x]))
    return np.isin(lab, list(ids)) if ids else np.zeros_like(mask)


def spread(values, known, rounds):
    """Carries the values of the known pixels out into their unknown neighbours, `rounds`
    pixels far: each unknown pixel takes the average of the known ones round it."""
    v = np.where(known[..., None], values, 0).astype(np.float32)
    k = known.astype(np.float32)
    for _ in range(rounds):
        sv = np.zeros_like(v)
        sk = np.zeros_like(k)
        pv = np.pad(v, ((1, 1), (1, 1), (0, 0)))
        pk = np.pad(k, 1)
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                sv += pv[dy:dy + v.shape[0], dx:dx + v.shape[1]]
                sk += pk[dy:dy + k.shape[0], dx:dx + k.shape[1]]
        new = (k == 0) & (sk > 0)
        v[new] = sv[new] / sk[new][:, None]
        k[new] = 1.0
    return v, k > 0


def fill_in(values, known, wanted):
    """Paints in the pixels of `wanted` that are not `known`, smoothly, from the known pixels
    round them: near ones count most, far ones still reach. (Colours are averaged at half the
    size, a quarter, an eighth..., and each unknown pixel takes the finest level that has an
    answer for it.)"""
    levels = [(np.where(known[..., None], values, 0).astype(np.float32), known.astype(np.float32))]
    while min(levels[-1][0].shape[:2]) > 1:
        v, k = levels[-1]
        hh, ww = (v.shape[0] + 1) // 2 * 2, (v.shape[1] + 1) // 2 * 2
        v = np.pad(v, ((0, hh - v.shape[0]), (0, ww - v.shape[1]), (0, 0)))
        k = np.pad(k, ((0, hh - k.shape[0]), (0, ww - k.shape[1])))
        sv = v[0::2, 0::2] + v[1::2, 0::2] + v[0::2, 1::2] + v[1::2, 1::2]
        sk = k[0::2, 0::2] + k[1::2, 0::2] + k[0::2, 1::2] + k[1::2, 1::2]
        levels.append((sv, sk))
    # Back up again: a level's unknown pixels are taken, smoothly, from the level above.
    v, k = levels[-1]
    filled = v / np.maximum(k, 1e-6)[..., None]
    for v, k in reversed(levels[:-1]):
        up = _upsample(filled, v.shape[:2])
        have = k > 0
        own = v / np.maximum(k, 1e-6)[..., None]
        filled = np.where(have[..., None], own, up)
    out = values.astype(np.float32).copy()
    todo = wanted & ~known
    out[todo] = filled[todo]
    return out


def _upsample(a, shape):
    """`a` at twice the size (bilinear), cut to `shape`."""
    h, w = a.shape[:2]
    ys = (np.arange(shape[0]) + 0.5) / 2 - 0.5
    xs = (np.arange(shape[1]) + 0.5) / 2 - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None, None].astype(np.float32)
    fx = np.clip(xs - x0, 0, 1)[None, :, None].astype(np.float32)
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


# ---------------------------------------------------------------- the picture
class Figure:
    """The figure of a picture, lifted off its paper: `rgb` (0..255, the colours with the paper
    taken out of the edge) and `alpha` (0..1) as float arrays the size of the picture."""

    def __init__(self, rgb, alpha):
        self.rgb, self.alpha = rgb.astype(np.float32), alpha.astype(np.float32)
        self.h, self.w = alpha.shape
        self.lum = self.rgb @ LUMA

    def image(self):
        a = np.dstack([self.rgb, self.alpha[..., None] * 255]).clip(0, 255).astype(np.uint8)
        return Image.fromarray(a, "RGBA")

    def redder(self, by=40.0):
        """The pixels that are a strong red (red above green and blue by more than `by`)."""
        return self.rgb[..., 0] - np.maximum(self.rgb[..., 1], self.rgb[..., 2]) > by


def lift(path, inside, shadow_top=None, holes=()):
    """Takes the figure of the picture at `path` off its paper.

    inside:     a point (x, y) that is certainly on the figure
    shadow_top: the y below which a soft grey shadow is drawn on the paper (it goes too)
    holes:      points on paper that the figure encloses (a gap between an arm and the body)
    """
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    h, w, _ = rgb.shape
    darkest = rgb.min(2)
    grey = rgb.max(2) - darkest
    paper = (darkest > 232) & (grey < 16)
    if shadow_top is not None:
        below = np.broadcast_to(np.arange(h)[:, None] > shadow_top, (h, w))
        paper |= below & (darkest > 120) & (grey < 34)
    # Paper counts as background only where it is joined to the edge of the picture, or to a
    # hole that was pointed out: white gloves and shirt cuffs stay.
    ring = np.pad(paper, 1, constant_values=True)
    outside = flood(ring, [(0, 0)] + [(x + 1, y + 1) for x, y in holes])[1:-1, 1:-1]
    outside = grow(grow(outside, -1), 1) | (outside & ~grow(~outside, 2))
    figure = flood(~outside, [inside])                 # specks left out on the paper go
    outside = ~figure
    # Sure figure, sure paper, and a band between them where the edge is worked out: there a
    # pixel is a blend of the nearest sure figure colour F and the nearest sure paper colour B.
    sure_f = grow(figure, -3)
    sure_b = grow(outside, -2)
    band = ~(sure_f | sure_b)
    F, _ = spread(rgb, sure_f, 8)
    B, _ = spread(rgb, sure_b, 8)
    num = ((rgb - B) * (F - B)).sum(2)
    den = ((F - B) ** 2).sum(2)
    alpha = np.where(den > 900, np.clip(num / np.maximum(den, 1e-3), 0, 1), figure.astype(np.float32))
    alpha = np.where(sure_f, 1.0, np.where(sure_b, 0.0, alpha))
    colour = np.where(band[..., None], F, rgb)
    return Figure(colour, alpha)


# ---------------------------------------------------------------- cutting along the drawn lines
def free(x, y):
    """A point of an outline that is reached by a straight cut, not by following a drawn line."""
    return ("free", float(x), float(y))


def trace(lum, a, b, margin=26):
    """The path from point a to point b that keeps to the darkest pixels between them: it runs
    along a drawn line. `lum` is the picture's brightness. Returns a list of (x, y)."""
    h, w = lum.shape
    ax, ay, bx, by = int(round(a[0])), int(round(a[1])), int(round(b[0])), int(round(b[1]))
    x0, x1 = max(0, min(ax, bx) - margin), min(w, max(ax, bx) + margin + 1)
    y0, y1 = max(0, min(ay, by) - margin), min(h, max(ay, by) + margin + 1)
    cost = (lum[y0:y1, x0:x1] / 255.0) ** 1.5 * 40.0 + 1.0
    hh, ww = cost.shape
    start, goal = (ay - y0, ax - x0), (by - y0, bx - x0)
    best = np.full((hh, ww), np.inf)
    back = {}
    best[start] = 0.0
    heap = [(0.0, start)]
    steps = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
    while heap:
        d, (y, x) = heapq.heappop(heap)
        if (y, x) == goal:
            break
        if d > best[y, x]:
            continue
        for dy, dx, k in steps:
            ny, nx = y + dy, x + dx
            if 0 <= ny < hh and 0 <= nx < ww:
                nd = d + k * (cost[ny, nx] + cost[y, x]) * 0.5
                if nd < best[ny, nx]:
                    best[ny, nx] = nd
                    back[(ny, nx)] = (y, x)
                    heapq.heappush(heap, (nd, (ny, nx)))
    path, at = [], goal
    while at != start:
        path.append((at[1] + x0 + 0.5, at[0] + y0 + 0.5))
        at = back[at]
    path.append((ax + 0.5, ay + 0.5))
    return path[::-1]


class Cut:
    """Splits a Figure into parts along its drawn lines.

    part() is called for each part, the one in front first. A part is given as the outline of
    the WHOLE part, the bits that are hidden behind other parts included: a list of points
    going round it. Between two plain points the outline follows the drawn line; a free(x, y)
    point is reached by a straight cut (through the paper, or through cloth of one colour).
    Each pixel of the figure goes to the first part whose outline holds it.
    """

    def __init__(self, figure, line_below=38.0, line_reach=5):
        self.figure = figure
        self.line_below = line_below          # darker than this is a drawn line
        self.line_reach = line_reach          # how far a part reaches for the rest of its line
        self.names = []
        self.shape = {}                       # name -> the whole outline, filled (bool)
        self.seen = {}                        # name -> the pixels it is given (bool)
        self.traced = {}                      # name -> pixels along the lines its outline follows
        self.paths = {}                       # name -> the outline as a list of points
        self.soft = {}                        # name -> (softness of its cut edges, [(a, b, softness)])
        self.groups = []                      # sets of parts that never move against each other
        self.halo = {}                        # name -> how far round it the parts behind are painted afresh
        self._taken = np.zeros((figure.h, figure.w), bool)
        dark = (figure.lum < 30) & (figure.alpha > 0.99)
        self.ink_colour = np.median(figure.rgb[dark], axis=0) if dark.any() else np.array([40.0, 16.0, 18.0])

    def snap(self, point, reach=5):
        """The darkest pixel within `reach` of a point: a point given a little off a drawn line
        is put onto it."""
        fig = self.figure
        if not hasattr(self, "_soft"):
            self._soft = gauss(fig.lum, 1.0)
        x, y = int(round(point[0])), int(round(point[1]))
        x0, x1 = max(0, x - reach), min(fig.w, x + reach + 1)
        y0, y1 = max(0, y - reach), min(fig.h, y + reach + 1)
        win = self._soft[y0:y1, x0:x1]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        win = win + 2.0 * np.hypot(xx - x, yy - y)        # nearer is better, all else equal
        k = int(np.argmin(win))
        return float(xx.flat[k]), float(yy.flat[k])

    def outline(self, points):
        """The points of an outline with the drawn lines followed between them. Returns the
        whole path and the pixels of the stretches that follow a line."""
        fig = self.figure
        pts = [(p[1], p[2], True) if isinstance(p[0], str) else self.snap(p) + (False,) for p in points]
        path, on_line = [], np.zeros((fig.h, fig.w), bool)
        for i, (x, y, is_free) in enumerate(pts):
            px, py, _ = pts[i - 1]
            inside = all(0 <= v[0] < fig.w and 0 <= v[1] < fig.h for v in ((px, py), (x, y)))
            if is_free or not inside:
                path.append((x, y))
                continue
            run = trace(fig.lum, (px, py), (x, y))
            path.extend(run[1:])
            for qx, qy in run:
                on_line[int(qy), int(qx)] = True
        return path, on_line

    def area(self, points):
        """The pixels inside an outline of straight cuts, as a mask (for `avoid` and `also`)."""
        img = Image.new("L", (self.figure.w, self.figure.h), 0)
        ImageDraw.Draw(img).polygon([(float(x), float(y)) for x, y in points], fill=255)
        return np.asarray(img) > 127

    def blob(self, seeds, light_above=105.0, reach=8, line_below=70.0, avoid=None):
        """The light thing (a white glove, a cuff, a hand) that holds the seed points, with the
        drawn line round it: found by its brightness, for shapes too fiddly to trace. `avoid`
        is a mask of pixels it must not take (cloth of a dark colour that lies right behind it)."""
        fig = self.figure
        on = fig.alpha > 0
        light = flood((fig.lum > light_above) & (fig.alpha > 0.5), seeds)
        near = grow(light, reach) & on
        line = near & (fig.lum < line_below)
        if avoid is not None:
            line &= ~avoid
        edge = near & grow(~on, 3)                    # the soft outer edge of a line drawn on the paper
        got = light | line | edge
        return grow(grow(got, 2), -2) & on & (~avoid if avoid is not None else True)

    def together(self, *names):
        """Says that these parts never move against each other (a hat and its rear flap, a
        glass and the hand that holds it). Where one of them lies on another, the edge of the
        one behind is then left exactly as it is drawn."""
        self.groups.append(set(names))

    def sweep(self, near=6):
        """Gives whatever no outline holds to the part nearest to it (the one furthest back, if
        two are as near). For a cut in which every part has an outline of its own (no rest()).
        An outline that follows a line at the figure's edge runs down the middle of that line,
        so the outer half of the line is always left over, and comes to its part here. More
        than a few pixels further than `near` from any part mean an outline is off, and it
        says so."""
        owned = np.zeros((self.figure.h, self.figure.w), bool)
        for name in self.names:
            owned |= self.seen[name]
        loose = (self.figure.alpha > 0) & ~owned
        far = 0
        for step in range(64):
            if not loose.any():
                break
            ys, xs = np.nonzero(loose)
            box = (slice(max(0, ys.min() - 2), ys.max() + 3), slice(max(0, xs.min() - 2), xs.max() + 3))
            left = loose[box]
            taken = np.zeros_like(left)
            for name in reversed(self.names):
                take = left & grow(self.seen[name][box], 1) & ~taken
                if take.any():
                    self.seen[name][box] |= take
                    taken |= take
            if not taken.any():
                break
            if step >= near:
                far += int((taken & (self.figure.alpha[box] > 0.5)).sum())
            loose[box] &= ~taken
        if far > 40:
            print(f"note: {far} pixels of the picture are more than {near} pixels from any part's outline")

    def tidy(self, core=2, smallest=500, keep=None):
        """Gives stray bits to their neighbours: any bit of a part that is cut off from the rest
        of it and is small (under `smallest` pixels, or nowhere more than a few pixels thick)
        goes to the part it touches most. `keep` is a mask of pixels that stay where they are
        (the end of a handle that a fist cuts off from the rest of it)."""
        for name in self.names:
            m = self.seen[name]
            if not m.any():
                continue
            lab, n = label(m)
            if n <= 1:
                continue
            sizes = np.bincount(lab.ravel(), minlength=n + 1)
            has_core = np.zeros(n + 1, bool)
            has_core[np.unique(lab[grow(m, -core)])] = True
            if keep is not None:
                has_core[np.unique(lab[keep & m])] = True
                sizes[np.unique(lab[keep & m])] = smallest
            stray_ids = [k for k in range(1, n + 1) if sizes[k] < smallest or not has_core[k]]
            if not stray_ids:
                continue
            stray = np.isin(lab, stray_ids)
            self.seen[name] = m & ~stray
            ys, xs = np.nonzero(stray)
            y0, y1, x0, x1 = max(0, ys.min() - 12), ys.max() + 13, max(0, xs.min() - 12), xs.max() + 13
            box = (slice(y0, y1), slice(x0, x1))
            todo = stray[box].copy()
            for reach in (2, 4, 8):
                for other in self.names:
                    if other == name or not todo.any():
                        continue
                    take = todo & grow(self.seen[other][box], reach)
                    if take.any():
                        self.seen[other][box] |= take
                        todo &= ~take

    def part(self, name, points, whole=None, also=None, avoid=None, soft=0.6, soft_at=(), halo=0):
        """Declares a part by its outline (see the class).

        whole:   a larger outline for the bits that are hidden, when the first hugs what is seen
        also:    a mask of more pixels that belong to it (see blob())
        avoid:   a mask of pixels it must not take, though its outline holds them
        soft:    how soft its cut edges are, in pixels
        soft_at: [(a, b, softness)]: softer still near the line from a to b, for a cut through
                 cloth of one colour that must not show (an arm leaving a sleeve)
        halo:    the parts behind it are painted afresh this many pixels out from it as well:
                 for a thing with a bright rim that would otherwise stay behind as a ghost
                 when it moves away (a sparkle)"""
        fig = self.figure
        path, on_line = self.outline(points)
        img = Image.new("L", (fig.w, fig.h), 0)
        ImageDraw.Draw(img).polygon(path, fill=255)
        shape = np.asarray(img) > 127
        if also is not None:
            shape = shape | also
        taken = shape if avoid is None else shape & ~avoid
        self.names.append(name)
        self.paths[name] = path
        self.traced[name] = on_line
        self.soft[name] = (soft, tuple(soft_at))
        self.halo[name] = halo
        self.seen[name] = taken & ~self._taken & (fig.alpha > 0)
        self._taken |= taken
        if whole is not None:
            wpath, _ = self.outline(whole)
            img = Image.new("L", (fig.w, fig.h), 0)
            ImageDraw.Draw(img).polygon(wpath, fill=255)
            shape = shape | (np.asarray(img) > 127)
        self.shape[name] = shape
        return name

    def rest(self, name, whole=()):
        """The part made of everything not given to another part (declare it last). `whole` is
        a list of outlines: where it carries on, hidden, behind the parts in front."""
        fig = self.figure
        self.names.append(name)
        self.paths[name] = []
        self.traced[name] = np.zeros((fig.h, fig.w), bool)
        self.soft[name] = (0.6, ())
        self.seen[name] = (fig.alpha > 0) & ~self._taken
        shape = np.zeros((fig.h, fig.w), bool)
        for points in whole:
            path, _ = self.outline(points)
            img = Image.new("L", (fig.w, fig.h), 0)
            ImageDraw.Draw(img).polygon(path, fill=255)
            shape |= np.asarray(img) > 127
        self.shape[name] = shape
        return name

    def settle(self):
        """Gives every drawn line to the part in front of it. An outline is traced down the
        middle of a line, which would leave half of the line on the part behind: here each
        part, the one in front first, takes the dark pixels within reach of the lines its
        outline follows from the parts behind it."""
        dark = self.figure.lum < self.line_below
        paper = grow(self.figure.alpha <= 0, 2)
        for i, name in enumerate(self.names):
            if not self.traced[name].any():
                continue
            near = grow(self.traced[name], self.line_reach) & dark
            # Only what touches the part itself (through dark pixels) is its line.
            reach = near & grow(self.seen[name], self.line_reach)
            # Where the line runs along the paper, its soft outer edge goes with it.
            reach |= grow(reach | (self.traced[name] & self.seen[name]), 3) & paper
            for other in self.names[i + 1:]:
                take = reach & self.seen[other]
                if take.any():
                    self.seen[other] &= ~take
                    self.seen[name] |= take

    def sheet(self, names=None, ground=(120, 170, 120), scale=1.0):
        """A picture of the cut for checking it: each part by itself, side by side."""
        fig = self.figure
        names = names or self.names
        tiles = []
        for name in names:
            m = self.seen[name]
            ys, xs = np.nonzero(m)
            if len(xs) == 0:
                continue
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            tile = np.empty((y1 - y0, x1 - x0, 3), np.float32)
            tile[:] = ground
            a = (fig.alpha[y0:y1, x0:x1] * m[y0:y1, x0:x1])[..., None]
            tile = tile * (1 - a) + fig.rgb[y0:y1, x0:x1] * a
            tiles.append(Image.fromarray(tile.clip(0, 255).astype(np.uint8), "RGB"))
        page = Image.new("RGB", (sum(t.width for t in tiles) + 10 * (len(tiles) + 1), max(t.height for t in tiles) + 20), ground)
        x = 10
        for t in tiles:
            page.paste(t, (x, 10))
            x += t.width + 10
        if scale != 1.0:
            page = page.resize((round(page.width * scale), round(page.height * scale)), Image.LANCZOS)
        return page

    def overlay(self, scale=1.0):
        """Another picture of the cut for checking it: the whole figure, each part tinted a
        colour of its own, with the outlines as they were given drawn over it."""
        fig = self.figure
        base = fig.rgb.copy()
        tints = [(255, 60, 60), (60, 200, 60), (70, 110, 255), (255, 190, 40), (220, 70, 220), (40, 210, 210),
                 (255, 130, 60), (150, 100, 255), (120, 200, 90), (200, 200, 200), (255, 100, 160), (90, 160, 220)]
        for i, name in enumerate(self.names):
            m = self.seen[name]
            base[m] = base[m] * 0.55 + np.array(tints[i % len(tints)], np.float32) * 0.45
        base[fig.alpha <= 0] = 255
        img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        for i, name in enumerate(self.names):
            if self.paths[name]:
                d.line(self.paths[name] + self.paths[name][:1], fill=tints[i % len(tints)], width=1)
        if scale != 1.0:
            img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
        return img

    # -- from a part of the cut to a sprite
    def sprite(self, name, under=2, grain=1.0, ink=(), ink_width=7.0, pad=4):
        """The part as a Sprite: what is seen of it, plus the bits hidden behind the parts in
        front of it, painted in from its own colours and grain.

        under: how many pixels of the part's edge next to a part in front are painted in too.
               That edge carries the front part's line and shadow, which must not stay behind
               when it moves: so it is done only beside parts that are cut hard against this
               one and can move against it. Beside a part with a soft cut (an eye in a face, a
               sleeve leaving a seam) the edge is plain skin or cloth and is left as drawn,
               and so it is beside parts that move with this one (see together()).
        grain: how much of the drawing's grain the painted-in bits get (0 for none)
        ink:   lines (lists of points) to draw on the painted-in bits: the outline the part
               would have had there

        Nothing is painted in outside the solid figure: a part in front ends, at the edge of
        the figure, in a line of half see-through pixels, and paint under those would show
        through them as a fringe."""
        fig = self.figure
        i = self.names.index(name)
        seen = self.seen[name]
        soft, soft_at = self.soft[name]
        mates = set()
        for group in self.groups:
            if name in group:
                mates |= group
        front = np.zeros_like(seen)
        hard = np.zeros_like(seen)
        glow = np.zeros_like(seen)
        for other in self.names[:i]:
            front |= self.seen[other]
            if self.soft[other][0] < 1.0 and other not in mates:
                hard |= self.seen[other]
            if self.halo.get(other, 0) > 0:
                glow |= grow(self.seen[other], self.halo[other])
        solid = ~grow(fig.alpha < 0.999, 1)
        fringe = seen & grow(hard, under) & solid if under > 0 and hard.any() else np.zeros_like(seen)
        if fringe.any():
            ys, xs = np.nonzero(fringe)
            P = np.stack([xs + 0.5, ys + 0.5], 1).astype(np.float32)
            keep = np.ones(len(xs), bool)
            for other in self.names[:i]:
                for a, b, softer in self.soft[other][1]:        # not along a soft stretch of a part in front
                    keep &= capsule(a, b, softer * 4.0, softer * 4.0 + 1.0)(P) < 0.5
            fringe[ys[~keep], xs[~keep]] = False
        fringe |= seen & glow & solid
        known = seen & ~fringe
        hidden = ((self.shape[name] & front) | fringe) & solid
        ys, xs = np.nonzero(seen | hidden)
        x0, x1 = max(0, xs.min() - 40), min(fig.w, xs.max() + 41)
        y0, y1 = max(0, ys.min() - 40), min(fig.h, ys.max() + 41)
        box = (slice(y0, y1), slice(x0, x1))
        rgb = fig.rgb[box].copy()
        k, hid, lum = known[box], hidden[box], fig.lum[box]
        if hid.any():
            # Colours come from the part's own fills, not from its drawn lines.
            source = k & (lum > self.line_below + 6)
            if not source.any():
                source = k
            painted = fill_in(rgb, source, hid)
            painted = np.where(hid[..., None], gauss(painted, 1.2), painted)
            if grain > 0:
                painted = np.where(hid[..., None], painted + grain * grain_for(rgb, source, hid), painted)
            rgb = np.where(hid[..., None], painted, rgb)
        # A soft edge reaches a few pixels past the part. Where a part in front lies there, the
        # picture shows that part (a glass rim, a sparkle), and the edge must not carry its
        # colours along: there it is given the part's own colours instead.
        reach = int(math.ceil(3 * max([soft] + [softer for _, _, softer in soft_at]))) + 1
        beside = (grow(seen | hidden, reach) & ~(seen | hidden) & front)[box]
        if beside.any():
            rgb = np.where(beside[..., None], gauss(fill_in(rgb, k | hid, beside), 1.2), rgb)
        whole = (seen | hidden).astype(np.float32)[box]
        edge = gauss(whole, soft)
        for a, b, softer in soft_at:
            near = capsule((a[0] - x0, a[1] - y0), (b[0] - x0, b[1] - y0), softer * 1.5, softer * 4.0)
            yy, xx = np.mgrid[0:whole.shape[0], 0:whole.shape[1]]
            w = near(np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1).astype(np.float32)).reshape(whole.shape)
            edge = edge + (gauss(whole, softer) - edge) * w
        alpha = np.minimum(edge, np.where(hid, 1.0, fig.alpha[box]))
        inside = gauss(solid[box].astype(np.float32), 0.6)
        for line in ink:
            pts = [(x - x0, y - y0) for x, y in line]
            m = stroke_mask(whole.shape, pts, ink_width)
            m = gauss(m, 0.6) * np.clip(gauss(grow(hid, 3).astype(np.float32), 1.0) * 1.3, 0, 1) * inside
            rgb = rgb + (self.ink_colour - rgb) * m[..., None]
            alpha = np.maximum(alpha, m)
        full_rgb = np.zeros_like(fig.rgb)
        full_alpha = np.zeros_like(fig.alpha)
        full_rgb[box], full_alpha[box] = rgb, alpha
        return Sprite.cropped(full_rgb, full_alpha, pad)

    def repaint(self, sprite, where, source, blur=2.5, grain=1.0):
        """Paints the pixels `where` of a part's sprite again, from the pixels `source` of the
        picture alone (both are masks the size of the picture). sprite() paints a hidden bit
        from whatever of the part is nearest; this is for when that is the wrong thing: skin
        under an eye that is beside dark hair, hair under a hat that sits on a forehead.
        Returns the colours it painted (0..255) and the box they are in, for a script that
        wants to shade them or draw on them before they go into the sprite."""
        fig = self.figure
        ys, xs = np.nonzero(where)
        x0, x1 = max(0, xs.min() - 60), min(fig.w, xs.max() + 61)
        y0, y1 = max(0, ys.min() - 60), min(fig.h, ys.max() + 61)
        box = (slice(y0, y1), slice(x0, x1))
        rgb, want, src = fig.rgb[box], where[box], source[box]
        paint = gauss(fill_in(rgb, src, want), blur)
        if grain > 0:
            paint = paint + grain * grain_for(rgb, src, want)
        self.put(sprite, paint, want.astype(np.float32), (x0, y0))
        return paint, (x0, y0, x1, y1)

    @staticmethod
    def put(sprite, colours, cover, corner):
        """Lays colours (0..255) into a sprite where `cover` (0..1) is, solid: `corner` is where
        the arrays' top left is in the picture."""
        x0, y0 = corner
        sx, sy = int(round(sprite.x0)), int(round(sprite.y0))
        py, px = np.nonzero(cover > 0.004)
        u, v = px + x0 - sx, py + y0 - sy
        ok = (u >= 0) & (v >= 0) & (u < sprite.w) & (v < sprite.h)
        py, px, u, v = py[ok], px[ok], u[ok], v[ok]
        c = cover[py, px][:, None]
        old_a = sprite.rgba[v, u, 3:4]
        old_rgb = np.where(old_a > 1e-4, sprite.rgba[v, u, :3] / np.maximum(old_a, 1e-4), 0)
        new_rgb = old_rgb + (np.clip(colours[py, px] / 255.0, 0, 1) - old_rgb) * c
        new_a = np.maximum(old_a, c)
        sprite.rgba[v, u, :3] = new_rgb * new_a
        sprite.rgba[v, u, 3:4] = new_a
        sprite._levels = {}


def grain_for(rgb, source, wanted, sigma=2.5, tries=24, most=7.0):
    """Grain for the pixels of `wanted`: the fine texture of the drawing (what is left when it
    is blurred), copied from the `source` pixels a short way off. Only the grain is wanted, not
    the small things drawn there (a stitch, a button), so pixels that differ from their
    surroundings by more than `most` are not copied from."""
    weight = gauss(source.astype(np.float32), sigma)
    smooth_rgb = gauss(np.where(source[..., None], rgb, 0), sigma) / np.maximum(weight, 1e-3)[..., None]
    fine = np.where(source[..., None], rgb - smooth_rgb, 0)
    busy = gauss((np.abs(fine).max(2) > most).astype(np.float32), 2.0) > 0.08
    source = source & ~busy
    fine = np.clip(fine, -most, most)
    out = np.zeros_like(rgb)
    todo = wanted.copy()
    h, w = wanted.shape
    for n in range(tries):
        if not todo.any():
            break
        reach = 14 + 9 * n
        dx = int(round((rnd(n, 1) * 2 - 1) * reach))
        dy = int(round((rnd(n, 2) * 2 - 1) * reach))
        ys, xs = np.nonzero(todo)
        sy, sx = np.clip(ys + dy, 0, h - 1), np.clip(xs + dx, 0, w - 1)
        ok = source[sy, sx]
        out[ys[ok], xs[ok]] = fine[sy[ok], sx[ok]]
        todo[ys[ok], xs[ok]] = False
    return out


# ---------------------------------------------------------------- sprites
class Sprite:
    """A piece of picture that can be drawn anywhere: colours times alpha (0..1) as a float
    array, and where its top left corner is in picture units."""

    def __init__(self, rgba, x0, y0):
        self.rgba = np.ascontiguousarray(rgba, np.float32)
        self.x0, self.y0 = float(x0), float(y0)
        self.h, self.w = self.rgba.shape[:2]
        self._levels = {}

    @classmethod
    def cropped(cls, rgb, alpha, pad=4):
        """A sprite from whole-picture arrays (rgb 0..255, alpha 0..1), cut to what it shows."""
        ys, xs = np.nonzero(alpha > 0.002)
        if len(xs) == 0:
            return cls(np.zeros((2, 2, 4), np.float32), 0, 0)
        h, w = alpha.shape
        x0, x1 = max(0, xs.min() - pad), min(w, xs.max() + 1 + pad)
        y0, y1 = max(0, ys.min() - pad), min(h, ys.max() + 1 + pad)
        a = alpha[y0:y1, x0:x1, None].astype(np.float32)
        return cls(np.dstack([rgb[y0:y1, x0:x1] / 255.0 * a, a]), x0, y0)

    @property
    def box(self):
        return self.x0, self.y0, self.x0 + self.w, self.y0 + self.h

    def level(self, scale):
        """The sprite at `scale` of its size or a little more, for drawing it small: sampling
        a picture much larger than it is drawn would make it sparkle."""
        step = min(8, max(0, int(math.floor(-math.log2(max(scale, 1e-3)) * 2 + 1e-6))))
        if step == 0:
            return self.rgba, 1.0
        if step not in self._levels:
            s = 2.0 ** (-step / 2.0)
            w, h = max(2, round(self.w * s)), max(2, round(self.h * s))
            chans = [np.asarray(Image.fromarray(self.rgba[..., c], "F").resize((w, h), Image.BOX if s <= 0.5 else Image.BILINEAR,
                                                                              reducing_gap=None)) for c in range(4)]
            self._levels[step] = (np.ascontiguousarray(np.dstack(chans)), w / self.w, h / self.h)
        return self._levels[step]

    def sample(self, P, scale=1.0):
        """The colours at the picture points P (an N x 2 array), between pixels smoothly."""
        got = self.level(scale)
        if len(got) == 2:
            tex, sx, sy = got[0], 1.0, 1.0
        else:
            tex, sx, sy = got
        h, w = tex.shape[:2]
        u = (P[:, 0] - self.x0) * sx - 0.5
        v = (P[:, 1] - self.y0) * sy - 0.5
        inside = (u > -1) & (v > -1) & (u < w) & (v < h)
        out = np.zeros((len(P), 4), np.float32)
        if not inside.any():
            return out
        u, v = u[inside], v[inside]
        x0 = np.floor(u).astype(np.int32)
        y0 = np.floor(v).astype(np.int32)
        fx = (u - x0).astype(np.float32)[:, None]
        fy = (v - y0).astype(np.float32)[:, None]

        def at(xx, yy):
            ok = (xx >= 0) & (yy >= 0) & (xx < w) & (yy < h)
            c = tex[np.clip(yy, 0, h - 1), np.clip(xx, 0, w - 1)]
            return c * ok[:, None]
        top = at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx
        bot = at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx
        out[inside] = top * (1 - fy) + bot * fy
        return out

    def image(self):
        a = self.rgba[..., 3:4]
        rgb = np.where(a > 1e-4, self.rgba[..., :3] / np.maximum(a, 1e-4), 0)
        return Image.fromarray((np.dstack([rgb, a]) * 255).clip(0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- placing and bending
def matrix(move=(0.0, 0.0), rotate=0.0, about=(0.0, 0.0), scale=(1.0, 1.0)):
    """Scaled and turned `rotate` degrees clockwise (as seen on screen) about `about`, then moved."""
    ax, ay = about
    c, s = math.cos(math.radians(rotate)), math.sin(math.radians(rotate))
    if not isinstance(scale, (tuple, list)):
        scale = (scale, scale)
    t = np.array([[1, 0, move[0] + ax], [0, 1, move[1] + ay], [0, 0, 1]], float)
    r = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)
    sc = np.array([[scale[0], 0, 0], [0, scale[1], 0], [0, 0, 1]], float)
    back = np.array([[1, 0, -ax], [0, 1, -ay], [0, 0, 1]], float)
    return t @ r @ sc @ back


def apply(m, point):
    """Where a matrix puts a point."""
    v = m @ np.array([point[0], point[1], 1.0])
    return float(v[0]), float(v[1])


def _step(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def disc(centre, inner, outer):
    """A weight: 1 within `inner` of the centre, fading to 0 at `outer`."""
    cx, cy = centre

    def weight(P):
        d = np.hypot(P[:, 0] - cx, P[:, 1] - cy)
        return 1 - _step((d - inner) / max(outer - inner, 1e-6))
    return weight


def capsule(a, b, inner, outer):
    """A weight: 1 within `inner` of the line from a to b, fading to 0 at `outer`."""
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    ll = max(dx * dx + dy * dy, 1e-6)

    def weight(P):
        t = np.clip(((P[:, 0] - ax) * dx + (P[:, 1] - ay) * dy) / ll, 0, 1)
        d = np.hypot(P[:, 0] - (ax + t * dx), P[:, 1] - (ay + t * dy))
        return 1 - _step((d - inner) / max(outer - inner, 1e-6))
    return weight


def beyond(a, b):
    """A weight: 0 on the near side of a, 1 past b, easing between (a soft hinge across a limb)."""
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    ll = max(dx * dx + dy * dy, 1e-6)

    def weight(P):
        return _step(((P[:, 0] - ax) * dx + (P[:, 1] - ay) * dy) / ll)
    return weight


def both(*weights):
    def weight(P):
        w = weights[0](P)
        for other in weights[1:]:
            w = w * other(P)
        return w
    return weight


def times(weight_, k):
    return lambda P: weight_(P) * k


class Warp:
    """Bends a sprite softly. follow(weight, m): the points where the weight is 1 are moved by
    the matrix m, those where it is 0 stay, and those between go part of the way, so nothing
    tears. flow(fn): every point is moved by fn(P), a displacement (a ripple down a cape).

    Drawing needs the way back (for a pixel of the frame, where in the sprite it comes from);
    back() finds it in a few rounds, each of which undoes the bend as it is at the last guess."""

    def __init__(self):
        self.parts, self.flows = [], []

    def follow(self, weight, m):
        self.parts.append((weight, np.asarray(m, float)))
        return self

    def flow(self, fn):
        self.flows.append(fn)
        return self

    @property
    def still(self):
        return not self.parts and not self.flows

    def _blend(self, P):
        """The matrix each point is moved by, as six columns, and its extra displacement."""
        n = len(P)
        total = np.zeros(n, np.float32)
        acc = np.zeros((n, 6), np.float32)
        for weight, m in self.parts:
            w = np.clip(weight(P), 0, 1).astype(np.float32)
            total += w
            acc += w[:, None] * np.array([m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2]], np.float32)
        over = np.maximum(total, 1.0)
        acc /= over[:, None]
        rest = 1.0 - np.minimum(total, 1.0)
        acc[:, 0] += rest
        acc[:, 4] += rest
        push = np.zeros((n, 2), np.float32)
        for fn in self.flows:
            push += fn(P)
        return acc, push

    def there(self, P):
        """Where the points P of the sprite are moved to."""
        P = np.asarray(P, np.float32)
        m, push = self._blend(P)
        x = m[:, 0] * P[:, 0] + m[:, 1] * P[:, 1] + m[:, 2] + push[:, 0]
        y = m[:, 3] * P[:, 0] + m[:, 4] * P[:, 1] + m[:, 5] + push[:, 1]
        return np.stack([x, y], 1)

    def back(self, Q, rounds=7):
        """The points of the sprite that are moved onto the points Q."""
        Q = np.asarray(Q, np.float32)
        P = Q.copy()
        for _ in range(rounds):
            m, push = self._blend(P)
            tx = Q[:, 0] - push[:, 0] - m[:, 2]
            ty = Q[:, 1] - push[:, 1] - m[:, 5]
            det = m[:, 0] * m[:, 4] - m[:, 1] * m[:, 3]
            det = np.where(np.abs(det) < 1e-4, 1e-4, det)
            P = np.stack([(m[:, 4] * tx - m[:, 1] * ty) / det, (m[:, 0] * ty - m[:, 3] * tx) / det], 1)
        return P


class Fade:
    """Lets part of a sprite go see-through, moving nothing: `weight` says how solid each point
    of the sprite is drawn (0 to 1). A Layer takes it as its warp, alone or in a Chain. (The
    end of a sleeve that is tucked under a flap of the coat fades out when the arm comes
    forward, as if it still went in under there.)"""
    still = False

    def __init__(self, weight):
        self.weight = weight

    def there(self, P):
        return P

    def back(self, Q):
        return Q

    def fade(self, P):
        return np.clip(self.weight(P), 0, 1)


class Layer:
    """One thing to draw in a frame: a sprite, where it is put (a matrix), how it is bent (a
    Warp, or None) and how solid it is. `inside` is another layer it is only seen within (an
    eye behind a lens); `outside` is another layer it is hidden behind, though it is drawn
    after it (a sleeve that comes out from under a flap of the coat), and `hide` says how
    much (1: wholly hidden there, 0: not at all)."""

    def __init__(self, sprite, m=None, warp=None, alpha=1.0, inside=None, outside=None, hide=1.0, reach=0.0):
        self.sprite = sprite
        self.m = np.eye(3) if m is None else np.asarray(m, float)
        self.warp = warp if (warp is not None and not warp.still) else None
        self.alpha = alpha
        self.inside = inside
        self.outside = outside if hide > 0 else None
        self.hide = hide
        self.reach = reach                    # how far a flow may carry it past its own box


class Group:
    """Several layers drawn together and then laid on the frame as one, part see-through: a
    whole figure fading out, without its parts showing through one another."""

    def __init__(self, layers, alpha=1.0):
        self.layers, self.alpha = list(layers), alpha


class Stage:
    """Draws frames. `view` is the part of the picture's space a frame shows (left, top, width,
    height, in picture units) and `density` how many saved pixels there are to a unit."""

    def __init__(self, view, density, ss=SS):
        self.left, self.top, self.width, self.height = view
        self.density, self.ss = density, ss
        self.k = density * ss
        self.W = ss * max(1, round(self.width * density))
        self.H = ss * max(1, round(self.height * density))

    def _cover(self, layer):
        """The colours a layer lays over the frame, and the box of the canvas they are in."""
        sp = layer.sprite
        x0, y0, x1, y1 = sp.box
        n = 12
        edge = [(lerp(x0, x1, i / n), y0) for i in range(n + 1)] + [(lerp(x0, x1, i / n), y1) for i in range(n + 1)] + \
               [(x0, lerp(y0, y1, i / n)) for i in range(n + 1)] + [(x1, lerp(y0, y1, i / n)) for i in range(n + 1)]
        E = np.array(edge, np.float32)
        if layer.warp is not None:
            E = layer.warp.there(E)
        E = E @ layer.m[:2, :2].T.astype(np.float32) + layer.m[:2, 2].astype(np.float32)
        r = layer.reach + 2.0
        cx0 = max(0, int(math.floor((E[:, 0].min() - r - self.left) * self.k)))
        cy0 = max(0, int(math.floor((E[:, 1].min() - r - self.top) * self.k)))
        cx1 = min(self.W, int(math.ceil((E[:, 0].max() + r - self.left) * self.k)) + 1)
        cy1 = min(self.H, int(math.ceil((E[:, 1].max() + r - self.top) * self.k)) + 1)
        if cx1 <= cx0 or cy1 <= cy0:
            return None
        xs = (np.arange(cx0, cx1, dtype=np.float32) + 0.5) / self.k + self.left
        ys = (np.arange(cy0, cy1, dtype=np.float32) + 0.5) / self.k + self.top
        gx, gy = np.meshgrid(xs, ys)
        Wd = np.stack([gx.ravel(), gy.ravel()], 1)
        inv = np.linalg.inv(layer.m)
        Q = Wd @ inv[:2, :2].T.astype(np.float32) + inv[:2, 2].astype(np.float32)
        P = layer.warp.back(Q) if layer.warp is not None else Q
        size = math.sqrt(abs(np.linalg.det(layer.m[:2, :2])))
        colour = sp.sample(P, self.k * size)
        fade = getattr(layer.warp, "fade", None) if layer.warp is not None else None
        fade = fade(P) if fade is not None else None
        if fade is not None:
            colour = colour * fade[:, None].astype(np.float32)
        if layer.alpha != 1.0:
            colour = colour * layer.alpha
        colour = colour.reshape(cy1 - cy0, cx1 - cx0, 4)
        for other_layer, keep_inside in ((layer.inside, True), (layer.outside, False)):
            if other_layer is None:
                continue
            mask = np.zeros((cy1 - cy0, cx1 - cx0), np.float32)
            got = self._cover(other_layer)
            if got is not None:
                other, (ox0, oy0, ox1, oy1) = got
                ix0, iy0, ix1, iy1 = max(cx0, ox0), max(cy0, oy0), min(cx1, ox1), min(cy1, oy1)
                if ix1 > ix0 and iy1 > iy0:
                    mask[iy0 - cy0:iy1 - cy0, ix0 - cx0:ix1 - cx0] = other[iy0 - oy0:iy1 - oy0, ix0 - ox0:ix1 - ox0, 3]
            colour = colour * (mask if keep_inside else 1.0 - layer.hide * mask)[..., None]
        return colour, (cx0, cy0, cx1, cy1)

    def _paint(self, canvas, layers):
        for layer in layers:
            if layer is None or layer.alpha <= 0:
                continue
            if isinstance(layer, Group):
                if layer.alpha >= 1.0:
                    self._paint(canvas, layer.layers)
                else:
                    own = np.zeros_like(canvas)
                    self._paint(own, layer.layers)
                    own *= layer.alpha
                    canvas *= 1 - own[..., 3:4]
                    canvas += own
                continue
            got = self._cover(layer)
            if got is None:
                continue
            colour, (x0, y0, x1, y1) = got
            under = canvas[y0:y1, x0:x1]
            canvas[y0:y1, x0:x1] = colour + under * (1 - colour[..., 3:4])

    def render(self, layers):
        """The frame the layers make, back to front: an RGBA array (0..255) at its saved size."""
        canvas = np.zeros((self.H, self.W, 4), np.float32)
        self._paint(canvas, layers)
        s = self.ss
        small = canvas.reshape(self.H // s, s, self.W // s, s, 4).mean(axis=(1, 3))
        a = small[..., 3:4]
        rgb = np.where(a > 1e-4, small[..., :3] / np.maximum(a, 1e-4), 0)
        return (np.dstack([rgb, a]) * 255 + 0.5).clip(0, 255).astype(np.uint8)


# ---------------------------------------------------------------- eyes
class Lid:
    """Closes an eye drawn open, by moving what is there: nothing new is drawn.

    lid: points along the top of the eye's opening (the lower edge of the upper lash line),
         from one corner to the other; low: points along the lower lid, corner to corner.
    shut: 0 open, 1 closed.
    kind: "blink" brings the upper lash line down to meet the lower lid, which rises a little:
          a closed eye is the lash line lying in a gentle U. "smile" slides the lash line
          down as it is, an arch, and lets the eye under it fade: a happy closed eye (^).
    A Layer takes it as its warp, and asks it for fade(), which says how solid each point of
    the sprite is to be drawn."""

    def __init__(self, lid, low, shut, kind="blink", drop=0.80, rise=0.20, slide=0.46):
        lid, low = spline(lid, n=6), spline(low, n=6)
        self.lx = np.array([p[0] for p in lid], np.float32)
        self.ly = np.array([p[1] for p in lid], np.float32)
        self.bx = np.array([p[0] for p in low], np.float32)
        self.by = np.array([p[1] for p in low], np.float32)
        order = np.argsort(self.lx)
        self.lx, self.ly = self.lx[order], self.ly[order]
        order = np.argsort(self.bx)
        self.bx, self.by = self.bx[order], self.by[order]
        self.shut, self.kind, self.drop, self.rise = float(shut), kind, drop, rise
        self.tall = float((np.interp(self.lx, self.bx, self.by) - self.ly).max())
        self.slide = slide * self.tall

    @property
    def still(self):
        return self.shut <= 0.0

    def _curves(self, x):
        top = np.interp(x, self.lx, self.ly).astype(np.float32)
        low = np.maximum(np.interp(x, self.bx, self.by).astype(np.float32), top)
        return top, low

    def _moves(self, x):
        """For each x: how far the top of the eye comes down, and how far the bottom comes up."""
        top, low = self._curves(x)
        gap = low - top
        if self.kind == "smile":
            down = np.full_like(top, self.shut * self.slide)
            up = -np.maximum(down - gap, 0.0)           # where the lash line passes the lower lid, that goes down too
        else:
            down = self.shut * self.drop * gap
            up = self.shut * self.rise * gap
        return top, low, gap, down, up

    def there(self, P):
        P = np.asarray(P, np.float32)
        x, y = P[:, 0], P[:, 1]
        top, low, gap, down, up = self._moves(x)
        left = np.maximum(gap - down - up, 0.0)          # what is left of the opening
        mid = top + down + (y - top) * left / np.maximum(gap, 1e-3)
        out = np.where(y <= top, y + down, np.where(y >= low, y - up, mid))
        return np.stack([x, out], 1)

    def back(self, Q):
        Q = np.asarray(Q, np.float32)
        x, y = Q[:, 0], Q[:, 1]
        top, low, gap, down, up = self._moves(x)
        left = np.maximum(gap - down - up, 0.0)
        mid = top + (y - top - down) * gap / np.maximum(left, 0.05)
        out = np.where(y <= top + down, y - down, np.where(y >= top + down + left, y + up, mid))
        return np.stack([x, out], 1)

    def fade(self, P):
        if self.kind != "smile":
            return None
        top, _ = self._curves(P[:, 0])
        under = _step((P[:, 1] - top) / 3.0)
        return 1.0 - under * _step((self.shut - 0.15) / 0.6)


class Chain:
    """Two or more warps, one after another (the first is done first)."""

    def __init__(self, *warps):
        self.warps = [w for w in warps if w is not None and not w.still]

    @property
    def still(self):
        return not self.warps

    def there(self, P):
        for w in self.warps:
            P = w.there(P)
        return P

    def back(self, Q):
        for w in reversed(self.warps):
            Q = w.back(Q)
        return Q

    def fade(self, P):
        out = None
        for w in self.warps:
            f = getattr(w, "fade", None)
            f = f(P) if f is not None else None
            if f is not None:
                out = f if out is None else out * f
            P = w.there(P)
        return out


def under_curve(points, soft=4.0):
    """A weight: 0 above the curve through the points, 1 below it (easing over `soft` pixels)."""
    pts = sorted(spline(points, n=6))
    xs = np.array([p[0] for p in pts], np.float32)
    ys = np.array([p[1] for p in pts], np.float32)
    return lambda P: _step((P[:, 1] - np.interp(P[:, 0], xs, ys)) / soft)


# ---------------------------------------------------------------- painting what is not in the picture
def oval(cx, cy, rx, ry, rot=0.0, n=40):
    """The outline of an ellipse, turned `rot` degrees, as a list of points."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(cx + rx * math.cos(a) * c - ry * math.sin(a) * s, cy + rx * math.cos(a) * s + ry * math.sin(a) * c)
            for a in (2 * math.pi * i / n for i in range(n))]


def ribbon(points, w0, w1=None, taper=0.0, taper_end=None):
    """A brush stroke along a line as a filled outline: `w0` wide at the start and `w1` at the
    end, drawn to a point over the first and last `taper` of its length."""
    w1 = w0 if w1 is None else w1
    taper_end = taper if taper_end is None else taper_end
    p = np.array(points, float)
    if len(p) < 2:
        return []
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(seg)]) / max(seg.sum(), 1e-6)
    width = w0 + (w1 - w0) * u
    if taper > 0:
        width = width * np.clip(u / taper, 0, 1) ** 0.6
    if taper_end > 0:
        width = width * np.clip((1 - u) / taper_end, 0, 1) ** 0.6
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    left, right = p + n * (width / 2)[:, None], p - n * (width / 2)[:, None]
    return [tuple(q) for q in left] + [tuple(q) for q in right[::-1]]


def grain_tile(figure, box, sigma=2.5, most=7.0):
    """A square of the drawing's grain, taken from a plain patch of it (`box`: x0, y0, x1, y1)
    and mirrored so that it can be laid side by side without a seam."""
    x0, y0, x1, y1 = box
    lum = figure.lum[y0:y1, x0:x1]
    fine = np.clip(lum - gauss(lum, sigma), -most, most)
    fine = np.concatenate([fine, fine[:, ::-1]], 1)
    return np.concatenate([fine, fine[::-1]], 0)


class Painter:
    """Paints something that is not in the picture, in the picture's style: flat colour with a
    soft shadow on the side away from the light and a little light on the other, the picture's
    own dark line round it, and its grain over everything. `box` is the piece of the picture's
    space it paints in (x0, y0, x1, y1); sprite() gives the result as a Sprite."""

    def __init__(self, box, ink=(44.0, 14.0, 18.0), grain=None, ss=3, light=(-0.50, -0.86)):
        self.x0, self.y0, x1, y1 = box
        self.ss = ss
        self.w, self.h = int(math.ceil(x1 - self.x0)), int(math.ceil(y1 - self.y0))
        self.rgba = np.zeros((self.h * ss, self.w * ss, 4), np.float32)
        self.ink = np.array(ink, np.float32) / 255.0
        self.grain = grain
        self.light = light

    def _pts(self, points):
        return [((x - self.x0) * self.ss, (y - self.y0) * self.ss) for x, y in points]

    def mask(self, points):
        """A filled outline as a mask of the canvas (0..1, smooth-edged)."""
        img = Image.new("L", (self.w * self.ss, self.h * self.ss), 0)
        ImageDraw.Draw(img).polygon(self._pts(points), fill=255)
        return gauss(np.asarray(img, np.float32) / 255.0, 0.45 * self.ss)

    def line_mask(self, points, width, closed=False):
        img = Image.new("L", (self.w * self.ss, self.h * self.ss), 0)
        d = ImageDraw.Draw(img)
        pts = self._pts(points)
        if closed:
            pts = pts + pts[:2]
        d.line(pts, fill=255, width=max(1, round(width * self.ss)), joint="curve")
        r = width * self.ss / 2
        if not closed:
            for x, y in (pts[0], pts[-1]):
                d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        return gauss(np.asarray(img, np.float32) / 255.0, 0.45 * self.ss)

    def lay(self, mask, colour, alpha=1.0):
        """Lays a colour (0..255, or an array of colours) over the canvas where the mask is."""
        a = (mask * alpha)[..., None]
        c = np.asarray(colour, np.float32) / 255.0
        self.rgba[..., :3] = c * a + self.rgba[..., :3] * (1 - a)
        self.rgba[..., 3:4] = a + self.rgba[..., 3:4] * (1 - a)

    def shape(self, points, colour, line=6.5, shade=0.30, glow=0.18, depth=None, alpha=1.0, within=None):
        """A filled shape with its outline. `shade` darkens the side away from the light and
        the edges, `glow` lightens the lit side; `depth` is how far in the shading reaches
        (in picture units). `within` keeps it inside another shape's mask. Returns its mask."""
        m = self.mask(points)
        if within is not None:
            m = m * within
        c = np.asarray(colour, np.float32)
        if shade > 0 or glow > 0:
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            size = max(4.0, min(max(xs) - min(xs), max(ys) - min(ys)))
            r = (depth if depth is not None else size * 0.22) * self.ss
            body = gauss(m, r)
            lx, ly = self.light
            k = int(round(r * 1.1))
            towards = np.roll(body, (int(round(ly * k)), int(round(lx * k))), (0, 1))
            away = np.roll(body, (-int(round(ly * k)), -int(round(lx * k))), (0, 1))
            dark = np.clip((1 - body) * 0.9 + np.clip(towards - away, 0, 1) * 1.1, 0, 1)
            lit = np.clip(away - towards, 0, 1)
            cols = c * (1 - shade * dark[..., None]) + (255.0 - c) * (glow * lit[..., None])
        else:
            cols = c
        self.lay(m, cols, alpha)
        if line and line > 0:
            self.lay(self.line_mask(points, line, closed=True) * (within if within is not None else 1.0), self.ink * 255.0, alpha)
        return m

    def stroke(self, points, width=6.5, colour=None, alpha=1.0, taper=None, within=None):
        """A drawn line. With `taper` (a share of its length) it is drawn as a brush stroke that
        comes to a point at both ends."""
        if taper:
            m = self.mask(ribbon(points, width, width, taper))
        else:
            m = self.line_mask(points, width)
        if within is not None:
            m = m * within
        self.lay(m, self.ink * 255.0 if colour is None else colour, alpha)
        return m

    def soft(self, points, colour, blur=6.0, alpha=1.0, within=None):
        """A soft-edged patch of colour (a blush, a highlight)."""
        m = gauss(self.mask(points), blur * self.ss)
        if within is not None:
            m = m * within
        self.lay(m, colour, alpha)

    def sprite(self, grain=1.0):
        s = self.ss
        small = self.rgba.reshape(self.h, s, self.w, s, 4).mean(axis=(1, 3))
        if self.grain is not None and grain > 0:
            th, tw = self.grain.shape
            yy, xx = np.mgrid[0:self.h, 0:self.w]
            g = self.grain[(yy + int(self.y0)) % th, (xx + int(self.x0)) % tw] * grain / 255.0
            small[..., :3] = np.clip(small[..., :3] + g[..., None] * small[..., 3:4], 0, small[..., 3:4])
        return Sprite(small, self.x0, self.y0)


# ---------------------------------------------------------------- animation
def settle(targets, fps, hz, damping, loops, rest=0.02):
    """Lets a number chase where it is told to be like something soft on a spring: it starts
    late, overshoots a little and settles. That is what makes a cape swing and hair bounce.
    Once it is within `rest` of a target that has stopped moving, and itself all but still, it
    is put exactly on it: a clip that holds still then repeats one frame instead of drawing
    hundreds that differ by a hair."""
    out, n = list(targets), len(targets)
    if n == 0:
        return out
    pos, vel, w, steps = float(targets[0]), 0.0, 2 * math.pi * hz, 12
    dt = 1 / fps / steps
    for _ in range(3 if loops else 1):
        for i in range(n):
            for _ in range(steps):
                vel += (-w * w * (pos - targets[i]) - 2 * damping * w * vel) * dt
                pos += vel * dt
            still = targets[i] == targets[i - 1] if (loops or i > 0) else False
            if still and abs(pos - targets[i]) < rest and abs(vel) < rest * w:
                pos, vel = float(targets[i]), 0.0
            out[i] = pos
    if not loops:                                # a clip that is played once ends where it was told to
        for k in range(1, min(5, n) + 1):
            out[-k] = lerp(targets[-k], out[-k], (k - 1) / 5)
    return out


def follow(poses, fps, loops, springs):
    """Adds follow-through to every pose: `springs` maps a key of the pose to (where its target
    comes from, a function of the pose and its number; hz; damping)."""
    out = [dict(p) for p in poses]
    for key, (target, hz, damping) in springs.items():
        values = settle([target(p, i) for i, p in enumerate(poses)], fps, hz, damping, loops)
        for p, v in zip(out, values):
            p[key] = v
    return out


def motion(poses, key, fps, loops, pick=None):
    """How fast a number of the poses changes, per second (for springs driven by movement)."""
    n = len(poses)
    vals = [(pick(p) if pick else p.get(key, 0.0)) for p in poses]
    out = []
    for i in range(n):
        a = vals[(i - 1) % n] if (loops or i > 0) else vals[i]
        b = vals[(i + 1) % n] if (loops or i < n - 1) else vals[i]
        out.append((b - a) * fps / 2)
    return out


# ---------------------------------------------------------------- building a pack
_RENDER = None


def _draw(job):
    pose, density = job
    return _RENDER(pose, density)


def draw_all(render, poses, density):
    """Draws every pose, on every processor the computer has (PUPPET_SERIAL=1: one at a time)."""
    global _RENDER
    _RENDER = render
    jobs = [(p, density) for p in poses]
    workers = 1 if os.environ.get("PUPPET_SERIAL") else min(len(jobs), os.cpu_count() or 1)
    if workers <= 1:
        return [_draw(j) for j in jobs]
    import multiprocessing
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        return pool.map(_draw, jobs, chunksize=max(1, len(jobs) // (workers * 4)))


def clip_poses(clip, seconds, fps, prepare=None, loops=True):
    count = max(1, int(round(seconds * fps)))
    poses = [clip(i / fps) for i in range(count)]
    return prepare(poses, fps, loops) if prepare is not None else poses


def rounded(frame, step=ROUND):
    """A frame with every colour, and every part-way transparency, rounded to the nearest
    `step` of 255. A drawing with grain in it packs badly, because no two of its pixels are
    quite alike; rounded to the nearest 4, which is at most 2 out of 255 away and cannot be
    seen, the sheets come out about half the size. (A pixel always rounds the same way, so
    frames that were the same stay the same.)"""
    if step <= 1:
        return frame
    out = ((frame.astype(np.uint16) + step // 2) // step * step).clip(0, 255).astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return out


def build_clip(clip, seconds, fps, render, density, loops=True, prepare=None):
    """Draws one clip. Returns its frames as RGBA arrays (a frame that is the same as the one
    before it is kept once), how long each is shown, in milliseconds, and every frame as it
    was drawn. A clip that is still moving when it starts again gets its first frame once
    more at the end (see timings())."""
    drawn = [rounded(frame) for frame in draw_all(render, clip_poses(clip, seconds, fps, prepare, loops), density)]
    frames, shown = [], []
    for frame in drawn:
        if frames and np.array_equal(frames[-1], frame):
            shown[-1] += 1
        else:
            frames.append(frame)
            shown.append(1)
    again = loops and len(frames) > 1 and not np.array_equal(frames[-1], frames[0])
    durations = timings(shown, seconds, fps, again)
    if again:
        frames.append(frames[0])
    return frames, durations, drawn


def timings(shown, seconds, fps, again=False):
    """How long each frame is shown, in whole milliseconds that add up to exactly the clip's
    length. `shown` says how many thirtieths of a second each frame stays.

    Every change of frame is put half a screen refresh (1/120 s) early. The app draws 30 or 60
    times a second and counts a clip's time from the moment it starts, so a change timed at
    exactly 1/30 s, 2/30 s... would fall on the very instants the app draws at, and whether it
    then caught the old frame or the new one would be chance: frames shown twice, frames
    skipped. Half a refresh early, every change falls squarely between two of those instants,
    and each frame is shown for the same time.

    One change cannot be moved: the clip starts again exactly when its length is up, and that
    is an instant the app draws at. So with `again`, the answer has one time more than there
    are frames: the first frame is to be shown once more at the very end, for that last
    1/120 s. The last frame proper then also ends half a refresh early, and at the instant the
    clip starts again the picture is the first frame's whichever side of it the app lands on.
    (A clip that ends as still as it began needs none of this: its last frame simply runs on
    into its first.)"""
    ends = np.round(np.cumsum(shown) * 1000.0 / fps - 1000.0 / 120).astype(int).tolist()
    if again:
        ends.append(round(seconds * 1000))
    else:
        ends[-1] = round(seconds * 1000)
    return np.diff(np.array([0] + ends)).astype(int).tolist()


def crop(frames, anchor):
    """Crops every frame to the box that holds whatever any of them draws (plus a margin), and
    moves the anchor to match. Also says whether something reached the edge of the picture."""
    used = np.max([f[..., 3] for f in frames], axis=0) > 0
    ys, xs = np.nonzero(used.any(axis=1))[0], np.nonzero(used.any(axis=0))[0]
    h, w = used.shape
    edge = xs[0] == 0 or ys[0] == 0 or xs[-1] == w - 1 or ys[-1] == h - 1
    x0, y0 = max(int(xs[0]) - 2, 0), max(int(ys[0]) - 2, 0)
    x1, y1 = min(int(xs[-1]) + 3, w), min(int(ys[-1]) + 3, h)
    return [f[y0:y1, x0:x1] for f in frames], [round(anchor[0] - x0, 1), round(anchor[1] - y0, 1)], edge


def save_sheet(path, frames, quality=None):
    """Saves the frames as one picture, a grid SHEET_COLUMNS wide, as WebP: exactly as drawn
    (lossless) when `quality` is None, otherwise packed smaller at that quality (0 to 100)."""
    columns = min(len(frames), SHEET_COLUMNS)
    rows = -(-len(frames) // columns)
    h, w = frames[0].shape[:2]
    if columns * w > MAX_SIDE or rows * h > MAX_SIDE:
        sys.exit(f"{path.name}: the sheet would be {columns * w} x {rows * h} pixels, more than {MAX_SIDE} on a side")
    sheet = Image.new("RGBA", (columns * w, rows * h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(Image.fromarray(f, "RGBA"), ((i % columns) * w, (i // columns) * h))
    file = path.parent / f"{path.name}_{columns}x{rows}.webp"
    # (exact: the see-through pixels are kept as they are, all zero. Left to itself the packer
    # may put colours of its own under them, and two frames that are the same picture would
    # then no longer be the same pixels.)
    if quality is None:
        sheet.save(file, lossless=True, quality=100, method=6, exact=True)
    else:
        sheet.save(file, lossless=False, quality=quality, alpha_quality=100, method=6, exact=True)
    return file, columns, rows


def steadiness(drawn, loops=True):
    """How smoothly a clip moves, from its drawn frames (one for every thirtieth of a second,
    repeats included). Returns the change from each frame to the next (the average difference
    of the pixels either frame draws, 0..255) and the worst jolt: the largest change that is
    several times bigger than the changes just before and after it, which is what a pop or a
    bad loop seam looks like. A jolt of 0 means there is none."""
    n = len(drawn)
    if n < 2:
        return [], 0.0, -1
    steps = []
    for i in range(n if loops else n - 1):
        a, b = drawn[i].astype(np.int16), drawn[(i + 1) % n].astype(np.int16)
        on = (a[..., 3] > 0) | (b[..., 3] > 0)
        steps.append(float(np.abs(a - b)[on].mean()) if on.any() else 0.0)
    worst, where = 0.0, -1
    m = len(steps)
    for i in range(m):
        before, after = steps[(i - 1) % m], steps[(i + 1) % m]
        if not loops and (i == 0 or i == m - 1):
            continue
        calm = max(before, after, 0.35)
        if steps[i] > 2.5 * calm and steps[i] - calm > worst:
            worst, where = steps[i] - calm, i
    return steps, worst, where


def build_pack(pack, name, clips, render, view, feet, density, standing_pose, target_height, prepare=None, only=(),
               sheet=None, quality=None, report=None, points=None):
    """Draws every clip of a character and writes its sheets, their .import files and
    character.json into the folder `pack`.

    clips: key -> (menu name or None, clip function, seconds, density factor)
           (a density factor below 1 saves the clip at fewer pixels, and character.json tells
           the app to draw it that much larger: long animations then take less memory)
    render(pose, density) -> RGBA array of the whole view
    view:  (left, top, width, height) of the scene, in picture units
    feet:  the point between the feet, standing, in picture units
    target_height: how tall the character standing still is on screen, in pixels at 100%
    quality: None saves the sheets exactly as drawn; a number packs them smaller (see save_sheet)
    points: key -> {name: (x, y)}: points of a clip in picture units, saved in character.json in
            the frames' own pixels, like the anchor. "grip" is where the hands hold the fishing
            rod in fish_hold and fish_reel (see docs/MAKING_CHARACTERS.md)

    When the whole pack is built (no `only`), every sprite sheet in the folder is deleted
    first; otherwise the old sheet of each clip is deleted before the new one is written. So
    no picture from an earlier look can be left lying in the pack."""
    manifest_path = pack / "character.json"
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"clips": {}}
    # (Where the mouth is, for treats, the face in each fishing clip, kept clear of the rod, and what
    # puts right the hats, the skin and the main colour of the colour variants are set by hand in
    # character.json and kept from it.)
    kept = {key: old[key] for key in ("mouth", "faces", "hats", "hatWidth", "hatUnder", "skin", "mainColour") if key in old}
    if not only:
        for stale in sorted(pack.glob("*.webp")) + sorted(pack.glob("*.webp.import")):
            stale.unlink()
        old = {"clips": {}}
    manifest = {"name": name, "height": old.get("height", target_height), "facing": "right", **kept,
                "removeBackground": False, "clips": {}}
    left, top = view[0], view[1]
    rows_for_sheet, lines = [], []
    for key, (menu, clip, seconds, factor) in clips.items():
        if only and key not in only:
            if key in old.get("clips", {}):
                manifest["clips"][key] = old["clips"][key]
            continue
        d = density * factor
        frames, durations, drawn = build_clip(clip, seconds, FPS, render, d, loops=True, prepare=prepare)
        steps, jolt, where = steadiness(drawn)
        anchor = ((feet[0] - left) * d, (feet[1] - top) * d)
        frames, anchor, edge = crop(frames, anchor)
        if edge:
            print(f"note: {key} reaches the edge of the picture, so something in it is cut off")
        for old_file in pack.glob(f"{key}_*.webp"):
            if re.fullmatch(re.escape(key) + r"_\d+x\d+\.webp", old_file.name):
                old_file.unlink()
                (old_file.parent / (old_file.name + ".import")).unlink(missing_ok=True)
        file, columns, rows = save_sheet(pack / key, frames, quality)
        (pack / (file.name + ".import")).write_text('[remap]\n\nimporter="keep"\n')
        entry = {"file": file.name, "columns": columns, "rows": rows, "count": len(frames),
                 "durations": durations, "anchor": anchor}
        if abs(factor - 1.0) > 1e-6:
            entry["scale"] = round(1.0 / factor, 4)
        if menu:
            entry["name"] = menu
        for point, (ux, uy) in ((points or {}).get(key) or {}).items():
            entry[point] = [round(anchor[0] + (ux - feet[0]) * d, 1), round(anchor[1] + (uy - feet[1]) * d, 1)]
        manifest["clips"][key] = entry
        if key == "idle":
            # The app makes the idle clip, at its tallest, `height` pixels high; the character
            # standing still is to be `target_height` of them.
            standing = rounded(render(standing_pose, d))[..., 3].any(axis=1).sum()
            manifest["height"] = round(target_height * (frames[0].shape[0] - 4) / standing)
        rows_for_sheet.append((key, frames))
        mb = sum(f.shape[0] * f.shape[1] * 4 for f in frames) / 2 ** 20
        line = (f"{file.name}: {len(frames)} frames of {frames[0].shape[1]}x{frames[0].shape[0]}, {sum(durations) / 1000:.2f} s, "
                f"{file.stat().st_size // 1024} KB, {mb:.0f} MB unpacked; biggest step {max(steps) if steps else 0:.2f}, "
                + ("no jolt" if jolt <= 0 else f"JOLT of {jolt:.2f} at frame {where}"))
        print(line)
        lines.append(line)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    if report is not None:
        report.write_text("\n".join(lines) + "\n")
    if sheet is not None and rows_for_sheet:
        cell, per = 220, 10
        page = Image.new("RGBA", (per * cell, len(rows_for_sheet) * cell), (40, 44, 64, 255))
        for r, (_, frames) in enumerate(rows_for_sheet):
            for c in range(per):
                thumb = Image.fromarray(frames[min(len(frames) - 1, c * len(frames) // per)], "RGBA")
                thumb.thumbnail((cell - 6, cell - 6), Image.LANCZOS)
                page.alpha_composite(thumb, (c * cell + (cell - thumb.width) // 2, r * cell + (cell - thumb.height) // 2))
        page.save(sheet)
    return manifest


def strip(render, clip, seconds, moments, density, prepare=None, ground=(58, 62, 92), columns=None):
    """A picture of a clip for checking it: the moments named (in seconds), side by side, with
    the springs run as they are in the real clip."""
    poses = clip_poses(clip, seconds, FPS, prepare, True)
    picked = [poses[min(len(poses) - 1, int(round(t * FPS)))] for t in moments]
    frames = draw_all(render, picked, density)
    frames, _, _ = crop(frames, (0, 0))
    h, w = frames[0].shape[:2]
    columns = columns or len(frames)
    rows = -(-len(frames) // columns)
    page = Image.new("RGBA", (w * columns, h * rows), ground + (255,))
    for i, f in enumerate(frames):
        page.alpha_composite(Image.fromarray(f, "RGBA"), ((i % columns) * w, (i // columns) * h))
    return page.convert("RGB")


# ---------------------------------------------------------------- the picture for the README
SHOWCASE_FONTS = ("/usr/share/fonts/opentype/inter/Inter-Regular.otf", "Inter-Regular.otf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf", "Arial.ttf")


def showcase(path, panels, clips, render, view, feet, standing_pose, prepare=None, tall=300):
    """Draws the picture of a character shown in the README: a moment from each of several
    clips side by side on a floor, each named underneath, like the pictures of the other
    buddies in docs/.

    panels: (label, clip key, the moment to show in seconds, ring colour); a ring colour puts
            the mate on a glowing ring, as for a dance; None gives it a shadow instead, and
            False leaves the floor bare (for a moment when nobody is standing there)
    clips, render, view, feet, standing_pose, prepare: as for build_pack
    tall:   how tall the character standing still is drawn, in pixels
    """
    probe = 0.25
    standing = int(render(standing_pose, probe)[..., 3].any(axis=1).sum()) / probe
    density = tall / standing
    height = tall + 360
    floor = height - 92
    wanted = []
    for label, key, moment, ring in panels:
        _, clip, seconds, _ = clips[key]
        poses = clip_poses(clip, seconds, FPS, prepare, True)
        wanted.append(poses[min(len(poses) - 1, int(round(moment * FPS)))])
    drawn = draw_all(render, wanted, density)
    shown = []
    for (label, key, moment, ring), pose, frame in zip(panels, wanted, drawn):
        img = Image.fromarray(frame, "RGBA")
        shown.append((label, img, img.getbbox(), ring, pose.get("x", 0.0) * density))
    feet_x = (feet[0] - view[0]) * density
    feet_y = (feet[1] - view[1]) * density
    # Room for the pose, and for the ring under its feet (which need not be under its middle).
    widths = [int(max(300, box[2] - box[0] + 60,
                      0 if ring is False else 2 * (abs(feet_x + moved - (box[0] + box[2]) / 2) + 170)))
              for _, _, box, ring, moved in shown]
    page = Image.new("RGBA", (sum(widths), height))
    top, bottom = np.array((27, 29, 58)), np.array((46, 42, 92))
    fade = np.linspace(0.0, 1.0, height)[:, None, None]
    page.paste(Image.fromarray((top + (bottom - top) * fade).repeat(page.width, axis=1).astype(np.uint8), "RGB"))
    font = None
    for name in SHOWCASE_FONTS:
        try:
            font = ImageFont.truetype(name, 18)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default(18)
    x, ss = 0, 4
    for (label, frame, box, ring, moved), width in zip(shown, widths):
        left = x + (width - (box[2] - box[0])) // 2 - box[0]
        under = left + feet_x + moved
        floor_layer = Image.new("RGBA", (width * ss, 120 * ss))
        draw = ImageDraw.Draw(floor_layer)
        cx, cy = (under - x) * ss, 60 * ss

        def ellipse(w, h, **style):
            draw.ellipse((cx - w * ss / 2, cy - h * ss / 2, cx + w * ss / 2, cy + h * ss / 2), **style)
        if ring is None:
            ellipse(210, 38, fill=(14, 12, 34, 150))
        elif ring is not False:
            soft = tuple(int(c + (255 - c) * 0.35) for c in ring)
            ellipse(320, 66, fill=soft + (70,))
            ellipse(214, 44, fill=tuple(int(c * 0.6) for c in ring) + (150,), outline=soft + (200,), width=4 * ss)
        floor_layer = floor_layer.resize((width, 120), Image.LANCZOS)
        page.alpha_composite(floor_layer, (x, floor - 60))
        page.alpha_composite(frame, (int(round(left)), int(round(floor - feet_y))))
        ImageDraw.Draw(page).text((x + 20, height - 40), label, font=font, fill=(255, 255, 255, 255))
        x += width
    page.convert("RGB").save(path, optimize=True)
    print(f"{path}: {page.width}x{page.height}")


# ---------------------------------------------------------------- reading points off a picture
def grid(picture, out, box=None, step=20, zoom=5):
    """Saves an enlargement of a picture (or of the piece `box`: x0, y0, x1, y1) with a grid
    over it, every crossing labelled with its place in the picture. This is how the points of
    an outline are found: enlarge the piece the line runs through and read them off."""
    im = Image.open(picture).convert("RGB")
    x0, y0 = 0, 0
    if box:
        im = im.crop(box)
        x0, y0 = box[0], box[1]
    im = im.resize((im.width * zoom, im.height * zoom), Image.LANCZOS)
    d = ImageDraw.Draw(im, "RGBA")
    font = None
    for name in SHOWCASE_FONTS:
        try:
            font = ImageFont.truetype(name, 10)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default(10)
    xs = list(range(-(-x0 // step) * step, x0 + im.width // zoom + 1, step))
    ys = list(range(-(-y0 // step) * step, y0 + im.height // zoom + 1, step))
    for x in xs:
        d.line([((x - x0) * zoom, 0), ((x - x0) * zoom, im.height)], fill=(0, 140, 255, 90), width=1)
    for y in ys:
        d.line([(0, (y - y0) * zoom), (im.width, (y - y0) * zoom)], fill=(0, 140, 255, 90), width=1)
    if step * zoom >= 56:
        for x in xs:
            for y in ys:
                px, py = (x - x0) * zoom, (y - y0) * zoom
                text = f"{x},{y}"
                d.rectangle((px + 1, py + 1, px + 6 * len(text) + 3, py + 12), fill=(255, 255, 255, 150))
                d.text((px + 2, py + 1), text, fill=(0, 40, 160, 255), font=font)
    im.save(out)
    print(f"{out}: {im.width}x{im.height}")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "grid":
        corners = tuple(int(v) for v in sys.argv[4].split(",")) if len(sys.argv) > 4 else None
        grid(sys.argv[2], sys.argv[3], corners, int(sys.argv[5]) if len(sys.argv) > 5 else 20,
             int(sys.argv[6]) if len(sys.argv) > 6 else 5)
    else:
        print("To read points off a picture, enlarge a piece of it with a labelled grid:\n"
              "    python3 paper_puppet.py grid reference.jpg out.png [x0,y0,x1,y1 [step [zoom]]]\n"
              "The rest of this file is used by a buddy's own _source/make_frames.py.")
