class_name MateRoom
extends Control
## The room the mates live in when they cannot have windows of their own: on a phone or a
## tablet, or anywhere the app is started with [code]--inside[/code] (see [Platform]).
##
## It fills the app's window with a soft backdrop and a floor for the mates to stand on, and
## has a button that opens the Settings page. Each [MateStage] asks it where the walls and the
## floor are ([member world]). On a computer there is no room: the desktop is the room.

## Emitted when the Settings button is pressed.
signal settings_pressed

const TOP := Color("#1b1d3a")
const BOTTOM := Color("#2e2a5c")
const FLOOR := Color("#3a3570")
## How far above the bottom of the window the mates stand, in window units.
const FLOOR_HEIGHT := 96.0

## Where the mates may go, in window units: between the left and right edges (clear of a
## phone's camera cut-out and bars), from the top down to the line their feet stand on.
var world := Rect2(0.0, 0.0, 400.0, 600.0)

var _settings: Button


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# Touches meant for a mate must get past the backdrop (the button still takes its own).
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = StudioUI.make_theme(true)
	_settings = StudioUI.button(Labels.text("studio.tab_settings"), func() -> void: settings_pressed.emit())
	add_child(_settings)
	resized.connect(_lay_out)
	_lay_out()


## Writes the Settings button's label again (after the language changed).
func update_labels() -> void:
	_settings.text = Labels.text("studio.tab_settings")
	_lay_out()


## Works out [member world] and puts the button in the top right corner. Called whenever the
## window changes size, which is also what turning a phone round does.
func _lay_out() -> void:
	var keep_clear := Platform.safe_margins(get_window())
	world = Rect2(keep_clear[0], keep_clear[1], maxf(size.x - keep_clear[0] - keep_clear[2], 1.0),
		maxf(size.y - keep_clear[3] - FLOOR_HEIGHT - keep_clear[1], 1.0))
	_settings.reset_size()
	_settings.position = Vector2(world.end.x - _settings.size.x - 12.0, world.position.y + 12.0)
	queue_redraw()
	# (With --verbose, for the automatic test on a phone: where to press, in screen pixels.)
	var scale := get_window().content_scale_factor
	var press := (_settings.position + _settings.size / 2.0) * scale
	Log.info("Room %d x %d at scale %.2f; button \"%s\" at %d,%d" % [size.x, size.y, scale, _settings.text, press.x, press.y])


func _draw() -> void:
	# The wall: darker at the top. Then the floor, which starts a little above the mates' feet.
	var colours := PackedColorArray([TOP, TOP, BOTTOM, BOTTOM])
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(size.x, 0.0), size, Vector2(0.0, size.y)]), colours)
	var floor_top := world.end.y - 22.0
	draw_rect(Rect2(0.0, floor_top, size.x, size.y - floor_top), FLOOR)
	draw_line(Vector2(0.0, floor_top), Vector2(size.x, floor_top), Color(1.0, 1.0, 1.0, 0.12), 1.0)
