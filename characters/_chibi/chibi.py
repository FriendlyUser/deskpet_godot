"""The drawing kit for Buddy Studio Desktop's chibi buddies (Lark the bard, Rowan the swordsman).

Nothing here starts from a picture: every buddy made with this kit is drawn by its own
make_frames.py out of shapes, the way Kori and Ember are. This file holds what they share:

- shapes (smooth curves through points, ovals, ribbons that swell and thin) and moving them
  about (3x3 matrices);
- a Canvas that draws parts with a dark edge round them and a band of shadow on the side
  away from the light (cel shading), drawn four times larger and averaged down for smooth
  edges;
- faces: big eyes that blink, smile, widen and narrow, mouths, brows, blush;
- an arm in two parts that bends at the elbow, legs that swing and lift, a body that bends
  at the waist and a head that tilts;
- springs that make hair, feathers and scarves trail behind and swing back;
- music notes, sparkles and streaks of wind;
- turning clips (functions of time) into frames, sprite sheets and character.json, as the app
  reads them.

Positions are in units: x = 0 runs up the buddy's middle, y = 0 is the floor and y grows
downwards, as on screen. The folder's name starts with "_", so the app never loads it as a
buddy, and exports leave it out. Needs numpy and pillow.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

# ---------------------------------------------------------------- the sheet
# Set by each buddy's script with `configure` before anything is drawn.

OUT = 1.0                       # saved pixels per unit
SS = 4                          # drawn this many times larger and averaged down
X0, Y0, X1, Y1 = -300, -600, 300, 60
W, H = 600, 660
INK = (52, 34, 48)              # the edge round every part
LINE = 3.2                      # its width, in units


def configure(box, ink, line=3.2, out=1.0, ss=4):
    """Sets the canvas (x0, y0, x1, y1 in units), the edge colour and width."""
    global X0, Y0, X1, Y1, W, H, INK, LINE, OUT, SS
    X0, Y0, X1, Y1 = box
    OUT, SS, INK, LINE = out, ss, tuple(ink), line
    W, H = round((X1 - X0) * OUT), round((Y1 - Y0) * OUT)


# ---------------------------------------------------------------- shapes
# A shape is a run of points close enough together to pass for a curve.

def oval(cx, cy, rx, ry=None, tilt=0.0, n=56):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = np.stack([rx * np.cos(a), (rx if ry is None else ry) * np.sin(a)], 1)
    return move(turn(tilt), pts) + (cx, cy)


def spline(points, closed=True, n=10):
    """A smooth curve through the points (a Catmull-Rom spline)."""
    p = np.asarray(points, float)
    pts = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([p[0], p, p[-1]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out)


def arc(cx, cy, rx, ry, a0, a1, n=24):
    """Part of an oval, from angle a0 to a1 (degrees, clockwise on screen from the right)."""
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


def soften(corners, cuts, n=10):
    """A shape with straight sides, each corner rounded off over `cut` units of its sides."""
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
    w = np.atleast_1d(np.asarray(widths, float))
    if len(w) not in (1, len(p)):
        # a few widths, spread evenly along the line
        w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(w)), w)
    half = np.broadcast_to(w, (len(p),))[:, None] / 2
    along = np.gradient(p, axis=0)
    across = np.stack([-along[:, 1], along[:, 0]], 1) / np.maximum(np.hypot(along[:, 0], along[:, 1]), 1e-9)[:, None]
    return np.concatenate([p + across * half, (p - across * half)[::-1]])


def capsule(a, b, ra, rb=None, n=14):
    """A limb: two round ends, of radius ra at a and rb at b, joined by straight sides."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    d = b - a
    length = max(float(np.hypot(*d)), 1e-6)
    ang = math.atan2(d[1], d[0])
    side = math.asin(max(-1.0, min(1.0, (ra - rb) / length)))
    t_b = np.linspace(ang - math.pi / 2 - side, ang + math.pi / 2 + side, n)
    t_a = np.linspace(ang + math.pi / 2 + side, ang + 3 * math.pi / 2 - side, n)
    return np.concatenate([np.stack([b[0] + rb * np.cos(t_b), b[1] + rb * np.sin(t_b)], 1),
                           np.stack([a[0] + ra * np.cos(t_a), a[1] + ra * np.sin(t_a)], 1)])


def inset(points, by):
    """The same shape, drawn `by` further in all the way round."""
    p = np.asarray(points, float)
    along = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    across = np.stack([-along[:, 1], along[:, 0]], 1)
    across /= np.maximum(np.hypot(across[:, 0], across[:, 1]), 1e-9)[:, None]
    x, y = p[:, 0], p[:, 1]
    clockwise = np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 0
    return p + across * (by if clockwise else -by)


def star(cx, cy, size, angle=0.0, thin=0.2):
    """A four-pointed sparkle."""
    pts = []
    for i in range(16):
        r = size if i % 4 == 0 else (size * thin if i % 2 == 0 else size * thin * 0.75)
        a = math.radians(angle) + i * math.pi / 8
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


def bend(points, root, offset, reach, power=1.6):
    """Moves the points by `offset`, not at all at `root` and more the further they are from
    it, fully at `reach` units away: how hair, feathers and scarf ends are swung."""
    p = np.asarray(points, float)
    d = np.hypot(p[:, 0] - root[0], p[:, 1] - root[1])
    w = np.clip(d / reach, 0, 1.25) ** power
    return p + w[:, None] * np.asarray(offset, float)


# Moving shapes about: a move is a 3x3 matrix, and `a @ b` does b first, then a.

def shift(dx, dy):
    return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], float)


def turn(degrees, about=(0.0, 0.0)):
    """Clockwise on screen, so a positive turn tips the top to the right."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return shift(*about) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float) @ shift(-about[0], -about[1])


def stretch(sx, sy, about=(0.0, 0.0)):
    return shift(*about) @ np.diag([sx, sy, 1.0]) @ shift(-about[0], -about[1])


def move(m, points):
    return np.asarray(points, float) @ m[:2, :2].T + m[:2, 2]


def point(m, p):
    return tuple(move(m, [p])[0])


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def shade(colour, by):
    """A colour made darker (by > 0) or lighter (by < 0)."""
    if by >= 0:
        return mix(colour, (0, 0, 0), by)
    return mix(colour, (255, 255, 255), -by)


def ramp(stops, t):
    """Colours along a run of (position, colour) stops, for an array of positions."""
    t = np.clip(t, stops[0][0], stops[-1][0])
    out = np.zeros(t.shape + (3,), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        u = np.clip((t - a) / max(b - a, 1e-6), 0, 1)[..., None]
        here = ((t >= a) & (t <= b))[..., None]
        out = np.where(here, np.array(ca, np.float32) + (np.array(cb, np.float32) - np.array(ca, np.float32)) * u, out)
    return out


# ---------------------------------------------------------------- drawing

LIGHT = (-5.0, -6.0)    # the cel shadow: each part's shadow is what the part leaves uncovered
                        # when moved this far towards the light (up and to the left)


class Canvas:
    """A sheet to draw on. Everything is drawn hard-edged at SS times the saved size and
    averaged down at the end, which is where the smooth edges come from."""

    def __init__(self):
        self.img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        self.pen = ImageDraw.Draw(self.img)

    @staticmethod
    def px(points):
        return (np.asarray(points, float) - (X0, Y0)) * (OUT * SS)

    @staticmethod
    def _flat(px):
        return np.rint(px).astype(int).flatten().tolist()

    def _box(self, pxs, grow=2):
        """The box round some shapes (in drawn pixels), kept on the sheet, or None."""
        allp = np.concatenate(pxs)
        x0, y0 = np.floor(allp.min(0)).astype(int) - grow
        x1, y1 = np.ceil(allp.max(0)).astype(int) + grow
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, self.img.width), min(y1, self.img.height)
        return None if x1 <= x0 or y1 <= y0 else (int(x0), int(y0), int(x1), int(y1))

    def _mask(self, pxs, box, value=255):
        m = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
        d = ImageDraw.Draw(m)
        for s in pxs:
            if len(s) >= 3:
                d.polygon(self._flat(s - box[:2]), fill=value)
        return m

    def fill(self, points, colour):
        if len(points) >= 3:
            self.pen.polygon(self._flat(self.px(points)), fill=colour)

    def part(self, shapes, colour, line=None, shadow=None, light=LIGHT, edge=None):
        """Shapes that belong together, drawn as one: a dark edge round the lot (none where
        they overlap), filled with `colour`, with a band of `shadow` on the side away from
        the light."""
        line = LINE if line is None else line
        pxs = [self.px(s) for s in shapes if len(s) >= 3]
        if not pxs:
            return
        for s in pxs:
            self.pen.polygon(self._flat(s), fill=edge or INK)
        inner = [inset(s, line * OUT * SS) for s in pxs]
        for s in inner:
            self.pen.polygon(self._flat(s), fill=colour)
        if shadow is not None:
            off = np.array(light) * OUT * SS
            box = self._box(inner)
            if box:
                lit = self._mask([s + off for s in inner], box)
                m = ImageChops.subtract(self._mask(inner, box), lit)
                self._paint(m, box, shadow)

    def _paint(self, mask, box, colour, alpha=1.0):
        if alpha < 1.0:
            mask = mask.point(lambda v: int(v * alpha))
        layer = Image.new("RGBA", mask.size, tuple(colour[:3]) + (255,))
        layer.putalpha(mask)
        self.img.alpha_composite(layer, box[:2])

    def over(self, shapes, colour, alpha=1.0, clip=None):
        """Shapes laid over what is there, `alpha` see-through, kept inside the `clip` shapes
        (if any): shading, highlights, blush."""
        pxs = [self.px(s) for s in shapes if len(s) >= 3]
        if not pxs:
            return
        box = self._box(pxs)
        if not box:
            return
        m = self._mask(pxs, box)
        if clip is not None:
            m = ImageChops.multiply(m, self._mask([self.px(s) for s in clip], box))
        self._paint(m, box, colour, alpha)

    def shaded(self, points, colour_at, clip=None):
        """A shape filled with colour that changes across it: colour_at(x, y) gets arrays of
        positions in units and gives back an array of colours."""
        px = self.px(points)
        box = self._box([px])
        if not box:
            return
        m = self._mask([px], box)
        if clip is not None:
            m = ImageChops.multiply(m, self._mask([self.px(s) for s in clip], box))
        yy, xx = np.mgrid[box[1]:box[3], box[0]:box[2]].astype(np.float32)
        rgb = colour_at(xx / (OUT * SS) + X0, yy / (OUT * SS) + Y0)
        tile = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full(xx.shape, 255, np.float32)]).astype(np.uint8), "RGBA")
        tile.putalpha(m)
        self.img.alpha_composite(tile, box[:2])

    def stroke(self, points, width, colour=None, alpha=1.0):
        """A line of even width with round ends."""
        colour = INK if colour is None else colour
        px = [tuple(p) for p in np.rint(self.px(points)).astype(int).tolist()]
        w = max(1, round(width * OUT * SS))
        if alpha >= 1.0:
            self.pen.line(px, fill=colour, width=w, joint="curve")
            for x, y in (px[0], px[-1]):
                self.pen.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=colour)
            return
        box = self._box([np.array(px, float)], grow=w)
        if not box:
            return
        m = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
        d = ImageDraw.Draw(m)
        local = [(x - box[0], y - box[1]) for x, y in px]
        d.line(local, fill=255, width=w, joint="curve")
        for x, y in (local[0], local[-1]):
            d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)
        self._paint(m, box, colour, alpha)

    def taper(self, points, w0, w1, colour=None, mid=None):
        """A stroke that goes from w0 wide to w1 (through `mid` in the middle, if given)."""
        n = len(points)
        if mid is None:
            widths = np.linspace(w0, w1, n)
        else:
            u = np.linspace(0, 1, n)
            widths = np.where(u < 0.5, w0 + (mid - w0) * u * 2, mid + (w1 - mid) * (u - 0.5) * 2)
        self.fill(ribbon(points, widths), INK if colour is None else colour)

    def glow(self, shape, colour, blur, opacity):
        """A soft light: the shape blurred `blur` units all round its edge."""
        small = Image.new("L", (W, H), 0)
        ImageDraw.Draw(small).polygon(self._flat(self.px(shape) / SS), fill=int(255 * opacity))
        small = small.filter(ImageFilter.GaussianBlur(blur * OUT))
        small = small.point(lambda v: 0 if v < 10 else round((v - 10) * 255 / 245))
        light = Image.new("RGBA", self.img.size, tuple(colour) + (255,))
        light.putalpha(small.resize(self.img.size, Image.BILINEAR))
        self.img.alpha_composite(light)

    def layer(self, paint, alpha):
        """Runs paint(canvas) on a sheet of its own and lays it over this one, `alpha`
        see-through: for whole parts that fade in and out."""
        sheet = Canvas()
        paint(sheet)
        if alpha < 1.0:
            a = sheet.img.getchannel("A").point(lambda v: int(v * alpha))
            sheet.img.putalpha(a)
        self.img.alpha_composite(sheet.img)

    def finish(self):
        """The drawing at its saved size, as an array."""
        return np.asarray(self.img.convert("RGBa").reduce(SS).convert("RGBA"))


# ---------------------------------------------------------------- faces

class Face:
    """Where a face's features are, and their colours, in the head's own units (the head's
    middle is (0, 0)). Drawn by `draw_face`."""

    def __init__(self, **kw):
        self.eye_x, self.eye_y = 37.0, 22.0        # the right eye's middle (the left one mirrors it)
        self.eye_rx, self.eye_ry = 18.0, 24.0
        self.turned = 4.0                           # how far the features sit towards the way the buddy faces
        self.mouth_y = 58.0
        self.brow_y = -16.0
        self.blush = (56.0, 46.0, 14.0, 7.0)        # x, y, rx, ry
        self.skin = (255, 225, 205)
        self.iris = ((40, 80, 160), (110, 180, 240))  # top and bottom of the iris
        self.pupil = (20, 26, 60)
        self.lash = INK
        self.mouth_in = (150, 40, 52)
        self.tongue = (240, 120, 130)
        self.cheek = (255, 120, 130)
        self.brow = INK
        self.__dict__.update(kw)


def _eye_outline(f, cx, cy, s=1.0):
    return oval(cx, cy, f.eye_rx * s, f.eye_ry * s, n=48)


def draw_eye(c, m, f, side, state, look):
    """One eye (side -1 is the one on the left of the picture). `state` is "open", "wide",
    "happy", "closed", "narrow", "wink", or a number from 0 (open) to 1 (shut)."""
    cx = side * f.eye_x + f.turned
    cy = f.eye_y
    rx, ry = f.eye_rx, f.eye_ry
    if state in ("happy", "wink"):
        # ^ : a tapered stroke bowed upwards, its ends flicking down
        pts = spline([(cx - rx * 1.05, cy + 6), (cx - rx * 0.5, cy - 7), (cx, cy - 10), (cx + rx * 0.5, cy - 7),
                      (cx + rx * 1.05, cy + 6)], closed=False, n=8)
        c.fill(move(m, ribbon(pts, np.concatenate([np.linspace(2.0, 6.5, len(pts) // 2),
                                                   np.linspace(6.5, 2.0, len(pts) - len(pts) // 2)]))), f.lash)
        return
    if state == "closed":
        # a soft u, as in sleep
        pts = spline([(cx - rx * 1.05, cy - 2), (cx - rx * 0.5, cy + 6), (cx, cy + 8), (cx + rx * 0.5, cy + 6),
                      (cx + rx * 1.05, cy - 2)], closed=False, n=8)
        c.fill(move(m, ribbon(pts, np.concatenate([np.linspace(2.0, 5.0, len(pts) // 2),
                                                   np.linspace(5.0, 2.0, len(pts) - len(pts) // 2)]))), f.lash)
        c.taper(move(m, [(cx + side * rx * 0.95, cy + 1), (cx + side * rx * 1.35, cy - 3)]), 3.0, 1.0, f.lash)
        return
    shut = 0.0
    wide = state == "wide"
    narrow = state == "narrow"
    if isinstance(state, (int, float)):
        shut = float(state)
    if narrow:
        shut = 0.42
    if shut >= 0.97:
        draw_eye(c, m, f, side, "closed", look)
        return
    s = 1.08 if wide else 1.0
    lx, ly = look
    white = _eye_outline(f, cx, cy, s)
    lid_y = cy - ry * s + 2 * ry * s * shut          # the upper lid comes down
    keep = np.array([(cx - 60, lid_y), (cx + 60, lid_y), (cx + 60, cy + 60), (cx - 60, cy + 60)])
    if narrow:
        # a flatter lid, lower at the inner corner: determined
        tilt = 5.0 * side
        keep = np.array([(cx - 60, lid_y + tilt * 2.4), (cx + 60, lid_y - tilt * 2.4), (cx + 60, cy + 60), (cx - 60, cy + 60)])
    eye = [move(m, white)]
    clip = [move(m, keep)] if shut > 0 else None
    c.over(eye, (255, 255, 255), clip=clip)
    # the iris: dark at the top under the lash, light at the bottom
    irx, iry = rx * (0.78 if wide else 0.86), ry * (0.80 if wide else 0.90)
    icx, icy = cx + lx * 0.25 * rx + side * 0.5, cy + 2.0 + ly * 0.2 * ry
    iris = move(m, oval(icx, icy, irx, iry, n=44))
    top_y, bottom_y = point(m, (icx, icy - iry))[1], point(m, (icx, icy + iry))[1]
    a, b = f.iris

    def iris_colour(x, y):
        u = (y - top_y) / max(bottom_y - top_y, 1e-6)
        return ramp([(0.0, shade(a, 0.35)), (0.35, a), (0.85, b), (1.0, shade(b, -0.2))], u)

    c.shaded(iris, iris_colour, clip=[move(m, white)] + ([] if clip is None else []))
    if clip is not None:
        # cover what the lid hides again
        c.over([move(m, white)], (255, 255, 255), clip=None, alpha=0.0)
    prx, pry = irx * (0.36 if wide else 0.46), iry * (0.40 if wide else 0.50)
    c.over([move(m, oval(icx, icy + 1, prx, pry, n=28))], f.pupil, clip=[move(m, white)])
    # a lighter rim low in the iris, and the shine
    c.over([move(m, arc(icx, icy, irx * 0.72, iry * 0.72, 20, 160, n=16).tolist()
                     + arc(icx, icy, irx * 0.5, iry * 0.55, 160, 20, n=16).tolist())],
           shade(b, -0.35), alpha=0.6, clip=[move(m, white)])
    c.over([move(m, oval(icx - irx * 0.38, icy - iry * 0.42, irx * 0.36, iry * 0.26, tilt=-20, n=24))], (255, 255, 255))
    c.over([move(m, oval(icx + irx * 0.42, icy + iry * 0.38, irx * 0.15, iry * 0.12, n=16))], (255, 255, 255))
    if wide:
        c.over([move(m, oval(icx + irx * 0.1, icy - iry * 0.05, irx * 0.12, iry * 0.1, n=12))], (255, 255, 255), alpha=0.9)
    if shut > 0:
        # skin over whatever is above the lid
        above = np.array([(cx - rx * 1.6, cy - ry * 2.2), (cx + rx * 1.6, cy - ry * 2.2), (cx + rx * 1.6, lid_y), (cx - rx * 1.6, lid_y)])
        if narrow:
            above = np.array([(cx - rx * 1.6, cy - ry * 2.2), (cx + rx * 1.6, cy - ry * 2.2),
                              (cx + rx * 1.6, lid_y - 5.0 * side * 2.4 * 1.6), (cx - rx * 1.6, lid_y + 5.0 * side * 2.4 * 1.6)])
        c.over([move(m, above)], f.skin, clip=[move(m, oval(cx, cy, rx * s * 1.12, ry * s * 1.06))])
    # the upper lash: thick, following the top of the eye (or the lid), flicking out at the
    # outer corner
    if shut > 0:
        if narrow:
            y_in, y_out = lid_y + 5.0 * side * 2.4 * (-side), lid_y - 5.0 * side * 2.4 * (-side)
            lash = [(cx - side * rx * 1.05, lid_y + 6.0), (cx, lid_y + 0.5), (cx + side * rx * 1.08, lid_y - 3.0)]
        else:
            half = math.sqrt(max(0.0, 1 - ((lid_y - cy) / (ry * s)) ** 2))
            lash = [(cx - side * rx * s * max(half, 0.6) * 1.02, lid_y + 2), (cx, lid_y - 1.5 * (1 - shut)),
                    (cx + side * rx * s * max(half, 0.6) * 1.02, lid_y + 1)]
        pts = spline(lash, closed=False, n=8)
    else:
        pts = arc(cx, cy, rx * s * 1.02, ry * s * 1.02, 200 if side > 0 else -20, 340 if side > 0 else -160, n=18)
        if side < 0:
            pts = pts[::-1]
        # (now running from the inner corner to the outer one)
        pts = pts if side > 0 else pts
    inner_to_outer = pts if (pts[-1][0] - pts[0][0]) * side > 0 else pts[::-1]
    c.fill(move(m, ribbon(inner_to_outer, np.linspace(3.0, 7.5, len(inner_to_outer)))), f.lash)
    tip = inner_to_outer[-1]
    c.taper(move(m, [tip, (tip[0] + side * 6.5, tip[1] - 5.5)]), 5.0, 1.2, f.lash)
    if shut < 0.5 and not narrow:
        # the lower lash, short and thin
        lower = arc(cx, cy, rx * s * 0.9, ry * s * 0.98, 55 if side > 0 else 125, 25 if side > 0 else 155, n=6)
        c.taper(move(m, lower), 1.2, 2.4, f.lash)


def draw_mouth(c, m, f, mouth, open_=1.0):
    """The mouth: "smile", "grin", "open", "sing", "o", "shout", "firm", "cat", "smirk",
    "wobble"."""
    x, y = f.turned * 0.8, f.mouth_y
    if mouth == "smile":
        c.taper(move(m, spline([(x - 9, y - 2), (x - 4, y + 3), (x + 4, y + 3), (x + 9, y - 2)], closed=False, n=6)), 2.2, 2.2, f.lash, mid=3.2)
    elif mouth == "firm":
        c.taper(move(m, [(x - 7, y + 1), (x, y), (x + 7, y + 1)]), 2.0, 2.0, f.lash, mid=3.0)
    elif mouth == "smirk":
        c.taper(move(m, spline([(x - 7, y + 1), (x, y + 2), (x + 6, y - 1), (x + 9, y - 4)], closed=False, n=6)), 2.0, 2.0, f.lash, mid=3.0)
    elif mouth == "cat":
        pts = [(x - 10, y - 1), (x - 5, y + 4), (x, y), (x + 5, y + 4), (x + 10, y - 1)]
        c.taper(move(m, spline(pts, closed=False, n=5)), 2.0, 2.0, f.lash, mid=2.8)
    elif mouth == "wobble":
        pts = [(x - 10, y + 2), (x - 5, y - 1), (x, y + 2), (x + 5, y - 1), (x + 10, y + 2)]
        c.taper(move(m, spline(pts, closed=False, n=5)), 2.0, 2.0, f.lash, mid=2.6)
    else:
        if mouth == "o":
            shape = oval(x, y + 2, 5.5, 6.5 * open_)
        elif mouth == "sing":
            shape = spline([(x - 9, y - 4), (x, y - 6), (x + 9, y - 4), (x + 7, y + 8 * open_), (x, y + 12 * open_),
                            (x - 7, y + 8 * open_)], n=8)
        elif mouth == "shout":
            shape = spline([(x - 15, y - 6), (x + 15, y - 6), (x + 10, y + 12 * open_), (x, y + 16 * open_), (x - 10, y + 12 * open_)], n=8)
        elif mouth == "grin":
            shape = spline([(x - 15, y - 4), (x, y - 3), (x + 15, y - 4), (x + 9, y + 7 * open_), (x, y + 10 * open_), (x - 9, y + 7 * open_)], n=8)
        else:  # "open": a D, flat on top
            shape = spline([(x - 12, y - 4), (x, y - 3.5), (x + 12, y - 4), (x + 7, y + 7 * open_), (x, y + 10 * open_), (x - 7, y + 7 * open_)], n=8)
        c.part([move(m, shape)], f.mouth_in, line=2.2)
        inner = move(m, inset(shape, 2.0))
        if mouth != "o":
            c.over([move(m, oval(x + 1, y + 10 * open_, 9, 6 * open_))], f.tongue, clip=[inner])
        if mouth in ("grin", "shout"):
            c.over([move(m, [(x - 16, y - 8), (x + 16, y - 8), (x + 16, y - 1), (x - 16, y - 1)])], (255, 255, 255), clip=[inner])


def draw_brows(c, m, f, brows):
    """"soft", "up" (surprised), "frown" (determined), "worried", or None for none."""
    if not brows:
        return
    for side in (-1, 1):
        cx = side * f.eye_x + f.turned
        y = f.brow_y
        if brows == "up":
            pts = [(cx - side * 11, y - 4), (cx, y - 9), (cx + side * 11, y - 5)]
        elif brows == "frown":
            pts = [(cx - side * 13, y + 7), (cx, y + 1), (cx + side * 12, y - 4)]
        elif brows == "worried":
            pts = [(cx - side * 12, y - 3), (cx, y - 1), (cx + side * 11, y + 4)]
        else:
            pts = [(cx - side * 11, y + 1), (cx, y - 2.5), (cx + side * 11, y)]
        inner_to_outer = pts if side > 0 else pts
        c.taper(move(m, spline(inner_to_outer, closed=False, n=5)), 4.2, 1.6, f.brow)


def draw_blush(c, m, f, amount=1.0, lines=True):
    if amount <= 0:
        return
    bx, by, rx, ry = f.blush
    for side in (-1, 1):
        x = side * bx + f.turned * 0.6
        c.over([move(m, oval(x, by, rx, ry, n=28))], f.cheek, alpha=0.38 * amount)
        if lines and amount > 0.5:
            for k in (-1, 0, 1):
                c.stroke(move(m, [(x + k * 6 - 2, by + 3), (x + k * 6 + 2, by - 3)]), 1.3, shade(f.cheek, 0.15), alpha=0.65 * amount)


# ---------------------------------------------------------------- limbs

def arm_points(shoulder, side, raise_, elbow, upper, fore):
    """Where the elbow and the hand are, for an arm hanging from `shoulder` on `side` (-1 left
    of the picture, 1 right). `raise_` is degrees from hanging straight down: 90 holds the
    upper arm out level, 180 straight up, and below 0 it crosses in front of the body.
    `elbow` bends the forearm further the same way."""
    a = math.radians(raise_)
    b = math.radians(raise_ + elbow)
    e = (shoulder[0] + side * upper * math.sin(a), shoulder[1] + upper * math.cos(a))
    h = (e[0] + side * fore * math.sin(b), e[1] + fore * math.cos(b))
    return e, h


def reach(shoulder, target, upper, fore, bend_side):
    """Where the elbow goes for the hand to reach `target` (or get as near as it can), the
    elbow bending to one side (`bend_side` 1) or the other (-1). Returns elbow, hand."""
    sx, sy = shoulder
    tx, ty = target
    d = math.hypot(tx - sx, ty - sy)
    d_ok = min(max(d, abs(upper - fore) + 1e-3), upper + fore - 1e-3)
    a = math.atan2(ty - sy, tx - sx)
    cos_s = (upper * upper + d_ok * d_ok - fore * fore) / (2 * upper * d_ok)
    s = math.acos(max(-1.0, min(1.0, cos_s)))
    e_a = a + bend_side * s
    elbow = (sx + upper * math.cos(e_a), sy + upper * math.sin(e_a))
    ex, ey = tx - elbow[0], ty - elbow[1]
    el = max(math.hypot(ex, ey), 1e-6)
    hand = (elbow[0] + ex / el * fore, elbow[1] + ey / el * fore)
    return elbow, hand


# ---------------------------------------------------------------- effects

def note_shape(x, y, size, beamed=False):
    """A music note (or two beamed together) with its head at (x, y): shapes for its head(s),
    stem(s) and flag/beam."""
    shapes = []
    heads = [(x, y)] if not beamed else [(x - size * 0.75, y + size * 0.15), (x + size * 0.75, y - size * 0.15)]
    for hx, hy in heads:
        shapes.append(oval(hx, hy, size * 0.42, size * 0.3, tilt=-22, n=20))
        shapes.append(soften([(hx + size * 0.30, hy - size * 0.05), (hx + size * 0.42, hy - size * 0.05),
                              (hx + size * 0.42, hy - size * 1.45), (hx + size * 0.30, hy - size * 1.45)], 1.5, n=3))
    if beamed:
        (ax, ay), (bx, by) = heads
        shapes.append([(ax + size * 0.30, ay - size * 1.45), (bx + size * 0.42, by - size * 1.45),
                       (bx + size * 0.42, by - size * 1.15), (ax + size * 0.30, ay - size * 1.15)])
    else:
        fx, fy = x + size * 0.42, y - size * 1.45
        shapes.append(spline([(fx - 0.5, fy), (fx + size * 0.45, fy + size * 0.35), (fx + size * 0.55, fy + size * 0.75),
                              (fx + size * 0.3, fy + size * 0.95), (fx + size * 0.38, fy + size * 0.62), (fx - 0.5, fy + size * 0.45)], n=4))
    return shapes


def draw_fx(c, fx):
    """Effects in canvas units: ("note", x, y, size, colour, alpha, beamed),
    ("spark", x, y, size, angle, colour, alpha), ("streak", points, width, colour, alpha),
    ("puff", x, y, r, alpha)."""
    for f in fx:
        kind = f[0]
        if kind == "note":
            _, x, y, size, colour, alpha, beamed = f
            if alpha <= 0.02:
                continue
            shapes = note_shape(x, y, size, beamed)
            c.layer(lambda s, shapes=shapes, colour=colour: s.part(shapes, colour, line=1.8,
                                                                     edge=shade(colour, 0.55)), alpha)
        elif kind == "spark":
            _, x, y, size, angle, colour, alpha = f
            if size <= 0.5 or alpha <= 0.02:
                continue
            c.over([oval(x, y, size * 0.6, size * 0.6, n=16)], colour, alpha=0.25 * alpha)
            c.over([star(x, y, size, angle)], colour, alpha=alpha)
            c.over([star(x, y, size * 0.5, angle, thin=0.25)], (255, 255, 255), alpha=alpha)
        elif kind == "streak":
            _, pts, width, colour, alpha = f
            if alpha <= 0.02 or len(pts) < 2:
                continue
            n = len(pts)
            widths = width * np.sin(np.linspace(0.15, math.pi - 0.15, n)) ** 0.8
            c.over([ribbon(pts, widths)], colour, alpha=alpha)
        elif kind == "bubble":
            # a sleepy bubble: see-through, with a shine
            _, x, y, r, alpha = f
            if r <= 0.5 or alpha <= 0.02:
                continue
            c.over([oval(x, y, r, r * 0.94)], (196, 226, 255), alpha=0.45 * alpha)
            c.stroke(arc(x, y, r, r * 0.94, 0, 360, n=40), 1.6, (120, 170, 220), alpha=0.8 * alpha)
            c.over([oval(x - r * 0.35, y - r * 0.38, r * 0.26, r * 0.16, tilt=-30)], (255, 255, 255), alpha=0.9 * alpha)
        elif kind == "puff":
            _, x, y, r, alpha = f
            if alpha <= 0.02:
                continue
            blob = spline([(x - r, y), (x - r * 0.6, y - r * 0.8), (x, y - r * 1.05), (x + r * 0.6, y - r * 0.8),
                           (x + r, y), (x, y + r * 0.3)], n=6)
            c.over([blob], (236, 232, 240), alpha=alpha)


def notes_rising(t, loop, count, x, y, rise=120, drift=30, size=15.0, colours=((255, 210, 90),), seed=0.0, every=None):
    """Music notes floating up from (x, y) and fading, `count` of them in each loop."""
    out = []
    for k in range(count):
        u = ((t / loop) + k / count + seed) % 1
        sway = drift * math.sin(2 * math.pi * (u * 0.9 + k * 0.41 + seed))
        a = math.sin(math.pi * min(1.0, u * 1.1)) ** 0.7
        out.append(("note", round(x + sway + 14 * (k % 3 - 1), 1), round(y - rise * u, 1),
                    round(size * (0.75 + 0.35 * math.sin(math.pi * u)), 1), colours[k % len(colours)],
                    round(a, 2), k % 3 == 2))
    return tuple(out)


def burst(t, start, length, centre, spread, count=8, size=12.0, seed=0.0, colours=((255, 236, 150),)):
    """A burst of sparkles thrown out from a point, growing and fading."""
    u = (t - start) / length
    if not 0 <= u <= 1:
        return ()
    out = []
    for i in range(count):
        a = 2 * math.pi * (i / count) + seed
        r = spread * (0.3 + 0.7 * u ** 0.55) * (0.8 + 0.2 * math.sin(3.1 * i + seed))
        s = size * math.sin(math.pi * min(1.0, u * 1.25)) * (0.7 + 0.3 * math.cos(2.3 * i))
        x, y = centre[0] + r * math.cos(a), centre[1] + r * math.sin(a) + 20 * u * u
        out.append(("spark", round(x, 1), round(y, 1), round(s, 1), round(30 * u + 15 * i), colours[i % len(colours)], 1.0))
    return tuple(out)


# ---------------------------------------------------------------- time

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
    for until, lids in ((0.04, 0.55), (0.12, 1.0), (0.18, 0.6)):
        if at <= t < at + until:
            return (lids, lids)
    return None


def beat_wave(t, beat, phase=0.0):
    """-1..1, one swing a beat."""
    return math.sin(2 * math.pi * (t / beat + phase))


def kick(t, beat, sharp=6.0):
    """A quick rise at each beat that falls away before the next: 1 on the beat."""
    u = (t / beat) % 1.0
    return math.exp(-sharp * u)


# ---------------------------------------------------------------- springs

def spring(track, step, hz, damping, push, loops=3):
    """How far a trailing tip (hair, a feather, a scarf end) is left behind by `track`, the
    positions of what it hangs from: a damped spring pushed by the acceleration of its root.
    Run round the loop a few times so the clip loops seamlessly. Returns (n, 2) offsets."""
    track = np.asarray(track, float)
    n = len(track)
    blur = np.exp(-0.5 * (np.arange(-24, 25) * step / 0.012) ** 2)
    blur /= blur.sum()
    acc = (np.roll(track, -1, 0) - 2 * track + np.roll(track, 1, 0)) / step ** 2
    acc = np.stack([np.convolve(np.tile(acc[:, k], 3), blur, "same")[n:2 * n] for k in range(2)], 1)
    omega = 2 * math.pi * hz
    pos, vel = np.zeros(2), np.zeros(2)
    out = np.zeros((n, 2))
    for _ in range(loops):
        for i in range(n):
            a = -omega * omega * pos - 2 * damping * omega * vel - acc[i] * push
            vel = vel + a * step
            pos = pos + vel * step
            out[i] = pos
    return out


def animate(clip, seconds, fps, defaults, springs=(), step=1 / 500):
    """Samples clip(t) through one turn of the loop, runs the springs, and returns the frames
    as (pose, milliseconds). `springs` is a list of (key, anchor(pose) -> (x, y), hz, damping,
    push, limit): each sets pose[key] to the (dx, dy) its tip is left behind by, kept within
    `limit` units."""
    n = int(round(seconds / step))
    poses = [{**defaults, **clip(i * step), "tick": i * step, "loop": seconds} for i in range(n)]
    results = {}
    for key, anchor, hz, damping, push, limit in springs:
        track = np.array([anchor(p) for p in poses])
        off = spring(track, step, hz, damping, push)
        length = np.hypot(off[:, 0], off[:, 1])
        scale = np.where(length > limit, limit / np.maximum(length, 1e-9), 1.0)
        results[key] = off * scale[:, None]
    every = int(round(1 / fps / step))
    assert abs(every * step - 1 / fps) < 1e-9, "the frame rate has to divide the sampling rate, or the loop drifts"
    frames, ms = [], round(1000 / fps)
    for i in range(0, n, every):
        pose = dict(poses[i])
        for key, off in results.items():
            base = pose.get(key, (0.0, 0.0))
            pose[key] = (round(float(off[i, 0]) + base[0], 2), round(float(off[i, 1]) + base[1], 2))
        frames.append((pose, ms))
    return frames


# ---------------------------------------------------------------- the pack

SHEET_COLUMNS = 10


def save_clip(pack, stem, images):
    """Saves a clip's frames as one sprite sheet with the grid size in its name
    (idle_10x6.webp). Returns the file name and the grid. WebP keeps soft shading small; its
    transparency is exact."""
    columns = min(len(images), SHEET_COLUMNS)
    rows = -(-len(images) // columns)
    w, h = images[0].size
    sheet = Image.new("RGBA", (columns * w, rows * h), (0, 0, 0, 0))
    for i, im in enumerate(images):
        sheet.paste(im, ((i % columns) * w, (i // columns) * h))
    file = f"{stem}_{columns}x{rows}.webp"
    sheet.save(pack / file, lossless=False, quality=90, alpha_quality=100, method=6, exact=False)
    return file, columns, rows


def save_import_files(pack):
    """A .import file next to every picture telling Godot to keep it as it is (the app reads
    the pictures itself)."""
    for picture in sorted(f for f in pack.iterdir() if f.suffix in (".png", ".webp")):
        (pack / (picture.name + ".import")).write_text('[remap]\n\nimporter="keep"\n')


def build(clips, key, render, defaults, springs, frames_per_render=1):
    """Renders one clip: its frames cropped to what they use, their timings, and where the
    feet are in the cropped frames."""
    _, _, clip, seconds, fps = clips[key]
    timeline = animate(clip, seconds, fps, defaults, springs)
    images = [render(pose) for pose, _ in timeline]
    used = np.max([im[..., 3] for im in images], axis=0) > 0
    ys, xs = np.nonzero(used.any(axis=1))[0], np.nonzero(used.any(axis=0))[0]
    assert xs[0] > 0 and ys[0] > 0 and xs[-1] < W - 1 and ys[-1] < H - 1, f"{key} runs off the canvas"
    x0, y0, x1, y1 = max(xs[0] - 2, 0), max(ys[0] - 2, 0), xs[-1] + 3, ys[-1] + 3
    anchor = [round(-X0 * OUT - x0, 1), round(-Y0 * OUT - y0, 1)]
    return [Image.fromarray(im[y0:y1, x0:x1], "RGBA") for im in images], [ms for _, ms in timeline], anchor


def make_pack(pack, here, name, height, clips, render, defaults, springs, standing_pose=None):
    """Builds the clips named on the command line (all of them, with none) into `pack`, and
    writes character.json. `height` is how tall the buddy is shown standing, in pixels at
    100%; the idle clip's frames include what reaches above the head (a hat's feather...),
    so the app's height is worked out from the buddy itself. --sheet also saves sheet.png,
    every frame on one page; --still saves still.png, one frame of each clip."""
    manifest = {"name": name, "height": height, "facing": "right", "removeBackground": False, "clips": {}}
    standing = render({**defaults, **(standing_pose or {})})[..., 3].any(axis=1).sum()
    rows, pixels = [], 0
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    old = json.loads((pack / "character.json").read_text()) if (pack / "character.json").exists() else {"clips": {}}
    stills = []
    for key, (file, label, *_) in clips.items():
        if only and key not in only:
            if key in old["clips"]:
                manifest["clips"][key] = old["clips"][key]
            continue
        images, durations, anchor = build(clips, key, render, defaults, springs)
        file, columns, grid_rows = save_clip(pack, file, images)
        entry = {"file": file, "columns": columns, "rows": grid_rows, "count": len(images), "durations": durations,
                 "anchor": anchor}
        if label:
            entry["name"] = label
        manifest["clips"][key] = entry
        if key == "idle":
            manifest["height"] = round(height * (images[0].height - 4) / standing)
        rows.append(images)
        stills.append(images[len(images) // 3])
        pixels += len(images) * images[0].width * images[0].height
        print(f"{file}: {len(images)} frames of {images[0].width}x{images[0].height}, {sum(durations) / 1000:.2f}s, "
              f"{(pack / file).stat().st_size // 1024} KB", flush=True)
    print(f"these clips: {sum(len(r) for r in rows)} frames, {pixels * 4 / 2 ** 20:.0f} MB once the app has unpacked them")
    if only and "idle" not in only:
        manifest["height"] = old.get("height", manifest["height"])
    (pack / "character.json").write_text(json.dumps(manifest, indent=2) + "\n")
    written = {clip["file"] for clip in manifest["clips"].values()}
    for stray in sorted(f.name for f in pack.iterdir() if f.suffix in (".webp", ".png", ".gif") and f.name not in written):
        print(f"note: {stray} was not written by this run; the app will load it as a clip of its own")
    save_import_files(pack)
    if "--sheet" in sys.argv:
        cell, cols = 120, 24
        lines = sum(-(-len(r) // cols) for r in rows)
        sheet, line = Image.new("RGBA", (cols * cell, max(lines, 1) * cell), (40, 44, 64, 255)), 0
        for images in rows:
            for i, im in enumerate(images):
                t = im.copy()
                t.thumbnail((cell - 4, cell - 4), Image.LANCZOS)
                sheet.alpha_composite(t, ((i % cols) * cell + (cell - t.width) // 2,
                                          (line + i // cols) * cell + (cell - t.height) // 2))
            line += -(-len(images) // cols)
        sheet.save(here / "sheet.png")
    if "--still" in sys.argv and stills:
        h = max(s.height for s in stills)
        board = Image.new("RGBA", (sum(s.width for s in stills) + 20 * len(stills), h + 20), (44, 48, 72, 255))
        x = 10
        for s in stills:
            board.alpha_composite(s, (x, 10 + h - s.height))
            x += s.width + 20
        board.save(here / "still.png")
