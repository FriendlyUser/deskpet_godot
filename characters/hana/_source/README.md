# How Hana was made

Hana is a cheerful chibi anime girl: dark brown hair pulled up into a big messy bun, with long
locks hanging down by her face, big glossy brown eyes with winged lashes, rosy cheeks, gold hoop
earrings and a wide open smile. She wears a dark teal sundress with thin straps, a lace bodice
and a tiered skirt that flares out, and little black flats. In her picture she makes a peace sign
beside her face with one hand, rests the other on her skirt, and stands on one foot with the other
kicked up behind her, as if in the middle of a skip. She is the buddy a new mate starts as.

Hana's look is a picture supplied by the project's author: `reference.webp` in this folder
(896 x 1200, on a plain navy background with a soft shadow under her feet). Hana is a cut-out
puppet of that picture, made the same way as Rowan. `make_frames.py` takes the picture off its
background, cuts it into parts, paints in what each part covered, and then builds every frame of
every clip by moving, turning and bending those parts, with the tools in `tools/puppet_art.py`.
Standing still (the first frame of the idle clip) Hana is the picture itself. What the picture
does not have is painted by the script, in colours taken from the picture: eyelids, other mouths,
her shoulders and her bodice behind her arms, the legs she walks on, and the things in her clips
(hearts, music notes, sparkles).

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the animations can be changed and rebuilt.

| File | What it is |
| --- | --- |
| `reference.webp` | The picture Hana is made from (896 x 1200, on a navy background). |
| `make_frames.py` | Cuts the picture up, and builds every sprite sheet, its `.import` file, and `character.json`. |

As with the other picture buddies, each clip is a sprite sheet: one WebP picture holding a grid
of frames, ten across, read left to right and top to bottom. How long each frame is shown is
listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is a small
`.import` file that tells Godot to keep the picture as it is ("Keep File"): the app reads the
pictures itself, and a kept file is still there to read in an exported game.

**Hana looks to the left** (her standing foot points that way and she skips off to the left), so
her pack says `"facing": "left"`, like Biscuit's, and the app mirrors her frames when she walks to
the right. In this script "forward" is to the left.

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
python3 make_frames.py walk dance_twirl     # rebuilds only the clips named
python3 make_frames.py --showcase           # draws docs/hana.png, her picture in the README
python3 make_frames.py --showcase FILE      # ... or into FILE
python3 make_frames.py --check              # is Hana standing still the picture? (numbers)
python3 make_frames.py --parts /tmp/hana    # saves every cut-out part there, and her on three grounds
```

## From the picture to a puppet

Everything in the script is measured in the picture's own pixels ("units"), from its top-left
corner. Frames are saved at a little under a third of that size (`DENSITY`), so a frame is the
picture made smaller, not redrawn.

**Off its background.** The background is a flat navy, a little darker in the soft shadow under
her feet. A pixel is background if its colour lies on the way from that navy to the shadow's
darker navy (within `GROUND_TOL` of it), and the background is what a flood of such pixels from
the border of the picture reaches (`figure`). Above her waist (`WAIST_Y`) the background her hair,
her arms and her fingers shut in goes too: the gaps between her hanging locks, the triangle
between her forearm and upper arm, the space between her fingers. Below it, what looks like
background is not: the outer layer of her skirt is a thin gauze nearly the colour of the
background, and its faint outer line has gaps, so there the figure is closed over anything
narrower than about 16 pixels, which gives the hem its smooth edge back. The figure is then cut
one pixel wider all round, and that ring is painted in the colour of the outline beside it, so
she has her dark line all round on a white wallpaper as well.

**Into parts.** Each part is a polygon drawn along the picture's dark lines (the lists named
`P_...`). Her arms and legs are told apart from her dress by colour: the dress is a teal, bluer
and greener than it is red, and her skin, her hair and all their lines are warm. Where two parts
meet along one line (her forearm and her upper arm), the pixels the line runs through go to the
one in front. They are drawn in this order, back to front:

| Part | What it is | Where it turns or bends |
| --- | --- | --- |
| `leg_b` | the leg she kicks up behind her | its knee, under her skirt, (528, 992) |
| `leg_f` | the leg she stands on | her hip, under her skirt, (446, 900) |
| `body` | her neck, her shoulders and her dress | her waist, (462, 868); swells with her breath; the skirt swings and flares |
| `strand_l` | the locks that hang by her face on our left | bend from y = 500 down |
| `arm_r` | the arm whose hand rests on her skirt, from just below the shoulder | the shoulder, (550, 785) |
| `upper_l` | the upper arm of the peace sign | the shoulder, (392, 760) |
| `head` | her face, her hair and its bun, her ears and earrings | the top of her neck, (478, 722) |
| `strand_r` | the lock that hangs over her cheek on our right | bends from y = 650 down |
| `fore_l` | the forearm and the hand that makes the peace sign | the elbow, (372, 852) |

**What the parts covered** is painted in, so nothing is missing when they move: her neck up
under her chin, with its two lines; a round shoulder under the top of each arm, with a line
round it, so an arm turns in its socket; her bodice behind both arms, with the line down each of
its sides, and her skirt behind the hand that rests on it; the upper arm under the forearm, down
to the elbow, with its outline; and each leg up under her skirt. The colours come from the
pixels of the same part nearest by (`fill`, which uses `puppet_art.fill_in`). A part underneath
also goes on three pixels further under every part in front of it, and only the part on top has
a soft edge, so no gap opens where two parts meet. Laid where the picture has them, the parts
give the picture back (`--check`).

**The legs she walks on.** In the picture she stands on one leg and kicks the other up behind
her, and the leg kicked up would not do to stand on. So when she walks, dances on both feet, sits
or falls (`legs="stand"`), both of her legs are the one she stands on: carried on straight up
under her skirt by repeating one row of its shin below the shadow the hem casts on it
(`CLEAN_ROW`), so that there is no seam in it however her skirt flies up, and the same leg again
a little further back (`BACK_STEP`) and a little darker.

The floor is at y = 1111 (`FEET`), under the sole of the shoe she stands on; that point of every
frame is the anchor in `character.json`.

**The face.** At rest the picture's face is not touched. For each eye there are four other
states: half shut (the lid's lashes come down across the eye, and the lower part of the eye is
the picture's), shut (a curve that hangs down, with a flick of lashes at the outer corner), glad
(a curve that arches up: a happy squint) and squeezed (a ">" or a "<" of lashes, its point
towards her nose: straining). Each is the skin of her face carried on over the eye, with the
lashes drawn on it in their dark brown. A blink goes half shut, shut, half shut; a wink is her
left eye glad. The picture's mouth is a wide open smile; for the others (`"smile"`, `"small"`,
`"o"`, `"kiss"`, `"cry"`, and `"set"`, her teeth clenched) the mouth is painted out in her skin
and a new one painted there.

**Soft parts.** The hanging locks of her hair bend, and the hem of her skirt swings sideways and
flares out (`skirted`: below her waist each point is pushed more the further down it is; flared,
the skirt widens and its hem lifts). Springs drive the locks and the hem (`prepare`), so they
start late, swing past and settle after whatever she does.

**Things.** The hearts, the music notes and the sparkles are painted from shapes with the drawing
tools in `tools/chibi_art.py`, once each, with the picture's dark line, and put into frames as
parts.

**Fishing.** In the two fishing clips the app draws the rod, its line, the float and the catch,
from the clip's `"grip"` in `character.json`: where her fist is. The hand that makes the peace
sign is closed round the rod's handle: the two fingers it holds up are taken off along her
knuckles, and a line closes the hand there (`fist_l`). Those fingers hid the edge of her chin, and
the line along it came away with them, so her head has that line drawn in (`head_jaw`); and her
upper arm is without what was painted beside it under the forearm (`upper_fist`), which would
show as a thin flap when her elbow opens. A pose with `fist` draws these three parts instead of
the usual ones. `holding` turns the arm at the shoulder and the elbow so that the middle of her
fist (`FIST`) is on the clip's grip (`GRIPS`) whatever the rest of her does, so she can breathe,
sway and lean back while her fist stays where the app draws the rod. From the top of the project,
`python3 tools/fishing_preview.py characters/hana` draws the clips with the rod as the app will.

**Checks worth repeating after a change to the cutting.** The first frame of the idle clip,
drawn at the picture's full size, should be the picture: `--check` prints how many pixels inside
the figure differ from it by more than a rounding (none; the most any differs is 1 of 255), and
that every one is solid. And frames should look clean on a white, a bright green and a nearly
black ground (`--parts` saves her standing, walking, sitting and twirling on all three).

## The clips

| Clip | When the app shows it, and what is in it |
| --- | --- |
| `idle_10x6.webp` | About, at rest: standing as in the picture, one foot kicked up behind her. She breathes, blinks and swings her kicked-up foot; wags her peace sign with a wink; and tips her head to one side with a happy squint. It begins and ends as the picture itself. |
| `walk_10x2.webp` | Wandering: a quick little step after step to the left (the app turns her round for the other way). Each foot on the floor goes back under her exactly as fast as the app moves her, so it does not slide; her skirt swings, her free arm swings and her hair trails behind. |
| `sit_10x8.webp` | Resting, sat on the floor with her skirt spread round her and her feet peeping out at one side. She sways and hums a tune with her eyes happily shut while music notes float up; wags her peace sign with a wink; and looks about. |
| `sleep_10x4.webp` | Asleep where she sits, her head tipped over on to her hand, her eyes shut and smiling, breathing slowly. The app adds the Zs. |
| `dance_10x2.webp` | During all the built-in dance moves, which add their own body motion: a bounce on every beat, her peace sign pumped up on the beat, her head bobbing from side to side. Listed as **Peace Sign**. |
| `dance_twirl_10x8.webp` | **Twirl**, eight beats: she hops up on to both feet and spins round twice on the spot (turning like a card), her skirt flaring out and sparkles all round her; curtsies; and comes back up on one foot with a wink. |
| `dance_blown_kiss_10x8.webp` | **Blown Kiss**, eight beats: she sways from side to side; brings her hand to her lips for a kiss with her eyes shut; and throws it out to us with a wink, as hearts float up from her hand. |
| `dance_happy_hop_10x4.webp` | **Happy Hop**, four beats: four hops on the spot from one foot to the other, kicking the other up behind her, her skirt bouncing and music notes floating up. |
| `drag_8x1.webp` | Being carried: she dangles, her feet paddling, her free arm waving, her skirt and her hair swinging, her mouth a surprised "o". |
| `fall_6x1.webp` | Dropping through the air: her mouth wide open, her arms flung up, her legs apart, her skirt and her hair blown up round her. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite (the app draws the rod in her fist, its line, the float and the pond): standing as in the picture, one foot kicked up behind her and swinging slowly, the rod in the hand that made the peace sign, now a fist, and her other hand on her skirt. She breathes calmly and watches the float, her head tipped towards the water and her eyes lowered; blinks; looks up along the line for a moment, and back down. |
| `fish_reel_10x2.webp` | Fishing, reeling in a catch (the app draws the rod bent): braced on both feet, she leans back and pulls in small, quick tugs, her eyes squeezed shut and her teeth set, her other arm swinging back with each tug. |

Clip dances get no motion from the app, so the twirls and hops are in the frames. At the usual
120 BPM the eight-beat dances last four seconds.

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory. With every clip loaded at
once Hana takes about 109 MB; standing about, with only her idle clip, about 17 MB. Her three own
dances and her two fishing clips are saved at 75% of the size (the last number of each line in
`CLIPS`), and `character.json` gives each a `scale` that draws it back up to full size.

The sheets are saved as WebP with their colours a little lossy (`QUALITY`, 95 of 100) and how
see-through each pixel is exact. A painted picture does not pack well losslessly; like this the
pack is about 9.5 MB, for a difference that cannot be seen at the size it is shown.

`TARGET_HEIGHT` is how tall Hana standing still is on screen at 100%, in pixels (162, from the
top of her bun to her shoe); `character.json`'s `height` is worked out from it (163), a little
larger because the idle clip is a little taller than the picture when she tips her head. That is
about as tall as Lark (162).

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`peace_sign`, `twirl`, `blown_kiss`, `happy_hop`, `carried`, `falling`, `fish_hold`,
`fish_reel`). It is given the time in seconds and returns a pose: only what differs from `REST`,
which lists every setting with a comment. The ones used most:

- `x`, `y`, `lean`, `squash`, `width`: the whole of her, in units and degrees (`width` -1 turns
  her round; passing through 0 is a card turn).
- `sink`, `body`, `breath`: her body lowered over her legs (sat down at `SAT`), turned at the
  waist, and swollen with a breath.
- `head`, `head_x`, `head_y`: her head tipped about the top of her neck, and moved.
- `arm_l`, `fore`: the peace-sign arm turned at the shoulder, and its forearm at the elbow
  (below 0 the hand goes out and up). `arm_r`: the other arm, at the shoulder.
- `legs` (`"kick"` as in the picture, or `"stand"`: both legs to stand on), `leg_f`, `leg_b`
  (turned; positive is forward, to the left), `lift_f`, `lift_b` and `step_x` (both moved across).
- `strand_l`, `strand_r`, `skirt`, `flare`: added to what the springs give.
- `eyes` (`"open"`, `"half"`, `"shut"`, `"glad"`, `"wink"`, `"squeeze"`, or a pair, left eye
  first) and `mouth` (`"grin"` as in the picture, `"smile"`, `"small"`, `"o"`, `"kiss"`, `"cry"`,
  `"set"`).
- `fist`: her hand closed round a fishing rod (see Fishing, above); `holding(pose, at)` gives a
  pose the arm that puts her fist at `at`.
- `behind`, `before`: other things to draw, each made with `put(part, x, y, turn, size, how
  solid)`; `rising` makes one that floats up and fades.

"Left" and "right" are as we look at the picture. Distances are in the picture's units: standing,
Hana is 1056 tall, and the floor is at y = 1111. The clip must end as it began, because it loops.
`CLIPS` gives each clip its menu name, length, frames a second and pixel factor; to add a dance,
write another function and add a line whose key starts with `dance_`.

To change the cutting, change the polygons near the top of the script, and look at the result
with `--parts`. If the picture itself is replaced, every polygon and pivot has to be read off
the new one again.

`IDLE_TALL` has to match the height of the idle clip, because the app walks her at 0.55 of it a
second; if the idle clip is made taller, the script says so when it builds, and gives the number
to set, or her feet would seem to slip.
