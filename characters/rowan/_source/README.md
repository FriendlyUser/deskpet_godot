# How Rowan was made

Rowan is drawn by `make_frames.py`, out of shapes, with the drawing kit in `characters/_chibi`.
His look follows an AI-generated reference picture supplied by the project's author: the design (his shapes,
colours, clothes, sword, face and proportions) is taken from it by eye and rebuilt as code. No
pixel of that picture is used, nothing is traced, and the picture is not in the repository.
The app never reads this folder (its name starts with `_`); it is here so the animations can be
changed and rebuilt.

## Rebuilding

```bash
pip install numpy pillow
python3 make_frames.py               # every clip and character.json, a few minutes
python3 make_frames.py idle dance    # only the clips named
python3 make_frames.py --sheet       # also sheet.png, every frame on one page
python3 make_frames.py --preview     # only preview.png: a few poses, for trying changes quickly
python3 make_frames.py --showcase    # docs/rowan.png, his picture in the README, from the sheets in the pack
```

Then right-click a mate and choose **Character > Reload characters**.

`--showcase` reads frames back from the pack (so build the pack first) and lays them out as
the app's own `tools/showcase.gd` does: the floor shadow, the pool of light under a dance, and
each clip's name. It is there so the picture can be redrawn without starting the app.

## Who he is

A chibi swordsman with a head more than half his height, grinning, his sword held up high.

- **Hood.** Wine-red, worn up, with a small point sticking out at the back; it comes down
  round his neck in a cowl that lies in a roll on his chest.
- **Hair.** Dark navy, in layered bangs: points falling over his brow, the longest between
  his eyes and down the sides of his face, with pale blue dashes and dots of shine, and tufts
  that flick out over the hood's edge at each side.
- **Face.** Very large amber eyes with bright shines, one brow drawn down and the other
  raised, pink cheeks, and a wide grin with his teeth together and showing.
- **Clothes.** A wine-red tunic with pale piping along its hem, under a dark grey jerkin
  piped down both edges; two leather straps crossed on his chest (one buckled); a brown belt
  with a silver buckle, the belt's end hanging from it, and a pouch on his hip; a small steel
  plate on each shoulder; grey trousers and dark boots with turned-down cuffs.
- **Cape.** Long and black, lined in charcoal, falling to his calves with a pointed hem.
- **Arms.** His sword arm (on the left of the picture; he faces right) has a sleeve to the
  elbow, then a black forearm wound round with leather straps and a black fingerless glove.
  The other sleeve is longer, to the cuff of its glove; that fist is on his hip.
- **Sword.** Broad and straight: a pale steel blade with a darker groove (a fuller) down its
  middle, two hard bars of shine across it and a bright bevel on the side facing the light; a
  black cross-guard with a gold collar at the blade; a grip wrapped in leather; a dark pommel.

## How it works

**His shape.** Everything is a shape: a run of points along a smooth curve, or smooth runs that
meet at sharp corners (the point of his hood, the points of his hair). Each part is lit by the
kit (see `characters/_chibi/README.md`): a gradient, a band of shadow on the side away from the
light with a deeper band at its edge, and a rim of light, drawn four times larger than it is
saved and averaged down. Here the bands of shadow are nearly hard-edged and every edge is
nearly black, for the bold outline and cel shading of the reference; his steel is lit harder
still.

**The hood.** His hood is one shape with a hole in it: its outside, joined to the edge of the
opening round his face. It is drawn after his face and hair, so it overlaps the top of his
hair and casts a shadow on it; the tufts at the sides are drawn after it, so they lie over it.
The join in the shape is under his chin, where the cowl, which belongs to his body and not his
head, covers it: when he nods, his chin sinks into the cowl.

**The sword.** Each clip says where his sword hand should be and which way the blade points.
His arm reaches for the place, bending at the elbow, and the sword is drawn in the hand
wherever the arm got to, so it cannot leave his hand. The elbow can pass from one side of the
arm to the other in the middle of a swing: between the two the arm is drawn foreshortened, as
if it pointed at us. The sword is drawn behind his body, behind his head, or in front of
everything, as the move needs.

**Swings.** A swing is a list of moments (where the hand is and the blade's angle) with how it
gets from each to the next: easing, gathering speed into a cut, or losing it in a settle. So a
cut is drawn back first, lands hard, runs a little past and shivers to a stop. When the blade
has turned far enough in the last few hundredths of a second, the path it took is drawn as a
crescent of light, brightest at the blade and fading behind it. That crescent is laid over the
finished frame, see-through and with no outline.

**Turning round.** In Whirlwind his figure is squeezed sideways as he turns (by the cosine of
how far round he is; his body is never drawn thinner than it is side on, and his head, being
round, narrows less), and his sword goes round with him. Past a quarter turn he is drawn from
behind: the back of his hood with its point hanging down, and his cape over everything.
Each frame of the spin is five moments of it laid over each other, so the faster he turns the
more he blurs. The ring of wind is an arc behind the point of his blade, the half of it on his
far side drawn behind him.

**Springs.** His cape, the point of his hood, the tufts of his hair and his pouch hang on
damped springs: when he hops, spins or swings they are left behind, swing back and settle.
Every clip is run through the springs a few times before it is recorded, so the loops are
seamless. The cape is also thrown wide by a spin or a fall, ripples a little as it hangs, and
gathers up and spreads on the floor when he sits.

| Clip | When the app shows it |
| --- | --- |
| `idle` | As in the reference: sword held high, a fist on his hip. He breathes, blinks and glances aside; now and then he swings the sword down to level it ahead of him, a glint running along the blade, and swings it back up with a wink. |
| `walk` | One marching stride, feet planted, the sword bobbing, his free arm swinging, his cape streaming behind. |
| `sit` | Cross-legged on his cape with the sword slanted across his lap, polishing the blade with a cloth now and then, then lifting it to see it shine. |
| `sleep` | Dozing where he sits, his head sunk in his hood and nodding with his breath, a bubble growing and shrinking at his nose. |
| `dance` | **Sword Swing**: the sword thrust up with a shout and a hop on one beat; drawn back over his shoulder; a cut down across himself on the next, leaving a trail of light; and an upward cut back. Also shown during the 15 built-in moves. |
| `dance_whirlwind` | **Whirlwind**: a crouch with the sword drawn back while the wind gathers, two turns with the blade held out in a ring of wind and his cape thrown wide, and the sword thrust high in a burst of sparks. |
| `dance_knights_salute` | **Knight's Salute**: the sword upright before his face, a glint running up the blade, then swept down and out to his side as he bows with his hand on his heart, and back up high with a wink. |
| `drag`, `fall` | Being carried and falling: eyes wide, legs kicking, sword and free arm waving, his cape and the point of his hood streaming after him. |

The idle clip is never taller than the standing pose (his sword is at its highest when he
stands still, and the flourish only brings it down), which is what keeps `height` in
`character.json` at 162.

## Changing things

Each clip is a short function near the end of `make_frames.py` that returns a pose for any
moment. A pose can set (see `DEFAULT`): `eyes`, `mouth` (`"grin"` is his own; the kit has
`"smile"`, `"shout"`, `"open"`, `"o"`, `"firm"`, `"cat"`...), `brows` (`"cocky"` is his own;
`"soft"`, `"frown"`, `"up"`, `"worried"`), `look`, `tilt`, `nod`, `sway`, `sword` (hand x, hand
y and the blade's angle; `REST_SWORD`, `RAISED`, `SALUTE`, `POINT` and `LAP` are ready-made),
`layer` (where the sword is drawn), `elbow`, `trail`, `glow`, `off` and `off_elbow` (the other
hand), `off_over` and `rag` (that hand over the sword, with a cloth), `legs`, `feet`, `crouch`,
`seated`, `spin` and `smear`, `flare` (the cape thrown out), the spring offsets `cape`,
`hoodtip`, `hair` and `pouch`, `fx` and `fx_back` (effects in front of him and behind), and
`squash`, `lean`, `dx`, `dy`. `track` makes a swing from a list of moments, and `swing_trail`
its smear. Add a clip to `CLIPS`; a key starting with `dance_` appears under **Dance move**.
