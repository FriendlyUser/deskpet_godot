extends DanceMove
## Cartwheel: a sideways wheel across the floor.


func _init() -> void:
	id = "cartwheel"
	display_name = "Cartwheel"
	beats = 4
	travels = true
	add_effect(2.6, Fx.STOMP)
	add_effect(2.6, Fx.SPARKLE)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := happy()
	if t < 0.6:
		# Arms up, ready.
		var a := t / 0.6
		var up := lerpf(12.0, 170.0, Ease.in_out(a))
		f.body.lean = -dir * 6.0 * Ease.arc(a)
		f.body.squash(0.08 * Ease.arc(a))
		set_arms(f, up, 6.0, up, 6.0)
	elif t < 2.6:
		# Wheel over: travel and spin a full turn together.
		var u := (t - 0.6) / 2.0
		var e := Ease.in_out(u)
		f.body.x = dir * 1.15 * e
		f.body.spin = dir * 360.0 * e
		f.body.y = 0.10 * Ease.arc(u)
		set_arms(f, 170.0, 6.0, 170.0, 6.0)
		f.limbs.leg_l = 3.0 + 28.0 * Ease.arc(u)
		f.limbs.leg_r = f.limbs.leg_l
	else:
		# Land and bounce.
		var v := t - 2.6
		var arms := lerpf(170.0, 150.0, Ease.out_back(Ease.span(v, 0.05, 0.35)))
		f.body.x = dir * 1.15
		f.body.squash(0.15 * Ease.decay(v, 5.0) * cos(v * 9.0) * Ease.in_out(Ease.span(v, 0.0, 0.08)))
		f.body.y = 0.05 * Ease.arc(Ease.span(v, 0.5, 1.2))
		set_arms(f, arms, 6.0, arms, 6.0)
	return f
