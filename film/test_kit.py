#!/usr/bin/env python3
"""Checks of the film kit.

    python3 film/test_kit.py              every check that can run here
    python3 film/test_kit.py sound cut    only the checks whose names start so

Each check is a function below named check_<part>_<what>, and says in its first line what it
holds the kit to. What needs Blender, Forma or ffmpeg is skipped, with a line saying so,
where they are missing. The command ends with an error if any check fails.
"""
import contextlib
import math
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

FILM = Path(__file__).resolve().parent
sys.path.insert(0, str(FILM))

import numpy as np

from kit import acting, check, cut, fx, panda, sets, sound
from kit.film import FPS, Film

mf = panda.mf


class Skip(Exception):
    """A check that cannot run here: its words say what is missing."""


def same(a, b, within=1e-6):
    return abs(a - b) <= within


def blender():
    try:
        import bpy  # noqa: F401
    except ImportError:
        raise Skip("Blender is not here as a Python module (pip install bpy)")


def forma():
    try:
        sets.forma()
    except sets.Wrong:
        raise Skip("Forma was not found (see kit/sets.py)")


def ffmpeg():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise Skip("ffmpeg and ffprobe were not found")


# ---------------------------------------------------------------- acting

def check_acting_blend_ends_where_it_should():
    """A blend at 0 is the first pose, at 1 the second, and half way between is half way."""
    a = dict(crouch=10.0, arm_l=mf.arm(20, 0, 0, 0), eyes=mf.lids(1.0, 0.0))
    b = dict(crouch=30.0, bow=8.0, arm_l=mf.arm(60, 10, 0, 0))
    assert acting.blend(a, b, 0.0) == a and acting.blend(a, b, 1.0) == b
    half = acting.blend(a, b, 0.5)
    assert same(half["crouch"], 20.0) and same(half["bow"], 4.0), half
    assert same(half["arm_l"][0], 40.0) and same(half["arm_l"][1], 5.0), half
    assert same(half["eyes"][0][0], 0.5), "a setting only one pose has is blended from standing still"


def check_acting_waddle_keeps_a_planted_foot_still():
    """While a foot is on the floor it stays where it was put down, however far Panda has walked."""
    step = acting.STEP
    for key, start in (("foot_l", 0.0), ("foot_r", 0.5)):
        placed = []
        for n in range(400):
            walked = 4 * step * n / 400
            foot = acting.waddle(walked)[key]
            if foot[1] == 0.0:                                   # down
                phase = math.floor(walked / (2 * step) + start)
                placed.append((phase, walked + foot[2]))
        for phase in {p for p, _ in placed}:
            where = [w for p, w in placed if p == phase]
            assert max(where) - min(where) < 1e-6, "%s slid %.3f units while it was down" % (key, max(where) - min(where))


def check_acting_along_follows_a_path():
    """A place along a path is as far along it as asked, faces the way the path goes, and stops at its end."""
    path = [(0.0, 0.0), (3.0, 0.0), (3.0, -4.0)]
    at, heading = acting.along(path, 1.0)
    assert same(at[0], 1.0) and same(at[1], 0.0) and same(heading, 90.0), (at, heading)
    at, heading = acting.along(path, 5.0)
    assert same(at[0], 3.0) and same(at[1], -2.0) and same(heading, 0.0), (at, heading)
    at, _ = acting.along(path, 99.0)
    assert same(at[0], 3.0) and same(at[1], -4.0), at


def check_acting_names_a_mesh_by_its_pose_alone():
    """Two frames that look the same share a mesh: where Panda stands does not change it, how he stands does."""
    pose = dict(crouch=5.0, at=(1.0, 2.0, 0.0), heading=30.0)
    assert acting.name_of(pose, 2.4) == acting.name_of(dict(pose, at=(9.0, 9.0, 0.0), heading=200.0), 2.4)
    assert acting.name_of(pose, 2.4) != acting.name_of(dict(pose, crouch=6.0), 2.4)
    assert acting.name_of(pose, 2.4) != acting.name_of(pose, 3.2)
    assert acting.name_of(pose, 2.4) != acting.name_of(dict(pose, stand=False), 2.4)


# ---------------------------------------------------------------- Panda's mesh

def _limited(seconds, what):
    def late(*_):
        raise AssertionError("%s took more than %d s" % (what, seconds))
    signal.signal(signal.SIGALRM, late)
    signal.alarm(seconds)


def check_panda_mesh_is_whole():
    """Panda's mesh is 1.2 m tall, closed (every edge joins two triangles), and painted in real colours."""
    _limited(120, "meshing one pose")
    try:
        made = panda.mesh({})
    finally:
        signal.alarm(0)
    corners, triangles = made["corners"], made["triangles"]
    assert np.isfinite(corners).all() and len(triangles) > 20000, len(triangles)
    tall = corners[:, 2].max() - corners[:, 2].min()
    assert 1.1 < tall < 1.3, "it is %.2f m tall" % tall
    assert abs(corners[:, 2].min()) < 0.01, "it does not stand on the floor: its lowest point is at %.3f" % corners[:, 2].min()
    edges = np.sort(np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    assert (counts == 2).all(), "%d edges do not join exactly two triangles" % int((counts != 2).sum())
    for key in ("colour", "middle", "shine"):
        assert made[key].min() >= 0.0 and made[key].max() <= 1.0, key
    for name in ("head", "body", "chest", "arm_l", "arm_r", "palm_l", "palm_r", "lips"):
        assert name in made, "no socket called %s" % name
    assert made["head"][2][3] > 0.6, "the head's socket is not in its head"


def check_panda_mesh_always_ends():
    """A pose the model cannot draw cleanly (an arm bent to a blade) still gives a mesh, in bounded time.

    Left to itself, refining this pose stops near 90,000 corners for reasons of its own, well
    under the kit's limit, so the limit is tried here with a smaller one: the mesh must stop
    being cut soon after it passes it."""
    _limited(240, "meshing an arm bent past what the model can draw")
    try:
        made = panda.mesh(dict(arm_r=mf.arm(115, 12, 0, 50)), most=30000)
    finally:
        signal.alarm(0)
    corners = len(made["corners"])
    assert 0 < corners < 30000 * 2, "%d corners: the refining went on past its limit" % corners


# ---------------------------------------------------------------- effects

def check_fx_is_a_function_of_time():
    """Motes are where they are at a time whatever was asked before: frames can be rendered in any order."""
    throw = fx.burst(200, seed=3, at=(0, 0, 1), speed=1.2)
    first, there = fx.fly(throw, 1.5, air=1.0, floor=0.0)
    first, there = first.copy(), there.copy()     # in case what it gave back is changed in place later
    fx.fly(throw, 0.2)
    fx.fly(throw, 9.0)
    again, there_again = fx.fly(throw, 1.5, air=1.0, floor=0.0)
    assert np.array_equal(first, again) and np.array_equal(there, there_again), "the motes at 1.5 s are not where they were before other times were asked for"
    assert (first[:, 2] >= 0.0).all(), "a mote fell through the floor"
    a, _ = fx.hang(50, 5, (-1, -1, 0), (1, 1, 2), 3.0)
    b, _ = fx.hang(50, 5, (-1, -1, 0), (1, 1, 2), 3.0)
    assert np.array_equal(a, b)
    assert fx.noise(2.5, seed=4) == fx.noise(2.5, seed=4) and -1.0 <= fx.noise(2.5, seed=4) <= 1.0


def check_fx_eases_and_paths():
    """`smooth` runs from 0 to 1, `pulse` stays between them, and `path` passes through its places."""
    assert fx.smooth(0.0, 1.0, 2.0) == 0.0 and fx.smooth(3.0, 1.0, 2.0) == 1.0 and same(fx.smooth(2.0, 1.0, 2.0), 0.5)
    assert all(0.0 <= fx.pulse(t / 10) <= 1.0 for t in range(40))
    places = [(0, 0, 0), (1, 2, 0), (4, 2, 1), (5, 0, 1)]
    for n, place in enumerate(places):
        got = fx.path(places, n / (len(places) - 1))
        assert all(same(g, p, 1e-9) for g, p in zip(got, place)), (got, place)
    assert fx.mix((0, 0), (2, 4), 0.25) == (0.5, 1.0)


def check_fx_moon_falls_slower():
    """What is thrown on the Moon stays up about six times as long as on the Earth."""
    throw = dict(start=np.zeros((1, 3)), throw=np.array([[0.0, 0.0, 2.0]]), born=np.zeros(1), life=np.full(1, 99.0), size=np.ones(1))
    def lands(pull):
        for n in range(1, 4000):
            if fx.fly(throw, n / 100, pull=pull)[0][0, 2] < 0:
                return n / 100
    assert 5.5 < lands(fx.MOON) / lands(fx.EARTH) < 6.5


# ---------------------------------------------------------------- sound

def check_sound_is_as_long_as_asked():
    """Every sound is as long as it was asked to be, and a room's ring adds nothing to its length."""
    assert same(sound.note("A4"), 440.0, 1e-9) and same(sound.note("C#4"), 277.18, 0.01)
    for made in (sound.tone(220.0, 0.5), sound.hiss(0.5), sound.pluck(220.0, 0.5), sound.bell(440.0, 0.5),
                 sound.pad([220.0, 330.0], 0.5, attack=0.1, release=0.1), sound.thud(0.5)):
        assert len(made) == int(0.5 * sound.RATE), len(made)
        assert np.isfinite(made).all()
    rung = sound.room(sound.bell(440.0, 0.5), 1.0, wet=0.4)
    assert rung.shape[0] >= int(0.5 * sound.RATE) and np.isfinite(rung).all()
    swept = sound.sweep(sound.hiss(0.5), [(0.0, 200.0), (0.5, 4000.0)])
    assert len(swept) == int(0.5 * sound.RATE)


def check_sound_mix_lays_and_masters():
    """A mix is as long as the film, puts a sound at its time and on its side, and is mastered under full scale."""
    mix = sound.Mix(2.0)
    mix.lay(sound.tone(440.0, 0.25), at=1.0, gain=0.8, pan=1.0)
    assert mix.sound.shape == (2 * sound.RATE, 2)
    quiet, loud = np.abs(mix.sound[: sound.RATE - 100]).max(), np.abs(mix.sound[sound.RATE: sound.RATE + sound.RATE // 4]).max(axis=0)
    assert quiet == 0.0, "the sound started before its time"
    assert loud[1] > 0.3 and loud[0] < loud[1] * 0.2, "panned right, it is %s" % (loud,)
    mix.lay(sound.tone(60.0, 1.0), at=1.8, gain=5.0)              # runs past the end, far too loud
    done = mix.mastered()
    assert done.shape == mix.sound.shape and np.abs(done).max() <= 0.9, np.abs(done).max()


def check_sound_picture_takes_any_sound():
    """A picture can be drawn of any sound, even one that is too loud to be written to a file."""
    with tempfile.TemporaryDirectory() as folder:
        out = sound.picture(sound.tone(440.0, 0.5) * 3.0, Path(folder) / "loud.png", wide=200, high=160)
        assert out.exists() and out.stat().st_size > 200


def check_sound_file_round_trip():
    """A sound written to a file and read back is the same sound."""
    with tempfile.TemporaryDirectory() as folder:
        made = np.stack([sound.tone(330.0, 0.2), sound.tone(550.0, 0.2)], axis=1) * 0.5
        sound.write(Path(folder) / "a.wav", made)
        back = sound.read(Path(folder) / "a.wav")
        assert back.shape == made.shape and np.abs(back - made).max() < 1e-3


# ---------------------------------------------------------------- a film, and its checks

def check_film_reads_the_example():
    """The example film is one shot of 96 frames, and knows which files it is made from."""
    film = Film("hello")
    assert [s.name for s in film.shots] == ["wave"] and film.frames == 96 and same(film.seconds, 4.0)
    assert same(film.at("wave", 1.0), 1.0)
    names = {p.name for p in film.shot("wave").files()}
    for wanted in ("wave.py", "room.py", "room.forma", "acting.py", "fx.py", "make_frames.py"):
        assert wanted in names, "%s is not among the files the shot is made from: %s" % (wanted, sorted(names))
    assert film.pick(["wa"])[0].name == "wave"
    try:
        film.pick(["nothing"])
    except KeyError:
        pass
    else:
        raise AssertionError("a shot that is not there was picked")


@contextlib.contextmanager
def _copy_of_hello():
    """A copy of the example film in a folder of its own next to it, for a check to change:
    gives the folder. A film's name is its folder's."""
    with tempfile.TemporaryDirectory(dir=FILM) as folder:
        name = Path(folder).name
        shutil.copytree(FILM / "hello", Path(folder), dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        for path in Path(folder).rglob("*.py"):
            path.write_text(path.read_text().replace("hello/sets/room.forma", name + "/sets/room.forma"))
        try:
            yield Path(folder)
        finally:
            for key in [k for k in sys.modules if k == name or k.startswith(name + ".")]:
                del sys.modules[key]


def check_film_stamp_follows_its_files():
    """A shot's stamp changes when a file it is made from changes, and not otherwise."""
    with _copy_of_hello() as folder:
        film = Film(folder.name)
        shot = film.shot("wave")
        before = shot.stamp()
        assert before == shot.stamp()
        script = folder / "sets" / "room.forma"
        script.write_text(script.read_text() + "\n# a change\n")
        assert shot.stamp() != before, "the set's script changed and the stamp did not"


def check_film_finds_a_moment_by_its_name():
    """A moment a shot names is found by name, in the film's own time, wherever the shot is in the cut; a name it does not have is refused."""
    with _copy_of_hello() as folder:
        shutil.copyfile(folder / "shots" / "wave.py", folder / "shots" / "again.py")
        text = (folder / "film.py").read_text()
        (folder / "film.py").write_text(text.replace('SHOTS = ("wave",)', 'SHOTS = ("wave", "again")').replace("SECONDS = 4", "SECONDS = 8"))
        film = Film(folder.name)
        cues = film.shot("again").cues
        assert cues and "waves" in cues, "the example names no moments"
        assert same(film.at("wave", "waves"), cues["waves"]) and same(film.at("again", "waves"), 4.0 + cues["waves"])
        assert film.shot("wave").stills == (0.8, 3.0), "a shot's own STILLS come before its moments"
        try:
            film.at("again", "sneezes")
        except KeyError as wrong:
            assert "waves" in str(wrong), "the refusal does not say which moments there are: %s" % wrong
        else:
            raise AssertionError("a moment the shot does not name was found")


class _Shot:
    """A shot made up for a check: Panda stood in front of a camera, unless told otherwise."""

    def __init__(self, act=None, camera=None, frames=24):
        self.name, self.frames = "made_up", frames
        self.film = type("F", (), {"size": (1920, 1080)})()
        self._act = act or (lambda t: dict(at=(0.0, 0.0, 0.0)))
        self.camera = camera or (lambda t: dict(at=(0.0, -4.0, 1.0), look=(0.0, 0.0, 0.6), lens=35))

    def poses(self):
        return [self._act(i / FPS) for i in range(self.frames)]


def _found(shot):
    return check.shot(shot, lambda text: None)


def check_check_passes_a_good_shot():
    """A shot with nothing wrong in it is found to have nothing wrong."""
    assert _found(_Shot()) == []


def check_check_catches_a_bent_arm():
    """An arm bent further than the model can draw is caught before it is rendered."""
    found = _found(_Shot(act=lambda t: dict(at=(0.0, 0.0, 0.0), arm_r=mf.arm(100, 10, 0, 50))))
    assert len(found) == 1 and "bends arm_r" in found[0], found
    assert _found(_Shot(act=lambda t: dict(at=(0.0, 0.0, 0.0), arm_r=mf.arm(100, 10, 0, 25)))) == []


def check_check_catches_a_jump():
    """Panda cannot be in one place in one frame and far away in the next."""
    found = _found(_Shot(act=lambda t: dict(at=(0.0 if t < 0.5 else 3.0, 0.0, 0.0))))
    assert len(found) == 1 and "jumps" in found[0], found


def check_check_catches_a_lost_panda():
    """A shot in which Panda acts but is never in the picture is caught."""
    found = _found(_Shot(camera=lambda t: dict(at=(0.0, -4.0, 1.0), look=(0.0, -9.0, 1.0), lens=35)))
    assert len(found) == 1 and "never in the picture" in found[0], found


def check_check_catches_a_bad_camera():
    """A camera must say where it is and what it looks at, with a lens that is one, and not sit inside Panda."""
    assert "must give at and look" in _found(_Shot(camera=lambda t: dict(at=(0.0, -4.0, 1.0))))[0]
    assert "mm lens" in _found(_Shot(camera=lambda t: dict(at=(0.0, -4.0, 1.0), look=(0.0, 0.0, 0.6), lens=2)))[0]
    assert "looks at the place it is at" in _found(_Shot(camera=lambda t: dict(at=(0.0, 0.0, 1.0), look=(0.0, 0.0, 1.0))))[0]
    assert "inside it" in _found(_Shot(camera=lambda t: dict(at=(0.0, -0.1, 0.6), look=(0.0, 0.2, 0.6), lens=35)))[0]


def check_check_catches_a_moment_outside_its_shot():
    """A moment named after the shot has ended, or that is no number, is caught."""
    late = _Shot()
    late.cues = {"door": 0.5, "late": 5.0}
    found = _found(late)
    assert len(found) == 1 and "'late'" in found[0], found
    late.cues = {"door": "soon"}
    found = _found(late)
    assert len(found) == 1 and "'door'" in found[0], found
    late.cues = {"door": 0.5, "end": 1.0}
    assert _found(late) == []


def check_check_refuses_a_shot_of_its_own_size():
    """A shot may ask for its own samples, but not for frames of another size than the rest."""
    odd = _Shot()
    odd.module = type("S", (), dict(SHOOT={"final": dict(samples=6, size=(640, 360))}))
    found = _found(odd)
    assert len(found) == 1 and "gives a size" in found[0], found
    odd.module = type("S", (), dict(SHOOT={"final": dict(samples=6)}))
    assert _found(odd) == []


def check_check_sees_what_a_camera_sees():
    """`seen` knows what is in front of a camera and inside its picture, and what is not."""
    camera = dict(at=(0.0, -10.0, 1.0), look=(0.0, 0.0, 1.0), lens=36)
    assert check.seen(camera, (0.0, 0.0, 1.0))[0] and same(check.seen(camera, (0.0, 0.0, 1.0))[1], 10.0)
    assert check.seen(camera, (4.9, 0.0, 1.0))[0] and not check.seen(camera, (5.1, 0.0, 1.0))[0]      # half the picture is 5 m wide at 10 m
    assert not check.seen(camera, (0.0, -20.0, 1.0))[0], "what is behind the camera is not seen"


# ---------------------------------------------------------------- the cut

def check_cut_writes_words():
    """Words for a title come as a picture that is clear but for the letters, and a card is the film's size."""
    made = cut.words("PAO", 80, spaced=0.5)
    alpha = np.asarray(made)[:, :, 3]
    assert made.mode == "RGBA" and alpha.max() == 255 and alpha.min() == 0
    wide = cut.words("PAO", 80, spaced=2.0).size[0]
    assert wide > made.size[0], "letters set further apart take no more room"
    card = cut._card(dict(text="PAO\nA FILM", size=0.1, y=0.3), (640, 360))
    assert card.size == (640, 360) and np.asarray(card)[:, :, 3].max() == 255


def check_cut_titles_take_a_typeface():
    """A title in a typeface of its own is drawn in it, where this computer has it."""
    thin, bold = "InterDisplay-Thin.otf", "Inter-Bold.otf"
    for name in (thin, bold):
        if Path(str(getattr(cut._font(40, (name,)), "path", ""))).name != name:
            raise Skip("the typeface %s is not on this computer" % name)
    ink = {}
    for name in (thin, bold):
        card = cut._card(dict(text="PAO", size=0.3, font=name), (640, 360))
        ink[name] = int((np.asarray(card)[:, :, 3] > 128).sum())
    assert 0 < ink[thin] * 2 < ink[bold], "the thin title is not thinner than the bold one: %s" % ink


def check_cut_titles_fade_as_asked():
    """A title fades in and out over the seconds it is given, or only in, to hold to the end."""
    from kit import cut
    both = cut._title_filter(0, dict(text="PAO", at=2.0, lasts=3.0, fade=0.5))
    assert "fade=in:st=0:d=0.500" in both and "fade=out:st=2.500:d=0.500" in both and "PTS+2.000" in both, both
    held = cut._title_filter(1, dict(text="PAO", at=47.25, lasts=2.75, fade=(0.75, 0)))
    assert "fade=in:st=0:d=0.750" in held and "fade=out" not in held and held.endswith("[t1]"), held
    assert "fade" not in cut._title_filter(0, dict(text="PAO", at=0.0, lasts=1.0, fade=0)), "a title with no fade still fades"


def check_cut_stands_in_for_missing_frames():
    """A film can be joined while it is still being rendered: a missing frame is the last one before it."""
    from PIL import Image
    with tempfile.TemporaryDirectory() as folder:
        film = Film("hello")
        film.build = Path(folder)
        shot = film.shot("wave")
        there = film.build / "rough" / shot.name
        there.mkdir(parents=True)
        for i in (0, 10):
            Image.new("RGB", (64, 36), (i * 20, 0, 0)).save(there / ("%04d.png" % i))
        paths, missing = cut.frames_of(film, "rough")
        assert len(paths) == 96 and missing == 94
        assert paths[5].name == "0000.png" and paths[10].name == "0010.png" and paths[95].name == "0010.png"


def check_cut_joins_what_youtube_takes():
    """The joined film is H.264 in yuv420p at 24 frames a second with AAC at 48 kHz, as long as its frames, its index at the front."""
    ffmpeg()
    from PIL import Image
    with tempfile.TemporaryDirectory() as folder:
        film = Film("hello")
        film.build = Path(folder)
        shot = film.shot("wave")
        there = film.build / "rough" / shot.name
        there.mkdir(parents=True)
        for i in range(0, 96, 12):
            Image.new("RGB", (426, 240), (40 + i, 60, 90)).save(there / ("%04d.png" % i))
        mix = sound.Mix(film.seconds)
        mix.lay(sound.tone(330.0, 3.0), at=0.5, gain=0.4)
        mix.wav(film.build / "sound.wav")
        out = cut.join(film, "rough", say=lambda text: None)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,pix_fmt,r_frame_rate,sample_rate,width,height:format=duration",
                                "-of", "default=noprint_wrappers=1", str(out)], capture_output=True, text=True).stdout
        for wanted in ("codec_name=h264", "pix_fmt=yuv420p", "r_frame_rate=24/1", "codec_name=aac", "sample_rate=48000", "width=426", "height=240"):
            assert wanted in probe, "%s is not in:\n%s" % (wanted, probe)
        seconds = float([line for line in probe.splitlines() if line.startswith("duration=")][0].split("=")[1])
        assert abs(seconds - film.seconds) < 0.1, seconds
        data = out.read_bytes()
        assert 0 < data.find(b"moov") < data.find(b"mdat"), "the index is not at the front of the file (faststart)"
        heard = cut.loudness(out)
        assert abs(float(heard["input_i"]) + 14.0) < 1.5, "the film is at %s LUFS, not -14" % heard["input_i"]


def check_shoot_sheet_spreads_what_is_rendered():
    """A sheet of a shot's frames takes them evenly from the first rendered to the last, and says which is which."""
    from PIL import Image
    from kit import shoot
    with tempfile.TemporaryDirectory() as folder:
        film = Film("hello")
        film.build = Path(folder)
        there = film.build / "rough" / "wave"
        there.mkdir(parents=True)
        for i in range(0, 96, 3):
            Image.new("RGB", (64, 36), (i * 2, 40, 90)).save(there / ("%04d.png" % i))
        told, laid = [], []
        real = shoot._sheet
        shoot._sheet = lambda cells, path, **how: laid.extend(cells) or real(cells, path, **how)
        try:
            made = shoot.sheet(film, film.shots, "rough", cells=12, say=told.append)
        finally:
            shoot._sheet = real
        assert len(made) == 1 and made[0].exists(), made
        assert len(laid) == 12, "%d frames were laid out, not 12" % len(laid)
        for path, words in laid:
            i = int(Path(path).stem)
            assert "frame %d " % i in words and "%.2f s" % (i / 24) in words, "frame %d is labelled %r" % (i, words)
        picture = Image.open(made[0])
        assert picture.size == (640 * 3, (360 + 22) * 4), picture.size
        corner = picture.getpixel((5, 30)), picture.getpixel((640 * 2 + 5, (360 + 22) * 3 + 30))
        assert corner[0][0] == 0 and corner[1][0] == 93 * 2, "the first and last frames are not the ones rendered first and last: %s" % (corner,)
        assert shoot.sheet(film, film.shots, "draft", say=told.append) == [] and "no frame" in told[-1]


def check_cut_makes_the_film_its_own_size():
    """A film that renders its frames smaller (its SHOOT) is still joined at its own size, and its drafts are not changed by that."""
    ffmpeg()
    from PIL import Image
    from kit import shoot
    with tempfile.TemporaryDirectory() as folder:
        film = Film("hello")
        assert shoot.sized(film, "final")["size"] == (1280, 720) and shoot.sized(film, "draft")["size"] == (640, 360)
        film.module = type("M", (), dict(vars(film.module), SHOOT={"final": dict(size=(320, 180), samples=5)}))
        how = shoot.sized(film, "final")
        assert how["size"] == (320, 180) and how["samples"] == 5 and how["bounces"] == shoot.LOOKS["final"]["bounces"], how
        assert shoot.sized(film, "draft")["size"] == (640, 360)
        shot = film.shot("wave")
        shot.module = type("S", (), dict(SHOOT={"final": dict(samples=3, size=(10, 10))}))
        assert shoot.sized(film, "final", shot)["samples"] == 3 and shoot.sized(film, "final", shot)["size"] == (320, 180), "a shot's own samples are not used, or it changed the size"
        assert shoot.sized(film, "draft", shot)["samples"] == shoot.LOOKS["draft"]["samples"]
        film.build = Path(folder)
        there = film.build / "final" / "wave"
        there.mkdir(parents=True)
        Image.new("RGB", (320, 180), (40, 60, 90)).save(there / "0000.png")
        out = cut.join(film, "final", say=lambda text: None)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "default=noprint_wrappers=1", str(out)],
                               capture_output=True, text=True).stdout
        assert "width=1280" in probe and "height=720" in probe, probe


def check_film_keeps_no_sound_where_the_app_looks():
    """What the kit makes (sound files among it) is kept in a hidden folder, which the app's own checks do not look in; Godot does not import from it either."""
    from kit import shoot
    for where in (sets.BUILD, Film("hello").build):
        inside = where.relative_to(FILM).parts
        assert inside[0].startswith("."), "%s is not in a hidden folder: the app's checks would find the film's sound in it" % where
    assert (FILM / ".gdignore").exists(), "film/.gdignore is missing: Godot would import every picture the kit makes"
    assert shoot.folder_of(Film("hello"), Film("hello").shot("wave"), "rough").relative_to(FILM).parts[0].startswith(".")


# ---------------------------------------------------------------- Forma

def check_sets_makes_and_keeps():
    """Forma makes a set once, and the same file is given again until the script changes."""
    forma()
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "box.forma"
        script.write_text('crate = box(1, 2, 3, z0=0) | mat("crate_wood", color=(0.5, 0.4, 0.3))\n')
        first = sets.made(script)
        assert first.exists() and first.stat().st_size > 500
        made_at = first.stat().st_mtime_ns
        assert sets.made(script) == first and first.stat().st_mtime_ns == made_at, "it was made again though nothing changed"
        script.write_text(script.read_text() + 'lid = box(1, 2, 0.1, z0=3) | mat("crate_wood", color=(0.5, 0.4, 0.3))\n')
        second = sets.made(script)
        assert second != first and second.exists()
        first.unlink()
        second.unlink()


def check_sets_says_what_forma_said():
    """A script Forma cannot read raises an error with Forma's own words, and leaves no file behind."""
    forma()
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "wrong.forma"
        script.write_text("crate = bax(1, 2, 3)\n")
        try:
            sets.made(script)
        except sets.Wrong as error:
            assert "bax" in str(error), error
        else:
            raise AssertionError("a script with a mistake in it was made into a set")


def check_sets_of_every_film_build():
    """Every Forma script of every film here builds.

    What Forma made is kept, so on a machine that has made the sets before, Forma runs only
    for the scripts changed since: this proves the rest were made once, not that they would
    build again. Delete film/.build/sets to build them all."""
    forma()
    scripts = sorted(p for p in FILM.glob("*/*/*.forma") if not p.parts[-3].startswith("."))
    assert scripts, "no Forma script was found"
    for script in scripts:
        sets.made(script)


# ---------------------------------------------------------------- Blender

def check_stage_renders_a_frame():
    """The stage brings a set from Forma, puts Panda on it with his colours and sockets, and renders a picture that is not black."""
    blender()
    forma()
    from PIL import Image
    from kit.stage import Stage
    with tempfile.TemporaryDirectory() as folder:
        stage = Stage(dict(size=(160, 90), samples=2, bounces=1))
        room = stage.bring(sets.made("hello/sets/room.forma"))
        for name in ("floor", "wall", "step", "post", "lamp", ""):
            assert name in room, "the set has no %r: %s" % (name, sorted(room))
        panel = stage.panel(at=(2.0, -3.0, 3.0), look=(0, 0, 0.6), strength=600, size=2.0)
        assert same(panel.data.energy, 600.0), "a light of strength 600 was made %s strong" % panel.data.energy
        takes = acting.bake([dict(at=(0.5, 0.0, 0.0), heading=90.0)], Path(folder) / "meshes", springs=False)
        pao = stage.panda(takes[0])
        assert len(pao.data.vertices) > 10000 and "Col" in pao.data.color_attributes and "shine" in pao.data.attributes
        head = stage.socket("head")
        assert same(head[0][3], 0.5, 0.15) and 0.6 < head[2][3] < 1.2, "his head is at %s" % (tuple(round(head[i][3], 2) for i in range(3)),)
        stage.motes("Dust", [(0, 0, 1), (0.2, 0, 1.2)], 0.01)
        stage.words("Sign", "PAO", at=(0, 1, 1), size=0.3)
        stage.shaft("Beam", (0, 0, 3), (0, 0, 0))
        stage.air("#203050")
        stage.bloom(0.3)
        stage.shoot_from(at=(0.5, -4.0, 1.0), look=(0.5, 0.0, 0.6), lens=35)
        out = stage.render(Path(folder) / "frame.png")
        picture = np.asarray(Image.open(out).convert("RGB"))
        assert picture.shape == (90, 160, 3) and picture.max() > 60 and picture.std() > 5, "the frame is black or flat"


def check_shoot_renders_only_what_is_asked():
    """A shot is rendered a frame at a time: only the frames asked for, kept, and not rendered twice."""
    blender()
    forma()
    from PIL import Image
    from kit import shoot, stage
    with tempfile.TemporaryDirectory() as folder:
        film = Film("hello")
        film.build = Path(folder)
        shot = film.shot("wave")
        stage.LOOKS["tiny"] = dict(size=(160, 90), samples=1, bounces=1)
        try:
            said = []
            paths = shoot.shoot(film, shot, "tiny", only=[0, 60], say=said.append)
            assert sorted(paths) == [0, 60] and all(p.exists() for p in paths.values())
            with Image.open(paths[0]) as frame:
                assert frame.size == (160, 90), "a look of 160 x 90 was rendered at %s x %s" % frame.size
            made_at = {i: p.stat().st_mtime_ns for i, p in paths.items()}
            again = shoot.shoot(film, shot, "tiny", only=[0, 60], say=said.append)
            assert {i: p.stat().st_mtime_ns for i, p in again.items()} == made_at, "frames that were there were rendered again"
            assert len(list((film.build / "tiny" / "wave").glob("*.png"))) == 2
        finally:
            del stage.LOOKS["tiny"]


# ---------------------------------------------------------------- running them

def main():
    wanted = sys.argv[1:]
    checks = [(name[6:], thing) for name, thing in sorted(globals().items()) if name.startswith("check_") and callable(thing)]
    if wanted:
        checks = [(name, thing) for name, thing in checks if any(name.startswith(w) for w in wanted)]
    failed = skipped = 0
    for name, thing in checks:
        began = time.time()
        try:
            thing()
            print("ok     %-44s %5.1f s" % (name, time.time() - began))
        except Skip as why:
            skipped += 1
            print("skip   %-44s %s" % (name, why))
        except Exception:
            failed += 1
            print("FAIL   %-44s %s" % (name, (thing.__doc__ or "").strip()))
            print("       " + traceback.format_exc().strip().replace("\n", "\n       "))
    print("%d checks: %d passed, %d skipped, %d failed" % (len(checks), len(checks) - failed - skipped, skipped, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
