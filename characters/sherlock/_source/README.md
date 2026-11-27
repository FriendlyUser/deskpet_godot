# How Sherlock was made

Sherlock is a pocket-sized detective: an original chibi design of Arthur Conan Doyle's Sherlock
Holmes, who is in the public domain, made for this project. There is no picture behind him:
every frame of every clip is drawn by `make_frames.py`, with the drawing tools in
`tools/chibi_art.py`. The app never reads this folder (its name starts with `_`), and it is
not part of the builds; it is here so the animations can be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Sherlock, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_violin_solo walk   # rebuilds only the clips named
python3 make_frames.py --sheet                  # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase               # draws docs/sherlock.png, his picture in the README
```

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part (the hat, a sleeve, an eye) is a smooth shape painted in its colour
with a dark outline, then shaded inside its own edge: a hard-edged shadow on the side away from
the light, which comes from the upper right, where he faces, and a thin band of light along the
lit edge. Standing, he is 295 units tall, about two thirds of it head and hat.

**The hat.** A deerstalker with a peak in front and behind, in a brown check, its ear flaps
tied up on top with a little bow.

**The coat.** A tweed Inverness coat, woven with a fine check: the coat itself, buttoned, with
its short cape over the shoulders, open at the front over his cravat and its red pin. The cape,
the coat tails and the bow on his hat hang on springs, so they lag behind when he moves and
swing back after.

**The face.** Big blue eyes with shines that blink, widen, half close, squint and smile
(`^ ^`); brows that rise and knit; a mouth that smirks, smiles, grins, opens, says "o" or goes
flat or wavy. When he raises the glass to his eye, the eye is drawn again inside the lens,
about one and a half times as big, so it swims up huge behind it.

**Arms and hands.** Each arm bends at the elbow to reach wherever a clip puts the hand, as a
real arm would, and is drawn as a tapering sleeve with a rounded hand that holds the glass, the
violin or the bow, makes a fist, or spreads its fingers.

**The rest.** The magnifying glass (a brass rim, a lens with a shine), the violin and its bow,
musical notes, the "?" and "!" over his head, sparkles, paw prints, and the kitten of On the
Case, which sits, washes, walks, jumps and rides on his hat.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x6.webp` | Standing about. Blinks, raises his glass to his eye and looks this way and that through it, lowers it, and strokes his chin, thinking. |
| `walk_10x2.webp` | Wandering: a brisk walk, his coat and cape swinging, his glass at the ready. |
| `sit_10x4.webp` | Sitting with his feet out in front. Examines his shoes through the glass, taps his toes, blinks. |
| `sleep_10x4.webp` | Dozing where he sits, his hat tipped over his eyes. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: his glass waved up beside his head, a hop between the beats, a grin. Listed as **Glass Wave**. |
| `dance_violin_solo_10x8.webp` | **Violin Solo**, eight beats: he plays with his eyes closed, swaying, and the notes float up. |
| `dance_elementary_10x8.webp` | **Elementary!**, eight beats: he ponders, stroking his chin under a "?"; then it comes to him: "!", sparkles, a hop, and his glass held high. |
| `dance_on_the_case_10x15.webp` | **On the Case**, 9.6 seconds: he spots paw prints, follows them through his glass, crouched and sneaking, right to the kitten that made them. The kitten jumps up onto his hat; he carries it home and waves it goodbye. |
| `drag_8x1.webp` | Being carried: eyes wide, arms flailing, legs kicking, cape fluttering. |
| `fall_6x1.webp` | Dropping through the air, arms up, the cape blown up. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM the
eight-beat dances last four seconds.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer, so standing still (the app adds the
breathing) costs nothing: his idle clip has 53 frames, not 120. With every clip loaded at once
Sherlock takes about 140 MB; standing about, with only his idle clip, about 15 MB. On the Case
is long, so it is saved at 70% of the size (the last number of its line in `CLIPS`), and
`character.json` gives it a `scale` that draws it back up to full size. On disk the pack is
about 4 MB.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `violin_solo`, `elementary`, `on_the_case`, `carried`, `falling`). It is given the time
in seconds and returns a pose: only what differs from `BASE`, which lists every setting with a
comment. The ones used most:

- `eyes` (`"open"`, `"wide"`, `"half"`, `"closed"`, `"happy"`, `"squint"`), `look` (where the
  eyes look, -1 to 1 each way), `brows`, `mouth`
- `front_hand`, `back_hand`: where his hands are, in units (`None` lets an arm hang)
- `glass`: where the magnifying glass is: `"hand"`, `"eye"` or `"none"`
- `x`, `y`, `lean`, `squash`, `crouch`, `tilt`, `nod`: the whole of him, and his head
- `feet`, `seated`, `violin`, `bow_x`, `hat_off`, `hat_rider`
- `front`, `back`: anything else to draw in front of him or behind him, as functions of the
  canvas (the notes, the "!", the kitten)

Distances are in units: x = 0 runs up the middle of him and y = 0 is the floor, and negative
y is up. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor. The
clip must end as it began, because it loops. To add a dance, write another function and add a
line to `CLIPS` whose key starts with `dance_`. The colours are the constants at the top.
