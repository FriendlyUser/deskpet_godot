# How Mochi was made

Mochi is a calico cat: a big round cream head with a brown patch over one ear and a tan patch
over the other, a cream stripe down the middle, pointed ears with pink insides, huge glossy
brown eyes, a little pink nose and a "w" of a mouth, pink blushes, a lavender knitted scarf
with its end hanging from a knot, two front paws resting on a round cream tummy, patches of tan
and brown on its sides, and two hind paws held out in front of it with pink toe beans and a
heart on each. In its picture it sits facing us.

Mochi's look is a picture that the project's author made with an AI image generator:
`reference.webp` in this folder. Mochi is a cut-out puppet of that picture. `make_frames.py`
takes the picture off its white paper, cuts it into parts, paints in what each part covered,
and then builds every frame of every clip by moving, turning and bending those parts, with the
tools in `tools/puppet_art.py`. Sitting still (the first frame of the idle clip) Mochi is the
picture itself. What the picture does not have is painted by the script, in colours taken from
the picture: eyelids, an open mouth, its front paws held up high, its tail (which is behind it
in the picture, out of sight), and the things in its clips (a ball of yarn, gold coins, music
notes, hearts, stars, dust).

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the animations can be changed and rebuilt.

| File | What it is |
| --- | --- |
| `reference.webp` | The picture Mochi is made from (1024 x 1024, on white paper). |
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

It takes about three minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_yarn_ball walk   # rebuilds only the clips named
python3 make_frames.py --showcase             # draws docs/mochi.png, its picture in the README
python3 make_frames.py --check                # is Mochi sitting still the picture? (numbers)
python3 make_frames.py --parts /tmp/mochi     # saves every cut-out part there, to look at
```

## From the picture to a puppet

Everything in the script is measured in the picture's own pixels ("units"), from its top-left
corner. Frames are saved at under a third of that size (`DENSITY`), so a frame is the picture made
smaller, not redrawn.

**Off its paper.** The paper is white, and Mochi's fur is a cream only a little darker than it;
but a dark line runs all the way round Mochi, unbroken, so a flood from the border through
everything nearly white takes the paper away and stops at that line (`figure_alpha`). Where the
strands of the scarf's fringe touch, they shut in a few pockets of paper; every pocket of white
inside the line is taken away too, but for the highlights in the eyes. Along the edge each
pixel is then made as see-through as it is close to white, measured against the line's own
colour beside it, and the white is taken out of those pixels, so no pale rim is left on a dark
desktop.

**Into parts.** The scarf is told from everything else by its colour (nothing else in the
picture is that lilac), and each hind paw by the line that runs right round it. The other cuts
are polygons along the picture's dark lines, read off the picture and listed in the script. Each
part that lies on top of another takes the whole of its own outline with it, and a little more,
and the part beneath is carried on under it, so that nothing shows through, and no ghost of a
line is left behind, when it moves.

| Part | Turns about (units) | Painted in, where the picture hid it |
| --- | --- | --- |
| `head`: the head, with the face | the neck, (514, 560) | the line of its top under each ear, with the patch's colour inside it; its chin under the scarf, with its outline each side |
| `ear_l`, `ear_r` | bend from the line across their base | (they grow out of the head with no line between, so they bend, and their base never moves) |
| `band`: the scarf round its neck, with the knot | with the body | |
| `end`: the end of the scarf | hangs from the knot, (712, 586) | its top, up under the knot |
| `body`: the tummy, the sides and the patches on them | swells about its base, (514, 900) | its top under the scarf; its right side under the end of the scarf, with its outline; the tummy under each front paw; its bottom edge behind each hind paw, with its line |
| `belly_l`, `belly_r`: the tummy with no shadow under a front paw | with the body | laid over the body as a paw is lifted away |
| `arm_l`, `arm_r`: the front paws on the tummy | swing from the shoulders, (322, 640) and (700, 640) | |
| `forearm_l`, `forearm_r`, `palm_l`, `palm_r`: a front paw held up | the shoulders, (318, 652) and (710, 652) | all of it: a forearm in the fur's colours with the picture's line down its sides, and on top the sole of the hind paw below it, made smaller, toe beans and all |
| `foot_l`, `foot_r`: the hind paws | the heels, (352, 860) and (676, 860) | |
| `tail` | its root, (318, 836), behind the body | all of it (see below) |

The floor is at y = 921 (`FEET`), under the hind paws; that point of every frame is the anchor
in `character.json`.

**The face.** At rest the picture's face is not touched. For each eye there are four other
states: half shut, shut (a curve that hangs down), smiling (a curve that arches up) and screwed
up tight. Each is the fur of the face carried on over the eye (its blush too, where it comes
near), with a line drawn on it in the colour of the eye's own outline. A blink goes half shut,
shut, half shut; and whenever the eyes change between open and shut, one frame with the lids
half way is put between. The open mouth is painted under the "w" of its mouth, which stays as
it is: a dark opening hanging from between its two curves, with a pink tongue in it when it is
wide (`mouth`, 0 to 1).

**The ears.** A cat's ears grow out of its head with no line between them, so here each ear is
cut along a line across its base, from the notch where its outer edge meets the side of the
head to the one where its inner edge meets the top, and it bends (`ear_bent`): turned about the
middle of its base, more and more from the base to the tip, so that nothing along the base
moves. Laid back (`flat_l`, `flat_r`), it is also drawn down towards its base. Beneath it the
head has the line of its top painted in, round where the ear was, so an ear that bends outwards
shows the round top of the head.

**Front paws.** Lying on the tummy, each paw swings from its shoulder, which stays where it is,
and the shadow it casts on the tummy fades as it lifts away. Held up high (to wave, to beckon,
for joy) a paw is drawn quite differently, as a forearm painted in the fur's colours with on top
the palm of the paw, which is the sole of the hind paw below it, made smaller: a lucky cat's
paw. Going up, a paw first swings up across the tummy and is then held up, leaning in over it
and then out (`raise_paw`).

**The tail.** In the picture Mochi's tail is behind it, out of sight. It is painted here, in
the tan of the patch on its head with three rings and a tip of the brown, with the picture's
dark line round it and soft shade and light along it. Out to its side (`tail` 0) it curves up
beside the body; turned back about its root (`TAIL_HIDDEN`) it is hidden behind the body again,
and is then not drawn at all, which is how the idle clip comes round to the picture.

**Soft parts.** The ears turn and fold, the end of the scarf swings and ripples, and the tail
turns about its root and curls at its tip (`flopped`). Springs drive them (`prepare`): the ears
flick up when Mochi drops and out as it goes up, and trail behind its head when it tips; the
end of the scarf hangs plumb when Mochi leans and trails when it moves, its fringe later still;
the tail, when it is out, trails and curls; the head sinks and bobs on landing.

**Things.** The ball of yarn (the same lavender as the scarf), the gold coins, the music notes,
the hearts, the stars, the "!" and the dust are painted from shapes with the drawing tools in
`tools/chibi_art.py`, once each, in the picture's colours and with its dark line, and put into
frames as parts.

**Checks worth repeating after a change to the cutting.** The first frame of the idle clip,
drawn at the picture's full size, should be the picture: inside the figure no pixel differs by
more than a level or so of 255, and its edge is exactly as see-through as the figure's own
(`--check` prints the numbers). And frames should look clean on a white, a bright green and a
nearly black ground (`--parts` saves Mochi sitting still, with its paws up and asleep on all
three).

## The clips

| Clip | When the app shows it, and what is in it |
| --- | --- |
| `idle_10x8.webp` | About, at rest: sitting as in the picture. It breathes, blinks and flicks an ear; its tail comes out from behind it, swishes and goes back; it kneads with its front paws, its eyes half shut, content; it tips its head to one side with an ear cocked; and gives a slow blink, which is how a cat says it likes you. It begins and ends as the picture itself. |
| `walk_10x1.webp` | Wandering: a waddle to the right (the app turns it round for the other way), as a round cat seen from the front must go. Each hind paw is still on the floor while it carries Mochi over it; the front paws swing and the tail is up behind. |
| `sit_10x8.webp` | Resting: washing. It licks a front paw, wipes its face with it, eyes shut, two long strokes, and puts it down, pleased with itself, its tail swishing. |
| `sleep_10x4.webp` | Asleep where it sits, sunk into its scarf, its ears gone soft, breathing slowly, its tail round beside it; an ear twitches as it dreams. The app adds the Zs. |
| `dance_10x2.webp` | During all the built-in dance moves, which add their own body motion: both front paws held up, pumping in turn, a bounce on every beat, a happy face. Listed as **Paws Up**. |
| `dance_lucky_cat_10x8.webp` | **Lucky Cat**, eight beats: up comes its paw, and it beckons on every beat, as the lucky cats in shop windows do; a gold coin pops into its other paw, more coins tumble up from behind it, it winks; and at the end it holds both paws up, coin and all. |
| `dance_yarn_ball_10x9.webp` | **Yarn Ball**, twelve beats: a ball of the yarn its scarf was knitted from rolls in; Mochi spots it ("!"), crouches and wiggles its bottom, pounces on it, bats it up, right, left, right, swats it away, and hops back, very pleased with itself: hearts. |
| `dance_meow_song_10x8.webp` | **Meow Song**, eight beats: it sways to the music and sings "me-ow!" three times, notes floating up beside its head, its paws keeping time on its tummy; then a big finish, both paws up, eyes screwed shut, "MEOW!", and stars. |
| `drag_8x1.webp` | Being carried: it hangs there stretched, front paws up and paddling, hind paws kicking, ears laid back, its tail hanging down, eyes screwed shut, mewing. |
| `fall_6x1.webp` | Dropping through the air: paws up and out, ears pricked up, mouth wide open, the end of the scarf blown up and the tail out. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite: sitting, the rod held up in its right front paw, out beside its head so the rod goes up and away from its face, the palm curled round it. It breathes slowly, its head tipped towards the float, blinks, has a contented half-shut moment, flicks an ear, and sweeps its tail. The app draws the rod, the line, the float, the pond and the catch, from the clip's `grip`. |
| `fish_reel_10x2.webp` | Fishing, reeling in a catch: leaning back with the effort, its eyes screwed shut, its ears back and its mouth open a little, it pulls at the rod in small tugs, two to the loop, its other paw braced and its tail going. |

Clip dances get no motion from the app, so the pounce and the hops are in the frames. At the
usual 120 BPM the eight-beat dances last four seconds, and Yarn Ball six.

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory. With every clip loaded
at once Mochi takes about 135 MB; sitting about, with only its idle clip, about 21 MB. Its three
own dances are saved at 70% to 75% of the size (the last number of each line in `CLIPS`), and so
are its two fishing clips (75%); `character.json` gives each a `scale` that draws it back up to
full size.

The sheets are saved as WebP with their colours a little lossy (`QUALITY`, 95 of 100) and how
see-through each pixel is exact, which makes the pack under 8 MB on disk: a painted picture does
not pack well losslessly, for a difference that cannot be seen at the size it is shown.

`TARGET_HEIGHT` is how tall Mochi sitting still is on screen at 100%, in pixels (136, ears and
all); `character.json`'s `height` is worked out from it, and comes out a little larger (143)
because the idle clip tips its head, and an ear goes higher.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `grooming`, `asleep`,
`paws_up`, `lucky_cat`, `yarn_ball`, `meow_song`, `carried`, `falling`, `fish_hold`, `fish_reel`). It is given the time in
seconds and returns a pose: only what differs from `BASE`, which lists every setting with a
comment. The ones used most:

- `x`, `y`, `lean`, `squash`, `width`: the whole of it, in units and degrees (`width` -1 turns
  it round; passing through 0 is a card turn). `pivot` is what it leans about: its feet,
  unless given.
- `breath`, `head`, `nod`: the body swollen with a breath; the head tipped about the neck, and
  sunk into the scarf.
- `eyes` (`"open"`, `"half"`, `"closed"`, `"happy"`, `"squint"`, or a pair, left eye first) and
  `mouth` (0 shut, as in the picture, up to 1 wide open).
- `ear_l`, `ear_r`, `flat_l`, `flat_r`: each ear turned outwards (negative: inwards) and laid
  back; added to what the springs give. `still` 1 stops the springs altogether.
- `arm_l`, `arm_r`: each front paw on the tummy moved (across, down) and swung from its shoulder,
  in units and degrees. `up_l`, `up_r`: a front paw held up instead, leaning out that many
  degrees from upright (negative: in over the body), and `beckon_l`, `beckon_r` its palm folded
  forward, 0 to 1. `raise_paw(amount, up, key)` takes a paw from the tummy (0) to held up (1).
- `foot_l`, `foot_r`: the hind paws, moved and turned about their heels.
- `tail`, `curl`: the tail turned about its root (`TAIL_HIDDEN`: behind the body, out of sight;
  0: out to its side; `tail_out(amount, angle)` goes between) and its tip curled.
- `scarf`, `fringe`, `scarf_turn`, `ripple`: the end of the scarf swung and turned about the knot.
- `behind`, `before`: other things to draw, each made with `put(part, x, y, turn, size, how
  solid)`, or a function that is given where Mochi's parts are (the coin in its paw uses that).

"Left" and "right" are as we look at the picture. Distances are in the picture's units: Mochi is
840 tall and 611 wide, scarf and all, and the floor is at y = 921. The clip must end as it
began, because it loops. `CLIPS` gives each clip its menu name, length, frames a second and
pixel factor; to add a dance, write another function and add a line whose key starts with
`dance_`.

The fishing clips are the buddy's own part of the app's fishing: the app draws the rod, its
line and float, the pond and the catch, the same for every buddy, from the point where the
paw holds the rod. That point is `GRIP_HOLD` (waiting) and `GRIP_REEL` (reeling in), the middle
of the right front paw's palm held up `HOLD_UP` or `REEL_UP` degrees out from upright, which
`POINTS` hands to the build, and which it writes into `character.json` as each clip's `grip`,
in the frame's pixels like the anchor. The paw has to stay on it in every frame, whatever the
body does: `holding()` moves the held-up paw so that its palm is there, so moving either point
or leaning the body keeps the paw on the rod. With no rod (when it goes to pick up its catch)
`fish_hold` is simply a paw held up. From the root of the project,
`python3 tools/fishing_preview.py characters/mochi` draws the clips with the rod, as the app
will.

To change the cutting, change the polygons near the top of the script, and look at the result
with `--parts`. If the picture itself is replaced, every polygon and pivot has to be read off
the new one again.

`WALK_SPEED` has to match how fast the app moves a walking buddy (0.55 of the idle clip's
height a second); if the idle clip is made taller, the script says so when it builds, and gives
the number to set, or the paws would seem to slip.
