extends DanceMove
## Strut: parade across the screen, pointing at the sky on alternate sides.

var _point_right: MoveFrame
var _point_left: MoveFrame


func _init() -> void:
	id = "strut"
	display_name = "Strut"
	beats = 8
	travels = true
	_point_right = key(0.0, 0.0, 32.0, -115.0, 152.0, 0.0, 6.0)
	_point_left = key(0.0, 0.0, 152.0, 0.0, 32.0, -115.0, -6.0)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var i := clampi(int(floorf(t)), 0, 7)    # which beat
	var b := t - i                          # 0..1 through the beat
	var bar := clampi(int(floorf(t / 2.0)), 0, 3)  # which pair of beats
	var k := Ease.out_back(Ease.span(t - bar * 2, 0.0, 0.3))
	var cur: MoveFrame = _point_right if bar % 2 == 0 else _point_left
	var prev: MoveFrame
	if bar == 0:
		prev = MoveFrame.neutral()
	else:
		prev = _point_left if bar % 2 == 0 else _point_right
	var f := MoveFrame.blend(prev, cur, k)
	f.limbs.face = LimbPose.Face.COOL
	f.limbs.eye_open = 1.0

	# The arms come from the key poses; the body is built fresh.
	f.body = BodyPose.identity()
	f.body.x = dir * 0.19 * t
	f.body.facing = dir
	f.body.y = 0.07 * Ease.arc(b)
	f.body.lean = 6.0 * Ease.sin_turns(t / 2.0)
	f.body.skew = 0.05 * Ease.sin_turns(t)
	f.body.squash(0.06 * Ease.decay(b, 10.0))
	if i % 2 == 0:
		f.limbs.lift_l = 0.45 * Ease.arc(b)
		f.limbs.leg_l = 3.0 + 8.0 * Ease.arc(b)
	else:
		f.limbs.lift_r = 0.45 * Ease.arc(b)
		f.limbs.leg_r = 3.0 + 8.0 * Ease.arc(b)
	return f
