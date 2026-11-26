# Changelog

## 1.2.0: automatic builds

### New
- **GitHub Actions** (`.github/workflows/build.yml`): every push and pull request runs the tests,
  then builds Windows, Linux, macOS (universal) and Web; a `v...` tag publishes a GitHub Release
  with all four. Optional deployment of the web build to GitHub Pages.
- `.github/actions/setup-godot`: downloads Godot and its export templates from the official
  release, with caching.

### Changed
- *Import ETC2 ASTC* is switched on (Project Settings > Rendering > Textures), which the
  universal macOS export requires. It changes nothing for this project's pictures.
- `.gitattributes` marks GIF, JPEG, ZIP and ICNS files as binary.

## 1.1.0: bring your own AI key

### New
- **AI keys** tab in Buddy Studio: each user can add their **own** Google Gemini or Anthropic
  Claude API key (hidden while typed, shown masked, Test, Remove, Get a key...), and choose the
  model for each. No key is included anywhere in the toolkit.
- Keys are kept only on the user's computer, encrypted, in `user://ai_keys.cfg`
  (`toolkit/ai_keys.gd`), never in buddies, exports, logs or builds. `GEMINI_API_KEY`,
  `GOOGLE_API_KEY` and `ANTHROPIC_API_KEY` environment variables work too.
- With a key, the AI prompts tab can **write a buddy's description** (Gemini or Claude) and
  **draw a picture with Gemini**, which is added to the buddy like any sprite. Both ask before
  sending, since the provider bills the user (`toolkit/ai_client.gd`).
- `"allow_api_keys"` in `config/buddy_config.json` switches the whole feature off for a build.
- 24 new automatic checks (offline; nothing is sent).

## 1.0.0: the Buddy Toolkit

### New
- **Buddy Studio** (`tools/buddy_studio.tscn`, or right-click a mate > Character > Buddy
  Studio...): one window with tabs for buddies, animations, preview, GIF/PNG export, AI prompts,
  labels and folders. Pictures, GIFs, folders and .zip files can be dragged onto it.
- **Drag and drop onto a mate**: pictures, animated GIFs, folders and .zip files become a new
  buddy, which the mate then shows. Also from Character > "Add a buddy from a file...".
- **Animated GIF import** in plain GDScript (`toolkit/gif_decoder.gd`): GIFs become sprite sheets
  with their exact frame timing. No Python needed any more (it still converts animated WebP).
- **GIF and PNG export** (`toolkit/gif_encoder.gd`, `toolkit/frame_exporter.gd`): any animation
  as an animated GIF, a PNG sprite sheet or one PNG per frame, at any size, transparent or over
  a colour. Recorded **performances** of any buddy, drawn ones included, doing any move.
- **The inbox**: a watched folder; anything put in it is added automatically, then moved to
  `_done` (or `_failed` with a note saying why). Can update existing buddies.
- **Add sprites / update buddies**: add pictures to a buddy, replace one animation's pictures,
  or make an editable copy of a bundled buddy. Updating keeps every other setting.
- **Safe importing** (`toolkit/buddy_importer.gd`): every change is built in a staging folder and
  loaded exactly as the app will load it before anything is replaced. Unsafe .zip entries are
  skipped.
- **AI prompts** (`toolkit/ai_prompt.gd`): prompts for any AI image or animation tool, with the
  exact grid, frame size, file name and background the app needs. Calls no AI. Kori ships with
  a sample brief; `docs/AI_PROMPTS.md` has sample prompts.
- **Every label renamable** (`app/labels.gd`, `config/labels.json`): the menu, dance moves,
  routines, messages, the animation editor, the preview and Buddy Studio.
- **Where buddies live, per build** (`app/buddy_config.gd`, `config/buddy_config.json`): search
  folders, save folder, inbox, exports and menu items, with `{user}`, `{exe}`, `{documents}` and
  `{desktop}` tokens, plus per-user settings and `--config <file>`.
- **Command line automation**: `--add-character` (with `--name`, `--update`, `--replace`,
  `--to`), `--new-character`, `--import-inbox`, `--list-characters`, `--export`, `--ai-prompt`,
  `--list-labels`, `--write-labels`. Exit codes for scripts.
- **Export presets** for Windows, Linux and macOS alongside Web, all including the config files.
- New guides: `docs/AUTOMATION.md`, `docs/CUSTOMIZING.md`, `docs/AI_PROMPTS.md`.
- 87 new automatic checks (160 in all).

### Changed
- The animation editor and the character preview also work as tabs of Buddy Studio; the editor
  gained "Add pictures..." and "Replace this animation's pictures...".
- The characters folders searched, and the default buddy, come from `config/buddy_config.json`.
- The message for a GIF in a buddy's folder now explains how to have it converted.

## 0.1.0
- First Godot version of DeskDancer, with Remix and Kori.
