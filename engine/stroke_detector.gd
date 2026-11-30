class_name StrokeDetector
## Tells petting from the pointer simply passing over a mate. Petting is stroking: the pointer
## goes to and fro over the mate, with no button held, turning back several times in a row. A
## pointer on its way somewhere else crosses the mate once and never turns back, so it is never
## taken for petting, and neither is a click, a double-click or a drag (a button is held for
## those, and the stage only gives this the pointer while none is).
##
## The stage hands it the pointer's position from each mouse-motion event over the mate (and a
## turn of the mouse wheel there), so it does nothing at all between events: no work from frame
## to frame. [method motion] and [method wheel] return true for each stroke that counts.

## How far (in character heights) the pointer must go one way before turning back, for that to
## be a stroke rather than a tremble of the hand.
const MIN_TRAVEL := 0.12
## The longest (seconds) between two turns of one petting, and the longest the pointer may rest.
const MAX_GAP := 0.7
## How many turns in a row start a petting; every turn after that is one more stroke.
const TURNS_TO_START := 3
## How many turns of the wheel in a row start a petting the same way.
const NOTCHES_TO_START := 3

var _last := Vector2(NAN, NAN)
var _last_ms := -1000000
var _dir := Vector2i.ZERO
var _travel := Vector2.ZERO
var _turns := 0
var _last_turn_ms := -1000000
var _notches := 0
var _last_notch_ms := -1000000


## The pointer moved to [param at] (any units: those of [param height], the mate's height) at
## [param now_ms]. True if that finished a stroke of a petting: the pointer turned back, along
## either axis, after going far enough, for at least the [constant TURNS_TO_START]th time in a row.
func motion(at: Vector2, height: float, now_ms: int) -> bool:
	if is_nan(_last.x) or now_ms - _last_ms > int(MAX_GAP * 1000.0):
		reset()
		_last = at
		_last_ms = now_ms
		return false
	var moved := at - _last
	_last = at
	_last_ms = now_ms
	var turned := false
	for axis in range(2):
		var step := moved[axis]
		if absf(step) < 0.0001:
			continue
		var way := 1 if step > 0.0 else -1
		if _dir[axis] == 0 or _dir[axis] == way:
			_dir[axis] = way
			_travel[axis] += absf(step)
			continue
		# Turned back along this axis.
		var far_enough := _travel[axis] >= MIN_TRAVEL * height
		_dir[axis] = way
		_travel[axis] = absf(step)
		if far_enough:
			turned = true
	# (A turn along both axes at once, going round in a circle, is still one turn.)
	return turned and _turn(now_ms)


## The mouse wheel was turned over the mate at [param now_ms] (a touchpad's two-finger scroll
## too). True for each turn once [constant NOTCHES_TO_START] have come one after another.
func wheel(now_ms: int) -> bool:
	if now_ms - _last_notch_ms > int(MAX_GAP * 1000.0):
		_notches = 0
	_last_notch_ms = now_ms
	_notches += 1
	return _notches >= NOTCHES_TO_START


## Forgets the strokes so far (the pointer left the mate, or a button was pressed).
func reset() -> void:
	_last = Vector2(NAN, NAN)
	_dir = Vector2i.ZERO
	_travel = Vector2.ZERO
	_turns = 0
	_last_turn_ms = -1000000


func _turn(now_ms: int) -> bool:
	if now_ms - _last_turn_ms > int(MAX_GAP * 1000.0):
		_turns = 0
	_last_turn_ms = now_ms
	_turns += 1
	return _turns >= TURNS_TO_START
