extends DanceMove
## Star Jumps: jumping jacks, one per beat.


func _init() -> void:
	id = "starjump"
	display_name = "Star Jumps"
	beats = 4
	add_effect(1.0, Fx.STOMP)
	add_effect(2.0, Fx.STOMP)
	add_effect(3.0, Fx.STOMP)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, _dir: int) -> MoveFrame:
	var f := happy()
	var b := Ease.frac(t)
	var j := Ease.arc(b)  # 0 on the floor, 1 at the top of the jump
	f.body.y = 0.28 * j
	f.body.squash(0.14 * Ease.decay(b, 9.0) - 0.07 * j)
	f.body.scale_x *= 1.0 + 0.06 * j
	set_arms(f, 18.0 + 145.0 * j, 6.0, 18.0 + 145.0 * j, 6.0)
	f.limbs.leg_l = 3.0 + 30.0 * j
	f.limbs.leg_r = f.limbs.leg_l
	return f
