# How Dracula was made

Dracula is a little vampire count: a chibi Count Dracula (the character of Bram Stoker's novel,
which is in the public domain) with slicked-back black hair and a widow's peak, pointed ears,
big ruby eyes and one small fang; a tall collar, red inside; a black cape lined with crimson,
pinned with a ruby brooch; a lace jabot, an embroidered waistcoat, a tailcoat and white gloves.

**He is made from one picture**, `reference.jpg`: a drawing of him standing and waving, made
with an AI image generator and supplied by the project's author. Every frame of every clip is
that drawing, moved: `make_frames.py` lifts him off the paper, cuts him into parts along the
drawn lines, paints in what each part hid, and poses the parts like a paper puppet. Nothing of
him is redrawn, so he looks exactly like the picture in every frame. His bats, the smoke and
the moon are not in the picture: the script paints those, in the picture's style. The tools it
uses are in `tools/paper_puppet.py`.

The app never reads this folder (its name starts with `_`), and it is not part of the builds:
the picture itself does not ship, only the frames made from it.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `reference.jpg` | The picture he is made from, as supplied (1024 x 1024). **Not kept in the repository**: put it here to rebuild him (see below). |
| `make_frames.py` | Cuts the picture up, poses it, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

First put the picture he is made from in this folder as `reference.jpg`. It is not kept in the
repository (`.gitignore` leaves it out, so it cannot be committed by accident); the author has
it. Every point of the cut is measured on that one file, so the script checks it by its SHA-256
(`5c9817726792add703c6bab5217b25078905d635c9d30f3647a0d6b8548fb982`) and stops, saying so, if
the file is missing or is another picture, before it touches anything.

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about five minutes and writes the sheets and `character.json` into the folder above.
**It deletes every sheet in that folder first**, so no picture from an earlier look can be left
behind. Then right-click the mate and choose **Character > Reload characters** (or run the
character preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the
same files.

```bash
python3 make_frames.py dance_bat_swarm walk    # rebuilds only the clips named (their old sheets go first)
python3 make_frames.py --sheet                 # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase              # draws docs/dracula.png, his picture in the README
python3 make_frames.py --parts parts.png       # the picture cut into its parts, to check the cut
python3 make_frames.py --outlines cut.png      # the picture with every part tinted and outlined
python3 make_frames.py --preview out.png idle 1.5 2.0 2.5    # moments of a clip, side by side
python3 make_frames.py --preview out.png walk --big          # eight moments of it, twice the size
```

For every clip the script prints how many frames it has, what it takes on disk and in memory,
and how steadily it moves: the biggest change from one frame to the next, and whether any
change stands out from the ones round it ("no jolt" is what to look for).

## From a picture to a puppet

**Off the paper.** The figure is everything that is not white paper joined to the edge of the
picture; the grey shadow drawn under his feet goes too (the app draws its own). His white
gloves and jabot stay, because a drawn line closes them in. At the figure's edge the paper's
white is taken out of the colour, so he has no pale fringe on a dark desktop.

**Cut along the lines.** Each part is given in `cut_picture()` as an outline: a list of points
in the picture's own pixels. Between two plain points the outline follows the drawn line (the
script finds the darkest path); a `free()` point is reached by a straight cut. The parts, from
the front: his brows, eyes, mouth and nose (each with a soft edge in the skin round it); the
right wing of his collar, which folds forward over his jaw; his head; the inside of that
collar wing; the rest of the collar with the cape over his shoulders and the brooch; the
tailcoat, waistcoat and jabot; each arm, with its cuff and glove; each leg; and the cape,
which is everything else. A part in front owns the line it is drawn with.

**What was hidden.** An outline goes round the whole part, the bits behind other parts
included: the jaw under the collar, the shoulders under the cape, the tops of the legs under
the coat, the cape's lining behind his body. Those bits are painted in from the part's own
colours, carried inwards from what can be seen, with the drawing's grain copied over them, and
the lines in `INK` give them the outline they would have had. They show only when a part
moves.

**Posed.** `layers()` turns a pose into the things to draw, back to front. A part is moved,
turned about a joint (the neck, a shoulder, a wrist, a hip) and scaled; and it can be bent
softly, so that some of it follows one joint and some another with no seam between: the cape
hangs from his right arm and follows it, its hem sways and spreads, a ripple runs down it, a
hand turns at the wrist with the cuff bending between. Every frame is drawn three times
larger than it is saved and averaged down, and each pixel is worked out from where in the
picture it comes from, so a part can move by a fraction of a pixel: nothing snaps.

**The face.** His eyes close by moving what is drawn: the upper lash line comes down to meet
the lower lid, which gives a blink and, held, sleeping eyes; or it slides down as an arch
while the eye under it fades, which gives happy eyes (`^ ^`). The irises slide to look about,
the eyes can widen, the brows lift and knit. The mouth is the picture's smile, or one of three
painted ones (wide open, an "o", a frown), each keeping the fang.

**Painted in his style.** The bats (his little one with yellow eyes, and the larger red-eyed
one he turns into), the smoke, the crescent moon and the sparkles are painted by the script
with the picture's own line colour, soft shading and grain.

## The clips

Every clip is drawn at 30 frames a second, except the two fishing clips, which hold each picture
for three or two of those thirtieths (10 and 15 frames a second).

| Clip | When the app shows it |
| --- | --- |
| `idle` | Standing with his cape held out on one arm. He blinks; raises his hand and waves, as in the picture, with a smile; and later sweeps his cape out with the other arm, a glint on his fang. |
| `walk` | Wandering: a toddling walk, rocking from foot to foot, the cape swinging behind him. |
| `sit` | Sitting on the floor, his cape spread round him. His little bat flutters down to his glove; they look at each other, he laughs, and it flies off. |
| `sleep` | Asleep where he sits, his head on one side. Now and then it sinks and he rights it. The app adds the breathing and the Zs. |
| `dance` | During all 15 built-in dance moves, which add their own body motion: the cape flung wide on the beat and drawn in again, with a laugh. Listed as **Cape Swish**. |
| `dance_bat_swarm` | **Bat Swarm**, eight beats: he lifts his cape, vanishes in a burst of smoke, and a swarm of bats circles where he stood; they gather, another burst, and he is back, cape wide. |
| `dance_night_flight` | **Night Flight**, ten seconds: he spreads his cape and turns into a bat in a burst of smoke, flies loops under a crescent moon with his little bat close behind, swoops back down, and lands as himself with a bow. |
| `drag` | Being carried: dangling, legs swinging, cape swaying, and not amused. |
| `fall` | Dropping through the air: arms up, eyes wide, the cape blown up round him. |
| `fish_hold` | Fishing, waiting for a bite: he holds the rod out over the pond in his right glove and waits, breathing slowly, his eyes on the float; now and then he blinks. |
| `fish_reel` | Fishing, reeling in a catch: leaning back, his brows knit and his mouth set, he gives the rod a tug twice a turn, screwing up his eyes as he pulls, his free arm swinging out for balance. |

Clip dances get no motion from the app. At the usual 120 BPM Bat Swarm lasts four seconds.

The app draws the fishing rod, the line, the float, the pond and the catch. In both fishing
clips the middle of his right palm stays on one point in every frame, the clip's `"grip"` in
`character.json` (in the frame's pixels, like `"anchor"`), and the app draws the rod from there,
with a fist over its handle. Waiting, his hand is held out a little lower than it rests in his
idle clip (36% of his height up from the floor, and 0.29 of it in front of his middle); reeling,
he leans back and it is higher and nearer him (44% up, 0.25 in front).

## Smooth, and why

- **Thirty frames a second**, every clip but the fishing ones (the old pack was drawn at 10 to
  25). Those two hold each picture for three or two thirtieths (10 and 15 frames a second),
  which keeps them small: waiting, he hardly moves, and his tugs on the rod are small. A pose
  is held after the cape's springs have run (`prepare`), so the follow-through is still there,
  and every change still falls where the other clips' changes fall.
- **Nothing snaps.** Parts move by fractions of a pixel, eased in and out; the cape follows on
  a spring and settles.
- **Loops close.** Each clip ends where it began, and the script checks the step from the last
  frame to the first like any other.
- **Timed for the app.** The app draws 30 or 60 times a second and counts a clip's time from
  the moment it starts, so a change of frame timed at exactly 1/30 s, 2/30 s... would fall on
  the very instants the app draws at, and it would show some frames twice and skip others.
  Every change is timed half a screen refresh early (see `timings()` in the kit), which puts
  it squarely between two of those instants. The one change that cannot be moved is the clip
  starting again; so a clip that is still moving then ends with its first frame once more,
  for the last 1/120 s, and whichever side of that instant the app lands on, it shows the
  same picture. (That is why such a clip has one frame more than it has pictures. An export
  leaves the extra one out.)
- **Checked.** `tests/run_tests.gd` plays every clip the way the app does, at 30 and at 60
  frames a second, and fails if a picture is skipped or shown for the wrong time.

## Memory and size

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer, and between the things he does in his
idle clip he stands quite still (the app adds the breathing), so its 240 moments are 161
frames. With every clip loaded at once Dracula takes about 206 MB; standing about, with only
his idle clip, about 40 MB (the old pack: 140 MB and 37 MB, at half the frames a second or
fewer). Bat Swarm and Night Flight are saved at 70% and 60% of the size, and the two fishing
clips at 75% (the last number of their lines in `CLIPS`), and `character.json` gives each a
`scale` that draws it back up to full size. The fishing clips take about 7 MB between them (5
and 2), and are in memory only while he fishes.

On disk the pack is about 8 MB. A drawing with grain in it packs badly, because no two of its
pixels are quite alike; so before the frames are saved their colours are rounded to the
nearest 4 of 255 (at most 2 away, which cannot be seen), and that halves the files.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `bat_swarm`, `night_flight`, `carried`, `falling`, `fish_hold`, `fish_reel`). It is
given the time in seconds and returns a pose: only what differs from `BASE`, which lists every
setting with a comment. The ones used most:

- `shut` (how far the eyes are closed, 0 to 1) and `eyes` (`"blink"` or `"smile"`), `look`,
  `wide`, `brows`, `mouth` (`"smile"`, `"open"`, `"o"`, `"frown"`) and `open`
- `arm_r`, `hand_r`, `arm_l`, `hand_l`: each arm about its shoulder and each hand about its
  wrist, in degrees. `arm_r` is 0 in the picture's wave and `REST` (24) with the arm held out
- `tilt`, `nod`, `face`: his head about the neck, moved down, and his features moved on it
- `x`, `y`, `lean`, `squash`, `sit`, `leg_l`, `leg_r`: the whole of him, and his legs
- `sway`, `flare`, `lift`, `ripple`: the cape (`prepare` adds the follow-through)
- `gone`: 1 while he is not there (turned into bats, or a bat); between 0 and 1 he fades
- `bats`, `puffs`, `stars`, `moon`: what else is in the scene
- `held`: how many thirtieths of a second each picture is held (3 and 2 in the fishing clips)

Positions are in the picture's own pixels, y downwards; his soles are at `FLOOR`. `CLIPS`
gives each clip its menu name, length and pixel factor. A clip must end as it began, because
it loops. `POINTS` gives the fishing clips their grip (`HOLD_GRIP`, `REEL_GRIP`), where the
middle of his right palm (`PALM`) holds the rod; `reach()` turns his arm at the shoulder in
every frame, so the palm stays on the grip however he breathes or leans. To add a dance, write
another function and add a line to `CLIPS` whose key starts with `dance_`.

To change the cut, move the points in `cut_picture()` and look at `--parts` and `--outlines`
(to read points off the picture: `python3 tools/paper_puppet.py grid reference.jpg piece.png 300,400,660,600`). To start another
buddy from a picture of its own, copy this folder, put the picture in it, and work through
`cut_picture()`, the joints at the top and `layers()`; `docs/MAKING_CHARACTERS.md` has the
steps.
