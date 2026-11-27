# How Pebble was made

Pebble is a round little penguin, an original character made for this project. Its look is
its own: a plump body that is head and all in one, big glossy eyes in a heart-shaped white
face, a tuft of three feathers on top, a knitted coral scarf, and the smooth stone it carries
about (penguins give each other pebbles as presents, hence the name). There is no picture
behind it: every frame of every clip is drawn by `make_frames.py`, with the drawing tools in
`tools/chibi_art.py`. The app never reads this folder (its name starts with `_`), and it is
not part of the builds; it is here so the animations can be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Pebble, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_fish_snack walk   # rebuilds only the clips named
python3 make_frames.py --sheet                 # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase              # draws docs/pebble.png, its picture in the README
```

## How it is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part is a smooth shape painted in its colour with a navy outline, then
shaded inside its own edge: a soft shadow on the side away from the light, which comes from the
upper right, and a thin band of light along the lit edge. Standing, Pebble is 249 units tall
with its tuft and 220 wide with its flippers.

**The body.** One egg, widest low down, in a soft periwinkle blue, with a shine on the top of
the head. The white front is shaped like a rounded heart round the eyes and runs down into
the belly.

**The face.** The face is drawn on the body as if on a ball, so turning it (`turn`) slides the
eyes and the beak round and narrows the far eye. The eyes are big and dark with a blue glow
at the bottom and two shines; they blink, widen, sparkle with stars, half close, smile
(`^ ^`), squeeze shut (`> <`) and close in sleep. The beak is a small orange one that opens to
show a pink mouth.

**Flippers and feet.** The flippers are paddles that swing out from the body, from hanging
down to straight up; the far one is behind the body. The feet are orange and webbed, with
three toes, and turn about the heel.

**The scarf.** A knitted band round the middle that dips at the front, as a ring round a
ball does seen from a little above, tied in a knot on the near side, with two tails ending in a
cream stripe and a fringe. The tails swing on a spring, and so does the tuft, which also
stretches and squashes when Pebble hops.

**The rest.** The pebble (a lavender-grey stone with a shine), a silver-blue fish, hearts,
snowflakes, puffs of snow, a sleepy bubble, the "!" over its head, and the little snow
penguin of Snow Day, which is Pebble's own body shape made of snow.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x8.webp` | Standing about. Blinks, looks round to one side, bounces twice for joy with its flippers out, and tilts its head, curious. |
| `walk_10x1.webp` | Wandering: a waddle, rocking from foot to foot, flippers out for balance. |
| `sit_10x5.webp` | Sitting with its feet out in front, holding its pebble: it looks at it, holds it up to admire it (it sparkles), polishes it, and kicks its feet. |
| `sleep_10x4.webp` | Asleep sitting up, hugging its pebble, a sleepy bubble swelling and shrinking at its beak. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: a hop on every beat with its flippers flapping up and a happy face. Listed as **Flipper Flap**. |
| `dance_belly_slide_10x8.webp` | **Belly Slide**, eight beats: a crouch and a wiggle, a hop and a flop onto its belly, a long slide with snow spraying, a spin round, a slide back, and up again, ta-da! |
| `dance_fish_snack_10x8.webp` | **Fish Snack**, eight beats: a fish comes flying in; Pebble spots it ("!"), opens wide, hops and catches it, gulps it down, and is very happy about it: hearts, a wiggle and a pat on the belly. |
| `dance_snow_day_10x12.webp` | **Snow Day**, ten seconds: snow starts to fall; Pebble watches in wonder, hops to catch flakes in its beak, goes cross-eyed at one that lands on its beak and sneezes it off, pats together a little snow penguin like itself, gives it a cuddle, and waves goodbye as it vanishes in a puff of glittering snow. |
| `drag_8x1.webp` | Being carried: eyes squeezed shut, beak open ("eek!"), flippers flapping, feet paddling. |
| `fall_6x1.webp` | Dropping through the air: flippers up and fluttering, eyes wide, beak open. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM the
eight-beat dances last four seconds.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer. With every clip loaded at once Pebble
takes about 137 MB; standing about, with only its idle clip, about 23 MB. Its three own dances
are saved at 65% to 75% of the size (the last number of each line in `CLIPS`), and
`character.json` gives each a `scale` that draws it back up to full size. On disk the pack is
about 3 MB.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `belly_slide`, `fish_snack`, `snow_day`, `carried`, `falling`). It is given the time
in seconds and returns a pose: only what differs from `BASE`, which lists every setting with a
comment. The ones used most:

- `eyes` (`"open"`, `"wide"`, `"sparkle"`, `"half"`, `"happy"`, `"squint"`, `"closed"`, or a
  pair, near eye first), `look` (moves the eyes a little, -1 to 1 each way, or a pair),
  `turn` (where the face looks: -1 left, 0 at us, 1 right), `beak` (open, 0 to 1)
- `near`, `far`: the flippers, in degrees out from hanging down (180 is straight up; a
  negative `near` crosses in front of the belly)
- `x`, `y`, `lean`, `squash`, `pivot`, `sx`: the whole of it (`sx` -1 turns it round)
- `near_foot`, `far_foot`, `near_toe`, `far_toe`, `seated`, `held`, `bubble`, `scarf_on`
- `front`, `back`: anything else to draw in front of it or behind it, as functions of the
  canvas (the fish, the hearts, the snow)

Distances are in units: x = 0 runs up its middle and y = 0 is the floor, and negative y is
up. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor. The clip
must end as it began, because it loops. To add a dance, write another function and add a line
to `CLIPS` whose key starts with `dance_`. The colours are the constants at the top.
