# Customising the toolkit and your builds

Everything a player sees can be renamed, and every build can decide where its buddies live,
without changing any code. This page is for people making their own desktop-buddy app from the
toolkit.

| What | Where |
| --- | --- |
| Where buddies live, the inbox, exports, menu items | `config/buddy_config.json` |
| Which features a build has (petting, treats, break reminders...) | `config/buddy_config.json` (`"features"`), listed in `app/features.gd` |
| Every text the app shows (menu, dances, messages, Buddy Studio) | `config/labels.json` |
| How AI prompts are worded | `config/ai_prompts.json` |
| The app's name in the user folder, its icon, its window | Project Settings |
| Builds for Windows, macOS, Linux, the web, Android and iOS | `export_presets.cfg` (Project > Export) |
| What a phone leaves out | `app/platform.gd` |
| The achievements, and what unlocks each | `config/achievements.json` |
| Steam: App ID, the Workshop, restarting through Steam | `config/buddy_config.json`, and [STEAM.md](STEAM.md) |
| Per-monitor DPI awareness on Windows (on unless switched off) | Project Settings: `desktop_watch/per_monitor_dpi` |
| The sounds that come with the app (chime, alarm, eating, sleeping), and what plays for what to begin with | `sounds/` (made by `sounds/_source/make_sounds.py`), and `BUILT_IN` and `DEFAULTS` in `app/sounds.gd` |
| The audio driver: "Dummy" on computers, so the app opens no sound output; each sound is played by a copy of the app started with the system's driver (see `app/sounds.gd`). Leave it as it is. Phones keep their own driver | Project Settings: `audio/driver/driver`, and `audio/driver/driver.android` for phones |
| The open-source notices shipped with each build | `tools/write_notices.gd` writes `THIRD_PARTY_NOTICES.txt` |
| Buddy Studio's colours | `tools/studio/studio_ui.gd` |

Each `config/` file ships inside every build. Players can lay their own over them, on their
computer only (but not to switch on a feature the build leaves out: see [Features](#features)): the **Settings** page's "Your characters" card writes the folder they choose to
`user://buddy_config.json` (a file that may hold any of the settings below, written by hand),
and Buddy Studio's **Labels** tab writes `user://labels.json`.

## Where buddies live

`config/buddy_config.json` explains every setting in comments. The important ones:

| Setting | Default | Meaning |
| --- | --- | --- |
| `characters_search` | `{user}/characters`, `{exe}/characters`, `res://characters` | Folders searched for buddies, in order. When two hold a buddy with the same folder name, the first wins: that is how a player's copy of a buddy replaces the bundled one. |
| `characters_save_to` | `{user}/characters` | Where new, copied and imported buddies go. Must be writable. |
| `default_character` | `panda` | The buddy a new mate starts as (a folder name). |
| `inbox_enabled`, `inbox_folder`, `inbox_watch_seconds`, `inbox_mode` | on, `{user}/inbox`, 5, `update` | The inbox ([AUTOMATION.md](AUTOMATION.md)). |
| `accept_dropped_files` | `true` | Files dropped on a mate become a buddy; also shows "Add a buddy from a file...". |
| `exports_folder` | `{user}/exports` | Where GIF and PNG exports go. |
| `settings_in_menu` | `true` | Show "Settings..." in the right-click menu. |
| `studio_in_menu` | `true` | Show "Buddy Studio..." in the right-click menu. With `false`, "Settings..." opens the Settings page on its own, without the tabs for editing buddies. |
| `character_tools_in_menu` | `true` | Show the folder, reload and check items in the Character menu. |
| `allow_api_keys` | `true` | Let each user add their **own** Gemini or Anthropic key in Buddy Studio > AI keys ([AI_PROMPTS.md](AI_PROMPTS.md)). `false` hides it, and nothing ever contacts an AI service. There is no setting for a shared key: never ship one in a build. |

Folders can be written as:

| Written as | Means |
| --- | --- |
| `{user}/characters` | the app's user folder (Windows `%APPDATA%\Buddy Studio Desktop`, macOS `~/Library/Application Support/Buddy Studio Desktop`, Linux `~/.local/share/Buddy Studio Desktop`) |
| `{exe}/characters` | next to the program. From the Godot editor, `{exe}` is the project folder. |
| `{documents}/Buddies`, `{desktop}/Buddies` | the player's Documents or Desktop folder |
| `res://characters` | inside the build (read-only once exported) |
| `D:/Shared/Buddies` | any full path; a plain relative path is next to the program |

### Recipes

**A portable build** (runs from a USB stick, keeps everything beside the program):

```json
{
  "characters_search": ["{exe}/characters", "res://characters"],
  "characters_save_to": "{exe}/characters",
  "inbox_folder": "{exe}/inbox",
  "exports_folder": "{exe}/exports"
}
```

**Buddies in Documents**, where players can find them easily:

```json
{
  "characters_search": ["{documents}/My Buddies", "res://characters"],
  "characters_save_to": "{documents}/My Buddies"
}
```

**A locked-down build** that only shows the buddies you ship:

```json
{
  "characters_search": ["res://characters"],
  "inbox_enabled": false,
  "accept_dropped_files": false,
  "studio_in_menu": false,
  "character_tools_in_menu": false,
  "allow_api_keys": false
}
```

**One build, several setups**: start it with `--config path/to/settings.json`. That file is laid
over everything else, so a shortcut or installer can pick a setup without a rebuild.

## Features

Some parts of the app can be left out of a build, and some of those can also be switched off by
the player. Every one of them is listed in `app/features.gd` (`Features.LIST`), and the menus,
the mouse, the Settings page, the help and the achievements all ask that one list. There are two
layers:

1. **The build** (you): can the feature be in this build at all? Set it in
   `config/buddy_config.json`, in the `"features"` object.
2. **The player**: petting, treats and moods each have a switch on the Settings page (the
   **Petting and treats** card), and so do the toys (the **Toys** card), the two games of hide and
   seek, the race and fishing (the **Games** card), and perching (the **On the desktop** card, where
   the other programs' windows can be seen).
   A switch is only shown when the build has that feature.

A feature the build leaves out leaves no trace: no menu item, no gesture, no Settings row, no
help text and no achievement.

Only the build's own `config/buddy_config.json` says which features it has. A player's
`user://buddy_config.json`, and a file given with `--config`, can leave a feature out too, but
never put back one the build leaves out, nor one that waits for an unlock (below). That goes for
the older switches as well: a Steam build without AI keys stays without them whatever a player
writes in their own file.

| Feature | Default | What it is | Player's switch |
| --- | --- | --- | --- |
| `petting` | `true` | Stroke a mate to and fro with the pointer (no button held), or roll the mouse wheel over it, or choose **Pet** in its menu. | Petting |
| `feeding` | `true` | **Give a treat** in a mate's menu (a biscuit, an apple, a cupcake or a carrot), or a middle-click. | Treats |
| `moods` | `true` | A mate is full up for a minute or so after three treats close together, and gets dizzy when poked again and again. A pat puts it right. | Moods |
| `stick` | `true` | **Poke with a stick** in a mate's menu: a stick comes in from one side and pokes the mate a few times (each poke is like a click). | Poke with a stick |
| `bed` | `true` | **Go to bed** in a mate's menu: a bed springs up under the mate, which sleeps in it, tucked in under a quilt, until it is clicked or picked up; then the bed folds away. | Bed |
| `trampoline` | `true` | **Bounce on the trampoline** in a mate's menu: a trampoline springs up under the mate, which bounces on it a few times, higher and higher, with a somersault now and then (a click asks for a big one), then hops off. | Trampoline |
| `hats` | `true` | **Hat** in a mate's menu, and on the Settings page's **This mate** card: each mate can wear one of ten hats drawn in code (a party hat, a crown, a top hat...), on its head in every pose. Also `--hat`. In a build without it, a hat a mate was given is kept but not drawn. | (each mate's own: **No hat**) |
| `colours` | `true` | **Colour** in a mate's menu, and on the Settings page's **This mate** card: each mate can be shown in one of seven colour variants (rose, gold, mint...). People keep their own skin. Also `--colour`. In a build without it, a mate's colours are kept but not shown. | (each mate's own: **Its own colours**) |
| `break_reminders` | `true` | Each buddy can remind the player to take a break: the menu item, the Settings card and the reminders. | (each buddy's own) |
| `timers` | `true` | **Timer** in a mate's menu: a timer of 1 to 60 minutes (or tea, pasta or a power nap) that counts down on a chip above the mate, which dances and says so when the time is up; or a focus session, stretches of focus with a break after each, whose lengths are on the Settings page's **Timers** card. While a focus session runs, the break reminders wait. Also its help and `--timer`. Timers are not saved; only the count of stretches of focus finished today is. | (none: a timer only runs when asked for) |
| `reminders` | `true` | Reminders of the player's own (in so many minutes, or on a day at a time) and calendars (.ics files and web addresses): a mate holds up a note when one is due. **Reminders** and **Reminders and calendar...** in a mate's menu, the window, the Settings card and its help. Left out, nothing is read, fetched or said. | Reminders |
| `sounds` | `true` | A buddy plays a sound with a reminder, a timer that is up and a break: the **Sounds** card of the Settings page (the switch, the volume, the usual sound for each, the player's own sound files and the folder they are read from), **Sounds** under Options in a mate's menu, a sound for each reminder and calendar in the Reminders window, its help and `--play-sound`. Left out, nothing is ever played. It also needs one of `reminders`, `timers` and `break_reminders`, and a system that can play (computers and Android). | Play sounds |
| `hide_and_seek` | `true` | **Play hide and seek** in a mate's menu: 3 to 6 bushes spring up and the mate hides behind one; the player clicks the bush it is behind. Also its help, the achievement `PEEKABOO`, and `--hide-and-seek` for one mate. | Hide and seek |
| `racing` | `true` | **Race the mates...** in a mate's menu: a window with an oval track where the mates the player ticks run a race. Also its help and `--race`. | Mate race |
| `hide_and_seek_mates` | `true` | **Play hide and seek with...** in a mate's menu, with two mates on one screen: one counts while the other hides. Also its help, and `--hide-and-seek` for two mates. | Hide and seek for two mates |
| `fishing` | `true` | **Go fishing** in a mate's menu: a pond appears beside it, and after a good while it reels in an old boot or a coin, which tumble onto the floor (a click kicks a boot or picks up a coin). Also its help, the achievement `GONE_FISHING`, and `--fish`. | Fishing |
| `perching` | `true` | The mates climb up onto the other programs' windows now and then (up a window's side, or with a leap), walk, sit, dance and nap on their title bars, ride along when a window moves, and get down again; a mate dropped on a title bar stands on it. **Climb onto a window** and **Get down** in a mate's menu. Also its help and the achievement `WINDOW_SEAT`. Windows, and Linux under X11 only: elsewhere the windows cannot be seen, and there is no trace of it (no menu item, Settings switch, help or achievement, unless `WINDOW_SEAT` was had on another computer). | Perch on other windows |

The older switches in the file are features too, and stay where they were: `achievements`,
`steam_workshop`, `inbox_enabled` (the feature `inbox`), `accept_dropped_files` (`dropped_files`)
and `allow_api_keys` (`api_keys`). Inside `"features"` they can also be written by feature name,
such as `"achievements": false`.

```json
{
  "features": {
    "petting": true,
    "feeding": false,
    "moods": false,
    "break_reminders": true
  }
}
```

**For a store build from CI.** The Steam job in `.github/workflows/build.yml` reads the repository
variable `STEAM_FEATURES_OFF`: a list of features to leave out of the Steam builds, separated by
commas (`feeding,moods`), each named as it is in `config/buddy_config.json` (so an older switch
by its own name: `achievements`, `inbox_enabled`). It works like `STEAM_ALLOW_API_KEYS`. A name it does not know stops the
build, so a typing slip never ships a feature by mistake.

**Waiting for an unlock.** Instead of `true` or `false`, a feature kept in the `"features"`
object can be given a rule `"<unlocker>:<value>"`. It is then in the build only while that
unlocker says yes. (The older switches, such as `achievements` and `allow_api_keys`, take only
`true` or `false`: a rule there leaves the feature out, and the log says so.) One unlocker comes
with the app:

```json
{ "features": { "feeding": "steam_dlc:1234560" } }
```

Treats are then only there for players who own the Steam DLC with that App ID (and never without
Steam). The app sells nothing itself: it only asks Steam. Your own code can add other unlockers
with `Features.add_unlocker("name", func(value: String) -> bool: ...)`, early, before the first
menu is built. An unlocker that is not known says no, so nothing is given away by mistake.

**Help text** for a feature goes between `@if <feature>` and `@end` lines in the help pages (see
below). **An achievement** about a feature says so with `"feature"` in `config/achievements.json`.
Steam still lists an achievement that you put in Steamworks; the app just never gives one whose
feature the build leaves out, so leave those out of Steamworks for such a build.

**Adding a feature of your own**: add a line to `Features.LIST` (with a player's switch in
`AppSettings.SWITCHES` if players may switch it off), give it a default in the `"features"`
object of `config/buddy_config.json` (the tests check the file lists them all), ask
`Features.on("your_feature", settings)` wherever it shows, and wrap its help in `@if` lines.

## Renaming anything

Every text the app shows has a key, listed with its default text in `app/labels.gd` (`DEFAULTS`)
and, ready to edit, in `config/labels.json`:

```json
{
  "app.name": "PetPal",
  "menu.dance": "Boogie!",
  "menu.character": "Pet",
  "move.moonwalk": "Space Glide",
  "routine.disco_fever": "Party Mix"
}
```

- Words in braces such as `{name}` or `{bpm}` are filled in by the app. Keep them where you want
  the value; `{app}` (the app's name) works in every label.
- `move.<id>` renames a built-in dance move (ids are in `engine/moves/`). A buddy's own dances
  are named in its `character.json`, or in Buddy Studio's **Animations** tab.
- Keys you leave out keep their default, so a file only needs what you change.
- In Buddy Studio's **Labels** tab, double-click a line to change it, then save for this computer
  or (from the Godot editor) for the project. The menu uses new text the next time it opens.
- `--write-labels labels.json` writes every label to a file, for translators.

When you add text to the UI in your own code, add its key to `Labels.DEFAULTS` and use
`Labels.text("your.key")`. The automatic tests fail if a script uses a key that is not listed,
so a missing label is caught before it ships.

### Languages

Every language but English is a file in `config/translations/`, named after its code: `zh_CN`,
`zh_TW`, `ja`, `ko`, `de`, `es` and `fr` come with the app. Each holds the same keys as
`Labels.DEFAULTS`, plus one `move.<id>` per built-in dance move, the achievements' names and
descriptions (`achievement.<ID>.name`, `.description`), and `"language.name"`, the language's name
in itself, shown on the Settings page. A new language needs no code: add its file, and it is
offered. The automatic tests check every file has every key, with the same `{placeholders}`,
the same line breaks and the same closing `...` as the English, so a label added in code must be
added to every file too. **Like the computer** picks the file that fits the computer's (or
Steam's) language: Chinese by its script, or else its region (Taiwan, Hong Kong and Macau get
`zh_TW`), and a regional variant of a language the app has (`es_MX`, `fr_CA`) gets that language.
Steam's own language names are mapped in `Labels.steam_locale`.

## The help inside the app

Right-click a mate > **Help > Help...** (and Buddy Studio's **Help** tab) shows the pages in
`config/help/`, one plain text file per page, in the order of their file names. They ship inside
every build, so you can rewrite, add, remove or translate pages without touching code:

```text
# The page's title (always the first line)

## A heading
Plain text, **bold**, *italic*, `a file name`, and [a link](https://example.com).
- a bullet point

| A table | with a header row |
| --- | --- |
| and | rows |
```

Lines between `@if feeding` and `@end` are only shown when the build has that feature (see
[Features](#features)); `@if petting feeding` shows them when it has either, and `@if not feeding`
only when it has not. A page that is all inside one is left out altogether.

Words in braces are filled in with the player's real values, so a page can say exactly where
things are: `{app}`, `{version}`, `{characters_folder}`, `{user_folder}`, `{inbox}`, `{exports}`,
`{settings_file}`, `{author}` and `{email}`. The last page, **About and credits**, is made in code
(`toolkit/help_pages.gd`) from `app/credits.gd` and the `help.about_*` labels, so it is always
there; its wording can be changed in the Labels tab like any other text. In the Android app it
also has a **Privacy** section linking `Credits.PRIVACY_URL`; a game of your own on Google Play
needs its own policy at its own address there.

## Branding

- **The app's name** in window titles and messages: `app.name` in `config/labels.json`.
- **The user folder's name** (the `{user}` above): Project Settings > Application > Config >
  *Custom User Dir Name*. Change it before your first release: players' settings and buddies live
  there.
- **The icon**: replace `icon.svg` (Project Settings > Application > Config > Icon), and set
  Windows and macOS icons in the export presets.
- **The default buddy**: `default_character` in `config/buddy_config.json`. Put your own buddy's
  folder in `res://characters` (see the README's "Exporting" for the one import setting its
  pictures need; buddies added with Buddy Studio from the editor get it automatically).
- **The fallback buddy** shown when another cannot be loaded is Remix
  (`characters/remix/character.gd`). Restyle it, or make it look like your mascot.
- **Buddy Studio's look**: the colour constants at the top of `tools/studio/studio_ui.gd`.

## Builds

`export_presets.cfg` has presets for **Windows Desktop**, **Linux**, **macOS**, **Web**,
**Android** and **iOS**. Each already includes every `.json` and `.txt` file (so the `config/` files and every
`character.json` ship) and leaves out the tests and working folders. Install Godot's export
templates (Editor > Manage Export Templates), then use Project > Export. Before you sell:

- Windows: set the company name, version and icon under the preset's *Application* options. Code
  signing avoids SmartScreen warnings.
- macOS: change `application/bundle_identifier` from `com.example.buddystudiodesktop` to your own, and
  sign and notarise the app.
- The see-through, always-on-top window is a desktop feature. The Web build is the phone's room
  in a page, and the automatic build can publish it on GitHub Pages (the README's "In a browser").
- Android: `package/unique_name` is `com.friendlyuser.pocketbuddies`, the app "Pocket Buddies:
  Virtual Pet" on Google Play, and `package/name` (the name under the icon) is "Pocket Buddies".
  If you ship your own app, change both to your own. Google Play never lets an identifier be
  used by a second app. Sign with your own key (the top of `.github/workflows/build.yml` lists the repository secrets the
  automatic build looks for). On a phone the mates live inside the app and some features are
  left out; the README's "On a phone or tablet" has the list, and `app/platform.gd` decides it.
- iOS: the preset makes an Xcode project, which only a Mac can build into an app. Change
  `application/bundle_identifier` from `com.example.buddystudiodesktop` to your own, and
  `application/app_store_team_id` from the placeholder `XXXXXXXXXX` to your Apple team's ID
  (Godot will not export without one, and Xcode will not sign with that one). Keep
  `application/short_version` and `application/version` in step with the Android preset's
  `version/name` and `version/code`; the tests check that they are. The iOS app ships what the
  Android app ships, and has the same smaller set of features.
- **Apps for phones**: `.github/workflows/mobile.yml`, run by hand from the Actions tab, makes
  the Android APK, the bundle Google Play asks for, the Xcode project and the iOS app (see the
  README's "Apps for phones, built by hand"). It signs with your Android key and your Apple
  certificate when the repository has them as secrets, and passes without them. If you rename
  the program, change `GAME_NAME` there too: the tests check that it matches `build.yml`.
- **Google Play releases**: `.github/workflows/google-play.yml` tests, stamps a UTC `YYMMDDHH`
  `versionCode`, builds and verifies the signed `.aab` and `.apk`, saves them in the run's
  Artifacts, and uploads the bundle through `tools/android/publish_play.mjs` when
  `PLAY_SERVICE_ACCOUNT_JSON` is set (automatic to `production` on `v*` tags, or any track and
  staged rollout by hand; see [docs/GOOGLE_PLAY.md](GOOGLE_PLAY.md)). If you change the package
  name or `GAME_NAME`, update `PACKAGE_NAME` and `GAME_NAME` there too.
- **Automatic builds**: `.github/workflows/build.yml` tests and builds all five platforms on
  GitHub Actions on every push, and publishes a GitHub Release when you push a `v...` tag (see
  the README's "Automatic builds on GitHub"). If you rename the program, change `GAME_NAME` there
  and the file names in `export_presets.cfg` together. Signing needs secrets of your own (your
  certificate and its password, stored as repository secrets) and a signing step added after
  "Export"; the workflow leaves builds unsigned until you do.
- The macOS build is universal (Intel and Apple Silicon), which is why *Import ETC2 ASTC* is
  switched on in Project Settings > Rendering > Textures. Leave it on, or the macOS export fails.
- **Buddy Studio ships in every desktop build.** Players open it from a mate's menu or with
  `--studio`; the automatic builds add launchers (`Open Buddy Studio.cmd`
  on Windows, `open-buddy-studio.sh` on Linux). `"studio_in_menu": false` removes the menu item
  only; `--studio` and the launchers still open it. Leave the launcher step out of
  `.github/workflows/build.yml` if you do not want them in your packages.
- **Selling on Steam**: [STEAM.md](STEAM.md) covers GodotSteam, the App ID, achievements, the
  Workshop, Steam Cloud, the store page and uploading builds.
- **Licenses**: Help > Open-source licenses is made from what is in the build (Godot, its
  libraries, and the license file of every add-on in `addons/`). Keep the desktop presets'
  `addons/*/license*` include filter so add-on licenses ship with the build.

## Which buddies a build ships with

Every buddy in `res://characters` ships in every build, unless you choose:

```bash
python3 tools/choose_characters.py kori lark      # ship Kori and Lark only
python3 tools/choose_characters.py --list         # which ship now
python3 tools/choose_characters.py --all          # all of them again
```

It writes the buddies it leaves out into every export preset's "Filters to exclude files"
(`exclude_filter` in `export_presets.cfg`; Project > Export > Resources shows the same box), so
exports from the editor, the command line and the automatic build all leave them out. Nothing
is deleted. **Remix** always ships, as the buddy everything falls back to, and so do the
templates Buddy Studio's **New buddy...** copies. If the buddy a new mate starts as
(`default_character`) is left out, the first one chosen takes its place.

The automatic build does the same when it is run by hand (Actions > Build > Run workflow) with
**characters** filled in, for example `kori lark`. Left empty, and on every push, it ships
them all.

### Character packs: adding a buddy later

The automatic build also zips every buddy on its own: `BuddyStudioDesktop-character-<id>.zip`,
in the run's artifacts and in every GitHub Release. A player of a build made without that buddy
adds it by dropping the zip on a mate (or putting it in the inbox, or with
`--add-character <zip>`), and it is theirs from then on, kept in their own characters folder.
So a build can ship small, and each player adds just the buddies they want. (Remix is drawn in
code, so it has no pack; it is in every build anyway.)

Buddies from the **DeskDancer desktop app** come over with `tools/convert_animation.py`, which
turns its animated WebP files into sprite sheets with the same frame timings (the top of the
script shows the two lines it takes). Bring over only characters you have the rights to sell.

## Making buddies part of your build

Put picture buddies in `res://characters/<id>/`. Buddy Studio does this for you when run from the
Godot editor (choose `res://characters` under **Save it in** when making a buddy). Drawn-in-code
buddies are explained in [MAKING_CHARACTERS.md](MAKING_CHARACTERS.md), Part 2.
