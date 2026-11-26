# Making buddies with AI

You do not have to draw a buddy by hand. Any AI image tool you already use can make the
pictures, and the toolkit writes the prompts for you, worded so the result drops straight into
the app.

> **No AI is built into the toolkit, and it comes with no API key.** Out of the box nothing is
> sent anywhere and nothing costs anything: the toolkit only writes text for you to copy. Use
> whichever AI tool you like (or none at all), and check its terms say you may use the pictures
> the way you plan to. If you would rather have Buddy Studio do the sending, you can add
> **your own** key: see [Using your own API key](#using-your-own-api-key-optional).

## The quick way

1. Right-click a mate and choose **Character > Buddy Studio...**, then open **AI prompts**.
2. Describe your buddy: a name, what it looks like, its personality, an art style and its main
   colours. These answers are kept with the buddy (in its `_ai` folder), so every prompt for it
   describes the same character.
3. Under **Prompt for**, pick **A character reference sheet** and press **Write the prompt**.
   Copy it into your AI tool. Keep the best result: it is the picture you will show the AI
   alongside every later prompt, so the buddy looks the same in each animation.
4. Pick an animation (idle, walk, sit, sleep, drag, fall, dance...) or type a new dance name,
   write its prompt, and generate it. Each prompt ends with **Save it as:** and a file name such
   as `walk_8x1.png`. Save the picture under exactly that name: the `_8x1` tells the app how
   the frames are laid out.
5. In **Buddies**, select your buddy and press **Add sprites to this buddy...**, or simply drag
   the pictures onto a mate. Pick **Every animation (one prompt each)** to get all the prompts
   at once.

**AI video and animation tools** work too. Set **Format** to *Animated GIF*: the prompt asks for
a looping GIF named after the animation (`walk.gif`), and the app converts GIFs into sprite
sheets by itself when they are added.

## Tips for good results

- **Make the reference sheet first** and attach it to every later prompt. Consistency is the
  hardest thing for image AIs; a reference picture helps more than any wording.
- **Transparent or green.** Most tools cannot make transparent PNGs. Choose
  *Solid green (removed automatically)* under **Background**: the app removes a flat background
  colour by itself when a picture has no transparency and its four corners are the same colour.
- **Check the grid.** If the AI draws 7 frames where the prompt asked for 8, either generate
  again or open the **Animations** tab and set the columns, rows and frame count to match the
  picture you got. Nothing has to be perfect: every setting can be changed afterwards.
- **Frames that drift.** If the character slides about between frames, set the feet in the
  **Animations** tab ("Set the feet myself", then click between its feet).
- **Start small.** An idle animation alone makes a complete buddy: the app moves the picture
  for every other action and dances all 15 built-in moves with it. Add the rest when you like.

## Sample prompts

These were written by the toolkit itself (`--ai-prompt` on the command line gives the same
text). The first two use the brief that ships with Kori (`characters/kori/_ai/brief.json`).

### Kori, walking (sprite sheet)

```text
Sprite sheet for a 2D desktop pet called "Kori": a complete walking cycle, walking on the spot (the character stays in the middle of its frame and does not travel across it); the last frame leads smoothly back into the first.
A small, friendly ice cube with a glossy pale-blue translucent body, a bright highlight across the top edge, big shiny dark eyes, rosy pink cheeks, a tiny smile, little stubby arms and short stubby legs.
Personality: chilled-out, cheerful and a little shy, shivers when nervous.
Art style: cute chibi cartoon, clean bold outlines, flat colours with soft cel shading. Main colours: icy pale blue and white, with pink cheeks and a dark navy outline.

Layout: one image of 2048 x 256 pixels, divided into an invisible grid 8 frames across and 1 down (8 frames in all, each 256 x 256 pixels). Read the frames left to right, then top to bottom, as one smooth animation.

Rules for every frame:
- Exactly the same character in every frame: same proportions, colours, outfit and size.
- The whole character is inside its cell, with a small empty margin, and nothing crosses into a neighbouring cell.
- The character stands on the bottom of its cell: the point between its feet is at the bottom centre of every cell, at the same height in every frame.
- Side view facing right.
- No text, letters, numbers, watermarks, borders, grid lines or frame numbers.
- Background: a fully transparent background (a PNG with an alpha channel): no floor, no shadow, no scenery.

If you have a reference picture of Kori, match it exactly.
Save it as: walk_8x1.png
```

### Kori, a brand-new dance called "Snowflake"

```text
Sprite sheet for a 2D desktop pet called "Kori": performing a dance move called "Snowflake", full of energy and character; the last frame leads smoothly back into the first.
A small, friendly ice cube with a glossy pale-blue translucent body, a bright highlight across the top edge, big shiny dark eyes, rosy pink cheeks, a tiny smile, little stubby arms and short stubby legs.
Personality: chilled-out, cheerful and a little shy, shivers when nervous.
Art style: cute chibi cartoon, clean bold outlines, flat colours with soft cel shading. Main colours: icy pale blue and white, with pink cheeks and a dark navy outline.

Layout: one image of 2048 x 512 pixels, divided into an invisible grid 8 frames across and 2 down (16 frames in all, each 256 x 256 pixels). Read the frames left to right, then top to bottom, as one smooth animation.

(The same "Rules for every frame" as above.)

If you have a reference picture of Kori, match it exactly.
Save it as: dance_snowflake_8x2.png
```

Save the result as `dance_snowflake_8x2.png`, drop it on Kori, and "Snowflake" appears under
**Dance move**.

### A new buddy, "Mochi": the reference sheet

```text
Character design sheet for a desktop pet called "Mochi".
A small round creature with big friendly eyes and stubby arms and legs.
Personality: cheerful, curious and a little clumsy.
Art style: cute chibi cartoon, clean bold outlines, flat colours with soft cel shading. Main colours: warm orange with a cream belly.

Show the character three times in a row, the same size, standing on the same line: facing right (side view), facing the viewer, and from behind. Full body, centred, nothing cut off.
No text, labels or scenery. Background: a fully transparent background (a PNG with an alpha channel): no floor, no shadow, no scenery.

This picture is the reference for every animation, so keep the design simple, clear and easy to repeat exactly.
```

## Using your own API key (optional)

If you have your own **Google Gemini** or **Anthropic Claude** API key, Buddy Studio can use it
for you, so you do not have to copy prompts back and forth.

1. Open Buddy Studio > **AI keys**. Press **Get a key...** if you need one
   ([Google AI Studio](https://aistudio.google.com/apikey) or the
   [Anthropic Console](https://console.anthropic.com/settings/keys)).
2. Paste your key into the box (what you type is hidden; tick **Show** to check it), press
   **Save**, then **Test**. Only the last four characters are ever shown again.
3. In **AI prompts**, two buttons now work:
   - **Write the description with my AI** (Gemini or Claude) turns your few words into a clear
     description to draw from. Pick which provider writes it under *Write descriptions with*.
   - **Draw this picture with Gemini** sends the prompt shown to Gemini and adds the picture to
     the buddy under the file name the prompt gives (`walk_8x1.png`...), exactly like **Add
     sprites**. A reference sheet is saved in the buddy's `_ai` folder instead. Claude writes
     text only, so drawing needs a Gemini key.

Both buttons ask before sending anything, because **the provider bills your account**. AI
pictures rarely line up with a sprite-sheet grid perfectly, so check the frames in the
**Animations** tab afterwards (you can change the columns, rows and frame count there).

**Models.** Each model is picked from a list. When you save a key (or press **Refresh the list**)
the app asks the provider which models your key can use, which is free, and lists them with the
recommended ones first; the note under the lists says when they were fetched. Until then, or if
the provider cannot be reached, a built-in list is offered instead (`FALLBACK_MODELS` in
`toolkit/ai_keys.gd`; game makers can update it there). Nothing is fetched unless you press one of
those buttons. **Other (type its name)...** takes any model name the list does not have.

**Where your key is kept.** Only on your computer, in the app's user folder (`ai_keys.cfg`),
encrypted with a password made from this computer's id, so the file cannot be read as plain text
and is useless if copied elsewhere. It is never put in a buddy, an export, a log, a report or a
build, and it is only ever sent to the provider it belongs to, in a request header. (This keeps
it away from casual eyes; it is not a password vault.) **Remove** deletes it.

You can also give a key as an environment variable instead, which wins over a saved key:
`GEMINI_API_KEY` (or `GOOGLE_API_KEY`) and `ANTHROPIC_API_KEY`.

**For game makers.** The toolkit has no place for a project-wide key, on purpose: never put an
API key in a build, as anyone who has the build could take it. Each user adds their own. To
remove the feature entirely, set `"allow_api_keys": false` in `config/buddy_config.json`: the AI
keys tab and the two buttons disappear and nothing ever contacts an AI service. The text sent
for descriptions can be reworded with the `describe` key in `config/ai_prompts.json`.

**On a phone or tablet.** The Android build shows the Settings page only, so it has neither AI
tab, cannot hold a key, and never contacts an AI service. Make buddies on a computer, then add
them on the phone with Settings > **Add a character from a file...**

The code is `toolkit/ai_keys.gd` (keeping keys), `toolkit/ai_client.gd` (the requests) and
`tools/studio/keys_tab.gd` (the tab), all commented line by line.

## From the command line

```text
BuddyStudioDesktop --ai-prompt kori --clip walk      one animation of an existing buddy
BuddyStudioDesktop --ai-prompt kori                  every animation it has (plus a reference sheet)
BuddyStudioDesktop --ai-prompt "Mochi"               the standard set for a new buddy called Mochi
```

(From the Godot project, put `godot --headless --path . --` in front.)

## Changing the wording

Game makers can change any part of the prompts without touching code, in
`config/ai_prompts.json` (it ships with every build; the file explains every key). The
built-in wording and the list of art styles are in `toolkit/ai_prompt.gd`.
