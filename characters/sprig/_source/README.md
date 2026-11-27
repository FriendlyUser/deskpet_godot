# Where Sprig comes from

Sprig, a little swordsman in a green cap, comes from the DeskDancer desktop app, where he was
animated from a single drawing commissioned and paid for by the owner of this project, who
holds the rights to it. Sprig is fan art of a Nintendo character; Nintendo had no part in this
pack. The app never reads this folder (its name starts with `_`), and it is not part of the
builds.

## How he was brought over

The desktop app keeps each animation as one animated WebP file, which Godot cannot read. They
were turned into sprite sheets (single WebP pictures, a grid of frames each) with the frame
timings written into `character.json`, by the project's own converter:

```bash
cp -r ../deskdancer/characters/sprig characters/sprig && rm -rf characters/sprig/_source
python3 tools/convert_animation.py characters/sprig --update --format webp --import-files --remove-originals
```

Every frame and every frame time is as it is in the desktop app (the idle animation lasts
14.29 s, the Spin Attack 2 s), and each animation keeps its anchor and its menu name. The sheets
are very slightly lossy in colour and exact in transparency. `sleep.png` was a single picture
already and was copied as it is.

## Changing the animations

The animations are made in the desktop app's repository, by `characters/sprig/_source/make_frames.py`
there, from the drawing and its cut-out. Rebuild them there, then run the two lines above again.
Any other character of the desktop app comes over the same way.
