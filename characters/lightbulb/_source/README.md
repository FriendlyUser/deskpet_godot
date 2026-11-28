# How Lightbulb was made

Lightbulb is a light bulb drawn by a script, an original character made for this project.

**Godot version.** Godot cannot read animated WebP files, so in this project every clip is a
sprite sheet (a grid of frames, ten across, read left to right and top to bottom), and how
long each frame is shown is listed in `character.json` as `"durations"`, in milliseconds. The
sheets are single WebP pictures rather than PNGs: Lightbulb is all soft glow, which PNG stores
badly. Their colours are very slightly lossy, and their transparency is exact. Next to each
sheet is a small `.import` file that tells Godot to keep the picture as it is ("Keep File"):
the app reads the pictures itself, and a kept file is still there to read in an exported game.
There is no picture behind it: every frame of every clip is drawn fresh. The app never reads
this folder (its name starts with `_`); it is here so the animations can be changed and
rebuilt.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Lightbulb, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes two or three minutes and overwrites the sheets and `character.json` in the folder
above. Then right-click the mate and choose **Character > Reload characters** (or run the
character preview, `res://tools/character_preview.tscn`, with F6).
`python3 make_frames.py --sheet` also saves `sheet.png` with every frame on one page, each clip
on a dark desktop or a light one by turns, and `python3 make_frames.py dance_flicker walk`
rebuilds only the clips named. Running it twice gives the same files.

## How it works

**The glass.** Lightbulb's body is a pear-shaped glass bulb: a ball that narrows smoothly into
a straight neck. The glass is lit from the filament outwards, nearly white beside it and
warming to a deeper yellow towards its edge, where the glass is thicker, which is what makes it
look like glass. A shine curves round its top left, with a fainter one low on the right. A
soft glow surrounds it. The glow is drawn small, blurred and scaled up, so it has no edge, and
its faintest fringe is cut off so it doesn't make every frame bigger for nothing. Everything
else is drawn hard-edged at four times the saved size and averaged down, which is where the
smooth edges come from.

**The filament.** Near the top of the glass hangs a coiled filament, a spring of fine wire seen
a little from one side, on two thin wires that come up from the neck. Seen through the glass,
the wires fade away below the coil, so they never cross the face. Lit, the coil is golden with
a white-hot middle and glows round about; dimmed, it is orange; off, it is dark.

**The light.** How brightly Lightbulb shines is part of every pose: off, with the glass a cool
grey and the filament dark; dimmed, when the light turns orange as a real filament's does;
its usual warm white; or a flare, when the glow grows and turns white and the glass goes white
with it. The light can be any colour as well (Disco Glow goes round the rainbow), and the
glass, the filament and the glow all take it on. The light always wavers a little, as if
humming, with waves that fit a whole number of times into the clip being drawn, so every clip
loops without a jump.

**The base.** Below the glass is a silver screw base: a rim where the glass goes in, three
ridges of thread that climb a little from one side to the other, and a small dark contact tip
underneath. It is shaded round like a can, with the light catching the top of each ridge and
the glow warming its rim. When Lightbulb spins round, the thread turns as a screw does.

**The face, arms and legs.** The face is on the glass. The eyes are beads with two shines;
they blink, widen, close, squeeze shut (`> <`), smile (`^ ^`) and swirl. The mouth can smile,
open, grin, make a little "o", a `:3`, a flat line, or a wavy line. The arms are stubby silver
tubes that come from the sides of the base, just under the glass. As with Ember, a clip says
where they should be and a spring carries them there, pushed about by how Lightbulb moves, so
they lag and flop; in the robot dance they go where they are put instead, and bend sharply at
the elbow. An arm that reaches across the glass, to its chin, is drawn in front of it. The legs
are two short stubs under the base, and sitting, two round soles stick out in front instead,
with the bulb resting on its tip. When it spins, its face slides round the glass and away,
and its arms and legs swing round with it.

**Sparks, rays, zaps and spots.** Sparks are four-pointed stars, white edged in gold. Rays are
slim wedges of pale gold that stand out all round the glass when it flares. Zaps are tiny
blue-white zigzags of electricity with a blue glow, for when its light flickers. The "!" of a
bright idea is a fat yellow exclamation mark, with little lines standing out round it as it
pops up. Disco spots are round spots of coloured light, soft at the edge. The sparks, rays,
zaps and "!" have a deeper edge, so they show on a white desktop as well as a dark one.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x6.webp` | Standing, glowing, with a faint hum. Blinks and looks about; then its light flickers off and on, with a little zap, and it looks up at itself in surprise, and glows up happily. |
| `walk_10x1.webp` | Wandering: a waddle from foot to foot on its stubby legs, arms swinging. |
| `sit_10x5.webp` | Sitting with its feet out in front, its glow calm. Blinks and waggles its feet. |
| `sleep_10x4.webp` | Dozing where it sits, eyes shut, dimmed to a faint orange glow in its filament. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: arms up, a big grin, and its glow pulsing brighter on every beat, with a twinkle. Also listed as **Glow Bop**. |
| `dance_bright_idea_10x4.webp` | **Bright Idea**, four beats: it stands thinking, a hand on its chin and its light dim; then *ping*, a "!" pops up over it and it flares up brilliantly with rays and sparkles, jumps with its arms up, lands, and settles back down to think. |
| `dance_flicker_10x4.webp` | **Flicker**, four beats: a jerky robot dance, snapping into a new pose on every half-beat while its light stutters off and on in time, with little sparks of electricity; then it finishes with its arms up and its light steady. |
| `dance_disco_glow_10x8.webp` | **Disco Glow**, eight beats: it sways and spins round, once each way, while its light goes smoothly round the rainbow and throws spots of coloured light all round it, like a disco light. |
| `drag_8x1.webp` | Being carried: eyes wide, a little "o", arms flailing, legs pedalling, its light flickering nervously. |
| `fall_6x1.webp` | Dropping through the air, arms up, eyes wide. |

Clip dances get no motion from the app, so the hops and jumps are drawn in. At the usual
120 BPM, Bright Idea and Flicker loop in two seconds and Disco Glow in four.

## Memory

The app keeps every frame of a clip it is showing unpacked in memory, and as Lightbulb's light
hums all the time, every frame is a frame of its own. `make_frames.py` prints the total when it
finishes: about 118 MB for every clip at once, while standing about Lightbulb holds only its
idle clip, about 22 MB. The clips run at 10 frames a second when it is standing, sitting or
napping, and at 20 when it is moving (25 as it falls), and each is cropped to what it uses.
Its own dances are saved a little smaller (Bright Idea and Flicker at 90%, Disco Glow at 80%:
the last number of their lines in `CLIPS`), and `character.json` gives each a `scale` that
draws it back up to full size. On disk the pack is about 5.5 MB.

## Changing things

Each clip is a short function near the end of `make_frames.py` (`idle`, `walk`, `sitting`,
`asleep`, `glow_bop`, `bright_idea`, `flicker`, `disco_glow`, `carried`, `falling`). It is
given the time in seconds and returns a pose. A pose can set:

- `eyes`: a pair, each `"open"`, `"wide"`, `"happy"`, `"closed"`, `"squint"`, `"dizzy"`, or a
  number from 0 to 1 for how far shut; `look`: how far the face moves right and down
- `mouth`: `"smile"`, `"open"`, `"grin"`, `"o"`, `"cat"`, `"flat"` or `"wobble"`
- `arms`: degrees each arm is lifted from hanging straight down (90 is straight out to the
  side); `bend`: how far each curls along its length; the spring adds its own swing.
  `elbow`: `True` to bend them sharply half way instead; `stiff`: from 0 to 1, how much the
  arms go straight where they are put, without the spring; `front`: an arm drawn in front of
  the glass
- `legs`: for each leg, degrees swung outwards and how far it is lifted; `seated`: `True` to
  sit it down
- `light`: how brightly it shines, 0 off, 1 as usual, about 0.2 asleep and up to 2 for a flare;
  `tint`: the colour of the light, `(r, g, b)`, if not warm white; `glow`: how strongly the air
  round it glows, on top of that; `hum`: how much the light wavers
- `rays`: rays of light round the glass, 0 to 1, and `ray_phase` for their shimmer; `spots`:
  spots of coloured light round it, `(x, y, radius, colour, opacity)` from the middle of the
  glass
- `spin`: degrees it has turned round (90 shows its right side, 180 its back)
- `fx`: sparks `("spark", x, y, size, angle)`, coloured ones
  `("colour-spark", x, y, size, angle, (r, g, b))`, zaps `("zap", x, y, size, angle, opacity)`,
  the "!" `("bang", x, y, size, angle, opacity)` and the lines round it
  `("ping", x, y, radius, length, opacity)`, in units; `flare_burst()` throws sparks out from
  all round the glass and `zap()` makes a zap
- `squash` (positive is shorter and wider), `lean` (degrees, positive tips right), and `dx`,
  `dy` for the whole mate (negative `dy` is up)

Distances are in units: standing, Lightbulb is about 290 tall. `CLIPS` lists each clip's
length, how many frames a second to draw it at, which has to divide 500, the rate clips are
sampled at, so that a loop is exactly as long as it should be, and how many saved pixels go
to a unit. The clip must end as it began, because it loops. To add a dance, write another
function and add a line to `CLIPS`; any key starting with `dance_` appears under **Dance move**.
`SHEET_COLUMNS` sets how many frames go across a sprite sheet, and `SHEET_FORMAT` whether the
sheets are WebP or PNG.

The shape of the glass and the base, the filament, the face and the colours are the constants
at the top: `R`, `NECK`, `THREADS`, `BASE_Y`, `LEGS`, `FILAMENT`, `EYES`, `MOUTH`, `CHEEKS`,
`WARM`, `GLASS_OFF`, `METAL`, `INK` and the rest.
