# How Lark was made

Lark is drawn by `make_frames.py`, out of shapes, with the drawing kit in `characters/_chibi`.
The look follows an AI-generated reference picture supplied by the project's author. The picture itself is
not used: no pixels of it are in any frame (every frame is drawn from curves, ovals and ribbons
by the script), and the picture is not in the repository. The app never reads this folder (its
name starts with `_`); it is here so the animations can be changed and rebuilt.

## Rebuilding

```bash
pip install numpy pillow
python3 make_frames.py               # every clip and character.json, about four minutes
python3 make_frames.py idle dance    # only the clips named
python3 make_frames.py --sheet       # also sheet.png, every frame on one page
python3 make_frames.py --preview     # only preview.png: a few poses, for trying changes quickly
python3 make_frames.py --showcase    # draws docs/lark.png, Lark's picture in the README
```

Three more quick looks, each writing the picture named after it:

```bash
python3 make_frames.py --still out.png          # the standing pose, large
python3 make_frames.py --frames walk out.png    # ten frames of one clip (--all: every frame)
python3 make_frames.py --small out.png          # a few moments at the size the app shows them,
                                                # on a light, a dark and a blue desktop
```

Then right-click a mate and choose **Character > Reload characters**.

`--showcase` uses `showcase()` in `tools/chibi_art.py`, the same function that draws the other
buddies' pictures, so it needs no Godot.

## Who Lark is

A chibi bard with deep brown skin, large amber-gold eyes under bold brows, two beauty spots
under each eye and a wide grin that shows the teeth, one corner higher than the other. Lark's
hair is a mass of black locs, thick as rope: a pile across the top of the head, more flowing
out over it to each side, long ones hanging to the jaw, three short ones over the brow and one
long one down beside the face. Three of them wear gold cuffs. An engraved silver headband (a
running scroll and a diamond) crosses the forehead, and a gold drop hangs from each ear.

Lark wears a teal cloak trimmed with gold: a deep cowl round the shoulders with a row of gold
diamonds along its edge, and a short cape behind with a gold border, a curl embroidered in
each corner and nine gold tassels along its hem. Under it are a black sleeveless top with a
strip of teal between two gold lines down its front and a standing collar; a band of engraved
silver on the strumming arm, a silver bracer on each forearm, and black fingerless gloves; a
rust-red sash knotted on one hip, with the teal tail of the tunic hanging below it; a pale
cord with green beads, hung with a blue gem, two gold bells and a silver bell on a longer
thread; loose dark trousers embroidered with gold curls, gathered into gold-edged cuffs at the
calf; and sandals.

The lute has a pear-shaped body of honey-gold wood with a grain, a dark binding round its
edge, scrolls let into its face and a carved gold rosette; a ribbed bowl; a long dark neck with
frets, position dots and four strings; and a pegbox that ends in a scroll, with six pale pegs.

Lark is not Lyra, the bard of DeskDancer (who is an artist's drawing and cannot go into a build
that is sold): Lark has the same role, a chibi bard who plays as they dance, and a look of
their own, which follows the reference picture described above.

## How it works

**Shapes and light.** Everything is a shape: a run of points along a smooth curve. Each part
is lit by the kit (see `characters/_chibi/README.md`), from up and to the left: a nearly black
edge, a gradient, bands of shadow on the side away from the light (kept crisp here, and warm:
every tone's shadow is given) and a rim of light, drawn four times larger than it is saved and
averaged down, for smooth edges. The headband and the locs in front cast their shadow on the
face, the head on the cowl, the lute on the body. Patterned parts (the cloak's border, the
trousers' curls, the lute's face) are drawn flat and then shaded, so the pattern goes into
shadow with what it is on.

**The locs.** Each loc is a line from its root to its free end (the table `LOCS`), drawn as a
rope: its edge swells and thins like a twist, both ends are rounded, and each turn of the twist
has a patch of light on the side that faces the light. They are laid like the slates of a roof,
each row over the roots of the row below: the long ones behind the face, then those beside it,
those that flow out over the top, those that fall over the headband, and last the pile across
the top.

**Playing, and standing.** The hands are placed on the lute (one on the strings, one on the
neck) and the arms reach for them, bending at the elbow; so whatever the lute does (lowered
onto the lap, swung up beside the head in the finale), Lark keeps hold of it. A strum moves the
hand across the strings from above them to below, and the fingers flick. The feet are placed
too, on the floor, and the knees bend to reach them: when the hips drop, sway or shift from
foot to foot, the feet stay where they are.

**Follow-through.** Everything that hangs moves a little after what it hangs from, in three
ways:

- The kit's springs (`SPRINGS`): two for the locs (so that they do not all swing as one), and
  one each for the top of the hair, the cape, its tassels, the earrings, the charms and the
  sash. A hop, a stride or a quick lean leaves them behind; they swing back and settle.
- Hanging straight (`settled` and `HANGING`): when the head or the body tips, the locs, the
  earrings, the cape and the charms are carried along at first, then swing round to hang
  straight down again, a little past, and settle. The tassels, the earrings and the charms are
  small pendulums on threads.
- A breath of air (`BREEZE`) through the cloak, the tassels and the ends of the locs, in the
  clips slow enough to show it.

Every clip is run round a few times before it is recorded, so the loops are seamless.

| Clip | When the app shows it |
| --- | --- |
| `idle` | Standing with the lute: the weight shifting from foot to foot, blinks, a glance aside, and a little riff sung along to with a tapping foot and notes. |
| `walk` | One stride, looking where they are going and plucking at the strings; the knees give at each footfall and the cape trails. |
| `sit` | Cross-legged with the lute across the lap, strumming slowly, then a verse sung with the eyes closed. |
| `sleep` | Dozing cross-legged, hugging the lute, the head sunk on one side and the headband slipping. |
| `dance` | **Strum Along**: a strum and a bounce on every beat, a sway every two, a tapping foot, singing on one beat and grinning on the next. Also shown during the 15 built-in moves. |
| `dance_ballad` | **Ballad**: one slow strum a beat, eyes closed, swaying from foot to foot and singing softly. |
| `dance_jig` | **Jig**: a hop on every beat, kicking out one foot and then the other, strumming twice a beat; the knees give on each landing. |
| `dance_grand_finale` | **Grand Finale**: quick strums building up in a crouch, a leap with the lute swung up beside the head and the other arm flung out, in a burst of notes and sparks, a landing that gives at the knees, and a bow. |
| `drag`, `fall` | Being carried (legs dangling and kicking, the lute clutched close, the locs swinging) and falling (the locs, the cape and the tassels streaming up). |

## Changing things

Each clip is a short function near the end of `make_frames.py` that returns a pose for any
moment. A pose can set (see `DEFAULT`): `eyes` (a pair: `"open"`, `"happy"`, `"closed"`,
`"wide"`, `"narrow"`, `"wink"`, or 0 to 1 for how far the lids are lowered), `mouth` (`"grin"`,
`"smile"`, `"smirk"`, `"firm"`, `"sing"`, `"open"`, `"shout"`, `"o"`), `brows` (`"bold"`,
`"up"`, `"frown"`, `"soft"`), `look`, `face` (how far the face is turned), `tilt` and `nod`
(the head), `sway` and `hip` (bending at the waist, the hips moved sideways), `strum`, `flick`
and `fret` (the hands on the lute), `fling` (the strumming hand thrown out instead), `lute`
(the lute moved and turned), `legs` (each foot moved and lifted), `knees`, `toes` and `droop`,
`crouch`, `seated`, `flare` (the cape lifting), `band` (the headband slipping), `splay` (the
locs thrown outwards), the spring offsets `locs`, `locs2`, `top`, `cloak`, `tassel`, `ear`,
`charm` and `sash`, `fx` (music notes and sparks), and `squash`, `lean`, `dx`, `dy` for the
whole of Lark. Add a clip to `CLIPS`; a key starting with `dance_` appears under **Dance
move**.

The pack's `height` in `character.json` is how tall the app shows the idle clip's tallest
frame. It is kept at 167 (`HEIGHT`), which shows Lark about 160 pixels tall standing.
