# Extending the toolkit

This guide is for programmers who want to build on the Buddy Studio Desktop: add a dance
move, a setting, a menu item, a Buddy Studio tab, a command-line job or a help page, or turn the
whole project into a desktop-buddy app of their own. Every tutorial below was followed exactly as
written, in a copy of this project, and the automatic tests passed afterwards.

You need [Godot 4.8](https://godotengine.org/download) (the standard version) and a little
GDScript. For making characters out of pictures, no programming is needed: see
[MAKING_CHARACTERS.md](MAKING_CHARACTERS.md) instead.

**Contents**

1. [How the project fits together](#1-how-the-project-fits-together)
2. [The house rules](#2-the-house-rules)
3. [Where to make a change](#3-where-to-make-a-change)
4. [Tutorial: a new dance move](#4-tutorial-a-new-dance-move)
5. [Tutorial: a new setting](#5-tutorial-a-new-setting)
6. [Tutorial: a new menu item](#6-tutorial-a-new-menu-item)
7. [Tutorial: a new Buddy Studio tab](#7-tutorial-a-new-buddy-studio-tab)
8. [Tutorial: a new command-line job](#8-tutorial-a-new-command-line-job)
9. [Tutorial: a new help page](#9-tutorial-a-new-help-page)
10. [Making it your own app](#10-making-it-your-own-app)
11. [Checking your work](#11-checking-your-work)

---

## 1. How the project fits together

```
                    app/main.gd  (BuddyDesktopApp: owns everything, starts everything)
                         |
   +---------------------+-----------------------+------------------------+
   |                     |                       |                        |
 app/                engine/              character_system/           toolkit/
 settings, labels,   what a mate DOES:    what a mate LOOKS LIKE:     making and changing
 config, command     the brain, moves,    finding, loading and        buddies: importing,
 line, platform      the beat, the party  drawing characters          GIFs, exports, AI
   |                     |                       |                        |
   +---------------------+-----------+-----------+------------------------+
                                     |
                       ui/ (the mates on screen)   tools/ (Buddy Studio and its tabs)
```

Each folder has one job, and the arrows only point one way: `engine/` never draws,
`character_system/` never decides what to do, `toolkit/` has no windows in it, and only `ui/` and
`tools/` make anything you can see. That is what makes each part easy to change on its own.

| Class | File | What it is |
| --- | --- | --- |
| `BuddyDesktopApp` | `app/main.gd` | The app. Owns the settings, the character library, the beat and every mate; opens Buddy Studio. |
| `AppSettings` | `app/app_settings.gd` | What is remembered between runs (`user://settings.json`). |
| `BuddyConfig` | `app/buddy_config.gd` | The build's settings from `config/buddy_config.json`: where buddies live, the inbox, menu items. |
| `Labels` | `app/labels.gd` | Every text the app shows, by key, renamable in `config/labels.json`. |
| `Platform` | `app/platform.gd` | The one place that decides what a phone (or a Steam Deck in gaming mode) leaves out. |
| `Achievements` | `app/achievements.gd` | Counters and achievements (`config/achievements.json`), saved in `user://achievements.json`. |
| `SteamService` | `app/steam.gd` | Steam, when there is Steam: achievements, stats, rich presence, the Workshop. Calls GodotSteam by name, so the project works without it. |
| `TrayIcon`, `Autostart` | `app/tray_icon.gd`, `app/autostart.gd` | The icon by the clock, and "Start when I log in". |
| `DesktopInfo`, `FullscreenWatch` | `app/desktop_info.gd`, `app/fullscreen_watch.gd` | What the rest of the desktop is doing (from the DesktopWatch GDExtension in `native/desktop_watch`), and stepping aside for full-screen games. |
| `MateBrain` | `engine/mate_brain.gd` | Decides what a mate does each frame: walk, sit, nap, dance, fall. |
| `DanceMove` | `engine/dance_move.gd` | The base class of every move: beats in, a pose out. |
| `CharacterLibrary` | `character_system/character_library.gd` | Finds every character and loads them. |
| `SpritePackLoader` | `character_system/sprite_pack_loader.gd` | Turns a folder of pictures into a character. |
| `BuddyImporter` | `toolkit/buddy_importer.gd` | Adds, updates, copies, renames and deletes buddies, safely. |
| `MateStage` | `ui/mate_stage.gd` | One mate's window: follows the brain, handles the mouse. |
| `MateMenu` | `ui/mate_menu.gd` | The right-click menu. |
| Buddy Studio | `tools/buddy_studio.gd` | The Studio window; each tab is a script in `tools/studio/`. |

**One frame, start to finish.** Each mate's `MateStage` tells its `MateBrain` the size of the
screen and calls `brain.update(delta)`. The brain works out a state (walking, dancing...) and a
pose (`BodyPose` for the body, `LimbPose` for arms, legs and face). The stage moves its window to
the mate's feet and, if the mate would look any different (`MatePicture`), the `MateView` draws
the shadow, the character and the sparkles. A dance move is only a function from "beats since the
move started" to a pose, which is why every move follows the tempo.

Press **F1** in the Godot editor and search for any class above: every script and public function
has a `##` comment, and Godot shows them as built-in help.

## 2. The house rules

The code follows a few rules everywhere. Keep to them and your additions will fit in.

1. **Every word a player sees comes from `Labels`.** Write `Labels.text("menu.my_item")` and add
   the key with its English text to `Labels.DEFAULTS` in `app/labels.gd`. Then it can be renamed
   or translated without code. The tests fail if a script uses a key that is not listed, and until
   every file in `config/translations/` has it too.
2. **Nothing throws.** A function that can fail returns what was asked for or a `String` saying
   what went wrong in plain words (`if result is String: ...`), or returns `""` when all went well.
3. **Slow work goes to the background.** In Buddy Studio use `studio.run_job(work, done)`: `work`
   runs on a thread and `done` gets its result back on the main thread, so the window never freezes.
4. **Settings live in files, not code.** Things a game maker might want to change go in
   `config/buddy_config.json` (read through `BuddyConfig.current()`); things a player changes go in
   `AppSettings`.
5. **Ask `Platform` about the platform.** Never test `OS.get_name()` for "is this a phone?";
   use `Platform.is_mobile()`, `Platform.can_open_folders()` and friends.
6. **Comment for the next person.** Start every script with `##` lines saying what it is for, and
   put a `##` line above every function and variable that other code uses.
7. **Never run code from a user's folder.** Buddies from players are pictures and JSON only.
8. **Keep the tests passing**: `godot --headless -s tests/run_tests.gd`. Add a check when you add a
   feature. Leave nothing behind when the app quits: a node nothing frees makes Godot print
   "leaked at exit" as it shuts down, and the automatic build fails on that line.

## 3. Where to make a change

| I want to... | Change |
| --- | --- |
| add a dance move | a new file in `engine/moves/`, one line in `engine/moves.gd` ([tutorial](#4-tutorial-a-new-dance-move)) |
| add a routine (a named list of moves) | `Routine.all()` in `engine/routine.gd`, and a `routine.` label |
| add an on/off setting | `app/app_settings.gd`, `app/labels.gd`, the Settings tab and the menu ([tutorial](#5-tutorial-a-new-setting)) |
| change what a mate does on its own | `_choose_next()` in `engine/mate_brain.gd` |
| add a menu item | `_build()` in `ui/mate_menu.gd` ([tutorial](#6-tutorial-a-new-menu-item)) |
| add a Buddy Studio tab | a script in `tools/studio/`, three lines in `tools/buddy_studio.gd` ([tutorial](#7-tutorial-a-new-buddy-studio-tab)) |
| add a command-line option | `app/command_line.gd` and `app/batch_commands.gd` ([tutorial](#8-tutorial-a-new-command-line-job)) |
| add or change a help page | a `.txt` file in `config/help/` ([tutorial](#9-tutorial-a-new-help-page)) |
| add a picture character | a folder in `characters/` (see [MAKING_CHARACTERS.md](MAKING_CHARACTERS.md), Part 1) |
| add a character drawn in code | `characters/<id>/character.gd` (see [MAKING_CHARACTERS.md](MAKING_CHARACTERS.md), Part 2) |
| add a particle effect | `engine/particle.gd`, `engine/particle_system.gd`, `ui/mate_renderer.gd` |
| play a sound | `app.sound_player().play(choice, kind)` ([Sounds](../app/sounds.gd)): a choice is `Sounds.USUAL`, one of the four that come with the app ("chime", "alarm", "eating", "sleeping"), or `"file:<name>"` for one of the user's own; the kind ("reminder", "timer" or "break") says which usual sound that is. For a new sound, add a WAV to `sounds/` and its id to `Sounds.BUILT_IN`, with a label `sound.<id>`; for a new kind, add it to `KINDS`, `DEFAULTS` and `FEATURES` there, with a setting in `AppSettings`. Do not use `AudioStreamPlayer` in the app itself: its audio driver is "Dummy" on computers, which plays nothing (so that no sound output stays open all day), and a test fails if a script other than `app/sounds.gd` and `app/sound_helper.gd` uses Godot's audio classes |
| change the Studio's look | the colours at the top of `tools/studio/studio_ui.gd` |
| change a build-wide setting | `config/buddy_config.json` (see [CUSTOMIZING.md](CUSTOMIZING.md)) |
| change what a phone leaves out | `app/platform.gd` |

---

## 4. Tutorial: a new dance move

We will add **Spin Hop**: a hop on every beat with a full turn every two beats.

**Step 1.** Create `engine/moves/spin_hop.gd`:

```gdscript
extends DanceMove
## Spin Hop: a hop on every beat, and a full turn every two beats.


func _init() -> void:
	id = "spinhop"           # unique, lower case; also the settings key and the label key "move.spinhop"
	display_name = "Spin Hop" # the menu name (players can rename it in the Labels tab)
	beats = 4                 # how long one run of the move lasts


## Turns [param t] (beats since the move started, 0 to 4) into a pose.
func evaluate(t: float, _dir: int) -> MoveFrame:
	var f := happy()                       # a smiling neutral pose to start from
	var b := Ease.frac(t)                  # 0..1 through the current beat
	f.body.y = 0.12 * Ease.arc(b)          # hop up and down once a beat
	f.body.spin = 360.0 * Ease.frac(t / 2.0) # one turn every two beats
	set_arms(f, 150.0, 20.0, 150.0, 20.0)  # arms up
	return f
```

`evaluate` is the whole move: it gets the beat and returns a `MoveFrame` (a body pose and a limb
pose). The helpers in `Ease` turn the beat into smooth motion; read `engine/ease.gd` and the 15
built-in moves in `engine/moves/` for more ideas (`bounce.gd` is the simplest).

**Step 2.** Register it in `engine/moves.gd`: one `preload` line with the others at the top...

```gdscript
const SPIN_HOP = preload("res://engine/moves/spin_hop.gd")
```

...and one line at the end of the list in `all()`:

```gdscript
		list.append(SPIN_HOP.new())
```

**Step 3.** The tests count the built-in moves. In `tests/run_tests.gd`, `_test_moves()`, change
the two `15`s to `16`.

**Run the project:** Spin Hop is in **Dance move**, in **Moves to use**, in random dances and in
the dance party, renamable in the Labels tab as `move.spinhop`, and works for every character.

## 5. Tutorial: a new setting

We will add a switch, **Take naps on its own**, so a player can stop their mates falling asleep.

**Step 1.** In `app/app_settings.gd`, add the setting next to the others...

```gdscript
## Fall asleep now and then, when idle for a long time.
var naps := true
```

...and its name to `SWITCHES`, which is what saves it, reads it back and resets it:

```gdscript
const SWITCHES := ["wander", "auto_dance", "gravity", "effects", "always_on_top", "click_through", "auto_save", "naps"]
```

**Step 2.** Give it a label in `app/labels.gd`, with the other `menu.` keys:

```gdscript
	"menu.naps": "Take naps on its own",
```

**Step 3.** Make it do something. In `engine/mate_brain.gd`, `_choose_next()` picks what an idle
mate does next. Add `and _settings.naps` to the line that chooses a nap:

```gdscript
	elif r < 0.86 and _awake > 120.0 and _settings.naps:
		sleep()
```

**Step 4.** Show it on the Settings page. In `tools/studio/settings_tab.gd`, add it to the list of
switches on the "What the mates do" card:

```gdscript
	for switch: String in ["wander", "auto_dance", "naps", "gravity", "effects"]:
```

**Step 5 (optional).** Put it in the right-click menu too. In `ui/mate_menu.gd`, `_build()`,
next to the other switches:

```gdscript
	_add_check(menu, Labels.text("menu.naps"), settings.naps, func() -> void: _toggle_setting("naps"))
```

**Run the project:** the switch is on the Settings page (and in the menu), it is saved in
`settings.json`, and **Reset to defaults** turns it back on.

## 6. Tutorial: a new menu item

We will add **Everyone sit down**, which sits every mate down at once.

**Step 1.** Add what it does to the app, in `app/main.gd`, near `add_mate()`:

```gdscript
## Sits every mate down at once (the menu's "Everyone sit down").
func sit_everyone() -> void:
	for stage in stages:
		if stage.brain != null:
			stage.brain.sit()
```

**Step 2.** Give it a label in `app/labels.gd`:

```gdscript
	"menu.sit_everyone": "Everyone sit down",
```

**Step 3.** Add it to the menu in `ui/mate_menu.gd`, `_build()`, after "Take a nap":

```gdscript
	_add_item(menu, Labels.text("menu.sit_everyone"), app.sit_everyone)
```

`_add_item` gives the item a number and remembers which function to run for it; `_add_check`,
`_add_radio` and `_add_submenu` do the same for tick boxes, choices and submenus. The menu is
built afresh every time it opens, so it always shows the current state.

## 7. Tutorial: a new Buddy Studio tab

We will add a **Notes** tab: a scratch pad kept with each buddy, saved in its folder.

**Step 1.** Create `tools/studio/notes_tab.gd`:

```gdscript
extends VBoxContainer
## BUDDY STUDIO, Notes tab: a scratch pad kept with each buddy, in "_notes.txt" in its folder.
## (The app ignores files it does not know, so the notes never get in the way.)

var _studio: Node
var _text: TextEdit


## Called by Buddy Studio before the tab is shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	add_child(StudioUI.heading(Labels.text("studio.notes_heading")))
	_text = TextEdit.new()
	_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(_text)
	add_child(StudioUI.button(Labels.text("studio.save"), _save))
	# Show the notes of whichever buddy is picked, in this tab or any other.
	studio.selection_changed.connect(_show)
	_show(studio.selected())


func _show(info: CharacterLibrary.CharacterInfo) -> void:
	var path := _path(info)
	_text.text = FileAccess.get_file_as_string(path) if path != "" and FileAccess.file_exists(path) else ""


func _save() -> void:
	var info: CharacterLibrary.CharacterInfo = _studio.selected()
	if info == null or not info.writable:
		_studio.say(Labels.text("studio.read_only", {"name": info.display_name if info != null else ""}), true)
		return
	var file := FileAccess.open(_path(info), FileAccess.WRITE)
	if file == null:
		_studio.say("Could not save the notes.", true)
		return
	file.store_string(_text.text)
	file.close()
	_studio.say(Labels.text("studio.notes_saved"))


func _path(info: CharacterLibrary.CharacterInfo) -> String:
	return info.folder.path_join("_notes.txt") if info != null else ""
```

A tab is any `Control` with a `setup(studio)` function. From the Studio it can use `selected()`
(the buddy picked), the signals `selection_changed` and `characters_changed`, `say(text)` for the
status line, `run_job(work, done)` for slow work, `refresh()` after changing buddies, and the
shared `library`. Build its controls with the helpers in `StudioUI` so it matches the other tabs.

**Step 2.** Register it in `tools/buddy_studio.gd`: its name in `TABS` and its title's label in
`TAB_TITLES` (same position in both lists; here, before Help)...

```gdscript
const TABS := ["settings", "buddies", "animations", "preview", "export", "ai", "keys", "labels", "notes", "help"]
const TAB_TITLES := ["studio.tab_settings", "studio.tab_buddies", "studio.tab_animations", "studio.tab_preview",
	"studio.tab_export", "studio.tab_ai", "studio.tab_keys", "studio.tab_labels", "studio.tab_notes", "studio.tab_help"]
```

...and how to make it, in `_make_tab()`:

```gdscript
		"notes":
			made = preload("res://tools/studio/notes_tab.gd").new()
```

**Step 3.** Its labels, in `app/labels.gd`:

```gdscript
	"studio.tab_notes": "Notes",
	"studio.notes_heading": "Notes about this buddy",
	"studio.notes_saved": "Notes saved.",
```

**Step 4.** The tests count the tabs. In `tests/run_tests.gd`, `_test_studio()`, change
`get_tab_count() == 9` to `10` and `get_tab_title(8) == "Help"` to `get_tab_title(9) == "Help"`,
and `keyless_tabs.get_tab_count() == 8` to `9`.

The tab is only built the first time it is opened, so it costs nothing until then.

## 8. Tutorial: a new command-line job

We will add `--count-characters`, which prints how many buddies there are and quits.

**Step 1.** In `app/command_line.gd`, add a variable with the others...

```gdscript
## Print how many characters there are, then quit (--count-characters).
var count_characters := false
```

...read it in `parse()`, in the inner `match` with the other options that take no value...

```gdscript
					"--count-characters":
						o.count_characters = true
```

...count it as a job in `is_batch()`, by adding `or count_characters` to what it returns, and add a
line to `HELP_TEXT` under "Automation":

```
  --count-characters          Print how many buddies can be picked
```

**Step 2.** Do the job in `app/batch_commands.gd`, `run()`, before the last `return`:

```gdscript
	if options.count_characters:
		library.scan()
		print("%d characters" % library.available().size())
```

**Try it:** `godot --headless --path . -- --count-characters` prints `3 characters`. A job sets
`failed = true` when something goes wrong, and the program then quits with exit code 1, so
scripts can tell.

## 9. Tutorial: a new help page

Add a text file to `config/help/`. Pages are shown in the order of their file names, the first
line is the title, and the rest is a little Markdown:

```text
# Keyboard shortcuts

## In Buddy Studio
- **Ctrl+S** saves in the Animations tab.

| Key | Does |
| --- | --- |
| F1 | opens Godot's help (in the editor) |
```

Words in braces are filled in with the player's real values: `{app}`, `{version}`,
`{characters_folder}`, `{user_folder}`, `{inbox}`, `{exports}`, `{settings_file}`, `{author}`,
`{email}`. The help shows the new page straight away; no code to change.

## 10. Making it your own app

To turn this toolkit into a desktop-buddy app of your own:

1. **Name**: `app.name` in `config/labels.json`, and `config/name` in Project Settings.
2. **User folder**: Project Settings > Application > Config > *Custom User Dir Name* (players'
   settings and buddies live there; change it before your first release).
3. **Icon**: replace `icon.svg`; set the Windows and macOS icons in the export presets.
4. **Your characters**: put them in `characters/`, set `default_character` in
   `config/buddy_config.json`, and restyle or replace Remix (`characters/remix/character.gd`),
   the fallback shown when a character cannot be loaded.
5. **What players can do**: the switches in `config/buddy_config.json` (Studio, inbox, dropped
   files, AI keys, menu items). See [CUSTOMIZING.md](CUSTOMIZING.md).
6. **Words**: rename or translate everything in Buddy Studio's Labels tab, saved for the project,
   and rewrite the help pages in `config/help/`.
7. **Credits**: `app/credits.gd` holds the author, contact and links shown on the About page and by
   `--help`. Please keep a line crediting the original toolkit and its author.
8. **Builds**: change `GAME_NAME` in `.github/workflows/build.yml` together with the file names in
   `export_presets.cfg`, the macOS `bundle_identifier` and the Android `package/unique_name`.

## 11. Checking your work

```
godot --headless --import                  once, so Godot knows every class
godot --headless -s tests/run_tests.gd     the automatic checks (exit code 0 = all passed)
godot --path . res://tools/buddy_studio.tscn   Buddy Studio on its own
```

`tests/run_tests.gd` is plain GDScript: each `_test_...()` function calls
`_check(condition, "what it checks")`. Add one for what you built. Every push to GitHub runs the
same tests, then builds every platform (`.github/workflows/build.yml`), so a mistake shows up
before it reaches anyone. As well as exit code 0, the automatic build wants no line saying
something was "leaked at exit" or is "still in use at exit" once the tests end: such a line means
something the code made was never freed. `--verbose` names its class; when that is just "Node",
printing `Node.get_orphan_node_ids()` (with each one's script) just before the end shows which.
