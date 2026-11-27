class_name FullscreenWatch
extends Node
## Notices a full-screen game or video in front, so the mates can get out of its way: a mate on
## top of a game spoils the game, and an always-on-top window can stop a game from keeping the
## screen to itself (which costs it speed).
##
## About once a second it asks [DesktopInfo] which window is in front: on Windows with
## GetForegroundWindow and GetWindowRect, on Linux with the window manager's own
## _NET_ACTIVE_WINDOW and _NET_WM_STATE_FULLSCREEN. That is polling, not hooking: nothing is
## injected into the game, no keyboard or mouse hooks are set and no memory is read, so
## anti-cheat software has no reason to mind. A full-screen window is one that covers its whole
## screen and has no title bar (a maximised window keeps its title bar), and is not the desktop
## itself or one of this app's.
##
## [signal changed] gives the screen areas covered right now; the app hides and stops the mates
## there ([method MateStage.set_paused]) and brings them back once the window is gone.

## The full-screen windows in front changed: [param covered] holds the areas of the screen
## they cover (empty when there are none).
signal changed(covered: Array[Rect2i])

## How often to ask, in seconds.
const EVERY_SECONDS := 1.0

## What is covered now.
var covered: Array[Rect2i] = []

var _wait := 0.0


## True where the window in front can be asked about (Windows and X11, with the extension).
static func supported() -> bool:
	return DesktopInfo.can_see_foreground()


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = EVERY_SECONDS
	check()


## Asks now, and says if anything changed.
func check() -> void:
	var now := covered_now(DesktopInfo.foreground())
	if now != covered:
		covered = now
		Log.info("Full-screen window in front: %s" % ("none" if now.is_empty() else str(now)))
		changed.emit(covered)


## The areas a full-screen window covers, from [param front] (an answer of
## [method DesktopInfo.foreground]).
static func covered_now(front: Dictionary) -> Array[Rect2i]:
	var areas: Array[Rect2i] = []
	if bool(front.get("ok", false)) and bool(front.get("fullscreen", false)):
		var area: Variant = front.get("screen_rect", front.get("rect"))
		if area is Rect2i and (area as Rect2i).has_area():
			areas.append(area)
	return areas


## True if a mate whose window is [param mate_rect] should get out of the way of [param areas].
static func in_the_way(mate_rect: Rect2i, areas: Array[Rect2i]) -> bool:
	for area in areas:
		if area.intersects(mate_rect):
			return true
	return false
