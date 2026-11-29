extends Control
## CHARACTER PREVIEW: try out a character in an ordinary window, without it running about
## on your desktop.
##
## Open res://tools/character_preview.tscn and press F6 (Run Current Scene). Pick a
## character and something for it to do. Tick "Show feet" to see where the app thinks the
## feet are (the cross should sit on the floor line, between the feet), and press
## "Check character" for a report on the character's files.
##
## The mate here is driven by the same [MateBrain] as on the desktop, so what you see is
## exactly what the app will do.
##
## This preview is also the Preview tab of Buddy Studio (tools/buddy_studio.gd), which sets
## [member embedded] and calls [method open_folder] and [method refresh].

const BACKGROUND_TOP := Color("#1b1d3a")
const BACKGROUND_BOTTOM := Color("#2e2a5c")
const FLOOR_LINE := Color(1.0, 1.0, 1.0, 0.25)

## Things the mate can be asked to do, as label keys (dance moves are added after these).
const ACTIONS := ["preview.stand", "preview.walk", "preview.sit", "preview.nap", "preview.drop", "preview.random"]

## True when this preview is a tab inside Buddy Studio rather than a window of its own. Set it
## before the preview is added to the scene.
var embedded := false

## The characters to show. Buddy Studio passes its own (and looks for characters itself); on
## its own the preview makes one.
var library: CharacterLibrary = null
## The player's own settings, when Buddy Studio passes them: the mate here then follows the
## player's feature switches (a mate never gets dizzy while Moods is off, say). Set it before the
## preview is added to the scene.
var player: AppSettings = null
var clock := BeatClock.new()
var settings := AppSettings.new()
var conductor: Conductor
var brain: MateBrain
var character: CharacterBase

var _infos: Array[CharacterLibrary.CharacterInfo] = []
var _shown := ""  # the folder of the character on show
var _moves: Array[DanceMove] = []
var _action := 0
# True until the mate has been put in the middle of the canvas. A hidden Buddy Studio tab has
# no size yet, so this waits for the first frame the canvas is really there.
var _needs_placing := true
var _frame := CharacterFrame.new()
var _own_library := false  # true when the preview made its library itself (see _notification)

var _character_list: OptionButton
var _action_list: OptionButton
var _tempo_list: OptionButton
var _size_slider: HSlider
var _show_feet: CheckBox
var _canvas: Control
var _report: TextEdit


func _ready() -> void:
	if not embedded:
		_make_window_ordinary()
	# The preview never saves anything, and the mate only does what it is told.
	settings.persist = false
	settings.wander = false
	settings.auto_dance = false
	_follow_player()
	conductor = Conductor.new(clock)
	if library == null:
		library = CharacterLibrary.new()
		_own_library = true
	if not embedded:
		library.scan()
	_build_ui()
	# Wait one frame so the window has its size before the mate is placed in it.
	await get_tree().process_frame
	if character != null:
		return  # Buddy Studio has picked one already
	var start := 0
	for i in range(_infos.size()):
		if _infos[i].id == CharacterLibrary.default_id():
			start = i
	_character_list.select(start)
	_use_character(start)


## A library the preview made itself is closed as the preview goes, so the buddies it loaded
## stop their background work. (Buddy Studio closes the one it passes.)
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _own_library and library != null:
		library.close_all()
	elif what == NOTIFICATION_VISIBILITY_CHANGED and is_visible_in_tree():
		_follow_player()  # the player may have changed a switch on the Settings tab meanwhile


# Gives the mate here the player's feature switches (see [member player]).
func _follow_player() -> void:
	if player == null:
		return
	for feature in Features.all():
		if feature.player_switch != "":
			settings.set(feature.player_switch, player.get(feature.player_switch))


## Looks for characters again (after one was added or changed), keeping the one shown.
func refresh() -> void:
	var keep := _shown
	if not embedded:
		library.scan()  # (Buddy Studio has just looked)
	_infos = library.available()
	_character_list.clear()
	for info in _infos:
		_character_list.add_item(info.display_name)
	# The characters were loaded afresh, so the one shown is too (or the first, if it has gone).
	_shown = ""
	if not open_folder(keep) and not _infos.is_empty():
		_character_list.select(0)
		_use_character(0)


## Shows the character in [param folder]. Returns false if there is no such character.
## (Nothing happens if it is the one already shown, so it carries on with what it was doing.)
func open_folder(folder: String) -> bool:
	if folder != "" and folder == _shown:
		return true
	for i in range(_infos.size()):
		if _infos[i].folder == folder:
			_character_list.select(i)
			_use_character(i)
			return true
	return false


## The project makes its window see-through and frameless for the desktop mates. This tool
## wants an ordinary window instead.
func _make_window_ordinary() -> void:
	StudioUI.make_window_ordinary(get_window(), Labels.text("preview.title"), Vector2i(1180, 760))


# ---- The controls ---------------------------------------------------------------------

func _build_ui() -> void:
	var background := ColorRect.new()
	background.color = BACKGROUND_TOP
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)

	var column := VBoxContainer.new()
	column.set_anchors_preset(Control.PRESET_FULL_RECT)
	column.add_theme_constant_override("separation", 6)
	add_child(column)

	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation", 10)
	column.add_child(bar)

	bar.add_child(_label(Labels.text("preview.character")))
	_character_list = OptionButton.new()
	_infos = library.available()
	for info in _infos:
		_character_list.add_item(info.display_name)
	_character_list.item_selected.connect(_use_character)
	bar.add_child(_character_list)

	bar.add_child(_label(Labels.text("preview.do")))
	_action_list = OptionButton.new()
	_action_list.item_selected.connect(_on_action_selected)
	bar.add_child(_action_list)

	bar.add_child(_label(Labels.text("preview.tempo")))
	_tempo_list = OptionButton.new()
	for bpm: int in AppSettings.TEMPOS:
		_tempo_list.add_item(Labels.text("menu.tempo_bpm", {"bpm": bpm}), bpm)
	_tempo_list.select(2)
	_tempo_list.item_selected.connect(func(index: int) -> void: clock.set_bpm(_tempo_list.get_item_id(index)))
	bar.add_child(_tempo_list)

	bar.add_child(_label(Labels.text("preview.size")))
	_size_slider = HSlider.new()
	_size_slider.min_value = 0.5
	_size_slider.max_value = 3.0
	_size_slider.step = 0.05
	_size_slider.value = 1.5
	_size_slider.custom_minimum_size = Vector2(140, 0)
	_size_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bar.add_child(_size_slider)

	_show_feet = CheckBox.new()
	_show_feet.text = Labels.text("preview.show_feet")
	bar.add_child(_show_feet)

	var check := Button.new()
	check.text = Labels.text("preview.check")
	check.pressed.connect(_check_character)
	bar.add_child(check)

	var split := HSplitContainer.new()
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(split)

	_canvas = Control.new()
	_canvas.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_canvas.clip_contents = true
	_canvas.mouse_filter = Control.MOUSE_FILTER_STOP
	_canvas.draw.connect(_draw_canvas)
	_canvas.gui_input.connect(_on_canvas_input)
	split.add_child(_canvas)

	_report = TextEdit.new()
	_report.editable = false
	_report.custom_minimum_size = Vector2(380, 0)
	_report.placeholder_text = Labels.text("preview.report_hint")
	var mono := SystemFont.new()
	mono.font_names = PackedStringArray(["Consolas", "Menlo", "DejaVu Sans Mono", "monospace"])
	_report.add_theme_font_override("font", mono)
	_report.add_theme_font_size_override("font_size", 12)
	split.add_child(_report)


func _label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


# ---- Choosing ---------------------------------------------------------------------------

func _use_character(index: int) -> void:
	if index < 0 or index >= _infos.size():
		return
	_shown = _infos[index].folder
	character = library.load_character(_infos[index].id)
	if brain == null:
		brain = MateBrain.new(clock, conductor, settings, character)
	else:
		brain.set_character(character)
	_canvas.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if character.pixel_art \
			else CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_report.text = ""
	_needs_placing = true
	_place_if_needed()

	# The list of things to do: the actions, then every dance this character knows.
	_moves = brain.all_moves()
	_action_list.clear()
	for action: String in ACTIONS:
		_action_list.add_item(Labels.text(action))
	_action_list.add_separator(Labels.text("preview.dances"))
	for move in _moves:
		_action_list.add_item(Labels.move_name(move))
	_action_list.select(0)
	_action = 0


func _on_action_selected(index: int) -> void:
	_action = index
	_start_action()


## Asks the mate to do the chosen thing.
func _start_action() -> void:
	match _action:
		0:
			brain.stop_dance()
			brain.wake()
		1:
			brain.walk_to(_canvas.size.x * (0.2 if brain.foot_x > _canvas.size.x / 2.0 else 0.8))
		2:
			brain.sit()
		3:
			brain.sleep()
		4:
			brain.place(_canvas.size.x / 2.0, brain.height * 1.2)
			brain.drop()
		5:
			brain.start_random_dance()
		_:
			# After the actions comes a separator, then one entry per move.
			var move_index := _action - ACTIONS.size() - 1
			if move_index >= 0 and move_index < _moves.size():
				var twice: Array[DanceMove] = []
				twice.append(_moves[move_index])
				twice.append(_moves[move_index])
				brain.start_dance(twice)


## Starts the chosen thing again whenever the mate has finished it, so it keeps going.
func _keep_going() -> void:
	var state := brain.state
	match _action:
		1:
			if state == MateBrain.State.IDLE:
				_start_action()
		2:
			if state == MateBrain.State.IDLE:
				_start_action()
		3:
			if state == MateBrain.State.IDLE:
				_start_action()
		5:
			if state == MateBrain.State.IDLE:
				_start_action()
		_:
			if _action > ACTIONS.size() and state == MateBrain.State.IDLE:
				_start_action()


func _check_character() -> void:
	var index := _character_list.selected
	if index < 0 or index >= _infos.size():
		return
	_report.text = PackChecker.report_for_folder(_infos[index].folder)


# ---- Running and drawing -----------------------------------------------------------------

func _update_world() -> void:
	brain.height = character.preferred_height * _size_slider.value
	brain.left_x = 0.0
	brain.right_x = _canvas.size.x
	brain.top_y = 0.0
	brain.floor_y = _canvas.size.y - 50.0


## Stands the mate in the middle of the canvas, once the canvas has a size.
func _place_if_needed() -> void:
	if not _needs_placing or brain == null or _canvas.size.x < 2.0:
		return
	_update_world()
	brain.place(_canvas.size.x / 2.0, brain.floor_y)
	brain.wake()
	_needs_placing = false


func _process(delta: float) -> void:
	if brain == null or not is_visible_in_tree():
		return  # (a hidden Buddy Studio tab does no work)
	_place_if_needed()
	_update_world()
	brain.update(delta)
	_keep_going()
	_canvas.queue_redraw()


func _on_canvas_input(event: InputEvent) -> void:
	var button := event as InputEventMouseButton
	if button != null and button.pressed and button.button_index == MOUSE_BUTTON_LEFT:
		brain.poke()


func _draw_canvas() -> void:
	if brain == null:
		return
	var area := _canvas.size
	# A soft gradient background and the floor.
	var colours := PackedColorArray([BACKGROUND_TOP, BACKGROUND_TOP, BACKGROUND_BOTTOM, BACKGROUND_BOTTOM])
	_canvas.draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(area.x, 0.0), area, Vector2(0.0, area.y)]), colours)
	_canvas.draw_line(Vector2(0.0, brain.floor_y), Vector2(area.x, brain.floor_y), FLOOR_LINE, 1.0)

	var h := brain.height
	var feet := Vector2(brain.foot_x, brain.foot_y)
	var airborne := brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL
	var floor_point := Vector2(feet.x, brain.floor_y if airborne else feet.y)
	var lift := maxf(0.0, (brain.floor_y - brain.foot_y) / h) if airborne else brain.body.y
	MateRenderer.draw_floor(_canvas, floor_point, h, character.aspect_ratio, lift, brain.energy, brain.beat)

	_frame.clip = brain.clip()
	_frame.clip_time = brain.clip_time
	_frame.limbs = brain.limbs
	_frame.time = brain.time
	_frame.beat = brain.beat
	_frame.energy = brain.energy
	_frame.trail = brain.trail
	MateRenderer.draw_character(_canvas, character, h, feet, brain.body, brain.facing, _frame)
	for p in brain.particles.items:
		MateRenderer.draw_particle(_canvas, p, Vector2(p.x, p.y), h)

	if _show_feet.button_pressed:
		# Where the app thinks the feet are, and how big it thinks the character is.
		var cross := Color(1.0, 0.3, 0.3)
		_canvas.draw_line(feet + Vector2(-10, 0), feet + Vector2(10, 0), cross, 2.0)
		_canvas.draw_line(feet + Vector2(0, -10), feet + Vector2(0, 10), cross, 2.0)
		var w := character.aspect_ratio * h
		_canvas.draw_rect(Rect2(feet.x - w / 2.0, feet.y - h, w, h), Color(1.0, 0.3, 0.3, 0.5), false, 1.0)
		var font := ThemeDB.fallback_font
		var text := "%s  |  clip: %s  |  state: %s" % [character.display_name, brain.clip(),
			MateBrain.State.keys()[brain.state]]
		_canvas.draw_string(font, Vector2(12, 24), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color.WHITE)
