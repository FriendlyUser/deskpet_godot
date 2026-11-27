# Customising the toolkit and your builds

Everything a player sees can be renamed, and every build can decide where its buddies live,
without changing any code. This page is for people making their own desktop-buddy app from the
toolkit.

| What | Where |
| --- | --- |
| Where buddies live, the inbox, exports, menu items | `config/buddy_config.json` |
| Every text the app shows (menu, dances, messages, Buddy Studio) | `config/labels.json` |
| How AI prompts are worded | `config/ai_prompts.json` |
| The app's name in the user folder, its icon, its window | Project Settings |
| Builds for Windows, macOS, Linux, the web and Android | `export_presets.cfg` (Project > Export) |
| What a phone leaves out | `app/platform.gd` |
| The achievements, and what unlocks each | `config/achievements.json` |
| Steam: App ID, the Workshop, restarting through Steam | `config/buddy_config.json`, and [STEAM.md](STEAM.md) |
| Per-monitor DPI awareness on Windows (on unless switched off) | Project Settings: `desktop_watch/per_monitor_dpi` |
| The open-source notices shipped with each build | `tools/write_notices.gd` writes `THIRD_PARTY_NOTICES.txt` |
| Buddy Studio's colours | `tools/studio/studio_ui.gd` |

Each `config/` file ships inside every build. Players can lay their own over them, on their
computer only: the **Settings** page's "Your characters" card writes the folder they choose to
`user://buddy_config.json` (a file that may hold any of the settings below, written by hand),
and Buddy Studio's **Labels** tab writes `user://labels.json`.

## Where buddies live

`config/buddy_config.json` explains every setting in comments. The important ones:

| Setting | Default | Meaning |
| --- | --- | --- |
| `characters_search` | `{user}/characters`, `{exe}/characters`, `res://characters` | Folders searched for buddies, in order. When two hold a buddy with the same folder name, the first wins: that is how a player's copy of a buddy replaces the bundled one. |
| `characters_save_to` | `{user}/characters` | Where new, copied and imported buddies go. Must be writable. |
| `default_character` | `kori` | The buddy a new mate starts as (a folder name). |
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

## The help inside the app

Right-click a mate > **Help...** (and Buddy Studio's **Help** tab) shows the pages in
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

Words in braces are filled in with the player's real values, so a page can say exactly where
things are: `{app}`, `{version}`, `{characters_folder}`, `{user_folder}`, `{inbox}`, `{exports}`,
`{settings_file}`, `{author}` and `{email}`. The last page, **About and credits**, is made in code
(`toolkit/help_pages.gd`) from `app/credits.gd` and the `help.about_*` labels, so it is always
there; its wording can be changed in the Labels tab like any other text.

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

`export_presets.cfg` has presets for **Windows Desktop**, **Linux**, **macOS**, **Web** and
**Android**. Each already includes every `.json` and `.txt` file (so the `config/` files and every
`character.json` ship) and leaves out the tests and working folders. Install Godot's export
templates (Editor > Manage Export Templates), then use Project > Export. Before you sell:

- Windows: set the company name, version and icon under the preset's *Application* options. Code
  signing avoids SmartScreen warnings.
- macOS: change `application/bundle_identifier` from `com.example.buddystudiodesktop` to your own, and
  sign and notarise the app.
- The see-through, always-on-top window is a desktop feature; the Web build is for previews.
- Android: change `package/unique_name` from `com.example.buddystudiodesktop` to your own, and sign
  with your own key (the top of `.github/workflows/build.yml` lists the repository secrets the
  automatic build looks for). On a phone the mates live inside the app and some features are
  left out; the README's "On a phone or tablet" has the list, and `app/platform.gd` decides it.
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
python3 tools/choose_characters.py kori sprig     # ship Kori and Sprig only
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
**characters** filled in, for example `kori sprig`. Left empty, and on every push, it ships
them all.

A build that is **sold** (on Steam, say) should leave Sprig out: he is fan art of a Nintendo
character. Rowan, an original swordsman, and Lark, an original bard, were made to fill his and
DeskDancer's Lyra's places:

```bash
python3 tools/choose_characters.py kori ember pebble sherlock dracula lark rowan
```

### Character packs: adding a buddy later

The automatic build also zips every buddy on its own: `BuddyStudioDesktop-character-<id>.zip`,
in the run's artifacts and in every GitHub Release. A player of a build made without that buddy
adds it by dropping the zip on a mate (or putting it in the inbox, or with
`--add-character <zip>`), and it is theirs from then on, kept in their own characters folder.
So a build can ship small, and each player adds just the buddies they want. (Remix is drawn in
code, so it has no pack; it is in every build anyway.)

Buddies from the **DeskDancer desktop app** come over with `tools/convert_animation.py`, which
turns its animated WebP files into sprite sheets with the same frame timings; Sprig was brought
over like that (`characters/sprig/_source/README.md` has the two lines).

## Making buddies part of your build

Put picture buddies in `res://characters/<id>/`. Buddy Studio does this for you when run from the
Godot editor (choose `res://characters` under **Save it in** when making a buddy). Drawn-in-code
buddies are explained in [MAKING_CHARACTERS.md](MAKING_CHARACTERS.md), Part 2.
