# How Gorilla was made

Gorilla is a big, gentle gorilla, an original character made for this project. Its look is its
own: a chibi silverback with charcoal-black fur and a silver saddle on its back, a lighter grey
face, chest, palms and soles, a broad flat nose, a heavy brow over kind brown eyes, a wide mouth
that grins, munches and roars, little round ears, a tuft of fur on top of its head, and big
strong arms, longer than its legs, so that it stands and walks on its knuckles. It is very fond
of bananas. There is no picture behind it: every frame of every clip is drawn by
`make_frames.py`, with the drawing tools in `tools/chibi_art.py`. The app never reads this
folder (its name starts with `_`), and it is not part of the builds; it is here so the
animations can be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Gorilla, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two minutes on a computer with four cores (the frames are drawn on every
processor there is) and overwrites the sheets and `character.json` in the folder above. Then
right-click the mate and choose **Character > Reload characters** (or run the character preview,
`res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_vine_swing walk   # rebuilds only the clips named
python3 make_frames.py --sheet                 # also saves sheet.png: every frame, on dark and light
python3 make_frames.py --showcase              # draws docs/gorilla.png, its picture in the README
python3 make_frames.py --preview poses.png     # a few poses side by side, for trying out a change
```

`--sheet` puts each clip on a dark desktop or a light one by turns, as `--preview` does every
pose, because Gorilla has to read well on both. `--showcase` has the app draw the picture
itself, with `tools/showcase.gd`, so it needs Godot on the path (as `godot` or `godot4`), and on
a computer without a screen, `xvfb-run`.

## How it is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part is a smooth shape painted in its colour with a deep blue-black outline,
then shaded inside its own edge: a soft shadow on the side away from the light, which comes from
the upper right, and a thin band of light along the lit edge. Standing on its knuckles, it is
258 units tall with its tuft and 237 wide; up on its feet, 311 tall.

**Dark fur on a dark desktop.** Black fur would vanish against a dark desktop, so every furry
part has a band of cool, bluish light along its lit edge and a fainter one along the edge on the
other side: between them they draw its outline in light. Its near arm and its head cast a soft
shadow on what is behind them, so that dark on dark still reads as one thing in front of
another. The silver back, the grey face and the bananas do the rest.

**Its body.** The body is posed in three dimensions, roughly: it bends forward at the hips
(`pitch`) and is seen from part of the way round to its right (`yaw`), and its shoulders, hips
and head are worked out from that. On its knuckles it is bent forward 50 degrees and seen almost
from the side, its head held out in front of its shoulders; sitting or standing up it is seen
more from the front. The body itself is one big barrel, broad at the shoulders, with a round
belly, turned and foreshortened to match. Along its back runs the silver saddle, with a ragged
edge of silver clumps where it meets the black; the more it bends over, the more of its back we
see, and a little silver shows on its near thigh too. Its bare chest is two broad pads of
lighter grey. Clumps of fur catch the light on its shoulders, belly, arms and head.

**The face.** A big round head with a tuft of three locks on top, swinging on a spring, and
little round ears. The light grey face is two rounded lobes round the eyes running down into a
wide muzzle, and turning it (`turn`) slides the features round the head. The eyes are dark,
glossy and brown, with a warm glow low in them and two shines; they blink, widen, half close,
smile (`^ ^`), squeeze shut (`> <`) and close in sleep. Over them sits a heavy brow, which rises
in surprise, lifts in the middle when it is worried, and comes down in a frown of effort as it
drums. The nose is broad and flat with big nostrils. The mouth is wide: it smiles, grins,
laughs, bites, munches with its cheeks puffed out, roars (with little canines), snores, says
"o", and gives a sheepish, toothy grin. There is a soft blush on its cheeks.

**Arms, hands, legs and feet.** Its arms are big: a round shoulder, a thick upper arm, a thicker
forearm with long hair at the elbow, and a big hand that reaches 117 units from its shoulder,
twice as far as a leg is long. A clip says where each hand goes, and the arm bends at the elbow
to reach it. The hands curl up with their knuckles on the floor, make fists, hold things, open
with their light palms to us, or show their backs, as for drumming. Its legs are short and
stubby, with big flat feet, light grey underneath; sitting with its legs out, the light soles
face us, toes, big toe and all.

**The rest.** Bananas: whole, peeled one strip at a time (each strip folds down round its fist),
bitten (with tooth marks), and an empty peel. A leafy jungle vine that fades away towards the
top, as if it hung from a tree out of sight. "Boom" rings for chest drums, falling leaves,
sparkles, puffs of dust, a "!" and a bead of sweat.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x7.webp` | Standing on its knuckles, blinking. It looks about, over its shoulder and away; rocks back and scratches the top of its head; sits back and gives its chest two gentle pats with a proud little smile; and glances at us. |
| `walk_10x1.webp` | Wandering: a rolling knuckle-walk, the near hand and the far foot stepping together, then the far hand and the near foot, its body rolling from side to side. |
| `sit_10x7.webp` | Sitting with its legs out and a banana: it peels it a strip at a time, takes a bite and munches, takes another, holds it out to us ("want some?"), pops the rest in, throws the peel over its shoulder, and fetches another banana from behind its back. |
| `sleep_10x4.webp` | Asleep sitting up, slumped with its arms folded and its mouth open, its head slowly nodding down and bobbing up again. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: a bouncing groove, knees bobbing, its fists pumping up on the beat in turn, a big grin. Listed as **Gorilla Groove**. |
| `dance_chest_drum_10x4.webp` | **Chest Drum**, four beats: it rises up tall and drums its chest, a hand at a time, booms going out on both sides; then it throws its arms wide in a proud, open-mouthed roar (there is no sound), grins, and drops back onto its knuckles. |
| `dance_banana_juggle_10x8.webp` | **Banana Juggle**, eight beats: a banana drops from the sky into its hand, and it juggles three in a cascade over its head; the last one goes up high, and it hops, catches it in its mouth, munches it happily, and looks up for the next one, which is already falling. |
| `dance_vine_swing_10x8.webp` | **Vine Swing**, eight beats: a leafy vine drops in from above ("!"); it grins, jumps up and grabs it, swings out and back across, shaking leaves off it, lets go and lands with a thump and a puff of dust, grins at us, and the vine goes back up. |
| `drag_8x1.webp` | Being carried: hanging calmly, its long arms dangling and swaying, with a sheepish grin and a bead of sweat. |
| `fall_6x1.webp` | Dropping through the air: arms and legs spread wide, eyes wide, its tuft blown up. |

Clip dances get no motion from the app, so the hops and jumps are drawn in. At the usual
120 BPM Chest Drum lasts two seconds, and Banana Juggle and Vine Swing four.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer. With every clip loaded at once Gorilla
takes about 129 MB; standing about, with only its idle clip, about 19 MB. It is drawn at 0.95
saved pixels to a unit (`DENSITY`), about 1.4 times the size it is shown at 100%. Its three own
dances are saved at 70% of that (the last number of their lines in `CLIPS`), and
`character.json` gives each a `scale` that draws it back up to full size. On disk the pack is
about 3.6 MB.

## Changing things

Each clip is a function in the second half of `make_frames.py` (`idle`, `walk`, `sitting`,
`asleep`, `dance`, `chest_drum`, `banana_juggle`, `vine_swing`, `carried`, `falling`). It is
given the time in seconds and returns a pose: only what differs from `BASE`, which lists every
setting with a comment. The ones used most:

- `hip`, `pitch`, `yaw`, `roll`, `squash`: where its body is, and how it is bent, turned,
  leaned and squashed; `KNUCKLES`, `STAND`, `TALL` and `SIT` are ready-made, and `blend()` goes
  smoothly from one pose to another
- `near_hand`, `far_hand`: where its hands go (`None` lets an arm hang), with
  `near_grip`/`far_grip` (`"knuckle"`, `"fist"`, `"hold"`, `"open"`, `"back"`, `"relaxed"`),
  `near_angle`/`far_angle` (which way the fingers point) and `near_elbow`/`far_elbow` (which way
  the elbow bends); `far_front` puts its far arm in front of its body, `near_over` its near arm
  in front of its head, and `far_hand_over` its far hand over what its near hand holds
- `near_foot`, `far_foot`, `near_toe`, `far_toe`, and `legs_out` (sitting with its legs out,
  soles to us)
- `turn` (where its face looks: -1 left, 0 at us, 1 right), `tilt`, `nod`, `head`; `eyes`
  (`"open"`, `"wide"`, `"half"`, `"happy"`, `"squint"`, `"closed"`, or a pair, near eye first),
  `look`, `brows`, `worry`, `mouth` (`"smile"`, `"proud"`, `"grin"`, `"big"`, `"open"`,
  `"bite"`, `"munch"`, `"roar"`, `"o"`, `"snore"`, `"sheepish"`, `"flat"`), `cheeks` (puffed
  out, chewing), `blush`, `sweat`
- `near_item`, `far_item`: something held in a hand (a banana, with `banana_in_hand()`);
  `props`: things drawn with it, in its own units (the juggled bananas); `front`, `back`:
  anything else to draw in front of it or behind it, in the scene (the vine, leaves, booms,
  dust)
- `x`, `y`, `rot`, `rot_about`: the whole of it moved, or turned about a point (swinging on
  the vine)

Distances are in units: x = 0 runs up the middle of it and y = 0 is the floor, and negative y
is up. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor. The clip
must end as it began, because it loops (as Banana Juggle ends, the next banana is already
falling, just as one is when it starts). To add a dance, write another function and add a line
to `CLIPS` whose key starts with `dance_`. The colours are the constants at the top, and
`HEIGHT` sets how tall it stands on screen.
