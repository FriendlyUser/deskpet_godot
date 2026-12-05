# Change history: FriendlyUser/deskpet_godot

An export of every merged pull request, newest first, with the description it was merged with,
then the main branch's commits. Generated from GitHub and git; the descriptions are as written
at the time, so later pull requests may have changed what they say.

Merged pull requests: 37.

## Contents

- [#38](#pr-38) 2026-12-05: A leap past another mate, and every racer's name in sight
- [#37](#pr-37) 2026-12-05: Perching, hats and colours, timers, five more languages, and Godot 4.8 RC 2
- [#36](#pr-36) 2026-11-30: Free what the app is done with, let the screen sleep, and draw Studio only when it changes
- [#35](#pr-35) 2026-11-30: Nothing left behind at exit, CI that checks for it, and the toys drawn for less
- [#34](#pr-34) 2026-11-30: The Lightbulb: a new buddy, brought up to date
- [#33](#pr-33) 2026-11-30: AI disclosure: the pond, the boot and the coin of fishing are AI-generated
- [#32](#pr-32) 2026-11-30: Toys: a carrot, a stick, a bed and a trampoline
- [#31](#pr-31) 2026-11-30: Fishing: the buddy fetches its catch; Twiga, Lark and Rowan put away what they hold
- [#30](#pr-30) 2026-11-30: The boot and the coin with no black left round them
- [#29](#pr-29) 2026-11-30: Fishing, and Mochi fishes: any buddy casts into a pond and lands an old boot or a coin
- [#28](#pr-28) 2026-11-30: Mochi, a new buddy: a calico cat made from the author's picture
- [#27](#pr-27) 2026-11-30: The mates' race: an oval track where the mates run against each other
- [#26](#pr-26) 2026-11-29: Hide and seek among bushes, alone or with a mate (with petting, treats and feature switches)
- [#25](#pr-25) 2026-11-29: Hana, a chibi anime girl, and the buddy a new mate starts as
- [#23](#pr-23) 2026-11-29: Reword Frankie's and Biscuit's break messages
- [#24](#pr-24) 2026-11-29: Twiga and Kibo, two new buddies: a baby giraffe and a baby gorilla made from the author's picture
- [#21](#pr-21) 2026-11-29: Mates that meet up, travelling actions, a floor you can set, taskbar hiding, break reminders, Chinese and Japanese
- [#22](#pr-22) 2026-11-29: Android test: never press Back after the Settings page has closed
- [#19](#pr-19) 2026-11-29: Biscuit, a new buddy: a corgi puppy made from the author's picture
- [#20](#pr-20) 2026-11-29: Lighter on the CPU, safer character editing, settings fixes, and mates that bump into each other
- [#18](#pr-18) 2026-11-29: Remove the extra files: Sherlock's and Dracula's source pictures
- [#15](#pr-15) 2026-11-29: Frankie: a new buddy, a little monster made of spare parts
- [#17](#pr-17) 2026-11-29: Sherlock and Dracula, each made from one picture
- [#16](#pr-16) 2026-11-29: Pebble, Lark and Rowan made from the author's pictures, as cut-out puppets
- [#14](#pr-14) 2026-11-28: Pebble, Scarecrow, Jester, Lark and Rowan redrawn from new reference pictures
- [#11](#pr-11) 2026-11-28: Use Godot's Dummy audio driver while the app has no sound
- [#13](#pr-13) 2026-11-28: Achievements: four long-term goals, Steam progress bars, Old Friends visible
- [#12](#pr-12) 2026-11-28: Steamworks: GodotSteam 4.24 in the project, and releasing on Steam without an API key
- [#8](#pr-8) 2026-11-28: Godot 4.8 (RC 1): upgrade from 4.7.2, and use what 4.8 adds
- [#9](#pr-9) 2026-11-27: Scarecrow and Jester: two new buddies, and a video tour of all ten
- [#7](#pr-7) 2026-11-27: Lighter on the computer and checked end to end, with the Steam preparation (#5) merged in
- [#5](#pr-5) 2026-11-27: Prepare for Steam: Steam features, desktop polish, two new buddies
- [#6](#pr-6) 2026-11-27: Pebble: a round little penguin buddy
- [#4](#pr-4) 2026-11-27: Review fixes, Sprig, choosing buddies per build, and Sherlock and Dracula
- [#3](#pr-3) 2026-11-26: Ember, the fireball, from the desktop app (1.5.0)
- [#2](#pr-2) 2026-11-26: Bring the AI features back (1.4.0)
- [#1](#pr-1) 2026-11-26: Clean Settings page, no AI, and an Android build

## Pull requests

<a id="pr-38"></a>
### #38: A leap past another mate, and every racer's name in sight

Merged 2026-12-05 from `claude/vigilant-edison-knc4r5` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/38

You asked for all the changes to be merged, with PRs. #37 (perching, hats and colours, timers, five languages, Godot 4.8 RC 2) is merged. This PR adds the fixes that were finished after its branch was cut. Each was checked by an independent agent, which also found and repaired a problem in the first. The details, in plain words, are at the top of CHANGELOG.md.

It is `claude/vigilant-edison-knc4r5` with main merged in (taking main's side, so the merge changes nothing from main), plus five commits.

#### A leap past another mate (d9294dc, e1ee8ca)
- **The problem:** where a window's side does not reach the floor, a mate sent up onto it crouches and leaps. With another mate standing or sitting at the take-off spot, or up to a body past it, the crowd bumped the leaper into that mate in mid-air. The leap lost its sideways speed, went straight up, landed on the other's head and bounced off, so the mate never got up.
- **The fix:**
  - `MateBrain.leaping()` is set at take-off, and `MateCrowd.passing` lets a leaper pass the mates on the screen's floor.
  - The leap ends once the mate comes down to the title bar's height it leapt for, so a leap that misses falls like any mate and cannot land inside one.
  - A thrown or carried mate still bumps into a leaper, and so does a mate up on a window. The checks from #37 that pin this still pass, and still fail if `passing` stops asking whether a mate is on the floor.
- **The checker's repair (e1ee8ca):** the first version kept passing until the leaper landed anywhere. In a 300-leap probe, 46 misses landed inside a floor mate, by up to 75 px. The repair ends the leap at the title bar's height. The same 86 of 300 leaps get up, at the same spots.

#### The last step off a window (f5e9574)
A mate getting down that was bumped in the last 0.23 heights before the end jumped back onto the window in one frame (3 to 28 px at height 150). Now it carries on and hops down. Turned back further along, it gives the trip up as before.

#### Names over the hats in the race (49a89e6)
###37 put every name tag 1.08 heights above its racer, so that racers side by side keep their names a lane apart. But each tag was still written straight after its own racer, so a racer in front was drawn over it:
- at the start in a 1000x620 window, a top hat a lane outside a racer with none hid all of that racer's name;
- six witch's hats side by side hid up to 42% of a name at 640x400.

`draw_racers` now draws every racer and hat first, then every tag, in the same order and places. Comments that said a tag covers a tall hat's tip now say what it does: it is written across the middle of a witch's hat.

#### Checks (Godot 4.8 RC 2, Linux, Xvfb)
- Headless suite: 1795 of 1795, 9 more than #37. The only SCRIPT ERROR is the suite's announced one; no line says "leaked at exit".
- Desktop tour: 196 of 196, no SCRIPT ERROR or SHADER ERROR.
- Each new check was run with its fix taken out, and fails:
  - leap past a mate standing, sitting, or three times its size;
  - a miss lands beside the floor mates;
  - caught mid-leap, it bumps again once put down;
  - the last step goes on down;
  - no hat drawn over a name: "hats over names: 1" with #37's drawing order.
- Probes from the checkers, re-run on the repaired code:
  - lifecycle: 376 checks. 62 trips are interrupted in mid-leap (dropped, caught, thrown, the window closed or moved, gravity off, a full-screen game, fishing and more), and all of them end with the flags clear;
  - the real app under Xvfb: every leap with a mate at the spot gets up.

#### Notes for reviewers
Left as they are:
- A leap still fails when a mate sits on the title bar where the leaper comes down. The leaper meets it as any mate in the air does, and now falls back beside the floor mates, not into them.
- A small leaper can land on the title bar overlapping a far bigger mate standing below it (3 to 4.5 times its size, its head above the title bar). They are eased apart within 1.5 s. Before, those leaps failed altogether.
- Two older race problems, from before hats:
  - in wide, maximised or full-screen race windows, the outer lanes' names go above the top of the window;
  - side by side on a bend, names overlap.

  Both need the track's layout changed, so they are left for another PR. The side-by-side check from #37 does not yet ask that names stay inside the window.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-37"></a>
### #37: Perching, hats and colours, timers, five more languages, and Godot 4.8 RC 2

Merged 2026-12-05 from `claude/perching-finish` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/37

You asked for the perching work to be finished, tested and merged, and for the project to move to Godot 4.8 RC 2. The session that wrote the perching work reached its usage limit on 1 December, before its changelog, CPU check and PR. This PR finishes that work.

It is `claude/vigilant-edison-knc4r5` at 5a569f9 (60 commits, with main already in), plus three commits:
- the move to RC 2;
- a fix for a race-tag regression in 5a569f9;
- the changelog entry.

#### What it adds (details in the CHANGELOG entry)
- **Perching:** mates climb onto other programs' windows and ride along on them. They also climb up and get down by themselves, and the menu has **Climb onto a window** and **Get down**.
  - This needs the other programs' windows, which the app can see on Windows and on Linux under X11 (DesktopWatch 1.2.0).
  - Elsewhere, the switch, the help and the achievement leave perching out.
  - A new achievement, **Window Seat**, brings Steam to 37.
- **Hats and colours:** ten hats drawn in code and seven colour variants, chosen in a mate's menu or on the Settings page, and saved with it.
  - The hat stays on the head in every move and trick.
  - The race shows each racer's hat.
- **Timers and focus sessions:** a chip above the mate counts down, and the mate rings when the time is up. The Settings page has a new Timers card, and there is `--timer`.
- **Five new languages:** Traditional Chinese, Korean, German, Spanish and French.
  - An AI translated them and a second pass corrected them. Native speakers have not checked them yet.
  - The web build no longer picks Chinese, Japanese or Korean by itself, as it has no fonts for them.
- **Fixes:**
  - no hang when Godot's own ways out end the app a few frames in;
  - mates stepped aside for a full-screen game stay aside, and come back where they should;
  - Chinese is chosen by its script.

#### Godot 4.8 RC 2
- `GODOT_STATUS` is now `rc2` in `build.yml`, and the README links RC 2.
- Following your note that RC 2 only fixes bugs, nothing else changed. Locally, RC 2 (`4.8.rc2.official.5ba7e0ac4`) imported the project with no errors, and every check below passed on it.

#### The race-tag fix (7e6fd83)
5a569f9 wrote each racer's name tag above its hat, kept inside the window. That put tags on top of one another in two ways:
- **640x400, the race window's usual size:** an inner lane's tag, lifted above its hat, went up into the line of the outer-lane tag beside it.
- **Wide windows:** every tag that would leave the top was pressed against it, so racers side by side on the far straight had theirs on one line.

The session that wrote the branch found this. Tags now sit 1.08 heights above the feet again, as before hats came, and a tall hat's tip may pass under the half-dark box. A new check draws three racers side by side on the far straight at 640x400 and at 1920x700, and wants their tags at least a lane apart. With the older rules put back, it fails:
- **lift where it fits:** at 640x400, lines at 32.8 and 36.1, with lanes 10.5 px apart;
- **5a569f9's clamp:** at 1920x700, all three tags on line 16.

Also, KeptBatch's comment is back above its class, and HAT_SLACK's comment now says "more than 0.24". I checked that against `_apply_layout`: at exactly 0.24, a hat that is no higher than the head leaves the window ending at the shadow.

#### Checks (this branch, Godot 4.8 RC 2, Linux, Xvfb)
- Headless checks: 1786 of 1786, none leaving anything behind at exit.
- Desktop tour: 196 of 196. One earlier run of the tour, on the commit before the race fix, failed one check: "wearing a hat, standing quietly, the app rests as ever". The app stayed at 60 frames a second while this mate was at rest. The next run passed. That check waits for the whole app's frame rate, which other mates on the screen also set, so it may be intermittent. If CI hits it, I'll look into it.
- Quit check: 3 rounds of 3.
- Command-line check: 75 of 75.
- **Not run here:** the X11 window check (it needs openbox and xdotool, which can't be installed here; CI runs it), Windows, macOS, Android, and real hardware.

#### Left out
- **The leap fix:** a mate leaping onto a window when another stands where it takes off. The other session has it, but no independent review yet, so it will be a separate PR on top of this one.
- **Known, as before this branch:** in a wide but short race window, the tags of racers on the far straight can sit above the window's top edge.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-36"></a>
### #36: Free what the app is done with, let the screen sleep, and draw Studio only when it changes

Merged 2026-11-30 from `claude/godot48-desktop` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/36

You asked whether the Godot 4.8 optimisations that help desktop widgets are being used, for the missing ones to be added, and for a search for memory leaks over a session. Research agents read the Godot 4.5 to 4.8 release notes and checked the app against Godot 4.8 RC 1's class reference and sources. They also ran probes and long soaks of the real app.

#### What was already in place
- **Godot 4.8 features already in use:** typo-forgiving search (`FuzzySearch`), controllers ignored while another window has the focus, and captions that shrink to fit (`Label.resize_font_to_fit`).
- **Free with the 4.8 engine:** faster property access (a mate's brain takes 45% less time), and smaller texture updates.
- **Not useful here:** most of 4.8's headline features are 3D or need the Forward+/Mobile renderers. Texture streaming is an empty stub in the Compatibility renderer.

#### Memory leaks (fixed)
- **Every mate taken away left its brain in memory until the app quit.** That included its buddy, and after *Reload characters* that buddy's old pictures. The connection `brain.happened.connect(app.on_mate_event.bind(brain))` lives in the brain's own signal, and a bound argument is a strong reference, so the brain kept itself alive. Godot only frees such a connection when the app goes, so "leaked at exit" never showed it.
- **Every fishing trip stayed after it ended,** with its mate's brain and buddy, for the same reason.
- Both are now bound through a `weakref`. `_last_active` (the mate an achievement's note is shown above) is a weak reference now too: a mate taken away had often just done something, and its brain then stayed until another mate did.
- **Before and after:** ten rounds of two mates added, one fishing, both taken away.
  - main kept 20 of 20 brains and 10 of 10 trips, and its object count grew by about 23 a round;
  - this branch keeps none, and the count stays level.
- **Also freed:** the closed right-click menu, about 130 nodes a mate, which stayed until the menu was next opened. A carried catch now lets go of the mate it leant on.
- PR #35, merged while this was under way, fixed the two "1 ObjectDB instance was leaked at exit" causes (the Steam node and the scale follower). This branch is rebased onto it, and I dropped my own fixes for those two in favour of #35's.

#### Settings a desktop pet needs
- **The screen may sleep again.** Godot's default `keep_screen_on=true` kept the display on for as long as the app ran:
  - on X11, an idle inhibit;
  - on macOS, a display-sleep assertion, which also stops idle sleep;
  - on Windows, `PowerRequestDisplayRequired` and `PowerRequestSystemRequired`.
  
  So with buddies on the desktop, the screen never locked by itself and a laptop never went to sleep. Phones keep the room lit while it is in front, as before (`keep_screen_on.mobile=true`).
- **Alt+Enter no longer makes a window full screen.** This is new in 4.8 and on by default. It affected the room (`--inside`, Steam Deck) and `--studio`.
- **Smaller 2D buffers** (`item_buffer_size` 1024 instead of 16384): 0.53 MB with one mate instead of 6.43 MB, and 1.56 MB instead of 7.06 MB with Studio open. Items past the limit move on to another buffer (Studio's Settings page and help draw 1,350 to 1,800 items); nothing is dropped.

#### Faster
**Buddy Studio and the race window are drawn only when something in them changes** (`ui/draw_when_changed.gd`). Godot draws every window again on any frame it draws one, so each new picture of a moving mate also redrew all of Studio.

Measured in a virtual X server drawing in software (llvmpipe, 4 cores, two runs each). The new drawing was switched on as with a compositor; the virtual X server has none, and there the app leaves the windows to Godot.

| One mate, drawn in software (% of one core) | main | branch |
| --- | --- | --- |
| resting, Studio open | 98–101% | 27% |
| dancing, Studio open | 256% (mate at 27–29 fps) | 46–48% (mate at 60 fps) |
| dancing, race window open | 114–120% | 31–33% |
| resting / dancing, nothing open | 8.4–8.6% / 28.5–29.1% | 8.3–8.6% / 28.3–29.2% |

How it works:
- **What draws it:** a window is drawn again when one of its controls draws, moves, resizes or is shown or hidden; on input, focus or pointer changes; on every frame for half a second after it is shown or resized; and twice a second regardless.
- **Linux:** it applies only where a compositor runs, as it must for see-through mates. Without one, Godot draws the windows as before.
- **Known limit:** on X11, a window that a window manager unmaps and maps again (another workspace) is blank until its next twice-a-second drawing. Godot gives no signal for that.

#### New with 4.8
- **The interface language comes from the user's whole list** (`OS.get_preferred_locales()`). For example, French first and Japanese second now gives Japanese, not English.
- **Chinese scripts are read as Android writes them.** "zh_TW_#Hant" used to get Simplified Chinese, and a Mac's "zh-Hans-HK" got English.

#### Docs
- README: the phone table, the new checks, Wayland click-through (the app runs through XWayland), and Godot's X11 event thread.
- `docs/STEAM.md` gives the Mac build's minimums: macOS 11 on Intel, 13 on Apple Silicon. Godot's export has asked for these since 4.7.1, so this is only a doc fix.
- The CHANGELOG has a new entry, and a correction: the fast-mouse fix came with 4.7.2.

#### Not done, and why
- **V-Sync off:** it may help when several windows are drawn in one frame, but a virtual screen can't measure it. It needs a real PC.
- **Drawing straight into each window:** less CPU when drawing in software, but untried on Windows and macOS, and the tests read the windows' pictures.
- **Loading a buddy in the background:** switching buddy freezes every mate for 0.2 to 0.8 s. Worth doing, but too big to fold in here.
- **Fewer mipmap levels:** this would save picture memory on 100% screens, but means reading pictures again when a mate grows.

#### Known, in Godot itself
- **X11 event thread:** since 4.6 (GH-113537), it wakes about 1,000 times a second even when idle. Here it took 2–4% of a core while a buddy napped, about as much as the app's main thread, and a project cannot change it. It may be worth reporting upstream; I haven't.
- **ANGLE on Intel HD Graphics:** since 4.5/4.6, Windows draws through ANGLE on these GPUs. Whether see-through windows work there hasn't been checked, and CI's screenshots couldn't be downloaded here.

#### Review
- **First review:** four reviewers, each finding re-checked by a skeptic, and every finding confirmed. It led to:
  - the half-second settle after a window is shown or resized (on X11 a window drawn only once could reach the screen half drawn);
  - `_last_active` as a weak reference;
  - the carried catch letting go;
  - the phone keeping the room lit;
  - the Chinese script fix;
  - stronger tour checks.
- **Second review** of the changes made after it (two reviewers and two skeptics):
  - the tour's screen checks looked before the window was drawn, and passed with the settle removed; they now ignore an undrawn picture, and catch it;
  - corrections to the changelog: the Mac minimums came with 4.7.1, the measurement setup, and the buffer details;
  - one finding was refuted: Godot gives every window a 32-bit visual, which the X server keeps a picture of with or without a compositor.

#### Checks (on this branch, on Godot 4.8 RC 1)
- Headless checks: 1550 of 1550 (12 new). None print "leaked at exit".
- Desktop tour: 141 of 141 (19 new), with no engine ERROR lines.
- Command-line check: 60 of 60.
- Quit check: 5 of 5 rounds.
- Mutation tests:
  - with the brain's or the fishing trip's weak binding undone, the new headless check fails;
  - with the half-second settle undone, the tour fails its two screen checks (41% and 10% of the window on screen).
- Not tried here: Windows, macOS, an exported build, a real graphics card, or a real window manager.
- CI note: main's latest run failed only in the Android emulator job ("Pixel Launcher isn't responding", an overloaded emulator), and the run before it passed. If that job fails here too, it is most likely the same flake.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-35"></a>
### #35: Nothing left behind at exit, CI that checks for it, and the toys drawn for less

Merged 2026-11-30 from `claude/vigilant-edison-knc4r5` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/35

Some runs ended with `WARNING: 1 ObjectDB instance was leaked at exit`: the headless checks since the race came in (main's CI shows it today, right after "1535 passed"), and `--check-character kori` for far longer. This fixes both causes, makes CI fail on that warning wherever it runs Godot, and adds a full check of the app, which found the toys rebuilding their shapes on every frame.

#### The leaks
- **A switched-off Steam that nothing freed.** Looking a buddy up asks Steam for Workshop buddies. With no Steam set up, `SteamService.current()` made a switched-off `SteamService`, a node that nothing held. That happened in command-line jobs (`--check-character kori`, `--list-characters`, `--export` and `--ai-prompt` with a name, a missing folder), in Buddy Studio, the character preview and the animation editor started on their own, in `tools/showcase.gd`, and with `--help` in a build that makes fishing, the race or hide and seek wait for a DLC. `current()` now connects `let_go()` to the root's `tree_exiting`, so the node is freed as the program ends, however the program was started. `let_go()` frees only a node with no parent, so the app's own Steam is left alone.
- **A scale follower whose window went first.** `StudioUI.ScaleFollower.attach()` adds the follower to its window at the end of the frame. `_test_race_in_the_app` opens the race's window and then frees the app holding it in the same frame, so the follower was never added and nothing freed it. The deferred step (`_join`) now frees the follower if its window has gone.
- `--verbose` only says "Node", so I found them by listing the nodes left outside the tree as the program ends (`Node.get_orphan_node_ids()`).

#### CI
- **Run the tests** now tees to `tests.log` and fails on "leaked at exit" or "still in use at exit". It does not fail on "SCRIPT ERROR": a few checks cause one on purpose, and the suite counts the rest. `shell: bash` keeps the suite's own exit code through `tee`.
- **`tests/desktop/command_line_check.sh`** fails any option whose output has one of those lines, and prints the line. It now also checks `--check-character kori` by name, and starts the three tools on their own.
- With the old code, the new test step fails, the command-line check fails 9 options, and each tool on its own leaves the warning.

#### The toys, drawn for less
- Once a bed or trampoline is fully out, its shapes that don't change are made once for the mate's height and copied each frame (`ToyArt._kept`, new `ShapeBatch.add_batch`). Before, all 30–40 feathered shapes were rebuilt on every redraw. The trampoline's mat and ring, which give under each landing, are still built every frame. The copies are bit-for-bit the shapes built afresh, which a new check compares. Up to 16 heights are kept, about 120 KB each, with the oldest going first.
- For Kori, in % of one core: in bed 3.2 → 1.5 headless and 16.1 → 14.7 on screen (drawn in software); bouncing 8.6 → 4.9 headless and 36.9 → 33.2 on screen.

#### A full check of the app (details in CHANGELOG.md)
- **CPU:** every `tools/perf/measure_cpu.py` scenario (best of 3) is within about a tenth of the figures in older changelog entries. The exception is Kori dancing, about a fifth higher, so I measured it again on the code from the day the race came in, on the same machine, taking turns: 28.2% / 29.7% then, against 28.8% / 30.9% now. The difference is the machine, not the code.
- **Starting the app:** 13 more ways (race, dance, nap, fishing, inside a room, other buddies fishing) all quit cleanly.
- **Memory:** a 10-minute soak of everything with three mates, and `tools/benchmark.gd`'s own soak for 9 minutes with four. Objects, nodes and resources level off, nothing is orphaned, and nothing is left behind at exit.
- CPU and memory were measured before main (the Lightbulb) was merged in, on a 4-core container drawing in software, so they are an upper bound.

#### Reviewed
Before opening this, an independent review covered the leak fixes, the toy change, CI and tests, and the docs, with a skeptic trying to refute each finding and a final critic looking for gaps. It led to:
- the shutdown hook, which replaces a call in the command-line path and covers every way of starting the program;
- a larger toy cache that evicts only the oldest height;
- a stricter toy check;
- the three tools started in the command-line check;
- `docs/EXTENDING.md` telling contributors about the new leak rule;
- corrections to the changelog's figures and wording.

#### Checks (on this branch, with main (#33, #34) merged in)
- Headless checks: 1538 of 1538 (3 new)
- Desktop tour: 122 of 122
- Command-line check: 60 of 60 (4 new: Kori by name, and the three tools on their own)
- Quit check: 3 of 3 rounds (17 buddies)
- None of them prints "leaked at exit".

#### Notes for the CI run
- Main's latest run (11deb3f) failed only in the Android job, at "Back closes the Settings page". Its log shows an overloaded emulator ("isn't responding" dialogs), and the five main runs before it passed. Nothing here touches Android behaviour, so if that job fails here too, it is most likely the same flake and worth one re-run.
- Not covered here: Windows and macOS (CI's leak checks run on Linux only, and none of the new code depends on the platform), and an exported release build (no export templates in this container).

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-34"></a>
### #34: The Lightbulb: a new buddy, brought up to date

Merged 2026-11-30 from `claude/eloquent-davinci-811nk8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/34

Brings in only the **Lightbulb** from the old, never-merged branch `claude/jolly-clarke-5nsy49` (its commits 80318c5 and cf04dac), brought up to date with main. That branch's Gorilla and Scissors are left out.

#### The buddy
A little glass bulb on a silver screw base with a coiled filament glowing inside, drawn entirely by its own script (`characters/lightbulb/_source/make_frames.py`, which grew out of Ember's). It hums, blinks, flickers off and on with a little zap, waddles, sits, and naps dimmed to a faint orange glow. Its own dances are **Glow Bop** (on every built-in move), **Bright Idea**, **Flicker** and **Disco Glow**. It's an original character, designed in code with no picture to start from.

#### Up to date with what every buddy does now
- **Fishing:** two new clips, `fish_hold` (rod held out beside its base) and `fish_reel` (leaning back and tugging, its light flaring with each pull). They're saved at 0.75 like every buddy's fishing clips, each with the `grip` the app draws the rod from. The script gains Ember's code for putting the right hand exactly on the grip.
- **Treats and the raised rod:** `mouth` (where a treat is held) and `faces` (kept clear of the raised rod) are in `character.json`, and the script keeps them on rebuild. A full rebuild gives byte-identical pictures and `character.json`.
- **Break reminder:** one of its own, in English, Japanese and Chinese.
- **Everywhere buddies are listed:** About page, getting-started help, README, `docs/AI_DISCLOSURE.md`, `docs/MAKING_CHARACTERS.md` and the changelog.
- **Video tour:** `docs/tutorial.mp4` and `docs/buddies.gif` re-recorded with seventeen buddies, the Lightbulb dancing Disco Glow.

#### Checks (run locally)
- Headless checks: 1535 of 1535 (`_test_lightbulb` is new; the all-buddy checks now include it: rods clear of faces, a mouth, break messages in every language)
- Desktop tour: 122 of 122 ("it can become lightbulb")
- Command-line check: `--check-character lightbulb` says everything looks good. One run of the unrelated `--fresh --inside --character pebble` start-and-quit check timed out locally; it didn't happen again in 23 more runs, and CI has never shown it.
- Quit check: 3 of 3 rounds

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-33"></a>
### #33: AI disclosure: the pond, the boot and the coin of fishing are AI-generated

Merged 2026-11-30 from `claude/fishing-ai-disclosure` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/33

The owner says the three pictures that the pond, the old boot and the coin of fishing are cut out of were made with an AI image generator. Until now the project left that for the owner to say, and counted them as AI-generated meanwhile. This says so plainly, everywhere it came up.

#### What changes
- `docs/AI_DISCLOSURE.md`: the fishing paragraph says the pictures are AI-generated, as the bushes' paragraph does. The suggested answer for Steam's content survey says so too, and names the two achievement icons made from the boot and the coin (Old Boot and Lucky Coin). The note on what needs declaring lists the bushes and the fishing pictures with the ten buddies.
- The About page (`help.about_ai_fishing` in `app/labels.gd`, `config/translations/zh_CN.json` and `ja.json`): "cut out of AI-generated pictures {author} supplied", in the same form as the bushes' line.
- `README.md`: "Made with AI" and "Where the looks come from".
- `docs/STEAM.md`: its two summaries of the AI-generated art in the app left out the bushes of hide and seek and the fishing pictures. They now name both.
- `CHANGELOG.md` (the fishing entry, not released yet) and `art/fishing/_source/README.md`.

Text only: no code changes.

#### Checks
- The full headless suite: 1518 of 1518 pass on this branch (main at 82ad2f5, plus this commit).
- Two independent reviewers. One searched the whole repository for anything that still left the question open or contradicted the change, and found nothing left. The other checked the wording, the Markdown and the two translations; its suggestions are in.

#### Note
The Lightbulb branch (`claude/eloquent-davinci-811nk8`) edits some of the same files: the README's "Made with AI", `docs/AI_DISCLOSURE.md`, `help.about_ai` and the CHANGELOG. Whichever lands second merges main in and resolves the overlap.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-32"></a>
### #32: Toys: a carrot, a stick, a bed and a trampoline

Merged 2026-11-30 from `claude/eloquent-davinci-811nk8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/32

More things to do with a buddy, each switchable like the other features.

#### What it adds
- **A carrot**: a fourth treat under **Give a treat** (a middle-click can give it too). It's held slanting at the mouth and eaten in three bites with orange crumbs. *A Bit of Everything* now asks for all four treats.
- **Poke with a stick**: a stick with a twig and a leaf comes in from one side and pokes the buddy three times. Each poke works like a click: it hops and leans away, a sleeping buddy wakes, and with moods on enough pokes make it dizzy.
- **Go to bed**: a bed (wooden headboard, pillow, patchwork quilt) springs up where the buddy stands. It hops in and sleeps sitting up under the quilt for 1½ to 2½ minutes, unless it's woken by a click, a treat, a dance or being picked up. Then it hops out and the bed folds away. Petting it lets it sleep on.
- **Bounce on the trampoline**: the buddy bounces 7 to 10 times, higher and higher. The mat gives under each landing, and now and then it does a somersault. A click (or the stick) mid-bounce makes the next bounce the biggest, with a somersault. Then it hops off and the trampoline folds away.

#### Feature switches
- Each toy is a feature of its own: `stick`, `bed` and `trampoline` in `config/buddy_config.json`. A build can leave any of them out, and the help then says nothing about it.
- A new **Toys** card in *Settings* has a switch for each one. Switching one off while it's in use puts it away.
- The carrot belongs to the existing `feeding` feature.

#### How it works
- The toys are drawn in code (`ui/toy_art.gd`) inside the buddy's own window, in two layers. The headboard, pillow and the trampoline's mat sit behind the buddy; the quilt and the front of the trampoline's frame sit in front.
- So they need no windows of their own, take no clicks, and work inside a room (phones) the same as on the desktop. The buddy's window was already wide enough for them and tall enough for the bounces.
- Bouncing is a new brain state, `MateBrain.State.BOUNCE`. The bed is the normal sleep state, raised onto the mattress.
- The app draws every frame while a toy springs up, folds away or bounces. A buddy asleep in bed rests like any napping buddy.
- Other buddies keep off a buddy's bed or trampoline.
- English, Japanese and Chinese labels; help, docs, README and changelog are updated.

#### Also in this branch
- The fishing branch's tour fixes (already in main through #31). The dance-party wait it added now also waits for a buddy on a trampoline.
- An old commit on this branch handed over the bush picture for hide and seek in an `incoming/` folder. That is merged without the folder: hide and seek is already in main.

#### Checks (on this branch, with #31 merged in)
- Headless checks: 1518 of 1518 (29 new: carrot, bed, trampoline, stick, drawing, window fit, crowding, menu, Settings card, help words)
- Desktop tour: 121 of 121 (new steps: the menu offers the toys, the stick pokes three times, full frame rate while bouncing, resting frame rate asleep in bed, a click gets it out of bed)
- Command-line check: 55 of 55
- Quit check: 3 of 3 rounds

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-31"></a>
### #31: Fishing: the buddy fetches its catch; Twiga, Lark and Rowan put away what they hold

Merged 2026-11-30 from `claude/fishing` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/31

The rest of the fishing work, from the petting, feeding and poking session. Main (up to #30) is already merged in.

#### What it adds
- **The buddy fetches its catch.** Once a catch has landed it puts its rod down, walks over, picks it up and holds it up (a cheer for a coin, a shake of the head at a boot). The catch vanishes in a sparkle, then it walks back and casts again. It follows a kicked boot, waits for one in the air to come down, never wades into the pond, and leaves a catch it cannot reach.
- **Put-away clips for Twiga, Lark and Rowan** (`fish_stow`, `fish_walk`, `fish_unstow`). Twiga flicks her twig behind her head, Lark's lute shrinks away in sparks, and Rowan sheathes his sword and fishes one-handed.
- **The raised rod stays clear of each picture buddy's face**, using a new optional `"faces"` key in `character.json`. Every picture buddy has one, including Mochi (whose rod never reaches its face, so nothing changes on screen). Biscuit's and Hana's rods used to cross their eyes.
- Inside a room (phones), the pond leaves a bank for the catch to land on.
- Fixes from two independent reviews, plus docs, help, changelog and Check characters notes about the new clips.

#### Checks (reported by the fishing session, with main merged in)
- Headless checks: 1489 of 1489 (71 new or stricter)
- Desktop tour: 112 of 112
- Command-line check: 55 of 55
- Quit check: 5 of 5 rounds

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-30"></a>
### #30: The boot and the coin with no black left round them

Merged 2026-11-30 from `claude/sleepy-heisenberg-ocs44t` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/30

#### What this changes

The old boot and the coin from fishing are now cleanly see-through, with nothing of their pictures' black background left round them.

Their pictures (`art/fishing/_source/reference_*.webp`) came on a black background. The cut-outs were see-through outside, but some of the black was left in two places:

- **At the edge.** The boot's soft edge was made partly, and its outermost pixels wholly, of the black around it. On a light desktop that showed as a thin dark line round the toe, the cuff and the sole. The coin's rim was darkened a little the same way.
- **Under the see-through pixels.** Every pixel that cannot be seen kept a dark colour. When a catch is drawn small, the app draws it from smaller copies of the picture (mipmaps), and those mix the colour of the pixels round an edge into it, even where they cannot be seen.

`art/fishing/_source/make_fishing.py` now does three things:
- it carries each catch's own colour out from just inside its edge (`carried_out`), over the edge and over every pixel that cannot be seen (`bled`);
- it saves the WebP files with `exact`, so those colours are kept;
- it gives the pond the same treatment round its bank.

How see-through each pixel is did not change. So the boot's outline for the physics (`BOOT_HULL`) and its proportions (`BOOT_ASPECT`) come out exactly the same, and no code changes.

#### Checked

| | Before | After |
|---|---|---|
| Boot: brightness of its soft edge pixels (0–255) | 24, a tenth of them black | 82, about as bright as the boot itself (66) |
| Boot: the hidden pixels round it | 36 | 66 |
| Coin: its edge | 78 | 80, its own copper rim |

- Close-ups over white show the dark line round the boot's toe and cuff is gone.
- The boot's outline and proportions print the same as the constants in `engine/fishing_catch.gd`.
- The 1425 headless checks pass on Godot 4.8 RC 1.

#### If you still see a box

If what you saw was a solid black box behind each catch rather than a dark rim, it comes from the window each catch has, not from the pictures. It shows on a desktop that doesn't blend see-through windows, such as an X11 session with no compositor; this PR doesn't change it. A screenshot and which system it was on would show which it is.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-29"></a>
### #29: Fishing, and Mochi fishes: any buddy casts into a pond and lands an old boot or a coin

Merged 2026-11-30 from `claude/sleepy-heisenberg-ocs44t` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/29

#### What this adds

**Fishing**, from the petting-and-treats session's `claude/fishing` branch (bd98f8f), brought together with today's `main` (the mates' race and Mochi). **Mochi** gets its own fishing animations so it fishes rod in hand like the other buddies.

- **Fishing:** right-click a buddy > **Go fishing**. A pond appears beside it and it casts. A bite takes 20 seconds to a minute, with nibbles meanwhile. Then it reels in and flicks an old boot or a coin onto the bank, where it tumbles and bounces off buddies. Click a boot to kick it, or a coin to pick it up.
  - Every picture buddy has `fish_hold` and `fish_reel`. Remix holds the rod in its drawn arm, and a buddy without fishing clips props its rod on a forked stick.
  - It has a feature switch on the Settings page's Games card, four achievements, `--fish` and `--fish-soon`, help, docs and both translations.
- **Mochi fishes:** its right front paw is held up and out beside its head, the palm curled round the rod, so the rod goes up and away from its face.
  - Waiting, it breathes with its head tipped towards the float, blinks and sweeps its tail.
  - Reeling in, it leans back with its eyes screwed shut and its ears back, and tugs.
  - The paw stays on the rod in every frame, whatever the body does (`holding()` in its script).
  - Its other ten clips are unchanged, byte for byte.

#### Brought together with the race and Mochi

Fishing was made before the race (#27) and Mochi (#28) came into `main`. Fifteen files clashed, and every clash was the race and fishing adding something at the same place, so both are kept:
- the feature registry, settings and the Games card;
- the menu (Race the mates..., then Go fishing or Stop fishing, then hide and seek);
- `--race` and `--fish`, and the frame-rate choice;
- labels and both translations;
- tests, README, CUSTOMIZING and the changelog (fishing's section on top).

Fishing's own checks didn't know the race, so they now count it:
- `--help` lists `--race` only when the build has the race;
- the race's words leave the help along with it;
- a build without the games (the race among them) has no Games card.

#### Checked

On Godot 4.8 RC 1:

| Check | Result |
|---|---|
| Headless checks | 1425 passed, 0 failed |
| Desktop tour | 105 passed |
| Command-line check | 55 passed |
| Quit check | 5 of 5 rounds, with sixteen buddies |
| `--check-character mochi` | "Everything looks good.", with the hand on the rod in both fishing clips |
| `make_frames.py --check` (Mochi) | the same numbers as before |

In the real app, Mochi started with `--fish-soon` casts, reels in and lands a boot and then coins, with no script error.

#### Still to come

The fishing session has more fishing work that isn't pushed yet:
- the buddy walks over to its catch and picks it up;
- put-away clips for Twiga, Lark and Rowan;
- fixes from a review.

It has been asked to merge this branch first, so those commits come on top without the same conflicts. They can join this PR or follow it.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-28"></a>
### #28: Mochi, a new buddy: a calico cat made from the author's picture

Merged 2026-11-30 from `claude/sleepy-heisenberg-ocs44t` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/28

#### What this adds

**Mochi**, the sixteenth buddy: a calico cat, made as a cut-out puppet of one picture by the author (`characters/mochi/_source/reference.webp`, made with an AI image generator), the same way as Biscuit, Twiga, Kibo and Hana (`tools/puppet_art.py`).

![Mochi in eight poses](https://github.com/FriendlyUser/deskpet_godot/blob/claude/sleepy-heisenberg-ocs44t/docs/mochi.png?raw=true)

- **Ten clips.**
  - The everyday ones: idle (sitting, as in the picture), walk (a waddle), sit (washing), sleep, drag and fall.
  - **Paws Up** for the built-in dance moves.
  - Three dances of its own: **Lucky Cat**, **Yarn Ball** and **Meow Song**.
- **Sitting still, it is the picture.** No pixel of the first idle frame differs from the picture by more than 1 of 255, and its edge is the same to 0.002 (`make_frames.py --check`). The pack rebuilds to the same bytes.
- **What the script paints.** Eyelids, an open mouth, a tail swinging out from behind the body, front paws held up high, and the props.
- **A break reminder of its own** in English, Chinese and Japanese.

#### Brought up to date with `main`

Mochi was made before Twiga and Kibo, Hana, hide and seek (with petting, treats and the feature switches) and the mates' race. `main` (c8cd4c8) is merged in.

- **Every list and count of the buddies now has sixteen.** That covers the README, the About page, the help, both translations, `docs/AI_DISCLOSURE.md` (ten buddies now come from AI-generated pictures), `docs/STEAM.md`, `docs/MAKING_CHARACTERS.md`, the kits' docstrings, the tests and the command-line check.
- **Mochi joins in like every other buddy.**
  - It has a `"mouth"` in `character.json`, so treats go to its mouth.
  - It can hide and seek, alone or with a mate, and race.
  - It can be petted, fed and poked until dizzy, and Paws Up can be its break reminder.
  - The every-buddy checks now count 16.
- **Video:** the video tour and the README's GIF are recorded again with all sixteen buddies, two rows of eight, and the README's GIF caption says "All sixteen buddies dancing".
  - To keep the rows even, Kibo moved to the first row, so Mochi's Lucky Cat takes the place of his Chest Drum in the round of the buddies' own dances.
  - The caption bar now grows upwards, so a three-line caption shows whole.

#### Also fixed (both were on `main` too)

- **Hana takes a treat with her mouth, not her nose.** Her `character.json` said nowhere where her mouth is, so treats went to the usual spot, on her nose. It now says `[0.0, 0.45]`, measured from her picture the way Mochi's was. A new check makes sure every picture buddy that ships says where its mouth is. It fails without the fix, naming only Hana, and passes with it.
- **The desktop tour no longer fails now and then** on "the app draws 30 frames a second again" after hide and seek. This made `main`'s last two runs red.
  - The cause: the tour left the pointer on bush 0. When the mate had been hiding there, it came out right under the pointer, and a pointer near a mate rightly keeps the full frame rate.
  - Forcing that case failed every time with "pointer near true".
  - The tour now moves the pointer away first, as it does before its first frame-rate check, and the check says what keeps the app busy if it fails. The forced case and the real tour both pass, 91 of 91.

#### Checked

On Godot 4.8 RC 1:

| Check | Result |
|---|---|
| Headless checks | 1283 passed, 0 failed (`main`: 1264; 17 are Mochi's, 2 Hana's mouth) |
| Command-line check | 51 passed |
| Desktop tour | 91 passed |
| Quit check | 3 of 3 rounds, with sixteen buddies |
| `--check-character` | "Everything looks good." for every picture buddy |

In the app, with no script error:
- Mochi with Hana, Twiga and Kori meeting up for a minute;
- hide and seek, alone and with a mate;
- a three-lap race;
- petting, a treat and poking.

**CI on fa1bda5 passed every job:** the tests (with the desktop tour), the native libraries, every export, character packs, Android on an emulated phone, and CPU use on Windows and Linux. The first run, on 723665d, failed only on Android, when the emulated phone's own home screen stopped responding. It did not happen again.

#### Left for later

- **Fishing** (on the `claude/fishing` branch, not in `main` yet): Mochi will get its own fishing clips like the other buddies, once that branch is finished.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gR3EcKsNNiHHXxjy1w

---

<a id="pr-27"></a>
### #27: The mates' race: an oval track where the mates run against each other

Merged 2026-11-30 from `claude/mate-race` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/27

#### What this adds
- **Race the mates...** in a mate's menu opens a window with an oval race track seen from above, zoomed out: two straights, two round ends, red and white kerbs, lane lines and a chequered start line, all drawn in code. No cars and no grandstands: just the track, with the pets running on foot.
- **Picking the racers**: a card lists every mate on the desktop, each with a tick (up to six), and the laps (1, 3 or 5). Start, a 3-2-1-Go countdown, then they race. Each runs at its own pace, with spurts and a last-lap burst. The lap and standings show at the top; the finishers stop past the line in order, and the winner says so on the desktop. **Race again** brings the card back.
- **Every buddy can race** (all 15), using its own walking clip sped up (Remix, drawn in code, swings its arms and legs). No new art.
- **Feature switch** `racing`, with a switch on the Settings page's Games card. Off leaves no trace (tested).
- **`--race`** starts a race; `measure_cpu.py` has a `three-race` scenario.

#### Light on the computer
- The track is drawn once into a picture and shown as that. Only the runners are redrawn, only while a race is on, at 15 frames a second, in a 640 by 400 window to begin with.
- CPU (software drawing, an upper bound): three buddies racing 44.8% of one core against 25.2% standing still, about what one dancing buddy costs (23.6%). Nothing at all once the race is over. Idle cost with no race is unchanged.

#### Checked
- Headless suite: 1264 passed, 0 failed (26 new).
- Desktop tour: 91 passed, 0 failed.
- The real app with screenshots: four mates racing three laps, the result, and the card brought back with a real click.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-26"></a>
### #26: Hide and seek among bushes, alone or with a mate (with petting, treats and feature switches)

Merged 2026-11-29 from `claude/hide-and-seek` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/26

#### What this adds

**Hide and seek** (my three commits, on top of the feature-switch work):
- **Against the player**: *Play hide and seek* in a mate's menu. 3 to 6 bushes spring up and the buddy hides behind one, then sneaks from bush to bush while they all rustle. A prompt above the bushes says what to do. Click the bush it is behind: a wrong one rustles (and after three wrong ones the right one gives a hint rustle), the right one and it pops out with confetti. Then a new round. *Stop hide and seek* ends it, and so do 90 seconds with no click.
- **Two mates**: *Play hide and seek with …*. One counts with its eyes shut, the other hides, the seeker looks bush by bush, and they swap.
- **Every buddy can play**: all 15, Hana included, with no new character art.
- **Bushes always in front**: on the desktop each bush has its own see-through window, and a mate behind a bush draws that part of the bush over itself too, so window stacking order never matters. Inside a room (phones, web, `--inside`) the bushes are drawn in the room.
- **Bush art**: cut out of the owner's AI-generated picture by `art/bushes/_source/make_bushes.py`, into three variants. Disclosed in `docs/AI_DISCLOSURE.md`.
- **Feature switches**: two features, `hide_and_seek` and `hide_and_seek_mates`, with player switches on a new Games card. Off leaves no trace (tested).
- **Three achievements** (Peekaboo, Eagle-Eyed, Playmates), with Steam icons. **`--hide-and-seek`** on the command line, and two new CPU scenarios.

**Also in this PR**: the commits from `claude/pet-feed-feature-flags` (petting, treats, moods and the feature-switch system), which hide and seek is built on. They had no PR of their own. `main` (Hana, #25) is merged in.

#### Checked
- Headless suite: 1238 passed, 0 failed (after merging `main`).
- Desktop tour: 91 passed, 0 failed (plays a game with real mouse clicks).
- Command-line check: 49 passed. Quit check: 5 of 5 rounds.
- CI (`build.yml`) on the branch before merging `main`: success.
- Idle CPU (% of one core, software drawing), before and after: Kori 7.8% and 7.7%, Remix 11.5% and 11.7%, three buddies 20.3% and 19.8%. A game that is not on costs nothing a frame.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-25"></a>
### #25: Hana, a chibi anime girl, and the buddy a new mate starts as

Merged 2026-11-29 from `claude/elegant-cray-bbzbw8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/25

#### What

**Hana**, a new bundled buddy made from the owner's picture (`characters/hana/_source/reference.webp`), and now the buddy a brand-new mate starts as (instead of Kori).

- **A picture puppet**, like Rowan: `make_frames.py` takes the picture off its navy background and floor shadow, cuts it into parts (head and bun, the two hanging locks, the peace-sign arm in two pieces, the other arm, the body in its dress, each leg), paints in what each part covered, and animates them with `tools/puppet_art.py`. Standing still she is the picture: no pixel inside the figure differs by more than 1 of 255 (`make_frames.py --check`). Rebuilding gives byte-identical files.
- **Ten clips:** idle (as in the picture, one foot kicked up), walk, sit (skirt spread on the floor), sleep (head on her hand), drag, fall, **Peace Sign** for the built-in moves, and three dances of her own: **Twirl**, **Blown Kiss** and **Happy Hop**. She faces left (`"facing": "left"`); height 163; about 104 MB with every clip loaded, 8.3 MB on disk.
- **Default buddy:** `default_character` in `config/buddy_config.json` and the code fallbacks are `hana`. Existing mates keep the buddy they saved.
- **Everywhere else:** README (fifteen buddies, a section and `docs/hana.png`), About page in English/Chinese/Japanese, help, guides, AI disclosure and Steam notes, a break reminder message of her own in all three languages, the changelog, and the re-recorded `docs/tutorial.mp4` and `docs/buddies.gif`.

![Hana in seven poses](https://github.com/FriendlyUser/deskpet_godot/blob/claude/elegant-cray-bbzbw8/docs/hana.png?raw=true)

#### Tests

- New `_test_hana` (name, height, facing, ten clips, dance order, sizes, lengths, that she is the default), her break reminder, and Hana in the bundled-buddy lists and the command-line check.
- Two checks assumed a fresh mate is Kori (which has the Skate Off action; Hana has none). The desktop tour now checks a fresh start begins with Hana, then switches to Kori for the menu's Actions and Skate Off. The Settings page's Break reminders check picks Kori the same way.

Run locally on Godot 4.8 RC 1:
- 1098 headless checks passed, 0 failed (1081 before)
- desktop tour 73/73
- command-line check 48/48
- quit check 3 of 3 rounds

#### Note on the AI disclosure

Hana's picture is listed as AI-generated, like the other pictures the owner supplied. If it was not AI-generated, the lines in `docs/AI_DISCLOSURE.md`, `docs/STEAM.md`, the README and the About texts should be changed.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-23"></a>
### #23: Reword Frankie's and Biscuit's break messages

Merged 2026-11-29 from `claude/modest-edison-7zqz69` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/23

#### What this changes

This PR first gave Frankie and Biscuit break messages of their own. While it was open, [#24](https://github.com/FriendlyUser/deskpet_godot/pull/24) gave them messages too, in other words, with its own check. `main` has been merged in, and against `main` this PR now only changes the wording of those two messages, in all three languages:

| | Frankie | Biscuit |
|---|---|---|
| English, on `main` (#24) | It's alive! Stand up, stretch, and shake out your arms and legs. | Walkies! Stand up, stretch your legs and have a drink of water. |
| **English, this PR** | It's alive! Stand up and stretch some life back into your legs. | Woof! Time for walkies: stand up, stretch and take a little stroll. |
| Chinese, on `main` | 活过来啦！站起来伸个懒腰，甩甩胳膊和腿吧。 | 散步时间到！站起来伸伸腿，喝点水吧。 |
| **Chinese, this PR** | 它活了！站起来伸展一下，让双腿重新活过来吧。 | 汪汪！散步时间到：站起来伸展一下，四处走走吧。 |
| Japanese, on `main` | 生きてるぞ！立って伸びをして、腕と脚をぶらぶらほぐそう。 | お散歩の時間だよ！立って足を伸ばして、お水を飲もう。 |
| **Japanese, this PR** | 生きてるぞ！立って伸びをして、足を生き返らせよう！ | ワンワン！お散歩の時間だよ。立って伸びをして、ちょっと歩こう！ |

Against `main` that is 7 lines: the two keys in `app/labels.gd`, `config/translations/zh_CN.json` and `config/translations/ja.json`, and the quote in `CHANGELOG.md`.

#### Merging main (6747680)

- **Conflicts:** in `app/labels.gd` and both translation files, and only on these two keys. This PR's wording is kept for them, and `main`'s other lines (Twiga's and Kibo's) as they are.
- **The check:** this PR's own check is dropped for `main`'s, which covers the same: every buddy that comes with the app has a message other than the usual one, and the languages check wants each label in every translation. Keeping both would also have declared `usual` twice in `_test_break_reminders()`, so the test script would not have run at all.
- **The changelog:** this PR's entry is dropped too, and `main`'s Fixed entry for #24 now quotes this wording ("Woof!" and "It's alive!").

#### Checked

With Godot 4.8 RC 1, as in CI, on the merged tree: `godot --headless --import`, then `godot --headless -s tests/run_tests.gd`: **1081 passed, 0 failed**, no script errors. That includes `main`'s check that all 14 buddies that come with the app have their own message, and the checks that each translation has every label with the same placeholders. Before `main` was merged in, every CI job passed on 6cbc08e.

#### Needs a look

- The Chinese and Japanese lines were written with an AI model and want a native speaker's eye.
- The video tour recorded for #24 shows #24's wording in Buddy Studio's Labels tab. It was not recorded again.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQWoXFaLXAdCMGDqZf

---

<a id="pr-24"></a>
### #24: Twiga and Kibo, two new buddies: a baby giraffe and a baby gorilla made from the author's picture

Merged 2026-11-29 from `claude/eloquent-davinci-811nk8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/24

#### What this adds

**Twiga** and **Kibo**, the thirteenth and fourteenth buddies: a baby giraffe and a baby gorilla. Both come from one AI-generated picture of the two side by side, supplied by the author: Twiga is its left half and Kibo its right (`characters/<id>/_source/reference.webp`). Each is a cut-out puppet of its picture, made the same way as Biscuit (`tools/puppet_art.py`).

![Twiga in eight poses](https://github.com/FriendlyUser/deskpet_godot/blob/claude/eloquent-davinci-811nk8/docs/twiga.png?raw=true)

![Kibo in eight poses](https://github.com/FriendlyUser/deskpet_godot/blob/claude/eloquent-davinci-811nk8/docs/kibo.png?raw=true)

- **Twiga** (152 px, faces right) sits holding a leafy twig. She toddles on her hind legs with the twig held to her chest, rests with her legs folded and nibbles the twig's top leaf, and sleeps sitting up with her head bowed. **Happy Hooves** plays for the built-in moves, and she has three dances of her own: **Leaf Twirl**, **Neck Sway** and **Treetop Snack**.
- **Kibo** (146 px, faces right) sits facing you, with a vine bracelet on his wrist. He toddles sideways with his arms out, lies on his tummy with his chin on his hands, naps curled up on his side, and is picked up under his arms. **Happy Claps** plays for the built-in moves, and his own dances are **Chest Drum**, **Jungle Shuffle** and the eight-second **Vine Swing**.
- **Sitting still, each is the picture.** No pixel of the first idle frame differs from it by more than 3 of 255 for Twiga, or 4 for Kibo (`make_frames.py --check`). What the picture does not show is painted by the script in the picture's colours: eyelids, open mouths, Twiga's standing legs, Kibo's sides behind his arms, and the props. Both rebuild to the same bytes, and `make_frames.py --showcase` draws the posters above.
- **Reviewed frame by frame.** Each went through four rounds of independent visual review and fixes (holes, seams, unlined cut edges, sliding feet, jumps at the loop). What is left is a few marks of 1–3 px at the app's size, mostly on Twiga when she is carried and in Happy Hooves.

#### Also in here

- **Tests:** `_test_twiga` and `_test_kibo` (10 checks each); both buddies in the library and simulated-life checks; `--check-character` for both in the command-line check.
- **Docs:** the README (fourteen buddies, a section and a poster each), the About page, the help, `docs/AI_DISCLOSURE.md` (eight buddies now come from AI-generated pictures), `docs/STEAM.md`, `docs/MAKING_CHARACTERS.md` and the kits' docstrings name them.
- **Video:** the video tour (`docs/tutorial.mp4`) and the README's GIF (`docs/buddies.gif`) are recorded again with all fourteen buddies, seven at a time.
- **`main` is merged in** (eed9bb0: [#21](https://github.com/FriendlyUser/deskpet_godot/pull/21) and [#22](https://github.com/FriendlyUser/deskpet_godot/pull/22)). Only the changelog conflicted. After the merge:
  - **Translations and break messages:** Twiga and Kibo are named in the Chinese and Japanese About text. Each has a break-reminder message of its own in all three languages.
  - **Biscuit and Frankie** get break messages too, since main's changelog said every buddy that comes with the app had one. A check now makes sure every one of them does. This overlaps [#23](https://github.com/FriendlyUser/deskpet_godot/pull/23); see below.
  - **An achievement no longer hides a break reminder** (`ui/mate_stage.gd`). Before, the dance a reminder starts could unlock an achievement whose note replaced the reminder at once. Now a note that arrives while a reminder is showing waits until it has gone (3 new checks).
  - **Reset to defaults** asked its old English question in every language, because `config/labels.json` still had the old wording. It now matches the default, and a check makes sure every label in that file does.
  - **AI disclosure and Steam guide:** both say the Chinese and Japanese translations are AI-made. The Steam guide also lists all three interface languages and rich-presence files.

#### Overlap with #23

[#23](https://github.com/FriendlyUser/deskpet_godot/pull/23) also gives Biscuit and Frankie break messages, with other words. Both pull requests put the lines in the same places. Whichever merges second will get a plain conflict in:
- `app/labels.gd`
- the two translation files
- `tests/run_tests.gd`
- the changelog

Once one is merged, the other can be brought in line, keeping one wording and one check.

#### Size

| | On disk | Every animation loaded | Idle clip only |
|---|---|---|---|
| Twiga | 6.5 MB | about 103 MB | 15 MB |
| Kibo | 7.4 MB | about 140 MB | 16 MB |

Both are inside the documented limits.

#### Checked

On Godot 4.8 RC 1, with `main` merged in:
- headless checks: 1081 passed, 0 failed (`main` alone: 1044);
- command-line check: 47 passed;
- desktop tour: 71 passed;
- quit check: 3 of 3 rounds, with fourteen buddies;
- `--check-character` says "Everything looks good." for every buddy;
- the app with Twiga, Kibo, Biscuit and Kori as mates meeting up, on the desktop and in one window, with no script error;
- CPU sitting still (Linux, software OpenGL, median of three runs): Biscuit 9.15%, Twiga 8.65% and Kibo 7.85% of one core. That is about 2% of the four-core machine each.
- CI on this head (4d22edd) passed every job in both this pull request's run and [run 95](https://github.com/FriendlyUser/deskpet_godot/actions/runs/46279901326), started by hand on the branch. That covers the tests, the native libraries, every export, character packs, Android on an emulated phone, and CPU use on Windows and Linux. [Run 94](https://github.com/FriendlyUser/deskpet_godot/actions/runs/46269818888) passed too, before `main` was merged in.

#### Needs a look

The new Chinese and Japanese lines were written with an AI model, like the rest of those files, and want a native speaker's eye.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gR3EcKsNNiHHXxjy1w

---

<a id="pr-21"></a>
### #21: Mates that meet up, travelling actions, a floor you can set, taskbar hiding, break reminders, Chinese and Japanese

Merged 2026-11-29 from `claude/brave-turing-4gbfdu` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/21

Ports DeskDancer's meeting up, actions, floor and taskbar hiding (behaviours only, no DeskDancer characters), adds per-buddy break reminders, and translates the UI into Simplified Chinese and Japanese.

**Merged with main.** `main` already has its own bumping (`MateCrowd`, PR #20), so this branch now keeps that and drops the DeskDancer-style collisions it first ported. Everything below is built on `main`'s code.

#### Ported from DeskDancer
- **Meeting up** (`engine/meet_ups.gd`, `engine/gathering.gd`): a mate that sees another nearby walks over, they say hello and dance five moves in step, and others can join in.
  - Switch: **Meet up and dance together**.
  - The menu also gets **Bump into each other** (with more than one mate), which drives `main`'s existing `collide` setting.
  - Only mates on the same screen meet (`MateCrowd.same_place`).
- **Actions that travel:**
  - Clips named `action_*` play once at their own speed, from a new **Actions** menu or now and then on their own.
  - `"travel"` in `character.json` moves the mate across the screen.
  - Actions also appear under **Moves to use**.
  - Kori gets one, **Skate Off**, drawn by its existing `make_frames.py`. The script rebuilds the sheet byte for byte.
- **Actions share the floor with `main`'s bumping:**
  - `MateBrain.reach()` gives the stretch of floor a mate is about to cover (a walk, or an action's whole journey), and `MateCrowd` keeps the others out of it.
  - A mate only starts a travelling action by itself when the trip fits its free stretch, and picks the side with room.
  - `main`'s collision scenarios pass with Kori skating off now and then, and a new test covers this.
- **A floor you can set:** nothing goes below the floor, and **Floor height** on the Settings page raises it above the taskbar.
- **Out of the taskbar** (Windows), via a new DesktopWatch call. On Linux, Godot's mates already never had taskbar buttons.

#### New: break reminders (`app/break_reminders.gd`)
- **Settings, per buddy:** on/off, an interval of 15–120 min, a message, and what it does (hop, dance, or one of its own dances or actions).
  - The card reads a buddy's own dances and actions from its files, without loading its pictures, so the Settings page opens as fast as on `main`.
- **Default messages:** each bundled buddy has its own.
- **The reminder:** clicking the buddy dismisses the note, and **Remind me again in 5 minutes** shows in its menu while the note is up.
- **What counts as a break:** time asleep, or 5+ minutes with no keyboard or mouse (Windows and Linux/X11 only).

#### Chinese and Japanese (UI only; docs not translated)
- **Translation files:** `config/translations/zh_CN.json` and `ja.json` cover every label, including `main`'s new ones, plus the move names, routines and achievements. Each has 459 keys.
- **Steam rich presence:** `schinese.vdf` and `japanese.vdf`.
- **Language setting:** on the Settings page, defaulting to the computer's language (or Steam's).
- **Rebuilding Buddy Studio:** it rebuilds in the new language right away. It goes through `close_when_done`, so unsaved Animations-tab edits get the usual Save / Don't save prompt first.
- **Precedence:** a label renamed in `labels.json` still wins over a translation, unless it is only the English default.

#### DesktopWatch 1.1
- **New calls:** `set_in_taskbar`, `in_taskbar` and `seconds_since_input`. They touch only this program's own windows, with no hooks.
- **Rebuilt binaries:** Linux with Zig (newest glibc symbol 2.16, only the entry point exported) and Windows with MinGW (adds `ole32.dll`).

#### Testing (after merging main)
- Headless suite: **1044 passed**, 0 failed.
- Desktop tour: **71 passed**, with no leaks or script errors.
- Quit check: 3/3. Command-line check: 45/45.
- Opening Settings in phone mode: about 500 ms the first time and 140 ms after, the same as `main` on the same machine. Before the fix it was 1,160 ms and 380 ms, which is what stalled the Android try-out on 441cf5c.
- CJK rendering was checked with screenshots of the Settings page, the menu and the reminder note.

#### Needs a look
- **Windows taskbar hiding was compiled but not run on Windows.** CI's Windows job loads the DLL and checks the new calls.
- **The translations were made with an AI model** and need a native speaker's review. The help pages and buddy and dance names stay English.
- **The animation editor's status line stays English.** `main`'s rewritten editor has about 50 hard-coded status messages, which I left alone to avoid churning that code; its buttons and captions are translated.
- **Fonts:** CJK uses system font fallback. A system with no CJK font (or the web build) shows boxes.
- **New rich-presence token:** `#Status_Acting` needs uploading to Steamworks with the two new `.vdf` files.
- **English docs are in their own commit.** Drop it if you'd rather keep docs untouched for now.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gMAW4fcGUoazDe3A9o

---

<a id="pr-22"></a>
### #22: Android test: never press Back after the Settings page has closed

Merged 2026-11-29 from `claude/busy-davinci-lsyi2p` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/22

#### What this adds

`main` already gives the Back step three tries, since b1a4c39 from [#19](https://github.com/FriendlyUser/deskpet_godot/pull/19). One case it still misses: the step before can press Back too, to close the file picker. When one of Android's boxes hides that the picker never opened, that Back closes the Settings page instead. The Back step then presses Back on a page that has already closed, and that closes the app.

That happened on this pull request's re-run (job 141231452268). The picker's Back closed Settings at 04:52:43, and the Back step pressed again about 12 seconds later; a box happened to take that press. The job failed anyway, at the switch.

So the Back step now looks at the log before each press as well as after it, and stops as soon as `Settings closed` is there, whichever Back closed the page. The changelog's line about the try-out gets a clause saying so.

#### How it got here

- The first commit added the three tries itself, the same loop #19 then put on `main`. It also cleared the boxes before the picker step looked; the re-run showed that clearing did not stop the misjudgement.
- The second commit took that out again and added the look before each press.
- After #19 was merged, `main` was merged into this branch. Its loop, wording and 30-second wait are kept, with this one line added.

#### Checked

- `bash -n .github/android/smoke.sh` and `shellcheck` 0.11.0 pass.
- Against a fake `adb` that acts out the app, the picker and the boxes, `main` as it is now and this branch behave the same in six cases (no box; a box takes one or all three Backs; picker open, with a box over it or taking its Back; picker never opened, a box in front). They differ in two:

| Case | `main` now | This branch |
|---|---|---|
| As on the re-run here: the step before's Back closes Settings, then a box comes up | fails: the app stopped running | passes, one Back |
| A box in front when the step before looks, which then goes by itself | fails: the app stopped running | passes |

- CI on 3a14c91 (before the merge) passed every job, the Android one included (run 46227017570). That phone was quick and showed no box, so it did not exercise the retries. The Android job on the merged head is the next test.

#### Limit

On slow machines a box comes back within about 5 seconds of each "Wait", and about half the touches made right after `patience` are still lost, in every step. This makes the Back step safer, but the steps before it can still fail the job by themselves; #19's report of what the phone logged should help find out why Android's own home screen stops responding.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gLSJYno5hJTAQxAa5o

---

<a id="pr-19"></a>
### #19: Biscuit, a new buddy: a corgi puppy made from the author's picture

Merged 2026-11-29 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/19

#### What this adds

**Biscuit**, a twelfth buddy: a corgi puppy, made as a cut-out puppet of one picture supplied by the author (`characters/biscuit/_source/reference.webp`, made with an AI image generator), the same way as Pebble, Lark and Rowan (`tools/puppet_art.py`).

![Biscuit in eight poses](https://github.com/FriendlyUser/deskpet_godot/blob/claude/exciting-ritchie-w8ufe7/docs/biscuit.png?raw=true)

- **Ten clips.** Idle (sitting, as in the picture), walk (a trot on all four legs), sit (lying down), sleep, drag, fall, **Tippy Taps** for the built-in dance moves, and three dances of its own: **Zoomies**, **Biscuit Time** and **Good Dog!** (paw, spin, down, speak, jump).
- **Sitting still, it is the picture.** Inside the figure no pixel of the first idle frame differs from the picture by more than 7 of 255, and its edge is the same to 0.002 (`python3 make_frames.py --check`).
- **White fur on white paper.** The picture is taken off its background by two tests together: the colour where Biscuit is strongly coloured, and a flood from the border where white fur meets the paper, in places marked by hand in the script.
- **What the script paints.** The picture only shows Biscuit sitting. Eyelids, a shut mouth, the belly behind the front legs and the hind legs it stands on (its front legs over again) are painted by the script, with its props (a biscuit, crumbs, hearts, stars, dust, a bark).
- **Artwork that faces left.** Biscuit's picture looks to the left, so its pack is the first to say `"facing": "left"`; the app mirrors it to walk to the right. `chibi_art.build_pack` takes `facing="left"` to write that.

#### Also in here

- Tests: `_test_biscuit` (9 checks) and Biscuit's turns in the library and simulated-life checks; `--check-character biscuit` in the command-line check.
- The README, the About page, the help, `docs/AI_DISCLOSURE.md`, `docs/STEAM.md` and `docs/MAKING_CHARACTERS.md` name Biscuit: it is the sixth buddy made from an AI-generated picture, and its picture is in the repository.
- The video tour (`docs/tutorial.mp4`) and the README's top GIF (`docs/buddies.gif`) are recorded again with all twelve buddies, six at a time. They still showed ten, so Frankie is new in them too.
- **The Android try-out** (`.github/android/smoke.sh`) gives the phone time to settle before the app starts, gives the Back key three tries like the buttons, and prints what the phone itself logged when a step fails. The job failed twice on this branch before that change, with Android's own home screen hanging on the emulated phone; see the comment below.
- **`main` is merged in** (84ed417, pull request 20: the lighter app, and mates that bump into each other). The only conflict was the top of the changelog, where both sides added a section.

#### Size

8.6 MB on disk; about 127 MB with every animation loaded at once, 20 MB sitting about with only its idle clip. The pack rebuilds to the same files.

#### Checked

On Godot 4.8 RC 1, on the branch with `main` merged in:

- headless checks: 975 passed, 0 failed (Biscuit is in `main`'s new every-buddy collision check too);
- command-line check: 45 passed;
- desktop tour in a real window: 53 passed;
- quit check: 3 of 3 rounds, with twelve buddies.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB

---

<a id="pr-20"></a>
### #20: Lighter on the CPU, safer character editing, settings fixes, and mates that bump into each other

Merged 2026-11-29 from `claude/eloquent-davinci-811nk8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/20

#### What this changes

Nine rounds of fixes, each followed by an adversarial review. Full details are in the new top section of `CHANGELOG.md`.

- **CPU use.** A mate is drawn again only when it would look different, and only in its own window. The whole app runs in Godot's low-processor mode on desktop (not on phones). A walking mate moves by whole pixels, and a sleeping mate runs at its intended 15 fps. Each mate's shapes go to Godot as one draw call: Remix is about 1 call instead of about 110. A new script, `tools/perf/measure_cpu.py`, measures this, and a new CI job, **CPU use (Windows and Linux)**, runs it.
- **Editing buddies (Buddy Studio).**
  - The Animations tab shows **Not saved yet**, has **Undo** (up to 100 steps) and **Rename animation**, and asks Save / Don't save / Cancel before changes could be lost.
  - Changes made outside the app are taken in. Clashes are named, and nothing is saved over them.
  - Adding pictures never deletes or writes over a file. What a buddy no longer needs goes into its `_removed` folder.
  - Hidden files, `.import` files and links to folders elsewhere are kept.
- **Settings.** Buddy Studio on its own and the running mates stay in step. A hand-edited `settings.json` with a wrong value no longer causes a script error or loses the edit. Interface size and **As smooth as the screen** are fixed.
- **Collisions (new).**
  - Mates on the same screen bump into each other instead of walking or landing through one another.
  - Thrown and dropped mates bounce or slide off heads into a gap they fit, and a throw follows the same arc at any frame rate.
  - **Mates bump into each other** in Settings switches it off.
- **Background work.**
  - A buddy dropped mid-decode no longer causes "null instance" script errors. Before, those could crash a release build and held up quitting for 20 s.
  - Closing a buddy, reloading buddies and quitting now call off queued work before waiting for any.
- **Tests.** The suite now fails on any script error, including errors in deferred calls and background work. The collision checks fix each buddy's shape, so redrawn art cannot quietly change what they test.

#### CPU numbers (CI, release builds, 4-core runners, no GPU)

Latest CI CPU run (run 80), Windows / Linux, in % of one core:

| Scenario | Windows | Linux |
|---|---|---|
| Kori standing about | 3.0% (0.76% of the machine) | 4.8% (1.2% of the machine) |
| Three mates | 13.6% (3.4% of the machine) | 13.6% (3.4% of the machine) |
| Remix | 10.9% | 8.0% |
| Dancing | 36.6% | 23.4% |

Runner-to-runner variance is large. On Linux, run 80 was about a third above an earlier run in every scenario, which may be the runner; please watch CPU use in your own testing. A real graphics card should do much better than these software-rendered numbers.

#### Not included

Round nine's editor fix (keeping links inside a buddy's folder as links) is **not merged**. Its review found a regression: an add could move away what such a link points to, losing an animation. The branch keeps round eight's editor work, which reviewed clean apart from minor issues. The remaining link edge cases are under *Known issues* in the CHANGELOG.

#### To try by hand

- One mate, then three, standing about: watch CPU use in Task Manager or `top`.
- Throw a mate over others, drop one on a head, and walk two into each other. Then switch **Mates bump into each other** off.
- In Buddy Studio's Animations tab: add a new animation, add pictures, Undo, Rename, Save. Then edit `character.json` by hand while the Studio is open and press **Reload list**.
- Open Buddy Studio on its own (`--studio`) while the mates run, and change a setting in each.
- Quit with Buddy Studio open, and while buddies are loading.

#### Checks

Before the last merge of main and round nine, CI run 80 passed every job on Godot 4.8 RC 1:
- headless suite: 925 passed, 0 failed, no script errors;
- desktop tour: 53;
- quit check: 3 of 3;
- command-line check: 43;
- Android try-out on an emulated phone: passed on a re-run, after an "isn't responding" dialog on the first attempt.

Round nine's fix branches passed the full suite on Godot 4.7.2 here. This PR's CI covers the final head.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-18"></a>
### #18: Remove the extra files: Sherlock's and Dracula's source pictures

Merged 2026-11-29 from `claude/eloquent-curie-pz4eq2` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/18

#### What this removes

The four extra files that #17 left in Sherlock's and Dracula's `_source` folders:

- `characters/dracula/_source/reference.jpg` (457 KB) and `characters/sherlock/_source/reference.jpg` (442 KB): the author's AI-generated pictures the two buddies are cut from.
- The empty `.gdignore` beside each. It only existed to stop Godot importing the picture.

Both folders now hold just `README.md` and `make_frames.py`, like the drawn buddies. Nothing the app reads or ships changes: builds already left `_source` out, and the sprite sheets made from the pictures stay.

#### Rebuilding still works

The scripts need the picture to rebuild a buddy:

- **`.gitignore`** leaves out the two `reference.jpg` paths and any `_source/*.jpg.import`. A copy put back to rebuild can't be committed by accident, and neither can the import file Godot makes for it.
- **`make_frames.py`** checks the picture by its SHA-256 before doing anything else. If the picture is missing or a different file, the script stops and names the file it needs. Every point of the cut is measured on that one picture, and a build deletes the old sheets first. To reuse the script for another buddy, set `PICTURE_SHA256 = None`.

#### Not touched

- Pebble's, Lark's and Rowan's pictures from #16 stay. If those should go too, the same change applies.
- The two pictures are still in git history from #17. Taking them out would mean rewriting `main`'s history with a force-push, which this PR does not do.
- `canvas/`, `.ohmygame/` and `ohmygame.json` stay. They came from the author's own commit, and exports already exclude them.

#### Checked

- **Picture missing, or the wrong picture:** each script stops with that message and changes nothing.
- **Right picture put back:** rebuilt clips are byte-identical to the committed sheets, and git shows neither the picture nor Godot's import file.
- **Tests:** `godot --headless -s tests/run_tests.gd` gives 504 passed, 0 failed (Godot 4.8 RC 1). CI passed on c023d31: 10 jobs succeeded, and the 3 deploy-only jobs were skipped.
- **After merging `main` (Frankie, #15) into the branch:** the one conflict was in `docs/STEAM.md`, where both sides re-wrapped the same paragraph; the merge keeps both edits. On the merged code, `run_tests.gd` gives 517 passed, 0 failed, and `tests/desktop/command_line_check.sh` gives 44 passed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gNJsP3K1igPW5bahHg

---

<a id="pr-15"></a>
### #15: Frankie: a new buddy, a little monster made of spare parts

Merged 2026-11-29 from `claude/ecstatic-babbage-hu9qx1` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/15

#### Summary

Adds **Frankie**, an eleventh buddy: a stitched-together little monster with a flat-topped head, four steel bolts, a stapled scar, a ragged green coat and big boots.

![Frankie in eight poses](https://github.com/FriendlyUser/deskpet_godot/blob/claude/ecstatic-babbage-hu9qx1/docs/frankie.png?raw=true)

He is drawn entirely from shapes by `characters/frankie/_source/make_frames.py` with `tools/chibi_art.py`, like Scarecrow and Jester. His look follows an AI-generated reference picture supplied by the author. The picture is not in the app or the repository, and no pixel of it is in any frame.

| Clip | What he does |
| --- | --- |
| `idle` (8 s) | Waves with a laugh, tips his head, and gives a start when a spark goes off at a bolt |
| `walk` | Lumbers from boot to boot, both arms hanging |
| `sit` (6 s) | Sits on the floor with the soles of his boots towards us and wiggles them |
| `sleep` | Naps sitting up, chin on his chest |
| `drag`, `fall` | Wide eyes, boots kicking, arms up |
| `dance` | **Monster Bop**, shown during all 15 built-in moves |
| `dance_monster_mash` (4 s) | Four stomps with his arms out stiff, then four hops |
| `dance_its_alive` (4 s) | Lightning comes down into his bolts, his hair stands on end, and he is left smoking |
| `dance_lose_his_head` (4 s) | His head pops off, turns over in the air, and he catches it on his neck |

About 120 MB with every animation loaded and 4.3 MB on disk. The three own dances are saved at fewer pixels and drawn back up to size, as for the other buddies.

#### What is in the change

- `characters/frankie/`: ten sprite sheets with their `.import` files, `character.json`, and `_source/` (the script and a README on how he is drawn and how to change him)
- `docs/frankie.png` and his section in the README; "eleven buddies", the folder list, the AI and credits paragraphs
- `CHANGELOG.md`, `docs/MAKING_CHARACTERS.md`, the About text (`app/labels.gd`, `config/labels.json`), the getting-started help, the drawing kit's docstring
- **AI disclosure**: Frankie joins Scarecrow and Jester wherever the buddies whose looks follow an AI-generated reference picture, but are drawn from shapes, are named; there are three of those now. The five buddies made from AI-generated pictures (Pebble, Lark, Rowan, Sherlock and Dracula) are unchanged. In `docs/AI_DISCLOSURE.md` (including the suggested answer for Steam's content survey), `docs/STEAM.md`, the README and the About page
- Tests: `_test_frankie` (8 checks), Frankie in the library and simulated-life lists, and in the command-line check's `--check-character` loop

No app code is changed apart from the About text.

#### Merged with main

Main moved twice after this was opened: #16 (Pebble, Lark and Rowan made from the author's pictures) and #17 (Sherlock and Dracula, each made from one picture). Main is merged into this branch (no history rewritten). The eight conflicting files were all text; each keeps main's wording, with Frankie added beside Scarecrow and Jester. The credits keep main's "chibi versions of public-domain characters" and add Frankie and Mary Shelley. The changelog keeps main's sections, with Frankie's on top.

#### Testing

On Godot 4.8 RC 1, Linux, after merging main:

- `godot --headless -s tests/run_tests.gd`: **517 passed, 0 failed** (13 of them are Frankie's own and his turns in the library and simulated-life checks)
- `tests/desktop/command_line_check.sh` under Xvfb: **44 passed, 0 failed**; `--check-character res://characters/frankie` says "Everything looks good"
- `tests/desktop/desktop_tour.gd`: **53 passed**, nothing left behind, no script errors
- `ROUNDS=3 tests/desktop/quit_check.sh`: 3 of 3 rounds closed by themselves
- `tools/showcase.gd` draws him with the app's own renderer at the right size in every clip, feet on the floor
- Rebuilding with `python3 make_frames.py` gives byte-identical sheets and `character.json`

#### Things to know

- **Lose His Head is a dance here**, not an action: this app has no separate actions.
- **The Steam content survey answer changes**: the suggested text now names three characters whose designs are based on AI-generated reference pictures (Scarecrow, Jester and Frankie), besides the five made from AI-generated pictures. If a survey has already been submitted, it needs updating.
- The tutorial video, `docs/buddies.gif` ("All ten buddies dancing") and the desktop tour's list are unchanged, so they do not show Frankie.
- He is a chibi version of a public-domain character, the creature of Mary Shelley's *Frankenstein*, and the credits say so alongside Sherlock and Dracula.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB

---

<a id="pr-17"></a>
### #17: Sherlock and Dracula, each made from one picture

Merged 2026-11-29 from `claude/eloquent-curie-pz4eq2` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/17

#### What this does

Sherlock and Dracula are replaced. Each is now made from one picture supplied by the author (AI-generated), so in every frame they look exactly like that picture.

- **The old looks go first.** All 19 old sprite sheets, the scripts that drew them from shapes, their README pictures, and the video tour and GIF that showed them are removed in a commit of their own, before anything new is added.
- **Cut and posed, not redrawn.** `characters/<id>/_source/make_frames.py` lifts the figure off its paper, cuts it along the drawn lines (16 parts for Dracula, 19 for Sherlock), and paints in what each part hid. It then poses the parts like a paper puppet with `tools/paper_puppet.py`. Posed as in the picture, about 96% of pixels are within 2 of 255 of it.
- **Painted extras.** Bats, smoke, the moon, a violin, a kitten, paw prints and extra mouths are painted by the scripts in each picture's style.
- **Smooth.** Every clip is drawn at 30 frames a second (the old ones used 10 to 25). Each frame change is timed between the instants the app draws at, and a moving loop ends on its first picture, so the app neither repeats nor skips frames. A new check replays every clip the way the app does, at 30 and at 60 fps.
- Clip keys, dance names and dance lengths are unchanged.

#### Merged with #16

###16 added Pebble, Lark and Rowan as picture puppets, with a different kit under the same name, `tools/puppet_art.py`.

- **Kits.** Main's `puppet_art.py` is kept as is. This branch's kit is now `tools/paper_puppet.py`. The two kits do the same job in different ways; `docs/MAKING_CHARACTERS.md` describes both.
- **Picture names.** Sherlock's and Dracula's pictures are renamed to `_source/reference.jpg`, matching the other three.
- **Disclosure.** The AI disclosure, About page, README, Steam guide and Steam survey answer name all five buddies made from AI-generated pictures.
- **Recordings.** The video tour and GIF are recorded from the merged tree, so they show all ten buddies as they now are.
- Main's buddies, kit and README pictures are byte-identical to main.

#### What changes for the app

| | height | on disk | all clips loaded | idle only |
| --- | --- | --- | --- | --- |
| Sherlock | 172 (was 173) | 14 MB (2.9) | 200 MB (140) | 41 MB (15) |
| Dracula | 159 (was 162) | 7.8 MB (3) | 206 MB (140) | 40 MB (37) |

Exporting an animation leaves out a loop's repeated first frame.

#### Checked

On Godot 4.8 RC 1, on the merged tree:

- `godot --headless -s tests/run_tests.gd`: 504 passed, 0 failed
- `tests/desktop/desktop_tour.gd`: 53 passed, nothing left behind
- `ROUNDS=3 tests/desktop/quit_check.sh`: 3 of 3
- `tests/desktop/command_line_check.sh`: 43 passed
- Rebuilding a clip of each buddy from its script gives byte-identical files.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gNJsP3K1igPW5bahHg

---

<a id="pr-16"></a>
### #16: Pebble, Lark and Rowan made from the author's pictures, as cut-out puppets

Merged 2026-11-29 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/16

#### What this does

The Pebble, Lark and Rowan merged in #14 were drawn from shapes to *follow* the author's pictures, and still did not look like them. Here each of the three is made from the picture itself:

- `characters/<id>/_source/reference.*` is the author's picture (AI-generated), with a `.gdignore` so Godot leaves the folder alone. Builds and the per-buddy zips already leave `_source` out.
- `characters/<id>/_source/make_frames.py` cuts the picture into parts (head, arms or flippers, legs, cape, scarf ends, sword, lute), paints in what each part covered, and moves, turns and bends the parts frame by frame with the new `tools/puppet_art.py`. `tools/chibi_art.py` still builds the sheets and `character.json`.
- Standing still, each buddy is its picture. `python3 make_frames.py --check` compares the first idle frame with the picture (Lark and Rowan: no difference inside the figure; Pebble: at most 8 of 255, 0.013 on average).
- Eyelids, other mouths, hidden sides, props and effects are painted by the scripts in the pictures' colours.

Every clip of the three is rebuilt (29 clips). Names, clip keys, dance names and timings are unchanged, so settings, saved moves and shared setups carry over.

#### What changes for the app

| | height | frames | on disk | all clips loaded |
| --- | --- | --- | --- | --- |
| Pebble | 158 (was 156) | idle 80 (was 74), sit 72 (was 48, now `sit_10x8.webp`) | 8.4 MB (7.2) | 133 MB (132) |
| Lark | 162 (was 167) | unchanged | 11.5 MB (8.7) | 152 MB (143) |
| Rowan | 168 (was 162) | unchanged | 6.5 MB (4.3) | 125 MB (120) |

The sheets are saved as WebP at quality 92 to 95 (alpha exact), because a painted picture packs far less tightly than flat shapes; `build_pack` and `save_sheet` take a `quality` for that.

#### Said plainly

**AI-generated art is now in the app**: the pixels of the three pictures are in every frame of those buddies. `docs/AI_DISCLOSURE.md`, Help > About (`app/labels.gd`), the README, `docs/STEAM.md` and the suggested answer for Steam's content survey say so. Scarecrow and Jester are unchanged: they still only follow reference pictures that are not in the app.

#### Also in here

- `characters/_chibi/` (the kit the first Lark and Rowan were drawn with) is removed, since nothing uses it, and with it the check that the library skips that folder (the same is checked for `_templates`).
- `docs/MAKING_CHARACTERS.md` describes both ways of making a buddy with a script: drawn from shapes, or from one picture as a puppet.
- `docs/pebble.png`, `docs/lark.png`, `docs/rowan.png`, `docs/tutorial.mp4` and `docs/buddies.gif` are made again.
- `CHANGELOG.md` has the details, with a note on the earlier "five buddies redrawn" section.

#### Known weak spots

One picture has one view and no knees or elbows: limbs move stiffly, sitting is the weakest pose of all three, Rowan's back view in Whirlwind is a plain painted hood and cape, and Pebble's Belly Slide is the front view tipped over.

#### Checked

On the tip of this branch, in a clean checkout with Godot 4.8 RC 1:

- `godot --headless -s tests/run_tests.gd`: 495 passed, 0 failed
- `tests/desktop/desktop_tour.gd`: 53 passed, nothing left behind, no script errors
- `ROUNDS=3 tests/desktop/quit_check.sh`: 3 of 3 rounds closed by themselves
- `tests/desktop/command_line_check.sh`: 43 passed
- All three packs rebuilt from their scripts give byte-identical files (32 of 32), twice.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB

---

<a id="pr-14"></a>
### #14: Pebble, Scarecrow, Jester, Lark and Rowan redrawn from new reference pictures

Merged 2026-11-28 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/14

Five buddies get new, more stylish looks, each following a reference picture supplied by the author, and **every one of their animations is redrawn** (49 clips). Only assets, the scripts that draw them, and docs change: no app code.

#### The buddies
- **Pebble**: slate blue-grey with feather strokes, a tuft of three feathers, very large glossy eyes with lashes, a chunky brick-red knitted scarf fastened with a stitched button and ending in tassels, clawed orange feet.
- **Scarecrow**: more than half of him is head and hat. A big round burlap sack with sewn seams, crossed-thread button eyes, an orange nose and a stitched smile; a huge battered straw hat with a patch, a green band, a sunflower and his crow; an orange plaid shirt with blue patches, short jeans, chunky boots.
- **Jester**: a big head on a short body; a hood red on one side and yellow on the other with three floppy points (a tall purple one on top) and golden bells, a studded purple band, green eyes and a painted purple diamond, a white petal ruff, a harlequin tunic. His marotte is now a stick topped with a striped ball, with no face of its own, so in Banana Slip it lands on his head and jingles at him.
- **Lark** (a new character): deep brown skin, amber eyes and a wide grin, thick black locs with gold cuffs under a silver headband, a teal cloak trimmed in gold with tassels, a sash hung with charms, patterned trousers and a honey-gold lute. The locs, cloak, tassels, earrings and charms swing and settle.
- **Rowan** (a new character): a wine-red hood over navy hair, amber eyes and a grin, a wine tunic under a dark jerkin with crossed straps, a belt with a pouch, a long black cape, and a broad sword held high. Sword swings have a wind-up, a trail and a follow-through.

#### What stays the same
Each pack keeps its contract: name, `height`, clip keys, dance names and order, frame counts and per-frame durations, and file names. No test or app code had to change, and players' settings and saved moves carry over.

#### Side effects
- The five packs take 36 MB on disk together, up from 27 MB: knit, burlap, plaid and locs compress less than flat colour. Memory in use is the same or a little lower.
- Rowan stands about an eighth bigger on screen than the old Rowan, whose height counted his hair's cowlick.
- Lark's and Rowan's scripts can now draw their own README pictures (`python3 make_frames.py --showcase`) without Godot, as the other picture buddies' scripts do.

#### AI disclosure
The five reference pictures were **made with an AI image generator** (confirmed by the author). `docs/AI_DISCLOSURE.md` now says an AI image generator had a part in those five designs, and that it made no picture, frame or animation in the app: the scripts draw them all from shapes, and the reference pictures are not in the app or the repository. The suggested answer for Steam's content survey says the same, as do the README, the About page text, `docs/STEAM.md`, `docs/MAKING_CHARACTERS.md` and each buddy's own README. The old sentence "no outside picture was a starting point" is gone.

#### Docs and media
README descriptions and pose sheets (`docs/<id>.png`) for all five, the changelog, and the video tour (`docs/tutorial.mp4`) and README GIF (`docs/buddies.gif`), both recorded again in the real app.

#### Checked (locally, Godot 4.8 RC 1)
- `tests/run_tests.gd`: 496 passed.
- Desktop tour 53/53, command-line check 43/43 (it runs `--check-character` on every buddy), quit check 3/3.
- Each buddy reviewed by eye from its pose sheet and in the recorded video; each script's full rebuild is deterministic (same files twice).

#### Not in this PR
The performance work from the release-readiness branch (`claude/eloquent-davinci-811nk8`) is not merged here. A test merge was clean, but one of that branch's collision checks (`_check_throws_over_heads`, which throws a mate over Rowan) fails with the wider new Rowan; that session has been told and is still working.

---
_Generated by [Claude Code](https://claude.ai/code)_

---

<a id="pr-11"></a>
### #11: Use Godot's Dummy audio driver while the app has no sound

Merged 2026-11-28 from `claude/jolly-clarke-5nsy49` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/11

#### Summary

Buddy Studio Desktop plays no sound, but Godot still opened the system's sound output and ran a mixing thread all day. This PR sets the project's audio driver to Godot's **Dummy** driver on computers (`audio/driver/driver="Dummy"` in `project.godot`). **Phones keep their own driver** (`audio/driver/driver.android="Android"`, see below). It also adds a check so that a sound added in a future release can't ship silent because of this setting.

The branch has the latest `main` merged in: Godot 4.8 RC 1, GodotSteam and the new achievements. There were two conflicts:
- `tests/run_tests.gd`, where both sides added a test call; both calls are kept.
- The CHANGELOG, where both sides added sections at the top; all are kept, with this PR's first.

- **Nothing needs audio.** No script or scene outside `tests/`, add-on or native code uses `AudioStream*` or `AudioServer`, and there are no sound files. `docs/tutorial.mp4` has a video track only (`render_video.sh` encodes with `-an`). Godot's Movie Maker uses the Dummy driver anyway, and a 3-second test recording made with the new setting came out fine.
- **Why the default driver costs CPU:** the PulseAudio driver thread sleeps 1 ms whenever it has nothing to write, which makes about 890 wake-ups a second. In 4.8 RC 1 that is unchanged, and WASAPI on Windows has the same loop. 4.8's new idle sleep (GH-117162) exists only in the macOS driver.

#### Android: why phones keep their own driver

With Dummy, CI's "Android (build, then try it on an emulated phone)" job failed in both runs of this PR (runs 49 and 50, at `b729dac` and `1977172`), at the same step:

- The app logged its room, then answered none of the test's taps.
- Meanwhile Android kept reporting "Process system isn't responding".

The same job passed on `main` (`134d340`), and on another branch run at the same time. The APK differs from main's only in `audio/driver/driver`. With the Android override (`5a8c250`) the job **passed**, so Dummy on Android was the cause. How it stalls the emulated phone is not known yet, and I couldn't run an emulator here (no KVM).

Android's driver (OpenSL ES) is woken by the phone's own buffer callbacks, 1024 frames at a time (about 45 a second), not by a 1 ms polling loop, so there was little to save there. Two checks back the override up:
- A platform override of this setting takes effect at start-up; I tried it with `.linuxbsd` in a scratch project.
- Computers still get Dummy with the override in place.

#### Measurements

Settings: `tools/benchmark.gd` with `BENCH=app BENCH_STILL=1`, 150 s per run, the two drivers taking turns, on Linux with 4 vCPUs and software drawing (llvmpipe). A PulseAudio server with a silent output stood in for a desktop's sound server. Without one, as in CI, the default driver already falls back to Dummy, so measuring there would compare Dummy with Dummy.

**Godot 4.8 RC 1, this branch, two runs of each.** "Before" is forced with `--audio-driver PulseAudio`, which is what main's setting picks on Linux. "Dummy" is the project setting as it ships.

| | Before (PulseAudio) | Dummy |
|---|---|---|
| 1 mate, the benchmark's CPU line | 16%, 18% | 14%, 14% |
| 4 mates, the benchmark's CPU line | 68%, 69% | 67%, 67% |
| The audio thread on its own | 2.7–3.1%, about 886 wake-ups/s | 0.02–0.04%, 11 wake-ups/s |
| The PulseAudio server | 1.3–1.5% | 0% |

- Every Dummy run is below every PulseAudio run.
- All runs drew at the same frame rate: 30 frames a second for 1 mate and 30.4 for 4 mates.
- Every PulseAudio run had the app's sound stream open, and no Dummy run did.

**Godot 4.7.2, before the merge, three runs of each:**
- 1 mate: 17%, 17%, 17% before against 15%, 15%, 14% with Dummy.
- 4 mates: 78%, 76%, 68% against 72%, 69%, 75%. The frame rate varied from 30.4 to 35.8 there; taking it into account, the driver accounted for about 2.2 points.
- The audio thread took 2.5–2.9% before. Leaving it out, the rest of the process cost the same per frame under both drivers.

#### When a sound is added

Under Dummy nothing is heard, in the game or in the editor, so the setting has to be undone the day the app gets a sound.

- **A new "Sound" check in `tests/run_tests.gd`.** It passes only if the driver is `Dummy` exactly while nothing plays sound. "Plays sound" means a `.ogg`, `.wav` or `.mp3` file under `res://`, or a script or scene that uses `AudioStream*` or `AudioServer` outside a comment. Hidden folders and `tests/` are skipped.
  - Adding a sound fails the check, naming the files, until `audio/driver/driver` is set back to its default.
  - While nothing plays, the check also stops the driver from drifting back to the costly default.
  - I tried all four combinations, and a comment that names `AudioStreamPlayer` is ignored.
- **Docs.** `docs/EXTENDING.md` ("Where to make a change", the *play a sound* row) and `docs/CUSTOMIZING.md` say to set the driver back first (Project Settings > Audio > Driver, with Advanced Settings on). The CHANGELOG and the README mention it too.
- **Keeping the saving if sounds come as an option.** Setting the driver back brings the cost back for everyone. If sounds are a switch that is off by default, people who leave it off can keep the saving. Godot picks the driver only at start-up, but `application/config/project_settings_override` can name a file in `user://`, and an `[audio] driver/driver=...` entry in that file switches the driver from the next start. I tried this in a scratch project: Dummy without the file, PulseAudio with it. It is not built in this PR.

#### Checks (Godot 4.8 RC 1, on the latest merge)

- `godot --headless -s tests/run_tests.gd`: 496 passed, 0 failed (main's 495 plus the new check).
- Desktop tour under Xvfb: 53 passed, 0 failed, nothing left behind at exit.
- `ROUNDS=3 tests/desktop/quit_check.sh`: 3 of 3 rounds closed by themselves.
- `tests/desktop/command_line_check.sh`: 43 passed, 0 failed.
- CI on `5a8c250`: every job green, including the Android try-out.
- No ALSA errors at start-up any more, with or without a sound server.

#### Not tested

Windows, macOS and the web build were exported but not run. From reading Godot's source:

- WASAPI on Windows keeps its 1 ms loop in 4.8.
- On macOS, 4.8 already lets the output sleep after a while with nothing playing (main's CHANGELOG lists it under "Free with 4.8"). With Dummy it is never opened at all.
- In the web build, which is made without threads, the Dummy driver's thread never starts, so the driver does nothing.

Given what happened on Android, it would be worth starting the Windows and macOS builds once by hand before a release.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gNAqBEykrghNEA8VWV

---

<a id="pr-13"></a>
### #13: Achievements: four long-term goals, Steam progress bars, Old Friends visible

Merged 2026-11-28 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/13

Small, data-only improvements to the achievements for a buddy that stays on the desktop for weeks. No new tracking code: every new achievement uses a counter the app already keeps.

#### Changes
- **Four long-term achievements** (23 in all), added at the end of `config/achievements.json` so the generated icons of the existing ones don't change:
  - **The Whole Gang**: meet 10 different characters.
  - **Showstopper**: see 15 dances that belong to a character. The 10 bundled buddies have 34, counting each one's plain dance.
  - **Party Animal**: start 25 dance parties.
  - **A Week Together**: 168 hours together. Like the other time achievements, this only counts while the mates aren't stepped aside for a full-screen game.
- **Progress bars on Steam**: `moves_seen`, `own_dances`, `characters_seen` and `parties` are now Steam stats too, so Steam can show "7 / 15" under Full Repertoire, Meet the Gang / The Whole Gang, Signature Moves / Showstopper and Party Starter / Party Animal. `docs/STEAM.md` says how to link each one in Steamworks.
- **Old Friends** (24 hours) is no longer hidden: a long goal is better seen. No achievement is hidden now, so the help page no longer promises secret ones.
- **Fix (`Achievements.saw`)**: a count of different things (moves seen, characters met...) taken from Steam, from another computer, is never lowered by the next new one seen on this computer. This mattered once those counters became Steam stats.
- **Icons**: the four new 256×256 icons come from `tools/steam/make_achievement_icons.gd`, in the same style as the rest. The existing 19 are left as they were.
- **docs/STEAM.md**: the four new rows and the eight stats, plus a launch-day note to seed the Workshop with a few buddies, or nobody can earn **Adopted**.

#### Checked
- `tests/run_tests.gd`: **495 passed** locally on Godot 4.8 RC 1. That includes new checks that The Whole Gang and Showstopper can be earned with the buddies that ship (10 characters, 34 dances of their own), and that a count taken from Steam is never lowered.
- GitHub Actions is currently unavailable, so this was merged on the local checks, as agreed. Nothing here touches the desktop tour, command-line or quit checks; none of them refer to achievements.

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

<a id="pr-12"></a>
### #12: Steamworks: GodotSteam 4.24 in the project, and releasing on Steam without an API key

Merged 2026-11-28 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/12

Adds the Steamworks library the app's Steam code was written for, and makes releasing on Steam straightforward, by hand or from the automatic build. Steam stays off until a Steam App ID is set, so nothing changes for anyone running the app today.

#### GodotSteam 4.24 (Steamworks SDK 1.65)
- `addons/godotsteam/`: GodotSteam GDExtension 4.24 (MIT), with Valve's Steam API libraries, for **Windows x86_64, Linux x86_64 and macOS** (universal). That's 31 MB instead of the full 97: Android and Web don't have Steam, the app has no 32-bit or ARM Linux builds, and GodotSteam's editor "updater" plug-in (which checks online for new versions) is left out.
- `tools/steam/get_godotsteam.sh` fetches exactly this version from GodotSteam's releases on **Codeberg** (its GitHub releases are gone; the GitHub repo was archived in November 2026), checks the download's SHA-256 (`d4358888…debbf7`), and keeps only those platforms. Change `VERSION` and `SHA256` there to update.
- The achievements, stats, rich presence and Workshop code already in `app/steam.gd` now has a real Steam to talk to. Two fixes found by running it against the real add-on:
  - It asked GodotSteam for the App ID *before* Steam had started, which GodotSteam 4.24 reports as an engine `ERROR` (it would have shown in players' logs on every start). Now the start-up call's own answer (`steamInitEx` status 0) decides.
  - GodotSteam's "embed callbacks" project setting moved to `steam/initialization/processes/`. The app reads both places, and always runs Steam's callbacks itself when it started Steam itself.

#### Checks
- **`tests/run_tests.gd` (493 checks)**: a new check scans `app/steam.gd` for every GodotSteam method it calls (22) and signal it listens to (4), and confirms the real add-on has each one, taking the number of arguments the app passes. The app calls GodotSteam by name and quietly does without anything missing, so without this check a method renamed in a future GodotSteam would only show up as a Steam feature that silently does nothing. Another check confirms the libraries for all three platforms are present.
- **`tests/check_native.gd`** (CI, on a real Windows machine) now also loads GodotSteam: `GodotSteam loaded: true`, `OK`.
- **Exports**: Windows and Linux get `libgodotsteam…` and `steam_api64.dll` / `libsteam_api.so` next to the program; macOS gets them in `Contents/Frameworks`. The exported Linux build runs; given an App ID with Steam not running, it says "Steam could not be started (…)" and carries on.
- **Locally on Godot 4.8 RC 1**: desktop tour 53/53, command line 43/43, quit check 3/3.
- **CI on `b352fef`** ([run 46097900563](https://github.com/FriendlyUser/deskpet_godot/actions/runs/46097900563)): all green. The Android emulator test failed once because Android's own system process stopped responding ("Process system isn't responding"), which has happened in this project before; the app itself was running. It passed on its one re-run. The Android export leaves `addons/godotsteam` out.
- **Not testable here**: talking to a real Steam account (that needs your App ID with Steam running; `docs/STEAM.md` has the checklist).

#### Releasing: no API key needed
Per Valve's [Uploading to Steam](https://partner.steamgames.com/doc/sdk/uploading), SteamPipe logs in as a **build account**: a Steam account given only "Edit App Metadata" and "Publish App Changes To Steam". Steam Guard asks for a code once per computer, and the login is then kept in steamcmd's `config/config.vdf`. The default branch can only be set live by hand, in Steamworks. Steamworks Web API publisher keys aren't involved; they're for a game's own servers and must never ship in a game.

- **`docs/STEAM.md`, Step 4** is rewritten around this: what to get from [Steamworks downloads](https://partner.steamgames.com/downloads/list) (only the SDK's `tools/ContentBuilder`, the uploader), and the manual and automatic routes step by step.
- **`steam/upload.sh`** finds steamcmd in `STEAMCMD`, on the PATH, or in the Steamworks SDK unzipped into `steam/sdk/` (git-ignored: only Valve's runtime libraries may be shipped, and GodotSteam has those). `--login` logs the build account in once and prints the `gh secret set` commands for `STEAM_USERNAME` and `STEAM_CONFIG_VDF`. Tested with a stand-in steamcmd (`--login`, a `PREVIEW=1` upload, the default branch refused, no steamcmd found); a real upload needs your account.
- **CI**: the Steam upload job (version tags only, when the `STEAM_APP_ID` variable is set) now runs in a GitHub environment named `steam`. The two secrets can be kept there instead of at repository level, and adding yourself under *Required reviewers* makes every upload wait for your approval. New optional variables `STEAM_DEPOT_WINDOWS` / `_LINUX` / `_MACOS` are passed to `game-ci/steam-deploy` as `depotNId` when the depots aren't App ID + 1, 2, 3 (an empty variable falls back to that default, which I checked in the action's code).

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

<a id="pr-8"></a>
### #8: Godot 4.8 (RC 1): upgrade from 4.7.2, and use what 4.8 adds

Merged 2026-11-28 from `claude/godot-4.8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/8

Moves Buddy Studio Desktop from Godot 4.7.2 to **Godot 4.8 RC 1** ahead of the stable release, and uses what 4.8 adds where it helps this app. When 4.8 goes stable, the only change needed is `GODOT_STATUS: "rc1"` → `"stable"` (and the patch number in `GODOT_VERSION` if there is one) in `.github/workflows/build.yml`.

> This branch also contains the quit-hang fix from `claude/exciting-ritchie-w8ufe7` (commits c29bcbb and 1ac4264), merged in so that 4.8 is tested with it. That fix is for 4.7.2 too, and should reach `main` on its own; once it does, it drops out of this PR's diff.

#### The upgrade
- `project.godot`: `config/features` now says 4.8. `icon.svg.import` gains 4.8's two new import options; 4.8's import rewrote the file itself.
- **CI**:
  - `GODOT_VERSION: "4.8"`, `GODOT_STATUS: "rc1"`.
  - The setup action and the Windows check now download from `godotengine/godot-builds`. That repo has every pre-release and every stable release; `godotengine/godot` only has stable ones, so the old URLs could not fetch an RC.
- **CI fix that 4.8 exposed**: the Android step named the editor settings file with `${GODOT_VERSION%.*}`. That gives `4.7` for `4.7.2`, but `4` for `4.8`, so the Android export would have lost its SDK paths. It now takes the first two parts of the version.
- Docs: the README, `EXTENDING.md`, `STEAM.md` and the DesktopWatch README say 4.8. The changelog has a 4.8 section.
- No code had to change for the upgrade itself. Every script parses on 4.8, and none of 4.8's breaking changes apply here. The DesktopWatch GDExtension built for 4.7 (`compatibility_minimum = "4.7"`) loads in 4.8 as it is.

#### What 4.8 adds, used here
- **Searches forgive typos** (`FuzzySearch`). When a search on Buddy Studio's Help or Labels tab finds nothing, it shows what is closest instead and says so: *Nothing has "dnace". Showing "dance".*
- **A game played with a gamepad leaves the mates alone** (`input_devices/joypads/ignore_joypad_on_unfocused_application`, [GH-120399](https://github.com/godotengine/godot/pull/120399)). Godot turns this on by itself only in *new* projects, so it is set here. In the Steam Deck's gaming mode the app has the focus, so its controls work as before.
- **Long captions shrink instead of being cut off** (`Label.resize_font_to_fit`). Buddy Studio's form captions have a fixed width and used to be clipped. Now a caption that is too long (renamed or translated on the Labels tab, say) gets smaller text, down to 11 px, before any of it is cut off. The same goes for the narrow (phone) Studio's title and the status line. Text that fits keeps its size. Two things that are not obvious from the API: fitting goes by the label's height as well as its width, so each label gets one normal line of height; and the fitted size only exists once the label is drawn.

#### What 4.8 gives for free
| | 4.7.2 | 4.8 RC 1 | |
|---|---|---|---|
| Brain, per mate per frame (GDScript) | 27 µs | 15 µs | **−45%** ([GH-122596](https://github.com/godotengine/godot/pull/122596), property access 1.6×) |
| Drawing scripts, all buddies | 1480 µs | 1358 µs | −8% |
| Loading every clip, all buddies | 5150 ms | 5103 ms | same |
| GIF write / read (medians) | – | – | within ±2% |
| Whole app, 4 mates going about: CPU, fps | 80%, 55 | 80%, 54 | same |
| Exported Linux build, memory (1 mate) | 374 MB | 369 MB | same |

Measured with `tools/benchmark.gd`, same project and machine, alternating engines. Whole-app CPU doesn't move because most of a frame is the graphics driver drawing the windows (software GL here). Run through the *editor* binary, 4.8 used 50–100 MB more; that is the editor build, not the game.

Also free, not measurable here:
- **Windows:** very fast mice (1000 Hz and up) no longer cause stutter or CPU spikes while the mouse moves over the mates ([GH-109639](https://github.com/godotengine/godot/pull/109639)). It is on by default.
- **macOS:** the sound system sleeps when nothing plays ([GH-117162](https://github.com/godotengine/godot/pull/117162)). The app plays no sound at all, so this saves power for as long as it runs.

#### Looked at, and not used
- **Alpha-coverage mipmaps** (`Image.generate_mipmaps(…, preserve_alpha_test_coverage)`). I tried them on every buddy and drew the buddies at mate sizes (150, 100, 64 and 44 px) on a light and a dark desktop. They came out faded: Kori's ice turns ghostly, and Ember and the Jester go pale, worst on a dark desktop. The option is meant for cut-out (alpha-tested) textures, and these drawings are see-through (alpha-blended). They also take **60–150× as long** to make (12–25 ms a frame instead of 0.1–0.4 ms), which would slow every animation's loading. The usual mipmaps stay.
- **Desktop notifications** ([GH-121711](https://github.com/godotengine/godot/pull/121711), Windows only): the mates already announce things themselves, on every system.
- **Taskbar progress** ([GH-121505](https://github.com/godotengine/godot/pull/121505)): it shows progress for the Godot editor's own dialogs, not for a project's.
- **Physics and 3D** (non-allocating raycasts, Trail3D, decals, contact shadows, AO, texture streaming, bones, compositor): the app uses none of them.
- **AnimationNodeObservers, Makima interpolation**: these are for AnimationTree and animation tracks. The mates are moved by their own brain, from picture sheets.
- **Pseudolocalization**: it works on Godot's translations, but the app's words come from its own labels (`config/labels.json`).
- **Theme sounds** (the app has no sounds), **.NET 10** (all GDScript), **per-architecture macOS exports** (the Mac build stays universal), **editor features** such as git diffs.
- `RichTextLabel` also gets `resize_font_to_fit` in 4.8. The help pages are long and scroll, so it is not wanted there.

#### Checked on 4.8 RC 1
- `tests/run_tests.gd`: **492 passed**, 9 of them for the 4.8 additions above.
- Desktop tour: 53 passed. Command-line check: 43 passed. Quit check (`tests/desktop/quit_check.sh`): 5 of 5 rounds closed by themselves, within a second.
- The soak the quit hang was seen in (`BENCH=app BENCH_MATES=4 BENCH_SOAK=1 BENCH_SECONDS=180`, two at once): 4 of 4 runs exited 0 s after printing their results. (Before the fix this hung now and then, on 4.8 as on 4.7.2.)
- Exports (from before): Windows (with the DesktopWatch DLL), Linux (with the .so), macOS (universal: arm64 + x86_64) and Web. The exported Linux build runs and quits cleanly.
- CI on this branch is green: the tests, the tour, the quit check and the command-line check, every export, the Android build on an emulated phone, and DesktopWatch loading in 4.8 on a Windows runner.

#### Caveats
- 4.8 is a release candidate. Keep this open until 4.8 is stable, or merge it now to try RC builds in the wild. (The launch risk analysis recommended shipping Early Access on 4.7.2.)
- Anyone opening the project needs 4.8 RC 1 or later. 4.7 will warn that the project was made with a newer version.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB

---

<a id="pr-9"></a>
### #9: Scarecrow and Jester: two new buddies, and a video tour of all ten

Merged 2026-11-27 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/9

Two new original buddies, **Scarecrow** and **Jester**. The video tour and the README's dancing picture were remade after they were added, as asked, so both now show all ten buddies.

**Godot version: unchanged.** This PR is on Godot 4.7.2 stable, like main: `project.godot` says 4.7, and CI uses `GODOT_VERSION: "4.7.2"` / `GODOT_STATUS: "stable"`. Nothing under `.github/`, `addons/`, `project.godot` or the import files changes. The Godot 4.8 upgrade is separate, in https://github.com/FriendlyUser/deskpet_godot/pull/8, and this branch contains none of it.

#### The buddies

Both are drawn entirely by scripts (`characters/<id>/_source/make_frames.py`) with `tools/chibi_art.py`, like Sherlock, Dracula and Pebble. No image was traced or used as a starting point, and rebuilding gives byte-identical files.

![Scarecrow](https://raw.githubusercontent.com/FriendlyUser/deskpet_godot/claude/exciting-ritchie-w8ufe7/docs/scarecrow.png)

**Scarecrow** has a burlap-sack head with odd button eyes and a stitched smile. He wears a floppy straw hat with a sunflower, a patched flannel shirt and roped jeans, with straw poking out at every cuff, and a little crow rides on his hat.
- Clips: idle (the crow hops about, a straw slips out and gets tucked back), walk, sit (on a hay bale, with the crow on his hand), sleep, drag, fall.
- Dances: **Hay Shake** on every built-in move, plus his own **Hoedown**, **Straw Storm** (windmill arms until his stuffing bursts out, and he stuffs it back in) and **Harvest Moon** (10 s, waltzing with a glowing pumpkin under a big moon).
- Size: 137.7 MB with every clip loaded, 6.2 MB on disk.

![Jester](https://raw.githubusercontent.com/FriendlyUser/deskpet_godot/claude/exciting-ritchie-w8ufe7/docs/jester.png)

**Jester** wears red and sunflower yellow, one colour on each side. He has a three-pointed hood with golden bells, a ruff, a diamond tunic, curled violet shoes, and a marotte (a jester's head on a stick) that talks back.
- Clips: idle, walk, sit (a puppet show), sleep, drag, fall.
- Dances: **Jingle Jig** on every built-in move, plus his own **Juggling Act**, **Cartwheels** and **Banana Slip** (10 s).
- Size: 141.3 MB loaded, 4.4 MB on disk.

#### Docs
- README: their pictures and sections, "ten buddies", the folder list, and the AI and credits paragraphs.
- `CHANGELOG.md`, `docs/AI_DISCLOSURE.md`, `docs/MAKING_CHARACTERS.md`, the About page (`app/labels.gd`, `config/labels.json`), the getting-started help, and the drawing kit's docstring.

#### Video (done after the buddies were in)
- `tools/tutorial/tutorial_video.gd` shows the first five buddies dancing in step, then the other five: first in step, then each in a dance of its own. The captions name all ten, and the tour is now 81 s (was 75).
- `tools/tutorial/render_video.sh` now also makes `docs/buddies.gif`, the README's top picture, from the same recording.
- The recording tool no longer leaks a SteamService node at exit.

#### Checks
- `tests/run_tests.gd`: **472 passed** (26 more: 8 for each buddy, and each lives a simulated minute and a half).
- Command-line check: **43 passed** (`--check-character` for both).
- Desktop tour: **53 passed** (the mate turns into each).
- `--check-character` reports "Everything looks good" for both.
- CI on this exact head (21712e8, a manual run): every job green, including the Android emulator test.

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

<a id="pr-7"></a>
### #7: Lighter on the computer and checked end to end, with the Steam preparation (#5) merged in

Merged 2026-11-27 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/7

This branch has the performance and pre-launch verification work, and it also contains every commit of https://github.com/FriendlyUser/deskpet_godot/pull/5 (Steam preparation, up to and including 3954e34 "Sprig leaves Buddy Studio Desktop"). Merging this one merges #5 too, with the conflicts already resolved.

#### How the merge was resolved
- **Four files conflicted as text**: `.github/workflows/build.yml`, `export_presets.cfg`, `README.md` and `CHANGELOG.md`. In each, both sides were kept: the desktop-tour and command-line steps sit next to #5's `native` and `windows-check` jobs, every export preset has #5's filters and also leaves out `tools/benchmark.gd`, and the changelog has this branch's section followed by #5's.
- **Both branches added a frame-rate limiter.** #5's governor (`BuddyDesktopApp.choose_frame_rate`: the Smoothness cap while a mate moves, 30 while resting, 15 asleep, 5 hidden, at most 30 on battery) is kept. This branch's own version (`quiet_fps`, `MateBrain.is_lively`, `MateStage.wants_full_speed`) is removed, along with its tests and docs. The desktop tour now checks #5's governor instead.
- **Sprig left the app in #5.** The command-line check now checks Lark and Rowan instead of him, and the changelog's loading example uses Dracula.

#### What this branch adds on top of #5
- All mates share one reading of the screen sizes, refreshed once a second, instead of every mate asking the window system every frame.
- Faster drawing: about 40% less time for Remix and 35% less for the shadow and effects, with exactly the same triangles as before (a test checks this).
- Animations load on several threads, about twice as fast. GIFs write about 2.5 times as fast and read about 1.5 times as fast.
- Fixed: a mate whose menu had been opened was never freed, which leaked objects at exit.
- Fixed: `--import-inbox` skipped a file that had only just arrived in the inbox.
- Fixed (6303b90): double-clicking a dancing mate to stop it failed about one time in four. The window slides along with the dance, and the window system compares the two presses inside the window, so double-clicks are now also detected by screen position. The clickable area also covers where a moving mate was over the last 0.6 s, so a click doesn't fall through to the window behind it. 80 of 80 double-clicks now stop the dance (9 of 12 before).
- New checks: a desktop tour (`tests/desktop/desktop_tour.gd`, 51 checks) drives the real app with a real mouse under Xvfb and removes everything it added; a command-line check (`tests/desktop/command_line_check.sh`, 41 checks) runs every option. Both now run in CI.
- New tool: `tools/benchmark.gd` measures loading, drawing, GIFs, the whole app and memory over time.

#### Checked on the merged code
- `tests/run_tests.gd`: 446 passed, 0 failed (#5 has 436).
- Desktop tour: 51 passed, 0 failed, three runs in a row. Nothing leaked at exit, no script errors.
- Command-line check: 41 passed, 0 failed.
- CI on 6303b90: every job green, including the Android emulator test and both native-library jobs. Earlier Android failures (also seen on #5's own head) were the emulator's system process hanging. They didn't recur.
- Measured with the whole app, 15 s per run, Linux drawing in software:

| Mates | Before | Now |
|---|---|---|
| 1, going about | 19% of a core | 15% |
| 1, standing still | – | 11% |
| 4, going about | 111% | 83% |
| 4, dancing | 133% | 105% |

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB

---

<a id="pr-5"></a>
### #5: Prepare for Steam: Steam features, desktop polish, two new buddies

Merged 2026-11-27 from `claude/eloquent-davinci-811nk8` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/5

#### Summary

Gets Buddy Studio Desktop ready for a Steam release. It adds optional Steam integration, the desktop behaviour players expect from a pet (stepping aside for full-screen games, real click-through, sharp on every monitor, light on the CPU), a small native helper for what Godot can't ask the OS, license and AI disclosures, and **two new original buddies, Lark the bard and Rowan the swordsman**, drawn with full lighting and detail. `main` is merged in (Sherlock, Dracula, Pebble, the review fixes), and **Sprig is removed** from this app: he is fan art, so he can't be sold. He stays in DeskDancer. 8 commits; 436 automatic checks pass, and every CI job is green, including the native library loading in Godot's Windows build on a Windows runner.

#### What's in it

**Steam (optional).** Steam is off unless the GodotSteam add-on is installed and `steam_app_id` is set, so itch.io, Android and web builds are unchanged.
- 19 achievements, which also work without Steam. They're listed on the Settings page and announced above the mate.
- Steam stats, rich presence, and restarting through Steam when the game is started some other way.
- Steam Workshop: subscribed buddies appear read-only; Buddy Studio can share and update the player's own buddies.
- SteamPipe: `steam/upload.sh`, plus a CI job that uploads tagged builds to a **beta** branch once `STEAM_APP_ID` and the secrets are set. Only those builds carry the App ID. It ships every buddy, unless the optional repository variable `STEAM_CHARACTERS` names the ones to ship.
- `docs/STEAM.md` is the release checklist: Steamworks setup, Steam Cloud paths, store page, content survey, which buddies ship, what to test.

**Desktop behaviour**
- **Full-screen pause:** mates on a screen with a full-screen game or video step aside and come back when it closes. Maximised windows don't count.
- **Click-through** now polls the cursor (no mouse hooks). On Windows, a small hole in the window region follows the pointer, so sparkles and shadows are no longer clipped. **Ghost mode** ("Let every click through") is in the menu and tray.
- **Per-screen scaling** for Buddy Studio, dialogs and menus (previously tiny at 150% or on Retina Macs), plus an **Interface size** setting.
- **Frame-rate governor:** 60 fps while moving, 30 resting, 15 asleep, 5 while hidden, at most 30 on battery.
- Tray icon, opt-in start at login, Steam Deck gaming-mode fallback.

**DesktopWatch GDExtension** (`native/desktop_watch`; binaries committed in `addons/desktop_watch/bin`)
- Polls only, with read-only calls: `GetForegroundWindow`, `GetWindowRect`, `MonitorFromWindow` on Windows, and `_NET_ACTIVE_WINDOW` / `_NET_WM_STATE_FULLSCREEN` on X11. No hooks, no DLL injection, no reading other processes, so there is nothing for anti-cheat software to flag.
- On Windows it makes the app per-monitor DPI aware before Godot creates its windows (Godot 4.7 is only "system" aware, which blurs windows on a second monitor with a different scale). Opt out with the project setting `desktop_watch/per_monitor_dpi = false`.
- The Linux library is built with Zig for glibc 2.28, exports only its entry point, and is linked `-z nodelete`, which fixed a crash on exit. CI enforces both, building Linux and Windows in parallel jobs.

**Buddies**
- **Lark the bard:** a copper bob and braid, freckles, a teal cap with an embroidered gold band, a jewelled brooch and two feathers, lace at her throat, slashed puffed sleeves, a gold-trimmed laced bodice, a pleated plum skirt over a lace petticoat, striped stockings, laced boots, and a detailed honey-coloured lute that she plays. 10 clips; dances Strum Along, Ballad, Jig and Grand Finale.
- **Rowan the swordsman:** layered spiky chestnut hair, a fringed crimson scarf, a polished riveted breastplate with a rowan leaf on it, hip plates, a three-plate shoulder guard, strapped bracers, and an arming sword with a sapphire in its curled gold cross-guard. 9 clips; dances Sword Swing, Whirlwind and Knight's Salute.
- `characters/_chibi/chibi.py`, the drawing kit they share, lights every part the same way: hue-shifted shadows and warm lights, a gradient, two soft-edged bands of shadow, a cool rim light, coloured outlines, shadows cast from part to part, hair shine, and an outline round the whole figure.
- Lark and Rowan are original characters drawn entirely by scripts from shapes: no image was traced, copied or used as a starting point. They take the roles DeskDancer's Lyra and Sprig have there.
- **Sprig is removed** (`characters/sprig`, `docs/sprig.png`, and every mention). Choosing buddies per build, the character packs and the DeskDancer converter all stay. The app now ships eight buddies: Remix, Kori, Ember, Pebble, Sherlock, Dracula, Lark and Rowan.

**Disclosures**
- `THIRD_PARTY_NOTICES.txt` lists the open-source licenses (Godot and its libraries, godot-cpp, the MinGW-w64 and GCC runtimes). It is shipped next to the program in every desktop package and Steam depot, and also shown as Help > Open-source licenses.
- `docs/AI_DISCLOSURE.md`, a "Made with AI" section on the About page, and a README section. Most of the project was written by Claude, including the scripts that draw Kori, Ember, Pebble, Sherlock, Dracula, Lark and Rowan. No AI image or sound generator made any of the bundled art. Includes suggested answers for Steam's content survey.

**Merged with `main`.** Ten files conflicted; both sides are kept in all of them.

#### Testing

- CI on the final commit: Tests, the native library loading on Windows, both native build checks, all five exports, the Android build tried on an emulated phone, and the character packs all pass.
- 436/436 checks pass locally after the merge and Sprig's removal. The app starts with no script errors as the default buddy, as Lark and as Rowan.
- On a real X11 desktop (Xvfb + Openbox), before the merge: a full-screen window is detected, and the mate steps aside and comes back to the same spot.
- Every Lark and Rowan clip was rebuilt and looked over frame by frame.

**Still to check on real hardware**
- On a Windows PC: per-monitor DPI with two monitors at different scales, click-through, and the full-screen pause with an actual game. The list is in `docs/STEAM.md` under "Things to test".
- Steam features with the real GodotSteam add-on and an App ID (tested against a stand-in with GodotSteam's method names).

#### Not in this PR (needed before release)
Steamworks App ID and the GodotSteam add-on; store art and trailer; replacing the `com.example.buddystudiodesktop` IDs; deciding whether Steam builds keep the AI-keys feature (`STEAM_ALLOW_API_KEYS`); a version bump (still 1.5.0).

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gR3EcKsNNiHHXxjy1w

---

<a id="pr-6"></a>
### #6: Pebble: a round little penguin buddy

Merged 2026-11-27 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/6

One commit (0828ed0) on top of `main` (ef7c687, which this branch already contains, so the merge has no conflicts).

#### Pebble
An original character, drawn entirely by `characters/pebble/_source/make_frames.py` with `tools/chibi_art.py`. It is a round, plump periwinkle penguin with big glossy eyes in a heart-shaped white face, a tuft of three feathers, a knitted coral scarf whose tails swing on a spring, and a smooth pebble it treasures.

- **Clips:**
  - Idle: looks round, bounces for joy, tilts its head.
  - A waddling walk.
  - Sitting with its pebble: admires it, polishes it, kicks its feet.
  - Napping with a sleepy bubble.
  - Carried ("eek!") and falling.
- **Dances:** Flipper Flap on every built-in move, and three of its own:
  - **Belly Slide:** a flop, a long slide, a spin and back.
  - **Fish Snack:** catches a fish thrown to it, gulps it down, hearts.
  - **Snow Day:** 10 s; catches snowflakes, sneezes one off its beak, builds and cuddles a little snow penguin.
- **Size:** about 137 MB with every clip loaded and 3 MB on disk. Its own dances are saved smaller and drawn back up to full size.
- **Checks:** `--check-character` reports "Everything looks good", its character pack installs with `--add-character`, and a full rebuild gives byte-identical files.
- **Docs:** README picture and section, CHANGELOG, a README in `_source`, the About credits (`app/labels.gd` and `config/labels.json`), the help page, the character-making guide and the tutorial caption.

#### Checks
- 348 automatic checks pass (13 new).
- The Build workflow passed on 0828ed0, including all four desktop exports and the Android emulator run: https://github.com/FriendlyUser/deskpet_godot/actions/runs/46053473260

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

<a id="pr-4"></a>
### #4: Review fixes, Sprig, choosing buddies per build, and Sherlock and Dracula

Merged 2026-11-27 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/4

Five commits on top of `main` (c28e024, which this branch already contains, so the merge has no conflicts).

#### Review fixes before release (8c7f9b9, c52caf5, 6396430)
- Settings, buddies, labels and AI keys in the old `DeskDancer` user folder move to `Buddy Studio Desktop` on first start; settings and `character.json` are written whole or not at all, and two copies of the app merge their settings.
- Fixed: the AI keys tab's model list, a mate left on an unplugged monitor, the inbox re-adding a file it cannot move, updates with a renamed picture, a new buddy replacing a shipped one with the same name, Help leading to a hidden Settings page, and command-line holes (missing values and unknown formats now exit 2).
- Files from strangers: only pictures, GIFs, `character.json` and notes are taken from a zip; clip names cannot be paths; memory budgets for GIFs and frame lists.
- Android test: it scrolls to a button below the bottom of the screen instead of tapping off-screen.

#### Sprig, and choosing which buddies a build ships with (187aef5)
- Sprig comes over from the DeskDancer desktop app with every frame and frame time.
- `python3 tools/choose_characters.py kori sprig` ships only those (Remix always ships); the build workflow takes the same choice as a `characters` input and zips every buddy as its own character pack.
- `tools/convert_animation.py` now reads animated-WebP frame times correctly and can write WebP sheets with their `.import` files.

#### Sherlock and Dracula (0913936)
- Two new buddies: original chibi designs of public-domain characters (Conan Doyle's detective and Stoker's vampire), drawn entirely by the scripts in their `_source` folders.
  - Sherlock: Glass Wave, Violin Solo, Elementary! and On the Case (a 9.6 s story ending with a kitten on his hat).
  - Dracula: Cape Swish, Bat Swarm and Night Flight (10 s as a bat under a crescent moon).
- `tools/chibi_art.py`: shared drawing tools and the pack writer. A full rebuild gives byte-identical files.
- About 140 MB each with every animation loaded and under 4 MB on disk; both pass `--check-character`, and both packs install with `--add-character`.

#### Checks
- 335 automatic checks pass, 71 more than on `main` (264).
- The Build workflow passed on 0913936, including all four desktop exports and the Android emulator run: https://github.com/FriendlyUser/deskpet_godot/actions/runs/46025959846

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB

---

<a id="pr-3"></a>
### #3: Ember, the fireball, from the desktop app (1.5.0)

Merged 2026-11-26 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/3

#### Summary

Ports Ember, the ball of fire from the DeskDancer desktop app, as a third buddy. Pick it under **Character**, or start with `-- --character ember`.

![Ember in six poses](https://github.com/FriendlyUser/deskpet_godot/raw/claude/exciting-ritchie-w8ufe7/docs/ember.png)

#### What is in it

- **The character** (`characters/ember`): all ten animations, 294 frames, about 5 MB. Its flame never keeps still, it glows, lets embers drift up, burns down to a flicker with a wisp of smoke when it naps, and has three dances of its own: **Flare Up**, **Hot Potato** and **Fireworks**.
- **How it is stored**: Godot cannot read the desktop app's animated WebP clips, so `characters/ember/_source/make_frames.py` (the desktop app's script) now saves sprite sheets with each frame's timing in `character.json`, as Kori's does. The sheets are single WebP pictures rather than PNGs: for glow and flame, PNG came out about six times the size. Their transparency is exact.
- **One loader fix** (`character_system/sprite_pack_loader.gd`): the faint outside of a soft glow or shadow was cropped off a picture buddy's frames, which left a straight cut through Ember's glow. It is now kept. Faint edges still do not count towards a buddy's size or where its feet are, so nothing moves or changes size.
- README, CHANGELOG (1.5.0) and Ember's own guide.

#### How it was checked

- 245 automatic checks pass (13 new): Ember loads and every animation decodes, its dances are listed in order, the edge of its glow is kept, and it lives a simulated minute and a half like the other two.
- Ember loads from an exported pack, as it would in a finished build.
- Looked at in the running app, and at frames from every animation as Godot decodes them.
- A build run on this commit: the tests and the Windows, macOS, Linux and web exports passed. The Android job failed once with the emulated phone itself frozen ("Process system isn't responding", from before the app was started) and passed when run again.
- Not checked: Ember on the emulated phone. A new mate there starts as Kori, so the Android test does not show Ember.

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

<a id="pr-2"></a>
### #2: Bring the AI features back (1.4.0)

Merged 2026-11-26 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/2

#### Summary

1.3.0 took the AI features out. This puts them back as they were in 1.2, fitted to the Studio as it is now (Settings first, every tab built the first time it is shown).

#### What is back

| Part | Where |
| --- | --- |
| **AI prompts** tab: prompts to copy into any AI image tool (calls no AI) | `tools/studio/ai_tab.gd`, `toolkit/ai_prompt.gd`, `config/ai_prompts.json` |
| **AI keys** tab: a user's **own** Google Gemini or Anthropic key, to have descriptions written and (Gemini) pictures drawn and added | `tools/studio/keys_tab.gd`, `toolkit/ai_keys.gd`, `toolkit/ai_client.gd` |
| The Animations tab's **AI prompt for this animation** button | `tools/animation_editor.gd` |
| `--ai-prompt <id or name>` on the command line | `app/command_line.gd`, `app/batch_commands.gd` |
| `"allow_api_keys"` (on by default; `false` leaves the AI keys tab out of a build) | `app/buddy_config.gd`, `config/buddy_config.json` |
| The guide, Kori's sample brief, and the AI rows in the README and other guides | `docs/AI_PROMPTS.md`, `characters/kori/_ai/brief.json` |

#### What is different from 1.2

- Both tabs are made the first time they are shown, so the Studio opens as fast as in 1.3.0. The AI prompts tab asks the Studio which buddy is picked when it is made.
- The list of tabs is worked out per build, because the AI keys tab can be left out.
- A request Claude declines is explained ("declined this request") instead of reported as an empty reply, and the reply limit is 16,000 tokens (was 4,096).
- Phones are unchanged: the Android build shows the Settings page only, has no AI tab, and cannot contact an AI service.
- The toolkit still ships with no key and asks before every request. The default models are the ones 1.2 had; each can be changed in the AI keys tab.

#### Also in here

- `.github/android/smoke.sh`: on the emulated phone, one of Android's own "isn't responding" boxes was still on the screen when the test pressed Settings, so the touch never reached the app. The test now says "Wait" until no box is left, and presses a button again (three tries) when the app does not answer.

#### How it was checked

- 232 automatic checks pass (38 more than 1.3.0): the AI prompts and keys, requests built and canned replies read (nothing is sent), a declined and a cut-short reply, each tab opening, a build without the keys tab, and the animation editor's prompt button.
- A build run on this branch: the tests, the Windows, macOS, Linux and web exports, and the Android build tried on an emulated phone (Settings, a switch, a GIF added through the phone's file picker, Back) all passed.
- The two tabs were opened in a real window and looked at.
- Not checked: a real request to Gemini or Anthropic (no key here).

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

<a id="pr-1"></a>
### #1: Clean Settings page, no AI, and an Android build

Merged 2026-11-26 from `claude/exciting-ritchie-w8ufe7` into `main`. https://github.com/FriendlyUser/deskpet_godot/pull/1

#### Summary

Removes every AI feature, replaces the Folders tab with a clean Settings page, keeps the character editing UI and "open folder" while making Buddy Studio much quicker to open, and adds an Android build with a smaller feature set. Version 1.3.0.

#### What changed

**AI removed**
- The AI prompts and AI keys tabs, `toolkit/ai_prompt.gd`, `ai_keys.gd`, `ai_client.gd`, `config/ai_prompts.json`, `docs/AI_PROMPTS.md`, `--ai-prompt`, the `allow_api_keys` setting and Kori's `_ai/brief.json` are gone. Nothing in the project contacts any service.
- A key saved by an earlier build is left in `user://ai_keys.cfg`, which nothing reads any more.

**Settings page** (`tools/studio/settings_tab.gd`, right-click a mate > **Settings...**)
- **This mate**: character, size, and **Edit this character...** (opens it in the Animations tab).
- **What the mates do**: wander, dance on its own, gravity, sparkles, tempo.
- **On the desktop**: always on top, click-through.
- **Your characters**: the folder they are saved in, with Open folder, Copy path, Change..., Use the usual folder; Add a character from a file...; Reload characters.
- **Saving**: save changes as they are made (or only with **Save now**), Reset to defaults, and where the settings file is.
- It is Buddy Studio's first tab, and the whole window in builds that hide the Studio (`studio_in_menu: false`).

**Editing characters, faster**
- Buddies, Animations, Preview, Export GIF / PNG and Labels tabs are kept.
- Buddy Studio opens from a mate in about 0.15 s instead of 0.9 s (measured under software rendering): tabs are built when first shown, they share one character library, list thumbnails are made in the background, and a buddy's files are checked on **Check its files** rather than on every selection.
- Saving in the Animations tab shows on the desktop straight away.
- The app and the Studio share background jobs (`app/background_jobs.gd`), dialogs and folder opening.

**Phones and tablets**
- `app/platform.gd` decides what a device can do. On Android the mates live inside the app's window (`ui/mate_room.gd`), tap pokes, double-tap dances, drag carries, and holding a finger on the mate opens the menu.
- Settings is full-screen there, without opening or changing folders and without the Studio's editor tabs. Back closes a menu, then Settings, then the app.
- **Add a character from a file...** uses the phone's own file picker; `BuddyImporter` reads the `content://` addresses it hands back.
- `--inside` shows the same mode on a computer.
- Android export preset, and a CI job that builds the APK and tries a copy of it on an emulated phone (`.github/android/smoke.sh`).

#### How it was checked

- 194 automatic checks pass (41 new; the 32 that covered the AI code went with it).
- CI on this branch is green twice in a row: tests, Windows, Linux, macOS and Web builds, the Android APK, and the emulated Android 14 phone, where the room draws, Settings opens, a switch changes its setting, a GIF picked in Android's file picker becomes a character, and Back closes the page.
- Desktop Settings, the Studio tabs and the phone mode were also run on Linux under a virtual display, and the exported Linux build was started in each mode.
- Not checked: a real phone, and real Windows or macOS desktops.

#### Worth knowing before merging

- The Folders tab is gone. The inbox, search order and exports folder are now set only in `config/buddy_config.json` (or `user://buddy_config.json` for one computer).
- On Android the mate is inside the app, not drawn over other apps.
- The APK uses the placeholder id `com.example.deskdancer`, includes x86_64 as well as arm64 (for emulators), and is signed with a key made up for each build unless the repository secrets listed at the top of `.github/workflows/build.yml` are added.
- The emulator test uses the `swangle_indirect` graphics mode; with plain `swiftshader` Godot's shaders do not link and the screen stays blank.

---
_Generated by [Claude Code](https://claude.ai/code/session_01SZe3gQnu9cohQStVm3LtfB)_

---

## Commits on main (first parent), newest first

```
04fbf94 2026-12-05 Merge pull request #38: A leap past another mate, and every racer's name in sight
7e54ad9 2026-12-05 Merge pull request #37: Perching, hats and colours, timers, five more languages, and Godot 4.8 RC 2
1060ed5 2026-11-30 Merge pull request #36: Free what the app is done with, let the screen sleep, and draw Studio only when it changes
7cbb091 2026-11-30 Merge pull request #35: Nothing left behind at exit, CI that checks for it, and the toys drawn for less
11deb3f 2026-11-30 Merge pull request #34: The Lightbulb: a new buddy, brought up to date
cbd96b7 2026-11-30 Merge pull request #33: AI disclosure: the pond, the boot and the coin of fishing are AI-generated
82ad2f5 2026-11-30 Merge pull request #32: Toys: a carrot, a stick, a bed and a trampoline
2c4e5fe 2026-11-30 Merge pull request #31: Fishing: the buddy fetches its catch; Twiga, Lark and Rowan put away what they hold
6af0789 2026-11-29 Merge pull request #30: The boot and the coin with no black left round them
cd3d39e 2026-11-29 Merge pull request #29: Fishing, and Mochi fishes: any buddy casts into a pond and lands an old boot or a coin
f345809 2026-11-29 Merge pull request #28: Mochi, a new buddy: a calico cat made from the author's picture
c8cd4c8 2026-11-29 Merge pull request #27: The mates' race, an oval track where the mates run against each other
12d699c 2026-11-29 Merge pull request #26: Hide and seek among bushes, alone or with a mate
3ea4dd8 2026-11-29 Merge pull request #25: Hana, a chibi anime girl, and the buddy a new mate starts as
875886a 2026-11-29 Merge pull request #23: Reword Frankie's and Biscuit's break messages
1d9626a 2026-11-29 Merge pull request #24: Twiga and Kibo, two new buddies: a baby giraffe and a baby gorilla made from the author's picture
eed9bb0 2026-11-28 Merge pull request #21: Mates that meet up, travelling actions, a floor you can set, taskbar hiding, break reminders, Chinese and Japanese
9e374f5 2026-11-28 Merge pull request #22: Android test: never press Back after the Settings page has closed
a7ac854 2026-11-28 Merge pull request #19: Biscuit, a new buddy: a corgi puppy made from the author's picture
84ed417 2026-11-28 Merge pull request #20: Lighter on the CPU, safer character editing, settings fixes, and mates that bump into each other
2eac843 2026-11-28 Merge pull request #18: Remove the extra files: Sherlock's and Dracula's source pictures
0d93dd3 2026-11-28 Merge pull request #15: Frankie, a new buddy, a little monster made of spare parts
8dea302 2026-11-28 Merge pull request #17: Sherlock and Dracula, each made from one picture
5beae9e 2026-11-28 Merge pull request #16: Pebble, Lark and Rowan made from the author's pictures, as cut-out puppets
dc4eea9 2026-11-28 Merge pull request #14: Pebble, Scarecrow, Jester, Lark and Rowan redrawn from new reference pictures
627c78c 2026-11-27 Merge pull request #11: Dummy audio driver on computers while the app has no sound
00629b7 2026-11-27 Merge pull request #13: achievements, four long-term goals, Steam progress bars, Old Friends visible
339356b 2026-11-27 Merge pull request #12: Steamworks (GodotSteam 4.24), and releasing on Steam without an API key
134d340 2026-11-27 Merge pull request #8: Godot 4.8 (RC 1), what 4.8 adds, and the quit-hang fix
910de63 2026-11-27 Merge pull request #9: Scarecrow and Jester, and a video tour of all ten
aa846b1 2026-11-27 Merge pull request #7: lighter on the computer and checked end to end, with the Steam preparation (#5)
01fe3da 2026-11-27 Merge pull request #5 from FriendlyUser/claude/eloquent-davinci-811nk8
4a36928 2026-11-27 Merge pull request #6 from FriendlyUser/claude/exciting-ritchie-w8ufe7
ef7c687 2026-11-27 Merge pull request #4 from FriendlyUser/claude/exciting-ritchie-w8ufe7
c28e024 2026-11-26 feat: update changes
3428870 2026-11-26 Help inside the app, and credits to David Li
1994a89 2026-11-26 Merge pull request #3 from FriendlyUser/claude/exciting-ritchie-w8ufe7
de661a0 2026-11-26 Merge pull request #2 from FriendlyUser/claude/exciting-ritchie-w8ufe7
0d264bb 2026-11-26 Docs: Buddy Studio in finished builds (--studio, launchers), merged with 1.3.0
7ae38ae 2026-11-26 Merge pull request #1 from FriendlyUser/claude/exciting-ritchie-w8ufe7
0c052ec 2026-11-25 Buddy Toolkit: Buddy Studio, importing, GIF/PNG export, AI keys, CI builds
6e42d3a 2026-11-25 DeskDancer for Godot 4.7
```
