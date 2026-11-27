# How Lark was made

Lark is drawn by `make_frames.py`, out of shapes, with the drawing kit in `characters/_chibi`.
No picture went into her: nothing was traced, copied or used as a starting point. The app never
reads this folder (its name starts with `_`); it is here so the animations can be changed and
rebuilt.

## Rebuilding

```bash
pip install numpy pillow
python3 make_frames.py               # every clip and character.json, about a minute
python3 make_frames.py idle dance    # only the clips named
python3 make_frames.py --sheet       # also sheet.png, every frame on one page
python3 make_frames.py --preview     # only preview.png: a few poses, for trying changes quickly
```

Then right-click a mate and choose **Character > Reload characters**.

## Who she is

A bard: a girl with a copper bob and one braid tied with a teal band, freckles and blue eyes, a
teal cap with a gold band and brooch and a long cream feather tipped in scarlet, a cream blouse
with puffed sleeves under a laced teal vest, a plum skirt with a gold hem, cream-and-plum
striped stockings and brown boots. Her lute is honey-coloured with a dark neck, a gold rosette
and a red bow on its neck.

**Why she exists.** DeskDancer's bard, Lyra, is a drawing by an artist who keeps its rights, so
she cannot go into a build that is sold. Lark fills the same role (a cheerful chibi bard who
plays as she dances) as an original character, and was designed to share nothing with Lyra
beyond being a bard:

| | Lyra (DeskDancer) | Lark |
| --- | --- | --- |
| Hair | long, dark, wavy, worn up with a gold headpiece | short copper bob, one braid |
| Head | bare, a beaded circlet | a teal cap with a feather |
| Face | green eyes | blue eyes, freckles |
| Clothes | red shawl, crop top, red spotted skirt, heeled sandals | cream blouse, laced teal vest, plum skirt, striped stockings, boots |
| Instrument | a dark lute with gold scrollwork | a honey lute with a red bow |
| Dances | Strum Along, Serenade, Hair Flip, Wave Hello | Strum Along, Ballad, Jig, Grand Finale |

## How it works

**Her shape.** Everything is a shape: a run of points along a smooth curve. Each part is drawn
with a dark edge round it and a band of shadow on the side away from the light (cel shading),
four times larger than it is saved and averaged down, for smooth edges. Her fringe is a cap of
hair and nine separate locks, drawn as one so their edges merge, and its shadow falls on her
forehead.

**Playing.** Her hands are placed on the lute (one on the strings, one on the neck) and her
arms reach for them, bending at the elbow. So whatever the lute does (tipped up for a finale,
lowered onto her lap), she keeps playing it. A strum moves the hand across the strings from
above them to below.

**Springs.** Her braid, the feather and the lute's ribbon each hang on a damped spring, pushed
about by how what they hang from moves: when she hops, leans or sways they are left behind,
swing back and settle. Every clip is run through the springs a few times before it is
recorded, so the loops are seamless.

| Clip | When the app shows it |
| --- | --- |
| `idle` | Standing with her lute: a gentle sway, blinks, a glance aside, and a little riff sung along to, with notes. |
| `walk` | One stride, plucking at the strings as she goes. |
| `sit` | Sitting on her heels with the lute on her lap, strumming slowly, then singing. |
| `sleep` | Napping on her heels, hugging the lute, her cap slipped down over her eyes. |
| `dance` | **Strum Along**: a strum on every beat, singing on one and grinning on the next. Also shown during the 15 built-in moves. |
| `dance_ballad` | **Ballad**: one slow strum a beat, eyes closed, swaying and singing softly. |
| `dance_jig` | **Jig**: a hop on every beat, kicking out one foot and then the other, strumming twice a beat. |
| `dance_grand_finale` | **Grand Finale**: quick strums as she crouches, a leap with the lute held high in a burst of notes and sparks, and a bow. |
| `drag`, `fall` | Being carried (legs kicking, the lute clutched to her) and falling (skirt and braid flying up). |

## Changing things

Each clip is a short function near the end of `make_frames.py` that returns a pose for any
moment. A pose can set (see `DEFAULT`): `eyes` (a pair: `"open"`, `"happy"`, `"closed"`,
`"wide"`, `"narrow"`, `"wink"`, or 0 to 1 for a blink), `mouth` (`"smile"`, `"sing"`, `"open"`,
`"grin"`, `"o"`, `"shout"`, `"firm"`, `"smirk"`, `"cat"`), `brows`, `look`, `tilt` and `nod` (the
head), `sway` (bending at the waist), `strum`, `flick` and `fret` (the hands on the lute), `lute`
(the lute moved and turned), `legs`, `crouch`, `seated`, `flare` (the skirt), `hat`, the spring
offsets `braid`, `feather` and `ribbon`, `fx` (music notes and sparks), and `squash`, `lean`,
`dx`, `dy` for the whole of her. Add a clip to `CLIPS`; a key starting with `dance_` appears
under **Dance move**.
