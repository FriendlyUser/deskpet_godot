# Making your own character

There are two kinds of character, and you can make either:

- **A picture character**, like Kori the ice cube: a folder of images. No programming at all.
  Anyone can do this, including people who only have the finished app.
- **A drawn character**, like Remix the DJ: a GDScript file that draws the character with
  simple shapes. Every arm and leg then follows the dance moves. This needs the Godot project.

Only use artwork you made or have permission to use.

**The easy way: Buddy Studio.** Right-click a mate and choose **Character > Buddy Studio...**,
start the finished program with `--studio` (or its `Open Buddy Studio.cmd` / `open-buddy-studio.sh`
launcher), or open `tools/buddy_studio.tscn` in Godot and press **F6**. It works the same in
the finished program on Windows, Linux and macOS as in Godot. It makes new buddies, imports
pictures, GIFs, folders and .zip files, adds sprites to a buddy, sets up every animation by
pointing and clicking, previews it, exports GIFs and PNGs, and writes prompts for AI image tools
([AI_PROMPTS.md](AI_PROMPTS.md)). Everything below is what it does for you, for when you want to
know or prefer to work by hand.

---

## Part 1: Picture characters

### The quick version

One image is enough. Make a folder with a picture called `idle.png` in it:

```
my-character/
    idle.png
```

That gives you a character that stands, waddles around, sits, naps and does all 15 dance
moves, because the app moves the picture about as a whole.

Use a **transparent background**: PNG and WebP keep transparency. If a picture has no
transparency at all and its four corners are the same colour, that colour is removed
automatically, working inwards from the edges, so a drawing on a plain white or green backdrop
also works. A photo with a busy background will not.

### Where to put the folder

- **Drag it onto a mate** (the folder, a .zip of it, or just its pictures and GIFs). It is
  checked, copied into your characters folder, and the mate turns into it.
- **In the app:** right-click a mate and choose **Character > Open characters folder**. Put
  your folder in there, then choose **Character > Reload characters**. Your character is now
  in the **Character** menu.
- **The inbox:** anything put in the inbox folder (**Character > Open inbox folder**) is added
  automatically after a few seconds. See [AUTOMATION.md](AUTOMATION.md) for the inbox and the
  command line.
- Where new buddies go is shown on the **Settings** page ("Your characters"), which can open
  that folder or change it. Which folders are searched can be set for a whole build in
  `config/buddy_config.json` (see [CUSTOMIZING.md](CUSTOMIZING.md)).
- **In the Godot project:** put the folder in `res://characters` to ship it with the app (see
  "Exporting" in the [README](../README.md) for one setting to change on its pictures). A buddy
  that comes with the app also has its own break reminder: add a `break.message_<folder name>`
  label to `app/labels.gd` and to each file in `config/translations/` (the tests check that
  every buddy in `res://characters` has one, in every language).
- **Anywhere else**, while testing: start the app with `-- --characters <the folder holding it>`.

A folder in the user's characters folder wins over one of the same name in the project, so
users can replace a character that comes with the app. Folders whose names start with `.` or
`_` are skipped everywhere: that is the place for working files (Kori keeps its scripts in
`_source`).

**You do not have to write any of the settings below by hand.** The animation editor
(`tools/animation_editor.tscn`, press **F6**) lets you pick a character, point each animation at
its picture, set the grid, the speed and the feet by clicking, watch it play, and save. The rest
of this part explains what it writes, for when you want to know or prefer a text editor.

The fastest way to start is to copy the template: `res://characters/_templates/image_pack`
is a complete character made of every kind of file described below. In Buddy Studio, press
**New buddy...** and choose *The example pictures*; then replace them one by one with
**Animations > Replace this animation's pictures...**. By hand: copy the folder, rename it,
and replace its pictures with yours. In the Godot editor, `tools/new_character.gd` also does the
copying: open it, set `NAME` at the top, and choose **File > Run**.

**Changing a buddy that ships with the app** ("update an existing model"): in Buddy Studio pick
it and press **Make an editable copy...**. The copy goes in your own characters folder; give it
the same folder name (or update it through the inbox) and it replaces the original everywhere.

### Adding animations

Name each file after what it is for. Everything is optional except some kind of idle.

| File name | Used when the mate is |
| --- | --- |
| `idle` | standing still |
| `walk` | wandering along the floor |
| `sit` | sitting |
| `sleep` | napping (if there is none, `sit` is used) |
| `drag` | being carried by the mouse (if there is none, `fall` is used) |
| `fall` | dropping through the air (if there is none, `drag` is used) |
| `dance`, `dance_anything` | each one becomes its own entry under **Dance move** |
| `action_anything` | each one becomes its own entry under **Actions** (see below) |
| `react_pet` | being petted (if there is none, `idle` is used, rocking gently) |
| `react_eat` | eating a treat (if there is none, `idle` is used, taking bites) |
| `fish_hold` | fishing, holding the rod while it waits for a bite (a loop); its `grip` says where the hand is (see below) |
| `fish_reel` | fishing, reeling in, leaning back and tugging (a short loop); with its own `grip` |
| `fish_stow` | fishing, putting away what it holds (a sword, a lute) before it takes up the rod; played once |
| `fish_unstow` | fishing, taking it out again as it puts the rod away; played once |
| `fish_walk` | fishing, walking to its catch and back with the thing put away and its hands free (a loop, like `walk`) |
| any other name | also becomes a dance, so no animation goes to waste |

Other common names work too: `stand` and `standing` mean `idle`, `run` and `walking` mean
`walk`, `nap` means `sleep`, `hold` and `grab` mean `drag`, and so on. Upper and lower case,
spaces and dashes do not matter (`Ice Skate.png` is the dance `dance_ice_skate`).

A missing animation is covered by the idle picture plus built-in motion. When you do supply
`walk`, the built-in waddle is switched off so your frames are shown as drawn. The plain `dance`
animation is shown during all 15 built-in moves (which add their own body motion on top);
`dance_something` animations are dances of their own, shown exactly as drawn.

**Actions.** An animation named `action_something`, such as `action_take_a_bow`, is something the
mate *does* rather than a dance: it is played once through at its own speed, with no music notes
and no dance floor, and then the mate goes back to standing about. It is in the right-click menu
under **Actions**, and the mate also does one now and then on its own (unless **Do actions on its
own** is off). Start and end an action standing as in your idle picture, so the mate goes into it
and comes out of it without a jump. An action can take the mate across the screen: draw it
running (or skating, or flying) on the spot, in the middle of the picture, and say in
`character.json` how far it has really got at each moment with `travel` (below); the app moves the
mate by that much while it plays, and plays it the other way round where the screen has no room
for the journey. Kori's **Skate Off** is one (`action_skate_off`, drawn by
`characters/kori/_source/make_frames.py`).

**Petting and treats.** Every buddy can be petted and given treats with no extra pictures: it
stands as in its idle picture, and the app adds the motion, the hearts, the treat and the crumbs.
To draw your own, add `react_pet` (looped while it is petted, for a second or two after each
stroke) or `react_eat` (looped for the 2.5 seconds it takes to eat a treat). The treat itself is
always drawn by the app, held at the buddy's mouth (`mouth` in `character.json`, below), so
leave room for it there rather than drawing one. A clip of your own is shown as drawn: the app
adds no rocking, squashing or hopping to it, only the hearts and, while eating, the treat and its
crumbs. (Panda has both clips: `characters/panda/_source/make_frames.py` draws them.) So that your bites match the treat: it drops in over the first 0.45 seconds, is bitten
at 0.8, 1.2 and 1.6 seconds (getting smaller each time, with crumbs), and hearts come out at
1.8 seconds. Both are optional, and a build without petting or treats never shows them.

**Fishing.** The app draws the rod, the line and the float itself, at the hand: give
`fish_hold` and `fish_reel` a `"grip"` in `character.json`, the point in a frame where the hand
holds the rod, in the frame's pixels like `anchor`, the same in every frame (keep the hand on it
as the buddy breathes, leans and tugs). The rod runs from 0.2 heights behind the grip to a whole
height ahead of it, 35 degrees above level towards the way the buddy faces (60 while reeling in,
the tip bent down), and a fist in the colour of the picture at the grip is drawn over its handle,
so the hand seems to hold it. Keep the face clear of where the rod goes. The app also holds the
rod up higher: 88 degrees as it lands a catch, 75 to 85 as it watches the catch come to rest,
takes the rod up again or packs up, and 118 at the top of a cast. Then it never goes steeper than
the angle that keeps it clear of the face, so say where the face is in each clip with `faces` in
`character.json` (below); with hands under the chin, the rod stays lower. `fish_hold` is shown while
it waits for a bite (every bundled buddy's is a 4-second loop at 10 frames a second: breathing, a
blink or two, eyes on the float), and `fish_reel` while it reels in (a 0.8-second loop at 15 frames
a second with two tugs, leaning back). `python3 tools/fishing_preview.py characters/<id>` draws a
buddy's frames with the rod at its grip, the way the app will, with the face as a red circle;
`--angle 88` shows the rod held up, and `--clip idle --grip x,y` tries a grip on any clip before the
fishing clips exist. A buddy without them still fishes: it stands as when idle and props its rod on
a forked stick in front of it. A character drawn in code says where its hand is with `grip()`
(Remix's is an example).

Once its catch has landed on the bank, the buddy puts its rod down (the app stops drawing it),
walks over to the catch in its `walk` clip and picks it up: it stands in its `fish_hold` clip with
no rod in its hands, leaning a little towards the catch, which rises to hang just below the grip.
So `fish_hold`'s hands should look right with nothing in them too. It holds it up for a moment
(cheering for a coin, shaking its head at a boot), the catch vanishes, and it walks back and
takes up its rod again.

**Putting something away to fish.** A buddy whose picture holds something (a sword, a lute, a twig)
can put it away first, with three more clips. `fish_stow` is played once as it sets up: from the
first frame of `idle` (the picture) to the first frame of `fish_hold`, putting the thing out of
sight and bringing its hands to the grip. (Sent fishing, the buddy carries on with `idle` until
`fish_stow` can be shown, and if `idle` comes round to its first frame within 5.5 seconds, it
finishes it first, so as to go from one to the other without a jump. Further from it, it jumps, as
at any change of clip.) Only once it has ended does the app draw the rod. `fish_unstow` is played
once as it packs up, the other way: from the first frame of `fish_hold` (no rod drawn now) back to
the first frame of `idle`, though it starts from whatever frame of `fish_hold` is showing then. The
app goes from one clip to the next with no cross-fade, so the frames where they meet should match.
(Stopped half way through `fish_stow`, the buddy finishes it, then plays `fish_unstow`.) `fish_walk`
replaces `walk` while the thing is away, on the way to the catch and back: the same steps as `walk`
(the buddy moves along at the same speed), with its hands free. `fish_hold` and `fish_reel` should
then not show the thing at all. The app plays `fish_stow` and `fish_unstow` once through, as it does
actions, even without `"loop": false` in `character.json`, and holds the last frame until the next
clip comes, so reach the end pose by the last frame. Give all three or none: **Check characters**
says which one a buddy is missing. Twiga, Lark and Rowan are examples (their
`_source/make_frames.py`).

An animation can be supplied in two ways:

1. **A sprite sheet**: one picture holding a grid of frames of the same size, read left to
   right, then top to bottom. Put the grid size at the end of the name: `walk_8x1.png` is
   8 columns by 1 row, `dance_spin_4x3.png` is 4 columns by 3 rows.
2. **A folder of frames**: `walk/001.png`, `walk/002.png`, ... played in name order
   (`frame2` comes before `frame10`).

**Sprite maps.** Several animations can also share one big picture. Say `hero.png` is a grid 8
frames across and 4 rows down, with walking in the first row and a dance in the third. In
`character.json` (or in the animation editor) each animation says which part it uses:

```json
"clips": {
  "walk":       { "file": "hero.png", "columns": 8, "rows": 4, "row": 0 },
  "dance_spin": { "file": "hero.png", "columns": 8, "rows": 4, "start": 16, "count": 6 }
}
```

`"row"` takes one whole row (rows count from 0 at the top). `"start"` and `"count"` take any run
of cells: cells are numbered from 0 at the top left, going across and then down. For a sprite
map whose frames are not on a grid, list the rectangle of each frame instead:
`"frames": [[0, 0, 64, 64], [64, 0, 64, 64]]` (x, y, width, height, in pixels; the frames
should all be the same size).

Draw every animation at the same size as your idle picture, so the character does not grow or
shrink between them. Empty margins are trimmed automatically, and the bottom middle of the
drawing is taken to be the point between the feet. If that guess is off (a character holding
something out to one side, say), set an `anchor` in `character.json` (below).

### Animated GIFs

Animated GIFs are converted for you whenever they are added: dropped on a mate, put in the inbox,
imported or added as sprites in Buddy Studio, or given to `--add-character`. Each GIF becomes a
sprite sheet (`walk.gif` becomes `walk_8x2.png`, say) with its exact frame timing written into
`character.json`, and the original is kept in the buddy's `_originals` folder. The converter is
plain GDScript (`toolkit/gif_decoder.gd`), so nothing needs installing.

A GIF copied into a buddy's folder by hand is not converted (the app says so in
**Character > Check characters...**); add it with one of the ways above instead.

Godot reads only the first picture of an **animated WebP** or **APNG**. For those, use the
Python converter in `tools` (it needs Python and Pillow):

```
pip install pillow
python3 tools/convert_animation.py my-character/ --update
```

That converts every GIF and WebP in the folder into a sheet, and writes how long each frame is
shown into `character.json`. Then move the original files out of the folder.

### Exporting animations

Buddy Studio's **Export GIF / PNG** tab saves any animation as an animated GIF, a PNG sprite
sheet or one PNG per frame, at any size. It can also record a **performance**: any buddy (drawn
ones too) doing any dance move, walking or napping, with its shadow and sparkles, on a
transparent background. Sheets are named the way the app reads them (`walk_8x1.png`), so an
exported sheet can go straight into another buddy. From the command line:
`--export kori --clip walk --format gif` (see [AUTOMATION.md](AUTOMATION.md)).

### character.json (optional)

Add a file called `character.json` to the folder to adjust things. Every setting is optional,
and you may write `// comments` in it.

```json
{
  "name": "My Character",
  "height": 150,
  "facing": "right",
  "mouth": [0, 0.5],
  "pixelArt": false,
  "fps": 10,
  "removeBackground": "auto",
  "tolerance": 28,
  "normalize": false,
  "clips": {
    "walk": { "file": "walk.png", "columns": 8, "rows": 1, "fps": 12 },
    "dance_spin": { "folder": "spin", "name": "Spin", "fps": 15, "loop": true },
    "sleep": { "file": "nap.png", "scale": 0.9, "anchor": [64, 120] },
    "dance_wave": { "file": "wave_5x1.png", "name": "Wave", "durations": [100, 100, 400, 100, 100] }
  }
}
```

For the whole character:

| Setting | Meaning |
| --- | --- |
| `name` | Name shown in the menu. Defaults to the folder name. |
| `height` | Height on screen in pixels at 100% size. Default 150. |
| `facing` | Which way the artwork faces, `"right"` or `"left"`. It is mirrored when the mate walks the other way. |
| `mouth` | Where the mouth is, as `[forward, up]` in character heights: forward of the middle, the way the artwork faces (a negative number is behind the middle), and up from the feet. A treat is held there while it is eaten. Default `[0, 0.5]`, about right for a chibi; Kori's is `[-0.08, 0.35]`, Ember's `[0, 0.28]`. The scripts that draw the bundled buddies keep it when they rebuild a pack. |
| `faces` | Where the face is in each fishing clip, so that the rod held up keeps clear of it: `{"fish_hold": [forward, up, size], "fish_reel": [...]}`, the middle of the face like `mouth`, and how far the face reaches from there, all in character heights. Take in the eyes and the mouth in every frame. For a clip it does not list, the face is taken to be 0.07 heights above the mouth and 0.17 in size. Twiga's are `{"fish_hold": [0.1, 0.65, 0.16], "fish_reel": [0, 0.67, 0.17]}`. The scripts that draw the bundled buddies keep it too. |
| `pixelArt` | `true` keeps hard pixel edges when scaled up. |
| `fps` | Frames per second for sheets and frame folders. Default 10. |
| `removeBackground` | `"auto"` (default), `false` to never touch the pictures, or a colour such as `"#00ff00"` to remove that colour even from pictures that already have transparency. |
| `tolerance` | How close to the background colour a pixel must be to be removed, 0 to 200. Default 28. |
| `normalize` | `true` scales every animation to the same height as idle. Useful when your pictures come in different sizes. |
| `hats` | Where a hat sits ([Hats and colours](#hats-and-colours) below), for the animations where the place found in the pictures is not right: `{"walk": false}` for no hat in that animation; `{"sit": [forward, up, width]}` for one place in every frame, in character heights like `mouth` (a fourth number tilts it forward, in degrees); or `{"dance_spin": {"hold": [[12, 22]], "hide": [[40, 50]], "turn": [[30, 34]], "shift": [forward, up], "tilt": degrees, "width": w}}` (any of them) to keep the hat where it was before frames 12 to 22 (counting from 0), leave it off in frames 40 to 50, turn it round with the buddy in frames 30 to 34, where it spins round like a coin (it goes straight from where it is before them to where it is after them, and narrows as the buddy does), or move, tilt or size it in every frame. The scripts that draw the bundled buddies keep it. |
| `hatWidth` | How wide a hat is, in character heights. Without it, about as wide as the top of the head in the idle animation. |
| `hatUnder` | Anything on top of the head narrower than this many character heights is under the hat, not under its brim: a bun of hair, say (Hana's is `0.26`). Default `0.16`, which leaves out ears, horns, tufts and the tips of a flame. |
| `skin` | The colours of its skin, such as `["#de9666", "#e8a47a"]` (at most four): a colour variant leaves them, and colours near them (their shading), as they are, so a person keeps their own face and hands. |
| `mainColour` | The colour it mostly is, such as `"#7a9a5a"`, if the guess from the idle picture is wrong: a colour variant turns that colour into its own (see below). |

For each animation, inside `clips` (the name on the left is the animation, as in the table of
file names above):

| Setting | Meaning |
| --- | --- |
| `file` or `folder` | Where the frames are, inside the character's folder. |
| `columns`, `rows` | The sprite sheet's grid, if it is not in the file name. |
| `count` | How many cells of the sheet are used, if not all of them. |
| `start` | The first cell used, counting from 0 at the top left. Default 0. |
| `row` | Use one whole row of the sheet (0 is the top row). Short for `start` and `count`. |
| `frames` | Instead of a grid: a list of `[x, y, width, height]` rectangles, one per frame. |
| `fps` | Frames per second for this animation. |
| `durations` | How long each frame is shown, in milliseconds, one number per frame. Overrides `fps`. |
| `loop` | `false` plays it once and holds the last frame. Default `true`, except for an action, which plays once. |
| `name` | Menu name for a dance or an action. Defaults to the file name in words (`dance_ice_skate` is "Ice Skate"). |
| `travel` | For an action that goes somewhere: a list of `[seconds, distance]` pairs saying how far the mate has got by each moment, in the character's own heights, positive to the right of the picture, with straight lines between: `"travel": [[1.0, 0], [3.0, -2.5], [5.0, 0]]`. It starts at 0, stays where the last pair leaves it, and goes no further than 20 heights. |
| `scale` | Size multiplier for this animation only. |
| `anchor` | `[x, y]`: the point between the feet, in pixels of one frame, if the automatic guess is off. |
| `grip` | `[x, y]`: for `fish_hold` and `fish_reel`, where the hand holds the fishing rod, in pixels of one frame (see "Fishing" above). |

Kori's own `character.json` (in `res://characters/kori`) is a real example with sheets,
durations and anchors.

### Hats and colours

A mate can wear a hat and be shown in other colours (**Hat** and **Colour** in its menu). Nothing
needs to be drawn for either.

**Hats** sit on the top of the head, wherever it is in each frame: as each animation is loaded,
the top of the drawing is found in every frame, passing over anything floating above it (a ball,
a note, a moon) and anything thin sticking up (ears, horns, a sword held up). Something held up
over the head, a cartwheel or a buddy that turns into bats can fool it, and a buddy that spins
round like a coin needs to say so for its hat to turn with it (`turn`), so put a hat on your buddy
on the desktop and watch it in each of its animations (**Dance move** and **Actions** in its menu
play each one), and use `hats` in `character.json` where it is wrong. `--check-character` says
where the hat usually is in each animation, in the frames' pixels.

**Colour variants** turn the colour your buddy mostly is into the variant's own colour (a rose
pink, a mint green...), and every other colour round the colour wheel by as much, as a palette
swap does: lightness, shading and outlines stay. A person's skin should not turn green, so list
its colours in `skin` (pick them from the picture's face: the middle tone and its shadow).

A drawn character says where its hat goes with `hat_spot(frame)`, and sets `hat_width` and
`main_colour` in `_init` (see the template, and Remix, whose hat sits on his headphones and tilts
with his head).

### Making one with a script

The buddies that come with the app (all but Remix) are not made from picture files by hand: a
Python script in each one's `_source` folder makes every frame, and writes the sheets, their
`.import` files and `character.json`. There are three ways, and you can copy any of them.

**Drawn from shapes.** Kori, Ember, Lightbulb, Scarecrow, Jester and Frankie are drawn from
nothing but shapes. (Scarecrow, Jester and Frankie follow an AI-generated reference picture for
their look; the script still draws everything.) Scarecrow's, Jester's and Frankie's use
`tools/chibi_art.py`, drawing tools for this kind of 2D chibi buddy (numpy and Pillow only):
smooth shapes, cel shading and rim light, eyes, brows and mouths, arms that bend at the elbow,
cloth that swings on springs, and `build_pack`, which draws each clip, saves frames that do not
change only once, and writes the pack. Each clip is a short function from time to a pose and one
`render` function draws any pose, so a new dance is a new function and a line in `CLIPS`. To
start your own, copy one of those `_source` folders into a new buddy's folder.

```bash
cd characters/scarecrow/_source
python3 make_frames.py                 # every animation (a few minutes)
python3 make_frames.py idle walk       # only these
python3 make_frames.py --sheet         # also sheet.png, a few frames of every animation
python3 make_frames.py --showcase      # the picture in the README (docs/scarecrow.png)
```

A clip given a pixel factor below 1 in `CLIPS` is saved at that fraction of the size, and gets
a `scale` in `character.json` so the app draws it back up to size: that is how the
ten-second dances keep their memory down.

**From one picture, as a puppet.** Pebble, Lark, Rowan, Biscuit, Mochi, Twiga, Kibo, Hana,
Sherlock and Dracula each start from a single finished picture of the character (`reference.*`
in the `_source` folder, though Sherlock's and Dracula's are not kept in the repository; theirs
were made by the app's author with an AI image generator). Twiga's and Kibo's are the two halves
of one picture of the pair. The script cuts the picture into parts (a head, arms, legs, a cape,
whatever is held), paints in what each part covered, and moves, turns and bends the parts frame
by frame like a cut-out puppet. Standing still, the buddy is the picture, line for line. Use
this when you have one picture you love and want it to move without it being redrawn.

There are two kits for it, written at the same time for different buddies; either can be
copied. Pebble, Lark, Rowan, Biscuit, Mochi, Twiga, Kibo and Hana use `tools/puppet_art.py`,
and `build_pack` from `tools/chibi_art.py` writes their packs as above. Sherlock and Dracula use
`tools/paper_puppet.py`, which also builds the pack itself, at 30 frames a second.

With `tools/puppet_art.py`:

1. Put the picture in `characters/<name>/_source/`, with an empty file called `.gdignore`
   beside it so that Godot does not import it. A plain background of one colour is easiest to
   cut away.
2. Copy the script of the buddy most like yours (Pebble: a round animal; Lark: a person holding
   something across the body; Rowan: a person with a cape and something held up; Biscuit: a
   four-legged animal, sitting, that also gets up on its legs to walk and lies down; Twiga: an
   animal sitting up like a toddler with something held in its front hooves, that gets up on its
   hind legs to walk, folds its legs under it to rest and has a long neck that bends; Kibo: an
   animal that faces you, whose arms are its outline at the sides, with no line where they join
   the body; Hana: a person in a flared skirt on a dark background, standing on one foot, with a
   raised hand bent at the elbow and the legs to walk on made from the leg she stands on). Every
   number in it that is a place in the picture has to be read off your picture again: the parts'
   shapes, the joints they turn about, and where the feet stand. Biscuit's script also shows two
   harder cases: a picture on white paper of an animal with white fur, where the places the two
   meet are marked by hand; and a picture that looks to the left (its pack says
   `"facing": "left"`, and the app mirrors it to walk to the right). Mochi, a round cat facing
   us, shows how to give a puppet what its picture does not have: a tail painted from shapes and
   hidden behind the body until it swings out, ears that bend from their base because nothing
   separates them from the head, and front paws that, held up high, are drawn as new parts (a
   painted forearm, and the sole of a hind paw, made smaller, for its palm).
3. Look at the parts by themselves and at the buddy on white, on green and on black before
   building everything; the top of each script lists its quick looks.

```bash
cd characters/lark/_source
python3 make_frames.py --parts parts.png   # every part by itself
python3 make_frames.py --check             # is the first idle frame still the picture?
python3 make_frames.py --still still.png   # at rest, large, on white, green and near-black
python3 make_frames.py                     # every animation (about three and a half minutes)
```

With `tools/paper_puppet.py` (each buddy's `_source/README.md` tells its own story):

1. **Off the paper.** `lift()` takes the figure off its background, and off the shadow drawn
   under its feet, with a soft edge that carries none of the background's colour.
2. **Cut along the drawn lines.** A `Cut` splits the figure into parts (head, eyes, brows,
   mouth, arms, legs, coat...), the one in front first. A part is an outline: a list of
   points, between which the script follows the drawn line by itself (`free()` points are
   joined by straight cuts instead). To find the points, enlarge a piece of the picture with a
   labelled grid and read them off:

   ```bash
   python3 tools/paper_puppet.py grid reference.jpg piece.png 300,400,660,600
   ```

3. **Paint in what was hidden.** A part's outline goes round all of it, the bits behind other
   parts included. Those bits are painted in from the part's own colours and grain, and given
   the outline they would have had. They only show when a part moves.
4. **Pose it.** A pose says where each part is: moved, turned about a joint, and bent softly
   where some of it should follow one joint and some another (a hand at the wrist, a cape
   hanging from an arm). Eyes close by moving their own lashes. Things the picture does not
   have (a bat, a violin, an open mouth) are painted by the script in the picture's style.
5. **Animate it.** Each clip is a short function from time to a pose. The kit's own
   `build_pack` draws every clip at 30 frames a second, working out each pixel from where in
   the picture it comes from, so parts move by fractions of a pixel and nothing snaps; it
   measures how steadily each clip moves and says so; it times each change of frame to fall
   between the instants the app draws at, so that no frame is shown twice or skipped (which is
   why a clip that loops while moving ends with its first frame once more, for a moment); and
   it deletes the pack's old sheets before writing the new ones.

```bash
cd characters/dracula/_source
python3 make_frames.py                 # every animation (about five minutes)
python3 make_frames.py idle walk       # only these
python3 make_frames.py --parts p.png   # the picture cut into its parts, to check the cut
python3 make_frames.py --outlines p.png                    # the picture with every part tinted and outlined
python3 make_frames.py --preview p.png idle 1.5 2.0 2.5    # moments of a clip, side by side
python3 make_frames.py --showcase      # the picture in the README (docs/dracula.png)
```

To start your own from it, copy `characters/dracula/_source` into a new buddy's folder, put your
picture in as `reference.jpg` (with an empty `.gdignore` beside it, as above), set
`PICTURE_SHA256` near the top of the script to `None`, and work through `cut_picture()`,
the joints at the top of the script, and `layers()`. Sherlock's script shows the harder cases:
a hat that comes off, a thing held in a hand, an arm too short to reach where it must.

Either way, expect it to take patience: reading points off the picture, checking the cut,
trying poses. What a puppet cannot do is show a side the picture does not have: it cannot turn
round, and a pose far from the picture's own needs the hidden bits painted by the script (each
buddy's `_source/README.md` lists what its script paints). Faces change by painting over the
picture's own (lids for a blink, a small new mouth) or by moving it (lashes that come down).
The frames are made of the picture, so use one you made or may use, and say where it came from
(see [AI_DISCLOSURE.md](AI_DISCLOSURE.md) for how this project does). Such a pack is heavier
than a drawn one: a picture with grain in it packs less tightly than flat colour.

**As a model in three dimensions.** Panda is not drawn flat at all. Its script
(`characters/panda/_source/make_frames.py`) describes it as a few solids: a head, a body and
arms given by their cross-sections (how wide each is, and how deep in front and behind, at each
point along it), and legs, feet, ears, a muzzle and a tail made of simpler ones, melted into
each other where they join. For every pixel of every frame it follows a straight line from the
eye into the scene until the line meets the model, and paints the pixel by what it met there
(white fur, black fur, an eye, the inside of its mouth) and by how the light falls on it; a dark
line is then drawn round the outline and wherever one part passes in front of another. Because
it is a real solid, it can turn right round, look about, sit down and show the soles of its
feet, and the markings painted on it turn with it. Its ears, arms and tail are carried by
springs, and every pose is stood on the floor before it is drawn. `build_pack` from
`tools/chibi_art.py` writes its pack as above.

Its shape follows a picture of four views (`reference.webp`, beside the script), and was fitted
to it by a second script, `fit_model.py`: it sorts each view into nothing, white fur and black
fur, sorts the model the same way seen from the same side, and tries each of the model's numbers
a step larger and a step smaller, keeping a change when the two agree over more pixels. Use this
way when you have views of a character from several sides, or want one that turns. It needs
only numpy and Pillow, but it is slow next to the other two: about half a second a frame on
four processor cores, so a quarter of an hour for the whole pack.

```bash
cd characters/panda/_source
python3 make_frames.py --turn                    # turn.png: the model seen from eight sides
python3 make_frames.py --compare                 # compare.png: the model beside its picture
python3 make_frames.py --look walk 0 0.16 0.32   # look.png: those moments of a clip
python3 make_frames.py                           # every animation (about a quarter of an hour)
python3 fit_model.py --look fit.png              # where the model and its picture differ
```

### Checking your character

- Buddy Studio's **Buddies** tab writes the full report for the buddy that is picked when you
  press **Check its files**.
- The animation editor (`tools/animation_editor.tscn`, also Buddy Studio's **Animations** tab)
  shows each animation playing, the grid on the whole picture, and where the feet are; saving
  also checks that the app can load the result.
- In the Godot editor, open `tools/character_preview.tscn` and press **F6**. Pick your character
  and something for it to do. Tick **Show feet**: the red cross should sit on the floor line,
  between the feet. **Check character** writes a report on its files.
- In the app, **Character > Check characters...** shows the same report for every character.
- From a terminal: `godot --headless --path . -- --check-character "path/to/my-character"`.

The report lists every animation with its frame count, length, size and feet, and says what
is wrong if something is.

### If it does not show up

- The folder needs at least one picture in it, or in a folder inside it.
- If the menu says "could not load, see log", the reason is in `buddy-studio-desktop.log` in the app's
  user folder, and in **Character > Check characters...**. The mate uses Remix until it is
  fixed. If only one animation is damaged, the mate keeps its character and the idle picture
  is shown where that animation would be.
- Very large pictures are scaled down to 640 pixels on their longest side when loaded (pixel
  art is not), and an animation is limited to 400 frames.
- Frames take memory once they are unpacked: four bytes for every pixel of every frame. The idle
  animation is kept for as long as the character is on screen; each other one is loaded the
  first time the mate needs it and let go again when it has not been shown for a minute.

---

## Part 2: Drawn characters

A drawn character is one GDScript file, `character.gd`, in its own folder in `res://characters`.

1. Make a folder, for example `res://characters/blobby/`. The folder name is the character's
   id: lower case, no spaces.
2. Copy `res://characters/_templates/drawn_character_template.gd` into it and rename the copy
   to `character.gd`. (Or run `tools/new_character.gd` with `KIND := "drawn"`.)
3. Run the project, or the character preview. Your character is in the **Character** menu.

The template draws "Blobby", a round blob with stubby arms and legs, and every line of it is
explained. Change the colours at the top first, then the shapes.

### What a drawn character file contains

```gdscript
extends DrawnCharacter

func _init() -> void:
	display_name = "Blobby"   # the name in the menu
	preferred_height = 140.0  # pixels tall at 100% size
	aspect_ratio = 0.8        # width divided by height
	is_rigged = true          # the brain sends arm and leg angles
	mouth = Vector2(0.0, 0.38)  # where a treat is held (forward, up from the feet)

func paint(p: Painter, frame: CharacterFrame) -> void:
	p.oval(Color.ORANGE, 0.0, 0.42, 0.34, 0.33)  # the body
	# ... more shapes, using frame.limbs for the pose
```

`mouth` is where a treat is held while the buddy eats it, in character heights: forward of the
middle and up from the feet, like `mouth` in `character.json`. Without it a treat is held at
`(0, 0.5)`, the middle of a chibi's face, which may be over your buddy's eyes.

To hold a fishing rod in its hand, a drawn character also gives `grip(frame)`: where that hand
is in the frame it is given, in character heights from the point between the feet, with y going
**down** (a hand above the feet has a y below 0, unlike the painter's). While it fishes, the brain
raises its right arm (`arm_r` and `elbow_r` in `frame.limbs`), so `grip` should say where that
hand ends up; `characters/remix/character.gd` shows how. Without `grip` (the template has none)
the arm is left as it is, and the buddy props its rod on a forked stick in front of it.

`paint` is called each time the mate is drawn. While it stands still that is only when its pose
has changed, or, for animations of its own that the pose does not show (lights that blink, say),
`ambient_fps` times a second (10 unless you set another). Shapes are drawn in order, so draw
what is at the back first. The app has already moved, turned, squashed and mirrored everything
for the dance move, so you only ever draw the character standing upright, facing right.

### Character units

Positions and sizes are in **character units**: 1.0 is the character's full height, `x = 0` is
the middle (negative is left) and `y = 0` is the floor between the feet, with **y going up**.
So a character's head is usually around `y = 0.8`.

### The painter's shapes

| Call | Draws |
| --- | --- |
| `p.oval(fill, cx, cy, rx, ry)` | an ellipse centred on (cx, cy) with radii rx and ry |
| `p.box(fill, cx, cy, w, h, r)` | a box centred on (cx, cy), w wide and h tall, with corners of radius r |
| `p.line(color, width, x1, y1, x2, y2)` | a thick line with round ends |
| `p.tube(color, width, x1, y1, x2, y2, outline, outline_width)` | a line with an outline round it: good for arms and legs |
| `p.arc(color, width, cx, cy, rx, ry, from, to)` | part of an ellipse as a line; angles in degrees, 0 is right and 90 is up |
| `p.polygon(fill, points)` | a filled shape through a `PackedVector2Array` of points (convex shapes, or shapes that are round about their middle) |
| `p.push_rotation(x, y, degrees)` ... `p.pop()` | turns everything drawn in between about the point (x, y), for a head that tilts or a foot that turns |

`oval` and `box` take an optional outline: `p.box(fill, cx, cy, w, h, r, outline_colour, outline_width)`.
Colours can be written `Color("#ff8800")`, with two more digits for transparency
(`Color("#ffffff80")` is half see-through white).

### The pose

`frame.limbs` (a `LimbPose`) is where the dance moves tell you how to stand. Angles are in
degrees.

| Setting | Meaning |
| --- | --- |
| `arm_l`, `arm_r` | shoulder: 0 hangs straight down, 90 points out sideways, 180 points straight up |
| `elbow_l`, `elbow_r` | elbow bend, added to the shoulder angle; negative folds the forearm in |
| `leg_l`, `leg_r` | hip: positive swings the leg outwards |
| `lift_l`, `lift_r` | 0 to 1: how far each foot is pulled up |
| `crouch` | 0 standing, 1 sitting on the floor |
| `head_tilt` | the head's lean, in degrees |
| `head_bob` | the head's up-and-down offset, in character units |
| `look_x`, `look_y` | -1 to 1: where the eyes look |
| `eye_open` | 0 shut (a blink), 1 open |
| `face` | the expression: `LimbPose.Face.NORMAL`, `HAPPY`, `WIDE`, `SLEEPY`, `DIZZY`, `WINK`, `COOL` or `LOVE` |

A handy pattern for an arm or a leg, used by both Remix and the template: turn the angle into a
direction with `sin` and `cos`, and multiply by the side (-1 for left, 1 for right):

```gdscript
var a := deg_to_rad(limbs.arm_r)
var elbow_x := shoulder_x + side * sin(a) * 0.12
var elbow_y := shoulder_y - cos(a) * 0.12
```

`frame` also has `time` (seconds since the mate appeared, for breathing or blinking lights),
`beat` (the music's beat; `Ease.frac(frame.beat)` goes 0 to 1 every beat), `energy` (0 at rest,
1 while dancing) and `trail` (how many degrees loose parts such as cables or tails should swing
behind the movement).

Remix (`res://characters/remix/character.gd`) uses every one of these and is the best example to
read once the template makes sense.

---

## Part 3: New dance moves and routines

Every built-in move is a small script in `res://engine/moves/`. To add one:

1. Copy `res://engine/moves/bounce.gd` (the simplest) to a new file, say `wave.gd`.
2. Change its `id` (unique, lower case), `display_name` and `beats`, and write `evaluate`.
3. Add it to the list in `res://engine/moves.gd`: one `preload` line at the top, one
   `list.append(...)` line in `all()`.

`evaluate(t, dir)` gets the number of beats since the move started (`t`, from 0 to `beats`) and
the direction to travel in (`dir`, 1 or -1), and returns a `MoveFrame`: a `body` (`BodyPose`:
`x`, `y`, `lean`, `spin`, `turn`, `skew`, `facing`, and `squash()`) and `limbs` (`LimbPose`, as
above). Distances are in character heights. The helpers in `Ease` turn the beat into smooth
motion: `Ease.arc(Ease.frac(t))` is a hop on every beat, `Ease.sin_turns(t / 2.0)` sways once
every two beats. A move that ends somewhere else on the floor sets `travels = true`, and
`add_effect(beat, Fx.SPARKLE)` (or `CONFETTI`, `STOMP`, `HEARTS`) throws sparkles at that beat.

Routines (named lists of moves in the **Routine** menu) are in `res://engine/routine.gd`: add a
line with a name and the move ids.
