#!/usr/bin/env python3
"""Fits the numbers of Panda's model to the four views of reference.webp.

    python3 fit_model.py                  # three rounds, and prints the numbers that have changed
    python3 fit_model.py 6 0.5            # six rounds, with steps half as large
    python3 fit_model.py 2 1 BODY ARM     # only the numbers whose names start so
    python3 fit_model.py --look fit.png   # saves a picture of where the model and the picture differ

It is how the shape in make_frames.py was arrived at, and it is kept so that the shape can be
fitted again after a change. It does not write to make_frames.py: it starts from the numbers
there and prints the ones it ends with, to be copied in by hand and looked at (with
`make_frames.py --compare` and `--turn`) before they are kept.

Each view of the picture is first sorted into what each pixel shows: nothing, white fur, or
black fur. The background is whatever can be reached from the edges of a view through pixels
of nearly the background's grey, and of the rest, a dark pixel is black fur and a light one
white. The model is sorted the same way, seen from the same side (`kinds` in make_frames.py),
and the two are compared pixel by pixel: the score is the number of pixels that differ, as a
part of the number the picture's panda covers, averaged over the four views.

Then one number at a time is tried a step larger and a step smaller, and the change is kept
if the score is better for it. That goes for where each view is taken to stand in its box,
how large it is and how far round it is turned, as well as for the shape. A round goes
through all the numbers once (a few minutes each); when a round changes nothing the steps
are halved. It cannot make the model better than the kind of solids it is made of allows,
and it knows nothing of what looks right: the mouth, the eyes and the colours were set by
eye afterwards. Needs numpy and pillow.
"""
import multiprocessing
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_frames as mf  # noqa: E402

mf.Lathe.CELL = 1.0                      # coarser cross-sections: quicker to make, and fine for a silhouette
DARK = 125                               # a pixel of the panda darker than this (0 to 255) is black fur
NAMES = ("three-quarters from the front", "the front", "the back", "three-quarters from behind")
VIEWS = [dict(box=box, yaw=yaw, ax=ax, ay=ay, s=per) for box, yaw, ax, ay, per in mf.VIEWS]


def sorted_view(box):
    """What each pixel of one view of the picture shows: 0 nothing, 1 white fur, 2 black fur."""
    view = Image.open(HERE / "reference.webp").convert("RGB").crop(box)
    light = np.asarray(view).astype(int).mean(axis=2)
    filled, marker = view.copy(), (255, 0, 255)
    for at in ((0, 0), (view.width - 1, 0), (0, view.height - 1), (view.width - 1, view.height - 1), (view.width // 2, 0), (view.width // 2, view.height - 1)):
        if filled.getpixel(at) != marker:
            ImageDraw.floodfill(filled, at, marker, thresh=16)
    nothing = (np.asarray(filled) == np.array(marker)).all(axis=2)
    return np.where(nothing, 0, np.where(light < DARK, 2, 1)).astype(np.int8)


WANTED = [sorted_view(v["box"]) for v in VIEWS]

# The numbers that are fitted: name, which of its values (None if it is one number), and the step first tried.
FITTED = []


def fitted(name, step, which=None):
    value = getattr(mf, name)
    if isinstance(value, tuple):
        FITTED.extend((name, i, step) for i in (range(len(value)) if which is None else which))
    else:
        FITTED.append((name, None, step))


fitted("CAM_DOWN", 2.0)
fitted("HEAD", 3.0, (1, 2)); fitted("HEAD_RX", 2.0); fitted("HEAD_FRONT", 3.0); fitted("HEAD_BACK", 3.0); fitted("HEAD_UP", 2.0); fitted("HEAD_DOWN", 2.0)
fitted("HEAD_N_UP", 0.2); fitted("HEAD_N_DOWN", 0.2); fitted("HEAD_SQUARE", 0.2)
fitted("PATCH", 2.0, (0, 1, 2, 3)); fitted("PATCH", 5.0, (4,)); fitted("EYE", 1.5)
fitted("MUZZLE", 2.0, (1, 2, 3)); fitted("MUZZLE_OUT", 2.0); fitted("NOSE", 1.0, (1, 2, 3))
fitted("EAR_AT", 3.0); fitted("EAR_R", 1.5); fitted("EAR_THICK", 1.5); fitted("EAR_LEAN", 6.0)
fitted("BODY_WIDE", 2.5, range(1, 10)); fitted("BODY_FRONT", 2.5, range(1, 10)); fitted("BODY_BACK", 2.5, range(1, 10))
fitted("YOKE", 3.0, (0, 1, 2))
fitted("SHOULDER", 2.5); fitted("ARM_OUT", 4.0); fitted("ARM_FORWARD", 5.0); fitted("ARM_ROLL", 8.0); fitted("ARM_BENT", 4.0); fitted("ARM_LONG", 3.0)
fitted("ARM_THICK", 1.5); fitted("ARM_WIDE", 1.5)
fitted("LEG", 2.5, (0, 1, 2)); fitted("LEG_R", 1.5); fitted("FOOT", 2.5, (0, 2)); fitted("FOOT_R", 1.5)
fitted("TAIL", 2.0, (1, 2, 3, 4)); fitted("TAIL_IN", 2.0)
BEGAN = {name: getattr(mf, name) for name, _, _ in FITTED}


def get(name, i):
    value = getattr(mf, name)
    return value if i is None else value[i]


def put(name, i, x):
    if i is None:
        setattr(mf, name, x)
    else:
        value = list(getattr(mf, name))
        value[i] = x
        setattr(mf, name, tuple(value))
    if name.startswith("CAM"):
        mf.EYE_ = None                   # the place it is seen from is worked out again
    mf.HULL.clear()


def sorted_model(k):
    """What each pixel shows of the model, seen as view k of the picture is."""
    v, want = VIEWS[k], WANTED[k]
    sheet = mf.Sheet(-v["ax"] / v["s"], v["ay"] / v["s"], v["s"], want.shape[1], want.shape[0])
    got = mf.kinds(mf.stand(dict(yaw=v["yaw"])), mf.Eye(mf.CAM_UP, mf.CAM_FAR, mf.CAM_DOWN), sheet)
    got[got == 3] = 1                    # the pale of its eyes counts as white
    return got


def differs(k):
    return float((sorted_model(k) != WANTED[k]).sum()) / float((WANTED[k] > 0).sum())


def score():
    """How far the model is from the picture. The pool is made afresh each time, so that its
    workers have the numbers as they are now."""
    with multiprocessing.get_context("fork").Pool(min(len(VIEWS), multiprocessing.cpu_count())) as pool:
        return sum(pool.map(differs, range(len(VIEWS)))) / len(VIEWS)


def picture(path):
    """Each view sorted, and under it the model sorted the same way, with what differs in
    colour: red where only the model shows, blue where only the picture does, yellow where
    both show but one is black and the other white."""
    colours = np.array([(120, 120, 130), (255, 255, 255), (30, 30, 30)], np.uint8)
    tiles = []
    for k in range(len(VIEWS)):
        got, want = sorted_model(k), WANTED[k]
        shown = colours[got].copy()
        shown[(got != want) & (want == 0)] = (255, 80, 80)
        shown[(got != want) & (got == 0)] = (80, 120, 255)
        shown[(got != want) & (got > 0) & (want > 0)] = (255, 200, 0)
        tiles.append(np.concatenate([colours[want], shown], axis=0))
    wide = max(t.shape[1] for t in tiles)
    Image.fromarray(np.concatenate([np.pad(t, ((0, 0), (0, wide - t.shape[1]), (0, 0))) for t in tiles], axis=1)).save(path)
    print(path)


def fit(rounds, scale=1.0, only=None):
    best = score()
    print(f"to begin with: {best:.4f}", flush=True)
    for r in range(rounds):
        began, moved = time.time(), 0
        for v in VIEWS:                  # where each view stands in its box, how large it is and how far round
            for key, step in (("ax", 1.0), ("ay", 1.0), ("s", 0.008), ("yaw", 2.0)):
                for d in (step * scale, -step * scale):
                    old = v[key]
                    v[key] = old + d
                    now = score()
                    if now < best - 1e-5:
                        best, moved = now, moved + 1
                        break
                    v[key] = old
        for name, i, step in FITTED:
            if only and not any(name.startswith(o) for o in only):
                continue
            for d in (step * scale, -step * scale):
                old = get(name, i)
                put(name, i, round(old + d, 3))
                try:
                    now = score()
                except Exception:        # a shape that cannot be made
                    now = 9.0
                if now < best - 1e-5:
                    best, moved = now, moved + 1
                    break
                put(name, i, old)
        print(f"round {r + 1}: {best:.4f}, {moved} changes kept, {time.time() - began:.0f} s", flush=True)
        if not moved:
            scale *= 0.5
    return best


def report():
    """The numbers that are not as they began, as lines for make_frames.py."""
    changed = [name for name in BEGAN if getattr(mf, name) != BEGAN[name]]
    for name in changed:
        print(f"{name} = {getattr(mf, name)}")
    rows = ", ".join(f"({v['box']}, {v['yaw']:.1f}, {v['ax']:.1f}, {v['ay']:.1f}, {v['s']:.3f})" for v in VIEWS)
    if rows != ", ".join(f"({box}, {yaw:.1f}, {ax:.1f}, {ay:.1f}, {per:.3f})" for box, yaw, ax, ay, per in mf.VIEWS):
        print(f"VIEWS = ({rows})")
    elif not changed:
        print("nothing has changed")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--look" in sys.argv:
        for k, name in enumerate(NAMES):
            print(f"  {name}: {differs(k):.4f}")
        picture(args[0] if args else str(HERE / "fit.png"))
    else:
        fit(int(args[0]) if args else 3, float(args[1]) if len(args) > 1 else 1.0, args[2:] or None)
        report()
