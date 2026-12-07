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
- the translations of those texts into Simplified and Traditional Chinese, Japanese, Korean,
  German, Spanish and French (`config/translations/`; the help pages are not translated) and of
  what Steam friends see (`steam/rich_presence/`). Each was written by an AI translator working
  from the English, then read through and corrected by a second AI pass, and checked by script
  (every text present, the same placeholders and lines, the menu names the notes refer to, and
  lengths that fit). No native speaker has checked them yet;
- the Python scripts that make the pictures of Kori, Ember, Lightbulb, Pebble, Sherlock, Dracula,
  Scarecrow, Jester, Frankie, Lark, Rowan, Biscuit, Twiga, Kibo, Hana, Mochi and Panda
  (`characters/*/_source/make_frames.py`), the tools they use (`tools/chibi_art.py`, which
  draws from shapes and builds the sprite sheets, and `tools/puppet_art.py` and
  `tools/paper_puppet.py`, which cut a picture into parts and animate them), the script that
  fitted Panda's model to its picture (`characters/panda/_source/fit_model.py`), and the code
  that draws Remix.

The project's history shows it: of the 20 commits up to this disclosure, 13 are authored by
Claude and carry a `Co-Authored-By: Claude ...` line naming the model (Claude Fable 5.2 for
twelve of them, Claude Opus 5.5 for one) and a link to the Claude Code session. The other seven
are David Li's: four changes of his own and three merges of Claude's pull requests. Later
commits keep marking Claude's part the same way, with `git log` showing it.

**What an AI image generator made.** The pictures that Pebble, Lark, Rowan, Biscuit, Mochi,
Twiga, Kibo, Hana, Sherlock and Dracula are made from. David Li made one picture each of Pebble,
Lark, Rowan, Biscuit, Mochi, Sherlock and Dracula with an AI image generator. Twiga and Kibo come
from one picture of the two of them side by side, which David Li supplied and said is
AI-generated: Twiga is its left half and Kibo its right. Hana comes from one picture of her that
David Li supplied, in the same style as the others; it is counted here as AI-generated too.
Pebble's, Lark's, Rowan's, Biscuit's, Mochi's, Twiga's, Kibo's and Hana's pictures are in this
repository, beside each buddy's script (`characters/<name>/_source/reference.jpg`, and
`reference.webp` for Lark, Biscuit, Mochi, Twiga, Kibo and Hana); Sherlock's and Dracula's are
not kept in it any more (they were for a while, so its history has them). For each, Claude wrote
a script that cuts the picture into parts (a head, arms, a cape, a sword, a lute, a magnifying
glass, ears, a tail, a twig, a skirt...), paints in what each part covered, and moves, turns and
bends the parts like a cut-out puppet to make every frame of the buddy's animations, with
`tools/puppet_art.py` (Pebble, Lark, Rowan, Biscuit, Mochi, Twiga, Kibo and Hana) or
`tools/paper_puppet.py` (Sherlock and Dracula). So AI-generated art is in the app: the pixels of
those pictures are in every frame of those ten buddies. What the scripts add on top is painted by
code: other mouths, eyelids, what a part hid, and props and effects such as snow, music notes,
sparks, the trail of a sword, Dracula's bats, Sherlock's violin and kitten, Biscuit's biscuit,
Mochi's tail (behind it, out of sight, in its picture), its paws held up and its ball of yarn,
the leaves that fly off Twiga's twig, the vine Kibo swings on and the hearts Hana blows. The
builds leave the pictures themselves out and carry only the frames made from them.

The **bushes in hide and seek** come from an AI-generated picture too: one picture of a grass
bush on a black background, which David Li supplied and said is AI-generated
(`art/bushes/_source/reference.webp`). Claude wrote `art/bushes/_source/make_bushes.py`, which
cuts the bush out of its background and makes the three bushes the game draws from it (the whole
bush, and two smaller ones cropped from it and tinted a little); the game mirrors and scales them.
So AI-generated art is in the app here as well: the pixels of that picture are in every bush.
The leaves that fly up as a buddy ducks behind a bush, and everything else in the game, are drawn
in code. The builds carry the three bushes, not the picture they come from.

The **pond, the old boot and the coin in fishing** come from AI-generated pictures too: three
pictures on black backgrounds, which David Li supplied and said are AI-generated
(`art/fishing/_source/reference_pond.webp`, `reference_boot.webp` and `reference_coin.webp`). Claude
wrote `art/fishing/_source/make_fishing.py`, which cuts each out of its background and makes the
coin's turning frames from its face. So AI-generated art is in the app here as well: the pixels of
those pictures are in the pond, the boot and the coin the game draws. The rod, the line, the float,
the ripples and splashes, and each buddy's fishing clips are drawn by code (the clips by each
buddy's own script, from the same parts as its other clips). The builds carry the cut-outs, not the
pictures they come from. (Two achievement icons for Steam, Old Boot's and Lucky Coin's, showed the
cut-out boot and coin as well. Those two achievements are gone, and their icons with them: no
achievement icon shows them now.)

**What an AI image generator had a part in.** The *designs* of Scarecrow, Jester and Frankie.
The look of each follows a reference picture that David Li made with an AI image generator.
Claude looked at each picture and wrote a script that draws a character of that design from
shapes. Those three reference pictures are not in the app or in this repository, and no pixel of
them is in any frame.

The *design* of Panda as well. Its look follows one picture that David Li supplied: four views of
a cartoon panda, from the front, from the back, and three-quarters on from the front and from
behind. It is counted here as AI-generated, as Hana's picture is. Claude wrote a script that
describes Panda as a model in three dimensions (a handful of solids, each given by its
cross-sections), fitted the model's numbers to the four views with a second script until the
model seen from each of those four sides lay on its view, and draws every frame from that model.
Unlike the three pictures above, this one is in the repository
(`characters/panda/_source/reference.webp`), because the fitting reads it and the script can
draw the model beside it for comparison. It is not in the app, the builds leave it out, and no
pixel of it is in any frame.

**What no AI image generator made.** The pictures of the other buddies. Kori, Ember, Lightbulb,
Scarecrow, Jester, Frankie and Panda are drawn by the Python scripts above (shapes, gradients and
colours worked out in code, and for Panda a model in three dimensions; run them again and the
same pictures come out), and Remix is drawn by the app's own code as it runs. Kori, Ember, Lightbulb and Remix were also designed in code, with
no picture as a starting point. No AI video, music or voice generator was used at all. The app's
four sounds (a chime, an alarm, crunching and a lullaby on a music box) are worked out by a
Python script from sine waves and noise (`sounds/_source/make_sounds.py`, written with Claude
like the rest of the code): nothing is recorded, sampled or generated by a model. The lullaby is
the first six notes of Brahms' Wiegenlied (1868), long out of copyright.

**Who is responsible.** David Li decides what goes in, and is responsible for the app and for
answering for it (see Help > About). Report problems to the address there.

## In the film

`film/` makes a short animated film from the app's Panda: *PAO: 5,000 Years Above Earth*, 50
seconds long, made for YouTube. It is not part of the app, and the builds leave it out. Claude
wrote all of it, in a session David Li started and steered:

- **the film kit** (`film/kit`, `film/make.py`, `film/test_kit.py`): the tools that pose Panda,
  bring the sets to the stage, render the frames with Blender, lay the sound and join it all
  into a file YouTube takes;
- **the story and the cut** (`film/pao/STORY.md`), worked out from a treatment David Li wrote.
  Several Claude agents each pitched a version, a further one chose between them and merged the
  best of them, and two more read the cut "cold" and said where they were lost;
- **every shot, set, prop and move** (`film/pao/`). The sets and props are scripts for Forma, an
  open-source tool that makes a model from a short script; the shots are Python;
- **the sound** (`film/pao/score.py`, `film/pao/sounds.py`), worked out by code from sine waves
  and noise, as the app's sounds are. Nothing is recorded, sampled or generated by a model;
- **the pictures pinned up in the film's loft** (`film/pao/pictures.py`), drawn by code to look
  like crayon. One shows five of the app's other buddies (Twiga, Frankie, Kibo, Ember and
  Pebble) as the dome's last keepers, redrawn by that code from their shapes and colours. The
  designs of Twiga, Kibo and Pebble come from AI-generated pictures and Frankie's from an
  AI-generated reference picture (see above). No pixel of any of those pictures, or of the
  buddies' sprite sheets, is in the film.

**What an AI image generator had a part in.** Pao, the film's hero, is the app's Panda: the
same model in three dimensions, whose design follows the picture of four views counted above as
AI-generated. No pixel of that picture is in the film either.

**What no AI image, video, music or voice generator made.** Any frame or sound of the film.
Every frame is rendered by Blender from the code above, with the app's own model of Panda. The
titles are set in Inter, an open-source typeface.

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

> **Pre-generated content.** Yes. Ten of the bundled characters (Pebble, Lark, Rowan, Biscuit,
> Mochi, Twiga, Kibo, Hana, Sherlock and Dracula) are made from AI-generated pictures the developer supplied
> (made with an AI image generator): a script cuts each picture into parts and animates them, so
> AI-generated art is shown in the app. The bushes of the hide-and-seek game are cut out of an
> AI-generated picture of a bush the developer supplied, in the same way, and so are the pond, the
> old boot and the coin of the fishing game, from AI-generated pictures the developer supplied. The
> designs of four more (Scarecrow, Jester, Frankie and Panda) are based on AI-generated reference
> pictures, which are not in the app; their pictures, like those of the other bundled characters,
> are drawn by scripts or by the app's code. The app's code, its in-app text (menus, help pages,
> achievement names and descriptions), its translations of that text into Simplified and Traditional
> Chinese, Japanese, Korean, German, Spanish and French (all but the help pages, not yet checked
> by a native speaker) and those scripts were written with
> the help of Anthropic's Claude, directed by the developer. No AI audio or video generator was
> used: the app's four short sounds are computed by one of those scripts, from sine waves and
> noise.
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
own wording when filling it in. By that reading the code alone would not need declaring, but what
players see would: the ten characters, the bushes, the pond, the boot and the coin, all made from
generated pictures, and the in-app text. Saying all of it plainly costs nothing.
