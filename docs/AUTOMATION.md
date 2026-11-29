# Adding buddies automatically

There are five ways to add a buddy, and all of them do the same careful job (see
[How adding works](#how-adding-works) below):

| Way | Good for |
| --- | --- |
| Drag files onto a mate | the quickest way, for anyone |
| Character > **Add a buddy from a file...** | the same, with a file picker |
| Buddy Studio > **Buddies** (or drag onto the Studio window) | making, copying and updating buddies |
| The **inbox folder** | downloads, shared folders, other programs |
| The **command line** | scripts, installers, build pipelines |

Each accepts:

- **a character folder**: pictures and GIFs, with or without a `character.json`;
- **a folder of character folders** (a collection): each one becomes a buddy;
- **a .zip** of either;
- **loose pictures and animated GIFs**: together they become one new buddy. Each file becomes the
  animation its name says (`walk.gif` is the walk, `dance_spin_6x1.png` a dance; see
  [MAKING_CHARACTERS.md](MAKING_CHARACTERS.md)). If none of them names a standard animation, the
  first becomes the idle one, so a single picture or GIF of any name makes a working buddy.

## The inbox

The inbox is a folder the app keeps an eye on. Anything put in it is added to your characters
folder after a couple of seconds, then moved to the inbox's `_done` folder. Anything that could
not be added goes to `_failed`, next to a `.txt` file saying why.

- Open it from a mate: **Character > Open inbox folder**.
- Out of the box it is `{user}/inbox` (on Windows, `%APPDATA%\Buddy Studio Desktop\inbox`). Change it,
  how often it is checked, or switch it off in `config/buddy_config.json` for a whole build, or
  in `user://buddy_config.json` for one computer ([CUSTOMIZING.md](CUSTOMIZING.md)).
- A phone has no inbox: nothing else can put files in an app's own storage there. Use
  **Settings > Add a character from a file...** instead.
- It is also checked when the app starts and when you choose **Character > Reload characters**.
- Files changed in the last two seconds are left for the next check, so a big download or copy
  is never picked up half-written.

**Updating a buddy through the inbox.** When something in the inbox has the same name as a buddy
already in your characters folder, `inbox_mode` decides what happens:

| `inbox_mode` | What happens |
| --- | --- |
| `"update"` (default) | Its files are added to the existing buddy, replacing files with the same name (an old file a new one takes the place of is moved into the buddy's `_removed` folder). An animation that gets a new picture is pointed at it, keeping its menu name. Everything else stays. |
| `"replace"` | The old buddy is replaced completely. |
| `"new"` | Both are kept; the new one gets a number (`kori-2`). |

So to give Kori a new walk, make a folder called `kori` holding just `walk.gif` and drop it in
the inbox. (Updating a buddy that ships with the app makes a copy of it in your characters folder
first, and that copy then takes its place.)

## The command line

From a finished build, give the options directly: `BuddyStudioDesktop.exe --add-character cat.zip`.
From the Godot project, put them after `--`: `godot --headless --path . -- --add-character cat.zip`.

Each of these does its job, prints a report and quits without showing a mate. The exit code is
0 when everything worked and 1 when anything failed, so scripts can check it.

| Option | Does |
| --- | --- |
| `--add-character <path>` | Adds a buddy from a folder, .zip, picture or GIF. Repeat it to add several; loose pictures given together make one buddy. |
| `--name <text>` | Names it (the folder name is made from it). |
| `--update` / `--replace` | Updates or replaces a buddy of the same name instead of adding a copy. |
| `--to <folder>` | Adds to this characters folder instead of the usual one. |
| `--new-character <name>` | Makes a new buddy from the example pictures. |
| `--import-inbox` | Adds everything waiting in the inbox. Something put there a moment ago (and so maybe still being written) is waited for, a few seconds, rather than left for later. |
| `--check-character <folder or id>` | Prints a report on a buddy. |
| `--list-characters` | Lists every buddy and where it lives. |
| `--export <id or folder>` | Saves a buddy's animations as files (see below). |
| `--ai-prompt <id or name>` | Prints AI prompts for a buddy ([AI_PROMPTS.md](AI_PROMPTS.md)). |
| `--list-labels` / `--write-labels <file>` | Prints, or writes, every renamable text ([CUSTOMIZING.md](CUSTOMIZING.md)). |
| `--config <file>` | Reads extra toolkit settings from this file (works with every option). |

One more option opens a window instead of doing a job: `--studio` starts Buddy Studio on its own,
without a mate (and can be combined with `--config` and `--characters`). It is what the
`Open Buddy Studio.cmd` and `open-buddy-studio.sh` launchers in the automatic builds run.

Export options: `--clip <name|all>` (default all), `--format gif|sheet|frames` (default gif),
`--out <folder>` (default the exports folder), `--scale 0.5`, `--background "#ffffff"`.

Paths may be full paths, paths relative to the folder the command runs in, or start with a
`{user}`, `{exe}`, `{documents}` or `{desktop}` token.

### Examples

Windows PowerShell, add every .zip in Downloads:

```powershell
Get-ChildItem "$env:USERPROFILE\Downloads\*.zip" | ForEach-Object {
    .\BuddyStudioDesktop.exe --add-character $_.FullName
    if ($LASTEXITCODE -ne 0) { Write-Warning "Could not add $($_.Name)" }
}
```

macOS / Linux shell, update a buddy from a folder of new art, then export its walk as a GIF:

```sh
./BuddyStudioDesktop --add-character ~/art/kori --update
./BuddyStudioDesktop --export kori --clip walk --format gif --out ~/Desktop
```

An installer that puts a starter set of buddies in place:

```text
BuddyStudioDesktop.exe --add-character "starter\cat.zip" --add-character "starter\dog.zip"
```

A build pipeline that makes shop-page sprite sheets of every animation at half size:

```text
godot --headless --path . -- --export kori --format sheet --scale 0.5 --out build/shop
```

## How adding works

Everything goes through one class, `BuddyImporter` in `toolkit/buddy_importer.gd`, which is
written to be safe:

1. The new buddy is built in a hidden staging folder (its name starts with `.`, so the app
   never sees it). When updating, it starts as a copy of the existing buddy.
2. Animated GIFs are converted into sprite sheets (frame timing and all), and the original GIF
   is kept in the buddy's `_originals` folder.
3. `character.json` is written or updated; comments in it are kept where possible.
4. The buddy is **loaded exactly as the app will load it, decoding every animation**. If that
   fails, the staging folder is deleted and nothing else has changed: a broken download can
   never break a buddy that works.
5. Only then is the old folder swapped for the new one.

Entries in a .zip that try to write outside the folder they are unpacked into (`../`) are
skipped. Nothing in a download is ever run: buddies are pictures and settings, never code.
