# Buddy Studio Desktop: technical handoff

For an AI coding assistant (or a person) picking up the `deskpet_godot` repository with no memory
of earlier work. It summarises and points to the existing docs; it does not replace them.

- Written from `origin/main` at `04fbf94` ("Merge pull request #38", 5 December 2026).
- Everything here was read in the repository's files, its git history or its GitHub pull
  requests. Things I could not confirm are marked **(unverified)**.
- Paths are relative to the repository root.

---

## 1. What the app is

Buddy Studio Desktop is a desktop pet written in GDScript for Godot 4.9 (2D, GL Compatibility
renderer). Each "mate" (also called a "buddy") is a small see-through, borderless, always-on-top,
unfocusable window that walks along the taskbar, sits, naps, dances, can be carried and thrown,
and bumps into and meets up with other mates. On top of that:

- **Games and toys**: hide and seek, a race, fishing, petting and treats, a stick, a bed, a
  trampoline.
- **Looks**: ten hats and seven colour variants, all drawn in code. A hat sways as its mate
  moves and is exactly in place at rest (`ui/hat_sway.gd`).
- **Desktop life**: timers and focus sessions, break reminders, reminders of the player's own with
  calendar files (.ics), and perching on other programs' title bars.
- **Buddy Studio**: an ordinary window with the Settings page and the tools for making and editing
  buddies (import, animation editor, preview, GIF/PNG export, AI prompts, the user's own AI keys,
  label renaming, help).
- **Automation**: an inbox folder and command-line jobs (`--add-character`, `--export` and more).
- **Steam**: achievements, stats, rich presence, Workshop and Cloud, through GodotSteam. All of it
  is optional.
- **Languages**: English plus seven translations.

The user-facing feature list is the top of `README.md`. Version: `config/version="1.5.0"` in
`project.godot`. Everything after 1.5.0 is under "Unreleased: ..." headings in `CHANGELOG.md`.

### Platforms

| Target | How the mates live | Notes |
| --- | --- | --- |
| Windows (x86_64) | one window per mate | DesktopWatch DLL committed; click-through uses a window region, which also clips drawing |
| Linux (x86_64, X11 and XWayland) | one window per mate | DesktopWatch `.so` committed; perching and full-screen pause need X11 |
| macOS (universal) | one window per mate | no DesktopWatch build, so no full-screen pause or perching; excluded in `export_presets.cfg` |
| Android | all mates in one "room" in the app's window (`ui/mate_room.gd`) | smaller feature set (`app/platform.gd`); CI tries it on an emulator; a mate can also float over other apps (`android_plugin/`, `app/android_background.gd`), and reminders ring on the phone |
| iOS | room, as on Android (`OS.has_feature("mobile")`) | built by hand only (`mobile.yml`); started on a simulated iPhone there, **never run on a real device** |
| Web | room, filling the page (`Platform.in_browser()`) | DesktopWatch and GodotSteam excluded; no system fonts, so CJK languages show as boxes; no sounds, no file picker, no Quit; exported without threads, so any static host serves it; CI opens it in Chrome (`tests/web/browser_check.js`) |
| Steam (Windows, Linux, macOS) | as desktop | same exports with `steam_app_id` set; uploaded by CI on `v*` tags |
| Steam Deck, gaming mode | room (`Platform.in_gaming_mode()`) | desktop mode behaves like any Linux PC |

Any desktop build started with `--inside` uses the room as a phone does. Use it to try the phone
layout without a phone.

---

## 2. Architecture

### 2.1 The layering rule

`docs/EXTENDING.md` section 1 has the diagram. In short:

- `engine/` decides what a mate **does** and never draws.
- `character_system/` decides what a mate **looks like** and never decides behaviour.
- `toolkit/` makes and changes buddies and has no windows.
- Only `ui/` and `tools/` make anything visible.
- `app/` holds the app object, settings, config, labels, platform and Steam.

Keep to this when adding code.

### 2.2 Start-up and the app object

- **`boot.tscn` is the main scene** (`app/boot.gd`). It changes to `main.tscn` at once, unless
  this copy of the app was started with `--play-sound <file>`: then it only adds a `SoundHelper`,
  which plays that file and quits (section 2.14). Neither script names anything else of the app,
  so that copy never loads the app's scripts.
- `main.tscn` is a single `Node` with the script `app/main.gd`. Its class is **`BuddyDesktopApp`**,
  not `App`.
- `_ready()` in `app/main.gd` runs in this order:
  1. Parse the command line (`app/command_line.gd`, `CommandLine`); exit 2 on a bad option.
  2. Bring over old user files (`UserFiles`), then load the build config (`BuddyConfig`).
  3. A batch job (`--export`, `--add-character`, ...) runs through `BatchCommands` and quits.
  4. Load settings (`AppSettings`; `--fresh` gives defaults with `persist = false`).
  5. Set `OS.low_processor_usage_mode` (off on mobile).
  6. Start Steam (`SteamService`), pick the language (`Labels`), load achievements.
  7. With `--studio`, open Buddy Studio alone. Inside the editor's embedded game view, show help
     instead (`Engine.is_embedded_in_editor()`).
  8. Scan characters (`CharacterLibrary.scan()`). Set up `BeatClock`, `Conductor` (dance party),
     `MeetUps`, `BreakReminders`, `Timers`, `Reminders`.
  9. Either `_set_up_main_window()` (desktop) or `_set_up_room()` (room).
  10. Start timers: release unused clips every 10 s, the inbox, the frame-rate governor every
      0.25 s, the taskbar every 2 s, Steam presence every 10 s.
  11. Spawn the saved mates deferred (`_spawn_saved_mates`).
- `process_priority = 100` on the app, so `BuddyDesktopApp._process` runs after every mate's
  own `_process`. That is where `bump_mates()` (via `MateCrowd`), hide and seek and fishing are
  stepped.
- **Quitting.** Every way out ends in `_finish_background_work()`:
  - `quit()` asks Buddy Studio first if it has unsaved changes;
  - `quit_now()` saves and finishes jobs;
  - `_on_shutting_down()` is connected to the root's `tree_exiting`, for `--quit-after` and a
    script's `quit()`.

  The reason is below under BackgroundWork.

### 2.3 One mate: stage, brain, view

| Class | File | Role |
| --- | --- | --- |
| `MateStage` | `ui/mate_stage.gd` | One mate. Owns the window (or a spot in the room), mouse input, click-through, pausing, menu, notes. |
| `MateBrain` | `engine/mate_brain.gd` (about 3,300 lines) | State machine. `State` is `IDLE, WALK, SIT, SLEEP, DANCE, ACT, DRAG, FALL, PET, EAT, FISH, BOUNCE, CLIMB`. Emits `happened(what, detail)` for achievements. No windows, no drawing. |
| `MateView` | `ui/mate_view.gd` | The drawing surface in the window: shadow, character, particles, hat, toys. |
| `MateRenderer` | `ui/mate_renderer.gd` | Shared drawing code (also used by the preview and the GIF recorder). |
| `MatePicture` | `ui/mate_picture.gd` | What one frame would show, reduced to what can change. Used to decide whether to redraw. |
| `MateCrowd` | `engine/mate_crowd.gd` | After all brains move, pushes overlapping mates apart (static `step`). |
| `MeetUps`, `Gathering` | `engine/meet_ups.gd`, `engine/gathering.gd` | Mates walking over to each other and dancing together. |
| `MateMenu` | `ui/mate_menu.gd` | The right-click menu, rebuilt each time it opens. |

- The first mate uses the app's main window. Each further mate gets its own `Window` (see
  `_spawn` in `app/main.gd`).
- In a room, all stages share the main window.
- One frame works as described in README "How one frame works" and EXTENDING section 1. The
  brain produces a `MoveFrame` (`BodyPose` + `LimbPose`). Dance moves (`engine/moves/*.gd`, 15 of
  them, base class `engine/dance_move.gd`) are functions of beats, not seconds.

### 2.4 Redraw only on change, and the frame-rate governor

A mate is on screen all day, so the app draws as little as it can.

- **Low-processor mode.** `OS.low_processor_usage_mode = true` on desktops. Godot then draws a
  frame only when something asked for a redraw.
- **Per-mate redraw.** `MateStage._redraw_if_changed()` compares the new `MatePicture` with the
  last one drawn. It calls `queue_redraw()` only when the mate would look different, and only in
  its own window.
- **`DrawWhenChanged`** (`ui/draw_when_changed.gd`) does the same for the ordinary windows:
  Buddy Studio's and the race's (attached in `app/main.gd`, `open_race` and `open_studio`).
  Without it, Godot redraws every window whenever any one draws.
  - It redraws on a canvas item change, input, focus or size change, for 0.5 s after showing,
    and twice a second anyway (`anyway_every`).
  - It is off on X11 without a compositor (`worth_it()`).
  - The desktop tour forces it on with `even_without_compositor = true` and sets
    `anyway_every = 30.0`.
- **The frame-rate governor.** `_update_frame_rate()` in `app/main.gd` runs four times a second.
  - It takes the busiest `MateStage.activity()`: -1 all paused, 0 asleep, 1 resting, 2 moving.
  - Live hide and seek and moving fishing catches count as 2; a race counts as at least 1.
  - The static `choose_frame_rate(cap, studio_open, busiest, on_battery)` then gives the rate:
    - moving: the user's Smoothness cap (60 by default);
    - resting: 30; asleep: 15; all paused for a full-screen game: 5;
    - Studio open: the full cap;
    - on battery: at most 30.
  - A race alone is held to `RaceView.RACE_FPS`.
  - `rest_between_frames()` sets `OS.low_processor_usage_mode_sleep_usec`, so "as smooth as the
    screen" can go past 145 fps on fast monitors.
- **Project settings that matter** (`project.godot`):
  - `run/max_fps=60`;
  - `window/energy_saving/keep_screen_on=false` (true on mobile);
  - `enable_toggle_fullscreen_shortcut=false`;
  - `gl_compatibility/item_buffer_size=1024`;
  - `audio/driver/driver="Dummy"` on desktop: the app opens no sound output, and a sound is
    played by a copy of the app (section 2.14). A test checks that it stays Dummy and that only
    that copy's scripts use Godot's audio classes;
  - `embed_subwindows=false`;
  - `per_pixel_transparency/allowed=true`.

### 2.5 Room mode and desktop mode

- `Platform.inside_window()` is true with `--inside` (`Platform.force_inside`), on mobile, or in
  Steam Deck gaming mode.
- In a room, `_set_up_room()` makes the main window opaque and turns on
  `gui_embed_subwindows = true` (menus are drawn inside it). It also adds a `MateRoom`
  (`ui/mate_room.gd`) with a top bar: Close, Float over apps (Android), Reminders (when the build
  has them) and Settings. Settings is placed first from the right edge, so it stays in the top
  right corner; on the web there is no Close (a browser tab cannot be closed by the app), and
  Float over apps is there only where `AndroidBackground.available()`.
- On a phone the Studio is "compact" and is only the Settings page, which has a Quit button and
  the floating mate's switch. Hold a finger on a mate for its menu. The Back button is handled in
  `_notification` (`NOTIFICATION_WM_GO_BACK_REQUEST`): it closes menus, the race, the reminders
  and the Settings page first, then leaves the app (or the floating mate, when it is on).
- On Android a mate can go on running over other apps in the background: `AndroidBackground`
  (`app/android_background.gd`) is the bridge to the Kotlin plugin in `android_plugin/`, built
  into the Android export through `addons/pocket_buddies_android/`. Its floating window is a
  foreground service, small and unfocusable, so the rest of the screen is click-through. The app
  tells it whether it is in front (`NOTIFICATION_APPLICATION_PAUSED` and `_RESUMED`), so the
  mate is not there twice. Out of sight on a phone the app pauses itself (one frame a second),
  as the floating mate is native and goes on by itself. The plugin's Java methods are not in
  `Object.has_method`; `AndroidBackground` asks `has_java_method` instead, and the AAR's
  `consumer-rules.pro` keeps the `@UsedByGodot` annotations through the app's shrinking. With
  `screen/immersive_mode` off the window starts below the status bar, so the plugin also gives
  its place on the screen (`content_origin`), which the room and the Settings page add to the
  button and scroll-bar places they log: `smoke.sh` taps those with adb, in screen pixels.
- Desktop-only parts are created only when not inside: the tray icon, `FullscreenWatch`,
  `Perches` and the taskbar timer.

### 2.6 Characters and loading

| Class | File | Role |
| --- | --- | --- |
| `CharacterLibrary` | `character_system/character_library.gd` | Finds characters and loads them. Search order: `--characters` folder, then `characters_search` in `BuddyConfig` (default `{user}/characters`, `{exe}/characters`, `res://characters`), then Steam Workshop items. The first folder with a given name wins. Folders starting with `.` or `_` are skipped. Falls back to `remix` (`BUILT_IN_ID`). The default new mate is `panda`. |
| `CharacterBase` | `character_system/character_base.gd` | Base of both kinds of character. |
| `SpriteCharacter`, `SpritePackLoader` | `character_system/sprite_character.gd`, `sprite_pack_loader.gd` | Picture characters. The loader works from file names (`walk_8x1.png`, `dance_spin/`, ...) plus an optional `character.json`. It returns the result or a `String` error. |
| `LazyClip`, `SpriteClip` | `character_system/lazy_clip.gd`, `sprite_clip.gd` | A clip's frames are decoded in the background the first time they are needed, and released after `CLIP_LIFETIME` (60 s) unshown. |
| `DrawnCharacter`, `Painter`, `ShapeBatch` | `character_system/` | Characters drawn in code (Remix). |
| `HatSpots` | `character_system/hat_spots.gd` | Finds the top of the head in every frame for hats. |
| `ActionClip`, `ClipTravel`, `DanceClip` | `character_system/` | A character's own actions and dances, and where an action moves the mate. |
| `PackChecker` | `character_system/pack_checker.gd` | A plain-language report on a character folder. |
| `BuddyImporter` | `toolkit/buddy_importer.gd` | The only code that writes into character folders: add, update, replace, copy, rename, delete, inbox. It stages each import before replacing anything. |

### 2.7 Background work

- **`BackgroundWork`** (`app/background_work.gd`) is the one way work reaches
  `WorkerThreadPool`. `BackgroundJobs` (`app/background_jobs.gd`) wraps it for UI jobs with a
  result on the main thread. Buddy Studio uses `studio.run_job(work, done)`.
- **Why it exists.** The header documents a Godot bug (4.7.2 and 4.8 RC 1, at the time it was
  written): if a low-priority task is still queued when the pool shuts down, the process never
  exits. So:
  - `BackgroundWork.stop()` runs on every exit path;
  - work is posted as a **static function given what it needs**, never as a method of a clip or
    character, so freeing the owner never waits for or breaks the work.
- `Parallel` (`app/parallel.gd`) splits one job over threads that always finish before the call
  returns.

### 2.8 Features (feature flags)

`app/features.gd`, class `Features`.

- **One list.** `LIST` holds `[id, old config key, player switch in AppSettings, label key,
  description]`.
- **Two layers.**
  - The build: `"features"` in `config/buddy_config.json`, or `STEAM_FEATURES_OFF` in CI. Ask
    with `Features.in_build(id)`.
  - The player: a switch in `AppSettings`. `Features.on(id)` is true only when both say yes.
- **The computer.** `works_here(id)` covers things only some systems can do. Example: perching
  needs Windows or X11.
- **Unlockers.** A value of `"steam_dlc:<App ID>"` turns a feature on only while that DLC is owned.
- **Help pages** use `@if <id>` ... `@end`, filtered by `Features.filter_help`.
- **To add a feature** (from the header of `features.gd`):
  1. add a line to `LIST`;
  2. add a default in `config/buddy_config.json` (a test checks the file lists every feature);
  3. ask `on()` or `in_build()` wherever it shows;
  4. wrap its help in `@if`.

  A feature left out of a build must leave no menu item, gesture, Settings row, help text or
  achievement.

### 2.9 Labels and translations

- `Labels` lives in `app/labels.gd`. `Labels.DEFAULTS` holds every English string by key, and
  code calls `Labels.text("key", {placeholders})`.
- Layers on top of the defaults:
  - `res://config/labels.json`, shipped with every build;
  - `user://labels.json`, written by Buddy Studio's Labels tab;
  - `config/translations/<code>.json` for `zh_CN, zh_TW, ja, ko, de, es, fr`. These are JSON with
    `//` comments allowed and include `"language.name"`.
- Language choice: the user's setting, then Steam's language, then `OS.get_preferred_locales()`
  (`Labels.resolve`, `best_language`). Chinese is chosen by script before region.
- Help pages are `config/help/*.txt` and stay English. Steam rich presence strings are in
  `steam/rich_presence/*.vdf`.

### 2.10 Platform and DesktopInfo

- **`Platform`** (`app/platform.gd`): the only place that decides what a device can do, for
  example `is_mobile()`, `inside_window()`, `can_open_folders()`, `can_pick_files()`, `ui_scale()`
  and `click_through_clips_drawing()`.
  - Never test `OS.get_name()` for these questions elsewhere.
  - `clips_drawing_for_tests` is a test seam: true or false forces the Windows-style
    click-through path on any OS.
- **`DesktopInfo`** (`app/desktop_info.gd`): wraps the **DesktopWatch** GDExtension (C++ in
  `native/desktop_watch/`, committed binaries in `addons/desktop_watch/bin/` for Windows and
  Linux only). It reports:
  - the foreground or full-screen window;
  - the power source and the desktop scale;
  - seconds since the last input;
  - other windows (`windows()`, `window_rect()`), used by `Perches` (`app/perches.gd`);
  - and it can keep mates out of the taskbar.

  It only reads; there are no hooks. `DesktopInfo.fake` replaces every answer in tests.
- `FullscreenWatch` (`app/fullscreen_watch.gd`) pauses the mates while a full-screen game is in
  front.

### 2.11 Steam

- `SteamService` (`app/steam.gd`) calls GodotSteam (`addons/godotsteam`, committed binaries for
  win64, linux64 and osx, version 4.24 per the header) **by name**. The project runs and its
  tests pass without it.
- Steam is off unless all three hold:
  - the add-on is present;
  - `steam_app_id` in `config/buddy_config.json` is non-zero (it is `0` in the repo);
  - Steam is running and the player owns the game.
- Achievements live in `config/achievements.json` and `app/achievements.gd`. They work without
  Steam. The icons are in `steam/achievement_icons/`. There are 17, each a first time or a small
  count (three buddies, an hour): the list was cut from 37 to be gentle, and none is hidden. The
  app still keeps every counter (`pokes`, `catches` and the rest), so a build of your own can add
  a line with any counter and goal, a feature or two it belongs to, and `"hidden": true`.
- The full release road is in `docs/STEAM.md` and `steam/README.md`.

### 2.12 Source tree map

```
project.godot                  engine settings; main scene = boot.tscn
boot.tscn, main.tscn           app/boot.gd starts main.tscn (app/main.gd), or plays one sound
export_presets.cfg             Windows Desktop, Linux, macOS, Web, Android presets
config/                        build config: buddy_config.json, labels.json, translations/,
                               help/*.txt, achievements.json, ai_prompts.json
app/                           BuddyDesktopApp (main.gd), AppSettings, MateSettings, BuddyConfig,
                               Labels, Features, Platform, DesktopInfo, FullscreenWatch, Perches,
                               BackgroundWork/BackgroundJobs/Parallel, CommandLine/BatchCommands,
                               Achievements, SteamService, Timers, BreakReminders, Reminders,
                               ReminderBook, IcsReader, ReminderText, PhoneNotifications,
                               Sounds, SoundHelper (+ boot.gd), TrayIcon, Autostart,
                               UserFiles, Log, Credits
engine/                        MateBrain, MateCrowd, MeetUps, Gathering, BeatClock, Conductor,
                               DanceSession, DanceMove + moves/ (15), Routine, poses, particles,
                               HideAndSeek, MateRace, Fishing/FishingCatch/FishingRod,
                               StrokeDetector, Ease
character_system/              CharacterLibrary, CharacterBase, Sprite*/LazyClip, Drawn*/Painter,
                               HatSpots, PackChecker, ActionClip, ClipTravel, ShapeBatch
toolkit/                       BuddyImporter, GifDecoder/GifEncoder, FrameExporter, AiPrompt,
                               AiKeys/AiClient (user's own key only), HelpPages
ui/                            MateStage, MateView, MateRenderer, MatePicture, MateMenu, MateRoom,
                               DrawWhenChanged, RaceView, HideAndSeekView, FishingView, TimerChip,
                               ReminderPrompt, RemindersView, ReminderColours, HatArt, HatSway,
                               ToyArt, BushArt, FishingArt, ColourVariants
tools/                         buddy_studio.tscn/.gd + studio/ (tabs), animation_editor,
                               character_preview, new_character.gd, benchmark.gd, showcase.gd,
                               write_notices.gd, choose_characters.py, chibi_art.py,
                               puppet_art.py, paper_puppet.py, convert_animation.py,
                               perf/measure_cpu.py, steam/, tutorial/
characters/                    18 shipped buddies + _templates/ (each picture buddy has _source/
                               with the script that draws it; remix/ is character.gd)
art/                           bushes and fishing pictures (+ _source)
sounds/                        chime, alarm, eating and sleeping (.wav), and _source/make_sounds.py
native/desktop_watch/          C++ GDExtension source, SConstruct, get_godot_cpp.sh
addons/                        desktop_watch (built), godotsteam (built), calendar_library
                               (GDScript, MIT, with one fix: see its README)
steam/                         SteamPipe template, upload.sh, rich presence, achievement icons
tests/                         run_tests.gd (headless), check_native.gd, desktop/ (tour,
                               quit and command-line checks, windows check, x11_input.py),
                               fixtures/
.github/                       workflows/build.yml and mobile.yml, actions/setup-godot,
                               android/smoke.sh and look.py, ios/for_simulator.sh and try.sh
docs/                          the guides (see section 9)
canvas/, .ohmygame/, ohmygame.json
                               files of an external design or asset tool, excluded from every
                               export preset (purpose inferred; leave alone unless asked)
```

The README's own layout list (README "How the project is laid out") is older than some files.
It omits, for example, `app/features.gd`, `app/desktop_info.gd`, `app/background_work.gd`,
`engine/mate_crowd.gd` and `ui/draw_when_changed.gd`.

### 2.13 Reminders and the calendar

Three things in the app remind, and they are kept apart:

| What | Class | It is for |
| --- | --- | --- |
| Break reminders | `BreakReminders` | "Stand up" after so long at the computer. A speech bubble. |
| Timer | `Timers`, `TimerChip` | One mate counts minutes down, with a chip above its head. |
| Reminders | `Reminders`, `ReminderBook` | A named thing, a date or a calendar event. A note with buttons. |

The feature id is `reminders` (in `Features` and `buddy_config.json`); the player's switch is
`AppSettings.reminders`.

- **`IcsReader`** (`app/ics_reader.gd`) reads calendar files (RFC 5545) and works out when
  events happen. It has no state and asks the system nothing.
  - A time is "wall-clock seconds": 1970-01-01 00:00 is 0 and every day has 86400. The zone is
    kept beside it.
  - It reads SUMMARY, DESCRIPTION, LOCATION, URL, DTSTART, DTEND or DURATION, RRULE, RDATE,
    EXDATE, RECURRENCE-ID and STATUS. It does not read alarms (VALARM).
  - Repeats: daily to yearly with INTERVAL, COUNT, UNTIL, BYDAY (with "2nd Tuesday" and "last
    Friday"), BYMONTHDAY, BYMONTH, BYSETPOS and WKST. An event with any other rule is kept on its
    first date only and counted in `unknown_repeats`.
  - **Time zones.** Godot can give the local UTC offset for now only, not for another date. So a
    time with a TZID is worked out from the VTIMEZONE in the same file. A time ending in Z is
    UTC. A zone the file does not describe is taken as this computer's time, and is named to the
    player.
- **`ReminderBook`** (`app/reminder_book.gd`, a `RefCounted`) holds the player's own reminders
  and the calendars, and answers `occurrences(from, to)`, `due(now)`, `done()` and `snooze()`.
  - Every question is given "now", so tests can ask about any moment.
  - A date is kept as the clock shows it. A timer and a snooze are kept in UTC; `clock_bias` is
    the distance between the two.
  - Saved in `user://reminders.json`, with a copy of each calendar in `user://calendars/`. A web
    calendar's address is stored there in plain text.
  - **What is never said**: an event from before its calendar was added (`since`), anything
    answered, and a repeating date or a calendar event more than an hour late (`LATE_SECONDS`)
    and over. A date set to happen once is said however late. A repeating timer whose time passed
    while the app was closed or reminders were off starts afresh (`wake`).
- **`Reminders`** (`app/reminders.gd`, a `Node`) asks the book once a second what is due and
  shows one note at a time. A note opens only when reminders are on, something is due, a mate is
  out (it waits while the mates step aside for a full-screen program) and no other note is open.
  - With several mates out, `teller_stage()` prefers one that is not `_busy`: not announcing, not
    hidden, not in a game of hide and seek and not in a power nap. With no other mate out, a game
    of hide and seek is ended so that the note can be seen.
  - **Who says it, and how** is the player's choice, on the window's "Who tells you" card. Both
    are kept in the book's `options`: `teller` (a buddy's id; `""`, the default, is whichever
    mate is free) and `act` (`MateBrain.ACT_HOP`, the default; `ACT_DANCE`; or the id of one of
    the buddy's own dances or actions). `teller_stage()` takes, in this order: the chosen buddy
    if it is out and not busy; any mate that is not busy; the chosen buddy though busy; the first
    mate out. So a reminder is never late for the sake of the choice. The act is done by
    `MateBrain.remind()`, as a break reminder's is: a buddy without that move hops.
  - A note that is up moves when another buddy is chosen, or when the mate holding it is changed
    for another buddy (`_asked_teller`, `_stage_is`). It does not follow a mate that merely
    becomes free: a note that hopped about would be worse than one held by the second choice.
  - `teller_choices()`, `act_choices()` and `try_act()` are what the card shows and does. The
    list of a buddy's own moves is `CharacterLibrary.own_moves_of()`, which the Settings page's
    break card uses too; it reads a pack's files without loading a picture.
  - The note is placed clear of whatever is above the mate's head, a timer's chip included
    (`MateStage.body_and_above_on_screen()`, `MateView.above_head()`).
  - A note whose reminder or calendar was removed or switched off is put away
    (`ReminderBook.wanted()`).
  - A link opens only when the player presses "Open the link", and only if it is `http` or
    `https`.
  - Web calendars are fetched again every six hours (`REFRESH_SECONDS`).
- **`ReminderPrompt`** (`ui/reminder_prompt.gd`) is the note: its own always-on-top, unfocusable
  window on the desktop, a layer in the room. **`RemindersView`** (`ui/reminders_view.gd`) is the
  window with the month, "Coming up", the player's reminders, the calendars, the options and
  "Who tells you".
- **`ReminderText`** (`app/reminder_text.gd`) puts dates into words through `Labels`.
- **The Calendar library** (`addons/calendar_library`, by Peter Höglund, MIT) lays out the
  month. It is plain GDScript, not an editor plugin, so nothing in `project.godot` enables it.
  The copy has one fix: weekdays use `posmod(..., 7)`, because `% 7` went negative for the first
  years of each century. Its README says so; keep that note if the library is updated.
- **Colours.** A reminder and a calendar each have a `"colour"`: one of the eight ids of
  **`ReminderColours`** (`ui/reminder_colours.gd`; gold when none or unknown), or a colour of
  the user's own, `"#rrggbb"` in lower case. An occurrence
  does not carry it: `ReminderBook.colour_of(what)` looks it up as the note is shown, so a
  change shows at once. `ReminderBook.set_look(id, colour, sound)` changes either.
  - `ReminderColours.checked(value)` is what is kept: the id, `"#RRGGBB"` in lower case, or
    gold. `"#ffd166"` stays `"#ffd166"`: it is not turned into `"gold"`.
  - Each list of colours in `RemindersView` ends with **Custom colour...**
    (`ask_custom_colour`), which opens `StudioUI.ask_colour`: a `ColorPicker` with no alpha, no
    intensity, no swatches and no screen sampler. The list goes back to the colour it had, and
    only **OK** chooses (`take_custom_colour`). A custom colour is listed only while it is the
    one chosen.
  - `ReminderPrompt` draws the border in the colour as chosen, and the top line's words in
    `ReminderColours.readable(colour)`: mixed with white until its luma is `TEXT_LUMA` (140).
    The eight are above that and unchanged.
- **Checks.** `_test_calendar_files`, `_test_reminder_book` and `_test_reminders` in
  `tests/run_tests.gd`, and an inline block in the tour (a real note above a mate, answered with
  the mouse). Calendar files for the checks are written by the tests themselves.

### 2.14 Sounds

A reminder's note, a timer that is up and a break each play a sound. The feature id is `sounds`
and the player's switch is `AppSettings.sounds`, with `sound_volume` (10 to 100, 70 to begin
with). `Sounds.offered()` is what the menu, the Settings card and the Reminders window ask: the
feature is in the build, the system can play, and the build has something to play a sound for.

- **Why a second copy of the app plays it.** With a real audio driver Godot keeps the system's
  sound output open and a mixing thread awake about a thousand times a second, all day
  (PR #11 measured it). So `audio/driver/driver` stays "Dummy" on computers, and **`Sounds`**
  (`app/sounds.gd`, one `Node` held by the app as `sounds`) starts the app's own executable
  again for each sound: `--headless --audio-driver <WASAPI|CoreAudio|PulseAudio>`, then
  `-- --play-sound <file> --volume <0..1>` (`Sounds.helper_command()`; in the editor, `--path`
  too). `boot.gd` gives that copy a **`SoundHelper`** (`app/sound_helper.gd`) and nothing else.
  It is up in about 0.3 s, quits a quarter of a second after the sound ends, and cuts a sound
  off at 30 s. Exit code 1 for a file it cannot play, 2 for none given. With no sound server,
  Godot falls back to no output and the copy still exits 0.
  - Where the driver is not "Dummy" (Android), `Sounds` plays the file itself
    (`plays_itself()`). In a browser and on iOS `can_play()` is false and nothing is offered.
  - One sound at a time: a new one takes the place of the last. `stop(which)` ends it (the
    copy is killed), and `playing()` asks after it; a timer asks after stopped copies until
    the system has let go of them.
- **Which sound.** A choice is `""` (`Sounds.USUAL`: the usual sound of its kind), `"none"`,
  one of `BUILT_IN` (`chime`, `alarm`, `eating`, `sleeping`: `res://sounds/<id>.wav`) or
  `"file:<name>"`, a file in the folder in use (`OWN`). The kinds are `reminder`, `timer` and
  `break`, each with a usual sound in `AppSettings` (`reminder_sound`, `timer_sound`,
  `break_sound`). A reminder or a calendar has a `"sound"` of its own in the book
  (`ReminderBook.sound_of`); timers and breaks always play the usual one. A choice whose file
  is gone falls back to the usual sound.
- **The player's own files**: WAV, Ogg Vorbis or MP3, 10 MB at most, 50 listed.
  `Sounds.add_file()` reads the file as a sound first (`SoundHelper.stream_from`) and refuses
  one that is not, then copies it. They are data: nothing is loaded from them but audio.
- **Which folder.** `Sounds.folder_in_use()` is where they are read from, at its top level
  only, each time a list is filled (nothing is cached).
  - `Sounds.folder` is the usual one, `user://sounds`. `Sounds.chosen` is a folder the user
    chose, or `""`. It is the setting `AppSettings.sounds_folder` (a whole path,
    `Sounds.checked_folder`), which `BuddyDesktopApp` passes on as it starts and in
    `apply_settings()`, and the Settings page when it is changed there (`set_sounds_folder`).
  - A chosen folder that is not there is not used and not made: `chosen_gone()` is true, the
    usual folder is used, and the setting is kept.
  - In a chosen folder the files are the user's: `remove_file()` always returns false, and
    `add_file()` never writes over a file. A different file of the same name gives the
    problem `"exists"`; the same file gives the choice and writes nothing. The usual folder
    works as before (a file of the same name is replaced).
  - **Scan again** (`SettingsTab.scan_sounds`) fills the card again and emits
    `AppSettings.changed`, which is what the other lists of sounds listen to.
  - The copy that plays a sound is handed the file's path, so a chosen folder needs nothing
    from it.
- **Who rings.**
  - `Reminders._ring()` as a note opens, and `_ring_again()` every `RING_EVERY` (180 s) while
    it is unanswered, `MOST_RINGS` (5) in all: not while the player is away, and at once when
    they are back. An answer stops the sound.
  - `MateStage.ring()` and `remind_break()` take the kind to play; `Timers` passes `"timer"`
    for a timer that is up and a call back to focus, `"break"` for a break. `hush()` stops it
    (a click on the mate, **Stop**, a snooze).
- **The four sounds** are written by `sounds/_source/make_sounds.py` (sine waves and noise;
  the same files every run). Godot imports them as `AudioStreamWAV`.
- **Checks.** `_test_sounds`, `_test_sounds_folder`, `_test_custom_colours`,
  `_test_sounds_in_the_app`, `_test_sounds_folder_in_the_app` and
  `_test_colour_picker_in_the_app` in `tests/run_tests.gd`. They never
  play anything: `Sounds.heard()` is false without a screen, and `Sounds.player` is a hook that
  is handed the file and the volume instead. The tour (which has a screen) lets a timer ring
  and checks that a copy starts, is gone when the mate is clicked, and that one left alone quits
  by itself; it also plays a file from a chosen folder, and opens the colour picker in a real
  window. `command_line_check.sh` runs the copy for each of the four sounds, for a file in a
  folder of the user's, and its bad inputs.

---

## 3. Characters

Full guide: `docs/MAKING_CHARACTERS.md`. Customising builds: `docs/CUSTOMIZING.md`.

### 3.1 Two kinds

1. **Picture characters**: a folder of images. They work from the user's folder and from the
   Workshop.
   - One `idle.png` is enough. Other clips come from file names: `walk`, `sit`, `sleep`, `drag`,
     `fall`, `dance_*`, `action_*`, `react_pet`, `react_eat`, and `fish_hold`, `fish_reel`,
     `fish_stow`, `fish_unstow`, `fish_walk`.
   - Sheets are named `name_<cols>x<rows>.png` or `.webp`, or a folder of frames.
   - GIFs are converted to sheets by the importer. Animated WebP needs
     `tools/convert_animation.py`.
   - Limits: 400 frames per clip; frames are shrunk to 640 px on the longest side when loaded.
2. **Drawn characters**: `characters/<id>/character.gd` extending `DrawnCharacter`, posed by
   `LimbPose`. They load **only from `res://`**, so a download can never run code. Remix is the
   only one, and the fallback when a character fails to load.

### 3.2 character.json

Optional, and `// comments` are allowed. The fields are listed in MAKING_CHARACTERS
"character.json". The main ones:

- whole character: `name`, `height`, `facing`, `mouth`, `faces`, `pixelArt`, `fps`,
  `removeBackground`, `tolerance`, `normalize`;
- hats and colours: `hats`, `hatWidth`, `hatUnder`, `skin`, `mainColour`;
- per clip: `file` or `folder`, `columns`, `rows`, `count`, `start`, `row`, `frames`, `fps`,
  `durations`, `loop`, `name`, `travel`, `scale`, `anchor`, `grip`.

`characters/kori/character.json` is the reference example.

### 3.3 How the shipped buddies are made

- 18 folders in `characters/`. Each picture buddy's frames come from a Python script in its
  `_source/` (`make_frames.py`).
- Kori, Ember, Lightbulb, Scarecrow, Jester and Frankie are drawn from shapes
  (`tools/chibi_art.py`).
- Pebble, Lark, Rowan, Biscuit, Mochi, Twiga, Kibo and Hana are cut from one picture and animated
  (`tools/puppet_art.py`). Sherlock and Dracula use `tools/paper_puppet.py`.
- Panda is a model in three dimensions, drawn afresh for every frame by its own script
  (`characters/panda/_source/make_frames.py`; numpy and Pillow only). Its numbers were fitted to
  the four views of `reference.webp` by `fit_model.py`, beside it. It is the first shipped buddy
  with `react_pet` and `react_eat` clips.
- The scripts also write the sheets, their `.import` files and `character.json`.
- The source pictures of Sherlock and Dracula are not in the repo (`.gitignore`).
- Picture sheets in `res://characters` need `.import` files set to **Keep File**. The app reads
  the files itself. See README "Exporting".

### 3.4 Adding a buddy to the project

1. Make the folder in `characters/<id>/`. Buddy Studio, `tools/new_character.gd`, or a copy of
   `characters/_templates/image_pack` all work.
2. Add a `break.message_<id>` label to `Labels.DEFAULTS` **and to every file in
   `config/translations/`**. The tests check every shipped buddy has one in every language.
3. If the art is AI-generated, update the disclosure (section 5.8).
4. Check it with the pack checker:
   - `godot --headless --path . -- --check-character "characters/<id>"`;
   - Buddy Studio > Buddies > **Check its files**;
   - in the app, Character > Check characters...
5. The tests include a `_test_<buddy>()` per shipped buddy (for example `_test_mochi`). Add one
   for a new buddy, following the pattern **(that this is required is inferred from the pattern)**.
6. `python3 tools/choose_characters.py ...` changes which buddies a build ships, by editing
   `exclude_filter` in `export_presets.cfg`. Do not commit those edits by accident;
   `--all` undoes them.

---

## 4. Build, run, test, release

### 4.1 Getting Godot 4.9 dev 1

The project needs Godot **4.9 dev 1** (`config/features` says "4.9"). CI downloads it from
`godotengine/godot-builds`, with `GODOT_VERSION: "4.9"` and `GODOT_STATUS: "dev1"` in
`.github/workflows/build.yml` (and the same in `mobile.yml`; a check keeps them equal). The
download logic is in `.github/actions/setup-godot/action.yml`.

```bash
curl -fSL -o godot.zip \
  https://github.com/godotengine/godot-builds/releases/download/4.9-dev1/Godot_v4.9-dev1_linux.x86_64.zip
unzip godot.zip && mv Godot_v4.9-dev1_linux.x86_64 godot && chmod +x godot   # put it on PATH
# Export templates (only for exports), about 1.3 GB:
#   .../4.9-dev1/Godot_v4.9-dev1_export_templates.tpz
#   unzip; move templates/* to ~/.local/share/godot/export_templates/4.9.dev1/
```

The standard build is enough; .NET is not needed. Windows CI uses `Godot_v4.9-dev1_win64.exe.zip`
and its `*_console.exe`.

On Windows, the suite writes to `user://`, which is under `%APPDATA%`. To keep a test run away
from your own settings and buddies, set `APPDATA` to an empty folder for that shell first.

### 4.2 Import and run

```bash
godot --headless --import                 # once, and after adding classes or assets
godot --path . -- --fresh                 # run the app; app options go after a lone --
godot --path . -- --inside                # room (phone) layout on a PC
godot --path . -- --studio                # Buddy Studio alone
godot --headless --path . -- --help       # every option
```

- In the editor, untick Game > (three dots) > **Embed Game on Next Play**. Otherwise the app shows
  help instead of a mate.
- Studio, the animation editor and the character preview also run as scenes (F6).
- `--fresh` ignores saved settings and saves none. It does **not** isolate the rest of the user
  folder: characters, inbox, exports, `labels.json` and achievements still live in
  `~/.local/share/Buddy Studio Desktop` on Linux (`config/custom_user_dir_name`).

### 4.3 The checks

| Check | Command | What it covers |
| --- | --- | --- |
| Headless suite | `godot --headless -s tests/run_tests.gd` | 2045 checks with the phone builds (2034 with the shorter list of achievements, 2031 with the choice of who says a reminder, 1996 with Panda, 1968 with the reminders, 1795 at `04fbf94`), in about 100 `_test_*` functions. Exit 0 only if all pass and no unexpected `SCRIPT ERROR`. Then grep the output for `leaked at exit` and `still in use at exit`; CI fails on either. |
| Desktop tour | `xvfb-run -a -s "-screen 0 1920x1080x24" godot --rendering-driver opengl3 --path . -s tests/desktop/desktop_tour.gd -- --fresh` | The real app in a window, driven with real X11 mouse input (`tests/desktop/x11_input.py`). 213 checks with the reminders (196 at `04fbf94`). CI fails on `leaked at exit`, `still in use at exit`, `SCRIPT ERROR` or `SHADER ERROR`. Needs `xvfb`, `libgl1-mesa-dri`, `libxtst6`, `python3-pil`, `zip`. `SHOT_DIR=...` saves screenshots. |
| Quit check | `ROUNDS=3 tests/desktop/quit_check.sh` (default 5; `LOAD=1` keeps every core busy) | Quits while clips are still decoding; the app must exit by itself. |
| Command-line check | `tests/desktop/command_line_check.sh` | Every option: exit code, output, files made (76 checks at the last count). Needs Pillow. |
| X11 windows check | see below | DesktopWatch's `windows()` and `window_rect()` against real windows under openbox. Needs `openbox`, `xdotool`, `x11-utils` (xmessage, xprop, xwininfo), `python3`. |
| Native load check | `godot --headless -s tests/check_native.gd` | DesktopWatch and GodotSteam load and answer. CI runs it on Windows. |
| Benchmark | `godot --headless --path . -s tools/benchmark.gd`; `BENCH=app BENCH_MATES=4 xvfb-run -a godot --path . -s tools/benchmark.gd -- --fresh` | Timings, not pass or fail. |
| CPU | `python3 tools/perf/measure_cpu.py --help` | CPU per scenario, each with its own user-data folder. Needs psutil (and Pillow for `--screenshots`). Starts its own Xvfb on Linux. |

Run the X11 windows check like this (copied from CI):

```bash
timeout 300 xvfb-run -a -s "-screen 0 1920x1080x24 -noreset" sh -c '
  openbox --sm-disable & wm=$!
  until xprop -root _NET_SUPPORTING_WM_CHECK 2> /dev/null | grep -q "window id"; do sleep 0.1; done
  godot --headless --path . -s tests/desktop/windows_check.gd; code=$?
  kill $wm; exit $code' 2>&1 | tee windows.log
grep -E "FAILED|SCRIPT ERROR|SHADER ERROR|leaked at exit|still in use at exit" windows.log && echo BAD
```

Notes:

- The quit and command-line scripts point `HOME` and `XDG_*` at a temporary folder, so they do
  not touch your user data.
- The headless suite uses `user://_tests` and deletes it at the end. The tour uses
  `user://_tour` and the real inbox, and removes what it added.
- The README omits `--rendering-driver opengl3` from the tour command; CI uses it.
- The suite prints some expected errors on purpose:
  - `ERROR` lines about damaged pictures (it announces them first);
  - exactly one expected `SCRIPT ERROR` about `delay_msec`, announced as "A SCRIPT ERROR about
    'delay_msec' follows: a call that fails, on purpose." It is counted by
    `ScriptErrorCounter.expect(1)` and does not fail the run.

  So CI's suite step does not grep for `SCRIPT ERROR`. Every other check step does.

### 4.4 CI jobs (`.github/workflows/build.yml`)

Triggers: push to `main`, tags `v*`, pull requests, and manual dispatch (with an optional
`characters` input). A newer push to the same ref cancels the older run.

| Job | Needs | What it does |
| --- | --- | --- |
| `test` (Tests), 20 min limit | none | Import, headless suite (+ leak grep), desktop tour, X11 windows check, quit check (`ROUNDS=3`), command-line check. |
| `native` (matrix linux/windows) | none | Builds DesktopWatch from source (scons; zig for Linux; mingw for Windows). Linux: needs glibc 2.28 at most and exports only `desktop_watch_library_init`. Checks the **committed** binary contains `DESKTOP_WATCH_VERSION` from `src/desktop_watch.cpp`. |
| `windows-check` | none | On `windows-latest`: imports and runs `tests/check_native.gd`. |
| `export` (matrix Windows, Linux, macOS, Web) | test | Exports the release builds, adds `THIRD_PARTY_NOTICES.txt` (`tools/write_notices.gd`) and the Studio launcher, packages, uploads artifacts (14 days). The Web build is opened in the runner's Chrome right after its export (`tests/web/browser_check.js` with `playwright-core`; pictures in the `web-check` artifact), and the page for GitHub Pages is put together on every run (`build/pages`: the web build and `privacy.html`; with the variable `PAGES_CHARACTERS`, exported again with those buddies only and tried in the browser too). It is uploaded for Pages only when `DEPLOY_WEB_TO_PAGES == 'true'` and on `main`. |
| `cpu` (windows, ubuntu) | test, export | Runs the exported build with `measure_cpu.py`. Fails on a crash, more than 50% of a core, or mates not visible in screenshots. Software rendering, so the numbers are an upper bound. |
| `character-packs` | test | Zips each `characters/<id>` (not `_*` or `remix`) without `_source`. |
| `android` | test | Exports and signs the APK (a throwaway key unless secrets are set). Exports a `--verbose` copy and runs `.github/android/smoke.sh` on an API 34 emulator. |
| `release` | export, android, character-packs | **Only on `refs/tags/v*`**: a GitHub Release with every artifact. |
| `steam` | test | **Only on `v*` tags and when the variable `STEAM_APP_ID` is set.** Writes the App ID (and optional `STEAM_ALLOW_API_KEYS`, `STEAM_FEATURES_OFF`, `STEAM_CHARACTERS`) into config, exports Windows, Linux and macOS, uploads with `game-ci/steam-deploy` to a non-default branch (`beta` or `STEAM_BRANCH`), in the `steam` environment. |
| `pages` | export | Only if `DEPLOY_WEB_TO_PAGES == 'true'` and on `main`, and it needs Settings > Pages > Source set to "GitHub Actions". **It has never run**: the variable is not set on this repository. |

#### The phones workflow (`.github/workflows/mobile.yml`, "Mobile apps")

Trigger: manual dispatch **only**, with a box for Android, a box for iOS and an optional
`characters` input. A check in the suite fails if it gains another trigger. It needs no secret
and uploads to no store. `GODOT_VERSION`, `GODOT_STATUS` and `GAME_NAME` must equal
`build.yml`'s (also checked).

| Job | Runs on | What it does |
| --- | --- | --- |
| `android` | ubuntu | Exports the APK as `build.yml` does (the export installs Godot's Android build template, `/android`, ignored by git). Then switches the Gradle build on for that one export (`sed` on the Android preset, put back with `git checkout`) and exports an `.aab`. Checks the bundle's manifest and its signature (`jarsigner -verify`). Signed with a throwaway key unless the `ANDROID_KEYSTORE_*` secrets are set. |
| `ios-project` | ubuntu | Exports the **iOS** preset. On Linux, Godot makes only the Xcode project. Uploads it as a `.tar.gz`. |
| `ios` (needs `ios-project`) | macos-latest | `xcodebuild` builds the project for a real iPhone without signing and packs `…-ios-unsigned.ipa`. If `IOS_CERTIFICATE_P12_BASE64` and `IOS_PROVISIONING_PROFILE_BASE64` are set, it archives and exports a signed `.ipa` too (team, identifier and method come from the profile). Uploads the `.ipa` files, **then** tries the app on a simulated iPhone. |

Things to know before you change it:

- **`secrets` cannot be used in an `if:`.** A step reads them into an output
  (`steps.has.outputs.signing`), and later steps test that. A check in the suite fails if an
  `if:` names a secret.
- **A dispatch-only workflow cannot be tried from a pull request.** GitHub runs
  `workflow_dispatch` only for a workflow that is on the default branch. While it was written, a
  temporary `pull_request` trigger (filtered to its own paths) ran it; that trigger was removed
  before the merge. Do the same if you rework it.
- **Godot 4.8 RC 2 cannot build a simulator app.** Its simulator `libgodot.a` holds x86_64
  only and its simulator `libaccesskit.a` holds arm64 only, so neither architecture links. The
  try therefore relabels the device build for the simulator (`.github/ios/for_simulator.sh`:
  `vtool -set-build-version iossim`, `Info.plist`, ad hoc signature). That needs an arm64 Mac.
- **The iOS signing steps have never run**: the repository has no Apple certificate. Treat them
  as a draft until someone with an Apple Developer account tries them.

Releases:

- `git tag vX.Y.Z && git push origin vX.Y.Z` starts the release and Steam jobs. Only the owner
  should do this.
- At the time of writing the GitHub API listed **no tags and no releases**, so 1.5.0 may never
  have been tagged there **(unverified why)**.
- Exports from a local editor: Project > Export, after installing templates. The Android
  `package/unique_name` is `com.friendlyuser.pocketbuddies` (on Google Play as "Pocket Buddies:
  Virtual Pet", a draft app there since 2026-12-05). Change the iOS preset's
  `application/bundle_identifier` (`com.example.buddystudiodesktop`) and
  `application/app_store_team_id` (`XXXXXXXXXX`, a placeholder) before any real iOS release.
- `export_presets.cfg` excludes tests, docs, `canvas/`, `_source/` folders and the tooling from
  every build. macOS also excludes `addons/desktop_watch`. Web, Android and iOS also exclude both
  native add-ons.

---

## 5. Conventions

### 5.1 Code

- GDScript with static typing everywhere: `:=`, typed arrays (`Array[MateStage]`), return types.
  Indent with tabs.
- One `class_name` per file for reusable classes. Tool scripts (Studio tabs) have none.
- **Doc comments.** Every script starts with `##` lines saying what it is for. Every public
  function and variable has a `##` line above it, in Godot's BBCode (`[method X]`, `[code]...[/code]`,
  `[br]`). Comments explain *why*, often with measurements. Keep this density; Godot's F1 help is
  built from it.
- House rules (`docs/EXTENDING.md` section 2), short form:
  1. Every visible word goes through `Labels.text()`.
  2. Nothing throws. Fallible functions return the result or a `String` saying what went wrong
     (or `""` for success).
  3. Slow work goes to the background (`run_job`, `BackgroundJobs`, `BackgroundWork`).
  4. Build settings go in `config/buddy_config.json`; player settings in `AppSettings` (add the
     name to `SWITCHES` for an on/off switch).
  5. Ask `Platform`, not `OS.get_name()`.
  6. Comment for the next person.
  7. Never run code from a user's folder.
  8. Keep the tests passing, and leave nothing behind at exit.
- `docs/EXTENDING.md` section 3 lists where each kind of change goes. It has step-by-step
  tutorials for a dance move, a setting, a menu item, a Studio tab, a command-line job and a help
  page.
- The tests hard-code some counts, which must change when you add one: the built-in moves (15,
  in `_test_moves`), the Studio tabs (9, or 8 without the AI keys tab) and the achievements (17).

### 5.2 Language in all text

Code comments, docs, labels, commit messages and changelog all use the same style:

- British spelling: colour, behaviour, customising.
  - Exceptions are fixed names: `CUSTOMIZING.md`, Godot's API.
  - `colour` is also used in identifiers and options (`--colour`, `MateSettings.colour`,
    `ColourVariants`).
- Plain English, short sentences, no marketing, no jargon where a plain word works.
- Numbers instead of adjectives: "took 98% to 101% of a core, now 27%".
- "Mate" is a figure on screen; "buddy" is a character.

### 5.3 Commits

From `git log`:

- **Subject**: the user-visible change, often with an area prefix. For example:
  - "Perching: a leap that misses is over once it falls past the title bar it leapt for"
  - "Race: the name tags written over all the racers, so that no hat hides a name"
- **Body**:
  - what was wrong, with measured numbers ("in a probe of 300 leaps, 46 misses came down inside
    a mate");
  - what changed, naming the functions;
  - the new checks, and **that they fail without the fix** (quoting the failure output);
  - who found it (for example "Found by an independent check of ...").
- Commits made with an AI assistant end with the `Co-Authored-By:` trailer and session line that
  the harness asks for.
- A separate final commit, "Changelog: <title>", adds the change set's entry.

### 5.4 Changelog

- Newest at the top of `CHANGELOG.md`. Each change set or PR gets
  `## Unreleased: <title in plain words>`, with `### New`, `### Fixed`, `### Faster`,
  `### Changed`, `### Checked` as needed. Occasionally there are `### Looked at, and not used`
  or `### Known, in Godot`.
- `### Checked` states the Godot version and the check counts: headless total, tour total,
  quit rounds and command-line count. It also lists which new checks fail without their fix.
- Released versions have `## 1.5.0: <title>`.

### 5.5 Branches and PRs

- Work happens on a feature branch. Recent ones were named `claude/<random-name>`.
- Larger branches go through rounds of independent review ("Merge the second check of ...",
  "Merge the third check of ..."), merged into the branch.
- PRs into `main` are merged with a **merge commit** whose subject is
  `Merge pull request #N: <title>`. Do not squash or rebase.
- PR bodies (for example #38) describe each problem and fix in plain words, list the checks with
  counts, and end with "Notes for reviewers" for what was left as it is.
- At the time of writing there are no open PRs.

### 5.6 Tests for every fix

- Every fix gets a check in `tests/run_tests.gd` (`_check(condition, "what it checks")`), or in
  the tour if it needs a real window.
- The check must be shown to **fail without the fix**: revert the fix locally, run, see FAIL,
  restore. Say so in the commit body.

### 5.7 Nothing leaked at exit

CI fails if Godot prints `leaked at exit` or `still in use at exit` after the suite, the tour,
the windows check or any command-line run.

- Free nodes you create.
- Do not keep closed menus.
- Use weak references where a long-lived object would otherwise hold a short-lived one.
- `--verbose` names the leaked class. `Node.get_orphan_node_ids()` helps find orphans
  (EXTENDING section 11).
- Freeing **while running** matters too. The suite and the tour check that removed brains, ended
  fishing trips, ended hide-and-seek games and closed menus are freed.

### 5.8 AI disclosure

AI-made art and translations must be disclosed. When adding any, update all of these (pattern
from commit `cbd96b7^2`, the fishing pictures):

- `docs/AI_DISCLOSURE.md`, including its suggested answer for Steam's content survey;
- the About page labels `help.about_ai*` in `app/labels.gd`, and their translations;
- README "Made with AI";
- `docs/STEAM.md`'s summaries of AI-generated art;
- the changelog entry, and notes beside the pictures (`_source/README.md`).

Each translation file starts with a comment saying it was AI-translated and not yet checked by a
native speaker; keep that.

---

## 6. Current state (at `04fbf94`, 5 December 2026)

### 6.1 Recently merged PRs (newest first)

- **#38** A leap past another mate, and every racer's name in sight: perching-leap and race
  name-tag fixes.
- **#37** Perching, hats and colours, timers, five more languages (zh_TW, ko, de, es, fr), and
  Godot 4.8 RC 2.
- **#36** Free what the app is done with, let the screen sleep, and draw Studio only when it
  changes (`DrawWhenChanged`, weakref fixes, smaller item buffer).
- **#35** Nothing left behind at exit, CI that checks for it, and the toys drawn for less.
- **#34** The Lightbulb: a new buddy, brought up to date.
- **#33** AI disclosure: the pond, the boot and the coin of fishing are AI-generated.
- **#32** Toys: a carrot, a stick, a bed and a trampoline.
- **#31** Fishing: the buddy fetches its catch; Twiga, Lark and Rowan put away what they hold.
- **#30** The boot and the coin with no black left round them.
- **#29** Fishing, and Mochi fishes.
- **#28** Mochi, a new buddy (calico cat).
- **#27** The mates' race.
- **#26** Hide and seek among bushes, alone or with a mate.
- **#25** Hana, and the buddy a new mate starts as.
- **#24** / **#23** Twiga and Kibo; reworded break messages.

Use `git log --merges --format='%h %ad %s' --date=short | grep 'Merge pull request'` for the
full list.

### 6.2 Godot version, and why a dev snapshot

- The project moved from 4.7.2 to 4.8 RC 1, then RC 2, then 4.8 stable on `main`. The
  `godot-4.9-dev` branch moves it on to 4.9 dev 1. See the changelog entries "Godot 4.8
  (release candidate 1)", "perching, hats and colours, timers, five more languages, and Godot
  4.8 RC 2" and "Godot 4.9 dev 1".
- The reasoning: the work for 4.9 is done ahead of it, on a branch, while `main` ships 4.8.
- 4.9's headline change, a thread of its own for drawing ("Separate"), is only for new
  projects: the project manager writes it into them. The engine's default is still "Safe",
  which this project keeps by leaving `rendering/driver/threads/thread_model` out of
  `project.godot`. `_test_godot_49` fails if that ever changes.
- The code uses 4.8-only APIs, so going back to 4.7 is not trivial:
  - `OS.get_preferred_locales()`;
  - `FuzzySearch` in the Studio's searches;
  - `Label` `resize_font_to_fit`;
  - the joypad focus setting.
- **With each new 4.9 snapshot** (dev 2, beta, RC, stable): change `GODOT_STATUS` (both
  workflows), update the README's link and this section, re-run every check, and add a
  changelog entry.
  - Watch the Android step: it names Godot's editor-settings file after `major.minor`.
  - Watch the documented Godot bug in `BackgroundWork` (the pool hang at shutdown). Re-test
    `quit_check.sh` with `LOAD=1` before relying on any fix in Godot.

### 6.3 Known issues and limits

From README "Known limitations":

- Windows click-through uses a window region that also clips drawing, so a small see-through
  square follows the pointer over a mate's empty space.
- Wayland: the app runs through XWayland. Native Wayland cannot place windows or keep them on top.
- Full-screen pause and perching need DesktopWatch: Windows and X11 only. There is no macOS
  library.
- Idle-time-as-break works only on Windows and X11.
- Godot 4.6+ X11 event thread wakes about 1,000 times a second (GH-113537). It costs 2% to 4% of
  a core and cannot be fixed by the project.
- Translations are AI-made and unchecked by native speakers.
- CJK uses system fonts (boxes where there are none; the web build never auto-picks CJK).
- The web build (README, "In a browser"): every buddy's pictures are fetched before the app
  starts (about 180 MB in all); what is saved lives in the browser's storage for the page's
  address; tried in Chromium only (CI, and by hand at a phone's size with touch), never in
  Firefox, Safari or a real phone's browser.
- Drawn characters only from `res://`. GIF and animated WebP are not read by Godot itself.
- Per-monitor DPI on Windows is set by DesktopWatch; the app resizes its own windows across
  screens.
- Sounds (section 2.14): none in a browser or on iOS; a timer or a break cannot be given a
  sound of its own (only the usual one for its kind); Android's notification for a reminder
  that comes due with the app out of sight uses the phone's own sound.
- Reminders (section 2.13):
  - a calendar's own alarms are not used;
  - a repeat rule the reader does not know shows on its first date only;
  - a time zone the file does not describe is taken as this computer's;
  - to change a reminder, the player removes it and adds it again;
  - a web calendar's address is stored in plain text in `reminders.json`.

From the CHANGELOG "Known" sections:

- "Known, in Godot": Windows with Intel HD Graphics Gen 7 to 9.5 draws through ANGLE. Whether
  see-through windows stay see-through there is unchecked.
- "Looked at, and not used (or not yet)":
  - V-Sync off (worth trying on real hardware);
  - drawing straight to screen;
  - **loading a buddy in the background**: switching buddy freezes all mates for 0.2 to 0.8 s;
  - fewer mipmap levels.
- "Known issues" (an older entry, "lighter, steadier editing ..."):
  - closing a buddy still waits for unrelated queued background work;
  - symlinks inside buddies are handled imperfectly by imports;
  - Windows symlink cases are untried;
  - CPU was measured only without a GPU.

  Whether all of these are still open is **(unverified)**.

From the PR #38 "Notes for reviewers":

- A leap still fails when a mate sits on the title bar where the leaper lands.
- A small leaper can overlap a much bigger mate below it for up to 1.5 s.
- In wide or full-screen race windows, outer lanes' names go above the window.
- On a bend, side-by-side names overlap.

Doc drift noticed while writing this:

- The README says "More than 900 automatic checks"; the suite has 2045.
- The README's layout list is missing newer files (section 2.12).
- The README's tour command lacks `--rendering-driver opengl3`.

---

## 7. Working on this repo as an AI assistant

### 7.1 Before you start

- Read `docs/EXTENDING.md` (sections 1 to 3 and 11) and the top three CHANGELOG entries. Skim the
  header comment of every file you will touch; they are accurate and dense.
- Run `godot --headless --import` once in a fresh checkout before any script run. Without it,
  `class_name` lookups fail.
- Check `git status`. Never commit stray edits to `export_presets.cfg` (from
  `choose_characters.py` or Android's `extra_args` trick) or generated `.import` files.

### 7.2 Running checks safely

- **Never run two desktop tours at once**, or a tour and the app, on one machine and user.
  - They share `~/.local/share/Buddy Studio Desktop` (inbox, `_tour` folder, characters,
    achievements) and fail each other.
  - Running more than one is a likely, but unverified, risk for any two runs of the app.
  - To isolate a run, point `HOME`, `XDG_DATA_HOME`, `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` at a
    temporary folder, as `quit_check.sh` and `command_line_check.sh` do. The tour passes that way
    too: with `XDG_DATA_HOME` and `XDG_CONFIG_HOME` set to a folder of its own, it passed 196 of
    196 on 5 December 2026. Even so, run one tour at a time.
- **Always pass `--fresh`** to the tour and to manual runs used as evidence, so saved settings
  (mates, Smoothness, battery saver, language) do not change results.
- **Budget time.**
  - The suite (2045 checks), the tour (217 checks with real waits), the quit check (several app
    starts) and the command-line check (dozens of Godot starts) each take minutes.
  - CI gives the whole Tests job 20 minutes.
  - Run them in the background with output to a log, and grep the log.
  - Do not cut them short and report a pass.
- **Read the whole log.** Exit code 0 is not enough. Grep for:
  - `FAIL`, `SCRIPT ERROR`, `SHADER ERROR`, `leaked at exit`, `still in use at exit`;
  - and for the windows check, `FAILED`.
- **The suite's one deliberate `SCRIPT ERROR`.** It is about `delay_msec`, announced on the line
  before it, and expected by the counter. Do not "fix" it. Any other `SCRIPT ERROR` fails the run.
  The suite also prints announced `ERROR` lines about deliberately damaged pictures.
- **Tour checks that depend on the whole app's frame rate.** Several checks wait for
  `Engine.max_fps` to equal a given rate. That rate comes from the busiest of **all** mates, live
  games and catches, and from whether Studio is open (see `_update_frame_rate`). Anything left
  busy breaks a check that seems unrelated:
  - a second mate dancing;
  - the pointer near a mate;
  - a toy still running;
  - Studio left open;
  - a moving catch.

  Clean up state between tour sections. When a frame-rate check fails, read the `_busy_with()`
  text it prints.
- **One such check has failed intermittently.** "wearing a hat, standing quietly, the app rests as
  ever" failed once on 5 December 2026 (60 frames a second, while that mate was at rest: activity
  1, IDLE). The next local run and CI both passed. Its cause was not found. `_busy_with()` shows
  only that one mate, so another mate may have held the rate up. If it fails again, print every
  stage's `activity()` at that point before changing anything.
- **DrawWhenChanged in the tour.** Xvfb has no compositor, so the tour forces
  `DrawWhenChanged.even_without_compositor` on and stretches `anyway_every` to 30 s. A new check
  of Studio or the race must not rely on the twice-a-second redraw.
- **The windows check needs a real window manager.** It needs openbox under Xvfb with `-noreset`;
  without one it quits with 1.

### 7.3 Writing code safely

- **A bound Callable argument is a strong reference.** `signal.connect(f.bind(obj))` keeps `obj`
  alive for as long as the connection exists. If the connection belongs to `obj` (its own
  signal), that is a cycle, and Godot frees it only at exit, so it is **not** reported as a leak.
  - Bind `weakref(obj)` and call `get_ref()` in the handler. See `MateStage.setup`
    (`app.on_brain_event.bind(weakref(brain))`) and `BuddyDesktopApp.on_brain_event`.
  - The same applies to fields that remember "the last mate" (`_last_active` is a `WeakRef`) and
    to lambdas that capture a stage (`_spawn` captures `weakref(stage)`).
  - RefCounted objects (`MateBrain`, `Fishing`) in such cycles are never freed.
- **Background work.** Post through `BackgroundWork.post` (or `BackgroundJobs`), as a static
  function given plain data, never a method of a clip or character. Make sure every exit path
  still reaches `_finish_background_work()`. Re-run `quit_check.sh` after touching loading or
  quitting.
- **Translations must cover every label.** When you add or rename a key in `Labels.DEFAULTS`,
  add it to **all seven** files in `config/translations/`. Keep the same `{placeholders}`, line
  breaks and "...". The suite fails otherwise.
  - Every key used in a script must exist in `DEFAULTS`.
  - `config/labels.json` may only contain known keys, and its values must equal the English
    defaults. So when you change an English default that is also in `config/labels.json`, change
    it there too.
  - A new shipped buddy needs `break.message_<id>` in every language.
  - Translations are AI work. Say so in the changelog, and keep the "not checked by a native
    speaker" headers.
- **Features.** A new switchable part goes through `Features` (section 2.8). Check that the build
  without it leaves no trace; the tests cover menus, help and achievements.
- **Platform questions** go through `Platform` and `DesktopInfo`. Do not branch on
  `OS.get_name()` elsewhere.
- **Audio.** The audio driver is deliberately `Dummy` on desktop, and a test enforces it. Play a
  sound through `Sounds` (section 2.14), never with an `AudioStreamPlayer` in the app itself.
- **User content is data only.** Never load scripts, scenes or resources from user or Workshop
  folders.
- **DesktopWatch.**
  - If you change `native/desktop_watch/src`, bump `DESKTOP_WATCH_VERSION`.
  - Rebuild both binaries: Linux with `zig=yes` for glibc 2.28; Windows with mingw. See
    `native/desktop_watch/README.md`.
  - Commit them in `addons/desktop_watch/bin/`. CI fails if the committed binary's version string
    does not match.
  - It must stay read-only towards other programs: no hooks, no injection.
- **Performance claims** need numbers. Use `tools/benchmark.gd` or `tools/perf/measure_cpu.py`,
  and say they were measured in software rendering (llvmpipe) where they were.

### 7.4 What Linux CI cannot check

- Windows and macOS behaviour cannot be run on Linux CI.
- Windows CI coverage is limited to:
  - `windows-check` (the native libraries load);
  - `cpu` (the exported build runs and its mates are visible in screenshots, under WARP).
- macOS is only exported, never run.
- Whether a sound is heard. CI has no sound output: the copy that plays a sound is run there
  and must end well, but the WASAPI and CoreAudio paths have not been run at all, and nobody
  has listened to the result on any system.
- iOS is built by Xcode and started on a simulated iPhone (by hand, `mobile.yml`): it has to stay
  running and draw the room. No taps, no real device, and the signing steps have never run.
- For logic that differs by OS, add a **test seam** and test both paths headless:
  - `Platform.clips_drawing_for_tests` forces Windows-style click-through clipping
    (`tests/run_tests.gd` sets it and puts it back);
  - `DesktopInfo.fake` replaces foreground window, power, scale, idle time, taskbar and window
    list answers.

  Restore seams after use; a test that leaves one set changes later tests.
- State plainly in commits and changelog what was not tried ("Windows and macOS not tried here").

### 7.5 Things to leave alone unless asked

- `canvas/`, `.ohmygame/`, `ohmygame.json` (external tool files).
- `steam/achievement_icons/`, the committed `addons/` binaries, and characters' `_source/`
  reference pictures.
- `config/buddy_config.json`'s `steam_app_id` (must stay `0` in the repo; CI fills it for Steam
  builds).
- Release tags, Steam uploads and GitHub Pages: only the owner starts those.

### 7.6 Definition of done for a change set

1. Code with `##` comments, labels in `DEFAULTS` and all seven translations, and a feature switch
   if it is a new feature.
2. New checks, each shown to fail without its change.
3. Headless suite, desktop tour (`--fresh`, alone), and the quit and command-line checks where
   relevant. All pass with no leak or script-error lines.
4. Commits in the house style, with numbers.
5. A changelog entry at the top with a `### Checked` section giving the counts.
6. README and docs updated where behaviour or commands changed. AI disclosure updated if AI art
   or translations were added.
7. A PR with a plain-English body, merged with a merge commit by the owner.

---

## 8. Quick reference

```bash
godot --headless --import
godot --headless -s tests/run_tests.gd 2>&1 | tee tests.log; grep -E "leaked at exit|still in use at exit" tests.log
xvfb-run -a -s "-screen 0 1920x1080x24" godot --rendering-driver opengl3 --path . \
  -s tests/desktop/desktop_tour.gd -- --fresh 2>&1 | tee tour.log
grep -E "FAIL|leaked at exit|still in use at exit|SCRIPT ERROR|SHADER ERROR" tour.log
ROUNDS=3 tests/desktop/quit_check.sh
tests/desktop/command_line_check.sh
godot --headless --path . -- --check-character characters/kori
python3 tools/perf/measure_cpu.py --list
```

## 9. Where the other docs are

| Doc | Read it for |
| --- | --- |
| `README.md` | Features, running, settings, command line, layout, checks, exports, Android, known limits, AI note |
| `CHANGELOG.md` | What changed and why, with numbers; newest first |
| `docs/EXTENDING.md` | Architecture, house rules, where to change things, six tutorials |
| `docs/MAKING_CHARACTERS.md` | Picture and drawn characters, every file name and `character.json` field, scripts that draw buddies |
| `docs/CUSTOMIZING.md` | `buddy_config.json`, features, renaming and languages, branding, builds, which buddies ship |
| `docs/AUTOMATION.md` | Inbox, drag and drop, command-line jobs |
| `docs/STEAM.md`, `steam/README.md` | Steamworks setup, achievements, Workshop, Cloud, store page, uploads |
| `docs/AI_DISCLOSURE.md` | How AI was used; Steam content-survey answers |
| `docs/AI_PROMPTS.md` | Making buddy art with AI; the optional user-key feature |
| `docs/TUTORIALS.md` | User-level step-by-step tutorials |
| `native/desktop_watch/README.md` | What the native library asks the OS, and how to build it |
