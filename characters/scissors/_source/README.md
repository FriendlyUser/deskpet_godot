# How Scissors was made

Scissors is a friendly pair of school scissors drawn by a script, an original character made
for this project.

**Godot version.** Godot cannot read animated WebP files, so in this project every clip is a
sprite sheet (a grid of frames, ten across, read left to right and top to bottom), and how
long each frame is shown is listed in `character.json` as `"durations"`, in milliseconds. The
sheets are single WebP pictures rather than PNGs: polished steel and glossy plastic are all
smooth shading, which PNG stores badly. Their colours are very slightly lossy, and their
transparency is exact. Next to each sheet is a small `.import` file that tells Godot to keep
the picture as it is ("Keep File"): the app reads the pictures itself, and a kept file is
still there to read in an exported game. There is no picture behind it: every frame of every
clip is drawn fresh. The app never reads this folder (its name starts with `_`); it is here so
the animations can be changed and rebuilt.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Scissors, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about a minute and a half on a computer with four cores (it draws on all of them) and
overwrites the sheets and `character.json` in the folder above. Then right-click the mate and
choose **Character > Reload characters** (or run the character preview,
`res://tools/character_preview.tscn`, with F6). `python3 make_frames.py --sheet` also saves
`sheet.png` with every frame on one page, each clip on a dark desktop or a light one by turns,
and `python3 make_frames.py dance_paper_chain walk` rebuilds only the clips named. Running it
twice gives the same files.

## How it is drawn

Everything is drawn hard-edged at four times the saved size and averaged down, which is where
the smooth edges come from. Each part has a dark plum-grey outline, so Scissors shows on a
light desktop as well as a dark one. Standing, it is about 250 units tall.

**Two halves.** As in a real pair, each half of the scissors is one rigid piece that turns
about the pivot screw: the coral loop, its handle and the right blade are one half, and the
teal loop, its handle and the left blade are the other, with the teal half in front. So when
Scissors opens, its legs spread apart and its eyes spread apart with them, and when it snips
shut its eyes come together; a quick snip is its blink of joy. Standing about, each half is
open 8 degrees. A kick swings the eye on the other end of that half down to the side, and the
eye squeezes shut, *whee*.

**The blades.** The blades are its legs, and it stands on their points, which are rounded off
safely as on school scissors. They are polished steel: darker along the back of the blade,
with a thin bright bevel along the cutting edge, which faces the other blade, and a soft
streak of reflected light across them. After a polish a gleam runs down the blade. Sitting,
the blades point out in front of it towards us, so they are drawn shorter and splayed out a
little, widening towards their nearer points.

**The plate and the face.** Round the pivot is a round steel plate with the screw through it,
the screw's slot turning with the teal half. The mouth sits on the plate just above the
screw, with two pink cheeks; it smiles, opens, grins, makes a little "o", a `:3`, a flat line
or a wavy one. The mouth stays upright with the body however the halves turn.

**The handles and the eyes.** The handles are glossy plastic, coral and teal, shaded round
like a ring at the loop and like a rod along the stem, lit from the upper left, with a crisp
white shine. In each hole is an eye: a white eyeball in the shadow of the loop along its top,
and a dark pupil with two shines that looks about (it stays inside the hole). The lid is the
colour of the loop; it blinks, droops, shuts with a line curving down when asleep, and
squeezes into `^ ^` when happy or `> <` with effort. For a bow, the loops tip over towards us.

**The arms.** Two stubby steel arms with round hands come out from the sides of the handles,
so they move with the halves. As with the Lightbulb, a clip says where they should be and a
spring carries them there, pushed about by how the shoulders move, so they lag behind a hop
and swing when Scissors snips. When a hand holds something, it is put exactly there instead,
and like a cartoon's an arm can stretch a little to reach.

**Paper.** The sheet of coloured paper has four stripes, pink, yellow, mint and sky blue,
with a crease and a soft sheen; snipped, its bottom edge is a zigzag, and each piece of
confetti takes the colour of the stripe it was cut from. Confetti flutters, spins and turns
over as it falls, and has a darker edge so it shows on a white desktop. The folded strip for
the paper dolls is white, its folded layers showing a shade darker behind it, and it is cut
out in three snips: round the head, under the arms, between the legs. The chain of dolls is
cut from one piece, so where their hands join there is no line; it unfolds like a fan, each
doll turned out from behind the one before, and a doll turned away from us is narrower and in
shade. The dolls have little pencil faces. Trimmings fall as white slivers.

**Sparkles, snips and dust.** Sparkles are four-pointed stars, white edged in gold, or in the
colours of the paper. A snip is a white glint edged in steel blue with three little lines
standing out from it, and polished steel glints the same way. Puffs of dust are pale clouds
with a soft grey edge.

**Layers.** Paper is drawn behind Scissors, between its blades (behind the front blade, so
the blades cut through it), in front of it, or over everything. Paper only goes from one to
another beside its right hip, where it covers nothing of Scissors, so nothing jumps in front
of anything.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x6.webp` | Standing on its points, blinking. It looks one way and the other, gives a happy little double snip with a hop, and then lifts its right blade a little and polishes it with one hand, three rubs, until a gleam runs down it and it glints. |
| `walk_10x1.webp` | Wandering with a snip-snip stride: the front blade swings forward as the scissors opens, and the back one is brought up to it as it snips shut, arms swinging. Each point stays put on the floor while it carries the weight, at the speed the app walks it. |
| `sit_10x5.webp` | Sitting with its blades out in front of it like legs, swinging them one and then the other, and blinking. |
| `sleep_10x4.webp` | Shut, and asleep on its points, leaning over, eyes shut. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: snipping shut and open again on every beat with a glint, each snip a blink of joy, arms up and a big grin. Also listed as **Snip Step**. |
| `dance_confetti_cut_10x4.webp` | **Confetti Cut**, four beats: it holds up a striped sheet of coloured paper, takes it in both hands and snips it to pieces between its blades in a flurry, confetti flying, gathers the bits and flings them up with a hop; it watches the confetti rain down, and brings out another sheet from behind its back. |
| `dance_paper_chain_10x8.webp` | **Paper Chain**, eight beats: it holds up a folded strip of paper and snips a doll out of it, round the head, under the arms and between the legs; holds it out, and the chain of four little paper dolls unfolds and dances beside it holding hands, rippling and squeezing up like a concertina between the beats while Scissors snips along; then it lets them go and they flutter away, and it brings out another strip, as it began. |
| `dance_scissor_kick_10x4.webp` | **Scissor Kick**, four beats: a can-can of six high kicks with its blades, right and left by turns with a hop on each, the last two higher; then a snip shut with a hop, and a bow, one hand to its middle and the other swept out. |
| `drag_8x1.webp` | Being carried: blades kicking open and shut, arms waving, eyes wide, a little "o". |
| `fall_6x1.webp` | Dropping through the air: blades spread, arms up, eyes wide, mouth open. |

Clip dances get no motion from the app, so the hops are drawn in. At the usual 120 BPM,
Confetti Cut and Scissor Kick loop in two seconds and Paper Chain in four. Every clip ends as
it began: the confetti still falling at the end of Confetti Cut is the confetti falling at its
start.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory. With every clip loaded
at once Scissors takes about 105 MB; standing about, with only its idle clip, about 15 MB.
The clips run at 10 frames a second when it is standing, sitting or napping, and at 20 when it
is moving (25 as it falls), and each is cropped to what it uses. It is drawn at 1.1 saved
pixels to a unit. Its own dances are saved a little smaller (Confetti Cut at 0.9, Paper Chain
at 0.8 and Scissor Kick at 0.95: the last number of their lines in `CLIPS`), and
`character.json` gives each a `scale` that draws it back up to full size. On disk the pack is
about 3.3 MB.

## Changing things

Each clip is a short function near the end of `make_frames.py` (`idle`, `walk`, `sitting`,
`asleep`, `snip_step`, `confetti_cut`, `paper_chain`, `scissor_kick`, `carried`, `falling`).
It is given the time in seconds and returns a pose. A pose can set:

- `eyes`: a pair, the left (coral) and the right (teal), each `"open"`, `"wide"`, `"happy"`,
  `"closed"`, `"squint"`, `"dizzy"`, or a number from 0 to 1 for how far shut; `look`: how far
  the pupils look right and down
- `mouth`: `"smile"`, `"open"`, `"grin"`, `"o"`, `"cat"`, `"flat"` or `"wobble"`; `cheeks`: how
  pink the cheeks are
- `legs`: degrees each blade is swung out, the left one and then the right (each turns its
  whole half, eye and all); `fore`: how much of its length each blade shows, less when it
  points out towards us; `splay`: degrees a blade pointing out at us turns out on its own
- `arms`: degrees each arm is lifted from hanging straight down (90 is straight out to the
  side); `bend`: how far each curls along its length; the spring adds its own swing.
  `stiff`: from 0 to 1 for each arm, how much it goes straight where it is put, without the
  spring; `reach`: how far each stretches; `front`: an arm drawn in front of Scissors.
  `hold(pose, left=..., right=...)` puts the hands at points in the frame, stiffly
- `nod`: the loops tipped over towards us, for a bow; `gleam`: a streak of light running down
  a blade, `(blade, how far down, strength)`
- `props`: paper and dust, each `(layer, kind, ...)` with the layer `"back"`, `"mid"`,
  `"front"` or `"top"`: the sheet `("sheet", x, y, angle, how much is left, opacity)`, a chain
  of dolls `("chain", points, stage, opacity)`, `("confetti", x, y, size, angle, flip,
  colour, opacity)`, a trimming `("scrap", x, y, size, angle, opacity)` and dust
  `("puff", x, y, radius, opacity, seed)`; `dust()` kicks up two puffs
- `fx`: sparkles `("spark", x, y, size, angle)`, coloured ones `("colour-spark", x, y, size,
  angle, (r, g, b))`, glints `("glint", x, y, size, angle)` and snips `("snip", x, y, size,
  angle, opacity)`, in units; `snip_fx()` and `burst()` make the usual ones
- `squash` (positive is shorter and wider), `lean` (degrees, positive tips right), and `dx`,
  `dy` for the whole mate (negative `dy` is up)

Distances are in units: x = 0 runs up the middle of Scissors standing still and y = 0 is the
floor, with negative y up. Whichever point of a blade is lower stands on the floor. `snip()`
gives the shape of a quick snip, `feet()` the pose that puts the points of the blades at given
places (the walk is made with it), and `on_blade()` a point on a blade. `CLIPS` lists each
clip's menu name, length, how many frames a second to draw it at, which has to divide 500,
the rate clips are sampled at, so that a loop is exactly as long as it should be, and how many
saved pixels go to a unit. The clip must end as it began, because it loops. To add a dance,
write another function and add a line to `CLIPS`; any key starting with `dance_` appears under
**Dance move**. `SHEET_COLUMNS` sets how many frames go across a sprite sheet, and
`SHEET_FORMAT` whether the sheets are WebP or PNG.

The shape of the blades, the plate, the loops and the face, and the colours, are the constants
at the top: `BLADE`, `TIP_R`, `BLADE_W`, `HUB_R`, `LOOP`, `LOOP_RX`, `HOLE_RX`, `SHOULDER`,
`ARM`, `MOUTH`, `REST`, `INK`, `STEEL`, `CORAL`, `TEAL`, `PAPERS` and the rest.
