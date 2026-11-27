extends HSplitContainer
## BUDDY STUDIO, Export tab: saves a buddy's animations as an animated GIF, a PNG sprite sheet,
## or one PNG per frame.
##
## Two things can be exported:
## [br]- [b]An animation, exactly as drawn[/b] (picture buddies): its frames and timing, straight
##   from its files. A PNG sprite sheet saved this way can go into any buddy's folder as it is.
## [br]- [b]A performance[/b] (any buddy, drawn ones too): the buddy doing a move, walking, napping...
##   recorded with [PerformanceRecorder], with the shadow and sparkles if wanted. Good for
##   sharing a buddy, or for a shop page.
##
## The writing is done by [FrameExporter] on a background thread.

const Recorder := preload("res://tools/studio/performance_recorder.gd")

var _studio: Node
var _infos: Array[CharacterLibrary.CharacterInfo] = []
var _clip_keys := PackedStringArray()
var _moves: Array[DanceMove] = []
var _character: CharacterBase = null
var _recorder: PerformanceRecorder
var _loading := false

var _buddy: OptionButton
var _source: OptionButton
var _clip: OptionButton
var _action: OptionButton
var _seconds: SpinBox
var _fps: SpinBox
var _format: OptionButton
var _scale: SpinBox
var _columns: SpinBox
var _transparent: CheckBox
var _background: ColorPickerButton
var _folder: LineEdit
var _go: Button
var _result_label: Label

# The animated preview of the last export, and the hint shown before there is one.
var _preview: TextureRect
var _hint: Label
var _preview_frames: Array[Texture2D] = []
var _preview_durations := PackedFloat64Array()
var _preview_index := 0
var _preview_clock := 0.0


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	studio.characters_changed.connect(_fill_buddies)
	studio.selection_changed.connect(_on_studio_selection)
	_recorder = Recorder.new()
	add_child(_recorder)
	_build()
	_fill_buddies()
	_on_studio_selection(studio.selected())


func _build() -> void:
	split_offset = 560
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(540, 0)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var form := VBoxContainer.new()
	form.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	form.add_theme_constant_override("separation", 6)
	scroll.add_child(form)

	form.add_child(StudioUI.heading(Labels.text("studio.export_heading")))
	_buddy = OptionButton.new()
	_buddy.item_selected.connect(func(index: int) -> void:
		if not _loading and index >= 0 and index < _infos.size():
			_studio.select(_infos[index]))
	StudioUI.field(form, Labels.text("studio.export_character"), _buddy)
	_source = StudioUI.options([Labels.text("studio.export_source_clip"), Labels.text("studio.export_source_show")])
	_source.item_selected.connect(func(_i: int) -> void: _update_enabled())
	StudioUI.field(form, Labels.text("studio.export_source"), _source)
	_clip = OptionButton.new()
	StudioUI.field(form, Labels.text("studio.export_clip"), _clip)
	_action = OptionButton.new()
	StudioUI.field(form, Labels.text("studio.export_action"), _action)
	_seconds = StudioUI.spin(0.5, 20.0, 0.5, 4.0)
	StudioUI.field(form, Labels.text("studio.export_seconds"), _seconds)
	_fps = StudioUI.spin(5.0, 50.0, 1.0, 20.0)
	StudioUI.field(form, Labels.text("studio.export_fps"), _fps)
	_format = StudioUI.options([Labels.text("studio.export_gif"), Labels.text("studio.export_sheet"), Labels.text("studio.export_frames")])
	_format.item_selected.connect(func(_i: int) -> void: _update_enabled())
	StudioUI.field(form, Labels.text("studio.export_format"), _format)
	_scale = StudioUI.spin(10.0, 400.0, 5.0, 100.0)
	StudioUI.field(form, Labels.text("studio.export_scale"), _scale)
	_columns = StudioUI.spin(1.0, 64.0, 1.0, 8.0)
	StudioUI.field(form, Labels.text("studio.export_columns"), _columns)
	_transparent = StudioUI.check(Labels.text("studio.export_transparent"), true)
	_transparent.toggled.connect(func(_on: bool) -> void: _update_enabled())
	form.add_child(_transparent)
	_background = ColorPickerButton.new()
	_background.color = Color.WHITE
	_background.custom_minimum_size = Vector2(0, 30)
	StudioUI.field(form, Labels.text("studio.export_background"), _background)
	var folder_row := HBoxContainer.new()
	_folder = StudioUI.line_edit(ProjectSettings.globalize_path(BuddyConfig.current().exports()))
	_folder.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	folder_row.add_child(_folder)
	folder_row.add_child(StudioUI.button(Labels.text("studio.browse"), func() -> void:
		StudioUI.pick(self, Labels.text("studio.export_folder"), FileDialog.FILE_MODE_OPEN_DIR, PackedStringArray(),
			func(paths: PackedStringArray) -> void: _folder.text = paths[0])))
	StudioUI.field(form, Labels.text("studio.export_folder"), folder_row)

	var actions := HBoxContainer.new()
	_go = StudioUI.button(Labels.text("studio.export_go"), _export)
	_go.custom_minimum_size = Vector2(160, 40)
	actions.add_child(_go)
	actions.add_child(StudioUI.button(Labels.text("studio.export_open"), func() -> void:
		var problem := Platform.open_folder(_folder.text)
		if problem != "":
			_studio.say(problem, true)))
	form.add_child(actions)
	_result_label = StudioUI.note("")
	form.add_child(_result_label)

	var frame := PanelContainer.new()
	frame.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(frame)
	_preview = TextureRect.new()
	_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	frame.add_child(_preview)
	# Until something is exported, say what this space is for.
	_hint = StudioUI.note(Labels.text("studio.export_preview_hint"))
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_preview.add_child(_hint)
	_hint.set_anchors_preset(Control.PRESET_FULL_RECT)


# ---- Following the Studio's buddy ----------------------------------------------------------------

func _fill_buddies() -> void:
	_loading = true
	_infos = _studio.library.available().duplicate()
	_buddy.clear()
	for info in _infos:
		_buddy.add_item(info.display_name)
	_loading = false


func _on_studio_selection(info: CharacterLibrary.CharacterInfo) -> void:
	if info == null:
		return
	_loading = true
	_buddy.select(_infos.find(info))
	_loading = false
	# Its animations, for "An animation, exactly as drawn".
	_clip_keys = PackedStringArray()
	_clip.clear()
	if not info.drawn:
		var listed: Variant = FrameExporter.clip_keys(info.folder)
		if listed is PackedStringArray:
			_clip_keys = listed
	_clip.add_item(Labels.text("studio.export_all_clips"))
	for key in _clip_keys:
		_clip.add_item(key)
	# What it can do, for "A performance": the actions, then every dance it knows.
	_moves.clear()
	_action.clear()
	for key in ["studio.action_random", "studio.action_stand", "studio.action_walk", "studio.action_sit", "studio.action_nap"]:
		_action.add_item(Labels.text(key))
	var clock := BeatClock.new()
	var brain := MateBrain.new(clock, Conductor.new(clock), AppSettings.new(), _studio.library.load_character(info.id))
	for move in brain.all_moves():
		_moves.append(move)
		_action.add_item(Labels.move_name(move))
	if info.drawn:
		_source.select(1)
	_update_enabled()


## Shows the export settings for one animation (from the Animations tab's "Export" button).
func show_clip(folder: String, clip: String) -> void:
	var info: CharacterLibrary.CharacterInfo = _studio.selected()
	if info == null or info.folder != folder:
		for candidate in _infos:
			if candidate.folder == folder:
				_studio.select(candidate)
	_source.select(0)
	var index := _clip_keys.find(clip)
	_clip.select(index + 1 if index >= 0 else 0)
	_update_enabled()


func _update_enabled() -> void:
	var info: CharacterLibrary.CharacterInfo = _studio.selected()
	var drawn := info != null and info.drawn
	if drawn and _source.selected == 0:
		_source.select(1)
	var performance := _source.selected == 1
	_source.set_item_disabled(0, drawn)
	_clip.disabled = performance
	_action.disabled = not performance
	_seconds.editable = performance
	_fps.editable = performance
	_columns.editable = _format.selected == 1
	_transparent.disabled = _format.selected != 0
	_background.disabled = _format.selected != 0 or _transparent.button_pressed


# ---- Exporting ---------------------------------------------------------------------------------------

func _request() -> FrameExporter.Request:
	var request := FrameExporter.Request.new()
	request.format = [FrameExporter.Format.GIF, FrameExporter.Format.SHEET, FrameExporter.Format.FRAMES][_format.selected]
	request.scale = _scale.value / 100.0
	request.columns = int(_columns.value)
	request.gif.transparent = _transparent.button_pressed
	request.gif.background = _background.color
	return request


func _export() -> void:
	var info: CharacterLibrary.CharacterInfo = _studio.selected()
	if info == null:
		return
	var request := _request()
	var out_folder := _folder.text.strip_edges().replace("\\", "/")
	if out_folder == "":
		out_folder = ProjectSettings.globalize_path(BuddyConfig.current().exports())
	var pixel_art: bool = BuddyImporter.read_manifest(info.folder).get("pixelArt", false) == true
	request.pixel_art = pixel_art
	_go.disabled = true

	if _source.selected == 1:
		await _export_performance(info, request, out_folder)
		_go.disabled = false
		return

	# Animations exactly as drawn, read and written on a background thread.
	var keys := _clip_keys if _clip.selected <= 0 else PackedStringArray([_clip_keys[_clip.selected - 1]])
	var folder := info.folder
	var id := info.id
	_studio.run_job(func() -> Dictionary:
		var written := PackedStringArray()
		var problems := PackedStringArray()
		var last: FrameExporter.Clip = null
		for key in keys:
			var clip: Variant = FrameExporter.clip_frames(folder, key)
			if clip is String:
				problems.append("%s: %s" % [key, clip])
				continue
			last = clip
			var saved: Variant = FrameExporter.save_frames(last.frames, last.durations,
				out_folder.path_join("%s_%s" % [id, key]), request)
			if saved is String:
				problems.append("%s: %s" % [key, saved])
			else:
				written.append_array(saved)
		return {"written": written, "problems": problems, "last": last},
		func(result: Variant) -> void:
			_go.disabled = false
			_finish(result))


func _export_performance(info: CharacterLibrary.CharacterInfo, request: FrameExporter.Request, out_folder: String) -> void:
	# Asked for afresh each time: the library keeps it loaded, and a rescan may have replaced it.
	_character = _studio.library.load_character(info.id)
	var action := PerformanceRecorder.Action.RANDOM_DANCES
	var move: DanceMove = null
	var name_part := "dances"
	match _action.selected:
		0:
			action = PerformanceRecorder.Action.RANDOM_DANCES
		1:
			action = PerformanceRecorder.Action.STAND
			name_part = "stand"
		2:
			action = PerformanceRecorder.Action.WALK
			name_part = "walk"
		3:
			action = PerformanceRecorder.Action.SIT
			name_part = "sit"
		4:
			action = PerformanceRecorder.Action.NAP
			name_part = "nap"
		_:
			action = PerformanceRecorder.Action.DANCE
			move = _moves[_action.selected - 5]
			name_part = move.id
	_studio.say(Labels.text("studio.working"))
	var height := _character.preferred_height * request.scale
	var recorded: Variant = await _recorder.record(_character, action, move, _seconds.value, _fps.value, height)
	if recorded is String:
		_finish({"written": PackedStringArray(), "problems": PackedStringArray([recorded]), "last": null})
		return
	var clip: FrameExporter.Clip = recorded
	request.scale = 1.0  # already drawn at the size wanted
	var base := out_folder.path_join("%s_%s_show" % [info.id, name_part])
	_studio.run_job(func() -> Dictionary:
		var saved: Variant = FrameExporter.save_frames(clip.frames, clip.durations, base, request)
		if saved is String:
			return {"written": PackedStringArray(), "problems": PackedStringArray([saved]), "last": clip}
		return {"written": saved, "problems": PackedStringArray(), "last": clip},
		func(result: Variant) -> void: _finish(result))


func _finish(result: Dictionary) -> void:
	var written: PackedStringArray = result["written"]
	var problems: PackedStringArray = result["problems"]
	var lines := PackedStringArray()
	if not written.is_empty():
		Achievements.current().add("exports")
		var shown := written[0] if written.size() == 1 else "%s (+%d more)" % [written[0], written.size() - 1]
		lines.append(Labels.text("studio.export_done", {"path": shown}))
	for problem in problems:
		lines.append(Labels.text("studio.export_failed", {"reason": problem}))
	_result_label.text = "\n".join(lines)
	_studio.say(lines[0] if not lines.is_empty() else "", not problems.is_empty())
	if result["last"] != null:
		_show_preview(result["last"])


## Plays the last exported animation on the right, over a chequerboard-free dark panel.
func _show_preview(clip: FrameExporter.Clip) -> void:
	_preview_frames.clear()
	for image in clip.frames:
		_preview_frames.append(ImageTexture.create_from_image(image))
	_preview_durations = clip.durations
	_preview_index = 0
	_preview_clock = 0.0
	_preview.texture = _preview_frames[0] if not _preview_frames.is_empty() else null
	_hint.visible = _preview.texture == null


func _process(delta: float) -> void:
	if _preview_frames.size() < 2 or not is_visible_in_tree():
		return
	_preview_clock += delta
	var shown := maxf(_preview_durations[_preview_index] if _preview_index < _preview_durations.size() else 0.1, 0.01)
	while _preview_clock >= shown:
		_preview_clock -= shown
		_preview_index = (_preview_index + 1) % _preview_frames.size()
		shown = maxf(_preview_durations[_preview_index] if _preview_index < _preview_durations.size() else 0.1, 0.01)
	_preview.texture = _preview_frames[_preview_index]
