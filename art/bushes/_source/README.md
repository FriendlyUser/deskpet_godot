# How the bushes were made

The bushes in hide and seek (`engine/hide_and_seek.gd`, drawn by `ui/bush_art.gd`) come from one
picture of a grass bush, supplied by the project's owner, who said it is AI-generated (see
`docs/AI_DISCLOSURE.md`): `reference.webp` in this folder, 1200 x 896, on a black background with
no transparency.

`make_bushes.py` cuts the bush out and makes the three bushes the game uses, next to this folder:

| File | What it is |
| --- | --- |
| `bush_1.webp` | The whole bush, 480 pixels across. |
| `bush_2.webp` | A smaller, rounder bush cropped from its middle, a little yellower. |
| `bush_3.webp` | A tall, narrow bush cropped from its middle, a little darker and bluer. |

Each has a small `.import` file that tells Godot to keep the picture as it is ("Keep File"): the
app reads the pictures itself, as it does the buddies' sprite sheets. The game mirrors some
bushes and draws them at different heights, so up to six bushes on the floor never look the same.

**Taking the black away.** The darkest blades are a green close to black, so black cannot simply
be keyed out. Well inside the bush everything is kept solid, and black showing between the blades
there becomes a very dark green (the shade inside the bush), so a desktop never shows through the
middle of a bush. Near the outline a pixel is taken as grass laid over black: how much grass comes
from how bright it is, and its colour is divided by that, so no black fringe is left round the
blades. The two cropped bushes fade out along a dome at their sides, so they are round like the
whole one.

The app never reads this folder (its name starts with `_`, and `.gdignore` keeps Godot out of
it), and it is not part of the builds; it is here so the bushes can be made again.

## Making them again

Needs Python 3 with numpy and pillow.

```
python3 art/bushes/_source/make_bushes.py                  # writes bush_1.webp ... bush_3.webp
python3 art/bushes/_source/make_bushes.py --look look.png  # also draws them side by side, to look at
```

If the shapes change, keep `LOOK_ASPECT` in `engine/hide_and_seek.gd` (each bush's width for its
height) in step with them; the tests check it.
