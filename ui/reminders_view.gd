class_name RemindersView
extends Control
## THE REMINDERS WINDOW: a calendar, what is coming up, the user's own reminders, and the
## calendars they added. Opened from a mate's menu ("Reminders and calendar...") or the Settings
## page; a window of its own on the desktop, a layer over the room inside one
## ([method BuddyDesktopApp.open_reminders]).
##
## [br]- [b]Reminders[/b]: the one switch that turns every reminder on or off.
## [br]- [b]The calendar[/b]: one month, a dot on each day something happens. Its weeks, and the
##   names of its days and months, come from the Calendar library (addons/calendar_library, see
##   [method ReminderText.calendar]). Clicking a day shows that day; clicking it again, or
##   "Everything coming up", goes back to the list of what is next.
## [br]- [b]Coming up[/b]: the next 30 days (or the day picked), earliest first.
## [br]- [b]Your reminders[/b]: the timers and dates the user made, with a form to add one:
##   once in so many minutes, every so many minutes, or on a date (the day picked in the
##   calendar) at a time, once or repeating; if wanted, a web address to open; and the colour of
##   its note and the sound it plays.
## [br]- [b]Calendars[/b]: the calendar files (.ics) added, from a file or a web address; each can
##   be read again, switched off, or removed.
## [br]- [b]Colours and sounds[/b]: every reminder and every calendar has a colour
##   ([ReminderColours]: a dot of it marks its lines here, and its note has it) and a sound
##   ([Sounds]: the usual one, none, one that comes with the app, or one of the user's own).
##   Both are chosen in the form for a new reminder, and for the one picked in a list under that
##   list ("Its colour", "Its sound"). Each list of colours has the eight and, last, "Custom
##   colour...", which opens a colour picker ([method ask_custom_colour]); a colour chosen there
##   is listed too while it is the one chosen ("Custom (#12abef)"). The sounds are left out
##   where the build has none or this computer cannot play one.
## [br]- [b]When to say it[/b]: how long before an event, when on the day for an all-day event,
##   how long "remind me again" waits, and which day the calendar's weeks start on.
## [br]- [b]Who tells you[/b]: which buddy says the reminders (whichever is free, out of the
##   box) and what it does to catch the eye (a happy hop, out of the box), with "Try it now" (see
##   [Reminders], "Who says it, and how").
##
## [b]Small screens.[/b] The cards are laid out side by side where there is room, one under another
## where there is not; even so, the widest card needs about 520 points across, more than a phone
## has. So the window starts zoomed out just enough for every card to fit across the screen
## ([method fit]), and stays fitted as the screen turns. The player can zoom with the buttons at
## the top (smaller, bigger, fit), by pinching on a touch screen, or with Ctrl and the mouse wheel;
## once they have, the zoom stays as they left it until "Fit". Whatever is still wider than the
## screen scrolls left and right, as everything scrolls up and down. On a phone a finger scrolls
## it from wherever it lands, a card, a switch, a button, a drop-down or a list, and a swipe
## presses, opens and picks nothing (see [method StudioUI.let_fingers_scroll]); only the text and
## number boxes keep a touch to themselves. Two fingers zoom it about the point between them
## (moved apart or together), scroll nothing, and press, open and pick nothing either.
##
## Everything is kept by the [ReminderBook] of the app's [Reminders], and shows here as soon as
## it changes.

## The user closed the window.
signal close_requested

## How many days ahead "Coming up" looks, and how many things it lists at most.
const DAYS_AHEAD := 30
const MOST_LISTED := 60
## The kinds of reminder the form can make, in the order of its list.
const FORM_KINDS := ["once", "every", "date"]
## The days a week can start on that are offered (Saturday, Sunday, Monday).
const WEEK_STARTS := [6, 0, 1]

var app: BuddyDesktopApp
var keeper: Reminders
var book: ReminderBook
## For tests: the time taken for "now" (the computer's own when below zero).
var now_override := -1
## The month the calendar shows.
var shown_year := 2000
var shown_month := 1
## The day picked in the calendar (a day number, see [method IcsReader.day_number]), or -1.
var picked_day := -1
## How big everything in the window is drawn: 1 as designed, less to zoom out (see "Small screens").
var zoom := 1.0
## The least and the most it can be, and how much one press of a button changes it.
const ZOOM_LEAST := 0.5
const ZOOM_MOST := 2.0
const ZOOM_STEP := 1.15
## The zoom shown, as a percentage.
var zoom_label: Label

var master_switch: CheckButton
var month_label: Label
var day_headers: Array[Label] = []
var day_buttons: Array[Button] = []
var day_numbers: Array[int] = []  # the day each of day_buttons stands for
var coming_title: Label
var coming_list: ItemList
var coming_note: Label
var everything_button: Button
var own_list: ItemList
var title_edit: LineEdit
var kind_option: OptionButton
var minutes_spin: SpinBox
var date_label: Label
var hour_spin: SpinBox
var minute_spin: SpinBox
var repeat_option: OptionButton
var link_edit: LineEdit
## What stands in a list of colours for "Custom colour...", its last item.
const PICK_COLOUR := "pick"

## The colour and the sound of a new reminder, and the "Play" button beside the sound. (The
## lists of sounds are null where there are no sounds: see [method has_sounds].)
var colour_option: OptionButton
var sound_option: OptionButton
var sound_play_button: Button
## The colour and the sound of the reminder picked in the list, and of the calendar picked.
var own_colour_option: OptionButton
var own_sound_option: OptionButton
var calendar_colour_option: OptionButton
var calendar_sound_option: OptionButton
var add_button: Button
var form_status: Label
var calendar_list: ItemList
var calendar_status: Label
var lead_option: OptionButton
var all_day_option: OptionButton
var snooze_option: OptionButton
var week_option: OptionButton
var teller_option: OptionButton
var act_option: OptionButton
var try_button: Button
var who_status: Label
## The colour picker of "Custom colour...", while its dialog is open (null otherwise).
var colour_picker: ColorPicker
var _scroll: ScrollContainer
# Everything inside the scrolling part (its width is what has to fit across the screen).
var _content: Control
# True while the zoom follows the screen (see fit()); false once the player zoomed by hand.
var _fitting := true
# True where a finger scrolls the window from wherever it lands (see _build()).
var _for_fingers := false
# The fingers on the screen where _for_fingers (see _fingers_input()): where each is, by its
# index, in the viewport's units.
var _fingers := {}
# The fingers whose touches are kept from the window's controls: those that land while another
# is down. And whether Godot's copy of a finger as the mouse is kept from them too.
var _held_back := {}
var _mouse_held_back := false
# True from the moment a second finger lands until the last one is lifted.
var _pinching := false
# The two fingers the zoom follows (their indices), how far apart they were when they started
# and the zoom then, the point between them then (in the viewport's units), and the point of the
# window that was there (in its own units, counted from the top left of all that scrolls).
var _pinch_pair: Array = []
var _pinch_span := 0.0
var _pinch_zoom := 1.0
var _pinch_middle := Vector2()
var _pinch_spot := Vector2()
# True once the fingers have moved apart or together by more than the slop (see _pinch()).
var _pinch_moved := false
# True while the zoom has yet to catch up with the fingers' latest moves (see _pinch()).
var _pinch_due := false

var _loading := false
var _minutes_row: Control
var _date_rows: Array[Control] = []
var _own_ids := PackedStringArray()
var _calendar_ids := PackedStringArray()
var _timer: Timer
var _shown_day := -1
var _teller_ids := PackedStringArray()  # what each of teller_option's items stands for
var _act_ids := PackedStringArray()  # and each of act_option's
var _shown_who: Array = []  # the choices the two lists were last filled with
var _form_sound := Sounds.USUAL  # the sound picked in the form
var _form_colour := ReminderColours.DEFAULT  # the colour picked in the form
var _colour_ids := {}  # for each list of colours, what each of its items stands for
var _sound_ids := {}  # for each list of sounds, what each of its items stands for
var _shown_sounds := {}  # and what it was last filled with


## Call before adding the view to the scene: [param owner_app] is the app, whose reminders it shows.
func setup(owner_app: BuddyDesktopApp) -> void:
	app = owner_app
	keeper = app.reminders() if app != null else null
	book = keeper.book if keeper != null else null
	if keeper != null:
		keeper.forget_moves()  # (the characters may have changed since the window was last open)


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = StudioUI.make_theme(Platform.is_mobile())
	_build()
	var today := IcsReader.parts(_now())
	shown_year = today["year"]
	shown_month = today["month"]
	if book != null:
		book.changed.connect(refresh)
	if app != null:
		app.settings.changed.connect(_show_switch)
		app.settings.changed.connect(_show_looks)  # (the usual sound is chosen on the Settings page)
	# What is "coming up" moves on by itself: looked at again twice a minute.
	_timer = Timer.new()
	_timer.wait_time = 30.0
	_timer.timeout.connect(refresh)
	add_child(_timer)
	_timer.start()
	refresh()
	# Fitted to the screen once the cards know how wide they want to be, and again as it changes.
	get_viewport().size_changed.connect(_on_area_changed)
	fit.call_deferred()


func _now() -> int:
	return now_override if now_override >= 0 else ReminderBook.now()


# ---- The parts of the window --------------------------------------------------------------------

func _build() -> void:
	var back := ColorRect.new()
	back.color = StudioUI.BACKGROUND
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var scroll := ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# (Left and right too: what is still too wide for the screen can be scrolled to.)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	add_child(scroll)
	_scroll = scroll
	var margin := MarginContainer.new()
	_content = margin
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	# Clear of a phone's bars and camera cut-out, where the window reaches under them.
	var keep_clear: Array[float] = [0.0, 0.0, 0.0, 0.0]
	if get_window() != null:
		keep_clear = Platform.safe_margins(get_window())
	margin.add_theme_constant_override("margin_left", 12 + roundi(keep_clear[0]))
	margin.add_theme_constant_override("margin_right", 12 + roundi(keep_clear[2]))
	margin.add_theme_constant_override("margin_top", 12 + roundi(keep_clear[1]))
	margin.add_theme_constant_override("margin_bottom", 12 + roundi(keep_clear[3]))
	scroll.add_child(margin)
	var columns := HFlowContainer.new()
	columns.add_theme_constant_override("h_separation", 12)
	columns.add_theme_constant_override("v_separation", 12)
	margin.add_child(columns)
	# On a phone held upright the two cards are as wide as the screen allows, and go one above
	# the other; on a computer they sit side by side as before.
	var across := get_viewport_rect().size.x if is_inside_tree() else 412.0
	var left := _column(columns, minf(340.0, maxf(across - 36.0, 200.0)))
	var right := _column(columns, minf(420.0, maxf(across - 36.0, 200.0)))

	var main := StudioUI.card(left, Labels.text("remind.title"))
	master_switch = StudioUI.switch(Labels.text("settings.reminders"), func(on: bool) -> void:
		if not _loading and keeper != null:
			keeper.set_on(on))
	main.add_child(master_switch)
	main.add_child(StudioUI.note(Labels.text("settings.reminders_note")))
	var buttons := StudioUI.button_row(main)
	var smaller := StudioUI.button("−", func() -> void: set_zoom(zoom / ZOOM_STEP))
	smaller.tooltip_text = Labels.text("remind.zoom_out")
	buttons.add_child(smaller)
	zoom_label = StudioUI.label("100%")
	zoom_label.custom_minimum_size = Vector2(48, 0)
	zoom_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	zoom_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	buttons.add_child(zoom_label)
	var bigger := StudioUI.button("+", func() -> void: set_zoom(zoom * ZOOM_STEP))
	bigger.tooltip_text = Labels.text("remind.zoom_in")
	buttons.add_child(bigger)
	buttons.add_child(StudioUI.button(Labels.text("remind.zoom_fit"), fit))
	buttons.add_child(StudioUI.button(Labels.text("remind.close"), func() -> void: close_requested.emit()))

	_build_calendar(left)
	_build_options(left)
	_build_who(left)
	_build_coming(right)
	_build_own(right)
	_build_calendars(right)

	# On a phone (and wherever else the window is a layer over the room) a finger scrolls the
	# window from wherever it lands, not only from the gaps between the cards.
	if Platform.inside_window():
		_for_fingers = true
		StudioUI.let_fingers_scroll(scroll)
		# A swipe that starts on a list gives it back the line it had picked (the list picked the
		# one under the finger as it landed): the colour and the sound shown under the list go
		# back with it.
		scroll.scroll_started.connect(_show_looks)


# ---- Zooming ------------------------------------------------------------------------------------

## The zoom at which every card fits across the screen: at most 1 (never bigger than designed),
## and at least [constant ZOOM_LEAST] (on a screen narrower still, the rest scrolls).
func fit_zoom() -> float:
	var needed := _content.get_combined_minimum_size().x if _content != null else 0.0
	var across := _area().x
	if needed <= 0.0 or across <= 0.0:
		return 1.0
	return clampf(across / needed, ZOOM_LEAST, 1.0)


## Zooms so every card fits across the screen, and keeps it so as the screen changes (it turns,
## or the window is made narrower), until the player zooms by hand.
func fit() -> void:
	_fitting = true
	zoom = fit_zoom()
	_apply_zoom()


## Zooms to [param wanted] (1 = as designed), within [constant ZOOM_LEAST] and [constant
## ZOOM_MOST], and keeps it there whatever the screen does (until [method fit]).
func set_zoom(wanted: float) -> void:
	_fitting = false
	zoom = clampf(wanted, ZOOM_LEAST, ZOOM_MOST)
	_apply_zoom()


## True while the zoom follows the screen (see [method fit]).
func fitting() -> bool:
	return _fitting


# The size of the screen (inside a room) or the window the view fills, in its own units.
func _area() -> Vector2:
	return get_parent_area_size()


func _apply_zoom() -> void:
	# The view is drawn [zoom] times its size, so it is made 1/zoom of the space it fills.
	set_anchors_preset(Control.PRESET_TOP_LEFT)
	position = Vector2.ZERO
	scale = Vector2(zoom, zoom)
	size = _area() / zoom
	if _for_fingers:
		# How far a finger may wander before it scrolls is counted in the window's own units,
		# which are drawn [zoom] times as big: so that it stays the same on the screen.
		_scroll.scroll_deadzone = roundi(StudioUI.TOUCH_SLOP / zoom)
	if zoom_label != null:
		zoom_label.text = "%d%%" % roundi(zoom * 100.0)


func _on_area_changed() -> void:
	if _fitting:
		fit()
	else:
		_apply_zoom()


## A pinch on a touch screen (or a trackpad), or Ctrl and the mouse wheel, zooms. (On a phone a
## pinch comes as two fingers' touches and moves: see [method _fingers_input].)
func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if _for_fingers and _fingers_input(event):
		get_viewport().set_input_as_handled()
	elif event is InputEventMagnifyGesture:
		set_zoom(zoom * (event as InputEventMagnifyGesture).factor)
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and (event as InputEventMouseButton).pressed and (event as InputEventMouseButton).ctrl_pressed:
		var wheel := (event as InputEventMouseButton).button_index
		if wheel == MOUSE_BUTTON_WHEEL_UP or wheel == MOUSE_BUTTON_WHEEL_DOWN:
			set_zoom(zoom * ZOOM_STEP if wheel == MOUSE_BUTTON_WHEEL_UP else zoom / ZOOM_STEP)
			get_viewport().set_input_as_handled()


# Two fingers on a phone zoom the window. Godot for Android hands a pinch over only as the two
# fingers' touches and moves: it makes a magnify gesture of them only where the project setting
# input_devices/pointing/android/enable_pan_and_scale_gestures is on, and this project leaves it
# off, as it would also turn every two-finger drag in the app into a pan gesture. So the window
# follows the fingers itself, here, before any control sees them. Returns true for an event the
# window's controls are not to see: from the moment a second finger lands until the last one is
# lifted, they see no new touch and no move, so the window does not scroll and nothing under the
# fingers is pressed, opened or picked. A finger they did see land, they see lifted.
func _fingers_input(event: InputEvent) -> bool:
	var touch := event as InputEventScreenTouch
	if touch != null:
		_pinch()  # (first the zoom catches up with the fingers' moves so far, if it has not yet)
		if touch.pressed:
			var landed := not _fingers.has(touch.index)  # (not a long press of one already down)
			_fingers[touch.index] = touch.position
			if not _pinching and _fingers.size() < 2:
				return false
			if landed:
				_held_back[touch.index] = true
				if not _pinching:
					_start_pinching()
				_follow_pair()
			return true
		_fingers.erase(touch.index)
		var held := _held_back.erase(touch.index)
		if _pinching:
			if not held:
				# The first finger: its controls let go of it as of a touch called off, as Android
				# calls off a drag that a pinch takes over. (So the window does not glide on as if
				# flicked by the moves it had before the pinch.)
				touch.canceled = true
			if _fingers.is_empty():
				_pinching = false
			else:
				_follow_pair()
		return held
	var drag := event as InputEventScreenDrag
	if drag != null:
		if _fingers.has(drag.index):
			_fingers[drag.index] = drag.position
		if _pinching and not _pinch_due:
			# Android passes on the moves of all the fingers at once, one after another: the zoom
			# follows them once they are all in, at the end of the frame (or sooner, when a finger
			# lands or is lifted), not between one finger's move and the other's.
			_pinch_due = true
			_pinch.call_deferred()
		return _pinching
	if event.device != InputEvent.DEVICE_ID_EMULATION:
		return false
	# Godot's copy of a finger as the left mouse button (that of the first finger down, until it
	# is lifted): kept back as that finger's touches are.
	var button := event as InputEventMouseButton
	if button != null:
		var held_button := _mouse_held_back
		_mouse_held_back = button.pressed and _pinching
		return _mouse_held_back if button.pressed else held_button
	return _pinching and event is InputEventMouseMotion


# A second finger has landed. To the controls under the first one, a pinch is a swipe: a button
# lets go of its press without acting, a drop-down does not open, and a list gets back the line it
# had picked, as when the window starts to scroll (see StudioUI.let_fingers_scroll).
func _start_pinching() -> void:
	_pinching = true
	_pinch_moved = false
	_scroll.propagate_notification(NOTIFICATION_SCROLL_BEGIN)
	_scroll.scroll_started.emit()


# Takes the two fingers that have been down longest (the lowest indices) as the pinch's, and
# measures from where they are now, at the zoom now: when a pinch begins, and whenever a finger
# lands or is lifted during it. (With one finger left, nothing zooms until another lands.)
func _follow_pair() -> void:
	var down: Array = _fingers.keys()
	down.sort()
	_pinch_pair = down.slice(0, 2) if down.size() >= 2 else []
	if _pinch_pair.is_empty():
		return
	var a: Vector2 = _fingers[_pinch_pair[0]]
	var b: Vector2 = _fingers[_pinch_pair[1]]
	_pinch_span = a.distance_to(b)
	_pinch_zoom = zoom
	_pinch_middle = (a + b) / 2.0
	_pinch_spot = _local(_pinch_middle) + Vector2(_scroll.scroll_horizontal, _scroll.scroll_vertical)


# The fingers of the pinch have moved: the window zooms by how much farther apart (or closer
# together) they are than when the pinch began, once that is more than a tap may wander, and what
# was between them then stays there on the screen. Moved together, they leave it as it is.
func _pinch() -> void:
	if not _pinch_due:
		return
	_pinch_due = false
	if _pinch_pair.size() < 2 or _pinch_span <= 0.0:
		return
	var a: Vector2 = _fingers[_pinch_pair[0]]
	var b: Vector2 = _fingers[_pinch_pair[1]]
	var span := a.distance_to(b)
	if not _pinch_moved and absf(span - _pinch_span) <= StudioUI.TOUCH_SLOP:
		return
	_pinch_moved = true
	set_zoom(_pinch_zoom * span / _pinch_span)
	# The page learns how far it can scroll at its new size now rather than at the end of the
	# frame, so that it can be scrolled there straight away.
	_scroll.notification(Container.NOTIFICATION_SORT_CHILDREN)
	var to := _pinch_spot - _local(_pinch_middle)
	_scroll.scroll_horizontal = roundi(to.x)
	_scroll.scroll_vertical = roundi(to.y)


# A point in the viewport's units, in the window's own (which the zoom draws bigger or smaller).
func _local(point: Vector2) -> Vector2:
	return get_global_transform_with_canvas().affine_inverse() * point


func _column(parent: Container, width: float) -> VBoxContainer:
	var column := VBoxContainer.new()
	column.custom_minimum_size = Vector2(width, 0)
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation", 12)
	parent.add_child(column)
	return column


func _build_calendar(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.calendar"))
	var top := HBoxContainer.new()
	card.add_child(top)
	top.add_child(StudioUI.button("<", func() -> void: show_month(shown_year, shown_month - 1)))
	month_label = StudioUI.label("")
	month_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	month_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	top.add_child(month_label)
	top.add_child(StudioUI.button(">", func() -> void: show_month(shown_year, shown_month + 1)))
	top.add_child(StudioUI.button(Labels.text("remind.today"), func() -> void:
		var today := IcsReader.parts(_now())
		picked_day = -1
		show_month(today["year"], today["month"])))
	var grid := GridContainer.new()
	grid.columns = 7
	grid.add_theme_constant_override("h_separation", 2)
	grid.add_theme_constant_override("v_separation", 2)
	card.add_child(grid)
	for i in range(7):
		var header := StudioUI.label("")
		header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		header.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		header.add_theme_color_override("font_color", StudioUI.MUTED)
		header.add_theme_font_size_override("font_size", 12)
		day_headers.append(header)
		grid.add_child(header)
	for i in range(42):
		var button := Button.new()
		button.toggle_mode = true
		button.custom_minimum_size = Vector2(40, 40)
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.add_theme_font_size_override("font_size", 13)
		button.pressed.connect(_on_day_pressed.bind(i))
		day_buttons.append(button)
		day_numbers.append(0)
		grid.add_child(button)
	card.add_child(StudioUI.note(Labels.text("remind.calendar_note")))


func _build_options(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.options"))
	lead_option = OptionButton.new()
	for minutes: int in ReminderBook.LEADS:
		lead_option.add_item(Labels.text("remind.lead_at_start") if minutes == 0
				else Labels.text("remind.lead_before", {"length": Labels.text("remind.minutes", {"minutes": minutes})}))
	lead_option.item_selected.connect(func(index: int) -> void: _set_option("lead", ReminderBook.LEADS[index]))
	StudioUI.field(card, Labels.text("remind.lead"), lead_option, 150, 150)
	all_day_option = OptionButton.new()
	for hour in range(24):
		all_day_option.add_item("%02d:00" % hour)
	all_day_option.item_selected.connect(func(index: int) -> void: _set_option("all_day", index * 60))
	StudioUI.field(card, Labels.text("remind.all_day_time"), all_day_option, 150, 150)
	snooze_option = OptionButton.new()
	for minutes: int in ReminderBook.SNOOZES:
		snooze_option.add_item(Labels.text("remind.minutes", {"minutes": minutes}))
	snooze_option.item_selected.connect(func(index: int) -> void: _set_option("snooze", ReminderBook.SNOOZES[index]))
	StudioUI.field(card, Labels.text("remind.snooze_time"), snooze_option, 150, 150)
	week_option = OptionButton.new()
	for day: int in WEEK_STARTS:
		week_option.add_item(Labels.text("remind.day_%d" % day))
	week_option.item_selected.connect(func(index: int) -> void: _set_option("week_start", WEEK_STARTS[index]))
	StudioUI.field(card, Labels.text("remind.week_start"), week_option, 150, 150)
	card.add_child(StudioUI.note(Labels.text("remind.options_note")))


func _build_who(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.who"))
	teller_option = OptionButton.new()
	teller_option.fit_to_longest_item = false
	teller_option.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	teller_option.item_selected.connect(func(index: int) -> void:
		if index >= 0 and index < _teller_ids.size():
			_set_who("teller", _teller_ids[index]))
	StudioUI.field(card, Labels.text("settings.break_buddy"), teller_option, 190, 110)
	act_option = OptionButton.new()
	act_option.fit_to_longest_item = false
	act_option.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	act_option.item_selected.connect(func(index: int) -> void:
		if index >= 0 and index < _act_ids.size():
			_set_who("act", _act_ids[index]))
	StudioUI.field(card, Labels.text("settings.break_act"), act_option, 190, 110)
	try_button = StudioUI.button(Labels.text("settings.break_try"), try_who)
	StudioUI.button_row(card).add_child(try_button)
	who_status = StudioUI.note("")  # (always there, a line high: nothing moves as it is filled in)
	card.add_child(who_status)
	card.add_child(StudioUI.note(Labels.text("remind.who_note")))


func _build_coming(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.coming_up"))
	coming_title = card.get_child(0) as Label
	coming_list = ItemList.new()
	coming_list.custom_minimum_size = Vector2(0, 190)
	coming_list.select_mode = ItemList.SELECT_SINGLE
	coming_list.auto_height = false
	coming_list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	card.add_child(coming_list)
	coming_note = StudioUI.note("")
	card.add_child(coming_note)
	everything_button = StudioUI.button(Labels.text("remind.everything"), func() -> void: pick_day(-1))
	StudioUI.button_row(card).add_child(everything_button)


func _build_own(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.own"))
	own_list = ItemList.new()
	own_list.custom_minimum_size = Vector2(0, 110)
	own_list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	card.add_child(own_list)
	var buttons := StudioUI.button_row(card)
	buttons.add_child(StudioUI.button(Labels.text("remind.on_off"), func() -> void:
		var id := _picked_own()
		if id != "":
			book.set_on(id, not book.find(id)["on"], _now())))
	buttons.add_child(StudioUI.button(Labels.text("remind.remove"), func() -> void:
		if _picked_own() != "":
			book.remove(_picked_own())))
	own_colour_option = _colour_list(func(colour: String) -> void: _set_look(_picked_own(), colour, null))
	StudioUI.field(card, Labels.text("remind.its_colour"), own_colour_option, 200, 130)
	if has_sounds():
		own_sound_option = OptionButton.new()
		StudioUI.field(card, Labels.text("remind.its_sound"), _sound_row(own_sound_option,
			func(sound: String) -> void: _set_look(_picked_own(), null, sound)), 200, 130)
	card.add_child(StudioUI.note(Labels.text("remind.look_note")))
	own_list.item_selected.connect(func(_index: int) -> void: _show_looks())

	card.add_child(StudioUI.heading(Labels.text("remind.new")))
	title_edit = StudioUI.line_edit("", Labels.text("remind.new_title_hint"))
	title_edit.max_length = ReminderBook.MOST_TITLE
	title_edit.text_submitted.connect(func(_text: String) -> void: add_from_form())
	StudioUI.field(card, Labels.text("remind.new_title"), title_edit, 200, 130)
	kind_option = OptionButton.new()
	for kind: String in FORM_KINDS:
		kind_option.add_item(Labels.text("remind.kind_%s" % kind))
	kind_option.item_selected.connect(func(_index: int) -> void: _show_form_rows())
	StudioUI.field(card, Labels.text("remind.new_kind"), kind_option, 200, 130)
	minutes_spin = StudioUI.spin(1, ReminderBook.MOST_MINUTES, 1, 25)
	_minutes_row = StudioUI.field(card, Labels.text("remind.new_minutes"), minutes_spin, 200, 130)
	date_label = StudioUI.label("")
	_date_rows.append(StudioUI.field(card, Labels.text("remind.new_day"), date_label, 200, 130))
	var time_row := HBoxContainer.new()
	hour_spin = StudioUI.spin(0, 23, 1, 9)
	minute_spin = StudioUI.spin(0, 59, 1, 0)
	time_row.add_child(hour_spin)
	time_row.add_child(StudioUI.label(":"))
	time_row.add_child(minute_spin)
	_date_rows.append(StudioUI.field(card, Labels.text("remind.new_time"), time_row, 200, 130))
	repeat_option = OptionButton.new()
	for repeat: String in ReminderBook.REPEATS:
		repeat_option.add_item(ReminderText.repeat_name(repeat))
	_date_rows.append(StudioUI.field(card, Labels.text("remind.new_repeat"), repeat_option, 200, 130))
	link_edit = StudioUI.line_edit("", "https://")
	link_edit.max_length = 2000
	StudioUI.field(card, Labels.text("remind.new_link"), link_edit, 200, 130)
	colour_option = _colour_list(func(colour: String) -> void:
		_form_colour = colour
		_show_colour(colour_option, _form_colour))
	StudioUI.field(card, Labels.text("remind.new_colour"), colour_option, 200, 130)
	if has_sounds():
		sound_option = OptionButton.new()
		var row := _sound_row(sound_option, func(sound: String) -> void: _form_sound = sound)
		sound_play_button = row.get_child(1) as Button
		StudioUI.field(card, Labels.text("remind.new_sound"), row, 200, 130)
	add_button = StudioUI.button(Labels.text("remind.add"), func() -> void: add_from_form())
	StudioUI.button_row(card).add_child(add_button)
	form_status = StudioUI.note("")
	card.add_child(form_status)
	_show_form_rows()


func _build_calendars(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.calendars"))
	card.add_child(StudioUI.note(Labels.text("remind.calendars_note")))
	if BuddyConfig.current().accept_dropped_files and not Platform.is_mobile():
		card.add_child(StudioUI.note(Labels.text("remind.calendars_drop")))
	calendar_list = ItemList.new()
	calendar_list.custom_minimum_size = Vector2(0, 90)
	calendar_list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	card.add_child(calendar_list)
	var buttons := StudioUI.button_row(card)
	if Platform.can_pick_files():
		buttons.add_child(StudioUI.button(Labels.text("remind.add_file"), func() -> void:
			StudioUI.pick(self, Labels.text("remind.add_file_title"), FileDialog.FILE_MODE_OPEN_FILE,
				PackedStringArray(["*.ics, *.ical, *.ifb, *.icalendar ; %s ; text/calendar" % Labels.text("remind.file_kind")]),
				func(paths: PackedStringArray) -> void:
					if not paths.is_empty():
						add_file(paths[0]))))
	buttons.add_child(StudioUI.button(Labels.text("remind.add_web"), func() -> void:
		StudioUI.ask_text(self, Labels.text("remind.add_web_title"), Labels.text("remind.add_web_caption"), "https://",
			add_web)))
	buttons.add_child(StudioUI.button(Labels.text("remind.read_again"), func() -> void:
		var id := _picked_calendar()
		if id != "" and keeper != null:
			calendar_status.text = Labels.text("remind.reading")
			keeper.read_again(id, _say_calendar_result)))
	buttons.add_child(StudioUI.button(Labels.text("remind.on_off"), func() -> void:
		var id := _picked_calendar()
		if id != "":
			book.set_calendar_on(id, not book.find_calendar(id)["on"], _now())))
	buttons.add_child(StudioUI.button(Labels.text("remind.remove"), func() -> void:
		if _picked_calendar() != "":
			book.remove_calendar(_picked_calendar())))
	calendar_colour_option = _colour_list(func(colour: String) -> void: _set_look(_picked_calendar(), colour, null))
	StudioUI.field(card, Labels.text("remind.its_colour"), calendar_colour_option, 200, 130)
	if has_sounds():
		calendar_sound_option = OptionButton.new()
		StudioUI.field(card, Labels.text("remind.its_sound"), _sound_row(calendar_sound_option,
			func(sound: String) -> void: _set_look(_picked_calendar(), null, sound)), 200, 130)
	card.add_child(StudioUI.note(Labels.text("remind.look_note")))
	calendar_list.item_selected.connect(func(_index: int) -> void: _show_looks())
	calendar_status = StudioUI.note("")
	card.add_child(calendar_status)


# ---- Colours and sounds -------------------------------------------------------------------------

## True where a reminder's sound can be chosen: the build has sounds ([Features]), and this
## computer can play one. (Whether they are switched on is another matter: a sound can be chosen
## while they are off.)
func has_sounds() -> bool:
	return Sounds.offered()


# A list of the colours, each with its dot, and "Custom colour..." last. [param chosen] is
# called with the colour the user picks ([method ReminderColours.is_choice]): one of the eight
# straight away, one of their own once they have chosen it in the colour picker.
func _colour_list(chosen: Callable) -> OptionButton:
	var list := OptionButton.new()
	list.set_meta("chosen", chosen)
	_show_colour(list, ReminderColours.DEFAULT)
	list.item_selected.connect(func(index: int) -> void:
		var ids: PackedStringArray = _colour_ids.get(list, PackedStringArray())
		if _loading or index < 0 or index >= ids.size():
			return
		if ids[index] == PICK_COLOUR:
			ask_custom_colour(list)
		else:
			chosen.call(ids[index]))
	return list


# Fills [param list], a list of colours, and picks [param chosen] in it: the eight, then
# [param chosen] if it is a colour of the user's own, then "Custom colour...". (Only when what
# it shows has changed: a list that is open would close under the pointer.)
func _show_colour(list: OptionButton, chosen: String) -> void:
	chosen = ReminderColours.checked(chosen)
	var ids := ReminderColours.ids()
	if ReminderColours.is_custom(chosen):
		ids.append(chosen)
	ids.append(PICK_COLOUR)
	if _colour_ids.get(list) == ids and colour_picked_in(list) == chosen:
		return
	var was := _loading
	_loading = true
	list.clear()
	for id in ids:
		if id == PICK_COLOUR:
			list.add_item(Labels.text("remind.colour_pick"))
		else:
			list.add_icon_item(ReminderColours.dot(id), ReminderColours.shown_name(id))
	_colour_ids[list] = ids
	list.select(ids.find(chosen))
	_loading = was


## The colour picked in [param list] (one of the lists of colours here);
## [constant ReminderColours.DEFAULT] if it has none.
func colour_picked_in(list: OptionButton) -> String:
	var ids: PackedStringArray = _colour_ids.get(list, PackedStringArray())
	if list == null or list.selected < 0 or list.selected >= ids.size() or ids[list.selected] == PICK_COLOUR:
		return ReminderColours.DEFAULT
	return ids[list.selected]


## "Custom colour..." in [param list] (one of the lists of colours here): puts the list back to
## the colour it had, and opens the colour picker, starting at that colour. OK there chooses the
## colour picked ([method take_custom_colour]); Cancel leaves everything as it was.
func ask_custom_colour(list: OptionButton) -> void:
	var before := _colour_before(list)
	var was := _loading
	_loading = true
	list.select((_colour_ids.get(list, PackedStringArray()) as PackedStringArray).find(before))
	_loading = was
	if colour_picker != null and is_instance_valid(colour_picker) and not colour_picker.get_parent().is_queued_for_deletion():
		return  # (one at a time)
	var picker := StudioUI.ask_colour(self, Labels.text("remind.colour_pick_title"), ReminderColours.colour(before),
		func(picked: Color) -> void: take_custom_colour(list, picked))
	colour_picker = picker
	picker.tree_exiting.connect(func() -> void:
		if colour_picker == picker:
			colour_picker = null)


## Chooses [param picked], a colour of the user's own, in [param list] (one of the lists of
## colours here): what OK in the colour picker does.
func take_custom_colour(list: OptionButton, picked: Color) -> void:
	var chosen: Callable = list.get_meta("chosen", Callable())
	if chosen.is_valid() and not list.disabled:
		chosen.call(ReminderColours.custom(picked))


# The colour [param list] stands at, whatever item the user has just clicked in it: the form's
# own, or that of the reminder or the calendar picked.
func _colour_before(list: OptionButton) -> String:
	if list == colour_option:
		return _form_colour
	if book == null:
		return ReminderColours.DEFAULT
	var entry := book.find(_picked_own()) if list == own_colour_option else book.find_calendar(_picked_calendar())
	return ReminderColours.checked(entry.get("colour"))


# [param list], a list of sounds, with a "Play" button beside it that plays the one picked.
# [param chosen] is called with the choice the user picks ([method Sounds.is_choice]).
func _sound_row(list: OptionButton, chosen: Callable) -> HBoxContainer:
	var row := HBoxContainer.new()
	list.fit_to_longest_item = false
	list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.item_selected.connect(func(index: int) -> void:
		var ids: PackedStringArray = _sound_ids.get(list, PackedStringArray())
		if not _loading and index >= 0 and index < ids.size():
			chosen.call(ids[index]))
	row.add_child(list)
	row.add_child(StudioUI.button(Labels.text("settings.sound_play"), func() -> void: play_sound_of(list)))
	return row


## The choice of sound picked in [param list] (one of the lists of sounds here);
## [constant Sounds.USUAL] if it has none.
func sound_picked_in(list: OptionButton) -> String:
	var ids: PackedStringArray = _sound_ids.get(list, PackedStringArray())
	return ids[list.selected] if list != null and list.selected >= 0 and list.selected < ids.size() else Sounds.USUAL


## The "Play" button beside [param list]: plays the sound picked in it, whether sounds are
## switched on or not.
func play_sound_of(list: OptionButton) -> void:
	if app != null and list != null:
		app.sound_player().try_out(sound_picked_in(list), "reminder")


# Fills [param list] with the sounds there are and picks [param chosen], when what it offers or
# what is chosen has changed (not otherwise: a list that is open would close under the pointer).
func _show_sounds(list: OptionButton, chosen: String) -> void:
	if list == null:
		return
	var usual := app.sound_player().usual_of("reminder") if app != null else str(Sounds.DEFAULTS["reminder"])
	var choices := Sounds.choices(chosen, usual)
	var shown := [choices, chosen]
	if _shown_sounds.get(list) == shown:
		return
	_shown_sounds[list] = shown
	var was := _loading
	_loading = true
	_sound_ids[list] = _fill(list, choices, chosen)
	_loading = was


# Shows the colour and the sound of the reminder and of the calendar picked in the lists (and
# greys them out when none is), and the sounds the form offers.
func _show_looks() -> void:
	if book == null or own_colour_option == null or calendar_colour_option == null:
		return
	var was := _loading
	_loading = true
	for pair: Array in [[book.find(_picked_own()), own_colour_option, own_sound_option],
			[book.find_calendar(_picked_calendar()), calendar_colour_option, calendar_sound_option]]:
		var entry: Dictionary = pair[0]
		var colours: OptionButton = pair[1]
		var sounds: OptionButton = pair[2]
		colours.disabled = entry.is_empty()
		_show_colour(colours, ReminderColours.checked(entry.get("colour")))
		if sounds != null:
			sounds.disabled = entry.is_empty()
			(sounds.get_parent().get_child(1) as Button).disabled = entry.is_empty()
			_show_sounds(sounds, Sounds.checked(entry.get("sound")))
	_show_sounds(sound_option, _form_sound)
	_loading = was


func _set_look(id: String, colour: Variant, sound: Variant) -> void:
	if not _loading and book != null and id != "":
		book.set_look(id, colour, sound)


# ---- Showing what is in the book ----------------------------------------------------------------

## Shows everything again: the switch, the month, what is coming up, the reminders, the
## calendars and the options.
func refresh() -> void:
	if book == null or not is_inside_tree():
		return
	_loading = true
	_show_switch()
	lead_option.select(maxi(0, ReminderBook.LEADS.find(int(book.options["lead"]))))
	@warning_ignore("integer_division")
	all_day_option.select(clampi(int(book.options["all_day"]) / 60, 0, 23))
	snooze_option.select(maxi(0, ReminderBook.SNOOZES.find(int(book.options["snooze"]))))
	week_option.select(maxi(0, WEEK_STARTS.find(int(book.options["week_start"]))))
	_loading = false
	_show_who()
	_show_month()
	_show_coming()
	_show_own()
	_show_calendars()
	_show_looks()
	_show_form_day()


func _show_switch() -> void:
	if master_switch == null or app == null:
		return
	var was := _loading
	_loading = true
	master_switch.button_pressed = app.settings.reminders
	_loading = was


## Shows the month [param month] of [param year] in the calendar (a month before January or after
## December is the year's before or after).
func show_month(year: int, month: int) -> void:
	var index := year * 12 + (month - 1)
	shown_year = clampi(IcsReader.floor_div(index, 12), 1, 9998)
	shown_month = posmod(index, 12) + 1
	refresh()


func _show_month() -> void:
	var calendar := ReminderText.calendar(int(book.options["week_start"]))
	month_label.text = ReminderText.month(shown_year, shown_month)
	var names := calendar.get_weekdays_formatted(Calendar.WeekdayFormat.WEEKDAY_FORMAT_ABBR)
	for i in range(7):
		day_headers[i].text = names[i]
	# Six weeks, with the days of the months before and after that share them.
	var weeks := calendar.get_calendar_month(shown_year, shown_month, true, true)
	var index := 0
	for week: Array in weeks:
		for date: Calendar.Date in week:
			if index < 42:
				day_numbers[index] = IcsReader.day_number(date.year, date.month, date.day)
				index += 1
	var counts := book.counts_by_day(day_numbers[0], day_numbers[41])
	var today := IcsReader.floor_div(_now(), IcsReader.DAY)
	for i in range(42):
		var button := day_buttons[i]
		var date := IcsReader.date_of_day(day_numbers[i])
		var count := int(counts.get(day_numbers[i], 0))
		button.text = "%d\n%s" % [date.z, "•".repeat(mini(count, 3))]
		button.tooltip_text = Labels.text("remind.day_count", {"count": count}) if count > 0 else ""
		button.set_pressed_no_signal(day_numbers[i] == picked_day)
		button.modulate.a = 1.0 if date.y == shown_month else 0.45
		if day_numbers[i] == today:
			button.add_theme_color_override("font_color", StudioUI.ACCENT)
		else:
			button.remove_theme_color_override("font_color")


func _on_day_pressed(index: int) -> void:
	pick_day(-1 if day_numbers[index] == picked_day else day_numbers[index])


## Picks the day [param day] (a day number) in the calendar: "Coming up" shows that day, and a
## new date is put on it. -1 picks none: "Coming up" shows what is next again.
func pick_day(day: int) -> void:
	picked_day = day
	if day >= 0:
		var date := IcsReader.date_of_day(day)
		shown_year = date.x
		shown_month = date.y
	refresh()


func _show_coming() -> void:
	var now := _now()
	var list: Array[Dictionary] = []
	if picked_day >= 0:
		coming_title.text = Labels.text("remind.on_day", {"day": ReminderText.day(picked_day * IcsReader.DAY, now)})
		list = book.occurrences(picked_day * IcsReader.DAY, (picked_day + 1) * IcsReader.DAY, MOST_LISTED)
	else:
		coming_title.text = Labels.text("remind.coming_up")
		list = book.upcoming(now, DAYS_AHEAD, MOST_LISTED)
	coming_list.clear()
	for what in list:
		var line := "%s   %s" % [ReminderText.when(what, now), ReminderText.title(what)]
		if str(what["calendar"]) != "":
			line += "   (%s)" % what["calendar"]
		coming_list.add_item(line, ReminderColours.dot(book.colour_of(what)))
		var tip := PackedStringArray([str(what["title"])])
		for more: String in [str(what["place"]), str(what["notes"]), str(what["link"])]:
			if more != "":
				tip.append(more)
		coming_list.set_item_tooltip(coming_list.item_count - 1, "\n".join(tip))
	coming_note.text = "" if not list.is_empty() else (Labels.text("remind.nothing_that_day") if picked_day >= 0
			else Labels.text("remind.nothing_coming", {"days": DAYS_AHEAD}))
	coming_note.visible = list.is_empty()
	everything_button.visible = picked_day >= 0


func _show_own() -> void:
	var picked := _picked_own()
	var now := _now()
	own_list.clear()
	_own_ids = PackedStringArray()
	for reminder in book.reminders:
		var line := "%s   %s" % [reminder["title"], ReminderText.summary(reminder, now, book.clock_bias)]
		if not reminder["on"]:
			line = Labels.text("remind.switched_off", {"what": line})
		own_list.add_item(line, ReminderColours.dot(reminder["colour"]))
		own_list.set_item_tooltip(own_list.item_count - 1, str(reminder["link"]))
		_own_ids.append(reminder["id"])
	if _own_ids.has(picked):
		own_list.select(_own_ids.find(picked))


func _show_calendars() -> void:
	var picked := _picked_calendar()
	calendar_list.clear()
	_calendar_ids = PackedStringArray()
	for calendar in book.calendars:
		var name: String = calendar["name"] if calendar["name"] != "" else Labels.text("remind.unnamed_calendar")
		var line := Labels.text("remind.calendar_line", {"name": name, "count": (calendar["events"] as Array).size(),
			"from": Labels.text("remind.from_web" if calendar["from"] == ReminderBook.FROM_WEB else "remind.from_file")})
		if not calendar["on"]:
			line = Labels.text("remind.switched_off", {"what": line})
		calendar_list.add_item(line, ReminderColours.dot(calendar["colour"]))
		# (A web address is the key to the calendar: it is not shown.)
		calendar_list.set_item_tooltip(calendar_list.item_count - 1,
			str(calendar["source"]) if calendar["from"] == ReminderBook.FROM_FILE else Labels.text("remind.from_web"))
		_calendar_ids.append(calendar["id"])
	if _calendar_ids.has(picked):
		calendar_list.select(_calendar_ids.find(picked))


func _picked_own() -> String:
	var picked := own_list.get_selected_items()
	return _own_ids[picked[0]] if not picked.is_empty() and picked[0] < _own_ids.size() else ""


func _picked_calendar() -> String:
	var picked := calendar_list.get_selected_items()
	return _calendar_ids[picked[0]] if not picked.is_empty() and picked[0] < _calendar_ids.size() else ""


func _set_option(option: String, value: int) -> void:
	if _loading or book == null:
		return
	book.set_options({option: value})
	book.save()


# ---- Who tells you ------------------------------------------------------------------------------

# Fills the two lists of "Who tells you" in, when what they offer or what is chosen has changed
# (not otherwise: a list that is open would close under the pointer).
func _show_who() -> void:
	if keeper == null or book == null or teller_option == null:
		return
	var tellers := keeper.teller_choices()
	var acts := keeper.act_choices()
	var shown := [tellers, acts, str(book.options["teller"]), str(book.options["act"])]
	if shown == _shown_who:
		return
	_shown_who = shown
	var was := _loading
	_loading = true
	_teller_ids = _fill(teller_option, tellers, str(book.options["teller"]))
	_act_ids = _fill(act_option, acts, str(book.options["act"]))
	_loading = was


# Fills [param list] with [param choices] ([id, name] pairs) and picks [param chosen]; gives the ids.
func _fill(list: OptionButton, choices: Array, chosen: String) -> PackedStringArray:
	var ids := PackedStringArray()
	list.clear()
	for choice: Array in choices:
		ids.append(choice[0])
		list.add_item(choice[1])
	list.select(maxi(0, ids.find(chosen)))
	return ids


func _set_who(option: String, value: String) -> void:
	if _loading or book == null:
		return
	book.set_options({option: value})
	book.save()  # (the book says it changed, and refresh() fills the lists in again)
	who_status.text = ""  # (what it said was about the choice before)


## "Try it now": the buddy that says the reminders does what is chosen, and the card says which
## buddy that was (or that none is out).
func try_who() -> void:
	if keeper == null:
		return
	var shown := keeper.try_act()
	who_status.text = Labels.text("remind.who_tried", {"name": shown}) if shown != "" else Labels.text("remind.who_nobody")
	# (It is under the button, which may be the last thing the window shows: the page goes to it.)
	if _scroll != null and who_status.is_visible_in_tree():
		_scroll.ensure_control_visible(who_status)


# ---- The form for a new reminder ----------------------------------------------------------------

# The kind of reminder picked in the form (one of FORM_KINDS).
func _form_kind() -> String:
	return FORM_KINDS[clampi(kind_option.selected, 0, FORM_KINDS.size() - 1)]


func _show_form_rows() -> void:
	var kind := _form_kind()
	_minutes_row.visible = kind != "date"
	for row in _date_rows:
		row.visible = kind == "date"


# The day a new date is put on: the one picked in the calendar, or today.
func _form_day() -> int:
	return picked_day if picked_day >= 0 else IcsReader.floor_div(_now(), IcsReader.DAY)


func _show_form_day() -> void:
	var day := _form_day()
	if day == _shown_day and date_label.text != "":
		return
	_shown_day = day
	date_label.text = ReminderText.date(day * IcsReader.DAY, true)


## Adds the reminder the form describes. Returns "" or what is wrong with it (one of the
## problems of [method ReminderBook.add_timer] and [method ReminderBook.add_date], or
## "bad_link"), which the form also says.
func add_from_form() -> String:
	if book == null:
		return "no_book"
	var kind := _form_kind()
	var now := _now()
	var link := link_edit.text.strip_edges()
	if link == "https://" or link == "http://":
		link = ""
	var result := {"problem": "bad_link", "id": ""}
	_form_colour = colour_picked_in(colour_option)
	var look := {"colour": _form_colour, "sound": _form_sound}
	if link == "" or IcsReader.web_link(link) == link:
		if kind == "date":
			var date := IcsReader.date_of_day(_form_day())
			var when := IcsReader.at(date.x, date.y, date.z, int(hour_spin.value), int(minute_spin.value))
			result = book.add_date(title_edit.text, when, ReminderBook.REPEATS[clampi(repeat_option.selected, 0, ReminderBook.REPEATS.size() - 1)], now, link, look)
		else:
			result = book.add_timer(title_edit.text, int(minutes_spin.value), kind == "every", now, link, look)
	if result["problem"] != "":
		form_status.text = Labels.text("remind.problem_%s" % result["problem"])
		return result["problem"]
	title_edit.text = ""
	link_edit.text = ""
	form_status.text = Labels.text("remind.added")
	return ""


# ---- Calendars ----------------------------------------------------------------------------------

## Adds the calendar file at [param path], and says how it went.
func add_file(path: String) -> void:
	if keeper != null:
		_say_calendar_result(keeper.add_file(path, _now()))


## Fetches and adds the calendar at the web address [param address], and says how it went.
func add_web(address: String) -> void:
	if keeper == null:
		return
	calendar_status.text = Labels.text("remind.reading")
	keeper.add_web(address, _say_calendar_result, _now())


func _say_calendar_result(result: Dictionary) -> void:
	if not is_inside_tree():
		return
	if result["problem"] != "":
		calendar_status.text = Labels.text("remind.problem_%s" % result["problem"])
		return
	var calendar := book.find_calendar(result["id"])
	var lines := PackedStringArray([Labels.text("remind.calendar_read", {"count": int(result["events"])})])
	if not calendar.is_empty():
		if int(calendar["unknown_repeats"]) > 0:
			lines.append(Labels.text("remind.unknown_repeats", {"count": int(calendar["unknown_repeats"])}))
		if not (calendar["unknown_zones"] as Array).is_empty():
			lines.append(Labels.text("remind.unknown_zones", {"zones": ", ".join(PackedStringArray(calendar["unknown_zones"]))}))
		if int(calendar["left_out"]) > 0:
			lines.append(Labels.text("remind.left_out", {"count": int(calendar["left_out"])}))
	calendar_status.text = "\n".join(lines)
