extends DanceMove
## Bounce: a hop on every beat with a squash on landing and pumping arms.
## This is the simplest move, so it is a good one to copy when writing your own.


func _init() -> void:
	id = "bounce"
	display_name = "Bounce"
	beats = 4


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, _dir: int) -> MoveFrame:
	var f := happy()
	var b := Ease.frac(t)          # 0..1 through the current beat
	var s := Ease.sin_turns(t)     # one full wave per beat
	f.body.y = 0.11 * Ease.arc(b)  # hop up and back down every beat
	# Squash on landing (the decay), stretch a little in the air (the arc).
	f.body.squash(0.13 * Ease.decay(b, 9.0) - 0.05 * Ease.arc(b))
	f.body.lean = 5.0 * Ease.sin_turns(t / 2.0)
	set_arms(f, 60.0 + 35.0 * s, 75.0, 60.0 - 35.0 * s, 75.0)
	f.limbs.lift_l = 0.5 * maxf(0.0, s)
	f.limbs.lift_r = 0.5 * maxf(0.0, -s)
	f.limbs.head_tilt = 6.0 * Ease.sin_turns(t / 2.0)
	return f
