# How Scarecrow was made

Scarecrow is a friendly scarecrow, an original character made for this project. His look is
his own: a burlap sack for a head, stitched up one side and tied at the neck with twine, two
odd button eyes, rose patches for cheeks, a patch of a nose and a stitched smile; a floppy straw
hat with a sunflower in its band; a patched flannel shirt and jeans held up with a rope; and
straw poking out wherever it can. A little crow, his best friend, rides about on his hat. There
is no picture behind him: every frame of every clip is drawn by `make_frames.py`, with the
drawing tools in `tools/chibi_art.py`. The app never reads this folder (its name starts with
`_`), and it is not part of the builds; it is here so the animations can be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Scarecrow, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two and a half minutes and overwrites the sheets and `character.json` in the
folder above. Then right-click the mate and choose **Character > Reload characters** (or run
the character preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives
the same files.

```bash
python3 make_frames.py dance_hoedown walk    # rebuilds only the clips named
python3 make_frames.py --sheet               # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase            # draws docs/scarecrow.png, his picture in the README
python3 make_frames.py --preview poses.png   # a few poses side by side, for trying out a change
```

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part is a smooth shape painted in its colour with a deep umber outline, then
shaded inside its own edge: a soft shadow on the side away from the light, which comes from the
upper right, and a thin band of light along the lit edge. Standing, he is 299 units tall from
his soles to the top of his hat (his crow adds 40) and 232 wide across the brim.

**The head.** A burlap sack: a woven texture with a few thicker threads in it, a seam stitched
up the back, the shadow of the brim across the top, and the open end gathered under his chin
with twine tied in a bow, flaring out over his shoulders with straw poking out from under it.

**The face.** The eyes are buttons, and they do not match: a big navy one with four holes and a
smaller brown one with two, each sewn on with cream thread and shining. They close, smile
(`^ ^`), squeeze shut (`> <`), go wide, sparkle with stars, droop under a burlap lid (`half`),
and turn into spirals when he is dizzy. His cheeks are rose patches, his nose a pumpkin-coloured
patch, and his mouth is stitched: a smile, a grin, an `o`, a wobbly line, each with little
stitches across it.

**The hat.** A floppy straw hat: a wide brim with woven rows and frayed straw round its edge,
whose ends droop and flap on a spring; a dented crown with a denim patch; a green band; and a
sunflower tucked into the band. It tips forward over his eyes when he sleeps, forward in a bow,
and pops up off his head when he cheers.

**The rest.** A patched orange flannel shirt (a mustard patch, a denim one and a chest pocket),
jeans held up with a knotted rope whose frayed ends swing, old boots, and burlap mittens. Straw
pokes out of his collar, his cuffs and the bottoms of his trousers, and sways on a spring. Then
there is his crow (round, blue-black, with an orange beak), the hay bale he sits on, the
pumpkin of Harvest Moon with its friendly face, the harvest moon, maple leaves, loose straw,
dust, hearts and sparkles.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x8.webp` | Standing about, swaying in the breeze. His crow hops down the hat to the front of the brim, peers at him and caws, and hops back; a straw slips out of his sleeve, and he catches it and tucks it back into his collar. |
| `walk_10x1.webp` | Wandering: a loose, floppy walk, arms swinging wide, the hat flapping. |
| `sit_10x8.webp` | Sitting on his hay bale, kicking his feet. His crow flies down onto his hand; it chirps, he laughs, a heart pops up; and it flies back to his hat. |
| `sleep_10x4.webp` | Asleep on his hay bale, his hat tipped over his eyes and his crow asleep on top of it. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: a floppy hop on every beat, one arm flung up and then the other, his crow hopping along. Listed as **Hay Shake**. |
| `dance_hoedown_10x8.webp` | **Hoedown**, eight beats: hands on hips and heel kicks, a slap on each knee, a clap, a heel click in the air, a quick turn about, and a fist in the air as his hat pops up: yee-haw! |
| `dance_straw_storm_10x8.webp` | **Straw Storm**, eight beats: windmill arms, faster and faster, straw flying from his cuffs; a burst, and he slumps, half his stuffing gone, his button eyes spinning; then he gathers it all up, stuffs it back into his collar, and is himself again: ta-da! |
| `dance_harvest_moon_10x12.webp` | **Harvest Moon**, ten seconds: the big orange moon rises and leaves start to swirl. He holds out his hands, a pumpkin pops into them and lights up with a friendly face; he waltzes with it, twirls, throws it up and catches it while his crow flies loops round him; then it bursts into leaves, he bows to the moon, and the moon goes down. |
| `drag_8x1.webp` | Being carried: floppy as a rag, arms and legs dangling and swinging, straw falling out of his boots, his crow flapping and cawing. |
| `fall_6x1.webp` | Dropping through the air: arms up, his hat lifting off his head, his crow flapping to keep up. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM the
eight-beat dances last four seconds.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer. With every clip loaded at once Scarecrow
takes about 138 MB; standing about, with only his idle clip, about 27 MB. His three own dances
are saved at 58% to 62% of the size (the last number of each line in `CLIPS`), and
`character.json` gives each a `scale` that draws it back up to full size. On disk the pack is
about 6 MB: burlap and straw are busy textures, which pack less tightly than smooth colour.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `hoedown`, `straw_storm`, `harvest_moon`, `carried`, `falling`). It is given the time
in seconds and returns a pose: only what differs from `BASE`, which lists every setting with a
comment. The ones used most:

- `eyes` (`"open"`, `"wide"`, `"sparkle"`, `"half"`, `"happy"`, `"squint"`, `"closed"`,
  `"spiral"`, or a pair, near eye first), `look` (moves the buttons a little, -1 to 1 each way),
  `mouth` (`"smile"`, `"grin"`, `"open"`, `"o"`, `"flat"`, `"wavy"`, `"frown"`, `"smirk"`)
- `front_hand`, `back_hand`: where the hands go (None: hanging), with `front_grip`/`back_grip`
  (`"round"`, `"fist"`, `"open"`, `"hold"`), `front_elbow`/`back_elbow` (which way the elbow
  bends) and `back_front` (his far arm in front of him)
- `x`, `y`, `lean`, `squash`, `crouch`, `flip`, `tilt`, `nod`, `feet`, `seated`
- `hat_off`, `hat_lift`, `hat_tip`: the hat tipped over his eyes, lifted off, or tipped in a bow
- `crow` (where his crow stands on the hat: 0 on the crown, 1 out on the brim, or None when it
  is somewhere else), `crow_kind` (`"sit"`, `"hop"`, `"caw"`, `"peck"`, `"sleep"`, `"fly"`),
  `crow_face`, `crow_hop`, `crow_flap`
- `brim`, `straw`, `rope`, `twine`: the springy parts (`prepare` adds the follow-through)
- `held`, `front`, `back`: anything else to draw, as functions of the canvas (the pumpkin, the
  moon, the leaves, the straw, the hay bale)

Distances are in units: x = 0 runs up his middle and y = 0 is the floor, and negative y is up.
His arms are short, as a chibi's are: a hand reaches about 44 units from its shoulder, so it
cannot get to his hat. `CLIPS` gives each clip its menu name, length, frames a second and pixel
factor. The clip must end as it began, because it loops. To add a dance, write another function
and add a line to `CLIPS` whose key starts with `dance_`. The colours are the constants at the
top.
