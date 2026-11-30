# How Frankie was made

Frankie is a chibi monster made of spare parts, and very pleased about it. His look follows an
AI-generated reference picture supplied by the project's author; the frames themselves are drawn from shapes
by `make_frames.py`, with the drawing tools in `tools/chibi_art.py`. No pixels of the reference
picture are used, and the picture is not in the repository. The app never reads this folder
(its name starts with `_`), and it is not part of the builds; it is here so the animations can
be changed and rebuilt.

As with the other picture buddies, each clip is a sprite sheet: one lossless WebP picture
holding a grid of frames, ten across, read left to right and top to bottom. How long each frame
is shown is listed in `character.json` as `"durations"`, in milliseconds. Next to each sheet is
a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the app
reads the pictures itself, and a kept file is still there to read in an exported game.

| File | What it is |
| --- | --- |
| `make_frames.py` | Draws Frankie, and builds every sprite sheet, its `.import` file, and `character.json`. |

## Rebuilding the animations

```bash
pip install numpy pillow
python3 make_frames.py
```

It takes a few minutes and overwrites the sheets and `character.json` in the folder above.
Then right-click the mate and choose **Character > Reload characters** (or run the character
preview, `res://tools/character_preview.tscn`, with F6). Running it twice gives the same files.

```bash
python3 make_frames.py dance_its_alive walk    # rebuilds only the clips named
python3 make_frames.py --sheet                 # also saves sheet.png, a few frames of every clip
python3 make_frames.py --showcase              # draws docs/frankie.png, his picture in the README
python3 make_frames.py --preview out.png       # a few poses side by side, for checking the look
python3 make_frames.py --preview out.png walk  # eight moments of a clip
python3 make_frames.py --preview out.png sit 2.0 3.2   # the moments named, in seconds
```

Add `--big` to a preview for twice the size, or `--small` for the size he is on a desktop, on
a light and a dark background.

## How he is drawn

Everything is drawn four times larger than it is saved and averaged down, which gives the
smooth edges. Each part (his head, a sleeve, a boot) is a smooth shape painted in its colour,
with a hard-edged shadow on the side away from the light, which comes from the upper right, a
band of light along the lit edge, and a bold dark-brown outline. Standing, he is about 300
units tall from his soles to the top of his hair, and nearly half of that is his head.

- **Head.** Flat on top and square at the temples, round at the cheeks and jaw, in pale green,
  with the side of it shaved to stubble. Behind it are his pink ears and four steel bolts, each
  a shaft and a round head seen nearly edge on: one at each temple and one each side of his
  neck. It tips about his neck, and can come right off and turn over.
- **Face.** Big green eyes (the kit's own, which blink, smile, widen, half-close and screw
  shut), thick arched eyebrows (which he draws down in the middle when he strains), a pink
  button nose, rosy cheeks with a few strokes across them, and a wide smile with a dimple at
  each end, which can become a laugh, a grin, a small "o", a flat line or a gritted zigzag.
- **Scars.** One runs right across his forehead under his fringe, a dark line held shut with
  pale metal staples; one is sewn up his cheek and a small one by his temple, each a thin line
  with stitches across it. The same stitches hold his hands on at the wrists and run round
  his neck.
- **Hair.** A black mop in eleven locks with a jagged fringe. Each lock can stand on end, the
  tall ones further, which turns the mop into a crown of spikes; the locks also lean after his
  movements on a spring.
- **Coat.** Olive green, open down the front: each side is one shape from the shoulder to a
  torn hem (a zigzag of uneven points, which swings on a spring), with a notched lapel folded
  over it, a patch sewn on, and buttons or darns. Each sleeve is a soft tube that bends at the
  elbow, with a patch of its own (teal on one, mauve on the other), the ragged cuff of his
  shirt sticking out of it, and a hand.
- **Waistcoat and shirt.** A brown waistcoat with a deep V, two buttons and two points at the
  bottom, over an off-white shirt with fine stripes and an open collar.
- **Trousers and boots.** Baggy charcoal trousers, each leg a short tube sewn up the side that
  ends in rags over the top of a big scuffed boot with a pale toe cap, three laces and a thick
  sole. Sitting, his legs are straight out towards us, so each boot is drawn sole on, with its
  tread.
- **Hands.** A round palm with a thumb; open, it has four fingers spread. A hand held up beside
  his head is drawn again over the head, so it is in front of it.
- **Lightning.** Each stroke is a straight line from the sky to a bolt, broken in the middle
  and pushed sideways four times over, with a fork; it takes a new path every frame. It is
  white-hot inside a pale blue glow that deepens to blue at its edge, so it shows on a light
  desktop as well as a dark one. While it is on him, every third frame he is lit by it: all of
  him goes pale blue-white, the light parts most and the outlines least.

## The clips

Each clip is a function of time that returns a pose, and `render()` draws a pose.

| Clip | When the app shows it |
| --- | --- |
| `idle` | Standing with one hand up. He blinks; waves, with a laugh; tips his head to one side; and a spark goes off at the bolt in his temple, which gives him a start. 8 s. |
| `walk` | Wandering along the floor: a monster's lumber, rocking stiffly from boot to boot and picking each one up, both arms hanging and swinging. |
| `sit` | Sat on the floor with his legs straight out and his hands in his lap. He wiggles his boots, watches them, and is pleased. 6 s. |
| `sleep` | Asleep sitting up, his chin on his chest and his head lolling to one side. The app adds the breathing and the Zs. |
| `dance` | **Monster Bop**, shown during all 15 built-in dance moves: his waving arm punches up on each beat and the other swings out, his head rocks, and he laughs on one beat and grins on the next. |
| `dance_monster_mash` | **Monster Mash**, 4 s: four great stomps, boot by boot, with his arms held out stiff at his sides, then both arms up four times with a hop and a laugh. |
| `dance_its_alive` | **It's Alive!**, 4 s: sparks gather at his bolts and he looks up, worried; lightning comes down into both of them and he goes rigid, hair on end, lit up and shaking; it lets go, and he stands there smoking, shakes his head and throws both arms up. |
| `dance_lose_his_head` | **Lose His Head**, 4 s: a spark at the bolt in his neck and his head pops clean off, goes up and turns right over while the rest of him throws up its hands; he catches it on his neck with a thump, wobbles, and waves to show that all is well. |
| `drag` | Being carried: wide eyes, a little "o", boots kicking and both arms waving. |
| `fall` | Dropping through the air: arms up, eyes wide, his hair standing up. |
| `fish_hold` | Fishing, waiting for a bite: standing as usual, the rod held out in front of him in the hand on our right, the other hand hanging at his side. He breathes slowly, blinks twice and watches the float. 4 s. |
| `fish_reel` | Fishing, reeling in a catch: leaning back with his eyes screwed shut, his brows drawn down and his teeth gritted, he hauls on the rod in two small tugs, his other fist swinging back with each. 0.8 s. |

The app draws the fishing rod, its line, the float, the pond and the catch itself, from the
`grip` of each fishing clip in `character.json`: the point where his hand holds the rod, which
it does in every frame. The script keeps those points in `GRIPS`. His arms are short and his
shoulders wide, so only the hand on our right holds the rod: the other cannot reach across.

His three own dances and the two fishing clips are saved at fewer pixels (the last number of
each line of `CLIPS`) and drawn back up to size by the app, which keeps their memory down.

## Changing things

A pose is a dict; anything left out takes its value from `BASE`, near the top of the script,
where each setting is explained: where his wrists are (`left_hand`, `right_hand`), his boots
(`feet`, `toes`, `pitch`), his head (`tilt`, `nod`, `head_off`, `head_turn`), his face (`eyes`,
`look`, `lid`, `brows`, `knit`, `mouth`), his hair on end (`hair`), the lightning's light
(`flash`), and things drawn behind and in front of him (`back`, `front`). `arms()` places an
arm by its angle from the shoulder and its reach, and `swing()` moves it from one place to
another. `grasp()` puts the middle of a hand exactly on a point of the scene however he leans
(that is how his hand stays on the fishing rod), and `lean_on()` leans him about a point under
one of his boots and keeps both boots flat on the floor.

To add a dance, write another function of time and add a line to `CLIPS`; any key starting with
`dance_` appears under **Dance move**. To change his colours, change them at the top of the
script. If the idle clip grows or shrinks, the script says so: `character.json`'s `height` is
how tall the app draws the idle clip, and the tests and documents name it.
