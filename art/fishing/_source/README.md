# How the pond, the boot and the coin were made

Fishing (`engine/fishing.gd`, drawn by `ui/fishing_art.gd`) uses three pictures supplied by the
project's owner, who said they are AI-generated (see `docs/AI_DISCLOSURE.md`), each on a black
background with no transparency, 1200 x 896: `reference_pond.webp`, `reference_boot.webp` and
`reference_coin.webp` in this folder.

`make_fishing.py` cuts them out and makes the pictures the game uses, next to this folder:

| File | What it is |
| --- | --- |
| `pond.webp` | The pond with its bank, grass and pebbles, 640 pixels across. The game draws it squashed, lying on the floor beside the buddy. |
| `boot.webp` | The old boot, 256 pixels across, without its shadow or the grass by its heel. |
| `coin_16x1.webp` | The coin turning once round its upright axis, in 16 frames: the face narrows to the rim, then the back comes round. |

Each has a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the
app reads the pictures itself, as it does the bushes and the buddies' sprite sheets.

**Nothing of the black is left.** Around each picture every pixel that cannot be seen has the
colour of the nearest one that can (`bled`), saved exactly (WebP's `exact`). The app draws
the boot and the coin small, from smaller copies of the pictures (mipmaps) that mix in the
colour of the pixels round an edge even where they cannot be seen; left black, those pixels
would put a dark rim round the catch. How see-through each pixel is stays as it was, so the
boot's outline for the physics (below) does not change.

**Taking the black away.**
- **The pond** is cut out like the bushes. Everything bright enough is pond, bank or grass;
  that shape is closed a little and its holes filled, and well inside it everything is solid, so
  the desktop never shows through the water. Near the outline a pixel is taken as the pond laid
  over black: how much pond from how bright it is, its colour divided by that, so no black
  fringe is left round the grass. Specks far from the pond are dropped.
- **The boot** is the largest solid shape, closed and filled, then opened (shrunk and grown back
  by a few pixels): the grass by its heel and the bright rim of its shadow are thinner than that
  and go, while the boot keeps its shape. It is grown by a pixel to keep its dark outline, and its
  edge is softened. The edge's colour is the boot's own, carried out from just inside it
  (`carried_out`): the pixels it is made of are partly, and the outermost ones wholly, the black
  background, which would otherwise ring the boot with a dark line on a light desktop. Its
  shadow is left out: the game draws one under wherever the boot is.
- **The coin** is a circle, found from the bright part of the picture, with a smooth edge in the
  colour of its rim, carried out from just inside it as the boot's is; its shadow is left out too. Its turn is made from its face: the face is squeezed to the width the
  turn shows, the back is the face mirrored and a little darker, and between them the rim is
  drawn in the colour of the coin's edge, lit in the middle.

**The boot's outline for the physics.** The script prints the boot's outline, a dozen corners
round the cut-out, which `engine/fishing_catch.gd` keeps as `BOOT_HULL`: the boot bounces and
tumbles on those corners. If the boot ever changes, paste the new outline there.

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the pictures can be made again.

## Making them again

Needs Python 3 with numpy and pillow (about half a minute).

```
python3 art/fishing/_source/make_fishing.py                  # writes pond.webp, boot.webp and coin_16x1.webp
python3 art/fishing/_source/make_fishing.py --look look.png  # also draws them on grey, light and dark boards
```
