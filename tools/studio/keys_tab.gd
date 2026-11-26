extends ScrollContainer
## BUDDY STUDIO, AI keys tab: where a user adds THEIR OWN Google Gemini or Anthropic Claude key.
##
## The toolkit comes with no key and never uses AI on its own. With a key added here, two
## buttons in the AI prompts tab can use it: one writes a buddy's description, the other
## (Gemini only) draws the picture for a prompt and adds it to the buddy. Each asks first,
## because the provider bills the user's account. See [AiKeys] for how keys are kept, and
## [AiClient] for what is sent.
##
## The key box hides what is typed. Saved keys are only ever shown with all but the last four
## characters hidden. Game makers can hide this tab with "allow_api_keys": false in
## config/buddy_config.json.
##
## [b]Models.[/b] Each model is picked from a list: the latest the provider offers this key,
## fetched when the key is saved or "Refresh the list" is pressed (listing models is free, and
## nothing is fetched otherwise), or the built-in [constant AiKeys.FALLBACK_MODELS] until then.
## "Other (type its name)..." allows any model the list does not have.

var _studio: Node
var _client: AiClient
# provider -> {"status": Label, "edit": LineEdit, "test": Button, "refresh": Button, "list_note": Label,
#              "models": {kind: {"picker": OptionButton, "custom": LineEdit}}}
var _rows := {}
var _text_provider: OptionButton


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	_client = AiClient.new()
	add_child(_client)
	horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_build()
	_refresh()


func _build() -> void:
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation", 10)
	add_child(column)
	column.add_child(StudioUI.heading(Labels.text("studio.keys_heading")))
	column.add_child(StudioUI.note(Labels.text("studio.keys_note")))

	for provider: String in AiKeys.PROVIDERS:
		column.add_child(_provider_card(provider))

	_text_provider = StudioUI.options([AiKeys.NAMES[AiKeys.GEMINI], AiKeys.NAMES[AiKeys.ANTHROPIC]])
	_text_provider.item_selected.connect(func(index: int) -> void:
		AiKeys.set_text_provider(AiKeys.PROVIDERS[index]))
	StudioUI.field(column, Labels.text("studio.keys_text_provider"), _text_provider)
	column.add_child(StudioUI.note(Labels.text("studio.keys_where", {"path": ProjectSettings.globalize_path(AiKeys.file_path)})))


## One provider's box: its status, the key, the buttons and its models.
func _provider_card(provider: String) -> PanelContainer:
	var card := PanelContainer.new()
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 6)
	card.add_child(box)
	var title := StudioUI.heading(AiKeys.NAMES[provider])
	box.add_child(title)
	var status := StudioUI.note("")
	box.add_child(status)

	var row := HBoxContainer.new()
	var edit := StudioUI.line_edit("", Labels.text("studio.keys_paste"))
	edit.secret = true  # what is typed is hidden
	edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(edit)
	var reveal := StudioUI.check(Labels.text("studio.keys_show"), false)
	reveal.toggled.connect(func(on: bool) -> void: edit.secret = not on)
	row.add_child(reveal)
	row.add_child(StudioUI.button(Labels.text("studio.save"), func() -> void: _save(provider)))
	row.add_child(StudioUI.button(Labels.text("studio.keys_remove"), func() -> void: _remove(provider)))
	var test := StudioUI.button(Labels.text("studio.keys_test"), func() -> void: _test(provider))
	row.add_child(test)
	row.add_child(StudioUI.button(Labels.text("studio.keys_get"), func() -> void: OS.shell_open(AiKeys.KEY_PAGES[provider])))
	box.add_child(row)
	edit.text_submitted.connect(func(_t: String) -> void: _save(provider))

	# The models: a list to pick from, and a box for a name the list does not have.
	var models := {}
	var kinds := [AiKeys.KIND_TEXT, AiKeys.KIND_IMAGE] if provider == AiKeys.GEMINI else [AiKeys.KIND_TEXT]
	for kind: String in kinds:
		var picker := OptionButton.new()
		picker.fit_to_longest_item = false
		picker.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var custom := StudioUI.line_edit("", AiKeys.DEFAULT_MODELS[provider + "/" + kind])
		custom.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		custom.visible = false
		# Kept when the name is finished (Enter, or moving on), not letter by letter: every
		# save rewrites the encrypted file, and half a name is not a model. An empty box
		# means the usual model.
		var keep := func() -> void:
			if custom.visible:
				AiKeys.set_model(provider, kind, custom.text)
		custom.text_submitted.connect(func(_text: String) -> void: keep.call())
		custom.focus_exited.connect(keep)
		picker.item_selected.connect(_on_model_picked.bind(provider, kind))
		var pair := HBoxContainer.new()
		pair.add_child(picker)
		pair.add_child(custom)
		var caption := Labels.text("studio.keys_model_text") if kind == AiKeys.KIND_TEXT else Labels.text("studio.keys_model_image")
		StudioUI.field(box, caption, pair)
		models[kind] = {"picker": picker, "custom": custom}
	var list_row := HBoxContainer.new()
	var refresh := StudioUI.button(Labels.text("studio.keys_refresh"), func() -> void: _refresh_models(provider))
	list_row.add_child(refresh)
	var list_note := StudioUI.note("")
	list_note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_row.add_child(list_note)
	box.add_child(list_row)
	if provider == AiKeys.ANTHROPIC:
		box.add_child(StudioUI.note(Labels.text("studio.keys_claude_text_only")))
	_rows[provider] = {"status": status, "edit": edit, "models": models, "test": test,
		"refresh": refresh, "list_note": list_note}
	_fill_models(provider)
	return card


## Fills the model lists of [param provider] (the latest fetched, or the built-in ones), picks
## the model in use, and says where the list came from.
func _fill_models(provider: String, note: String = "") -> void:
	var row: Dictionary = _rows.get(provider, {})
	if row.is_empty():
		return
	for kind: String in (row["models"] as Dictionary).keys():
		var picker: OptionButton = row["models"][kind]["picker"]
		var custom: LineEdit = row["models"][kind]["custom"]
		var current := AiKeys.model(provider, kind)
		picker.clear()
		for model_name in AiKeys.model_choices(provider, kind):
			picker.add_item(model_name)
		picker.add_separator()
		picker.add_item(Labels.text("studio.keys_model_other"))
		for i in range(picker.item_count):
			if picker.get_item_text(i) == current:
				picker.select(i)
		custom.visible = false
	var fetched := AiKeys.models_fetched_at(provider)
	if note == "":
		note = Labels.text("studio.keys_models_builtin", {"provider": AiKeys.NAMES[provider]}) if fetched == 0 \
				else Labels.text("studio.keys_models_fetched", {"provider": AiKeys.NAMES[provider],
					"date": Time.get_date_string_from_unix_time(fetched)})
	(row["list_note"] as Label).text = note


## A model was picked from a list; "Other" (the last entry) shows the box for typing a name.
func _on_model_picked(index: int, provider: String, kind: String) -> void:
	var picker: OptionButton = _rows[provider]["models"][kind]["picker"]
	var custom: LineEdit = _rows[provider]["models"][kind]["custom"]
	if index == picker.item_count - 1:
		custom.visible = true
		custom.text = AiKeys.model(provider, kind)
		custom.grab_focus()
		custom.select_all()
		return
	custom.visible = false
	AiKeys.set_model(provider, kind, picker.get_item_text(index))


## Fetches the latest models [param provider] offers the user's key, and shows them. (Free;
## only done when the user saves a key or presses "Refresh the list".) If it cannot be
## fetched, the list stays as it was: the last one fetched, or the built-in one.
func _refresh_models(provider: String) -> void:
	if not AiKeys.has_key(provider):
		return
	var button: Button = _rows[provider]["refresh"]
	button.disabled = true
	_studio.say(Labels.text("studio.working"))
	var reply := await _client.list_models(provider)
	button.disabled = false
	if reply.has("error"):
		_fill_models(provider, Labels.text("studio.keys_models_failed", {"reason": str(reply["error"])}))
		_studio.say(str(reply["error"]), true)
		return
	var problem := AiKeys.remember_models(provider, reply)
	_fill_models(provider)
	var count := 0
	for kind: String in reply.keys():
		count += (reply[kind] as PackedStringArray).size()
	_studio.say(problem if problem != "" else Labels.text("studio.keys_models_updated",
		{"count": count, "provider": AiKeys.NAMES[provider]}), problem != "")


## Shows where each key comes from, never the key itself.
func _refresh() -> void:
	for provider: String in AiKeys.PROVIDERS:
		var row: Dictionary = _rows[provider]
		var source := AiKeys.key_source(provider)
		var status: Label = row["status"]
		if source == "":
			status.text = Labels.text("studio.keys_none")
		elif source == "saved":
			status.text = Labels.text("studio.keys_saved", {"key": AiKeys.masked(AiKeys.get_key(provider))})
		else:
			status.text = Labels.text("studio.keys_from_env", {"variable": source, "key": AiKeys.masked(AiKeys.get_key(provider))})
		(row["test"] as Button).disabled = source == ""
		(row["refresh"] as Button).disabled = source == ""
	_text_provider.select(maxi(0, AiKeys.PROVIDERS.find(AiKeys.text_provider())))


func _save(provider: String) -> void:
	var edit: LineEdit = _rows[provider]["edit"]
	var problem := AiKeys.set_key(provider, edit.text)
	edit.text = ""  # the key is not kept on screen once it is saved
	if problem != "":
		_studio.say(problem, true)
		_refresh()
		return
	_studio.say(Labels.text("studio.keys_done_saved", {"provider": AiKeys.NAMES[provider]}))
	_refresh()
	# A new key: fetch the latest models it can use (free).
	_refresh_models(provider)


func _remove(provider: String) -> void:
	var problem := AiKeys.remove_key(provider)
	_studio.say(problem if problem != "" else Labels.text("studio.keys_done_removed", {"provider": AiKeys.NAMES[provider]}),
		problem != "")
	_refresh()


## Sends a tiny request to check the key works. (It costs a tiny amount on the user's account.)
func _test(provider: String) -> void:
	var button: Button = _rows[provider]["test"]
	button.disabled = true
	_studio.say(Labels.text("studio.working"))
	var reply := await _client.write_text(provider, "Reply with the single word: OK")
	button.disabled = false
	if reply.has("error"):
		_studio.say(str(reply["error"]), true)
	else:
		_studio.say(Labels.text("studio.keys_test_ok", {"provider": AiKeys.NAMES[provider]}))
