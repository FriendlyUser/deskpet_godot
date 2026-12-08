"""Checks: what can be wrong with a film before a frame of it is rendered.

    python3 film/make.py pao check

Each check prints what it looked at. One that fails says what is wrong and where, and the
command ends with an error. They need no Blender; the sets are made, so they need Forma.

A film's film.py may say SECONDS = 50: then the shots must add up to exactly that.
"""
import math
import traceback

import numpy as np

from . import acting, panda, sets
from .film import FPS

mf = panda.mf
CAMERA = {"at", "look", "lens", "roll", "focus", "blur"}
BENT = 30                                # the most an arm can be bent at the elbow, in degrees over how it hangs, and still look like an arm


def seen(camera, place, shape=16 / 9):
    """Whether a place is in the picture of a camera (as a shot's `camera` gives it), and
    how far from the camera it is."""
    at, look = np.asarray(camera["at"], float), np.asarray(camera["look"], float)
    ahead = look - at
    ahead /= np.linalg.norm(ahead)
    side = np.cross(ahead, (0.0, 0.0, 1.0))
    if np.linalg.norm(side) < 1e-6:
        side = np.array([1.0, 0.0, 0.0])
    side /= np.linalg.norm(side)
    up = np.cross(side, ahead)
    to = np.asarray(place, float) - at
    far = float(to @ ahead)
    if far <= 0.05:
        return False, far
    half = 18.0 / camera.get("lens", 35.0)                    # a 36 mm wide film: half its width over the lens
    return abs(float(to @ side)) / far <= half and abs(float(to @ up)) / far <= half / shape, far


def shot(one, say):
    """One shot: its poses, its camera, and whether Panda is in the picture."""
    bad = []
    if one.frames < 1:
        bad.append("FRAMES is %r: a shot lasts at least one frame" % one.frames)
        return bad
    own = getattr(getattr(one, "module", None), "SHOOT", {})
    if any("size" in how for how in own.values()):
        bad.append("its SHOOT gives a size: every frame of a look is the same size, so only film.py may say it (a shot may say samples and bounces)")
    for cue, when in getattr(one, "cues", {}).items():
        if not (isinstance(when, (int, float)) and 0 <= when <= one.frames / FPS):
            bad.append("its moment %r is at %r: a moment is a number of seconds inside the shot (0 to %.2f)" % (cue, when, one.frames / FPS))
    poses = one.poses()
    known = set(mf.BASE) | set(acting.EXTRA) | {"things"}
    inside, there, last = 0, 0, None
    for i in range(one.frames):
        t = i / FPS
        try:
            camera = one.camera(t)
        except Exception as wrong:
            bad.append("camera(%.3f) failed: %r" % (t, wrong))
            break
        extra = set(camera) - CAMERA
        if extra or not {"at", "look"} <= set(camera):
            bad.append("camera(%.3f) gives %s: it must give at and look, and may give lens, roll, focus, blur" % (t, sorted(camera)))
            break
        numbers = list(camera["at"]) + list(camera["look"]) + [camera.get("lens", 35.0)]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in numbers):
            bad.append("camera(%.3f) gives a number that is not one: %r" % (t, camera))
            break
        if math.dist(camera["at"], camera["look"]) < 1e-4:
            bad.append("camera(%.3f) looks at the place it is at" % t)
            break
        if not 8 <= camera.get("lens", 35.0) <= 300:
            bad.append("camera(%.3f) has a %s mm lens: between 8 and 300 is a lens" % (t, camera.get("lens")))
            break
        pose = poses[i]
        if pose is None:
            last = None
            continue
        there += 1
        odd = set(pose) - known
        if odd:
            bad.append("act(%.3f) sets %s, which no pose has (see BASE in make_frames.py, and EXTRA in acting.py)" % (t, sorted(odd)))
            break
        bent = [key for key in ("arm_l", "arm_r") if key in pose and len(pose[key]) > 3 and pose[key][3] > BENT]
        if bent:
            bad.append("act(%.3f) bends %s by %.0f degrees: past %d the model's arm is drawn out thin as a blade (its elbow is a gentle one)"
                       % (t, bent[0], pose[bent[0]][3], BENT))
            break
        at = tuple(pose.get("at", (0.0, 0.0, 0.0)))
        if len(at) != 3 or not all(math.isfinite(v) for v in at):
            bad.append("act(%.3f) puts Panda at %r: a place is (x, y, z)" % (t, at))
            break
        if last is not None and math.dist(at, last) > 0.6:
            bad.append("between %.3f s and %.3f s Panda jumps %.2f m: more than it can in one frame" % (t - 1 / FPS, t, math.dist(at, last)))
            break
        last = at
        ok, far = seen(camera, (at[0], at[1], at[2] + 0.6), one.film.size[0] / one.film.size[1])
        inside += ok
        if 0 < far < 0.25:
            bad.append("at %.3f s the camera is %.2f m from Panda's middle: inside it" % (t, far))
            break
    if not bad:
        try:
            mf.Model({k: v for k, v in poses[0].items() if k not in acting.EXTRA}) if poses[0] is not None else None
        except Exception as wrong:
            bad.append("act(0) is not a pose Panda can take: %r" % (wrong,))
    if not bad and there and not inside:
        bad.append("Panda acts in this shot but is never in the picture: check `at`, and the camera")
    say("  %-14s %4d frames, Panda in %d of them and in the picture in %d" % (one.name, one.frames, there, inside))
    return bad


def all_of(film, say=print):
    """Every check on a film. True when nothing is wrong."""
    wrong = []
    say("%s: %d shots, %d frames, %.2f s" % (film.title, len(film.shots), film.frames, film.seconds))
    wanted = getattr(film.module, "SECONDS", None)
    if wanted is not None and film.frames != round(wanted * FPS):
        wrong.append("the film is %d frames (%.2f s) long, and film.py says SECONDS = %s (%d frames)" % (film.frames, film.seconds, wanted, round(wanted * FPS)))
    names = [s.name for s in film.shots]
    if len(set(names)) != len(names):
        wrong.append("a shot is in the cut twice: every shot has its own name")
    for one in film.shots:
        try:
            found = shot(one, say)
        except Exception:
            found = ["the check itself failed:\n" + traceback.format_exc()]
        wrong += ["%s: %s" % (one.name, text) for text in found]
        if one.set:
            try:
                if not callable(getattr(film.set(one.set), "build", None)):
                    wrong.append("%s: its set, sets/%s.py, has no build(stage)" % (one.name, one.set))
            except Exception as error:
                wrong.append("%s: its set, sets/%s.py, cannot be read: %r" % (one.name, one.set, error))
    scripts = sorted(list((film.folder / "sets").glob("*.forma")) + list((film.folder / "props").glob("*.forma")))
    for script in scripts:
        try:
            sets.made(script)
        except sets.Wrong as error:
            wrong.append(str(error))
    say("  %d sets and props made by Forma" % len(scripts))
    for one in getattr(film.module, "TITLES", ()):
        if not (0 <= one["at"] and one["at"] + one["lasts"] <= film.seconds + 1e-6):
            wrong.append("the title %r runs past the end of the film" % one["text"])
    if (film.folder / "score.py").exists():
        import importlib
        try:
            mix = importlib.import_module(film.name + ".score").score(film)
            if abs(mix.seconds - film.seconds) > 1 / FPS:
                wrong.append("the sound is %.2f s long and the film %.2f s" % (mix.seconds, film.seconds))
            if float(np.max(np.abs(mix.sound))) < 1e-4:
                wrong.append("the sound is silence")
            say("  the sound: %.2f s, %d things laid on it" % (mix.seconds, len(mix.laid)))
        except Exception:
            wrong.append("score.py failed:\n" + traceback.format_exc())
    for text in wrong:
        say("WRONG  " + text)
    say("nothing wrong" if not wrong else "%d things wrong" % len(wrong))
    return not wrong
