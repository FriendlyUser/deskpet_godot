#!/usr/bin/env python3
"""Makes a film.

    python3 film/make.py <film> <step> [shots...] [options]

    <film>    a folder next to this file: pao, or hello (the smallest film there can be)

    steps
      list      the cut: every shot, its length, and when it starts
      check     everything that can be wrong before a frame is rendered
      sets      the film's sets and props, made by Forma, and a picture of each
      tour      a set alone, from each view its module names: tour vault      (draft)
      stills    the moments each shot names, and all of them on one sheet     (draft)
      frames    chosen frames of one shot, by number: frames helmet 92 100   (draft)
      sheet     the frames of a shot rendered so far, a dozen on a sheet      (rough)
      rough     one frame in three, small, joined with the sound: a rough cut (rough)
      draft     every frame at half size, joined with the sound               (draft)
      final     every frame at full size                                      (final)
      sound     the sound alone
      cut       joins the frames there are, and the sound, into the film
      thumb     the picture YouTube shows
      all       sound, final, cut and thumb: the film as it is uploaded

    options
      shots...        only these shots (a name, or the start of one); for tour, the set
                      and then, if wanted, only these views of it
      --look NAME     render as final, draft or rough, whatever the step
      --every N       one frame in N
      --keep          do not throw away frames of a shot that has changed since

What is made goes to film/.build/<film>/ (hidden: see kit/sets.py). Blender is used as a Python module (pip install
bpy), Forma as a program (see kit/sets.py), and ffmpeg joins the film.
"""
import sys
import time
from pathlib import Path

FILM = Path(__file__).resolve().parent
sys.path.insert(0, str(FILM))


def options(args):
    out, rest, i = dict(look=None, every=None, keep=False), [], 0
    while i < len(args):
        if args[i] == "--look":
            out["look"], i = args[i + 1], i + 2
        elif args[i] == "--every":
            out["every"], i = int(args[i + 1]), i + 2
        elif args[i] == "--keep":
            out["keep"], i = True, i + 1
        else:
            rest.append(args[i])
            i += 1
    return out, rest


def listing(film):
    print("%s: %d shots, %d frames, %.2f seconds" % (film.title, len(film.shots), film.frames, film.seconds))
    for shot in film.shots:
        print("  %-14s %4d frames  %5.2f s  from %5.2f s  on %-10s %s" % (shot.name, shot.frames, shot.seconds, shot.start / 24, shot.set or "-", shot.says))
        if shot.cues:
            print("  %-14s %s" % ("", "  ".join("%s %.2f" % (cue, when) for cue, when in sorted(shot.cues.items(), key=lambda item: item[1]))))


def sound(film):
    import importlib
    from kit import sound as synth
    score = importlib.import_module(film.name + ".score")
    began = time.time()
    mix = score.score(film)
    film.build.mkdir(parents=True, exist_ok=True)
    out = mix.wav(film.build / "sound.wav", **getattr(score, "MASTER", {}))
    synth.picture(synth.read(out), film.build / "sound.png")
    print("  %s: %.1f s of sound, made in %.0f s (a picture of it: sound.png)" % (out, mix.seconds, time.time() - began))
    return out


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args and args[0] in ("-h", "--help") else 2
    name, step = args[0], args[1]
    how, names = options(args[2:])
    numbers = [int(n) for n in names if n.isdigit()] if step == "frames" else []
    names = [n for n in names if not n.isdigit()] if step == "frames" else names
    from kit import check, cut, sets, shoot
    from kit.film import Film
    film = Film(name)
    began = time.time()
    if step == "tour":
        if not names:
            print("tour which set? " + ", ".join(sorted(p.stem for p in (film.folder / "sets").glob("*.py"))))
            return 2
        print("  the sheet: %s" % shoot.tour(film, names[0], how["look"] or "draft", only=names[1:] or None))
        print("done in %.0f s" % (time.time() - began))
        return 0
    shots = film.pick(names)
    if step == "list":
        listing(film)
    elif step == "check":
        return 0 if check.all_of(film) else 1
    elif step == "sets":
        for script in sorted(list((film.folder / "sets").glob("*.forma")) + list((film.folder / "props").glob("*.forma"))):
            print("  %s -> %s, %s" % (script.name, sets.made(script).name, sets.look(script, film.build / "sets" / (script.stem + ".png"))))
    elif step == "sheet":
        for path in shoot.sheet(film, shots, how["look"] or "rough"):
            print("  the sheet: %s" % path)
    elif step == "stills":
        print("  the sheet: %s" % shoot.stills(film, shots, how["look"] or "draft", keep=how["keep"]))
    elif step == "frames":
        if len(shots) != 1 or not numbers:
            print("frames of which shot, and which frames? frames helmet 92 100 125")
            return 2
        paths = shoot.shoot(film, shots[0], how["look"] or "draft", only=numbers, keep=how["keep"])
        for i in sorted(paths):
            print("  frame %d (%.2f s): %s" % (i, i / 24, paths[i]))
    elif step in ("rough", "draft", "final"):
        look = how["look"] or step
        every = how["every"] or (3 if step == "rough" else 1)
        for shot in shots:
            shoot.shoot(film, shot, look, every=every, keep=how["keep"])
        if step != "final":
            if not (film.build / "sound.wav").exists() and (film.folder / "score.py").exists():
                sound(film)
            cut.join(film, look)
    elif step == "sound":
        sound(film)
    elif step == "cut":
        cut.join(film, how["look"] or "final")
    elif step == "thumb":
        cut.thumbnail(film, how["look"] or "final")
    elif step == "all":
        if not check.all_of(film):
            return 1
        sound(film)
        for shot in shots:
            shoot.shoot(film, shot, "final", keep=how["keep"])
        cut.join(film, "final")
        cut.thumbnail(film, "final")
    else:
        print(__doc__)
        return 2
    print("done in %.0f s" % (time.time() - began))
    return 0


if __name__ == "__main__":
    sys.exit(main())
