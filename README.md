# DeskDancer for Godot

A little mate that lives on your desktop and dances. It stands on your taskbar, wanders about,
sits down, naps, and breaks into dance moves on its own or whenever you ask. This is the
Godot 4 version of [DeskDancer](https://github.com/FriendlyUser/deskdancer), written in GDScript, with two characters:

![Remix in five poses](docs/remix.png)

**Remix the DJ** is a robot in a hoodie drawn entirely in code, with arms, legs, headphones and
an LED face. Every limb follows the choreography, so Remix does all 15 dance moves with the
whole body. It is also the character every other one falls back to if it cannot be loaded.

![Kori in six poses](docs/kori.png)

**Kori the ice cube** is a picture character: its animations are sprite sheets drawn by a
script (in `characters/kori/_source`). It blinks, shivers, drips, waddles and sits on a little
puddle, and has three dances of its own: **Ice Skate**, **Meltdown** and **Brr!**. Kori is the
character a new mate starts as.

Anyone can add characters of their own, with pictures or with code. See
[docs/MAKING_CHARACTERS.md](docs/MAKING_CHARACTERS.md).

## Running it

1. Install [Godot 4.7](https://godotengine.org/download) (the standard version; the .NET
   version is not needed). The project is written for Godot 4.7.
2. In Godot's Project Manager choose **Import**, pick the `project.godot` file in this folder,
   and open the project. The first time, Godot spends a few seconds importing it.
3. **Let the game out of the editor (once).** Godot normally shows a running game inside the
   editor, where a see-through window that walks about the desktop cannot work. Click **Game**
   at the top of the editor, open the menu at the right-hand end of its bar (three dots) and
   untick **Embed Game on Next Play**. If you forget, the project shows these steps instead
   of a mate.
4. Press **F5** (Run Project). Kori drops in at the bottom of your screen.

To try a character in an ordinary window instead, open `tools/character_preview.tscn` and
press **F6** (Run Current Scene). To set up a character's animations by pointing and clicking,
open `tools/animation_editor.tscn` and press **F6**. (These two tools are happy inside the
editor's game view.)

## Using it

| Do this | And the mate |
| --- | --- |
| Click it | hops and throws out hearts |
| Double-click it | dances (double-click again to stop) |
| Drag it | is carried; let go in mid-air and it falls, or throw it |
| Right-click it | opens the menu |

The menu has everything else: pick a dance move or a routine, switch moves on and off
(**Moves to use**), start a **Dance party** that every mate joins, change the tempo, sit or nap,
choose the character and size, add more mates, and switch wandering, dancing on its own, gravity,
effects, always-on-top and click-through on and off. Everything is remembered between runs.

### Command line

Put DeskDancer's options after a lone `--` when starting it with the `godot` command
(an exported game takes them directly):

```
godot --path . -- --character remix      start as Remix (does not change the saved settings)
godot --path . -- --fresh                ignore the saved settings this time
godot --path . -- --characters <folder>  also look for characters in <folder>
godot --path . -- --verbose              print details while running
godot --headless --path . -- --check-character <folder>
                                         check a character folder, print a report and quit
```

### Where things are saved

Settings, the log (`deskdancer.log`) and the user's own characters (the `characters` folder)
are in the app's user folder. The menu item **Character > Open characters folder** opens it.

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\DeskDancer` |
| macOS | `~/Library/Application Support/DeskDancer` |
| Linux | `~/.local/share/DeskDancer` |

## How the project is laid out

```
project.godot          the project settings (see-through, frameless, always-on-top window)
main.tscn              the scene Godot starts with; its script is app/main.gd
app/                   the app: settings, logging, command line, and DeskDancerApp itself
engine/                what the mates do, with no drawing in it
  ease.gd              maths helpers for smooth motion
  body_pose.gd, limb_pose.gd, move_frame.gd
                       a pose: where the body is, and where the arms, legs and face are
  dance_move.gd        the base class of every dance move
  moves/               the 15 built-in moves, one per file (bounce.gd is the simplest)
  moves.gd, routine.gd the list of moves, and named sequences of them
  beat_clock.gd, dance_session.gd, conductor.gd
                       the beat, a queue of moves, and the dance party
  particle.gd, particle_system.gd
                       notes, sparkles, hearts, confetti
  mate_brain.gd        the brain: walking, sitting, dancing, being carried, falling
character_system/      how characters are found, loaded and drawn
  character_base.gd    the base class of every character
  drawn_character.gd, painter.gd
                       characters drawn in code, and the shapes they draw with
  sprite_pack_loader.gd, sprite_character.gd, lazy_clip.gd, sprite_clip.gd
                       characters made of pictures
  character_library.gd finds every character; falls back to Remix if one is broken
  pack_checker.gd      writes a plain-language report on a character folder
ui/                    the windows: one MateStage per mate, its MateView, the menu, drawing
characters/            the characters that come with the app
  remix/character.gd   Remix the DJ
  kori/                Kori the ice cube (pictures, character.json, and _source)
  _templates/          starting points for your own characters (not shown in the menu)
tools/                 for people making characters: the animation editor, the preview, a
                       new-character script, and a converter for GIF and animated WebP files
tests/run_tests.gd     automatic checks
docs/                  this documentation (ignored by Godot)
```

Every script starts with a description of what it is for, and every function and setting
has a comment, which Godot shows in its built-in help: press **F1** in the editor and search
for a class such as `MateBrain`, `Painter` or `DanceMove`.

### How one frame works

1. Each mate's `MateStage` (in `ui/mate_stage.gd`) tells its `MateBrain` the size of the screen,
   then calls `brain.update(delta)`.
2. The brain works out what the mate is doing (a state such as walking or dancing), and turns
   that into a pose: a `BodyPose` (position, lean, squash, spin...) and a `LimbPose` (arm, leg
   and head angles, face). A dance move is just a function from "beats since the move started"
   to a pose, so moves follow whatever tempo is set.
3. The stage moves its window so the mate's feet are in the right place, and asks its
   `MateView` to redraw.
4. The view draws the shadow, then the character (`MateRenderer.draw_character` applies the body
   pose, and the character draws itself standing upright), then the particles.

## Checking it

```
godot --headless --import              (once, so Godot knows every class)
godot --headless -s tests/run_tests.gd
```

The tests check the maths, every dance move, dance sessions, the settings, the picture loader,
sprite maps, both characters and a simulated minute and a half of each mate's life. The exit code is 0 when
everything passes.

## Exporting (making a program to hand out)

Use **Project > Export** as usual. Two things to know:

- In the **Resources** tab, add `*.json` to *Filters to export non-resource files/folders*, so
  every `character.json` is included. (Godot normally exports JSON files as resources anyway;
  the filter makes sure.)
- The pictures of a picture character are read by the app itself. Kori's sheets and the template
  have small `.import` files that tell Godot to "Keep File (exported as is)". If you add a
  picture character inside `res://characters`, select its images in the FileSystem dock and set
  **Import As: Keep File** in the Import dock, then click **Reimport**. (Characters in the user's
  own folder need nothing: they are never part of the export.)

## Things that differ from the original desktop app

- The window still shows in the taskbar or dock, because Godot has no way to hide it.
- Shapes drawn in code (Remix, the shadow, the sparkles) smooth their own edges instead of
  using Godot's line anti-aliasing, which changed in Godot 4.7. They look the same either way.
- GIF and animated WebP files cannot be read by Godot, so animations are sprite sheets or folders
  of frames. `tools/convert_animation.py` turns a GIF or WebP into a sheet.
- Godot picks the rectangle of the window that takes mouse clicks ("click through empty space").
  On Windows, Godot also hides anything drawn outside that rectangle, so while a mate is dancing
  or throwing sparkles its whole window takes clicks, exactly as in the original. On Linux with
  Wayland, Godot may not support click-through at all.
- Characters drawn in code (like Remix) can only live inside the project. Loading code from a
  user's folder would let any download run programs on their computer.

## Credits

Remix and Kori are original characters made for DeskDancer. The Godot version was ported from
the C# app at https://github.com/FriendlyUser/deskdancer, and follows its behaviour move for move.
