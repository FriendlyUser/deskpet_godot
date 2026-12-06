# Tutorials

Step-by-step walkthroughs, from your first buddy to your own branded app. Each one takes a few
minutes. For the full reference, see the help inside the app (right-click a buddy > **Help > Help...**)
and the other guides in this folder.

**Watch first:** [the tutorial video](tutorial.mp4) (81 seconds, no sound) tours the buddies and
every tab of Buddy Studio. It is recorded from the app itself, so it shows exactly what you will
see; `sh tools/tutorial/render_video.sh` records it again after you change anything.

| Tutorial | You will |
| --- | --- |
| [1. Your first buddy, from a GIF](#1-your-first-buddy-from-a-gif) | turn a picture or GIF into a buddy, in a minute |
| [2. A buddy with real animations](#2-a-buddy-with-real-animations) | build a buddy from sprite sheets, and set it up in the Animations tab |
| [3. Change a buddy that came with the app](#3-change-a-buddy-that-came-with-the-app) | give Kori a new walk, without touching the original |
| [4. Pictures from an AI](#4-pictures-from-an-ai) | have an AI image tool draw your buddy |
| [5. Share your buddy](#5-share-your-buddy) | export a GIF for a chat, and a .zip a friend can drop in |
| [6. Your own branded app](#6-your-own-branded-app) | rename everything and publish builds for every platform |

Programmers who want to add code (a dance move, a setting, a Studio tab...) should read
[EXTENDING.md](EXTENDING.md) next: its tutorials are written the same way.

---

## 1. Your first buddy, from a GIF

You need: one picture of a character (PNG, WebP or JPEG) or an animated GIF. A transparent
background looks best; a plain white or green one is removed for you.

1. Start Buddy Studio Desktop. A buddy drops in at the bottom of your screen.
2. Drag your picture or GIF from your file manager **onto the buddy**.
3. That's it: the buddy turns into your character. It walks, sits, naps and does all 15 dance
   moves with your picture. A GIF keeps its own animation, and is converted into a sprite sheet
   for you.

To give it a nicer name, right-click it > **Character > Buddy Studio...**, pick it in the
**Buddies** tab and press **Rename...**.

![The Buddies tab, after a GIF was dropped in](tutorials/import.png)

*No mouse handy?* Right-click > **Character > Add a buddy from a file...** does the same with a
file picker, and so does putting the file in the **inbox** folder (right-click > **Character >
Open inbox folder**).

## 2. A buddy with real animations

A buddy can have an animation for each thing it does. Here we make one with a walk and a dance.

1. **Draw or collect the pictures**, each animation as a sprite sheet: one picture with every frame
   in a grid, all frames the same size, the character standing on the bottom of each frame. Name
   each file after the animation, with the grid at the end:

   | File | Is |
   | --- | --- |
   | `idle.png` | one picture, standing still |
   | `walk_8x1.png` | a walk: 8 frames across, 1 row |
   | `dance_spin_4x2.png` | a dance called "Spin": 4 frames across, 2 rows |

   (Animated GIFs work too: `walk.gif`, `dance_spin.gif`.)
2. Right-click a buddy > **Character > Buddy Studio...**, open **Buddies** and press
   **New buddy...**. Type a name, choose **Start from: Pictures or GIFs from my computer**, press
   **OK** and pick all your files at once.
3. Open the **Animations** tab. Your buddy is picked; choose **walk** on the left. Check that
   **Columns in the picture** and **Rows in the picture** match your sheet (tick **Show the whole
   picture** to see the grid over it), set **Frames per second**, and press **Play**.
4. If the buddy floats or sinks, tick **Set the feet myself (click the picture)** and click
   between its feet. Press **Save**. The buddy on your desktop changes straight away.

   ![The Animations tab](tutorials/animations.png)
5. Open **Preview**, pick your buddy and choose **Spin** under **Do** to watch it dance. Your
   dance is also in the buddy's right-click menu, under **Dance move**.

   ![The Preview tab](tutorials/preview.png)

Every file name and setting is listed in [MAKING_CHARACTERS.md](MAKING_CHARACTERS.md).

## 3. Change a buddy that came with the app

The buddies that come with Buddy Studio Desktop can't be changed where they are, so you change a copy.

1. In Buddy Studio's **Buddies** tab, pick **Kori** and press **Make an editable copy...**. Keep
   the name or type a new one; press **OK**. The copy is in your own characters folder.
2. With the copy picked, open **Animations**, choose **walk**, and press **Replace this
   animation's pictures...**. Pick your new walk (a sprite sheet or a GIF). The other animations,
   the name and the settings stay as they were.
3. Press **Play** to check it. Right-click a buddy > **Character** and pick the copy.

*Doing it in bulk?* The inbox updates buddies by their folder name. Make a folder named `kori`
holding only your new files (for example `walk.gif`) and drop it in the inbox: if your characters
folder has a `kori` folder, that buddy gets the new walk; if not, a copy of the Kori that comes
with the app is made with it, and replaces the original in the Character menu. (A copy made with
**Make an editable copy...** is named after what you typed, such as `copy-of-kori`; name the inbox
folder the same to update that one.)

## 4. Pictures from an AI

1. In Buddy Studio, open **AI prompts**. Describe your buddy: name, what it looks like,
   personality, art style and main colours.
2. Choose **Prompt for: A character reference sheet**, press **Write the prompt** and then
   **Copy to clipboard**. Paste it into the AI image tool you use, and keep the best picture.
3. Choose an animation (for example **walk**), write its prompt, and generate it, showing the AI
   your reference picture too. Save the result under the file name at the end of the prompt,
   such as `walk_8x1.png`.
4. Back in **Buddies**, pick your buddy and press **Add sprites to this buddy...**, then check it in
   **Animations** (AI pictures rarely fit the grid perfectly).

![The AI prompts tab](tutorials/ai-prompts.png)

Nothing is sent to an AI unless you add your own key in the **AI keys** tab; then two buttons can
write the description and (with Gemini) draw the picture for you, after asking each time. See
[AI_PROMPTS.md](AI_PROMPTS.md).

## 5. Share your buddy

**As an animated GIF** (for a chat or a web page):

1. Buddy Studio > **Export GIF / PNG**. Pick the buddy.
2. **What to export**: *An animation, exactly as drawn* (pick which one), or *A performance (the
   buddy doing a move)* to record it dancing, with its shadow and sparkles.
3. **Format**: *Animated GIF*. Press **Export**, then **Open export folder**.

![The Export tab](tutorials/export.png)

**As a buddy someone else can use:** in the **Buddies** tab press **Open its folder**, zip that
folder, and send the .zip. Your friend drags it onto one of their buddies.

## 6. Your own branded app

For people turning Buddy Studio Desktop into an app of their own. You need the Godot project and a GitHub
account.

1. **Name it.** In Buddy Studio's **Labels** tab (run from the Godot editor), change `app.name`,
   choose **Save for: The project (ships with every build)** and **Save**. Rename anything else the same way.
2. **Your buddies.** Put your characters in `characters/` and set `default_character` in
   `config/buddy_config.json` to the one a new user starts with.
3. **What users can do.** Switch features on or off in `config/buddy_config.json` (Buddy Studio,
   the inbox, dropped files, AI keys, menu items). Every setting there is explained.
4. **Your help pages.** Rewrite the text files in `config/help/`.
5. **Build it.** Push to GitHub: every push builds Windows, Linux, macOS, Web and Android. To
   publish, tag a version: `git tag v1.0.0 && git push origin v1.0.0` makes a GitHub Release with
   all the downloads.

The full checklist (icon, user folder, credits, store IDs) is in
[EXTENDING.md, "Making it your own app"](EXTENDING.md#10-making-it-your-own-app), and every setting
is in [CUSTOMIZING.md](CUSTOMIZING.md).
