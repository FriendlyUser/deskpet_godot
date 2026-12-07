"""What a film is: shots, one after another.

A film is a folder next to this kit (film/pao is one), and a Python package:

    film.py             its name, and its shots in order
    shots/<name>.py     one shot each
    sets/<name>.py      its sets, and sets/<name>.forma, what Forma makes each from
    props/<name>.forma  what is held, worn or carried
    moves.py            moves written for this film (any other module of its own is fine too)
    score.py            its sound

film.py says:

    TITLE = "PAO: 5,000 Years Above Earth"
    SHOTS = ("wake", "ramp", ...)          # the cut: the shots' names, in order
    SIZE = (1920, 1080)                    # optional; the size of the finished film
    SHOOT = {"final": dict(size=(1280, 720), samples=12)}
                                           # optional; how a look is rendered, where that is not
                                           # the kit's own way (stage.LOOKS). Frames that are
                                           # smaller than the film are scaled up in the cut

A shot's module says:

    FRAMES = 96                       how long it lasts, at 24 frames a second
    SET = "cryo"                      the set it is shot on (sets/cryo.py), or None
    def act(t): ...                   Panda's pose at t seconds into the shot (see acting.py),
                                      or None when Panda is not in the picture
    def camera(t): ...                where the camera is: dict(at=, look=, lens=), and if
                                      wanted roll=, focus=, blur= (see Stage.shoot_from)
    def dress(stage): ...             optional: what this shot adds to its set, once
    def tick(stage, t): ...           optional: what moves or changes, every frame
    CUES = {"door": 1.5, "out": 3.0}  optional: its moments by name, in seconds into the shot.
                                      The sound is laid on them (`film.at("wake", "door")`),
                                      so that it follows when the shot is timed anew
    STILLS = (0.5, 2.0)               optional: the moments worth a look, for `make.py stills`
                                      (its cues, if it names none)
    CELL = 2.4                        optional: how fine Panda's mesh is (bigger is coarser
                                      and quicker; 3.2 does for a shot where it is small)
    SHOOT = {"final": dict(samples=8)}
                                      optional: how many samples or bounces this shot needs in
                                      a look, where it is not what the film says (kit/shoot.py)

A set's module says:

    def build(stage): ...             brings the set to the stage, and lights it

Everything a shot does is a function of `t`. Frames are not always rendered in order, nor
all of them, so nothing may depend on the frame before: no counters, no random numbers
without a seed.
"""
import ast
import hashlib
import importlib
import re
import sys
from pathlib import Path

FILM = Path(__file__).resolve().parents[1]
FPS = 24


class Shot:
    """One shot of a film."""

    def __init__(self, film, name, start):
        self.film, self.name, self.start = film, name, start
        self.module = importlib.import_module("%s.shots.%s" % (film.name, name))
        m = self.module
        self.frames = int(m.FRAMES)
        self.set = getattr(m, "SET", None)
        self.act = getattr(m, "act", None)
        self.camera = m.camera
        self.dress = getattr(m, "dress", None)
        self.tick = getattr(m, "tick", None)
        self.cell = getattr(m, "CELL", None)
        self.cues = dict(getattr(m, "CUES", {}))
        self.stills = tuple(getattr(m, "STILLS", ())) or tuple(sorted(set(self.cues.values()))) or (self.seconds / 2,)
        self.says = (m.__doc__ or "").strip().split("\n")[0]

    @property
    def seconds(self):
        return self.frames / FPS

    def poses(self):
        """Panda's pose in every frame, or None for each frame it is not in."""
        if not self.act:
            return [None] * self.frames
        return [self.act(i / FPS) for i in range(self.frames)]

    def files(self):
        """The files this shot is made from: its own, its set's, and whatever those bring
        in from the film and the kit. A frame is rendered again when one of them changes."""
        found, todo = set(), [Path(self.module.__file__)]
        if self.set:
            todo.append(self.film.folder / "sets" / (self.set + ".py"))
        while todo:
            path = todo.pop()
            if path in found or not path.exists():
                continue
            found.add(path)
            if path.suffix != ".py":
                continue
            text = path.read_text()
            for name in re.findall(r"""["']([\w./-]+\.(?:forma|glb|png|json|npz))["']""", text):
                for base in (self.film.folder, FILM, path.parent):
                    if (base / name).exists():
                        todo.append(base / name)
                        break
            for node in ast.walk(ast.parse(text)):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    lead = "." * node.level
                    names = [lead + node.module] + [lead + node.module + "." + a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = ["." * node.level + a.name for a in node.names]
                for dotted in names:
                    if dotted.startswith("."):
                        up = path.parent
                        for _ in range(len(dotted) - len(dotted.lstrip(".")) - 1):
                            up = up.parent
                        where = up.joinpath(*dotted.lstrip(".").split("."))
                    else:
                        where = FILM.joinpath(*dotted.split("."))
                    for file in (where.with_suffix(".py"), where / "__init__.py"):
                        if file.exists() and FILM in file.parents:
                            todo.append(file)
        from . import panda
        found.add(panda.SOURCE)
        return sorted(found)

    def stamp(self, extra=""):
        """A short name for the state of everything this shot is made from."""
        h = hashlib.sha1(extra.encode())
        for path in self.files():
            h.update(path.name.encode())
            h.update(path.read_bytes())
        return h.hexdigest()[:16]


class Film:
    """A film: `Film("pao")`."""

    def __init__(self, name):
        if str(FILM) not in sys.path:
            sys.path.insert(0, str(FILM))
        self.name = name
        self.folder = FILM / name
        self.build = FILM / ".build" / name                     # hidden: see BUILD in sets.py
        self.module = importlib.import_module(name + ".film")
        self.title = self.module.TITLE
        self.size = tuple(getattr(self.module, "SIZE", (1920, 1080)))
        self.shots, at = [], 0
        for shot in self.module.SHOTS:
            self.shots.append(Shot(self, shot, at))
            at += self.shots[-1].frames
        self.frames = at

    @property
    def seconds(self):
        return self.frames / FPS

    def shot(self, name):
        for shot in self.shots:
            if shot.name == name:
                return shot
        raise KeyError("%s has no shot called %s" % (self.name, name))

    def at(self, name, t=0.0):
        """When something happens, in seconds from the start of the film: `t` seconds into a
        shot, or one of the moments the shot names (its CUES). The sound is written with
        this, so it follows the cut when a shot is moved, or timed anew."""
        shot = self.shot(name)
        if isinstance(t, str):
            if t not in shot.cues:
                raise KeyError("the shot %s names no moment called %s (its CUES: %s)" % (name, t, ", ".join(sorted(shot.cues)) or "none"))
            t = shot.cues[t]
        return shot.start / FPS + t

    def set(self, name):
        """A set's module."""
        return importlib.import_module("%s.sets.%s" % (self.name, name))

    def pick(self, names=None):
        """Some of the shots, by name (or by the start of a name); all of them for none."""
        if not names:
            return list(self.shots)
        out = [s for s in self.shots if any(s.name == n or s.name.startswith(n) for n in names)]
        missing = [n for n in names if not any(s.name == n or s.name.startswith(n) for s in self.shots)]
        if missing:
            raise KeyError("%s has no shot called %s" % (self.name, ", ".join(missing)))
        return out
