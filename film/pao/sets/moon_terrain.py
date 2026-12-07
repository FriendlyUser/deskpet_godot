"""The Moon's ground round Sanctuary Dome-04: how high it is at any place, and its meshes.

    height(x, y)         how high the ground is at a place of the moon set (or at many places)
    ground()             the whole plain, as corners, triangles and colours for stage.shape
    patch(middle, ...)   a finer piece of it, to lay over the plain where a camera looks closely
    rocks(...)           boulders, all of them as one mesh
    scatter(...)         where boulders lie

The moon set's middle is the top of the dome, so the plain is 48 m below: GROUND. Everything
here is numbers only (numpy, no Blender), and nothing is random without a seed: the ground is
the same every time, so a place found once (a ridge, a crater's rim) stays where it is.

The plain is made for an eye on the dome's crown. Its mesh is a web round the dome: a ring of
it is as wide as it is far away, so a metre near the dome's foot and a hill at the horizon
cost the same.
"""
import math

import numpy as np

from .. import world

GROUND = -world.DOME                        # the plain, in the moon set: the dome's floor
FAR = 4000.0                                # how far the ground goes: the camera sees to 5,000
ROUND = 360                                 # the web's spokes: one a degree
INSIDE = (3.0, 12.0, 22.0, 32.0, 40.0, 46.0)   # its rings under the dome, where nothing needs to be fine
PAD = 60.0                                  # the ground is level this far from the middle of a dome


def bearing(degrees, far=1.0):
    """A place on the plain by its bearing from the dome: degrees round from +y (the way the
    ending looks) towards +x, and how far out."""
    a = math.radians(degrees)
    return (far * math.sin(a), far * math.cos(a))


# Where things stand on the plain: (x, y). The terrain is level under each dome, makes the
# pod's ridge, and keeps its craters off the pipes.
RUINS = [bearing(158, 235), bearing(197, 470), bearing(176, 690), bearing(-30, 560), bearing(85, 380)]     # the sister domes' middles
KINDS = ["a", "b", "a", "b", "a"]           # which of moon_ruin.forma's two ruins stands at each
TURNS = [40.0, 200.0, 290.0, 110.0, 160.0]  # and how each is turned, in degrees
POD = bearing(5.0, 186.0)                   # the escape pod, on its ridge, the way the film ends
RIDGE_WAY = -8.0                            # the bearing the ridge runs along, away from the dome: across the sun's way
# The ridge: how high, how long each way along it, how wide its sunny side and its dark side,
# how far beyond the pod it is highest, and how far its crest passes on the pod's sunny side:
# the pod stands down on the dark side, in the ridge's shadow, so that only its light shows.
RIDGE = dict(high=14.0, long=110.0, sunny=55.0, dark=24.0, ahead=30.0, crest=-14.0)
# The pipes run from dome to dome: each a line of places on the plain.
PIPES = [
    [bearing(158, 49.5), bearing(158, 185.5)],
    [(RUINS[0][0] - 46.0, RUINS[0][1] - 22.0), (-60.0, -330.0), (RUINS[1][0] + 40.0, RUINS[1][1] + 30.0)],
    [(RUINS[0][0] + 6.0, RUINS[0][1] - 50.0), (70.0, -470.0), (RUINS[2][0] + 2.0, RUINS[2][1] + 50.0)],
    [bearing(-30, 49.5), bearing(-30, 510.5)],
    [bearing(85, 49.5), bearing(85, 330.5)],
]
# Where a pipe is torn and vents: which pipe, and how far along it from its start, in metres.
BREAKS = [(0, 96.0), (1, 150.0), (2, 205.0), (3, 260.0), (4, 150.0)]
# The beacon masts: beside the pipes and the ruins, each a little off its pipe.
MASTS = [bearing(150, 150.0), bearing(186, 330.0), bearing(170, 560.0), bearing(-26, 330.0), bearing(80, 250.0)]


def _smooth(a, b, v):
    """0 below a, 1 above b, eased between. Works on arrays."""
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


_TABLES = {}


def _table(seed):
    if seed not in _TABLES:
        _TABLES[seed] = np.random.default_rng(1969 + seed).random((256, 256))
    return _TABLES[seed]


def noise(x, y, seed=0):
    """A number from 0 to 1 that wanders smoothly over the plain: the same at the same place."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    table = _table(seed)
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = table[ix & 255, iy & 255], table[(ix + 1) & 255, iy & 255]
    c, d = table[ix & 255, (iy + 1) & 255], table[(ix + 1) & 255, (iy + 1) & 255]
    return (a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy


def rough(x, y, seed=0, layers=4):
    """Noise on noise, finer and fainter each time: from about -0.5 to 0.5."""
    total, most, strength = 0.0, 0.0, 1.0
    x, y = np.asarray(x, float), np.asarray(y, float)
    for layer in range(layers):
        total = total + strength * noise(x, y, seed * 31 + layer)
        most += strength
        x, y, strength = x * 2.03 + 11.7, y * 2.03 + 5.3, strength * 0.5
    return total / most - 0.5


def _rolling(x, y):
    """The plain before anything has hit it: swells, wrinkles, and hills at the horizon."""
    r = np.hypot(x, y)
    z = 7.0 * rough(x / 520.0, y / 520.0, 1, 3) + 1.6 * rough(x / 120.0, y / 120.0, 2, 3) + 0.45 * rough(x / 27.0, y / 27.0, 3, 2)
    # Wrinkle ridges: long low welts in the old lava, which a low sun picks out. They follow
    # the lines where a slow noise passes through its middle, in some parts of the plain only.
    fold = 1.0 - np.abs(2.0 * noise(x / 420.0 + 3.1, y / 420.0 + 8.4, 4) - 1.0)
    z = z + 9.0 * fold ** 4 * _smooth(0.42, 0.62, noise(x / 1100.0, y / 1100.0, 5)) * _smooth(140.0, 330.0, r)
    # Towards the horizon the ground rises into old worn hills, so that the plain ends in a
    # skyline and not in the edge of a sheet.
    # They are kept low (a degree or so above the eye on the crown), so that the Earth stands clear of them.
    z = z + _smooth(1300.0, 3900.0, r) * (22.0 + 110.0 * noise(x / 1500.0, y / 1500.0, 6) ** 1.5 + 30.0 * rough(x / 420.0, y / 420.0, 7, 3))
    return z


def _apart(px, py, line):
    """How far a place is from a line of places (a pipe)."""
    best = np.inf
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        wx, wy = bx - ax, by - ay
        k = np.clip(((px - ax) * wx + (py - ay) * wy) / (wx * wx + wy * wy), 0.0, 1.0)
        best = min(best, math.hypot(px - ax - k * wx, py - ay - k * wy))
    return best


def _ridge_frame(x, y):
    """A place as the pod's ridge sees it: how far along its crest from the pod (away from
    the dome), and how far across (towards its dark side, the side away from the sun)."""
    ax, ay = bearing(RIDGE_WAY)
    cx, cy = bearing(RIDGE_WAY + 90.0)
    px, py = x - POD[0], y - POD[1]
    return px * ax + py * ay, px * cx + py * cy


def _craters():
    """Every crater: (x, y, how wide from its middle to its rim, how deep, how high its rim).
    A few big ones are put where the views want them. The rest are scattered: as many in a
    ring of the plain twice as far away, and as much bigger, so that from the crown the
    plain looks as pitted far off as it does near."""
    placed = [(-640.0, 930.0, 210.0), (310.0, 650.0, 120.0), (-450.0, -790.0, 165.0), (345.0, -570.0, 125.0), (760.0, -170.0, 220.0),
              (-830.0, -60.0, 250.0), (-470.0, 170.0, 100.0), (175.0, 400.0, 62.0), (-150.0, 330.0, 48.0), (-95.0, -205.0, 40.0),
              (230.0, -330.0, 52.0), (-330.0, -250.0, 70.0), (1500.0, 900.0, 330.0), (-1400.0, 1500.0, 380.0), (300.0, -1700.0, 420.0),
              (-1900.0, -600.0, 360.0), (900.0, 1900.0, 300.0), (1800.0, -1100.0, 340.0)]
    rng = np.random.default_rng(5000)
    found = list(placed)
    for _ in range(2600):
        if len(found) >= 330:
            break
        far = 75.0 * (3400.0 / 75.0) ** rng.uniform()
        around = rng.uniform(0.0, 2.0 * math.pi)
        wide = far * rng.uniform(0.022, 0.085) * rng.choice((1.0, 1.0, 1.0, 1.6))
        x, y = far * math.sin(around), far * math.cos(around)
        if far - wide * 1.25 < PAD + 12.0:
            continue
        if any(math.hypot(x - sx, y - sy) < PAD + 8.0 + wide * 1.25 for sx, sy in RUINS):
            continue
        along, across = _ridge_frame(x, y)
        if -RIDGE["long"] - 20.0 < along - RIDGE["ahead"] < RIDGE["long"] + 20.0 and -RIDGE["sunny"] - wide < across - RIDGE["crest"] < RIDGE["dark"] + 30.0 + wide:
            continue
        if any(math.hypot(x - mx, y - my) < 14.0 + wide * 1.3 for mx, my in MASTS):
            continue
        if any(_apart(x, y, line) < 7.0 + wide * 1.15 for line in PIPES):
            continue
        # Two craters of a size do not overlap by much; a small one may sit in a big one.
        if any(math.hypot(x - ox, y - oy) < 0.8 * (wide + ow) and wide > 0.3 * ow for ox, oy, ow in found):
            continue
        found.append((x, y, wide))
    out = []
    for x, y, wide in sorted(found, key=lambda c: -c[2]):
        deep = (0.30 if wide < 60.0 else 0.24) * wide ** 0.9
        out.append((x, y, wide, deep, 0.075 * wide))
    return out


CRATERS = _craters()


def _hit(z, x, y):
    """The plain with its craters in it: the big ones first, so a small one cuts into a big one."""
    for cx, cy, wide, deep, rim in CRATERS:
        near = (np.abs(x - cx) < 3.3 * wide) & (np.abs(y - cy) < 3.3 * wide)
        if not near.any():
            continue
        t = np.hypot(x[near] - cx, y[near] - cy) / wide
        was = z[near]
        bowl = was * (0.25 + 0.75 * t * t) + rim - (deep + rim) * np.clip(1.0 - t * t, 0.0, 1.0) ** 1.6
        apron = was + rim * np.maximum(t, 1.0) ** -4.5
        z[near] = np.where(t < 1.0, bowl, apron)
    return z


def _level(z, x, y):
    """Level ground where the domes stand: this one, and each of its sisters."""
    z = z * _smooth(PAD, PAD + 55.0, np.hypot(x, y))
    for (sx, sy), high in zip(RUINS, PADS):
        z = high + (z - high) * _smooth(PAD - 4.0, PAD + 40.0, np.hypot(x - sx, y - sy))
    return z


def _ridge(x, y):
    """The pod's ridge, to add to the plain: a long whaleback that runs away from the dome,
    easy on the side the sun is on and steep on the other, so that its far side is black."""
    along, across = _ridge_frame(x, y)
    across = across - RIDGE["crest"]                        # the pod stands just on the sunny side of the crest
    run = np.clip((along - RIDGE["ahead"]) / RIDGE["long"], -1.0, 1.0)
    high = RIDGE["high"] * (1.0 - run * run) ** 1.5 * (0.82 + 0.36 * noise(along / 34.0, 0.5, 8))
    side = np.where(across < 0.0, np.clip(-across / RIDGE["sunny"], 0.0, 1.0), np.clip(across / RIDGE["dark"], 0.0, 1.0))
    return high * 0.5 * (1.0 + np.cos(math.pi * side))


def height(x, y):
    """How high the ground is at a place of the moon set: one place, or arrays of them."""
    one = np.ndim(x) == 0 and np.ndim(y) == 0
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    x, y = np.broadcast_arrays(x, y)
    shape = x.shape
    x, y = x.ravel(), y.ravel()
    z = _level(_hit(_rolling(x, y), x, y), x, y) + _ridge(x, y)
    # A shelf for the pod's feet, on the crest.
    shelf = _smooth(5.5, 11.0, np.hypot(x - POD[0], y - POD[1]))
    z = SHELF + (z - SHELF) * shelf
    z = GROUND + z
    return float(z[0]) if one else z.reshape(shape)


# The young craters, whose rays of pale dust still lie over the plain: (x, y, how wide). Each
# throws a dozen streaks, as long as several of its own widths.
YOUNG = [(175.0, 400.0, 62.0), (-95.0, -205.0, 40.0), (-640.0, 930.0, 210.0), (345.0, -570.0, 125.0)]


def albedo(x, y):
    """How pale the dust is at some places, about 1: darker in the old lava of the maria and on
    the floors of old craters, paler in the rays thrown out by the young ones, and darkest on
    the dead valley's floor inside the dome."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    sea = _smooth(0.42, 0.68, noise(x / 1100.0 + 2.7, y / 1100.0 + 1.3, 9))
    a = (1.0 - 0.2 * sea) * (0.93 + 0.14 * noise(x / 70.0, y / 70.0, 10))
    for cx, cy, wide, _, _ in CRATERS[:160]:
        near = (np.abs(x - cx) < wide) & (np.abs(y - cy) < wide)
        if near.any():
            t = np.hypot(x[near] - cx, y[near] - cy) / wide
            a[near] = a[near] * (1.0 - 0.1 * (1.0 - _smooth(0.55, 0.95, t)))
    rng = np.random.default_rng(77)
    for cx, cy, wide in YOUNG:
        d = np.hypot(x - cx, y - cy)
        t = d / wide
        round_ = np.arctan2(y - cy, x - cx)
        rays = np.zeros_like(a)
        for _ in range(13):
            way, long_ = rng.uniform(-math.pi, math.pi), wide * rng.uniform(2.5, 8.0)
            off = np.abs((round_ - way + math.pi) % (2.0 * math.pi) - math.pi) * d          # how far from the streak's middle line, in metres
            rays = np.maximum(rays, np.exp(-(off / (0.22 * wide)) ** 2) * (1.0 - _smooth(0.3 * long_, long_, d)))
        blanket = (1.0 - _smooth(1.0, 2.2, t)) * _smooth(0.7, 1.0, t)                         # the bright ring of ejecta just outside the rim
        a = a + (0.38 * rays + 0.3 * blanket + 0.18 * (1.0 - _smooth(0.0, 1.0, t))) * _smooth(0.85, 1.05, np.maximum(t, 0.0) + 0.2)
    inside = 1.0 - _smooth(world.DOME - 3.0, world.DOME, np.hypot(x, y))
    return a * (1.0 - 0.45 * inside)


def _first(places):
    """How high the untouched plain is at some places: what a dome's pad is levelled to."""
    x, y = np.array([p[0] for p in places], float), np.array([p[1] for p in places], float)
    return _hit(_rolling(x, y), x, y)


PADS = [float(v) for v in _first(RUINS)]                    # how high each sister dome's pad is, above GROUND
SHELF = 0.0                                                 # the pod's shelf: found below, once the ridge can be asked
SHELF = float((_level(_first([POD]), np.array([POD[0]]), np.array([POD[1]])) + _ridge(np.array([POD[0]]), np.array([POD[1]])))[0])


def rings():
    """How far out each ring of the web is: a few under the dome, then each a spoke's width
    beyond the last, to FAR."""
    out = list(INSIDE)
    far, grow = 50.0, 1.0 + 2.0 * math.pi / ROUND
    while far < FAR:
        out.append(far)
        far *= grow
    out.append(FAR)
    return np.array(out)


def ground(sunk=()):
    """The plain as one mesh: its corners (n, 3) and triangles (m, 3). `sunk` is a list of
    (x, y, how far) round which the plain is let down out of sight, because a `patch` lies
    over it there. `albedo` gives the colour of each corner."""
    far = rings()
    around = np.arange(ROUND) * (2.0 * math.pi / ROUND)
    x = np.concatenate([[0.0], (far[:, None] * np.sin(around)[None, :]).ravel()])
    y = np.concatenate([[0.0], (far[:, None] * np.cos(around)[None, :]).ravel()])
    z = height(x, y)
    for sx, sy, wide in sunk:
        z = z - 2.5 * (1.0 - _smooth(wide - 9.0, wide - 3.0, np.hypot(x - sx, y - sy)))
    n = len(far)
    k = np.arange(ROUND)
    k2 = (k + 1) % ROUND
    fan = np.stack([np.zeros(ROUND, np.int64), 1 + k2, 1 + k], axis=1)                 # round the middle, anticlockwise seen from above
    a = (1 + np.arange(n - 1)[:, None] * ROUND + k[None, :]).ravel()                   # this ring, this spoke
    b = (1 + np.arange(n - 1)[:, None] * ROUND + k2[None, :]).ravel()                  # this ring, the next spoke (clockwise)
    triangles = np.concatenate([fan, np.stack([a, b + ROUND, a + ROUND], 1), np.stack([a, b, b + ROUND], 1)])
    return np.stack([x, y, z], axis=1), triangles


def patch(middle, wide=70.0, cell=0.7, skirt=7.0):
    """A square of the ground round a place, `wide` across, with a corner every `cell`
    metres: finer than the plain is there. Its rim dips under the plain (over the last
    `skirt` metres), so the two need not meet corner for corner. Give `ground` the same
    place and `wide / 2` as `sunk`, and the plain keeps out of its way."""
    n = int(round(wide / cell)) + 1
    line = np.linspace(-wide / 2.0, wide / 2.0, n)
    x, y = np.meshgrid(middle[0] + line, middle[1] + line, indexing="xy")
    edge = wide / 2.0 - np.maximum(np.abs(x - middle[0]), np.abs(y - middle[1]))
    z = height(x, y) - 3.0 * (1.0 - _smooth(0.0, skirt, edge))
    corners = np.stack([x.ravel(), y.ravel(), z.ravel()], axis=1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="xy")
    a = (j * n + i).ravel()
    triangles = np.concatenate([np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)])
    return corners, triangles


def _stone(rng, lumps=1.0):
    """One boulder about a metre across: a ball of twenty faces, each cut in four, pulled out of shape."""
    t = (1.0 + math.sqrt(5.0)) / 2.0
    corners = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
    faces = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
                      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    corners /= np.linalg.norm(corners, axis=1, keepdims=True)
    middles, found, cut = [], {}, []
    for f in faces:
        mid = []
        for p, q in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            key = (min(p, q), max(p, q))
            if key not in found:
                found[key] = len(corners) + len(middles)
                m = corners[p] + corners[q]
                middles.append(m / np.linalg.norm(m))
            mid.append(found[key])
        cut += [[f[0], mid[0], mid[2]], [f[1], mid[1], mid[0]], [f[2], mid[2], mid[1]], mid]
    corners = np.concatenate([corners, np.array(middles)])
    corners = corners * (1.0 + lumps * rng.uniform(-0.22, 0.22, (len(corners), 1)))
    corners = corners * rng.uniform(0.62, 1.0, 3) * np.array([0.5, 0.5, 0.4])
    return corners, np.array(cut)


def rocks(places, sizes, seed=7):
    """Boulders as one mesh: one at each place (x, y) of `places`, about `sizes` metres
    across, sat a little into the ground. No two are the same."""
    rng = np.random.default_rng(seed)
    kinds = [_stone(rng) for _ in range(12)]
    places = np.asarray(places, float).reshape(-1, 2)
    sizes = np.broadcast_to(np.asarray(sizes, float), (len(places),))
    high = height(places[:, 0], places[:, 1])
    corners, triangles, at = [], [], 0
    for (x, y), size, z in zip(places, sizes, high):
        own, faces = kinds[rng.integers(len(kinds))]
        a = rng.uniform(0.0, 2.0 * math.pi)
        c, s = math.cos(a), math.sin(a)
        turned = own @ np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
        corners.append(turned * size + np.array([x, y, z + 0.1 * size]))
        triangles.append(faces + at)
        at += len(own)
    return np.concatenate(corners), np.concatenate(triangles)


def scatter(n, seed, near, far, sizes=(0.8, 3.5), keep=None):
    """Where `n` boulders lie, and how big each is: more of them close under the rims of
    craters, the rest anywhere between two distances from the dome. `keep`, if given, says
    for an (x, y) whether a boulder may lie there."""
    rng = np.random.default_rng(seed)
    places, big = [], []
    rims = [c for c in CRATERS if near < math.hypot(c[0], c[1]) < far and 8.0 < c[2] < 140.0]
    while len(places) < n:
        if rims and rng.uniform() < 0.6:
            cx, cy, wide = rims[rng.integers(len(rims))][:3]
            a, r = rng.uniform(0.0, 2.0 * math.pi), wide * rng.uniform(0.9, 1.7)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        else:
            x, y = bearing(rng.uniform(0.0, 360.0), near * (far / near) ** rng.uniform())
        r = math.hypot(x, y)
        if not near < r < far or (keep is not None and not keep(x, y)):
            continue
        if any(math.hypot(x - sx, y - sy) < PAD - 8.0 for sx, sy in RUINS):
            continue
        places.append((x, y))
        # A boulder far away has to be a big one to be seen at all.
        big.append(rng.uniform(sizes[0], sizes[1]) * rng.choice((0.6, 1.0, 1.0, 1.7)) * max(1.0, (r / 260.0) ** 0.7))
    return np.array(places), np.array(big)
