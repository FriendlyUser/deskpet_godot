# How Pebble was made

Pebble is a plump, egg-shaped little penguin in slate blue-grey, with a tuft of three feathers
on top, very large glossy eyes in a white heart-shaped face, a small orange beak, and a chunky
red knitted scarf fastened at the front with a big stitched button. It carries a smooth stone
about (penguins give each other pebbles as presents, hence the name).

Pebble's look is a picture that the project's author made with an AI image generator:
`reference.jpg` in this folder. Pebble is a cut-out puppet of that picture. `make_frames.py`
takes the picture off its background, cuts it into parts, paints in what each part covered,
and then builds every frame of every clip by moving, turning and bending those parts, with the
tools in `tools/puppet_art.py`. Standing still (the first frame of the idle clip) Pebble is the
picture itself. What the picture does not have is painted by the script, in colours taken from
the picture: eyelids, the inside of the beak, and the things in its clips (its stone, a fish,
hearts, snow, a sleepy bubble). The little snow penguin of Snow Day is Pebble's own picture
turned white and made small.

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the animations can be changed and rebuilt.

| File | What it is |
| --- | --- |
| `reference.jpg` | The picture Pebble is made from (896 x 1200, on a navy background). |
| `make_frames.py` | Cuts the picture up, and builds every sprite sheet, its `.import` file, and `character.json`. |

As with the other picture buddies, each clip is a sprite sheet: one WebP picture holding a grid
of frames, ten across, read left to right and top to bottom. How long each frame is shown is
listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is a small
`.import` file that tells Godot to keep the picture as it is ("Keep File"): the app reads the
pictures itself, and a kept file is still there to read in an exported game.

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
python3 make_frames.py dance_fish_snack walk   # rebuilds only the clips named
python3 make_frames.py --showcase              # draws docs/pebble.png, its picture in the README
python3 make_frames.py --check                 # is Pebble standing still the picture? (numbers)
python3 make_frames.py --parts /tmp/pebble     # saves every cut-out part there, to look at
```

## From the picture to a puppet

Everything in the script is measured in the picture's own pixels ("units"), from its top-left
corner. Frames are saved at about a quarter of that size (`DENSITY`), so a frame is the picture
made smaller, not redrawn.

**Off its background.** The navy background, and the darker shadow on the floor under the feet
(the app draws its own shadow), are flooded in from the edges of the picture. Along the edge of
the figure each pixel is then made as see-through as its colour is close to the background's,
but only on the outside of the dark outline, and the background's colour is taken out of those
pixels. That leaves the outline whole and no rim of navy round it (`figure_alpha`).

**Into parts.** The scarf, the beak and the feet are told from the rest by colour (they are
warm, dark lines and all; the rest of Pebble is cool). The other cuts are polygons along the
picture's dark lines, read off the picture and listed near the top of the script. Each part
that lies on top of another takes the whole of its own outline with it, and the part beneath
is carried on under it, so that nothing shows through when it moves.

| Part | Turns about (units) | Painted in, where the picture hid it |
| --- | --- | --- |
| `head`: the head down to the middle of the scarf, with the face | the neck, (450, 620) | the top of the head behind the tuft, and its outline; its sides under the scarf |
| `tuft`: the three feathers | where they grow from, (462, 198) | |
| `body`: the egg below that, with the scarf's band on it | swells about its base, (455, 1050) | its sides behind the flippers (shading, feather strokes, a rim of light, the outline); its white front and the slate beside it behind the scarf's ends |
| `flipper_l`, `flipper_r` | the shoulders, (150, 612) and (790, 612) | a rounded shoulder each, under the scarf; the line of the left one's inner edge, which the picture leaves out |
| `foot_l`, `foot_r` | the ankles, (335, 1048) and (600, 1036) | a short leg each, up into the body |
| `band`: the scarf round the neck | with the body | (drawn again over the flippers' shoulders) |
| `knot`: the button and the loop it sits on | with the body | |
| `end_l`, `end_r`: the two hanging ends of the scarf | hang from the button, (278, 633) | each carried on up under the knot; the right one knitted in where the left one lay over it |
| `beak_upper`, `beak_lower` | hinged at the beak's corners | the inside of the mouth, and a tongue |

The floor is at y = 1106 (`FEET`); that point of every frame is the anchor in
`character.json`.

**The face.** At rest the picture's face is not touched. For each eye there are five other
states: half shut, shut (a curve that hangs down, with lashes), smiling (a curve that arches
up), screwed up tight, and with its lid lowered a little across the top (a calm look down, for
watching the float). Each is a patch of the white of the face with the eye painted out,
from the white round it, and a line drawn on it in the colour of the picture's lashes. A blink
goes half shut, shut, half shut; and whenever the eyes change between open and shut, one frame
with the lids half way is put between. To open, the lower half of the beak drops, hinged at
its corners, and the dark inside of the mouth is painted behind it.

**Soft parts.** The three feathers of the tuft are bent, each about the root, and the ends of
the scarf are bent sideways, more and more the further down, their tassels more again. Springs
drive them (`prepare`): the feathers trail behind the head's movements and are drawn out when
Pebble drops; the scarf's ends hang plumb when it leans and swing on after it stops; the tips
of the flippers bend behind a flap; the head and the flippers sink and bob when it lands. When
the scarf's ends fly up, the shadow they cast on the belly in the picture is covered with clean
white (`belly_lit`).

**Things.** The stone, the fish, the hearts, the snowflakes, the puffs and heap of snow, the
sleepy bubble, the "!" and the stars are painted from shapes with the drawing tools in
`tools/chibi_art.py`, once each, in the picture's colours and with its dark line, and put into
frames as parts.

**Checks worth repeating after a change to the cutting.** The first frame of the idle clip,
drawn at the picture's full size, should be the picture: inside the figure no pixel differs by
more than a few levels of 255 (`--check` prints the numbers). And frames should look clean on
a white, a bright green and a nearly black ground (`--parts` saves Pebble standing on all
three).

## The clips

| Clip | When the app shows it, and what is in it |
| --- | --- |
| `idle_10x8.webp` | Standing about. It breathes (the body swells, the head rides on it), the tuft and the ends of the scarf stir, it blinks; it tips its head to one side, crouches and hops twice for joy with its flippers out, and tips its head the other way, curious, lifting a flipper. It begins and ends as the picture itself. |
| `walk_10x1.webp` | Wandering: a waddle to the right (the app turns it round for the other way). It rocks from foot to foot; each foot stays flat and still on the floor while the other is lifted and brought on, flippers out for balance. |
| `sit_10x8.webp` | Sitting, feet out in front, with its stone: it holds it against its belly, lifts it up beside its head to admire it (it twinkles), brings it back and polishes it on its belly, and wriggles its feet, pleased. |
| `sleep_10x4.webp` | Asleep sitting up, hugging its stone, eyes shut, its head sunk into its scarf and nodding as it breathes, a sleepy bubble swelling and shrinking at its beak. The app adds the Zs. |
| `dance_10x2.webp` | During all the built-in dance moves, which add their own body motion: a hop on every beat (a crouch, a stretch, a squash on landing) with its flippers flapping up and a happy face. Listed as **Flipper Flap**. |
| `dance_belly_slide_10x8.webp` | **Belly Slide**, eight beats: a crouch and a wiggle, a hop and a flop down, a long slide with snow spraying behind, a spin round (it turns like a card), a slide back, and up again, ta-da! |
| `dance_fish_snack_10x8.webp` | **Fish Snack**, eight beats: a fish is tossed in from the right; Pebble spots it ("!"), opens wide, hops and catches it, gulps it down, and is very happy about it: hearts, a wiggle and a pat on its belly. |
| `dance_snow_day_10x12.webp` | **Snow Day**, ten seconds: snow starts to fall; Pebble looks up, hops twice to catch a flake in its beak, looks down its beak at a big one that lands there and sneezes it off, pats a heap of snow into a little snow penguin with a scarf of its own, cuddles up to it and pats its head, and waves goodbye as it goes in a puff of glittering snow. |
| `drag_8x1.webp` | Being carried: eyes screwed shut, beak open ("eek!"), flippers flapping, feet paddling. |
| `fall_6x1.webp` | Dropping through the air: flippers up and fluttering, beak open, feet dangling, the ends of the scarf blown out sideways and rippling, the tuft streaming up. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite. The app draws the rod, its line and float, the pond and the catch; Pebble holds the rod in its right flipper, which hangs at its side with its tip on the clip's `grip` in every frame. It breathes slowly, its head tipped towards the water and its lids a little lowered, watching the float; the tuft and the ends of the scarf stir in the breeze, and it blinks. |
| `fish_reel_10x2.webp` | Reeling in a catch: leaning back, eyes screwed up and beak open with the effort, the left flipper out for balance and the right foot braced, it tugs twice a loop. The right flipper holds the rod at the clip's `grip` all the while, a little higher and nearer its middle than while it waits. |

Clip dances get no motion from the app, so the hops are in the frames. At the usual 120 BPM the
eight-beat dances last four seconds.

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory. With every clip loaded
at once Pebble takes about 140 MB; standing about, with only its idle clip, about 25 MB. Its
three own dances and its two fishing clips are saved at 65% to 75% of the size (the last number
of each line in `CLIPS`), and `character.json` gives each a `scale` that draws it back up to
full size.

The sheets are saved as WebP with their colours a little lossy (`QUALITY`, 95 of 100) and how
see-through each pixel is exact. A painted picture does not pack well losslessly: the pack
would be 21 MB on disk that way, and is about 9 MB like this, for a difference that cannot be
seen at the size it is shown.

`TARGET_HEIGHT` is how tall Pebble standing still is on screen at 100%, in pixels (144, tuft
and all); `character.json`'s `height` is worked out from it, and comes out larger because the
idle clip has hops in it.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `belly_slide`, `fish_snack`, `snow_day`, `carried`, `falling`, `fishing`, `reeling`).
It is given the time in seconds and returns a pose: only what differs from `BASE`, which lists
every setting with a comment. The ones used most:

- `x`, `y`, `lean`, `squash`, `width`: the whole of it, in units and degrees (`width` -1 turns
  it round; passing through 0 is a card turn). `pivot` is what it leans about: its feet,
  unless given.
- `breath`, `head`, `nod`: the body swollen with a breath; the head tipped about the neck, and
  sunk into the scarf.
- `eyes` (`"open"`, `"half"`, `"closed"`, `"happy"`, `"squint"`, `"low"`, or a pair, left eye
  first) and `beak` (open, 0 to 1).
- `flipper_l`, `flipper_r`: degrees out and up from where they hang (negative: in, over the
  belly). `front_l` brings the left one in front of the scarf's ends, to hold something there.
- `grip_r`: a point of the scene where the right flipper's hand (`HAND_R`, a little way up from
  its tip) is held, whatever the rest of it does: `reach()` turns the flipper to point there and
  slides its shoulder, under the scarf, by the little that is left over. The fishing clips hold
  the rod so, at `HOLD_GRIP` and `REEL_GRIP`; `POINTS` saves those in `character.json` as each
  clip's `grip`, and the app draws the rod from there.
- `foot_l`, `foot_r`: each moved (across, down) and turned. `feet_follow` for when it is in
  the air or lying down; `feet_front` for sitting.
- `tuft`, `tuft_long`, `scarf`, `tassels`, `scarf_turn`, `ripple`: added to what the springs
  give. `hang` 0 stops the ends hanging plumb (lying down, in the air); `still` 1 stops the
  springs altogether.
- `behind`, `between`, `before`, `in_beak`: other things to draw, each made with `put(part, x,
  y, turn, size, how solid)`, or a function that is given where Pebble's parts are (`held`
  uses that to keep the stone in its flipper).

"Left" and "right" are as we look at the picture. Distances are in the picture's units: Pebble
is 1056 tall with its tuft and 790 wide, and the floor is at y = 1106. The clip must end as it began,
because it loops. `CLIPS` gives each clip its menu name, length, frames a second and pixel
factor; to add a dance, write another function and add a line whose key starts with `dance_`.

To change the cutting, change the polygons near the top of the script, and look at the result
with `--parts`. If the picture itself is replaced, every polygon and pivot has to be read off
the new one again.

`WALK_SPEED` has to match how fast the app moves a walking buddy (0.55 of the idle clip's
height a second); if the idle clip's hops are made higher, work it out again as the comment
there says, or the feet will seem to slip.
