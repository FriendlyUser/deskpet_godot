# How Ember was made

Ember is a ball of fire drawn by a script, an original character made for this project.

**Godot version.** Godot cannot read animated WebP files, so in this project every clip is a
sprite sheet (a grid of frames, ten across, read left to right and top to bottom), and how
long each frame is shown is listed in `character.json` as `"durations"`, in milliseconds. The
sheets are single WebP pictures rather than PNGs: Ember is all soft glow and flickering flame,
which PNG stores badly (about six times the size). Their colours are very slightly lossy, and
their transparency is exact. Next to each sheet is a small
`.import` file that tells Godot to keep the picture as it is ("Keep File"): the app reads the
pictures itself, and a kept file is still there to read in an exported game. There is no picture behind it: every frame of every clip is drawn fresh. The app never reads
this folder (its name starts with `_`); it is here so the animations can be changed and
rebuilt.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Ember, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about two minutes and overwrites the sheets and `character.json` in the folder
above. Then right-click the mate and choose **Character > Reload characters** (or run the
character preview, `res://tools/character_preview.tscn`, with F6).
`python3 make_frames.py --sheet` also saves `sheet.png` with every frame on one page, and
`python3 make_frames.py dance_fireworks walk` rebuilds only the clips named. Running it twice
gives the same files.

## How it works

**The ball.** Ember's body is a round ball lit from a hot yellow core, up and to the left of
its middle, out through orange to a deep red rim. Swirls of heat turn slowly inside it, and
a shine sits at the top left. A soft orange glow surrounds the ball and its flame. The glow
is drawn small, blurred and scaled up, so it has no edge, and its faintest fringe is cut
off so it doesn't make every frame bigger for nothing. Everything else is drawn hard-edged at
four times the saved size and averaged down, which is where the smooth edges come from.

**The flame.** Three tongues of fire stand on top of the ball: a tall one in the middle and a
shorter one leaning out on each side. Each tongue is wide low down and pointed at the tip,
with a lick of a curve running up it, and is drawn in four layers: red outside, then orange,
then yellow, then a white-hot core in the middle one, each running hotter towards its base.
The flame is drawn behind the ball, so it grows out of the top of Ember's head.

The flame never keeps still. Each tongue stretches, sways and wriggles on its own, made of
waves that fit a whole number of times into the clip being drawn, so every clip loops without
a jump. A pose can make it bigger or smaller and flicker more wildly. Fire rises, so the
flame stays upright when Ember leans, and its tips trail behind the top of Ember's head as
it moves.

**The face, arms and legs.** The eyes are beads with two shines; they blink, widen, close,
squeeze shut (`> <`), smile (`^ ^`) and swirl. The mouth can smile, open, grin, make a little
"o", a `:3`, a flat line, or a wavy "ow ow ow". The arms are stubby tubes that hang from
behind the ball. As with Domo and Kori, a clip says where they should be and a spring
carries them there, pushed about by how Ember moves, so they lag and flop. Fishing is the one
exception: the right hand holds the rod, so the clip says where the rod's grip is and the arm
bends at the elbow to put the hand exactly there, however the rest of Ember moves. The legs
are two short stubs, and sitting, two round soles stick out in front instead.

**Sparks, embers, smoke.** Sparks are four-pointed stars, white-hot edged in orange; fireworks
come in colours. Embers are little glowing dots that drift up off the flame and go out.
Smoke is a grey puff.

## The clips

| Clip | When the app shows it |
| --- | --- |
| `idle_10x6.webp` | Standing, its flame flickering. Blinks, glances to one side, lets embers drift up, and now and then flares up happily. |
| `walk_10x1.webp` | Wandering: a waddle from foot to foot on its stubby legs, arms swinging, the flame trailing behind. |
| `sit_10x5.webp` | Sitting with its feet out in front, its flame calm. Blinks, waggles its feet, and lets an ember drift up now and then. |
| `sleep_10x4.webp` | Dozing where it sits, eyes shut, its flame burnt down to a little flicker with a wisp of smoke rising off it. The app adds the breathing and the Zs. |
| `dance_10x2.webp` | During all 15 built-in dance moves, which add their own body motion: both arms up and waving, a big grin, and the flame leaping on every beat with a spark off its tip. Also listed as **Happy Flames**. |
| `dance_flare_up_10x4.webp` | **Flare Up**, four beats: it crouches and its flame sinks low while it gathers itself, then it springs up and the flame roars into a tall column with a burst of sparks, blazes there for two beats, and settles back down with a bounce. |
| `dance_hot_potato_10x2.webp` | **Hot Potato**, two beats: hopping from foot to foot as if the floor were too hot, eyes squeezed shut, going "ow ow ow", with a puff of smoke from each foot as it lands. |
| `dance_fireworks_10x4.webp` | **Fireworks**, four beats: it winds up with its arms back and flings them up, and a spark shoots out of its flame into the sky, where it bursts into a ring of coloured sparkles. Ember watches with an "ooh", then a smaller one goes up and it cheers. |
| `drag_8x1.webp` | Being carried: eyes wide, a little "o", arms flailing, legs pedalling, the flame flickering wildly. |
| `fall_6x1.webp` | Dropping through the air, arms up, the flame stretched out above. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite: standing by the pond with the rod held out over the water in its right hand, breathing calmly and watching the float, with a blink now and then and an ember drifting up. |
| `fish_reel_10x2.webp` | Reeling in a catch: leant back, eyes squeezed shut and mouth set, tugging on the rod twice a loop, its flame flaring with each pull. |

Clip dances get no motion from the app, so the hops and bounces are drawn in. At the usual
120 BPM, Flare Up and Fireworks loop in two seconds and Hot Potato in one.

The app draws the fishing rod, its line and float, the pond and the catch itself, the same
for every buddy, from the point each fishing clip gives as `"grip"` in `character.json`: in
the frames' own pixels, like `"anchor"`. Ember's right hand is exactly there in every frame.

The app keeps every frame of a clip it is showing unpacked in memory, and as the flame is
always moving, every frame of Ember's is a frame of its own. `make_frames.py` prints the
total when it finishes: about 148 MB for every clip at once, while standing about Ember holds
only its idle clip, about 27 MB, and waiting for a bite, about 9 MB: the two fishing clips are
saved at three quarters of the size (`SAVED_AT`), and `character.json` gives each a `"scale"`
of 1.3333, which draws it back up to size, as for the other buddies. The clips run at 10
frames a second when Ember is standing, sitting, napping or fishing, at 15 while it reels in a
catch, and at 20 when it is moving, and each is cropped to what it uses. On disk the pack is
about 6 MB.

## Changing things

Each clip is a short function near the end of `make_frames.py` (`idle`, `walk`, `sitting`,
`asleep`, `happy_flames`, `flare_up`, `hot_potato`, `fireworks`, `carried`, `falling`,
`fishing`, `reeling`). It is given the time in seconds and returns a pose. A pose can set:

- `eyes`: a pair, each `"open"`, `"wide"`, `"happy"`, `"closed"`, `"squint"`, `"dizzy"`, or a
  number from 0 to 1 for how far shut; `look`: how far the face moves right and down
- `mouth`: `"smile"`, `"open"`, `"grin"`, `"o"`, `"cat"`, `"flat"` or `"wobble"`
- `arms`: degrees each arm is lifted from hanging straight down (90 is straight out to the
  side); the spring adds its own swing
- `grip`: where the right hand holds the fishing rod, in units (`HOLD_GRIP` and `REEL_GRIP`).
  That arm bends to put the hand exactly there whatever the rest of the pose does, so the
  point has to be in its reach, 30 to 37 units from the shoulder (34 to 36 looks best). The
  point is saved in `character.json` for the app to draw the rod from, so it must stay put
  all through the clip
- `legs`: for each leg, degrees swung outwards and how far it is lifted; `seated`: `True` to
  sit it down
- `flame`: how big the flame is, 1 as usual, about 0.35 asleep and up to about 1.9;
  `wild`: how much more wildly it flickers, 0 to 1; `wind`: how far its tips are blown
  sideways, on top of what moving does
- `glow`: how strongly the air round Ember glows, 0 to 1
- `fx`: sparks `("spark", x, y, size, angle)`, coloured ones
  `("colour-spark", x, y, size, angle, (r, g, b))`, embers `("ember", x, y, radius, opacity)`,
  smoke `("smoke", x, y, radius, opacity)` and the streak of a rising spark
  `("trail", x0, y0, x1, y1, opacity)`, in units; `embers()` and `burst()` make the usual ones
- `squash` (positive is shorter and wider), `lean` (degrees, positive tips right), and `dx`,
  `dy` for the whole mate (negative `dy` is up)

Distances are in units: standing, Ember is about 330 tall with its flame. `CLIPS` lists each
clip's length and how many frames a second to draw it at. A clip is sampled about 500 times a
second, a whole number of times to each frame, and its length times its frames a second has
to be a whole number, so that a loop is exactly as long as it should be. The clip must end as
it began, because it loops. To add a dance, write another function and add a line to
`CLIPS`; any key starting with `dance_` appears under **Dance move**. `SHEET_COLUMNS` sets how
many frames go across a sprite sheet, and `SHEET_FORMAT` whether the sheets are WebP or PNG.

The size of the ball, the flame, the face and the colours are the constants at the top: `R`,
`LEGS`, `FLAME_H`, `FLAME_BASE`, `EYES`, `MOUTH`, `CHEEKS`, `BODY_CORE`, `FLAME_OUT`, `INK` and
the rest. `OUT` sets how large the frames are saved.
