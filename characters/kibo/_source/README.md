# How Kibo was made

Kibo is a baby gorilla: soft charcoal fur, a lighter grey face, chest, hands and feet, big round
ears, big glossy brown eyes and a wide smile. A green vine with little leaves is tied round his
left wrist like a bracelet. In his picture he sits facing us, his hands together in his lap and
his feet together in front of him.

Kibo's look is a picture supplied by the project's author: `reference.webp` in this folder (the
right half of a picture of two new buddies; the left half is Twiga's). Kibo is a cut-out puppet
of that picture. `make_frames.py` takes the picture off its white paper, cuts it into parts,
paints in what each part covered, and then builds every frame of every clip by moving, turning
and bending those parts, with the tools in `tools/puppet_art.py`. Sitting still (the first frame
of the idle clip) Kibo is the picture itself. What the picture does not have is painted by the
script, in colours taken from the picture: eyelids, an open mouth or one pressed shut, the
sides of his body and his pale front where his arms hide them, and the things in his clips (a
vine, leaves, thumps, stars, notes, hearts, dust).

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the animations can be changed and rebuilt.

| File | What it is |
| --- | --- |
| `reference.webp` | The picture Kibo is made from (723 x 720, on white paper). |
| `make_frames.py` | Cuts the picture up, and builds every sprite sheet, its `.import` file, and `character.json`. |

As with the other picture buddies, each clip is a sprite sheet: one WebP picture holding a grid
of frames, ten across, read left to right and top to bottom. How long each frame is shown is
listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is a small
`.import` file that tells Godot to keep the picture as it is ("Keep File"): the app reads the
pictures itself, and a kept file is still there to read in an exported game.

**Kibo faces us.** Like Pebble, he walks sideways as he must seen from the front, and his
walk goes to the right, so his pack says `"facing": "right"` (the script passes
`facing="right"` to `chibi_art.build_pack`); the app mirrors his frames when he walks to the
left. (Mirrored, his bracelet is on his other wrist for as long as he walks that way.)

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
python3 make_frames.py dance_chest_drum walk  # rebuilds only the clips named
python3 make_frames.py --showcase             # draws docs/kibo.png, a picture of him for the README
python3 make_frames.py --showcase FILE        # ... or into FILE
python3 make_frames.py --check                # is Kibo sitting still the picture? (numbers)
python3 make_frames.py --parts /tmp/kibo      # saves every cut-out part there, to look at
python3 make_frames.py --outlines cuts.png    # the picture with each part in a colour of its own
```

## From the picture to a puppet

Everything in the script is measured in the picture's own pixels ("units"), from its top-left
corner. Frames are saved at a little under half that size (`DENSITY`), so a frame is the
picture made smaller, not redrawn.

**Off its paper.** The paper is white and Kibo is dark, with a dark line round him nearly
everywhere, so the colour itself says where he ends: a flood of "nearly white" from the border
of the picture takes the paper away, and what strong colour encloses is Kibo (`figure_alpha`).
Along the top of his head and his left shoulder the light catches the tips of his fur, and
there the edge is pale (cream, then tan): tinted pixels that make a band against the figure are
his too. Along the edge each pixel is then made as see-through as it is close to white,
measured against the colour it runs up to, and the white is taken out of those pixels, so no
pale rim is left on a dark desktop.

**Into parts.** The feet, which are pale grey against dark fur, are told from what is round them
by colour, and so are the hands from the pale chest and belly round them (above them, between
them and below them), up to the hands' own dark outlines; each hand also takes a ring of the
chest a pixel wide, so that it takes the whole of its outline with it, soft edge and all.
The other cuts are polygons along the picture's dark lines, read off the picture and listed in
the script. Each part that lies on top of another takes the whole of its own outline with it,
and the part beneath is carried on under it, so that nothing shows through when it moves.

| Part | Turns about (units) | Painted in, where the picture hid it |
| --- | --- | --- |
| `head`: the head, with the face and the fur under the chin | the neck, (370, 405) | |
| `ear_l`, `ear_r` | where they join the head, (236, 250) and (496, 285); an ear bends out from the head, and stays where it meets it | each carried on behind the head |
| `torso`: the body, its chest and belly and the fur round them | swells about its base, (366, 674) | the fur of the chest up under the chin; its sides and its pale front behind the arms and hands, with its outline down its sides; its belly and the fur between its legs behind the legs and the feet. The patches of fur painted in are given the grain of the picture's own fur, laid down unevenly so that it makes no pattern |
| `chest_clean`: the chest round the hands and behind them | with the body | (painted: see **Arms**) |
| `arm_l`, `arm_r`: each arm with its hand (the right one as we look, which is his left, has the vine) | the shoulders, (186, 428) and (546, 424) | |
| `cap_l`, `cap_r`: the fur of each shoulder | with the body | (the picture's own, laid over the top of the arm: see below) |
| `thigh_l`, `thigh_r`: the two great tufts of fur he sits on, which are his legs | lean from their tops, under the body; turn about where they meet the floor | each carried on up under its arm and in behind its foot, with its outline drawn all round what was hidden: from where the picture's outline goes under the arm, over its top and down its inner side to the floor |
| `leg_top_l`, `leg_top_r` | with the legs | (the top of each leg without the crease that the arm's line leaves on it: see **Arms**) |
| `leg_line_l`, `leg_line_r` | with the legs | (the line down the inner side of each leg where the picture shows a little of the leg there, between the hand and the foot: drawn only once the leg has moved) |
| `foot_l`, `foot_r` | the heels, (300, 664) and (392, 668) | |

The floor is at y = 674 (`FEET`); that point of every frame is the anchor in `character.json`.

**Arms.** Kibo's arms are his outline at the sides, so where an arm joins the body there is no
line in the picture to cut along: each arm is cut through the fur of its shoulder, softly, and
a cap of that fur, the picture's own, lies over the top of the arm. The arm turns about its
shoulder under the cap, and no edge shows. Behind each arm the body has its own side, with its
outline, and its pale front behind the hands. Right beside the hands the chest is the
picture's own, with a trace of the hands' outlines in it (and of the line where the two hands
meet), so that sitting still he is the picture; once a hand moves, a clean ring of chest
painted round the hands is laid over it, together with what is painted behind the hands, so
that its soft edge falls only on clean chest (`chest_clean`). In the same way the line along
the underside of each arm is shared with the leg it lies on, and the leg keeps the lower half
of it: once the arm or the leg moves, the top of the leg is laid over again without that
crease, as fur, with the leg's outline drawn on where it runs through (`leg_top_l`,
`leg_top_r`). An arm can also reach: its hand is carried out or in, and the arm drawn out or
gathered in between (`reached`). Raised high, an arm comes up from behind the shoulder: it is
drawn behind the body then, cut off cleanly at the shoulder (`arm_l_up`, `arm_r_up`, past
`RAISED` degrees).

**The face.** At rest the picture's face is not touched. For each eye there are five other
states: half shut, shut (a curve that hangs down), smiling (a curve that arches up), screwed
up tight, and a little lowered, as when he looks down. Each is the grey of the face carried on
over the eye, with a line drawn on it in the dark of the picture's lashes. A blink goes half
shut, shut, half shut; and whenever the eyes change between open and shut, one frame with the
lids half way is put between. His smile is a single line in the picture: for an open mouth the
muzzle is painted again without it (but for the little hooks at its ends) and an open mouth
drawn on that, from the line of the smile down, dark inside with a pink tongue (`mouth`, from a
grin to a yawn); or a small round "oh" (`oh`). Pressed shut (`set`), his mouth is the smile
drawn out into a flat line, on a muzzle painted again without the smile and without its hooks.

**Up on his feet, and lying down.** The picture shows Kibo sitting. To stand (`stand`), his body,
arms and head come up, and each leg is drawn out from the floor up to the body, a little
narrower, with its foot out under it. In the picture his left leg and foot are a little above
the floor (`LEG_L_LOW`, `FOOT_L_LOW`): standing, every leg and foot comes down onto it, so the
foot that carries him in a step is on the floor. A leg steps by leaning from its top, which
stays under the body, so its foot can be carried across while the leg stays joined to him. To
lie on his tummy (`down`), his body is pressed flat to the floor and spreads a little, and his
head comes down on his hands. Asleep he is curled up on his side: the whole of him turned onto
his left, set down on the floor and moved across so that he lies as far each side of the point
he stands on as he sits (`SLEEPING`), so that he does not jump sideways when he falls asleep.

**Things.** The vine, the leaves, the thumps on his chest, the stars, the notes, the hearts and
the dust are painted from shapes with the drawing tools in `tools/chibi_art.py`, once each, in
the picture's colours and with its dark line, and put into frames as parts. The greens are
those of the vine round his wrist; the hearts are a soft, dusty rose, shaded with the plum of
his outline and lit with the cream on his fur.

**Checks worth repeating after a change to the cutting.** The first frame of the idle clip,
drawn at the picture's full size, should be the picture: inside the figure no pixel differs by
more than a few levels of 255, and its edge is as see-through as the figure's own (`--check`
prints the numbers). And frames should look clean on a white, a bright green and a nearly
black ground (`--parts` saves Kibo sitting, standing and lying down on all three). After a
change to a clip, look at its frames: in the walk the foot that carries him should be on the
floor in every frame, nothing should go below the floor (but for a squash as he lands), and a
clip should end as it began, because it loops and because the app goes from it to the idle
clip.

## The clips

| Clip | When the app shows it, and what is in it |
| --- | --- |
| `idle_10x8.webp` | About, at rest: sitting as in the picture. He breathes, blinks and twitches an ear; he looks to one side, pats his tummy, pleased, and tips his head the other way, curious, wriggling his toes. It begins and ends as the picture itself. |
| `walk_10x1.webp` | Wandering: up on his feet, a toddle to the right, sideways (the app turns him round for the other way). He rocks over each foot as it takes his weight; each foot is still on the floor while it carries him, and the other is lifted and brought on; his arms are out for balance. |
| `sit_10x8.webp` | Resting: lying on his tummy, his chin on his hands. He looks about, yawns hugely, rests his cheek on his hands a while with his eyes half shut, and looks up again. |
| `sleep_10x4.webp` | Asleep, curled up on his side with a little smile, breathing slowly; an ear twitches, and a foot, as he dreams. The app adds the Zs. |
| `dance_10x2.webp` | During all the built-in dance moves, which add their own body motion: sat up, clapping twice a beat and bouncing, with a big grin. Listed as **Happy Claps**. |
| `dance_chest_drum_10x8.webp` | **Chest Drum**, eight beats: up on his feet, chest out, he drums on it with his fists, left and right, hooting (a thump at each blow); flings his arms up high with a grin and a hop, stars about him; and sits back down, proud. |
| `dance_jungle_shuffle_10x8.webp` | **Jungle Shuffle**, eight beats: up on his feet, he shuffles two steps to the left and two back to the right, notes floating up, bounces at the knees pumping his arms, spins round (like a card), and sits back down with his arms out: ta-da! |
| `dance_vine_swing_10x12.webp` | **Vine Swing**, sixteen beats: a vine comes down beside him; he looks up, gets up, reaches and takes hold with the hand that has the bracelet; and off he swings on it, out and back, his other arm waving and his legs swinging, leaves flying; he lets go, drops to sit in a puff of dust, claps, and the vine goes back up. |
| `drag_8x1.webp` | Being carried: picked up under his arms like a toddler, arms up, legs dangling and kicking, an "oh!" on his face. |
| `fall_6x1.webp` | Dropping through the air: arms flung up and fluttering, legs out, ears up, mouth wide open in an "oh!". |
| `fish_hold_10x4.webp` | Fishing, waiting for a bite: sitting as in the picture, he holds the rod in both hands in front of him, a little to the right, his head tipped a little towards the water and his lids a little lowered, looking down at the float. He breathes slowly, blinks, twitches an ear and wriggles his toes. |
| `fish_reel_10x2.webp` | Reeling a catch in: leaning back, his eyes screwed up and his mouth set, he tugs at the rod, twice in the loop, his toes braced; his hands stay on it, together. |

Clip dances get no motion from the app, so the steps, hops and swings are in the frames. At the
usual 120 BPM the eight-beat dances last four seconds.

**Fishing.** The app draws the rod, its line and float, the pond and the catch, the same way
for every buddy, from the point of each fishing clip where his hands hold the rod: its `grip`
in `character.json`, in the frames' own pixels like the anchor. The rod runs from there out to
the right and up (the way he walks: up at 35 degrees while he waits, 60 degrees and bent while
he reels in), over him, and a fist in the colour of his hand is drawn over its handle there.
So in every frame of both clips his right hand (as we look, with the bracelet) is on that point
and his left hand against it: `on_the_rod()` works out the arms afresh for each frame
(`hand_on()` finds the setting of an arm that puts a point of its hand on a point of the frame),
so that whatever his body does his hands stay where the rod is drawn. The grips are
`FISH_GRIP` and `REEL_GRIP`, in units, and the script gives them to `chibi_art.build_pack`
from his feet (`POINTS`). Reeling in he leans back and holds the rod a little higher and nearer
his middle: the rod is steep then, and that way it passes clear of his head.

## Size and memory

The app keeps every frame of a clip it is showing unpacked in memory. With every clip loaded
at once Kibo takes about 140 MB (the Vine Swing alone, tall enough for the vine, about 47 MB);
sitting about, with only his idle clip, about 16 MB. His three own dances are saved at 70% to
75% of the size (the last number of each line in `CLIPS`), and so are his two fishing clips
(75%), and `character.json` gives each a `scale` that draws it back up to full size.

The sheets are saved as WebP with their colours a little lossy (`QUALITY`, 95 of 100) and how
see-through each pixel is exact. A painted picture does not pack well losslessly: the pack
would be several times larger on disk that way, and is about 8 MB like this, for a difference
that cannot be seen at the size it is shown.

`TARGET_HEIGHT` is how tall Kibo sitting still is on screen at 100%, in pixels (144, from the
top of his head to the floor); `character.json`'s `height` is worked out from it (146), and
comes out a little larger because his head and ears move a little above the picture in the idle
clip.

## Changing things

Each clip is a function near the end of `make_frames.py` (`idle`, `walk`, `lying`, `asleep`,
`happy_claps`, `chest_drum`, `jungle_shuffle`, `vine_swing`, `carried`, `falling`, `fishing`,
`reeling`). It is given the time in seconds and returns a pose: only what differs from `BASE`,
which lists every setting with a comment. The ones used most:

- `x`, `y`, `lean`, `squash`, `width`: the whole of him, in units and degrees (`width` -1 turns
  him round; passing through 0 is a card turn). `pivot` is what he leans about: his feet,
  unless given (Vine Swing gives where the vine hangs from).
- `sway`, `bob`: his body, arms and head leant over about his hips, or raised, while his legs
  stay put (a raised body draws his legs out to meet it).
- `stand` (0 sitting, 1 up on his feet) and `down` (1 lying on his tummy).
- `breath`, `head`, `nod`: the body swollen with a breath; the head tipped about the neck, and
  sunk.
- `eyes` (`"open"`, `"half"`, `"closed"`, `"happy"`, `"squint"`, `"low"`, or a pair, left eye
  first), `mouth` (0 his smile, as in the picture; more, open in a grin, up to about 1.5 for a
  yawn), `oh` (a small round mouth instead) and `set` (his mouth pressed shut: 1 a flat line).
- `ear_l`, `ear_r`: added to what the springs give (positive turns an ear outwards). `still` 1
  stops the springs altogether.
- `arm_l`, `arm_r`: each arm turned outwards about its shoulder, in degrees (negative brings
  the hand up and in, to the chest; past `RAISED` the arm is up beside his head), and its hand
  carried outwards and down, in units. (`hand_on()` works out the setting that puts a hand on
  a given point.)
- `leg_l`, `leg_r`: each leg with its foot, its foot carried across (right is positive) and
  lifted, in units, and the leg turned, in degrees. `foot_l`, `foot_r`: each foot alone, moved
  and turned on its heel.
- `behind`, `before`: other things to draw, each made with `put(part, x, y, turn, size, how
  solid)`, or a function that is given where Kibo's parts are.

"Left" and "right" are as we look at the picture. Distances are in the picture's units: Kibo
is about 600 tall and 433 wide, and the floor is at y = 674. The clip must end as it began, because
it loops. `CLIPS` gives each clip its menu name, length, frames a second and pixel factor; to
add a dance, write another function and add a line whose key starts with `dance_`.

To change the cutting, change the polygons near the top of the script, and look at the result
with `--outlines` and `--parts`. If the picture itself is replaced, every polygon and pivot has
to be read off the new one again.

`WALK_SPEED` has to match how fast the app moves a walking buddy (0.55 of the idle clip's
height a second); if the idle clip is made taller, the script says so when it builds, and gives
the number to set, or the feet would seem to slip.
