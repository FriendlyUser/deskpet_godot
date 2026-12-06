class_name MateStage
extends Node
## One mate on the desktop: a borderless, see-through, always-on-top window that follows
## its [MateBrain] around the screen.
##
## The window is a small "stage" around the character. Walking moves the whole window,
## while jumps and spins are drawn inside it. The stage also handles the mouse: click to
## poke, double-click to dance, drag to carry and throw, right-click for the menu. Where the build
## and the player have them ([Features]): stroke the mate to and fro with the pointer, no button
## held, or roll the wheel over it, to pet it ([StrokeDetector]); middle-click it for a treat.
## None of those can be mistaken for the others: petting needs no button and turns back and
## forth, which a click, a drag or a pointer passing by never does, and no other gesture uses the
## wheel or the middle button.
##
## The first mate uses the app's main window; every other mate gets a window of its own.
##
## [b]Letting clicks through.[/b] With "Click through empty space" on, a click on the empty part
## of the stage reaches the window underneath, and only the mate itself takes clicks. The pointer
## is polled with [method DisplayServer.mouse_get_position] (no system-wide mouse hooks), and the
## window's [member Window.mouse_passthrough_polygon] is set from where it is:
## [br]- Linux (X11) and macOS: the clickable part is simply the rectangle around the mate (the
##   system only uses it for clicks).
## [br]- Windows: Godot makes that polygon a window region, which also stops anything being drawn
##   outside it (sparkles, the shadow). So the window keeps all of itself, and only while the
##   pointer is over its empty part does it get a small hole around the pointer, for the click to
##   fall through. Nothing is cut off anywhere else.
## [br]"Let every click through" (ghost mode, from the tray icon's menu) lets every click through,
## the mate too, and fades the mate while the pointer is near.
## [br]With "Click through empty space" off, the whole window takes clicks, but for the room a hat
## has below the mate's shadow (see [method _apply_layout]): only the hat ever reaches there,
## swinging round in a cartwheel, and it lies over the taskbar (or over the window the mate perches
## on), which keeps its clicks. On Windows a small hole follows the pointer there, as it does over
## the empty part with the switch on, cut off at the end of the shadow: as the hole stops anything
## being drawn in it, it would otherwise take a bite out of the shadow and the feet above.
## [br]A reminder's note ([Reminders]) is a window of its own, held up just above the mate, where
## the mate's window is too: the window is far taller than the mate, to leave it room to jump.
## Nothing says which of the two is in front. So wherever a note is ([member note_on_screen]), a
## mate's window lets clicks through to it, whichever switch is on or off, whatever its size, and
## whether the mate stands still or hops into the note: the note's buttons always keep their
## clicks. Off Windows that part is left out of what takes clicks; on Windows a hole follows the
## pointer while it is over the note, no bigger than the note.
##
## [b]Pausing.[/b] [method set_paused] hides the mate and stops it while a full-screen game or video
## is in front on its screen (see [FullscreenWatch]).
##
## [b]Resting.[/b] A buddy is on screen all day and spends most of it standing about, so the stage
## does as little as it can while nothing changes:
## [br]- The mate is only drawn again when it would look different from what the window shows
##   ([MatePicture]), and then only its own window is drawn and shown again, not every mate's.
##   The app runs Godot in its low-processor mode, so a frame with nothing new in it is not
##   drawn at all, and the system (on Windows, the desktop compositor) has nothing to redo.
## [br]- While it walks, the window moves by whole pixels with the feet drawn on a whole pixel
##   of it, so inside the window only the walking clip changes.
## [br]- The pointer is asked for once a frame for every mate together, and off Windows only now
##   and then while it is nowhere near ([method pointer_on_screen]).
## [br]- Which screen the mate is on, and that screen's usable area and scale, are looked up once
##   a second rather than every frame (on X11 each is a round trip to the X server), ten times a
##   second while it is carried or falling, when it can cross to another screen, and once more
##   the moment it is let go of, so it lands on the screen it was carried to.
## [br]How often frames come at all is up to the app's frame-rate governor ([method activity]).
##
## [b]The floor.[/b] The mate stands on the top of the taskbar, or as far above it as
## [member AppSettings.floor_height] says (see [method _update_world]).
##
## [b]Inside a room.[/b] On a phone (see [Platform]) the mates cannot have windows of their own,
## so they all live in the app's one window, in a [MateRoom]: [member inside] is true, nothing
## about the window is moved or resized, and the mate is simply drawn where it is. A finger
## works like the mouse, and holding it still on the mate opens the menu.

## How far (in pixels) the mouse must move with the button held before it counts as a drag.
const DRAG_THRESHOLD := 4
## The same for a finger, which is never as still as a mouse (in the room's units).
const TOUCH_THRESHOLD := 12
## How long (in seconds) a finger must rest on the mate to open the menu, inside a room.
const HOLD_SECONDS := 0.55
## How often (seconds) to look again at which screen the mate is on, and at that screen's
## usable area and scale. (On X11 each of those questions is a round trip to the X server.)
const SCREEN_CHECK_SECONDS := 1.0
## The same while the mate is carried or falling, when it can cross from one screen to another.
const SCREEN_CHECK_MOVING := 0.1
## Off Windows, while the pointer is nowhere near a mate, how old (seconds) the pointer's
## position may be before the system is asked again (see [method pointer_on_screen]).
const POINTER_FAR_SECONDS := 0.1
## On Windows, the side of the see-through square around the pointer (points; see above).
const HOLE_POINTS := 44
## How close the pointer must be to the window (points) for the mate to count as pointed at.
const NEAR_POINTS := 48
## How see-through a mate in ghost mode gets while the pointer is near it.
const GHOST_ALPHA := 0.45
## Where the mates stand when there is no screen at all (see [method _usable_area]).
const NO_SCREEN_AREA := Rect2i(0, 0, 1920, 1080)

## Two left presses at most this far apart in time (milliseconds) and on the screen (points)
## are a double-click. The window system has its own test, but it compares where the presses
## land inside the window, and a dancing mate's window slides along with it: the second press
## of a double-click lands somewhere else in the window and the double-click is missed. This
## one compares where they land on the screen. (400 ms, as Godot's own on Linux.)
const DOUBLE_CLICK_MS := 400
const DOUBLE_CLICK_POINTS := 6.0
## How long (milliseconds) clicks still count where the mate just was (see [method _hit_rect]):
## the length of a double-click, and a moment more for the hand to catch up with the eye.
const TRAIL_MS := 600

## The app this mate belongs to.
var app: BuddyDesktopApp
## The window this mate lives in.
var window: Window
## This mate's saved settings (character, size, hat and colours).
var settings: MateSettings
## The brain that decides what the mate does.
var brain: MateBrain
## The character being shown.
var character: CharacterBase
## Frames gone through so far (handy for tests).
var frame_count := 0
## Times the mate was drawn so far: only when it looked different (see [MatePicture]).
var redraw_count := 0
## True when the mate lives inside the app's window, in a [MateRoom], instead of in a window
## of its own that follows it about the desktop.
var inside := false
## True while the mate is hidden and stopped for a full-screen game or video ([method set_paused]).
var paused := false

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
# The usable part of the mate's screen, as last looked up (see _usable_area).
var _area := Rect2i()
var _last_pos := Vector2i(-1000000, -1000000)
# What the window shows: the picture last drawn (null = draw it again on the next frame).
var _shown: MatePicture = null
# The frame the mate was last asked to be drawn on (see _redraw_if_changed and follow_brain).
var _queued_frame := -1

var _pressed := false
var _dragging := false
var _released_frames := 0
var _press_at := Vector2.ZERO
# When and where (see _pointer) the last left press was, for telling double-clicks.
var _last_press_ms := -1000000
var _last_press_at := Vector2(-1000000.0, -1000000.0)
# Where the mate's body has been lately, in screen pixels: [time in ms, Rect2] pairs, oldest
# first (see _hit_rect).
var _body_trail: Array = []
var _held := 0.0
var _grab := Vector2.ZERO
# Tells petting from the pointer passing over the mate, and whether it has been told anything since
# it last started again.
var _stroke := StrokeDetector.new()
var _stroking := false
# Until when (milliseconds) a break reminder is showing above the mate (see remind_break).
var _reminder_until := 0
# True while what shows there is a timer's ring or call instead (see ring).
var _ringing := false
# Notes that came while a break reminder was showing, [title, text] pairs, oldest first: each
# is shown once the reminder has gone (see announce).
var _waiting_notes: Array = []

# What was last given to the window for letting clicks through, so it is only changed when needed.
var _applied_polygon := PackedVector2Array()
var _applied_pass_all := false
var _pointer_near := false

# The pointer, as asked of the system on frame _pointer_frame (see pointer_on_screen).
static var _pointer_at := Vector2i.ZERO

## Where a reminder's note is on the screen, in screen pixels, while one is up ([Reminders] says so
## to every mate on the desktop); no area while none is. This window lets clicks through there:
## see "Letting clicks through" at the top.
var note_on_screen := Rect2i()
static var _pointer_frame := -1
static var _pointer_msec := -1000000

# The screens, as last read from the window system. Asking it takes a round trip on some
# systems (a fifth of a millisecond for the usable area on X11) and every mate needs to know
# every frame, so all the mates share one reading, renewed once a second: soon enough for a
# taskbar that moves or a monitor that is plugged in or out.
const SCREENS_FRESH_MS := 1000
static var _screens_read_at := 0
static var _screen_rects: Array[Rect2i] = []
static var _usable_rects: Array[Rect2i] = []


## Sets the mate up in [param host_window]. Call once, right after creating the stage.
func setup(owner_app: BuddyDesktopApp, host_window: Window, mate_settings: MateSettings) -> void:
	app = owner_app
	window = host_window
	settings = mate_settings
	_rng.randomize()
	character = app.library.load_character(settings.character)
	brain = MateBrain.new(app.clock, app.conductor, app.settings, character, _rng)
	# What the mate does counts towards achievements. (Bound to the app, which outlives every
	# stage, because a brain can move to another stage: see take_over_from. The brain is bound as a
	# weak reference: the connection belongs to the brain, so binding the brain itself kept it, with
	# all it holds, until the app quit, long after its mate was taken away.)
	brain.happened.connect(app.on_brain_event.bind(weakref(brain)))
	view = MateView.new()
	view.brain = brain
	add_child(view)
	_menu = MateMenu.new(self)
	window.mouse_exited.connect(_on_mouse_exited)
	inside = app.room != null
	view.whole_pixels = not inside
	_screen = DisplayServer.get_primary_screen()
	# (Inside a room the whole window is scaled for the screen already.)
	_scaling = 1.0 if inside else _screen_scale(_screen)
	_apply_character()


## Picks a starting spot on the main screen and lets the mate drop in from above, to the floor
## (past any other program's window: it may climb up onto one later, see [Perches]).
## [param fraction] is how far across the screen (0..1); a negative value picks at random.
func place_on_screen(fraction: float = -1.0) -> void:
	if not inside:
		_screen = DisplayServer.get_primary_screen()
		_scaling = _screen_scale(_screen)
		_area = _usable_area()
	_apply_layout()
	_update_world()
	var area := _world()
	var across := fraction if fraction >= 0.0 else 0.2 + 0.6 * _rng.randf()
	brain.place(area.position.x + area.size.x * across, area.position.y + area.size.y * 0.4)
	brain.drop(0.0, 0.0, true)
	_apply_position()


## Puts the mate to sleep on the floor below it straight away, until it is clicked (--nap).
func start_nap() -> void:
	brain.place(brain.foot_x, brain.floor_y)
	brain.sleep(INF)
	_apply_position()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _menu != null:
		_menu.forget()  # (see MateMenu.forget: otherwise the menu, the brain and the character stay behind)


# ---- Layout -------------------------------------------------------------------------

func _apply_character() -> void:
	view.use_character(character)
	_shown = null
	brain.set_character(character)
	apply_look()
	_apply_layout()
	app.note_character(character.id)


## Puts the mate's hat on it and shows it in its colours ([member MateSettings.hat] and
## [member MateSettings.colour]), as far as the build has hats and colour variants ([Features]):
## asked when the settings are applied and when the menu opens, never while drawing (an unlock rule
## can ask Steam). Returns true if the look changed (the window may then need another size).
func apply_look() -> bool:
	var hat := settings.hat if Features.in_build("hats") else ""
	var colour := settings.colour if Features.in_build("colours") else ""
	if hat == view.hat and colour == view.colour:
		return false
	var hat_was := view.hat
	view.set_look(hat, colour)
	if hat != hat_was:
		_apply_layout()
	return true


## Sizes the stage: wide enough for arms and side steps, tall enough for a backflip, with room for
## its hat in every pose. Tells the brain how much room a window it perches on must leave above it,
## and how far its own window reaches out to each side (a pond it fishes at keeps clear of that).
func _apply_layout() -> void:
	var h := clampf(character.preferred_height * settings.scale, 24.0, 1200.0) * _scaling
	# Without a hat the window reaches 1.81 heights above the feet, room for a backflip, and 0.14
	# below them for the shadow: 1.95 in all. A hat turns with the body, round the middle of it (see
	# MateView.hat_reach), so with one, whatever the hat, the window reaches further both ways. Part
	# way over, in a somersault off the trampoline, the hat points up from the middle of the body at
	# MateView.TURNED_MIDDLE above the feet: the window's top is its reach above that, higher than
	# the hat ever reaches upright. Upside down, in a cartwheel, it points down from the middle of the
	# body at 0.6 heights above the feet: the window's bottom is its reach below that, further below
	# the feet than the shadow goes. On its side (climbing up a window) it points out sideways as far
	# as it reaches; and a brim sticks out past the sides of the head, wherever the head goes.
	var reach := view.hat_reach()
	var higher := 0.0  # (how much higher the window's top is than without a hat, and its bottom deeper)
	var deeper := 0.0
	if reach > 0.0:
		higher = MateView.TURNED_MIDDLE + reach - 1.81
		deeper = reach - 0.6 - 0.14
	var wide := maxf(1.7 * h, (character.aspect_ratio + 1.0) * h) + 2.0 * view.hat_overhang() * h
	var across := maxf(wide, 2.0 * reach * h)
	_stage_w = ceili(across)
	_stage_h = ceili((1.95 + higher + deeper) * h)
	_feet_y = _stage_h - roundi((0.14 + deeper) * h)
	if not inside and window.size != Vector2i(_stage_w, _stage_h):
		window.size = Vector2i(_stage_w, _stage_h)
		redraw()
	brain.height = h
	brain.headroom = MateBrain.LEDGE_HEADROOM + view.hat_room()
	# (Only with a hat: with none, the pond keeps clear of a window of the usual width, exactly where
	# it always has. And the width before it is rounded up to whole pixels: the pond's margin allows
	# for that. See Fishing.pond_gap.)
	brain.side_room = across / (2.0 * h) if reach > 0.0 else 0.0
	view.character_height = h
	# (A hat that sways as the mate moves stays inside this window: see MateView._add_hat.)
	view.hat_limits = Rect2() if inside else Rect2(0.0, 0.0, _stage_w, _stage_h)


## Where the mate may go: the usable part of the screen it is on (as last looked up), or,
## inside a room, the room (whose bottom edge is the floor).
func _world() -> Rect2:
	if inside:
		return app.room.world
	if not _area.has_area():
		_area = _usable_area()
	return Rect2(_area)


## The usable part of the mate's screen, asked of the system. Should that screen be gone (a
## monitor unplugged, a laptop undocked), the mate moves to the main screen instead of being
## left on a screen that no longer exists, where nobody could see it or get it back.
func _usable_area() -> Rect2i:
	_read_screens()
	var area := Rect2i()
	if _screen >= 0 and _screen < _usable_rects.size():
		area = _usable_rects[_screen]
	if area.size.x <= 0 or area.size.y <= 0:
		_screen = DisplayServer.get_primary_screen()
		area = _usable_rects[_screen] if _screen >= 0 and _screen < _usable_rects.size() \
				else DisplayServer.screen_get_usable_rect(_screen)
	if not area.has_area():
		# No screen at all: Godot without a display (--headless), which tools/perf/measure_cpu.py
		# uses to measure the app's own work. A pretend screen gives the mates a floor to stand
		# on, away from the pointer (which is then at 0, 0), as on a desktop.
		area = NO_SCREEN_AREA
	return area


## Reads every screen's size and usable area again, if the last reading is over a second old
## (or [param now] is true).
static func _read_screens(now: bool = false) -> void:
	var at := Time.get_ticks_msec()
	if not now and not _screen_rects.is_empty() and at - _screens_read_at < SCREENS_FRESH_MS:
		return
	_screens_read_at = at
	_screen_rects.clear()
	_usable_rects.clear()
	for i in range(DisplayServer.get_screen_count()):
		_screen_rects.append(Rect2i(DisplayServer.screen_get_position(i), DisplayServer.screen_get_size(i)))
		_usable_rects.append(DisplayServer.screen_get_usable_rect(i))


## Tells the brain about the place the mate is in: its edges, where the floor is, and the other
## programs' windows it can perch on (none inside a room, or where they cannot be seen: see [Perches]).
func _update_world() -> void:
	brain.ledges = null if inside else app.perches
	var area := _world()
	brain.left_x = area.position.x
	brain.right_x = area.end.x
	brain.top_y = area.position.y
	# On the desktop, stand a few pixels above the edge of the usable area so the whole
	# shadow is visible, and as far above that as the Settings page raises the floor.
	if inside:
		brain.floor_y = area.end.y
	else:
		brain.floor_y = area.end.y - roundf(0.04 * brain.height) \
				- app.settings.floor_rise(_scaling, area.size.y, brain.height)


## Moves the window so the feet are where the brain says they are ([method _window_rect]). Not
## while the mate is aside for a full-screen game: its window stays out of sight, and is put where
## the mate is as it comes back ([method set_paused]). (Moved meanwhile, the main window, where the
## system does not minimise it, came onto the screen showing nothing and taking clicks.)
func _apply_position() -> void:
	if inside:
		return  # the window stays put, and the mate is drawn where it is (view.origin is zero)
	if paused:
		return
	var pos := _window_rect().position
	if pos != _last_pos:
		window.position = pos
		_last_pos = pos
	view.origin = Vector2(pos)


## Where the window goes for the feet to be where the brain says they are, in screen pixels: the
## stage's size, the feet on [member _feet_y] of it and half way across. The window moves by whole
## pixels, and the feet are drawn on the same whole pixel of it every time (view.whole_pixels), so
## a mate that walks along need not be drawn again.
func _window_rect() -> Rect2i:
	return Rect2i(Vector2i(roundi(brain.foot_x) - int(_stage_w / 2.0), roundi(brain.foot_y) - _feet_y), Vector2i(_stage_w, _stage_h))


## How many pixels make one "point" on [param screen] (see [method Platform.screen_scale]).
static func _screen_scale(screen: int) -> float:
	return Platform.screen_scale(screen)


## The screen holding [param point], or -1 if none does.
static func _screen_at(point: Vector2i) -> int:
	_read_screens()
	for i in range(_screen_rects.size()):
		if _screen_rects[i].has_point(point):
			return i
	return -1


# ---- Frame loop ---------------------------------------------------------------------

func _process(delta: float) -> void:
	if brain == null or paused:
		return
	# Work out which monitor the mate is on, now and then. While it is carried or thrown it can
	# cross from one to another, so more often then. (Inside a room: one window, one screen.)
	_screen_check_in -= delta
	if not inside:
		if brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL:
			_screen_check_in = minf(_screen_check_in, SCREEN_CHECK_MOVING)
		if _screen_check_in <= 0.0:
			_check_screen()

	_update_world()
	if _pressed:
		_follow_pointer()
		_held += delta
		if inside and _pressed and not _dragging and _held >= HOLD_SECONDS:
			# A finger resting on the mate is the right-click of a touch screen.
			_finish_press(false)
			_menu.open()
	brain.update(delta)
	if not _waiting_notes.is_empty() and not view.announcing():
		var note: Array = _waiting_notes.pop_front()
		announce(note[0], note[1])
	_apply_position()
	_remember_body()
	if not inside:
		_update_click_through()
	_redraw_if_changed()
	frame_count += 1


## Moves the window to where the brain says the mate is now, in the same frame, after something
## other than this stage moved it: the mates bumping into each other ([method
## BuddyDesktopApp.bump_mates]), which comes after every stage's own frame. Otherwise the window
## would follow a frame late, and for that frame a mate knocked hard could be drawn partly outside
## its window, with clicks landing where it was. The window only moves when the mate moved by a
## whole pixel, and the part that takes clicks is brought up to date too. Does nothing inside a
## room (the mate is simply drawn where it is) or while paused.
func follow_brain() -> void:
	if brain == null or paused or inside:
		return
	_apply_position()
	_update_click_through(false)
	if _queued_frame == Engine.get_process_frames():
		# Already to be drawn this frame, from the brain as it is by then: the picture kept to
		# compare the next frame with is that one.
		_shown = view.picture()
	else:
		_redraw_if_changed()


## Draws the mate again in this frame if it would now look any different: for a change made after
## its own frame (by [BuddyDesktopApp], as a fishing buddy's catch comes into its hands), which would
## otherwise show a frame late. Inside a room too; not while paused.
func redraw_if_changed() -> void:
	if brain == null or paused:
		return
	if _queued_frame == Engine.get_process_frames():
		_shown = view.picture()  # (to be drawn this frame already, from the brain as it is by then)
	else:
		_redraw_if_changed()


## Looks up which screen the mate is on, that screen's scale and its usable area (the part
## the taskbar or the dock leaves free), and sets the next look for later.
func _check_screen() -> void:
	var moving := brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL
	_screen_check_in = SCREEN_CHECK_MOVING if moving else SCREEN_CHECK_SECONDS
	var probe := Vector2i(int(brain.foot_x), int(brain.foot_y - brain.height * 0.5))
	var found := _screen_at(probe)
	if found >= 0:
		_screen = found
	_area = _usable_area()
	var scale_now := _screen_scale(_screen)
	if not is_equal_approx(scale_now, _scaling):
		_scaling = scale_now
		_apply_layout()


## Asks for the mate to be drawn again if it would look any different from what the window
## shows (see [MatePicture]). Otherwise nothing is drawn, and in Godot's low-processor mode
## nothing is shown again either, so the system has nothing to put on the screen.
func _redraw_if_changed() -> void:
	var next := view.picture()
	if next == null:
		return
	if _shown == null or _shown.looks_different(next):
		view.queue_redraw()
		_shown = next
		_queued_frame = Engine.get_process_frames()
		redraw_count += 1
		if not inside:
			# Only this window is drawn and shown again; the other mates' windows keep what they
			# show. (Inside a room every mate, the room and its menus share the one window.)
			RenderingServer.viewport_set_update_mode(window.get_viewport_rid(), RenderingServer.VIEWPORT_UPDATE_ONCE)


## Makes the mate be drawn again on the next frame, whether or not it changed.
func redraw() -> void:
	_shown = null


## Adds where the body is now to [member _body_trail], and lets go of where it was longer
## ago than [constant TRAIL_MS].
func _remember_body() -> void:
	var now := Time.get_ticks_msec()
	var body := _body_rect()
	_body_trail.append([now, Rect2(body.position + view.origin, body.size)])
	while _body_trail.size() > 1 and now - int(_body_trail[0][0]) > TRAIL_MS:
		_body_trail.pop_front()


## What a click must land in to be meant for the mate, in the window's own pixels: the
## rectangle around the character ([method _body_rect]), and around where it was over the
## last [constant TRAIL_MS]. A mate that dances, walks or falls moves out from under the
## pointer between the two presses of a double-click, and a click aimed at it a moment ago
## would otherwise go to whatever is behind it.
func _hit_rect() -> Rect2:
	var hit := _body_rect()
	for seen: Array in _body_trail:
		var was: Rect2 = seen[1]
		hit = hit.merge(Rect2(was.position - view.origin, was.size))
	return hit.intersection(Rect2(Vector2.ZERO, Vector2(window.size))) if not inside else hit


## The rectangle around the character, in the window's own pixels: where the mate is drawn.
## (Clicks go by [method _hit_rect], which also covers where it just was.)
func _body_rect() -> Rect2:
	var h := brain.height
	var aspect := character.aspect_ratio
	var half_w := (maxf(0.5 * aspect, 0.2 + 0.2 * aspect) + 0.16) * h
	var feet := Vector2(brain.foot_x, brain.foot_y) - view.origin
	var top := feet.y - (brain.body.y + 1.22 + view.hat_room()) * h  # (its hat too)
	return Rect2(feet.x - half_w, top, 2.0 * half_w, feet.y + 0.1 * h - top)


## The rectangle around the character where it is seen: in screen pixels on the desktop, in the
## window's own inside a room. (What shows above its head is not in it: see
## [method body_and_above_on_screen].)
func body_on_screen() -> Rect2i:
	var body := _body_rect()
	body.position += view.origin  # (zero inside a room)
	return Rect2i(body)


## [method body_on_screen] together with what shows above the mate's head, a note or its timer's
## chip ([method MateView.above_head]). [Reminders] holds its own note up clear of all of it, so
## that it covers neither.
func body_and_above_on_screen() -> Rect2i:
	var body := _body_rect()
	var above := view.above_head(Vector2(window.size) if window != null else view.get_viewport_rect().size)
	if above.has_area():
		body = body.merge(above)
	body.position += view.origin  # (zero inside a room)
	return Rect2i(body)


## Where the pointer (or finger) is, in the units the brain works in: screen pixels on the
## desktop, the window's own inside a room.
func _pointer() -> Vector2:
	if inside:
		return window.get_mouse_position()
	return Vector2(pointer_on_screen())


## Where [param event] happened, in the units the brain works in (see [method _pointer]). For a
## click on something that is not the mate (a bush, a catch): the pointer's last known place is
## only looked up once a frame, so while the app rests at a few frames a second it can be well
## behind where the click was.
func _event_point(event: InputEventMouse) -> Vector2:
	if inside:
		return event.position
	return Vector2(window.position) + event.position


## Where the pointer is on the screen ([method pointer_on_screen]; tests put it where they want).
func _screen_pointer(max_age: float) -> Vector2i:
	return pointer_on_screen(max_age)


## Where the pointer is on the screen, in screen pixels. The system is asked at most once a
## frame, for every mate together, and with [param max_age] above 0 not again until that many
## seconds have gone by (on X11 each question is a round trip to the X server).
static func pointer_on_screen(max_age: float = 0.0) -> Vector2i:
	var frame := Engine.get_process_frames()
	var now := Time.get_ticks_msec()
	if frame != _pointer_frame and now - _pointer_msec >= int(max_age * 1000.0):
		_pointer_frame = frame
		_pointer_msec = now
		_pointer_at = DisplayServer.mouse_get_position()
	return _pointer_at


## Keeps clicks on the empty part of the stage (or, in ghost mode, every click) from being
## swallowed: see "Letting clicks through" at the top. Called every frame, with [param fade] true:
## that also fades a mate in ghost mode a step further (so false when called again in the frame).
func _update_click_through(fade: bool = true) -> void:
	var ghost: bool = app.ghost_mode()
	var points := maxf(_scaling, 1.0)
	# On Windows the hole around the pointer must follow it closely (and asking is cheap there).
	# Elsewhere the clickable part does not depend on the pointer, which is only wanted to see
	# whether it is near: while it is not, a look every so often is enough.
	var fresh := _pressed or _pointer_near or Platform.click_through_clips_drawing()
	var pointer := Vector2(_screen_pointer(0.0 if fresh else POINTER_FAR_SECONDS) - window.position)
	var inside_window := Rect2(Vector2.ZERO, Vector2(window.size)).has_point(pointer)
	_pointer_near = Rect2(Vector2.ZERO, Vector2(window.size)).grow(NEAR_POINTS * points).has_point(pointer)
	# In ghost mode the mate fades while the pointer is near, so it is plain the clicks go past it.
	var alpha := GHOST_ALPHA if ghost and _pointer_near else 1.0
	if fade and not is_equal_approx(view.modulate.a, alpha):
		view.modulate.a = move_toward(view.modulate.a, alpha, 0.08)
		redraw()

	var polygon := PackedVector2Array()
	var pass_all := false
	var solid := Rect2i()  # (off Windows: the one rectangle that takes clicks, when it is not the whole window)
	if _pressed:
		pass  # the whole window takes clicks
	elif not app.settings.click_through and not ghost:
		# So does the whole window, but for what lies below the mate's shadow: room only a hat reaches
		# (see "Letting clicks through" at the top).
		var shadow_end := _feet_y + roundi(0.14 * brain.height)
		if shadow_end >= _stage_h:
			pass  # (none: a mate without a hat)
		elif not Platform.click_through_clips_drawing():
			solid = Rect2i(0, 0, window.size.x, shadow_end)
			polygon = rect_polygon(solid)
		elif inside_window and pointer.y >= shadow_end:
			# (Cut off at the end of the shadow, which the pointer is below, so the pointer is still in it.)
			var below := _hole_for(pointer, points, false).intersection(
					Rect2(0.0, shadow_end, window.size.x, window.size.y - shadow_end))
			polygon = keyhole(window.size, Rect2i(Vector2i(below.position.round()), Vector2i(below.size.round())))
	elif not Platform.click_through_clips_drawing():
		if ghost:
			pass_all = true
		else:
			solid = _snapped_body()
			polygon = rect_polygon(solid)
	elif inside_window and (ghost or not _hit_rect().has_point(pointer)):
		var hole := _hole_for(pointer, points, ghost)
		polygon = keyhole(window.size, Rect2i(Vector2i(hole.position.round()), Vector2i(hole.size.round())))

	# A reminder's note keeps its clicks wherever this window lies over it (but not while the mate
	# is being dragged, when the whole window follows the pointer).
	var note := _note_in_window()
	if note.has_area() and not _pressed and not pass_all:
		if not Platform.click_through_clips_drawing():
			polygon = keyhole_in(solid, note) if solid.has_area() else keyhole(window.size, note)
		elif Rect2(note).has_point(pointer):
			var over := _hole_for(pointer, points, true).intersection(Rect2(note))
			polygon = keyhole(window.size, Rect2i(Vector2i(over.position.round()), Vector2i(over.size.round())))

	if pass_all != _applied_pass_all:
		window.mouse_passthrough = pass_all
		_applied_pass_all = pass_all
	if polygon != _applied_polygon:
		window.mouse_passthrough_polygon = polygon
		_applied_polygon = polygon
	# Petting on the desktop: the pointer stroking the mate to and fro. Where the pointer is, is
	# asked of the system every frame while it is near (above), so this works however the system
	# tells windows that the pointer moved: some never tell a window that cannot take the focus.
	if fade:
		if _pointer_near and not ghost and _body_rect().has_point(pointer):
			_feel_strokes(pointer, _buttons_held() == 0)
		elif _stroking:
			_stroke.reset()
			_stroking = false


## Petting by stroking: hands where the pointer is ([param local], in this window's own pixels;
## [param no_buttons] true while no mouse button is held) to the stroke detector in screen pixels,
## so that the mate moving under a still pointer is no movement at all. Anything else (the pointer
## off the mate, a button held, the mate hidden in a game, petting switched off) starts the
## counting again.
func _feel_strokes(local: Vector2, no_buttons: bool) -> void:
	if no_buttons and not _pressed and not brain.hidden and _body_rect().has_point(local) \
			and Features.on("petting", app.settings):
		_stroking = true
		if _stroke.motion(local + view.origin, brain.height, Time.get_ticks_msec()):
			brain.pet()
	elif _stroking:
		_stroke.reset()
		_stroking = false


## The part of this window that a reminder's note lies under or over ([member note_on_screen]), in
## the window's own pixels: no area while no note is up, or it is elsewhere, or inside a room.
func _note_in_window() -> Rect2i:
	if inside or window == null or not note_on_screen.has_area():
		return Rect2i()
	return Rect2i(note_on_screen.position - window.position, note_on_screen.size).intersection(Rect2i(Vector2i.ZERO, window.size))


## The part of the window that takes clicks ([method _hit_rect]), snapped to a coarse grid so
## small movements do not make a new shape every frame.
func _snapped_body() -> Rect2i:
	var body := _hit_rect()
	var grid := maxi(4, int(brain.height * 0.06))
	var x0 := floori(body.position.x / grid) * grid
	var y0 := floori(body.position.y / grid) * grid
	return Rect2i(x0, y0, ceili(body.end.x / grid) * grid - x0, ceili(body.end.y / grid) * grid - y0)


## The four corners of [param rect], as a polygon.
static func rect_polygon(rect: Rect2i) -> PackedVector2Array:
	return PackedVector2Array([
		Vector2(rect.position.x, rect.position.y), Vector2(rect.end.x, rect.position.y),
		Vector2(rect.end.x, rect.end.y), Vector2(rect.position.x, rect.end.y),
	])


## On Windows: the hole round [param pointer] (in a mate's window's pixels) for clicks to fall
## through, [param side] pixels across on an 8-pixel grid; cut back to keep clear of
## [param drawn] (boxes round what else the window draws: a catch the mate holds up), and none at
## all while the pointer is over one of those.
static func hole_round(pointer: Vector2, side: int, drawn: Array) -> Rect2:
	var grid := 8
	@warning_ignore("integer_division")
	var corner := Vector2i(roundi(pointer.x - side / 2.0) / grid * grid, roundi(pointer.y - side / 2.0) / grid * grid)
	var hole := Rect2(Vector2(corner), Vector2(side, side))
	for box: Rect2 in drawn:
		if box.has_point(pointer):
			return Rect2()
		hole = FishingView.hole_beside(hole, box, pointer)
	return hole


# On Windows: the hole round [param pointer] in this window (see hole_round), clear of a catch the
# mate holds up, unless every click goes through ([param ghost]); [param points] is the screen's scale.
func _hole_for(pointer: Vector2, points: float, ghost: bool) -> Rect2:
	return hole_round(pointer, roundi(HOLE_POINTS * points), [] if ghost else _held_up_boxes())


# Where a catch the mate holds up is drawn (see FishingView.catch_drawn), in this window's pixels,
# with room for where it moves to in this frame (the app moves it after the mate's own frame):
# none while it holds none.
func _held_up_boxes() -> Array:
	var boxes := []
	if view.fishing != null and view.fishing.carrying != null:
		var room := 0.05 * view.fishing.brain.height
		for box: Rect2 in FishingView.catch_drawn(view.fishing.carrying):
			boxes.append(Rect2(box.position - Vector2(window.position), box.size).grow(room))
	return boxes


## A window of [param size] with a square hole [param hole] in it, as one polygon (a "keyhole":
## the outline, a cut in from the left edge, round the hole, and back out along the cut). Windows
## fills polygons by the even-odd rule, so the hole is left out. The hole is kept a pixel inside
## the window; one with nothing left inside it gives an empty polygon (all of the window).
static func keyhole(size: Vector2i, hole: Rect2i) -> PackedVector2Array:
	var inner := hole.intersection(Rect2i(1, 1, size.x - 2, size.y - 2))
	if inner.size.x <= 0 or inner.size.y <= 0:
		return PackedVector2Array()
	var x0 := float(inner.position.x)
	var y0 := float(inner.position.y)
	var x1 := float(inner.end.x)
	var y1 := float(inner.end.y)
	return PackedVector2Array([
		Vector2(0, 0), Vector2(size.x, 0), Vector2(size.x, size.y), Vector2(0, size.y),
		Vector2(0, y0), Vector2(x0, y0), Vector2(x0, y1), Vector2(x1, y1), Vector2(x1, y0), Vector2(x0, y0),
		Vector2(0, y0),
	])


## The rectangle [param rect] with a hole [param hole] in it, as one polygon, made as
## [method keyhole] is: for a part that takes clicks which a reminder's note must be left out of.
## The hole is kept a pixel inside the rectangle; one that leaves nothing inside it gives the
## rectangle whole.
static func keyhole_in(rect: Rect2i, hole: Rect2i) -> PackedVector2Array:
	var inner := hole.intersection(rect.grow(-1))
	if inner.size.x <= 0 or inner.size.y <= 0:
		return rect_polygon(rect)
	var left := float(rect.position.x)
	var x0 := float(inner.position.x)
	var y0 := float(inner.position.y)
	var x1 := float(inner.end.x)
	var y1 := float(inner.end.y)
	return PackedVector2Array([
		Vector2(left, rect.position.y), Vector2(rect.end.x, rect.position.y), Vector2(rect.end.x, rect.end.y), Vector2(left, rect.end.y),
		Vector2(left, y0), Vector2(x0, y0), Vector2(x0, y1), Vector2(x1, y1), Vector2(x1, y0), Vector2(x0, y0),
		Vector2(left, y0),
	])


## Hides the mate and stops it (true), or brings it back (false): where it was, or where it was put
## meanwhile (called back, say). Used while a full-screen game or video is in front on its screen.
## Brought back, it has the other programs' windows looked at again before its next frame, for the
## mates to perch on ([Perches]).
func set_paused(on: bool) -> void:
	if on == paused or inside:
		return
	paused = on
	view.visible = not on
	if window != app.get_window():
		window.visible = not on
	elif on:
		# Godot cannot hide the app's main window, so the mate living in it steps off the screen
		# instead: minimised, or where the system will not minimise it (a window the window
		# manager does not look after, on X11), made a pixel small, out of sight and not on top.
		window.always_on_top = false
		window.mode = Window.MODE_MINIMIZED
		if window.mode != Window.MODE_MINIMIZED:
			window.size = Vector2i.ONE
			window.position = Vector2i(-20000, -20000)
	else:
		window.mode = Window.MODE_WINDOWED
	if not on:
		window.always_on_top = app.settings.always_on_top
		_last_pos = Vector2i(-1000000, -1000000)
		_apply_layout()
		_apply_position()
		redraw()
		if app.perches != null:
			# (Before its next frame: the windows last seen may have had the game in front of them.)
			app.perches.refresh_now()
	Log.info("%s is %s (window mode %d)" % [name, "resting until the full-screen window closes" if on else "back", window.mode])


## How busy the mate is, for the frame-rate governor ([method BuddyDesktopApp.choose_frame_rate]):
## 2 when it moves (walking, dancing, carried, falling, sparkling, bouncing on a trampoline, a toy
## springing up or folding away, a stick poking it, or pointed at, or its hat still settling on its
## head after it stopped: [HatSway]), 1 when it rests (standing,
## sitting, or fishing while it waits for a bite), 0 asleep, in bed or not (the slow "Z"s floating
## up do not wake the governor), and -1 while paused.
func activity() -> int:
	if paused:
		return -1
	if brain == null:
		return 1
	if _pressed or _pointer_near or brain.particles.any_quick() or view.announcing() or brain.energy > 0.02 \
			or brain.toy_busy() or view.hat_swaying():
		return 2
	if brain.perched() and app.perches != null and app.perches.is_moving(brain.ledge_id()):
		return 2  # (riding along on a window being moved: every frame, to keep up with it)
	match brain.state:
		MateBrain.State.SLEEP:
			return 0
		MateBrain.State.IDLE, MateBrain.State.SIT:
			return 1
		MateBrain.State.FISH:
			# Waiting for a bite is resting; casting, a bite and reeling in are not.
			return 2 if brain.fishing_busy else 1
	return 2


## The screen the mate is on.
func screen() -> int:
	return _screen


## The mate's window, on the screen, in screen pixels: where it goes for the mate's feet to be where
## the brain says ([method _window_rect]), which is where it is by the next frame at the latest. (Just
## after the mate is made another size, or puts on a hat, or becomes another buddy, its window has its
## new size but has yet to move to keep the feet where they were; the settings are saved then, and
## the app asks at once which mates are in a full-screen game's way.) While the mate is aside for a
## full-screen game ([method set_paused]), it is where its window will be when it comes back, not
## where it is: the main window, which cannot be hidden, may be moved off the screen meanwhile, and
## while it is aside the mate may be called back or made another size, or another mate may take its
## place in the main window ([method take_over_from]). Inside a room, the room's window. (With every
## change to the settings, and when the mates are called back, the app asks again which mates are in
## a game's way: see [method BuddyDesktopApp._apply_fullscreen].)
func screen_rect() -> Rect2i:
	if brain != null and not inside:
		return _window_rect()
	return Rect2i(window.position, window.size)


# ---- Mouse --------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if brain == null:
		return
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		# In a room the window is shared, so a press is only this mate's if it lands on it.
		# (A release always is, to finish a press or a drag that started here.)
		if inside and button.pressed and not _hit_rect().has_point(button.position):
			return
		if inside and not button.pressed and not _pressed:
			return
		if brain.hidden and button.button_index == MOUSE_BUTTON_LEFT:
			# Behind a bush in hide and seek: a click here is on the bush. (Inside a room the
			# bushes take their own clicks.)
			if not inside and button.pressed:
				app.click_game_at(_event_point(button))
				window.set_input_as_handled()
			return
		if button.button_index == MOUSE_BUTTON_LEFT and button.pressed and not _pressed:
			# A boot or a coin fished out, lying in front of the mate: the click is on it, whichever
			# window the system put on top. (Inside a room the catches are drawn behind the mates, so
			# there a press on the mate's body, the box catches come to rest against, is the mate's.)
			var caught := app.catch_at(_event_point(button))
			if caught != null and not (inside and FishingCatch.mate_box(brain).has_point(_event_point(button))):
				app.click_catch(caught, _event_point(button))
				window.set_input_as_handled()
				return
		if button.button_index == MOUSE_BUTTON_LEFT:
			_stroke.reset()
			if button.pressed:
				if button.double_click or _second_press(_pointer(), Time.get_ticks_msec()):
					_last_press_ms = -1000000  # (a third press starts a new double-click)
					_finish_press(false)
					toggle_dance()
				else:
					var at := _pointer()
					_pressed = true
					_dragging = false
					_released_frames = 0
					_held = 0.0
					_press_at = at
					_grab = Vector2(at.x - brain.foot_x, at.y - brain.foot_y)
			else:
				_finish_press(true)
			window.set_input_as_handled()
		elif button.button_index == MOUSE_BUTTON_RIGHT and button.pressed:
			_menu.open()
			window.set_input_as_handled()
		elif button.button_index == MOUSE_BUTTON_MIDDLE and button.pressed and not _pressed and not brain.hidden \
				and _hit_rect().has_point(button.position):
			# A treat, where the build and the player have them.
			if Features.on("feeding", app.settings):
				brain.feed()
				window.set_input_as_handled()
		elif (button.button_index == MOUSE_BUTTON_WHEEL_UP or button.button_index == MOUSE_BUTTON_WHEEL_DOWN) \
				and button.pressed and not _pressed and not brain.hidden and _body_rect().has_point(button.position):
			# Rolling the wheel over the mate pets it, like stroking it.
			if Features.on("petting", app.settings):
				if _stroke.wheel(Time.get_ticks_msec()):
					brain.pet()
				window.set_input_as_handled()
	elif event is InputEventPanGesture and not _pressed and not brain.hidden \
			and _body_rect().has_point((event as InputEventPanGesture).position):
		# A Mac's touchpad or Magic Mouse scrolls by pan gestures, not turns of a wheel.
		if Features.on("petting", app.settings):
			if _stroke.pan(Time.get_ticks_msec()):
				brain.pet()
			window.set_input_as_handled()
	elif event is InputEventMouseMotion and not _pressed:
		# The eyes follow the pointer while it is over the stage.
		var motion := event as InputEventMouseMotion
		var local := motion.position
		var h := brain.height
		var feet := Vector2(brain.foot_x, brain.foot_y) - view.origin
		brain.set_hover(true, (local.x - feet.x) / (0.5 * h), (feet.y - 0.72 * h - local.y) / (0.5 * h))
		# Inside a room, stroking the mate to and fro pets it. The window is the room, which stays
		# put, so where the pointer is in it is where it is on the screen. Only with no button held:
		# a finger or a held button dragging something over the mate is not stroking it. (On the
		# desktop the pointer is watched instead: see _feel_strokes.)
		if inside:
			_feel_strokes(local, motion.button_mask == 0)


## True if a left press at [param at] (in [method _pointer]'s units) at [param now_ms]
## makes a double-click with the press before it (see [constant DOUBLE_CLICK_MS]). Remembers
## this press for the next one.
func _second_press(at: Vector2, now_ms: int) -> bool:
	var slop := DOUBLE_CLICK_POINTS * maxf(_scaling, 1.0)
	var double := now_ms - _last_press_ms <= DOUBLE_CLICK_MS and at.distance_to(_last_press_at) <= slop
	_last_press_ms = now_ms
	_last_press_at = at
	return double


## While the button is held: start a drag once the pointer has moved far enough, and carry
## the mate along with it.
func _follow_pointer() -> void:
	var at := _pointer()
	var slack := TOUCH_THRESHOLD if inside else DRAG_THRESHOLD
	if not _dragging and (absf(at.x - _press_at.x) > slack or absf(at.y - _press_at.y) > slack):
		_dragging = true
		brain.begin_drag()
	if _dragging:
		brain.drag_to(at.x - _grab.x, at.y - _grab.y)
	# If the release happened somewhere the window never heard about it, let go anyway. A
	# few frames' grace leaves time for the normal release event to arrive first.
	if (_buttons_held() & MOUSE_BUTTON_MASK_LEFT) == 0:
		_released_frames += 1
		if _released_frames >= 3:
			_finish_press(false)
	else:
		_released_frames = 0


## The mouse buttons held down now, as a [enum MouseButtonMask]: asked of the system on the
## desktop, where the button may be let go of outside the window.
func _buttons_held() -> int:
	return Input.get_mouse_button_mask() if inside else DisplayServer.mouse_get_button_state()


func _finish_press(clicked: bool) -> void:
	if not _pressed:
		return
	_pressed = false
	if _dragging:
		_dragging = false
		if not inside:
			# It may have been carried onto another screen since the screen was last looked up
			# (that is only every so often): look again before it lands, or it would land on the
			# edge of the screen it was picked up on.
			_check_screen()
			_update_world()
			if app.perches != null:
				app.perches.refresh_now()  # (it lands on the windows where they are now)
		brain.end_drag()
	elif clicked:
		# (Where it was poked, from its left edge to its right, -1 to 1: it leans away from that.)
		brain.poke((_press_at.x - brain.foot_x) / maxf(1.0, 0.5 * brain.height))
		if reminding():
			# A click says "seen it": the reminder note goes.
			view.dismiss_note()
			_reminder_until = 0
		if app.timers != null:
			app.timers.answer(brain)  # (a timer that rings stops; after a focus session's break, focus starts)


func _on_mouse_exited() -> void:
	_stroke.reset()
	if brain != null:
		brain.set_hover(false)


# ---- Commands (from the menu) --------------------------------------------------------

## Opens this mate's menu where the mouse is. [param from_tray] is true when the tray icon
## asked: the menu then starts with "Call the mates back".
func open_menu(from_tray: bool = false) -> void:
	_menu.open(from_tray)


## Shows a note above the mate for a few seconds, with a burst of confetti. While a break
## reminder is showing, the note waits until the reminder has gone, so that it does not take the
## reminder's place before it has been read (the dance a reminder starts can win an achievement).
func announce(title: String, text: String) -> void:
	if reminding():
		_waiting_notes.append([title, text])
		return
	_reminder_until = 0  # (any reminder has gone, and this note is not one)
	view.announce(title, text)
	brain.celebrate()


## Shows a note as [method announce] does, but only once the note showing now, and any waiting
## before this one, have gone.
func announce_after(title: String, text: String) -> void:
	_waiting_notes.append([title, text])


## A break reminder ([BreakReminders]): the mate does [param act] to catch the eye (see
## [method MateBrain.remind]) and shows [param title] and [param text] above its head for
## [param seconds], or until it is clicked.
func remind_break(title: String, text: String, act: String, seconds: float) -> void:
	view.announce(title, text, seconds)
	# (Before the mate moves: anything that comes of its moving, an achievement's note, waits.)
	_reminder_until = Time.get_ticks_msec() + int(seconds * 1000.0)
	_ringing = false
	brain.remind(act)


## A timer ringing, or a focus session calling ([Timers]): shown as a break reminder is (see
## [method remind_break]), and like one it keeps other notes waiting and goes with a click; but its
## menu offers the timer's answers, not a later reminder (see [method ringing]).
func ring(title: String, text: String, act: String, seconds: float) -> void:
	remind_break(title, text, act, seconds)
	_ringing = true


## True while a break reminder, or a timer's ring ([method ring]), is showing above the mate.
## (Its menu then offers to remind again in a few minutes, or the timer's answers.)
func reminding() -> bool:
	return _reminder_until > Time.get_ticks_msec() and view.announcing()


## True while what [method reminding] says is showing is a timer's ring or call ([method ring]).
func ringing() -> bool:
	return _ringing and reminding()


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
	Log.info("The mate is now %s" % character.id)


## Reads this mate's character again after the character folders were rescanned.
func reload_character() -> void:
	character = app.library.load_character(settings.character)
	_apply_character()


## Changes this mate's size (1 = 100%) and remembers it.
func set_scale(scale: float) -> void:
	settings.scale = scale
	_apply_layout()
	app.settings.save()


## Puts [param hat] on this mate ([constant HatArt.HATS], "" for none) and remembers it.
func set_hat(hat: String) -> void:
	settings.hat = hat if HatArt.is_known(hat) else ""
	apply_look()
	app.settings.save()
	Log.info("The mate's hat is now %s" % (settings.hat if settings.hat != "" else "none"))


## Shows this mate in the colour variant [param colour] ([constant ColourVariants.VARIANTS], "" for
## its own colours) and remembers it.
func set_colour(colour: String) -> void:
	settings.colour = colour if ColourVariants.is_known(colour) else ""
	apply_look()
	app.settings.save()
	Log.info("The mate's colours are now %s" % (settings.colour if settings.colour != "" else "its own"))


## Makes this stage show the mate from [param other] instead of its own: its settings,
## character and brain, exactly where it is, and the note above it (a timer's ring, a break
## reminder) with the notes waiting to be shown after it. Used when the mate in the app's main
## window is removed, because that window cannot be closed while the app runs.
func take_over_from(other: MateStage) -> void:
	settings = other.settings
	character = other.character
	brain = other.brain
	view.brain = brain
	view.copy_note_from(other.view)
	_reminder_until = other._reminder_until
	_ringing = other._ringing
	_waiting_notes = other._waiting_notes.duplicate()
	_screen = other._screen
	_scaling = other._scaling
	_pressed = false
	_dragging = false
	_last_pos = Vector2i(-1000000, -1000000)
	_applied_polygon = PackedVector2Array([Vector2.ONE])  # forces the clickable area to be set again
	_area = Rect2i()  # looked up again
	_apply_character()
	_apply_position()
