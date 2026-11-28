# How Jester was made

Jester is a court jester: an original character made for this project. There is no picture
behind him: every frame of every clip is drawn by `make_frames.py`, with the drawing tools in
`tools/chibi_art.py`. The app never reads this folder (its name starts with `_`), and it is not
part of the builds; it is here so the animations can be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Jester, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_cartwheels walk   # rebuilds only the clips named
python3 make_frames.py --sheet                 # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase              # draws docs/jester.png, his picture in the README
```

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part (the hood, a sleeve, an eye) is a smooth shape painted in its colour
with a dark wine-brown outline, then shaded inside its own edge: a hard-edged shadow on the side
away from the light, which comes from the upper right, where he faces, and a thin band of light
along the lit edge. Where a part is in two colours (the hood, the tunic), each colour gets its
own shadow and light. Standing, he is about 360 units tall from his soles to the bell on top.

**His colours.** He is dressed the old way, in two colours, one on each side and swapped over
from top to bottom: red and sunflower yellow, with violet and gold. His hood is red on his right
and yellow on his left; his near sleeve is yellow and his far one red; his near leg red and his
far one yellow.

**The hood.** A hood with three floppy points, red, violet and yellow, each ending in a round
golden jingle bell, and a violet band across his brow set with gold studs. The points swing on
springs, each at its own pace, so they lag behind when he moves, fly up when he drops, and
bounce when he hops; when they swing fast enough to ring, the bells give off a glint. Asleep,
the middle point flops down over his eyes.

**The face.** A chestnut fringe under the band, green eyes that blink, widen, half close, squint,
wink, go cross-eyed and spin (seeing stars), rosy cheeks, a little violet diamond painted under
his near eye, and a mouth that smiles, grins, laughs, smirks, says "o" or wobbles.

**Under it.** A cream ruff of rounded points with a tiny bell on each; a tunic of red and yellow
diamonds with a dagged hem and a violet belt with a gold buckle; puffed sleeves with pointed
cuffs in the other colour; hose; and violet shoes whose long toes curl up into a bell.

**His marotte.** A turned wooden stick with a tiny jester's head on top, dressed in the opposite
colours to his, with its own three points, bells and ruff. It talks (its mouth opens), laughs,
turns to look and nods, and sleeps on the floor beside him when he naps.

**The rest.** Juggling balls in violet, sky blue and apple green, a banana peel, dizzy stars,
puffs of dust, confetti, musical notes and sparkles.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x8.webp` | Standing about with a ball on his hand. Blinks; shakes his head to ring his bells; tosses the ball high, watches it all the way and catches it, and again a little one; winks; and makes a small bow. |
| `walk_10x1.webp` | Wandering: a prancing skip, knees up high, a bounce on every step, arms swinging wide. |
| `sit_10x8.webp` | Sitting cross-legged with his marotte: it chatters at him, says something funny (he laughs, holding his belly), turns to us and nods, and he answers it. |
| `sleep_10x4.webp` | Asleep sitting up, his head on one side and the middle point of his hood over his eyes, his marotte asleep on the floor beside him; now and then a bell tinkles. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: a hop on every beat, one arm flung up and then the other, a kick, bells ringing. Listed as **Jingle Jig**. |
| `dance_banana_slip_10x12.webp` | **Banana Slip**, ten seconds: he waves to us and a banana peel drops in front of him; he struts off, nose in the air, and steps on it. Up go his feet, down he sits, and he sees stars. His marotte pops up and laughs at him; he glares at it, then laughs too, springs up and dances a jig with it back to where he began. Ta-da, confetti, and a bow. |
| `dance_cartwheels_10x8.webp` | **Cartwheels**, eight beats: arms up, a spring, a cartwheel through the air to one side with a trail of stars, a landing, another back again, and a bow with his arms out, ta-da. |
| `dance_juggling_act_10x8.webp` | **Juggling Act**, eight beats: three balls in a cascade; then one thrown high comes down and sits on top of his head, and he looks up at it cross-eyed with his arms spread, ta-da; a nod bounces it off, and he catches it. |
| `drag_8x1.webp` | Being carried: legs kicking, arms waving, bells ringing, a nervous grin. |
| `fall_6x1.webp` | Dropping through the air: arms up, eyes wide, the points of his hood streaming up. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM
Cartwheels and Juggling Act last four seconds.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer, but the points of his hood are never quite
still, so nearly every frame is a frame of its own. With every clip loaded at once Jester takes
about 141 MB; standing about, with only his idle clip, about 32 MB. He is drawn at 0.86 saved
pixels to a unit (`DENSITY`), about one and a half times the size he is shown at 100%. His own
dances are saved smaller still (the last number of their lines in `CLIPS`: 65%, 62% and 58%),
and `character.json` gives each a `scale` that draws it back up to full size. On disk the pack
is about 4.4 MB.

## Changing things

Each clip is a function in the second half of `make_frames.py` (`idle`, `walk`, `sitting`,
`asleep`, `dance`, `juggling`, `cartwheels`, `banana_slip`, `carried`, `falling`). It is given
the time in seconds and returns a pose: only what differs from `BASE`, which lists every
setting. The ones used most:

- `eyes` (`"open"`, `"wide"`, `"half"`, `"closed"`, `"happy"`, `"squint"`, `"spiral"`, or a
  pair, one for each eye, for a wink), `look` (where the eyes look, -1 to 1 each way, or a pair
  for cross-eyes), `lid`, `brows`, `frown`, `mouth`
- `front_hand`, `back_hand`: where his hands are, in units (`None` lets an arm hang), with
  `front_grip`, `back_grip` and which way the elbows bend
- `ball`, `ball_b`: a juggling ball on his near or far hand; `marotte`: his marotte in his far
  hand, and what it does (`talk`, `eyes`, `tilt`, `angle`)
- `x`, `y`, `lean`, `pivot`, `squash`, `crouch`, `tilt`, `nod`: the whole of him, and his head
- `feet`, `toes`, `seated` (cross-legged), `legs_out` (sat with his legs out in front)
- `cap_n`, `cap_m`, `cap_f`: a push for the points of the hood (the springs add the rest);
  `flop`: the middle point over his eyes
- `props`: things drawn with him, in his own units (the balls in the air); `front`, `back`:
  anything else to draw in front of him or behind him, in the scene (the peel, the stars, the
  confetti)

Distances are in units: x = 0 runs up the middle of him and y = 0 is the floor, and negative
y is up. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor. The
clip must end as it began, because it loops (in Juggling Act every ball is back in the hand it
started in). To add a dance, write another function and add a line to `CLIPS` whose key starts
with `dance_`. The colours are the constants at the top.
