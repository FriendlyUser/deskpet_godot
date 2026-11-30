# How Jester was made

Jester is a cheeky chibi court jester. His look follows an AI-generated reference picture supplied by the
project's author; the frames themselves are drawn from shapes by `make_frames.py`, with the
drawing tools in `tools/chibi_art.py`. No pixels of the reference picture are used, and the
picture is not in the repository. The app never reads this folder (its name starts with `_`),
and it is not part of the builds; it is here so the animations can be changed and rebuilt.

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

It takes about three minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_cartwheels walk   # rebuilds only the clips named
python3 make_frames.py --sheet                 # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase              # draws docs/jester.png, his picture in the README
python3 make_frames.py --still out.png stand idle:2.9 walk:0.1   # moments of clips, side by side
```

`--still` is for a quick look while changing things: it draws the moments named (a clip and a
time in seconds, or `stand` for him standing still) large, side by side, into the picture named.

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part (the hood, a sleeve, an eye) is a smooth shape painted in its colour,
then shaded inside its own edge: a shadow on the side away from the light, which comes from the
upper right, where he faces; a band of light along the lit edge; and here and there a soft
gloss. Its bold wine-brown outline is drawn last, so the shading never thins it. Where a part
is in two colours (the hood, the tunic), each colour gets its own shadow and light. Standing,
he is about 370 units tall from his soles to the top of his hood's tallest point, and his hood
alone is nearly half of that: a large head on a short body.

**His colours.** Red and sunflower yellow, with purple and gold. His hood is red on his right
and yellow on his left; his near sleeve (on our left) is yellow and his far one red; his near
leg is purple and his far one yellow.

**The hood.** Snug and round, with three fat points of cloth that taper and curl over like
horns: a tall purple one on top, a red one and a yellow one out to the sides, each ending in a
round golden bell. Round his face runs a purple band with a light edge and gold studs. The
points swing on springs, each at its own pace, so they lag behind when he moves, stream up when
he drops, and bounce when he hops; when they swing fast enough to ring, the bells give off a
glint. Asleep, the top point flops forward over his brow.

**The face.** Tufts of brown hair under the band and down each side of his face; big green
eyes with a dark rim, two shines and a heavy upper lash, which blink, widen, half close, wink,
go cross-eyed and spin (seeing stars); thick, confident brows; rosy cheeks; a small purple
diamond painted under his near eye; and a mouth that smirks, smiles, grins, laughs, says "o",
goes flat when he is cross, wobbles, or clenches its teeth when he strains.

**Under it.** A white ruff of eight pointed petals lying over his shoulders, with a gold bead
on every tip; a tunic of red and yellow diamonds whose jagged hem follows the diamonds, with a
purple belt and a gold buckle; sleeves with gold cuffs and purple gloves; hose; and purple shoes
with gold soles, a cuff in two points at the ankle, and a long toe that curls up and back into
a little bell. His arms are drawn before his ruff and his head, and their ends (from the middle
of the forearm) once more after them: so his arms come out from under his ruff, but a hand held
up is in front of him.

**His marotte.** A stick with a gold cap on its foot and, on top, a ball in red, yellow and
teal gores with a gold band round its middle and a gold knob. He holds it in his near hand, as
in his portrait; it can be thrown, spun on its stick, held in his other hand, or hung on his
belt behind his far hip when his hands are busy (juggling, cartwheels, fishing). When it "talks"
in the puppet show, little lines flicker round it.

**The rest.** Juggling balls in violet, sky blue and apple green, a banana peel, dizzy stars,
puffs of dust, confetti, musical notes and sparkles.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x8.webp` | Standing as in his portrait, a hand on his hip and his marotte in the other. Blinks; shakes his head to ring his bells; tosses the marotte, spinning, across to his other hand, shows it off, and tosses it back; winks; and makes a small bow. |
| `walk_10x1.webp` | Wandering: a prancing skip, knees up high, a bounce on every step, his marotte carried like a sceptre and his free arm swinging. |
| `sit_10x8.webp` | Sitting cross-legged with his marotte held up for a puppet show: it chatters at him, says something funny (he laughs, holding his belly), turns to us and nods, and he answers it. |
| `sleep_10x4.webp` | Asleep sitting up, his head on one side and the top point of his hood flopped over his brow, his marotte on the floor beside him; now and then a bell tinkles. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: a hop on every beat, his marotte shaken in the air and then his other arm flung up, a kick, bells ringing. Listed as **Jingle Jig**. |
| `dance_banana_slip_10x12.webp` | **Banana Slip**, ten seconds: he waves to us and a banana peel drops in front of him; he struts off, nose in the air, and steps on it. Up go his feet and away flies his marotte; down he sits with a bump, and it comes down on his head. He sees stars; it drops into his hand and jingles at him; he glares at it, then laughs too, springs up and dances a jig with it back to where he began. Ta-da, confetti, and a bow. |
| `dance_cartwheels_10x8.webp` | **Cartwheels**, eight beats: arms up, a crouch and a spring, a cartwheel through the air to one side with a trail of stars, a landing, another back again, and a bow with his arms out, ta-da. |
| `dance_juggling_act_10x8.webp` | **Juggling Act**, eight beats: three balls in a cascade over his head; then one thrown high comes down and sits on top of his hood, and he looks up at it cross-eyed with his arms flung up, ta-da; a nod bounces it off, and he catches it. |
| `drag_8x1.webp` | Being carried: legs kicking, arms waving, his marotte flailing, bells ringing, a nervous grin. |
| `fall_6x1.webp` | Dropping through the air: arms up, eyes wide, the points of his hood streaming up and the hem of his tunic lifting. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite: standing as usual, the rod held out over the water in his far hand, his other hand on his hip and his marotte hung on his belt. He watches the float, breathes slowly and blinks. |
| `fish_reel_10x2.webp` | Reeling in a catch: leaning back, braced, his eyes squeezed shut and his teeth clenched, he hauls on the rod in small tugs, his other arm out behind him. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM
Cartwheels and Juggling Act last four seconds.

For fishing, the app draws the rod, its line and float, the pond and the catch, the same for
every buddy, over him. `"grip"` in the entries of `fish_hold` and `fish_reel` in
`character.json` is where the rod is held, in the frames' own pixels like the anchor; in the
script it is `HOLD_GRIP` and `REEL_GRIP`, in units, and his hand is put there in every frame.
His near arm is too short to reach across him to the rod, so he holds it in his far hand.

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer, but the points of his hood are never quite
still, so every frame is a frame of its own. With every clip loaded at once Jester takes about
150 MB; standing about, with only his idle clip, about 30 MB. He is drawn at 0.86 saved pixels
to a unit (`DENSITY`), about one and a half times the size he is shown at 100%. His own dances
are saved smaller still (the last number of their lines in `CLIPS`: 65%, 62% and 58%), and so
are his fishing clips (75%); `character.json` gives each a `scale` that draws it back up to
full size. On disk the pack is about 6.5 MB.

`"height"` in `character.json` (208, `HEIGHT` in the script) is how tall the app draws the idle
clip, the swing of his hood's points and his little hop included; that makes Jester standing
still about 200 pixels tall at 100%.

## Changing things

Each clip is a function in the second half of `make_frames.py` (`idle`, `walk`, `sitting`,
`asleep`, `dance`, `juggling`, `cartwheels`, `banana_slip`, `carried`, `falling`, `fish_hold`,
`fish_reel`). It is given
the time in seconds and returns a pose: only what differs from `BASE`, which lists every
setting. The ones used most:

- `eyes` (`"open"`, `"wide"`, `"half"`, `"closed"`, `"happy"`, `"squint"`, `"spiral"`, or a
  pair, one for each eye, for a wink), `look` (where the eyes look, -1 to 1 each way, or a pair
  for cross-eyes), `lid`, `brows`, `frown`, `mouth`, and `face` (his features moved a little,
  as if his head turned)
- `front_hand`, `back_hand`: where his wrists are, in the units of his upper body (`None`
  puts his near hand in front of him and his far hand on his hip), with `front_grip`,
  `back_grip`, and `front_elbow`, `back_elbow` (left alone, an elbow bends outwards);
  `holding(pose, side, point)` gives the wrist that puts a hand at a point of the scene however
  the rest of him moves (his hand on the fishing rod)
- `marotte`: which hand holds it (`hand`), how it leans (`angle`), and its `spin` and `talk`;
  `None` when it is out of his hands; `tucked` hangs it on his belt; `ball`, `ball_b`: a
  juggling ball on his near or far hand
- `x`, `y`, `lean`, `pivot`, `squash`, `crouch`, `tilt`, `nod`: the whole of him, and his head
- `feet`, `toes`, `foot_turn` (which way each shoe points), `knees`, `seated` (cross-legged)
- `cap_n`, `cap_m`, `cap_f`: a push for the points of the hood, and `collar`, `skirt`, `flare`
  for his ruff and the hem of his tunic (the springs add the rest); `flop`: the top point over
  his brow
- `props`: things drawn with him, in his own units (the balls in the air, the marotte between
  his hands); `front`, `back`: anything else to draw in front of him or behind him, in the scene
  (the peel, the stars, the confetti)

Distances are in units: x = 0 runs up the middle of him and y = 0 is the floor, and negative
y is up. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor. The
clip must end as it began, because it loops (in Juggling Act every ball is back in the hand it
started in, and in Banana Slip the marotte is back in his near hand). To add a dance, write
another function and add a line to `CLIPS` whose key starts with `dance_`. The colours are the
constants at the top.
