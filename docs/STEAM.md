# Releasing Buddy Studio Desktop on Steam

This guide is everything between "the app works" and "the app is on sale on Steam": what the
app already does for Steam, what to switch on in Steamworks (Valve's site for developers), and a
checklist for the store page and the release itself.

Valve changes its rules and sizes now and then. Where a number matters (fees, waiting times,
picture sizes), check it on the linked Steamworks page before relying on it.

## What is already in the app

| Steam feature (all free) | In this app | Where |
| --- | --- | --- |
| **Achievements** | 37, unlocked by using the app (clicks, throws, dances, parties, petting, treats, hide and seek, fishing, perching on windows, making buddies...). They also work without Steam, saved on the player's computer, and are sent to Steam the first time it runs there. | `config/achievements.json`, `app/achievements.gd` |
| **Stats** | `pokes`, `dances`, `throws`, `minutes`, so Steam can show progress towards the achievements that use them. | the `"stats"` list in `config/achievements.json` |
| **Steam Workshop** | Players subscribe to buddies others made, and they appear under **Character** (read-only). Buddy Studio's **Buddies** tab has **Share on the Steam Workshop...** for the player's own picture buddies. | `app/steam.gd`, `tools/studio/buddies_tab.gd` |
| **Rich presence** | Friends see "Dancing the Moonwalk with Kori", in English, Simplified or Traditional Chinese, Japanese, Korean, German, Spanish or French. | `steam/rich_presence/` (`english.vdf`, `schinese.vdf`, `tchinese.vdf`, `japanese.vdf`, `koreana.vdf`, `german.vdf`, `spanish.vdf`, `latam.vdf`, `french.vdf`) |
| **Steam Cloud** | Settings, buddies and achievements follow the player between computers. Needs no code: set up Auto-Cloud (below). | Steamworks only |
| **SteamPipe** (uploading builds) | A script for uploading by hand, and an optional job in the automatic build. | `steam/upload.sh`, `.github/workflows/build.yml` |
| **Steam Deck** | In gaming mode the mates live in the app's own window, as on a phone. In desktop mode they walk about the desktop. | `app/platform.gd` |
| **Overlay, Families, Remote Play...** | Steam provides them without code. Test the overlay: see "Things to test". | |

Things a desktop pet needs that are not Steam features, also in the app:

- **Getting out of the way of full-screen games and videos.** Mates on that screen step aside
  (hidden and stopped) until it closes. The app asks which window is in front about once a
  second, through the DesktopWatch library (`addons/desktop_watch`, C++ source in
  `native/desktop_watch`): `GetForegroundWindow` and `GetWindowRect` on Windows, the window
  manager's standard properties on Linux. For the mates to perch on other windows' title bars it
  also asks, the same way, where the windows a person can see are (`EnumWindows`, `IsZoomed`,
  `GetWindowThreadProcessId` and `DwmGetWindowAttribute` on Windows; `_NET_CLIENT_LIST_STACKING`,
  `_NET_FRAME_EXTENTS` and `_GTK_FRAME_EXTENTS` on Linux), and follows the one a mate stands on;
  every call is listed in `native/desktop_watch/README.md`. **No hooks, no DLL injection, nothing
  read from the game**, not even its window's title: there is nothing for anti-cheat software to
  flag. A player running a game with strict anti-cheat sees only an ordinary program asking the
  ordinary questions.
- **Click-through that does not cut the mate off.** With "Click through empty space", only the
  mate takes clicks; the pointer is polled (`DisplayServer.mouse_get_position()`, no mouse
  hooks). On Windows, where Godot's click-through region also clips drawing, the window keeps
  all of itself and only a small square around the pointer lets the click through, so sparkles
  and shadows are never cut off. **Let every click through** (ghost mode, from the tray icon)
  lets every click past the mates.
- **Sharp on every screen.** Godot (4.7 and 4.8) makes Windows programs "system" DPI aware, so on a second
  screen with another scale Windows stretches them (blurry). DesktopWatch makes the app
  per-monitor DPI aware before Godot opens a window; mates, Buddy Studio, menus and message boxes
  all follow the scale of the screen they are on (Retina Macs and Wayland too, and X11's Xft.dpi),
  with an **Interface size** setting to override it.
- **Light on the CPU.** The app looks at the mates as often as what is on screen needs: the
  Smoothness cap (60 out of the box) while a mate moves, 30 while they rest, 15 while they
  sleep, 5 while they are out of the way of a full-screen game, and at most 30 on battery. A
  mate is only drawn again when it would look different.
- **A tray icon** (Windows notification area, macOS menu bar, Linux trays that support it).
  Clicking it opens the menu, with **Call the mates back** for mates lost on an unplugged screen.
- **Start when I log in**, off until the player switches it on (Settings > On the desktop). On
  Steam the program then asks Steam to start it (see `steam_restart_through_steam`), so
  achievements work and the playtime counts.
- **A frame-rate limit** (Settings > Smoothness), 60 frames a second out of the box. A pet is on
  screen all day, and reviews often mention a pet that makes a laptop's fan spin.
- **Open-source licenses** (Help > Open-source licenses, and `THIRD_PARTY_NOTICES.txt` next to
  the program in every desktop package and Steam depot). The Godot engine is under the MIT
  license, which asks for its notice to go with every copy. Both are made from what is in the
  build: Godot, the libraries inside Godot, and the license file of every add-on in `addons/`
  (DesktopWatch's covers godot-cpp and, for Windows, the MinGW-w64 and GCC runtimes; GodotSteam's
  its own). Exports include `addons/*/license*`. To write the file by hand:
  `godot --headless -s tools/write_notices.gd`.
- **An AI disclosure** ([AI_DISCLOSURE.md](AI_DISCLOSURE.md), and Help > About): most of the app,
  its seven translations included, was written with Claude, Anthropic's AI model;
  ten buddies (Pebble, Lark, Rowan, Biscuit, Mochi, Twiga, Kibo, Hana, Sherlock and Dracula) are
  made from AI-generated pictures, cut into parts and animated by scripts, and four more
  (Scarecrow, Jester, Frankie and Panda) follow AI-generated reference pictures that are not in
  the app.
  The bushes of hide and seek, and the pond, the old boot and the coin of fishing, are cut out of
  AI-generated pictures too. No AI sound or video generator was used. That page also has the answers
  for Steam's content survey.

## Step 1: Steamworks and GodotSteam

1. **Join Steamworks** at [partner.steamgames.com](https://partner.steamgames.com/) and pay the
   **Steam Direct fee**: US$100 per game, which Valve pays back once the game has made
   US$1,000 ([Steam Direct](https://partner.steamgames.com/steamdirect)). Valve also asks for a
   waiting period between paying the fee and releasing; see
   [Onboarding](https://partner.steamgames.com/doc/gettingstarted/onboarding) for its length.
   You get an **App ID**.
2. **GodotSteam is already in the project.** It is the add-on that connects Godot to Steam
   (MIT-licensed; [godotsteam.com](https://godotsteam.com/)), in `addons/godotsteam/`: version
   4.24 (Steamworks SDK 1.65, for Godot 4.4 and newer), with Valve's Steam API libraries for
   Windows x86_64, Linux x86_64 and macOS. Nothing to install, and no key or account is needed
   for it: until the App ID is set (next step), Steam is simply off.
   - `tools/steam/get_godotsteam.sh` put it there: it downloads the version it names from
     GodotSteam's releases on [Codeberg](https://codeberg.org/godotsteam/godotsteam/releases),
     checks the file's SHA-256, and keeps only what the app ships (no Android, 32-bit or ARM
     builds, and not the editor's "updater" plug-in, which looks online for new versions). To
     move to a newer GodotSteam, change `VERSION` and `SHA256` at its top and run it again.
     (GodotSteam's releases are no longer on GitHub.)
   - `tests/run_tests.gd` checks that this GodotSteam has every method and signal
     `app/steam.gd` uses, each taking the arguments the app gives it, and
     `tests/check_native.gd` (run by the automatic build on Windows) that it loads there.
   - Exports put the libraries where each system looks for them: next to the program on Windows
     (`libgodotsteam…dll`, `steam_api64.dll`) and Linux (`libgodotsteam…so`, `libsteam_api.so`),
     and in `Contents/Frameworks` in the macOS app. The Web and Android export presets leave
     `addons/godotsteam/` out, as Steam is not on those platforms.
   - Valve's libraries are covered by the Steamworks SDK Access Agreement, which lets games ship
     them; Help > Open-source licenses and `THIRD_PARTY_NOTICES.txt` say so.
3. **Set the App ID.** Do not commit it to `config/buddy_config.json` if you also sell the app
   elsewhere (itch.io, your own site): a build with an App ID asks Steam to start it. Instead:
   - **Automatic builds**: add the repository *variable* `STEAM_APP_ID`. The Steam job (Step 4)
     writes it into the Steam builds only.
   - **Trying it from the Godot editor**: put `{"steam_app_id": 1234560}` in the
     `buddy_config.json` in your own user folder (Help > Where your files are), or start with
     `--config my-steam.json`. Steam must be running, logged in to an account that owns the
     game.
   - **Trying an exported build outside Steam**: put a file named `steam_appid.txt` holding the
     App ID next to the program. Never ship that file (it is in `.gitignore`).

The settings for Steam in `config/buddy_config.json`:

| Setting | Out of the box | What it does |
| --- | --- | --- |
| `steam_app_id` | `0` | The App ID. 0 = no Steam at all. |
| `steam_restart_through_steam` | `true` | Started some other way (a double-click, "Start when I log in")? Steam starts it again, so achievements work and the playtime counts. Never from the editor or with a `steam_appid.txt`. |
| `steam_workshop` | `true` | Show subscribed Workshop buddies, and the Share button in Buddy Studio. |
| `achievements` | `true` | Keep achievements at all (with or without Steam). |
| `features` | all `true` | Which features the build has. A feature can be set to `"steam_dlc:<DLC App ID>"` to be there only for players who own that DLC. See [CUSTOMIZING.md](CUSTOMIZING.md), "Features". |

Settings > Your characters shows **Find more on the Steam Workshop** while Steam is on, and the
log says why Steam is off when it is (`Steam: ...`).

## Step 2: set up the game in Steamworks

All in Steamworks > your app > **App Admin** (Edit Steamworks Settings). Press **Publish**
afterwards: nothing takes effect until it is published.

### Achievements and stats (Stats & Achievements)

Make each achievement with **exactly** the id below as its API name. The names and descriptions
are the ones the app shows; change them in `config/achievements.json` and here together.
Ready-made 256 x 256 icons are in `steam/achievement_icons/` (made by
`godot --headless -s tools/steam/make_achievement_icons.gd` from Kori and Ember's pictures, and
Old Boot's and Lucky Coin's from the boot and the coin of fishing; swap in drawn ones whenever you
like). Steamworks can make the grey "unachieved" icon from each.
Steamworks also takes each name and description in other languages, for the Steam overlay and
library: the ones the app shows are in `config/translations/` (`zh_CN.json` for Simplified
Chinese, `zh_TW.json` Traditional Chinese, `ja.json` Japanese, `ko.json` Korean, `de.json`
German, `es.json` Spanish and `fr.json` French; `achievement.<API name>.name` and
`.description`).

| API name | Name | Description | Unlocked when | Hidden |
| --- | --- | --- | --- | --- |
| `HELLO_THERE` | Hello There | Give your buddy a click. | 1 click | |
| `BEST_FRIENDS` | Best Friends | Click your buddies 500 times. | 500 clicks | |
| `RISE_AND_SHINE` | Rise and Shine | Wake a napping buddy with a click. | 1 wake-up | |
| `FIRST_DANCE` | First Dance | Watch your buddy dance. | 1 dance | |
| `DANCE_MACHINE` | Dance Machine | Watch 250 dances. | 250 dances | |
| `FULL_REPERTOIRE` | Full Repertoire | See all 15 built-in dance moves. | 15 different moves | |
| `SIGNATURE_MOVES` | Signature Moves | See 3 dances that belong to a character. | 3 characters' own dances | |
| `YEET` | Yeet | Throw your buddy across the screen. | 1 throw | |
| `FREQUENT_FLYER` | Frequent Flyer | Throw your buddies 100 times. | 100 throws | |
| `NAP_TIME` | Nap Time | Catch your buddy taking a nap. | 1 nap | |
| `PARTY_STARTER` | Party Starter | Start a dance party. | 1 party | |
| `FULL_HOUSE` | Full House | Have 3 mates on the desktop at once. | 3 mates | |
| `MEET_THE_GANG` | Meet the Gang | Meet 3 different characters. | 3 characters | |
| `GOOD_COMPANY` | Good Company | Spend an hour together. | 60 minutes running | |
| `OLD_FRIENDS` | Old Friends | Spend 24 hours together. | 1,440 minutes running | |
| `BUDDY_MAKER` | Buddy Maker | Make or add a buddy of your own. | 1 buddy made or added | |
| `SAY_CHEESE` | Say Cheese | Export an animation as a GIF or PNG. | 1 export | |
| `SHARING_IS_CARING` | Sharing Is Caring | Share a buddy on the Steam Workshop. | 1 Workshop share | |
| `ADOPTED` | Adopted | Bring a buddy home from the Steam Workshop. | 1 Workshop buddy shown | |
| `THE_WHOLE_GANG` | The Whole Gang | Meet 10 different characters. | 10 characters | |
| `SHOWSTOPPER` | Showstopper | See 15 dances that belong to a character. | 15 characters' own dances | |
| `PARTY_ANIMAL` | Party Animal | Start 25 dance parties. | 25 parties | |
| `A_WEEK_TOGETHER` | A Week Together | Spend 168 hours together, a week's worth. | 10,080 minutes running | |
| `GENTLE_TOUCH` | Gentle Touch | Pet your buddy. | 1 petting | |
| `WELL_LOVED` | Well Loved | Pet your buddies 100 times. | 100 pettings | |
| `SNACK_TIME` | Snack Time | Give your buddy a treat. | 1 treat | |
| `A_BIT_OF_EVERYTHING` | A Bit of Everything | Give your buddies every kind of treat. | 3 different treats | |
| `NOT_ANOTHER_BITE` | Not Another Bite | Offer a treat to a buddy that is full up. | 1 treat turned down | yes |
| `SEEING_STARS` | Seeing Stars | Poke your buddy until it is dizzy. | 1 dizzy buddy | yes |
| `PEEKABOO` | Peekaboo | Find your buddy in hide and seek. | 1 buddy found | |
| `EAGLE_EYED` | Eagle-Eyed | Find your buddy at the first bush 5 times. | 5 buddies found at the first bush | |
| `PLAYMATES` | Playmates | Watch one mate find another in hide and seek. | 1 mate found by another | |
| `GONE_FISHING` | Gone Fishing | Send a buddy fishing. | 1 trip | |
| `OLD_BOOT` | Old Boot | Fish an old boot out of the pond. | 1 boot | |
| `LUCKY_COIN` | Lucky Coin | Fish a coin out of the pond. | 1 coin | |
| `PATIENT_ANGLER` | Patient Angler | Catch 10 things while fishing. | 10 catches | |
| `WINDOW_SEAT` | Window Seat | See your buddy up on top of one of your windows. | 1 buddy up on a window | |

The six from `GENTLE_TOUCH` to `SEEING_STARS` are about petting, treats and moods (see
[CUSTOMIZING.md](CUSTOMIZING.md), "Features"). If your Steam build leaves one of those out
(`STEAM_FEATURES_OFF`), leave its achievements out of Steamworks too: `GENTLE_TOUCH` and
`WELL_LOVED` go with `petting`, `SNACK_TIME`, `A_BIT_OF_EVERYTHING` and `NOT_ANOTHER_BITE` with
`feeding`, and `NOT_ANOTHER_BITE` and `SEEING_STARS` with `moods`. The app never gives them in
such a build, but Steam would still list them. The same goes for the three after them, about hide
and seek: `PEEKABOO` and `EAGLE_EYED` go with `hide_and_seek`, and `PLAYMATES` with
`hide_and_seek_mates`; for the four after them, `GONE_FISHING`, `OLD_BOOT`, `LUCKY_COIN` and
`PATIENT_ANGLER`, which go with `fishing`; and for the last, `WINDOW_SEAT`, which goes with
`perching`.

`WINDOW_SEAT` can only be had where the mates can climb onto other windows: on Windows, and on
Linux under X11 (the Steam Deck in desktop mode included). On a Mac, or on Linux under Wayland,
the app does not show it (unless it was had on another computer), but Steam lists it for every
player of the game all the same. If you sell the game on macOS, you may prefer to leave it out of
Steamworks, or say in its description that it needs Windows or Linux.

Then make eight **stats**, type **INT**, set by the client, default 0, "increment only" ticked:
`pokes`, `dances`, `throws`, `minutes`, `moves_seen`, `own_dances`, `characters_seen`,
`parties`. Then give each achievement that counts one of them a progress bar: choose the stat
under the achievement's "Progress Stat", min 0, max its goal (for example `BEST_FRIENDS` with
`pokes`, max 500; `FULL_REPERTOIRE` with `moves_seen`, max 15; `THE_WHOLE_GANG` with
`characters_seen`, max 10). Steam then shows "7 / 15" under it. The rest count something that
is not a Steam stat and need no bar.

**Seed the Workshop on launch day:** share two or three buddies there yourself (Buddy Studio >
Buddies > Share on the Steam Workshop...). Until the Workshop has something to subscribe to,
nobody can earn `ADOPTED`.

### Rich presence (Community > Rich Presence)

Upload `steam/rich_presence/english.vdf`, `schinese.vdf` (Simplified Chinese), `tchinese.vdf`
(Traditional Chinese), `japanese.vdf`, `koreana.vdf`, `german.vdf`, `spanish.vdf` and
`french.vdf`, one file for each language. Steam takes each file's language from the "Language"
line inside it, not from its name. `latam.vdf` is Spanish for Latin America (Steam's "latam"), with
the same texts as `spanish.vdf`; upload it too if the store lists that language, as the app shows
itself in Spanish there as well. For another language, copy `english.vdf` and translate it,
changing "english" in both places.

### Steam Cloud (Steam Cloud)

Use **Auto-Cloud**: Steam copies files from the player's folder itself; the app needs no code.

- **Byte quota per user**: 100 MB (buddies are pictures); **files per user**: 2,000.
- **Root paths** (one root, with overrides, so the files are shared between Windows, macOS and
  Linux):

  | Root | Subdirectory | Pattern | Recursive |
  | --- | --- | --- | --- |
  | `WinAppDataRoaming` | `Buddy Studio Desktop` | `*.json` | no |
  | `WinAppDataRoaming` | `Buddy Studio Desktop/characters` | `*` | yes |

  with **Root overrides** for both rows: macOS > `MacAppSupport`, Linux > `LinuxXdgDataHome`
  (same subdirectory). These are the app's user folders: `%APPDATA%\Buddy Studio Desktop`,
  `~/Library/Application Support/Buddy Studio Desktop` and `~/.local/share/Buddy Studio Desktop`.
- `*.json` is `settings.json`, `achievements.json`, and the player's own `labels.json` and
  `buddy_config.json`. **Leave out `ai_keys.cfg`**: it is encrypted with the computer's own id,
  so it cannot be opened anywhere else.
- If you rename the app's folder (Project Settings > Application > Config > Custom User Dir
  Name), change the subdirectory here too.

### The Workshop (Workshop > General)

Switch on **Enable ISteamUGC for file transfer**, and make the Workshop visible to players when
you are ready. Shared buddies carry the tag `Buddy`; add it to the Workshop's tags if you set
tags up. Players must accept the Workshop agreement before their first item is visible to
others; the app opens the item's page in Steam for that when Steam says so.

### Installation and launch options (Installation > General, and SteamPipe > Depots)

- **Depots**: one each for Windows, Linux and macOS. The automatic Steam job uploads to
  App ID + 1 (Windows), + 2 (Linux) and + 3 (macOS), the way
  [steam-deploy](https://github.com/game-ci/steam-deploy) numbers depots; Steamworks suggests
  those numbers when the depots are added in that order. If yours differ, use
  `steam/upload.sh`, which takes each depot's number.
- **Launch options**:

  | Description | Executable | Arguments | OS |
  | --- | --- | --- | --- |
  | (none: the default) | `BuddyStudioDesktop.exe` | | Windows |
  | Open Buddy Studio | `BuddyStudioDesktop.exe` | `--studio` | Windows |
  | (none) | `BuddyStudioDesktop.x86_64` | | Linux + SteamOS |
  | Open Buddy Studio | `BuddyStudioDesktop.x86_64` | `--studio` | Linux + SteamOS |
  | (none) | `BuddyStudioDesktop.app` | | macOS |
  | Open Buddy Studio | `BuddyStudioDesktop.app` | `--studio` | macOS |

## Step 3: the store page

Make the store page early and set it to **Coming Soon**: wishlists collect from then on, and
Valve asks for the page to be visible for a while before release (two weeks is the figure most
guides give). Valve reviews the store page and the build separately before release
([review process](https://partner.steamgames.com/doc/store/review_process)); allow several
days for each.

- **Pictures** (sizes from [Graphical assets](https://partner.steamgames.com/doc/store/assets);
  check there, as they changed in 2024): header capsule 920 x 430, small capsule 462 x 174,
  main capsule 1232 x 706, vertical capsule 748 x 896, page background 1438 x 810, library
  capsule 600 x 900, library header 920 x 430, library hero 3840 x 1240, library logo
  1280 x 720, community icon 184 x 184, and at least 5 screenshots (1920 x 1080). Capsules may
  show only the game's art and name: no review scores, awards or "sale" text.
  `docs/buddies.gif`, `docs/studio.png` and the tutorial video are a start for screenshots.
- **A trailer.** `tools/tutorial/` records the 81-second tour from the app itself; a shorter,
  livelier cut makes a good store trailer.
- **Description, tags, languages.** Tags that fit: Casual, Cute, Relaxing, Simulation, Idler,
  Level Editor (Buddy Studio). The app's interface (menus, Buddy Studio, the Settings page,
  the achievements) is in English, Simplified and Traditional Chinese, Japanese, Korean, German,
  Spanish and French, so tick **Interface** for those eight in the store's language table (and
  Spanish for Latin America, which gets the same Spanish); the help pages are in English only,
  and the app has no sound. The translations were made with an AI model and still want a native
  speaker's eye before launch. Another interface language needs no code, only one more file in
  `config/translations/`.
- **System requirements.** Windows 10 or newer (64-bit); macOS 11 (Big Sur) or newer on an Intel
  Mac, macOS 13 (Ventura) or newer on Apple Silicon (what Godot's Mac export has asked for since
  4.7.1); Linux (64-bit); any graphics that runs OpenGL 3.3 (the app uses Godot's "Compatibility"
  renderer).
- **Content survey and age rating.** Fill in the content survey, and the free IARC
  questionnaire in Steamworks for age ratings.
- **AI.** Valve asks every game whether it uses generative AI for anything players see,
  pre-made or made while the game runs ("live-generated"), and for live-generated content, what
  guardrails stop it making something illegal. Players can report such content through the
  overlay. [AI_DISCLOSURE.md](AI_DISCLOSURE.md) has the full story and suggested answers. In
  short:
  - **Pre-generated: yes.** Most of the code, the in-app text (help, menus, achievements, and the
    translations into seven languages) and the scripts that make the bundled characters'
    pictures were written with Claude (Anthropic), directed by the developer; the commit history marks every such change. Say so in the survey
    and, if you like, in the store description.
  - **AI-generated art is in the app.** Pebble, Lark, Rowan, Biscuit, Mochi, Sherlock and
    Dracula are made from pictures the developer generated with an AI image tool, and Twiga and
    Kibo from an AI-generated picture the developer supplied, and Hana from another: a script cuts
    each picture into parts and animates them (`characters/*/_source/make_frames.py`, which reads
    the picture beside it as `reference.*`). The bushes of hide and seek, and the pond, the old boot
    and the coin of fishing, are cut out of AI-generated pictures in the same way
    (`art/bushes/_source/make_bushes.py`, `art/fishing/_source/make_fishing.py`). Say that in the
    survey; it is the part players see. The designs of Scarecrow, Jester, Frankie and Panda
    follow AI-generated reference pictures that are not in the app (Panda's is counted as
    AI-generated, as Hana's is), and the other buddies are drawn by scripts with no picture
    involved.
  - The **AI keys** tab lets a player use *their own* Google Gemini key to draw sprite sheets
    while the app runs. That is live-generated content. Either disclose it (guardrails: the
    player's own key and account, Google's own safety filters, the app asks before every
    request, and the result stays on the player's computer unless they choose to share it), or
    take the feature out of the Steam builds: set the repository variable
    `STEAM_ALLOW_API_KEYS` to `false` (the Steam job then writes `"allow_api_keys": false`).
  - The **AI prompts** tab only writes text for the player to copy into a tool of their own; it
    makes nothing itself.
- **Which buddies.** The Steam builds ship every buddy in `characters/`, unless the repository
  variable `STEAM_CHARACTERS` names the ones to ship (folder names, for example
  `kori lark rowan`). For builds made by hand, use `python3 tools/choose_characters.py` the same
  way (see CUSTOMIZING.md). Ship only characters you have the rights to sell: everything in the
  repository now is original or public domain.
- **Privacy.** The app sends nothing anywhere, except to Google or Anthropic when a player uses
  their own AI key, and to Steam. A short privacy policy saying so is worth linking from the
  store page.

**Before release, also change** `com.example.buddystudiodesktop` (the macOS bundle id and
Android package name in `export_presets.cfg`) to an id of your own, such as
`com.yourname.buddystudiodesktop`. Players will not see it, but Apple's notarization and Google
Play use it, and it cannot be changed later without the Android app counting as a new one.

**Free extras worth a look:** a **Playtest** (a free separate app for testers, with its own
sign-up button on the store page), a **demo** (needed for Steam Next Fest), **Steam Trading
Cards** (offered by Valve once a game sells enough; needs card art), and **Steam Inventory**
(item drops such as hats for buddies; would need code).

## Step 4: uploading builds

**No API key is needed to release.** Builds go up with SteamPipe (Valve's `steamcmd`), which
logs in as a Steam account: the *build account*. What it takes
([Uploading to Steam](https://partner.steamgames.com/doc/sdk/uploading)):

- **A build account**: a Steam account (best made just for this, at
  [store.steampowered.com/join](https://store.steampowered.com/join)) that an administrator of
  your Steamworks account adds and gives only the permissions **Edit App Metadata** and
  **Publish App Changes To Steam**. Steam Guard asks for a code the first time it logs in on a
  computer; after that the login is kept in steamcmd's `config/config.vdf`.
- **The App ID and the depot IDs** (App Admin > SteamPipe > Depots): normally App ID + 1
  (Windows), + 2 (Linux) and + 3 (macOS).
- **Putting a build live on the default branch is always done by hand**, in Steamworks >
  SteamPipe > Builds: Steam does not let a script do it. Scripts may put a build live on another
  branch (`beta`). Valve also says a build account that sets builds live for a released game
  needs a phone number or the Steam Mobile app on it, to confirm.
- **A Steamworks Web API key is not involved.** Publisher Web API keys are for a game's own
  servers calling Valve's Web API; this app has none. Valve's rule for them: never ship one in a
  game, and never commit one.

**What to get from [Steamworks downloads](https://partner.steamgames.com/downloads/list)** (it
asks you to sign in to Steamworks): the **Steamworks SDK**. Of it, this project uses only
`tools/ContentBuilder`, the uploader: unzip the SDK into `steam/` (making `steam/sdk/`, which git
ignores) and `steam/upload.sh` uses its steamcmd. Everything else in it is already covered:
Valve's runtime libraries come with GodotSteam (Step 1), and the automatic build downloads
steamcmd by itself. Do not commit the SDK: only those runtime libraries may be shipped.

**By hand** (a release whenever you choose; nothing stored on GitHub):

1. Get the builds: download the Windows, Linux and macOS packages from the "Build" workflow (or
   export them in Godot with the App ID set), then lay them out for the depots:
   `sh steam/upload.sh --unpack DIR` (DIR holds the downloaded packages).
2. Once per computer, log in so Steam Guard knows it (it asks for the password and a code):
   `STEAM_USERNAME=YOUR_BUILD_ACCOUNT sh steam/upload.sh --login`
3. Upload: `STEAM_APP_ID=... STEAM_DEPOT_WINDOWS=... STEAM_DEPOT_LINUX=... STEAM_DEPOT_MACOS=...
   STEAM_USERNAME=YOUR_BUILD_ACCOUNT sh steam/upload.sh beta` (`PREVIEW=1` checks everything
   without uploading; without `beta` the build is only uploaded).
4. Try it on the beta branch, then put it live in Steamworks > SteamPipe > Builds.

steamcmd comes from the SDK (above) or [on its own](https://developer.valvesoftware.com/wiki/SteamCMD)
(on the PATH, or named by `STEAMCMD`).

**Automatically.** Pushing a tag such as `v1.6.0` runs the "Build" workflow. With these set
(Settings > Secrets and variables > Actions), it also exports Windows, Linux and macOS builds
with the App ID in them and uploads them with SteamPipe to the branch `beta` (or
`STEAM_BRANCH`), never to the default one:

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `STEAM_APP_ID` | the App ID. A *repository* variable (the job checks it before it enters its environment). |
| Variable | `STEAM_BRANCH` | optional; a branch made in Steamworks (SteamPipe > Builds). Never `default`. |
| Variable | `STEAM_DEPOT_WINDOWS`, `STEAM_DEPOT_LINUX`, `STEAM_DEPOT_MACOS` | optional; the depot IDs, if they are not App ID + 1, + 2, + 3 |
| Variable | `STEAM_ALLOW_API_KEYS` | optional; `false` takes the AI keys tab out of the Steam builds |
| Variable | `STEAM_CHARACTERS` | optional; the buddies the Steam builds ship (folder names). Unset: all of them |
| Variable | `STEAM_FEATURES_OFF` | optional; the features to leave out of the Steam builds, separated by commas, each named as in `config/buddy_config.json` (`feeding,moods`; an older switch by its own name, such as `inbox_enabled`). A name that is not a feature stops the build. See [CUSTOMIZING.md](CUSTOMIZING.md), "Features" |
| Secret | `STEAM_USERNAME` | the build account's name |
| Secret | `STEAM_CONFIG_VDF` | that account's `config/config.vdf`, base64: `sh steam/upload.sh --login` says where it is and prints the commands that store both secrets |

The upload job runs in a GitHub **environment** named `steam` (GitHub makes it the first time).
The two secrets can be repository secrets, or kept in that environment (Settings > Environments
> steam > Environment secrets) so that only this job can read them. Add yourself under
**Required reviewers** there and every upload waits for your approval. If steamcmd ever asks for
a new Steam Guard code, run `--login` again and replace `STEAM_CONFIG_VDF`.

Try the build on the beta branch (Steam > the game > Properties > Betas), then put it live on
the default branch in Steamworks > SteamPipe > Builds.

## Things to test on Steam before release

The Steam code is tested here with a stand-in that has GodotSteam's names (`tests/run_tests.gd`,
"Steam"), and the real GodotSteam is checked to have them all, but nothing here can stand in for
Steam itself. Try it once with your App ID:

1. Start from Steam. The log (`buddy-studio-desktop.log`) says `Steam: started for app ...`.
2. Click a buddy: **Hello There** appears above it and on Steam (it can take a few seconds).
3. Friends list: your status reads "Hanging out with Kori".
4. Share a buddy from Buddy Studio; accept the agreement on its page; subscribe from a second
   account: it appears under **Character** and in the Buddies tab as "from the Steam Workshop".
5. Start the program directly (double-click): Steam starts it again.
6. **Windows, two screens with different scales** (say a laptop at 150% and a monitor at 100%):
   drag a mate from one to the other. It should stay sharp and keep its size, and Buddy Studio
   should resize as it crosses. The log says `per-monitor DPI` at start-up when the DesktopWatch
   library took effect (`tests/check_native.gd` prints it too).
7. **A full-screen game**, ideally one with anti-cheat (any competitive online game): the mates
   on its screen step aside within a second and come back when you alt-tab or quit. Also a video
   in a browser's full screen, and a maximised ordinary window (the mates must stay).
8. **Click-through on Windows**: click on the empty space round a dancing mate (the click should
   reach the window below, and the sparkles should not be cut off), and try **Let every click
   through** from the tray icon.
9. **The overlay.** Each mate is a small, see-through, borderless window that is always on top
   and never takes focus. Check that Shift+Tab, the achievement pop-ups and the overlay's
   drawing do not leave a black box or a frame around a mate. If they do, the in-app note above
   the mate already announces achievements, so turning the overlay off for the game is fine.
10. A Steam Deck in gaming mode, if you can: the mates should be in one landscape window.
11. Steam Cloud: change a setting on one computer, start on another.
