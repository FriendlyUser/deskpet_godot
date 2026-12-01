class_name DrawWhenChanged
extends Node
## Has one of the app's ordinary windows (Buddy Studio's, the race's) drawn only when something in
## it changes, like the mates' windows (see [method MateStage._redraw_if_changed]).
##
## Otherwise Godot draws every window again whenever it draws a frame for any of them: in
## low-processor mode, whenever anything changed in any window. So with Buddy Studio open, each
## new picture of a dancing mate also had the whole of Studio drawn again (1280 x 820 pixels and
## hundreds of controls) and put on the screen again. Where drawing is done in software (a
## computer with no graphics card, a virtual machine, a CI runner), that took several times the
## CPU of the mate itself, and slowed the mate down.
##
## The window is drawn again on the frame in which one of its canvas items (each control, say)
## draws itself again, moves, changes size, or is shown or hidden; in which the window gets input,
## or gains or loses the focus or the pointer; on every frame for a moment after it is shown or
## changes size (the system may only show it, or give it that size, a few frames later); and in any
## case twice a second while it is shown. Windows of its own (menus, tooltips, message boxes) are
## drawn as Godot draws them.
##
## Some changes make no canvas item draw again, so they wait for that drawing twice a second: a
## change of modulate, self_modulate or z_index (a Tween of one too), a shader that uses TIME, an
## AnimatedTexture, ImageTexture.update(), and a SubViewport's new picture shown through a
## ViewportTexture. Neither window has any today (the race's track is a SubViewport, but drawing it
## anew draws the window again too); one added later needs a queue_redraw() on something in the
## window, or [method ask].
##
## Not on X11 with no compositor ([method worth_it]): the mates cannot be see-through there, so
## nothing is to be gained, and Godot's own drawing is left as it was. On X11 a window the system
## takes off the screen and puts back (some window managers do that on another workspace) is
## blank until the next of those twice-a-second drawings, as Godot does not tell of that.

## While the window is shown, it is drawn again at least this often, in seconds. (The desktop tour
## makes it far longer, so that its checks show nothing it looks at waits for this.)
static var anyway_every := 0.5
## After the window is shown or changes size, it is drawn on every frame for this long, in seconds.
const SETTLE_SECONDS := 0.5

## Draws only when something changes even on X11 with no compositor (see [method worth_it]): for
## the desktop tour, which runs in a virtual X server with none.
static var even_without_compositor := false

var _window: Window
var _since := 0.0
var _settling := 0.0


## Has [param window] drawn only when something in it changes, from now on, where that is worth it
## ([method worth_it]). Call it once the window is in the tree; for a window that has it already,
## it does nothing.
static func attach(window: Window) -> void:
	if window.has_meta("draw_when_changed") or not worth_it():
		return
	var watch := DrawWhenChanged.new()
	watch.name = "DrawWhenChanged"
	window.set_meta("draw_when_changed", watch)
	window.add_child(watch, false, Node.INTERNAL_MODE_BACK)


## False on X11 with no compositor (DisplayServer.is_window_transparency_available() tells): the
## mates cannot be see-through there, so the app is hardly run like that, and Godot's own drawing
## is left as it was. (Looked at once, as the window opens.)
static func worth_it() -> bool:
	return even_without_compositor or DisplayServer.get_name() != "X11" or DisplayServer.is_window_transparency_available()


func _ready() -> void:
	_window = get_parent() as Window
	for each: Signal in [_window.window_input, _window.focus_entered, _window.focus_exited,
			_window.mouse_entered, _window.mouse_exited]:
		each.connect(ask)
	_window.size_changed.connect(_settle)
	_window.visibility_changed.connect(_settle)
	get_tree().node_added.connect(_watch)
	_watch_all(_window)
	# (Just made: it may be given its size, and shown, a few frames from now.)
	_settle()


func _exit_tree() -> void:
	if get_tree().node_added.is_connected(_watch):
		get_tree().node_added.disconnect(_watch)


## Has the window drawn again on this frame. It is drawn once, then not again until it is asked
## again: once it is drawn, Godot sets it back to
## [constant RenderingServer.VIEWPORT_UPDATE_DISABLED]. The arguments, if any, are those of the
## signal that asks.
func ask(..._why: Array) -> void:
	_since = 0.0
	RenderingServer.viewport_set_update_mode(_window.get_viewport_rid(), RenderingServer.VIEWPORT_UPDATE_ONCE)


# Has the window drawn on every frame for [constant SETTLE_SECONDS]: just shown, or just given
# another size, it may reach the screen, or get that size, a few frames later. (On X11 the part of
# a window that is new on the screen is black until the window is drawn again.)
func _settle(..._why: Array) -> void:
	_settling = SETTLE_SECONDS
	ask()


func _process(delta: float) -> void:
	_since += delta
	if _settling > 0.0:
		_settling -= delta
		ask()
	elif _since >= anyway_every and _window.visible and _window.mode != Window.MODE_MINIMIZED:
		ask()


# Asks for the window to be drawn again whenever [param node], if it is a canvas item drawn in it
# (not in a window of its own), draws itself again, moves, changes size, or is shown or hidden.
func _watch(node: Node) -> void:
	if node is CanvasItem and node.get_viewport() == _window:
		var item := node as CanvasItem
		if not item.draw.is_connected(ask):
			item.draw.connect(ask)
			item.visibility_changed.connect(ask)
			item.item_rect_changed.connect(ask)


# [method _watch] for [param node] and everything under it, internal nodes too.
func _watch_all(node: Node) -> void:
	_watch(node)
	for child in node.get_children(true):
		_watch_all(child)
