class_name Labels
## Every piece of text the app shows, in one place, so all of it can be renamed or translated
## without touching code.
##
## [b]How it works.[/b] Each label has a key (such as [code]"menu.quit"[/code]) and a default
## text in [constant DEFAULTS] below. When the app starts, [BuddyConfig] reads two optional files
## and lays them over the defaults, later ones winning:
## [br]1. [code]res://config/labels.json[/code]: ships inside every build (for game makers).
## [br]2. [code]user://labels.json[/code]: this computer only (written by Buddy Studio's Labels tab).
## [br]Both are plain JSON objects of [code]"key": "text"[/code] pairs. Keys that are missing simply
## keep their default, so a file only needs the labels you want to change.
##
## [b]Placeholders.[/b] Some labels contain words in braces, such as [code]{name}[/code] or
## [code]{bpm}[/code]. The app fills those in. Keep them in your own text if you want the value
## shown; leave them out if you do not.
##
## [b]Dance moves.[/b] Each built-in move can be renamed with the key [code]"move.<id>"[/code],
## for example [code]"move.moonwalk": "Space Glide"[/code]. A character's own dances are named in
## its [code]character.json[/code] instead (see docs/MAKING_CHARACTERS.md).
##
## [b]Using it in code.[/b]
## [codeblock]
## button.text = Labels.text("studio.save")
## label.text = Labels.text("menu.tempo_bpm", {"bpm": 120})
## [/codeblock]
## Add a new key to [constant DEFAULTS] whenever you add text to the UI; the automatic tests
## check that every key used in a script is listed here.

## The text of every label, before anything renames it. Grouped by where it appears.
const DEFAULTS := {
	# ---- The app ---------------------------------------------------------------------------
	"app.name": "Buddy Studio Desktop",
	"app.embedded_help": "Buddy Studio Desktop lives on your desktop, not inside the Godot editor.\n\nTo let it out:\n1. Stop the project (F8).\n2. Click \"Game\" at the top of the editor.\n3. Open the menu at the right-hand end of the bar (three dots).\n4. Untick \"Embed Game on Next Play\".\n5. Press F5 again. The mate drops in at the bottom of your screen.",
	"app.report_title": "{app} characters",
	"app.import_title": "Add a buddy",
	"app.import_done": "Added: {names}",
	"app.import_failed": "Could not add it:\n{reason}",
	"app.studio_title": "Buddy Studio",
	"app.settings_title": "{app} - Settings",
	"app.help_title": "{app} - Help",
	"app.achievement_unlocked": "Achievement unlocked",

	# ---- The right-click menu ---------------------------------------------------------------
	"menu.dance": "Dance!",
	"menu.stop_dancing": "Stop dancing",
	"menu.dance_move": "Dance move",
	"menu.routine": "Routine",
	"menu.moves_to_use": "Moves to use",
	"menu.own_dances": "{name}'s own dances",
	"menu.built_in_moves": "Built-in moves",
	"menu.all_moves_on": "Switch them all back on",
	"menu.party": "Dance party (everyone, non-stop)",
	"menu.tempo": "Tempo",
	"menu.tempo_bpm": "{bpm} BPM",
	"menu.sit": "Sit down",
	"menu.nap": "Take a nap",
	"menu.wander": "Wander around",
	"menu.auto_dance": "Dance on its own",
	"menu.gravity": "Fall to the floor when dropped",
	"menu.effects": "Notes and sparkles",
	"menu.character": "Character",
	"menu.character_broken": "{name} (could not load, see log)",
	"menu.studio": "Buddy Studio...",
	"menu.import": "Add a buddy from a file...",
	"menu.open_characters_folder": "Open characters folder",
	"menu.open_inbox": "Open inbox folder",
	"menu.reload_characters": "Reload characters",
	"menu.check_characters": "Check characters...",
	"menu.size": "Size",
	"menu.size_percent": "{percent}%",
	"menu.add_mate": "Add another mate",
	"menu.remove_mate": "Remove this mate",
	"menu.always_on_top": "Always on top",
	"menu.click_through": "Click through empty space",
	"menu.ghost": "Let every click through",
	"menu.settings": "Settings...",
	"menu.help": "Help...",
	"menu.about": "About {app}...",
	"menu.quit": "Quit",
	"menu.call_back": "Call the mates back",

	# ---- Routines (named lists of moves, see engine/routine.gd) -----------------------------
	"routine.disco_fever": "Disco Fever",
	"routine.street": "Street",
	"routine.acrobat": "Acrobat",
	"routine.chill": "Chill",

	# ---- Buddy Studio: tabs and shared buttons ------------------------------------------------
	"studio.tab_settings": "Settings",
	"studio.tab_buddies": "Buddies",
	"studio.tab_animations": "Animations",
	"studio.tab_preview": "Preview",
	"studio.tab_export": "Export GIF / PNG",
	"studio.tab_ai": "AI prompts",
	"studio.tab_keys": "AI keys",
	"studio.tab_labels": "Labels",
	"studio.tab_help": "Help",
	"studio.help_search": "Search the help",
	"studio.help_none": "No page mentions that.",
	"studio.search_guessed": "Nothing has \"{typed}\". Showing \"{found}\".",
	"studio.help_button": "Help",
	"studio.help_back": "Settings",

	# ---- The in-app help: the About and credits page (see toolkit/help_pages.gd) -----------------
	"help.about_title": "About and credits",
	"help.about_heading": "About {app}",
	"help.about_intro": "{app} is a little buddy that lives on your desktop and dances, and a toolkit for making buddies of your own.",
	"help.about_version": "Version",
	"help.about_made_by": "Made by",
	"help.about_contact": "Contact",
	"help.about_more": "For more information, questions, ideas or custom buddies, e-mail {email}.",
	"help.about_thanks_heading": "Thanks",
	"help.about_thanks": "Remix, Kori, Ember, Pebble, Scarecrow, Jester, Lark, Rowan, Biscuit, Twiga and Kibo are original characters made for {app}. Sherlock, Dracula and Frankie are chibi versions of public-domain characters from the stories of Arthur Conan Doyle, Bram Stoker and Mary Shelley. {app} is built with the Godot engine.",
	"help.about_ai_heading": "Made with AI",
	"help.about_ai": "Most of {app}'s code, its help and guides, and the scripts that make the pictures of its buddies were written by Claude, Anthropic's AI model, working in Claude Code with {author}, who directed the work. Pebble, Lark, Rowan, Biscuit, Sherlock and Dracula are made from pictures {author} made with an AI image generator, and Twiga and Kibo from an AI-generated picture {author} supplied: a script cuts each picture into parts and animates them like a cut-out puppet. Scarecrow, Jester and Frankie follow AI-generated reference pictures, which are not in the app; they, Kori and Ember are drawn by scripts, out of shapes, and Remix by the app's own code. No AI sound or video generator was used.",
	"help.about_ai_in_app": "{app} itself only uses AI if you add your own Google Gemini or Anthropic Claude key in Buddy Studio's AI keys tab, and then only when you press a button that says so.",
	"help.about_ai_none": "This version of {app} has no AI features: it never contacts an AI service.",
	"help.about_licenses": "The licenses of the Godot engine and the other open-source parts {app} is built from are on the \"Open-source licenses\" page.",
	"help.licenses_title": "Open-source licenses",
	"help.licenses_heading": "Open-source licenses",
	"help.licenses_intro": "{app} is built with the Godot engine and the open-source libraries below. Their licenses ask for these notices to go with every copy of the app. Thank you to everyone who made them.",
	"help.licenses_components": "Libraries inside the Godot engine",
	"help.licenses_texts": "The license texts",
	"help.licenses_steamworks": "The Steam features use the Steamworks SDK, (c) Valve Corporation, under the Steamworks SDK Access Agreement.",
	"studio.ok": "OK",
	"studio.cancel": "Cancel",
	"studio.save": "Save",
	"studio.browse": "Browse...",
	"studio.close": "Close",
	"studio.copy": "Copy to clipboard",
	"studio.copied": "Copied to the clipboard.",
	"studio.working": "Working...",

	# ---- The Settings page (tools/studio/settings_tab.gd) ----------------------------------------
	"settings.mate": "This mate",
	"settings.character": "Character",
	"settings.size": "Size",
	"settings.edit_character": "Edit this character...",
	"settings.touch_help": "Tap the mate to poke it, double-tap to make it dance, drag it to carry it, and hold a finger on it for the menu.",
	"settings.behaviour": "What the mates do",
	"settings.tempo": "Tempo",
	"settings.collide": "Mates bump into each other",
	"settings.window": "On the desktop",
	"settings.characters": "Your characters",
	"settings.characters_saved_in": "Characters you add or make are saved in:",
	"settings.open_folder": "Open folder",
	"settings.copy_path": "Copy path",
	"settings.change_folder": "Change...",
	"settings.change_folder_title": "Choose a folder for your characters",
	"settings.usual_folder": "Use the usual folder",
	"settings.folder_changed": "Your characters are now saved in {path}",
	"settings.add_character": "Add a character from a file...",
	"settings.reloaded": "Found {count} characters.",
	"settings.saving": "Saving",
	"settings.auto_save": "Save changes as I make them",
	"settings.auto_save_off": "Changes now last until you quit, unless you press \"Save now\".",
	"settings.save_now": "Save now",
	"settings.reset": "Reset to defaults",
	"settings.reset_confirm": "Put the tempo, every switch and the moves back to how they started?\n\nYour characters and mates are kept.",
	"settings.saved_in": "Settings are saved in:",
	"settings.status_saved": "Saved.",
	"settings.status_saved_to": "Saved to {path}",
	"settings.status_unsaved": "Not saved yet.",
	"settings.status_reset": "Everything is back to its default.",
	"settings.status_throwaway": "This run was started without saved settings, so nothing here is saved.",
	"settings.frame_rate": "Smoothness",
	"settings.fps_value": "{fps} frames a second",
	"settings.fps_screen": "As smooth as the screen",
	"settings.autostart": "Start when I log in",
	"settings.autostart_note": "{app} starts by itself each time you log in to this computer.",
	"settings.autostart_on": "{app} will start when you log in.",
	"settings.autostart_off": "{app} will no longer start when you log in.",
	"settings.ghost_note": "Clicks go past the mates to what is underneath, and a mate fades while the pointer is near it. Use {app}'s icon by the clock to switch it off again.",
	"settings.pause_for_fullscreen": "Hide during full-screen games and videos",
	"settings.pause_note": "The mates on that screen step aside and rest until it closes. {app} only looks at which window is in front, about once a second: nothing is added to the game.",
	"settings.battery_saver": "Save power on battery",
	"settings.ui_scale": "Interface size",
	"settings.ui_scale_auto": "Like the screen",
	"settings.ui_scale_value": "{percent}%",
	"settings.workshop_browse": "Find more on the Steam Workshop",
	"settings.achievements": "Achievements",
	"settings.achievements_count": "{count} of {total} unlocked.",
	"settings.achievements_steam": "They are on Steam too.",
	"settings.achievement_hidden": "a secret until you find it",
	"settings.achievement_done": "Unlocked",

	# ---- Buddy Studio: Buddies tab ------------------------------------------------------------
	"studio.buddies_heading": "Your buddies",
	"studio.new_buddy": "New buddy...",
	"studio.import_folder": "Import folder...",
	"studio.import_files": "Import files (PNG, GIF, ZIP)...",
	"studio.add_sprites": "Add sprites to this buddy...",
	"studio.duplicate": "Make an editable copy...",
	"studio.rename": "Rename...",
	"studio.delete": "Delete...",
	"studio.open_folder": "Open its folder",
	"studio.reload": "Reload list",
	"studio.where_workshop": "from the Steam Workshop",
	"studio.workshop_share": "Share on the Steam Workshop...",
	"studio.workshop_update": "Update it on the Steam Workshop...",
	"studio.workshop_title": "Share {name} on the Steam Workshop",
	"studio.workshop_item_title": "Title",
	"studio.workshop_description": "Description",
	"studio.workshop_visibility": "Who can see it",
	"studio.workshop_public": "Everyone",
	"studio.workshop_friends": "My Steam friends",
	"studio.workshop_private": "Only me",
	"studio.workshop_unlisted": "Anyone with the link",
	"studio.workshop_note": "What changed (for an update)",
	"studio.workshop_terms": "By sharing it you agree to the Steam Workshop terms of service. Only share pictures you made or are allowed to share.",
	"studio.workshop_terms_link": "Read the terms",
	"studio.workshop_send": "Share",
	"studio.workshop_preparing": "Getting {name} ready to share...",
	"studio.workshop_sending": "Sharing: {percent}%",
	"studio.workshop_done": "{name} is on the Steam Workshop.",
	"studio.workshop_agreement": "{name} was sent, but nobody else can see it until you accept the Steam Workshop agreement on its page, which is opening in Steam now.",
	"studio.workshop_failed": "Could not share {name}: {reason}",
	"studio.workshop_read_only": "{name} came from the Steam Workshop, so Steam looks after its files. Make an editable copy to change it.",
	"studio.check": "Check its files",
	"studio.check_hint": "Press \"Check its files\" for a report on this buddy's pictures and animations.",
	"studio.where_builtin": "comes with the app",
	"studio.where_user": "your folder",
	"studio.kind_drawn": "drawn in code",
	"studio.kind_pictures": "pictures",
	"studio.new_title": "New buddy",
	"studio.new_name": "Name",
	"studio.new_start": "Start from",
	"studio.new_from_template": "The example pictures (replace them later)",
	"studio.new_from_files": "Pictures or GIFs from my computer",
	"studio.new_from_drawn": "Drawn in code (needs the Godot editor)",
	"studio.new_where": "Save it in",
	"studio.rename_title": "Rename buddy",
	"studio.duplicate_title": "Copy of {name}",
	"studio.delete_confirm": "Move \"{name}\" to the recycle bin?\n{folder}",
	"studio.read_only": "{name} lives in a read-only place. Make an editable copy first.",
	"studio.done_created": "Created {name} in {folder}.",
	"studio.done_renamed": "Renamed to {name}.",
	"studio.done_deleted": "Moved {name} to the recycle bin.",
	"studio.drop_hint": "Tip: drag pictures, GIFs, folders or ZIP files onto this window to add them.",

	# ---- Buddy Studio: Animations tab ---------------------------------------------------------
	"studio.anim_add_pictures": "Add pictures...",
	"studio.anim_replace": "Replace this animation's pictures...",
	"studio.anim_export": "Export this animation...",
	"studio.anim_prompt": "AI prompt for this animation",

	# ---- The animation editor (tools/animation_editor.gd) ---------------------------------------
	"editor.title": "{app} - animation editor",
	"editor.character": "Character",
	"editor.animations": "Animations",
	"editor.new_name_hint": "new name, e.g. dance_spin",
	"editor.add": "Add animation",
	"editor.remove": "Remove animation",
	"editor.play": "Play",
	"editor.pause": "Pause",
	"editor.frame_of": "Frame {frame} of {count}",
	"editor.show_sheet": "Show the whole picture",
	"editor.heading_character": "The character",
	"editor.name": "Name in the menu",
	"editor.height": "Height on screen (pixels)",
	"editor.facing": "The artwork faces",
	"editor.facing_right": "right",
	"editor.facing_left": "left",
	"editor.pixel_art": "Pixel art (keep hard edges)",
	"editor.fps": "Usual frames per second",
	"editor.heading_animation": "This animation",
	"editor.picture": "Picture (or folder of frames)",
	"editor.folder_of_frames": "{name}  (folder of frames)",
	"editor.columns": "Columns in the picture",
	"editor.rows": "Rows in the picture",
	"editor.start": "First cell (0 = top left)",
	"editor.count": "Frames used (0 = all the rest)",
	"editor.clip_fps": "Frames per second (0 = usual)",
	"editor.loop": "Repeat (loop)",
	"editor.menu_name": "Name in the Dance move menu",
	"editor.menu_name_hint": "for dances; empty = from its name",
	"editor.scale": "Size (1 = same as idle)",
	"editor.heading_feet": "Feet",
	"editor.own_feet": "Set the feet myself (click the picture)",
	"editor.feet_x": "Feet: pixels from the left",
	"editor.feet_y": "Feet: pixels from the top",
	"editor.heading_timing": "Timing of single frames",
	"editor.frame_ms": "This frame lasts (milliseconds)",
	"editor.same_time": "Give every frame the same time again",
	"editor.rename": "Rename animation",
	"editor.rename_caption": "New name (walk, sit, dance_spin...)",
	"editor.undo": "Undo",
	"editor.unsaved": "Not saved yet",
	"editor.unsaved_title": "Changes not saved",
	"editor.unsaved_question": "{name} has changes that are not saved yet. Save them first?",
	"editor.discard": "Don't save",
	"editor.fps_per_frame": "Every frame has a time of its own. Press \"Give every frame the same time again\" to use frames per second.",
	"editor.no_animations": "No animations yet. Type a name under the list (idle, walk, dance_spin...) and press \"Add animation\", then choose its picture.",

	# ---- The character preview (tools/character_preview.gd) -------------------------------------
	"preview.title": "{app} - character preview",
	"preview.character": "Character",
	"preview.do": "Do",
	"preview.tempo": "Tempo",
	"preview.size": "Size",
	"preview.show_feet": "Show feet",
	"preview.check": "Check character",
	"preview.report_hint": "Press \"Check character\" for a report on the character's files.",
	"preview.stand": "Stand",
	"preview.walk": "Walk to and fro",
	"preview.sit": "Sit",
	"preview.nap": "Nap",
	"preview.drop": "Drop from above",
	"preview.random": "Random dances",
	"preview.dances": "Dances",

	# ---- Buddy Studio: Export tab ---------------------------------------------------------------
	"studio.export_heading": "Export animations as GIF or PNG",
	"studio.export_character": "Buddy",
	"studio.export_source": "What to export",
	"studio.export_source_clip": "An animation, exactly as drawn",
	"studio.export_source_show": "A performance (the buddy doing a move)",
	"studio.export_clip": "Animation",
	"studio.export_all_clips": "(every animation)",
	"studio.export_action": "Move",
	"studio.action_random": "Random dances",
	"studio.action_stand": "Stand",
	"studio.action_walk": "Walk",
	"studio.action_sit": "Sit",
	"studio.action_nap": "Nap",
	"studio.export_seconds": "Length (seconds)",
	"studio.export_fps": "Frames per second",
	"studio.export_format": "Format",
	"studio.export_gif": "Animated GIF",
	"studio.export_sheet": "PNG sprite sheet",
	"studio.export_frames": "PNG frames (one file each)",
	"studio.export_scale": "Size (%)",
	"studio.export_columns": "Sheet columns",
	"studio.export_transparent": "Transparent background",
	"studio.export_background": "Background colour",
	"studio.export_folder": "Save to folder",
	"studio.export_go": "Export",
	"studio.export_open": "Open export folder",
	"studio.export_preview_hint": "The exported animation plays here.",
	"studio.export_done": "Saved {path}",
	"studio.export_failed": "Export failed: {reason}",

	# ---- Buddy Studio: AI prompts tab -----------------------------------------------------------
	"studio.ai_heading": "Write a prompt for your favourite AI image tool",
	"studio.ai_note": "Nothing here calls an AI or costs anything. Copy the prompt into any image generator you already use, save what it makes, then add it with Buddies > Add sprites.",
	"studio.ai_name": "Buddy name",
	"studio.ai_description": "What it looks like",
	"studio.ai_personality": "Personality",
	"studio.ai_style": "Art style",
	"studio.ai_colours": "Main colours",
	"studio.ai_background": "Background",
	"studio.ai_bg_transparent": "Transparent",
	"studio.ai_bg_green": "Solid green (removed automatically)",
	"studio.ai_frame_size": "Frame size (pixels)",
	"studio.ai_what": "Prompt for",
	"studio.ai_new_dance": "...or a new dance called",
	"studio.ai_kind_gif": "Animated GIF (for video and animation AIs)",
	"studio.ai_reference": "A character reference sheet",
	"studio.ai_whole_pack": "Every animation (one prompt each)",
	"studio.ai_columns": "Columns",
	"studio.ai_rows": "Rows",
	"studio.ai_generate": "Write the prompt",
	"studio.ai_save": "Save next to the buddy",
	"studio.ai_saved": "Saved {path}",
	"studio.ai_own_key": "With your own AI key (optional)",
	"studio.ai_no_key": "Add your own Google Gemini or Anthropic key in the AI keys tab to use these buttons. Without one, nothing here contacts an AI.",
	"studio.ai_text_only": "Your Anthropic key can write the description. Drawing pictures needs a Google Gemini key.",
	"studio.ai_key_ready": "These buttons use your own key and are billed to your account by the provider.",
	"studio.ai_improve": "Write the description with my AI",
	"studio.ai_draw": "Draw this picture with Gemini",
	"studio.ai_confirm": "This sends the prompt to {provider} with your own key. The provider may charge your account for it.\n\nSend it?",
	"studio.ai_improved": "{provider} wrote the description. Change anything you like, then write the prompt.",
	"studio.ai_one_picture": "Pick one picture to draw (the reference sheet or one animation), not every animation at once.",
	"studio.ai_drawn_check": "Drawn by Gemini as {file}. AI pictures rarely line up with the grid exactly: check the frames in the Animations tab.",

	# ---- Buddy Studio: AI keys tab ------------------------------------------------------------
	"studio.keys_heading": "Your own AI key (optional)",
	"studio.keys_note": "The toolkit comes with no key and never uses AI by itself. If you have your own Google Gemini or Anthropic key, paste it here: the AI prompts tab can then write descriptions and (with Gemini) draw pictures, and asks you first every time. Requests go straight from this computer to the provider, who bills your account.",
	"studio.keys_paste": "Paste your key here",
	"studio.keys_show": "Show",
	"studio.keys_remove": "Remove",
	"studio.keys_test": "Test",
	"studio.keys_get": "Get a key...",
	"studio.keys_none": "No key added.",
	"studio.keys_saved": "Key saved on this computer: {key}",
	"studio.keys_from_env": "Using the key in the {variable} environment variable: {key}",
	"studio.keys_model_text": "Model for text",
	"studio.keys_model_image": "Model for pictures",
	"studio.keys_model_other": "Other (type its name)...",
	"studio.keys_refresh": "Refresh the list",
	"studio.keys_models_builtin": "The built-in list of models. Save your key (or press Refresh) to get the latest from {provider}; listing models is free.",
	"studio.keys_models_fetched": "The latest models from {provider}, as of {date}.",
	"studio.keys_models_failed": "Could not get the latest models, so the list is as before. ({reason})",
	"studio.keys_models_updated": "Got {count} models from {provider}.",
	"studio.keys_claude_text_only": "Claude writes text only, so it is used for descriptions, not pictures.",
	"studio.keys_text_provider": "Write descriptions with",
	"studio.keys_where": "Keys are kept only on this computer, encrypted, in {path}. They are never put in buddies, exports, logs or builds.",
	"studio.keys_done_saved": "Saved your {provider} key.",
	"studio.keys_done_removed": "Removed your {provider} key from this computer.",
	"studio.keys_test_ok": "Your {provider} key works.",

	# ---- Buddy Studio: Labels tab ---------------------------------------------------------------
	"studio.labels_heading": "Rename anything the app shows",
	"studio.labels_filter": "Search",
	"studio.labels_key": "Label",
	"studio.labels_default": "Default",
	"studio.labels_yours": "Your text",
	"studio.labels_target": "Save for",
	"studio.labels_target_user": "This computer",
	"studio.labels_target_project": "The project (ships with every build)",
	"studio.labels_reset": "Reset all",
	"studio.labels_saved": "Saved {count} renamed labels to {path}. The menu uses them straight away.",

}

# Labels laid over DEFAULTS by BuddyConfig: key -> text.
static var _overrides: Dictionary = {}


## The text for [param key], with any [code]{placeholders}[/code] filled in from [param values].
## [param fallback] is used for keys that are not in [constant DEFAULTS] (such as
## [code]"move.<id>"[/code]); without one, the key itself is shown, so a missing label is
## easy to spot.
static func text(key: String, values: Dictionary = {}, fallback: String = "") -> String:
	var result := _raw(key, fallback)
	if not result.contains("{"):
		return result  # nothing to fill in
	# "{app}" is always available, so any label can mention the app's (renamable) name.
	var filled := values.duplicate()
	if not filled.has("app"):
		filled["app"] = app_name()
	return result.format(filled)


## The app's name, as it is shown in window titles and dialogs. (Read without filling in
## placeholders, so a name that happens to contain "{app}" cannot loop forever.)
static func app_name() -> String:
	return _raw("app.name", "")


## The text of a label before placeholders are filled in: the renamed text, else the
## default, else [param fallback], else the key itself.
static func _raw(key: String, fallback: String) -> String:
	var override: Variant = _overrides.get(key)
	if override is String:
		return override
	if DEFAULTS.has(key):
		return DEFAULTS[key]
	if fallback != "":
		return fallback
	return key


## The menu name of a dance move. Built-in moves can be renamed with "move.<id>"; a
## character's own dances keep the name from its character.json.
static func move_name(move: DanceMove) -> String:
	if move.clip != "":
		return move.display_name
	return text("move." + move.id, {}, move.display_name)


## Replaces every renamed label at once (BuddyConfig calls this after reading the files).
static func set_overrides(overrides: Dictionary) -> void:
	_overrides = {}
	for key: Variant in overrides.keys():
		if key is String and overrides[key] is String:
			_overrides[key] = overrides[key]


## The labels renamed so far: key -> text.
static func overrides() -> Dictionary:
	return _overrides.duplicate()


## Every label that can be renamed, as [code][key, default text][/code] pairs, sorted by key.
## This is [constant DEFAULTS] plus one "move.<id>" entry for every built-in dance move.
static func entries() -> Array:
	var list: Array = []
	for key: String in DEFAULTS.keys():
		list.append([key, DEFAULTS[key]])
	for move in Moves.all():
		list.append(["move." + move.id, move.display_name])
	list.sort_custom(func(a: Array, b: Array) -> bool: return (a[0] as String) < (b[0] as String))
	return list


## The default text of [param key] ("" for a key nobody knows).
static func default_text(key: String) -> String:
	if DEFAULTS.has(key):
		return DEFAULTS[key]
	if key.begins_with("move."):
		var move := Moves.find(key.trim_prefix("move."))
		if move != null:
			return move.display_name
	return ""
