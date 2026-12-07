"""The pictures pinned up in the loft: drawn here, by code, and kept as .png files.

    pictures.made("earth")      the path of the picture, drawn now if it is not there yet
    pictures.made_sheet()       all six side by side on one sheet, to look at

NAMES says which there are, and what each shows.

They are a child's crayon drawings, done in the colony five thousand years ago and pinned up
ever since: wobbly lines, crayon that catches on the grain of the paper and fills a shape
unevenly, a little over its edges; paper gone yellow and brown at its edges, creased where it
was folded, a corner torn away, and a drawing pin at the top. No writing on them. Each is
drawn the same every time (its own fixed seed), and drawn again only when this file changes:
its name carries a mark of this file's text.
"""
import hashlib
import math
from pathlib import Path

import numpy as np

BUILD = Path(__file__).resolve().parents[1] / ".build" / "pao" / "pictures"

NAMES = {
    "earth": "the Earth, blue and green, as a child would draw it",
    "bamboo": "bamboo growing, green, under a sun",
    "panda_helmet": "a panda with a round helmet on its head",
    "pod": "the escape pod, with an arrow from the Moon to the Earth",
    "seed": "a seed in a jar, and the bamboo it will be",
    "keepers": "the dome's last keepers, side by side",
    "plan": "their plan for him: the panda in his helmet with a green shoot, a dotted line to the pod, the Earth above",
}

W, H = 900, 680                     # how big a drawing is drawn, in pixels

# A child's box of crayons, as amounts of red, green and blue (0 to 1).
BLACK = (0.12, 0.11, 0.13)
GREY = (0.56, 0.56, 0.58)
DARK_GREY = (0.33, 0.33, 0.36)
WHITE = (0.99, 0.99, 0.97)
BLUE = (0.16, 0.36, 0.82)
SKY = (0.45, 0.70, 0.95)
NAVY = (0.12, 0.16, 0.42)
GREEN = (0.22, 0.66, 0.22)
DARK_GREEN = (0.07, 0.40, 0.13)
YELLOW = (0.99, 0.85, 0.12)
ORANGE = (0.98, 0.52, 0.10)
RED = (0.88, 0.17, 0.14)
BROWN = (0.52, 0.32, 0.16)
TAN = (0.86, 0.68, 0.42)
PINK = (0.96, 0.56, 0.64)
PURPLE = (0.55, 0.38, 0.78)
PENCIL = (0.38, 0.38, 0.42)


def made(name, wide=W, high=H):
    """The path of a picture, by its name: drawn now if it is not there yet."""
    if name not in NAMES:
        raise KeyError("there is no picture called %s: see NAMES" % name)
    BUILD.mkdir(parents=True, exist_ok=True)
    path = BUILD / ("%s-%s.png" % (name, _mark(wide, high)))
    if not path.exists():
        picture = _draw(name)
        if (wide, high) != (W, H):
            from PIL import Image
            picture = picture.resize((wide, high), Image.LANCZOS)
        picture.save(path)
    return path


def made_sheet(across=6, wide=420):
    """All six drawings side by side on one dark sheet, to look at them together: its path."""
    from PIL import Image
    high = wide * H // W
    rows = (len(NAMES) + across - 1) // across
    sheet = Image.new("RGB", (across * (wide + 20) + 20, rows * (high + 20) + 20), (34, 34, 38))
    for i, name in enumerate(NAMES):
        picture = Image.open(made(name)).convert("RGBA").resize((wide, high), Image.LANCZOS)
        sheet.paste(picture, (20 + (i % across) * (wide + 20), 20 + (i // across) * (high + 20)), picture)
    path = BUILD / ("sheet-%s.png" % _mark(across, wide))
    sheet.save(path)
    return path


def _mark(*extra):
    """A short mark of this file's text (and of anything else given), for the names of what it
    draws: when the drawing changes, so does the name, and nothing old is used again."""
    text = Path(__file__).read_bytes() + repr(extra).encode()
    return hashlib.sha1(text).hexdigest()[:10]


def _draw(name):
    seed = sorted(NAMES).index(name) + 11
    paper = Paper(seed)
    DRAWINGS[name](paper)
    return paper.finish()


# ---------------------------------------------------------------- paper and crayon

def _noise(rng, scale, high=H, wide=W):
    """Smooth random numbers from 0 to 1 over the paper, in blobs about `scale` pixels
    across."""
    from PIL import Image
    small = rng.uniform(0.0, 1.0, (max(2, high // scale + 2), max(2, wide // scale + 2)))
    grown = Image.fromarray((small * 255).astype(np.uint8)).resize((wide + 2 * scale, high + 2 * scale), Image.BICUBIC)
    return np.asarray(grown, np.float32)[scale:scale + high, scale:scale + wide] / 255.0


def _blur(a, r):
    from PIL import Image, ImageFilter
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0


class Paper:
    """A sheet of old paper to draw on with crayons and a pencil. Places are in pixels: x
    across from the left, y down from the top."""

    def __init__(self, seed):
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        rng = self.rng
        # Cheap paper, gone yellow: a little blotchy, with fibres in it.
        tone = 0.94 + 0.06 * _noise(rng, 90) - 0.03 * _noise(rng, 23)
        fibre = _blur(rng.uniform(0.0, 1.0, (H, W)).astype(np.float32), 0.6)
        self.base = np.array([0.93, 0.88, 0.76], np.float32)[None, None, :] * (tone - 0.04 * fibre)[:, :, None]
        self.picture = self.base.copy()
        # Its tooth: the little hills and hollows the crayon catches on or skips over.
        self.tooth = np.clip(0.55 * _blur(rng.uniform(0.0, 1.0, (H, W)).astype(np.float32), 0.7) + 0.45 * _noise(rng, 3), 0.0, 1.0)
        self.tooth = (self.tooth - self.tooth.min()) / (self.tooth.max() - self.tooth.min())
        # A hand that presses harder here and lighter there.
        self.hand = 0.82 + 0.3 * _noise(rng, 70)

    # ------------------------------------------------------------ marks

    def _mask(self, draw):
        """A mask of what `draw` (given an ImageDraw) marks, 0 to 1."""
        from PIL import Image, ImageDraw
        mask = Image.new("L", (W, H), 0)
        draw(ImageDraw.Draw(mask))
        return np.asarray(mask, np.float32) / 255.0

    def lay(self, mask, colour, press=0.85, wax=0.92):
        """Crayon over the places of a mask: it catches on the paper's tooth and skips its
        hollows, the more so the lighter the hand presses."""
        cover = np.clip((mask * press * self.hand - self.tooth * 0.75) * 3.2, 0.0, 1.0) * wax
        self.picture = self.picture * (1.0 - cover[:, :, None]) + np.asarray(colour, np.float32)[None, None, :] * cover[:, :, None]

    def pencil(self, mask, dark=0.6):
        """Pencil over the places of a mask: grey, and darker where it goes over itself."""
        cover = np.clip((mask - self.tooth * 0.5) * 2.0, 0.0, 1.0) * dark
        self.picture = self.picture * (1.0 - cover[:, :, None] * (1.0 - np.asarray(PENCIL, np.float32))[None, None, :])

    def line(self, points, colour, width=6, wobble=2.0, press=0.9, closed=False, pencil=False):
        """A wobbly line through some places, as a child's hand draws it."""
        path = self.wobbly(points, wobble, closed)
        mask = self._mask(lambda d: d.line([tuple(p) for p in path], fill=255, width=int(width), joint="curve"))
        if pencil:
            self.pencil(mask)
        else:
            self.lay(mask, colour, press)

    def ring(self, centre, r, colour, width=6, wobble=2.0, press=0.9, squash=1.0, turn=0.0, pencil=False):
        """A circle drawn round by hand: it does not quite meet itself, and goes on a little
        past where it began."""
        start = self.rng.uniform(0, 2 * math.pi)
        a = np.linspace(start, start + 2 * math.pi + 0.35, 80)
        drift = 1.0 + 0.04 * (a - start) / (2 * math.pi)
        self.line(_turned(centre, r * drift * np.cos(a), r * drift * squash * np.sin(a), turn), colour, width, wobble, press, pencil=pencil)

    def sketch(self, points, closed=False):
        """A pencil line, drawn first, that the crayon did not quite cover."""
        self.line(points, PENCIL, 2, 2.5, closed=closed, pencil=True)

    def wobbly(self, points, wobble=2.0, closed=False, step=4.0):
        """Places along a line, close together, moved a little to either side of it, slowly,
        as a hand wanders."""
        p = np.asarray(points, float)
        if closed:
            p = np.vstack([p, p[:1]])
        gaps = np.linalg.norm(np.diff(p, axis=0), axis=1)
        along = np.concatenate([[0.0], np.cumsum(gaps)])
        total = max(along[-1], 1e-6)
        u = np.linspace(0.0, total, max(2, int(total / step)))
        q = np.stack([np.interp(u, along, p[:, 0]), np.interp(u, along, p[:, 1])], axis=1)
        if wobble <= 0 or len(q) < 3:
            return q
        way = np.gradient(q, axis=0)
        way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
        side = np.stack([-way[:, 1], way[:, 0]], axis=1)
        f, ph = self.rng.uniform(0.6, 1.6, 3), self.rng.uniform(0, 2 * math.pi, 3)
        s = u / 70.0
        off = wobble * (np.sin(2 * math.pi * f[0] * s + ph[0]) + 0.5 * np.sin(2 * math.pi * 2.3 * f[1] * s + ph[1]) + 0.25 * np.sin(2 * math.pi * 5.1 * f[2] * s + ph[2])) / 1.4
        return q + side * off[:, None]

    def shape(self, draw):
        """The mask of a shape (drawn with a filled ImageDraw call), for `scribble`."""
        return self._mask(draw)

    def scribble(self, inside, colour, angle=None, gap=7.0, width=9, press=0.8, spill=3.0, wax=0.92):
        """Fills a shape (a mask) with crayon as a child does: back and forth, in strokes not
        quite evenly spaced, leaving bits of paper, and a little over the edges."""
        ys, xs = np.nonzero(inside > 0.5)
        if not len(xs):
            return
        angle = self.rng.uniform(15, 65) * self.rng.choice((-1, 1)) if angle is None else angle
        a = math.radians(angle)
        way, across = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        centre = np.array([(xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0])
        reach = 0.5 * math.hypot(xs.max() - xs.min(), ys.max() - ys.min()) + 12
        points, k = [], -reach
        while k < reach:
            ends = [centre + across * k - way * reach, centre + across * k + way * reach]
            points += ends if len(points) % 4 == 0 else ends[::-1]
            k += gap * self.rng.uniform(0.7, 1.35)
        path = self.wobbly(points, 1.5, step=6.0)
        strokes = self._mask(lambda d: d.line([tuple(p) for p in path], fill=255, width=int(width), joint="curve"))
        edge = _blur(inside.astype(np.float32), spill) + 0.25 * (_noise(self.rng, 9) - 0.5)
        self.lay(strokes * np.clip((edge - 0.35) * 6.0, 0.0, 1.0), colour, press, wax)

    def blob(self, points, colour, outline=None, width=6, press=0.8, gap=7.0, angle=None, wobble=2.5):
        """A closed shape through some places, filled, with an outline if asked."""
        path = self.wobbly(points, wobble, closed=True)
        self.scribble(self.shape(lambda d: d.polygon([tuple(p) for p in path], fill=255)), colour, angle, gap, press=press)
        if outline is not None:
            self.line(path, outline, width, 1.0, closed=False)

    def disc(self, centre, r, colour, outline=None, width=6, press=0.8, gap=7.0, angle=None, squash=1.0, turn=0.0):
        """A round shape, filled, with an outline drawn round it by hand if asked."""
        a = np.linspace(0, 2 * math.pi, 60, endpoint=False)
        pts = _turned(centre, r * np.cos(a), r * squash * np.sin(a), turn)
        self.scribble(self.shape(lambda d: d.polygon([tuple(p) for p in pts], fill=255)), colour, angle, gap, press=press)
        if outline is not None:
            self.ring(centre, r, outline, width, squash=squash, turn=turn)

    def dot(self, centre, r, colour, press=1.0):
        """A small round mark, pressed hard."""
        x, y = centre
        self.lay(self.shape(lambda d: d.ellipse((x - r, y - r, x + r, y + r), fill=255)), colour, press, 0.97)

    def star(self, centre, r, colour, width=5, turn=None):
        """A five-pointed star, drawn in one line and coloured in."""
        turn = self.rng.uniform(-12, 12) if turn is None else turn
        a = np.radians(turn - 90 + np.arange(6) * 144.0)
        pts = np.stack([centre[0] + r * np.cos(a), centre[1] + r * np.sin(a)], axis=1)
        inner = np.radians(turn - 90 + np.arange(10) * 36.0)
        rr = np.where(np.arange(10) % 2 == 0, r, r * 0.42)
        filled = np.stack([centre[0] + rr * np.cos(inner), centre[1] + rr * np.sin(inner)], axis=1)
        self.scribble(self.shape(lambda d: d.polygon([tuple(p) for p in filled], fill=255)), colour, gap=4.0, width=6, press=0.9, spill=1.5)
        self.line(pts, colour, width, 0.8)

    def smile(self, centre, r, colour=BLACK, width=5):
        a = np.linspace(math.radians(20), math.radians(160), 20)
        pts = np.stack([centre[0] + r * np.cos(a), centre[1] + r * 0.75 * np.sin(a)], axis=1)
        self.line(pts, colour, width, 0.8)

    # ------------------------------------------------------------ age

    def finish(self):
        """Ages the drawing: the crayon faded, the paper browned at its edges and spotted,
        creased where it was folded, a corner torn away, and the pin at the top. Gives the
        picture (with its torn corner clear)."""
        from PIL import Image
        rng = self.rng
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        # Faded: the colours have gone a little towards the paper, and greyer.
        grey = self.picture.mean(axis=2, keepdims=True)
        p = self.base + (self.picture - self.base) * 0.82
        p = grey * 0.16 + p * 0.84
        # Browned towards its edges, unevenly; a few brown spots; one faint ring of a stain.
        edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
        brown = np.clip(1.0 - edge / (40.0 + 50.0 * _noise(rng, 60)), 0.0, 1.0) ** 1.6
        brown = brown * 0.55 + 0.25 * np.clip(_noise(rng, 140) - 0.45, 0.0, 1.0)
        stain = np.array([0.72, 0.55, 0.32], np.float32)
        p = p * (1.0 - brown[:, :, None] * (1.0 - stain)[None, None, :])
        for _ in range(int(rng.integers(7, 13))):
            cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2.0, 7.0)
            spot = np.clip(1.0 - np.hypot(xx - cx, yy - cy) / r, 0.0, 1.0) * rng.uniform(0.15, 0.35)
            p = p * (1.0 - spot[:, :, None] * (1.0 - stain)[None, None, :])
        cx, cy, r = rng.uniform(0.2, 0.8) * W, rng.uniform(0.3, 0.8) * H, rng.uniform(70, 110)
        ring = np.exp(-((np.hypot(xx - cx, yy - cy) - r) / 3.5) ** 2) * 0.12 + np.clip(1.0 - np.hypot(xx - cx, yy - cy) / r, 0.0, 1.0) * 0.03
        p = p * (1.0 - ring[:, :, None] * (1.0 - stain)[None, None, :])
        # Folded in four once: each crease a light ridge and a soft shadow beside it, and the
        # crayon rubbed off along it.
        for (ax, ay), (bx, by) in (((W * rng.uniform(0.46, 0.54), -10.0), (W * rng.uniform(0.46, 0.54), H + 10.0)),
                                   ((-10.0, H * rng.uniform(0.45, 0.55)), (W + 10.0, H * rng.uniform(0.45, 0.55)))):
            nx, ny = by - ay, -(bx - ax)
            n = math.hypot(nx, ny)
            d = ((xx - ax) * nx + (yy - ay) * ny) / n + 1.5 * (_noise(rng, 30) - 0.5)
            worn = np.exp(-(d / 2.2) ** 2) * 0.35
            p = p * (1.0 - worn[:, :, None]) + self.base * worn[:, :, None]
            p = p * (1.0 - 0.12 * np.exp(-((d - 3.0) / 3.0) ** 2))[:, :, None] + 0.06 * np.exp(-((d + 1.0) / 1.2) ** 2)[:, :, None]
        # A corner torn away, along a ragged line, with the paper's lighter inside showing
        # along the tear. Never a top corner: it is pinned there.
        alpha = np.ones((H, W), np.float32)
        right = rng.random() < 0.5
        cx = W - 1 if right else 0
        a, b = rng.uniform(70, 120), rng.uniform(60, 100)
        u = (np.abs(xx - cx) / a + (H - 1 - yy) / b)
        tear = u - 1.0 + 0.08 * (_noise(rng, 6) - 0.5) + 0.06 * (_noise(rng, 2) - 0.5)
        alpha[tear < 0.0] = 0.0
        fringe = np.clip(1.0 - np.abs(tear - 0.035) / 0.035, 0.0, 1.0) * (tear >= 0.0)
        p = p * (1.0 - fringe[:, :, None] * 0.8) + np.array([0.97, 0.95, 0.9], np.float32)[None, None, :] * fringe[:, :, None] * 0.8
        # The edges of the sheet are a little ragged, and a nick or two out of them.
        rag = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) - 2.5 * _noise(rng, 5)
        alpha[rag < 0.0] = 0.0
        # The pin at the top: a brass drawing pin, its shadow down and to the right.
        px, py = W * rng.uniform(0.46, 0.54), 26.0
        shade = np.clip(1.0 - np.hypot(xx - px - 5, (yy - py - 7) * 1.2) / 19.0, 0.0, 1.0) ** 1.5 * 0.5
        p = p * (1.0 - shade[:, :, None])
        r = np.hypot(xx - px, yy - py)
        head = np.clip(15.0 - r, 0.0, 1.0)
        light = np.clip(1.0 - np.hypot(xx - px + 5, yy - py + 5) / 12.0, 0.0, 1.0)
        brass = np.array([0.62, 0.5, 0.25], np.float32)[None, None, :] * (0.7 + 0.3 * (r / 15.0))[:, :, None] + light[:, :, None] * 0.45
        brass = brass * (1.0 - 0.35 * np.exp(-((r - 11.0) / 1.2) ** 2))[:, :, None]
        p = p * (1.0 - head[:, :, None]) + brass * head[:, :, None]
        rgba = np.dstack([np.clip(p, 0.0, 1.0), alpha])
        return Image.fromarray((rgba * 255).astype(np.uint8), "RGBA")


def _turned(centre, x, y, turn):
    a = math.radians(turn)
    c, s = math.cos(a), math.sin(a)
    return np.stack([centre[0] + c * x - s * y, centre[1] + s * x + c * y], axis=1)


def _arc(centre, r, a0, a1, n=24, squash=1.0):
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([centre[0] + r * np.cos(a), centre[1] + r * squash * np.sin(a)], axis=1)


# ---------------------------------------------------------------- the six drawings

def earth(p):
    """The Earth: a blue ball with green land and a white cloud, in the black of space, with
    a few yellow stars. The black was done last, round the ball, and does not quite reach it."""
    c, r = (455, 350), 205
    p.ring((c[0] + 6, c[1] - 4), r + 4, PENCIL, width=2, pencil=True)
    p.disc(c, r, BLUE, gap=6.0, press=0.9, angle=35)
    for land in (((330, 240), (390, 200), (450, 225), (440, 300), (380, 330), (350, 300), (310, 290)),
                 ((480, 330), (560, 300), (620, 340), (600, 430), (540, 470), (500, 420)),
                 ((360, 420), (410, 410), (430, 470), (390, 510), (350, 480))):
        p.blob(land, GREEN, outline=DARK_GREEN, width=4, press=0.95, gap=5.0)
    p.blob(_cloud((520, 225), 34), WHITE, press=1.0, gap=4.0, angle=0)
    p.blob(_cloud((300, 380), 24), WHITE, press=1.0, gap=4.0, angle=10)
    p.ring(c, r, NAVY, width=7)
    space = p.shape(lambda d: d.rectangle((0, 0, W, H), fill=255)) - p.shape(lambda d: d.ellipse((c[0] - r - 22, c[1] - r - 22, c[0] + r + 22, c[1] + r + 22), fill=255))
    p.scribble(space, BLACK, angle=-28, gap=8.0, width=10, press=0.8, spill=2.0)
    for at, size in (((110, 120), 30), ((780, 110), 24), ((760, 520), 34), ((150, 560), 22), ((690, 330), 16), ((240, 80), 14)):
        p.star(at, size, YELLOW)


def _cloud(centre, r):
    """A cloud's outline: bumps round a flattened middle."""
    a = np.linspace(0, 2 * math.pi, 9, endpoint=False)
    out = []
    for i, t in enumerate(a):
        bump = 1.0 + 0.25 * (i % 2)
        out.append((centre[0] + 2.0 * r * math.cos(t) * bump, centre[1] + 0.9 * r * math.sin(t) * bump))
    return out


def bamboo(p):
    """Bamboo growing from brown ground, tall and green, a yellow sun and a strip of blue sky
    at the top."""
    p.sketch(((0, 572), (220, 557), (480, 577), (700, 559), (900, 569)))
    p.ring((786, 99), 66, PENCIL, width=2, pencil=True)
    p.scribble(p.shape(lambda d: d.rectangle((0, 0, W, 95), fill=255)), SKY, angle=-8, gap=9.0, press=0.75)
    p.disc((790, 95), 62, YELLOW, outline=ORANGE, press=0.95, gap=5.0)
    for k in range(11):
        a = math.radians(100 + k * 17)
        p.line(((790 + 78 * math.cos(a), 95 + 78 * math.sin(a)), (790 + 115 * math.cos(a), 95 + 115 * math.sin(a))), ORANGE, 6, 1.0)
    p.scribble(p.shape(lambda d: d.polygon([(0, 575), (220, 560), (480, 580), (700, 562), (900, 572), (900, 680), (0, 680)], fill=255)), BROWN, angle=-15, gap=7.0, press=0.9)
    for x, top, lean, thick in ((170, 150, 8, 30), (330, 110, -6, 34), (470, 175, 10, 28), (610, 130, -4, 32)):
        foot = 590
        nodes = np.linspace(foot, top, 6)
        p.blob(((x - thick / 2, foot), (x + thick / 2, foot), (x + lean + thick / 2, top), (x + lean - thick / 2, top)), GREEN, outline=DARK_GREEN, width=5, press=0.95, gap=5.0, angle=80)
        for i, y in enumerate(nodes[1:-1]):
            k = (foot - y) / (foot - top)
            cx = x + lean * k
            p.line(((cx - thick / 2 - 3, y), (cx + thick / 2 + 3, y + 2)), DARK_GREEN, 6, 0.5)
            side = 1 if (i + x // 10) % 2 else -1
            leaf = [(cx + side * thick / 2, y - 4), (cx + side * (thick / 2 + 45), y - 38), (cx + side * (thick / 2 + 95), y - 30), (cx + side * (thick / 2 + 50), y - 12)]
            p.blob(leaf, GREEN, outline=DARK_GREEN, width=4, press=0.95, gap=4.0)
    for x in (60, 260, 540, 820):
        for lean in (-14, 0, 14):
            p.line(((x, 602), (x + lean, 578 - abs(lean) * 0.3)), DARK_GREEN, 4, 0.4)


def panda_helmet(p):
    """A panda in a round glass helmet, like the one in the locker: smiling, its arms out,
    on the grey Moon under a few stars."""
    p.scribble(p.shape(lambda d: d.polygon([(0, 560), (300, 548), (620, 556), (900, 545), (900, 680), (0, 680)], fill=255)), GREY, angle=-12, gap=7.0, press=0.85)
    for at in ((90, 90), (800, 120), (120, 400), (820, 400), (700, 60)):
        p.star(at, 18, YELLOW)
    head, r = (450, 250), 118
    p.ring((446, 236), 160, PENCIL, width=2, pencil=True)
    p.sketch(((330, 600), (360, 610), (390, 600)))
    # His body, arms and legs.
    p.disc((450, 450), 95, WHITE, outline=BLACK, press=0.6, gap=9.0, squash=1.05)
    p.blob(((375, 395), (300, 360), (262, 330), (250, 352), (290, 395), (362, 440)), BLACK, press=0.95, gap=5.0)
    p.blob(((525, 395), (600, 360), (638, 330), (650, 352), (610, 395), (538, 440)), BLACK, press=0.95, gap=5.0)
    p.blob(((390, 520), (380, 580), (430, 585), (440, 530)), BLACK, press=0.95, gap=5.0)
    p.blob(((460, 530), (470, 585), (520, 580), (510, 520)), BLACK, press=0.95, gap=5.0)
    # His head: ears, eye patches, eyes, nose and a big smile.
    p.disc((362, 160), 38, BLACK, press=0.95, gap=5.0)
    p.disc((538, 160), 38, BLACK, press=0.95, gap=5.0)
    p.disc(head, r, WHITE, outline=BLACK, press=0.5, gap=10.0)
    p.disc((405, 245), 30, BLACK, press=0.95, gap=4.0, squash=1.3, turn=-30)
    p.disc((495, 245), 30, BLACK, press=0.95, gap=4.0, squash=1.3, turn=30)
    p.dot((410, 238), 10, WHITE)
    p.dot((490, 238), 10, WHITE)
    p.disc((450, 290), 12, BLACK, press=1.0, gap=3.0, squash=0.7)
    p.smile((450, 300), 34, BLACK, 6)
    p.dot((385, 300), 11, PINK, press=0.7)
    p.dot((515, 300), 11, PINK, press=0.7)
    # The helmet: a big round bubble round all of his head, shining, on a collar.
    p.blob(((330, 375), (570, 375), (575, 405), (325, 405)), GREY, outline=DARK_GREY, width=5, press=0.9, gap=5.0)
    p.scribble(p.shape(lambda d: d.ellipse((450 - 178, 230 - 178, 450 + 178, 230 + 178), fill=255)) * (1.0 - p.shape(lambda d: d.ellipse((450 - 165, 230 - 165, 450 + 165, 230 + 165), fill=255))), SKY, gap=4.0, press=0.9)
    p.ring((450, 230), 172, BLUE, width=7)
    p.line(_arc((450, 230), 140, 200, 250, 16), WHITE, 14, 1.0, press=1.0)
    p.line(_arc((450, 230), 140, 262, 272, 6), WHITE, 14, 0.5, press=1.0)


def pod(p):
    """The escape pod: a little cone with a window and a flame, on a dotted line that goes
    from the Moon, with the dome on it, over to the blue Earth, and ends in an arrow."""
    p.scribble(p.shape(lambda d: d.rectangle((0, 0, W, H), fill=255)), NAVY, angle=25, gap=8.0, width=10, press=0.8, spill=1.0)
    moon, mr = (150, 610), 230
    p.disc(moon, mr, GREY, outline=DARK_GREY, press=0.95, gap=6.0)
    for at, r in (((90, 520), 26), ((230, 470), 18), ((300, 600), 30), ((60, 640), 16)):
        p.ring(at, r, DARK_GREY, width=5)
        p.ring((at[0] + 3, at[1] - 2), r * 0.6, PENCIL, width=2, pencil=True)
    dome = (205, 392)
    p.scribble(p.shape(lambda d: d.pieslice((dome[0] - 62, dome[1] - 58, dome[0] + 62, dome[1] + 58), 180, 360, fill=255)), SKY, gap=5.0, press=0.8)
    p.line(_arc(dome, 62, 180, 360, 20, squash=0.94), WHITE, 6, 1.0)
    p.line(((dome[0] - 66, dome[1] + 2), (dome[0] + 66, dome[1] + 2)), WHITE, 6, 0.5)
    p.line(((dome[0], dome[1] - 30), (dome[0], dome[1] - 58)), GREEN, 5, 0.5)
    earth_, er = (735, 165), 110
    p.disc(earth_, er, BLUE, outline=NAVY, press=0.95, gap=5.0)
    p.blob(((690, 120), (745, 100), (770, 150), (730, 190), (695, 170)), GREEN, press=1.0, gap=4.0)
    p.blob(((760, 200), (800, 190), (810, 230), (775, 250)), GREEN, press=1.0, gap=4.0)
    # The dotted way, from the dome up and over to the Earth, with its arrow.
    u = np.linspace(0.0, 1.0, 64)[:, None]
    start, bend, end = np.array([215.0, 335.0]), np.array([380.0, 20.0]), np.array([628.0, 196.0])
    way = (1 - u) ** 2 * start + 2 * (1 - u) * u * bend + u * u * end
    for i in range(0, 60, 5):
        p.line(way[i:i + 3], YELLOW, 8, 0.3, press=1.0)
    tip, back = way[-1], way[-5]
    d = (tip - back) / np.linalg.norm(tip - back)
    side = np.array([-d[1], d[0]])
    p.line((tip - d * 36 + side * 24, tip, tip - d * 36 - side * 24), YELLOW, 9, 0.5, press=1.0)
    # The pod, on its way: a cone pointing along it, its window, its flame behind it.
    at = way[34]
    d = way[37] - way[31]
    d /= np.linalg.norm(d)
    side = np.array([-d[1], d[0]])
    nose, left, right = at + d * 70, at - d * 42 + side * 48, at - d * 42 - side * 48
    tail = at - d * 46
    p.blob((tail + side * 26, tail - d * 70, tail - side * 26), ORANGE, press=1.0, gap=4.0)
    p.blob((tail + side * 13, tail - d * 40, tail - side * 13), YELLOW, press=1.0, gap=3.0)
    p.blob((nose, left, right), WHITE, outline=DARK_GREY, width=6, press=1.0, gap=4.0)
    p.blob((nose, nose - d * 26 + side * 11, nose - d * 26 - side * 11), RED, press=1.0, gap=3.0)
    p.disc(at + d * 4, 17, SKY, outline=BLUE, width=5, press=1.0, gap=3.0)
    for at, size in (((480, 560), 20), ((850, 450), 24), ((560, 80), 14), ((120, 110), 18), ((860, 610), 14), ((470, 330), 12)):
        p.star(at, size, YELLOW)


def seed(p):
    """A seed in a jar, an arrow, and the green shoot that grows from it."""
    # The jar, its lid, and the seed in it, glowing a little.
    p.sketch(((92, 222), (92, 530), (118, 566), (284, 566), (310, 528), (308, 218)))
    p.sketch(((640, 590), (880, 588)))
    p.scribble(p.shape(lambda d: d.rounded_rectangle((95, 205, 305, 560), 40, fill=255)), SKY, gap=10.0, press=0.45)
    p.line(((100, 215), (98, 520), (120, 555), (280, 558), (302, 522), (300, 212)), BLUE, 7, 1.5)
    p.blob(((85, 170), (315, 170), (318, 212), (82, 214)), GREY, outline=DARK_GREY, width=6, press=0.95, gap=5.0)
    p.line(((195, 168), (195, 135)), DARK_GREY, 6, 0.5)
    p.ring((195, 125), 14, DARK_GREY, width=6)
    for k in range(8):
        a = math.radians(k * 45 + 20)
        p.line(((200 + 72 * math.cos(a), 400 + 80 * math.sin(a)), (200 + 98 * math.cos(a), 400 + 106 * math.sin(a))), YELLOW, 5, 0.5)
    drop = [(200 + 50 * math.sin(t) * math.sin(t / 2), 400 - 64 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    p.blob(drop, GREEN, outline=DARK_GREEN, width=6, press=1.0, gap=4.0, wobble=1.5)
    p.line(((200, 342), (194, 380), (196, 420), (202, 458)), DARK_GREEN, 5, 0.8)
    # The arrow.
    p.blob(((360, 350), (520, 350), (520, 305), (610, 382), (520, 460), (520, 415), (360, 415)), RED, outline=RED, width=6, press=0.95, gap=5.0, angle=0)
    # The shoot, out of the soil: a stalk with rings, and leaves.
    p.scribble(p.shape(lambda d: d.ellipse((640, 520, 880, 640), fill=255)), BROWN, gap=6.0, press=0.95)
    p.disc((755, 545), 20, GREEN, outline=DARK_GREEN, width=4, press=1.0, gap=3.0, squash=0.7)
    p.blob(((745, 545), (765, 545), (775, 150), (757, 150)), GREEN, outline=DARK_GREEN, width=5, press=1.0, gap=4.0, angle=85)
    for y in (470, 380, 290, 205):
        x = 755 + 18 * (545 - y) / 395
        p.line(((x - 14, y), (x + 14, y + 2)), DARK_GREEN, 5, 0.5)
    for (x, y, s) in ((757, 430, -1), (765, 330, 1), (762, 250, -1), (770, 175, 1)):
        p.blob(((x, y), (x + s * 50, y - 45), (x + s * 105, y - 40), (x + s * 55, y - 12)), GREEN, outline=DARK_GREEN, width=4, press=1.0, gap=4.0)


def keepers(p):
    """The keepers of the dome, side by side, holding hands, from the tallest to the small
    panda at the end: the long-necked yellow one with the brown spots, the green one with
    the flat black hair and the bolts in his neck, the big grey one, the round orange one
    with the flame on its head, the blue one with the red scarf, and the panda."""
    p.sketch(((0, 596), (300, 586), (600, 594), (900, 584)))
    p.sketch(((205, 448), (340, 455), (470, 490), (640, 512), (780, 528)))
    p.scribble(p.shape(lambda d: d.polygon([(0, 600), (300, 590), (600, 598), (900, 588), (900, 680), (0, 680)], fill=255)), GREEN, angle=-10, gap=7.0, press=0.9)
    p.disc((815, 95), 48, YELLOW, outline=ORANGE, press=0.95, gap=5.0)
    for k in range(9):
        a = math.radians(90 + k * 22.5)
        p.line(((815 + 60 * math.cos(a), 95 + 60 * math.sin(a)), (815 + 88 * math.cos(a), 95 + 88 * math.sin(a))), ORANGE, 5, 0.8)
    hands = []
    # The giraffe: tallest. A long neck, little horns, a spotted body.
    x = 115
    p.blob(((x - 45, 470), (x + 45, 470), (x + 40, 380), (x - 40, 380)), YELLOW, outline=BROWN, width=5, press=0.95)
    p.blob(((x - 14, 390), (x + 14, 390), (x + 16, 180), (x - 10, 180)), YELLOW, outline=BROWN, width=5, press=0.95, angle=80)
    p.disc((x + 4, 150), 42, YELLOW, outline=BROWN, width=5, press=0.95, squash=0.85)
    for side in (-1, 1):
        p.line(((x + 4 + side * 18, 118), (x + 4 + side * 24, 82)), BROWN, 6, 0.5)
        p.dot((x + 4 + side * 24, 80), 8, BROWN)
    for at in ((x - 20, 420), (x + 18, 440), (x + 5, 400), (x - 2, 300), (x + 4, 230), (x - 25, 455)):
        p.dot(at, 8, BROWN, press=0.9)
    _face(p, (x + 4, 150), 14, 18)
    p.line(((x - 25, 470), (x - 28, 598)), BROWN, 9, 1.0)
    p.line(((x + 25, 470), (x + 28, 598)), BROWN, 9, 1.0)
    p.line(((x + 40, 400), (x + 75, 440), (x + 95, 445)), YELLOW, 10, 1.0)
    hands.append((x + 98, 445))
    # The green one: square head, flat black hair, bolts, a brown coat.
    x = 250
    p.blob(((x - 50, 470), (x + 50, 470), (x + 45, 330), (x - 45, 330)), BROWN, outline=DARK_GREY, width=5, press=0.95)
    p.blob(((x - 42, 330), (x + 42, 330), (x + 44, 240), (x - 44, 240)), GREEN, outline=DARK_GREEN, width=5, press=0.95)
    p.blob(((x - 46, 255), (x + 46, 255), (x + 46, 228), (x - 46, 228)), BLACK, press=1.0, gap=4.0, angle=0)
    for side in (-1, 1):
        p.line(((x + side * 44, 318), (x + side * 62, 318)), GREY, 9, 0.3)
    _face(p, (x, 290), 15, 16)
    p.line(((x - 25, 470), (x - 28, 590)), NAVY, 11, 1.0)
    p.line(((x + 25, 470), (x + 28, 590)), NAVY, 11, 1.0)
    p.line(((x - 47, 360), (x - 80, 420), (x - 92, 445)), BROWN, 11, 1.0)
    p.line(((x + 47, 360), (x + 75, 420), (x + 88, 450)), BROWN, 11, 1.0)
    hands.append((x + 92, 452))
    # The big grey one: a big round body, a round head with a pale face.
    x = 400
    p.disc((x, 450), 70, DARK_GREY, outline=BLACK, press=0.95)
    p.disc((x, 340), 50, DARK_GREY, outline=BLACK, press=0.95)
    p.disc((x, 352), 32, (0.74, 0.71, 0.66), press=0.95, squash=0.8)
    _face(p, (x, 340), 16, 14, eyes_y=-12)
    p.line(((x - 30, 515), (x - 32, 592)), DARK_GREY, 16, 1.0)
    p.line(((x + 30, 515), (x + 32, 592)), DARK_GREY, 16, 1.0)
    p.line(((x - 62, 420), (x - 75, 450), (x - 66, 455)), DARK_GREY, 14, 1.0)
    p.line(((x + 62, 420), (x + 90, 470), (x + 98, 488)), DARK_GREY, 14, 1.0)
    hands.append((x + 102, 492))
    # The orange one: a round ball with a flame on its head.
    x = 545
    p.blob(((x - 30, 440), (x - 20, 390), (x - 8, 420), (x + 2, 372), (x + 12, 415), (x + 26, 392), (x + 32, 440)), RED, press=1.0, gap=4.0)
    p.blob(((x - 16, 445), (x - 8, 415), (x + 2, 432), (x + 12, 412), (x + 18, 445)), YELLOW, press=1.0, gap=3.0)
    p.disc((x, 500), 58, ORANGE, outline=RED, press=1.0)
    _face(p, (x, 498), 18, 16)
    p.line(((x - 18, 555), (x - 20, 595)), ORANGE, 10, 0.5)
    p.line(((x + 18, 555), (x + 20, 595)), ORANGE, 10, 0.5)
    p.line(((x - 56, 505), (x - 72, 500)), ORANGE, 9, 0.5)
    p.line(((x + 56, 505), (x + 85, 505)), ORANGE, 9, 0.5)
    hands.append((x + 90, 506))
    # The blue one, a penguin in a red scarf.
    x = 690
    p.disc((x, 505), 55, NAVY, outline=BLACK, press=0.95, squash=1.4)
    p.disc((x, 535), 36, WHITE, press=0.8, squash=1.15)
    _face(p, (x, 462), 15, 0, eyes_y=-6, mouth=False)
    p.blob(((x - 11, 466), (x + 11, 466), (x, 484)), ORANGE, press=1.0, gap=3.0)
    p.blob(((x - 44, 488), (x + 44, 488), (x + 46, 504), (x - 46, 504)), RED, press=1.0, gap=4.0, angle=0)
    p.blob(((x + 18, 496), (x + 34, 496), (x + 42, 545), (x + 26, 547)), RED, press=1.0, gap=4.0, angle=80)
    p.blob(((x - 34, 572), (x - 6, 572), (x - 18, 592), (x - 40, 592)), ORANGE, press=1.0, gap=3.0)
    p.blob(((x + 6, 572), (x + 34, 572), (x + 40, 592), (x + 18, 592)), ORANGE, press=1.0, gap=3.0)
    p.line(((x - 50, 500), (x - 68, 510)), NAVY, 10, 0.5)
    p.line(((x + 50, 500), (x + 82, 520)), NAVY, 10, 0.5)
    hands.append((x + 86, 524))
    # And at the end, the small panda.
    x = 815
    p.disc((x, 540), 38, WHITE, outline=BLACK, press=0.5, gap=9.0)
    p.disc((x - 28, 455), 13, BLACK, press=1.0, gap=3.0)
    p.disc((x + 28, 455), 13, BLACK, press=1.0, gap=3.0)
    p.disc((x, 478), 36, WHITE, outline=BLACK, press=0.5, gap=9.0)
    p.disc((x - 13, 475), 9, BLACK, press=1.0, gap=3.0, squash=1.3, turn=-30)
    p.disc((x + 13, 475), 9, BLACK, press=1.0, gap=3.0, squash=1.3, turn=30)
    p.dot((x, 490), 4, BLACK)
    p.smile((x, 492), 10, BLACK, 4)
    p.line(((x - 34, 525), (x - 40, 530)), BLACK, 10, 0.3)
    p.line(((x + 34, 525), (x + 50, 545)), BLACK, 10, 0.3)
    p.line(((x - 14, 574), (x - 15, 596)), BLACK, 11, 0.3)
    p.line(((x + 14, 574), (x + 15, 596)), BLACK, 11, 0.3)
    # Their hands, held: a round blob where each two meet.
    for at in hands[:-1]:
        p.dot(at, 9, BROWN, press=0.6)
    for at in ((300, 120), (520, 170), (640, 80), (40, 60)):
        p.star(at, 16, YELLOW)


def _face(p, centre, apart, low, eyes_y=-8, mouth=True):
    """Two dot eyes and a smile."""
    x, y = centre
    p.dot((x - apart, y + eyes_y), 6, BLACK)
    p.dot((x + apart, y + eyes_y), 6, BLACK)
    if mouth:
        p.smile((x, y + low * 0.4), max(8, apart * 0.8), BLACK, 4)


# ---------------------------------------------------------------- and the seventh, by the airlock

def plan(p):
    """The keepers' plan for him, laid out as the film's last picture is: the Earth big and
    high in the middle, and the panda in front of it, in a round helmet, holding a green shoot
    to his chest; a dotted line from him over and down to a little grey pod on legs, on the
    Moon at the bottom left, with a gold light on its top; and stars. The child coloured the
    Earth round the panda, so he stays white; and the shoot is the only green on it."""
    head, ring_r = (505, 318), 84                     # the middle of his head, and the helmet round it
    body = (505, 458)
    # The pencil lines under it all, and the Moon along the bottom: grey, with a lumpy edge.
    p.ring((612, 232), 206, PENCIL, width=2, pencil=True)
    p.sketch(((0, 596), (230, 582), (520, 600), (900, 584)))
    p.scribble(p.shape(lambda d: d.polygon([(0, 600), (230, 586), (520, 604), (900, 588), (900, 680), (0, 680)], fill=255)), GREY, angle=-12, gap=7.0, press=0.9)
    for at, r in (((330, 640), 22), ((700, 630), 16), ((820, 652), 12)):
        p.ring(at, r, DARK_GREY, width=4, squash=0.45)
    # The Earth, coloured round him: a big blue ball with white clouds, ringed dark.
    c, r = (612, 228), 200

    def him(d, grow=0):
        d.ellipse((head[0] - ring_r - 14 - grow, head[1] - ring_r - 14 - grow, head[0] + ring_r + 14 + grow, head[1] + ring_r + 14 + grow), fill=255)
        d.ellipse((body[0] - 72 - grow, body[1] - 64 - grow, body[0] + 72 + grow, body[1] + 74 + grow), fill=255)
    earth = p.shape(lambda d: d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)) * (1.0 - p.shape(him))
    p.scribble(earth, BLUE, angle=32, gap=6.0, press=0.95)
    p.blob(_cloud((640, 92), 26), WHITE, press=1.0, gap=4.0, angle=0)
    p.blob(_cloud((742, 222), 18), WHITE, press=1.0, gap=4.0, angle=8)
    p.blob(_cloud((560, 160), 14), WHITE, press=1.0, gap=4.0, angle=-6)
    edge = p.shape(lambda d: d.ellipse((c[0] - r - 5, c[1] - r - 5, c[0] + r + 5, c[1] + r + 5), outline=255, width=10)) * (1.0 - p.shape(lambda d: him(d, 6)))
    p.lay(edge, NAVY, 0.95)
    for at, size in (((90, 78), 30), ((250, 160), 18), ((70, 300), 22), ((330, 50), 15), ((866, 460), 22), ((868, 60), 16), ((360, 300), 13)):
        p.star(at, size, YELLOW)
    # The pod on the Moon, at the bottom left: a grey dome on three legs, its round window, and
    # the gold light on its top, shining.
    pod, pw = (168, 500), 80
    for dx in (-50, 0, 50):
        p.line(((pod[0] + dx * 0.7, pod[1] + 30), (pod[0] + dx, 598)), DARK_GREY, 10, 0.6)
        p.line(((pod[0] + dx - 15, 600), (pod[0] + dx + 15, 600)), DARK_GREY, 9, 0.4)
    dome = [(pod[0] + pw * math.cos(a), pod[1] - 0.95 * pw * math.sin(a)) for a in np.linspace(0, math.pi, 18)]
    p.blob(dome + [(pod[0] - pw, pod[1] + 36), (pod[0] + pw, pod[1] + 36)], GREY, outline=DARK_GREY, width=8, press=0.95, gap=5.0)
    p.disc((pod[0] + 6, pod[1] - 14), 24, SKY, outline=NAVY, width=6, press=1.0, gap=3.0)
    lamp = (pod[0], pod[1] - 0.95 * pw - 20)
    p.line(((lamp[0], lamp[1] + 22), (lamp[0], lamp[1] + 8)), DARK_GREY, 8, 0.3)
    p.disc(lamp, 17, YELLOW, outline=ORANGE, width=6, press=1.0, gap=3.0)
    for k in range(9):
        a = math.radians(190 + k * 20)
        p.line(((lamp[0] + 27 * math.cos(a), lamp[1] + 27 * math.sin(a)), (lamp[0] + 50 * math.cos(a), lamp[1] + 50 * math.sin(a))), ORANGE, 6, 0.4)
    # The dotted way: from him, up and over to the left, and down to the pod, with an arrow.
    u = np.linspace(0.0, 1.0, 80)[:, None]
    start, bend, end = np.array([408.0, 368.0]), np.array([290.0, 200.0]), np.array([222.0, 386.0])
    way = (1 - u) ** 2 * start + 2 * (1 - u) * u * bend + u * u * end
    for i in range(0, 72, 7):
        p.line(way[i:i + 4], BLACK, 10, 0.3, press=1.0)
    tip, back = way[-1], way[-6]
    d = (tip - back) / np.linalg.norm(tip - back)
    side = np.array([-d[1], d[0]])
    p.line((tip - d * 36 + side * 24, tip, tip - d * 36 - side * 24), BLACK, 10, 0.5, press=1.0)
    # The panda: his round body, black legs, his head with its ears and eye patches, and a smile.
    p.disc(body, 62, WHITE, outline=BLACK, press=0.5, gap=9.0, squash=1.05)
    p.blob(((body[0] - 40, body[1] + 44), (body[0] - 50, body[1] + 92), (body[0] - 12, body[1] + 96), (body[0] - 8, body[1] + 54)), BLACK, press=0.95, gap=5.0)
    p.blob(((body[0] + 8, body[1] + 54), (body[0] + 12, body[1] + 96), (body[0] + 50, body[1] + 92), (body[0] + 40, body[1] + 44)), BLACK, press=0.95, gap=5.0)
    p.disc((head[0] - 50, head[1] - 46), 24, BLACK, press=0.95, gap=4.0)
    p.disc((head[0] + 50, head[1] - 46), 24, BLACK, press=0.95, gap=4.0)
    p.disc(head, 60, WHITE, outline=BLACK, width=6, press=0.5, gap=9.0)
    p.disc((head[0] - 22, head[1] - 4), 17, BLACK, press=0.95, gap=3.0, squash=1.3, turn=-30)
    p.disc((head[0] + 22, head[1] - 4), 17, BLACK, press=0.95, gap=3.0, squash=1.3, turn=30)
    p.dot((head[0] - 19, head[1] - 9), 6, WHITE)
    p.dot((head[0] + 19, head[1] - 9), 6, WHITE)
    p.disc((head[0], head[1] + 20), 8, BLACK, press=1.0, gap=3.0, squash=0.7)
    p.smile((head[0], head[1] + 26), 20, BLACK, 5)
    # The shoot, held to his chest: a green stalk with a ring on it, and two big leaves out to
    # either side under his collar; his arms round its foot, black.
    x, y = body
    p.line(((x + 2, y + 40), (x - 2, y + 4), (x + 6, y - 34)), DARK_GREEN, 11, 0.6)
    p.line(((x - 10, y + 2), (x + 10, y + 4)), DARK_GREEN, 6, 0.3)
    p.blob(((x + 4, y - 26), (x + 48, y - 50), (x + 98, y - 44), (x + 44, y - 18)), GREEN, outline=DARK_GREEN, width=5, press=1.0, gap=3.0)
    p.blob(((x, y - 12), (x - 44, y - 36), (x - 94, y - 26), (x - 40, y - 2)), GREEN, outline=DARK_GREEN, width=5, press=1.0, gap=3.0)
    p.blob(((x - 58, y - 6), (x - 74, y + 26), (x - 46, y + 44), (x - 4, y + 36), (x - 24, y + 16)), BLACK, press=0.95, gap=5.0)
    p.blob(((x + 58, y - 6), (x + 74, y + 26), (x + 46, y + 44), (x + 4, y + 36), (x + 24, y + 16)), BLACK, press=0.95, gap=5.0)
    # The helmet: a big circle round his head, light blue, with a dark ring, a shine, and its
    # grey collar on his shoulders.
    hc = (head[0], head[1] - 8)
    p.scribble(p.shape(lambda d: d.ellipse((hc[0] - ring_r - 7, hc[1] - ring_r - 7, hc[0] + ring_r + 7, hc[1] + ring_r + 7), fill=255))
               * (1.0 - p.shape(lambda d: d.ellipse((hc[0] - ring_r + 7, hc[1] - ring_r + 7, hc[0] + ring_r - 7, hc[1] + ring_r - 7), fill=255))), SKY, gap=3.5, press=1.0)
    p.ring(hc, ring_r, NAVY, width=8)
    p.line(_arc(hc, ring_r - 20, 200, 248, 12), WHITE, 11, 0.6, press=1.0)
    p.blob(((head[0] - 58, hc[1] + ring_r - 10), (head[0] + 58, hc[1] + ring_r - 10), (head[0] + 64, hc[1] + ring_r + 12), (head[0] - 64, hc[1] + ring_r + 12)),
           GREY, outline=DARK_GREY, width=6, press=0.95, gap=4.0)


DRAWINGS = dict(earth=earth, bamboo=bamboo, panda_helmet=panda_helmet, pod=pod, seed=seed, keepers=keepers, plan=plan)


if __name__ == "__main__":
    print(made_sheet())
