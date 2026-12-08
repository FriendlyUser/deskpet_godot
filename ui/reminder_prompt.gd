class_name ReminderPrompt
extends PanelContainer
## THE NOTE A MATE HOLDS UP WHEN A REMINDER IS DUE: what it is, when, and buttons to answer it.
##
## [Reminders] makes one, fills it in ([method fill]) and shows it above a mate: in a little
## window of its own on the desktop (always on top, and never taking the keyboard from what the
## user is typing in), as a layer over the room inside one. It stays until it is answered:
## [br]- [b]Open the link[/b] (only when the reminder has a web address): opens it, and is done;
## [br]- [b]Done[/b]: seen, not said again;
## [br]- [b]In 10 min[/b]: said again in so many minutes ([member ReminderBook.options]);
## [br]- [b]Turn reminders off[/b]: switches every reminder off at once (they come back on from a
##   mate's menu or the Settings page).
## Each tells [signal answered] which. The border and the top line are in the colour of the
## reminder (or the calendar) the note is for ([ReminderColours]); a dark colour of the user's
## own has the words of the top line in a lighter shade of it, so that they can be read.

## The user pressed a button: [param what] is "open", "done", "snooze" or "off".
signal answered(what: String)

## How wide the note is, in points.
const WIDTH := 320.0

var title_label: Label
var name_label: Label
var when_label: Label
var place_label: Label
var more_label: Label
var open_button: Button
var done_button: Button
var snooze_button: Button
var off_button: Button
## The colour of the border, as it was chosen.
var colour := ReminderColours.colour(ReminderColours.DEFAULT)
## The colour of the words of the top line: [member colour], made light enough to read on the
## note's dark background ([method ReminderColours.readable]).
var text_colour := ReminderColours.readable(colour)

var _box: StyleBoxFlat


func _init() -> void:
	theme = StudioUI.make_theme(Platform.is_mobile())
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.106, 0.114, 0.227, 0.97)
	box.border_color = colour
	box.set_border_width_all(2)
	box.set_corner_radius_all(10)
	box.set_content_margin_all(12)
	add_theme_stylebox_override("panel", box)
	_box = box
	custom_minimum_size = Vector2(WIDTH, 0)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	add_child(column)
	name_label = _label(column, 13, colour)
	title_label = _label(column, 18, Color.WHITE)
	when_label = _label(column, 14, Color(0.85, 0.88, 1.0))
	place_label = _label(column, 13, Color(0.75, 0.78, 0.9))
	more_label = _label(column, 12, Color(0.75, 0.78, 0.9))
	var buttons := HFlowContainer.new()
	buttons.add_theme_constant_override("h_separation", 6)
	buttons.add_theme_constant_override("v_separation", 6)
	column.add_child(buttons)
	open_button = _button(buttons, "open")
	done_button = _button(buttons, "done")
	snooze_button = _button(buttons, "snooze")
	off_button = _button(column, "off")
	off_button.flat = true
	off_button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	off_button.add_theme_font_size_override("font_size", 12)
	off_button.add_theme_color_override("font_color", Color(0.75, 0.78, 0.9))


func _label(parent: Container, size: int, colour: Color) -> Label:
	var label := Label.new()
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size = Vector2(WIDTH - 28.0, 0)
	label.max_lines_visible = 3
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", colour)
	parent.add_child(label)
	return label


func _button(parent: Container, what: String) -> Button:
	var button := Button.new()
	button.focus_mode = Control.FOCUS_NONE  # (the note never takes the keyboard)
	button.pressed.connect(func() -> void: answered.emit(what))
	parent.add_child(button)
	return button


## Fills the note in for [param what] (one of [method ReminderBook.due]), said by the buddy
## called [param buddy] at [param now]. [param more] is how many others are waiting behind it,
## and [param snooze_minutes] what "remind me again" waits. [param in_colour] is the colour of
## its border and its top line (gold when left out); the words of the top line are in a lighter
## shade of a dark one.
func fill(what: Dictionary, buddy: String, now: int, more: int, snooze_minutes: int,
		in_colour: Color = ReminderColours.colour(ReminderColours.DEFAULT)) -> void:
	colour = in_colour
	text_colour = ReminderColours.readable(colour)
	_box.border_color = colour
	name_label.add_theme_color_override("font_color", text_colour)
	name_label.text = Labels.text("remind.prompt_title", {"name": buddy})
	title_label.text = ReminderText.title(what)
	var soon := ReminderText.how_soon(int(what["start"]), now)
	var when := ReminderText.when(what, now)
	if what["kind"] == ReminderBook.KIND_TIMER:
		when_label.text = Labels.text("remind.prompt_timer")
	elif what["all_day"] or soon == "":
		when_label.text = when
	else:
		when_label.text = Labels.text("remind.prompt_when", {"when": when, "soon": soon})
	var where := PackedStringArray()
	if str(what["place"]) != "":
		where.append(str(what["place"]))
	if str(what["calendar"]) != "":
		where.append(str(what["calendar"]))
	place_label.text = " · ".join(where)
	place_label.visible = not where.is_empty()
	more_label.text = Labels.text("remind.prompt_more", {"count": more})
	more_label.visible = more > 0
	open_button.text = Labels.text("remind.open")
	open_button.visible = str(what["link"]) != ""
	open_button.tooltip_text = str(what["link"])
	done_button.text = Labels.text("remind.done")
	snooze_button.text = Labels.text("remind.snooze", {"minutes": snooze_minutes})
	off_button.text = Labels.text("remind.turn_off")
	reset_size()
