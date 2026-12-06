# How Panda was made

Panda is a round cartoon panda: a big white head, wide at the cheeks, with round black ears, a
black patch round each eye, big dark eyes with a pale ring and a glint, and a short muzzle with
a small black nose and a "w" of a mouth; a white pear of a body with a black band over its
shoulders and chest that runs into its black arms; short black legs and feet; and a stub of a
black tail. It is the buddy a new mate starts as.

Its look follows a picture supplied by the project's author: `reference.webp` in this folder
(1376 x 768), four views of the same panda on a grey background, from three-quarters in front,
from the front, from the back and from three-quarters behind. The project counts that picture
as AI-generated (see `docs/AI_DISCLOSURE.md`).

The picture itself is not used in the app. Panda is not cut out of it, and not drawn flat
either: `make_frames.py` describes it as **a model in three dimensions** and draws every frame
of every clip from that model, so no pixel of the picture is in the frames. The picture is kept
here because the model's shape was fitted to it, and so that the two can be put side by side
again (`--compare`). The app never reads this folder (its name starts with `_`, and `.gdignore`
keeps Godot out of it), and it is not part of the builds; it is here so the animations can be
changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one WebP picture holding a grid
of frames, ten across, read left to right and top to bottom. How long each frame is shown is
listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is a small
`.import` file that tells Godot to keep the picture as it is ("Keep File"): the app reads the
pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `reference.webp` | The picture Panda's shape follows: four views of it. |
| `make_frames.py` | The model, the drawing of it, and every clip. Builds every sprite sheet, its `.import` file, and `character.json`. |
| `fit_model.py` | Fits the model's numbers to the four views. Not needed to rebuild the animations. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about ten minutes on four processor cores (it draws about 850 frames, a pixel at a
time) and overwrites the sheets and `character.json` in the folder above. Then right-click the
mate and choose **Character > Reload characters** (or run the character preview,
`res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py walk drag             # rebuilds only the clips named
python3 make_frames.py --sheet               # also saves sheet.png, frames of every clip on one page
python3 make_frames.py --showcase            # draws docs/panda.png, its picture in the README
python3 make_frames.py --turn                # saves turn.png: the model standing, seen from eight sides
python3 make_frames.py --compare             # saves compare.png: the model under the picture it follows
python3 make_frames.py --look walk 0 0.16    # saves look.png: those moments of a clip, side by side
PANDA_SS=1 python3 make_frames.py --look sit 2 4    # rougher edges, several times faster: for trying things
```

After a change to its shape or to the idle clip, look at what the build prints: if the idle
clip has come out a different height it says so, and `IDLE_TALL` has to be set to that and the
walk built again, or its feet will slip (see "The walk" below).

## The model

Everything is measured in units: x to our right, y up from the floor, z towards us, with the
point between its feet at 0. Standing, Panda is about 285 units to the tops of its ears, and a
unit is one pixel of a frame saved at full size.

The model is a "signed distance" model: a function that says, for any point in space, how far
it is from Panda's surface (less than nothing inside it). Each part is a simple solid with such
a function, and parts are joined by taking the nearer of two with the crease between them
melted away (`melt`), which is what makes an arm run into a shoulder and a leg into the belly
without a seam.

| Part | What it is |
| --- | --- |
| head | A solid given by its cross-sections (`Lathe`): at each height, how wide it is and how deep in front and behind. Wide at the cheeks, domed above, flat underneath, and squarer than an oval. |
| muzzle, nose | A soft bump on the front of the face, and a small rounded wedge on top of it. |
| ears | Thick round discs standing on the corners of the head, each hollowed a little in front. |
| body | Cross-sections again, ten of them from the hips to the neck: a pear, fuller in front than behind. |
| arms | Cross-sections along their length, oval across, bent at the elbow, each ending in a round paw with three stubby fingers and a thumb. |
| legs, feet | Short thick rods from under the belly, and feet that are the top half of an egg, flat on the floor. |
| tail | A round tuft low on its back. |

What is black and what is white is not part of the shape. It is painted on (`paint`), by where
on a part a point is: the eye patches (tilted ovals on the face), the ears, the arms, the legs,
the tail, and the band over the shoulders, whose lower edge is highest in the middle of the
chest and of the back and lowest under the arms. The eyes (a pale ring, a dark middle and a
glint), the lids that close over them, the "w" of the mouth, the inside of the mouth when it
is open, the pads under its feet and the lines between its toes are painted the same way. So
the markings turn with the model, and the soles show when it sits.

## From the model to a picture

For each pixel a straight line is followed from the eye into the scene (`meet`): a step as long
as the model is known to be away, again and again, until the line arrives at the surface or
leaves the scene. Blocks of pixels are tried first, so that empty parts of the picture cost
almost nothing. The pixel is then painted by what the line met and by how the surface faces
the light there (`shade`): the white fur goes to a cool grey where it turns away, and the black
fur is a charcoal that keeps its shape in the light. The eye is in front of it and a little
above, looking down by seven degrees, as in the picture, so the far foot is seen a little
higher than the near one.

Every frame is drawn three times as large as it is saved and averaged down, for smooth edges
(`SS`). The dark line round it, and the lines where one part passes in front of another, are
not part of the model: they are drawn afterwards from how far away each pixel's point was. A
pixel just outside the outline becomes line, and so does a pixel where the distance jumps.

Flat things are drawn over the picture last: stars, the glow at a paw, the bubble at its mouth,
dust when it lands, and the bits that fly when it eats. Its stick of bamboo is a solid, like
its own parts.

## How its shape was fitted

`fit_model.py` sorts each of the four views into what every pixel shows (nothing, white fur or
black fur), sorts the model the same way seen from the same side, and counts the pixels on
which the two differ. Then it tries each of the model's numbers a step larger and a step
smaller, about a hundred of them, and keeps a change when the count goes down; when a whole
round changes nothing, the steps are halved. Where each view stands in its box, how large it
is and how far round it is turned are fitted with the rest. It ended with about a tenth of the
panda's pixels differing, most of them along the outline, where the picture's own line is.

That gave the proportions. The mouth, the size of the eyes, and the colours were then set by
eye against the picture: the fitting sees only black, white and nothing.

```bash
python3 fit_model.py --look fit.png    # where the model and the picture differ now
python3 fit_model.py 3                 # three rounds; prints the numbers that changed, to copy in
```

## Poses, springs and the floor

A clip is a function near the end of `make_frames.py`. It is given the time in seconds and
returns a pose: only what differs from `BASE`, which lists every setting with a comment (where
it is and which way it faces; leans, bows and twists; a crouch; its breath; its head turned,
nodded and tipped; its mouth; its lids and where it looks; each arm raised, swung, brought
across, bent and rolled; each foot moved and tipped; its tail).

Three things are then done to the poses of a clip before any is drawn (`ready`):

- **Springs.** Its ears, its arms and its tail are weights on springs, pulled by how its head,
  its shoulders and its hips are speeding up. They lag behind a hop, float up as it drops and
  flop when it lands. A looping clip is run round more than once, so that it starts as it ends.
- **The floor.** Each pose is lifted until its feet stand on the floor of the picture, which is
  the line the app puts the pack's anchor on (`stand`). Seen from a little above, the fronts
  of the feet are lower in the picture than the point between them, so this depends on which
  way it faces. A hop is on top of that. The clips in which it is carried or falling are not
  stood on anything.
- **Rounding** (`neat`), so that frames that are the same are found to be the same and saved
  once.

`reach` holds an arm so that its paw is at a given point: it is how its paws find its belly,
its mouth, its stick of bamboo, and the rod.

## The clips

| Clip | When the app shows it, and what is in it |
| --- | --- |
| `idle_10x10.webp` | About, at rest, ten seconds: turned a little to one side. Something to one side catches its eye; its tummy rumbles and it gives it a pat; it has a great yawn, smacks its lips and shifts its weight from one foot to the other. The app adds the breathing. |
| `walk_10x2.webp` | Wandering: one stride (two steps) of a waddle to our right (the app turns it round for the other way). Its body rocks over the foot that is down, its head stays more upright than the rest of it, and its arms swing against its feet. |
| `sit_10x7.webp` | Resting, nine seconds: sat down with its feet out in front of it, soles towards us. It blinks, wiggles its toes, looks about, and gives a contented sigh. |
| `sleep_10x4.webp` | Asleep sitting up, slumped, its head sunk to one side. Its belly goes out and in, and a bubble at the corner of its mouth grows as it breathes out. An ear twitches. The app adds the Zs. |
| `dance_10x2.webp` | During all the built-in dance moves, which add their own bounces, leans and spins: it dips on each beat and turns its shoulders one way and then the other, its arms flapping. Listed as **Panda Bop**. |
| `dance_belly_drum_10x8.webp` | **Belly Drum**, eight beats: it drums on its belly, one paw and then the other, the belly wobbling from each smack; the drumming doubles into a roll; then both paws come down at once, it crouches, and jumps for joy in a burst of stars, landing in a puff of dust. |
| `dance_tick_tock_10x8.webp` | **Tick Tock**, eight beats: both arms up, and the whole of it rocks from side to side, its weight going over one foot as the other comes off the floor, while a light gathers at each paw. Then it spins right round with a hop and the light goes off in a ring of stars. |
| `dance_bamboo_snack_10x8.webp` | **Bamboo Snack**, eight beats: it brings a stick of bamboo out from behind its back and tosses it from paw to paw, its head and eyes following it; throws it high, catches it in both paws, and eats it in three quick bites, bits flying, and a gulp. |
| `action_nod_off_10x14.webp` | **Nod Off**, an action of seven and a half seconds that plays once: it yawns, its eyelids sink, its head nods lower each time and it goes to sleep where it stands, tipping slowly over with a bubble growing at its mouth. The bubble bursts; it starts awake with a hop, shakes its head, and grins. It begins and ends standing exactly as the idle clip begins. |
| `drag_10x2.webp` | Being carried: it hangs there, swinging a little, eyes wide and its mouth open, arms out, its feet hanging down and paddling. |
| `fall_8x1.webp` | Dropping through the air: arms flung up and fluttering, mouth wide open, its ears pressed back, feet kicking. |
| `react_pet_10x4.webp` | Being petted, a loop of 1.6 seconds with two strokes: it shuts its eyes in a smile and leans into the hand, its head pressed down a little by each stroke, its ears flattened, its paws paddling and its tail wagging. The app adds the hearts. |
| `react_eat_10x5.webp` | Eating a treat, which the app draws at its mouth, for the 2.5 seconds the app takes over it: it looks up as the treat drops in, its paws come up under its chin, its mouth snaps shut on each of the app's three bites (at 0.8, 1.2 and 1.6 seconds) and chews in between; then it swallows and is very pleased, which is when the app's hearts come out. |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite (the app draws the rod in its paws, the line, the float and the pond): turned to our right, both paws out in front of its belly, one behind the other. It breathes, blinks, watches its float, glances at us, and now and then its tail wags. |
| `fish_reel_10x2.webp` | Fishing, reeling in (the app draws the rod bent): it leans back, digs its heels in and heaves, twice in 0.8 seconds, its eyes screwed up with the effort. |

Clip dances and actions get no motion from the app, so the bounces, the jump and the spin are
in the frames. At the usual 120 BPM the eight-beat dances last four seconds.

**The walk.** With a walk clip the app adds no motion of its own: it slides the mate along at
0.55 of its height a second (`WALK_SPEED` in `engine/mate_brain.gd`), a height being how tall
its idle clip is. So each foot on the floor goes back under Panda exactly that fast, and does
not slide. `IDLE_TALL` is that height in units, and the build checks it against the idle clip
it has just made.

**Fishing.** The app hangs its rod from one point of each fishing clip, the `grip` in
`character.json`. So the nearer paw is kept at one point of the room in every frame of both
clips, however the rest of Panda moves (`on_rod` finds the arms for it), and every frame of
both is lifted to the floor by the same amount (`level`). `faces` in `character.json` says
where its face is in each of the two clips, so that the rod held up keeps clear of it: the
round takes in the middle of its face in every frame of the clip.

**A treat.** `mouth` in `character.json` is where the app holds a treat. The script works it
out from the model, as it does `faces` and the two `grip`s (`finish`, `grips`).

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory. With every clip loaded at
once Panda takes about 226 MB; standing about, with only its idle clip, about 31 MB. Its three
own dances and its action are saved at 75% of the size (the last number of each line in
`CLIPS`), and `character.json` gives each a `scale` that draws it back up to full size.

The sheets are saved as WebP with their colours a little lossy (`QUALITY`, 94 of 100) and how
see-through each pixel is exact. The pack is about 6 MB.

`HEIGHT` is how tall Panda standing still is on screen at 100%, in pixels (150, to the tops of
its ears); `character.json`'s `height` is worked out from it (157), a little larger because the
idle clip is taller than Panda standing: it stretches up when it yawns.

## Changing things

- **Its shape and its markings**: the numbers at the top of `make_frames.py`, each with a
  comment. `--turn` and `--compare` show a change in a minute or so.
- **A clip**: its function (`idle`, `walk`, `sit`, `sleep`, `bop`, `belly_drum`, `tick_tock`,
  `bamboo_snack`, `nod_off`, `dangle`, `falling`, `petted`, `treat`, `fish_hold`,
  `fish_reel`). `--look` with a clip and some moments shows it stood on the floor, springs and
  all, as the pack will have it.
- **A new dance or action**: a new function, and a line in `CLIPS` (the key the app knows it
  by, its name in the menu, the function, its length in seconds, frames a second, and how
  large it is saved). A key that starts with `dance_` is listed under **Dance move**, and one
  that starts with `action_` under **Actions**; list an action in `ONCE` so that it plays once.
- **The line round it**: `LINE_WIDE` and `LINE_INSIDE`.
