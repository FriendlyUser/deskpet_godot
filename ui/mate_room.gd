class_name MateRoom
extends Control
## The room the mates live in when they cannot have windows of their own: on a phone or a
## tablet, or anywhere the app is started with [code]--inside[/code] (see [Platform]).
##
## It fills the app's window with a soft backdrop and a floor for the mates to stand on, and
## has a bar of buttons at the top: Close (quit the app), Float over apps (run a mate over the
## other apps in the background, on Android), Reminders (when the build has them) and Settings.
## Each [MateStage] asks it where the walls and the floor are ([member world]). On a computer
## there is no room: the desktop is the room.
##
## [b]A phone's screen.[/b] The bar is kept clear of the system's bars and the camera cut-out
## ([method Platform.safe_margins]), and its buttons wrap onto another row when the screen is
## too narrow for them (a phone held upright), each tall enough for a finger.

## Emitted when the Settings button is pressed.
signal settings_pressed
## Emitted when the Reminders button is pressed.
signal reminders_pressed
## Emitted when the Close button is pressed: the app should quit.
signal close_pressed
## Emitted when Float over apps is pressed, with what it is to be now.
signal background_pressed(on: bool)

const TOP := Color("#1b1d3a")
const BOTTOM := Color("#2e2a5c")
const FLOOR := Color("#3a3570")
## How far above the bottom of the window the mates stand, in window units.
const FLOOR_HEIGHT := 96.0
## The space between the edge of the usable screen and the buttons, and between two buttons.
const EDGE := 12.0
const GAP := 8.0
## How tall a button is: enough for a finger.
const TOUCH_HEIGHT := 44.0

## Where the mates may go, in window units: between the left and right edges (clear of a
## phone's camera cut-out and bars), from the top down to the line their feet stand on.
var world := Rect2(0.0, 0.0, 400.0, 600.0)

# The buttons, in the order they are placed from the right-hand edge (so the first is nearest
# it). Settings goes first, so it stays in the top right corner where it has always been (the
# web check clicks it there), and the others are put to its left. They are put by hand, not in a
# container, so that each one's place is known at once (the Android try-out taps them where the
# app says they are).
var _buttons: Array[Button] = []
var _close: Button
var _background: Button
var _reminders: Button
var _settings: Button
var _background_on := false


func _ready() -> void:
	set_up()


## Makes the buttons and lays them out. Called when the room enters the tree; the tests call it
## by hand too, as they add a room without running a frame.
func set_up() -> void:
	if not _buttons.is_empty():
		return
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# Touches meant for a mate must get past the backdrop (the buttons still take their own).
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = StudioUI.make_theme(true)
	# (From the right: Settings, Reminders, Float over apps, Close: Settings stays in the corner.)
	_settings = _make_button("studio.tab_settings", func() -> void: settings_pressed.emit())
	_reminders = _make_button("app.reminders", func() -> void: reminders_pressed.emit())
	_background = _make_button("app.background", _on_background)
	_close = _make_button("app.close", func() -> void: close_pressed.emit())
	# A browser tab cannot be closed by the app: on the web there is no Close button.
	_close.visible = not Platform.in_browser()
	resized.connect(_lay_out)
	_lay_out()


## Makes one button of the top bar, and remembers it.
func _make_button(key: String, action: Callable) -> Button:
	var button := StudioUI.button(Labels.text(key), action)
	button.custom_minimum_size = Vector2(0.0, TOUCH_HEIGHT)
	add_child(button)
	_buttons.append(button)
	return button


## What the Float over apps button does: it turns the floating mate on or off (the app does the
## rest, and sends itself to the background when it is turned on).
func _on_background() -> void:
	_background_on = not _background_on
	_show_background()
	background_pressed.emit(_background_on)


## Shows the Float over apps button as on or off (the app calls it when the setting changes
## anywhere, such as on the Settings page).
func set_background(on: bool) -> void:
	_background_on = on
	_show_background()


## True while the Float over apps button is on.
func background_is_on() -> bool:
	return _background_on


## Shows or hides the Reminders button: it is there only while the build and the player have
## reminders ([method Features.on]).
func set_reminders_visible(on: bool) -> void:
	if _reminders == null:
		return  # (the room was made but set_up has not run: nothing to show yet)
	_reminders.visible = on
	_lay_out()


## Shows or hides the Float over apps button: it is there only where the floating mate can run
## (the Android app, see [AndroidBackground]).
func set_background_visible(on: bool) -> void:
	if _background == null:
		return  # (the room was made but set_up has not run: nothing to show yet)
	_background.visible = on
	_lay_out()


## Writes every button's label again (after the language changed).
func update_labels() -> void:
	if _close == null:
		return  # (the room was made but set_up has not run: nothing to relabel yet)
	_close.text = Labels.text("app.close")
	_reminders.text = Labels.text("app.reminders")
	_settings.text = Labels.text("studio.tab_settings")
	_show_background()
	_lay_out()


func _show_background() -> void:
	if _background != null:
		_background.text = Labels.text("app.background_on" if _background_on else "app.background")


## Works out [member world] and puts the buttons in the top right corner, on as many rows as
## the width needs. Called whenever the window changes size, which is also what turning a
## phone round does.
func _lay_out() -> void:
	var window := get_window()
	var keep_clear: Array[float] = [0.0, 0.0, 0.0, 0.0]
	if window != null:
		keep_clear = Platform.safe_margins(window)
	world = Rect2(keep_clear[0], keep_clear[1], maxf(size.x - keep_clear[0] - keep_clear[2], 1.0),
		maxf(size.y - keep_clear[3] - FLOOR_HEIGHT - keep_clear[1], 1.0))
	var left := keep_clear[0] + EDGE
	var right := maxf(size.x - keep_clear[2] - EDGE, left + 1.0)
	var x := right
	var y := keep_clear[1] + GAP
	var row := TOUCH_HEIGHT + GAP
	var scale := window.content_scale_factor if window != null else 1.0
	# (The window may not start at the screen's top left: below the status bar on Android.)
	var origin := AndroidBackground.screen_origin()
	for button in _buttons:
		if not button.visible:
			continue
		button.reset_size()
		if x - button.size.x < left and x < right:
			# No room left on this row: the next one starts at the right again.
			x = right
			y += row
		x -= button.size.x
		# (A button wider than the whole row is kept at its left edge, where it can still be read.)
		button.position = Vector2(maxf(x, left), y)
		x -= GAP
		# (With --verbose, for the automatic test on a phone: where to press, in screen pixels.)
		var press := screen_place(button.position + button.size / 2.0, scale, origin)
		Log.info("Room %d x %d at scale %.2f; button \"%s\" at %d,%d" % [size.x, size.y, scale, button.text, press.x, press.y])
	queue_redraw()


## Where something at [param place] in the window is on the screen, in screen pixels: scaled by
## the window's scale, and moved by the window's own [param origin] (below the status bar on
## Android, when the app is not immersive). The try-out on a phone taps these with adb, which
## works in screen pixels.
static func screen_place(place: Vector2, scale: float, origin: Vector2i) -> Vector2:
	return Vector2(origin) + place * scale


func _draw() -> void:
	# The wall: darker at the top. Then the floor, which starts a little above the mates' feet.
	var colours := PackedColorArray([TOP, TOP, BOTTOM, BOTTOM])
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(size.x, 0.0), size, Vector2(0.0, size.y)]), colours)
	var floor_top := world.end.y - 22.0
	draw_rect(Rect2(0.0, floor_top, size.x, size.y - floor_top), FLOOR)
	draw_line(Vector2(0.0, floor_top), Vector2(size.x, floor_top), Color(1.0, 1.0, 1.0, 0.12), 1.0)
