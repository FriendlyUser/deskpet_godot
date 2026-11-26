extends DanceMove
## Headbang: double-time nods with one fist in the air.


func _init() -> void:
	id = "headbang"
	display_name = "Headbang"
	beats = 4


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, _dir: int) -> MoveFrame:
	var f := happy()
	var h := pow(0.5 - 0.5 * Ease.cos_turns(t * 2.0), 2.0)  # 0..1, twice a beat, sharp at the top
	f.body.squash(0.10 * h)
	f.body.lean = 6.0 * Ease.sin_turns(t / 2.0)
	set_arms(f, 35.0, -115.0, 168.0 - 22.0 * h, 8.0)
	f.limbs.head_bob = -0.045 * h
	f.limbs.head_tilt = 5.0 * Ease.sin_turns(t / 2.0)
	f.limbs.lift_l = 0.25 * h
	return f
