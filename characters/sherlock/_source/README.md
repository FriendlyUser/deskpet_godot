# How Sherlock was made

Sherlock is a pocket-sized detective: a chibi Sherlock Holmes (the character of Arthur Conan
Doyle's stories, who is in the public domain) in a checked deerstalker with a bow on top, with
tousled brown hair, big blue eyes and rosy cheeks, a tan trench coat with a shoulder flap,
stitched seams and buttoned cuff straps, a red tie, and brown lace-up boots. He holds a
magnifying glass that glints, and waves.

**He is made from one picture**, `reference.jpg`: a drawing of him standing with his glass and
waving, made with an AI image generator and supplied by the project's author. Every frame of
every clip is that drawing, moved: `make_frames.py` lifts him off the paper, cuts him into
parts along the drawn lines, paints in what each part hid, and poses the parts like a paper
puppet. Nothing of him is redrawn, so he looks exactly like the picture in every frame. His
violin and bow, the kitten, the paw prints, the notes, the "?" and "!" and the extra sparkles
are not in the picture: the script paints those, in the picture's style. The tools it uses are
in `tools/paper_puppet.py`.

The app never reads this folder (its name starts with `_`), and it is not part of the builds:
the picture itself does not ship, only the frames made from it.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `reference.jpg` | The picture he is made from, as supplied (1024 x 1024). **Not kept in the repository**: put it here to rebuild him (see below). |
| `make_frames.py` | Cuts the picture up, poses it, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

First put the picture he is made from in this folder as `reference.jpg`. It is not kept in the
repository (`.gitignore` leaves it out, so it cannot be committed by accident); the author has
it. Every point of the cut is measured on that one file, so the script checks it by its SHA-256
(`b612164fcce371b114f8728bba571ea8400db0ae7a8c8f83a3099e8b9bbb864f`) and stops, saying so, if
the file is missing or is another picture, before it touches anything.

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes about five minutes and writes the sheets and `character.json` into the folder above.
**It deletes every sheet in that folder first**, so no picture from an earlier look can be left
behind. Then right-click the mate and choose **Character > Reload characters** (or run the
character preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the
same files.

```bash
python3 make_frames.py dance_violin_solo walk  # rebuilds only the clips named (their old sheets go first)
python3 make_frames.py fish_hold fish_reel     # only the two fishing clips
python3 make_frames.py --sheet                 # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase              # draws docs/sherlock.png, his picture in the README
python3 make_frames.py --parts parts.png       # the picture cut into its parts, to check the cut
python3 make_frames.py --outlines cut.png      # the picture with every part tinted and outlined
python3 make_frames.py --preview out.png idle 1.5 2.0 2.5    # moments of a clip, side by side
python3 make_frames.py --preview out.png walk --big          # eight moments of it, twice the size
```

For every clip the script prints how many frames it has, what it takes on disk and in memory,
and how steadily it moves: the biggest change from one frame to the next, and whether any
change stands out from the ones round it ("no jolt" is what to look for).

## From a picture to a puppet

("Left" and "right" below are ours, as we look at the picture.)

**Off the paper.** The figure is everything that is not white paper joined to the edge of the
picture; the grey shadow drawn under his feet goes too (the app draws its own). At the
figure's edge the paper's white is taken out of the colour, so he has no pale fringe on a dark
desktop.

**Cut along the lines.** Each part is given in `cut_picture()` as an outline: a list of points
in the picture's own pixels. Between two plain points the outline follows the drawn line (the
script finds the darkest path); a `free()` point is reached by a straight cut. The parts, from
the front: the two sparkles on his glass; his brows, eyes and mouth (each with a soft edge in
the skin round it); his hat; his head; the hat's rear flap, which hangs behind his hair; the
waving arm; the fist that holds the glass; the rim and handle of the glass; the glass inside
the rim; the coat's flap over his left shoulder, which the sleeve comes out from under; that
sleeve; the coat with shirt and tie; and each leg. A part in front owns the line it is drawn
with, and parts that never move against each other (the hat and its rear flap; the coat and
its shoulder flap; the glass, its lens, the fist and the sparkles) are told so, so that the
edges between them stay exactly as drawn.

**What was hidden.** An outline goes round the whole part, the bits behind other parts
included, and those bits are painted in from the part's own colours, carried inwards from what
can be seen, with the drawing's grain copied over them; the lines in `INK` give them the
outline they would have had. So there is a top to his head under the hat (painted as hair,
from his fringe, shaded and outlined: `paint_skull`), skin under his eyes, brows and mouth
(`paint_skin`), a coat under the glass, the fist and both sleeves, with the point of its lapel
and its pocket flap drawn in, and a whole rim under the sparkles (copied from elsewhere round
the rim: `mend_rim`). They show only when a part moves.

**Posed.** `layers()` turns a pose into the things to draw, back to front. A part is moved,
turned about a joint and scaled, and it can be bent softly, so that some of it follows one
joint and some another with no seam between: the waving arm turns at the shoulder while its
end at the armhole's seam stays put, the hand turns at the wrist, the coat's hem spreads,
lifts and swings. His hat lifts, tips and slides on his head. Every frame is drawn three
times larger than it is saved and averaged down, and each pixel is worked out from where in
the picture it comes from, so a part can move by a fraction of a pixel: nothing snaps.

**The glass.** His arm in the picture is far too short to reach his eye, as a chibi's is. So
when he raises the glass, sleeve, fist and glass travel up together, the sleeve turning about
the fist so that it lies between the fist and his shoulder; the end of the sleeve that was
tucked under the coat's flap fades out, as if it still went in under there; and arm and glass
are drawn a fifth larger, as things are that come towards us. At his eye the glass turns
see-through, and his face behind it is drawn again inside the lens, larger: his eye swims up
big behind the glass. The two sparkles on the glass go with it, and can grow and shrink.

**The face.** His eyes close by moving what is drawn: the upper lash line comes down to meet
the lower lid, which gives a blink and, held, sleeping eyes; or it slides down as an arch
while the eye under it fades, which gives happy eyes (`^ ^`). The irises slide to look about,
the eyes can widen, the brows lift and knit. The mouth is the picture's smile, or one of three
painted ones (an open grin, an "o", and gritted teeth).

**Painted in his style.** The violin and its bow, the notes, the "?" and the "!", the extra
sparkles, the paw prints and the ginger kitten are painted by the script with the picture's
own line colour, soft shading and grain.

## The clips

Every clip is drawn at 30 frames a second, but for the two fishing clips, which hold each
picture for three of those (`fish_hold`, 10 frames a second) or two (`fish_reel`, 15).

| Clip | When the app shows it |
| --- | --- |
| `idle` | Standing with his glass at his chest. He blinks; raises the glass to his eye, which swims up large behind it, and looks about through it; lowers it; and later waves, as in the picture, with a smile. |
| `walk` | Wandering: a toddling walk, rocking from foot to foot, his glass at the ready, his hat bobbing. |
| `sit` | Sitting on the floor with his feet out. He turns his glass on his boots and looks them over, tapping his toes; finds nothing; and smiles. |
| `sleep` | Dozing where he sits, his hat slipped down over his brow. Now and then his head sinks and he rights it. The app adds the breathing and the Zs. |
| `dance` | During all 15 built-in dance moves, which add their own body motion: his glass held up beside his head and waved on the beat, with a grin. Listed as **Glass Wave**. |
| `dance_violin_solo` | **Violin Solo**, eight beats: he plays with his eyes closed, swaying, and the notes float up. |
| `dance_elementary` | **Elementary!**, eight beats: he puzzles, a hand at his hat, under a "?"; then it comes to him: "!", sparkles, a hop, and his glass held high. |
| `dance_on_the_case` | **On the Case**, 9.6 seconds: paw prints appear; he follows them through his glass, right to the kitten that made them. The kitten jumps up onto his hat; he carries it home; it hops down and scampers off, and he waves it goodbye. |
| `drag` | Being carried: eyes wide, arms flailing, legs kicking, his hat bobbing. |
| `fall` | Dropping through the air: arms up, eyes wide, his hat lifting off his head and his coat blown up. |
| `fish_hold` | Fishing, waiting for a bite: he holds the rod out over the pond in his waving hand, his glass at his chest in the other, and watches the float, breathing slowly; once a loop he blinks. |
| `fish_reel` | Fishing, reeling in a catch: leaning back, his eyes screwed up and his teeth gritted, he gives the rod a tug twice a loop; his head goes back with each, and his hat after it. |

Clip dances get no motion from the app, so the hop in Elementary! and the walking in On the
Case are drawn in. At the usual 120 BPM the eight-beat dances last four seconds.

The app draws the fishing rod, its line and float, the pond and the catch itself, the same for
every buddy, from the point each fishing clip gives as `"grip"` in `character.json`: in the
frames' own pixels, like `"anchor"`. The middle of Sherlock's palm is on that point, to within
a pixel, in every frame: his arm turns at the shoulder to keep it there while he breathes and
leans.

## Smooth, and why

- **Thirty frames a second**, every clip but the fishing ones (the old pack was drawn at 10 to
  25). Waiting for a bite he hardly moves, so `fish_hold` shows 10 pictures a second and
  `fish_reel` 15, for a third of the memory; their springs still run at 30.
- **Nothing snaps.** Parts move by fractions of a pixel, eased in and out; the hem of his
  coat follows on a spring and settles.
- **Loops close.** Each clip ends where it began, and the script checks the step from the last
  frame to the first like any other.
- **Timed for the app.** The app draws 30 or 60 times a second and counts a clip's time from
  the moment it starts, so a change of frame timed at exactly 1/30 s, 2/30 s... would fall on
  the very instants the app draws at, and it would show some frames twice and skip others.
  Every change is timed half a screen refresh early (see `timings()` in the kit), which puts
  it squarely between two of those instants. The one change that cannot be moved is the clip
  starting again; so a clip that is still moving then ends with its first frame once more,
  for the last 1/120 s, and whichever side of that instant the app lands on, it shows the
  same picture. (That is why such a clip has one frame more than it has pictures. An export
  leaves the extra one out.)
- **Checked.** `tests/run_tests.gd` plays every clip the way the app does, at 30 and at 60
  frames a second, and fails if a picture is skipped or shown for the wrong time.

## Memory and size

The app keeps every frame of a clip it is showing unpacked in memory. A frame that is the same
as the one before is saved once and shown for longer, and between the things he does in his
idle clip he stands quite still (the app adds the breathing), so its 240 moments are 166
frames. With every clip loaded at once Sherlock takes about 200 MB; standing about, with only
his idle clip, about 41 MB (the old pack: 140 MB and 15 MB, at half the frames a second or
fewer, and standing stiller); waiting for a bite while he fishes, about 6 MB. His three own
dances are saved at 60% to 70% of the size, and his two fishing clips at 75% (the last number
of their lines in `CLIPS`), and `character.json` gives each a `scale` that draws it back up to
full size.

On disk the pack is about 15 MB. A drawing with grain in it packs badly, because no two of its
pixels are quite alike; so before the frames are saved their colours are rounded to the
nearest 4 of 255 (at most 2 away, which cannot be seen), and that halves the files.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `sitting`, `asleep`,
`dance`, `violin_solo`, `elementary`, `on_the_case`, `carried`, `falling`, `fish_hold`,
`fish_reel`). It is given the time in seconds and returns a pose: only what differs from
`BASE`, which lists every setting with a comment. The ones used most:

- `shut` (how far the eyes are closed, 0 to 1) and `eyes` (`"blink"` or `"smile"`), `look`,
  `wide`, `brows`, `mouth` (`"smile"`, `"open"`, `"o"`, `"grit"`) and `open`
- `arm_r`, `hand_r`: the waving arm about its shoulder and its hand about the wrist, in
  degrees. `arm_r` is 0 in the picture's wave and `REST` (32) with the arm held out
- `glass_up` (0: at his chest, 1: raised), `glass_to` (where its middle goes; left out, to
  his eye), `see` (1: seen through, with what is behind it larger), `glass_turn`, `twinkle`,
  and `arm_l`, which swings that arm at the shoulder
- `tilt`, `nod`, `face`, `hat` (lifted, tipped, slid): his head and hat
- `x`, `y`, `lean`, `squash`, `sit`, `leg_l`, `leg_r`, `flare`, `lift`, `swing`: the whole of
  him, his legs, and the hem of his coat (`prepare` adds the follow-through)
- `violin`, `bow`, `notes`, `marks`, `stars`, `paws`, `kitten`: what else is in the scene

Positions are in the picture's own pixels, y downwards; his soles are at `FLOOR`. `CLIPS`
gives each clip its menu name, length and pixel factor. A clip must end as it began, because
it loops. To add a dance, write another function and add a line to `CLIPS` whose key starts
with `dance_`.

`HOLD_GRIP` and `REEL_GRIP` are where his palm holds the fishing rod in the two fishing clips,
and `POINTS` hands them to the app as each clip's `grip`. The clips set `arm_r` with `reach()`,
which turns the arm at the shoulder to keep the palm on the grip whatever else the pose does.
An arm turned at the shoulder does not stretch, so a grip must be about as far from his
shoulder as his palm is: move a grip, and check that his hand is still on it in every frame.
The two clips also set `held` (3 and 2), and `prepare` then shows each of their poses for that
many thirtieths of a second. The build's check for jolts takes each change between held
pictures for one, as the repeats in between count as no change at all; for these two clips,
look at the steps between the pictures themselves.

To change the cut, move the points in `cut_picture()` and look at `--parts` and `--outlines`
(to read points off the picture: `python3 tools/paper_puppet.py grid reference.jpg piece.png 300,400,660,600`). To start another
buddy from a picture of its own, copy this folder (or Dracula's, which is simpler), put the
picture in it, and work through `cut_picture()`, the joints at the top and `layers()`;
`docs/MAKING_CHARACTERS.md` has the steps.
