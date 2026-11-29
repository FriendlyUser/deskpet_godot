extends HSplitContainer
## BUDDY STUDIO, AI prompts tab: writes prompts to paste into any AI image or animation tool, so
## a buddy's pictures can be made without drawing them by hand.
##
## [b]No AI is built in, nothing is sent anywhere, and nothing here costs anything.[/b] The user
## copies the prompt into whatever AI they already use, saves the picture it makes under the
## file name the prompt gives, and adds it with Buddies > Add sprites (or drops it on a mate).
## The wording comes from [AiPrompt], which game makers can change in config/ai_prompts.json.
##
## The answers (name, look, style...) are kept in the buddy's folder (_ai/brief.json), so its
## prompts stay the same from one animation to the next.
##
## [b]Optional: the user's own key.[/b] If the user has added their own Google Gemini or
## Anthropic key in the AI keys tab, two more buttons appear: one asks their AI to write the
## description, the other asks Gemini to draw the picture for the prompt and adds it to the
## buddy. Both ask first, because the provider bills the user's own account. Without a key
## they only say where to add one. (Hidden entirely when config/buddy_config.json has
## "allow_api_keys": false.)

var _studio: Node
var _folder := ""  # the buddy whose brief is shown ("" for none)
var _keys := PackedStringArray()  # what the "Prompt for" list offers, after its first two entries
var _loading := false

var _name: LineEdit
var _description: TextEdit
var _personality: LineEdit
var _style: OptionButton
var _style_custom: LineEdit
var _colours: LineEdit
var _background: OptionButton
var _frame_size: SpinBox
var _what: OptionButton
var _new_dance: LineEdit
var _kind: OptionButton
var _columns: SpinBox
var _rows: SpinBox
var _output: TextEdit
var _client: AiClient
var _improve: Button
var _draw: Button
var _key_note: Label


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	studio.selection_changed.connect(_on_selection)
	_client = AiClient.new()
	add_child(_client)
	_build()
	# (The tab is built the first time it is shown, so it asks the Studio what is picked.)
	_on_selection(studio.selected())
	# Keys can be added in another tab, so the buttons are checked whenever this tab is shown.
	visibility_changed.connect(_update_key_buttons)


func _build() -> void:
	split_offset = 520
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(500, 0)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var form := VBoxContainer.new()
	form.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	form.add_theme_constant_override("separation", 6)
	scroll.add_child(form)

	form.add_child(StudioUI.heading(Labels.text("studio.ai_heading")))
	form.add_child(StudioUI.note(Labels.text("studio.ai_note")))
	_name = StudioUI.line_edit()
	StudioUI.field(form, Labels.text("studio.ai_name"), _name)
	_description = TextEdit.new()
	_description.custom_minimum_size = Vector2(0, 90)
	_description.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	form.add_child(StudioUI.label(Labels.text("studio.ai_description")))
	form.add_child(_description)
	_personality = StudioUI.line_edit()
	StudioUI.field(form, Labels.text("studio.ai_personality"), _personality)
	_style = StudioUI.options(AiPrompt.STYLES)
	_style.add_item("...")
	_style.fit_to_longest_item = false
	_style.item_selected.connect(func(index: int) -> void: _style_custom.visible = index == AiPrompt.STYLES.size())
	StudioUI.field(form, Labels.text("studio.ai_style"), _style)
	_style_custom = StudioUI.line_edit()
	_style_custom.visible = false
	form.add_child(_style_custom)
	_colours = StudioUI.line_edit()
	StudioUI.field(form, Labels.text("studio.ai_colours"), _colours)
	_background = StudioUI.options([Labels.text("studio.ai_bg_transparent"), Labels.text("studio.ai_bg_green")])
	StudioUI.field(form, Labels.text("studio.ai_background"), _background)
	_frame_size = StudioUI.spin(32, 1024, 16, 256)
	StudioUI.field(form, Labels.text("studio.ai_frame_size"), _frame_size)

	_what = OptionButton.new()
	_what.item_selected.connect(_on_what_selected)
	StudioUI.field(form, Labels.text("studio.ai_what"), _what)
	_new_dance = StudioUI.line_edit("", "dance_wave")
	_new_dance.text_changed.connect(func(_t: String) -> void: _on_what_selected(_what.selected))
	StudioUI.field(form, Labels.text("studio.ai_new_dance"), _new_dance)
	_kind = StudioUI.options([Labels.text("studio.export_sheet"), Labels.text("studio.ai_kind_gif")])
	StudioUI.field(form, Labels.text("studio.export_format"), _kind)
	_columns = StudioUI.spin(1, 32, 1, 8)
	StudioUI.field(form, Labels.text("studio.ai_columns"), _columns)
	_rows = StudioUI.spin(1, 32, 1, 1)
	StudioUI.field(form, Labels.text("studio.ai_rows"), _rows)
	var buttons := HBoxContainer.new()
	var write := StudioUI.button(Labels.text("studio.ai_generate"), _write_prompt)
	write.custom_minimum_size = Vector2(170, 40)
	buttons.add_child(write)
	buttons.add_child(StudioUI.button(Labels.text("studio.copy"), func() -> void: _studio.copy_to_clipboard(_output.text)))
	buttons.add_child(StudioUI.button(Labels.text("studio.ai_save"), _save_prompt))
	form.add_child(buttons)

	# With the user's own key (optional).
	if BuddyConfig.current().allow_api_keys:
		form.add_child(StudioUI.heading(Labels.text("studio.ai_own_key")))
		_key_note = StudioUI.note("")
		form.add_child(_key_note)
		var ai_buttons := HBoxContainer.new()
		_improve = StudioUI.button(Labels.text("studio.ai_improve"), _ask_to_improve)
		ai_buttons.add_child(_improve)
		_draw = StudioUI.button(Labels.text("studio.ai_draw"), _ask_to_draw)
		ai_buttons.add_child(_draw)
		form.add_child(ai_buttons)
		_update_key_buttons()

	_output = TextEdit.new()
	_output.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_output.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	add_child(_output)


# ---- The buddy's brief --------------------------------------------------------------------------

func _on_selection(info: CharacterLibrary.CharacterInfo) -> void:
	_folder = info.folder if info != null and not info.drawn else ""
	var brief := AiPrompt.load_brief(_folder) if _folder != "" else AiPrompt.Brief.new()
	if info != null and _folder == "":
		brief.name = info.display_name
	_show_brief(brief)
	# What to write a prompt for: a reference sheet, the whole buddy, then each animation.
	_keys = AiPrompt.standard_keys()
	if _folder != "":
		var listed: Variant = FrameExporter.clip_keys(_folder)
		if listed is PackedStringArray:
			for key in listed:
				if not _keys.has(key):
					_keys.append(key)
	_loading = true
	_what.clear()
	_what.add_item(Labels.text("studio.ai_reference"))
	_what.add_item(Labels.text("studio.ai_whole_pack"))
	for key in _keys:
		_what.add_item(key)
	_what.select(0)
	_loading = false
	_on_what_selected(0)


## Shows the prompt settings for one animation (from the Animations tab's "AI prompt" button).
func show_clip(folder: String, clip: String) -> void:
	if folder != _folder:
		for info: CharacterLibrary.CharacterInfo in _studio.library.available():
			if info.folder == folder:
				_studio.select(info)
	var index := _keys.find(clip)
	if index < 0:
		_keys.append(clip)
		_what.add_item(clip)
		index = _keys.size() - 1
	_what.select(index + 2)
	_on_what_selected(index + 2)
	_write_prompt()


func _show_brief(brief: AiPrompt.Brief) -> void:
	_name.text = brief.name
	_description.text = brief.description
	_personality.text = brief.personality
	var style_index := AiPrompt.STYLES.find(brief.style)
	_style.select(style_index if style_index >= 0 else AiPrompt.STYLES.size())
	_style_custom.text = brief.style if style_index < 0 else ""
	_style_custom.visible = style_index < 0
	_colours.text = brief.colours
	_background.select(1 if brief.background == "green" else 0)
	_frame_size.value = brief.frame_size


func _brief() -> AiPrompt.Brief:
	var brief := AiPrompt.Brief.new()
	brief.name = _name.text
	brief.description = _description.text
	brief.personality = _personality.text
	brief.style = _style_custom.text if _style.selected == AiPrompt.STYLES.size() else AiPrompt.STYLES[_style.selected]
	brief.colours = _colours.text
	brief.background = "green" if _background.selected == 1 else "transparent"
	brief.frame_size = int(_frame_size.value)
	if _folder != "":
		var facing: Variant = BuddyImporter.read_manifest(_folder).get("facing")
		brief.facing = "left" if facing is String and (facing as String).to_lower() == "left" else "right"
	return brief


## The animation the prompt is for ("" for the reference sheet or the whole buddy).
func _chosen_key() -> String:
	if _new_dance.text.strip_edges() != "":
		var typed := SpritePackLoader.normalise_key(_new_dance.text)[0] as String
		return typed if typed.begins_with("dance") else "dance_" + typed
	var index := _what.selected - 2
	return _keys[index] if index >= 0 and index < _keys.size() else ""


func _on_what_selected(_index: int) -> void:
	if _loading:
		return
	var key := _chosen_key()
	var grid := AiPrompt.recommended_grid(key if key != "" else "idle")
	_columns.value = grid[0]
	_rows.value = grid[1]
	_columns.editable = key != ""
	_rows.editable = key != ""


func _write_prompt() -> void:
	var brief := _brief()
	var key := _chosen_key()
	if key != "":
		var columns := int(_columns.value)
		var rows := int(_rows.value)
		_output.text = AiPrompt.gif_prompt(brief, key, columns, rows) if _kind.selected == 1 \
				else AiPrompt.animation_prompt(brief, key, columns, rows)
	elif _what.selected == 1:
		_output.text = AiPrompt.pack_prompt(brief, _keys)
	else:
		_output.text = AiPrompt.reference_prompt(brief)
	# The answers are kept with the buddy, so the next prompt starts from them.
	if _folder != "" and BuddyConfig.is_writable(_folder):
		AiPrompt.save_brief(_folder, brief)


# ---- With the user's own key ------------------------------------------------------------------

## Enables the AI buttons that have a key to use, and says where to add one otherwise.
func _update_key_buttons() -> void:
	if _improve == null:
		return
	var text_ok := AiKeys.has_key(AiKeys.GEMINI) or AiKeys.has_key(AiKeys.ANTHROPIC)
	var picture_ok := AiKeys.has_key(AiKeys.GEMINI)
	_improve.disabled = not text_ok
	_draw.disabled = not picture_ok
	if not text_ok:
		_key_note.text = Labels.text("studio.ai_no_key")
	elif not picture_ok:
		_key_note.text = Labels.text("studio.ai_text_only")
	else:
		_key_note.text = Labels.text("studio.ai_key_ready")


## Asks the user's AI to write the description (after asking whether to spend on it).
func _ask_to_improve() -> void:
	var provider := AiKeys.text_provider()
	if not AiKeys.has_key(provider):
		_update_key_buttons()
		return
	StudioUI.confirm(self, Labels.text("studio.ai_improve"),
		Labels.text("studio.ai_confirm", {"provider": AiKeys.NAMES[provider]}), func() -> void: _improve_description(provider))


func _improve_description(provider: String) -> void:
	_improve.disabled = true
	_studio.say(Labels.text("studio.working"))
	var reply := await _client.write_text(provider, AiPrompt.description_request(_brief()))
	_update_key_buttons()
	if reply.has("error"):
		_studio.say(str(reply["error"]), true)
		return
	_description.text = str(reply["text"]).strip_edges().trim_prefix("\"").trim_suffix("\"")
	if _folder != "" and BuddyConfig.is_writable(_folder):
		AiPrompt.save_brief(_folder, _brief())
	_studio.say(Labels.text("studio.ai_improved", {"provider": AiKeys.NAMES[provider]}))


## Asks Gemini to draw the picture for the current prompt (after asking whether to spend on it).
func _ask_to_draw() -> void:
	if not AiKeys.has_key(AiKeys.GEMINI):
		_update_key_buttons()
		return
	if _what.selected == 1 and _chosen_key() == "":
		_studio.say(Labels.text("studio.ai_one_picture"), true)
		return
	if _output.text.strip_edges() == "":
		_write_prompt()  # (a prompt already there is used as it is, edits and all)
	StudioUI.confirm(self, Labels.text("studio.ai_draw"),
		Labels.text("studio.ai_confirm", {"provider": AiKeys.NAMES[AiKeys.GEMINI]}), _draw_picture)


## Sends the prompt to Gemini, then adds the picture to the buddy under the file name the prompt
## gives (walk_8x1.png...), so the app knows its grid. A reference sheet goes in the buddy's _ai
## folder instead. Without a buddy that can be changed, the picture goes to the exports folder.
func _draw_picture() -> void:
	_draw.disabled = true
	_studio.say(Labels.text("studio.working"))
	var key := _chosen_key()
	var reply := await _client.make_image(_output.text)
	_update_key_buttons()
	if reply.has("error"):
		_studio.say(str(reply["error"]), true)
		return
	var image: Image = reply["image"]
	var file := AiPrompt.file_name_for(key, int(_columns.value), int(_rows.value)) if key != "" else "reference.png"
	var writable := _folder != "" and BuddyConfig.is_writable(_folder)
	if key == "" or not writable:
		# A reference sheet, or a buddy that cannot be changed: keep the picture to one side.
		_keep_to_one_side(image, file, writable)
		return
	_add_to_buddy(image, file)


## Saves the picture the AI drew, [param image], to one side as [param file]: in the buddy's _ai
## folder if it can be changed ([param writable]), else in the exports folder. One drawn before
## is never written over: the new one gets a name of its own ("reference (2).png"). Says where it
## went, and returns that ("" if it could not be written).
func _keep_to_one_side(image: Image, file: String, writable: bool) -> String:
	var place := _folder.path_join("_ai").path_join(file) if writable \
			else BuddyConfig.current().exports().path_join(BuddyImporter.make_id(_name.text) + "_" + file)
	DirAccess.make_dir_recursive_absolute(place.get_base_dir())
	place = BuddyImporter._free_name(place.get_base_dir(), place.get_file())
	var error := image.save_png(place)
	if error != OK:
		_studio.say(Labels.text("studio.write_failed", {"path": place}) + " (%s)" % error_string(error), true)
		return ""
	_studio.say(Labels.text("studio.ai_saved", {"path": ProjectSettings.globalize_path(place)}))
	return place


## Adds the picture the AI drew, [param image], to the buddy as [param file] (walk_8x1.png...),
## like any other sprite. Pictures that changes not saved yet in the Animations tab still use are
## not moved aside, and that tab then takes the new one in as its own Add pictures does (see
## [method BuddyStudio.report_added]).
func _add_to_buddy(image: Image, file: String) -> void:
	var temp := "user://.ai_tmp".path_join(file)
	DirAccess.make_dir_recursive_absolute(temp.get_base_dir())
	if image.save_png(temp) != OK:
		_studio.say(Labels.text("studio.write_failed", {"path": temp}), true)
		return
	var paths := PackedStringArray([temp])
	var in_use: PackedStringArray = _studio.call("pictures_in_use", _folder, paths)
	var result := BuddyImporter.add_files(_folder, paths, "", in_use)
	DirAccess.remove_absolute(temp)
	if result.ok:
		result.notes.append(Labels.text("studio.ai_drawn_check", {"file": file}))
	_studio.call("report_added", _folder, paths, [result])


## Saves the prompt as a text file in the buddy's _ai folder (which the app ignores).
func _save_prompt() -> void:
	if _output.text.strip_edges() == "":
		_write_prompt()
	if _folder == "" or not BuddyConfig.is_writable(_folder):
		_studio.say(Labels.text("studio.read_only", {"name": _name.text}), true)
		return
	var key := _chosen_key()
	var file := "prompt_%s.txt" % (key if key != "" else ("reference" if _what.selected == 0 else "all"))
	var path := _folder.path_join("_ai").path_join(file)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var out := FileAccess.open(path, FileAccess.WRITE)
	if out == null:
		_studio.say(Labels.text("studio.write_failed", {"path": path}), true)
		return
	out.store_string(_output.text + "\n")
	out.close()
	_studio.say(Labels.text("studio.ai_saved", {"path": ProjectSettings.globalize_path(path)}))
