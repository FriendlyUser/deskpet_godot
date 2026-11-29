# How Lark was made

Lark's look is a picture the project's author made with an AI image generator:
`reference.webp`, in this folder. `make_frames.py` makes every frame of the pack from that
picture: it cuts the picture into parts, paints in what each part covered, and moves, turns and
bends the parts frame by frame like a cut-out puppet, with `tools/puppet_art.py`. Nothing of
Lark is redrawn. Only what the picture cannot give is painted by the script, in colours taken
from the picture: eyelids and lashes, other mouths, the face of the lute under the strumming
hand, the seat of the trousers, and the music notes and sparks.

At rest Lark is the picture: the first frame of `idle` has every part where the picture has it.

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot from
importing the picture); it is here so the animations can be changed and rebuilt.

## Rebuilding

```bash
pip install numpy pillow
python3 make_frames.py               # every clip and character.json, about three and a half minutes
python3 make_frames.py idle dance    # only the clips named
python3 make_frames.py --showcase    # draws docs/lark.png, Lark's picture in the README
```

Then right-click a mate and choose **Character > Reload characters**.

Quick looks while changing things. Each writes the picture named last (or `lark.png` in the
system's temporary folder), never anything in the project:

```bash
python3 make_frames.py --check                  # is the first idle frame still the picture? (numbers)
python3 make_frames.py --still out.png          # Lark at rest, large, on white, green and near-black
python3 make_frames.py --frames walk out.png    # every frame of one clip, on a light and a dark ground
python3 make_frames.py --parts out.png          # every part by itself
```

`--check` draws that first frame at the picture's own size and compares the two. It should say
that the colours inside the figure differ by 0 and that nothing is drawn outside the picture.

The sheets are saved with `QUALITY = 92` (their colours a little lossily; how see-through each
pixel is stays exact), which makes the pack about 12 MB instead of 34. `None` saves them
losslessly.

## Who Lark is

A chibi bard with deep brown skin, sharp amber eyes under bold brows and a wide grin; chunky
black locs standing out all round the head, a few with gold cuffs; an engraved silver headband
and gold earrings; a teal scarf and cape trimmed in gold, with tassels along the cape's hem; a
black sleeveless top, silver bracers and black fingerless gloves; a sash and a cord hung with a
blue gem and bells; loose dark patterned trousers and sandals. They hold a big lute across the
body, one hand strumming over the sound hole and the other on the neck.

## How it works

**Finding the figure.** The picture's background is a neutral near-black, and so nearly are the
hair, the outlines and the trousers. What tells them apart is green: the outline is a dark
red-brown with almost no green in it. `find_figure` floods the background in from the corners
through neutral dark pixels only, drops the specks left round the figure and the patch of
background shut in between the cape and the sash, and gives the figure a soft edge one pixel
wide from how much green each edge pixel has. The floor shadow is the background's colour, only
darker, and goes with it.

**Cutting.** The picture's own dark lines divide the figure into patches. `ROUGH` gives each
part a rough shape; a patch goes to the part whose shape holds most of it, so the shapes need
not follow the lines. Each line goes to the top-most part it runs along, so a part keeps its
outline when it moves. `CUTS` and `EXACT` handle the few places where no line parts two parts.

**Painting in.** Each part carries on under the parts on top of it: four pixels everywhere, so
no chink opens at a joint, and further where a clip can bring it into view. `carried_on` gives
those pixels the part's own nearest colours, and these are painted on top:

| Where | What is painted |
| --- | --- |
| The lute under the strumming arm | Its face, its edge with the binding and the wavy inlay, the sound hole and rosette, and the five strings |
| The neck under the chin | Skin in the chin's shadow, with the dark of the hair behind it and its line |
| The jaw behind the collar | Skin, and the line of the jaw carried through |
| The hair behind the jaw and shoulders | Hair |
| The cape behind the body, the panel behind the legs | Cloth, and the gold hem with its lines |
| The strumming arm inside its bracer | Skin |
| The top of each leg, under the lute | Trouser, with an outline round the top |
| The seat of the trousers (only when sitting) | A shape in the trousers' colours, outlined |

**The parts, back to front, and where they turn.**

| Part | Moves with | Pivot (in the picture's pixels) |
| --- | --- | --- |
| `cape_r`, `cape_l`: the two ends of the cape, with their tassels | the chest; bend on springs | fixed at the shoulder (y 640) and at the left corner (y 845) |
| `head_back`: the hair that hangs behind the jaw and the shoulders | the head | the neck (455, 566) |
| `skirt`: the panel behind the legs; `seat` when sitting | the chest | |
| `leg_l`, `leg_r` | from the hip to wherever the foot is put | hips (418, 885) and (556, 885) |
| `trunk`: the body with the scarf, the far arm's shoulder and the sash's knot | the chest | sways about the pelvis (488, 880) |
| `sash_end`, `silver_bell`, `gem`, `bell` | the chest; swing on springs | where each hangs from |
| `fret_fore`: the hand on the lute's neck, with its bracer | the chest, as the lute does | |
| `lute` | the chest | |
| `strum_upper`, `strum_fore`: the strumming arm, and its forearm and hand | the hand is put on the strings and the arm follows | shoulder (338, 612), elbow (268, 705) |
| `earring_l`, `earring_r` | the head; swing on springs | where each hangs from |
| `head_front`: the face, the hair and the headband | the chest; tips and nods on its own | the neck (455, 566) |
| `collar`: the tip of the collar in front of the jaw | the chest | |

The hanging locs are not separate parts: `swinging_hair` bends the head's picture, more the
lower a loc hangs and the further it is from the face, which does not move.

**Faces.** At rest the face is the picture's. For a blink, closed or happy eyes, the eyes are
covered with the skin beside them and a lash line is painted in the picture's line colour; for
another mouth (`smile`, `o`, `sing`, `shout`) the grin is covered the same way and the new
mouth painted small and simple (`eyes_paint`, `mouth_paint`).

**Follow-through.** Everything that hangs has a weight on a spring that chases the point it
hangs from (`HANGING`, `prepare`): the locs, the two ends of the cape, the tassels, the
earrings, the bells and the sash are bent or swung by how far the weight has been left behind,
and swing round to hang straight when Lark tips over. The clips are run round three times
before they are recorded, so the loops close.

**Effects.** The music notes and the sparks are drawn from shapes with `tools/chibi_art.py`
(`effects`), in the picture's gold, teal and a warm red, and laid over the frame.

| Clip | What it does |
| --- | --- |
| `idle` | Starts as the picture. Breathes, the weight going from foot to foot; blinks twice; once in the six seconds plays a four-strum riff, eyes shut, nodding, with notes. |
| `walk` | Steps to the right, playing. Each foot stays where it lands while the body travels over it (the app moves Lark at 0.55 heights a second; `WALK_SPEED` matches it), and the body rises between footfalls. |
| `sit` | Lowered onto the floor, legs out to the sides, the cape's ends lying beside them; plays slowly, rocks, and sings a line with the eyes shut. |
| `sleep` | The same seat, arms round the lute, the head sunk to one side, eyes closed, slow breaths. |
| `dance` | **Strum Along**: a strum and a bounce on every beat, swaying, a foot tapping, singing every other beat. Also shown during the built-in moves. |
| `dance_ballad` | **Ballad**: slow sway, eyes closed, singing, one soft strum a beat. |
| `dance_jig` | **Jig**: a hop and a kick on every beat, one foot and then the other, two strums a beat, a squash on landing. |
| `dance_grand_finale` | **Grand Finale**: six quick strums sinking lower, a leap with one great strum in a burst of notes and sparks, a landing that squashes, a bow. |
| `drag`, `fall` | Carried (legs dangling and kicking, a round mouth, everything swinging) and falling (legs flailing, mouth wide, the locs and the cape streaming up). |

## Changing things

Each clip is a short function near the end of `make_frames.py` that returns a pose for any
moment: only what differs from `DEFAULT`, which lists everything a pose can set (the whole
figure's `x`, `y`, `lean` and `squash`; `hips`, `sway`, `breath`; `head` and `nod`; `eyes` and
`mouth`; `strum` and `slide` for the strumming hand; `foot_l` and `foot_r`; `sit`; what the
hanging things add to their springs; and `fx`). Distances are in the picture's pixels: Lark is
1,065 of them tall.

- A clip's length, its frames a second and its name in the **Dance move** menu are in `CLIPS`.
  A key starting with `dance_` appears in that menu; the menu's order comes from the keys.
- `STRUM` is how far the hand travels in a strum; `HANGING` how loosely each thing swings.
- To change how a part is cut, change its shape in `ROUGH` and look at `--parts`. A new part
  needs a place in `ORDER` (top-most first), a line in `cut_parts`, and a line in `render`.
- `DENSITY` is the size of the saved frames (pixels per pixel of the picture) and
  `TARGET_HEIGHT` how tall Lark standing still is on screen at 100%; `build_pack` works the
  pack's `height` out from it.

The picture is 960 x 1110. If it is ever replaced, every number in the script that is a place
in the picture has to be read off the new one again.
