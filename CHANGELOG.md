# Changelog

## Unreleased: Godot 4.9 dev 1

### Changed
- **Godot 4.9 dev 1** (`4.9.dev1.official.1d0a6fe97`), on the `godot-4.9-dev` branch ahead of
  4.9 while `main` stays on 4.8 stable: `project.godot` (`config/features`), both GitHub
  workflows (`GODOT_VERSION: "4.9"`, `GODOT_STATUS: "dev1"`), and the README and handoff notes.
  Godot 4.9's separate drawing thread is written into new projects only; the engine's default
  remains `Safe` (main-thread drawing), and a new check in `_test_godot_49` fails if a later
  snapshot ever changes that.

### Fixed
- **No GDScript compiler error on Godot 4.9 dev 1** (`character_system/hat_spots.gd`). Godot 4.9
  dev 1 passes a `for` loop variable's type into `update_array_literal_element_type` when the
  loop walks an array literal; `for ranges: Array[Vector2i] in [hide, hold, turn]:` hit the
  compiler's nested-Array guard (`ERROR: GDScript bug (please report): Encountered nested Array
  type.`) on every import and start. Typing the outer loop as `Array` and the inner element as
  `Vector2i` keeps the element type checked without triggering the compiler bug, and
  `_test_godot_49` now compiles every script in the project with a logger attached so any future
  compiler error fails the suite.

### Checked
- On Windows with Godot 4.9 dev 1 (`4.9.dev1.official.1d0a6fe97`):
  - `godot --headless --import` and `godot --headless -s tests/run_tests.gd`: **2270 checks,
    0 failed**, no script or GDScript compiler errors, and nothing left at exit.
  - `godot --headless -s tests/check_native.gd`: `DesktopWatch` 1.2.0 (`win32`, per-monitor DPI)
    and `GodotSteam` both load and answer (`OK`).
  - Three rounds of `tests/desktop/quit_check.gd` (five mates switching across 18 buddies with
    the dance party toggling, quitting mid-decode): every round closed cleanly with
    `BACKGROUND WORK LEFT AT EXIT: 0` and nothing left behind.
  - Eleven windowed OpenGL 3.3 Compatibility runs (`--fresh`, `--inside`, `--studio`,
    `--hide-and-seek`, `--timer 25`, `--hat crown --colour mint`, `buddy_studio.tscn`,
    `character_preview.tscn`, `animation_editor.tscn`, and early `--quit-after` 10 and 20 frames
    mid-decode): all exited 0 with no script or shader errors and nothing leaked.
- Checked against `4.9-dev1` upstream: `godotengine/godot-builds` ships the Linux, Windows and
  export-template archives the workflows fetch, and Godot's Android template still targets Java
  17, AGP 8.13.2 and SDK 36 (the same as 4.8 stable).
- Not run here: the Linux X11 desktop tour and window check, and the Android/iOS/Web exports
  (run in CI when pushed).

## Unreleased: the Android mate's battery use, measured, and a bridge that really reaches it

### Fixed
- **The floating mate's Java methods reach GDScript again.** A Java singleton does not list its
  own Java methods in `Object.has_method` (it is always false for them), so every call from
  `app/android_background.gd` quietly did nothing: Float over apps, hiding and showing the
  overlay, Stop, and Quit. It now asks `has_java_method`, and takes Java's booleans as they come
  (a whole number, 0 or 1, rather than true or false). Verified on the emulator: the permission
  page opens, Back with it allowed starts the mate and leaves the app, and the mate hides and
  shows as the app comes and goes.
- **Android's UI is only touched on its own thread.** Showing or hiding the overlay,
  `moveTaskToBack`, `finishAndRemoveTask`, the permission requests and the toast are called from
  Godot's thread; they now run on the activity's or service's main thread. Without that the
  overlay window stayed INVISIBLE once it had been hidden.
- **The floating mate sleeps when it has nothing to do** (`MateOverlayService`): its step loop
  stops while the mate is hidden (the app in front) or the screen is off (an `ACTION_SCREEN_OFF`
  receiver, and `PowerManager` at the start), starts again cleanly, and slows from 30 steps a
  second to 10 while it only rests. `updateViewLayout` is only called when the window has moved
  a pixel, and the pictures are read with `inSampleSize` for the size drawn (`MateConfig.read`).
- **The app itself stops out of sight on a phone** (`app/main.gd`): when it is paused it pauses
  the scene tree and draws one frame a second, and it lets go when it is resumed. A foreground
  service keeps Android from freezing the app, so without this it kept ticking and drawing
  behind the overlay. The web is left to the browser's own throttling.
- **Coming back from Android's overlay permission with it allowed carries on**: the mate starts
  and the app leaves, as pressing Float over apps asked (`_asked_for_overlay`).
- **The Android jobs cannot hang.** A step of its own ran `godot --headless
  --install-android-build-template`, which opens the editor and never exits (the Android job on
  `main` was cancelled after 70 minutes). It is gone: the template is installed by the first
  export, which already passes the flag beside `--export-release`. The plugin is a Gradle
  project of its own, built before the export. The export and plugin steps have
  `timeout-minutes`, and a check in the suite fails if any workflow line runs the flag without
  an `--export-`.
- **The Android try-out taps where the buttons really are.** With `screen/immersive_mode`
  off, Android puts Godot's window below the status bar (136 pixels down on a 1080 x 2400
  phone), but the room and the Settings page logged button and scroll-bar places from the
  window's own top left, so `smoke.sh` tapped the status bar and every Settings step failed.
  They now add the window's place on the screen, asked of the Android view
  (`PocketBuddiesAndroid.content_origin`); it is (0, 0) on a computer or the web.
- **The web check finds Settings again.** The room places Settings first from the right edge,
  so it is back in the top right corner where `tests/web/browser_check.js` clicks it, and the
  other buttons go to its left. On the web the Close button is hidden (a browser tab cannot be
  closed by the app), and Float over apps is shown only where `AndroidBackground.available()`.
- **The plugin's `@UsedByGodot` annotations are kept through the app's shrinking**
  (`android_plugin/consumer-rules.pro`), as they are read by reflection at runtime.

### Checked
- The headless suite on Windows with Godot 4.8 RC 2: **2268 checks, 0 failed**, run twice, with
  nothing left at exit.
- `android_plugin\gradlew.bat assembleRelease`: BUILD SUCCESSFUL.
- The web check against a local Web export, in Chrome: **19 passed, 0 failed**.
- On the emulator (1080 x 2400, the status bar 136 px), the room now logs Settings at 940,214
  (it was 940,78) and the Settings page's Close at 971,218 (was 82), and a tap at 940,214 opens
  Settings: the coordinates are screen pixels, as adb taps them.
- The Android app on the `llo_test` emulator (Android 16, API 36, x86_64, 1080 x 2400 at
  420 dpi, 4 cores, 2 GB, software graphics, headless), with Kori's overlay pictures (32
  frames, 277 x 289 each) started through the app's own service, 60 s in each state (the mean of
  `adb shell top -b -n 10 -d 6 -p <pid>`, as a share of one core):

  | State | `main` | This branch |
  |---|---|---|
  | Walking, floating, app in the background | 25.8% | 21.2% |
  | The app in front | 116.1% (the mate could not be hidden) | 79.6% (the mate is hidden) |
  | The screen off | 6.5% | 0.0% |

- The drawings' memory, with pictures four times their natural size (the same buddy, so the
  sampling shows): `dumpsys meminfo` gave a native heap of **303,792 KB** and a total PSS of
  **405,356 KB** on `main`, and **197,288 KB** native and **304,061 KB** PSS on this branch:
  about 106 MB less, as the pictures are read at the size drawn. Kori's 32 pictures take about
  10 MiB as they are (277 x 289 x 4 bytes each; Lark's 32, 323 x 410, about 16 MiB), less than
  the size they are drawn at (394 and 425 pixels tall), so for them `inSampleSize` is 1 and
  nothing changes.
- `dumpsys gfxinfo` over the same 60 s: 1210 frames, 44.38% janky, 90th percentile 19 ms, 99th
  36 ms on this branch (on `main`: 1549 frames, 45.51%, 19 ms and 38 ms). An emulator without a
  graphics card draws in software, so these are not what a phone shows.
- A reminder that came due while the mate floated: the phone put up **exactly one**
  notification (channel `reminders`, "Smoke tea"), from `native/phone_notify`; the app was paused
  out of sight, so its own alarm did not ring again. (The mate's bubble shows for 8 s, and was
  not caught in a picture.)
- `dumpsys batterystats` could not be used here: after a reset it showed no per-UID CPU time
  (`CPU : -1 (unsupported)`, and the emulator reports itself on AC power), so the power table
  above is `top` only.
- The desktop CPU check (`python tools/perf/measure_cpu.py kori-still remix-still`) in the
  Godot editor program on Windows: Kori 4.1% of one core and Remix 8.0% on this branch (`main`:
  4.4% and 8.0%), so the desktop app has not got slower.
- Not run here: the iOS workflow (it needs a Mac).

## Unreleased: a mate floating over other apps on Android, and an easy way out

### New
- **A mate that walks over the user's other apps on Android**, as DeskDancer does on a computer.
  It is a foreground service with a small floating window (`android_plugin/`, Kotlin, taken in
  through `addons/pocket_buddies_android/`): the window is only as big as the mate and not
  focusable, so every touch elsewhere goes to the app under it. The mate walks along the bottom,
  rests, hops when tapped, dances on a double tap (which also opens the app), can be dragged, and
  dropped on a red X at the bottom to close both it and the app. Its notification has a **Stop**
  button. `app/android_background.gd` is the bridge GDScript uses; on a computer, the web or an
  iPhone it does nothing, and the app runs as before.
- **The floating mate holds up a reminder.** When one rings while the mate floats over other
  apps, it hops and shows the same words above its head. It rings no alarm of its own: the
  phone's notification is the one the app already puts up while it is out of sight
  ([PhoneNotifications](app/phone_notifications.gd)), so nothing is said twice.
- **An easy way out of the Android app.** The room's top bar has **Close**, **Float over apps**,
  **Reminders** and **Settings** buttons, on as many rows as a narrow screen needs, clear of the
  system's bars and camera cut-out; the Settings page on a phone has a **Quit** button and the
  floating mate's switch. Android's Back button closes menus, the race, the reminders and the
  Settings page first, then leaves the app (or the floating mate, when it is on).
- The Android app's notification and overlay permissions are asked for where they are needed,
  with Android's own settings for them.
- 16 new labels (`app.close`, `app.background`, ..., `settings.quit_note`), translated into all
  seven languages: the translations are AI-written like the rest, and not yet checked by a
  native speaker.
- Checks: `_test_android_background` (the bridge's state changes, the mate's picture export,
  with a stand-in for the Android code), `_test_mate_room` (the room's buttons, their signals
  and their wrapping on a narrow screen), the phone page in `_test_settings_page_fixes`, and the
  Android preset, plugin and workflows in `_test_mobile_builds`.

### Changed
- **The Android app is no longer immersive**: `screen/immersive_mode` is false, so Android's
  navigation bars (Back, Home, Recents) stay on screen and the app is easy to leave.
- **The Android preset builds with Gradle**, the only build that takes an Android plugin in. The
  everyday APK and the Google Play bundle are both made from it; `mobile.yml` now only switches
  the bundle format. Both Android workflows install Godot's Android build template and build the
  plugin (`tools/android/build_plugin.sh`) before exporting.
- **The Android app asks for new permissions**, for the floating mate: drawing over other apps,
  a foreground service and notifications. None of them sends anything off the phone by itself.

### Checked
- Merged with `origin/main` and run again on Godot 4.8 RC 2 (Windows): the headless suite,
  **2250 checks, 0 failed**, with nothing left at exit (main alone has 2219; the new checks are
  the floating mate's bridge, the room's top bar, the phone's Settings page and the Android
  preset and workflows).
- The hat-and-colour redraw check now reads every clip of a picture buddy before it counts, so
  how much a background thread has loaded no longer decides the count; it was failing on main
  alone (Kori 95 and 86 redraws) and passes now.
- The Android plugin (Kotlin, `android_plugin/`) was compiled with `gradlew.bat assembleRelease`
  (Gradle 8.9, JDK 21) against this machine's Android SDK: `BUILD SUCCESSFUL`.
- `addons/phone_notify.aar` was built again from `native/phone_notify` and checked against it:
  the committed library is what the source gives.
- Not run here: the Android export and the emulated phone (Godot 4.8 RC 2's export templates were
  not installed), the desktop tour (it drives a real mouse through X11, so it needs Linux under
  Xvfb), the quit check and the command-line check. Run them, and the Android job, before
  merging. macOS was not tried.

## Unreleased: the film kit is free software

### Changed
- **The film kit and *PAO*'s scripts, in `film/`, are under the GNU GPL, version 3 or any later
  version** (GPL-3.0-or-later), as they are in
  [FriendlyUser/panda_movie](https://github.com/FriendlyUser/panda_movie). `film/LICENSE` holds
  the licence's text, and the manual (`film/README.md`) has a new "Licence" that says what it
  covers: the kit, `make.py`, the checks, the manual and the films' scripts. Not under it, and
  all rights reserved: the films as they are rendered, *PAO*'s story and cut
  (`film/pao/STORY.md`) and its text for YouTube (`film/pao/upload.md`), Panda, and the
  characters the film draws, their names and their designs.
- **The licence stops at `film/`.** The app and everything else in this repository are not under
  it, and stay as they were. The README's "Open-source licenses" says so.

### Checked
- **`film/` is the same here and in panda_movie**, file for file.
- **No shot's stamp changed**, so the frames that panda_movie's "Make the movie" keeps are still
  good: nothing is rendered again for this.
- **The kit's own checks** (`film/test_kit.py`): all 37 pass. **The film's own check**
  (`make.py pao check`): nothing wrong.

## Unreleased: the Android test really adds a character from a file again

### Fixed
- **The emulated-phone test reaches "Add a character from a file..." again.** The Settings page
  has grown to about seven screens, with the button near its end (at y = 12354 on a
  2400-pixel screen in build number 5's run). The test "scrolled" by swiping three
  times, but only the first swipe moved the page, and only because it started on the page's
  scroll bar, which jumps one screen when touched below its handle. The other two started on
  cards, which keep a touch to themselves, so the page did not move. The test then pressed at
  y = 10270, far below the screen, the picker never opened, and the step printed `SKIP` while
  the job passed. No run since the end of November has tried adding a character on Android.
- **The page is now moved by dragging its scroll bar's handle, as far as the button needs**, and
  the app says again where everything is once the page comes to rest. This repeats, up to
  eight drags, until the button is well inside the part of the page in sight; it is never
  pressed off the screen. With `--verbose` the app now also says which part of the Settings page
  is in sight, how long the page is, and where its scroll bar's handle is
  (`Settings page shows ... of ...; the handle of its scroll bar at x,y`).
- **That step now fails instead of skipping**: when the button cannot be brought into sight,
  when the phone's file picker does not open, or when the GIF is not found in it. The test
  prints an `ok` line for each part: the button in sight and pressed, the picker open (and which
  app it is), the file chosen, the character added and the mate turned into it.

## Unreleased: a short film, PAO, and the kit that makes films from Panda

### Added
- **PAO: 5,000 Years Above Earth**, a 50-second animated short with no words, for YouTube
  (`film/pao`). A giant panda wakes on the Moon after 5,000 years asleep, starving in a dome
  that is losing its air; he finds one living bamboo seed, does not eat it, and carries it out
  into the vacuum towards a ship home. Pao is the app's Panda: the same model in three
  dimensions, posed by the same code. Thirteen shots on four sets (the cryo vault, the dome and
  its grove, the treehouse loft under the crown, the Moon outside), sound made by code with no
  recording in it, and the titles. `film/pao/STORY.md` is the story, the cut shot by shot, and
  why it is told this way; `film/pao/upload.md` is the title, description, tags and settings
  for YouTube.
- **The film kit** (`film/kit`, `film/make.py`): the tools that make a film from Panda.
  `make.py <film> <step>` lists the cut, checks it before anything is rendered, builds the sets
  with Forma, renders tours of the sets, stills, rough cuts, drafts and the final frames with
  Blender's Cycles on the processor, lays the sound, and joins it all into an MP4 that YouTube
  takes as it is (H.264, yuv420p, AAC at 48 kHz, -14 LUFS, the index at the front), with its
  thumbnail. Frames are kept, and rendered again only when something they are made from
  changes, so any step can be stopped and started again. `film/hello` is the smallest film
  there can be, to copy. `film/README.md` is the manual, and `film/requirements.txt` pins the
  versions the film was made with.
- **The film in the app's documents.** `docs/AI_DISCLOSURE.md` has a section on the film, and
  the README's **Made with AI** says how it was made.
- **The film's own repository.** The kit, the film and Panda's folder are also in
  [FriendlyUser/panda_movie](https://github.com/FriendlyUser/panda_movie), where the film is
  worked on from now on. Its `HANDOFF.md` says where the work stands and how to carry it on,
  and its workflows check the kit and make the film on GitHub's runners: a test cut, or the
  real film.

### Changed
- Nothing in the app. `film/` has its own `.gdignore`, so Godot imports nothing from it and the
  builds leave it out. Everything the kit makes goes into `film/.build/`, which git does not
  keep and whose name starts with a dot, so the app's checks, which look for sound files, never
  find the film's.

### Checked
- **The app's own tests**, run as CI runs them (Godot 4.8 rc2, headless, after an import):
  2,198 pass, 0 fail. Nothing in the app changed; this shows that `film/` does not get in its
  way. CI's builds and tests pass too.
- **The kit's own checks** (`film/test_kit.py`): all 37 pass, none skipped, here and on GitHub's
  runners. The checks were put to the test by breaking, in a copy of the kit, the part each one
  guards: each failed, and passed again once the copy was restored. For example, the check of
  the title's fade fails when a title that should hold to the last frame is faded out, and the
  check of the render sizes fails when a look the kit does not know is given the film's own
  size (a real bug, found that way and fixed).
- **The film's own check** (`make.py pao check`): nothing wrong. It checks that the cut adds up
  to 1,200 frames, that every camera is a camera, that Pao never jumps further than he can in a
  frame, that no arm is bent past what the model can draw, that he is in the picture in every
  shot he acts in, that every Forma script builds, that the titles fit, and that the sound is
  as long as the film and not silent.
- **Every shot**, in rounds of review on its stills, contact sheets and rough cut, until what
  was wrong was small. The faults let stand are listed in panda_movie's `HANDOFF.md`.
- **The rough cut, as GitHub's runners made it**: 640 x 360, H.264 High, yuv420p, 24 frames a
  second, 1,200 frames, 50.0 s, AAC at 48 kHz, -14.0 LUFS integrated, true peak -1.2 dBTP, the
  index at the front. The sound is silent where it should be, after the airlock opens: from
  35.88 s to 36.35 s, under -120 dBFS.

### Not checked
- **The finished film.** When this was written, GitHub was still rendering its final frames
  (panda_movie, "Make the movie", real); the file it makes has not been looked at here.
- **Nobody has listened to the film's sound**, nor watched the film on a phone.
- **The upload itself**: the film has not been put on YouTube.

## Unreleased: two fingers zoom the phone's Reminders window

### Fixed
- **On a phone, a pinch zooms the Reminders window.** Godot for Android reports a pinch as a
  zoom gesture only when the project setting
  `input_devices/pointing/android/enable_pan_and_scale_gestures` is on, and this project leaves
  it off. So the pinch the window has listened for since it learnt to zoom never came in the
  app: a pinch reached it only as two fingers' touches and moves, and since the change below it
  scrolled the window by the two moves added together. Now the window follows two fingers
  itself. Moved apart, they zoom it in; moved together, out; by as much as the distance between
  them changes, from 50% to 200% as with − and +. What was between the fingers when the second
  one landed stays there on the screen. After a pinch the zoom stays as the fingers left it, as
  after − or +, until Fit.
- **While two fingers are down, nothing else happens.** The window does not scroll with them,
  and nothing under either finger is pressed, flipped, opened or picked. The button, switch,
  day of the calendar, drop-down or list under the first finger lets go of it as when the window
  scrolls (a list gets back the line it had), and the second finger's touch reaches nothing at
  all. Two fingers moved side by side, or put down and lifted, do nothing: the zoom follows them
  only once they have moved more than 8 apart or together on the screen, as far as a tap may
  wander.

### Not changed
- **One finger** scrolls the window from wherever it lands, up, down and sideways, and a tap
  does what it did.
- **The project setting stays off.** Turned on, it would have changed the whole app, not just
  this window: Godot would make every two-finger drag a pan gesture instead of two fingers' moves
  (in the room, one over a mate could pet it, as a Mac's touchpad does), would not start a pinch
  once one finger had begun to drag, and would still hand the second finger's touch to whatever
  is under it.
- **On a computer**, where the Reminders window is a window of its own, it does not follow
  fingers. −, +, Fit, Ctrl with the mouse wheel, and a pinch on a trackpad zoom it as before.

### Checked
- Godot 4.8 RC 2. Seven new checks in the headless suite. Six are on the phone's window (412 by
  892, fitted to 80%), with two fingers sent the way Android sends them with the setting off:
  touches and moves for each finger, the first finger's copied as the mouse first. Two fingers
  moved apart by 24 on the screen, from the + button and a day of the calendar, zoom the window
  in from 80% to 88% about the point between them, and press neither. Moved together by 14,
  from a line of the list of reminders and a drop-down, they zoom it out by as much; the
  drop-down stays shut and the list keeps the line it had. Moved up the screen side by side,
  from the switch and the + button, they neither scroll nor zoom it, and it stays fitted.
  Afterwards one finger scrolls it as before and a tap flips the switch. The seventh checks that
  on a computer the window does not zoom with two fingers. Without the fix five of the six phone
  checks fail: neither pinch zooms, the + button is pressed (one step of zoom) and the day
  picked, the drop-down opens, and the swipe side by side scrolls the window 377 of its units,
  both fingers' 150 on the screen added together.

### Not checked
- **On a real phone, or the emulated one.** Android passes on the moves of two fingers each time
  the point between them moves by a pixel or more (its `GestureDetector`), which a pinch does
  nearly all the time, so the zoom should follow it smoothly; a perfectly even pinch would be
  followed in steps. The emulated phone's test does not open the Reminders window.

## Unreleased: a finger scrolls the phone's Reminders window from anywhere on it

### Fixed
- **On a phone, a finger scrolls the Reminders window wherever it lands.** It had the Settings
  page's problem (below): the window is mostly cards, and its cards, the Reminders switch, its
  buttons (the zoom's − and +, Fit, Close, each day of the calendar), drop-downs and lists all
  kept a touch to themselves. So a swipe moved the window only from the gaps between the cards,
  or from its scroll bar: in a phone-sized test (412 by 892, the window fitted to 80%), a touch
  reached the window at 7% of it. Now those controls pass a touch on, as on the Settings page
  (`StudioUI.let_fingers_scroll`), and it reaches the window at 96.5% of it. Only the form's two
  text boxes and three number boxes still keep it.
- **A swipe changes nothing.** It flips no switch, presses no button, picks no day in the
  calendar and opens no drop-down. A list (Coming up, Your reminders, Calendars) keeps the line
  it had picked, and the colour and sound shown under it stay those of that line, not of the
  line the finger landed on.
- **A tap may wander as far at any zoom.** Godot counts how far a finger has moved in the
  window's own units, and the window is zoomed out to fit a phone (and can be zoomed from 50%
  to 200%). The 8 units a finger may move before a tap becomes a swipe are now 8 on the screen
  whatever the zoom (10 of the window's units at 80%, 4 at 200%), so a tap that wobbles a
  little is still a tap when zoomed out.

### Not changed
- **On a computer**, where the Reminders window is a window of its own, it is built as before:
  clicks, the mouse wheel, and Ctrl with the wheel do what they did.
- **Zooming and scrolling sideways.** −, + and Fit zoom as before, and so does a pinch wherever
  Godot reports one (see "Not fixed"). Zoomed in, the window still scrolls left and right, now
  from wherever a finger lands.
- **Text and number boxes.** Godot gives one the keyboard as soon as a finger lands on it (and
  a number box's arrows count up or down then too), so a swipe that starts on one still does
  not scroll the window.

### Checked
- Godot 4.8 RC 2. Ten new checks in the headless suite. Nine are on the phone's window, laid out
  at 412 by 892 and touched the way Android touches it: a swipe of 150 on the screen that starts
  on the switch, the + button, a day of the calendar, the blank part of a card, a drop-down or
  the list of reminders scrolls the window as far each time, and flips, presses, picks and
  opens nothing; a tap (and one that wanders 7 on the screen) still flips the switch, and a tap
  picks a day and opens a drop-down; zoomed in to 130%, a swipe to the left from a card scrolls
  the window sideways; a pinch on a card zooms it; the mouse wheel still scrolls it. The tenth
  checks that on a computer the window's cards, buttons and lists still keep a click. Without
  the fix six of the nine fail.

### Not fixed
- **A pinch does not zoom in the Android app, before or after this change.** Godot for Android
  reports a pinch as one only when the project setting
  `input_devices/pointing/android/enable_pan_and_scale_gestures` is on, and this project leaves
  it off. So on a phone a pinch is just two fingers moving. Since this change both reach the
  window, which scrolls by their two moves added together: not at all for an even pinch, and
  following the moving finger when the other is still. −, + and Fit zoom on a phone.

### Not checked
- **On a real phone, or the emulated one.** The emulated phone's test does not open the
  Reminders window.

## Unreleased: a finger scrolls the phone's Settings page from anywhere on it

### Fixed
- **On a phone, a finger scrolls the Settings page wherever it lands.** The page is about seven
  screens long and nearly all cards. Godot hands a touch to the control under the finger and
  then on up to the page, but stops at the first control set to keep it, and cards, switches,
  buttons, drop-downs and lists all start that way. So a swipe moved the page only from the
  thin gaps between cards, or from the scroll bar: in a phone-sized test, a touch reached the
  page at 2% of it. The automatic test on the emulated phone showed the same: its swipes on
  cards did nothing, and it had been skipping the step that adds a character since late
  November. Now those controls pass a touch on to the page (`StudioUI.let_fingers_scroll`), and
  it reaches the page at 99% of it. The one thing left that keeps it is the text box of the
  break reminder's message.
- **A swipe changes nothing.** Once the finger has moved 8 units (about 8 dp, how far Android
  itself lets a tap wander), the page scrolls, and Godot tells a switch or button under the
  finger that it is no longer being pressed: lifting the finger flips no switch and presses no
  button. A drop-down now opens when the finger is lifted, not when it lands, so a swipe that
  starts on one scrolls the page instead of opening its list. The list of your own sounds picks
  the line under a finger as soon as it lands, so it is given back the line it had once the
  page starts to scroll (otherwise **Remove**, which does not ask, would delete another sound).
- **A tap does what it did**, even one that wanders a few units: it flips the switch, presses
  the button, or opens the drop-down.

### Not changed
- **On a computer.** The Studio's Settings tab, and the small Settings window, are built as
  before: the mouse clicks and the wheel do what they did. Only a page made for fingers (a
  phone, the web build, a Steam Deck in gaming mode, or `--inside`) gets the change. There, a
  drop-down clicked with a mouse opens as the button comes up.
- **The text box of a break reminder's message.** Godot gives it the keyboard as soon as a
  finger lands on it, whatever the finger does next, so a swipe that starts there still does
  not scroll the page.

### Checked
- Godot 4.8 RC 2. Eight new checks in the headless suite. Seven are on the phone's page, laid
  out at 400 by 800 and touched the way Android touches it (a copy of the touch as the mouse
  button first, then the touch and the drags): a swipe of 150 that starts on a switch, on the
  blank part of a card, on a drop-down and on the list of sounds scrolls the page by 150 each
  time, and flips, opens and picks nothing; a tap (and one that wanders 6 units) still flips a
  switch; a tap opens a drop-down; the mouse wheel still scrolls the page. The eighth checks
  that on a computer the page's cards, buttons and lists still keep a click, and its drop-downs
  open as the button goes down. Without the fix, four of the seven fail: the page's controls
  keep the touch, all four swipes scroll the page by 0, and the one on the drop-down opens it.
- The automatic test on the emulated phone swipes up from **Wander around**, and fails unless
  the page moves by more than 400 pixels and the switch stays as it was.

### Not checked
- **On a real phone.** This is known from Godot's source, the headless suite and the emulated
  phone's swipe, not yet from a real finger.

## Unreleased: the Reminders window fits a phone's screen

### Fixed
- **On a phone the calendar was cut off**: its Sunday column and the **Today** button were past
  the right-hand edge of the screen, and so was the right side of every card. The widest card
  needs about 520 points across, and a phone has 360 to 412; the window could only scroll up
  and down, so the rest was lost.

### New
- **The Reminders window fits the screen.** It opens zoomed out just enough for every card to fit
  across (80% on a 412-point phone; never zoomed out on a computer's window, where it fits as it
  is), and stays fitted when the phone is turned.
- **Zoom and scroll.** **−** and **+** at the top of the window zoom out and in (from 50% to 200%),
  with the zoom shown between them; a pinch does the same on a touch screen, and so do Ctrl and
  the mouse wheel. **Fit** fits it to the screen again. A zoom chosen by hand stays when the
  screen turns. What is still wider than the screen now scrolls left and right as well as up
  and down. The new labels are in all eight languages (the translations written with an AI
  model, like the rest of them).

### Checked
- On Godot 4.8 RC 1: the headless checks (8 new: the window on a 412 by 892 screen wants 518 points across and fits at 80%,
  fills the screen, scrolls sideways, zooms in by hand, keeps that zoom when turned, needs no
  zooming out when it is wide enough, and zooms by a pinch within 50% to 200%), with every label
  listed and translated.
- The app inside a phone-sized room (`--inside`), with screenshots: the calendar cut off before,
  whole after at 80%, and at 130% scrolled to the right.
## Unreleased: the automatic builds use the current versions of GitHub's actions

### Changed
- **The workflows' actions are on their current major versions** (`build.yml`, `mobile.yml`
  and `.github/actions/setup-godot`). The old ones were written for Node.js 20, which GitHub is
  taking off its runners: every run warned that they were being made to run on Node.js 24, and
  that `setup-java` v4 gets no more updates. Nothing about the app changes.

  | Action | Was | Now |
  | --- | --- | --- |
  | `actions/checkout` | v4 | v7 |
  | `actions/cache` | v4 | v6 |
  | `actions/setup-java` | v4 | v6 |
  | `actions/setup-python` | v5 | v7 |
  | `actions/upload-artifact` | v4 | v7 |
  | `actions/download-artifact` | v4 | v8 |
  | `actions/upload-pages-artifact` | v3 | v5 |
  | `actions/deploy-pages` | v4 | v5 |
  | `softprops/action-gh-release` | v2 | v3 |

  `reactivecircus/android-emulator-runner` v2 and `game-ci/steam-deploy` v3 were current already.
- **No step had to change.** What the new versions do differently, and why it does not touch
  these workflows:
  - `checkout` keeps its login in a file of its own rather than in `.git/config` (v6), and
    refuses a fork's pull request under `pull_request_target` or `workflow_run` (v7). No job
    pushes, `git checkout export_presets.cfg` needs no login, and neither trigger is used here.
  - `cache` keeps the same keys and paths, so Godot and its export templates come from the
    cache as before.
  - `download-artifact` puts a single artifact downloaded *by ID* straight into `path` (v5), and
    fails the job when a download's checksum is wrong, where it used to warn (v8). The workflows
    download by name, or by pattern with `merge-multiple`, which land where they did.
  - `upload-artifact` can upload a lone file unzipped (v7), only when asked to, so every artifact
    keeps its name and is still a zip. Files whose names start with a dot were already left out.
  - `upload-pages-artifact` leaves out files whose names start with a dot (v4); the page for
    GitHub Pages has none. It and `deploy-pages` go together and moved together.
  - `setup-java` no longer turns Java compiler messages into annotations unless asked to
    (v6.3), so the Android build's log stays the only place they appear.
  - `action-gh-release`, run again for a tag that already has a release, writes the release's
    notes afresh, over anything typed into them by hand. `build.yml` says so beside it.

### Checked
- The Build workflow on the pull request: the tests, the four desktop and web exports, the CPU
  use on Windows and Linux (which downloads the packages the exports uploaded), the character
  packs, and the Android build tried on an emulated phone. None of these actions warns any more.
- The Mobile apps workflow, run by hand for Android: the artifact still holds
  `BuddyStudioDesktop-android.apk` and `BuddyStudioDesktop-android.aab`.

### Not checked
- **The jobs a pull request skips**: the GitHub Release (only for a `v*` tag), the Steam upload
  (only for a `v*` tag, with `STEAM_APP_ID` set) and the GitHub Pages deploy (only on `main`,
  with `DEPLOY_WEB_TO_PAGES`). They use the new versions, but no run has tried them yet.
- **The iOS half of the Mobile apps workflow**, which was not run.

## Unreleased: the Android app's code is shrunk, and build number 5

### Changed
- **The Android app's Java code is shrunk by R8**, which Google Play recommends for every app:
  the Android preset now has `gradle_build/minification=true`. Godot's Gradle build then leaves
  out the classes the app never uses and shortens the names of the rest. The bundle's code goes
  from 5.15 MB (3905 classes) to 0.59 MB (647 classes). The engine itself, the pictures and the
  sounds are untouched, so the download is about a megabyte smaller and no more: nearly all of
  it is the buddies' sprite sheets, which are already packed as small as they go without
  looking worse.
- **What the app reaches by name is kept by name.** Godot's own rules keep the engine's
  classes, and the notification library's rules (`native/phone_notify/proguard.txt`, written
  for this day) keep `com.friendlyuser.buddynotify`, which the app finds through
  `JavaClassWrapper`. The library is not changed.
- **The bundle carries its own mapping file** (`proguard.map`), so Google Play can turn the
  shortened names in a crash report back into the real ones. Nothing has to be uploaded by hand.
- **Build number 5** for the phone apps (`version/code` of the Android preset, and
  `application/version` of the iOS one), still version 1.5.0. Build number 4 is the one Google
  Play published on 6 December 2026.

### Checked
- In a bundle built by the Mobile apps workflow: the three notification classes and Godot's are
  still in the code under their own names, the native libraries are the very files of build
  number 4, and the bundle is signed with the upload key.
- The automatic build tries the shrunk app on an emulated phone as before: the room, Settings,
  adding a character, and a reminder's notification, which is the part that goes through the
  kept classes.

### Not checked
- **On a real phone.** The emulated phone is an x86-64 one; nobody has run this build on an ARM
  phone.

## Unreleased: any colour for a reminder, and a folder of your own for your sounds

### Added
- **A colour of your own for a reminder or a calendar.** Wherever a colour is chosen (the form
  for a new reminder, **Its colour** for the reminder picked and for the calendar picked), the
  list now ends with **Custom colour...**, which opens Godot's colour picker. The colour picked
  is then listed as **Custom (#12abef)**, with a dot of it. It is kept in `reminders.json` as
  `"#rrggbb"`; the eight colours are kept by name as before, and a file from before reads the
  same. A colour of your own that happens to be one of the eight stays a colour of your own.
- **A folder of your own for your sounds.** The **Sounds** card of the Settings page shows the
  folder your own sounds are read from, and on a computer **Choose a folder...** reads them from
  any folder of yours instead: the WAV, OGG and MP3 files at its top, with the same limits as
  before (10 MB each, 50 listed). **Use the usual folder** goes back to the one beside the
  settings. Nothing is copied or moved when the folder changes. The choice is the new setting
  `sounds_folder` in `settings.json` (`""` is the usual folder).
- **Scan again**, on the same card, reads the folder again, so that a file put into it by hand
  (or taken out) shows on the card and in every list of sounds at once.

### Changed
- **A dark colour of your own stays readable on the note.** The note's border, and the dots in
  the lists, are in the colour as chosen. The words of its top line are in the colour mixed with
  white, just far enough that its luma (0.299 red + 0.587 green + 0.114 blue, each 0 to 255) is
  140. Each of the eight colours is lighter than that already, and looks as it did.
- **In a folder you chose, the files are yours.** There is no **Remove** on the card (the app
  never deletes a file from that folder), and **Add a sound...** copies the file in but never
  over a different file of the same name: it says "There is already a sound of that name in the
  folder: it was left as it is." In the usual folder both work as before.
- **A chosen folder that is not there** (a drive that is unplugged, a folder that was moved) is
  not used: the card says so, the usual folder is used meanwhile, and the choice is kept, so the
  folder is used again when it is back.
- **Open folder** on the Sounds card opens the folder in use.
- A reminder set to play a file that is not in the folder in use plays the usual sound, as for
  any file that has gone, and its list shows the name with "(file missing)".
- **Reset to defaults** also goes back to the usual folder. No file is touched.

### Not checked
- **The system's folder dialog and the colour picker's own controls were not driven by hand.**
  The checks call what the dialog's answer calls (`set_sounds_folder`) with a real folder, and
  the tour opens the colour picker in a real window under Xvfb and presses its **OK** by signal,
  not with a mouse click. Dragging in the picker was not tried.
- **Windows and macOS**: a folder on another drive, a network folder and a path with characters
  outside ASCII were tried on Linux only (a folder with a space in its name).
- **Android**: there is no **Choose a folder...** on a phone, by design; the card's new lines
  (the folder's path, **Scan again**) were not looked at on a real phone.
- **The colour picker's own words** (RGB, HSV, Linear, Hex) are Godot's, and are shown as Godot
  gives them: the app's translations cover the dialog's title and its two buttons only.

## Unreleased: the web build is a room in a browser page, and can go on GitHub Pages

### Changed
- **In a browser, the mates live in a room that fills the page**, as they do on a phone
  (`Platform.in_browser()`, which `Platform.inside_window()` now counts). Until now the web build
  behaved as on a computer's desktop, where it has no desktop: one mate stood in the corner of a
  black page, and Godot reported an error each time the app tried to let clicks through around
  it. (`docs/TECHNICAL_HANDOFF.md` already said the web build used the room.) The mouse does what
  it does on a computer, a right-click for the menu included; a finger does what it does on a
  phone.
- **Everything on the page is as big as the browser's screen wants it**: the page's canvas has as
  many pixels as the screen, so the room is drawn at the browser's own scale (2 on a Retina
  screen), and follows the page's zoom.
- **No Quit in a mate's menu on a web page.** It stopped the app and left its last picture on the
  page; a page is left by closing it.

### Added
- **The web build is tried in a real browser by the automatic build**
  (`tests/web/browser_check.js`, with Chrome on GitHub's Linux machine): served by a plain web
  server under a path of its own, as GitHub Pages serves a project. It has to start, show the
  room with a buddy in it, open the menu on a right-click, open and close the Settings page,
  follow the page to another size, and keep a switch that was turned off when the page is loaded
  again; anything the browser reports as an error fails it. Its pictures are the `web-check`
  artifact.
- **GitHub Pages gets `privacy.html` beside the web build**, at the address it had. The page is
  put together on every run (`build/pages`) and published when the repository has the variable
  `DEPLOY_WEB_TO_PAGES` and Pages is set to take its site from GitHub Actions, as before.
- **`PAGES_CHARACTERS`**, a repository variable: the buddies on the page, when they should be
  fewer than in the downloads. A visitor's browser fetches the whole build before the app
  starts, about 180 MB with every buddy.

### Not checked
- **The page on GitHub Pages itself.** Publishing needs two settings that only the repository's
  owner can make (the README's "In a browser" names them), so the `pages` job has never run.
- Firefox and Safari, and a real phone's browser. A phone-sized page with touch was tried by hand
  in Chromium on a computer.
- A page built with `PAGES_CHARACTERS` was made and tried on a developer's machine, not by the
  automatic build, which has no such variable.

## Unreleased: reminders, timers and breaks play a sound, and reminders have colours

### Added
- **A buddy plays a sound when it has something to tell you**: as a reminder's note opens, when
  a timer is up, when a focus session calls a break or calls you back, and with a break
  reminder. Four sounds come with the app:
  - **Chime**: three bell notes going up. What a reminder plays unless told otherwise;
  - **Alarm**: an alarm clock's beeps. What a timer plays;
  - **Eating**: four crunchy bites and a gulp, for a meal or a snack;
  - **Sleeping**: the first six notes of Brahms' lullaby on a music box, for bedtime.

  All four are worked out by a script from sine waves and noise
  (`sounds/_source/make_sounds.py`): nothing is recorded or sampled, and no AI sound generator
  was used. The lullaby (Wiegenlied, 1868) is long out of copyright.
- **Your own sounds.** Settings > **Sounds** > **Add a sound...** takes a WAV, OGG or MP3 file
  of up to 10 MB and copies it into the `sounds` folder beside the settings; a file put there by
  hand is found too (50 are listed). A file that is not a sound is refused. A long sound is cut
  off after 30 seconds.
- **Which sound, for what.** The new **Sounds** card of the Settings page has the usual sound
  for reminders, for timers and for breaks, each with **Play** to hear it. A reminder or a
  calendar can have a sound of its own, or **No sound**: chosen as it is made, and changed under
  **Its sound** in the Reminders window.
- **Sounds off, and how loud.** **Play sounds** on that card turns every sound off, and so does
  **Sounds** under Options in a buddy's menu. **Volume** goes from 10% to 100% (70% to begin
  with). Sounds are on to begin with.
- **A reminder left unanswered rings again** every three minutes while you are at the computer,
  and at once when you come back to it: five times in all. The sound stops when the note is
  answered, and a timer's alarm when the buddy is clicked.
- **Colours.** A reminder or a calendar has one of eight colours (gold to begin with, red,
  orange, green, teal, blue, purple, pink): the border and the top line of its note, and a dot
  beside it in the lists of the Reminders window. Chosen as it is made, and changed under **Its
  colour**.
- **`--play-sound <file>`**, with `--volume <0 to 1>`: plays a sound file and quits.
- **A feature switch, `sounds`**, for builds (`config/buddy_config.json`): without it there is
  no card, no menu item, no help about sounds and no `--play-sound`.

### Changed
- **The app still keeps no sound output open.** Its audio driver stays "Dummy" on computers
  (what that saves is in the entry for the Dummy driver, below). A sound is played by a second
  copy of the app, with no window and the system's own audio driver (WASAPI, CoreAudio or
  PulseAudio), which is there in about 0.3 seconds and quits when the sound has ended
  (`Sounds`, `app/sounds.gd`; `SoundHelper`, `app/sound_helper.gd`). On Android the app plays
  the sound itself.
- **`boot.tscn` is the scene Godot starts with**, not `main.tscn`: it starts the app, or, in a
  copy started with `--play-sound`, plays the sound and quits without loading the app's scripts.
- **The test about sound** used to fail as soon as anything played one. It now checks that the
  driver is still "Dummy" and that only that copy's two scripts use Godot's audio classes.
- The export presets leave `sounds/_source` out of every build.
- **Build number 4** for the phone apps (`version/code` of the Android preset, and
  `application/version` of the iOS one), still version 1.5.0. Google Play already has a bundle
  numbered 3, from before the privacy link, the notifications and the sounds, and takes each
  build number once.

### Not checked
- **Nobody has listened to the sounds, and nothing was played on Windows or a Mac.** On Linux
  the copy that plays a sound was run against a PulseAudio server with a silent output, and
  what arrived there was recorded and measured. The WASAPI (Windows) and CoreAudio (macOS)
  drivers are Godot's own and were not run. Android's own playing, and adding a sound with a
  phone's file picker, were not run on a phone either.
- The seven translations of the new texts were made with an AI model, like the rest, and have
  not been checked by a native speaker.

### Not done
- **No sounds in a browser or on iOS.**
- A timer or a break plays the usual sound for its kind: neither can be given one of its own.
- On Android, the notification for a reminder that comes due with the app out of sight plays
  the phone's own notification sound, not the reminder's.

## Unreleased: on Android, a reminder that comes due while the app is closed is a notification

### Added
- **Reminders reach you with the Android app out of sight.** A phone does not run an app that is
  not in front, so a reminder that came due then was only said when the app was next opened. Now,
  as the app goes out of sight, every reminder that comes due in the next 7 days (40 at most, the
  nearest) is left with Android, which puts up a notification at its time: the reminder's name,
  and "Tap, and a buddy tells you." A tap opens the app, the notification goes, and a mate holds
  up the reminder as ever (`PhoneNotifications`, `app/phone_notifications.gd`). As the app comes
  back, what was left with Android is taken back: the mates say reminders from there.
- **A tap never opens onto nothing.** A timer that repeats starts counting afresh when the app
  starts, and a date that repeats is dropped once it is an hour past: the book would not say
  either after a late tap. A mate says those in a plain note, "While you were away".
- **A small library of the app's own puts the notification up** (`native/phone_notify`, three
  Java classes, about 6 KB as `addons/phone_notify.aar`): Android starts it when a reminder's
  time comes, with the app not running.

### Changed
- **The Android app asks for one permission: to show notifications.** It asked for none. Android
  13 and later ask the user, and the app has Android ask the first time there is a reminder to
  notify of, not as it starts. Without it nothing is shown, and reminders are said when the app
  is next opened, as before. `privacy.html` and the notes in `app/credits.gd` say so. **The copy
  of the privacy policy that the app links to is hosted outside this repository and has to be
  updated by hand**, and so have the Google Play listing's answers about permissions.
- **The Android app is built with Godot's Gradle build** (`gradle_build/use_gradle_build=true`):
  that is what takes the library into the app. The everyday build takes a minute or two longer
  for it. The bundle for Google Play was built that way already.

### Not done
- **Notifications can be a few minutes late**, later on a phone that has lain idle: Android is
  asked in the ordinary way, which needs no further permission. On the minute would need the
  exact-alarm permission, which Google Play keeps for alarm clocks and calendars.
- **After the phone is restarted** nothing is shown until the app has been opened once.
- **iOS**: reminders are said when the app is next opened, as before. Notifications there are
  the next piece of work.
- Only reminders are notified of: not a mate's timers and focus sessions, nor the break
  reminders, which count time with the app in front.
- A calendar event more than an hour past is not said after a late tap.

### Checked
- On Godot 4.8 RC 2: the 2082 headless checks (19 new), none leaving anything behind at exit, and
  the desktop tour (219).
- New in the headless checks, with a pretend phone: what is handed over (what comes due in 7
  days, not what is due, off, answered or further off; what was put off at its new time; the
  nearest 40; the same number for the same reminder); going out of sight and coming back; with
  reminders off; what the phone refuses; the note for a repeating timer after a tap with the app
  closed meanwhile; asking for leave once, and only with a reminder to notify of; and that the
  preset, the library and its manifest are what the app expects.
- On an emulated phone (Android 14), in the everyday build (`.github/android/smoke.sh`): the
  app's manifest has the library's receiver and the permission; a timer is put in the app's
  reminders, the app is sent to the background and hands it to Android, Android has an alarm
  waiting, the notification comes with the app out of sight, and a tap on it brings the app to
  the front with a mate holding up the reminder and the notification gone. In the two runs so
  far the notification came 44 and 189 seconds after the timer's time.
- Not tried on a real phone.

## Unreleased: a reminder's dance goes on until you answer

### Changed
- **A dance or an action chosen for reminders is repeated until the note is answered.** The buddy
  that holds up a reminder's note did what was chosen under **Who tells you** once, as the note
  opened. A dance is over in a few seconds, so a note left for a minute had a buddy standing
  still beside it. Now it starts the dance or the action again each time it is through with it
  (`Reminders._repeat_move`, looked at once a second), until the note is answered. That goes for
  "a short dance", picked afresh each time, and for one of the buddy's own dances or actions.
- **A hop is as it was**: once as the note opens, and again when you are back from being away.
  So is a buddy that does not have the move that was chosen, which hops instead: over and over
  it would be a hop a second.
- **Not to an empty room.** With no key or mouse for five minutes the buddy stops after the
  dance it is on, and starts again when you are back: it would otherwise dance all night with
  the app at its full frame rate. Where the system cannot say whether you are there (a Mac,
  Wayland), it dances on.
- **A buddy that is busy is left to it**: one that is carried or falling, napping, in bed, on
  the trampoline, fishing, climbing, hiding, being petted or eating, or at a dance party. It
  dances again once it is standing.
- The note under **Who tells you** says so, in English and the seven translations (AI-written
  like the rest, and not yet checked by a native speaker).

### Checked
- On Godot 4.8 RC 2: the 2069 headless checks (6 new), none leaving anything behind at exit, and
  the desktop tour (219).
- New: a hop is not repeated; a dance is not repeated while the user is away, is when they are
  back, again each time it is over (and not while it is still going), and where nothing says
  whether the user is away; a mate sent to nap or picked up is left alone and dances once it
  stands; nothing more once the note is answered; a move the buddy does not have is one hop.
- Each fails with its part of the change undone (6 ways tried).
- Not seen on a real screen.

## Unreleased: a shorter right-click menu, with reminders first

### Changed
- **The right-click menu is a third of the height it was.** It had over 40 items, every switch
  among them. Now it has 14, in four groups with a line between them, and everything else is in
  submenus, never more than two deep:
  - **Reminders first**, as what a buddy does for you: what comes up next, greyed as it only
    tells ("Next: Dentist, in 25 min", while reminders are on and something comes up within a
    week), **New reminder...** (new: the Reminders window opens with the cursor in a new
    reminder's title), **Reminders and calendar...** and **Timer**.
  - **Playing**: **Dance!**, then **Dance** (a move, a routine, the moves to use, the dance party,
    the tempo), **Play** (pet, treats, the toys, sit, nap, actions, climbing onto a window) and
    **Games** (the race, fishing, hide and seek). While a buddy fishes or a game of hide and seek
    is on, **Stop fishing** or **Stop hide and seek** is in the menu itself.
  - **The buddy**: **Character**, **Look** (size, hat, colour), **Mates** (adding one, removing
    this one, bumping into each other and meeting up) and **Options**, where every switch now is,
    under the headings **Behaviour**, **Reminders** and **On the desktop**.
  - **Settings...**, **Help** (the guide, and About) and **Quit**.
- Answers still come first while something waits for one (a reminder held up, a timer that rings,
  a break reminder).
- The help's page on the menu follows the new layout, with what is in each submenu set in under it
  (the help can show a point under a point now), and the other pages give the new paths, such as
  **Play > Give a treat**. The new names are in all eight languages.

## Unreleased: no more "Let every click through"

### Removed
- **"Let every click through" is gone**, from a mate's menu, the tray icon's menu and the
  Settings page: the option that let every click go past the mates, the mates too, and faded a mate
  while the pointer was near it (ghost mode). The setting goes with it; a settings file that still
  has `"ghost": true` is read as before, without it. A mate now always takes the clicks that land
  on it, and a catch from fishing those that land on the catch.
- **"Click through empty space" stays**: with it on, clicks on the empty space round a mate still
  reach the window underneath.

## Unreleased: a hat sways as its mate moves

### Changed
- **A hat no longer sits on a moving mate like a sticker.** It used to go exactly where the head
  went, in the same frame, and never tipped. On a picture buddy the head's place is read from each
  of its pictures, and it comes out a few pixels to one side or the other from one picture to the
  next (up to 0.056 of Mochi's height between two frames of her walk), so the hat slid about on
  the head as the buddy walked. Now the hat has a little weight (`HatSway`, `ui/hat_sway.gd`):
  - **It glides from one picture's place to the next's** instead of jumping there, in about a
    tenth of a second. On Mochi's walk the hat now moves on her head by less than half of what
    her pictures jump by.
  - **It follows the head a moment late, on a spring.** It is left behind as the mate sets off,
    upright again at an even pace, and carried on a little as the mate stops. It rocks gently
    with a walk or a dance, lifts and stretches as the mate falls, and is pressed down and
    squashed as it lands. Being carried, thrown, poked or riding a window that is dragged does
    the same. What it is behind by shows as the hat moved part of the way and tipped over the
    rest, its top behind by more than its brim: never more than 0.05 of the mate's height, 11
    degrees, or a tenth shorter or taller.
  - **It settles in about half a second**, and is then exactly where it always was.
- **A mate at rest wears its hat as before.** Standing, sitting, asleep or waiting for a bite, the
  pictures it breathes in do not stir the hat, so it is drawn no more often than without this and
  the app rests as it did. While a hat is still settling after its mate stops, the mate counts as
  moving for the frame rate, so the hat settles smoothly; that is a few frames.
- **A swaying hat stays inside its mate's window.** The window is as big as it was. Where all of
  the sway would take the hat's box outside it (a hat pointing sideways as the mate climbs up a
  window, say), the hat sways by half, a quarter or not at all.

### Not changed
- The racers' hats in the race are fixed to their heads as before.
- A mate that walks in a hat is now drawn on every frame while it walks, as one that dances or is
  carried always was; without a hat it is still drawn only when its walking picture changes.
  Working out the sway takes about 20 microseconds a frame for each mate in a hat.
- Where the head's place is read from the pictures is as it was: a mate at rest still shows the
  odd jump there (Biscuit's hat as an ear flicks).

### Checked
- On Godot 4.8 RC 2: the 2063 headless checks (14 new), none leaving anything behind at exit, and
  the desktop tour (219), which still finds the app resting with a mate standing in a hat.
- New in the headless checks: the spring by itself (settled on a still head; left behind, upright
  at an even pace, carried on, settled; never further than its limit however it is thrown about;
  alike at 30 and 144 frames a second; the same on a mate facing either way; lifted less than
  pressed; gliding without passing its place); Mochi in a top hat standing for 10 s (never stirs),
  walking, stopping and dropped; another hat, buddy or mate, or the mate put elsewhere (settled at
  once); a mate on the desktop that stops (full frame rate while the hat settles, then rest, the
  hat never stirring); and every hat on eight buddies in every pose they strike, swayed as far as
  it goes each way, inside the window (5 of the 80 would leave it without the limit).
- Each of those fails with its part of the change undone: 12 ways of breaking it were tried.
- Not seen on a real screen: I looked at frames drawn here under Xvfb, not at the app running.
  Not tried on Windows or macOS.

## Unreleased: a reminder's note keeps its clicks

### Fixed
- **The buttons on a reminder's note could be out of reach.** The note is a window of its own,
  held up just above the mate. The mate's window is there too: it is far taller than the mate, to
  leave it room to jump. Nothing says which of the two is in front. Whenever the mate's window
  was (it comes forward when a mate is back from stepping aside for a full-screen game, or when
  "Always on top" is switched), a click on the note could land on the mate's window: anywhere on
  it with "Click through empty space" off, and where the mate hops up into the note with it on.
  The bigger the mate, the more of the note its window covers. The same fault was found in
  DeskDancer, where it showed beside big mates and not small ones.
  Now every mate's window lets clicks through wherever a note is (`MateStage.note_on_screen`,
  which `Reminders` sets while a note is up), with the switch on or off, at any size, and for
  another mate's window that passes in front as well. Off Windows that part is left out of what
  takes clicks. On Windows a hole follows the pointer while it is over the note, no bigger than
  the note.

### Not changed
- A mate whose window is in front of a note is still drawn over the note where it hops into it.
  Godot's way of tying one window to another does not fit here: on Windows it only does so for a
  window that stops its parent taking clicks, and not for one that stays on top.

### Checked
- On Godot 4.8 RC 2: the 2047 headless checks (2 new), none leaving anything behind at exit, and
  the desktop tour (219, 3 new).
- New in the headless checks: the pointer on a note at 48 places (click-through on and off, four
  sizes from half to three times, the Windows way and the other), where no click is the window's;
  a click on the mate's belly still is; and with the note gone the window takes clicks where it
  did.
- New in the tour: with "Click through empty space" off, the mate's window is put in front of the
  note (`x11_input.py raise`; no window manager runs there) and "In 10 min" is clicked with the
  real mouse. With the fix undone that check fails: the click lands on the mate's window and the
  note stays up.
- Not tried on Windows or macOS, or under a real window manager.

## Unreleased: the Android app gets its Google Play name

### Changed
- **The Android app is "Pocket Buddies".** On Google Play it is **Pocket Buddies: Virtual Pet**,
  a draft app in Play Console with the identifier `com.friendlyuser.pocketbuddies`. The Android
  preset's `package/unique_name` changes from `com.example.buddystudiodesktop` to that, and
  `package/name`, the name under the icon on the phone, from "Buddy Studio Desktop" to "Pocket
  Buddies". Google Play does not take an app under `com.example`, and an identifier can never
  change once an app has one.
- **Signed with the repository's own key.** The repository now has the three
  `ANDROID_*` secrets, so the everyday APK and the Mobile apps bundle are signed with the app's
  upload key and no longer with a key made up for each build. A newer APK now installs over an
  older one.
- The emulated phone's try (`.github/android/smoke.sh`) starts the app by its new identifier.
- **A privacy policy for the store**, at https://friendlyuser.github.io/privacy/pocket-buddies.html.
  It is published from the astro-tech-blog repository (`public/privacy/pocket-buddies.html`), so
  the address keeps working if this repository is made private. `privacy.html` here is the same
  text, served by GitHub Pages at https://friendlyuser.github.io/deskpet_godot/privacy.html, and
  names that address as its real home. The Android app asks for no permissions, not even the
  internet, so nothing leaves the phone; the page says what is kept on it.
- The README, `docs/CUSTOMIZING.md`, `docs/TECHNICAL_HANDOFF.md` and the top of
  `.github/workflows/mobile.yml` name the Android identifier. Only the iOS and macOS presets
  still have `com.example.buddystudiodesktop`.

### Added
- **The Android app links its privacy policy**, as Google Play asks: the About and credits page
  of the help (Settings > Help) has a **Privacy** section with the link (`Credits.PRIVACY_URL`).
  Only the Android app shows it: the policy says the app has no internet access, which is not so
  of the desktop builds (Steam, web calendars, AI keys). Two new labels,
  `help.about_privacy_heading` and `help.about_privacy`, in English and the seven translations,
  which are AI-written like the rest and not yet checked by a native speaker. The tests check
  that the Android About page has the link and the others do not.

## Unreleased: a code clean-up, with nothing changed for the player

### Changed
- **Tidying only.** No label, picture, file or behaviour changes. No test was changed.
- **The reminders code.** Four things written out more than once now have one place each: which
  kind of reminder the form makes (`RemindersView._form_kind`), what a reminder with no name is
  called (`ReminderText.title`, used by the note, the list and the menu), and two ways of
  putting a date into words inside `ReminderText`. `ReminderBook._texts` is declared with the
  other fields. `Reminders.ACT` names the hop as the rest of the file does. A comment on
  `MateStage.body_on_screen` that was no longer true is put right.
- **Things nothing used are gone**: the label `studio.done_created` (from the defaults,
  `config/labels.json` and the seven translations), `Labels.base_text`,
  `ClipTravel.end_heights`, `SpriteCharacter.clips_in_memory`, `SteamService.show_progress`,
  `CharacterLibrary.USER_FOLDER`, and `below()` in Panda's drawing script. Each was named
  nowhere but where it was defined.

### Checked
- On Godot 4.8 RC 2: the 2045 headless checks, the same number as before, none leaving anything
  behind at exit; the desktop tour (217) with `--fresh`; the quit check (3 rounds of 3); and the
  command-line check (76).
- Not run here: the X11 windows check and the native load check. Windows and macOS not tried.
  Panda's sheets were not built again, as nothing that draws was touched.
## Unreleased: apps for phones, built by hand (Android and iOS)

### New
- **A workflow for the phone apps, run by hand.** Actions > **Mobile apps** > Run workflow, and
  tick Android, iOS or both (`.github/workflows/mobile.yml`). It never runs by itself: the
  everyday build already makes an Android APK each time and tries it on an emulated phone.
- **Android: the APK, and the bundle Google Play asks for.** `BuddyStudioDesktop-android.apk`
  as before, and `BuddyStudioDesktop-android.aab`, the same app built with Gradle.
- **An iOS build, for the first time.** A new **iOS** export preset; the Xcode project Godot
  makes from it; and the app as Xcode builds it on GitHub's Mac, packed as
  `BuddyStudioDesktop-ios-unsigned.ipa`.
- **It passes with whatever the repository has.** Nothing has to be set up first. With your
  Android key in the repository's secrets, the APK and the bundle are signed with it; without,
  with a key made up for that build. With your Apple certificate and provisioning profile, a
  signed `BuddyStudioDesktop-ios.ipa` is made as well; without, the app stays unsigned. Each
  run's summary page says which it was. Nothing is uploaded to a store.

### How
- **Three jobs.** `android` exports the APK as the everyday build does, then switches the
  Gradle build on for one export, installs Godot's Android build template (`/android`, which
  git now ignores) and exports the bundle; it checks the bundle's manifest and verifies its
  signature. `ios-project` exports the Xcode project on Linux, where Godot can make the project
  but not the app. `ios` builds it with Xcode on a Mac.
- **The iOS preset** ships what the Android app ships and leaves out the same, has the same
  version and build number, and names a placeholder team (`XXXXXXXXXX`), which Godot will not
  export without. Change the team, and `com.example.buddystudiodesktop`, to your own before a
  store takes the app (`docs/CUSTOMIZING.md` > Builds).
- **The iOS app is tried on a simulated iPhone**, after it has been uploaded, so that a
  simulator that will not start never costs the build. It has to stay running for 45 seconds
  and to show the room; `.github/android/look.py`, which already tells a drawn room from a
  blank screen for the Android try, has a `--need-room` option for this.
- **Why the try uses the iPhone build itself.** Godot 4.8 RC 2 cannot build an app for the
  simulator: its own library for the simulator is for Intel processors only, and the AccessKit
  library it needs is for Apple's only, so neither kind links. A simulated iPhone on an Apple
  processor runs the same machine code as a real one, so `.github/ios/for_simulator.sh` changes
  the label that says which system the app was built for and signs the copy for that Mac alone.
  The copy is for the try only.
- **Signing for iOS reads everything from the profile**: the team, the app's identifier and the
  kind of build (development, ad hoc, App Store or enterprise). The certificate goes into a
  keychain made for the job, which is deleted afterwards.
- A secret cannot be asked about in a step's `if:`, so one step looks and the signing steps go
  by what it found.
- A newer run does not cancel an older one, as it does in the everyday build: each run was
  asked for by hand, perhaps one for Android and then one for iOS.
- The README ("Apps for phones, built by hand", and what is known about iOS under "On a phone
  or tablet"), `docs/CUSTOMIZING.md` and the technical handoff are brought up to date.

### Checked
- On GitHub, run from this pull request while it was being made: the Android job (an APK of
  203 MB and a bundle of 202 MB, "jar verified"); the Xcode project; the app built by Xcode
  26.6 for iPhone, unsigned (175 MB); and the try on a simulated iPhone 17 Pro with iOS 26.5,
  where the app was still running after 45 seconds and the screenshot showed the room (wall
  23%, lower wall 7%, floor 16%, much as the Android app's room on an emulated phone: 25%, 11%
  and 12%).
- Run by hand, twice, once the trigger for pull requests was gone. With both boxes ticked: all
  three jobs passed, the try on the simulated iPhone among them, with the same result. With
  the iOS box left empty and two characters named (Panda and Kori): the Android job passed,
  with an APK of 67 MB, and both iOS jobs were skipped.
- On Godot 4.8 RC 2: the 2045 headless checks, eleven more than before, none leaving anything
  behind at exit; the desktop tour (217) with `--fresh`; the quit check (3 rounds of 3); and
  the command-line check (76).
- The eleven new checks: there is an iOS preset beside the Android one; it ships and leaves
  out what the Android app does; both apps have the project's version and the same build
  number; the iOS preset makes the Xcode project and names a team; the Android preset stays
  the quick build, with the one line the workflow changes for the bundle; the workflow uses
  the Godot and the program's name that the everyday build uses; the everyday build runs by
  itself and the one for phones only by hand; there is a box for Android and one for iOS, and
  no run cancels another; no job or step waits on a secret but the signing of the iOS app; and
  the iOS app is uploaded before that very build is tried, which has to stay running and show
  the room.
- Each of these fails without its change: 23 ways of breaking it were tried (no iOS preset,
  another version, a trigger on every push or pull request, a newer run that cancels an older
  one, an `if:` that names a secret, signing whatever the repository has, the try before the
  upload, a try that passes with a stopped app or a blank screen, and so on), and each made
  its check fail.
- **Not tried.** The iOS signing steps: the repository has no Apple certificate, so they were
  written from Apple's and GitHub's instructions and have never run. **The iOS app on a real
  iPhone or iPad**: nobody has installed it. Nothing taps the screen on the simulator, so on
  iOS the menu, the Settings page, the file picker and the Back gesture are still to be seen.
  Signing the Android bundle with a key of the owner's own. The screenshot from the simulator
  was judged by its colours; it was not looked at by eye.

## Unreleased: fewer, friendlier achievements

### New
- **Seventeen little moments, where there were thirty-seven goals.** Each achievement is now
  something you come across just by having a buddy about. Fourteen are yours the first time:
  **Hello There**, **First Dance**, **Nap Time**, **Wheee!**, **Party Starter**, **Buddy Maker**,
  **Say Cheese**, **Sharing Is Caring**, **Adopted**, **Gentle Touch**, **Snack Time**,
  **Peekaboo**, **Gone Fishing** and **Window Seat**. Three ask a little more: **Full House**
  (three mates out at once), **Meet the Gang** (three different characters) and **Good Company**
  (an hour together).
- **Nothing to work at.** The twenty that are gone asked for a great deal, for luck, or for
  something unkind: 500 clicks, 250 dances, 100 throws, 100 pettings, 25 dance parties, every
  dance move, ten characters, a day and then a week together, five finds at the first bush, ten
  catches, a boot and a coin from the pond, poking a buddy until it is dizzy, and so on. None
  that is left is a secret.
- **Kinder words.** "Yeet" is now **Wheee!** ("Give your buddy a toss through the air."), and
  Hello There reads "Say hello to your buddy with a click." The help page speaks of moments
  rather than goals.
- **What you have, you keep.** An achievement you had unlocked that is still in the list stays
  unlocked. Nothing was made harder: no goal of the seventeen changed.

### How
- **Only the list changed** (`config/achievements.json`), not the way achievements work. The
  twenty lines are gone, with their texts in the seven translations and their icons. The app
  still keeps every counter (`pokes`, `catches`, `boots` and the rest), so a list of your own can
  still ask for any of them, with any goal, a feature or two, and `"hidden": true`.
- **Two Steam stats, where there were eight**: `minutes` and `characters_seen`, the two counters
  an achievement counts up to. The other six were only there for achievements that are gone.
- **`YEET` keeps its API name.** Only what players read changed, so the achievement stays the
  same one in Steamworks.
- **The icon tool empties the folder first** (`tools/steam/make_achievement_icons.gd`), so that
  it holds one icon for each achievement in the list and no other. The seventeen icons that stay
  are the same pictures as before, pixel for pixel. None shows the boot or the coin now.
- **Texts.** The two descriptions that changed are in all eight languages. The seven
  translations were made with an AI model (Anthropic's Claude), and no native speaker has read
  them yet.
- **For the owner, in Steamworks.** `docs/STEAM.md` has the new table, and says what to do if the
  game was set up there before: delete the twenty achievements and the six stats that are not
  used any more, and change the two reworded ones. Deleting one takes it away from a player who
  has it, so it is best done before the game is out.
- `docs/AI_DISCLOSURE.md` said two achievement icons showed the cut-out boot and coin. It now
  says those two are gone. `docs/CUSTOMIZING.md`, the technical handoff and the help page
  ("Achievements and Steam") are brought up to date.

### Checked
- On Godot 4.8 RC 2: the 2034 headless checks, three more than before, none leaving anything
  behind at exit; the desktop tour (217) with `--fresh`; the quit check (3 rounds of 3); and the
  command-line check (76).
- The checks, new and changed: there are 17, each with an id of its own; each is a little thing
  (a first time, three mates or characters, or an hour), with a name and a description, and none
  is a secret; the Steam stats are the two counters an achievement counts up to; 59 minutes are
  not yet an hour, and 60 are; a build without petting, treats, hide and seek or fishing shows
  one achievement fewer; the first catch is counted, and gives no achievement. Two are new: the
  folder of icons for Steam holds one for each achievement and no other, and a file saved when
  the list was longer keeps what is still in it and counts nothing that is gone.
- Three things no achievement that ships does any more are still checked, each with a list of
  the test's own: one about two features needs both, one can be kept a secret, and two unlocked
  by one event are told one after the other.
- **Each of these fails without its change.** With one of the twenty put back (Best Friends, 500
  clicks), "17 achievements, each with an id of its own", "each is a little thing, had the first
  time or within the hour, and none is a secret" and "the Steam stats are the two counters an
  achievement counts up to" fail, and twelve more. With Nap Time kept a secret, or Meet the Gang
  asking for ten, "each is a little thing..." fails. With Good Company asking for two hours, that
  check and "60 are" fail; with half an hour, "59 minutes are not yet an hour". With `pokes` a
  Steam stat again, or `minutes` not one, "the Steam stats are the two counters..." and
  "achievements from this computer go to Steam, ones from Steam come here, and the stats Steam
  keeps go up" fail. With Gone Fishing not naming its feature, "each achievement about a feature
  names it" fails, and two more. With a text of one that is gone left in the German file, "de:
  only keys the app knows" fails; with a description missing in French, "fr: every label is
  translated". With an icon of one that is gone left in the folder, or one icon missing, "and the
  folder of icons for Steam holds one for each, and no other" fails. With everything a saved file
  calls unlocked counted, "a file from when the list was longer keeps what is still in it, and
  counts nothing that is gone" fails.
- Looked at, not only counted: the seventeen icons side by side. Each was compared with the one
  it replaces, and is the same picture, so the files are left as they were.

## Unreleased: You choose which buddy tells you a reminder, and what it does

### New
- **Who tells you.** The Reminders window has a new card. **Buddy** picks the buddy that says
  your reminders: **Whichever buddy is free**, as before, or any buddy there is. **What it does**
  picks how it catches your eye: **A happy hop**, as before, **A little dance**, or one of that
  buddy's own dances and actions. **Try it now** shows you, and says which buddy showed it (the
  page scrolls to that line, if it is below what the window shows).
- **A reminder is never late for the sake of the choice.** The buddy you picked says it whenever
  it is out and has nothing else on. If it is not out, or is napping, playing hide and seek or
  holding another note, another buddy says it. A buddy that does not have the move you picked
  hops instead, and the list says so: "Another buddy's own (a hop instead)".
- **A note that is up follows the choice.** Pick another buddy while a note is up, and the note
  goes to it. Change the buddy of the mate holding a note, and the note is held up under the
  right name.
- **Nothing changes until you choose.** A reminder is still said by whichever buddy is free, with
  a hop.

### How
- **Two more options in the reminder book.** `teller` (a buddy's id, or nothing for whichever is
  free) and `act` (a hop, a dance, or the id of a dance or action) are saved in `reminders.json`
  with the others. A file from before has neither, and reads as any buddy and a hop. Only a short
  single line of text is taken for either.
- **`Reminders.teller_stage()`** takes the place of `_free_stage()`. It takes, in this order: the
  chosen buddy if it is out and has nothing else on; any mate with nothing else on; the chosen
  buddy all the same; the first mate out. The note does not follow a mate that merely becomes
  free later: a note that hopped about would be worse than one held by the second choice.
- **The move is done by `MateBrain.remind()`**, as a break reminder's is, when the note opens and
  again when you are back from being away. There is no new animation.
- **One list of a buddy's own moves.** It moved from the Settings page into
  `CharacterLibrary.own_moves_of()`, so the break card and the new card read it the same way,
  without loading a picture.
- **Texts.** Seven new labels, in all eight languages. The card uses the break card's labels for
  "Buddy", "What it does", "A happy hop", "A little dance" and "Try it now". The seven
  translations were made with an AI model (Anthropic's Claude), and no native speaker has read
  them yet.
- The help (Settings, "Reminders and calendar"), the README and the technical handoff tell of
  the card.

### Checked
- On Godot 4.8 RC 2: the 2031 headless checks, 35 more than before, none leaving anything behind
  at exit; the desktop tour (217, four more) with `--fresh`; the quit check (3 rounds of 3); and
  the command-line check (76).
- The new checks: the two options are taken, saved and read back, and a file from before reads as
  any buddy and a hop; the chosen buddy says a reminder though it is not the first one out;
  another says it while the chosen one has something else on; the move chosen is done as the note
  opens and again when you are back from being away; a note that is up moves when another buddy
  is chosen, or when its mate is changed for another buddy; the window offers every buddy, and
  that buddy's own dances and actions; a buddy that was removed, and a move another buddy has, are
  shown for what they are; and "Try it now" says who showed it, or that no buddy is out. In the
  tour a little dance is picked and "Try it now" is pressed with a real click.
- **Each of these fails without its change.** With the chosen buddy ignored, "the buddy chosen
  says it, though it is not the first one out" fails, and seven more. With the move always a hop,
  "or dances, if that is chosen", "and again when the user is back from being away" and "and it
  does the one chosen" fail, and in the tour "with a little dance picked, a click on "Try it now"
  has the buddy dance, and says who showed it". With a note that never moves, "a note that is up
  moves when another buddy is chosen" fails, and four more; with the same mate keeping its note
  under the old name, "and the only mate out, changed for another buddy, holds the note up under
  its new name". With the chosen buddy taken though it is busy, "while the chosen buddy has
  something else on another says it, so that none is late" fails. With the two options not taken
  by the book, 21 checks fail; with any text taken for them, "only a short line of text is taken
  for either"; with an empty move kept, "no buddy is whichever is free, and nothing to do is a
  hop"; with the buddy's id kept as typed, "the buddy that says the reminders, and what it does,
  are the user's choice". With the window never filling its lists, "picking a buddy offers that
  buddy's own dances and actions" fails, and four more; with a removed buddy left out of the list,
  "a chosen buddy that was removed is still shown as the choice"; with another buddy's move left
  out, "a buddy that does not have the move chosen hops instead, and the list says so"; with what
  the last try said left up, "a move the buddy that says them does not have is shown for what it
  is, and what was said about the last try is put away". Without the scroll, the tour's "and the
  page has gone to that line, which was below what the window showed" fails.
- **Two things the tour does before its real click, and why.** It puts the mate to one side: the
  mate stood partly over the button, and a click on a mate is a click on the mate. And it clicks
  the window's empty corner first. On an X server with no window manager, as the tour's is, a new
  window has the keyboard only from its first click; Godot lets go of a button held down by that
  same click, so the button never hears the click end. A bare window with one button does the
  same, with none of the app in it. A window manager gives a window the keyboard as it opens, so
  this does not happen on a desktop.
- Looked at, not only counted: the Reminders window with the new card, before and after "Try it
  now".

## Unreleased: Panda, a new buddy, and the one a new mate starts as

### New
- **Panda.** A round panda with the look of a soft toy. At rest something catches its eye, its
  tummy rumbles and it gives it a pat, and it has a great yawn (ten seconds, and no jump where it
  starts again). It waddles, sits down with its feet out and wiggles its toes, sleeps sitting up
  with a bubble at its mouth, hangs with its feet paddling when it is carried, and falls with its
  arms flung up. It has four dances: **Panda Bop**, **Belly Drum** (a drum roll on its belly and
  a jump for joy), **Tick Tock** (it rocks from foot to foot and spins right round) and **Bamboo
  Snack** (it juggles a stick of bamboo and eats it in three bites). And it has one action, **Nod
  Off**: it yawns, goes to sleep where it stands, and starts awake when the bubble bursts.
- **The first buddy with a petting and a treat animation of its own.** Petted, Panda shuts its
  eyes in a smile and leans into the hand, its ears flat and its tail wagging. Given a treat, it
  looks up, brings its paws up under its chin, and its mouth snaps shut on each of the three bites
  the app takes out of the treat. The app has played a pack's `react_pet` and `react_eat` clips
  since petting and feeding came in; no buddy that comes with it had them until now.
- **Panda goes fishing.** It holds the rod in both paws, low and well in front of its face, so the
  rod stands as steep as on any buddy (up to 51 degrees waiting and 67 reeling in, where the app
  asks for 35 and 60).
- **A new mate starts as Panda.** It was Hana. A mate you already have keeps the buddy you gave it,
  and so does a mate in your saved settings; only a first start, a new mate and `--fresh` are
  different. A build can name another buddy with `default_character` in
  `config/buddy_config.json`, as before.
- Panda has a break reminder of its own ("Bamboo break! ..."), and it is in the video tour, which
  was recorded again with all eighteen buddies (`docs/tutorial.mp4`, `docs/buddies.gif`).

### How
- Panda is drawn by a script, `characters/panda/_source/make_frames.py` (Python with numpy and
  Pillow), from a model in three dimensions: a few dozen round solids melted into one another,
  looked at from the side a buddy is seen from, lit, and outlined in ink. A second script beside
  it, `fit_model.py`, turns and resizes the model until its outline and its colours lie over the
  four views of `reference.webp`, and prints the numbers that changed. Each pose is stood on the
  floor by the script, so the feet neither sink nor slide; loops are run round three times so that
  what swings (ears, tummy) is in step where the clip starts again. `_source/README.md` says how
  to change a pose or a clip and build the pack again.
- The pack is fifteen sprite sheets, about 6 MB on disk. With every clip in memory it takes
  226 MB, and the idle alone 31 MB; the app keeps only the clips a mate is showing.
- **Where the look comes from, and what made it.** The design follows a picture of four views of a
  panda that the owner supplied. It is counted as AI-generated, as Hana's picture is, until the
  owner says otherwise. The picture is in the repository beside the script and is not in the app:
  no pixel of it is on a sheet. The script, the model's numbers and the animation were written
  with an AI assistant. `docs/AI_DISCLOSURE.md`, the README and the About page say so.
- The new lines of text (Panda's break reminder, and Panda in the About page) are in all eight
  languages. The seven translations were made with an AI assistant and have not been read by a
  native speaker.
- `docs/MAKING_CHARACTERS.md` has a third way to make a buddy, "As a model in three dimensions",
  beside the pictures and the paper puppet. The README, `docs/CUSTOMIZING.md`, `docs/STEAM.md`,
  `docs/TECHNICAL_HANDOFF.md` and the first help page name Panda as the buddy a new mate starts as.
- One existing check was wrong, and Panda showed it: "every buddy can be petted and fed" took it
  that a buddy stands in its idle clip meanwhile. It now expects a buddy's own petting and treat
  clips where it has them, and checks that Panda is the one buddy that does.

### Checked
- On Godot 4.8 RC 2: the 1996 headless checks, 28 more than before, none leaving anything behind at
  exit; the desktop tour (213) with `--fresh`, and again without it from an empty settings folder;
  the quit check (3 rounds of 3); and the command-line check (76, one more: it starts the app as
  Panda too).
- The new checks: the pack loads with its fifteen clips, their lengths and sizes; Panda is the
  buddy the library and the build's settings give a new mate; its dances and its action are in
  the menu by name, and the action plays once; it shows its own clips while it is petted and fed,
  and the treat clip is as long as the app's treat; where its mouth is, and where its paws hold the
  rod in both fishing clips; the rod's steepest angle; and its break reminder in every language.
  The pack checker (`tools/check_character.gd`) reports nothing.
- **Each of these fails without its change.** With `hana` put back as the default, "it is the buddy
  a new mate starts as" and "and the library gives it to a new mate" fail. Without the petting and
  treat sheets, "name, height and fifteen clips", "Panda has a react_pet clip", "Panda has a
  react_eat clip" and "Panda, and no other buddy that ships, has clips of its own for it" fail; with
  the sheets there but left out of `character.json`, "it is petted in a loop of 1.6 s, and its treat
  clip lasts as long as the app takes over a treat" fails. With Panda's face taken as half as big
  again in its fishing clips, "its face leaves the rod room, waiting and reeling in" fails (35 and
  48 degrees). Without `faces` in its `character.json`, "every buddy made of pictures says where its
  face is in its fishing clips" fails. Without `break.message_panda`, "Panda has a break reminder of
  its own" fails, and so do the checks that every buddy says its own thing, that every label used is
  listed, and that each of the seven translations has only keys the app knows.
- Looked at, not only counted: every clip as a strip of frames beside the four views it was
  fitted to, the sheet of each clip, the fishing clips with the rod drawn in at both angles,
  frames of the new video tour, and Panda in the app in ten hats and seven colour variants,
  standing and sitting (the hat sits on its head, between its ears, and a variant recolours the
  black of it and leaves the white).

## Unreleased: reminders and a calendar

### New
- **A buddy reminds you.** When a reminder of yours is due, or an event of your calendar is about
  to start, a buddy hops and holds up a note beside it that says what it is, and when.
  The note waits for an answer: **Done**; **In 10 min**, and it comes back then; **Open the link**,
  when the reminder has one; or **Turn reminders off**. If you were away from the computer, the
  buddy hops again when you are back. Things due together come one after the other, and the note
  says how many are waiting. While a note is up, the buddy's menu starts with the same answers.
- **Reminders of your own.** Right-click a buddy > **Reminders and calendar...** opens a
  window with a month to click through, what is coming up in the next 30 days, and your reminders.
  A new one is **Once, in so many minutes**, **Again and again, every so many minutes** (a glass of
  water, a stretch), or **On a day, at a time**: once, or every day, every weekday, every week,
  month or year. Any of them can carry a web link for the note to open.
- **Your own calendar.** **Add a calendar file...** takes an `.ics` file, which every calendar app
  can save or export; **Add from a web address...** takes the address a calendar gives for
  subscribing to it (`https://` or `webcal://`) and fetches it again every six hours; and a
  calendar file dropped on a buddy is added too. Its events show in the month (a dot on each day
  that has one) and under **Coming up**, and a buddy says each one before it starts: 10 minutes
  before, unless you choose otherwise, and an all-day event at 9 in the morning. Events that repeat
  are followed (every day, week, month or year, on given weekdays, "the last Friday of the month",
  with their exceptions, their extra dates and the ones that were moved or cancelled), and so are
  time zones, from the rules the file itself gives. The app only reads a calendar, and never
  changes it.
- **Easy to turn off.** One switch stops all of it, and it is in four places: **Turn reminders
  off** on every note, the **Reminders** tick in a buddy's menu, the **Reminders and calendar** card
  in Settings, and the top of the window. Everything is kept, and nothing is said or fetched until
  it is switched on again. Each reminder and each calendar also has a switch of its own.
- **A note opens only when there is reason to.** Reminders have to be on, something has to be due,
  and a buddy has to be out to say it. While the buddies step aside for a full-screen game or
  video, the note waits and opens when they are back. Nothing from before a calendar was added is
  ever said, nor an event that started more than an hour ago and is over. A note about a reminder
  or a calendar that is removed or switched off meanwhile is put away. A link is opened only by
  **Open the link**, and only if it is a web address, so a calendar file from someone else cannot
  start a program.
- **Beside a buddy's Timer.** A reminder is for something with a name: a thing to do, a day, a
  calendar. A buddy's **Timer** only counts minutes down, on the chip above its head. The two get
  on. A reminder's note is held up clear of that chip, and of any other note above the buddy's
  head. With several buddies out, one with nothing else on says the reminder: not one that is
  already saying something, one hiding in a game of hide and seek, or one napping through a power
  nap. With no other buddy out, the napping one wakes to say it, and a game of hide and seek ends
  so that the note can be seen. Reminders are said during a focus session too.
- A build can leave all of it out: `"reminders": false` under `features` in
  `config/buddy_config.json` (see `docs/CUSTOMIZING.md`). Nothing is then read, fetched or said,
  and the menu, Settings and the help do not mention it.

### How
- The month of the window is laid out by peterhoglund's
  [calendar-library](https://github.com/peterhoglund/calendar-library) (MIT), taken into
  `addons/calendar_library` with its licence, and named in `THIRD_PARTY_NOTICES.txt`. **One thing
  in it is fixed here:** the three places that work out a weekday ended with `% 7`, which in
  GDScript keeps the sign of a negative number, so in the first fifteen years of each century (2000
  to 2014 among them) the weekday came out below zero and those months were laid out wrong. They
  end with `posmod(..., 7)` now. The library lays out months and names days; it reads no calendar
  files and keeps no time, so the rest is the app's own:
- `app/ics_reader.gd` reads calendar files (RFC 5545): folded lines, quoted parameters, escaped
  text, events with a start and an end or a length, all-day events, `RRULE` (daily, weekly, monthly
  and yearly, with `INTERVAL`, `COUNT`, `UNTIL`, `BYDAY` with and without a number, `BYMONTHDAY`,
  `BYMONTH`, `BYSETPOS` and `WKST`), `EXDATE`, `RDATE`, `RECURRENCE-ID`, `STATUS:CANCELLED`, and
  the `VTIMEZONE` rules a file brings for its zones. An hour the clock skips is read as the time
  before the skip, and an hour it shows twice as the first of the two, as the standard says.
- `app/reminder_book.gd` holds the reminders and calendars, works out what is due and what is
  coming up, and saves them in `reminders.json`, with a copy of each calendar in a `calendars`
  folder beside it, written whole or not at all. A file that cannot be read is kept as
  `reminders.json.unreadable` and the app starts with none. `app/reminders.gd` watches the clock
  (once a second, looking the book through only when it changed or something is due), has a buddy
  hold up the note, and fetches web calendars in the background. `ui/reminder_prompt.gd` is the
  note, `ui/reminders_view.gd` the window, and `app/reminder_text.gd` puts times and days into
  words.
- Every text is in all eight languages. The seven translations of the 127 new labels were made
  with the help of an AI model, like the rest of the app's translations, and no native speaker has
  checked them yet.
- A note is placed by `MateStage.body_and_above_on_screen()`: the buddy's own room together with
  whatever is above its head (`MateView.above_head()`, the timer's chip or a note). The buddy that
  says a reminder is picked by `Reminders._free_stage()`.

### Known
- An alarm set inside a calendar file is not used: the app's own **When to say it** goes for every
  event.
- An event that repeats in a way the app does not know (every so many hours, minutes or seconds,
  by week number or day of the year) is shown on its first date only, and the window says how many
  such events a calendar had.
- A time written for a zone the file gives no rules for is taken as this computer's time, and the
  window names those zones. Godot can tell the app how far this computer is from UTC now, and not
  on another date, so for the computer's own clock changes the app goes by the zone rules of the
  calendar file where it has them.
- To change a reminder, remove it and add it again.
- The reminders' texts in the seven other languages are AI-made and unchecked, as said above.
- The address of a web calendar is kept in `reminders.json` as it was given. Anyone who has such
  an address can read that calendar, so the file is to be looked after like the address.

### Checked
- On Godot 4.8 RC 2: the 1968 headless checks, 168 of them in three new sections, none
  leaving anything behind at exit; the desktop tour (213), alone and with `--fresh`; the quit
  check (3 rounds of 3); and the command-line check (75).
- The new sections cover calendar files (a file written to use every part of the format the reader
  knows, and files that are empty or no calendar at all), each kind of repeat with its edge cases
  (the 31st in a month without one, 29 February, the second Tuesday, the last Friday and the last
  working day of a month, a count, an end date, a week that starts on Sunday), time zones with the
  skipped and the repeated hour, the book (what is due and when, put off, answered, switched off,
  saved, read back, a file of junk), the note and the window as the app shows them (each answer,
  two things at once, a buddy that steps aside, a reminder removed while its note is up), every
  label in all eight languages, the feature switch, and the help pages. The vendored library is
  checked for every month from 1900 to 2199 against the app's own calendar arithmetic, which is
  checked against Godot's.
- **Each of these fails without its change.** With the note placed by the buddy's body alone, "the
  note is held up clear of the timer's chip" and "and clear of another note above its head" fail.
  With the first buddy out always chosen, the three checks of a buddy that is saying something,
  napping or hiding fail. With a game of hide and seek left running, "with no other mate out, the
  game ends so that it can be seen" fails. With a removed reminder still wanted, "a reminder that
  is removed takes its note with it" and "and so does one that is switched off" fail. With the
  library's `% 7` put back, the check of every month from 1900 to 2199 fails.
- The reader's arithmetic was also compared, outside the suite, with python-dateutil and Python's
  `zoneinfo`: 5,000 repeating events drawn at random, and 15,672 local times in four zones (New
  York, London, Sydney, Kolkata), every change of their clocks from 2009 to 2059 among them. None
  differed.
- The desktop tour, on a screen: a reminder comes due and its note opens in a window of its own,
  clear of the buddy, whole on the screen, on top, and without taking the keyboard; **In 10 min**,
  **Open the link** and **Turn reminders off** are clicked with the mouse and each does what it
  says; and the Reminders window opens whole on the screen with the month, what is coming up and
  the reminder just made, and closes again.

## Unreleased: a leap past another mate, and every racer's name in sight

### Fixed
- **A mate leaping up onto a window now gets past another mate where it leaps from.** Where a
  window's side does not come down to the floor, a mate sent up onto it (from its menu, or of its
  own accord) walks to a spot below the title bar, crouches and leaps. With another mate standing or
  sitting there, or up to a body past it, the leap hit that mate's side, went straight up, came down
  on its head and bounced off to the floor, and the mate never got up. A leaping mate now passes the
  mates on the floor it leapt from until it comes down to the title bar's height, where it lands. A
  mate thrown or carried still bumps into it, and a leap that misses (the window closed or moved on
  the way, or a mate sitting where it comes down) falls as any mate does, beside the mates on the
  floor, not into them.
- **A mate getting down off a window that was bumped in its very last step** (by a mate carried or
  thrown into it) jumped back onto the window in one frame, by up to a fifth of its height. Now it
  goes on and hops down.
- **In the race, a tall hat in front no longer hides a racer's name.** Each name tag was written
  just after its own racer, so the racers drawn after it, in front, were drawn over it: at the
  start, a top hat a lane outside a racer with none hid all of its name in a bigger race window, and
  six witch's hats side by side hid up to 42% of a name in the usual one. The names are now written
  after all the racers and their hats.

### Checked
- On Godot 4.8 RC 2: the 1795 headless checks (9 more) and the desktop tour (196). Each new check
  fails without its fix: a leap past a mate standing, sitting, or three times its size where it
  leaps from; a leap that misses coming down beside the mates on the floor; one caught in mid-leap
  bumping into them again once it is put down; a mate turned back in its last step going on down;
  and no hat drawn over a racer's name.

## Unreleased: perching, hats and colours, timers, five more languages, and Godot 4.8 RC 2

### New
- **Perching: the mates climb onto other programs' windows and ride along on them.** A mate stands
  on the top edge of another program's window. It lands there when it falls, or is let go of, just
  inside a title bar. It walks, sits, dances and naps up there, and rides along when the window
  moves. It falls off when the window goes, jumps away or is covered where it stands. Now and then
  it climbs up by itself (up a window's side, or with a run and a leap) and gets down again after a
  while. Its menu has **Climb onto a window** and **Get down**. With no windows about, a mate does
  just what it did before. It needs the other programs' windows, which the app can see on Windows
  and on Linux under X11 (`DesktopWatch` 1.2.0 lists them). Elsewhere (a Mac, Wayland, a phone, the
  web) the switch on the desktop card, the help and the achievement leave it out.
- **Window Seat**, a new achievement for a buddy's first time up on another window, with a counter
  of perches. Steam now has 37 achievements.
- **Hats and colours.** Each mate can wear one of ten hats drawn in code (a party hat, a crown, a top
  hat, a cowboy hat, a witch's hat, a bobble hat, a chef's hat, a Santa hat, a flower crown or a
  bow). It can also be shown in one of seven colour variants (rose, gold, mint, sky, lilac, midnight,
  snow). Both are in its menu (**Hat** and **Colour**, next to **Size**) and on the Settings page's
  This mate card, and are saved with it. On a picture buddy, the top of its head is found in every
  frame as the pictures are read, so the hat stays on in every move, toy and trick. The hat leans,
  spins and turns round with the mate, and the race shows each racer's hat. A colour variant turns
  the buddy's main colour to the variant's and moves its other colours by as much, but leaves skin,
  outlines and highlights alone. `character.json` can put a clip's hat right (`"hats"`,
  `"hatWidth"`, `"hatUnder"`, `"skin"`, `"mainColour"`), and `--hat` and `--colour` try one for a
  run.
- **Timers and focus sessions.** **Timer**, next to **Remind me to take breaks** in a mate's menu,
  starts a timer of 1 to 60 minutes, or one for tea (4 minutes), pasta (10) or a power nap (20,
  which the mate naps through too). A chip above the mate's head counts it down. When the time is
  up, the mate dances and says so, and rings again every minute (five times at most) until it is
  clicked. A focus session is a stretch of focus, then a break, again and again: 25 and 5 minutes to
  begin with, set on the Settings page's new Timers card. The break reminders wait while one runs.
  The menu counts the day's finished stretches, and the count is saved. Also `--timer <minutes>`.
- **Five new languages: Traditional Chinese, Korean, German, Spanish and French**, for every text the
  app shows and for what Steam friends see (with a file of its own for Latin American Spanish). An
  AI translated them, and a second pass read them through and corrected them. Native speakers have
  not checked them yet, and the files say so. The About page names every translation the AI made.

### Fixed
- **Quitting a few frames after the start could hang Godot.** Godot's own ways out
  (`--quit-after`, a script's quit) skipped the app's own, so clips still being read could hang
  Godot as it shut down (3 times in 3 with `--quit-after 20`). The background work now finishes as
  the main window goes, however the app ends.
- **A mate stepped aside for a full-screen game came back over it** when a stretch of focus ended,
  or the settings changed in any other way. Called back, or moved into the main window, it could
  also stay hidden when it was clear of the game. Made bigger just clear of a game, it stayed over
  the game until the settings next changed (that was so before this branch, too). The app now goes
  by where each window is going.
- **Chinese in traditional characters** now gets the Traditional Chinese translation, and Chinese
  is chosen by its script before its region.
- **The web build no longer picks Chinese, Japanese or Korean by itself.** A browser lets Godot use
  none of the system's fonts, so those languages show as boxes there. They can still be chosen on
  the Settings page.
- Two Settings captions in Japanese were cut off. They have shorter words now.

### Faster
- **The translations are read by Godot's own JSON reader.** Finding the languages and reading the
  one in use took 29 ms at each start (44 ms on a Japanese machine), and takes 2.1 ms (3.8 ms).
- **A timer's chip costs no more drawing than the mate standing about.** It changes at most once a
  second and is drawn with the mate's next picture. Measured with `tools/perf/measure_cpu.py`
  (llvmpipe, best of 3 runs of 30 s): Kori 9.0% of a core still and 9.0% with a timer counting
  down, Remix 11.6% and 11.9%. A mate in a hat and a colour is drawn exactly as often as one without.

### Changed
- **Made with Godot 4.8 RC 2** instead of RC 1. The automatic build uses it (`GODOT_STATUS`), and the
  README links to it. RC 2 only fixes bugs, and the project needed no change for it.

### Checked
- On Godot 4.8 RC 2: the 1786 headless checks, none leaving anything behind at exit; the desktop
  tour (196); the quit check (3 rounds of 3); and the command-line check (75). The check of the
  other programs' windows needs a window manager under Xvfb, and runs in the automatic build.
- **The race's name tags stay a little above each racer's head**, as before hats came, whatever hat
  it wears. Written above the hat, a tag in an inner lane went up into the line of the tag beside
  it in the race window's usual size; kept inside the window, the tags of racers side by side on
  the far straight of a wide window were all written on one line. A new check draws three racers
  side by side there, at 640x400 and at 1920x700, and wants their tags a lane apart. It fails with
  either of the other two rules.

## Unreleased: nothing kept that is not needed, and more of Godot 4.8

### Fixed
- **Memory that was never given back while the app ran.** The brain of each mate taken away stayed
  in memory until the app quit, with all it held: its buddy, and after **Reload characters** that
  buddy's old pictures. So did each fishing trip once it was over, with the brain and the buddy of
  the mate that fished. Each was kept by its own connection to the app. The brain's `happened`
  signal was connected to `on_mate_event.bind(brain)`, and a bound argument holds what it is given,
  so the brain held itself; a fishing trip did the same. Godot frees such a connection only with the
  app, so nothing was ever reported as "leaked at exit". Both are now bound through a weak
  reference. In the app, ten rounds of two mates added, one of them fishing, and both taken away
  again used to leave all 20 brains and all 10 trips in memory, with Godot's count of objects
  growing by about 23 a round. Now none is left, and the count stays level.
- **The mate that last did something no longer keeps its brain.** The app remembers that mate, to
  show an achievement's note above it. A mate taken away had often just done something, and its
  brain then stayed until another mate did something. It is a weak reference now.
- **A closed right-click menu is freed.** The menu is built afresh each time it opens, but the
  closed one stayed until the next time: about 130 nodes a mate.
- **A catch in a buddy's hands lets go of what it leant on.** A boot that had come to rest against a
  mate held on to that mate's brain while it was carried. A carried catch never goes back into the
  physics, so it needs none of that.
- **The screen may sleep again.** Unless a project says otherwise, Godot keeps the screen on for as
  long as it runs (`display/window/energy_saving/keep_screen_on`), and with it the computer awake
  (on Windows it asks for that outright). So with buddies on the desktop all day, the screen never
  turned off or locked by itself, and a laptop left alone never went to sleep. Now a computer's own
  settings decide, as for any other program. A phone still keeps the room lit while it is in front,
  as a game or a video does (`keep_screen_on.mobile`).
- **Alt+Enter no longer makes a window full screen.** Godot 4.8 turns this shortcut on for the main
  window by default (GH-39708). On the desktop that is a mate's window, which never takes the
  keyboard. But in a room (`--inside`, and on a Steam Deck) and with `--studio` it is an ordinary
  window, and Alt+Enter made it full screen (on the web, the browser too). It is off now
  (`display/window/size/enable_toggle_fullscreen_shortcut`).
- **Chinese in traditional characters on Android got the Simplified Chinese translation.** Android
  writes the script after the region, with a '#' ("zh_TW_#Hant"), and that went unnoticed. On a Mac,
  simplified characters with the region Hong Kong ("zh-Hans-HK") got English. Now the script decides
  where there is one, and otherwise the region.

### Faster
- **Buddy Studio and the race window are drawn only when something in them changes**
  (`ui/draw_when_changed.gd`), like the mates' windows. Godot draws every window again on each frame
  it draws for any of them. So with Studio open, each new picture of a moving mate drew all of
  Studio again too. Now the window is drawn again when one of its controls draws again, moves,
  changes size, or is shown or hidden, and when it gets input, the focus or the pointer. It is also
  drawn on every frame for half a second after it is shown or changes size (the system may show it,
  or give it that size, a few frames later), and twice a second whatever happens. On Linux it is
  done only where a compositor runs, as it must for see-through mates; without one, Godot draws the
  windows as before. Measured with one mate in a virtual X server, drawn in software (Mesa's
  llvmpipe, 4 cores, two runs each). The new drawing was switched on there as with a compositor: the
  virtual X server has none, so there the app as it ships leaves the windows to Godot. In % of one
  core: Studio open beside a resting mate took 98% to 101%, and now takes 27%. Beside a dancing mate
  it took 256%, and the mate was drawn only 27 to 29 times a second; now it takes 46% to 48%, and
  the mate is drawn 59 to 60 times a second. The race window open beside a dancing mate took 114% to
  120%, and now takes 31% to 33%. With neither open, nothing changed (8.3% to 8.6% resting, 28% to
  29% dancing). A graphics card draws for far less, so the saving there is smaller. But each frame
  of Studio not drawn is also one the system does not have to put on the screen.
- **Smaller drawing buffers.** Godot's 2D renderer keeps buffers for 16,384 drawn items each: three
  to begin with (the graphics card may still be drawing the frames before), and more when windows
  are drawn one after another, as the mates' are. A mate's window draws a few dozen items, so the
  app now asks for 1,024 (`rendering/gl_compatibility/item_buffer_size`). Godot then counts 0.53 MB
  of drawing buffers with one mate instead of 6.43 MB, and 1.56 MB instead of 7.06 MB with Studio
  open. (That is in software; with a graphics card more buffers can be made as windows are drawn one
  after another, so the saving can be larger.) Studio draws more than 1,024 on five of its nine tabs
  (about 1,350 on the Settings page, 1,800 in the help). There the renderer moves on to a second
  buffer, which it keeps for next time; nothing is left undrawn.

### New, with what 4.8 adds
- **The interface language follows the user's whole list.** With no language chosen and none from
  Steam, the app goes through the languages the user reads, best first
  (`OS.get_preferred_locales()`, new in Godot 4.8; Windows and macOS give the whole list, other
  systems only the first). Someone who reads French first and Japanese second now gets Japanese
  rather than English. The Settings page's "Like the computer" follows it.

### Changed
- `docs/STEAM.md` now gives the Mac build's system requirements: macOS 11 on an Intel Mac and macOS
  13 on Apple Silicon. Godot's Mac export has asked for these since 4.7.1 (4.7.0 asked for 10.12 and
  11), so 4.8 changes nothing here.
- The README no longer says click-through may not work under Wayland. On a Wayland desktop the app
  runs through XWayland, where it works. (Godot 4.8 added it for native Wayland too, GH-123907, but
  there a window can neither place itself nor stay on top.)
- The Godot 4.8 entry below said very fast mice on Windows were smooth thanks to 4.8 (GH-109639).
  That fix came with 4.7.2; 4.8 adds smaller ones on top of it. The entry now says so.

### Checked
- On Godot 4.8 RC 1: the 1550 headless checks (12 new), the desktop tour (141, 19 new), the
  command-line check (60) and the quit check (5 of 5 rounds) pass, and none prints "leaked at exit".
- The new headless checks: a removed mate's brain, an ended fishing trip and a carried catch are let
  go of; the three settings; the user's list of languages; and the Chinese scripts.
- The tour now checks that a closed menu, a game of hide and seek, a fishing trip and the brains of
  mates taken away are freed while the app runs. It checks that what the mate moved into the main
  window does still counts towards the achievements. It counts the frames Studio's window and the
  race's are drawn in while a mate dances: none of about 120 each, as the tour puts their
  twice-a-second drawing off (the app as it ships draws them in about 4 of 120). And it checks that
  what they show reaches the screen: as soon as they open, and each of Studio's tabs.
- Two rounds of independent review, with a skeptic re-checking each finding. The first found that a
  window drawn only once as it opened could reach the screen half drawn on X11, until its next
  drawing; now it is drawn on every frame for half a second after it is shown or changes size. It
  also found the mate that last did something and a carried catch keeping brains, Android's way of
  writing Chinese scripts, and weak spots in the new checks. The second found that the tour's screen
  checks looked before the window was drawn (now they catch a half-drawn window), and mistakes in
  this entry.
- Measured on a 4-core machine drawing in software; Windows and macOS not tried here.

### Looked at, and not used (or not yet)
- **V-Sync off.** Godot's OpenGL renderer swaps each window it drew, one after another. With V-Sync,
  some drivers wait for the screen at each swap, so several mates drawn in one frame could each wait
  their turn. The app paces itself, so it could do without V-Sync. But a virtual screen has no
  V-Sync to measure, and it would change how one mate's movement lines up with the screen. Worth
  trying on a real PC with several mates dancing.
- **Drawing straight into each window** (`viewport_set_render_direct_to_screen`): about a quarter
  less CPU where drawing is done in software, and one picture less in memory for each window. But it
  is untried on Windows and macOS, and the checks read the windows' pictures, which it does not
  allow.
- **Loading a buddy in the background.** Switching buddy, adding a mate or reloading the buddies
  freezes every mate for 0.2 to 0.8 s while the buddy's first animation is read. Worth doing, but a
  larger change than this.
- **Fewer mipmap levels:** up to two thirds less picture memory for the largest buddies on a 100%
  screen (none on a 200% one). But the pictures would have to be read again when a mate grows.

### Known, in Godot
- **Linux (X11, and XWayland): Godot's event thread wakes about 1,000 times a second, even when
  nothing happens**, since Godot 4.6 (GH-113537, a fix for slow input). In a virtual X server here,
  that thread took between 2% and 4% of one core while a buddy napped, about as much as the app's
  own main thread. A project cannot change it.
- **Windows with Intel HD Graphics** (Gen 7 to 9.5, common in 2015 to 2018 laptops): since Godot 4.5
  and 4.6 these draw through ANGLE (Direct3D 11) instead of OpenGL. Whether the see-through windows
  stay see-through there has not been checked.

## Unreleased: the whole app checked again, and the toys drawn for less

### Faster
- **With a bed or a trampoline out, the app does about half as much of its own work.** Once a toy is
  all there (full size, not fading in or out), the parts of it that do not change are made once for
  the height the mate is drawn at, and kept: the whole bed (40 shapes), and 28 of the trampoline's
  30, all but its mat and the ring on it, which give under each landing. Each frame copies them to
  where the toy stands instead of working them out again (`ShapeBatch.add_batch`). The copies are
  exactly the shapes worked out afresh, and a new check compares them. Each buddy and size has its
  own height; up to 16 heights are kept at once, about 120 KB each, so even a crowd of different
  buddies with toys out keeps them all, and past that the height kept longest goes first. Without
  drawing (`--headless`, the app's own work), Kori asleep in bed took 3.2% of one core and now takes
  1.5% (asleep with no bed: 1.3%), and bouncing on the trampoline took 8.6% and now takes 4.9%
  (dancing: 5.3%). On the screen, drawn in software, it took 16.1% in bed and now takes 14.7%, and
  36.9% bouncing and now 33.2%: what is left is the drawing itself, which a graphics card does for
  far less.

### Checked
- Everything again, on Godot 4.8 RC 1, with the change above, the fixes below and main brought in
  (the Lightbulb): the 1538 headless checks (3 new: 1 for the toys' kept parts, 2 for the fixes
  below), the desktop tour (122), the command-line check (60, 4 new) and the quit check (3 of 3
  rounds, with seventeen buddies) pass, and none of them prints "leaked at exit". Before main was
  brought in, the app was also started 13 more ways than the command-line check starts it:
  `--race`, `--dance`, `--nap` and `--fish`, then the first three and `--studio` inside a room,
  Remix with `--dance`, and Remix, Lark, Rowan and Twiga with `--fish-soon`. Each quit with
  nothing left behind and no error, and Remix, Lark, Rowan and Twiga each landed a catch.
- The CPU and the memory below were measured before main was brought in, with sixteen buddies.
- CPU, with `tools/perf/measure_cpu.py` on a 4-core machine drawing in software (Mesa's llvmpipe
  under Xvfb), the best of 3 runs of 20 seconds, in % of one core, with what older entries measured
  in brackets: Kori standing about 8.2% (7.3% to 8.0%), Lark 9.0%, Remix 11.4% (11.5% to 11.7%),
  three buddies 19.7% (18.0% to 20.3%), Kori asleep 9.1% (8.2% to 8.3%), Kori dancing 28.6% (23.6%
  for one dancing buddy when the race came in), Remix dancing 48.2%, Kori fishing 16.2% (14.3% to
  15.2%), Remix fishing 24.2% (24.4% to 25.2%), Kori fishing with bites ten times as soon 41.1%
  (42.4% since the buddy fetches its catch), Kori hiding 7.5% (7.5%), Kori and Remix playing hide
  and seek 33.5% (31.1%), three racing 41.9% (44.8%), and Kori as installed, walking and dancing by
  itself, 11.9%. Most are within about a tenth of the older figures, some above and some below. Kori
  dancing is about a fifth above, so it was measured again on the code of the day the race came in,
  on this machine, in runs taken turn about with today's: 28.2% and 29.7% then, against 28.8% and
  30.9% now. The difference is the machine, not the code. Without drawing (best of 2): Kori standing
  1.8%, dancing 5.3% and asleep 1.3%.
- The toys had not been measured before. A script kept Kori at each one for 20 seconds (best of 3,
  same machine): in bed 14.7% (16.1% before the change above), bouncing 33.2% (36.9%), and poked
  with the stick over and over 25.5%, against 8.2% standing and 9.4% asleep with no bed in the same
  script.
- Memory, over ten minutes: three mates went through everything six times over (the dance party,
  the trampoline, the bed, the stick, fishing, a race run to the end, hide and seek, a fourth mate
  added and taken off again, a buddy switched to another and back again the next time, and Buddy
  Studio opened and closed). Godot's own count of its memory went from 142 MB to 187 MB by the
  third time round, then stayed between 145 and 151 MB for the last three, most likely as other
  buddies' pictures were let go of. From the second time round its objects stayed between 2,828
  and 2,970 (2,805 after the first), its nodes at 21 and its resources at 112, with no node left
  outside the tree, and it quit with nothing left behind. The memory the system counts for it went
  from 569 MB to 1,000 MB in the first time round, rose more slowly to 1,154 MB by the fifth, and
  did not move in the sixth.
- `tools/benchmark.gd`'s own soak (`BENCH_SOAK=1`) ran for nine minutes, with four mates each
  switched to the next buddy every 15 seconds, so that each went round every buddy twice. Once
  every buddy had been loaded (a buddy is kept once loaded, though its pictures are let go of),
  its objects went up and down between 3,750 and 4,240 without climbing, its pictures' memory
  between 200 and 400 MB, and its resources stayed at 96. The memory the system counts for it rose
  from 762 MB at 15 seconds to 1,424 MB at seven minutes, then barely moved over the last two
  minutes (to 1,433 MB), most likely because what is freed inside the app is not all handed back
  to the system straight away.

## Unreleased: nothing left behind at exit

### Fixed
- **Nothing is left behind when a job run from the command line quits, nor when Buddy Studio or one
  of its tools, started on its own, is closed.** `--check-character` with a buddy's name rather than
  its folder (`--check-character kori`), or with a folder that is not there, `--list-characters`,
  and `--export` and `--ai-prompt` with a buddy's name all look buddies up, and that asks Steam for
  the Workshop's buddies too. A job never starts Steam, so asking made a switched-off one: a node
  that nothing held and nothing freed, so Godot ended each of these jobs with "1 ObjectDB instance
  was leaked at exit". Buddy Studio, the character preview and the animation editor started on their
  own (as `docs/EXTENDING.md` starts Buddy Studio: `godot --path . res://tools/buddy_studio.tscn`)
  left the same behind, and so did `tools/showcase.gd`, and `--help` in a build that makes fishing,
  the race or hide and seek wait for a Steam DLC. Now a switched-off Steam is let go of as the
  program ends, however it was started (`SteamService.current()` sees to it, with
  `SteamService.let_go()`). It had been like this for a long while. CI did not see it: its
  command-line check ran all of these jobs except Kori by name, but did not look for the warning,
  and it never started the tools on their own.
- **A window freed in the same frame it was shown in leaves nothing behind.** The node that keeps
  a window at its screen's scale (`StudioUI.ScaleFollower`) is only put on the window at the end
  of the frame it is made in, as the app's own window may still be being set up then. A window
  freed before that never got it, and nothing else freed it. The headless checks did just that
  with the race's window: they open it, close it and free the app holding it straight away. That
  is why they have ended with the same warning since the race came in. Now, if the window has
  gone by the end of the frame, the follower is freed then instead.

### Changed
- **CI now fails the headless checks and the command-line check on anything left behind at exit**,
  as it already did for the desktop tour and the quit check. The "Run the tests" step looks for
  "leaked at exit" and "still in use at exit" in what the checks print. Unlike the tour's step, it
  does not look for "SCRIPT ERROR": a few checks cause one on purpose, and the checks count any
  other themselves. `tests/desktop/command_line_check.sh` now fails any option whose output has one
  of those lines, as it already did when it started the app. It also checks a buddy given by name
  (`--check-character kori`), and starts Buddy Studio, the character preview and the animation
  editor on their own.

### Checked
- `--verbose` said only that a plain `Node` outside the tree was left behind. Listing the nodes
  outside the tree as the headless checks ended showed which (a `ScaleFollower` with no window).
  Following `--check-character kori` through the code, and listing those nodes in Buddy Studio and
  its two tools started on their own, showed the switched-off Steam.
- New checks: 2 in the headless checks (a window freed in the frame it was shown in takes its
  follower with it; and a switched-off Steam is let go of as the program ends, or sooner when
  asked, while one with a parent is not), and 4 in the command-line check (Kori by name, and the
  three tools on their own). Every check passes, and none prints "leaked at exit": the counts are
  in the entry above.
- With the code as it was before, the new "Run the tests" step fails on the warning; the
  command-line check fails 9 options (`--list-characters`, Kori by name, the missing folder, the
  five exports and `--ai-prompt`); and each of the three tools on its own ends with the warning.

## Unreleased: the Lightbulb

### New
- **The Lightbulb**, a new buddy: a little glass bulb on a silver screw base with a coiled
  filament glowing inside, drawn entirely by its own script
  (`characters/lightbulb/_source/make_frames.py`, which grew out of Ember's: the same glow, springs
  and face). It glows with a faint hum, blinks, and now and then flickers off and on with a little
  zap and looks up at itself in surprise; it waddles, sits, naps dimmed down to a faint orange
  glow, and flickers nervously when it is carried. Its glow pulses on every beat of the built-in
  moves (**Glow Bop**), and it has three dances of its own: **Bright Idea** (4 beats), **Flicker**
  (4 beats) and **Disco Glow** (8 beats, running through the rainbow with spots of coloured light).
  It is an original character, designed in code with no picture to start from. Pick it under
  **Character**, or start with `-- --character lightbulb`.
- It does everything the other buddies do today: it **fishes**, with two clips of its own
  (`fish_hold`, waiting for a bite with the rod held out beside its base, and `fish_reel`, leaning
  back and tugging, its light flaring with each pull), whose `grip` is where the app draws the
  rod; its `mouth` says where a treat is held, and `faces` keeps the raised rod clear of its face.
  It has a break reminder of its own, in every language ("Bright idea: switch off for a minute!").

### How
- The Lightbulb was drawn on an older branch and is brought up to date here: its script now has
  Ember's way of putting the right hand exactly on the rod's grip, samples a 15-frames-a-second
  clip evenly, and keeps `mouth` and `faces` from `character.json` when it rebuilds. Rebuilding
  draws the ten clips it had before exactly as they were.
- The About page, the getting-started help, the README, `docs/AI_DISCLOSURE.md` and
  `docs/MAKING_CHARACTERS.md` name it; the tests, the desktop tour and the command-line check
  cover it; and the video tour (`docs/tutorial.mp4`, `docs/buddies.gif`) shows seventeen
  buddies, the Lightbulb dancing Disco Glow in the second group.

## Unreleased: toys, and a carrot

### New
- **A carrot.** **Give a treat** has a fourth treat, a carrot, held slanting at the mouth and
  eaten in three crunchy bites with orange crumbs. A middle-click can give it too, and
  *A Bit of Everything* now asks for all four treats.
- **Poke with a stick.** In a buddy's menu: a stick (with a twig and a leaf) comes in from one
  side and pokes it in the ribs three times. Each poke is a click's poke: the buddy hops and leans
  away, a sleeping one wakes up, and with moods on enough pokes make it dizzy.
- **Go to bed.** A bed springs up right where the buddy stands, with a wooden headboard, a pillow
  and a patchwork quilt. The buddy hops in and sleeps sitting up under the quilt, a minute and a
  half to two and a half minutes, unless it is woken: a click, a treat, a dance, or picking it up.
  Then it hops out and the bed folds away. Petting it, it sleeps on, content.
- **Bounce on the trampoline.** A trampoline springs up under the buddy, which hops on and bounces
  7 to 10 times, higher and higher, the mat giving under each landing as far as it fell from, and
  now and then a somersault. A click (or the stick) while it bounces makes the next bounce the
  biggest, with a somersault. Then it hops off and the trampoline folds away.
- Each toy is a feature of its own (`stick`, `bed`, `trampoline` in `config/buddy_config.json`), on
  a new **Toys** card in *Settings* where each can be switched off; switching one off while it is
  out puts it away. The help tells of each one only in a build that has it.

### How
- The toys are drawn in code (`ui/toy_art.gd`) in the buddy's own window, behind it and in front of
  it (the quilt over its lap, the front of the trampoline's frame round its feet), so they need no
  windows of their own, take no clicks and work inside a room (a phone) as on the desktop. The
  buddy's window is already wide enough for them and tall enough for the bounces. Bouncing is a
  state of the buddy's brain (`MateBrain.State.BOUNCE`); the bed is its sleep, raised onto the
  mattress. While a toy springs up, folds away or bounces the app draws every frame; a buddy asleep
  in bed rests like any sleeping buddy. Other buddies keep off a buddy's bed or trampoline.

## Unreleased: the boot and the coin, with no black left round them

### Fixed
- **The old boot and the coin are cut out cleanly.** Their pictures came on a black background,
  and some of it was left: the boot's edge was made partly of the black around it (a thin dark
  line round the toe, the cuff and the sole on a light desktop), the coin's rim a little too,
  and every pixel that cannot be seen kept a dark colour, which the app's smaller copies of the
  pictures (its mipmaps, used when a catch is drawn small) mix into the edge. Now each edge has
  the catch's own colour, carried out from just inside it, and so does every pixel round it
  that cannot be seen, kept exactly in the file. The pond gets the same around its bank. How
  see-through each pixel is did not change, so the boot's outline for the physics is the same.
  `art/fishing/_source/make_fishing.py` makes the pictures again, and its README says how.

### Checked
- On the boot, the soft pixels at its edge are now as bright as the boot (82 on average, out of
  255, against 24 before, when a tenth of them were black), and so are those round it that cannot
  be seen (66, against 36); the coin's rim keeps its own copper (its edge 80, against 78). The
  boot's outline and its width over its height came out the same, and the 1425 headless checks
  pass.

## Unreleased: fishing

### New
- **Fishing.** Right-click a buddy > **Go fishing**. A pond appears on the floor beside it, on the
  side with room (a buddy with no room on either side first walks to where there is), and it
  casts its line. Fishing takes patience: the float bobs, ripples spread, and now and then
  something nibbles, but a real bite takes between 20 seconds and a minute to come. Then the float
  goes right under, a "!" pops up, and the buddy leans back and reels in, its rod bent, while its
  catch comes through the water to the bank. Out comes an old boot or a coin, flicked onto the
  bank, and the buddy goes to get it (below). It fishes on until **Stop fishing** in the menu, or
  until something else takes it away (picked up, the dance party...): the rod goes and the pond
  dries up.
- **It fetches its catch.** Once the catch has come to rest on the bank (or after 2.5 seconds), the
  buddy puts its rod down and walks over to it. It stops just short of it, so as not to knock it,
  bends down and lifts it into its hands, where it hangs below them. A coin makes it cheer, and a
  boot makes it shake its head, with the catch held up in front of it. Then the catch vanishes in a
  sparkle, and the buddy walks back to its spot, faces the pond, takes up its rod and casts again.
  If a boot is kicked along as it goes, it goes after it; if one is kicked up into the air, it waits
  for it to come down. One that stays put within its reach without ever settling (wedged between a
  wall and the buddy, say) it picks up as it is. If the player picks up a coin first, it turns back
  at once. It never wades into its pond, nor another buddy's: a catch out on the water it picks up
  from the bank if it can reach it. It leaves a catch lying if it cannot reach it from the bank, if
  it lies further from where it fishes than 4 of the buddy's heights, or if it is on another screen.
  Another mate in its way (one not fishing or playing): it stops, waits a moment, facing its catch,
  and tries again, twice, then goes back to fish. On its way back it waits up to 10 seconds, facing
  its spot, for a mate standing in its way to move, then stops fishing; meanwhile the other mates
  keep off its spot. Inside a room it fetches its catches as on the desktop. All the while it is
  still fishing: a pat gives hearts, a break reminder a hop, and it takes no treat. Stopped from the
  menu on the way, it stops where it is, with no rod in its hands; picked up, it stops fishing.
  Either way it leaves its catch where it lies, and one in its hands vanishes where it is, as it
  would have. On the desktop the catch's own window hides while the buddy holds it, and from that
  same frame the buddy's window draws it, in front of the buddy.
- **A boot with some weight to it.** A catch lands on the bank as a small solid body: it tumbles,
  bounces and slides to a stop, slides off a buddy's head, and knocks into buddies (they feel the
  bump) and into other catches. A boot's weight is low in its heel, so it comes to rest on its
  sole or on its side, not on its head. A coin spins as it flies, then rolls along on its edge
  until it stops. One that falls into a gap between a buddy and the screen's edge stays wedged
  there until the buddy moves. Click a boot to kick it about, and click a coin to pick it up (it
  sparkles and goes). Whatever lies still for 45 seconds fades away, and past 8 the oldest goes
  first.
- **Every buddy can fish**, all 16 that ship. Each picture buddy has two new animations, made from
  its own pictures by its `_source/make_frames.py` with the shared tools added before:
  **fish_hold** (rod in hand, breathing) and **fish_reel** (reeling in). Remix the DJ, drawn in
  code, holds the rod in its own drawn arm. The rod, the line and the float are drawn in code, in
  the buddy's hand: each clip says where the hand is with a new, optional `grip` key in
  `character.json` (see `docs/MAKING_CHARACTERS.md`). Held up high (to land a catch, while it
  watches the catch come to rest, as it takes the rod up again and casts), the rod never goes
  steeper than the angle that keeps it clear of the buddy's face, so one with its hands under its
  chin (Biscuit, Hana, Twiga...) holds it lower. A second optional key, `faces`, says where the face
  is in each fishing clip; without it, the face is taken to be round the `mouth`. A buddy without
  these clips (one made by a user) fishes too: it stands as usual, with its rod propped on a forked
  stick.
- **Putting things away to fish.** Twiga, Lark and Rowan each hold something in their picture, and
  now put it away before they take up the rod, and take it out again when they stop, with three new
  animations each, made by their `_source/make_frames.py`. Twiga looks up and flicks her twig back
  past her chin: its leaves show for a moment between her ossicones, then sink out of sight behind
  her head, and she winks. Lark plays a last strum, and the lute twists and shrinks into Lark's
  hands in a burst of sparks and notes. Rowan flicks his sword up, spinning, over his hood, and it
  drops into a scabbard on his back, under his cape; he then fishes with the rod in his free hand,
  the other at his side. Twiga and Rowan take theirs out again the same way, the other way round;
  Lark's lute grows back out of Lark's hands in a burst of sparks, and Lark strums it once. In
  between they walk to their catch and back with their hands free, and nothing of what they put away
  shows while they fish. Sent fishing part way through its idle animation, a buddy finishes it first
  if that takes 5.5 seconds or less, so as to go into putting its thing away without a jump. For
  anyone making a buddy: `fish_stow` (played once as it sets up, before the rod is drawn),
  `fish_unstow` (played once as it packs up) and `fish_walk` (walking with the thing put away),
  described in `docs/MAKING_CHARACTERS.md`. The app plays the first two once through even without
  `"loop": false`. **Check characters** says which of the three a buddy is missing, and that a
  `fish_walk` with no `fish_stow` is never shown. (Clips named `fish_stow`, `fish_unstow` or
  `fish_walk` were dances before: they are not now.) `tools/chibi_art.py`'s `build_pack(once=...)`
  builds clips played once.
- **On the desktop**, each pond has a see-through window of its own beside its buddy's window,
  never over it. The parts of the rod and the line that reach past the buddy's window are drawn in
  the pond's window, at exactly the same place, so they meet without a seam, whichever window the
  system puts on top. Clicks go through the pond's window to whatever is behind it. Each catch
  lying about has a small window of its own. On a phone, on the web and with `--inside`, the pond
  and the catches are drawn in the room, under the buddies, and the pond leaves a bank in front
  of the buddy for its catch to land on, so that it can fetch it there.
- **Light on the CPU.** While a buddy waits for a bite, what is drawn changes 8 times a second,
  and the app stays at its resting frame rate. Only casting, reeling in and a catch on the move
  make it draw faster. A catch at rest is not drawn again.
- **The pond, the boot and the coin** are cut out of three AI-generated pictures the owner supplied
  (see `docs/AI_DISCLOSURE.md`), by `art/fishing/_source/make_fishing.py`: the pond and the boot
  cleaned up and given soft edges, and the coin turned into 16 frames of a coin spinning round.
- **A feature**, `fishing` (`app/features.gd`), with a switch on the Settings page's **Games**
  card. Switched off there, the rods go and the boots and coins lying about fade away at once. A
  build that leaves it out has no trace of it: no menu item, no Settings row, no help text, no
  achievement and no `--fish` in `--help`.
- **Four achievements**: Gone Fishing (send a buddy fishing), Old Boot, Lucky Coin and Patient
  Angler (catch 10 things), in English, Simplified Chinese and Japanese, with Steam icons made from
  the boot and the coin. When one catch unlocks two at once (the tenth, and the first coin), they
  are told one after the other.
- **`--fish`** on the command line sends the first mate fishing, and **`--fish-soon`** does too,
  with bites coming ten times as soon, for a quick look (nothing then counts towards an
  achievement). With `--fish` the first bite takes a minute, so that a measurement of a buddy
  waiting for a bite never takes in a reel-in. `tools/perf/measure_cpu.py` has three new
  scenarios with them, `kori-fish`, `remix-fish` and `kori-fish-soon`, and measures `kori-fish`
  by default, as CI does for the release build.

### Changed
- A buddy that is fishing keeps fishing when it is petted (hearts) or clicked (it hops), and takes
  no treat (its hands are full). Picking it up, or the dance party, puts its rod away. It stands
  its ground: other mates walking along the floor turn round at the edge of its pond, or at its
  back. Mates in a game of hide and seek, and another buddy on its way to fish further along, walk
  past it and across its pond, as players pass each other, so that nothing holds them up.
- `--help` lists only the options of the features the build has: a build without hide and seek,
  fishing or the inbox folder no longer lists `--hide-and-seek`, `--fish` or `--import-inbox`,
  which do nothing there.
- The About page's *Made with AI*, and the README's, also tell where the bushes of hide and seek
  come from, and the pond, the boot and the coin, in a build that has them.
- A click on a bush (hide and seek) or on a catch in front of a buddy now goes by where the click
  was. It went by where the pointer was last seen, which is looked up once a frame, and at the
  resting frame rate that can be some way off.
- The help (*Using your buddy*, *The right-click menu*, *Settings*, *The command line*), the
  README, `docs/CUSTOMIZING.md`, `docs/MAKING_CHARACTERS.md`, `docs/STEAM.md` and
  `docs/AI_DISCLOSURE.md` tell of fishing. The new labels are in Simplified Chinese and Japanese
  too, written with an AI model like the rest of those translations.
- The desktop tour closes the right-click menus it opens, after the first, by itself rather than
  with Escape, and checks that they closed. The mates' windows never take the keyboard, so on an
  X server with no window manager the key went to whatever window was under the pointer, and now
  and then a menu stayed open and took the next click. And it moves the pointer away before it
  checks that the app is back to its resting frame rate after hide and seek: while the pointer is
  near a mate the app draws every frame, so that check failed now and then, when the mate came out
  of its bush under the pointer. And it starts the dance party only once no mate is in the middle of
  an action, which a mate finishes before it joins in: now and then one was, and the party check
  failed.

- **With the mates' race and Mochi.** Fishing was made before the race and Mochi came in, and
  is brought together with them: the race and fishing are both on the Settings page's Games card
  and in a mate's menu (Race the mates..., then Go fishing or Stop fishing, then hide and seek);
  `--race`, like `--fish`, is listed by `--help` only when the build has it; and the checks that
  every feature's words leave the help with it, and that a build without the games has no Games
  card, count the race too.
- **Mochi fishes too**, with its own `fish_hold` and `fish_reel`: its right front paw held up and
  out beside its head, the palm curled round the rod, so the rod goes up and away from its face;
  waiting, it breathes, its head tipped towards the float, blinks and sweeps its tail; reeling
  in, it leans back with its eyes screwed shut and its ears back, and tugs. The paw stays on the
  rod in every frame whatever the body does (`holding()` in its script). Built from its picture
  like the rest of it; the other ten clips are the same files as before.

### Checked
- On Godot 4.8 RC 1: the 1380 headless checks (128 new: every picture buddy's
  fishing clips and grips, and the rod in its hand, mirrored when it turns, bent while it reels in
  without a jump, or propped on a stick for a buddy with no grip; where the pond goes, walking to a
  place with room first, past another buddy fishing, and no pond where there is no room; a whole
  session, from the cast through the long wait (the bite coming when it was meant to), the
  nibbles, the bite and the reeling in to the catch on the bank; only boots and coins; what a
  click, a pat, a treat, a break reminder, picking it up, a game of hide and seek or another mate
  walking that way does to a buddy that fishes; boots and coins falling, bouncing, resting,
  rolling, kept in and wedged by the screen's edge, knocking into a mate's head and pushed along by
  a mate, never through the thinnest one, kicked, picked up and fading; the menu, the windows, the
  frame rate, the clicks that go through them on Windows, the achievements and their notes, and a
  click on a catch in front of a mate in the app; a phone-sized room; `--fish`, `--fish-soon` and
  `--help`; and a player who switched fishing off, or a build without it, with no trace of it),
  the desktop tour (105: 14 new, which go fishing in the real app, land a catch, and kick the boot
  or pick up the coin with a real click; it passed 10 runs in a row after the two changes to it
  above), the command-line check (54: 4 new, the app started with `--fish-soon` on the desktop and
  inside a room, landing a catch and quitting cleanly) and the quit check (5 of 5 rounds). The
  fishing checks pass too with a player's own progress saved where the app keeps it, and leave it
  as it was.
- Brought together with the race and Mochi, on Godot 4.8 RC 1: the 1425 headless checks (Mochi's
  twelve clips and its grips among them), the desktop tour (105), the command-line check (55) and
  the quit check (5 of 5 rounds, with sixteen buddies) pass; `--check-character mochi` says
  "Everything looks good", with the hand on the rod in both fishing clips; and Mochi, started
  with `--fish-soon` in the real app, casts, reels in and lands a boot and then coins, with no
  script error.
- An independent review in five parts (a fishing session from start to end, the physics of the
  boots and the coins, how it is drawn and its windows, the buddies' clips and the tools for them,
  and the whole as a player and a game maker see it) found 53 things, from bugs to wording. Each
  was put right. A second reviewer then checked every fix against the code, and found a dozen
  more small things, put right as well. Each new check was tried against its bug put back, and
  failed then.
- The app, with a look at screenshots of whole sessions, the windows put together as a compositor
  would: Kori, Remix, Ember, Scarecrow, Hana, Biscuit (with its pond on the left), Sherlock and
  Frankie, from the cast to a catch lying on the bank and a boot kicked.
- CPU, measured with `tools/perf/measure_cpu.py` on this Linux machine (4 cores, drawing in
  software with Mesa's llvmpipe under Xvfb; the best of 3 runs of 20 s), before and after: a
  buddy standing about uses what it did (Kori 8.0% and 7.7% of one core, Remix 11.5% and 11.5%,
  three buddies 18.3% and 18.9%). Fishing, while it waits for a bite: Kori 15.2% and Remix 25.2%
  (Remix's pond window is drawn again as it breathes, to keep its rod whole at the seam). With
  bites ten times as soon, so reeling in and landing most of the time: 52.9%. Without a screen,
  so only the app's own work: Kori standing 1.7% both times, and fishing 2.6%. What fishing costs
  is in the drawing, which a real graphics card does far more cheaply than this software.
- The buddy fetching its catch and putting things away, on Godot 4.8 RC 1, with main brought in (the
  race, Mochi, and the boot and the coin cut out cleanly): the 1489 headless checks pass (71 new or
  made stricter). In them the buddy fetches a catch once it has come to rest, without knocking it,
  and goes after one kicked along, one kicked back up and one wedged; it turns back from one the
  player picks up first, and leaves one too far off, or out of its reach on a pond. A mate asleep is
  in its way, or one on its spot, or another buddy's pond; it is patted, given a treat or reminded
  to take a break on its way; and it is stopped, picked up or taken for a game at each step. The
  checks also see that the catch is drawn in the right window from the right frame, takes no clicks
  in the buddy's hands and has the hole for clicks on Windows kept clear of it; that a pond in a
  room leaves a bank, where the catches are fetched; that the put-away clips play once, in order,
  from the right frames, whatever stops them; that the rod held up stays clear of every picture
  buddy's face; and that Check characters gives its new tips. The desktop tour (112: 7 new, in which
  a mate fetches its catch in the real app, and its window draws the catch in its hands while the
  catch's own window hides), the command-line check (55) and the quit check (5 of 5 rounds) pass
  too, and Check characters says "Everything looks good" for Twiga, Lark, Rowan and Mochi.
- An independent review of the new code, in four parts (putting things away; fetching; how it is
  drawn, and its windows; the checks and the docs), found 42 things. Two a player would have seen go
  wrong: a pat as the buddy walked to its catch ended its fishing, and a buddy stopped with its rod
  put down had it back in its hands for a moment as it packed up. Each was put right. A second
  reviewer then checked every fix against the code, and found 16 more small things, put right as
  well. Each new check was tried against its bug put back, and failed then; the few bugs that got
  past the checks at first got checks of their own.
- Twiga's, Lark's and Rowan's new clips were each looked at by two fresh reviewers, one against what
  the app does with them and one by eye. What they found was put right, and a third reviewer looked
  again. In the real app, in screenshots, each of the three puts its thing away, fishes, lands a
  catch, fetches it and takes its thing out again, with the rod clear of its face.
- CPU, measured as before, on main and on this branch: Kori standing about, 7.3% and 7.6% of one
  core; Kori fishing, waiting for a bite, 14.3% and 15.2%; Remix fishing, 25.2% and 24.4%. With
  bites ten times as soon, so landing and now fetching most of the time, it is less: 47.0% and
  42.4%, as walking to a catch costs less than reeling one in.

## Unreleased: Mochi

### New
- **Mochi**, a calico cat: a big round cream head with a brown patch over one ear and a tan
  patch over the other, pointed ears with pink insides, huge glossy brown eyes, a little pink
  nose and a "w" of a mouth, pink blushes, a lavender knitted scarf with its end hanging from a
  knot, front paws on a round tummy, and hind paws held out in front of it with pink toe beans.
  It sits and breathes, flicks an ear, kneads with its front paws, tips its head with an ear
  cocked and gives a slow blink; now and then its tail swings out from behind it and swishes. It
  waddles about with its tail up; washes when it rests (it licks a paw and wipes its face with
  it); and naps sunk into its scarf. It holds both paws up through every built-in move (**Paws
  Up**) and has three dances of its own: **Lucky Cat** (it beckons on every beat like the lucky
  cats in shop windows, a gold coin in its other paw and more tumbling round it, winks, and holds
  both paws up at the end) and **Meow Song** (it sways and sings "me-ow!", notes floating up, with
  a big finish), four seconds each, and **Yarn Ball** (six seconds: a ball of the yarn its scarf
  was knitted from rolls in, and it wiggles its bottom, pounces, bats the ball up, swats it away
  and hops back, pleased). Its break reminder is its own: "Paws for a moment!". Pick it under
  **Character**, or start with `-- --character mochi`.
- It is a **picture puppet**, like Biscuit, Twiga, Kibo and Hana: made from one picture
  supplied by the author (`characters/mochi/_source/reference.webp`, made with an AI image
  generator) by `characters/mochi/_source/make_frames.py` with `tools/puppet_art.py`. The script
  takes the picture off its white paper (the unbroken dark line round Mochi stops the flood; the
  pockets of paper between the strands of the scarf's fringe go too), cuts it into parts (head,
  ears, the scarf's band and its hanging end, body, front paws, hind paws), paints in what each
  part covered, and moves, turns and bends the parts. Sitting still, Mochi is the picture:
  inside the figure no pixel of the first idle frame differs from it by more than 1 of 255, and
  its edge is the same to 0.002 (`make_frames.py --check`). What the picture does not have is
  painted by the script: eyelids, an open mouth, a tail (behind Mochi in its picture, so it
  swings out from behind the body and back), front paws held up high (a painted forearm, with the
  sole of a hind paw, made smaller, for its palm), and its props. It takes about 124 MB with every
  animation loaded (21 MB sitting about) and 7.4 MB on disk, and rebuilds to the same files.
- **It plays, races and eats like the others.** With hide and seek, petting, treats and the
  mates' race (below), Mochi hides behind the bushes and sneaks from one to the next, alone or
  with a mate; runs round the race track on its waddle; and can be petted and given treats. Its
  `character.json` says where its mouth is, `"mouth": [0, 0.57]` (the "w" under its nose in its
  picture), so a treat is held there while it eats; its script keeps that when it rebuilds the
  pack, and the pack still builds to the same files with today's tools. It meets up and dances
  with the other mates, and its plain dance, Paws Up, can be its break reminder.

### Changed
- The README, the About page (in all three languages), the help, the guides and the AI
  disclosure name Mochi: it is the tenth buddy made from an AI-generated picture, and its
  picture is in the repository. `docs/MAKING_CHARACTERS.md` points to its script for a round
  animal facing us, and for giving a puppet what its picture does not have.
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again and show all sixteen buddies, eight at a time: Mochi is
  new in them, and beckons in Lucky Cat in the round of the buddies' own dances (Kibo moves to
  the first eight, so that each row has eight). Still 81 s.

### Fixed
- **Hana takes a treat with her mouth**, not her nose: her `character.json` now says where her
  mouth is, as every other picture buddy's does, and a new check sees that each one that comes
  with the app says so.
- **The desktop tour no longer fails now and then** on "the app draws 30 frames a second again"
  after hide and seek. The pointer was left on a bush, and when the mate had been hiding there it
  came out right under it, which rightly keeps the full frame rate. The tour now moves the pointer
  away first, as it does before its first frame-rate check, and says what keeps the app busy if
  the check fails.

### Checked
- On Godot 4.8 RC 1, with everything below merged in: the 1283 headless checks (1264 without
  Mochi: 11 of them are Mochi's own, its mouth among them, 5 its turns in the simulated life,
  and 1 its break reminder and Paws Up; 2 more are Hana's mouth; it also takes its turn in the
  library, the every-buddy collisions, break reminders, petting and treats, hide and seek and
  the race), the command-line
  check, where `--check-character` says "Everything looks good" for it (51), the desktop tour
  (91) and the quit check (3 of 3 rounds, with sixteen buddies). Built again with today's
  `tools/puppet_art.py` and `tools/chibi_art.py`, its pack is the same file for file, and
  `make_frames.py --check` gives the same numbers.
- The app, with screenshots: Mochi, Hana, Twiga and Kori as mates meeting up and dancing for a
  minute; Mochi hiding on its own and found with real clicks on the bushes, and playing hide and
  seek with Hana, each finding the other; Mochi racing Hana, Twiga and Kori over three laps; and
  Mochi petted with real strokes of the mouse, fed with a middle-click (the cupcake at its mouth)
  and poked until dizzy, with no script error.

## Unreleased: the mates' race

### New
- **A race.** Right-click a buddy > **Race the mates...** opens a window with an oval race track
  seen from above, zoomed right out: two straights and two round ends, red and white kerbs, lane
  lines and a chequered start line. A card lists every buddy on the desktop, each with a tick,
  and the laps (1, 3 or 5). **Start the race**: a countdown, then they run round the track, each in
  a lane of its own, the standings and the lap at the top. Each runs at a pace of its own, puts
  on a spurt now and then, and may find a burst on the last lap, so the order changes as they go.
  The finishers stop just past the line in their places, the results show who came where, and
  the winner says so on the desktop. **Race again** brings the card back.
- **The buddies run on foot**, each with its own walking animation, sped up (a buddy drawn in
  code swings its arms and legs as it does walking on the desktop). Every buddy that ships can
  race, with no new art. The buddies on the desktop stand and watch while their race is on.
- **Light on the computer.** The track is drawn once, and again only when the window changes
  size. Only the runners are drawn again, and only while the race is on, at most 30 times a
  second; once it is over nothing is drawn and nothing is worked out from frame to frame.
- **A feature of its own**, `racing`, with a switch on the Settings page's **Games** card: a
  build without it has no menu item, no Settings row and no help for it.
- **`--race`** on the command line opens the race and starts one with every buddy, and
  `tools/perf/measure_cpu.py` has a `three-race` scenario.

### Checked
- On Godot 4.8 RC 1: the 1264 headless checks (26 new: the oval, its lanes and which way the
  racers face; a whole race, its countdown, its order and its lap times; a race stopped half
  way; at most six racers; every buddy that ships running with its walking clip or pose; the
  card, picking and starting; nothing done from frame to frame once it is over; the menu item,
  and a build or player without the race having no trace of it), and the desktop tour (91).
- The app, with screenshots: Kori, Remix the DJ, Hana and Pebble racing three laps, the result,
  and the card brought back with a real click on **Race again**.
- How much CPU (`tools/perf/measure_cpu.py`, on a 4-core machine drawing in software, an upper
  bound): three buddies racing, with the race's window open, 44.8% of one core against 25.2%
  for the same three standing still in the same run. That is about what one dancing buddy costs
  (23.6%), and nothing at all once the race is over. Drawing the track once into a picture took
  it from 141% to 87%; 15 frames a second and a smaller window (640 by 400 to begin with) took it
  to 45%. Without drawing (`--headless`), racing three cost 8.7% against 2.0% standing.

## Unreleased: hide and seek

### New
- **Hide and seek.** Right-click a buddy > **Play hide and seek**. Between 3 and 6 bushes spring
  up along the floor, and the buddy runs off and hides behind one of them in plain view. Then,
  a few times, every bush rustles at once, and each time the buddy may sneak along to the next
  bush. A prompt above the bushes says what is going on ("Where is Kori? Click a bush."). Click
  the bush it is behind: a wrong one just rustles, and after three wrong ones the right one gives
  a little rustle now and then, as a hint. The right one, and out it pops with leaves and
  confetti. A moment later it hides again. **Stop hide and seek** in the menu ends the game, and
  so does a minute and a half with no click on a bush.
- **Hide and seek for two mates.** With two buddies on one screen, **Play hide and seek with...**
  in a buddy's menu: it sits and counts with its eyes shut while the other hides, then walks
  from bush to bush, rustling each one, until it finds it. Both celebrate, and they swap.
- **Every buddy can play**, every one that ships, picture packs and Remix, with no new character art:
  the hiding is done with the clips each buddy has, and the leaves that fly up are drawn in code.
- **Bushes always in front.** On the desktop each bush has a small see-through window of its
  own, and a buddy walking behind a bush has that part of the bush drawn over it in its own
  window as well, at exactly the same place. So it looks right whichever window the system puts
  on top. On a phone, on the web and with `--inside`, the bushes are drawn in the room, under the
  buddies, in the same way.
- **The bushes** are cut out of a picture of a grass bush the owner supplied (an AI-generated
  picture: see `docs/AI_DISCLOSURE.md`), by `art/bushes/_source/make_bushes.py`: the whole bush
  and two smaller ones cropped from it and tinted a little. The game mirrors and sizes them, so
  no two bushes side by side look the same.
- **Two features** (`app/features.gd`), `hide_and_seek` and `hide_and_seek_mates`, each with a
  switch on the Settings page's new **Games** card. A build that leaves one out has no trace of
  it: no menu item, no Settings row, no help text and no achievement.
- **Three achievements**: Peekaboo (find your buddy), Eagle-Eyed (find it at the first bush 5
  times) and Playmates (watch one mate find another), in English, Simplified Chinese and
  Japanese, with Steam icons.
- **`--hide-and-seek`** on the command line starts a game: the first two mates play together,
  or a mate on its own hides from you. `tools/perf/measure_cpu.py` has two new scenarios with it,
  `kori-seek` and `two-seek`.

### Changed
- Two mates playing hide and seek pass each other rather than bumping; mates not in the game
  still bump into them. A buddy behind a bush cannot be petted or fed (the hearts would give its
  hiding place away), and its menu, opened from a bush, offers only Stop hide and seek, Settings,
  Help, About and Quit.
- The help (*Using your buddy*, *The right-click menu*, *The command line*), the README,
  `docs/CUSTOMIZING.md`, `docs/STEAM.md` and `docs/AI_DISCLOSURE.md` tell of hide and seek. The
  new labels are in Simplified Chinese and Japanese too, written with an AI model like the rest
  of those translations.

### Checked
- On Godot 4.8 RC 1: the 1221 headless checks (60 new: all 14 buddies hide, sneak and are
  found; the bushes, their places and their pictures; the prompts; sneaking only to the next
  bush; the hint; the two-mates game counting to the end, searching and swapping; gestures,
  the dance party and moving to another screen during a game; a phone-sized room; the bushes
  drawn over a mate behind them, and a click where a hidden mate is going to its bush; and a
  build without either game, or a player who switched one off, with no trace of it), the desktop
  tour (89: 13 new, which play a game with real mouse clicks on the bushes, a wrong one and the
  right one, and a right-click on a bush), the command-line check (49: the app started with
  `--hide-and-seek` on the desktop and inside a room, starting and quitting cleanly) and the
  quit check (5 of 5 rounds).
- The app, with a look at screenshots of whole games under a compositor: Kori alone (with real
  clicks), Kori and Remix the DJ together on the desktop, and both inside a phone-sized room.
- How much CPU the app uses (`tools/perf/measure_cpu.py`, the best of three runs of 20 seconds,
  on a 4-core machine drawing in software), before and after, with no game on: Kori standing
  about 7.8% and 7.7% of one core, Remix 11.5% and 11.7%, three buddies 20.3% and 19.8%. That is
  the same within the spread from run to run: a game that is not on costs nothing a frame.
  Without drawing (`--headless`), Kori 1.8% and 1.7%, three buddies 2.6% and 2.7% (twice, in runs
  taken turn about; one earlier run after gave 3.6%, with a peak of 16% for a second). During a
  game: Kori hiding and waiting to be found 7.5% (1.7% without drawing), and Kori and Remix
  playing together, always walking about, 31.1%.

## Unreleased: petting, treats and feature switches

### New
- **Petting.** Stroke a buddy to and fro with the pointer, with no button held, and it stops
  what it is doing, leans into your hand with its eyes half shut and throws out hearts, for a
  moment after the last stroke. Rolling the mouse wheel over it does the same, and so does
  **Pet** in its menu (the way on a phone). A buddy that is asleep sleeps on, a little longer and
  very content. Petting needs no button and turns back and forth at least three times, which a
  click, a double-click, a drag or the pointer passing by never does, so no gesture can be taken
  for another (`engine/stroke_detector.gd`).
- **Treats.** Right-click a buddy > **Give a treat** and pick a **Biscuit**, an **Apple** or a
  **Cupcake**, or middle-click it for one of them. It looks up as the treat drops in, eats it in
  three bites with crumbs flying, and hops for joy. The treats and crumbs are drawn in code, so
  every buddy, picture or drawn, can eat them with no new art.
- **A richer poke.** A clicked buddy leans away from where the click landed as it hops.
- **Moods**, kept light: after three treats close together a buddy is full up and shakes its head
  at another for a minute or so, and one poked five times in a few seconds gets dizzy, swaying with
  stars going round its head. A pat puts that right. Nothing is saved, and nothing is worked out
  from frame to frame: how full a buddy is comes from the time of its last treat.
- **A buddy's own clips** for these, if its artist wants them: `react_pet` and `react_eat`
  (`docs/MAKING_CHARACTERS.md`). None of the bundled buddies needs one.
- **Where a buddy's mouth is**: `"mouth": [forward, up]` in `character.json`, in character
  heights, is where a treat is held while it is eaten (`[0, 0.5]` when a buddy does not say).
  Each bundled buddy has its own, read off its idle picture: from Ember's, low on its round body
  (0.28 of its height), to Remix's, under its visor (0.64). The scripts that draw the bundled
  buddies keep it when they rebuild a pack.
- **Feature switches** (`app/features.gd`): one list of the features a build can leave out, and
  the one place the menus, the mouse, the Settings page, the help and the achievements ask. Two
  layers: the build's, in the new `"features"` object of `config/buddy_config.json` (`petting`,
  `feeding`, `moods`, `break_reminders`; the older switches such as `achievements` and
  `allow_api_keys` are features too), and the player's, on the Settings page. A feature the
  build leaves out leaves no trace: no menu item, no gesture, no Settings row, no help text and
  no achievement. For a store build, the Steam job in CI leaves out the features named in the
  repository variable `STEAM_FEATURES_OFF` (`feeding,moods`, say), as it does the AI keys with
  `STEAM_ALLOW_API_KEYS`; a name it does not know stops the build. A feature can also wait for an
  unlock, `"steam_dlc:<DLC App ID>"` (only for players who own that DLC; the app only asks Steam
  and sells nothing), or one added from code with `Features.add_unlocker`. Only the build's own
  settings can say a feature is there: a player's `user://buddy_config.json` or a `--config` file
  can switch one off, but never on.
- **Break reminders can be left out of a build** (`"break_reminders": false`), as an example of
  an older feature behind the same switches: the menu item, the Settings card, the reminders and
  their help all go.
- **A Petting and treats card** on the Settings page: **Petting**, **Treats** and **Moods**, each
  with a line on how it is used, shown only for the ones the build has.
- **Six achievements**: Gentle Touch, Well Loved, Snack Time, A Bit of Everything and, kept
  secret until found, Not Another Bite and Seeing Stars, in English, Simplified Chinese and
  Japanese, with Steam icons. An achievement can now name the features it is about
  (`"feature"` in `config/achievements.json`): a build without them neither shows nor gives it.

### Changed
- **A player's own settings file can no longer switch on what the build switched off**: the
  older switches `allow_api_keys`, `achievements`, `steam_workshop`, `inbox_enabled` and
  `accept_dropped_files` in `user://buddy_config.json` or a `--config` file can now only switch
  those off. Before, a player could write `"allow_api_keys": true` in their own file and get the
  AI keys back in a Steam build made without them.
- The help pages can hold text for one feature only, between `@if <feature>` and `@end` lines.
  *Using your buddy*, *The right-click menu* and *Settings* tell of petting, treats, moods and
  break reminders that way, so a build that leaves them out says nothing of them.
- The README, `docs/CUSTOMIZING.md` (a new "Features" section), `docs/STEAM.md` (the new
  achievements, and which to leave out of Steamworks with which feature) and
  `docs/MAKING_CHARACTERS.md` say all of the above. The new labels are in Simplified Chinese and
  Japanese too, written with an AI model like the rest of those translations.
- The desktop tour pets a mate with real mouse strokes and the wheel, and gives it a treat with a
  middle-click (`x11_input.py` has `stroke` and `wheel` for it).

### Checked
- On Godot 4.8 RC 1: the 1161 headless checks (80 new: the list of features and both of its
  layers, the shipped file, hand-written values, a player's own file and `--config` taking
  features away but never giving them, the unlocks with a stand-in for Steam and its
  DLC, a build without petting, treats, moods and break reminders leaving no trace in the menu,
  the gestures, the Settings page, the help and the achievements; petting, treats, pokes and
  moods, each buddy's mouth, all 14 buddies petted and fed with no pictures of their own, and
  the new gestures side by side with the old ones, which work as before), the desktop tour (76:
  5 new, which pet a mate with real mouse strokes and the wheel, and give it a treat with a
  middle-click), the command-line check (47), the quit check (3 of 3 rounds) and the
  `STEAM_FEATURES_OFF` step of the Steam job, run on a copy of the settings.
- The app, with real mouse input and a look at a screenshot of each moment: Kori, Remix, Ember,
  Sherlock, Biscuit and Twiga poked on one side, petted, fed until full up and poked until dizzy,
  with no script error; the menu with **Pet** and **Give a treat**, and the Settings page's new
  card in English and Japanese.
- How much CPU a buddy standing about uses (`tools/perf/measure_cpu.py`, the best of three runs
  of 20 seconds each, on a 4-core machine drawing in software), before and after: Kori 7.4% and
  7.7% of one core, Remix 11.6% and 11.6%, three buddies 18.0% and 19.0%, Kori asleep 8.2% and
  8.3%. That is the same within the spread from one run to the next (two runs before the change
  gave Kori 7.9% and 7.4%): nothing new is done from frame to frame while nothing happens.
  Without drawing (`--headless`, the app's own work alone), in runs taken turn about: Kori
  1.5% to 1.6% of one core before and 1.5% to 1.6% after, three buddies 2.7% and 2.7%, Remix
  3.7% and 3.8%. (One run after the change gave Kori 2.5%, with a peak of 19% for a second: in
  that scenario Kori may still sit down or skate off, which reads pictures; the runs either side
  of it gave 1.6%.)

### Put right after an independent review
- **Petting on the desktop watches where the pointer is**, each frame it is near a mate, in screen
  pixels. Before, it waited for the mate's window to be told the pointer moved, which some
  systems never tell a window that cannot take the focus (macOS; X11 while a Godot window has
  it), and it counted in the window's own pixels, so a mate swaying under a still pointer could
  be "petted". In a room, a finger or a held button moving over a mate (carrying another one
  across it) no longer pets it. A Mac's touchpad and Magic Mouse pet by scrolling too.
- **A stroke must come back over the same ground**: one way, back at least as far, along one
  axis, without sweeping much further across meanwhile. A pass that hitches back a pixel, or
  waves up and down on its way across, is no longer taken for petting; a stroke on a slant
  still is.
- **A buddy's own `react_pet` and `react_eat` clips play as drawn**, with no rocking, squashing or
  hopping added; `docs/MAKING_CHARACTERS.md` gives the times of the treat and its bites.
- A treat wakes a napping buddy for a while, as a click does. A cheer's hop no longer leans the
  way an old poke did. Dizzy stars keep up with a thrown buddy, and the dizzy sway eases off
  instead of stopping with a jump.
- **No trace means no trace**: the help, the Settings card's title and its Moods note, and the
  Reset to defaults question now say only what the build has (a build without treats has no
  crumbs, no "Petting and treats" and no "full up"). The older switches (`achievements`,
  `steam_workshop`, `inbox_enabled`, `accept_dropped_files`, `allow_api_keys`) take their help
  with them too, and the Workshop achievements go with the Workshop.
- An older switch given an unlock rule is left out rather than given away (only the features in
  `"features"` can wait for an unlock), and the log says so. Break reminders now come and go
  while the app runs, as an unlock says. `STEAM_FEATURES_OFF` knows the real feature names, takes
  a feature already left out as done, and is in `docs/STEAM.md`'s table of CI variables.
- Buddy Studio's Preview follows the player's switches. The drawn-character template says where
  its mouth is, and Twiga's, Dracula's and Frankie's mouths are where their mouths are. Full up
  lasts a minute or so, and the help says so (it said a few minutes).
- The checks that could not fail now can: the interrupted treat, pokes spread out, the treats in
  the menu, the help for every feature left out on its own, every achievement's features, and
  break reminders left out of the app. Each was tried against the bug put back.

## Unreleased: Hana

### New
- **Hana**, a cheerful chibi anime girl, and now **the buddy a new mate starts as**: dark brown
  hair pulled up into a big messy bun with long locks hanging by her face, big glossy brown eyes
  with winged lashes, rosy cheeks, gold hoop earrings and a wide open smile, in a dark teal
  sundress with a lace bodice and a tiered skirt that flares out. She stands on one foot with the
  other kicked up behind her, making a peace sign beside her face. She breathes, blinks, swings
  her kicked-up foot, wags her peace sign with a wink and tips her head with a happy squint;
  skips about on both feet with her skirt swinging; sits on the floor with her skirt spread round
  her to sway and hum a tune, music notes floating up; and naps there with her head tipped over
  on to her hand. She dangles with her feet paddling when carried, and flings her arms up when
  dropped. She bounces and pumps her peace sign on every beat of the built-in moves (**Peace
  Sign**) and has three dances of her own: **Twirl** (four seconds: two spins on the spot with
  her skirt flaring out and sparkles all round, a curtsy, and a wink), **Blown Kiss** (four
  seconds: a sway, a kiss blown to you with a wink, hearts floating up from her hand) and
  **Happy Hop** (two seconds: four hops from foot to foot). Her picture looks to the left, so her
  pack says `"facing": "left"`. Pick her under **Character**, or start with
  `-- --character hana`.
- She is a **picture puppet**, like Rowan: her picture, supplied by the author, is in
  `characters/hana/_source/reference.webp`, and the `make_frames.py` beside it takes it off its
  navy background (and the shadow under her feet), cuts it into parts (her head and hair, the
  two locks that hang by her face, the peace-sign arm in two pieces, her other arm, her body in
  its dress, and each leg), paints in what each part covered, and moves, turns and bends the
  parts with `tools/puppet_art.py`. Standing still she is the picture: inside the figure no pixel
  of the first idle frame differs from it by more than 1 of 255 (`make_frames.py --check`). What
  the picture does not have is painted by the script: eyelids, other mouths, her neck under her
  chin, round shoulders under her arms, her bodice behind them, the legs she walks on (the one she
  stands on, carried on up under her skirt), and hearts, music notes and sparkles. With every
  animation loaded she takes about 104 MB (17 MB standing about); on disk, 8.3 MB. She has a
  break reminder message of her own ("Time for a twirl!"), in English, Simplified Chinese and
  Japanese.

### Changed
- **A new mate starts as Hana**, not Kori: `default_character` in `config/buddy_config.json`
  (and the fallback in the code) is `hana`. A build can still choose any other buddy there, and
  mates that already exist keep the buddy they are.
- The README, the About page (in all three languages), the help, the guides and the AI
  disclosure name Hana. Her picture is counted as AI-generated, like the others the author
  supplied, so nine buddies are now made from AI-generated pictures. The README has a picture of
  her in seven poses (`docs/hana.png`, drawn by `make_frames.py --showcase`), and
  `docs/MAKING_CHARACTERS.md` points to her script for a person in a flared skirt on a dark
  background.
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again with all fifteen buddies: seven, then eight, with Hana
  twirling in the round of the buddies' own dances.
- The checks: Hana's own (name, height, facing left, ten clips, her dances in order, sizes and
  lengths, and that she is the buddy a new mate starts as), her break reminder, and Hana in the
  lists of bundled buddies and in the command-line check. The desktop tour checks that a fresh
  start begins with Hana, then turns the mate into Kori for the menu (Hana has no actions) and
  Kori's Skate Off; the Settings page's Break reminders check picks Kori the same way.

## Unreleased: Twiga and Kibo

### New
- **Twiga**, a baby giraffe ("twiga" is Swahili for giraffe): yellow with brown patches, two
  little ossicones with brown knobs, a fluffy orange-brown mane and forelock, pink-lined ears
  and a small pink flower by her left ossicone, big glossy dark eyes, rosy cheeks, a cream
  muzzle with a small smile, a cream belly and a thin tail with a brown tuft. She sits upright
  like a toddler with her hind legs out in front, holding a leafy twig in both front hooves.
  She breathes, blinks, swishes her tail, flicks an ear, sniffs a leaf of her twig and wriggles
  her hooves; gets up on her hind legs to toddle about, her twig held to her chest; rests with
  her legs folded under her and nibbles the top leaf of her twig, munching happily, then yawns
  and looks about; and sleeps there sitting up, her head bowed low. She dangles her legs and
  hangs on to her twig when carried, and flings everything up when dropped. She waves her twig
  and kicks her hooves on every beat of the built-in moves (**Happy Hooves**) and has three
  dances of her own, four seconds each: **Leaf Twirl** (up on her hind legs, two twirls with her
  twig held high while leaves fly off it, a little bow, and down she plops in a puff of dust),
  **Neck Sway** (her long neck sways from side to side like a reed, her eyes shut happily, music
  notes floating up) and **Treetop Snack** (a leaf drifts down past her face; she stretches her
  neck up, snaps it out of the air, munches it, gulps and is delighted). Pick her under
  **Character**, or start with `-- --character twiga`.
- **Kibo**, a baby gorilla: soft charcoal fur, a lighter grey face, chest, hands and feet, big
  round ears, big glossy brown eyes, a wide smile, and a green vine bracelet with little leaves
  round his left wrist. He sits facing you with his hands in his lap. He breathes, blinks,
  twitches an ear, looks to one side, pats his tummy and wriggles his toes; gets up on his feet
  to toddle sideways with his arms out for balance; lies on his tummy with his chin on his hands
  to look about, yawn and rest his cheek; and naps curled up on his side with a little smile. He
  is picked up under his arms like a toddler, legs dangling and kicking, and flings his arms up
  when dropped. He claps twice a beat through the built-in moves (**Happy Claps**) and has three
  dances of his own: **Chest Drum** (up on his feet, he drums on his chest with his fists,
  hooting, then flings his arms up high with a hop, stars about him, and sits back down, proud)
  and **Jungle Shuffle** (two shuffling steps left and two back, a bounce at the knees, a spin
  and a "ta-da!"), four seconds each, and **Vine Swing** (eight seconds: a vine comes down, he
  takes hold with the hand that has the bracelet, swings out and back with leaves flying, drops
  to sit in a puff of dust and claps). Pick him under **Character**, or start with
  `-- --character kibo`.
- Both are **picture puppets**, like Pebble, Lark, Rowan and Biscuit. They come from one picture
  of the two side by side, supplied by the author, who told us it is AI-generated: Twiga is its
  left half (`characters/twiga/_source/reference.webp`) and Kibo its right
  (`characters/kibo/_source/reference.webp`). Each is made from its half by the
  `make_frames.py` beside it, with `tools/puppet_art.py`: the script takes the picture off its
  paper, cuts it into parts, paints in what each part covered, and moves, turns and bends the
  parts. Sitting still, each is the picture: inside the figure no pixel of the first idle frame
  differs from it by more than 3 of 255 for Twiga and 4 for Kibo (`make_frames.py --check`).
  What the picture does not have is painted by the script: eyelids, an open mouth, Twiga's legs
  to stand on and the fur where her legs were, the sides of Kibo's body behind his arms, and
  their props (leaves, hearts, notes, stars, a vine, dust). With every animation loaded Twiga
  takes about 103 MB (15 MB sitting about) and Kibo about 140 MB (16 MB); on disk they take
  6.5 MB and 7.4 MB. Both rebuild to the same files.

### Changed
- The README, the About page, the help, the guides and the AI disclosure name Twiga and Kibo:
  with Pebble, Lark, Rowan, Biscuit, Sherlock and Dracula, eight buddies are now made from
  AI-generated pictures (the disclosure's note for Steam's survey still said five; it says
  eight now), and their picture is in the repository. The README has a picture of each in
  eight poses (`docs/twiga.png`, `docs/kibo.png`), drawn by `make_frames.py --showcase`; Twiga's
  script has that option now, and makes the same sheets as before. `docs/MAKING_CHARACTERS.md`
  points to Twiga's script for an animal that sits up holding something and has a long neck,
  and to Kibo's for one that faces you.
- With the mates that meet up and the break reminders (below), Twiga and Kibo meet up and dance
  with the other mates as any buddy does, and each has a break reminder message of its own
  ("Reach for the treetops!" and "Swing into a break!"), in English, Simplified Chinese and
  Japanese; either can remind you with any of its dances, its plain one too. The Chinese and
  Japanese About pages name them as the English one does. Neither has an action.
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again and show all fourteen buddies, seven at a time:
  Twiga and Kibo are new in them, and Kibo drums on his chest in the round of the buddies' own
  dances. The tour is recorded on the app with the changes below, so its Settings page has the
  new switches, the break reminders and the language, and with the fixes below, so its About
  page says the translations are AI-made.

### Fixed
- **Biscuit and Frankie have break reminder messages of their own** ("Woof!" and "It's
  alive!"), in English, Simplified Chinese and Japanese. They were the only buddies that come
  with the app to say just the usual "Time for a break!", though the break reminders (below)
  promise each its own. A check now goes through every buddy that comes with the app, so a new
  one cannot be missed.
- **An achievement no longer hides a break reminder.** The dance a reminder starts can win an
  achievement (First Dance, say), and the achievement's note took the reminder's place at once:
  the message was never seen, and five seconds later **Remind me again in 5 minutes** had gone
  from the menu as well. Now a note that comes while a reminder is showing waits until the
  reminder has gone (after 20 seconds, or when the buddy is clicked).
- **The Chinese and Japanese translations are said to be AI-made** in the AI disclosure
  (`docs/AI_DISCLOSURE.md`, its suggested answer for Steam's content survey too), on the About
  page, in all three languages, and in the README's "Made with AI"; the help and the README's
  known limitations said so already. **The Steam guide** (`docs/STEAM.md`) still said the app
  was in English and to upload only `english.vdf`: it now says to tick English, Simplified
  Chinese and Japanese for the interface, to upload all three rich presence files, and where
  the translated achievement names are for Steamworks.
- **Reset to defaults asks the right question in every language.** The project's
  `config/labels.json` still had the question's old English wording (before the floor, the
  language and the break reminders), and a label there that differs from its default wins over
  the translation, so Chinese and Japanese users saw the old English question. It now matches
  the default, and a new check makes sure every label in that file does. The guide to making
  characters says that a buddy shipped with the app needs a break reminder message of its own.

### Checked
- On Godot 4.8 RC 1, together with the mates that meet up, the actions, the floor, the break
  reminders and the languages (below): the 1081 headless checks (22 of them Twiga's and Kibo's
  own, and their turns in the library, the simulated-life and the every-buddy collision
  checks; 5 for the fixes above), the command-line check, where `--check-character` says
  "Everything looks good" for both (47), the desktop tour (71), the quit check (3 of 3 rounds,
  with fourteen buddies), and the app with Twiga, Kibo, Biscuit and Kori as mates meeting up
  and dancing together, for a minute on the desktop and half a minute in one window, and with
  Frankie in Kori's place for 40 seconds more, with no script error.

## Unreleased: mates that notice each other, actions, the floor, break reminders, Chinese and Japanese

### Added
- **Mates meet up and dance together** (from DeskDancer). A mate that sees another a little way
  off walks over, they turn to each other, say hello with a hop and a heart, and dance the same
  five moves in step, with confetti to start; any other mate that comes by joins in. Afterwards
  they want no more company for the best part of a minute. **Meet up and dance together** switches
  it off (the menu, with more than one mate, and the Settings page); the menu has **Bump into each
  other** too, for the bumping below. New: `engine/meet_ups.gd`, `engine/gathering.gd`. (DeskDancer's
  bumping came over as well at first; once main had its own, `MateCrowd`'s, that is the one kept.)
- **Actions** (from DeskDancer): a character's clips named `action_...` are things it does rather
  than dances, played once through at their own speed with no notes and no dance floor, from a new
  **Actions** menu, or now and then on their own (**Do actions on its own**). An action can take the
  mate across the screen: `"travel"` in `character.json` says how far it has got at each moment, and
  it is played the other way round where there is no room. An action waits for its pictures before
  it starts; a dance party waits for it to finish; being picked up cuts it short. They are in **Moves
  to use** too. New: `character_system/action_clip.gd`, `character_system/clip_travel.gd`.
- **Kori skates off**: Kori's first action, **Skate Off** (six seconds: a push-off, a glide away on
  one foot at a time with a trail of frost, a spin at the far end, the glide back, arms up), drawn
  by its script like the rest (`python3 make_frames.py action_skate_off`).
- **A floor you can set** (from DeskDancer): nothing takes a mate below the floor (carried down past
  it, a mate slides along it), and **Floor height** on the Settings page raises it above the
  taskbar, never so high that a mate would not fit on the screen. (`keep_on_floor` in settings.json
  switches the floor off, as before there was one.)
- **Out of the taskbar** (from DeskDancer): on Windows the mates' windows have no taskbar buttons (and
  are out of Alt+Tab), with a switch on the Settings page. On Linux they never had any.
- **Break reminders**, each buddy its own: whether it reminds you, every 15 to 120 minutes, its
  message (the buddies that come with the app each have one of their own), and what it does to catch
  your eye: a hop, a little dance, or one of its own dances or actions. The note above its head stays
  for 20 seconds or until the buddy is clicked; **Remind me again in 5 minutes** is at the top of its
  menu meanwhile. The time counts while the buddy is on the desktop, waits while it is out of the way
  of a full-screen game, and starts again after the computer has slept or nobody has touched the
  keyboard or mouse for five minutes. **Remind me to take breaks** in the menu; the rest on the
  Settings page, with **Try it now**. New: `app/break_reminders.gd`.
- **Simplified Chinese and Japanese**: every label of the app (menus, Buddy Studio, the Settings
  page, the animation editor, the dance moves and routines, the achievements, the break reminders) in
  `config/translations/zh_CN.json` and `config/translations/ja.json`, and Steam's rich presence in
  `steam/rich_presence/schinese.vdf` and `japanese.vdf`. **Language** on the Settings page picks one,
  or follows the computer's language (or Steam's, on Steam); Buddy Studio is made again in it at once
  (it asks first if another tab may hold unsaved work). A language is a file: one more JSON file in
  `config/translations` adds another. The translations were made with an AI model and still need a
  native speaker's eye; the help pages, the buddies' names and their own dances' names stay English.
  A label renamed in `labels.json` still wins over a translation, unless it is only the English text.
- **DesktopWatch 1.1**: `set_in_taskbar` and `in_taskbar` (only this program's own windows) and
  `seconds_since_input` (`GetLastInputInfo` on Windows; the X11 screen saver extension, opened with
  `dlopen`, on Linux). Rebuilt for Windows (MinGW) and Linux (Zig, glibc 2.28); the Windows library
  now also needs `ole32.dll`, which every Windows has.

### Changed
- A note above a mate breaks a long text onto up to three lines instead of shrinking it past
  reading.
- **Reset to defaults** also puts the floor, the language and the break reminders back.

### Checked
- The headless checks (with new ones for actions and travel, meeting up, the floor, break
  reminders, the languages and both translation files, and the taskbar), the desktop tour (with
  Skate Off, the floor, the mates meeting up, the taskbar, a break reminder and a change of
  language in the real app), the quit check and the command-line check pass.

## Unreleased: Biscuit

### New
- **Biscuit**, a corgi puppy: a round ginger head with a white blaze, huge glossy brown eyes, a
  black button nose and its tongue hanging out, two enormous ears with pink insides, a lick of
  hair on top, a white ruff of fur on its chest, white socks with pink pads and a bushy tail
  with a white tip. It sits and pants with its tail wagging, cocks an ear, tips its head to one
  side and the other, and drums its front paws on the floor when it is pleased; gets up on all
  four legs to trot about; lies down to look about, yawn and rest its chin on its paws; and
  sleeps there with its ears gone soft and a paw twitching. It drums its paws on every beat of
  the built-in moves (**Tippy Taps**) and has three dances of its own: **Zoomies** (a play bow,
  and it tears off to one side, right across to the other and back, to skid to a stop in a
  puff of dust), **Biscuit Time** (it jumps to snap a thrown biscuit out of the air, munches it
  up with crumbs flying and is delighted), four seconds each, and **Good Dog!** (eight seconds
  of its tricks: paw, spin, down, speak, and a jump as high as it can go). Pick it under
  **Character**, or start with `-- --character biscuit`.
- It is a **picture puppet**, like Pebble, Lark and Rowan: made from one picture supplied by
  the author (`characters/biscuit/_source/reference.webp`, made with an AI image generator) by
  `characters/biscuit/_source/make_frames.py` with `tools/puppet_art.py`. The script takes the
  picture off its white paper (white fur on white paper: the places the two meet are marked by
  hand), cuts it into parts (head, mouth, brows, ears, the lick of hair, body, tail, front legs,
  hind paws), paints in what each part covered, and moves, turns and bends the parts. Sitting
  still, Biscuit is the picture: inside the figure no pixel of the first idle frame differs
  from it by more than 7 of 255, and its edge is the same to 0.002 (`make_frames.py --check`).
  What the picture does not have is painted by the script: eyelids, a shut mouth, the hind legs
  it stands on, and its props. It takes about 127 MB with every animation loaded (20 MB sitting
  about) and 8.6 MB on disk, and rebuilds to the same files.
- **A buddy's artwork may face left.** Biscuit's picture looks to the left, and its pack is the
  first to say `"facing": "left"`: the app has always mirrored such a pack to walk to the right,
  and now a buddy that comes with it does so. `tools/chibi_art.py`'s `build_pack` takes
  `facing="left"` to write that.

### Changed
- The README, the About page, the help, the guides and the AI disclosure name Biscuit: it is
  the sixth buddy made from an AI-generated picture (with Pebble, Lark, Rowan, Sherlock and
  Dracula), and its picture is in the repository, like Pebble's, Lark's and Rowan's.
  `docs/MAKING_CHARACTERS.md` points to its script for a four-legged animal, for white fur on
  white paper, and for artwork that faces left.
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again and show all twelve buddies, six at a time: Frankie
  and Biscuit are new in them. A buddy whose picture looks to the left stands on that stage as
  its picture has it.
- The Android try-out on an emulated phone (`.github/android/smoke.sh`) is harder to trip up
  and says more when it fails. It gives the phone up to two minutes to settle before the app
  is started; the Back key gets the three tries the buttons have, because one of Android's own
  "isn't responding" boxes takes a key as readily as a touch, and is never pressed again once
  the Settings page has closed, which would close the app; and when a step fails it prints
  what the phone itself logged: what Android found not responding and what was using the
  processor then, what was closed or died, and how much memory and storage were left.

### Checked
- On Godot 4.8 RC 1, together with the lighter app and the mates that bump into each other
  (below): the 975 headless checks (9 of them Biscuit's own, and its turns in the library, the
  simulated-life and the every-buddy collision checks), the command-line check, where
  `--check-character` says "Everything looks good" for it (45), the desktop tour (53) and the
  quit check (3 of 3 rounds, with twelve buddies).

## Unreleased: lighter, steadier editing, and mates that bump into each other

### Faster
- **A mate is only drawn when it would look different** (`ui/mate_picture.gd`): a new picture of
  its animation, a tick of a drawn buddy's own little animations, or any part of it moving by half
  a pixel or more. Dancing, being carried or thrown, sparkles and notes are drawn on every frame as
  before. Only that mate's window is drawn and shown again, and the whole app now runs in Godot's
  low-processor mode (before, only Buddy Studio on its own did), so a frame with nothing new is not
  drawn at all. (Not on phones and tablets, where it stopped the app answering touches.)
- **Walking and sleeping cost less.** A walking mate's window moves by whole pixels, with the feet
  on a whole pixel of it, so only the walk's own pictures make it be drawn again. A sleeping mate
  runs at 15 frames a second, as meant, not 60: the "Z"s floating up counted as moving. The
  pointer and the screens are asked about less often (on X11 each question is a round trip to the
  X server).
- **Drawn in one go.** A mate's shapes (its shadow, a buddy drawn in code, the sparkles) go to Godot
  as one piece: Remix, his shadow and his hearts are one draw call instead of about 110. Solid arcs
  are one line instead of twelve pieces, and Remix's chest lights are drawn anew just often enough
  for how slowly they move (3.5 times a second at 150 pixels tall, not 10).
- **Measured** with the new `tools/perf/measure_cpu.py`, in % of one core (of the whole machine in
  brackets). On one Linux machine with no graphics card (4 cores, Mesa drawing in software under
  Xvfb, Godot 4.7.2's editor program), before and after the redraw work: Kori standing about 10.2%
  and 5 to 6%, Remix 20.6% and 11%, three mates 30% and 14 to 15%, Kori asleep 22.3% and 6%, Kori
  dancing 23 to 24% and 21 to 23%. The automatic build's new job **CPU use (Windows and Linux)**
  runs the release builds on GitHub's 4-core runners (no graphics card: ANGLE over WARP on Windows,
  llvmpipe on Linux), with screenshots to check the mates still show. Its latest run, Windows then
  Linux: Kori standing about 3.0% (0.76%) and 4.8% (1.2%); Lark 5.2% and 5.1%; Remix 10.9% and 8.0%;
  Kori, Lark and Rowan 13.6% (3.4%) on both; Kori dancing 36.6% and 23.4%; asleep 6.1% and 6.6%.
  Runners differ: on Windows Kori standing about took 1.0 to 3.9% over four runs (0.25 to 1.0% of
  the machine), and on Linux the latest run was about a third above an earlier one in every
  scenario. A graphics card draws for far less, so these are an upper bound.

### New
- **Mates bump into each other** on the same screen, instead of walking, landing and standing
  through one another; **Mates bump into each other** (Settings, *What the mates do*; on to begin
  with) turns it off, and the help page *Using your buddy* tells the whole story. They are eased
  apart on the floor, and one that walks into another turns round or stops: each wanders its own
  stretch of floor (carry or throw one over the others to change their order). One thrown at
  another bounces off with a hop; one dropped on a head slides or bounces off to the side with
  room, into any gap just wide enough; one thrown low over heads carries on to a gap it fits, or
  after about a second comes down among them and they make room. A throw follows the same arc at
  any frame rate. A mate you carry pushes the others aside, dancers in the party are only nudged,
  and mates on different monitors never meet.
- **`--dance`** starts with the dance party on, **`--nap`** with every mate asleep until it is
  clicked: for showing the mates off and for measuring. Neither counts towards the achievements.

### Editing buddies
- **Nothing is lost by accident in the Animations tab.** **Not saved yet** shows next to **Save**
  (Ctrl+S); **Undo** (Ctrl+Z) takes back up to 100 changes; picking another buddy, closing Buddy
  Studio, or quitting from a mate's menu, the tray icon or the window asks Save / Don't save /
  Cancel first; and a broken `character.json` is never saved over. Also new: **Rename animation**,
  Enter to add one, a new animation starting with the picture named after it, and **Replace this
  animation's pictures...** taking several pictures as frames.
- **Changes made outside are taken in.** A picture touched up in a paint program shows after
  **Reload list**, with the changes not saved yet and Undo kept. **Save** and **Add pictures** take
  in a hand-edited `character.json` setting by setting and animation by animation; if it clashes
  with the changes here, nothing is saved or added and Buddy Studio says what clashes and what to
  do, and **Reload list** settles each clash and says how.
- **Adding pictures deletes and writes over nothing** (Add pictures, Replace, Add sprites, the AI
  tab, the inbox). What a buddy no longer needs goes into its `_removed` folder, under a name of
  its own there (Buddy Studio says so): a removed animation's pictures (on Save); an old picture
  a new one takes the place of (`sleep.png`, once `sleep_4x1.png` is added), unless an animation
  still uses it, saved or not; a file a new one of the same name replaces (`walk_8x1.png`, a GIF
  added again); an old picture nothing uses whose name would make it a dance (`sit_2.png`); and
  their `.import` files. Replace changes only the animation picked: an unsaved one borrowing that
  picture keeps it. Undo works across adding, and starts again, saying so, when a picture an
  earlier step uses was replaced.
- **The rest of a buddy's folder is kept**: hidden files (a `.git` folder), Godot's `.import` files
  (one whose picture has gone is moved into `_removed`) and which files can be run. A file that
  cannot be read makes the add fail instead of being copied empty.
- **Linked folders are safe.** A buddy whose folder is a link (a symbolic link, or a junction on
  Windows) to one kept elsewhere is changed there and the link stays; before, adding pictures
  emptied that folder. One whose link cannot be followed is left alone, and the add says why;
  `--replace` (and the inbox's `"replace"`) gives it a folder of its own, leaving the other alone.
  A link inside a buddy to somewhere outside it stays a link, and no file is written through it.
- **Found as the app finds it.** Saving never moves aside a picture or folder an animation uses,
  however `character.json` writes it (`frames/`, `./walk.png`, other letter case on Windows and
  macOS), and a folder is an animation of its own unless `character.json` names it or every
  picture in it.

### Settings
- **Two copies stay in step.** Buddy Studio on its own (`--studio`) and the running mates take over
  each other's changes within about two seconds, and the Settings page shows a change made in a
  mate's menu. On a first run with both open, the first save of one no longer undoes the other's,
  and a mate's change of character or size after taking over the other's changes is saved again.
- **Hand-edited `settings.json`**: a value of the wrong kind (`"wander": "no"`) no longer makes a
  script error that loses the edit, and a file broken while the app runs is kept as
  `settings.json.unreadable` first. A tempo or size not in the lists shows as it is.
- **Interface size** applies at once in Buddy Studio on its own too, and resizes the Studio's
  window; 150% and back no longer leaves it smaller, and at 200% it fits a 1080p screen. **As
  smooth as the screen** follows 165 and 240 Hz screens (it was held to 145 frames a second).
- Removing the mate the Settings page was opened for moves the page to another mate (it was a
  script error), and removing the last AI key no longer prints an error from Godot.

### Fixed
- **Background work never finds its buddy gone.** A buddy's decoding and checking is handed only
  what it needs, never the buddy, so letting go of one without closing it (as the stand-alone
  character preview did) no longer makes that work fail: that was a script error "on a null
  instance", which a release build could crash on, and it held up quitting for 20 s.
- **Closing a buddy, reloading the characters and quitting call off all the buddies' queued work
  before waiting for any**, so only what is being decoded at that moment is waited for. In a probe,
  closing a buddy with six decodes queued took 80 to 85 ms instead of 580 to 680 ms, and none of
  the six ran (five or six before).

### Checked
- In the automatic build on Godot 4.8 RC 1: 925 headless checks, with no script error; the desktop
  tour (53), the quit check (3 of 3 rounds) and the command-line check (43).
- The test run now fails on a script error while the checks run (also in calls left for the end
  of the frame, or in background work still running at the end), and when background work never
  finishes. The drawing checks count colours against corners and check Remix part by part.

### Known issues
- Closing a buddy, or reloading the characters, still waits for other background work queued
  ahead of the buddy's called-off work (a second dropped file being imported, say). Quitting with
  Buddy Studio open still lets the Studio's own buddies' queued work run (about a second at most).
- When pictures are added, a link inside a buddy that leads to another place in the same buddy
  becomes a copy, and one that leads back up to the buddy's own folder makes every add fail
  (Duplicate and the Workshop copy such a buddy into itself, many levels deep). A link moved into
  `_removed` that says where it leads from where it is then leads nowhere (what it led to is kept).
- Updating from a folder can leave empty folders in a shared folder that a link in the buddy leads
  to, and Save can write over a Godot `.import` file that adding pictures had moved into `_removed`.
- Not tried on Windows: links that cannot be made again there, and a link inside a buddy that leads
  nowhere, which by Godot's Windows code would make every add to that buddy fail.
- CPU use has only been measured without a graphics card, on runners whose numbers vary.

## Unreleased: Frankie

### New
- **Frankie**, a little monster made of spare parts: a big square head with a flat top, pale
  green skin, a mop of black hair in a jagged fringe, a scar stapled across his forehead and
  another sewn up his cheek, big green eyes, a pink button nose, four steel bolts, a ragged
  olive-green coat with patches over a brown waistcoat and a striped shirt, baggy charcoal
  trousers and big scuffed boots. He stands with one hand up and waves, with a laugh; a spark
  goes off at one of his bolts and gives him a start; he lumbers about rocking from boot to
  boot, sits on the floor with the soles of his boots towards you, and naps sitting up. He bops
  on every beat of the built-in moves (**Monster Bop**) and has three dances of his own, four
  seconds each: **Monster Mash** (four stomps with his arms out stiff, four hops with them
  thrown up), **It's Alive!** (lightning comes down into his bolts, stands his hair on end and
  leaves him smoking and delighted) and **Lose His Head** (it pops clean off, turns over in the
  air, and he catches it on his neck). Pick him under **Character**, or start with
  `-- --character frankie`.
- He is drawn entirely by `characters/frankie/_source/make_frames.py` with `tools/chibi_art.py`,
  following an AI-generated reference picture supplied by the author: no pixel of the picture is
  in the app or in the repository. He takes about 120 MB with every animation loaded and 4.3 MB
  on disk, and rebuilds to the same files. The README, the About page, the help, the guides and
  the AI disclosure name him, beside Scarecrow and Jester: the buddies whose looks follow an
  AI-generated reference picture but are drawn from shapes (the five made from AI-generated
  pictures are unchanged). He is a chibi version of a public-domain character, the creature of
  Mary Shelley's *Frankenstein*.

### Checked
- On Godot 4.8 RC 1, together with Pebble, Lark, Rowan, Sherlock and Dracula as they now are:
  the 517 headless checks (13 of them Frankie's own, and his turns in the library and
  simulated-life checks), the command-line check, where `--check-character` says "Everything
  looks good" for him (44), the desktop tour (53) and the quit check (3 of 3 rounds).

## Unreleased: Sherlock and Dracula, each made from one picture

### Changed
- **Sherlock and Dracula are new, and the old ones are gone.** Each is now made from one
  picture supplied by the author, and looks exactly like that picture in every frame. Before
  anything new went in, everything that showed the old looks was removed in a commit of its
  own: all 19 sprite sheets of the two packs, the scripts that drew them from shapes, their two
  README pictures, and the video tour and dancing GIF that showed them. The names, the clip
  names, the dance names and the lengths of the dances are as before, so settings, saved moves
  and shared setups carry over.
  - **Dracula**: slicked-back hair with a widow's peak, pointed ears, big ruby eyes and one
    small fang; a tall collar, a black cape lined with crimson and pinned with a ruby brooch, a
    lace jabot, an embroidered waistcoat and white gloves. He stands with his cape held out on
    one arm, and now and then waves, or sweeps the cape out with a glint on his fang. Sitting,
    his little bat flutters down onto his glove. In Bat Swarm and Night Flight he fades out
    under a swelling burst of smoke and back in again, and the bats bank into their turns.
  - **Sherlock**: a checked deerstalker, tousled brown hair, big blue eyes, a tan trench coat
    and a red tie. He raises his magnifying glass to his eye, which swims up large behind the
    lens, and looks about through it; sitting, he turns it on his own boots; in On the Case the
    kitten jumps up onto his hat, rides home, hops down and scampers off.
- **Every clip of the two is drawn at 30 frames a second** (the old ones were drawn at 10 to
  25). Parts move by fractions of a pixel and ease in and out, cloth follows on springs, and
  every loop closes. For each clip the script measures the change from each frame to the next
  and reports any that stands out from its neighbours; none does.
- **Timed to how the app draws.** The app draws 30 or 60 times a second and counts a clip's
  time from the moment it starts, so a frame that changes at exactly 1/30 s, 2/30 s... changes
  on the very instants the app draws at, and whether the app then catches the old frame or the
  new one is chance: some frames are shown twice and others skipped. (In a simulation of the
  app drawing exactly 30 times a second, with half a millisecond of unevenness, a quarter of
  the changes skipped a frame.) In these two packs every change comes half a screen refresh
  early, between two of those instants; and a clip that is still moving when it starts again
  ends with its first frame once more for the last 1/120 s, so that starting again cannot
  stumble either. A new check plays every clip the way the app does, at 30 and at 60 frames a
  second: every picture is shown, each for its own time.
- **A second kit for picture puppets**, `tools/paper_puppet.py`, written at the same time as
  `tools/puppet_art.py` (Pebble, Lark and Rowan, below) and for the same job: making a buddy
  out of a single finished picture, for when the picture itself is what should walk about. It
  lifts the figure off its paper, cuts it into parts along the drawn lines (a few points are
  given along a line and the script follows the line between them), paints in what each part
  hid, poses the parts like a paper puppet, bends them softly where they join, paints props in
  the picture's style, and builds the pack itself. `docs/MAKING_CHARACTERS.md` describes both
  kits, and each of the two buddies' `_source/README.md` tells its own story.
- Exporting an animation (Buddy Studio's Export tab, `--export`) leaves out a last frame that
  is the first frame once more, shown for under 1/60 s: a GIF or a sheet has no use for it.
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again, with the new two and the new Pebble, Lark and Rowan.
- **They are bigger.** The two packs take 22 MB on disk together (6 MB before): they hold
  twice the frames or more, and a drawing with grain packs less tightly than flat colour.
  (Saved colours are rounded to the nearest 4 of 255, which cannot be seen and halves the
  files; without it they would be about 43 MB.) With every clip loaded at once Dracula takes about
  206 MB and Sherlock about 200 MB (140 MB each before); standing about, with only the idle
  clip, 40 MB and 41 MB (37 and 15 before). Clips other than the idle one are still let go a
  minute after they were last shown.

### Said plainly
- **Two more bundled buddies are AI-generated artwork.** The two pictures were made with an AI
  image generator, and what players see of Sherlock and Dracula is those pictures, cut up and
  moved by scripts; with Pebble, Lark and Rowan (below) that makes five. `docs/AI_DISCLOSURE.md`,
  the README, the About page (`help.about_ai`), `docs/STEAM.md` and the suggested answer for
  Steam's content survey name all five. Sherlock's and Dracula's pictures are not kept in the
  repository (`.gitignore` leaves out their `_source/reference.jpg`; they were in it for a
  while, so its history has them), and the builds never carry any of the five. To rebuild
  either buddy, put its picture there: the script checks by its SHA-256 that it is the one the
  buddy was cut from, and stops, saying so, if it is missing or another.
- Their `height` in `character.json` is 172 for Sherlock (173 before) and 159 for Dracula (162
  before, which counted the bat that hung from his collar): on screen they are as tall as they
  were. The walk, drag and fall clips are a little longer than the old ones (0.6, 0.8 and
  0.4 s); the dances keep their lengths.

### Checked
- 504 headless checks (495 before). New ones for the two packs: every clip changes frame
  thirty times a second; played as the app plays them, at 30 and at 60 frames a second, no
  picture is skipped and each is shown for its own time; no picture file is left in either
  folder that its `character.json` does not use; and an exported walk leaves out the repeated
  first frame.
- For each of the 19 clips the script measured the change from every frame to the next, the
  step from the last frame back to the first included: none stands out from its neighbours.
- Rebuilding a clip from the script in the repository gives the same file, byte for byte.
- On Godot 4.8 RC 1, with Pebble, Lark and Rowan's changes merged in: the 504 headless checks,
  the desktop tour (53), the quit check (3 rounds) and the command-line check (43).

## Unreleased: Pebble, Lark and Rowan made from the author's pictures

### Changed
- **Pebble, Lark and Rowan are now picture puppets.** Earlier in this release they were drawn
  from shapes to follow the author's pictures, and still did not look like them. Now each is
  made from the picture itself (`reference.*` in the buddy's `_source` folder): its script cuts
  the picture into parts (a head, flippers or arms, legs, a cape, a scarf's ends, a sword, a
  lute), paints in what each part covered, and moves, turns and bends the parts frame by frame
  with the new `tools/puppet_art.py`. Standing still, each buddy is its picture, line for line
  (`python3 make_frames.py --check` compares the two). Eyelids, other mouths, what the picture
  never showed, props and effects are painted by the scripts in the pictures' own colours.
  Names, clips, dance names and timings are as before, so settings, saved moves and shared
  setups carry over.
  - **Pebble**: breathes and blinks, hops for joy with its flippers out and tilts its head;
    waddles from foot to foot; polishes its stone and holds it up to admire; naps hugging it
    with a bubble at its beak. In Belly Slide the whole penguin tips onto its belly and slides
    there and back; in Snow Day it pats together a little snow penguin with a scarf of its own.
  - **Lark**: breathes with the weight going from foot to foot and plays a riff with eyes shut;
    walks with each foot staying where it lands; sits on the floor to play and sing a line.
    Every hanging thing (locs, the cape's two ends, tassels, earrings, bells, the sash) swings
    on a spring of its own. The lute's face under the strumming hand is painted so the hand
    can travel.
  - **Rowan**: cuts his sword down to level ahead and back up with a wink; sits with it
    across his lap; in Whirlwind he really turns, with a painted back view of his hood and
    cape; in Knight's Salute the sword stands upright before his face.
- Their sizes on screen: Pebble's `height` is 158 (was 156), Lark's 162 (was 167) and Rowan's
  168 (was 162), set so that each body stands as tall as before with the picture's own
  proportions. Pebble's idle has 80 frames (74 before) and its sitting clip 72 (48 before, and
  the sheet is now `sit_10x8.webp`); every other clip has the frame count it had.
- The three packs' sheets are saved with a little loss in their colours (WebP quality 92 to
  95; how see-through each pixel is stays exact), because a painted picture packs far less
  tightly than flat shapes. Together they take 26 MB on disk (20 MB before) and 410 MB with
  every animation loaded (395 MB before).
- `tools/chibi_art.py`: `build_pack` and `save_sheet` take a `quality` for that.
- **Removed `characters/_chibi/`**, the drawing kit the first Lark and Rowan were drawn with:
  nothing uses it now (it is in the project's history).
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again.

### Said plainly
- **AI-generated art is now in the app.** The pictures Pebble, Lark and Rowan are made from
  were made by the author with an AI image generator, and their pixels are in every frame of
  those three buddies. The AI disclosure (`docs/AI_DISCLOSURE.md`), Help > About, the README,
  the Steam guide and the suggested answer for Steam's content survey say so. Scarecrow and
  Jester still only follow reference pictures that are not in the app.
- `docs/MAKING_CHARACTERS.md` describes both ways of making a buddy with a script: drawn from
  shapes, or from one picture as a puppet.

### Checked
- The 495 headless checks pass with the three new packs (every clip decodes, nothing is
  shrunk on loading, names, clip counts, dance names and timings unchanged).

## Unreleased: five buddies redrawn

(Pebble, Lark and Rowan were rebuilt again afterwards, from the pictures themselves: see the
section above. What this section says about how those three are drawn, and that no pixel of a
reference picture is in the app, was true of this step only. For Scarecrow and Jester it still
holds.)

### Changed
- **Pebble, Scarecrow, Jester, Lark and Rowan have new looks**, each following an AI-generated
  reference picture supplied by the author, and **every one of their animations is redrawn** (49 clips).
  Names, sizes, clips, dance names and timings are as before, so settings, saved moves and
  shared setups carry over.
  - **Pebble**: slate blue-grey with feather strokes, a tuft of three feathers, very large glossy
    eyes with lashes, a chunky brick-red knitted scarf fastened with a big button and ending in
    tassels, clawed orange feet. Hops crouch, stretch and squash; the waddle keeps its feet on
    the floor; the snow penguin in Snow Day gets a scarf of its own.
  - **Scarecrow**: more than half of him is head and hat. A big round burlap sack with sewn
    seams, button eyes with crossed thread, an orange nose and a stitched smile; a huge battered
    straw hat with a blue patch, a green band, a sunflower and his crow; an orange plaid shirt
    with blue patches, short jeans and chunky boots. He sits facing front on his bale now, and
    the crow flutters up to caw at him.
  - **Jester**: a big head on a short body; a hood red on one side and yellow on the other with
    three floppy points (a tall purple one on top) and golden bells, a studded purple band,
    green eyes and a painted purple diamond, a white petal ruff, a harlequin tunic. His marotte
    is now a stick topped with a striped ball, with no face of its own: he tosses it from hand
    to hand, and in Banana Slip it lands on his head and jingles at him.
  - **Lark** is a new character: deep brown skin, amber eyes and a wide grin, thick black locs
    with gold cuffs under a silver headband, a teal cloak trimmed in gold with tassels, a sash
    hung with charms, patterned trousers and a honey-gold lute. The locs, cloak, tassels,
    earrings and charms swing and settle. Lark sits cross-legged to play, and leaps in Grand
    Finale.
  - **Rowan** is a new character: a wine-red hood over navy hair, amber eyes and a grin, a wine
    tunic under a dark jerkin with crossed straps, a belt with a pouch, a long black cape, and a
    broad sword held high. Sword swings have a wind-up, a trail of light and a follow-through.
    He stands about an eighth bigger than the old Rowan (whose height counted his cowlick).
- Lark's and Rowan's scripts draw their own README pictures now
  (`python3 make_frames.py --showcase`), as the other picture buddies' scripts do, without Godot.
- The video tour (`docs/tutorial.mp4`) and the dancing picture at the top of the README
  (`docs/buddies.gif`) are recorded again with the new looks.
- The five packs take 36 MB on disk together (27 MB before): knit, burlap, plaid and locs
  compress less than flat colour. Memory in use is the same or a little lower.

### Said plainly
- The AI disclosure (`docs/AI_DISCLOSURE.md`), the README and the guides no longer say that no
  outside picture was a starting point: these five follow reference pictures that the author
  made with an AI image generator (they are not in the app or the repository; every frame is
  still drawn from shapes by each buddy's script). The disclosure and the suggested answer for
  Steam's content survey say so.

### Checked
- The 496 headless checks pass with the five new packs (names, heights, clip counts, dance
  names and timings unchanged; every clip decodes; nothing is shrunk on loading).

## Unreleased: no sound output while there is no sound

### Faster
- **No sound output any more.** The app has no sounds, but Godot still kept the computer's sound
  output open for it, mixing silence all day (on Linux it woke about 900 times a second to do so,
  and Godot's Windows driver works the same way). The project's audio driver is now Godot's
  "Dummy" (`audio/driver/driver`), which opens nothing. Measured with `tools/benchmark.gd` on
  Godot 4.8 RC 1 (`BENCH_STILL=1`, 150 seconds, two runs of each driver in turn, Linux with
  PulseAudio, drawing in software): one mate standing still took 16 to 18% of a core before and
  14% now, and the sound server another 1.4% before and none now; four mates took 68 to 69%
  before and 67% now. The sound thread alone took 2.7 to 3.1% of a core before and next to
  nothing now. (On 4.7.2, three runs each: one mate 17% before and 14 to 15% now.) The app no
  longer shows up among the programs playing sound, and starting it on Linux without a sound card
  no longer prints ALSA errors. On a Mac, Godot 4.8 already lets the sound system sleep while
  nothing plays (see below); now it is not opened at all. To add sounds, set the driver back to
  its default first (Project Settings > Audio > Driver, with Advanced Settings on); the tests
  fail until you do.
- **Phones keep their own sound driver** (`audio/driver/driver.android`). With "Dummy", the
  automatic build's try-out on an emulated phone failed in both runs: the app drew its room and
  then answered no touch, while Android kept saying its own system was not responding. Without
  it, the same try-out passes. Why is not known yet. Android's driver is only woken when the phone
  wants more sound (about 45 times a second), not every millisecond, so there was little to save.

### Checked
- One more automatic check (496 in all): the audio driver is "Dummy" exactly while nothing in
  the project plays sound (no sound files, and no script or scene using Godot's audio classes).
  A sound added later fails it until the driver is set back, so it cannot ship unheard; and while
  nothing plays, the driver cannot quietly go back to costing CPU.
- On 4.8 RC 1 with this change: the 496 headless checks, the desktop tour (53), the quit check
  (3 rounds) and the command-line check (43), and the try-out on an emulated phone in the
  automatic build.

## Unreleased: Achievements

### New
- Four long-term achievements, for a buddy that stays on the desktop for weeks (23 in all):
  **The Whole Gang** (meet 10 different characters), **Showstopper** (see 15 dances that belong
  to a character; the bundled buddies have 34), **Party Animal** (start 25 dance parties) and
  **A Week Together** (168 hours together). They use counters the app already kept; icons made
  by `tools/steam/make_achievement_icons.gd`.
- Steam shows a progress bar under more achievements ("7 / 15"): the moves seen, the
  characters' own dances seen, the characters met and the parties are now Steam stats too
  (`stats` in `config/achievements.json`; docs/STEAM.md says how to link each one in Steamworks).

### Changed
- **Old Friends** (24 hours together) is no longer hidden: a long goal is better seen.

### Fixed
- A count that counts different things (moves seen, characters met...) taken from Steam, from
  another computer, is no longer lowered by the next new one seen on this computer.

### Steam
- docs/STEAM.md: seed the Workshop with a few buddies of your own on launch day, or nobody can
  earn **Adopted**.

## Unreleased: Steamworks

### New
- **GodotSteam is in the project** (`addons/godotsteam/`): version 4.24, the add-on that
  connects Godot to Steam (MIT-licensed), built on Steamworks SDK 1.65, with Valve's Steam API
  libraries for Windows x86_64, Linux x86_64 and macOS. The achievements, stats, rich presence
  and Workshop code that was already in the app now has Steam to talk to. Until a Steam App ID is
  set (`steam_app_id`, or the `STEAM_APP_ID` variable of the automatic build), Steam stays off,
  as before.
- `tools/steam/get_godotsteam.sh` fetches it from GodotSteam's releases on Codeberg (they are
  no longer on GitHub), checks its SHA-256, and keeps only the platforms the app ships, without
  the editor's "updater" plug-in. 31 MB instead of 97.

### Releasing on Steam
- **No API key is needed to release**, and docs/STEAM.md (Step 4) now says what is: a build
  account (a Steam login with two Steamworks permissions), Steam Guard once per computer, and
  the depot IDs. The default branch is always put live by hand in Steamworks.
- `steam/upload.sh` uses the steamcmd of the Steamworks SDK (from
  partner.steamgames.com/downloads/list) when it is unzipped into `steam/sdk/` (git-ignored), or
  any steamcmd on the PATH or in `STEAMCMD`. `--login` logs the build account in once and prints
  the `gh secret set` commands for the automatic build.
- The automatic build's Steam job runs in a GitHub environment, `steam`: its secrets can be kept
  there, and it can ask for approval before each upload. Depot IDs can be given
  (`STEAM_DEPOT_WINDOWS`, `STEAM_DEPOT_LINUX`, `STEAM_DEPOT_MACOS`) when they are not App ID +
  1, 2, 3.

### Fixed
- Starting Steam no longer asks GodotSteam anything before Steam has started (GodotSteam
  reports an error for each such call): the start-up call's own answer says whether it worked.
- GodotSteam's "embed callbacks" setting moved (`steam/initialization/processes/`); the app reads
  the new place as well as the old one, and runs Steam's callbacks itself whenever it started
  Steam itself.

### Checked
- The real GodotSteam is checked to have all 22 calls and 4 signals the app uses, each taking the
  number of arguments the app gives it (`tests/run_tests.gd`, 493 checks), and to load on Windows
  (`tests/check_native.gd`, in the automatic build) and Linux.
- Windows, Linux and macOS exports carry it (next to the program; in `Contents/Frameworks` on
  macOS). The exported Linux build runs; given an App ID with Steam not running, it says so and
  carries on.

## Unreleased: Godot 4.8 (release candidate 1)

### Changed
- **Made with Godot 4.8 RC 1** instead of 4.7.2. 4.8 is not final yet; this is the work done
  ahead of it. `project.godot` says 4.8, and the automatic build gets Godot from
  `godotengine/godot-builds`, which has every release candidate as well as every stable release
  (`GODOT_VERSION` and `GODOT_STATUS` in `.github/workflows/build.yml` choose one).
- Nothing in the app had to change: every script parses, every check passes, and the
  DesktopWatch library built for 4.7 loads in 4.8 as it is (`compatibility_minimum = "4.7"`).
  The only file 4.8 rewrote is `icon.svg.import` (two new import options).
- The automatic build's Android step named Godot's settings file after the version with its
  last part cut off, which worked for 4.7.2 (4.7) but would have given "4" for 4.8. It now
  takes the first two parts.

### New, with what 4.8 adds
- **Searches forgive typos.** When a search on Buddy Studio's Help or Labels tab finds nothing,
  it shows what is closest instead (words the help pages use, or label names) and says so:
  "Nothing has "dnace". Showing "dance"." (Godot 4.8's `FuzzySearch`.)
- **A game played with a gamepad leaves the mates alone.** While another window has the focus,
  controller buttons no longer reach the app (`input_devices/joypads/ignore_joypad_on_unfocused_application`,
  GH-120399; Godot turns it on by itself only in new projects). In the Steam Deck's gaming mode
  the app has the focus, so its controls work as before.
- **Long captions shrink instead of being cut off.** A caption in Buddy Studio's forms that is
  too long for its place (renamed or translated on the Labels tab, say) now gets smaller text,
  down to 11 px, before any of it is cut off; so do the narrow (phone) Studio's title and the
  status line. Text that fits keeps its size. (`Label.resize_font_to_fit`.)

### Free with 4.8 (nothing to change)
- The brain and drawing speed-ups below.
- Windows: very fast mice (1000 Hz and more) no longer cause stutter or CPU spikes while the mouse
  moves over the mates (GH-109639; on unless
  `input_devices/compatibility/windows/disable_raw_event_bulk_processing` is set). (Corrected later:
  that fix came with 4.7.2 already; 4.8 adds smaller ones on top of it.)
- macOS: the sound system sleeps when nothing plays (GH-117162). The app plays no sound at all,
  so on a Mac that is a saving all the time it runs. (Not measured here: no Mac to measure on.)

### Looked at, and not used
- **Mipmaps that keep alpha coverage** (`Image.generate_mipmaps(…, preserve_alpha_test_coverage)`).
  Tried on every buddy and drawn at mate sizes, they came out faded (Kori's ice turns ghostly,
  most of all on a dark desktop): they are meant for cut-out textures, not see-through drawings
  like these. They also take 60 to 150 times as long to make (12 to 25 ms a frame instead of 0.1
  to 0.4), which would slow down every animation's loading. The usual mipmaps stay.
- **Desktop notifications** (Windows only, GH-121711): the mates already announce things
  themselves, on every system.
- **Taskbar progress** (GH-121505): it shows the Godot editor's own progress, not a project's.
- Raycasts that do not allocate, Trail3D, decals, contact shadows and ambient occlusion,
  texture streaming, bone and compositor changes: physics and 3D, which the app does not use.
- AnimationNodeObservers and Makima interpolation: they are for AnimationTree and animation
  tracks; the mates are moved by their own brain, from picture sheets.
- Pseudolocalization: it works on Godot's translations, and the app's words come from its own
  labels (`config/labels.json`, renamed or translated on the Labels tab).
- Theme sounds: the app has no sounds, and a desktop buddy should not click at you.
- .NET 10: the app is all GDScript. Per-architecture macOS exports: the Mac build stays
  universal (Apple silicon and Intel in one download).

### Faster (measured with `tools/benchmark.gd`, same project and machine, 4.7.2 then 4.8 RC 1)
- What each mate thinks every frame (its brain, all GDScript) takes 45% less time: 15 µs a
  frame instead of 27, for every buddy. This is 4.8's faster property access (GH-122596).
- The drawing scripts take about 8% less time. Loading buddies and writing and reading GIFs
  take the same time (within 2%).
- The whole app uses the same CPU and draws at the same frame rate (most of its time is the
  graphics driver drawing the windows), and an exported Linux build uses the same memory
  (369 MB against 374 MB, one mate).

### Checked
- On 4.8 RC 1: the 492 headless checks (9 of them for what is new with 4.8: the typo-forgiving
  searches, the controller setting and captions that shrink), the desktop tour (53), the
  command-line check (43), the quit check, and Windows, Linux, macOS (still universal: arm64
  and x86_64) and Web exports. The exported Linux build runs and quits cleanly.
## Unreleased: Scarecrow and Jester

### New
- **Scarecrow**, a friendly scarecrow with a burlap sack for a head, odd button eyes, rose
  patches for cheeks and a stitched smile, in a floppy straw hat with a sunflower, a patched
  flannel shirt and roped jeans, straw poking out at every cuff, and a little crow on his hat
  for company. He sways in the breeze, catches a straw that slips out of his sleeve, sits on a
  hay bale with the crow on his hand, and naps with his hat over his eyes. He hops on every beat
  of the built-in moves (**Hay Shake**) and has three dances of his own: **Hoedown**,
  **Straw Storm** (windmill arms until his stuffing bursts out, and he stuffs it back in) and
  **Harvest Moon**, ten seconds of waltzing with a glowing pumpkin under a big orange moon. Pick
  him under **Character**, or start with `-- --character scarecrow`.
- **Jester**, a court jester in red and sunflower yellow, one colour on each side: a hood with
  three floppy points and golden bells, a cream ruff, a tunic of diamonds and violet shoes that
  curl up into a bell. He skips, rings his bells, tosses a ball and catches it, winks, bows, puts
  on a puppet show with his marotte (a tiny jester's head on a stick, who talks back) and naps
  with a point of his hood over his eyes. He jigs on every beat of the built-in moves
  (**Jingle Jig**) and has three dances of his own: **Juggling Act** (three balls, and one comes
  down on top of his head), **Cartwheels**, and **Banana Slip**, ten seconds of a banana peel, a
  fall, stars, a marotte that laughs at him and a jig to make up. Pick him under **Character**,
  or start with `-- --character jester`.
- Both are original characters, drawn entirely by `characters/<id>/_source/make_frames.py` with
  `tools/chibi_art.py`: Scarecrow takes about 138 MB with every animation loaded and 6 MB on
  disk, Jester about 141 MB and 4.4 MB. The README, the About page, the help, the guides and the
  AI disclosure name them.

### Fixed
- **The app could fail to close.** Now and then, quitting right after mates had switched buddy
  (seen in long runs with four mates, two at once on a busy computer) left the process running
  for good, with nothing on screen. As the app quit it let go of every animation, and the mates'
  last frame asked for them all again; if two of those were being decoded at once, one was still
  waiting for a thread when Godot shut its thread pool down, and Godot then waits forever. That
  last part is a bug in Godot itself (4.7.2, 4.8 RC 1 and its master branch: two low-priority
  tasks still running at quit are enough). Now all the app's background work goes through one
  place (`app/background_work.gd`): once quitting begins nothing new starts, what had started is
  waited for, and a closed buddy draws and decodes nothing more. Every way out of the app (and of
  the tests, the benchmark and the video tour) goes through it.

### Changed
- The video tour (`docs/tutorial.mp4`, now 81 s) and the dancing picture at the top of the
  README (`docs/buddies.gif`) show all ten buddies: the first five dancing in step, then the
  other five, each in a dance of its own. `tools/tutorial/render_video.sh` now makes both.

### Checked
- 26 more automatic checks (472 before the fix above): both load with every animation, with their names,
  heights, dances and timings; their own dances are drawn at full size and nothing is shrunk on
  loading; and each lives a simulated minute and a half like the others.
- The command-line check runs `--check-character` on both (43 checks), and the desktop tour
  turns a mate into each (53 checks).
- A **quit check** (`tests/desktop/quit_check.sh`, also in the automatic build): five mates
  switch buddy again and again, then the app quits while their new animations are being decoded,
  and it must close by itself within 20 seconds, with no background work left. Before the fix it
  never closed (5 rounds of 5); now it closes within a second, also with every core busy (10 of
  10). Eleven more automatic checks (483 in all) cover the background work stopping, a closed
  buddy staying closed, and the library reading a buddy afresh after closing them all.

## Unreleased: lighter on the computer, and checked from end to end before launch

### Faster
- **Measured with everything below in** (the frame-rate governor of "out of the way, sharp
  everywhere" included; `tools/benchmark.gd`, 15 seconds each, Linux drawing in software): one
  mate took 19% of a core before, and now 11% standing still and 15% going about; four mates
  going about 111% before and 83% now; four dancing 133% before and 105% now.
- Each mate asked the window system for the screen's size and usable area every frame, a round
  trip that took over a quarter of a millisecond on Linux. The mates now share one reading,
  renewed every second.
- Characters drawn in code (Remix) take 40% less time to draw, and the shadow and effects under
  every buddy 35% less: the shapes are built from cached pieces and native operations, giving
  exactly the same triangles as before (a test checks 1200 shapes against the old code).
- Loading a buddy's animations is about twice as fast: the frames are prepared on several
  threads at once. Opening Dracula went from 0.46 s to 0.19 s, and his slowest dance, Night
  Flight, from 0.81 s to 0.32 s. Opening a buddy also checks each animation by reading its
  picture instead of preparing it in full.
- Writing GIFs is about 2.5 times as fast and reading them about 1.5 times, on several threads.

### Fixed
- A mate whose menu had been opened was never freed when it was taken off the desktop: the menu
  kept itself, the mate's brain and its character alive. The app now quits with nothing left
  behind.
- `--import-inbox` said "Nothing waiting" about something put in the inbox a moment before it
  ran, and left it there. It now waits a few seconds for it and adds it.
- Double-clicking a dancing mate to stop it failed about one time in four. Its window slides
  along as it dances, and the window system only counts two presses as a double-click when they
  land in the same place in the window. Double-clicks are now told by where the presses land on
  the screen, and a click still counts where a moving mate was a moment ago (0.6 s) instead of
  going to whatever is behind it. 80 double-clicks in a row on dancing mates all stopped them
  (9 of 12 before).

### Checked
- A **desktop tour** (`tests/desktop/desktop_tour.gd`) starts the real app in a window and uses it
  with a real mouse: clicks, a double-click, a drag and a throw, the menu, sizes and characters,
  several mates and the party, a dropped GIF and the inbox, every Buddy Studio tab, and the frame
  rate following what is on screen (51 checks). It removes the buddies and files it added.
- A **command-line check** (`tests/desktop/command_line_check.sh`) runs every option (41 checks).
- Both run in the automatic build, after the 446 checks of `tests/run_tests.gd` (10 more).
- `tools/benchmark.gd` measures loading, drawing, GIFs and the whole app, and memory over time.

## Unreleased: Lark the bard and Rowan the swordsman

### New
- **Lark**, a bard: a copper bob and one braid, freckles, a teal cap with a gold band and two
  feathers (a long cream plume tipped in scarlet, a small barred one), lace at her throat,
  slashed puffed sleeves, a laced teal bodice trimmed with gold, a plum skirt over a lace
  petticoat, striped stockings, laced boots, and a honey-coloured lute with a carved rosette and
  a red bow, which she plays. Ten clips: she riffs and sings as she stands about,
  plays on her lap, naps hugging the lute with her cap over her eyes, and has four dances,
  **Strum Along**, **Ballad**, **Jig** and **Grand Finale**. Her braid, feather and ribbon swing
  on springs.
- **Rowan**, a swordsman: spiky chestnut hair with a cowlick, a plaster on his cheek, a long
  crimson scarf, a riveted steel breastplate with a rowan leaf on it over a navy tunic, a steel
  shoulder guard, leather bracers, and a steel sword with a sapphire in its gold cross-guard,
  which he carries on his shoulder and twirls. Nine clips: he polishes the blade when he sits, dozes with a bubble at his
  nose, and has three dances, **Sword Swing**, **Whirlwind** (two blurred turns in a ring of
  wind) and **Knight's Salute**. His scarf and cowlick swing on springs.
- Both are original characters drawn by scripts out of shapes (`characters/lark/_source`,
  `characters/rowan/_source`), with no picture behind them, like Kori and Ember. They take the
  roles DeskDancer's Lyra and Sprig have there (neither can come over: Lyra is an artist's
  drawing, and Sprig is fan art), and share nothing with them beyond the roles; each
  `_source/README.md` sets out the differences.
- `characters/_chibi/chibi.py`: the drawing kit they share: every part lit the same way (soft
  cel shadows in two depths with hue-shifted colours, a gradient, a cool rim of light, coloured
  outlines heavier on the shadow side, shadows cast from part to part, shine on hair, a line
  round the whole figure), faces, arms that reach, springs, notes and sparks, and sprite sheets
  and character.json, drawn on every processor there is.
- `tools/showcase.gd` draws a buddy in a row of poses with the app's own renderer; it made
  `docs/lark.png` and `docs/rowan.png`.

### Changed
- The About page, the README and `docs/AI_DISCLOSURE.md` name every buddy, and say which are
  drawn by scripts written with Claude (Kori, Ember, Pebble, Sherlock, Dracula, Lark, Rowan).
- The Steam job ships every buddy, unless the repository variable `STEAM_CHARACTERS` names the
  ones to ship.

### Removed
- **Sprig**, brought over from DeskDancer in "Sprig, and choosing which buddies a build ships
  with" below: he is fan art of a Nintendo character, so he cannot go into a build that is
  sold. He stays in DeskDancer; Rowan, an original swordsman, takes his place here. Choosing
  which buddies a build ships with, the character packs and the converter stay.

### Checked
- 23 more automatic checks: Lark and Rowan load, every clip decodes, their dances are listed in
  order, both live a simulated minute and a half like the others, and the drawing kit's folder
  is not taken for a buddy. Sprig's 11 went with him, and the character pack test installs Lark
  instead (436 in all).

## Unreleased: out of the way, sharp everywhere, and honest about how it was made

### New
- **DesktopWatch**, a small C++ GDExtension (`native/desktop_watch`, built into
  `addons/desktop_watch/bin` for Windows and Linux) that asks the desktop what it is doing:
  which window is in front and whether it is full-screen (Windows: `GetForegroundWindow`,
  `GetWindowRect`, `MonitorFromWindow`; Linux/X11: `_NET_ACTIVE_WINDOW`,
  `_NET_WM_STATE_FULLSCREEN`), whether the computer is on battery, and X11's interface scale.
  It only polls; no hooks, no DLL injection, no reading other programs' memory, so anti-cheat
  software has nothing to flag. The app works without it (macOS, or a build without it): those
  features are then simply not offered.
- **Hide during full-screen games and videos** (Settings > On the desktop, on by default): mates
  on that screen step aside, stopped, until it closes, and come back where they were. A maximised
  ordinary window does not count. The app's main window, which Godot cannot hide, is minimised,
  or moved out of sight where the system will not minimise it.
- **Click-through, reworked.** The pointer is polled (no mouse hooks) and only the mate takes
  clicks. On Windows, where Godot's click-through region also clips drawing, the window keeps all
  of itself and only a small square around the pointer lets the click through, so sparkles and
  shadows are no longer cut off and a dancing mate no longer swallows clicks on its empty space.
- **Let every click through** (ghost mode): from the menu or the tray icon (and only where there
  is one, as it is the way back). Every click passes the mates, which fade while the pointer is
  near.
- **Per-monitor DPI scaling.** On Windows, DesktopWatch makes the app per-monitor DPI aware
  before Godot opens a window (Godot 4.7 asks for "system" awareness, which blurs windows on a
  second screen with another scale); opt out with the project setting
  `desktop_watch/per_monitor_dpi = false` or `DESKTOP_WATCH_DPI=system`. Buddy Studio, menus and
  message boxes are now drawn at the scale of the screen they are on (before, they were tiny on a
  150% or Retina screen) and follow a window to another screen. **Interface size** on the
  Settings page overrides it.
- **A frame-rate governor**: the Smoothness cap while a mate moves, 30 while they rest, 15 while
  they sleep, 5 while they are all out of the way of a full-screen game. **Save power on
  battery** (on by default) caps it at 30 on battery (Windows via DesktopWatch, Linux from
  `/sys/class/power_supply`, macOS from `pmset`). Buddy Studio on its own (`--studio`) uses
  Godot's low-processor mode.
- **THIRD_PARTY_NOTICES.txt**: every open-source license in the build, written next to the
  program in every desktop package and Steam depot (`tools/write_notices.gd`), the same as Help >
  Open-source licenses. DesktopWatch's own notices (godot-cpp; MinGW-w64 and GCC runtimes) are in
  `addons/desktop_watch/LICENSES.txt`.
- **AI disclosure**: [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md), a "Made with AI" section on
  the About page and in the README: most of the app was written by Claude, Anthropic's AI model,
  in Claude Code, directed by David Li; no AI image or sound generator made its art. With
  suggested answers for Steam's content survey.
- Automatic builds: a job that builds DesktopWatch from source, and one that loads it in Godot's
  Windows build on Windows (`tests/check_native.gd`).
- The Linux library is built with Zig for glibc 2.28 (`zig=yes`), so it loads on older
  distributions and in Steam's Linux runtime (a plain build on Ubuntu 24.04 needed glibc 2.38).
  It exports only its entry point and stays loaded until exit, which keeps the program from
  crashing on the way out; the automatic build checks both.

### Changed
- The Web, Android and macOS export presets leave out `addons/desktop_watch/`; `native/` is
  ignored by Godot (`.gdignore`).
- Help: the menu, Settings and Troubleshooting pages cover the new switches.

### Checked
- 24 more automatic checks (424 in all): the extension loads and answers, the full-screen watch,
  the keyhole polygon (by the even-odd rule), the frame-rate governor, power on Linux and macOS,
  the new settings, and Studio windows following the interface size. By hand, on a virtual X11
  desktop with a window manager: a full-screen window in front is seen and the mate steps aside
  and comes back; Buddy Studio and menus at 150%.

## Unreleased: ready for Steam

### New
- **Achievements**: 19 of them, unlocked just by living with the buddies (a click, a throw,
  every dance move, a dance party, an hour together, making a buddy...). The buddy that earned
  one says so above its head, with confetti, and the Settings page lists them all with each
  one's progress. They work in every build and are saved in `user://achievements.json`; the
  list is `config/achievements.json`. `"achievements": false` in `config/buddy_config.json`
  switches them off.
- **Steam, optional** (`app/steam.gd`), through the GodotSteam add-on, which the project looks
  up by name so it still opens, runs and passes its tests without it. With the add-on and an App
  ID (`"steam_app_id"`): Steam achievements and stats (achievements unlocked before are sent on
  the first run, and ones from another computer are brought here), rich presence ("Dancing the
  Moonwalk with Kori"), and starting again through Steam when started some other way.
- **The Steam Workshop**: buddies a player subscribed to appear under **Character** and in Buddy
  Studio, read-only (`workshop-<item number>`). Buddy Studio's Buddies tab has **Share on the
  Steam Workshop...** for the player's own picture buddies: a clean copy without working files,
  a preview picture, title, description and visibility, and **Update it** next time. Workshop
  buddies are pictures and JSON only and, like every buddy, are never run as code.
- **A tray icon** that opens the menu, with **Call the mates back** for mates lost on a screen
  that was unplugged.
- **Start when I log in** (Settings > On the desktop), off until switched on: a registry value
  on Windows, a launch agent on macOS, a desktop entry on Linux.
- **Smoothness** (Settings > What the mates do): the app now draws at most 60 frames a second
  out of the box, instead of as fast as the screen refreshes (144 or 240 times a second on some
  screens), for a pet that is on screen all day. 30, and "as smooth as the screen", are offered.
- **Open-source licenses** in the help, made from what is in the build: Godot's MIT license, the
  libraries inside Godot, and the license file of every add-on. The desktop export presets now
  include `addons/*/license*`.
- **Steam Deck**: in gaming mode (gamescope) the mates live in one landscape window, as on a
  phone.
- **Shipping to Steam**: [docs/STEAM.md](docs/STEAM.md) (setting up Steamworks, the store-page
  checklist, Steam Cloud, the AI disclosure, what to test), `steam/upload.sh` and a SteamPipe
  build template, the rich presence texts, and 256 x 256 achievement icons
  (`tools/steam/make_achievement_icons.gd`). Pushing a `v...` tag uploads Steam builds to a beta
  branch when the repository has `STEAM_APP_ID` and the upload secrets; only those builds carry
  the App ID.
- A new help page, **Achievements and Steam**.

### Changed
- The Web and Android export presets leave out `addons/godotsteam/`.
- `MateBrain` has a `happened` signal (clicks, wake-ups, dances, moves, throws, naps).

### Checked
- 52 more automatic checks (400 in all): achievements, the frame rate, start at log-in files,
  the licenses page, the Steam Deck mode, and Steam with a stand-in for GodotSteam (starting
  up, the older start-up call, achievements waiting for Steam's stats, rich presence, the
  Workshop list, sharing and updating an item).

## Unreleased: Pebble the penguin

### New
- **Pebble**, a round little penguin with big glossy eyes, a tuft of feathers on top and a
  knitted coral scarf, who treasures a smooth stone. It waddles, bounces for joy, tilts its head,
  sits admiring and polishing its pebble, and naps hugging it with a sleepy bubble at its beak.
  It flaps its flippers on every beat of the built-in moves (**Flipper Flap**) and has three
  dances of its own: **Belly Slide**, **Fish Snack** (catching a fish thrown to it) and
  **Snow Day**, ten seconds in which it catches snowflakes, sneezes, and builds and cuddles a
  little snow penguin like itself. Pick it under **Character**, or start with
  `-- --character pebble`.
- An original character, drawn entirely by `characters/pebble/_source/make_frames.py` with
  `tools/chibi_art.py`. About 137 MB with every animation loaded, 3 MB on disk.

### Checked
- 13 more automatic checks (348 in all): Pebble loads with every animation, with its name,
  height, dances and timings; its own dances are drawn at full size and nothing is shrunk on
  loading; and it lives a simulated minute and a half like the others.

## Unreleased: Sherlock and Dracula

### New
- **Sherlock**, a pocket-sized detective in a deerstalker and a tweed Inverness coat, with his
  magnifying glass: he looks about through it (his eye huge behind the lens), examines his
  shoes when he sits, and naps with his hat over his eyes. He waves the glass on every beat of
  the built-in moves (**Glass Wave**) and has three dances of his own: **Violin Solo**,
  **Elementary!** and **On the Case**, a ten-second mystery that ends with a kitten riding on
  his hat. Pick him under **Character**, or start with `-- --character sherlock`.
- **Dracula**, a little vampire count in a cape that is black outside and crimson inside, with
  a pet bat that hangs from his collar and now and then flies a lap round his head. He sips from
  a goblet when he sits, naps wrapped in his cape, and folds his arms, not amused, when he is
  picked up. He flings his cape wide on every beat (**Cape Swish**) and has two dances of his
  own: **Bat Swarm** and **Night Flight**, ten seconds as a bat under a crescent moon. Pick him
  under **Character**, or start with `-- --character dracula`.
- Both are original designs of public-domain characters, drawn entirely by the scripts in their
  `_source` folders with `tools/chibi_art.py`, a set of drawing tools any picture buddy drawn
  by a script can use: smooth shapes, cel shading and rim light, eyes, brows and mouths, arms
  that bend at the elbow, cloth that swings on springs, and the writing of the sheets, their
  `.import` files and `character.json`. Their long dances are saved at fewer pixels and drawn
  back up to size, so each buddy takes about 140 MB with every animation loaded and under 4 MB
  on disk. `python3 make_frames.py --showcase` draws their pictures in the README.

### Checked
- 26 more automatic checks (335 in all): Sherlock and Dracula load with every animation, with
  their names, heights, dances and timings; their long dances are drawn at full size and no
  animation is shrunk on loading; and both live a simulated minute and a half like the others.

## Unreleased: Sprig, and choosing which buddies a build ships with

### New
- **Sprig**, the little swordsman in a green cap, comes over from the DeskDancer desktop app:
  every animation (Sword Pump, the Spin Attack, idle, walk, kneeling, napping, carried) with
  its frames and frame times exactly as they are there. Pick him under **Character**, or start
  with `-- --character sprig`.
- **Choose which buddies a build ships with**: `python3 tools/choose_characters.py kori sprig`
  leaves the others out of every export preset (`--all` puts them back). The automatic build
  takes the same choice when run by hand. Remix always ships.
- **Character packs**: the automatic build zips every buddy on its own
  (`BuddyStudioDesktop-character-<id>.zip`, also attached to releases), so a player of a build
  without that buddy adds it by dropping the zip on a mate.
- `tools/convert_animation.py` can save the sheets as WebP (`--format webp`, much smaller for
  painted art), write the `.import` files a shipped buddy needs (`--import-files`) and take the
  converted files away (`--remove-originals`). It is how a buddy of the desktop app comes over.

### Fixed
- `tools/convert_animation.py` read every frame of an animated WebP as lasting 0.1 s (the
  picture library it uses does not report WebP frame times), which changed the speed of every
  WebP it converted. It now reads the times from the file. Long animations whose frames divide
  into only two columns are no longer laid out as a strip thousands of pixels tall.

### Checked
- 12 more automatic checks (309 in all): Sprig loads with every animation and its timings, he
  lives a simulated minute and a half like the others, and a character pack made from a
  shipped buddy installs with every animation.

## Unreleased: a review before release

The whole app was read through for the things that only show once it is in people's hands:
lost settings, files from strangers, and running all day. Thirty-three automatic checks were
added with the fixes (297 in all).

### Your files
- **Nothing is lost to the new name.** Settings, buddies, renamed labels and AI keys kept in
  the old `DeskDancer` user folder are moved into the `Buddy Studio Desktop` one the first time
  the app starts (`app/user_files.gd`). Nothing already in the new folder is replaced.
- **AI keys saved before the rename are read again.** The rename had also changed the password
  the key file is locked with, so the old file could not be opened, and the next save wrote
  over it.
- **Settings are written whole or not at all.** The file used to be emptied and then filled, so
  closing the computer at the wrong moment left an empty file and the app quietly started again
  from its defaults. A file that cannot be read (settings, the folder settings, AI keys) is now
  kept as `<name>.unreadable` before anything is saved over it.
- **Buddy Studio on its own and the mates no longer undo each other's settings.** Each used to
  write the whole file as it remembered it; now a save takes over what the other one changed.

### Fixed
- **AI keys: the list of models could never be fetched.** The reply was turned into a piece of
  text on its way to the tab, which stopped with an error and stayed on "Working...". A model
  name typed by hand is now kept when it is finished, not letter by letter, and an empty box
  means the usual model again.
- **A mate on a monitor that is unplugged** stayed on a screen that no longer existed, out of
  sight for good. It now moves to the main screen.
- **The inbox** added the same file again every few seconds (a new copy each time, in "new"
  mode) when it could not move it away afterwards, for instance while another program had it
  open. It now waits until the file changes.
- **Updating a buddy** with a picture whose file name differs (`walk_4x1.png` over
  `walk_2x1.png`) reported success and went on using the old picture.
- **A new buddy named like one that comes with the app** (a picture called `kori.png` dropped
  on a mate) took Kori's place in the menu. It is now called `kori-2`.
- **Help in a build that hides Settings** led to the Settings page through its Help button.
  Such a build's Help now opens the help alone.
- **The command line:** an option with its value missing (`--add-character` and nothing after
  it) started the mates and never finished; it is now an error, with exit code 2, as are a
  `--config` file that is not there and an unknown `--format`. `--check-character` exits with 1
  when it finds a problem. `--to` with a plain folder name means that folder where the
  command is run, like `--out`.
- **Help pages:** a file name such as `*.png` in a code span was shown as italics, and a
  characters folder with `*`, `|` or `[` in its name broke the page it was shown on.
- A file dropped on the app after the first mate had been removed (phones, `--inside`) was
  added without a word, with an error in the log.

### Safer with files from strangers
- **Only pictures are taken from a download.** A .zip or folder dropped on the app is searched
  for pictures, GIFs, `character.json` and text notes; scripts, scenes and anything else are
  left out, and the report says so. (In a project that keeps its buddies inside `res://`, a
  script in a download would have been run.)
- **An animation's name can no longer be a path.** A `character.json` naming a clip
  `dance/../../x` could make an export, or a sprite added in Buddy Studio, land outside its
  folder. A clip's picture must also be inside the buddy's own folder.
- **Memory:** a GIF of a few kilobytes could ask for tens of gigabytes (every frame was kept
  whole, with no limit on the total), and so could a `character.json` listing the same large
  rectangle many times. Both now have a budget, a PNG that claims to be enormous is refused
  before it is unpacked, and a GIF that is too big says how many frames of its size would fit.
- **AI requests** do not follow redirects (the key travels in a header), and a reply has a
  size limit.

### Running all day
- The app draws at most 60 times a second, instead of as fast as the monitor refreshes.
- The Documents and Desktop folders are looked up once, not on every inbox check (on Linux
  each lookup started another program).
- The log file is added to, instead of being read and rewritten whole for every line.

### Builds
- The tutorial recorder (`tools/tutorial/`), the guides' pictures and the project's tooling
  files are no longer packed into the builds.
- `tools/tutorial/render_video.sh` refuses to run over an `override.cfg` of your own instead of
  replacing and then deleting it.

### Not changed, and worth knowing
- The Android and macOS app IDs are still `com.example.buddystudiodesktop`. An app store needs
  an ID of your own; changing it later makes the stores treat it as a different app.
- On Android the rename made a different app, so a phone keeps the old one and its buddies
  next to the new one; one app cannot read another's files there.
- The web build still takes the desktop's path (windows that move about), which a browser does
  not offer. It was not tried in a browser for this review.

## Unreleased: model lists, and a fix in the Animations tab

### New
- **AI keys: models are picked from a list.** Saving a key (or pressing **Refresh the list**)
  fetches the models that key can use from Google or Anthropic (free; nothing is fetched
  otherwise), recommended ones first, then the newest. The list is kept with its date. Until
  then, or when the provider cannot be reached, a built-in backup list is offered
  (`AiKeys.FALLBACK_MODELS`). **Other (type its name)...** still takes any model name, and a
  model chosen earlier always stays in the list.

### Fixed
- **Animations tab:** a new animation, or a newly chosen picture, now takes its grid from the
  file name (`walk_8x1.png` is 8 x 1), as the app does when it loads a character. Before, it was
  left at 1 x 1, so a whole sprite sheet counted as one frame and **Show the whole picture**
  had nothing to show; ticking and unticking it changed nothing.
- **Show the whole picture** now works for any animation made from one file, and is greyed out
  for one made from a folder of separate frames (which has no single picture to show).

## Unreleased: Buddy Studio Desktop

### Changed
- **The app is now called Buddy Studio Desktop.** Window titles, menus, the help, the credits and
  every guide use the new name; Buddy Studio keeps its name as the app's editing window.
- Program and download names: `BuddyStudioDesktop.exe`, `.x86_64`, `.app` and `.apk`, and
  `BuddyStudioDesktop-windows-x86_64.zip` and so on. The Buddy Studio launchers in the automatic
  builds are `Open Buddy Studio.cmd` (Windows) and `open-buddy-studio.sh` (Linux).
- The app's user folder is now `Buddy Studio Desktop` (Windows `%APPDATA%\Buddy Studio Desktop`),
  and its log `buddy-studio-desktop.log`. Settings, buddies and AI keys saved by an earlier
  version are moved over from the old folder the first time the app starts (see the review
  above).
- App IDs are `com.example.buddystudiodesktop` (macOS and Android); the main class is
  `BuddyDesktopApp`.
- The About page and README credit David Li only; links to code hosting were removed. (The
  automatic build still downloads Godot itself from Godot's official release page.)
- On a phone, and in the Settings-only window, the page's heading is just "Settings", so it
  fits beside the Help and Close buttons.

## Unreleased: tutorials, a video, and a guide for programmers

### New
- **A video tour** (`docs/tutorial.mp4`, 75 s): the buddies and every tab of Buddy Studio,
  recorded from the app itself by a scripted scene (`tools/tutorial/tutorial_video.tscn`) with
  Godot's Movie Maker. `sh tools/tutorial/render_video.sh` records it again after any change.
- **`docs/TUTORIALS.md`**: six step-by-step tutorials with screenshots, from a first buddy made
  from a GIF to a branded app with builds for every platform.
- **`docs/EXTENDING.md`**: for programmers. How the code fits together, the house rules, where
  to make each kind of change, and tutorials for adding a dance move, a setting, a menu item, a
  Buddy Studio tab, a command-line job and a help page. Every tutorial was followed in a copy of
  the project, exactly as written, with all the automatic checks passing afterwards.
- `docs/buddies.gif` at the top of the README.

### Changed
- Every public function now has a doc comment (38 were missing, mostly overrides).
- Two checks no longer assume there are exactly 15 dance moves, so adding one only needs the
  move-count check changed.

## Unreleased: help inside the app

### New
- **Help inside the app**: right-click a mate > **Help...**, or Buddy Studio's new **Help** tab.
  Thirteen pages (getting started, the menu, Settings, adding and making buddies, Buddy Studio,
  exporting, AI prompts and keys, renaming, where every file is on this computer, the command
  line, troubleshooting) with a search box. On a phone, and in the Settings-only window, a
  **Help** button swaps the Settings page for the help.
- The pages are plain text files in `config/help/` (a little Markdown, turned into rich text by
  `toolkit/help_pages.gd`), with this computer's real folders filled in, so builds can rewrite
  or translate them.
- **About and credits**: right-click a mate > **About Buddy Studio Desktop...**, the last help page, the
  README and `--help` credit David Li, with davidli012345@gmail.com for more information
  (`app/credits.gd`).
- New automatic checks for the help pages and credits.

## 1.5.0: Ember

### New
- **Ember**, a ball of fire with a flame on its head: a third buddy, under **Character** (or `-- --character ember`). Its flame never keeps
  still, it glows, lets embers drift up, burns down to a flicker with a wisp of smoke when it
  naps, and has three dances of its own: **Flare Up**, **Hot Potato** and **Fireworks**. Ten
  animations, 294 frames, about 5 MB.
- Ember's script (`characters/ember/_source/make_frames.py`) draws every frame and saves
  sprite sheets instead of animated WebP files. The sheets are single **WebP** pictures: for a
  buddy made of glow and flame they are about a sixth of the size of PNGs.

### Fixed
- The faint outside of a soft glow or shadow (pixels less than 5% visible) was cut off a
  picture buddy's frames, leaving a straight edge through it. It is now kept. It still does
  not count towards the buddy's size or where its feet are, so nothing moves or changes size.

### Checked
- 13 more automatic checks (245 in all): Ember loads and every animation decodes, its dances
  are listed in order, the edge of its glow is kept, and it lives a simulated minute and a
  half like the other two.

## 1.4.0: the AI features are back

1.3.0 took the AI features out. They are back, as they were in 1.2, on top of the faster Studio.

### Back
- **AI prompts** tab in Buddy Studio, `--ai-prompt` on the command line, `toolkit/ai_prompt.gd`,
  `config/ai_prompts.json`, Kori's sample brief and [docs/AI_PROMPTS.md](docs/AI_PROMPTS.md).
  As before, writing a prompt calls no AI: it is text to copy into any tool.
- **AI keys** tab: each user can add their **own** Google Gemini or Anthropic key, to have
  descriptions written and (with Gemini) pictures drawn and added. The toolkit still ships with
  no key, asks before every request, and `"allow_api_keys": false` in
  `config/buddy_config.json` takes the feature out of a build. (A key saved by 1.1 or 1.2 is
  found again.)
- The Animations tab's **AI prompt for this animation** button.

### Changed
- Both tabs are made the first time they are shown, like every other tab, so Buddy Studio still
  opens as fast as in 1.3.0 and builds nothing for AI until someone looks at it.
- A request Claude declines is now explained ("declined this request") instead of reported as
  an empty reply, and Claude is given more room to answer (up to 16,000 tokens instead of
  4,096), so a model that thinks first is less likely to be cut short.
- Phones and tablets are unchanged: the Android build shows the Settings page only, has no AI
  tab, and cannot contact an AI service.
- 38 more automatic checks (232 in all): the AI prompts and keys, the two new replies, the AI
  tabs opening, a build without the keys tab, and the animation editor's prompt button.

## 1.3.0: a clean Settings page, no AI, and phones

### New
- **Settings page**: right-click a mate > **Settings...** One page with the switches and tempo,
  **where your characters are saved** (Open folder, Copy path, Change..., Use the usual folder,
  Add a character from a file...), and **how settings are saved** (as you make them, or with
  Save now; Reset to defaults; where the settings file is). It is Buddy Studio's first tab, and
  the whole window in builds that hide the Studio (`tools/studio/settings_tab.gd`).
- **Phones and tablets**: an **Android** export preset and build. The mates live inside the
  app's own window (`ui/mate_room.gd`), a finger does what the mouse does (hold it on the mate
  for the menu), and the Settings page fills the screen with a smaller feature set.
  `app/platform.gd` decides what a phone leaves out; `--inside` tries it on a computer.
- **Adding a character on a phone**: Settings > Add a character from a file... uses the phone's
  own file picker; `BuddyImporter` reads the "content://" addresses it hands back.
- **Automatic Android build**: the workflow builds `BuddyStudioDesktop-android.apk`, then installs a
  copy of it on an emulated phone and tries it with a "finger" (`.github/android/smoke.sh`):
  the room, the Settings page, a switch, adding a character from a GIF with the phone's file
  picker, the Back button.
- `"settings_in_menu"` in `config/buddy_config.json`; `--inside` on the command line.
- "Save changes as I make them" can be switched off (`auto_save` in `settings.json`).
- 41 new automatic checks; the 32 that covered the AI code went with it (194 in all).

### Removed
- **All AI features**: the AI prompts and AI keys tabs, `toolkit/ai_prompt.gd`,
  `toolkit/ai_keys.gd`, `toolkit/ai_client.gd`, `config/ai_prompts.json`, `docs/AI_PROMPTS.md`,
  `--ai-prompt`, the `"allow_api_keys"` setting and Kori's `_ai/brief.json`. Nothing in the
  toolkit can contact an AI service, or any other service. (A key saved by 1.1 or 1.2 is left
  in `user://ai_keys.cfg`, which nothing reads any more: delete that file to be rid of it.)
- **The Folders tab**. Where characters are saved is on the Settings page; the search order,
  the inbox and the exports folder are still set in `config/buddy_config.json` (or, for one
  computer, `user://buddy_config.json`).

### Faster and smaller
- Buddy Studio opens from a mate in about a sixth of the time (about 0.15 s instead of 0.9 s
  on the machine it was measured on): each tab is built the first time it is shown, the tabs
  share one character library instead of scanning the folders three times over, the list's
  little pictures are made in the background, and a buddy's files are checked when you press
  **Check its files** rather than every time one is picked.
- Saving in the Animations tab shows on the desktop straight away (no "Reload characters").
- The app and the Studio share their background jobs (`app/background_jobs.gd`), dialogs,
  folder opening and size/tempo lists instead of each having a copy.
- Less code than 1.2.0 even with the Settings page and the phone mode added: about 1,900
  lines of GDScript went and 1,600 came.

### Changed
- Tick boxes and switches no longer light up their whole row in Buddy Studio.
- `--verbose` given straight to an exported build now reaches the app. (Godot keeps that
  option for itself, so before it only worked after a lone `--`.)
- On Android the app follows the phone's orientation (Project Settings > Display > Window >
  Handheld > Orientation is "Sensor").

## 1.2.0: automatic builds

### New
- `--studio` opens Buddy Studio on its own, without a mate, in the finished program on Windows,
  Linux and macOS (`open BuddyStudioDesktop.app --args --studio`). The automatic Windows and Linux
  builds include launchers for it: `Open Buddy Studio.cmd` and `open-buddy-studio.sh`.
- **GitHub Actions** (`.github/workflows/build.yml`): every push and pull request runs the tests,
  then builds Windows, Linux, macOS (universal) and Web; a `v...` tag publishes a GitHub Release
  with all four. Optional deployment of the web build to GitHub Pages.
- `.github/actions/setup-godot`: downloads Godot and its export templates from the official
  release, with caching.

### Changed
- *Import ETC2 ASTC* is switched on (Project Settings > Rendering > Textures), which the
  universal macOS export requires. It changes nothing for this project's pictures.
- `.gitattributes` marks GIF, JPEG, ZIP and ICNS files as binary.

### Fixed
- With several monitors, Buddy Studio (and the animation editor and preview, run on their own)
  could open on a different screen from the one being used, and behind other windows, so it
  looked as if nothing happened. They now open on the screen the mouse pointer is on, sized to
  fit it, and in front. Choosing Buddy Studio again while it is open brings it back.
- In a finished build, the Buddies tab says a bundled buddy is read-only (and offers an editable
  copy) instead of showing a meaningless folder, and "Open its folder" is greyed out for it.

## 1.1.0: bring your own AI key

### New
- **AI keys** tab in Buddy Studio: each user can add their **own** Google Gemini or Anthropic
  Claude API key (hidden while typed, shown masked, Test, Remove, Get a key...), and choose the
  model for each. No key is included anywhere in the toolkit.
- Keys are kept only on the user's computer, encrypted, in `user://ai_keys.cfg`
  (`toolkit/ai_keys.gd`), never in buddies, exports, logs or builds. `GEMINI_API_KEY`,
  `GOOGLE_API_KEY` and `ANTHROPIC_API_KEY` environment variables work too.
- With a key, the AI prompts tab can **write a buddy's description** (Gemini or Claude) and
  **draw a picture with Gemini**, which is added to the buddy like any sprite. Both ask before
  sending, since the provider bills the user (`toolkit/ai_client.gd`).
- `"allow_api_keys"` in `config/buddy_config.json` switches the whole feature off for a build.
- 24 new automatic checks (offline; nothing is sent).

## 1.0.0: the Buddy Toolkit

### New
- **Buddy Studio** (`tools/buddy_studio.tscn`, or right-click a mate > Character > Buddy
  Studio...): one window with tabs for buddies, animations, preview, GIF/PNG export, AI prompts,
  labels and folders. Pictures, GIFs, folders and .zip files can be dragged onto it.
- **Drag and drop onto a mate**: pictures, animated GIFs, folders and .zip files become a new
  buddy, which the mate then shows. Also from Character > "Add a buddy from a file...".
- **Animated GIF import** in plain GDScript (`toolkit/gif_decoder.gd`): GIFs become sprite sheets
  with their exact frame timing. No Python needed any more (it still converts animated WebP).
- **GIF and PNG export** (`toolkit/gif_encoder.gd`, `toolkit/frame_exporter.gd`): any animation
  as an animated GIF, a PNG sprite sheet or one PNG per frame, at any size, transparent or over
  a colour. Recorded **performances** of any buddy, drawn ones included, doing any move.
- **The inbox**: a watched folder; anything put in it is added automatically, then moved to
  `_done` (or `_failed` with a note saying why). Can update existing buddies.
- **Add sprites / update buddies**: add pictures to a buddy, replace one animation's pictures,
  or make an editable copy of a bundled buddy. Updating keeps every other setting.
- **Safe importing** (`toolkit/buddy_importer.gd`): every change is built in a staging folder and
  loaded exactly as the app will load it before anything is replaced. Unsafe .zip entries are
  skipped.
- **AI prompts** (`toolkit/ai_prompt.gd`): prompts for any AI image or animation tool, with the
  exact grid, frame size, file name and background the app needs. Calls no AI. Kori ships with
  a sample brief; `docs/AI_PROMPTS.md` has sample prompts.
- **Every label renamable** (`app/labels.gd`, `config/labels.json`): the menu, dance moves,
  routines, messages, the animation editor, the preview and Buddy Studio.
- **Where buddies live, per build** (`app/buddy_config.gd`, `config/buddy_config.json`): search
  folders, save folder, inbox, exports and menu items, with `{user}`, `{exe}`, `{documents}` and
  `{desktop}` tokens, plus per-user settings and `--config <file>`.
- **Command line automation**: `--add-character` (with `--name`, `--update`, `--replace`,
  `--to`), `--new-character`, `--import-inbox`, `--list-characters`, `--export`, `--ai-prompt`,
  `--list-labels`, `--write-labels`. Exit codes for scripts.
- **Export presets** for Windows, Linux and macOS alongside Web, all including the config files.
- New guides: `docs/AUTOMATION.md`, `docs/CUSTOMIZING.md`, `docs/AI_PROMPTS.md`.
- 87 new automatic checks (160 in all).

### Changed
- The animation editor and the character preview also work as tabs of Buddy Studio; the editor
  gained "Add pictures..." and "Replace this animation's pictures...".
- The characters folders searched, and the default buddy, come from `config/buddy_config.json`.
- The message for a GIF in a buddy's folder now explains how to have it converted.

## 0.1.0
- First Godot version of Buddy Studio Desktop, with Remix and Kori.
