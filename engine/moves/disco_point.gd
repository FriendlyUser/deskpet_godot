extends DanceMove
## Disco Point: the classic. One hand on the hip, the other pointing at the ceiling,
## swapping every beat.

var _disco_right: MoveFrame
var _disco_left: MoveFrame


func _init() -> void:
	id = "disco"
	display_name = "Disco Point"
	beats = 4
	_disco_right = key(8.0, 0.0, 35.0, -115.0, 150.0, 0.0, 8.0, LimbPose.Face.HAPPY, -0.06)
	_disco_left = key(-8.0, 0.0, 150.0, 0.0, 35.0, -115.0, -8.0, LimbPose.Face.HAPPY, 0.06)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var i := clampi(int(floorf(t)), 0, 3)
	var b := t - i
	var right := (i % 2 == 0) == (dir > 0)
	var cur: MoveFrame = _disco_right if right else _disco_left
	var prev: MoveFrame
	if i == 0:
		prev = MoveFrame.neutral()
	else:
		prev = _disco_left if right else _disco_right
	var f := MoveFrame.blend(prev, cur, Ease.out_back(Ease.span(b, 0.0, 0.25)))
	f.limbs.face = LimbPose.Face.HAPPY
	f.limbs.eye_open = 1.0
	# Shift the hips towards the pointing hand, and come back to centre as the move ends.
	var side := 0.05 if right else -0.05
	var from_x := 0.0 if i == 0 else -side
	f.body.x = lerpf(from_x, side, Ease.in_out(Ease.span(b, 0.0, 0.25))) * (1.0 - Ease.in_out(Ease.span(t, 3.5, 4.0)))
	f.body.squash(0.07 * Ease.decay(b, 10.0))
	f.body.y = 0.03 * Ease.arc(Ease.span(b, 0.5, 1.0))
	return f
