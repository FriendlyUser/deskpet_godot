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

var _studio: Node
var _client: AiClient
var _rows := {}  # provider -> {"status": Label, "edit": LineEdit, "models": {kind: LineEdit}, "test": Button}
var _text_provider: OptionButton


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

	var models := {}
	var kinds := [AiKeys.KIND_TEXT, AiKeys.KIND_IMAGE] if provider == AiKeys.GEMINI else [AiKeys.KIND_TEXT]
	for kind: String in kinds:
		var model_edit := StudioUI.line_edit(AiKeys.model(provider, kind), AiKeys.DEFAULT_MODELS[provider + "/" + kind])
		model_edit.text_changed.connect(func(text: String) -> void: AiKeys.set_model(provider, kind, text))
		var caption := Labels.text("studio.keys_model_text") if kind == AiKeys.KIND_TEXT else Labels.text("studio.keys_model_image")
		StudioUI.field(box, caption, model_edit)
		models[kind] = model_edit
	if provider == AiKeys.ANTHROPIC:
		box.add_child(StudioUI.note(Labels.text("studio.keys_claude_text_only")))
	_rows[provider] = {"status": status, "edit": edit, "models": models, "test": test}
	return card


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
	_text_provider.select(maxi(0, AiKeys.PROVIDERS.find(AiKeys.text_provider())))


func _save(provider: String) -> void:
	var edit: LineEdit = _rows[provider]["edit"]
	var problem := AiKeys.set_key(provider, edit.text)
	edit.text = ""  # the key is not kept on screen once it is saved
	if problem != "":
		_studio.say(problem, true)
	else:
		_studio.say(Labels.text("studio.keys_done_saved", {"provider": AiKeys.NAMES[provider]}))
	_refresh()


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
