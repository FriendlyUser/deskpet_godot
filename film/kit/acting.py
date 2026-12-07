"""Acting: Panda's moves, for a film, and the meshes they make.

A move is what it is in the app (characters/panda/_source/make_frames.py): a small function
of time that returns a pose, which is a dictionary of what differs from standing still. All
of the app's moves can be used here as they are (`clip`), cut together and blended (`blend`),
and new ones written the same way, with the same helpers (`mf.bump`, `mf.ramp`, `mf.hold`,
`mf.arm`, `mf.lids`, `mf.reach`...).

A film asks three things more of a pose than the app does, and they are given as extra keys:

    at        where the point between its feet is in the set, in metres: (x, y, z)
    heading   which way it faces in the set, in degrees: 0 is towards -y (a camera in front
              of the set), 90 is towards +x (our right), turning anticlockwise seen from above
    stand     False for a pose in which it is not stood on the floor (carried, falling,
              floating): the pose's own `y` is then how high it is, in units

The pose's own `yaw`, `x` and `z` still work, and turn or move it about that point: a move
taken from the app keeps the turn it was drawn with unless `clip` is told to face it front.

`bake` turns the poses of a shot into meshes, one file a frame, kept in a folder and made
again only when a pose changes.
"""
import json
import math
import multiprocessing
import os
import sys
from pathlib import Path

import numpy as np

from . import panda

mf = panda.mf
FPS = 24
EXTRA = ("at", "heading", "stand", "cell")                  # what a film adds to a pose
WALK = 0.55 * mf.IDLE_TALL                                   # how fast the app's waddle goes, in units a second
STEP = WALK * 0.64 / 2                                       # and how long one of its steps is, in units


# ---------------------------------------------------------------- moves

def clip(name, front=True):
    """One of the app's moves, by the name the app knows it by ("idle", "walk", "sit",
    "sleep", "dance", "dance_belly_drum", "dance_tick_tock", "dance_bamboo_snack",
    "action_nod_off", "drag", "fall", "react_pet", "react_eat", "fish_hold", "fish_reel"),
    as a function of time in seconds. What the app draws flat over a frame (stars, a
    bubble, dust) is left out. With `front`, the turn the app gave it is taken off, so it
    faces the way the film's `heading` says."""
    move = mf.CLIPS[name][1]

    def played(t):
        pose = {k: v for k, v in move(t).items() if k not in ("fx", "free", "level")}
        if front:
            pose["yaw"] = 0.0
        return pose
    return played


def long_(name):
    """How long one of the app's moves lasts, in seconds."""
    return mf.CLIPS[name][2]


def blend(a, b, k):
    """Part way from one pose to another: 0 is the first, 1 the second. Numbers go straight
    across; a setting only one of them has is taken from standing still in the other."""
    if k <= 0:
        return dict(a)
    if k >= 1:
        return dict(b)

    def across(x, y):
        if isinstance(x, (tuple, list)) and isinstance(y, (tuple, list)) and len(x) == len(y):
            return tuple(across(p, q) for p, q in zip(x, y))
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
            return x + (y - x) * k
        return x if k < 0.5 else y
    out = {}
    for key in set(a) | set(b):
        if key == "things":
            out[key] = a.get(key, ()) if k < 0.5 else b.get(key, ())
            continue
        rest = mf.BASE.get(key)
        x, y = a.get(key, b.get(key) if rest is None else rest), b.get(key, a.get(key) if rest is None else rest)
        out[key] = across(x, y)
    return out


def ease(t, start, length):
    """0 before `start`, 1 after `start + length`, smooth between: the same as mf.ramp."""
    return mf.ramp(t, start, length)


def waddle(walked, step=STEP, lively=1.0):
    """The app's waddle, facing the way it goes, by how far it has walked (in units)
    instead of by the time. Each foot stays where it was put down while Panda passes over
    it, however fast or slowly `walked` grows, so its feet do not slide when it speeds up,
    slows or stops. One step is `step` long; a stride is two."""
    p = {}
    for key, side, start in (("foot_l", -1, 0.0), ("foot_r", 1, 0.5)):
        u = (walked / (2 * step) + start) % 1.0
        if u < 0.5:                      # down, and going back
            along, up, toes = step * (0.5 - 2 * u), 0.0, 0.0
        else:                            # picked up, swung through, and going back again as it comes down
            v = (u - 0.5) / 0.5
            along = step * (-4 * v ** 3 + 6 * v * v - v - 0.5)
            up, toes = 13 * math.sin(math.pi * v) ** 1.2, 22 * math.sin(math.pi * v) * (1 - 1.6 * v)
        p[key] = (0.0, up * lively, along, toes * lively, -mf.FOOT_OUT)
    ph = math.pi * walked / step
    over = -math.sin(ph + 0.5)
    landed = (walked / step) % 1.0
    p.update(rock=3.4 * over * lively, crouch=2.5 * math.exp(-7 * landed) - 3.0 * abs(math.sin(ph)) ** 1.3, plump=0.03 * math.exp(-7 * landed),
             twist=7 * math.cos(ph) * lively, head_tilt=-2.5 * over * lively, head_nod=1.5 * math.cos(2 * ph), bow=3.0,
             arm_l=mf.arm(2 + 5 * max(0, -over), -30 * math.cos(ph) * lively, 0, 6), arm_r=mf.arm(2 + 5 * max(0, over), 30 * math.cos(ph) * lively, 0, 6))
    return p


def along(points, far):
    """Where it is, and which way it faces, when it has walked `far` metres along a path of
    points (x, y) or (x, y, z) in the set: a place for `at` and a number for `heading`."""
    pts = [tuple(p) + (0.0,) * (3 - len(p)) for p in points]
    for a, b in zip(pts, pts[1:]):
        length = math.dist(a[:2], b[:2])
        if far <= length or b is pts[-1]:
            k = 0.0 if length < 1e-9 else min(1.0, max(0.0, far / length))
            at = tuple(p + (q - p) * k for p, q in zip(a, b))
            return at, heading_to(a, b)
        far -= length
    return pts[-1], 0.0


def heading_to(a, b):
    """The heading that faces from one place of the set to another."""
    return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))


# ---------------------------------------------------------------- from poses to meshes

def _pose_only(pose):
    return {k: v for k, v in pose.items() if k not in EXTRA}


def _key(pose):
    """What a pose's mesh depends on, with its numbers rounded finely: two frames that
    look the same are given the same mesh."""
    def tidy(v):
        if isinstance(v, (bool, str)) or v is None:
            return v
        if isinstance(v, (int, float, np.floating, np.integer)):
            return round(float(v), 3) + 0.0
        if isinstance(v, (tuple, list, np.ndarray)):
            return tuple(tidy(x) for x in v)
        return v
    return {k: tidy(v) for k, v in _pose_only(pose).items() if k != "fx"}


def name_of(pose, cell):
    import hashlib
    text = repr((sorted(_key(pose).items()), cell, bool(pose.get("stand", True)), panda.OFF, panda.FINEST, panda.MOST, panda.TALL, 6))
    return hashlib.sha1(text.encode()).hexdigest()[:16]


def _pack(made):
    """A mesh as it is kept on disk: small numbers where small numbers will do."""
    out = dict(corners=made["corners"], triangles=made["triangles"], normals=made["normals"].astype(np.float16),
               colour=np.round(made["colour"] * 255).astype(np.uint8), middle=np.round(made["middle"] * 255).astype(np.uint8),
               shine=np.round(made["shine"] * 255).astype(np.uint8), ink=np.round(made["ink"] * 255).astype(np.uint8))
    for key, value in made.items():
        if key not in out and key != "shade":
            out[key] = np.asarray(value, np.float32)
    return out


def load(path):
    """A kept mesh, as `panda.mesh` gave it (without `shade`): colours 0..1 again."""
    with np.load(path) as kept:
        out = {k: kept[k] for k in kept.files}
    out["normals"] = out["normals"].astype(np.float32)
    for key in ("colour", "middle", "shine", "ink"):
        out[key] = out[key].astype(np.float32) / 255
    return out


def _bake_one(job):
    pose, cell, path = job
    if not os.path.exists(path):
        made = panda.mesh(_pose_only(pose), cell=cell, stand=bool(pose.get("stand", True)))
        tmp = path + ".tmp.npz"
        np.savez_compressed(tmp, **_pack(made))
        os.replace(tmp, path)
    return path


def sprung(poses, fps=FPS):
    """The poses of a shot with what trails after it added: its ears, its arms and its tail
    swing on springs, as in the app. What a film adds to a pose is passed through."""
    extra = [{k: p[k] for k in EXTRA if k in p} for p in poses]
    done = mf.springs([_pose_only(p) for p in poses], fps, False)
    return [dict(p, **e) for p, e in zip(done, extra)]


def bake(poses, folder, cell=panda.CELL, workers=None, springs=True, only=None, say=None):
    """The poses of a shot, one a frame, as meshes in `folder`. Gives, for each frame, a
    dictionary: `mesh` (the file's name), `folder`, `at` and `heading`. A mesh that is there
    already is not made again. With `only` (some frames' numbers), only those frames'
    meshes are made: enough for a still or a rough cut. A pose of None is a frame without
    Panda, and gives None."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    there = [i for i, p in enumerate(poses) if p is not None]
    acted = [poses[i] for i in there]
    acted = sprung(acted) if springs and len(acted) >= 3 else [dict(p) for p in acted]
    jobs, frames = {}, [None] * len(poses)
    wanted = None if only is None else set(only)
    for i, pose in zip(there, acted):
        fine = float(pose.get("cell", cell))
        name = name_of(pose, fine) + ".npz"
        if wanted is None or i in wanted:
            jobs.setdefault(name, (pose, fine, str(folder / name)))
        frames[i] = dict(mesh=name, folder=str(folder), at=[float(v) for v in pose.get("at", (0.0, 0.0, 0.0))], heading=float(pose.get("heading", 0.0)))
    todo = [job for job in jobs.values() if not os.path.exists(job[2])]
    if say:
        say("%d frames, %d different poses, %d to make" % (len(frames), len(jobs), len(todo)))
    if todo:
        mf.shapes()                                          # made here once, not again by each of the workers
        workers = workers or max(1, (os.cpu_count() or 2))
        if workers > 1 and len(todo) > 1:
            with multiprocessing.get_context("fork").Pool(workers) as pool:
                for i, _ in enumerate(pool.imap_unordered(_bake_one, todo, chunksize=1)):
                    if say and (i + 1) % 24 == 0:
                        say("  %d of %d" % (i + 1, len(todo)))
        else:
            for job in todo:
                _bake_one(job)
    return frames


def placed(frame):
    """Where a baked frame puts Panda in the set, as a 4 x 4 matrix for Blender: turned to
    its heading about the point between its feet, and moved to `at`."""
    a = math.radians(frame["heading"])
    out = np.eye(4)
    out[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    out[:3, 3] = frame["at"]
    return out


def main():
    """python3 -m kit.acting walk 2.0 .build/try   (from the film folder) bakes two seconds of a move, to try it."""
    args = sys.argv[1:]
    if len(args) < 3:
        print(__doc__)
        return
    name, seconds, folder = args[0], float(args[1]), args[2]
    n = int(round(seconds * FPS))
    if name == "walk":
        poses = [dict(waddle(WALK * i / FPS), at=(0.0, -WALK * panda.METRE * i / FPS, 0.0)) for i in range(n)]
    else:
        move = clip(name)
        poses = [move(i / FPS) for i in range(n)]
    frames = bake(poses, folder, say=print)
    Path(folder, "take.json").write_text(json.dumps(frames))


if __name__ == "__main__":
    main()
