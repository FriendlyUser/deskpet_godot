# Buddy Studio Desktop for Godot

![All thirteen buddies dancing](docs/buddies.gif)

**New here?** Watch [the 81-second tour](docs/tutorial.mp4), then follow
[docs/TUTORIALS.md](docs/TUTORIALS.md). Programmers: [docs/EXTENDING.md](docs/EXTENDING.md).

Make your own desktop buddy. A buddy lives on the desktop: it stands on the taskbar, wanders
about, sits, naps, can be picked up and thrown, and breaks into dance moves on its own or
whenever it is asked. This toolkit is the whole thing, in plain GDScript for Godot 4.8, plus
everything needed to make, change, brand and ship buddies of your own:

- **A clean Settings page**: the switches, where your characters are saved (with a button that
  opens the folder), and how settings are saved, on one page.
- **Buddy Studio**: one window to make buddies, import art, set up every animation by pointing
  and clicking, preview them, export GIFs and PNGs, write AI prompts, and rename every label.
- **Drop-in art**: drag pictures, **animated GIFs**, folders or .zip files onto a mate and it
  becomes a new buddy. GIFs are converted for you, in pure GDScript.
- **Automation**: a watched **inbox** folder and a **command line** for scripts, installers and
  build pipelines (`--add-character`, `--export`, `--import-inbox`...).
- **GIF and PNG export**: any animation as an animated GIF, a sprite sheet or single frames, or a
  recorded **performance** of any buddy doing any move.
- **Phones and tablets too**: an Android build in which the mates live inside the app, a finger
  does what the mouse does, and the Settings page fills the screen (a smaller feature set; see
  "On a phone or tablet" below).
- **AI-ready, AI-free**: Buddy Studio writes prompts for whatever AI image tool you already use.
  Out of the box nothing calls an AI, sends anything anywhere, or costs anything, and no API key
  is included.
- **Bring your own key (optional)**: users can paste their own Google Gemini or Anthropic key in
  Buddy Studio > **AI keys** to have descriptions written and (Gemini) sprite sheets drawn and
  added for them. Keys stay encrypted on the user's own computer, every request asks first, and
  game makers can switch the feature off.
- **Customise every build**: every text is renamable (or translatable), and each build decides
  where its buddies live (user folder, next to the program, Documents, anywhere), all in
  commented JSON files, without touching code.
- **Ready for Steam**: achievements (which work without Steam too), Steam stats, rich presence,
  the **Steam Workshop** for sharing buddies, Steam Cloud, SteamPipe upload scripts and a Steam
  Deck mode, through GodotSteam (in `addons/godotsteam`). All optional: until a Steam App ID is
  set, Steam is simply off. See [docs/STEAM.md](docs/STEAM.md) for the whole road to a Steam
  release.
- **A good desktop citizen**: a tray icon, "Start when I log in" (off until switched on), a
  frame-rate limit so a pet that is on screen all day stays light, and the open-source licenses
  in the help.
- **Out of the way when it should be**: buddies step aside while a full-screen game or video is
  in front, let clicks through their empty space (or every click, in ghost mode), stay sharp on
  every screen of a mixed-DPI desktop, and draw only as often as they need to (less when
  resting, asleep or on battery). The desktop is only ever asked, never hooked: no DLL
  injection, no global hooks, nothing an anti-cheat would mind. See
  [native/desktop_watch](native/desktop_watch/README.md).
- **Safe by design**: every import is built and checked in a staging folder before it replaces
  anything, and downloads (Workshop buddies included) are never run as code.
- **A template to learn from**: every script starts with what it is for, and every function and
  setting is commented. 535 automatic checks cover the engine and the toolkit, and a tour of
  the real app and a run of every command-line option check it from the outside.

![The Settings page, the first tab of Buddy Studio](docs/studio.png)

It comes with thirteen buddies:

![Remix in five poses](docs/remix.png)

**Remix the DJ** is a robot in a hoodie drawn entirely in code, with arms, legs, headphones and
an LED face. Every limb follows the choreography, so Remix does all 15 dance moves with the
whole body. It is also the buddy every other one falls back to if it cannot be loaded.

![Kori in six poses](docs/kori.png)

**Kori the ice cube** is a picture buddy: its animations are sprite sheets drawn by a script (in
`characters/kori/_source`). It blinks, shivers, drips, waddles and sits on a little puddle, and
has three dances of its own: **Ice Skate**, **Meltdown** and **Brr!**. Kori is the buddy a new
mate starts as.

![Ember in six poses](docs/ember.png)

**Ember** is a ball of fire with a flame on its head, another picture buddy drawn by a script
(in `characters/ember/_source`). Its flame
flickers all the time, leans back when Ember moves and stays upright when it leans, and burns
down to a little flicker with a wisp of smoke when it naps. It glows, lets embers drift up,
waddles about on stubby legs and has three dances of its own: **Flare Up**, when its flame
roars up into a column in a burst of sparks; **Hot Potato**, hopping from foot to foot on a
floor too hot to stand on; and **Fireworks**, when it sends a spark up out of its flame to
burst in the sky. Pick it under **Character**, or start with `-- --character ember`.

![Sherlock in seven poses](docs/sherlock.png)

**Sherlock** is a pocket-sized detective in a deerstalker and a tweed Inverness coat, never
without his magnifying glass. He raises it to look about (his eye swims up huge behind the
lens), strokes his chin in thought, examines his shoes when he sits down, and dozes with his hat
tipped over his eyes; his cape and coat tails swing after him when he moves. He waves his glass
on every beat of the built-in dance moves, and has three dances of his own: **Violin Solo**,
playing with his eyes closed as the notes float up; **Elementary!**, puzzling under a "?" until
it comes to him in a burst of sparkles; and **On the Case**, a ten-second mystery in which he
spots paw prints, sneaks after them through his glass and finds the kitten that made them,
which rides home on his hat. Pick him under **Character**, or start with
`-- --character sherlock`.

![Dracula in six poses](docs/dracula.png)

**Dracula** is a little vampire count with a widow's peak, red eyes and two small fangs, in a
tall-collared cape that is black outside and crimson inside, with a pet bat that hangs from his
collar. His cape stirs as he stands, his bat wakes now and then to fly once round his head, he
sips from a goblet when he sits, and he naps wrapped in his cape with the bat asleep upside
down beside him. He flings his cape wide on every beat of the built-in dance moves, and has two
dances of his own: **Bat Swarm**, vanishing in a puff of smoke while a swarm of bats circles
where he stood; and **Night Flight**, ten seconds as a bat looping under a crescent moon with
his little bat close behind, before he lands as himself with a bow. Pick him under
**Character**, or start with `-- --character dracula`.

Sherlock Holmes (from Arthur Conan Doyle's stories) and Count Dracula (from Bram Stoker's novel)
are public-domain characters. These two are original designs, drawn entirely by the scripts in
their `_source` folders with the drawing tools in `tools/chibi_art.py`; nothing in them is
traced or taken from a picture.

![Pebble in seven poses](docs/pebble.png)

**Pebble** is a round little penguin with big glossy eyes, a tuft of feathers on top and a
knitted coral scarf, and it treasures a smooth stone (penguins give each other pebbles as
presents). It waddles from foot to foot, bounces for joy, tilts its head when something is
curious, sits admiring and polishing its pebble, and naps hugging it, a sleepy bubble swelling
at its beak. It flaps its flippers on every beat of the built-in dance moves (**Flipper Flap**)
and has three dances of its own: **Belly Slide**, a flop and a long slide across the snow, a
spin, and back; **Fish Snack**, catching a fish thrown to it and gulping it down, hearts and
all; and **Snow Day**, ten seconds of falling snow in which it catches flakes, sneezes one off
its beak, pats together a little snow penguin like itself, gives it a cuddle and waves it
goodbye. It is an original character, drawn by the script in `characters/pebble/_source`. Pick
it under **Character**, or start with `-- --character pebble`.

![Scarecrow in seven poses](docs/scarecrow.png)

**Scarecrow** is a friendly scarecrow with a burlap sack for a head, two odd button eyes, rose
patches for cheeks and a stitched smile, in a floppy straw hat with a sunflower in its band, a
patched flannel shirt and jeans held up with a rope, straw poking out at every cuff. His best
friend is a little crow who rides about on his hat. He sways in the breeze while the crow hops
down to the brim to caw at him, catches a straw that slips out of his sleeve and tucks it back
in, sits on a hay bale while the crow comes down to his hand, and naps with his hat over his
eyes and the crow asleep on top. He does a floppy hop on every beat of the built-in dance moves
(**Hay Shake**) and has three dances of his own: **Hoedown**, heel kicks, knee slaps and a heel
click, and a "yee-haw!" that pops his hat off his head; **Straw Storm**, windmill arms until his
stuffing bursts out and leaves him dizzy, and he stuffs it all back in; and **Harvest Moon**,
ten seconds under a big orange moon in which a pumpkin pops into his hands, lights up with a
friendly face, and waltzes with him while leaves swirl and his crow flies loops round them. He
is an original character, drawn by the script in `characters/scarecrow/_source`. Pick him under
**Character**, or start with `-- --character scarecrow`.

![Jester in eight poses](docs/jester.png)

**Jester** is a court jester in red and sunflower yellow, worn the old way, one colour on each
side and swapped over from top to bottom: a hood with three floppy points, each with a golden
bell, a cream ruff with a bell on every point, a tunic of red and yellow diamonds, and violet
shoes whose toes curl up into a bell. He skips about with his knees up high, shakes his head to
ring his bells, tosses a ball and catches it, winks, bows, puts on a puppet show with his
marotte (a tiny jester's head on a stick, who talks back), and naps with a point of his hood
flopped over his eyes. He jigs with his arms flung up on every beat of the built-in dance moves
(**Jingle Jig**) and has three dances of his own: **Juggling Act**, three balls in a cascade
until one comes down and sits on top of his head; **Cartwheels** through the air, one way and
back; and **Banana Slip**, ten seconds in which he struts off with his nose in the air, steps on
a banana peel, sees stars, is laughed at by his marotte, laughs too and dances a jig with it. He
is an original character, drawn by the script in `characters/jester/_source`. Pick him under
**Character**, or start with `-- --character jester`.

![Lightbulb in six poses](docs/lightbulb.png)

**Lightbulb** is a little glass bulb on a silver screw base, with a coiled filament glowing inside
it, drawn by a script like Ember (in `characters/lightbulb/_source`). It glows warm and steady
with a faint hum, blinks, and now and then flickers off and on with a little zap and looks up at
itself in surprise; it waddles about on stubby legs and naps dimmed down to a faint orange glow.
Its glow pulses brighter on every beat of the built-in dance moves (**Glow Bop**), and it has three
dances of its own: **Bright Idea**, thinking with its light turned low until a "!" pops up and it
flares into a burst of rays; **Flicker**, a jerky robot dance with its light stuttering off and on
in time and little sparks of electricity; and **Disco Glow**, spinning round while its light runs
through the rainbow and throws spots of coloured light all round it. It is an original character.
Pick it under **Character**, or start with `-- --character lightbulb`.

![Scissors in six poses](docs/scissors.png)

**Scissors** is a friendly pair of school scissors standing on the points of its two steel
blades, which are its legs. Its coral and teal finger loops are its big round eyes, with a little
face at the pivot screw, so every snip opens its eyes and its legs together. It walks with a
snip-snip stride, blinks, gives a happy double snip, polishes a blade until it gleams, sits with
its blades out in front swinging them, and naps shut, leaning on its points. It snips open and
shut on every beat of the built-in dance moves (**Snip Step**) and has three dances of its own:
**Confetti Cut**, snipping a sheet of coloured paper to pieces and flinging the confetti up;
**Paper Chain**, cutting out a chain of little paper dolls that unfold and dance beside it before
they flutter away; and **Scissor Kick**, a can-can of high kicks with its blades and a bow. It is
an original character, drawn by its own script (in `characters/scissors/_source`), like the
Lightbulb. Pick it under **Character**, or start with `-- --character scissors`.

![Gorilla in six poses](docs/gorilla.png)

**Gorilla** is a big, gentle chibi silverback: charcoal-black fur with a silver saddle on its back,
a lighter grey face, chest, palms and soles, kind brown eyes under a heavy brow, and long strong
arms, so it stands and walks on its knuckles. It looks about, scratches its head, gives its chest
two proud little pats, sits down to peel a banana and offers us a bite, and naps sitting up with
its arms folded and its mouth open. It bounces with its fists pumping on every beat of the
built-in dance moves (**Gorilla Groove**) and has three dances of its own: **Chest Drum**, rising
up tall to drum its chest with booms going out, then a proud, silent roar; **Banana Juggle**,
three bananas in a cascade until it catches the last one in its mouth; and **Vine Swing**, when a
leafy vine drops in and it swings out and back and lands with a thump. It is an original
character, drawn by the script in `characters/gorilla/_source` with the drawing tools below.
Pick it under **Character**, or start with `-- --character gorilla`.

![Lark in six poses](docs/lark.png)

**Lark the bard** carries a honey-coloured lute with a carved rosette and a red ribbon on its
neck, and plays it. She has a copper bob with one braid, freckles, a teal cap with a gold band
and two feathers (a long cream plume tipped in scarlet and a small barred one), lace at her
throat and puffed sleeves slashed to show teal, a laced teal bodice trimmed with gold, a plum
skirt over a lace petticoat, striped stockings and laced boots. She strums and sings along now
and then as she stands about, plays on her lap when she sits, and naps hugging the lute with her
cap slipped over her eyes. Her braid, the feather and the ribbon swing as she moves. Her four
dances: **Strum Along**, **Ballad** (slow, eyes closed, singing), **Jig** (hopping from foot to
foot) and **Grand Finale** (quick strums, a leap with the lute held high in a burst of notes and
sparks, and a bow).

![Rowan in six poses](docs/rowan.png)

**Rowan the swordsman** has spiky chestnut hair with a cowlick that will not lie down, a plaster
on his cheek, a long crimson scarf, a steel breastplate with a rowan leaf on it over a navy
tunic, a steel guard on his sword arm's shoulder, leather bracers, and a steel sword with a
sapphire in its gold cross-guard that he carries on his shoulder (and twirls, now and then,
finishing with a wink). He polishes the blade when he sits and dozes with a bubble at his nose. His dances: **Sword
Swing**, **Whirlwind** (a crouch while the wind gathers, two turns with the blade held out in a
ring of wind, and the sword held high in a burst of sparks) and **Knight's Salute**.

Lark and Rowan are drawn by scripts too (`characters/lark/_source`, `characters/rowan/_source`),
with a drawing kit for chibi people that they share (`characters/_chibi`), which lights every
part (soft cel shadows, a rim of light, coloured outlines, shadows cast from part to part): no
picture went into them. They are original characters made for this app, in the roles DeskDancer's
Lyra and Sprig have there (neither can come over: Lyra is an artist's drawing, and Sprig is fan
art).

A build does not have to ship every buddy: `python3 tools/choose_characters.py kori lark`
ships just those two, and every buddy is also made as a zip of its own that adds it to a build
made without it. See "Which buddies a build ships with" in
[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md).

## The guides

| Guide | For |
| --- | --- |
| [docs/tutorial.mp4](docs/tutorial.mp4) | An 81-second video tour of the buddies and every tab of Buddy Studio |
| [docs/TUTORIALS.md](docs/TUTORIALS.md) | Step-by-step: your first buddy, real animations, changing a bundled buddy, AI pictures, sharing, your own branded app |
| [docs/EXTENDING.md](docs/EXTENDING.md) | For programmers: how the code fits together, the house rules, and tutorials for adding a dance move, a setting, a menu item, a Studio tab, a command-line job and a help page |
| [docs/MAKING_CHARACTERS.md](docs/MAKING_CHARACTERS.md) | Making buddies from pictures or code; every file name and setting |
| [docs/AI_PROMPTS.md](docs/AI_PROMPTS.md) | Making a buddy's pictures with an AI tool, with sample prompts |
| [docs/AUTOMATION.md](docs/AUTOMATION.md) | The inbox, drag and drop, and the command line |
| [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md) | Renaming everything, where buddies live, branding and builds |
| [docs/STEAM.md](docs/STEAM.md) | Selling it on Steam: GodotSteam, achievements, the Workshop, Steam Cloud, the store page, uploading builds |
| [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md) | How AI (Anthropic's Claude) was used to make the app, and the answers for Steam's content survey |
| [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) | The open-source licenses of everything in the app (also Help > Open-source licenses) |
| [CHANGELOG.md](CHANGELOG.md) | What changed |

## Running it

1. Install [Godot 4.8](https://godotengine.org/download) (the standard version; the .NET
   version is not needed). The project is written for Godot 4.8, for now its release candidate
   (4.8 RC 1, from [godot-builds](https://github.com/godotengine/godot-builds/releases/tag/4.8-rc1)).
2. In Godot's Project Manager choose **Import**, pick the `project.godot` file in this folder,
   and open the project. The first time, Godot spends a few seconds importing it.
3. **Let the game out of the editor (once).** Godot normally shows a running game inside the
   editor, where a see-through window that walks about the desktop cannot work. Click **Game**
   at the top of the editor, open the menu at the right-hand end of its bar (three dots) and
   untick **Embed Game on Next Play**. If you forget, the project shows these steps instead
   of a mate.
4. Press **F5** (Run Project). Kori drops in at the bottom of your screen.

To open Buddy Studio without the mates, open `tools/buddy_studio.tscn` and press **F6** (Run
Current Scene). The animation editor (`tools/animation_editor.tscn`) and the character preview
(`tools/character_preview.tscn`) also run on their own. (These tools are happy inside the
editor's game view.)

## Using it

| Do this | And the mate |
| --- | --- |
| Click it | hops and throws out hearts |
| Double-click it | dances (double-click again to stop) |
| Drag it | is carried; let go in mid-air and it falls, or throw it |
| Drop pictures, GIFs, a folder or a .zip on it | turns into a new buddy made from them |
| Right-click it | opens the menu |

The menu has everything else: pick a dance move or a routine, switch moves on and off
(**Moves to use**), start a **Dance party** that every mate joins, change the tempo, sit or nap,
choose the character and size, add more mates, open **Settings** or **Buddy Studio**, and switch
wandering, dancing on its own, gravity, effects, always-on-top and click-through on and off.
Everything is remembered between runs.

### Help inside the app

Right-click a mate and choose **Help...** (or open Buddy Studio's **Help** tab) for a full guide
inside the app: getting started, the menu, Settings, adding and making buddies, Buddy Studio,
exporting, AI prompts and keys, renaming, where every file is on *this* computer, the command
line, and troubleshooting. It has a search box, and on a phone it is behind the Settings page's
**Help** button. **About Buddy Studio Desktop...** in the same menu goes straight to the credits.

The pages are plain text files in `config/help/`, so a build can rewrite or translate them
(see [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)).

### Settings

Right-click a mate and choose **Settings...** It is one page:

| Card | What is on it |
| --- | --- |
| **This mate** | Its character and its size, and **Edit this character...**, which opens it in Buddy Studio's Animations tab. |
| **What the mates do** | Wander around, dance on its own, fall when dropped, notes and sparkles, the tempo. |
| **On the desktop** | Always on top, click through empty space. |
| **Your characters** | The folder your characters are saved in, with **Open folder**, **Copy path**, **Change...** (pick another folder; the characters that come with the app stay) and **Use the usual folder**. Also **Add a character from a file...** and **Reload characters**. |
| **Saving** | **Save changes as I make them** (on to begin with; off, changes last until you quit unless you press **Save now**), **Reset to defaults**, and where the settings file is, with **Open folder**. |

Every change takes effect straight away. Settings is the first tab of Buddy Studio, so the
tools for editing characters are one click away; in a build that hides the Studio (see
[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)), and on a phone, it is the whole window.

### Adding buddies

- Drag files onto a mate, or choose **Character > Add a buddy from a file...**
- Put them in the **inbox** folder (**Character > Open inbox folder**): they are added by
  themselves within a few seconds.
- Use Buddy Studio's **Buddies** tab: new buddies from the example pictures or your own files,
  imports, editable copies of the bundled buddies, renaming, deleting, **Add sprites**, and
  **Open its folder**. Its **Animations** tab edits a character by pointing and clicking.
- Or **Settings > Add a character from a file...**
- From a script: `BuddyStudioDesktop --add-character my-buddy.zip`.

See [docs/AUTOMATION.md](docs/AUTOMATION.md) for the details.

### Buddy Studio in the finished program

Buddy Studio is part of every desktop build (Windows, Linux and macOS), so buddies can be made
and edited without Godot. There are two ways to open it:

- **From a mate:** right-click it and choose **Character > Buddy Studio...** (or **Settings...**,
  which opens the same window on its Settings tab). Whatever is made or changed in it shows up
  on the desktop straight away.
- **On its own, without a mate:** start the program with `--studio`. It opens on the Settings
  tab, with every other tab one click away.

| System | To open Buddy Studio on its own |
| --- | --- |
| Windows | Double-click `Open Buddy Studio.cmd` (next to `BuddyStudioDesktop.exe` in the build), or run `BuddyStudioDesktop.exe --studio` |
| Linux | Run `./open-buddy-studio.sh` (next to `BuddyStudioDesktop.x86_64`), or `./BuddyStudioDesktop.x86_64 --studio` |
| macOS | In Terminal: `open BuddyStudioDesktop.app --args --studio` |

(The `.cmd` and `.sh` launchers are included by the automatic GitHub builds. A build made with
Project > Export has the program only; `--studio` works the same.)

With several monitors, the Studio opens on the screen the mouse pointer is on. Choosing Buddy
Studio again while it is open brings the same window back to the front.

In a finished build, the buddies that ship with it live inside the program's package and are
read-only. For a picture buddy such as Kori, the Studio says so and offers **Make an editable
copy...**: the copy goes in the user's own characters folder, where it can be renamed, given new
sprites, updated and deleted like any other buddy. Buddies drawn in code (Remix) can only be
made or copied in the Godot editor, and so can labels saved into the project; everything else
works the same in the finished program.

### Command line

Put Buddy Studio Desktop's options after a lone `--` when starting it with the `godot` command
(an exported game takes them directly):

```
godot --path . -- --character remix      start as Remix (does not change the saved settings)
godot --path . -- --fresh                ignore the saved settings this time
godot --path . -- --characters <folder>  also look for characters in <folder>
godot --path . -- --config <file>        also read toolkit settings from <file>
godot --path . -- --studio               open Buddy Studio instead of the mates
godot --path . -- --inside               keep the mates inside the app's window, as on a phone
godot --path . -- --verbose              print details while running
godot --headless --path . -- --help      every option, including the automation ones:
    --add-character, --new-character, --import-inbox, --check-character, --list-characters,
    --export, --ai-prompt, --list-labels, --write-labels
```

### Where things are saved

Settings (`settings.json`), the log (`buddy-studio-desktop.log`), the user's own characters (the
`characters` folder), the inbox and exports are in the app's user folder, unless the build's
settings say otherwise (see [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)). The **Settings** page
shows both folders and opens them, and lets the user keep their characters somewhere else
(that choice is saved in `buddy_config.json`, in the same user folder). **Character > Open
characters folder** in the menu opens the characters folder too.

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\Buddy Studio Desktop` |
| macOS | `~/Library/Application Support/Buddy Studio Desktop` |
| Linux | `~/.local/share/Buddy Studio Desktop` |
| Android | the app's own private storage (shown on the Settings page; other apps cannot open it) |

## How the project is laid out

```
project.godot          the project settings (see-through, frameless, always-on-top window)
main.tscn              the scene Godot starts with; its script is app/main.gd
config/                the build's settings: edit these to customise a build
  buddy_config.json    where buddies live, the inbox, exports, which menu items show
  labels.json          every text the app shows, ready to rename or translate
  help/                the pages of the help inside the app (one .txt file per page)
  ai_prompts.json      changes to how AI prompts are worded
  achievements.json    the achievements, and what unlocks each
app/                   the app: settings, logging, command line, and BuddyDesktopApp itself
  app_settings.gd      what is remembered between runs, and how it is saved
  buddy_config.gd      reads config/ (and the user's own settings)
  labels.gd            every text the app shows, by key
  batch_commands.gd    the command line's automation jobs
  platform.gd          what this device can do (a computer, or a phone with fewer features)
  achievements.gd      the achievements: counts what happens, unlocks, saves
  steam.gd             Steam (optional): achievements, rich presence, the Workshop
  tray_icon.gd, autostart.gd
                       the icon by the clock, and "Start when I log in"
  background_jobs.gd   runs slow work on a background thread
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
toolkit/               making and changing buddies, with no windows in it
  buddy_importer.gd    adds, updates, copies, renames and deletes buddies (safely)
  gif_decoder.gd, gif_encoder.gd
                       reads and writes animated GIFs, in plain GDScript
  frame_exporter.gd    saves animations as GIF, PNG sprite sheets or PNG frames
  ai_prompt.gd         writes prompts for AI image tools (calls no AI)
  ai_keys.gd, ai_client.gd
                       the user's own Gemini / Anthropic key, and the requests that use it
ui/                    the windows: one MateStage per mate, its MateView, the menu, drawing
  mate_room.gd         the room the mates share on a phone (and with --inside)
characters/            the characters that come with the app
  remix/character.gd   Remix the DJ
  kori/                Kori the ice cube (pictures, character.json and _source)
  ember/               Ember the fireball (the same, with WebP sprite sheets)
  sherlock/, dracula/  Sherlock the detective and Dracula the vampire (drawn by _source scripts)
  pebble/              Pebble the penguin (the same)
  scarecrow/, jester/  Scarecrow and his crow, and Jester the court jester (the same)
  lightbulb/           the Lightbulb (the same, WebP sprite sheets drawn like Ember's)
  scissors/            Scissors (the same, drawn by a script grown out of the Lightbulb's)
  gorilla/             the Gorilla (the same, drawn with chibi_art.py like Pebble)
  lark/, rowan/        Lark the bard and Rowan the swordsman (the same, drawn with the kit below)
  _chibi/chibi.py      the drawing kit for chibi people that Lark and Rowan's scripts share
  _templates/          starting points for your own characters (not shown in the menu)
tools/                 for people making characters
  buddy_studio.tscn    Buddy Studio; its tabs are in tools/studio/
  studio/settings_tab.gd
                       the Settings page (the Studio's first tab; all of it on a phone)
  studio/ai_tab.gd, studio/keys_tab.gd
                       the AI prompts tab, and the tab for the user's own AI key
  animation_editor.tscn, character_preview.tscn
                       the animation editor and the preview (also tabs of the Studio)
  new_character.gd     makes a character folder from a template (File > Run)
  convert_animation.py turns animated WebP or APNG files into sheets (GIFs need nothing)
  chibi_art.py         drawing tools for picture buddies drawn by a script (Sherlock, Dracula, Pebble, Scarecrow, Jester, Gorilla)
  choose_characters.py which buddies a build ships with
  showcase.gd          draws a buddy in a row of poses, as in docs/lark.png (under xvfb-run on a server)
tests/run_tests.gd     automatic checks (tests/fixtures holds a GIF made by another program)
tests/desktop/         the app in a real window, driven with a real mouse; every command-line option
tools/benchmark.gd     measures loading, drawing, GIFs and the whole app (frame time, CPU, memory)
tools/tutorial/        the tutorial video: a scripted tour scene, and render_video.sh to record it
.github/               automatic builds: workflows/build.yml, actions/setup-godot, and
                       android/smoke.sh, which tries the Android build on an emulated phone
docs/                  this documentation (ignored by Godot)
```

Every script starts with a description of what it is for, and every function and setting
has a comment, which Godot shows in its built-in help: press **F1** in the editor and search
for a class such as `BuddyImporter`, `Labels`, `MateBrain` or `Painter`.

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

The performance recorder (`tools/studio/performance_recorder.gd`) runs the very same brain and
drawing into an off-screen picture, with a clock it controls, which is how a performance is
exported as a GIF.

## Checking it

```
godot --headless --import              (once, so Godot knows every class)
godot --headless -s tests/run_tests.gd
```

The tests check the maths, every dance move, dance sessions, the settings, the picture loader,
sprite maps, all three characters, a simulated minute and a half of each mate's life, and the whole
toolkit: labels (including that every label used in a script exists), folder settings, the
command line, GIF writing and reading (against a GIF made by another program too), exports,
AI prompts, the user's own AI keys (the requests are built and the replies read, but nothing is
ever sent), saving settings (automatically and by hand), choosing where characters are saved,
Buddy Studio and its Settings page (built without a screen), and adding, updating, replacing
and unzipping buddies, the files a phone's file picker hands over, the inbox, that damaged
downloads leave nothing behind, and that the audio driver is "Dummy" exactly while nothing plays
sound (so a sound added later is not silenced by it). The exit code is 0 when everything passes.
(While they run, Godot prints a few errors about a damaged `idle.png`: that picture is broken on
purpose.)

Three more check the app from the outside, on Linux (all three run in the automatic build too):

```
xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . -s tests/desktop/desktop_tour.gd -- --fresh
tests/desktop/command_line_check.sh
tests/desktop/quit_check.sh
```

The **desktop tour** starts the real app in a window and uses it with a real mouse (through
`tests/desktop/x11_input.py`): a click, a double-click, a drag and a throw, the right-click menu,
sizes and characters, several mates and the dance party, a GIF dropped on a mate and a picture
left in the inbox, and every tab of Buddy Studio. It fails if anything is left behind when the app
quits, and it removes the buddies and files it added. The **command-line check** runs every
option and checks its exit code, what it prints and the files it makes. The **quit check** has
five mates switch buddy again and again, then quits while their new animations are still being
decoded, five times over (`ROUNDS=10 LOAD=1` for ten, with every core kept busy): the app must
close by itself each time, with none of its background work left as Godot shuts down.

**How fast it is.** `tools/benchmark.gd` measures how long each buddy takes to load, the brain and
the drawing per frame, GIF writing and reading, and the whole app with several mates (frame time,
CPU and memory, and with `BENCH_SOAK=1` that memory settles rather than grows):

```
godot --headless --path . -s tools/benchmark.gd
BENCH=app BENCH_MATES=4 xvfb-run -a godot --path . -s tools/benchmark.gd -- --fresh
```

Drawing the windows is most of what the app costs while it sits on the desktop all day, so it
draws only as often as what is on screen needs: the Smoothness cap (60 out of the box) while a
mate moves, 30 while they rest, 15 while they sleep, 5 while they are out of the way of a
full-screen game, and at most 30 on battery (`BuddyDesktopApp.choose_frame_rate`).

## Exporting (making a program to hand out)

`export_presets.cfg` has presets for **Windows Desktop**, **Linux**, **macOS** (universal: Intel
and Apple Silicon), **Web** and **Android**, each already set to include every `.json` and
`.txt` file (the `config/` files and every `character.json`). Install the export templates (Editor > Manage Export
Templates), then use **Project > Export**. [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md) has the
checklist for branding and selling a build.

### Automatic builds on GitHub

`.github/workflows/build.yml` builds everything for you on GitHub Actions, with no setup:

| When | What happens |
| --- | --- |
| A push to `main`, or a pull request | The tests run; if they pass, all five builds are made and can be downloaded from the run's **Artifacts** (kept 14 days). The Android build is then installed on an emulated phone and tried. |
| A tag such as `v1.2.0` (`git tag v1.2.0 && git push origin v1.2.0`) | The same, then a **GitHub Release** with the five builds attached. |
| Actions tab > Build > **Run workflow** | The same as a push, whenever you like. |

The builds are `BuddyStudioDesktop-windows-x86_64.zip` (with a `Open Buddy Studio.cmd` launcher),
`BuddyStudioDesktop-linux-x86_64.tar.gz` (keeps the program executable; with a `open-buddy-studio.sh`
launcher), `BuddyStudioDesktop-macos.zip` (the `.app`), `BuddyStudioDesktop-web.zip` and
`BuddyStudioDesktop-android.apk`. The launchers open Buddy Studio on its own (see "Buddy Studio in the
finished program" above). Godot and its
export templates are downloaded from the official Godot release and cached, so later runs are
quick. To build with another Godot version, change `GODOT_VERSION` at the top of the workflow.

The builds are not code-signed, so Windows SmartScreen and macOS Gatekeeper warn about them (on
macOS, right-click the app and choose **Open** the first time). To publish the web build on
GitHub Pages as well, set **Settings > Pages > Source** to *GitHub Actions* and add a repository
variable `DEPLOY_WEB_TO_PAGES` with the value `true`.

The pictures of a picture character are read by the app itself. The shipped buddies' sheets and the template
have small `.import` files that tell Godot to "Keep File (exported as is)"; buddies that Buddy
Studio saves into `res://characters` get them automatically. If you copy a picture character into
`res://characters` by hand, select its images in the FileSystem dock and set **Import As: Keep
File** in the Import dock, then click **Reimport**. (Characters in the user's own folders need
nothing: they are never part of the export.)

## On a phone or tablet (Android)

A phone has no desktop for a see-through window to walk about on, so the Android build has a
smaller feature set, and [Platform](app/platform.gd) is the one place that decides what is in it:

| On a computer | On a phone |
| --- | --- |
| Each mate is a window of its own on the desktop | The mates share the app's window, standing on a floor ([MateRoom](ui/mate_room.gd)) |
| Click, double-click, drag, right-click | Tap, double-tap, drag, and **hold a finger on the mate** for the menu |
| Settings is a tab of Buddy Studio | **Settings** (the button in the corner, or the menu) fills the screen; the Back button closes it |
| Open the characters folder, choose another one | The folder is shown, and its path can be copied; it is the app's private storage |
| Drag files onto a mate, the inbox folder | **Settings > Add a character from a file...** opens the phone's own file picker |
| Buddy Studio's editors, export, AI and labels tabs | Not on a phone: make and edit characters on a computer |
| Always on top, click through empty space | Not needed |

Everything else is the same code: the brain, the dance moves, the party, the menu, the
characters and their settings.

![The room and the Settings page on a phone](docs/phone.png)

To try all of this without a phone, start the app with `--inside`:

```
godot --path . -- --inside
```

To build the APK yourself, install Godot's export templates and set the Android SDK and Java
paths in Editor Settings > Export > Android, then export the **Android** preset. Change
`package/unique_name` from `com.example.buddystudiodesktop` to your own first. The automatic build
does all of this and attaches `BuddyStudioDesktop-android.apk`; it is signed with a key made up for
each build unless the repository has a key of its own (the top of
`.github/workflows/build.yml` says which secrets to add), so a newer APK has to replace an
older one by hand until then.

## Known limitations

- The window still shows in the taskbar or dock, because Godot has no way to hide it. (The tray
  icon is there too, on systems that have a tray.)
- Shapes drawn in code (Remix, the shadow, the sparkles) smooth their own edges instead of
  using Godot's line anti-aliasing, which changed in Godot 4.7. They look the same either way.
- Godot cannot read GIF or animated WebP files itself. GIFs are converted into sprite sheets by
  the toolkit whenever they are added; animated WebP files need `tools/convert_animation.py`.
- Click-through on Windows goes through a window region, which also clips drawing, so a small
  see-through square follows the pointer over a mate's empty space (and, in ghost mode, over the
  mate). On Linux with Wayland, Godot may not support click-through at all.
- The full-screen pause needs the DesktopWatch library: it works on Windows and on Linux under
  X11 (not native Wayland, which keeps the window in front to itself). There is no macOS build of
  the library; on a Mac a full-screen app has a Space of its own, where the mates are not shown.
- Per-monitor DPI awareness on Windows is set by DesktopWatch while Godot starts (Godot 4.7 and
  4.8 themselves ask for "system" awareness). Godot does not resize its own windows when they cross to a
  screen with another scale; the app does that for the mates and Buddy Studio itself.
- Characters drawn in code (like Remix) can only live inside the project. Loading code from a
  user's folder would let any download run programs on their computer.

## Made with AI

Most of this project (its code, the C++ DesktopWatch library, the tests, the guides and in-app
help, and the scripts that draw Kori, Ember, Pebble, Sherlock, Dracula, Scarecrow, Jester,
Lightbulb, Scissors, Gorilla, Lark and Rowan) was written by **Claude**, Anthropic's AI model, in Claude Code, with David Li
directing the work. Every such commit says so in a `Co-Authored-By: Claude ...` line. Those twelve
buddies are drawn by the scripts, out of shapes, and Remix by the app's own code: no AI image or
sound generator made any of the bundled art.
The details, and how the app's own optional AI features work, are in
[docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md); the app's About page says the same.

## Open-source licenses

Buddy Studio Desktop is built with the Godot engine (MIT license) and the libraries inside it,
and, for DesktopWatch, godot-cpp (MIT) and on Windows the MinGW-w64 and GCC runtimes. All their
notices are in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt), on the app's Help > Open-source
licenses page, and next to the program in every desktop build. Regenerate the file with
`godot --headless -s tools/write_notices.gd` after changing Godot or adding an add-on.

## Credits

Buddy Studio Desktop is made by **David Li**. For more information, questions, ideas or
custom buddies, e-mail [davidli012345@gmail.com](mailto:davidli012345@gmail.com).

Remix, Kori, Ember, Pebble, Scarecrow, Jester, Lightbulb, Scissors, Gorilla, Lark and Rowan are original characters made for
Buddy Studio Desktop, which is built with the Godot engine. Sherlock and Dracula are original
designs of two public-domain characters, Arthur Conan Doyle's detective and Bram Stoker's vampire.

The same credits are inside the app (right-click a mate > **About Buddy Studio Desktop...**, or Buddy
Studio > Help > About and credits) and at the end of `--help`. They come from `app/credits.gd`.
