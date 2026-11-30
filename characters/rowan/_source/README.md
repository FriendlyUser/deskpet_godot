# How Rowan is made

Rowan is a picture puppet. His look is `reference.jpg` in this folder: a picture the
project's author made with an AI image generator. `make_frames.py` cuts that picture into
parts, paints in what each part covered, and moves, turns and bends the parts frame by frame
with `tools/puppet_art.py`, like a cut-out puppet. Standing still he is the picture itself.
His eyelids, his other mouths, his back, the cloth he polishes with, his fist and his sword each
on their own (he puts the sword away to fish) and every effect (light on the blade, wind,
sparks, dust, the bubble at a sleeper's nose) are painted by the script.

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it); it is here so the animations can be changed and rebuilt.

## Rebuilding

```bash
pip install numpy pillow
python3 make_frames.py               # every clip and character.json, about two minutes
python3 make_frames.py idle dance    # only the clips named
python3 make_frames.py fish_hold fish_reel fish_stow fish_unstow fish_walk   # the fishing clips
python3 make_frames.py --showcase    # docs/rowan.png, his picture in the README
python3 make_frames.py --check       # compares him standing still with the picture
```

Then right-click a mate and choose **Character > Reload characters**.

The script needs `tools/puppet_art.py` and `tools/chibi_art.py`, and gives the same files
every time it is run. Everything in it is measured in the picture's own pixels, from the
picture's top-left corner.

## From the picture to a puppet

**The figure.** The picture has a near-black background, and so are his cape, his gloves, his
boots and every outline. The background is found by flooding in from the corners through
pixels within 9 levels of its grey (the picture is a JPEG, so its outline is followed by a
row of pixels darker than the background: anything darker counts as background too). The
faint shadow on the floor is a level or two darker than the background and goes with it, and
the few stray specks the flood leaves are dropped. The figure is then cut one pixel wider all
round, and that ring is painted in the colour of the outline beside it, so he has his dark
line all round on a white wallpaper as well; beyond it the edge is soft over one more pixel.

**The parts.** Each part is a polygon drawn along the picture's dark lines (the lists named
`P_...`). Where a part ends at the edge of the figure the polygon is drawn wide and the
figure's own edge decides; steel and leather are separated from the wine red of the hood by
colour. They are drawn in this order, back to front:

| Part | What it is | Where it turns or bends |
| --- | --- | --- |
| `cape_mid` | the back of the cape, behind his legs | fixed to his back; drawn up when the halves fly out |
| `cape_l`, `cape_r` | the two halves of the cape | hang from (470, 690) and (700, 730): thrown outwards about those points, and bent from 20 pixels below them |
| `leg_l`, `leg_r` | each leg with its boot | its hip: (502, 915) and (655, 915) |
| `torso` | tunic, jerkin, straps, belt and pouch, and the shoulder plate of his other arm | turns about his waist (585, 905), and swells with his breath |
| `off_fore` | the other forearm, its hand on his hip | its elbow (712, 780), inside the cuff |
| `cuff_r` | the sleeve and cuff of that arm | fixed to his body, over the forearm |
| `head` | hood, hair, face, and the cowl round his neck | his neck (592, 652) |
| `tip` | the point of his hood | bends up and down from where it joins the hood |
| `strand` | the lock of hair that flicks out at the side | bends from its root |
| `forearm` | the sword arm, from the fist to the shoulder plate | the shoulder (480, 645), under the plate |
| `patch_l` | the shoulder plate of the sword arm, with its strap and buckle | fixed to his body, over the arm |
| `sword` | the sword and the fist that holds it | the grip (314, 586): it stays in the hand wherever the arm takes it, and turns there |

**What the parts covered** is painted in, so nothing is missing when they move: the edge of
the hood behind the sword, the fist and the forearm, with its line; the wrist under the fist
and the round end of the forearm under the shoulder plate; the end of the other forearm inside
its cuff; his body under the cowl and under the hand on his hip (the belt and the edge of the
tunic go on there); the tops of his legs under the tunic; and the cape behind his body, his
arm and his legs, with its hems and edges drawn. The colours come from the pixels of the same
part nearest by (`fill`, which uses `puppet_art.fill_in`), and the lines are drawn on top in
the picture's own line colours.

**His fist and his sword on their own.** To fish he puts the sword away, so `hand_and_blade`
cuts `sword` once more, in two. `fist` is his hand without the sword: where the grip showed
through it, it is painted in the grey of the glove beside it, the lines between his fingers are
carried on across, and a line is drawn where it was cut from the grip; his fingertips stay as
the picture has them. `blade` is the sword without his hand: under where the fist was, its grip
goes on, wrapped as it is below the fist (the grip as it is 38 pixels further down it, 76 near
the guard), and the scraps of the glove beside the grip below the fist are left out. Laid where
the picture has them, the two give the sword in his fist back, but for the grip inside the fist.

**Seams.** A part underneath goes on three pixels further beneath every part in front of it,
and only the part on top has a soft edge, so no gap opens where two parts meet. Laid where the
picture has them, the parts give the picture back: `--check` draws the first frame of `idle`
at the picture's size and counts the pixels inside the figure that differ from the picture by
more than a rounding (none).

**Painted pieces.** Four pairs of eyelids (half shut, shut, shut in a smile, and squeezed shut
in a point towards his nose, for a strain; a wink is one shut in a smile) and five mouths
(`o`, `open`, `cry`, `small`, `smile`) are laid over the picture's face: the eye or the mouth
is painted out in the skin round it and the new one drawn in the colour and weight of the
picture's lashes. The hair that hangs over his eye stays in front. His back (the back of the
hood, the cape hanging down it) is painted in the picture's colours for the turns of the
Whirlwind, and the inside of the cape is drawn between its two halves whenever they are
thrown apart.

## How a frame is drawn

A pose is a dict of numbers (`REST` lists them all, with what each does): the whole of him
moved, squashed, leant or turned; his body lowered or turned at the waist; his breath; his
head; the sword arm's angle and how long the forearm looks (`reach`: below 1 it points at us,
below 0 it lies across him); the sword's own angle, or, with the sword out of his hand
(`hand`), how his empty fist is turned (`fist`) and where the sword is in the air (`thrown`);
the other forearm and how long it looks (`off_len`); each leg; each half of the cape; the
hood's point and the lock of hair; his eyes and mouth; and the effects.
`matrices` turns a pose into a matrix for each part, `draw` lays the parts down in order, and
`render` is what `chibi_art.build_pack` calls for every frame.

A part cannot be redrawn at another angle, so every pose is made from what the picture
gives: the sword arm swings from the shoulder as one piece, his legs stay straight, and a
glance is a turn of his head (the picture's eyes are never touched while they are open).
Turning round squeezes his width (to a third of it, side on), and past side on his painted back
is shown; the frames of the fast turns are drawn over a faint blur of the turns either side.

**Springs.** The halves of the cape, the point of the hood and the lock of hair follow the
movement of his shoulders and his head on damped springs (`prepare`): they start late, swing
past and settle, and the loops stay seamless. They are left exactly as the picture has them
until they are moved by more than a pixel and a half, which is what keeps the first frame of
`idle` the picture.

**Effects** are drawn from shapes with `chibi_art` and laid over or under the puppet: the
crescent of light a fast blade leaves (the path of its outer end behind him, the path of its
point as a thin line in front), glints, sparks, streaks of wind, dust, the sleeper's bubble.

| Clip | What it does |
| --- | --- |
| `idle` | Stands as the picture has him: his chest fills and his head rides on it, he blinks, and looks aside with a turn of his head. Now and then the blade tips back, he cuts down to level the sword ahead of him, a glint runs along the blade, and he brings it back up with a wink. |
| `walk` | One stride to the right. Each foot is planted and goes back under him exactly as fast as the app moves him, then lifts and comes forward; he bobs and leans, and the cape streams behind. |
| `sit` | Sat with the sword across his lap, a cloth under his hand on the blade: he polishes it, then tips it up to see it shine. |
| `sleep` | The same seat, his head sunk in his hood and rising with his breath, a bubble growing and shrinking at his nose. |
| `dance` | **Sword Swing**: the sword thrust up on the beat with a hop and a shout; drawn back over his shoulder; a cut down that leaves a trail of light, runs a little past and settles, with sparks off the point; and an upward cut back. Also shown during the built-in moves. |
| `dance_whirlwind` | **Whirlwind**: a crouch with the sword drawn back to his side while wind winds in round him; two turns with the blade held out, the cape thrown wide and a ring of wind behind the blade; then the sword thrust high in a burst of sparks. |
| `dance_knights_salute` | **Knight's Salute**: the sword brought upright before his face, eyes shut, a glint running up the blade; swept down and out to his side as he bows with his other hand on his heart; and back up with a wink. |
| `drag`, `fall` | Carried: he dangles, legs kicking, his free arm waving. Dropped: mouth wide, his arm flung out, legs apart, the cape and the point of his hood streaming upwards. |
| `fish_stow` | Played once as he sets up to fish: he puts his sword away. It dips back, and with a flick of his wrist he tosses it up; it turns over above his head and drops point first behind him into a scabbard on his back, out of sight, and he winks. Meanwhile his empty hand drops to his side, and his other hand comes up off his hip to where the rod will be, out to his side. It begins as the picture itself and ends as the first frame of `fish_hold`. |
| `fish_hold` | Fishing, waiting for a bite (the app draws the rod, its line and float, the pond and the catch): his sword put away, he holds the rod out over the pond in his free hand, well out to his side, and his empty sword hand hangs at his other side. He breathes slowly with his head bent towards the float, blinks, and for a moment leans in and lowers his eyes to look closer. The app also shows it with no rod while he picks up his catch: then his free hand is held out where the rod was. |
| `fish_reel` | Reeling in a catch: he leans back, his head tipped back, eyes squeezed shut and teeth set, and hauls on the rod in his free hand in two short tugs a loop, his empty hand swinging at his side. |
| `fish_walk` | Walking to his catch and back while his sword is put away: the same stride as `walk`, the same steps at the same speed, his arms hanging free and swinging with his steps. |
| `fish_unstow` | Played once when he has done fishing: he takes his sword out again, `fish_stow` played backwards. His free hand goes back to his hip and his empty hand rises. He winks, the sword springs up out of the scabbard over his head, turns over and drops into his raised hand, which gives with it, and he holds it up as the picture has it. It begins as the first frame of `fish_hold` and ends as the picture itself. |

In `fish_hold` and `fish_reel` his free hand holds the rod, well out to his side. It stays on the
point where the app draws the rod, the clip's `grip` in `character.json` (`HOLD_GRIP` and
`REEL_GRIP` in the script, written there through `POINTS`). `angling` keeps it there, whatever the
rest of him does: it turns his forearm up from his hip, and lets it look up to a tenth shorter or
longer (`off_len`). The app draws the rod over him, 35 degrees above level while he waits and 60
while he reels in. At times it is nearly upright: 70 to 88 degrees as he lands a catch, 75 while he
watches it come to rest, and 80 as he takes the rod up again and as each cast begins. The grips are
far enough out that the rod passes clear of his face at all of these. Held up, it is never drawn
steeper than the angle that keeps it clear of his face (`faces` in `character.json`): about 83
degrees in `fish_hold`, which also stops a cast's swing back over his shoulder short of his face,
and 94 in `fish_reel`. His sword hand cannot reach the rod out there: his arm would have to be about
1.7 times as long. A grip nearer his body would put the upright rod across his face. So his empty
sword hand hangs at his side (`ARM_DOWN`), swaying a little as he breathes and swinging as he tugs.

**Putting the sword away.** The sword is too long to hang at his side (it would reach below his
feet), so it goes in a scabbard on his back, under the cape, its hilt behind his hood, where his
hood and body hide all of it. In `fish_stow` it dips back and he flicks it up (`stow_body`), and
it leaves his hand at `LET_GO`. From then on his fist and the sword are drawn apart (`fist` and
`blade`, above), and the sword goes by itself (`flight`): across at an even speed, up and down
as a thrown thing goes, to `TOP_Y` above his hood and down into the scabbard (`SHEATHED`, at
`IN`). It turns as fast as the flick turned it as it leaves his hand, then slower, so that it
lies level at the top, well clear of his hood, and drops upright, point down. It is drawn in
front of him as it goes up and behind him from the top on, when it is clear of him, so the
change does not show; behind him, his hood and body hide it as it drops, and once it is in the
scabbard it is not drawn at all. So no clip in which it is away (`fish_hold`, `fish_reel`,
`fish_walk`) shows any of it. Meanwhile his empty hand follows through, then drops to his side,
and his free hand comes up off his hip to the grip, under its sleeve as in the picture.
`fish_unstow` is `fish_stow` played backwards.

The app changes from one clip to the next with no cross-fade, so the frames where these clips
meet are made the same: `fish_stow` begins as the picture itself (the first frame of `idle`) and
ends as the first frame of `fish_hold` (`first_pose`), and `fish_unstow` goes the other way.
Drawn at the same size, those frames are the same to the pixel. On screen his outline is a
little softer in the fishing clips than in `idle`, as they are saved at 75% of the size (see
Sizes).

So he changes clip without a jump only at those frames. Sent fishing, he lets `idle` come round to
its first frame before `fish_stow` starts when that is no more than 5.5 seconds off (the app's
`ROUND_WAIT`), from frame 5 of `idle` on. That takes in frames 14 to 22, where he glances aside, and
29 to 44, where he levels the sword ahead of him and brings it back up: his head, or the sword,
would snap back in one frame. Sent fishing in the first half second of `idle`, he goes into
`fish_stow` at once, from frames 2 to 4 with a jump of a pixel or two. `fish_unstow` starts from
whatever frame of `fish_hold` is showing: from frames 18 to 31, where he leans in, his head snaps
back up.

Both are played once (`ONCE` in the script; `character.json` says `"loop": false` for them), so
their springs do not run on from the end round to the start. `fish_stow` holds its last pose for
its last four frames (the sheet keeps them as one frame of 0.2 seconds), and the app holds it
there until it changes clip. `fish_unstow` holds its first pose for its first five frames (one
frame of 0.25 seconds), and reaches the picture on its last.

## Sizes

`DENSITY` is how many pixels of a frame one pixel of the picture takes (0.31, which keeps the
frames about the size they were). `TARGET_HEIGHT` is how tall `build_pack` is to make him
standing still, sword and all, on screen at 100%: 167 pixels. It works `height` in
`character.json` out from that (168: the idle clip is a little taller than he stands), which
puts his body, from his feet to the top of his hood, at 160 pixels on screen. `--check` prints
both for the pack as it is built.

The sheets' colours are saved a little lossily (`QUALITY = 95`; how see-through each pixel is
stays exact). Saved losslessly his sheets come to about 20 MB; like this they are about 8.3 MB,
and with the two side by side, enlarged, his face and his edges look the same.

The app keeps every frame of a clip it is showing unpacked in memory: his idle clip all the
time (about 25 MB), and each other clip from when it is first shown until a while after it was
last shown. With every clip loaded at once he takes about 153 MB, his five fishing clips about
29 MB of it. While he waits for a bite he has `fish_hold` (about 6 MB) as well, and each of the
other fishing clips only around the time it is shown: `fish_stow` and `fish_unstow` about 9 MB
each (the sword flies high above him, so their frames are tall), `fish_walk` about 3 MB and
`fish_reel` about 2 MB. All the fishing clips except `fish_walk` are saved at 75% of the size (the
last number of each line in `CLIPS`), and `character.json` gives each a `scale` that draws it back
up to full size; `fish_walk` is saved at full size, as `walk` is.

The walk is made for the speed the app moves him at, which goes by the height of the idle
clip (`IDLE_TALL`, in the picture's pixels). If a change makes the idle clip taller or
shorter, the build prints a note: set `IDLE_TALL` to what it says and build `walk` again.

## Changing things

- **A clip** is a short function near the end of the script that returns a pose for any
  moment; `CLIPS` lists them with their length and frames a second. A key starting with
  `dance_` appears under **Dance move**. A clip must end as it began, because it loops; those in
  `ONCE` are played once instead, and must reach their last pose a frame or two before their
  end (the last frame is drawn one frame short of the clip's length). `HIGH`, `AHEAD`,
  `UPRIGHT`, `SALUTE`, `LAP`, `COILED`, `SWEPT` and `BOWING` are ready-made ways of holding the
  sword, and `hold` goes between two of them.
- **A cut** is its polygon (`P_SWORD`, `P_HEAD`, ...). Look at the picture with a grid to read
  coordinates off it, and run `--check` afterwards.
- **A joint** is one of the points under "Where things turn" (`GRIP`, `SHOULDER`, `ELBOW`,
  `NECK`, `HIP_L`, `HIP_R`) or in `PIVOTS`.
- **What is painted in** is in `build_layers` (what the parts covered), `make_face` (lids and
  mouths: `LIDS` holds the lash lines), `make_parts` (his back, the cloth) and `hand_and_blade`
  (his fist and his sword on their own: `P_FIST` is the fist's outline).
- **Another picture** of the same pose would need every polygon and point read off it again.
