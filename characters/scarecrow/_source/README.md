# How Scarecrow was made

Scarecrow is a friendly chibi scarecrow. His look follows an AI-generated reference picture supplied by the
project's author: a big round burlap sack for a head, with seams sewn down its sides, two brown
buttons for eyes with crossed thread, an orange patch of a nose and a long stitched smile; a
huge battered straw hat with a frayed brim, a blue patch, a green band and a sunflower, and a
small black crow perched on the brim; a ragged straw collar tied with rope; an orange plaid
flannel shirt with blue patches; a rope belt; blue jeans with a patch on one knee; and chunky
brown boots. He stands with a hand on his hip.

The picture itself is not used. Every frame of every clip is drawn from shapes by
`make_frames.py`, with the drawing tools in `tools/chibi_art.py`: no pixel of the picture is in
the frames, and the picture is not in the repository. The app never reads this folder (its name
starts with `_`), and it is not part of the builds; it is here so the animations can be changed
and rebuilt.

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

It takes a few minutes and overwrites the sheets and `character.json` in the folder above. Then
right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_hoedown walk    # rebuilds only the clips named
python3 make_frames.py --sheet               # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase            # draws docs/scarecrow.png, his picture in the README
python3 make_frames.py --preview poses.png   # a few poses side by side, for trying out a change
python3 make_frames.py --preview walk.png walk           # eight moments of a clip, springs and all
python3 make_frames.py --preview sit.png sit 2.0 3.2     # the moments named, in seconds
```

`--preview` takes `--big` (twice the size) and `--small` (the size he is on a desktop, once on
a light background and once on a dark one: the check that the detail still reads).

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part is a smooth shape painted in its colour with a bold dark-brown outline,
then shaded inside its own edge: a hard-edged shadow on the side away from the light, which
comes from the upper right, and a thin band of light along the lit edge. Standing, he is about
307 units tall from his soles to the top of his hat and 238 wide across the brim; more than half
of his height is head and hat.

The textures are fixed to the parts they are on. `hatch()` draws the threads of the burlap, the
check of the flannel, the twill of the patches and the twist of the rope as lines that start
from a point of the part and are placed as the part is, so the weave turns with his head and
the check stays put on a swinging sleeve.

**The head.** A burlap sack, round, a little squarer at the cheeks and gathered in at the neck:
a woven texture with a few thicker threads in it, a seam down each side sewn with thick pale
thread (each stitch has an outline of its own), the shadow of the brim across his brow, and a
faint warm blush on the cheeks. He holds it a little on one side.

**The face.** The eyes are two brown buttons, each with a raised rim, a cross of thread through
its four holes, a dark socket where it presses into the sack, and a bright glint. They close,
smile (`^ ^`), squeeze shut (`> <`), go wide, sparkle with stars, droop under a burlap lid
(`half`), and turn into spirals when he is dizzy. His nose is an orange patch stitched down
along two sides. His mouth is a long line sewn across the sack with stitches over it, and a
little open mouth hangs under the middle of it: a smile, a grin, wide open, an `o`, a wobbly
line, a frown, or anything between (`("smile", 0.4)`).

**The hat.** A battered straw hat, worn at a tilt. The brim is an ellipse seen a little from
above whose left end flops and whose edge is torn all round into pointed tufts, with a darker
layer (its underside) showing below, loose stalks hanging from it, and rows and strands of
straw across it. The crown is tall, dented on top and leaning, with scratches of weave, a blue
patch sewn on with dark stitches, a green band, and a sunflower with two leaves tucked into
the band. The whole hat follows his movements on a spring; it comes down over his eyes when he
sleeps, tips forward in a bow, and pops up off his head when he cheers.

**His crow.** Round and blue-black with an orange beak, it lives on the right of the brim, its
beak a little open. It sits, hops, caws, peers down, sleeps and flies.

**The rest.** A ragged burlap collar with straw poking out from under it, tied with a rope in
a bow (the top of each sleeve goes under the collar: the collar is drawn again over the
shoulder). An orange plaid flannel shirt with two cream buttons and blue patches on the chest,
the belly, the side and one elbow; straw fans out of the cuffs round burlap mittens with
thumbs. A twisted rope round his middle, knotted at one hip with its frayed ends hanging. Short
wide jeans with a fly, pockets, a side seam and a patch on one knee; a ruff of straw at each
ankle; and chunky boots with a welt, a shine on the toe, rope wound round the ankle and laced
across. Then there are the hay bale he sits on, the pumpkin of Harvest Moon with its friendly
face, the harvest moon, maple leaves, loose straw, dust, hearts and sparkles.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x8.webp` | Standing about with a hand on his hip, swaying in the breeze. His crow flutters up from the brim to the top of his hat, peers down at him and caws (he looks up and laughs), and flutters home; a straw slips out of his sleeve, and he catches it and tucks it back into his collar. |
| `walk_10x1.webp` | Wandering: a loose, floppy walk, arms swinging wide, the brim flapping, his crow riding it. |
| `sit_10x8.webp` | Sitting on his hay bale, knees apart, kicking his feet. His crow flies down onto his hand; it chirps, he laughs, a heart pops up; and it flies back to his hat. |
| `sleep_10x4.webp` | Asleep on his hay bale, his hat pulled down over his eyes and his crow asleep on its brim. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: a floppy hop on every beat, one arm flung up and shaken and then the other, hay flying from the cuff, his crow hopping along. Listed as **Hay Shake**. |
| `dance_hoedown_10x8.webp` | **Hoedown**, eight beats: hands on hips and a heel kick to each side, a slap on each knee, a clap, a heel click in the air, a quick turn about, and a fist in the air as his hat pops up: yee-haw! |
| `dance_straw_storm_10x8.webp` | **Straw Storm**, eight beats: windmill arms, faster and faster, straw flying from his cuffs; a burst, and he slumps, half his stuffing gone, his button eyes spinning; then he gathers it all up, stuffs it back into his collar, and is himself again: ta-da! |
| `dance_harvest_moon_10x12.webp` | **Harvest Moon**, ten seconds: the big orange moon rises and leaves start to swirl. He holds out his hands, a pumpkin pops into them and lights up with a friendly face; he waltzes with it, twirls, throws it up and catches it while his crow flies loops round him; then it bursts into leaves, he bows to the moon, and the moon goes down. |
| `drag_8x1.webp` | Being carried: floppy as a rag, arms and legs dangling and swinging, straw falling out of his boots, his crow flapping and cawing. |
| `fall_6x1.webp` | Dropping through the air: arms up, legs apart, his hat lifting off his head, his crow flapping to keep up. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite: standing at the water with both mittens round the rod in front of his belly. He breathes slowly, watches the float with a little smile and blinks; his crow peers down at the water from the brim. |
| `fish_reel_10x2.webp` | Fishing, reeling in a catch: braced, his hips forward and leaning back, his head thrown back, his button eyes squeezed shut and his mouth set, heaving on the rod in short tugs. His crow hops and flaps on the brim, and caws at the first heave. |

The app draws the fishing rod, the line, the float, the pond and the catch itself, the same way
for every buddy; the rod starts from the `grip` that each fishing clip gives in
`character.json` (in the frames' own pixels, like the `anchor`). So in both clips his two
mittens are on the grip in every frame, and the rest of him moves round them. The rod is drawn over him, 35 degrees above
level while he waits and 60 degrees while he reels in. His head is so big that the steeper rod
would pass over his face from a grip at his chest, so while he reels in he holds it low, braced
at his rope belt, and leans back from it.

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM the
eight-beat dances last four seconds. He is flat, like a card, so a turn about is drawn as a
card turns: he narrows to nothing and comes back facing the other way (`spin`).

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer (the ta-da at the end of Straw Storm is
held like this: see `hold` in `prepare()`). His three own dances are saved at 58% to 62% of the
size and the two fishing clips at 75% (the last number of each line in `CLIPS`), and
`character.json` gives each a `scale` that draws it back up to full size. Burlap, plaid and straw are busy textures, which pack less
tightly on disk than smooth colour.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `hoedown`, `straw_storm`, `harvest_moon`, `carried`, `falling`, `fish_hold`,
`fish_reel`). It is given the time
in seconds and returns a pose: only what differs from `BASE`, which lists every setting with a
comment. The ones used most:

- `eyes` (`"open"`, `"wide"`, `"sparkle"`, `"half"`, `"happy"`, `"squint"`, `"closed"`,
  `"spiral"`, or a pair, near eye first), `look` (moves the buttons a little, -1 to 1 each way),
  `mouth` (`"smile"`, `"grin"`, `"open"`, `"o"`, `"flat"`, `"wavy"`, `"frown"`, `"smirk"`, or
  a pair: a name and how far open)
- the arms: `arms(p, front, back)` puts each wrist at an angle and a distance from its shoulder,
  with the elbow pointing one way or the other (`F_HIP`, `F_UP`, `B_WIDE` and the rest are such
  places), and `swing(a, b, u)` takes an arm part of the way from one place to another, round
  the shoulder, so nothing pops. `front_grip`/`back_grip` are `"round"`, `"fist"`, `"open"`
  or `"hold"`; with `back_front` off his far arm goes behind his body, and `arms_behind` puts
  both arms behind his head and hat
- `x`, `y`, `lean`, `squash`, `crouch`, `flip`, `spin`, `tilt`, `nod`, `feet`, `toes` (which way
  each boot points: splayed standing, both forward walking)
- `hat_off`, `hat_lift`, `hat_tip`: the hat pulled down over his eyes, lifted off, or tipped in
  a bow
- `crow` (where his crow is on the hat: 1 its place on the brim, 0 the top of the crown, or
  None when it is somewhere else), `crow_kind` (`"sit"`, `"hop"`, `"caw"`, `"peck"`,
  `"sleep"`, `"fly"`), `crow_face`, `crow_hop`, `crow_flap`, `crow_look`
- `brim`, `straw`, `rope`, `twine`: the springy parts (`prepare` adds the follow-through, and
  lets the hat float up off his head when he drops)
- `held`, `front`, `back`: anything else to draw, as functions of the canvas (the pumpkin, the
  moon, the leaves, the straw, the hay bale)
- `hold`: this frame is the same as the one before it

Distances are in units: x = 0 runs up his middle and y = 0 is the floor, and negative y is up.
`where()` and `hand_of()` say where a point of his hat or a mitten is in a pose (that is how
his crow takes off from where it was sitting). `own_point()` is `where()` the other way round,
and `hands_on()` puts the middles of both mittens on a point of the scene however he leans,
squashes or moves: the fishing clips use it to keep his hands on the rod's grip, which is
`FISH_GRIP` while he waits and `REEL_GRIP` while he reels in (in units; the build saves them
in `character.json` in the frames' pixels). `planted()` keeps his boots on the floor when he
leans. `CLIPS` gives each clip its menu name, length,
frames a second and pixel factor. The clip must end as it began, because it loops. To add a
dance, write another function and add a line to `CLIPS` whose key starts with `dance_`. The
colours are the constants at the top.

The `height` in `character.json` is how tall the app draws his idle clip at its tallest, which
includes his crow on top of his hat: 197. It is worked out from `TARGET_HEIGHT`, how tall he
himself is to be standing still (171). If a change to the idle clip makes its frames taller
or shorter, the script says so, and `TARGET_HEIGHT` is what to change to bring 197 back.
