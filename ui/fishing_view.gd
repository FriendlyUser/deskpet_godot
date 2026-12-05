class_name FishingView
extends Node
## Shows the fishing going on ([Fishing]) and what has been fished out ([FishingCatch]), and takes
## the player's clicks on the catches.
##
## [b]On the desktop[/b] each pond has a see-through window of its own beside its buddy's window,
## never over it: the pond, its ripples, and the parts of the rod, the line and the float that
## reach past the buddy's window are drawn there, while the buddy's own window ([MateView]) draws
## the parts inside it. The two windows meet without overlapping, so nothing is drawn twice, and
## which one the system puts on top never matters. A pond's window takes no clicks: they go to
## whatever is behind it. Each catch lying about has a small window of its own, of one size, that
## goes where it goes; it takes clicks on the catch only, and none at all with "Let every click
## through" on. A catch in a buddy's hands, as it fetches it, is drawn by the buddy's own view
## ([MateView]), in front of the buddy: its own window hides meanwhile. (Held over the pond, it is
## drawn in the pond's window too, at the same place, as the rod is.) (On Windows, where a window's clickable part is also all of it that is drawn, a
## click goes through a small hole round the pointer, as for the mates, but only where nothing is
## drawn: over the pond, the rod and the float, or a catch, the window takes it.)
##
## [b]Inside a room[/b] (a phone, the web, [code]--inside[/code]) there are no other windows: the
## ponds and the catches are drawn on a layer of the room, above its backdrop and below the mates
## (the mates draw their own rods), and clicks on the catches come to that layer.
##
## [b]Resting.[/b] A pond's window is drawn again only when its [member Fishing.serial] changes (a
## few times a second while the buddy waits for a bite), and a catch's only while it moves.
##
## [b]Out of the way.[/b] Its windows are on top of other windows as the mates' are (Always on top),
## and go out of sight where a full-screen game or video covers the screen ([method set_covered]),
## as the mates do.

## The app (for the fishing, the catches and the windows' settings).
var app: BuddyDesktopApp
## True when everything is drawn on a layer of the room, not in windows of its own.
var inside := false
## Times anything was drawn (for tests).
var draws := 0

# On the desktop: a window for each pond (by its Fishing) and for each catch (by its FishingCatch).
var _ponds := {}
var _catches := {}
# Inside a room: the layer everything is drawn on, and what it last drew (serials).
var _layer: Layer
var _layer_key := PackedInt64Array()
# Where full-screen games are (see set_covered).
var _covered: Array[Rect2i] = []
# "Let every click through" as it was last frame.
var _ghost := false

## While a catch moves, its clickable outline is set again only every this many frames (changing a
## window's shape costs the system far more than moving it).
const SHAPE_EVERY := 6


## A pond's canvas, in the pond's own window.
class PondCanvas:
	extends Node2D
	var view: FishingView
	var fishing: Fishing
	var shown := -1
	var rod := PackedInt32Array()  # where the rod was when last drawn (see FishingView._rod_look)
	var held := -1  # the serial of the catch its buddy holds over the pond, when last drawn (-1: none)

	func _draw() -> void:
		var offset := Vector2(get_window().position)
		FishingArt.draw_pond(self, fishing, offset)
		var stage := view.app.stage_of(fishing.brain)
		if fishing.holding() and stage != null:
			var h := fishing.brain.height
			var feet := Vector2(fishing.brain.foot_x, fishing.brain.foot_y).round() - offset
			var rod := FishingRod.pose(fishing.brain, stage.character, feet, h, fishing.rod_angle, fishing.rod_bend, stage.view.colour)
			FishingArt.draw_gear(self, fishing, rod, offset)
		if held >= 0 and fishing.carrying != null:
			# (Over the pond, a catch its buddy holds is drawn here too, at exactly the same place as
			# in the buddy's own window: whichever window is on top, the pond never hides it.)
			FishingArt.draw_catch(self, fishing.carrying, offset)
		view.draws += 1


## A catch's canvas, in the catch's own window.
class CatchCanvas:
	extends Node2D
	var view: FishingView
	var caught: FishingCatch
	var shown := -1
	var shaped := -1000  # the catch's serial when its clickable outline was last set

	func _draw() -> void:
		FishingArt.draw_catch(self, caught, Vector2(get_window().position))
		view.draws += 1

	func _unhandled_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed \
				and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			# (This catch, or one lying under it; never a coin already being picked up.)
			var at := Vector2(get_window().position) + (event as InputEventMouseButton).position
			var target := view.app.catch_at(at)
			if target != null:
				view.app.click_catch(target, at)
				get_window().set_input_as_handled()


## Inside a room: the layer the ponds and the catches are drawn on.
class Layer:
	extends Node2D
	var view: FishingView

	func _draw() -> void:
		for fishing in view.app.fishing:
			FishingArt.draw_pond(self, fishing, Vector2.ZERO)
		for caught in view.app.catches:
			if not caught.carried:  # (one in a buddy's hands is drawn by the buddy, in front of it)
				FishingArt.draw_catch(self, caught, Vector2.ZERO)
		view.draws += 1

	func _unhandled_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed \
				and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			var at := (event as InputEventMouseButton).position
			var target := view.app.catch_at(at)
			if target != null:
				view.app.click_catch(target, at)
				get_viewport().set_input_as_handled()


## Sets the view up in [param owner_app]: a layer of the room, or windows as they are needed.
func setup(owner_app: BuddyDesktopApp) -> void:
	app = owner_app
	inside = app.room != null
	if inside:
		_layer = Layer.new()
		_layer.view = self
		app.room.add_child(_layer)


## Brings what is shown up to date: called every frame while anything is fishing or lies about.
## Draws again only what changed.
func refresh() -> void:
	if inside:
		var key := PackedInt64Array()
		for fishing in app.fishing:
			key.append(fishing.serial)
		for caught in app.catches:
			if not caught.carried:  # (one in a buddy's hands is drawn by the buddy, not the layer)
				key.append(caught.serial)
		if key != _layer_key:
			_layer_key = key
			_layer.queue_redraw()
		return
	_refresh_ponds()
	_refresh_catches()


## On the desktop: hides the windows in [param areas] (where full-screen games or videos are, see
## [method BuddyDesktopApp._apply_fullscreen]), and shows them again once they are clear.
func set_covered(areas: Array[Rect2i]) -> void:
	_covered = areas
	for window: Window in _ponds.values() + _catches.values():
		_show_unless_covered(window)


## On the desktop: keeps the windows above other windows, or not (Always on top).
func set_on_top(on: bool) -> void:
	for window: Window in _ponds.values() + _catches.values():
		if window.always_on_top != on:
			window.always_on_top = on


## Takes every window (or the layer) away.
func close() -> void:
	for window: Window in _ponds.values():
		window.queue_free()
	_ponds.clear()
	for window: Window in _catches.values():
		window.queue_free()
	_catches.clear()
	if _layer != null:
		_layer.queue_free()
		_layer = null


func _refresh_ponds() -> void:
	for fishing: Fishing in _ponds.keys():
		if not app.fishing.has(fishing):
			(_ponds[fishing] as Window).queue_free()
			_ponds.erase(fishing)
	for fishing in app.fishing:
		if fishing.phase == Fishing.Phase.WALKING or fishing.pond.size.x <= 0.0:
			continue
		var window: Window = _ponds.get(fishing)
		if window == null:
			window = _new_window()
			var canvas := PondCanvas.new()
			canvas.view = self
			canvas.fishing = fishing
			window.add_child(canvas)
			_ponds[fishing] = window
			if not Platform.click_through_clips_drawing():
				window.mouse_passthrough = true
		var canvas: PondCanvas = window.get_child(0)
		var frame := pond_frame(fishing)
		if Rect2i(window.position, window.size) != frame:
			window.position = frame.position
			window.size = frame.size
			canvas.shown = -1
			_show_unless_covered(window)
		var rod := _rod_look(fishing)
		var held := fishing.carrying.serial if _held_over_pond(fishing, frame) else -1
		if (canvas.shown != fishing.serial or canvas.rod != rod or canvas.held != held) and window.visible:
			canvas.shown = fishing.serial
			canvas.rod = rod
			canvas.held = held
			_redraw(window)
		if Platform.click_through_clips_drawing():
			_let_clicks_through(window, _pond_drawn.bind(fishing))


# True while the buddy of [param fishing] holds its catch where the pond's window, at
# [param frame], is (see PondCanvas).
func _held_over_pond(fishing: Fishing, frame: Rect2i) -> bool:
	var held := fishing.carrying
	return held != null and held.carried and held.picked < 0.0 and Rect2(frame).intersects(Rect2(catch_frame(held)))


func _refresh_catches() -> void:
	for caught: FishingCatch in _catches.keys():
		if not app.catches.has(caught):
			(_catches[caught] as Window).queue_free()
			_catches.erase(caught)
	var ghost := app.ghost_mode()
	var reshape := ghost != _ghost
	_ghost = ghost
	for caught in app.catches:
		var window: Window = _catches.get(caught)
		if window == null:
			window = _new_window()
			var canvas := CatchCanvas.new()
			canvas.view = self
			canvas.caught = caught
			window.add_child(canvas)
			_catches[caught] = window
		var canvas: CatchCanvas = window.get_child(0)
		if caught.carried:
			# (In a buddy's hands: the buddy's own view draws it, in front of the buddy.)
			if window.visible:
				window.visible = false
			continue
		if Platform.click_through_clips_drawing():
			_let_clicks_through(window, catch_drawn.bind(caught))
		if canvas.shown == caught.serial and not reshape:
			continue
		var frame := catch_frame(caught)
		if window.size != frame.size:
			window.size = frame.size
		if window.position != frame.position:
			window.position = frame.position
			_show_unless_covered(window)
		elif not window.visible:
			_show_unless_covered(window)  # (let go of by its buddy: shown again where it is)
		if not Platform.click_through_clips_drawing():
			_set_clickable(window, canvas, frame, ghost, reshape)
		if canvas.shown != caught.serial:
			canvas.shown = caught.serial
			_redraw(window)


# Off Windows: only the catch itself takes clicks, and none at all with "Let every click through"
# on. While it moves, its outline is set only every SHAPE_EVERY frames.
func _set_clickable(window: Window, canvas: CatchCanvas, frame: Rect2i, ghost: bool, now: bool) -> void:
	if window.mouse_passthrough != ghost:
		window.mouse_passthrough = ghost
	var caught := canvas.caught
	if ghost or (not now and not caught.asleep and caught.serial - canvas.shaped < SHAPE_EVERY):
		return
	canvas.shaped = caught.serial
	var outline := caught.corners_now()
	for i in range(outline.size()):
		outline[i] -= Vector2(frame.position)
	window.mouse_passthrough_polygon = outline


# Where the rod's butt and tip are now, to half a pixel. The pond's window draws its outer part, so
# it is drawn again whenever the buddy's body moves it (a hop, a wobble), as the buddy's own is.
func _rod_look(fishing: Fishing) -> PackedInt32Array:
	var stage := app.stage_of(fishing.brain)
	if stage == null or not fishing.holding():
		return PackedInt32Array()
	var b := fishing.brain
	var feet := Vector2(b.foot_x, b.foot_y).round()
	var rod := FishingRod.pose(b, stage.character, feet, b.height, fishing.rod_angle, fishing.rod_bend)
	var butt := rod.points[0]
	var tip := rod.tip()
	return PackedInt32Array([roundi(butt.x * 2.0), roundi(butt.y * 2.0), roundi(tip.x * 2.0), roundi(tip.y * 2.0)])


## Where a pond's window goes, in screen pixels: from the edge of its buddy's window (on the pond's
## side) to just past the pond, and from above the rod's tip down to just under the pond. Once the
## rod is not drawn (the buddy carried off as the pond dries up), or the buddy's window reaches into
## the pond, round the pond alone, where it stays.
func pond_frame(fishing: Fishing) -> Rect2i:
	var b := fishing.brain
	var h := b.height
	var stage := app.stage_of(b)
	var mate := stage.screen_rect() if stage != null else Rect2i(roundi(b.foot_x - h), roundi(b.foot_y - 1.81 * h), roundi(2.0 * h), roundi(1.95 * h))
	var pond := fishing.pond.grow_individual(0.15 * h, 0.1 * h, 0.15 * h, 0.06 * h)
	if not fishing.holding() or Rect2(mate).intersects(fishing.pond):
		return Rect2i(Vector2i(pond.position.floor()), Vector2i(pond.size.ceil()))
	var top := mini(mate.position.y, floori(b.foot_y - 1.75 * h))
	var bottom := maxi(mate.end.y, ceili(fishing.pond.end.y + 0.06 * h))
	var left: int
	var right: int
	if fishing.side > 0:
		left = mate.end.x
		right = ceili(fishing.pond.end.x + 0.15 * h)
	else:
		left = floori(fishing.pond.position.x - 0.15 * h)
		right = mate.position.x
	return Rect2i(left, top, maxi(right - left, 1), maxi(bottom - top, 1))


## Where a catch's window goes, in screen pixels: a square round it, of one size all its life,
## with room for its shadow while it lies on the floor (one high in the air has none in sight), and
## for a coin's sparkles as it is picked up.
static func catch_frame(caught: FishingCatch) -> Rect2i:
	var half := ceili(caught.reach() * (2.4 if caught.kind == FishingCatch.Kind.COIN else 1.35) + 2.0)
	var at := Vector2i(caught.pos.round())
	return Rect2i(at - Vector2i(half, half), Vector2i(2 * half, 2 * half))


## On Windows: a small hole round the pointer while it is over [param window] but not over what is
## drawn there ([param drawn_of] gives it, only then: boxes in screen pixels, snug round each part),
## for clicks to fall through (see the top); with "Let every click through" on, wherever the pointer
## is. None once the pointer has left it. As for the mates, the hole is HOLE_POINTS across on the
## screen's scale, and moves in steps of 8 pixels; but it is cut back to keep clear of every box it
## would reach, so it never takes a bite out of the pond, the rod or a catch.
func _let_clicks_through(window: Window, drawn_of: Callable) -> void:
	var on_screen := Vector2(MateStage.pointer_on_screen(0.0))
	var pointer := on_screen - Vector2(window.position)
	var polygon := PackedVector2Array()
	if Rect2(Vector2.ZERO, Vector2(window.size)).has_point(pointer):
		var drawn: Array[Rect2] = drawn_of.call()
		if _ghost or not drawn.any(func(box: Rect2) -> bool: return box.has_point(on_screen)):
			var side := roundi(MateStage.HOLE_POINTS * maxf(Platform.screen_scale(window.current_screen), 1.0))
			var grid := 8
			@warning_ignore("integer_division")
			var corner := Vector2i(roundi(pointer.x - side / 2.0) / grid * grid, roundi(pointer.y - side / 2.0) / grid * grid)
			var hole := Rect2(Vector2(corner), Vector2(side, side))
			if not _ghost:
				for box in drawn:
					hole = hole_beside(hole, Rect2(box.position - Vector2(window.position), box.size), pointer)
			var from := Vector2i(hole.position.ceil())
			polygon = MateStage.keyhole(window.size, Rect2i(from, Vector2i(hole.end.floor()) - from))
	if polygon != window.mouse_passthrough_polygon:
		window.mouse_passthrough_polygon = polygon


## The part of [param hole] on [param pointer]'s side of [param box] (the pointer being outside
## the box), the biggest there is when the pointer is off one of its corners; [param hole] as it is
## if the two do not meet, and nothing if the pointer is in the box.
static func hole_beside(hole: Rect2, box: Rect2, pointer: Vector2) -> Rect2:
	if not hole.intersects(box):
		return hole
	var sides: Array[Rect2] = []
	if pointer.x < box.position.x:
		sides.append(Rect2(hole.position, Vector2(box.position.x - hole.position.x, hole.size.y)))
	if pointer.x >= box.end.x:
		sides.append(Rect2(Vector2(box.end.x, hole.position.y), Vector2(hole.end.x - box.end.x, hole.size.y)))
	if pointer.y < box.position.y:
		sides.append(Rect2(hole.position, Vector2(hole.size.x, box.position.y - hole.position.y)))
	if pointer.y >= box.end.y:
		sides.append(Rect2(Vector2(hole.position.x, box.end.y), Vector2(hole.size.x, hole.end.y - box.end.y)))
	var best := Rect2()
	for part in sides:
		if part.get_area() > best.get_area():
			best = part
	return best


# What is drawn in a pond's window, in screen pixels, as boxes snug round each part: the pond, and
# while the buddy holds its rod, the rod and the line (in short pieces, so that the space between
# them stays free), the float and what it has hooked. (Splashes and drops are left out: they are
# gone in a moment.)
func _pond_drawn(fishing: Fishing) -> Array[Rect2]:
	var boxes: Array[Rect2] = [fishing.pond]
	if _held_over_pond(fishing, pond_frame(fishing)):
		boxes.append_array(catch_drawn(fishing.carrying))
	var b := fishing.brain
	var stage := app.stage_of(b)
	if stage == null or not fishing.holding():
		return boxes
	var h := b.height
	var rod := FishingRod.pose(b, stage.character, Vector2(b.foot_x, b.foot_y), h, fishing.rod_angle, fishing.rod_bend)
	_boxes_along(boxes, rod.points, 0.7 * rod.width.x + 2.0)
	if not rod.held:
		_boxes_along(boxes, PackedVector2Array([rod.stick_from, rod.stick_to]), 0.05 * h)
	var tip := rod.tip()
	var end := fishing.hook_at if fishing.hooked >= 0 else fishing.float_at
	var sag := 0.0
	if fishing.hooked < 0 and fishing.cast_out and not fishing.taut:
		sag = minf(0.12 * h, 0.25 * tip.distance_to(end))  # (slack, as FishingArt draws it)
	var line := PackedVector2Array()
	for i in range(9):
		line.append(tip.lerp(end, i / 8.0) + Vector2(0.0, sag * sin(PI * i / 8.0)))
	_boxes_along(boxes, line, 0.006 * h + 2.0)
	if fishing.hooked >= 0:
		var size := FishingCatch.BOOT_SIZE * h
		boxes.append(Rect2(end + Vector2(-size, -0.3 * size), Vector2(2.0 * size, 1.6 * size)))
	elif fishing.under < 1.0:
		var r := Fishing.FLOAT_R * h
		boxes.append(Rect2(end - Vector2(1.6, 1.8) * r, Vector2(3.2, 3.4) * r))
	return boxes


# Adds to [param boxes] one box round each piece of the line through [param points], grown by
# [param pad] all round.
static func _boxes_along(boxes: Array[Rect2], points: PackedVector2Array, pad: float) -> void:
	for i in range(points.size() - 1):
		boxes.append(Rect2(points[i], Vector2.ZERO).expand(points[i + 1]).grow(pad))


## What is drawn of [param caught], in screen pixels, as boxes snug round it: the boot or the coin,
## and its shadow on the floor (see [method FishingArt.draw_catch]).
static func catch_drawn(caught: FishingCatch) -> Array[Rect2]:
	var body := Rect2(caught.pos, Vector2.ZERO)
	for corner in caught.corners_now():
		body = body.expand(corner)
	var boxes: Array[Rect2] = [body.grow(2.0)]
	if caught.picked < 0.0:
		var rx := caught.size * (0.55 if caught.kind == FishingCatch.Kind.BOOT else 0.4)
		boxes.append(Rect2(caught.pos.x - rx - 2.0, caught.floor_y - 0.22 * rx - 2.0, 2.0 * rx + 4.0, 0.44 * rx + 4.0))
	return boxes


# Hides [param window] while a full-screen game covers it (see set_covered), or while the catch it
# shows is in a buddy's hands; shows it again, drawn afresh, once it is clear.
func _show_unless_covered(window: Window) -> void:
	var canvas := window.get_child(0)
	var hide := FullscreenWatch.in_the_way(Rect2i(window.position, window.size), _covered) \
			or (canvas is CatchCanvas and (canvas as CatchCanvas).caught.carried)
	if window.visible == hide:
		window.visible = not hide
		if not hide:
			window.get_child(0).set("shown", -1)  # (drawn again at the next refresh)


func _new_window() -> Window:
	var window := Window.new()
	window.title = Labels.app_name()
	window.transparent = true
	window.transparent_bg = true
	window.borderless = true
	window.unresizable = true
	window.unfocusable = true
	window.always_on_top = app.settings.always_on_top
	window.size = Vector2i(8, 8)
	add_child(window)
	return window


func _redraw(window: Window) -> void:
	for child in window.get_children():
		(child as CanvasItem).queue_redraw()
	RenderingServer.viewport_set_update_mode(window.get_viewport_rid(), RenderingServer.VIEWPORT_UPDATE_ONCE)
