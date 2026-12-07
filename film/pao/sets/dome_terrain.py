"""The valley floor of Sanctuary Dome-04: how high it is anywhere, and its mesh.

    height(x, y)       how high the ground is at places of the dome set (numbers or arrays)
    ground(x, y)       how high the mesh itself is there: the same, where it matters, and exactly
                       what is drawn, so that Pao's feet are on it
    mesh()             the whole floor as corners, triangles and colours, for stage.shape
    stones()           where the stones lie: places, sizes, turns and which of three shapes
    stalks()           where the dead bamboo stands: the same, for the grove

The set's middle is the foot of the great tree, and z = 0 is the valley floor there. The floor
is a shallow bowl, flat in the middle and terraced towards the glass: five abandoned steps of
old fields. A dry riverbed winds through it from the right of the vault's door, past the tree,
to the far side. The vault's door is in a concrete wall at the valley's edge, with a bank of
earth over the vault behind it and a forecourt in front, which opens onto the valley floor
through a cutting in the terraces.

Everything here is numbers only (numpy, no Blender), and nothing is random without a seed: the
ground is the same every time, so a place found once stays where it is.
"""
import math

import numpy as np

from .. import world

R = world.DOME                         # the dome's radius: the floor is 96 m across
STEP = 0.4                             # how far apart the corners of the floor's mesh are
EDGE = 49.2                            # the mesh goes this far out: past the dome's foot wall, which hides its edge

# The terraces: five steps of old fields round the valley, from TERRACES out to the glass.
TERRACES = 27.0                        # where the first step starts, from the middle (it wanders by a few metres)
TREAD = 1.25                           # how high each step is
CLIMB = 0.36                           # how steeply the steps climb, on average: metres up a metre out

# The vault's door (props/door.forma, turned to face the tree): its wall stands across x from -5
# to 5, its face at y = DOOR_Y, and it is 6 m high. A bank of earth lies over the vault behind
# it; in front, a forecourt is cut down to the valley floor between two wing walls that hold the
# bank back (dome_valley.forma builds them with the same numbers).
DOOR_Y = world.DOOR[1]
BANK = 5.85                            # the top of the bank, just under the top of the door's wall
WING = ((5.0, 0.0), (9.0, 7.0))        # each wing wall runs from here to there, as (across, forward from the wall)
FALL = 0.73                            # how steeply the bank falls towards the tree, in front of the wall
MOUTH = (2.0, 7.6)                     # the vault's mouth behind the doorway: half as wide, and how far back from the wall's face

# The dry riverbed: the line along its middle, from the near side of the dome to the far side.
RIVER_BENDS = [(14.5, -49.0), (12.5, -41.0), (14.5, -31.0), (11.0, -22.0), (13.5, -13.0), (18.0, -5.0),
               (18.5, 5.0), (14.0, 13.5), (9.0, 21.0), (8.5, 30.0), (4.0, 38.0), (-1.0, 49.5)]
BED = 2.0                              # half as wide as its flat bed
BANKS = 1.7                            # and how wide its sloping banks are
DEEP = 0.75                            # how far its bed is below the valley floor

# The grove of dead bamboo: its middle, how far out its stalks stand, and its clearing.
GROVE = (-10.5, -17.5)
GROVE_WIDE = 7.2
CLEARING = (-9.6, -18.6)               # where Pao acts: a small clearing a little off the grove's middle
CLEARING_WIDE = 2.3
LANDING = (0.0, -32.6)                 # the foot of the door's ramp, where the path into the grove starts


# ---------------------------------------------------------------- helpers

def _smooth(a, b, v):
    """0 at a, 1 at b, eased between (a may be more than b). Works on arrays."""
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


_TABLE = np.random.default_rng(404).random((256, 256))


def noise(x, y, seed=0):
    """A number from 0 to 1 that wanders smoothly over the floor: the same at the same place."""
    x, y = np.asarray(x, float) + 37.3 * seed, np.asarray(y, float) - 19.1 * seed
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _TABLE[ix & 255, iy & 255], _TABLE[(ix + 1) & 255, iy & 255]
    c, d = _TABLE[ix & 255, (iy + 1) & 255], _TABLE[(ix + 1) & 255, (iy + 1) & 255]
    return (a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy


def rough(x, y, seed=0, layers=3):
    """Noise of several sizes added up: from about -0.5 to 0.5."""
    out, weight, total = 0.0, 1.0, 0.0
    for k in range(layers):
        out = out + weight * noise(x * 2.0 ** k, y * 2.0 ** k, seed + 7 * k)
        total += weight
        weight *= 0.5
    return out / total - 0.5


def _curve(points, n):
    """A smooth line through some places (Catmull-Rom), as n places along it."""
    pts = np.asarray(points, float)
    pts = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for k in range(n):
        u = k / (n - 1) * (len(points) - 1)
        i = min(int(u), len(points) - 2)
        f = u - i
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        out.append(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    return np.array(out)


RIVER = _curve(RIVER_BENDS, 480)


def _to_river(x, y):
    """How far each place is from the middle of the riverbed, in metres."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    flat_x, flat_y = x.reshape(-1), y.reshape(-1)
    best = np.full(flat_x.shape, np.inf)
    for i in range(0, len(flat_x), 20000):
        dx = flat_x[i:i + 20000, None] - RIVER[None, :, 0]
        dy = flat_y[i:i + 20000, None] - RIVER[None, :, 1]
        best[i:i + 20000] = np.sqrt((dx * dx + dy * dy).min(axis=1))
    return best.reshape(x.shape)


def _forecourt(x, y):
    """1 inside the door's forecourt (between its wing walls, down to the valley floor), 0 outside.
    It reaches 0.5 m into the walls (which are 0.9 m thick, across x), so that the slope of the
    floor's mesh up to the bank behind them, one square of its grid wide, is hidden inside them
    and does not show in front of their faces in teeth. The floor is also kept down under the
    vault's mouth behind the doorway (dome_valley.forma roofs it over), so that it does not rise
    through the doorway itself."""
    x, v = np.asarray(x, float), np.asarray(y, float) - DOOR_Y
    (a, a0), (b, b0) = WING
    wide = a + (b - a) * np.clip((v - a0) / (b0 - a0), 0, 1)
    court = (v > -0.4) & (np.abs(x) < wide + 0.5) & (v < b0 + 0.6)
    mouth = (np.abs(x) < MOUTH[0]) & (v > -MOUTH[1]) & (v <= -0.4)
    return (court | mouth).astype(float)


def _cutting(x, y):
    """1 in the cutting through the terraces in front of the door, and over the bank behind its
    wing walls; 0 well away from them. The forecourt sits among the terraces (the door is 40 m
    out, they start at 27), so without it the first of them would stand across the forecourt's
    mouth as a ridge, and the way out of the vault would be a climb."""
    across, v = np.abs(np.asarray(x, float)), np.asarray(y, float) - DOOR_Y
    (a, a0), (b, b0) = WING
    wide = a + (b - a) * np.clip((v - a0) / (b0 - a0), 0, 1)       # the walls' inner faces, and then straight on
    return _smooth(wide + 6.0, wide + 1.0, across) * _smooth(22.0, 14.0, v)


def parts(x, y):
    """The floor's height at some places, and what it is made of there: a dictionary of arrays.
    `z` is the height; `river` is 1 in the riverbed and 0 out of it; `steep` is how much of a
    riser or a bank it is; `field` is 1 on the terraces."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    r = np.hypot(x, y)
    # The valley floor: nearly flat, with low swells, rising a little towards the terraces and
    # into a low mound round the tree, which buries the ends of its roots.
    z = 0.24 * rough(x / 11.0, y / 11.0, 1) + 0.05 * rough(x / 2.3, y / 2.3, 2) + 0.35 * _smooth(12.0, 30.0, r) + 0.35 * _smooth(16.0, 6.0, r)
    # The cutting in front of the door: its floor runs gently down to the forecourt's level.
    cutting = _cutting(x, y)
    z = z * (1 - cutting * (1 - _smooth(DOOR_Y + WING[1][1] + 0.4, DOOR_Y + WING[1][1] + 5.0, y)))
    # The terraces: the level they would have if they were a smooth slope, cut into flat treads
    # and steep risers. Their inner edge wanders, so the steps do not run in perfect circles.
    round_ = np.arctan2(y, x)                                   # read on a circle, so that the noise meets itself all the way round
    start = TERRACES + 3.0 * (noise(2.2 * np.cos(round_) + 9.0, 2.2 * np.sin(round_) + 9.0, 5) - 0.5) + 1.5 * rough(x / 9.0, y / 9.0, 6)
    level = CLIMB * np.maximum(0.0, r - start)
    u = level / TREAD
    k = np.floor(u)
    f = u - k
    stepped = TREAD * (k + _smooth(0.74, 0.95, f)) + 0.06 * f
    field = _smooth(0.0, 0.4, level) * (1 - cutting)
    z = z + stepped * (1 - cutting)
    # The bank over the vault, and the forecourt cut out of it in front of the door.
    across, forward = np.abs(x), y - DOOR_Y
    bank = (BANK - FALL * np.maximum(0.0, forward)) * _smooth(19.0, 11.0, across) * _smooth(-12.0, -2.0, forward)
    z = np.maximum(z, bank)
    court = _forecourt(x, y)
    z = z * (1 - court) + 0.0 * court
    # The riverbed: a flat bed with sloping banks, cut through the floor and through the steps.
    # Where it passes through the terraces, its bed climbs gently with them.
    d = _to_river(x, y)
    bed = -DEEP + 0.24 * np.maximum(0.0, r - 25.0) + 0.06 * rough(x / 1.7, y / 1.7, 9)
    river = _smooth(BED + BANKS, BED, d)
    z = z * (1 - river) + np.minimum(z, bed) * river
    # Nothing comes through the glass: the floor dives under it at the very edge.
    glass = np.sqrt(np.maximum(0.0, R * R - r * r)) - 0.45
    z = np.minimum(z, glass)
    steep = np.clip(_smooth(0.74, 0.95, f) * (1 - _smooth(0.95, 1.0, f)) * 4.0, 0, 1) * field
    return dict(z=z, river=river * (d < BED + BANKS), steep=steep, field=field * (1 - river), court=court)


def height(x, y):
    """How high the ground is at a place of the dome set (or at many places, as arrays)."""
    z = parts(x, y)["z"]
    return float(z) if np.ndim(z) == 0 else z


# ---------------------------------------------------------------- the mesh

def _grid():
    n = int(round(2 * EDGE / STEP)) + 1
    axis = -EDGE + STEP * np.arange(n)
    return axis, n


def ground(x, y):
    """How high the floor's mesh is at a place: the height at the four corners of its square
    of the grid, and the triangle the place is in, just as mesh() joins them. Where Pao walks
    the ground is smooth, and this is the same as height() to a millimetre; on a riser it is
    what is drawn."""
    axis, n = _grid()
    i = min(n - 2, max(0, int(math.floor((x + EDGE) / STEP))))
    j = min(n - 2, max(0, int(math.floor((y + EDGE) / STEP))))
    fx, fy = (x - axis[i]) / STEP, (y - axis[j]) / STEP
    xs = np.array([axis[i], axis[i + 1], axis[i + 1], axis[i]])
    ys = np.array([axis[j], axis[j], axis[j + 1], axis[j + 1]])
    z00, z10, z11, z01 = height(xs, ys)
    if fx >= fy:
        return float(z00 + fx * (z10 - z00) + fy * (z11 - z10))
    return float(z00 + fy * (z01 - z00) + fx * (z11 - z01))


def _linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _hue(text):
    return np.array([int(text.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def mesh():
    """The floor as corners (n, 3), triangles (m, 3) and colours (n, 3), as amounts of light:
    a square grid STEP apart, cut round to the dome. The colours say what the ground is: ash
    silt on the valley floor, a paler crust in the riverbed, dark earth on the risers and the
    banks, and dark humus round the tree. All of them greys, a little cold: nothing in the dome
    is warm but the lantern's gold (dome.PALETTE)."""
    axis, n = _grid()
    gx, gy = np.meshgrid(axis, axis, indexing="xy")
    p = parts(gx, gy)
    corners = np.stack([gx, gy, p["z"]], axis=-1).reshape(-1, 3)
    # Two triangles to a square, the diagonal from (i, j) to (i + 1, j + 1), as ground() has it.
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="xy")
    a = (j * n + i).reshape(-1)
    b, c, d = a + 1, a + n + 1, a + n
    triangles = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    r = np.hypot(corners[:, 0], corners[:, 1])
    keep = (r[triangles] < EDGE).all(axis=1)
    triangles = triangles[keep]
    used = np.unique(triangles)
    renumber = np.full(len(corners), -1)
    renumber[used] = np.arange(len(used))
    corners, triangles = corners[used], renumber[triangles]
    x, y = corners[:, 0], corners[:, 1]
    rr = r[used]
    flat = {k: v.reshape(-1)[used] for k, v in p.items()}
    # What the ground is, place by place, as on a screen; mixed, and then made amounts of light.
    shade = _hue(world.ASH)[None, :] * (0.93 + 0.16 * rough(x / 6.0, y / 6.0, 11)[:, None])
    fields = _hue("#86888c")[None, :] * (0.92 + 0.2 * rough(x / 4.0, y / 4.0, 12)[:, None])
    shade = shade + (fields - shade) * (flat["field"] * 0.8)[:, None]
    shade = shade + (_hue("#4f5155")[None, :] - shade) * (flat["steep"] * 0.75)[:, None]
    crust = _hue("#aaacb0")[None, :] * (0.94 + 0.12 * rough(x / 2.0, y / 2.0, 13)[:, None])
    shade = shade + (crust - shade) * (flat["river"] * 0.85)[:, None]
    humus = _smooth(15.0, 8.0, rr) * 0.7
    shade = shade + (_hue("#525458")[None, :] - shade) * humus[:, None]
    dust = _smooth(GROVE_WIDE + 2.5, GROVE_WIDE - 1.0, np.hypot(x - GROVE[0], y - GROVE[1])) * 0.55
    shade = shade + (_hue("#a2a4a8")[None, :] - shade) * dust[:, None]
    shade = shade + (_hue("#75777b")[None, :] - shade) * (flat["court"] * 0.6)[:, None]
    return corners.astype(np.float32), triangles.astype(np.int32), _linear(np.clip(shade, 0, 1)).astype(np.float32)


# ---------------------------------------------------------------- what lies and stands on it

def stones():
    """Where the stones lie: places (n, 3) sitting a little into the ground, sizes (n,), turns
    (n, 3) in degrees, and which of the three stone shapes each is (n,): mostly in the
    riverbed, some on the floor and the terraces, a few boulders by the bank."""
    rng = np.random.default_rng(7)
    at, size, kind = [], [], []
    # In the bed: along it, anywhere across its flat bottom.
    for _ in range(120):
        k = rng.integers(10, len(RIVER) - 10)
        (x0, y0), (x1, y1) = RIVER[k - 1], RIVER[k + 1]
        way = np.array([x1 - x0, y1 - y0]) / max(1e-9, math.hypot(x1 - x0, y1 - y0))
        side = rng.uniform(-BED * 1.05, BED * 1.05)
        x, y = RIVER[k][0] - way[1] * side, RIVER[k][1] + way[0] * side
        at.append((x, y))
        size.append(rng.choice([0.14, 0.18, 0.22, 0.28, 0.35, 0.45, 0.6, 0.8]))
        kind.append(rng.integers(0, 3))
    # Out on the floor and the terraces, but not on Pao's ways.
    while len(at) < 190:
        a, far = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(13 ** 2, 46 ** 2))
        x, y = far * math.cos(a), far * math.sin(a)
        if math.hypot(x - GROVE[0], y - GROVE[1]) < GROVE_WIDE + 2.5 or _forecourt(x, y) > 0 or (abs(x) < 4 and y < -28):
            continue
        at.append((x, y))
        size.append(rng.choice([0.2, 0.3, 0.4, 0.55, 0.8, 1.1]))
        kind.append(rng.integers(0, 3))
    # Boulders by the bank and in the terraces.
    for x, y, s in ((-13.5, -36.0, 1.9), (-15.8, -33.2, 1.2), (13.0, -35.5, 1.5), (24.0, -33.0, 2.3), (-30.0, -22.0, 2.0),
                    (-35.0, 9.0, 2.6), (31.0, 18.0, 1.8), (-6.0, 37.0, 2.2), (35.5, -12.0, 1.6)):
        at.append((x, y))
        size.append(s)
        kind.append(len(kind) % 3)
    at = np.array(at)
    size = np.array(size)
    z = np.array([ground(x, y) for x, y in at]) + 0.18 * size
    turn = np.stack([rng.uniform(-20, 20, len(at)), rng.uniform(-20, 20, len(at)), rng.uniform(0, 360, len(at))], axis=1)
    return np.column_stack([at, z]), size, turn, np.array(kind)


HERO = (CLEARING[0] - 1.5, CLEARING[1] + 1.2)           # the hero stalk: at the clearing's edge, on its side towards the tree


def stalks():
    """Where the dead bamboo stands, in the grove: places (n, 3), sizes (n,), turns (n, 3) in
    degrees, and which shape each is (n,): 0 tall, 1 middling, 2 thin, 3 a splintered stump,
    4 a top lying on the ground. They stand no closer than about half a metre, thicker and
    taller towards the grove's middle, and leave the clearing, the way into it from the door's
    landing, and the hero stalk's place (HERO) free."""
    rng = np.random.default_rng(23)
    g, c, h = np.array(GROVE), np.array(CLEARING), np.array(HERO)
    way = np.array(LANDING) - c
    long_ = np.linalg.norm(way)
    way = way / long_
    placed = []
    tries = 0
    while len(placed) < 150 and tries < 20000:
        tries += 1
        p = g + GROVE_WIDE * math.sqrt(rng.uniform(0.0, 1.0)) * np.array([math.cos(a := rng.uniform(0, 2 * math.pi)), math.sin(a)])
        q = p - c
        along = float(q @ way)
        across = abs(float(q[0] * way[1] - q[1] * way[0]))
        if np.linalg.norm(q) < CLEARING_WIDE or (0 < along < long_ and across < 1.1) or np.linalg.norm(p - h) < 0.7:
            continue
        # Fewer stalks towards the grove's edge, which wanders.
        edge = np.linalg.norm(p - g) / GROVE_WIDE
        if rng.uniform() < 0.8 * edge ** 3 + 0.25 * (noise(p[0] / 2.5, p[1] / 2.5, 31) - 0.3):
            continue
        if placed and np.min(np.linalg.norm(np.array(placed) - p, axis=1)) < 0.5:
            continue
        placed.append(p)
    placed = np.array(placed)
    n = len(placed)
    edge = np.linalg.norm(placed - g, axis=1) / GROVE_WIDE
    kind = np.where(rng.uniform(size=n) < 0.16, 3, np.where(edge < 0.45 + 0.3 * rng.uniform(size=n), 0, np.where(rng.uniform(size=n) < 0.55, 1, 2)))
    size = np.where(kind == 3, rng.uniform(0.45, 1.0, n), rng.uniform(0.8, 1.15, n))
    turn = np.stack([rng.uniform(-5, 5, n), rng.uniform(-5, 5, n), rng.uniform(0, 360, n)], axis=1)
    # Tops lying on the ground, between the stalks and in the clearing's edge.
    lying = []
    while len(lying) < 16:
        p = g + (GROVE_WIDE + 1.0) * math.sqrt(rng.uniform(0.0, 1.0)) * np.array([math.cos(a := rng.uniform(0, 2 * math.pi)), math.sin(a)])
        if np.linalg.norm(p - c) < CLEARING_WIDE - 0.6 or abs(float((p - c)[0] * way[1] - (p - c)[1] * way[0])) < 0.8 and 0 < float((p - c) @ way) < long_:
            continue
        lying.append(p)
    lying = np.array(lying)
    m = len(lying)
    places = np.vstack([placed, lying])
    z = np.array([ground(x, y) for x, y in places])
    z[n:] += 0.05
    kinds = np.concatenate([kind, np.full(m, 4)])
    sizes = np.concatenate([size, rng.uniform(0.8, 1.1, m)])
    turns = np.vstack([turn, np.stack([90.0 + rng.uniform(-3, 3, m), rng.uniform(-4, 4, m), rng.uniform(0, 360, m)], axis=1)])
    return np.column_stack([places, z]), sizes, turns, kinds
