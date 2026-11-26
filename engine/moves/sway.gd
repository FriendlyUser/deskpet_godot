extends DanceMove
## Sway: hands in the air, swaying from side to side.


func _init() -> void:
	id = "sway"
	display_name = "Sway"
	beats = 4


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, _dir: int) -> MoveFrame:
	var f := happy()
	var s := Ease.sin_turns(t / 2.0)  # one sway every two beats
	f.body.lean = 11.0 * s
	f.body.skew = -0.05 * s
	f.body.x = 0.06 * s
	f.body.squash(0.03 * Ease.cos_turns(t))
	set_arms(f, 155.0 + 20.0 * s, 12.0, 155.0 - 20.0 * s, 12.0)
	f.limbs.head_tilt = 9.0 * s
	return f
