class_name HideAndSeekView
extends Node
## Shows a game of [HideAndSeek]: its bushes and its prompt, and takes the player's clicks on the
## bushes.
##
## [b]On the desktop[/b] each bush has a small see-through window of its own, standing on the
## floor like a mate, and the prompt has one more, above the row of bushes. A bush is always in
## front of the mates: a mate that walks behind it has the part of the bush that covers it drawn
## in its own window too ([MateView]), on top of itself, at exactly the same place on the screen.
## So it looks right whichever window the system puts on top, and the stacking order of the
## windows (which Godot cannot set on every system) never matters.
##
## [b]Clicks[/b]. A bush's window takes clicks only on the bush. On Linux (X11) and macOS the
## window is told so ([member Window.mouse_passthrough_polygon]: a dome round the blades), and a
## click on its empty corners goes to whatever is behind. On Windows that polygon would also cut
## off the drawing, so the whole (small) window takes clicks, and one on a corner is ignored. A
## left click rustles the bush (and, while the player is seeking, looks behind it); a right click
## opens the hiding mate's menu, which has "Stop hide and seek". The prompt's window takes clicks
## too, and does nothing with a left one.
##
## [b]Inside a room[/b] (a phone, the web, [code]--inside[/code]) there are no other windows: the
## bushes and the prompt are drawn on a layer of the room, above its backdrop and below the
## mates, and clicks on them come to that layer.
##
## [b]Resting.[/b] Bushes are drawn once, then again only while they spring up or rustle, or when
## the game changes ([member HideAndSeek.serial]); each bush window on its own.

## The game shown.
var game: HideAndSeek
## The app (for the windows' settings and the mates' menus).
var app: BuddyDesktopApp
## True when everything is drawn on a layer of the room, not in windows of its own.
var inside := false
## Times anything was drawn (for tests).
var draws := 0

# On the desktop: one window per bush, and the prompt's.
var _bush_windows: Array[Window] = []
var _prompt_window: Window
# Inside a room: the layer everything is drawn on.
var _layer: Layer
var _shown_serial := -1
var _was_moving: Array[bool] = []
var _logged := false


## A bush's canvas, in the bush's own window: draws it, and takes the clicks on it.
class BushCanvas:
	extends Node2D
	var view: HideAndSeekView
	var index := 0

	func _draw() -> void:
		var bush := view.game.bushes[index] if index < view.game.bushes.size() else null
		if bush == null:
			return
		var window := get_window()
		BushArt.draw(self, bush, bush.rect(view.game.floor_y), Vector2(window.position))
		view.draws += 1

	func _unhandled_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
			var button := event as InputEventMouseButton
			var at := Vector2(get_window().position) + button.position
			if view.press(button.button_index, at):
				get_window().set_input_as_handled()


## The prompt's canvas, in the prompt's own window.
class PromptCanvas:
	extends Node2D
	var view: HideAndSeekView

	func _draw() -> void:
		var size := Vector2(get_window().size)
		view.draw_prompt(self, size / 2.0, size.x)
		view.draws += 1

	func _unhandled_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
			var button := event as InputEventMouseButton
			view.press(button.button_index, Vector2(INF, INF))
			get_window().set_input_as_handled()


## Inside a room: the layer the bushes and the prompt are drawn on.
class Layer:
	extends Node2D
	var view: HideAndSeekView

	func _draw() -> void:
		var game := view.game
		for bush in game.bushes:
			BushArt.draw(self, bush, bush.rect(game.floor_y), Vector2.ZERO)
		var room: MateRoom = view.app.room
		var centre := Vector2(room.world.get_center().x, room.world.position.y + 70.0 + view.prompt_size().y / 2.0)
		view.draw_prompt(self, centre, room.world.size.x - 16.0)
		view.draws += 1

	func _unhandled_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
			var button := event as InputEventMouseButton
			if view.press(button.button_index, button.position):
				get_viewport().set_input_as_handled()


## Sets the view up for [param shown] in [param owner_app]: the windows (or the room's layer).
func setup(owner_app: BuddyDesktopApp, shown: HideAndSeek) -> void:
	app = owner_app
	game = shown
	inside = app.room != null
	if inside:
		_layer = Layer.new()
		_layer.view = self
		app.room.add_child(_layer)
	else:
		for i in range(game.bushes.size()):
			var window := _new_window()
			var canvas := BushCanvas.new()
			canvas.view = self
			canvas.index = i
			window.add_child(canvas)
			_bush_windows.append(window)
		_prompt_window = _new_window()
		var prompt := PromptCanvas.new()
		prompt.view = self
		_prompt_window.add_child(prompt)
	_was_moving.resize(game.bushes.size())
	refresh()


## Brings what is shown up to date with the game: called every frame while the game is on.
## Draws again only what changed.
func refresh() -> void:
	var changed := game.serial != _shown_serial
	_shown_serial = game.serial
	if inside:
		var moving := changed
		for bush in game.bushes:
			moving = moving or bush.moving()
		# (One more frame once it stops, to draw it still.)
		var any_was := _was_moving.has(true)
		_was_moving.fill(moving)
		if moving or any_was:
			_layer.queue_redraw()
		return
	if changed:
		_place_windows()
	for i in range(_bush_windows.size()):
		var moving := game.bushes[i].moving()
		if changed or moving or _was_moving[i]:
			_redraw(_bush_windows[i])
		_was_moving[i] = moving
	if changed:
		_redraw(_prompt_window)


## Takes the bushes and the prompt away.
func close() -> void:
	for window in _bush_windows:
		window.queue_free()
	_bush_windows.clear()
	if _prompt_window != null:
		_prompt_window.queue_free()
		_prompt_window = null
	if _layer != null:
		_layer.queue_free()
		_layer = null


## A click (or tap) at [param at] in the mates' units, with [param button]. A left one on a
## bush goes to the game; a right one on a bush, or on the prompt (at is then INF), opens the
## hiding mate's menu. Returns true if it was on a bush or the prompt.
func press(button: MouseButton, at: Vector2) -> bool:
	var index := game.bush_at(at) if is_finite(at.x) else -1
	var on_prompt := not is_finite(at.x) or (inside and _prompt_rect().has_point(at))
	if index < 0 and not on_prompt:
		return false
	if button == MOUSE_BUTTON_LEFT and index >= 0:
		app.click_bush(index)
	elif button == MOUSE_BUTTON_RIGHT:
		var stage := app.stage_of(game.hider)
		if stage != null:
			stage.open_menu()
	return true


## The prompt's text, filled in.
func prompt_text() -> String:
	if game.prompt_key == "":
		return ""
	return Labels.text(game.prompt_key, game.prompt_args)


## How big the prompt's box is.
func prompt_size() -> Vector2:
	return BushArt.prompt_box(Labels.text("seek.title"), prompt_text(), _widest_prompt(), game.hider.height).size


## Draws the prompt centred on [param centre], at most [param widest] across.
func draw_prompt(canvas: CanvasItem, centre: Vector2, widest: float) -> void:
	var text := prompt_text()
	if text == "":
		return
	BushArt.draw_prompt(canvas, Labels.text("seek.title"), text, centre, minf(widest, _widest_prompt()), game.hider.height)


func _widest_prompt() -> float:
	return clampf(game.hider.height * 3.2, 260.0, 520.0)


## Where the prompt is inside the room.
func _prompt_rect() -> Rect2:
	var size := prompt_size()
	var room: MateRoom = app.room
	return Rect2(Vector2(room.world.get_center().x - size.x / 2.0, room.world.position.y + 70.0), size)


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


## Puts every bush window where its bush is, and the prompt above the middle of the row.
func _place_windows() -> void:
	for i in range(_bush_windows.size()):
		var bush := game.bushes[i]
		var frame := BushArt.frame_for(bush.rect(game.floor_y))
		var window := _bush_windows[i]
		window.position = Vector2i(floori(frame.position.x), floori(frame.position.y))
		window.size = Vector2i(ceili(frame.size.x) + 1, ceili(frame.size.y) + 1)
		if not Platform.click_through_clips_drawing():
			window.mouse_passthrough_polygon = _dome(bush.rect(game.floor_y), Vector2(window.position))
	if not _logged:
		_logged = true
		# (With --verbose, for an automatic tour: where to click each bush, in screen pixels.)
		for i in range(game.bushes.size()):
			var at := game.bushes[i].rect(game.floor_y)
			Log.info("Bush %d: click at %d,%d" % [i, roundi(at.get_center().x), roundi(at.end.y - at.size.y * 0.4)])
	var text := prompt_text()
	_prompt_window.visible = text != ""
	if text == "":
		return
	var size := prompt_size() + Vector2(4.0, 4.0)
	var lo := INF
	var hi := -INF
	var tallest := 0.0
	for bush in game.bushes:
		lo = minf(lo, bush.x)
		hi = maxf(hi, bush.x)
		tallest = maxf(tallest, bush.height)
	var top := game.floor_y - maxf(tallest, game.hider.height * 1.5) - game.hider.height * 0.6 - size.y
	_prompt_window.size = Vector2i(ceili(size.x), ceili(size.y))
	_prompt_window.position = Vector2i(roundi((lo + hi) / 2.0 - size.x / 2.0), roundi(maxf(top, game.hider.top_y + 8.0)))


## The part of a bush's window that takes clicks: a dome round its blades (see [method
## HideAndSeek.hit]), in the window's own pixels.
static func _dome(rect: Rect2, window_at: Vector2) -> PackedVector2Array:
	var points := PackedVector2Array()
	var cx := rect.get_center().x - window_at.x
	var bottom := rect.end.y - window_at.y
	for i in range(13):
		var a := PI * i / 12.0
		points.append(Vector2(cx + cos(a) * 0.48 * rect.size.x, bottom - sin(a) * rect.size.y))
	return points


func _redraw(window: Window) -> void:
	for child in window.get_children():
		(child as CanvasItem).queue_redraw()
	RenderingServer.viewport_set_update_mode(window.get_viewport_rid(), RenderingServer.VIEWPORT_UPDATE_ONCE)
