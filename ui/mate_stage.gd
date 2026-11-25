class_name MateStage
extends Node
## One mate on the desktop: a borderless, see-through, always-on-top window that follows
## its [MateBrain] around the screen.
##
## The window is a small "stage" around the character. Walking moves the whole window,
## while jumps and spins are drawn inside it. The stage also handles the mouse: click to
## poke, double-click to dance, drag to carry and throw, right-click for the menu.
##
## The first mate uses the app's main window; every other mate gets a window of its own.

## How far (in pixels) the mouse must move with the button held before it counts as a drag.
const DRAG_THRESHOLD := 4

## The app this mate belongs to.
var app: DeskDancerApp
## The window this mate lives in.
var window: Window
## This mate's saved settings (character and size).
var settings: MateSettings
## The brain that decides what the mate does.
var brain: MateBrain
## The character being shown.
var character: CharacterBase
## Frames drawn so far (handy for tests).
var frame_count := 0

var view: MateView
var _rng := RandomNumberGenerator.new()
var _menu: MateMenu

# Stage size in pixels, and how far down it the feet are.
var _stage_w := 1
var _stage_h := 1
var _feet_y := 1
# Pixels per "point" on the current screen (2 on a Retina display, 1.5 at 150% on Windows...).
var _scaling := 1.0
var _screen := -1
var _screen_check_in := 0.0
var _last_pos := Vector2i(-1000000, -1000000)

var _pressed := false
var _dragging := false
var _released_frames := 0
var _press_at := Vector2i.ZERO
var _grab := Vector2.ZERO

var _solid_area := Rect2i()
var _solid_applied := false


## Sets the mate up in [param host_window]. Call once, right after creating the stage.
func setup(owner_app: DeskDancerApp, host_window: Window, mate_settings: MateSettings) -> void:
	app = owner_app
	window = host_window
	settings = mate_settings
	_rng.randomize()
	character = app.library.load_character(settings.character)
	brain = MateBrain.new(app.clock, app.conductor, app.settings, character, _rng)
	view = MateView.new()
	view.brain = brain
	add_child(view)
	_menu = MateMenu.new(self)
	window.mouse_exited.connect(_on_mouse_exited)
	_screen = DisplayServer.get_primary_screen()
	_scaling = _screen_scale(_screen)
	_apply_character()


## Picks a starting spot on the main screen and lets the mate drop in from above.
## [param fraction] is how far across the screen (0..1); a negative value picks at random.
func place_on_screen(fraction: float = -1.0) -> void:
	_screen = DisplayServer.get_primary_screen()
	_scaling = _screen_scale(_screen)
	_apply_layout()
	_update_world()
	var area := DisplayServer.screen_get_usable_rect(_screen)
	var across := fraction if fraction >= 0.0 else 0.2 + 0.6 * _rng.randf()
	brain.place(area.position.x + area.size.x * across, area.position.y + area.size.y * 0.4)
	brain.drop()
	_apply_position()


# ---- Layout -------------------------------------------------------------------------

func _apply_character() -> void:
	view.use_character(character)
	brain.set_character(character)
	_apply_layout()


## Sizes the stage: wide enough for arms and side steps, tall enough for a backflip.
func _apply_layout() -> void:
	var h := clampf(character.preferred_height * settings.scale, 24.0, 1200.0) * _scaling
	_stage_w = ceili(maxf(1.7 * h, (character.aspect_ratio + 1.0) * h))
	_stage_h = ceili(1.95 * h)
	_feet_y = _stage_h - roundi(0.14 * h)
	if window.size != Vector2i(_stage_w, _stage_h):
		window.size = Vector2i(_stage_w, _stage_h)
	brain.height = h
	view.character_height = h


## Tells the brain about the screen the mate is on: its edges, and where the floor is.
func _update_world() -> void:
	var area := DisplayServer.screen_get_usable_rect(_screen)
	brain.left_x = area.position.x
	brain.right_x = area.end.x
	brain.top_y = area.position.y
	# Stand a few pixels above the edge of the usable area so the whole shadow is visible.
	brain.floor_y = area.end.y - roundf(0.04 * brain.height)


## Moves the window so the feet are where the brain says they are.
func _apply_position() -> void:
	var pos := Vector2i(roundi(brain.foot_x - _stage_w / 2.0), roundi(brain.foot_y - _feet_y))
	if pos != _last_pos:
		window.position = pos
		_last_pos = pos
	# Whatever fraction of a pixel the window could not move by is made up when drawing.
	view.origin = Vector2(pos)


## How many pixels make one "point" on [param screen].
static func _screen_scale(screen: int) -> float:
	var s := DisplayServer.screen_get_scale(screen)
	if OS.get_name() == "Windows":
		# Windows reports its display scaling (100%, 150%...) as dots per inch.
		s = maxf(s, DisplayServer.screen_get_dpi(screen) / 96.0)
	return clampf(s, 1.0, 4.0)


## The screen holding [param point], or -1 if none does.
static func _screen_at(point: Vector2i) -> int:
	for i in range(DisplayServer.get_screen_count()):
		var rect := Rect2i(DisplayServer.screen_get_position(i), DisplayServer.screen_get_size(i))
		if rect.has_point(point):
			return i
	return -1


# ---- Frame loop ---------------------------------------------------------------------

func _process(delta: float) -> void:
	if brain == null:
		return
	# Work out which monitor the mate is on. While it is carried or thrown it can cross
	# monitors, so check every frame then, and only now and then otherwise.
	_screen_check_in -= delta
	if _screen_check_in <= 0.0 or brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL:
		var probe := Vector2i(int(brain.foot_x), int(brain.foot_y - brain.height * 0.5))
		var found := _screen_at(probe)
		if found >= 0:
			_screen = found
		_screen_check_in = 0.5
		var scale_now := _screen_scale(_screen)
		if not is_equal_approx(scale_now, _scaling):
			_scaling = scale_now
			_apply_layout()

	_update_world()
	if _pressed:
		_follow_pointer()
	brain.update(delta)
	_apply_position()
	_update_click_through()
	view.queue_redraw()
	frame_count += 1


## Keeps clicks on the empty part of the stage from being swallowed, by telling the window
## which rectangle of it holds the character. On Windows that also hides anything drawn
## outside the rectangle, so there it is only narrowed while the mate is standing quietly.
func _update_click_through() -> void:
	var wanted := Rect2i()
	var want := false
	var resting := (brain.state == MateBrain.State.IDLE or brain.state == MateBrain.State.WALK
			or brain.state == MateBrain.State.SIT or brain.state == MateBrain.State.SLEEP) \
			and brain.particles.items.is_empty() and brain.energy < 0.02
	var clips_drawing := OS.get_name() == "Windows"
	if app.settings.click_through and (resting or not clips_drawing):
		var h := brain.height
		var aspect := character.aspect_ratio
		var half_w := (maxf(0.5 * aspect, 0.2 + 0.2 * aspect) + 0.16) * h
		var feet := Vector2(brain.foot_x, brain.foot_y) - view.origin
		var top := feet.y - (brain.body.y + 1.22) * h
		var bottom := feet.y + 0.1 * h
		# Snap to a coarse grid so tiny movements do not make a new shape every frame.
		var grid := maxi(4, int(h * 0.06))
		var x0 := floori((feet.x - half_w) / grid) * grid
		var x1 := ceili((feet.x + half_w) / grid) * grid
		var y0 := floori(top / grid) * grid
		var y1 := ceili(bottom / grid) * grid
		wanted = Rect2i(x0, y0, x1 - x0, y1 - y0)
		want = true

	if want == _solid_applied and (not want or wanted == _solid_area):
		return
	if want:
		window.mouse_passthrough_polygon = PackedVector2Array([
			Vector2(wanted.position.x, wanted.position.y), Vector2(wanted.end.x, wanted.position.y),
			Vector2(wanted.end.x, wanted.end.y), Vector2(wanted.position.x, wanted.end.y),
		])
	else:
		window.mouse_passthrough_polygon = PackedVector2Array()
	_solid_area = wanted
	_solid_applied = want


# ---- Mouse --------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if brain == null:
		return
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.button_index == MOUSE_BUTTON_LEFT:
			if button.pressed:
				if button.double_click:
					_finish_press(false)
					toggle_dance()
				else:
					var at := DisplayServer.mouse_get_position()
					_pressed = true
					_dragging = false
					_released_frames = 0
					_press_at = at
					_grab = Vector2(at.x - brain.foot_x, at.y - brain.foot_y)
			else:
				_finish_press(true)
			get_viewport().set_input_as_handled()
		elif button.button_index == MOUSE_BUTTON_RIGHT and button.pressed:
			_menu.open()
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion and not _pressed:
		# The eyes follow the pointer while it is over the stage.
		var local := (event as InputEventMouseMotion).position
		var h := brain.height
		var feet := Vector2(brain.foot_x, brain.foot_y) - view.origin
		brain.set_hover(true, (local.x - feet.x) / (0.5 * h), (feet.y - 0.72 * h - local.y) / (0.5 * h))


## While the button is held: start a drag once the pointer has moved far enough, and carry
## the mate along with it.
func _follow_pointer() -> void:
	var at := DisplayServer.mouse_get_position()
	if not _dragging and (absi(at.x - _press_at.x) > DRAG_THRESHOLD or absi(at.y - _press_at.y) > DRAG_THRESHOLD):
		_dragging = true
		brain.begin_drag()
	if _dragging:
		brain.drag_to(at.x - _grab.x, at.y - _grab.y)
	# If the release happened somewhere the window never heard about it, let go anyway. A
	# few frames' grace leaves time for the normal release event to arrive first.
	if (DisplayServer.mouse_get_button_state() & MOUSE_BUTTON_MASK_LEFT) == 0:
		_released_frames += 1
		if _released_frames >= 3:
			_finish_press(false)
	else:
		_released_frames = 0


func _finish_press(clicked: bool) -> void:
	if not _pressed:
		return
	_pressed = false
	if _dragging:
		_dragging = false
		brain.end_drag()
	elif clicked:
		brain.poke()


func _on_mouse_exited() -> void:
	if brain != null:
		brain.set_hover(false)


# ---- Commands (from the menu) --------------------------------------------------------

## Starts a random dance, or stops dancing (and the party) if already dancing.
func toggle_dance() -> void:
	if brain.is_dancing():
		if app.conductor.party_on:
			app.set_party(false)
		brain.stop_dance()
	else:
		brain.start_random_dance()


## Switches this mate to another character and remembers it.
func set_character(id: String) -> void:
	settings.character = id
	character = app.library.load_character(id)
	_apply_character()
	app.settings.save()


## Reads this mate's character again after the character folders were rescanned.
func reload_character() -> void:
	character = app.library.load_character(settings.character)
	_apply_character()


## Changes this mate's size (1 = 100%) and remembers it.
func set_scale(scale: float) -> void:
	settings.scale = scale
	_apply_layout()
	app.settings.save()


## Makes this stage show the mate from [param other] instead of its own: its settings,
## character and brain, exactly where it is. Used when the mate in the app's main window is
## removed, because that window cannot be closed while the app runs.
func take_over_from(other: MateStage) -> void:
	settings = other.settings
	character = other.character
	brain = other.brain
	view.brain = brain
	_screen = other._screen
	_scaling = other._scaling
	_pressed = false
	_dragging = false
	_last_pos = Vector2i(-1000000, -1000000)
	_solid_applied = not _solid_applied  # forces the clickable area to be set again
	_apply_character()
	_apply_position()
