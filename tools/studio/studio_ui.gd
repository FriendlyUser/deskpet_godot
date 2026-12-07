class_name StudioUI
## Small building blocks shared by Buddy Studio's tabs and the app's own dialogs: labelled form
## rows, settings cards, buttons, file pickers, message boxes, and the Studio's look
## ([method make_theme]).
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

## The size of ordinary text in the Studio, and with touch (see [method make_theme]).
const TEXT_SIZE := 15
const TOUCH_TEXT_SIZE := 16
## The smallest text shrinks to when it is too long for its place (see [method fit_text]).
const SMALLEST_TEXT_SIZE := 11
## How far a finger may move on a page made for fingers (see [method let_fingers_scroll]) before
## it is a swipe rather than a tap, in the page's own units. On a phone one unit is about one of
## Android's "dp", and 8 dp is how far Android itself lets a tap wander. (A page drawn bigger or
## smaller than usual, such as the zoomed Reminders window, scales it to match: see
## [RemindersView].)
const TOUCH_SLOP := 8


## The Studio's look: dark panels, rounded buttons, a bright accent. Applied to the Studio's
## root, so it never changes the look of anything else. With [param touch], everything is a
## little bigger, for fingers (see [Platform]).
static func make_theme(touch: bool = false) -> Theme:
	var theme := Theme.new()
	var pad := 10 if touch else 5
	theme.default_font_size = TOUCH_TEXT_SIZE if touch else TEXT_SIZE
	for kind in ["Label", "Button", "CheckBox", "CheckButton", "LineEdit", "TextEdit", "ItemList"]:
		theme.set_color("font_color", kind, TEXT)
	theme.set_color("font_selected_color", "ItemList", Color.BLACK)
	theme.set_color("font_hover_color", "Button", Color.WHITE)
	theme.set_color("font_pressed_color", "Button", Color.BLACK)
	theme.set_color("font_disabled_color", "Button", MUTED.darkened(0.3))

	theme.set_stylebox("normal", "Button", _box(PANEL.lightened(0.08), 8, ACCENT_DARK, 1, 10, pad))
	theme.set_stylebox("hover", "Button", _box(PANEL.lightened(0.18), 8, ACCENT, 1, 10, pad))
	theme.set_stylebox("pressed", "Button", _box(ACCENT, 8, Color(0, 0, 0, 0), 0, 10, pad))
	theme.set_stylebox("disabled", "Button", _box(PANEL, 8, Color(0, 0, 0, 0), 0, 10, pad))
	theme.set_stylebox("focus", "Button", _box(Color(0, 0, 0, 0), 8, ACCENT, 1, 10, pad))
	# Tick boxes and switches are buttons too, but only their little box should light up, not
	# the whole row.
	for kind in ["CheckBox", "CheckButton"]:
		for state in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
			theme.set_stylebox(state, kind, _box(Color(0, 0, 0, 0), 8, Color(0, 0, 0, 0), 0, 2, pad))
		for colour in ["font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
			theme.set_color(colour, kind, Color.WHITE)
	# A switch that is on shows the accent colour, so on and off can be told apart at a glance.
	for mirrored in ["", "_mirrored"]:
		theme.set_icon("checked" + mirrored, "CheckButton", _switch_icon(mirrored == "", ACCENT, FIELD))
		theme.set_icon("unchecked" + mirrored, "CheckButton", _switch_icon(mirrored != "", PANEL.lightened(0.25), MUTED))
	for kind in ["LineEdit", "TextEdit", "SpinBox"]:
		theme.set_stylebox("normal", kind, _box(FIELD, 6, PANEL.lightened(0.2), 1, 8, pad))
		theme.set_stylebox("focus", kind, _box(FIELD, 6, ACCENT, 1, 8, pad))
	theme.set_stylebox("read_only", "LineEdit", _box(FIELD, 6, Color(0, 0, 0, 0), 0, 8, pad))
	theme.set_stylebox("panel", "ItemList", _box(FIELD, 8))
	theme.set_stylebox("selected", "ItemList", _box(ACCENT, 6))
	theme.set_stylebox("selected_focus", "ItemList", _box(ACCENT, 6))
	theme.set_stylebox("panel", "Tree", _box(FIELD, 8))
	theme.set_stylebox("panel", "PanelContainer", _box(PANEL, 10))
	theme.set_stylebox("panel", "TabContainer", _box(PANEL, 10))
	theme.set_stylebox("tab_selected", "TabContainer", _box(ACCENT, 8, Color(0, 0, 0, 0), 0, 14, pad))
	theme.set_stylebox("tab_unselected", "TabContainer", _box(BACKGROUND.lightened(0.06), 8, Color(0, 0, 0, 0), 0, 14, pad))
	theme.set_stylebox("tab_hovered", "TabContainer", _box(PANEL.lightened(0.2), 8, Color(0, 0, 0, 0), 0, 14, pad))
	theme.set_color("font_selected_color", "TabContainer", Color.BLACK)
	theme.set_color("font_unselected_color", "TabContainer", MUTED)
	theme.set_color("font_hovered_color", "TabContainer", TEXT)
	# A "card": one group of settings, a shade lighter than whatever it sits on (see card()).
	theme.set_type_variation("Card", "PanelContainer")
	theme.set_stylebox("panel", "Card", _box(PANEL.lightened(0.04), 12, PANEL.lightened(0.16), 1, 14, 12))
	# A place where a folder's path is shown (see path_label()).
	theme.set_type_variation("PathBox", "PanelContainer")
	theme.set_stylebox("panel", "PathBox", _box(FIELD, 6, Color(0, 0, 0, 0), 0, 10, 8))
	return theme


## The picture of an on/off switch: a rounded track with a knob at one end. It is drawn from
## a little SVG, so it stays sharp however much a phone's screen scales the window.
static func _switch_icon(knob_right: bool, track: Color, knob: Color) -> Texture2D:
	var svg := "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"42\" height=\"24\">" \
			+ "<rect x=\"1\" y=\"1\" width=\"40\" height=\"22\" rx=\"11\" fill=\"#%s\"/>" % track.to_html(false) \
			+ "<circle cx=\"%d\" cy=\"12\" r=\"8\" fill=\"#%s\"/></svg>" % [30 if knob_right else 12, knob.to_html(false)]
	return DPITexture.create_from_string(svg)


static func _box(colour: Color, radius: int, border: Color = Color(0, 0, 0, 0), border_width: int = 0,
		side_margin: int = 8, top_margin: int = 5) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.set_corner_radius_all(radius)
	box.border_color = border
	box.set_border_width_all(border_width)
	box.content_margin_left = side_margin
	box.content_margin_right = side_margin
	box.content_margin_top = top_margin
	box.content_margin_bottom = top_margin
	return box


# ---- Controls ----------------------------------------------------------------------------

## A label showing [param text]; with [param wrapped], long text wraps onto more lines.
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


## Lets [param l]'s text shrink, down to [constant SMALLEST_TEXT_SIZE], when it is too long for
## the room the label has, rather than being cut off: a caption renamed or translated on the
## Labels tab, say, or a title on a narrow window. Text that fits keeps its normal size, and only
## text too long even at the smallest size is still cut off. ([member Label.resize_font_to_fit],
## new in Godot 4.8.) Returns [param l].
static func fit_text(l: Label) -> Label:
	var normal := l.get_theme_font_size("font_size") if l.has_theme_font_size_override("font_size") \
			else (TOUCH_TEXT_SIZE if Platform.inside_window() else TEXT_SIZE)
	l.resize_font_to_fit = true
	l.minimum_font_size = mini(SMALLEST_TEXT_SIZE, normal)
	l.maximum_font_size = normal
	# The text is fitted to the label's height as well as its width, so the label is given one
	# line of the normal size: left to itself, it would be as tall as the smallest size, and
	# that is all the text would ever get.
	l.custom_minimum_size.y = maxf(l.custom_minimum_size.y, ceilf(l.get_theme_font("font").get_height(normal)))
	return l


## A quieter label for explanations.
static func note(text: String) -> Label:
	var l := label(text, true)
	l.add_theme_color_override("font_color", MUTED)
	return l


## A button showing [param text] that calls [param pressed] when clicked.
static func button(text: String, pressed: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.pressed.connect(pressed)
	return b


## A row with [param caption] on the left and [param control] on the right, added to [param form].
static func field(form: Container, caption: String, control: Control, control_width: float = 260.0,
		caption_width: float = 210.0) -> HBoxContainer:
	var row := HBoxContainer.new()
	var l := label(caption)
	# A fixed caption width keeps every row's control lined up under the one above. A caption
	# too long for it is made smaller, and only cut off if it is far too long.
	l.custom_minimum_size = Vector2(caption_width, 0)
	l.clip_text = true
	fit_text(l)
	row.add_child(l)
	control.custom_minimum_size = Vector2(control_width, 0)
	control.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(control)
	form.add_child(row)
	return row


## A one-line text box holding [param text], with [param placeholder] shown while it is empty.
static func line_edit(text: String = "", placeholder: String = "") -> LineEdit:
	var e := LineEdit.new()
	e.text = text
	e.placeholder_text = placeholder
	return e


## The strings in [param among] closest to [param typed], best first and at most
## [param at_most] of them, found with Godot's [FuzzySearch]: what a search box shows when
## nothing has the letters exactly as they were typed (a typo). Only good matches are given:
## FuzzySearch scores a close one above 0.
static func closest(typed: String, among: PackedStringArray, at_most: int = 5) -> PackedStringArray:
	var fuzzy := FuzzySearch.new()
	fuzzy.max_results = at_most
	var out := PackedStringArray()
	for found: FuzzySearchMatch in fuzzy.search_all(typed, among):
		if found.score > 0.0:
			out.append(found.target)
	return out


## [param typed] with each word of four letters or more that is not in [param words] replaced
## by the closest one that is (see [method closest]), or "" if no word needed changing or none
## could be. Shorter words ("a", "the") are left as they are.
static func corrected(typed: String, words: PackedStringArray) -> String:
	var known := {}
	for w in words:
		known[w] = true
	var out := PackedStringArray()
	var changed := false
	for word in typed.split(" ", false):
		var better := closest(word, words, 1) if not known.has(word) and word.length() >= 4 else PackedStringArray()
		if not better.is_empty():
			out.append(better[0])
			changed = true
		else:
			out.append(word)
	return " ".join(out) if changed else ""


## A number box from [param lowest] to [param highest] in steps of [param step], set to [param value].
static func spin(lowest: float, highest: float, step: float, value: float) -> SpinBox:
	var s := SpinBox.new()
	s.min_value = lowest
	s.max_value = highest
	s.step = step
	s.value = value
	return s


## A drop-down list of [param items].
static func options(items: Array) -> OptionButton:
	var o := OptionButton.new()
	for item in items:
		o.add_item(str(item))
	return o


## A tick box showing [param text], ticked if [param on].
static func check(text: String, on: bool) -> CheckBox:
	var c := CheckBox.new()
	c.text = text
	c.button_pressed = on
	return c


## An on/off switch with its caption on the left, for a row of a settings card.
static func switch(text: String, toggled: Callable) -> CheckButton:
	var s := CheckButton.new()
	s.text = text
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.toggled.connect(toggled)
	return s


## A card: a rounded panel with a heading, for one group of settings. Added to [param parent];
## returns the column to add the card's rows to.
static func card(parent: Container, title: String) -> VBoxContainer:
	var panel := PanelContainer.new()
	panel.theme_type_variation = "Card"
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)
	column.add_child(heading(title))
	return column


## A row of buttons that wraps onto the next line when the window is narrow (as on a phone).
static func button_row(parent: Container) -> HFlowContainer:
	var row := HFlowContainer.new()
	row.add_theme_constant_override("h_separation", 8)
	row.add_theme_constant_override("v_separation", 8)
	parent.add_child(row)
	return row


## A box for showing a folder's path, which wraps instead of running off the edge. Added to
## [param parent]; put a path in the label it returns with [method show_path].
static func path_label(parent: Container) -> Label:
	var box := PanelContainer.new()
	box.theme_type_variation = "PathBox"
	parent.add_child(box)
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(120, 0)
	box.add_child(l)
	return l


## Shows [param path] in a label made by [method path_label]. A long path is broken after a
## slash rather than in the middle of a folder's name; [method shown_path] gives the path back
## exactly as it was, for copying.
static func show_path(l: Label, path: String) -> void:
	l.set_meta("path", path)
	# (A zero-width space is somewhere a line may be broken, and takes up no room.)
	l.text = path.replace("/", "/\u200b").replace("\\", "\\\u200b")


## The path a label was given with [method show_path].
static func shown_path(l: Label) -> String:
	return l.get_meta("path", "")


## Lets a finger scroll [param page] from wherever it lands on it, for a page shown on a touch
## screen. Call it once the page is built.
## [br][br]
## A [ScrollContainer] scrolls when a touch and the drag after it reach it. Godot hands a touch
## to the control under the finger and then to that control's parents, but it stops at the first
## one whose [member Control.mouse_filter] is "stop". Cards ([method card]), the boxes of
## [method path_label], buttons, switches, drop-downs and lists all start as "stop". On the phone's
## Settings page they cover 98% of the page, and 93% of the Reminders window, so on either a
## swipe moved the page only from the thin gaps between cards or from the scroll bar. Here they
## let touches go on up to the page ("pass") instead.
## [br][br]
## A switch or a button still gets the touch first. Once the finger has moved more than
## [constant TOUCH_SLOP] up, down or sideways (on a page that scrolls that way: by default a
## [ScrollContainer] scrolls sideways too, when there is something to scroll to), the page
## starts to scroll and tells every control on it
## ([constant Control.NOTIFICATION_SCROLL_BEGIN]). A button or switch then forgets that it was
## being pressed, so lifting the finger does nothing. A tap that wanders less than that is still
## a tap. Drop-downs open when the finger is lifted rather than when it lands, so that a swipe
## that starts on one scrolls the page instead of opening its list. A list ([ItemList]) picks the
## line under the finger as soon as it lands, so it is given back the line it had once the page
## starts to scroll.
## [br][br]
## Text boxes and number boxes ([SpinBox]) are left as they are: Godot gives one the keyboard as
## soon as a finger lands on it, whatever the finger does next (and a number box's arrows count
## up or down then too). The mouse wheel scrolls the page as before, and a click does
## what it did, except that a drop-down opens as the button comes up rather than as it goes down.
static func let_fingers_scroll(page: ScrollContainer) -> void:
	page.scroll_deadzone = TOUCH_SLOP
	_pass_touches(page, page)


# The controls under [param node] that would keep a touch from [param page] (see
# let_fingers_scroll) pass it on instead. Only the page's own controls: get_children() leaves out
# what Godot keeps inside a control, such as the page's own scroll bars and a drop-down's list.
static func _pass_touches(node: Node, page: ScrollContainer) -> void:
	for child in node.get_children():
		var control := child as Control
		if control == null:
			continue
		if (control is PanelContainer or control is BaseButton or control is ItemList) \
				and control.mouse_filter == Control.MOUSE_FILTER_STOP:
			control.mouse_filter = Control.MOUSE_FILTER_PASS
		if control is OptionButton:
			(control as OptionButton).action_mode = BaseButton.ACTION_MODE_BUTTON_RELEASE
		if control is ItemList:
			_keep_pick_when_scrolled(control as ItemList, page)
		_pass_touches(control, page)


# Gives [param list] back the lines it had picked when a finger landed on it, if that finger then
# scrolls [param page] rather than tapping. Otherwise a swipe that started on the list of the
# user's own sounds would quietly pick another sound, and "Remove" (which does not ask first)
# would delete that one. On a phone, Godot sends a copy of each touch as a mouse button just
# before the touch itself, and the list picks a line on that copy. The list's gui_input signal
# comes before the list's own handling, so the lines picked before it are noted there.
static func _keep_pick_when_scrolled(list: ItemList, page: ScrollContainer) -> void:
	var before := []  # (holds the picked lines while a finger or the mouse is down on the list)
	list.gui_input.connect(func(event: InputEvent) -> void:
		var button := event as InputEventMouseButton
		if button != null and button.button_index == MOUSE_BUTTON_LEFT:
			before.clear()
			if button.pressed:
				before.append(list.get_selected_items()))
	page.scroll_started.connect(func() -> void:
		if before.is_empty() or not is_instance_valid(list):
			return
		var picked: PackedInt32Array = before.pop_back()
		list.deselect_all()
		for line in picked:
			list.select(line, false))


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
	popup_scaled(parent, dialog, Vector2i(900, 600))


## The filters for pictures, GIFs and ZIP files. (The part after the second ";" is for phones,
## whose file pickers go by kind of file rather than by the end of its name.)
static func buddy_file_filters() -> PackedStringArray:
	return PackedStringArray(["*.png, *.gif, *.zip, *.webp, *.jpg, *.jpeg ; Pictures, GIFs and ZIP files ; image/png, image/gif, image/webp, image/jpeg, application/zip"])


## [param wanted], or as much of it as fits in the window [param parent] is in (a dialog on a
## phone is drawn inside the app's own window, which is far narrower than a desktop dialog).
static func _fitted(parent: Node, wanted: Vector2i) -> Vector2i:
	var room := Vector2i(parent.get_viewport().get_visible_rect().size) - Vector2i(24, 24)
	if not parent.get_viewport().gui_embed_subwindows:
		return wanted
	return Vector2i(mini(wanted.x, room.x), mini(wanted.y, room.y))


## Shows [param dialog] (already added under [param parent]) in the middle of its window, as
## close to [param wanted] in size (in points) as fits, drawn at the scale of the screen it opens
## on (see [method Platform.ui_scale_on]). Inside a room the dialog is drawn in the app's window,
## which is scaled already.
static func popup_scaled(parent: Node, dialog: Window, wanted: Vector2i) -> void:
	var scale := 1.0
	if not parent.get_viewport().gui_embed_subwindows:
		var host := parent.get_window()
		scale = Platform.ui_scale_on(host.current_screen if host != null else screen_under_mouse())
	dialog.content_scale_factor = scale
	dialog.popup_centered(Vector2i(Vector2(_fitted(parent, wanted)) * scale))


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
	popup_scaled(parent, dialog, Vector2i(420, 140))
	edit.grab_focus()
	edit.select_all()


## Asks for a colour, with Godot's own colour picker starting at [param start]. [param done]
## gets the colour (only if OK was pressed). The colour has no see-through part: the picker does
## not offer one. Returns the picker, which is in the dialog.
static func ask_colour(parent: Node, title: String, start: Color, done: Callable) -> ColorPicker:
	var dialog := ConfirmationDialog.new()
	dialog.title = title
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.cancel_button_text = Labels.text("studio.cancel")
	var picker := ColorPicker.new()
	picker.edit_alpha = false
	picker.edit_intensity = false  # (nor brighter than the screen's white)
	# (No list of kept colours, which would be forgotten with the dialog, and no picking a colour
	# off the screen, which not every desktop allows.)
	picker.can_add_swatches = false
	picker.presets_visible = false
	picker.sampler_visible = false
	picker.color = Color(start.r, start.g, start.b)
	dialog.add_child(picker)
	dialog.confirmed.connect(func() -> void:
		var picked := Color(picker.color.r, picker.color.g, picker.color.b)
		dialog.queue_free()
		done.call(picked))
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	popup_scaled(parent, dialog, Vector2i(340, 460))
	return picker


## Asks a yes/no question; [param done] is called only for yes.
static func confirm(parent: Node, title: String, text: String, done: Callable) -> void:
	var dialog := ConfirmationDialog.new()
	dialog.title = title
	dialog.dialog_text = text
	dialog.dialog_autowrap = true
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.cancel_button_text = Labels.text("studio.cancel")
	dialog.confirmed.connect(func() -> void:
		dialog.queue_free()
		done.call())
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	popup_scaled(parent, dialog, Vector2i(440, 0))


## A message box.
static func tell(parent: Node, title: String, text: String) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = title
	dialog.dialog_text = text
	dialog.dialog_autowrap = true
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.confirmed.connect(dialog.queue_free)
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	popup_scaled(parent, dialog, Vector2i(520, 0))


## A message box holding a long report in a fixed-width font, which can be scrolled and copied.
static func tell_report(parent: Node, title: String, text: String) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = title
	dialog.ok_button_text = Labels.text("studio.ok")
	var box := report_box()
	box.text = text
	box.custom_minimum_size = Vector2(_fitted(parent, Vector2i(760, 520)))
	dialog.add_child(box)
	dialog.confirmed.connect(dialog.queue_free)
	dialog.canceled.connect(dialog.queue_free)
	parent.add_child(dialog)
	popup_scaled(parent, dialog, Vector2i.ZERO)


# ---- Windows --------------------------------------------------------------------------------

## Shows [param window] in the middle of the screen the mouse pointer is on (the one the user
## is looking at), as close to [param wanted] in size as that screen allows, and brings it to
## the front. (Godot's own move_to_center() uses the screen at the desktop's top-left corner,
## which with several monitors is often not the one the user is on.)
##
## [param wanted] and the window's [member Window.min_size] are in points: on a screen at 150%
## the window is drawn 1.5 times as big, and it keeps following the scale of whichever screen
## it is moved to ([ScaleFollower]). Pass [param follow] false for a window that looks after its
## own scale (the room).
static func show_on_current_screen(window: Window, wanted: Vector2i, follow: bool = true) -> void:
	var screen := screen_under_mouse()
	var area := DisplayServer.screen_get_usable_rect(screen)
	var scale := 1.0
	if follow and not Engine.is_embedded_in_editor():
		scale = ScaleFollower.attach(window, screen)
	var scaled := Vector2i(Vector2(wanted) * scale)
	var fitted := Vector2i(mini(scaled.x, area.size.x - 40), mini(scaled.y, area.size.y - 40))
	fitted = fitted.max(Vector2i(320, 240))
	if window.mode == Window.MODE_MINIMIZED or window.mode == Window.MODE_MAXIMIZED:
		window.mode = Window.MODE_WINDOWED
	window.size = fitted
	if follow and not Engine.is_embedded_in_editor():
		ScaleFollower.remember(window, Vector2(wanted), fitted)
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
static func make_window_ordinary(window: Window, title: String, wanted: Vector2i, follow: bool = true) -> void:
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
	show_on_current_screen(window, wanted, follow)


## Keeps a window drawn at the scale of the screen it is on ([method Platform.ui_scale_on]):
## sets its [member Window.content_scale_factor], scales its minimum size, and, when it is moved
## to a screen with another scale, grows or shrinks it to match. It looks twice a second; Godot
## has no signal for it. A change of interface size on the Settings page is followed at once
## ([method rescale]).
class ScaleFollower:
	extends Node
	## The window's minimum size in points.
	var base_min := Vector2i.ZERO
	var _screen := -2
	var _wait := 0.0
	# The room the contents were given, in points, the last time the window was grown or shrunk
	# here, and the size in pixels that came to (see resized).
	var _room := Vector2.ZERO
	var _given := Vector2i.ZERO

	## Puts a follower on [param window] (or updates the one it has) for [param screen], and
	## returns the scale it set.
	static func attach(window: Window, screen: int) -> float:
		var follower: ScaleFollower = window.get_meta("scale_follower") if window.has_meta("scale_follower") else null
		if follower == null or not is_instance_valid(follower):
			follower = ScaleFollower.new()
			follower.name = "ScaleFollower"
			var old := maxf(window.content_scale_factor, 0.01)
			follower.base_min = Vector2i(Vector2(window.min_size) / old)
			window.set_meta("scale_follower", follower)
			# (Deferred: the window may be the app's own, still being set up.)
			_join.call_deferred(follower, window.get_instance_id())
		follower._screen = screen
		var scale := Platform.ui_scale_on(screen)
		follower._apply(window, scale, screen)
		return scale

	# Adds [param follower] to the window it was made for, at the end of the frame [method attach]
	# made it in. If that window has been freed by then (freed at once, on its own or with whatever
	# held it: one closed with queue_free() is still there now, and takes the follower with it),
	# nothing else would free the follower, and Godot would find it left over when it shuts down:
	# it is freed here instead.
	static func _join(follower: ScaleFollower, window_id: int) -> void:
		var window := instance_from_id(window_id) as Window
		if window != null:
			window.add_child(follower, false, Node.INTERNAL_MODE_BACK)
		else:
			follower.free()

	## Tells the follower of [param window] (if it has one) that the window was just given
	## [param given] pixels for [param room] points of contents, as Buddy Studio's window is when
	## it opens. Going to another interface size, or onto a screen with another scale, then
	## starts from that room, not from a size that had to be cut down to fit the screen: opened
	## at 150% on a 1080p screen and switched to 100%, the window is 1280 x 820 again.
	static func remember(window: Window, room: Vector2, given: Vector2i) -> void:
		var follower: ScaleFollower = window.get_meta("scale_follower") if window.has_meta("scale_follower") else null
		if follower != null and is_instance_valid(follower):
			follower._room = room
			follower._given = given

	## Looks again straight away (after the interface size was changed).
	func refresh() -> void:
		_screen = -2
		_wait = 0.0

	## Draws [param window] at the interface size chosen now, straight away, growing or
	## shrinking it so its contents keep the same room, and keeping it on its screen. For when
	## the interface size is changed on the Settings page.
	static func rescale(window: Window) -> void:
		var follower: ScaleFollower = window.get_meta("scale_follower") if window.has_meta("scale_follower") else null
		if follower == null or not is_instance_valid(follower):
			attach(window, window.current_screen)
			return
		var screen := window.current_screen
		follower._follow(window, screen)
		if window.mode == Window.MODE_WINDOWED:
			var area := DisplayServer.screen_get_usable_rect(screen)
			window.position = window.position.min(area.end - window.size).max(area.position)

	func _process(delta: float) -> void:
		_wait -= delta
		if _wait > 0.0:
			return
		_wait = 0.5
		var window := get_parent() as Window
		if window == null or not window.visible or window.mode == Window.MODE_MINIMIZED:
			return
		var screen := window.current_screen
		var scale := Platform.ui_scale_on(screen)
		if screen == _screen and is_equal_approx(scale, window.content_scale_factor):
			return
		_follow(window, screen)

	# Draws the window at the scale [param screen] wants; if that is a new scale, the window
	# grows or shrinks to keep the same amount of room for its contents, as far as it fits.
	func _follow(window: Window, screen: int) -> void:
		_screen = screen
		var scale := Platform.ui_scale_on(screen)
		var old := maxf(window.content_scale_factor, 0.01)
		var size_now := window.size
		_apply(window, scale, screen)
		if not is_equal_approx(old, scale) and window.mode == Window.MODE_WINDOWED:
			window.size = resized(size_now, old, scale, DisplayServer.screen_get_usable_rect(screen).size, window.min_size)

	## The size for a window that is [param size_now] at [param old_scale], once it is drawn at
	## [param scale]: the same room for its contents, as far as it fits in [param area] (the
	## screen's usable part), and no smaller than [param smallest]. While the window keeps the size
	## given here last, the room it had then is kept: at 150% a 1280 x 820 window is cut down to
	## fit a 1080p screen, and back at 100% it is 1280 x 820 again, not a little smaller each time.
	## A window the user has resized since is taken as it is.
	func resized(size_now: Vector2i, old_scale: float, scale: float, area: Vector2i, smallest: Vector2i) -> Vector2i:
		if size_now != _given or _room == Vector2.ZERO:
			_room = Vector2(size_now) / old_scale
		_given = Vector2i(_room * scale).min(area - Vector2i(40, 40)).max(smallest)
		return _given

	# Sets the window's scale, and its smallest size to match (see smallest_size).
	func _apply(window: Window, scale: float, screen: int) -> void:
		window.content_scale_factor = scale
		window.min_size = smallest_size(base_min, scale, DisplayServer.screen_get_usable_rect(screen).size)

	## The smallest size, in pixels, of a window whose smallest size in points is [param points],
	## drawn at [param scale] on a screen whose usable part is [param area]. Never more than
	## the screen has room for (at 200% the smallest Studio is 1600 x 1120 pixels, and a 1080p
	## screen is not that tall), so the bottom of the window stays on the screen. An [param area]
	## of nothing (no screen to ask) leaves it as it is.
	static func smallest_size(points: Vector2i, scale: float, area: Vector2i) -> Vector2i:
		var wanted := Vector2i(Vector2(points) * scale)
		var room := area - Vector2i(40, 40)
		return wanted.min(room) if room.x > 0 and room.y > 0 else wanted


# ---- Pictures -------------------------------------------------------------------------------

## A small picture of a buddy (the first frame of its idle animation, trimmed), or null.
## Drawn characters have no pictures to show, so they get the app's icon.
static func thumbnail(info: CharacterLibrary.CharacterInfo, size: int = 64) -> Texture2D:
	if info.drawn:
		return load("res://icon.svg") as Texture2D
	var image := thumbnail_image(info.folder, size)
	return ImageTexture.create_from_image(image) if image != null else null


## The picture [method thumbnail] shows for the picture character in [param folder], or null.
## Reading it means decoding a whole sprite sheet, so this is safe to call on a background
## thread; make the texture from it back on the main thread.
static func thumbnail_image(folder: String, size: int = 64) -> Image:
	var described: Variant = SpritePackLoader.describe_pack(folder)
	if described is String:
		return null
	var sources: Dictionary = described["sources"]
	if sources.is_empty():
		return null
	var src: SpritePackLoader.ClipSource = sources["idle"] if sources.has("idle") else sources.values()[0]
	var read: Variant = SpritePackLoader.read_frames(folder, src, described["options"], 1)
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
	return image
