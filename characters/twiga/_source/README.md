# How Twiga was made

Twiga is a baby giraffe ("twiga" is the Swahili word for giraffe). She is yellow with brown
patches, with two little ossicones topped with brown knobs, a fluffy orange-brown mane and
forelock, pink-lined ears and a small pink flower by her left ossicone (on the right as we look
at her), big glossy dark eyes, rosy cheeks, a cream muzzle with a small smile, a cream belly,
and a thin tail with a brown tuft. In her picture she sits upright like a toddler, turned to the
right, her hind legs stretched out in front of her, holding a leafy green twig in both front
hooves.

Twiga's look is a picture supplied by the project's owner: `reference.webp` in this folder (the
left half of one picture of two new buddies side by side; Kibo, the baby gorilla, is the other
half). Twiga is a cut-out puppet of that picture, made the same way as Biscuit. `make_frames.py`
takes the picture off its paper, cuts it into parts, paints in what each part covered, and then
builds every frame of every clip by moving, turning and bending those parts, with the tools in
`tools/puppet_art.py`. Sitting still (the first frame of the idle clip) Twiga is the picture
itself. What the picture does not have is painted by the script, in colours taken from the
picture: eyelids, an open mouth in a few shapes, the legs she stands on to walk, the fur where
her legs were when she stands or folds them under her, and the things in her clips (leaves,
hearts, music notes, a twinkle, puffs of dust).

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the animations can be changed and rebuilt.

| File | What it is |
| --- | --- |
| `reference.webp` | The picture Twiga is made from (723 x 720, on near-white paper). |
| `make_frames.py` | Cuts the picture up, and builds every sprite sheet, its `.import` file, and `character.json`. |

As with the other picture buddies, each clip is a sprite sheet: one WebP picture holding a grid
of frames, ten across, read left to right and top to bottom. How long each frame is shown is
listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is a small
`.import` file that tells Godot to keep the picture as it is ("Keep File"): the app reads the
pictures itself, and a kept file is still there to read in an exported game.

**Twiga looks to the right**, as most buddies do, so her pack says `"facing": "right"`, and the
app mirrors her frames when she walks to the left. In this script "forward" is to the right.

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about three minutes and overwrites the sheets and `character.json` in the
folder above. Then right-click the mate and choose **Character > Reload characters** (or run
the character preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives
the same files.

```bash
python3 make_frames.py dance_leaf_twirl walk   # rebuilds only the clips named
# ... such as her fishing clips:
python3 make_frames.py fish_hold fish_reel fish_stow fish_unstow fish_walk
python3 make_frames.py --showcase              # draws docs/twiga.png, her picture in the README
python3 make_frames.py --showcase FILE         # ... or into FILE
python3 make_frames.py --check                 # is Twiga sitting still the picture? (numbers)
python3 make_frames.py --parts /tmp/twiga      # saves every cut-out part there, to look at
```

## From the picture to a puppet

Everything in the script is measured in the picture's own pixels ("units"), from its top-left
corner. Frames are saved at a little over a third of that size (`DENSITY`), so a frame is the
picture made smaller, not redrawn.

**Off its paper.** A strong dark line goes all the way round Twiga, so the paper is what a flood
of "nearly white" from the border of the picture reaches (`figure_alpha`). The flood goes pixel
by pixel, not over a blur, so that it gets into the narrow slits of paper between the leaves of
the twig, and it is let rise a little above white (`PAPER`), so that the faint warm wash the
paper has right beside the line goes too; one pinhole of paper between two leaves is reached
from a seed of its own (`HOLES`). The white glints in her eyes are inside their dark rings, out
of its reach. Along the edge each pixel is then made as see-through as it is close to white,
measured against the colour it runs up to, and the white is taken out of those pixels, so no
pale rim is left on a dark desktop.

**Into parts.** The twig is found by its green (nothing else in her is green) and the dark line
round its leaves; off the front of her chest, all of it is the twig. The hooves she holds it
with are ovals round their outlines, with the little shadow they cast on her belly and a row of
the belly's cream round that. The forelock is what lies inside its own outline, found by flooding
from its middle and then following the dark of that outline all the way round, so it takes none
of the head's yellow round it and none of the flower. The other cuts are polygons along the
picture's dark lines, read off the picture and listed in the script. Each part that lies on top
of another takes the whole of its own outline with it, and the parts beneath are carried on under
it, so that nothing shows through when it moves. Where a part lies over a body painted right up
to its edge (the head and the left ear over the neck and mane, the twig and the hooves over the
chest and belly, the body over the far thigh), it keeps a hard edge there, so that no thread of
its outline is left behind when it moves. Its outermost row, though, where that is the body's own
fur (beside the line of the head and the ear, and the cream round the hooves' shadow), lies softly
over the picture's own pixels, as edges do everywhere else, so that no thread of paint shows
along it when she breathes. A few lines belong to the body, not to the leg that touches them, and
stay with it: the top of the chest's line under the right knee, the shade on the belly under that
knee, and the belly's line where the far hind leg's bottom line runs into it.

| Part | Turns about (units) | Painted in, where the picture hid it |
| --- | --- | --- |
| `head`: the head, with the ossicones and the flower | the top of the neck, (330, 340) | its top under the forelock, with its line (`SCALP`: from the left ossicone's edge across the top of the head and up the right ossicone's edge; above it, between the ossicones, is sky); the fur under each eye and each brow |
| `tuft`: the forelock | where it grows from, (345, 150) | |
| `ear_l`, `ear_r` | where they join the head, (252, 186) and (458, 150) | each carried on behind the head, but only below the line of its top edge, with that line (so when an ear flops, nothing but the ear shows past the head) |
| `torso`: the neck, the mane and the body | swells about its base, (330, 655); the neck bends above y = 480 | the neck up under the head and the mane up under the head and the left ear, only as far as their own edges would go (the front of the neck straight on up under the jaw, the outside of the mane on up behind the ear), with their lines, and the mane behind the ear with the light the mane has just inside its outline; the chest and belly behind the front legs, the twig and the hooves, out to the front edge of the neck and chest, with its line (carried on from the picture's line above the leaves to where it shows again below the right front leg), and under the hooves from the belly's cream just round them; the belly under the near hind leg, down to an outline of its own, with the haunch's two big spots that the leg's cut runs through carried on whole |
| `torso_up`: the same, for when she stands or folds her legs, and when the legs she sits on swing far (being carried, and falling) | as `torso` | the near hind leg gone altogether: the haunch's yellow fur where it was, with its two big spots whole and two more of its spots carried on, rounding off into the belly's cream in front of it; where the leg ran into the haunch, the picture's own fur fading into that; and an outline where the far hind leg lay against the belly, where the body stops (none of that leg's fur or line goes with it) |
| `tail` | where it comes out from behind the body, (190, 598) | its root, behind the body |
| `arm_l`, `arm_r`: the front legs | the shoulders, (284, 492) and (440, 482) | the left one under its hoof; the right one under its hoof and up under the leaves to the round top of its knee, with its outline carried on round it (so with the twig lifted it is a folded leg, not a cut-off one) |
| `hoof_l`, `hoof_r`: the front hooves | with their legs | |
| `twig` | where the hooves grip it, (379, 512) | its stem, behind the hooves |
| `leg_near`, `leg_far`: the hind legs she sits on | their hips, (266, 606) and (436, 592) | the far one's thigh, round about its hip (`THIGH_FAR`), carried on under the body with its outline, so that however it turns nothing but that round top shows; where that round top meets the leg's own top and bottom lines it stops at their outer edge and its outline runs into theirs (`FAR_TOP`, `FAR_BOTTOM`). When they swing far, the near one (`leg_near_loose`) has plain fur where it fades in, not its share of the haunch's spots |
| `stand_leg_near`, `stand_leg_far`: the legs she stands on | their hips | painted (see below) |

The left front leg and the near hind leg run into the body with no line. Each fades in from that
cut over a few pixels (`JOINT`), and the body keeps the picture's own pixels under the fade, so
with everything in its place the picture is exact, and when the leg moves its joint stays put.

The floor is at y = 661 (`FEET`); that point of every frame is the anchor in `character.json`.

**The face.** At rest the picture's face is not touched. For each eye there are four other
states: half shut, shut (a curve that hangs down, with a lash at the corner), smiling (a curve
that arches up) and screwed up tight. Each is the fur of the face carried on over the eye, with
a line drawn on it in the colour of the eye's own dark ring. A blink goes half shut, shut, half
shut; and whenever the eyes change between open and shut, one frame with the lids half way is
put between. The brows are parts of their own, so that they can lift and tip. The picture's
mouth is a small closed smile; for the others (`"o"`, `"open"`, `"yawn"`, `"grin"` and a worried
`"wobble"`) the smile is taken out of the muzzle and a new mouth painted there, with a pink
tongue.

**Soft parts.** The ears bend over in their outer part, the forelock sways, and the tail swishes
from its root (`flopped`). Springs drive them (`prepare`): the ears fly up when Twiga drops and
flop out when she lands, and trail when she runs or tips her head; the tail swishes after her;
the head sinks and bobs on landing.

**The long neck.** The body above y = 480 can be pulled out of shape (`necked`): the middle of
the neck curves over by `bend` units at its top and the neck grows `stretch` units longer, and
the head (with everything above the top of the neck) goes with that top, turned as the neck is
there. So she can sway her neck from side to side, stretch it up for a leaf, and curl it down to
sleep.

**Up on her legs, and with them folded.** The picture shows Twiga sitting. To walk, she gets up
on her hind legs, like a toddler (`stand`): her body rises (`RISE`), the hind legs she sat on
go, the body without them (`torso_up`) takes the place of the one with them, and two legs she
stands on come out from under her, painted in the picture's yellow with its line, a spot or two
and a brown hoof, the far one smaller in shade. They change over in one frame as she starts to
get up (`STAND_SWITCH`), with nothing see-through between: until then her body stays on the
floor, and the legs she stands on come out bent under her, so she never hangs in the air on the
legs she sits on (`risen`). The line round each standing hoof's sole is on the floor, as low as
she is when she sits. A standing leg leans from its hip so that its hoof goes across, and slides
up into her body (where its top is hidden) to lift its hoof or when her body sinks, so its hoof
keeps its shape and its sole stays flat. To rest (`fold`), she sits with her hind legs folded
under her as giraffes do: the body without its near hind leg, and the far one tucked in so that
only its hoof shows; and she sits 8 units lower, on the floor (with no legs stretched out under
her she would sit a little above it).

**The twig.** Both front hooves move together (`hands`), each front leg swinging from its
shoulder and drawn out or in along its length, and the twig goes with them and turns. The
hooves are drawn over the twig and the twig over the legs, as in the picture. When she holds it
up to her mouth (`twig_front`), the twig and her hooves are drawn in front of her face; it goes
in front, and back again, only while the two are apart, so nothing jumps. To fish she puts it
away, out of sight behind her head (see the clips, below). For that the twig is cut once more on
its own (`twig_loose`), with its stem painted in whole where her hooves and her left front leg
had it, and her front legs and hooves are cut without the bits of its stem they have
(`arm_l_bare` and the others), which the twig covers when she holds it. Wherever the twig on its
own shows past her bare hooves, it is the picture's own twig, with a hard edge where it lies over
her, and the bare hooves do not reach over it: so held in its place it looks just as in the
picture, and she changes over to it while she sits still. Where her front legs were carried on
under the twig, the bare ones take the colours of the leg beside them, so no thread of the twig's
outline is left on them once it has gone. Past their dark outlines the bare hooves carry the
belly's cream round them, and the little shadow they cast on it, and the bare left front leg the
belly's cream along its top: resting on her belly, that is the belly itself. When she lifts her
hooves high off her belly (to flick the twig away), it fades out (`off_belly`, `BELLY_RIMS`), as
much of each pixel as it is pale, so no pale rim goes with them over her chest.

**Things.** The leaves, the hearts, the music notes, the twinkle and the puffs of dust are
painted from shapes with the drawing tools in `tools/chibi_art.py`, once each, in the picture's
colours (the leaves in the twig's greens, with its olive line) and with its dark line, and put
into frames as parts.

**Checks worth repeating after a change to the cutting.** The first frame of the idle clip,
drawn at the picture's full size, should be the picture: inside the figure no pixel differs by
more than a few levels of 255, and its edge is exactly as see-through as the figure's own
(`--check` prints the numbers; now 3 of 255, and 0.002). And frames should look clean on a
white, a bright green and a nearly black ground (`--parts` saves Twiga sitting, standing and
with her legs folded on all three).

## The clips

| Clip | When the app shows it, and what is in it |
| --- | --- |
| `idle_10x8.webp` | About, at rest: sitting as in the picture. She breathes, blinks and swishes her tail; flicks an ear; tips her head to look at her twig and sniffs a leaf, pleased; wriggles her hind hooves; and looks about the other way with an ear cocked. It begins and ends as the picture itself. |
| `walk_10x2.webp` | Wandering: up on her hind legs, a toddle to the right (the app turns her round for the other way), her twig held to her chest. Each hoof is still on the floor while it carries her over it; her body bobs and rocks a little and her tail swings. |
| `sit_10x8.webp` | Resting, her legs folded under her. She bends her neck down to the twig she holds up to her mouth, takes the tip of its top leaf between her lips and nibbles at it, munching happily; then yawns hugely, looks to the side and flicks an ear. |
| `sleep_10x4.webp` | Asleep, still sitting up, her legs folded under her and her head bowed low, her ears gone soft, breathing slowly; an ear twitches as she dreams. The app adds the Zs. |
| `dance_10x2.webp` | During all the built-in dance moves, which add their own body motion: sat up, bobbing, waving her twig from side to side and kicking her hooves, with a happy grin. Listed as **Happy Hooves**. |
| `dance_leaf_twirl_10x8.webp` | **Leaf Twirl**, eight beats: she gets up on her hind legs, holds her twig up and twirls round twice on the spot (turning like a card), and leaves fly off it and flutter down round her; a little bow, and she plops down to sit again in a puff of dust. |
| `dance_neck_sway_10x8.webp` | **Neck Sway**, eight beats: her long neck sways from side to side on the beat like a reed in the wind, her twig swaying the other way, her eyes shut happily, her hooves bouncing, and music notes float up. |
| `dance_treetop_snack_10x8.webp` | **Treetop Snack**, eight beats: a leaf comes drifting down from high above, past the side of her face; she spots it, stretches her long neck up, and as it comes level with her mouth it swings in and she snaps it up; she munches it up, gulps, and is delighted: hearts, a bounce and a kick. |
| `drag_8x1.webp` | Being carried: she hangs there, her hind legs dangling and paddling, her ears and tail drooping, a worried face, holding on to her twig. |
| `fall_6x1.webp` | Dropping through the air: her ears flung up, her forelock blown back, her tail up behind her, her hind legs kicked up, her hooves up with her twig, and her mouth open wide in surprise. |
| `fish_stow_10x3.webp` | Played once as she sits down to fish: she tucks her twig away behind her head. She looks up, dips the twig and flicks it up past her chin; its leaves pop up over her forelock, between her ossicones, and stand there a moment, then sink down out of sight behind her head, and she winks. Then she lowers her head and brings her hooves to where the rod will be. It begins as the picture itself and ends as the first frame of `fish_hold`. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite: sitting as in the picture, her twig put away and the rod in her front hooves, she watches the float on the water, her head tipped forward a little. She breathes slowly, blinks twice, flicks an ear and swishes her tail. The app also shows it with no rod while she picks up her catch, her hooves empty. |
| `fish_reel_10x2.webp` | Fishing, reeling in a catch: she leans back with her eyes screwed up, her brows down and her mouth set, and pulls in little tugs, two to a turn of the clip. Her twig is put away. |
| `fish_walk_10x2.webp` | Walking to her catch and back while her twig is put away: the same toddle as `walk`, with the same steps, her front hooves free, a little lower, and swinging with her steps. |
| `fish_unstow_10x3.webp` | Played once when she has done fishing: she takes her twig out again, `fish_stow` played backwards. She winks and lifts her hooves up under her chin; the twig's leaves rise up over her forelock from behind her head, then the twig drops down behind her head into her hooves, and she brings it down to her chest. It begins as the first frame of `fish_hold` and ends as the picture itself. |

Clip dances get no motion from the app, so the twirls and bounces are in the frames. At the
usual 120 BPM the eight-beat dances last four seconds.

The app draws the fishing rod, its line and float, the pond and the catch itself, the same for
every buddy: the rod runs from the clip's `"grip"` in `character.json` (where her hooves hold
it, in the frames' own pixels, like the anchor) forward and up over her, with a fist in the
colour of the picture there over its handle. So in `fish_hold` and `fish_reel` her front hooves
are on the grip in every frame, together, the left one just behind it and the right one just
ahead (`on_rod` puts them there, whatever her body does). `FISH_HOLD` and `FISH_REEL` are the
grips, in units; `POINTS` passes them to the build. She holds the rod at about a quarter of her
height up from the floor, at the bottom of her chest: with her long neck that is where her front
hooves reach without her folded right front leg being squashed flat. While she reels she grips
it a little higher and nearer her body, and leans back.

Her head is right above her hooves, so the rod would cross her face if it were held too steeply.
In `fish_hold` (she waits with it at 35 degrees above level) it would run over her right eye from
about 67 degrees, and over her nose and mouth as well from about 77. In `fish_reel` (she reels
with it at 60 to 64, leaning back) it would run over her right eye from about 84. The app asks for
steeper angles at times: up to 88 degrees to land a catch (in `fish_reel`); 70 to 80 in `fish_hold`
to watch the catch come to rest, to stand at the pond when she could not get to it, to take the rod
up again and to start a cast; and 118 for a cast's quick swing back. But it never draws the rod
steeper than the angle that keeps it clear of her face (`faces` in `character.json`): about 64
degrees in `fish_hold` and 75 in `fish_reel`. So her rod does not swing back in a cast, and rises
only a little as she lands a catch. A grip further forward would not help: to hold the rod out in
front of her muzzle, her hooves would have to reach about 100 units further, more than the length of
her front legs.

**Putting the twig away.** Her front legs are short and cannot reach round her body, but her
head is big and is drawn over everything else, so that is where the twig goes: she tucks it away
behind her head. In `fish_stow` she looks up, her head tipped back and her brows up, dips the twig
a little and flicks it up with both front hooves (`flick`), so that it sweeps back as it goes.
Her hooves let go of it under her chin at the quickest of the flick (`LET_GO`), and it flies on
up behind her head as fast as they flicked it, slowing to a stop with its top leaves standing up
over her forelock, between her ossicones (`PEAK_AT`). Her head, ears and forelock are drawn over
it, so it is plainly behind her head. Then it sinks down until her head hides it whole
(`AWAY_AT`), and she winks. Her eyes stay open as she flicks it: shut happily, with the twig at
her mouth (as she nibbles it in `sit`), she would seem to eat it. From the moment her hooves let
go of it, it goes with her head (`twig_at`, a matrix from her head), so it stays hidden however
she moves her head; once it is hidden it is not drawn at all, so no clip in which it is away can
show any of it. `fish_unstow` is `fish_stow` played backwards, so the twig comes out from the
same place: she winks, its leaves rise up over her forelock, and it drops down behind her head
into her hooves, under her chin.

The app changes from one clip to the next with no cross-fade, so they meet exactly: `fish_stow`
begins as the picture itself (the first frame of `idle`) and ends as the first frame of
`fish_hold`, and `fish_unstow` goes the other way. Both are played once (`ONCE` in the script;
`character.json` says `"loop": false` for them), so their springs do not run on from the end round
to the start, and each holds its last pose for its last frames, which the app holds until it
changes clip. `fish_walk` is `walk` with her hooves free, the same steps at the same speed.

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory: her idle clip all the
time, and each other clip from when it is first shown until a while after it was last shown.
With every clip loaded at once Twiga takes about 114 MB (her five fishing clips about 14 MB of
it); sitting about, with only her idle clip, about 15 MB. While she waits for a bite she has
`fish_hold` (about 4 MB) as well, and each of the other fishing clips only around the time it is
shown: `fish_stow` and `fish_unstow` about 3 MB each, `fish_walk` about 2 MB and `fish_reel`
about 1 MB. Her three own dances and her fishing clips but `fish_walk` are saved at 75% of the
size (the last number of each line in `CLIPS`), and `character.json` gives each a `scale` that
draws it back up to full size; `fish_walk` is saved at full size, as `walk` is.

The sheets are saved as WebP with their colours a little lossy (`QUALITY`, 95 of 100) and how
see-through each pixel is exact. A painted picture does not pack well losslessly; like this the
pack is about 8 MB, for a difference that cannot be seen at the size it is shown.

`TARGET_HEIGHT` is how tall Twiga sitting still is on screen at 100%, in pixels (148, ossicones
and all); `character.json`'s `height` is worked out from it (152), and comes out a little larger
because the idle clip is a little taller than the picture when she tips her head. It is chosen
for how tall she is up on her legs, not only sitting: sitting she is a little taller than Kibo
(146), and up on her legs to walk she is about 169 pixels tall, about as tall as Rowan (168).
(At 155 she stood about 182 tall, taller than most of the others.)

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `resting`, `asleep`,
`happy_hooves`, `leaf_twirl`, `neck_sway`, `treetop_snack`, `carried`, `falling`, `fish_hold`,
`fish_reel`, `fish_stow`, `fish_unstow`, `fish_walk`). It is given
the time in seconds and returns a pose: only what differs from `BASE`, which lists every setting
with a comment. The ones used most:

- `x`, `y`, `lean`, `squash`, `width`: the whole of her, in units and degrees (`width` -1 turns
  her round; passing through 0 is a card turn). `pivot` is what she leans about: her feet,
  unless given.
- `stand` (0 sitting, 1 up on her hind legs), `sink` (up on her legs, her body lowered with her
  knees giving) and `fold` (1: her hind legs folded under her).
- `bend`, `stretch`: the neck curved over at its top (units, to the right) and made longer.
- `breath`, `head`, `nod`: the body swollen with a breath; the head tipped about the top of the
  neck, and sunk.
- `eyes` (`"open"`, `"half"`, `"closed"`, `"happy"`, `"squint"`, or a pair, left eye first),
  `brow_l`, `brow_r` (moved across and down, and turned) and `mouth` (`"smile"` as in the picture,
  `"o"`, `"open"`, `"yawn"`, `"grin"`, `"wobble"`).
- `ear_l`, `ear_r`, `tuft`, `tail`, `curl`: added to what the springs give (positive ears flop
  down). `still` 1 stops the springs altogether.
- `hands`: both front hooves moved across and down, and the twig turned, in units and degrees;
  `hoof_l`, `hoof_r` move one hoof on its own. `twig` 0 leaves the twig out, and `twig_front` 1
  draws it (and her hooves) in front of her face. With `twig` 0, `twig_at` draws the twig on its
  own all the same, where a matrix from her head puts it (as she puts it away: see `fish_stow`),
  and `off_belly` 1 fades out the rim of her belly's cream that her bare hooves carry, for when
  she lifts them high.
- `leg_near`, `leg_far`: the hind legs she sits on, moved and turned about their hips (`loose`
  1 draws the body without them behind them, for when they swing far);
  `step_near`, `step_far`: the legs she stands on, each hoof carried across and lifted.
- `behind`, `before`: other things to draw, each made with `put(part, x, y, turn, size, how
  solid)`, or a function that is given where Twiga's parts are (the leaf in her mouth in Treetop
  Snack uses that).

"Left" and "right" are as we look at the picture. Distances are in the picture's units: sitting,
Twiga is 632 tall and 424 wide, tail and all, and the floor is at y = 661. The clip must end as
it began, because it loops (all but those in `ONCE`, which are played once: each must reach its
last pose a frame or two before its end). `CLIPS` gives each clip its menu name, length, frames a
second and pixel factor; to add a dance, write another function and add a line whose key starts
with `dance_`.

To change the cutting, change the polygons near the top of the script, and look at the result
with `--parts`. If the picture itself is replaced, every polygon and pivot has to be read off
the new one again.

`WALK_SPEED` has to match how fast the app moves a walking buddy (0.55 of the idle clip's
height a second); if the idle clip is made taller, the script says so when it builds, and gives
the number to set, or her hooves would seem to slip.
