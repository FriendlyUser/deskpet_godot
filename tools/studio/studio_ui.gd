class_name StudioUI
## Small building blocks shared by Buddy Studio's tabs: labelled form rows, buttons, file
## pickers, a name prompt, and the Studio's look ([method make_theme]).
##
## Everything is built in code rather than in .tscn scenes, so each tab can be read top to
## bottom in one file, and so every visible word can come from [Labels].

## The Studio's colours. Change these to restyle it.
const BACKGROUND := Color("#1d2033")
const PANEL := Color("#262a40")
const FIELD := Color("#171a2a")
const ACCENT := Color("#3cf2ff")
const ACCENT_DARK := Color("#1f8a99")
const TEXT := Color("#e8ebff")
const MUTED := Color("#9aa0c3")
const WARNING := Color("#ffb85c")


## The Studio's look: dark panels, rounded buttons, a bright accent. Applied to the Studio's
## root, so it never changes the look of anything else.
static func make_theme() -> Theme:
	var theme := Theme.new()
	theme.default_font_size = 15
	theme.set_color("font_color", "Label", TEXT)
	theme.set_color("font_color", "Button", TEXT)
	theme.set_color("font_color", "CheckBox", TEXT)
	theme.set_color("font_color", "LineEdit", TEXT)
	theme.set_color("font_color", "TextEdit", TEXT)
	theme.set_color("font_color", "ItemList", TEXT)
	theme.set_color("font_selected_color", "ItemList", Color.BLACK)
	theme.set_color("font_hover_color", "Button", Color.WHITE)
	theme.set_color("font_pressed_color", "Button", Color.BLACK)

	theme.set_stylebox("normal", "Button", _box(PANEL.lightened(0.08), 8, ACCENT_DARK, 1))
	theme.set_stylebox("hover", "Button", _box(PANEL.lightened(0.18), 8, ACCENT, 1))
	theme.set_stylebox("pressed", "Button", _box(ACCENT, 8))
	theme.set_stylebox("disabled", "Button", _box(PANEL, 8))
	theme.set_stylebox("focus", "Button", _box(Color(0, 0, 0, 0), 8, ACCENT, 1))
	for kind in ["LineEdit", "TextEdit", "SpinBox"]:
		theme.set_stylebox("normal", kind, _box(FIELD, 6, PANEL.lightened(0.2), 1))
		theme.set_stylebox("focus", kind, _box(FIELD, 6, ACCENT, 1))
	theme.set_stylebox("panel", "ItemList", _box(FIELD, 8))
	theme.set_stylebox("selected", "ItemList", _box(ACCENT, 6))
	theme.set_stylebox("selected_focus", "ItemList", _box(ACCENT, 6))
	theme.set_stylebox("panel", "Tree", _box(FIELD, 8))
	theme.set_stylebox("panel", "PanelContainer", _box(PANEL, 10))
	theme.set_stylebox("panel", "TabContainer", _box(PANEL, 10))
	theme.set_stylebox("tab_selected", "TabContainer", _box(ACCENT, 8, Color(0, 0, 0, 0), 0, 14))
	theme.set_stylebox("tab_unselected", "TabContainer", _box(BACKGROUND.lightened(0.06), 8, Color(0, 0, 0, 0), 0, 14))
	theme.set_stylebox("tab_hovered", "TabContainer", _box(PANEL.lightened(0.2), 8, Color(0, 0, 0, 0), 0, 14))
	theme.set_color("font_selected_color", "TabContainer", Color.BLACK)
	theme.set_color("font_unselected_color", "TabContainer", MUTED)
	theme.set_color("font_hovered_color", "TabContainer", TEXT)
	return theme


static func _box(colour: Color, radius: int, border: Color = Color(0, 0, 0, 0), border_width: int = 0,
		side_margin: int = 8) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.set_corner_radius_all(radius)
	box.border_color = border
	box.set_border_width_all(border_width)
	box.content_margin_left = side_margin
	box.content_margin_right = side_margin
	box.content_margin_top = 5
	box.content_margin_bottom = 5
	return box


# ---- Controls ----------------------------------------------------------------------------

static func label(text: String, wrapped: bool = false) -> Label:
	var l := Label.new()
	l.text = text
	if wrapped:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(120, 0)
	return l


## A label in the accent colour, for the top of a section.
static func heading(text: String) -> Label:
	var l := label(text)
	l.add_theme_color_override("font_color", ACCENT)
	l.add_theme_font_size_override("font_size", 18)
	return l


## A quieter label for explanations.
static func note(text: String) -> Label:
	var l := label(text, true)
	l.add_theme_color_override("font_color", MUTED)
	return l


static func button(text: String, pressed: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.pressed.connect(pressed)
	return b


## A row with [param caption] on the left and [param control] on the right, added to [param form].
static func field(form: Container, caption: String, control: Control, control_width: float = 260.0) -> HBoxContainer:
	var row := HBoxContainer.new()
	var l := label(caption)
	# A fixed caption width keeps every row's control lined up under the one above.
	l.custom_minimum_size = Vector2(210, 0)
	l.clip_text = true
	row.add_child(l)
	control.custom_minimum_size = Vector2(control_width, 0)
	control.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(control)
	form.add_child(row)
	return row


static func line_edit(text: String = "", placeholder: String = "") -> LineEdit:
	var e := LineEdit.new()
	e.text = text
	e.placeholder_text = placeholder
	return e


static func spin(lowest: float, highest: float, step: float, value: float) -> SpinBox:
	var s := SpinBox.new()
	s.min_value = lowest
	s.max_value = highest
	s.step = step
	s.value = value
	return s


static func options(items: Array) -> OptionButton:
	var o := OptionButton.new()
	for item in items:
		o.add_item(str(item))
	return o


static func check(text: String, on: bool) -> CheckBox:
	var c := CheckBox.new()
	c.text = text
	c.button_pressed = on
	return c


## A read-only text box with a fixed-width font, for reports.
static func report_box() -> TextEdit:
	var t := TextEdit.new()
	t.editable = false
	var mono := SystemFont.new()
	mono.font_names = PackedStringArray(["Consolas", "Menlo", "DejaVu Sans Mono", "monospace"])
	t.add_theme_font_override("font", mono)
	t.add_theme_font_size_override("font_size", 13)
	return t


# ---- Dialogs -----------------------------------------------------------------------------------

## Shows a native file picker. [param mode] is a [enum FileDialog.FileMode]; [param done] gets a
## [PackedStringArray] of the chosen paths (one for a single file or folder).
static func pick(parent: Node, title: String, mode: FileDialog.FileMode, filters: PackedStringArray, done: Callable) -> void:
	var dialog := FileDialog.new()
	dialog.title = title
	dialog.file_mode = mode
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.use_native_dialog = true
	dialog.filters = filters
	var finish := func(paths: PackedStringArray) -> void:
		dialog.queue_free()
		done.call(paths)
	dialog.file_selected.connect(func(path: String) -> void: finish.call(PackedStringArray([path])))
	dialog.files_selected.connect(func(paths: PackedStringArray) -> void: finish.call(paths))
	dialog.dir_selected.connect(func(path: String) -> void: finish.call(PackedStringArray([path])))
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	dialog.popup_centered(Vector2i(900, 600))


## The filters for pictures, GIFs and ZIP files.
static func buddy_file_filters() -> PackedStringArray:
	return PackedStringArray(["*.png, *.gif, *.zip, *.webp, *.jpg, *.jpeg ; Pictures, GIFs and ZIP files"])


## Asks for a line of text. [param done] gets the text (only if OK was pressed and it is not empty).
static func ask_text(parent: Node, title: String, caption: String, start: String, done: Callable) -> void:
	var dialog := ConfirmationDialog.new()
	dialog.title = title
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.cancel_button_text = Labels.text("studio.cancel")
	var box := VBoxContainer.new()
	box.add_child(label(caption))
	var edit := line_edit(start)
	edit.custom_minimum_size = Vector2(360, 0)
	box.add_child(edit)
	dialog.add_child(box)
	dialog.register_text_enter(edit)
	dialog.confirmed.connect(func() -> void:
		var text := edit.text.strip_edges()
		dialog.queue_free()
		if text != "":
			done.call(text))
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	dialog.popup_centered(Vector2i(420, 140))
	edit.grab_focus()
	edit.select_all()


## Asks a yes/no question; [param done] is called only for yes.
static func confirm(parent: Node, title: String, text: String, done: Callable) -> void:
	var dialog := ConfirmationDialog.new()
	dialog.title = title
	dialog.dialog_text = text
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.cancel_button_text = Labels.text("studio.cancel")
	dialog.confirmed.connect(func() -> void:
		dialog.queue_free()
		done.call())
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	dialog.popup_centered()


## A message box.
static func tell(parent: Node, title: String, text: String) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = title
	dialog.dialog_text = text
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.confirmed.connect(dialog.queue_free)
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	dialog.popup_centered()


# ---- Windows --------------------------------------------------------------------------------

## Shows [param window] in the middle of the screen the mouse pointer is on (the one the user
## is looking at), as close to [param wanted] in size as that screen allows, and brings it to
## the front. (Godot's own move_to_center() uses the screen at the desktop's top-left corner,
## which with several monitors is often not the one the user is on.)
static func show_on_current_screen(window: Window, wanted: Vector2i) -> void:
	var screen := screen_under_mouse()
	var area := DisplayServer.screen_get_usable_rect(screen)
	var fitted := Vector2i(mini(wanted.x, area.size.x - 40), mini(wanted.y, area.size.y - 40))
	fitted = fitted.max(Vector2i(320, 240))
	if window.mode == Window.MODE_MINIMIZED or window.mode == Window.MODE_MAXIMIZED:
		window.mode = Window.MODE_WINDOWED
	window.size = fitted
	@warning_ignore("integer_division")
	window.position = area.position + (area.size - fitted) / 2
	bring_to_front(window)


## Brings [param window] to the front, restoring it if it was minimised.
static func bring_to_front(window: Window) -> void:
	if window.mode == Window.MODE_MINIMIZED:
		window.mode = Window.MODE_WINDOWED
	window.show()
	window.grab_focus()  # (in Godot 4.7 this also raises the window; move_to_foreground() is deprecated)


## The screen the mouse pointer is on (the primary screen if it cannot be told).
static func screen_under_mouse() -> int:
	var mouse := DisplayServer.mouse_get_position()
	for i in range(DisplayServer.get_screen_count()):
		if Rect2i(DisplayServer.screen_get_position(i), DisplayServer.screen_get_size(i)).has_point(mouse):
			return i
	return DisplayServer.get_primary_screen()


## Turns the app's see-through, frameless, always-on-top main window (made that way for the
## desktop mates) into an ordinary window, for the tools that run in it on their own.
static func make_window_ordinary(window: Window, title: String, wanted: Vector2i) -> void:
	window.transparent_bg = false
	if Engine.is_embedded_in_editor():
		return  # shown inside the Godot editor, which looks after the window itself
	window.transparent = false
	window.borderless = false
	window.always_on_top = false
	window.unfocusable = false
	window.unresizable = false
	window.mouse_passthrough_polygon = PackedVector2Array()
	window.title = title
	show_on_current_screen(window, wanted)


# ---- Pictures -------------------------------------------------------------------------------

## A small picture of a buddy (the first frame of its idle animation, trimmed), or null.
## Drawn characters have no pictures to show, so they get the app's icon.
static func thumbnail(info: CharacterLibrary.CharacterInfo, size: int = 64) -> Texture2D:
	if info.drawn:
		return load("res://icon.svg") as Texture2D
	var described: Variant = SpritePackLoader.describe_pack(info.folder)
	if described is String:
		return null
	var sources: Dictionary = described["sources"]
	if sources.is_empty():
		return null
	var src: SpritePackLoader.ClipSource = sources["idle"] if sources.has("idle") else sources.values()[0]
	var read: Variant = SpritePackLoader.read_frames(info.folder, src, described["options"], 1)
	if read is String or (read as Array).is_empty():
		return null
	var image: Image = (read as Array)[0]
	var used := image.get_used_rect()
	if used.size.x > 0 and used.size.y > 0:
		image = image.get_region(used)
	var longest := maxi(image.get_width(), image.get_height())
	if longest > size:
		var scale := float(size) / longest
		image.resize(maxi(1, roundi(image.get_width() * scale)), maxi(1, roundi(image.get_height() * scale)),
			Image.INTERPOLATE_LANCZOS)
	return ImageTexture.create_from_image(image)
