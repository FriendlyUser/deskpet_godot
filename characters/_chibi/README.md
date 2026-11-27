# The chibi drawing kit

`chibi.py` holds what Lark and Rowan's scripts share: shapes and smooth curves, a canvas that
draws each part with a dark edge and a band of cel shadow (four times larger, averaged down),
faces (eyes that blink, smile, widen and narrow, mouths, brows, blush), arms that reach for a
point and bend at the elbow, springs for hair, feathers and scarves, music notes, sparks and
streaks of wind, and the steps that turn clips into WebP sprite sheets and `character.json`.

The app never loads this folder (its name starts with `_`), and exports leave it out. Each
buddy's `_source/make_frames.py` adds its own folder's parent's `_chibi` to Python's path and
imports it. Needs numpy and pillow.

To make another buddy with it, copy `characters/lark/_source/make_frames.py` (or Rowan's) into a
new `characters/<name>/_source/`, change the colours, the shapes and the clips, and run it. See
`docs/MAKING_CHARACTERS.md` for how the app reads what it writes.
