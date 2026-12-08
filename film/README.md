# The film kit

Panda can act. This folder turns the same model the app draws its buddy from into films: sets
are modelled with [Forma](https://github.com/wrong-nebula/forma), lit and rendered with
[Blender](https://www.blender.org), and joined, with sound made by code, into a file YouTube
takes as it is.

    film/
      make.py        makes a film: python3 film/make.py pao all
      kit/           the tools (a Python package)
      hello/         the smallest film there can be: one shot, one set, four seconds. Copy it.
      pao/           PAO: 5,000 Years Above Earth
      test_kit.py    checks of the kit
      LICENSE        the GNU GPL, version 3: the licence of the code here (see "Licence")
      .build/        everything that is made (hidden, and not kept in git)

Godot never sees this folder (`.gdignore`), and nothing in the app depends on it.

## What it needs

| What | For | How |
|---|---|---|
| Python 3.13, with Blender as a Python module (bpy 5.3.0), numpy, scipy, scikit-image and Pillow | all of it | `pip install -r film/requirements.txt`, in a virtual environment of its own. It pins the versions PAO was made with |
| Forma 0.4.5, at commit `089f2df` | sets and props | built from [its source](https://github.com/wrong-nebula/forma) with Rust 1.82 or later, as below |
| ffmpeg 6 or later | joining the film | your system's package |
| the Inter typeface: InterDisplay-ExtraLight.otf and Inter-Light.otf | PAO's titles | your system's package (`fonts-inter` on Ubuntu) |

Forma, built beside the repository's folder, where the kit looks for it:

    git clone https://github.com/wrong-nebula/forma ../wrong-nebula/forma
    git -C ../wrong-nebula/forma checkout 089f2dfd8d71e30730d143599926aa9b2fb90e79
    cargo build --release --locked -p forma-cli --manifest-path ../wrong-nebula/forma/Cargo.toml

Or set `FORMA` to wherever it is. Run `make.py` with the Python that has `bpy`. Nothing needs a
graphics card: Cycles renders on the processor. Blender still needs a Vulkan or EGL driver to
start, which a server may not have (on Ubuntu, `mesa-vulkan-drivers` gives one). The checks
(`test_kit.py`) run without Blender and Forma, and skip what needs them.

## Making a film

    python3 film/make.py hello list      # the cut: every shot, its length, when it starts
    python3 film/make.py hello check     # what can be wrong before a frame is rendered
    python3 film/make.py hello sets      # the sets and props, and Forma's own picture of each
    python3 film/make.py hello tour room # a set alone, from each view it names
    python3 film/make.py hello stills    # the moments each shot names, on one sheet
    python3 film/make.py hello frames wave 12 40   # chosen frames of one shot, by number
    python3 film/make.py hello rough     # one frame in three, small, with sound: a rough cut
    python3 film/make.py hello draft     # every frame at half size, with sound
    python3 film/make.py hello all       # the film: sound, every frame, the cut, the thumbnail

A shot's name after the step keeps it to that shot (`rough wake door`). Frames are kept, and
only rendered again when something the shot is made from has changed: its own file, its
set, a move, the kit. So `all` can be stopped and started again, and picks up where it was.

What comes out, in `film/.build/<film>/`:

    <film>.mp4       H.264 (high profile, yuv420p, BT.709), 24 frames a second, AAC 48 kHz at
                     384 kb/s, -14 LUFS, the index at the front: what YouTube asks for
    thumbnail.png    1280 x 720
    sound.wav        the sound alone, and sound.png, a picture of it
    stills/, tour/   contact sheets

## How a film is put together

A film is a folder next to the kit, and a Python package:

    pao/
      film.py             its title, its shots in order, its titles, fades, grain
      shots/<name>.py     one shot each
      sets/<name>.py      a set: what is brought to the stage, and its light
      sets/<name>.forma   what Forma makes the set from
      props/<name>.forma  what is held, worn or carried
      moves.py            acting that the shots share
      score.py            the sound

`film.py` (see `kit/film.py` and `kit/cut.py` for all it may say):

    TITLE = "Hello"
    SECONDS = 4                      # optional: the check fails if the shots do not add up to it
    SHOTS = ("wave",)                # the cut
    SIZE = (1280, 720)               # the finished film; drafts are half of it, rough cuts a third
    SHOOT = {"final": dict(size=(960, 540), samples=12)}
                                     # optional: how a look is rendered, where it differs from
                                     # the kit's own (LOOKS in kit/shoot.py). The film is still
                                     # joined at SIZE: smaller frames are scaled up
    TITLES = [dict(text="HELLO", at=2.4, lasts=1.6, size=0.11, spaced=0.5, y=0.2, fade=0.4)]
    FADES = (0.5, 0.5)               # up from black, and back to it
    GRAIN = 3                        # film grain
    VIGNETTE = 0.4                   # darker corners
    THUMBNAIL = dict(shot="wave", t=3.0, titles=[...])

### A shot

    """Panda walks in, stops, and waves."""          # the first line is shown by `list`
    FRAMES = 96                       # at 24 frames a second
    SET = "room"                      # sets/room.py
    CUES = {"stops": 2.0, "waves": 2.3}   # its moments by name, in seconds: the sound is laid on them
    STILLS = (0.8, 3.0)               # moments worth a look, for `stills` (its cues if not given)

    def act(t):                       # Panda's pose at t seconds, or None when he is not there
        ...
    def camera(t):                    # dict(at=, look=, lens=), and if wanted roll=, focus=, blur=
        ...
    def dress(stage):                 # optional: what this shot adds to its set, once
        ...
    def tick(stage, t):               # optional: what moves or changes, every frame
        ...

**Everything a shot does is a function of `t`.** Frames are not rendered in order, nor all
of them (a still, a rough cut), so nothing may depend on the frame before: no counters, no
state, no random numbers without a seed. `kit/fx.py` has dust, sparks, flickers and shakes
written this way.

### Panda

A pose is a dictionary of what differs from standing still. The model and its helpers are
the app's own (`characters/panda/_source/make_frames.py`, reached as `kit.panda.mf`), and
the keys are listed there under `BASE`: `crouch`, `bow`, `twist`, `head_yaw`, `head_nod`,
`mouth`, `eyes`, `look`, `pupil`, `ears`, `arm_l`, `arm_r`, `foot_l`, `foot_r` and so on.
A film adds three:

    at        where the point between his feet is in the set, in metres: (x, y, z)
    heading   which way he faces, in degrees: 0 is towards -y (a camera in front of the
              set), 90 is towards +x, turning anticlockwise seen from above
    stand     False when he is not stood on the floor (carried, leaping, floating): the
              pose's own `y` is then how high he is, in his own units

`kit/acting.py` has what turns moves into a performance:

    acting.clip("idle")(t)            any of the app's 15 moves, as a function of time
    acting.blend(a, b, k)             part way from one pose to another
    acting.waddle(walked)             the app's walk by distance, so that his feet never slide
    acting.along(points, far)         a place and a heading along a path
    mf.arm(raised, forward, across, bent, rolled), mf.reach(side, target), mf.lids(upper, lower),
    mf.ramp, mf.bump, mf.hold, mf.settle       the app's own helpers

Things worth knowing:

- He is 1.2 m tall, and 285 of his own units are that (`kit.panda.METRE`).
- "Left" and "right" in the model are ours when he faces us: `arm_r` is on our right.
- His elbow is a gentle one. Bend an arm more than 30 degrees and it is drawn out thin as a
  blade; `check` catches it.
- He lies on his back with `tip=-90, pivot=120`.
- His ears, arms and tail swing on springs by themselves, as in the app.
- His mesh is made from the model for each frame (about a second a pose on four cores) and
  kept, so a pose that comes again costs nothing. `CELL = 3.2` in a shot makes a coarser,
  quicker mesh, good enough when he is small in the picture.
- Things go in his paws or on his head with `stage.hold(thing, socket)`: the sockets are
  `head`, `body`, `chest`, `ground`, `arm_l`, `arm_r`, `foot_l`, `foot_r`, `palm_l`, `palm_r`
  and `lips`.

### A set

A set is one or more Forma scripts and a Python module that brings them to the stage:

    """The room: what Forma made of room.forma, and its light."""
    from kit import sets

    def build(stage):
        room = stage.bring(sets.made("hello/sets/room.forma"))
        stage.lamp(at=(-1.5, 1.2, 1.6), strength=180, colour="#ffb45e")
        stage.sky("#04050a")
        stage.air("#1a2440", start=4.0, depth=14.0)
        stage.bloom(0.4)
        return room                     # kept as stage.kept["set"], for the shot's tick

    VIEWS = {"wide": dict(at=(0, -6.5, 2.4), look=(0, 0.5, 0.9), lens=28, pao=dict(at=(0, 0, 0)))}

The sets of PAO also name their places (`PLACES`) and give controls: plain functions such
as `door(stage, open_)` that a shot calls from its `tick`. A control sets things from its
arguments alone, so that any frame can be rendered by itself.

`kit/stage.py` is the whole of Blender that a film needs, with a docstring on each part:

    bring, place, copy, hide, thing            what Forma made
    shape, motes, picture, words, shaft        meshes from numbers, dust, pictures, words, beams
    paint, glow, glows, glass, mottle, dress   materials
    sun, lamp, spot, panel, lit, sky           light
    shoot_from, expose, air, bloom             the camera, and the picture after it
    panda, socket, hold                        Panda, and what he holds

Lengths are metres, angles degrees, colours as on a screen (`"#ffcc66"`), x to our right,
y away from us, z up.

### Forma, in short

`forma spec` prints the language. What matters most when writing a set:

- Z is up and lengths are metres, as on the stage. What Forma calls front is -y.
- Trigonometry is in radians; `rot()` and every angle given by name are in degrees.
- `rot` and `scale` turn about the middle of the world, not of the part. A part that will
  move (a door, a lid) is modelled about its hinge and placed with one `inst()`: only then
  is its object's own origin on the hinge.
- A name starting with `_` is a helper and is not exported. Everything else is an object
  with that name on the stage.
- There is no `if`, `min`, `max`, `%` or random number. `(a + b - abs(a - b)) / 2` is the
  smaller of two; `sin(i * 7.31)` does for jitter.
- A script may call macros 2,048 times and loop 8,192 times in all. For more (a terrain),
  let Python write the numbers into the script.
- Faces made by a cut take the cutter's material.
- Colours are as on a screen. A material that lets light through arrives as glass, and
  `bring` makes it the cheap kind.
- Materials of the same name from two files are not joined. Give each file its own names.
- `text3d` has capitals, digits, space and `- . _ :` only.

The film's own sets (`pao/sets/*.forma`, `pao/props/*.forma`) are worked examples of a
dome, a tree, a spiral ramp, a cabin, a rope bridge, bamboo, terrain, a cryo-pod, a blast
door, an iris hatch, a helmet, an escape pod, a lantern and a seed capsule.

### Light that Cycles can afford

Every frame is path-traced on the processor with few samples and then denoised. Pictures
stay clean and quick when:

- there are few lights (eight is plenty), one hard and the rest big and soft;
- what glows in the picture is not what lights the set: `stage.glow(name, lights=False)`
  shows a flame, and a lamp beside it gives its light;
- glass is the thin kind (`stage.glass`), and the thick kind is kept for small things;
- air is `stage.air` (mist by distance) and beams are `stage.shaft` (a picture of a beam):
  there are no volumes.

### Sound

`score.py` gives a `Mix` the length of the film, with sounds laid on it by time. All of it
is made by code in `kit/sound.py`: `tone`, `pad`, `pluck`, `bell`, `hiss`, `thud`, `slide`,
shaped with `shaped`, `swell`, `low`, `high`, `band`, `sweep`, `echo`, `room`.

    def score(film):
        mix = Mix(film.seconds)
        mix.lay(pad([note("A2"), note("E3")], 8.0), at=0.0, gain=0.3)
        mix.lay(thud(0.2, 80), at=film.at("wave", 0.16), gain=0.35, pan=0.4)
        return mix

`film.at(shot, t)` is a moment of a shot in the film's own time, so the sound follows the
cut when a shot's length changes. `t` may be a number of seconds or one of the moments the
shot names in its `CUES` (`film.at("wave", "waves")`): then the sound follows the shot when
it is timed anew as well. A shot's moments are the place to keep the times that its acting,
its effects and its sound all depend on.

## Checks

`python3 film/make.py <film> check` looks at a film before any frame is rendered: the cut
adds up, every camera is a camera, Panda never jumps further than he can in one frame, no
arm is bent past what the model can draw, he is in the picture in every shot he acts in,
every Forma script builds, the titles fit, the sound is as long as the film and is not
silence.

`python3 film/test_kit.py` checks the kit itself.

## How long it takes

On four processor cores, without a graphics card:

| Step | Time |
|---|---|
| Panda's mesh for one pose | about 1 s (kept, and shared between frames that look the same) |
| A set from Forma | under 2 s |
| A rough frame (640 x 360, 6 samples) | 1 to 3 s |
| A draft frame (960 x 540, 10 samples) | 2 to 8 s |

## Licence

The code in this folder is free software: you can share it and change it under the terms of the
GNU General Public License as published by the Free Software Foundation, version 3 or (at your
option) any later version (GPL-3.0-or-later). `LICENSE`, beside this manual, holds the licence's
text. The code is the kit, `make.py`, the checks, this manual, and the films' scripts (their
shots, sets, props and sounds, and the code that draws the pictures): everything in this folder
but the licence's own text and the two files named below. It comes with no warranty, as the
licence says.

This covers what is in this folder, and nothing outside it.

Not under that licence, and all rights reserved:

- the films made here, *PAO* and *hello*, as they are rendered: every frame and every sound of
  them;
- *PAO*'s story and cut (`pao/STORY.md`), and the text that goes up to YouTube with it
  (`pao/upload.md`);
- Panda, which the kit reads from `characters/panda/`, outside this folder: its sprite sheets,
  its model (`_source/make_frames.py`), the script that fitted the model and its reference
  picture;
- the characters: Panda, and the app's other buddies the film draws (Twiga, Frankie, Kibo, Ember
  and Pebble), their names and their designs. The licence of the code that draws them does not
  extend to them.

Copyright © 2026 David Li.
