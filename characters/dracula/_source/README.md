# How Dracula was made

Dracula is a little vampire count: an original chibi design of Bram Stoker's Count Dracula, who
is in the public domain, made for this project. There is no picture behind him: every frame of
every clip is drawn by `make_frames.py`, with the drawing tools in `tools/chibi_art.py`. The
app never reads this folder (its name starts with `_`), and it is not part of the builds; it is
here so the animations can be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Dracula, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_bat_swarm walk   # rebuilds only the clips named
python3 make_frames.py --sheet                # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase             # draws docs/dracula.png, his picture in the README
```

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part (the cape, a sleeve, an eye) is a smooth shape painted in its colour
with a dark outline, then shaded inside its own edge: a hard-edged shadow on the side away from
the light, which comes from the upper right, where he faces, and a thin band of light along the
lit edge. Standing, he is 280 units tall.

**The head.** Black hair slicked back to a widow's peak, with one curl falling over his
forehead, a pale face, pointed ears, red eyes, and two small fangs that show when he smiles.

**The cape.** Black outside and crimson inside, with a tall stiff collar that stands up behind
his head. It hangs from his shoulders in folds, and each hand can hold its side out
(`hold`), from a little to spread wide like a bat's wings, when the lining shows. It swings on a
spring, so it lags behind when he moves, and ripples a little all the time. Asleep, it is
wrapped round him.

**Under it.** A black tailcoat with white ruffled cuffs over a red waistcoat, a lace jabot in
three ruffles, and a ruby brooch set in gold at his throat.

**The face.** Eyes that blink, widen, half close, squint and smile (`^ ^`), lids that hang a
little heavy, brows that can frown, and a mouth that smirks, smiles, grins, opens, says "o" or
frowns, with or without the fangs.

**His bat.** A little round bat with big ears and yellow eyes. It hangs upside down from the
point of his collar, asleep with its wings wrapped round it or awake and looking about, and
flies with its wings flapping. In Night Flight Dracula becomes a bigger bat himself, with his
red eyes. Puffs of smoke cover every change.

**The rest.** A goblet, a crescent moon with a soft glow, and sparkles.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x12.webp` | Standing about, his cape stirring. Blinks; his bat wakes, flies once round his head and hangs up again, and he watches it; a smile that shows his fangs, with a glint; a sweep of the cape. |
| `walk_10x1.webp` | Wandering: a gliding walk, holding his cape out a little, the cape sweeping behind him. |
| `sit_10x9.webp` | Sitting with his legs out, sipping from a goblet; a contented sigh. |
| `sleep_10x4.webp` | Asleep where he sits, wrapped in his cape, his bat asleep upside down from his collar. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: the cape flung wide on the beat and drawn in again, a hop between the beats. Listed as **Cape Swish**. |
| `dance_bat_swarm_10x8.webp` | **Bat Swarm**, eight beats: he lifts his cape, vanishes in a puff of smoke, and a swarm of bats circles where he stood; they gather, another puff, and he is back, cape wide. |
| `dance_night_flight_10x15.webp` | **Night Flight**, ten seconds: he spreads his cape and turns into a bat in a puff of smoke, flies loops under a crescent moon with his little bat close behind, swoops back down, and lands as himself with a bow. |
| `drag_8x1.webp` | Being carried: arms folded, not amused, legs swinging, cape hanging. |
| `fall_6x1.webp` | Dropping through the air, his cape spread wide like wings. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM Bat
Swarm lasts four seconds.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer, but his cape is never quite still, so
nearly every frame of his idle and sitting clips is a frame of its own. With every clip loaded
at once Dracula takes about 140 MB; standing about, with only his idle clip, about 37 MB. Night
Flight is long, so it is saved at 60% of the size (the last number of its line in `CLIPS`),
and `character.json` gives it a `scale` that draws it back up to full size. On disk the pack is
about 2 MB.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `bat_swarm`, `night_flight`, `carried`, `falling`). It is given the time in seconds
and returns a pose: only what differs from `BASE`, which lists every setting. The ones used
most:

- `eyes` (`"open"`, `"wide"`, `"half"`, `"closed"`, `"happy"`, `"squint"`), `look` (where the
  eyes look, -1 to 1 each way), `lid`, `brows`, `frown`, `mouth`, `fangs`
- `front_hand`, `back_hand`: where his hands are, in units (`None` lets an arm hang)
- `hold`: how far each hand holds the cape out, 0 to 1; `wrapped`: the cape round him, 0 to 1
- `gone`: 1 while he is not there (turned into bats or a bat)
- `bat_hangs`: his bat hanging from his collar, `"asleep"` or `"awake"`, or `None` while it
  flies (the clip then draws it)
- `x`, `y`, `lean`, `squash`, `crouch`, `tilt`, `nod`: the whole of him, and his head
- `feet`, `seated`, `goblet`, `sip`
- `front`, `back`: anything else to draw in front of him or behind him, as functions of the
  canvas (the flying bat, the smoke, the moon)

Distances are in units: x = 0 runs up the middle of him and y = 0 is the floor, and negative
y is up. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor. The
clip must end as it began, because it loops. To add a dance, write another function and add a
line to `CLIPS` whose key starts with `dance_`. The colours are the constants at the top.
