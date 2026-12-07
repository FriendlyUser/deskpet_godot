"""Panda as a mesh, for a film.

The app's Panda is a model in three dimensions (characters/panda/_source/make_frames.py): a
function that says how far any point is from its surface, and another that says what is
painted there. The app draws flat frames from it. A film needs the surface itself, so this
script finds it: it asks the model about a grid of points, joins up the places where the
answer passes through nothing ("marching cubes"), and asks the painter for the colour at each
corner of the mesh that makes. Nothing of Panda's shape, markings or moves is written again
here: all of it is read from make_frames.py, so a change there shows in the film too.

    python3 -m kit.panda --turn .build/turn.npz    # from the film folder: one standing pose, for a look

Positions come out in metres, in Blender's directions: x to our right as we face Panda, y
away from us, z up. Panda faces -y, towards a camera in front of it. Needs numpy and
scikit-image.
"""
import hashlib
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "characters" / "panda" / "_source" / "make_frames.py"


def _load():
    """make_frames.py as a module. It only draws when it is run as a script."""
    name = "panda_make_frames"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


mf = _load()
F = np.float32

TALL = 1.2                               # how tall Panda stands in the film, in metres, to the tops of its ears
UNITS_TALL = 285.0                       # and in the model's own units
METRE = TALL / UNITS_TALL                # metres to a unit
CELL = 2.4                               # how fine the grid is, in units: about a centimetre
BLOCK = 4                                # the grid is asked about in blocks of this many cells each way
OFF = 0.12                               # a triangle's edge may pass this far from the true surface at its middle, in units
PAINTED = 0.05                           # and what is painted at its middle may differ this much, of 1, from what the mesh shows there
FINEST = 0.3                             # no edge is cut shorter than this, in units: about a millimetre
MOST = 220000                            # nor is a mesh cut any finer once it has this many corners
# The model's directions (x right, y up, z towards us) in Blender's (x right, y away, z up).
AXES = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])


def _far(model, x, y, z, step=200000):
    """How far each of a great many points is from the model, a part of them at a time."""
    out = np.empty(len(x), np.float32)
    for i in range(0, len(x), step):
        out[i:i + step] = model.far(x[i:i + step], y[i:i + step], z[i:i + step])
    return out


def _xyz(points):
    return tuple(np.ascontiguousarray(points[:, i], np.float32) for i in range(3))


def surface(model, cell=CELL, block=BLOCK):
    """The model's surface as corners (in units, in the model's own directions) and
    triangles. Most of the grid is nowhere near the surface, so the model is first asked
    about the middle of each block of cells, and only the blocks the surface could pass
    through are asked about cell by cell."""
    from skimage import measure
    centres = np.array([c for c, _ in model.bounds], float)
    reach = np.array([r for _, r in model.bounds], float)
    low = (centres - reach[:, None]).min(axis=0) - 2 * cell
    high = (centres + reach[:, None]).max(axis=0) + 2 * cell
    blocks = np.ceil((high - low) / (cell * block)).astype(int) + 1
    middle = (block - 1) / 2.0
    axes = [low[i] + cell * (np.arange(blocks[i]) * block + middle) for i in range(3)]
    bx, by, bz = np.meshgrid(*axes, indexing="ij")
    coarse = _far(model, bx.ravel().astype(F), by.ravel().astype(F), bz.ravel().astype(F)).reshape(bx.shape)
    # A block matters if the surface could be inside it or between it and the next: within
    # half a block's diagonal and a cell's of its middle. A tenth is added, as the model's
    # answers are not exact.
    near = np.abs(coarse) < (block + 1) / 2.0 * cell * math.sqrt(3.0) * 1.1 + 0.5
    grid = np.repeat(np.repeat(np.repeat(coarse, block, axis=0), block, axis=1), block, axis=2)
    ib, jb, kb = np.nonzero(near)
    if not len(ib):
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32)
    o = np.arange(block)
    oi, oj, ok = (v.ravel() for v in np.meshgrid(o, o, o, indexing="ij"))
    i = (ib[:, None] * block + oi[None, :]).ravel()
    j = (jb[:, None] * block + oj[None, :]).ravel()
    k = (kb[:, None] * block + ok[None, :]).ravel()
    grid[i, j, k] = _far(model, (low[0] + cell * i).astype(F), (low[1] + cell * j).astype(F), (low[2] + cell * k).astype(F))
    corners, triangles, _, _ = measure.marching_cubes(grid, level=0.0, spacing=(cell, cell, cell), allow_degenerate=False)
    # The triangles must go round anticlockwise seen from outside, which is the side on
    # which the distance is more than nothing: turned round if they hold less than nothing.
    a, b, c = (corners[triangles[:, i]].astype(float) for i in range(3))
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0:
        triangles = triangles[:, ::-1]
    return (corners + low).astype(np.float32), np.ascontiguousarray(triangles, np.int32)


def slope(model, x, y, z, e=0.45):
    """How fast the distance grows at each point, and which way: three numbers each. Where
    the model's answer is a true distance this is one unit long. It is longer where the
    model bends a part (an arm past its elbow), and shorter where two parts run together."""
    n = np.zeros((len(x), 3), np.float32)
    for kx, ky, kz in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)):
        n += _far(model, x + F(e * kx), y + F(e * ky), z + F(e * kz))[:, None] * np.array([kx, ky, kz], np.float32)
    return n / F(4 * e)


def facing(model, x, y, z, e=0.45):
    """Which way the surface faces at each point: the way the distance grows fastest."""
    n = slope(model, x, y, z, e)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)


def _settle(model, corners, times=2, most=3.0):
    """Corners moved on to the surface exactly: the grid puts them a hair off it. Each goes
    the way the distance falls, as far as the distance says, allowing for how fast it
    falls there (or a corner on a bent arm would overshoot the surface, and never settle).
    No corner moves more than `most` units at a time."""
    for _ in range(times):
        x, y, z = _xyz(corners)
        way = slope(model, x, y, z)
        steep = np.maximum(np.einsum("ij,ij->i", way, way), 0.25)
        step = way * (_far(model, x, y, z) / steep)[:, None]
        long_ = np.linalg.norm(step, axis=1)
        step *= np.minimum(1.0, most / np.maximum(long_, 1e-9))[:, None]
        corners = corners - step
    return corners.astype(np.float32)


def _split(model, corners, triangles, edges):
    """A mesh with these edges cut in two, each new corner put on the surface. A triangle
    with all three edges cut becomes four, one with two cut becomes three, and one with
    one cut becomes two, so no gap opens. Gives the corners, the triangles left as they
    were, and the new ones."""
    span = len(corners) + 1
    key = edges[:, 0].astype(np.int64) * span + edges[:, 1]
    order = np.argsort(key)
    key, edges = key[order], edges[order]
    first = len(corners)
    # A new corner goes from the middle of its edge to the surface, but no further than a
    # fifth of the edge's length. On a smooth surface it never needs to. Where the model has
    # no clean surface (the slit between its tail and its back) it would wander, the pieces
    # of the edge would be as long as the edge was, and the cutting would never end.
    middles = 0.5 * (corners[edges[:, 0]] + corners[edges[:, 1]])
    moved = _settle(model, middles) - middles
    reach = 0.2 * np.linalg.norm(corners[edges[:, 0]] - corners[edges[:, 1]], axis=1)
    moved *= np.minimum(1.0, reach / np.maximum(np.linalg.norm(moved, axis=1), 1e-9))[:, None]
    corners = np.concatenate([corners, (middles + moved).astype(np.float32)])

    def middle(p, q):
        """The new corner on each edge p-q, or -1 where that edge was not cut."""
        lo, hi = np.minimum(p, q).astype(np.int64), np.maximum(p, q)
        want = lo * span + hi
        at = np.clip(np.searchsorted(key, want), 0, len(key) - 1)
        return np.where(key[at] == want, first + at, -1)
    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
    n = (ab >= 0).astype(int) + (bc >= 0) + (ca >= 0)
    m = n == 3
    new = [np.stack([a[m], ab[m], ca[m]], 1), np.stack([ab[m], b[m], bc[m]], 1), np.stack([ca[m], bc[m], c[m]], 1), np.stack([ab[m], bc[m], ca[m]], 1)]
    for x, y, z, xy, yz in ((a, b, c, ab, bc), (b, c, a, bc, ca), (c, a, b, ca, ab)):
        m = (n == 1) & (xy >= 0)
        new += [np.stack([x[m], xy[m], z[m]], 1), np.stack([xy[m], y[m], z[m]], 1)]
        m = (n == 2) & (xy >= 0) & (yz >= 0)
        new += [np.stack([x[m], xy[m], z[m]], 1), np.stack([xy[m], yz[m], z[m]], 1), np.stack([xy[m], y[m], yz[m]], 1)]
    return corners, triangles[n == 0], np.concatenate(new).astype(np.int32)


def refine(model, corners, triangles, colour_at, off=OFF, painted=PAINTED, finest=FINEST, rounds=12, most=MOST):
    """The mesh made finer wherever it is too coarse for what it shows, and nowhere else.
    A triangle is cut into four where the middle of an edge, or its own middle, is not on
    the surface (a crease: where the head meets the body, the rim of an ear, between
    fingers), or where what is painted there is not what the mesh would show (the edge of
    an eye, of the black of its shoulders). The smooth of its belly is left coarse. Each
    round looks only at the triangles the last one made. It stops at `most` corners
    whatever is left to do: a pose the model cannot hold (an arm bent double) has no end
    of creases, and would otherwise be cut finer for ever."""
    colour = colour_at(corners)
    kept, fresh = np.zeros((0, 3), np.int32), triangles
    for _ in range(rounds):
        if not len(fresh):
            break
        p = [corners[fresh[:, i]] for i in range(3)]
        long_ = [np.linalg.norm(p[i] - p[(i + 1) % 3], axis=1) > 2 * finest for i in range(3)]
        bad = np.zeros(len(fresh), bool)
        for i in range(4):
            # The middle of each edge, and then of the triangle: where it is, what the mesh
            # shows there, and whether there is anything left to cut.
            if i < 3:
                at, shown, some = 0.5 * (p[i] + p[(i + 1) % 3]), 0.5 * (colour[fresh[:, i]] + colour[fresh[:, (i + 1) % 3]]), long_[i]
            else:
                at, shown, some = (p[0] + p[1] + p[2]) / 3.0, (colour[fresh[:, 0]] + colour[fresh[:, 1]] + colour[fresh[:, 2]]) / 3.0, long_[0] | long_[1] | long_[2]
            if not some.any():
                continue
            at = at[some].astype(np.float32)
            wrong = np.abs(_far(model, *_xyz(at))) > off
            wrong |= np.abs(colour_at(at) - shown[some]).max(axis=1) > painted
            bad[np.nonzero(some)[0][wrong]] = True
        if not bad.any() or len(corners) > most:
            break
        cut = np.concatenate([fresh[bad][:, [i, (i + 1) % 3]][long_[i][bad]] for i in range(3)])
        cut = np.unique(np.sort(cut, axis=1), axis=0)
        corners, kept, fresh = _split(model, corners, np.concatenate([kept, fresh]), cut)
        colour = np.concatenate([colour, colour_at(corners[len(colour):])])
    return corners, np.concatenate([kept, fresh])


def painted(model, points):
    """What is painted at some points of the surface (see `paint` in make_frames.py), how
    deep in its mouth each is, and how far each shines: its eyes are wet and its nose is
    polished, and the rest of it is fur."""
    x, y, z = _xyz(points)
    coat, deep = mf.paint(model, x, y, z)
    _, kind = model.far(x, y, z, what=True)
    hx, hy, hz = model.head_at
    shine = (kind == mf.NOSE_M).astype(np.float32)
    face = (kind == mf.HEAD_M) & (hz > 0)
    for side in (-1, 1):
        inside = F(mf.EYE_R) - np.sqrt((hx - F(side * mf.EYE[0])) ** 2 + (hy - F(mf.EYE[1])) ** 2)
        shine = np.maximum(shine, np.where(face, mf.glide(inside / F(0.8) + F(0.5)), 0).astype(np.float32))
    return coat, deep, shine


def rigid(frame, origin=(0.0, 0.0, 0.0)):
    """Where a part is, as a 4 x 4 matrix for Blender: turned as the part is turned (its
    squash and stretch left out), with a point of the part at its middle, in metres."""
    u, _, vt = np.linalg.svd(frame.M)
    if np.linalg.det(u @ vt) < 0:                           # one arm's frame is a mirror image: turn it back
        u[:, 0] = -u[:, 0]
    out = np.eye(4)
    out[:3, :3] = AXES @ (u @ vt) @ AXES.T
    out[:3, 3] = AXES @ frame.at(origin) * METRE
    return out


def sockets(model):
    """Where a film can hang things on it: 4 x 4 matrices and points, for Blender.

    head         the middle of its head (a helmet goes here)
    body         the middle of its belly
    chest        on the front of its chest, below its chin (something held to it goes here)
    ground       the point between its feet, facing as it faces
    arm_l, arm_r, foot_l, foot_r     each arm at its shoulder, each foot at its sole
    palm_l, palm_r                   the middle of each paw (a point), and
    palm_way_l, palm_way_r           the way that paw faces
    lips         just in front of its mouth (a point)

    "l" is the one on our left when it faces us."""
    high = mf.SHOULDER[1] - 30.0
    out = dict(head=rigid(model.head), body=rigid(model.upper, mf.BELLY), ground=rigid(model.ground),
               chest=rigid(model.upper, (0.0, high, mf.body_side(mf.BODY_FRONT, high))))
    for name, i in (("l", 0), ("r", 1)):
        out["arm_" + name] = rigid(model.arms[i])
        out["foot_" + name] = rigid(model.feet[i])
        out["palm_" + name] = AXES @ model.palms[i] * METRE
        out["palm_way_" + name] = AXES @ model.palm_ways[i]
    out["lips"] = AXES @ model.head.at((0.0, mf.MOUTH_Y - 2.0, model.lip_z + 2.0)) * METRE
    return out


def mesh(pose, cell=CELL, stand=True, off=OFF, finest=FINEST, most=MOST):
    """One pose as a mesh for Blender: a dictionary of arrays.

    corners      n x 3, metres, Blender's directions
    triangles    m x 3, which corners
    normals      n x 3, the way the surface faces at each corner
    colour       n x 3, what is painted there in full light, 0..1, as the screen shows it (sRGB)
    middle       n x 3, the same half way into shade
    shade        n x 3, and where the light does not reach
    ink          n, 1 where the paint is the same in light and shade (the glint of an eye)
    shine        n, 1 where it is wet or polished: its eyes and its nose
    lift         how far it was moved up to stand it, in metres
    and one entry for each socket (see `sockets`).

    With `stand`, the mesh is stood on the floor of a room: moved up or down until its
    lowest point is at the height the pose's `y` gives (nothing, unless it is in a hop).
    The app stands a pose on the floor of a picture seen from a little above, which is not
    the same thing, so that is not used here. Without `stand` the pose's `y` is taken as
    it is: for a pose in which it is carried, falling or floating.

    The mesh is cut finer where it does not yet show the model well, and stops being cut
    once it has `most` corners, so that a pose the model cannot draw cleanly still ends."""
    model = mf.Model(pose)
    corners, triangles = surface(model, cell)
    corners = _settle(model, corners, 1)

    def shown(points):
        """What the mesh must show at some points, for `refine`: the colour, and the shine."""
        coat, deep, shine = painted(model, points)
        return np.concatenate([coat.mid * deep[:, None], shine[:, None]], axis=1)
    corners, triangles = refine(model, corners, triangles, shown, off=off, finest=finest, most=most)
    x, y, z = _xyz(corners)
    normals = facing(model, x, y, z)
    coat, deep, shine = painted(model, corners)
    lift = float(model.pose["y"] - corners[:, 1].min()) if stand and len(corners) else 0.0
    corners = corners + np.array([0.0, lift, 0.0], np.float32)
    out = dict(corners=(corners @ AXES.T * METRE).astype(np.float32), triangles=triangles,
               normals=(normals @ AXES.T).astype(np.float32),
               colour=np.clip(coat.lit * deep[:, None], 0, 1).astype(np.float32),
               middle=np.clip(coat.mid * deep[:, None], 0, 1).astype(np.float32),
               shade=np.clip(coat.dark * deep[:, None], 0, 1).astype(np.float32),
               ink=coat.ink.astype(np.float32), shine=shine)
    for name, value in sockets(model).items():
        # Sockets go up with the mesh: a matrix by its last column, a point as it is, a way not at all.
        if value.shape == (4, 4):
            value[2, 3] += lift * METRE
        elif not name.startswith("palm_way"):
            value = value + np.array([0.0, 0.0, lift * METRE])
        out[name] = value
    out["lift"] = np.float32(lift * METRE)
    return out


def name_of(pose, cell=CELL, stand=True, off=OFF, finest=FINEST):
    """A short name for a pose's mesh, the same for the same pose: what its file is called."""
    text = repr((sorted(mf.neat(pose).items()), cell, stand, off, finest, TALL, 6))
    return hashlib.sha1(text.encode()).hexdigest()[:16]


def save(path, arrays):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, **arrays)


def main():
    import time
    args = sys.argv[1:]
    if args[:1] == ["--turn"] and len(args) > 1:
        pose = dict(mf.springs([mf.idle(0.0)] * 3, 12, False)[0], yaw=0.0)
        start = time.time()
        made = mesh(pose, cell=float(args[2]) if len(args) > 2 else CELL)
        print("corners %d, triangles %d, %.2f s" % (len(made["corners"]), len(made["triangles"]), time.time() - start))
        print("tall %.3f m, low %.4f m" % (made["corners"][:, 2].max(), made["corners"][:, 2].min()))
        save(args[1], made)
        return
    print(__doc__)


if __name__ == "__main__":
    main()
