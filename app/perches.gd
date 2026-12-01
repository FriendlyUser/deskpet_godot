class_name Perches
extends Node
## The other programs' windows the mates can perch on: each window's top edge (its title bar) is a
## ledge a mate can stand, walk and sit on ([member MateBrain.ledges]), climb up onto, land on when it
## falls or is dropped, and ride along on when the window moves.
##
## The windows come from [method DesktopInfo.windows]: where they cannot be seen (a Mac, Wayland, a
## phone, the web, a run without a screen) there are none, the app makes no Perches at all (see
## [method supported]), and the feature stays out of sight. A ledge is only the part of a window's
## top edge that can be seen: where a window in front covers it, a mate cannot stand. The app's own
## windows (the mates, Buddy Studio, the race...) are no ledges, and hide nothing.
##
## [b]How often it asks.[/b] Every [constant POLL_SECONDS] while a mate stands on a window, climbs,
## is carried or is in the air (a mate let go of over a window that has just moved should land on it
## where it is now), and every [constant IDLE_POLL_SECONDS] otherwise, which is only needed to pick a
## window to climb onto. Not at all while no mate can use the ledges (gravity off, every mate hidden
## for a full-screen game: see [member mates]). A mate back from hiding has them asked for again at
## once ([method MateStage.set_paused]): the last ones seen may have had the game in front of them.
## The window a mate stands on is followed more closely, with the far cheaper
## [method DesktopInfo.window_rect]: [constant FOLLOW_SECONDS] apart while it keeps still, and every
## frame for [constant MOVING_SECONDS] once it has moved (seen by that look or by asking for every
## window), so a mate rides along smoothly on a window being dragged about (and
## [method MateStage.activity] asks for every frame meanwhile). As it begins to move, every window is
## asked for once more: a window picked up by its title bar comes to the front, and the windows that
## were in front of it no longer are. Perches runs before every mate's own frame
## ([member Node.process_priority]), so the mates move with their windows in the same frame.

## How often the list of windows is asked for again while a mate is on a window, climbing, carried or
## in the air, in seconds.
const POLL_SECONDS := 1.0
## How often it is asked for otherwise, in seconds.
const IDLE_POLL_SECONDS := 3.0
## How often a window a mate stands on is looked at while it keeps still, in seconds.
const FOLLOW_SECONDS := 0.1
## After a window a mate stands on has moved, it is looked at every frame for this long, in seconds.
const MOVING_SECONDS := 1.0
## A window in front hides a ledge where it covers the ledge's line or this many pixels above it.
const COVER_MARGIN := 4.0


## The visible part of a window's top edge.
class Ledge:
	## The window's id (see [method DesktopInfo.windows]).
	var id := 0
	## The height of the ledge on the screen, in pixels: the top of the window's title bar.
	var y := 0.0
	## Where it begins and ends, left to right, in screen pixels.
	var from_x := 0.0
	var to_x := 0.0

	func _init(window_id: int = 0, at_y: float = 0.0, from: float = 0.0, to: float = 0.0) -> void:
		id = window_id
		y = at_y
		from_x = from
		to_x = to

	## How wide it is, in pixels.
	func width() -> float:
		return to_x - from_x

	## True if [param x] is on it (with [param margin] pixels to spare at either end; a margin below 0
	## lets x be that far past an end).
	func holds(x: float, margin: float = 0.0) -> bool:
		return x >= from_x + margin and x <= to_x - margin

	func _to_string() -> String:
		return "Ledge(%d: y %d, %d to %d)" % [id, y, from_x, to_x]


## Every ledge now, highest first. Brought up to date by [method update].
var ledges: Array[Ledge] = []
## The mates whose windows are looked at: a Callable that returns an Array of [MateBrain] (the app's
## mates, less those hidden for a full-screen game). Only those whose [member MateBrain.ledges] is
## this one count.
var mates: Callable
## How many times the list of windows has been asked for (for tests, and the log).
var polls := 0
## The windows as last seen (as [method DesktopInfo.windows] gives them, the one in front first), and
## where each is: id -> Rect2i.
var _windows: Array = []
var _rects := {}
var _poll_in := 0.0
var _busy := false
## The windows being followed (mates stand on them): id -> {"in": seconds to the next look, "moving": seconds}.
var _followed := {}


func _init(mates_of: Callable = Callable()) -> void:
	mates = mates_of
	name = "Perches"
	# (Before every mate's own frame: see MateStage._process.)
	process_priority = -100


## True where the mates can perch on other programs' windows at all: where those windows can be seen
## ([method DesktopInfo.can_see_windows]), on the desktop (not inside a room, see [MateRoom]).
static func supported(inside: bool = false) -> bool:
	return not inside and DesktopInfo.can_see_windows()


func _process(delta: float) -> void:
	if not mates.is_valid():
		return
	var standing_on := PackedInt64Array()
	var busy := false
	var anyone := false
	for each: Variant in mates.call():
		var brain := each as MateBrain
		if brain == null or brain.ledges != self or not brain.uses_ledges():
			continue
		anyone = true
		# (The window it is on, or on its way up onto, which is followed as closely.)
		var id := brain.ledge_id() if brain.ledge_id() != 0 else brain.climb_target()
		if id != 0 and not standing_on.has(id):
			standing_on.append(id)
		if id != 0 or brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL:
			busy = true
	if anyone:
		update(delta, standing_on, busy)


## Has the list of windows asked for again on the next frame (a mate was picked up).
func refresh_soon() -> void:
	_poll_in = 0.0


## Asks for the list of windows again now (a mate is being let go of over them, or is back from
## hiding for a full-screen game).
func refresh_now() -> void:
	refresh(DesktopInfo.windows())
	polls += 1
	_poll_in = POLL_SECONDS


## Asks for the windows again when it is time ([param busy]: a mate is on a window, climbing,
## carried or in the air, so sooner), and looks at the ones mates stand on or are on their way up
## onto ([param standing_on]: the window ids). Returns those of them that moved or went since the
## last look: id -> the window's Rect2i now, or null once it has gone (or can no longer be seen).
func update(dt: float, standing_on: PackedInt64Array, busy: bool = true) -> Dictionary:
	var changed := {}
	_poll_in -= dt
	if busy and not _busy:
		_poll_in = minf(_poll_in, POLL_SECONDS)
	_busy = busy
	if _poll_in <= 0.0:
		_poll_in = POLL_SECONDS if busy else IDLE_POLL_SECONDS
		var count := _windows.size()
		refresh(DesktopInfo.windows())
		polls += 1
		if _windows.size() != count:
			Log.info("Perches: %d windows, %d ledges" % [_windows.size(), ledges.size()])
	# Followed: the windows mates stand on. Forget the ones nobody stands on any more.
	for id: int in _followed.keys():
		if not standing_on.has(id):
			_followed.erase(id)
	for id in standing_on:
		if id == 0 or changed.has(id):
			continue
		var follow: Dictionary = _followed.get(id, {"in": 0.0, "moving": 0.0})
		follow["in"] = float(follow["in"]) - dt
		follow["moving"] = maxf(0.0, float(follow["moving"]) - dt)
		if float(follow["in"]) <= 0.0 or float(follow["moving"]) > 0.0:
			follow["in"] = FOLLOW_SECONDS
			var now := DesktopInfo.window_rect(id)
			if not bool(now.get("shown", false)) or not now.get("rect") is Rect2i:
				# Closed, minimised, or moved to another desktop: off it the mates come.
				_gone(id)
				changed[id] = null
				follow["moving"] = 0.0
			elif now["rect"] != _rects.get(id):
				if float(follow["moving"]) > 0.0:
					_moved(id, now["rect"])
				else:
					# (It has just begun to move. A window picked up by its title bar comes to the front,
					# so the windows in front of it are asked for again, not taken from the last look.)
					refresh(DesktopInfo.windows())
					polls += 1
					_poll_in = POLL_SECONDS
				changed[id] = now["rect"]
				follow["moving"] = MOVING_SECONDS
		_followed[id] = follow
	return changed


## True while the window [param id], which a mate stands on, is moving (it moved less than
## [constant MOVING_SECONDS] ago): the mates on it need every frame to keep up with it.
func is_moving(id: int) -> bool:
	return _followed.has(id) and float((_followed[id] as Dictionary)["moving"]) > 0.0


## Makes the ledges from [param windows] (see [method ledges_of]) and remembers where each window is.
## A window a mate stands on that has moved since it was last looked at is moving (see
## [method is_moving]), as if [method update] had seen it move.
func refresh(windows: Array) -> void:
	var before := _rects
	_windows = windows
	ledges = ledges_of(windows)
	_rects = {}
	for each: Variant in windows:
		if each is Dictionary and (each as Dictionary).get("rect") is Rect2i and not bool(each.get("own", false)):
			_rects[int(each.get("id", 0))] = each["rect"]
	for id: int in _followed:
		if before.has(id) and _rects.has(id) and _rects[id] != before[id]:
			(_followed[id] as Dictionary)["moving"] = MOVING_SECONDS


## Where the window [param id] was last seen, or null.
func rect_of(id: int) -> Variant:
	return _rects.get(id)


## The ledges of the window [param id], highest first (a window's top edge can be cut in two by a
## window in front of it).
func ledges_of_window(id: int) -> Array[Ledge]:
	var out: Array[Ledge] = []
	for ledge in ledges:
		if ledge.id == id:
			out.append(ledge)
	return out


## The ledge of window [param id] that holds [param x] (or the nearest one of that window to it),
## or null if the window has none now.
func ledge_of(id: int, x: float) -> Ledge:
	var best: Ledge = null
	var best_gap := INF
	for ledge in ledges:
		if ledge.id != id:
			continue
		var gap := 0.0 if ledge.holds(x) else minf(absf(x - ledge.from_x), absf(x - ledge.to_x))
		if gap < best_gap:
			best = ledge
			best_gap = gap
	return best


## The ledges [param windows] make (an Array like [method DesktopInfo.windows]'s, the window in
## front first): for each window that is not one of the app's own, the parts of its top edge that no
## window in front of it covers, highest first.
static func ledges_of(windows: Array) -> Array[Ledge]:
	var found: Array[Ledge] = []
	var in_front: Array[Rect2i] = []
	for each: Variant in windows:
		if not each is Dictionary:
			continue
		var w: Dictionary = each
		if bool(w.get("own", false)) or not w.get("rect") is Rect2i:
			continue
		var rect: Rect2i = w["rect"]
		if rect.size.x <= 0 or rect.size.y <= 0:
			continue
		var y := float(rect.position.y)
		var spans: Array[Vector2] = [Vector2(rect.position.x, rect.end.x)]
		for cover in in_front:
			if cover.position.y <= y + COVER_MARGIN and cover.end.y > y - COVER_MARGIN:
				spans = _cut(spans, float(cover.position.x), float(cover.end.x))
		for span in spans:
			if span.y > span.x:
				found.append(Ledge.new(int(w.get("id", 0)), y, span.x, span.y))
		in_front.append(rect)
	found.sort_custom(func(a: Ledge, b: Ledge) -> bool: return a.y < b.y)
	return found


# [param spans] with the part between [param from] and [param to] taken out of each.
static func _cut(spans: Array[Vector2], from: float, to: float) -> Array[Vector2]:
	var kept: Array[Vector2] = []
	for span in spans:
		if to <= span.x or from >= span.y:
			kept.append(span)
			continue
		if from > span.x:
			kept.append(Vector2(span.x, from))
		if to < span.y:
			kept.append(Vector2(to, span.y))
	return kept


# The window [param id] moved to (or was resized to) [param rect]: its ledges are made again where it
# is now, with the windows in front of it as last seen.
func _moved(id: int, rect: Rect2i) -> void:
	_rects[id] = rect
	for i in range(_windows.size()):
		if _windows[i] is Dictionary and int((_windows[i] as Dictionary).get("id", 0)) == id:
			var moved: Dictionary = (_windows[i] as Dictionary).duplicate()
			moved["rect"] = rect
			_windows[i] = moved
			ledges = ledges_of(_windows)
			return


# The window [param id] has gone (or can no longer be seen): it is forgotten at once, and the
# windows it covered show again.
func _gone(id: int) -> void:
	_rects.erase(id)
	for i in range(_windows.size()):
		if _windows[i] is Dictionary and int((_windows[i] as Dictionary).get("id", 0)) == id:
			_windows.remove_at(i)
			ledges = ledges_of(_windows)
			return
