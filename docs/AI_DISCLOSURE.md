# How AI was used to make Buddy Studio Desktop

Buddy Studio Desktop was made with a lot of help from **Claude**, Anthropic's AI model, working
through **Claude Code** (Anthropic's coding tool), with David Li directing the work. This page
says what that means, so players, stores and anyone reading the code know.

## In making the app

**What Claude wrote.** Most of the project was written by Claude, in sessions David Li started
and steered, and merged into the project by David Li:

- the app's GDScript code: the mates and their dances, Buddy Studio, importing and exporting,
  achievements, Steam, the tray icon, click-through, the full-screen pause and the rest;
- the C++ DesktopWatch library (`native/desktop_watch`);
- the automatic tests (`tests/run_tests.gd`) and the automatic builds (`.github/`);
- the guides in `docs/`, the README, the changelog, the in-app help (`config/help/`), and the
  texts the app shows (menus, labels, achievement names and descriptions);
- the Python scripts that draw Kori, Ember, Pebble, Scarecrow, Jester, Lark and Rowan, and
  those that make Sherlock and Dracula out of their pictures
  (`characters/*/_source/make_frames.py`), the tools they use (`tools/chibi_art.py` for
  Pebble, Scarecrow and Jester, `characters/_chibi/chibi.py` for Lark and Rowan,
  `tools/puppet_art.py` for Sherlock and Dracula), and the code that draws Remix.

The project's history shows it: of the 20 commits up to this disclosure, 13 are authored by
Claude and carry a `Co-Authored-By: Claude ...` line naming the model (Claude Fable 5.2 for
twelve of them, Claude Opus 5.5 for one) and a link to the Claude Code session. The other seven
are David Li's: four changes of his own and three merges of Claude's pull requests. Later
commits keep marking Claude's part the same way, with `git log` showing it.

**What an AI image generator made.** The pictures two buddies are made of. Sherlock and
Dracula are each made from one picture that David Li made with an AI image generator
(`characters/sherlock/_source/picture.jpg` and `characters/dracula/_source/picture.jpg`: the
character standing and waving, on white). Claude wrote a script for each that lifts the figure
off the paper, cuts it into parts along the drawn lines, paints in what the parts hid, and
moves the parts like a paper puppet. Every frame of these two buddies' animations is that
picture, moved; nothing of the character is redrawn. So what players see of Sherlock and
Dracula is AI-generated artwork, animated by code. The things round them that are not in the
pictures (Dracula's bats, smoke and moon; Sherlock's violin, kitten, paw prints and the like)
are painted by the scripts. The two pictures are in the repository; the builds leave them out
and carry only the frames made from them.

**What an AI image generator had a part in.** The *designs* of five more buddies. The looks of
Pebble, Scarecrow, Jester, Lark and Rowan each follow a reference picture that David Li made
with an AI image generator. Claude looked at each picture and wrote a script that draws a
character of that design from shapes; every frame of every animation comes from those scripts.
The reference pictures themselves are not in the app or in this repository, and no pixel of
them is in any frame.

**What no AI image generator made.** The pictures, frames and animations of the other eight
buddies: Kori, Ember, Pebble, Scarecrow, Jester, Lark and Rowan's are drawn by the Python
scripts above (shapes, gradients and colours worked out in code; run them again and the same
pictures come out), and Remix is drawn by the app's own code as it runs. Kori, Ember and Remix
were also designed in code, with no picture as a starting point. No AI video, music or voice
generator was used at all. The app has no sound.

**Who is responsible.** David Li decides what goes in, and is responsible for the app and for
answering for it (see Help > About). Report problems to the address there.

## In the app, while it runs

The app uses no AI unless the player sets it up and asks:

- **Buddy Studio > AI prompts** writes text for the player to copy into an AI tool of their own.
  It contacts nothing.
- **Buddy Studio > AI keys** lets a player add *their own* Google Gemini or Anthropic Claude key.
  With it, the player can have Claude or Gemini write a buddy's description, and Gemini draw
  sprite sheets for a buddy. Nothing is sent unless the player presses a button that says so,
  the app asks before every request, the key is kept encrypted on the player's own computer, and
  the app ships with no key of its own. A build can leave the tab out entirely
  (`"allow_api_keys": false` in `config/buddy_config.json`).

## For store pages (Steam's content survey)

Steam asks whether a game uses generative AI for content players see, made beforehand
("pre-generated") or while the game runs ("live-generated"), and, for live-generated content, what
guardrails are in place. Suggested answers, to adjust if anything above changes:

> **Pre-generated content.** Yes. Two of the ten bundled characters, Sherlock and Dracula, are
> made from pictures generated with an AI image generator: each one's animations are its one
> picture, cut into parts and moved by a script written for it. The other eight characters'
> pictures and animations are drawn by scripts, or by the app's code, not by an image generator;
> the designs of five of them (Pebble, Scarecrow, Jester, Lark and Rowan) are based on
> AI-generated reference pictures, which are not in the app. The app's code, its in-app text
> (menus, help pages, achievement names and descriptions) and those scripts were written with
> the help of Anthropic's Claude, directed by the developer. No AI audio or video generator was
> used.
>
> **Live-generated content.** Optional, and off unless the player sets it up: a player can add
> their own Google Gemini or Anthropic Claude API key to have descriptions written and (Gemini)
> sprite sheets drawn for buddies they make. Guardrails: it only runs with the player's own key
> and account, under Google's or Anthropic's own safety systems; the app asks before each
> request; what is made stays on the player's computer unless they choose to share it on the
> Workshop, where Steam's own reporting applies.

If the Steam builds leave the AI keys tab out (the repository variable `STEAM_ALLOW_API_KEYS` =
`false`; see [STEAM.md](STEAM.md)), answer **No** for live-generated content and keep the
pre-generated answer.

Reports of Valve's January 2026 update to the survey say that AI tools used only behind the
scenes in development need not be declared, while content players see must be; check the survey's
own wording when filling it in. By that reading the code alone would not need declaring, but the
two characters made from generated pictures and the in-app text would, and saying all of it
plainly costs nothing.
