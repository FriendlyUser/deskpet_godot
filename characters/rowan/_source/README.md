# How Rowan was made

Rowan is drawn by `make_frames.py`, out of shapes, with the drawing kit in `characters/_chibi`.
No picture went into him: nothing was traced, copied or used as a starting point. The app never
reads this folder (its name starts with `_`); it is here so the animations can be changed and
rebuilt.

## Rebuilding

```bash
pip install numpy pillow
python3 make_frames.py               # every clip and character.json, a few minutes
python3 make_frames.py idle dance    # only the clips named
python3 make_frames.py --sheet       # also sheet.png, every frame on one page
python3 make_frames.py --preview     # only preview.png: a few poses, for trying changes quickly
```

Then right-click a mate and choose **Character > Reload characters**.

## Who he is

A young swordsman: spiky chestnut hair (a darker layer of spikes behind the rest) with a
cowlick, round ears, amber eyes and a plaster on his cheek, and a long crimson scarf with a
fringe. He wears a navy tunic with an embroidered gold hem under a polished steel breastplate,
riveted and trimmed with gold, with a rowan leaf and its berries raised on it (the tree he is
named after); steel plates over his hips, a guard of three steel plates on his sword arm's
shoulder, leather bracers strapped on with gold studs, a belt with an oval gold buckle set with
a blue stone and a pouch, dark trousers, and brown boots with a strap and buckle. His sword is a
steel arming sword with a fuller, the bevel facing the light bright and the other dull, a gold
cross-guard with curled ends and a sapphire, a leather-wrapped grip and a gold pommel; its
scabbard, dark red leather with gold fittings, rides at his belt.

**Why he exists.** DeskDancer's swordsman, Sprig, is fan art of a video game character, so he
cannot go into a build that is sold. Rowan fills the same role (a cheerful chibi swordsman with
a spinning special move) as an original character, and was designed to share nothing with Sprig
or the character Sprig is drawn after beyond being a boy with a sword:

| | Sprig (DeskDancer) | Rowan |
| --- | --- | --- |
| Hair, ears | blond, pointed ears | spiky chestnut with a cowlick, round ears |
| Head | a long, floppy green cap | bare; a long crimson scarf at his neck |
| Face | blue eyes | amber eyes, a plaster on his cheek |
| Clothes | green tunic, brown belt and boots, a shield on his back | navy tunic, steel breastplate with a rowan leaf, steel shoulder guard, leather bracers, a scabbard at his belt |
| Sword | (the game's) | an arming sword with a sapphire in a gold cross-guard |
| Moves | Sword Pump, Spin Attack (charge, spin, glow) | Sword Swing, Whirlwind (wind gathers, two turns, a ring of wind), Knight's Salute |

## How it works

**His shape.** Everything is a shape: a run of points along a smooth curve, or (his hair) a run
of corners, each rounded off a little, so the spikes stay sharp. Each part is lit by the kit
(see `characters/_chibi/README.md`): a coloured edge, a gradient, soft bands of shadow on the
side away from the light and a rim of light, drawn four times larger than it is saved and
averaged down. His steel is lit harder than cloth (a stronger gradient, crisper shadow, a bright
streak), and whichever bevel of the blade faces the light is the bright one, so it stays right
as the sword turns.

**The sword.** Each clip says where his sword hand is and which way the blade points; his arm
reaches for the hand, bending at the elbow. The sword is drawn behind him, between his body and
his head (resting on his shoulder), or in front of his face (raised, or upright in a salute),
as the move needs.

**Turning round.** In Whirlwind his whole figure is squeezed sideways as he turns (by the cosine
of how far round he is), so his sword swings round with him; past a quarter turn the back of his
head is drawn instead of his face. Each frame of the spin is five moments of it laid over each
other, so the faster he turns the more he blurs. The ring of wind is an arc behind the point of
his blade, the part behind him drawn behind him.

**Springs.** The ends of his scarf and his cowlick hang on damped springs: when he hops, spins or
swings they are left behind, swing back and settle. Every clip is run through the springs a few
times before it is recorded, so the loops are seamless.

| Clip | When the app shows it |
| --- | --- |
| `idle` | At ease with his sword on his shoulder: blinks, a look about, and now and then a twirl of the sword, finished with a glint and a wink. |
| `walk` | One marching stride, the sword on his shoulder, his scarf streaming behind. |
| `sit` | Cross-legged with the sword across his lap, polishing the blade now and then. |
| `sleep` | Dozing where he sits, a bubble growing and shrinking at his nose. |
| `dance` | **Sword Swing**: up beside his head with a shout on one beat, a slash down to point ahead on the next. Also shown during the 15 built-in moves. |
| `dance_whirlwind` | **Whirlwind**: a crouch with the sword drawn back while the wind gathers, two turns with the blade held out in a ring of wind, and the sword held high in a burst of sparks. |
| `dance_knights_salute` | **Knight's Salute**: the sword upright before his face, a glint running up the blade, then swept down as he bows with his hand on his heart, and back on his shoulder with a wink. |
| `drag`, `fall` | Being carried and falling: eyes wide, legs kicking, sword and free arm waving. |

## Changing things

Each clip is a short function near the end of `make_frames.py` that returns a pose for any
moment. A pose can set (see `DEFAULT`): `eyes`, `mouth`, `brows` (`"soft"`, `"frown"`, `"up"`,
`"worried"`), `look`, `tilt`, `nod`, `sway`, `sword` (hand x, hand y and the blade's angle;
`RAISED`, `FORWARD`, `SALUTE` and `REST_SWORD` are ready-made), `layer` (where the sword is
drawn), `glow`, `off` (the other hand), `legs`, `crouch`, `seated`, `spin` and `smear`, the
spring offsets `scarf` and `ahoge`, `fx` and `fx_back` (effects in front of him and behind),
and `squash`, `lean`, `dx`, `dy`. Add a clip to `CLIPS`; a key starting with `dance_` appears
under **Dance move**.
