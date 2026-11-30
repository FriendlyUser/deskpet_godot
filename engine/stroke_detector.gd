class_name StrokeDetector
## Tells petting from the pointer simply passing over a mate. Petting is stroking: the pointer
## goes to and fro over the mate, with no button held, coming back over the same ground several
## times in a row. A pointer on its way somewhere else crosses the mate once and never comes back,
## so it is never taken for petting, however it wobbles on the way; and neither is a click, a
## double-click or a drag (a button is held for those, and the stage only asks this while none is).
##
## The stage hands it where the pointer is on the screen, in screen pixels (so a mate moving under
## a still pointer is no movement at all), now and then while the pointer is over the mate, and each
## turn of the mouse wheel there. It does nothing at all in between. [method motion] and
## [method wheel] return true for each stroke that counts.
##
## [b]What counts as a stroke.[/b] Along one axis (side to side, or up and down), the pointer goes at
## least [constant MIN_TRAVEL] of the mate's height one way, turns back, and goes at least as far the
## other way: then it has come back over the same ground, and that is one turn. A turn is not counted
## while the pointer goes further than that along the other axis in the meantime (a pass that waves
## on its way across), and the turns of the two axes are not added together. [constant TURNS_TO_START]
## turns in a row, each within [constant MAX_GAP] of the one before, start a petting; every turn after
## that is one more stroke.

## A leg along one axis only counts while the pointer goes less than this many times as far along
## the other axis meanwhile: a stroke on a slant (up to a little steeper than corner to corner)
## counts, a pass that waves its way across does not.
const ACROSS := 1.5

## How far (in character heights) the pointer must go one way, and then back the other way, for that
## to be a turn rather than a tremble of the hand.
const MIN_TRAVEL := 0.12
## The longest (seconds) between two turns of one petting, and the longest the pointer may rest.
const MAX_GAP := 0.7
## How many turns in a row start a petting; every turn after that is one more stroke.
const TURNS_TO_START := 3
## How many turns of the wheel in a row start a petting the same way.
const NOTCHES_TO_START := 3
## The shortest time (seconds) between two scrolls of a touchpad that count as two turns of the
## wheel (a touchpad sends many small scrolls for one movement of the fingers).
const PAN_STEP := 0.12

var _last := Vector2(NAN, NAN)
var _last_ms := -1000000
# For each axis: which way the pointer is going (0 = not yet), how far it has gone that way, whether
# the leg before this one was long enough, how far it has gone along the other axis meanwhile, and
# whether this leg has been counted as a turn already.
var _dir := Vector2i.ZERO
var _leg := Vector2.ZERO
var _before_ok := [false, false]
var _across := Vector2.ZERO
var _counted := [false, false]
# The turns in a row, per axis, and when the last of them was.
var _turns := [0, 0]
var _last_turn_ms := [-1000000, -1000000]
var _notches := 0
var _last_notch_ms := -1000000
var _last_pan_ms := -1000000


## The pointer is at [param at] on the screen (any units: those of [param height], the mate's
## height) at [param now_ms]. True if that finished a stroke of a petting (see "What counts as a
## stroke").
func motion(at: Vector2, height: float, now_ms: int) -> bool:
	if is_nan(_last.x) or now_ms - _last_ms > int(MAX_GAP * 1000.0):
		reset()
		_last = at
		_last_ms = now_ms
		return false
	var moved := at - _last
	_last = at
	_last_ms = now_ms
	var least := MIN_TRAVEL * height
	var stroke := false
	for axis in range(2):
		var other := 1 - axis
		var step := moved[axis]
		_across[axis] += absf(moved[other])
		if absf(step) < 0.0001:
			continue
		var way := 1 if step > 0.0 else -1
		if _dir[axis] != 0 and _dir[axis] != way:
			# Turned back along this axis: a new leg starts.
			_before_ok[axis] = _leg[axis] >= least and _across[axis] < ACROSS * _leg[axis]
			_leg[axis] = 0.0
			_across[axis] = 0.0
			_counted[axis] = false
		_dir[axis] = way
		_leg[axis] += absf(step)
		# Back over the same ground far enough, and not sweeping across meanwhile: one turn.
		if _before_ok[axis] and not _counted[axis] and _leg[axis] >= least and _across[axis] < ACROSS * _leg[axis]:
			_counted[axis] = true
			if _turn(axis, now_ms):
				stroke = true
	return stroke


## The mouse wheel was turned over the mate at [param now_ms]. True for each turn once
## [constant NOTCHES_TO_START] have come one after another.
func wheel(now_ms: int) -> bool:
	if now_ms - _last_notch_ms > int(MAX_GAP * 1000.0):
		_notches = 0
	_last_notch_ms = now_ms
	_notches += 1
	return _notches >= NOTCHES_TO_START


## A scroll of a touchpad (or a Magic Mouse) over the mate at [param now_ms], which macOS sends
## instead of turns of a wheel. Scrolls closer together than [constant PAN_STEP] are one turn of the
## wheel. True as [method wheel] is.
func pan(now_ms: int) -> bool:
	if now_ms - _last_pan_ms < int(PAN_STEP * 1000.0):
		return false
	_last_pan_ms = now_ms
	return wheel(now_ms)


## Forgets the strokes so far (the pointer left the mate, or a button was pressed).
func reset() -> void:
	_last = Vector2(NAN, NAN)
	_dir = Vector2i.ZERO
	_leg = Vector2.ZERO
	_before_ok = [false, false]
	_across = Vector2.ZERO
	_counted = [false, false]
	_turns = [0, 0]
	_last_turn_ms = [-1000000, -1000000]


func _turn(axis: int, now_ms: int) -> bool:
	if now_ms - int(_last_turn_ms[axis]) > int(MAX_GAP * 1000.0):
		_turns[axis] = 0
	_last_turn_ms[axis] = now_ms
	_turns[axis] += 1
	return int(_turns[axis]) >= TURNS_TO_START
