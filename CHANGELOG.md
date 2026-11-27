# Changelog

## Unreleased: lighter on the computer, and checked from end to end before launch

### Faster
- **Half the frames while the mates are quiet.** Standing about, sitting or asleep, the app now
  draws 30 frames a second instead of 60, and goes back to 60 the moment anything moves, is
  picked up, dances, or a menu or Buddy Studio opens. Drawing the windows is most of what the app
  costs while it sits on the desktop all day. Measured with one mate: 19% of a core before,
  9% standing still and 13% going about now (`quiet_fps` in `config/buddy_config.json`; 0 keeps 60).
- Each mate asked the window system for the screen's size and usable area every frame, a round
  trip that took over a quarter of a millisecond on Linux. The mates now share one reading,
  renewed every second.
- Characters drawn in code (Remix) take 40% less time to draw, and the shadow and effects under
  every buddy 35% less: the shapes are built from cached pieces and native operations, giving
  exactly the same triangles as before (a test checks 1200 shapes against the old code).
- Loading a buddy's animations is about twice as fast: the frames are prepared on several
  threads at once. Opening Sprig went from 0.84 s to 0.38 s, and the slowest dance from 1.4 s
  to 0.6 s. Opening a buddy also checks each animation by reading its picture instead of
  preparing it in full.
- Writing GIFs is about 2.5 times as fast and reading them about 1.5 times, on several threads.

### Fixed
- A mate whose menu had been opened was never freed when it was taken off the desktop: the menu
  kept itself, the mate's brain and its character alive. The app now quits with nothing left
  behind.
- `--import-inbox` said "Nothing waiting" about something put in the inbox a moment before it
  ran, and left it there. It now waits a few seconds for it and adds it.

### Checked
- A **desktop tour** (`tests/desktop/desktop_tour.gd`) starts the real app in a window and uses it
  with a real mouse: clicks, a double-click, a drag and a throw, the menu, sizes and characters,
  several mates and the party, a dropped GIF and the inbox, and every Buddy Studio tab (50 checks).
- A **command-line check** (`tests/desktop/command_line_check.sh`) runs every option (40 checks).
- Both run in the automatic build, after the 362 checks of `tests/run_tests.gd` (14 more).
- `tools/benchmark.gd` measures loading, drawing, GIFs and the whole app, and memory over time.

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
