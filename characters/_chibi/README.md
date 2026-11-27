# The chibi drawing kit

`chibi.py` holds what Lark and Rowan's scripts share: shapes and smooth curves, a way of
lighting them, faces (eyes that blink, smile, widen and narrow, mouths, brows, blush), arms
that reach for a point and bend at the elbow, springs for hair, feathers and scarves, music
notes, sparks and streaks of wind, and the steps that turn clips into WebP sprite sheets and
`character.json`.

**Light.** Every part is lit the same way, from up and to the left, which is most of what makes
flat shapes look round:

- `Tone(colour)` works out the colours a colour takes: its shadow (the colour multiplied by a
  soft lilac, so shadows are darker, cooler and richer, not grey), a deeper shadow, its light
  (taken towards a warm white), a cool rim of light, and its edge (a deep version of itself, so
  outlines are coloured rather than black). Any of them can be given instead, for skin, metal
  and so on.
- `Canvas.paint(shapes, tone)` draws a part: its edge (heavier on the side away from the light),
  a gradient across it, a band of shadow on its far side as wide as a share of the part's
  thickness and a deeper band at its very edge (both with soft edges), and the rim of light.
- `Canvas.cel(shapes)` shades a part drawn flat first, with stripes or a pattern on it, the same
  way; `darken` casts a soft shadow from one part onto what is under it (hair on a forehead, a
  hat on hair, a chin on a neck, a lute on a body); `soft` lays on soft light; `shine` draws the
  ring of light across shiny hair; `dashes` and `along` place stitching and embroidery.
- `finish` averages the drawing (made four times larger) down, and puts a dark line round the
  whole figure, so it stands out on any desktop.

Clips are drawn on every processor the computer has (set `CHIBI_SERIAL=1` to draw one frame at
a time).

The app never loads this folder (its name starts with `_`), and exports leave it out. Each
buddy's `_source/make_frames.py` adds its own folder's parent's `_chibi` to Python's path and
imports it. Needs numpy and pillow.

To make another buddy with it, copy `characters/lark/_source/make_frames.py` (or Rowan's) into a
new `characters/<name>/_source/`, change the tones, the shapes and the clips, and run it. See
`docs/MAKING_CHARACTERS.md` for how the app reads what it writes.
