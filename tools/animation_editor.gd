extends Control
## ANIMATION EDITOR: set up a picture character's animations by pointing and clicking,
## instead of writing character.json by hand.
##
## Open res://tools/animation_editor.tscn and press F6 (Run Current Scene).
##
## 1. Pick a character at the top left. (Make a new one first with tools/new_character.gd,
##    or by making a folder with your pictures in it inside res://characters or the user's
##    characters folder.)
## 2. Pick an animation in the list, or type a name (walk, sit, dance_spin...) and press Add.
## 3. On the right, choose the picture it comes from and say how the frames are laid out:
##    how many columns and rows the sheet has, which cell the animation starts at and how
##    many frames it uses. Several animations can share one big picture (a "sprite map")
##    by starting at different cells. Tick "Show the whole picture" to see the grid.
## 4. Set the speed, press Play to watch it, and click the picture to say where the feet are.
## 5. Press Save. That writes character.json in the character's folder.
##
## "Add pictures..." copies pictures and animated GIFs into the character's folder (a GIF is
## turned into a sprite sheet); a file named after an animation replaces that animation's
## pictures. "Replace this animation's pictures..." points the selected animation at a new
## picture, whatever it is called. Both keep the character's other settings.
##
## This editor is also the Animations tab of Buddy Studio (tools/buddy_studio.gd), which sets
## [member embedded] and listens to the signals below.
##
## Good to know: saving rewrites character.json, so any // comments in it are lost.

## Asks Buddy Studio to show the export settings for this animation (only shown when embedded).
signal export_requested(folder: String, clip: String)
## Asks Buddy Studio to write an AI prompt for this animation (only shown when embedded).
signal prompt_requested(folder: String, clip: String)
## Emitted after character.json was saved, or pictures were added.
signal saved(folder: String)

const BACKGROUND := Color("#2b2f45")
const GRID_COLOR := Color(1.0, 1.0, 1.0, 0.25)
const USED_COLOR := Color("#3cf2ff")
const FEET_COLOR := Color("#ff5f5f")

## True when this editor is a tab inside Buddy Studio rather than a window of its own. Set it
## before the editor is added to the scene.
var embedded := false
## The characters to list. Buddy Studio passes its own (and looks for characters itself);
## on its own the editor makes one.
var library: CharacterLibrary = null

var _folders: Array[String] = []   # the folder of each character in the list
var _dir := ""                     # the folder being edited
var _manifest: Dictionary = {}     # character.json as it was read, to keep settings this tool does not edit
var _options: SpritePackLoader.PackOptions
var _sources: Dictionary = {}      # clip key -> SpritePackLoader.ClipSource
var _keys: Array[String] = []      # clip keys, in the order of the list
var _key := ""                     # the clip being edited
var _choices: Array[String] = []   # the files and folders offered in the "Picture" list

var _frames: Array[Texture2D] = []
var _frame_size := Vector2.ONE
var _sheet: Texture2D = null       # the whole picture, when the clip comes from a sheet
var _auto_feet := Vector2.ZERO     # where the app would put the feet by itself
var _frame := 0
var _playing := false
var _clock := 0.0
var _loading := false              # true while the form is being filled in, so that does not count as editing
var _view_scale := 1.0             # how the frame is placed on the canvas, for turning clicks into pixels
var _view_offset := Vector2.ZERO

# The controls.
var _character_list: OptionButton
var _status: Label
var _clip_list: ItemList
var _new_name: LineEdit
var _canvas: Control
var _show_sheet: CheckBox
var _name_edit: LineEdit
var _height: SpinBox
var _facing: OptionButton
var _pixel_art: CheckBox
var _default_fps: SpinBox
var _picture: OptionButton
var _columns: SpinBox
var _rows: SpinBox
var _start: SpinBox
var _count: SpinBox
var _fps: SpinBox
var _loop: CheckBox
var _menu_name: LineEdit
var _scale: SpinBox
var _own_feet: CheckBox
var _feet_x: SpinBox
var _feet_y: SpinBox
var _frame_label: Label
var _frame_slider: HSlider
var _play: Button
var _frame_ms: SpinBox
var _same_time: Button


func _ready() -> void:
	if not embedded:
		_make_window_ordinary()
	if library == null:
		library = CharacterLibrary.new()
	_build_ui()
	_fill_characters()
	if _folders.is_empty():
		_say("No picture characters found. Make one in Buddy Studio, or with tools/new_character.gd.")
		return
	# Wait one frame so the window has its size before anything is drawn.
	await get_tree().process_frame
	if _dir == "":  # (Buddy Studio may have opened one already)
		_character_list.select(0)
		_open_character(0)


## Lists the picture characters again (after one was added or renamed), and reads the one that
## is open again, as its files may have changed.
func refresh() -> void:
	var keep := _dir
	_dir = ""
	_fill_characters()
	open_folder(keep)


## Opens the character in [param folder], if it is a picture character. (Nothing happens if it
## is the one already open, so switching tabs never loses what is being edited.)
func open_folder(folder: String) -> void:
	var index := _folders.find(folder)
	if index < 0 or folder == _dir:
		return  # a drawn character, which has no pictures to edit; or nothing to do
	_character_list.select(index)
	_open_character(index)


func _fill_characters() -> void:
	if not embedded:
		library.scan()  # (Buddy Studio has just looked)
	_folders.clear()
	_character_list.clear()
	for info in library.available():
		if not info.drawn:
			_folders.append(info.folder)
			_character_list.add_item("%s  (%s)" % [info.display_name, info.folder])


## The project makes its window see-through and frameless for the desktop mates. This tool
## wants an ordinary window instead.
func _make_window_ordinary() -> void:
	StudioUI.make_window_ordinary(get_window(), Labels.text("editor.title"), Vector2i(1280, 800))


# ---- Building the window ----------------------------------------------------------------

func _build_ui() -> void:
	var background := ColorRect.new()
	background.color = BACKGROUND
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)

	var column := VBoxContainer.new()
	column.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(column)

	# Top bar: which character, Save, and a line that says what just happened.
	# A flow container wraps the buttons onto a second line when the window is narrow.
	var bar := HFlowContainer.new()
	column.add_child(bar)
	bar.add_child(_label(Labels.text("editor.character")))
	_character_list = OptionButton.new()
	_character_list.item_selected.connect(_open_character)
	_character_list.fit_to_longest_item = false
	_character_list.custom_minimum_size = Vector2(220, 0)
	bar.add_child(_character_list)
	var save := Button.new()
	save.text = Labels.text("studio.save")
	save.pressed.connect(_save)
	bar.add_child(save)
	var add_pictures := Button.new()
	add_pictures.text = Labels.text("studio.anim_add_pictures")
	add_pictures.pressed.connect(_choose_pictures.bind(false))
	bar.add_child(add_pictures)
	var replace := Button.new()
	replace.text = Labels.text("studio.anim_replace")
	replace.pressed.connect(_choose_pictures.bind(true))
	bar.add_child(replace)
	if embedded:
		var export_button := Button.new()
		export_button.text = Labels.text("studio.anim_export")
		export_button.pressed.connect(func() -> void: export_requested.emit(_dir, _key))
		bar.add_child(export_button)
		var prompt := Button.new()
		prompt.text = Labels.text("studio.anim_prompt")
		prompt.pressed.connect(func() -> void: prompt_requested.emit(_dir, _key))
		bar.add_child(prompt)
	# What just happened, on a line of its own so it is never squeezed out by the buttons.
	_status = Label.new()
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_status.clip_text = true
	column.add_child(_status)

	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(body)

	# Left: the list of animations.
	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(220, 0)
	body.add_child(left)
	left.add_child(_label(Labels.text("editor.animations")))
	_clip_list = ItemList.new()
	_clip_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_clip_list.item_selected.connect(_on_clip_selected)
	left.add_child(_clip_list)
	_new_name = LineEdit.new()
	_new_name.placeholder_text = Labels.text("editor.new_name_hint")
	left.add_child(_new_name)
	var add := Button.new()
	add.text = Labels.text("editor.add")
	add.pressed.connect(_add_clip)
	left.add_child(add)
	var remove := Button.new()
	remove.text = Labels.text("editor.remove")
	remove.pressed.connect(_remove_clip)
	left.add_child(remove)

	# Middle: the picture, and the controls for stepping through the frames.
	var middle := VBoxContainer.new()
	middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(middle)
	_canvas = Control.new()
	_canvas.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_canvas.clip_contents = true
	_canvas.draw.connect(_draw_canvas)
	_canvas.gui_input.connect(_on_canvas_input)
	middle.add_child(_canvas)
	var player := HBoxContainer.new()
	middle.add_child(player)
	_play = Button.new()
	_play.text = Labels.text("editor.play")
	_play.custom_minimum_size = Vector2(70, 0)
	_play.pressed.connect(_toggle_play)
	player.add_child(_play)
	_frame_slider = HSlider.new()
	_frame_slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_frame_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_frame_slider.step = 1.0
	_frame_slider.value_changed.connect(_on_frame_slider)
	player.add_child(_frame_slider)
	_frame_label = _label(Labels.text("editor.frame_of", {"frame": 0, "count": 0}))
	_frame_label.custom_minimum_size = Vector2(120, 0)
	player.add_child(_frame_label)
	_show_sheet = CheckBox.new()
	_show_sheet.text = Labels.text("editor.show_sheet")
	_show_sheet.toggled.connect(_redraw)
	player.add_child(_show_sheet)

	# Right: the settings.
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(480, 0)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	var form := VBoxContainer.new()
	form.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(form)

	form.add_child(_heading(Labels.text("editor.heading_character")))
	_name_edit = LineEdit.new()
	_name_edit.text_changed.connect(_on_form_changed)
	_field(form, Labels.text("editor.name"), _name_edit)
	_height = _number(24, 1000, 1, _on_form_changed)
	_field(form, Labels.text("editor.height"), _height)
	_facing = OptionButton.new()
	_facing.add_item(Labels.text("editor.facing_right"))  # item 0 is "right" in character.json
	_facing.add_item(Labels.text("editor.facing_left"))   # item 1 is "left"
	_facing.item_selected.connect(_on_form_changed)
	_field(form, Labels.text("editor.facing"), _facing)
	_pixel_art = CheckBox.new()
	_pixel_art.text = Labels.text("editor.pixel_art")
	_pixel_art.toggled.connect(_on_form_changed)
	form.add_child(_pixel_art)
	_default_fps = _number(0.5, 120, 0.5, _on_form_changed)
	_field(form, Labels.text("editor.fps"), _default_fps)

	form.add_child(_heading(Labels.text("editor.heading_animation")))
	_picture = OptionButton.new()
	_picture.item_selected.connect(_on_form_changed)
	_field(form, Labels.text("editor.picture"), _picture)
	_columns = _number(1, 256, 1, _on_form_changed)
	_field(form, Labels.text("editor.columns"), _columns)
	_rows = _number(1, 256, 1, _on_form_changed)
	_field(form, Labels.text("editor.rows"), _rows)
	_start = _number(0, 65535, 1, _on_form_changed)
	_field(form, Labels.text("editor.start"), _start)
	_count = _number(0, 65535, 1, _on_form_changed)
	_field(form, Labels.text("editor.count"), _count)
	_fps = _number(0, 120, 0.5, _on_form_changed)
	_field(form, Labels.text("editor.clip_fps"), _fps)
	_loop = CheckBox.new()
	_loop.text = Labels.text("editor.loop")
	_loop.toggled.connect(_on_form_changed)
	form.add_child(_loop)
	_menu_name = LineEdit.new()
	_menu_name.placeholder_text = Labels.text("editor.menu_name_hint")
	_menu_name.text_changed.connect(_on_form_changed)
	_field(form, Labels.text("editor.menu_name"), _menu_name)
	_scale = _number(0.05, 20, 0.05, _on_form_changed)
	_field(form, Labels.text("editor.scale"), _scale)

	form.add_child(_heading(Labels.text("editor.heading_feet")))
	_own_feet = CheckBox.new()
	_own_feet.text = Labels.text("editor.own_feet")
	_own_feet.toggled.connect(_on_form_changed)
	form.add_child(_own_feet)
	_feet_x = _number(-4096, 8192, 0.1, _on_form_changed)
	_field(form, Labels.text("editor.feet_x"), _feet_x)
	_feet_y = _number(-4096, 8192, 0.1, _on_form_changed)
	_field(form, Labels.text("editor.feet_y"), _feet_y)

	form.add_child(_heading(Labels.text("editor.heading_timing")))
	_frame_ms = _number(1, 60000, 1, _on_frame_ms_changed)
	_field(form, Labels.text("editor.frame_ms"), _frame_ms)
	_same_time = Button.new()
	_same_time.text = Labels.text("editor.same_time")
	_same_time.pressed.connect(_clear_durations)
	form.add_child(_same_time)


func _label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


func _heading(text: String) -> Label:
	var label := _label(text)
	label.add_theme_color_override("font_color", USED_COLOR)
	return label


## Adds a row to the form: a caption on the left and a control on the right.
func _field(form: VBoxContainer, caption: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var label := _label(caption)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(label)
	control.custom_minimum_size = Vector2(120, 0)
	row.add_child(control)
	form.add_child(row)


## A number box that calls [param changed] whenever its value changes.
func _number(lowest: float, highest: float, step: float, changed: Callable) -> SpinBox:
	var box := SpinBox.new()
	box.min_value = lowest
	box.max_value = highest
	box.step = step
	box.value_changed.connect(changed)
	return box


func _say(message: String) -> void:
	_status.text = message


# ---- Opening a character ------------------------------------------------------------------

func _open_character(index: int) -> void:
	if index < 0 or index >= _folders.size():
		return
	_dir = _folders[index]
	_manifest = {}
	var manifest_path := _dir.path_join(SpritePackLoader.MANIFEST_NAME)
	if FileAccess.file_exists(manifest_path):
		var data: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(manifest_path))
		if data is Dictionary:
			_manifest = data
	var described: Variant = SpritePackLoader.describe_pack(_dir)
	if described is String:
		_options = SpritePackLoader.PackOptions.new()
		_sources = {}
		_say("character.json has a mistake in it: %s" % described)
	else:
		_options = described["options"]
		_sources = described["sources"]
		_say("Opened %s" % _dir)

	# What the "Picture" list offers: every picture in the folder, and every folder of frames.
	_choices.clear()
	_picture.clear()
	for file in SpritePackLoader.list_files(_dir):
		if SpritePackLoader.is_image(file):
			_choices.append(file)
			_picture.add_item(file)
	for sub in SpritePackLoader.list_dirs(_dir):
		_choices.append(sub + "/")
		_picture.add_item(Labels.text("editor.folder_of_frames", {"name": sub + "/"}))

	_loading = true
	_name_edit.text = _options.display_name if _options.display_name != "" else _dir.trim_suffix("/").get_file()
	_height.value = _options.height
	_facing.select(1 if _options.facing < 0 else 0)
	_pixel_art.button_pressed = _options.pixel_art
	_default_fps.value = _options.fps
	_loading = false
	_fill_clip_list("idle")


## Lists the animations again and selects [param select] (or the first one).
func _fill_clip_list(select: String) -> void:
	_keys.clear()
	_clip_list.clear()
	for key: String in _sources.keys():
		_keys.append(key)
	_keys.sort()
	var chosen := 0
	for i in range(_keys.size()):
		_clip_list.add_item(_keys[i])
		if _keys[i] == select:
			chosen = i
	if _keys.is_empty():
		_key = ""
		_frames.clear()
		_sheet = null
		_canvas.queue_redraw()
		return
	_clip_list.select(chosen)
	_on_clip_selected(chosen)


## The animation being edited, or null if there is none.
func _src() -> SpritePackLoader.ClipSource:
	return _sources.get(_key)


func _on_clip_selected(index: int) -> void:
	if index < 0 or index >= _keys.size():
		return
	_key = _keys[index]
	var src := _src()
	_loading = true
	var choice := src.folder + "/" if src.folder != "" else src.file
	_picture.select(_choices.find(choice))
	_columns.value = src.columns
	_rows.value = src.rows
	_start.value = src.start
	_count.value = src.count
	_fps.value = src.fps
	_loop.button_pressed = src.loop
	_menu_name.text = src.display_name
	_scale.value = src.scale
	_own_feet.button_pressed = src.has_anchor
	_loading = false
	_frame = 0
	_reload_frames()


func _add_clip() -> void:
	if _dir == "":
		return
	if _new_name.text.strip_edges() == "":
		_say("Type a name for the animation first, such as walk or dance_spin.")
		return
	if _choices.is_empty():
		_say("Put a picture in the character's folder first.")
		return
	var key: String = SpritePackLoader.normalise_key(_new_name.text)[0]
	if _sources.has(key):
		_say("There is already an animation called %s." % key)
	else:
		var src := SpritePackLoader.ClipSource.new()
		src.key = key
		_set_picture(src, _choices[0])
		_sources[key] = src
		_say("Added %s. Now choose its picture and how the frames are laid out." % key)
	_new_name.text = ""
	_fill_clip_list(key)


func _remove_clip() -> void:
	if _key == "":
		return
	_sources.erase(_key)
	_say("Removed %s from character.json. (A picture named after an animation is still found by its name.)" % _key)
	_fill_clip_list("idle")


## Points an animation at a choice from the "Picture" list: a file, or a folder ("name/").
func _set_picture(src: SpritePackLoader.ClipSource, choice: String) -> void:
	if choice.ends_with("/"):
		src.folder = choice.trim_suffix("/")
		src.file = ""
	else:
		src.file = choice
		src.folder = ""
	# A new picture starts with the grid its name gives, as the app reads it when it loads the
	# character: walk_8x1.png is 8 frames across and 1 down; a name without a grid is 1 x 1.
	var from_name := SpritePackLoader.normalise_key(choice.trim_suffix("/").get_basename())
	src.columns = from_name[1] if src.file != "" else 1
	src.rows = from_name[2] if src.file != "" else 1
	src.start = 0
	src.count = 0
	src.rects.clear()


## The "Picture" list's entry for [param src]: its file, or its folder followed by "/".
func _choice_of(src: SpritePackLoader.ClipSource) -> String:
	return src.folder + "/" if src.folder != "" else src.file


# ---- Editing --------------------------------------------------------------------------------

## Called whenever something in the form changes: copies the form into the character and
## the animation, and reads the frames again if their layout changed.
func _on_form_changed(_value: Variant = null) -> void:
	if _loading or _options == null:
		return
	_options.display_name = _name_edit.text
	_options.height = _height.value
	_options.facing = -1 if _facing.selected == 1 else 1
	_options.pixel_art = _pixel_art.button_pressed
	_options.fps = _default_fps.value
	var src := _src()
	if src == null:
		return
	var layout_before := _layout_of(src)
	var new_picture := _picture.selected >= 0 and _picture.selected < _choices.size() \
			and _choices[_picture.selected] != _choice_of(src)
	if new_picture:
		# Another picture: its grid comes from its name, and the boxes below show it.
		_set_picture(src, _choices[_picture.selected])
		_loading = true
		_columns.value = src.columns
		_rows.value = src.rows
		_start.value = src.start
		_count.value = src.count
		_loading = false
	else:
		src.columns = int(_columns.value)
		src.rows = int(_rows.value)
		src.start = int(_start.value)
		src.count = int(_count.value)
	src.fps = _fps.value
	src.loop = _loop.button_pressed
	src.display_name = _menu_name.text.strip_edges()
	src.scale = _scale.value
	src.has_anchor = _own_feet.button_pressed
	if src.has_anchor:
		src.anchor = Vector2(_feet_x.value, _feet_y.value)
	if _layout_of(src) != layout_before:
		_reload_frames()
	else:
		_show_frame_details()
	_canvas.queue_redraw()


## Everything that decides which pictures an animation is made of, as one piece of text,
## so that two layouts can be compared.
func _layout_of(src: SpritePackLoader.ClipSource) -> String:
	return "%s|%s|%d|%d|%d|%d" % [src.file, src.folder, src.columns, src.rows, src.start, src.count]


## Reads the frames of the animation being edited, for the preview.
func _reload_frames() -> void:
	_frames.clear()
	_sheet = null
	_frame_size = Vector2.ONE
	var src := _src()
	if src == null:
		_canvas.queue_redraw()
		return
	var counted: Variant = SpritePackLoader.count_frames(_dir, src, _options)
	if counted is String:
		_say("%s: %s" % [_key, counted])
	else:
		var read: Variant = SpritePackLoader.read_frames(_dir, src, _options, counted)
		if read is String:
			_say("%s: %s" % [_key, read])
		else:
			var images: Array[Image] = read
			# The app guesses the feet are at the bottom middle of everything drawn in any frame.
			var used := Rect2i()
			for image in images:
				_frames.append(ImageTexture.create_from_image(image))
				_frame_size = Vector2(maxf(_frame_size.x, image.get_width()), maxf(_frame_size.y, image.get_height()))
				var rect := image.get_used_rect()
				if rect.size.x > 0 and rect.size.y > 0:
					used = rect if used.size.x == 0 else used.merge(rect)
			if used.size.x == 0:
				used = Rect2i(0, 0, int(_frame_size.x), int(_frame_size.y))
			_auto_feet = Vector2(used.position.x + used.size.x / 2.0, used.end.y)
			_say("%s: %d frames of %d x %d pixels" % [_key, _frames.size(), int(_frame_size.x), int(_frame_size.y)])
			# Any animation made from one file can show the whole of it (a 1 x 1 "sheet" too), so
			# "Show the whole picture" always shows the picture and its grid.
			if src.file != "":
				var whole: Variant = SpritePackLoader.read_image(_dir.path_join(src.file))
				if whole is Image:
					_sheet = ImageTexture.create_from_image(whole)

	# Frame timings listed one by one must match the number of frames.
	if not src.durations.is_empty() and not _frames.is_empty():
		var last := src.durations[src.durations.size() - 1]
		while src.durations.size() < _frames.size():
			src.durations.append(last)
		if src.durations.size() > _frames.size():
			src.durations.resize(_frames.size())
	_frame = clampi(_frame, 0, maxi(_frames.size() - 1, 0))
	_loading = true
	_frame_slider.max_value = maxi(_frames.size() - 1, 0)
	_frame_slider.editable = _frames.size() > 1
	_loading = false
	_show_frame_details()
	_canvas.queue_redraw()


## How long frame [param index] of the animation is shown, in seconds.
func _seconds_of(index: int) -> float:
	var src := _src()
	if src != null and index < src.durations.size():
		return src.durations[index]
	var fps := _options.fps
	if src != null and src.fps > 0.0:
		fps = src.fps
	return 1.0 / clampf(fps, 0.5, 120.0)


## Updates the parts of the window that describe the current frame.
func _show_frame_details() -> void:
	var src := _src()
	_loading = true
	_frame_label.text = Labels.text("editor.frame_of", {"frame": mini(_frame + 1, _frames.size()), "count": _frames.size()})
	_frame_slider.value = _frame
	_frame_ms.value = roundf(_seconds_of(_frame) * 1000.0)
	if src != null:
		var on_grid := src.folder == "" and src.rects.is_empty()
		_columns.editable = on_grid
		_rows.editable = on_grid
		_start.editable = on_grid
		_count.editable = on_grid
		_same_time.disabled = src.durations.is_empty()
		var feet := src.anchor if src.has_anchor else _auto_feet
		_feet_x.value = feet.x
		_feet_y.value = feet.y
		_feet_x.editable = src.has_anchor
		_feet_y.editable = src.has_anchor
		# A folder of separate frames has no one picture to show whole.
		_show_sheet.disabled = src.file == ""
		if _show_sheet.disabled:
			_show_sheet.set_pressed_no_signal(false)
	_loading = false


func _on_frame_slider(value: float) -> void:
	if _loading:
		return
	_frame = int(value)
	_show_frame_details()
	_canvas.queue_redraw()


## Changing one frame's time gives every frame a time of its own.
func _on_frame_ms_changed(value: float) -> void:
	var src := _src()
	if _loading or src == null or _frames.is_empty():
		return
	if src.durations.is_empty():
		var usual := _seconds_of(0)
		for i in range(_frames.size()):
			src.durations.append(usual)
	src.durations[_frame] = maxf(value, 1.0) / 1000.0
	_same_time.disabled = false


func _clear_durations() -> void:
	var src := _src()
	if src == null:
		return
	src.durations = PackedFloat64Array()
	_show_frame_details()
	_say("Every frame of %s now lasts the same time, set by its frames per second." % _key)


func _toggle_play() -> void:
	_playing = not _playing
	_play.text = Labels.text("editor.pause") if _playing else Labels.text("editor.play")
	_clock = 0.0


func _redraw(_value: Variant = null) -> void:
	_canvas.queue_redraw()


func _process(delta: float) -> void:
	if not _playing or _frames.size() < 2:
		return
	_clock += delta
	# Move on by as many frames as the time that has passed covers.
	while _clock >= _seconds_of(_frame):
		_clock -= _seconds_of(_frame)
		_frame = (_frame + 1) % _frames.size()
	_show_frame_details()
	_canvas.queue_redraw()


# ---- The picture ------------------------------------------------------------------------------

func _draw_canvas() -> void:
	var area := _canvas.size
	_canvas.draw_rect(Rect2(Vector2.ZERO, area), BACKGROUND.darkened(0.25))
	var src := _src()
	if src == null or _frames.is_empty():
		return
	if _show_sheet.button_pressed and _sheet != null:
		_draw_whole_picture(src, area)
		return

	# One frame, as large as fits, with the floor line and the feet marked.
	var texture := _frames[clampi(_frame, 0, _frames.size() - 1)]
	_view_scale = minf(area.x * 0.9 / _frame_size.x, area.y * 0.9 / _frame_size.y)
	_view_offset = (area - _frame_size * _view_scale) / 2.0
	_canvas.draw_rect(Rect2(_view_offset, _frame_size * _view_scale), GRID_COLOR, false, 1.0)
	_canvas.draw_texture_rect(texture, Rect2(_view_offset, texture.get_size() * _view_scale), false)
	var feet := src.anchor if src.has_anchor else _auto_feet
	var at := _view_offset + feet * _view_scale
	_canvas.draw_line(Vector2(0.0, at.y), Vector2(area.x, at.y), GRID_COLOR, 1.0)
	_canvas.draw_line(at + Vector2(-12, 0), at + Vector2(12, 0), FEET_COLOR, 2.0)
	_canvas.draw_line(at + Vector2(0, -12), at + Vector2(0, 12), FEET_COLOR, 2.0)


## The whole sheet with its grid, and the cells this animation uses picked out.
func _draw_whole_picture(src: SpritePackLoader.ClipSource, area: Vector2) -> void:
	var sheet_size := _sheet.get_size()
	var zoom := minf(area.x * 0.95 / sheet_size.x, area.y * 0.95 / sheet_size.y)
	var corner := (area - sheet_size * zoom) / 2.0
	_canvas.draw_texture_rect(_sheet, Rect2(corner, sheet_size * zoom), false)
	if not src.rects.is_empty():
		for i in range(src.rects.size()):
			var rect := Rect2(src.rects[i])
			var color := FEET_COLOR if i == _frame else USED_COLOR
			_canvas.draw_rect(Rect2(corner + rect.position * zoom, rect.size * zoom), color, false, 2.0)
		return
	var cell := Vector2(floorf(sheet_size.x / src.columns), floorf(sheet_size.y / src.rows)) * zoom
	for c in range(src.columns + 1):
		_canvas.draw_line(corner + Vector2(c * cell.x, 0.0), corner + Vector2(c * cell.x, src.rows * cell.y), GRID_COLOR, 1.0)
	for r in range(src.rows + 1):
		_canvas.draw_line(corner + Vector2(0.0, r * cell.y), corner + Vector2(src.columns * cell.x, r * cell.y), GRID_COLOR, 1.0)
	for i in range(_frames.size()):
		var index := src.start + i
		@warning_ignore("integer_division")
		var where := corner + Vector2((index % src.columns) * cell.x, (index / src.columns) * cell.y)
		var color := FEET_COLOR if i == _frame else USED_COLOR
		_canvas.draw_rect(Rect2(where + Vector2.ONE, cell - Vector2.ONE * 2.0), color, false, 2.0)


## A click on the picture puts the feet there (when "Set the feet myself" is ticked).
func _on_canvas_input(event: InputEvent) -> void:
	var button := event as InputEventMouseButton
	if button == null or not button.pressed or button.button_index != MOUSE_BUTTON_LEFT:
		return
	var src := _src()
	if src == null or _frames.is_empty() or _show_sheet.button_pressed:
		return
	if not src.has_anchor:
		_say("Tick \"Set the feet myself\" first, then click where the point between the feet is.")
		return
	var pixel := (button.position - _view_offset) / _view_scale
	src.anchor = Vector2(roundf(pixel.x), roundf(pixel.y))
	_say("Feet of %s set to (%d, %d)." % [_key, int(src.anchor.x), int(src.anchor.y)])
	_show_frame_details()
	_canvas.queue_redraw()


# ---- Saving -------------------------------------------------------------------------------------

func _save() -> void:
	if _dir == "" or _options == null:
		return
	# Start from the file as it was, so settings this tool does not show are kept.
	var data := _manifest.duplicate(true)
	data["name"] = _options.display_name
	data["height"] = _options.height
	data["facing"] = "left" if _options.facing < 0 else "right"
	data["pixelArt"] = _options.pixel_art
	data["fps"] = _options.fps
	var clips := {}
	for key in _keys:
		var src: SpritePackLoader.ClipSource = _sources[key]
		clips[key] = src.to_manifest()
	data["clips"] = clips

	var path := _dir.path_join(SpritePackLoader.MANIFEST_NAME)
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		_say("Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())])
		return
	file.store_string(JSON.stringify(data, "  ") + "\n")
	file.close()
	_manifest = data

	# Load the character the way the app will, to catch any mistake straight away.
	var check: Variant = SpritePackLoader.load_pack("check", _dir)
	if check is String:
		_say("Saved, but the app cannot load it yet: %s" % check)
	else:
		(check as SpriteCharacter).close()
		_say("Saved %s. In the app: right-click a mate, Character > Reload characters." % path)
	saved.emit(_dir)


# ---- Adding pictures ------------------------------------------------------------------------------

## Asks for pictures or GIFs to add to the character. With [param replace_selected], one file
## becomes the selected animation's pictures ("update an existing model").
func _choose_pictures(replace_selected: bool) -> void:
	if _dir == "":
		return
	if replace_selected and _key == "":
		_say("Pick the animation to replace first.")
		return
	var mode := FileDialog.FILE_MODE_OPEN_FILE if replace_selected else FileDialog.FILE_MODE_OPEN_FILES
	var title := Labels.text("studio.anim_replace") if replace_selected else Labels.text("studio.anim_add_pictures")
	StudioUI.pick(self, title, mode, StudioUI.buddy_file_filters(), func(paths: PackedStringArray) -> void:
		_add_pictures(paths, _key if replace_selected else ""))


## Copies [param paths] into the character's folder (GIFs become sprite sheets) and reopens it.
func _add_pictures(paths: PackedStringArray, clip_key: String) -> void:
	var result := BuddyImporter.add_files(_dir, paths, clip_key)
	if not result.ok:
		_say(result.error)
		return
	var keep := clip_key if clip_key != "" else _key
	var index := _folders.find(_dir)
	if index >= 0:
		_open_character(index)
	if _keys.has(keep):
		_clip_list.select(_keys.find(keep))
		_on_clip_selected(_keys.find(keep))
	_say("Added. " + " ".join(result.notes))
	saved.emit(_dir)
