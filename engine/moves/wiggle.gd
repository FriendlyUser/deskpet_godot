extends DanceMove
## Wiggle: a fast shimmy with noodle arms.


func _init() -> void:
	id = "wiggle"
	display_name = "Wiggle"
	beats = 4


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, _dir: int) -> MoveFrame:
	var f := happy()
	var w := Ease.sin_turns(t * 2.0)  # two wiggles per beat
	f.body.skew = 0.16 * w
	f.body.scale_x *= 1.0 + 0.035 * Ease.cos_turns(t * 2.0)
	f.body.lean = 4.0 * Ease.sin_turns(t)
	f.body.y = 0.02 * absf(w)
	set_arms(f,
		95.0 + 35.0 * Ease.sin_turns(t * 2.0), 45.0 * sin(t * 2.0 * TAU - 1.2),
		95.0 + 35.0 * Ease.sin_turns(t * 2.0 + 0.5), 45.0 * sin(t * 2.0 * TAU + PI - 1.2))
	f.limbs.head_tilt = 7.0 * sin(t * 2.0 * TAU + 0.6)
	return f
