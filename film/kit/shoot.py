"""Shooting: a shot, rendered a frame at a time.

    shoot(film, shot, "final")              every frame of it
    shoot(film, shot, "rough", every=3)     every third, small: enough for a rough cut
    stills(film, shots, "draft")            the moments each shot names, and a contact sheet
    sheet(film, shots, "rough")             a shot's frames as they are, spread over a sheet
    tour(film, "vault", "draft")            a set alone, from each of the views it names

Frames are kept in .build/<film>/<look>/<shot>/0000.png and so on. A frame that is there is
not rendered again; when anything the shot is made from changes (its own file, its set, a
move, the kit), all its frames are thrown away and rendered anew.
"""
import shutil
import time
from pathlib import Path

from . import acting, panda
from .film import FPS

# How a frame is rendered. "final" is the film; the others are for looking at work in
# progress, and trade grain and size for time. `samples` is how many rays are followed
# through each point of the picture, `bounces` how many times light may bounce.
LOOKS = {
    "final": dict(size=(1920, 1080), samples=16, bounces=4),
    "draft": dict(size=(960, 540), samples=10, bounces=3),
    "rough": dict(size=(640, 360), samples=6, bounces=2),
}


def sized(film, look, shot=None):
    """The settings of a look (see LOOKS), at the film's own shape: "final" is the film's
    size, "draft" half of it each way and "rough" a third. A look added to LOOKS keeps the
    size it was given. A film may say otherwise for any
    look, in its SHOOT; and a shot, in its own SHOOT, how many samples and bounces it needs
    (not the size: every frame of a look is the same size)."""
    out = dict(LOOKS[look])
    part = {"final": 1, "draft": 2, "rough": 3}.get(look)
    if part:                            # the kit's own looks follow the film's size; any other keeps its own
        wide, high = film.size
        out["size"] = (wide // part // 2 * 2, high // part // 2 * 2)
    out.update(getattr(film.module, "SHOOT", {}).get(look, {}))
    if shot is not None:
        out.update({k: v for k, v in getattr(shot.module, "SHOOT", {}).get(look, {}).items() if k != "size"})
    out["size"] = tuple(out["size"])
    return out


def folder_of(film, shot, look):
    return film.build / look / shot.name


def _fresh(folder, stamp, keep, say):
    """Empties a shot's folder of frames if they were made from something else."""
    mark = folder / "stamp"
    if folder.exists() and (not mark.exists() or mark.read_text() != stamp):
        old = list(folder.glob("*.png"))
        if old and keep:
            say("  %s: its frames are from an older state of the shot, and are kept as asked" % folder.name)
            return
        if old:
            say("  %s: the shot has changed, %d old frames thrown away" % (folder.name, len(old)))
        shutil.rmtree(folder)
    folder.mkdir(parents=True, exist_ok=True)
    mark.write_text(stamp)


def shoot(film, shot, look="draft", only=None, every=1, keep=False, say=print):
    """Renders a shot's frames, those that are not there yet, and gives their paths by
    frame number. `only` names the frames wanted; `every` takes one frame in so many."""
    settings = sized(film, look, shot)
    folder = folder_of(film, shot, look)
    _fresh(folder, shot.stamp(repr(sorted(settings.items()))), keep, say)
    wanted = sorted(set(only)) if only is not None else list(range(0, shot.frames, every))
    wanted = [i for i in wanted if 0 <= i < shot.frames]
    paths = {i: folder / ("%04d.png" % i) for i in wanted}
    todo = [i for i in wanted if not paths[i].exists()]
    if not todo:
        return paths
    began = time.time()
    takes = acting.bake(shot.poses(), film.build / "meshes", cell=shot.cell or panda.CELL, only=todo,
                        say=lambda text: say("  %s: Panda, %s" % (shot.name, text)))
    from .stage import Stage                                  # here, so that the rest of the kit works without Blender
    stage = Stage(settings)
    stage.film, stage.shot = film, shot
    if shot.set:
        stage.kept["set"] = film.set(shot.set).build(stage)
    if shot.dress:
        shot.dress(stage)
    say("  %s: %d frames to render at %d x %d (set up in %.0f s)" % ((shot.name, len(todo)) + settings["size"] + (time.time() - began,)))
    began = time.time()
    for n, i in enumerate(todo):
        t = i / FPS
        stage.t, stage.frame = t, i
        if takes[i] is not None:
            stage.panda(takes[i])
            stage.hide(stage.pao, False)
        elif stage.pao is not None:
            stage.hide(stage.pao, True)
        stage.shoot_from(**shot.camera(t))
        if shot.tick:
            shot.tick(stage, t)
        tmp = folder / ("%04d.tmp.png" % i)
        stage.render(tmp)
        tmp.replace(paths[i])
        if (n + 1) % 12 == 0 or n + 1 == len(todo):
            each = (time.time() - began) / (n + 1)
            say("  %s: %d of %d, %.1f s a frame, %.0f min to go" % (shot.name, n + 1, len(todo), each, each * (len(todo) - n - 1) / 60))
    return paths


def stills(film, shots, look="draft", keep=False, say=print):
    """Renders the moments each shot names (its STILLS, or its middle), copies them to
    .build/<film>/stills, and lays them out on one sheet. Gives the sheet's path."""
    out = film.build / "stills"
    out.mkdir(parents=True, exist_ok=True)
    cells = []
    for shot in shots:
        frames = sorted({min(shot.frames - 1, max(0, int(round(t * FPS)))) for t in shot.stills})
        paths = shoot(film, shot, look, only=frames, keep=keep, say=say)
        for i in frames:
            copy = out / ("%s_%04d.png" % (shot.name, i))
            shutil.copyfile(paths[i], copy)
            cells.append((shot, i, copy))
    if not cells:
        return None
    path = out / ("sheet_%s.png" % ("all" if len(shots) == len(film.shots) else "_".join(s.name for s in shots)[:60]))
    return _sheet([(copy, "%s  %.2f s  (film %.2f s)" % (shot.name, i / FPS, (shot.start + i) / FPS)) for shot, i, copy in cells], path)


def sheet(film, shots, look="rough", cells=12, say=print):
    """How a shot moves, on paper: of the frames of each shot that have been rendered in a
    look, `cells` spread evenly from its first to its last, each under its time, on one sheet
    a shot (.build/<film>/sheets/<shot>_<look>.png). Gives the sheets' paths."""
    out = film.build / "sheets"
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for shot in shots:
        folder = folder_of(film, shot, look)
        frames = sorted(int(p.stem) for p in folder.glob("[0-9][0-9][0-9][0-9].png"))
        if not frames:
            say("  %s: no frame of it has been rendered as %s yet" % (shot.name, look))
            continue
        n = min(cells, len(frames))
        picked = sorted({frames[round(k * (len(frames) - 1) / max(1, n - 1))] for k in range(n)})
        made.append(_sheet([(folder / ("%04d.png" % i), "%s  frame %d  %.2f s  (film %.2f s)" % (shot.name, i, i / FPS, (shot.start + i) / FPS))
                            for i in picked], out / ("%s_%s.png" % (shot.name, look))))
    return made


def _sheet(cells, path, wide=640):
    """Lays pictures out on one sheet, each under a line of words: cells are (path, words)."""
    from PIL import Image, ImageDraw
    first = Image.open(cells[0][0])
    high = wide * first.size[1] // first.size[0]
    across = 3 if len(cells) > 4 else max(1, min(2, len(cells)))
    sheet = Image.new("RGB", (wide * across, (high + 22) * ((len(cells) + across - 1) // across)), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    for n, (picture, words) in enumerate(cells):
        x, y = (n % across) * wide, (n // across) * (high + 22)
        sheet.paste(Image.open(picture).convert("RGB").resize((wide, high), Image.LANCZOS), (x, y + 22))
        draw.text((x + 6, y + 5), words, fill=(235, 235, 210))
    sheet.save(path)
    return path


def tour(film, name, look="draft", only=None, say=print):
    """A set alone, without a shot: built once, and rendered from each of the views its
    module names. Gives the path of a sheet of them all, .build/<film>/tour/<set>.png.

    A set's module may say:

        VIEWS = {
            "wide": dict(at=(0, -9, 2.2), look=(0, 0, 1.2), lens=28),
            "pod": dict(at=(2, -3, 1.4), look=(0, 0, 0.9), lens=50,
                        pao=dict(at=(0.8, -0.6, 0), heading=20),          # Panda stood there (any pose will do), to judge the size of things
                        t=1.5,                                            # the time its `do` is told
                        do=lambda stage, t: lid(stage, 1.0)),             # what is set before the picture is taken
        }

    A view is a camera, as a shot's `camera` gives one, and may add `pao`, `t` and `do`."""
    from .stage import Stage
    module = film.set(name)
    views = dict(getattr(module, "VIEWS", {}))
    if only:
        views = {k: v for k, v in views.items() if k in only}
    if not views:
        raise KeyError("sets/%s.py names no views (VIEWS) to look at it from" % name)
    out = film.build / "tour"
    out.mkdir(parents=True, exist_ok=True)
    keys = list(views)
    poses = [dict(views[k]["pao"]) if views[k].get("pao") else None for k in keys]
    takes = acting.bake(poses, film.build / "meshes", springs=False, say=lambda text: say("  %s: Panda, %s" % (name, text)))
    began = time.time()
    stage = Stage(sized(film, look))
    stage.film, stage.shot = film, None
    stage.kept["set"] = module.build(stage)
    say("  %s: built in %.0f s" % (name, time.time() - began))
    cells = []
    for key, take in zip(keys, takes):
        view = views[key]
        stage.t = float(view.get("t", 0.0))
        stage.frame = int(round(stage.t * FPS))
        if take is not None:
            stage.panda(take)
            stage.hide(stage.pao, False)
        elif stage.pao is not None:
            stage.hide(stage.pao, True)
        stage.shoot_from(**{k: v for k, v in view.items() if k in ("at", "look", "lens", "roll", "focus", "blur")})
        if view.get("do"):
            view["do"](stage, stage.t)
        began = time.time()
        path = stage.render(out / ("%s_%s.png" % (name, key)))
        say("  %s: %s, %.1f s" % (name, key, time.time() - began))
        cells.append((path, "%s: %s" % (name, key)))
    return _sheet(cells, out / ("%s.png" % name))
