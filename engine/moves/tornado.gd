extends DanceMove
## Tornado: four rapid spins rising off the floor, then a dizzy wobble.


func _init() -> void:
	id = "tornado"
	display_name = "Tornado"
	beats = 4
	add_effect(0.8, Fx.SPARKLE)
	add_effect(1.6, Fx.SPARKLE)
	add_effect(2.4, Fx.SPARKLE)
	add_effect(3.2, Fx.STOMP)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := happy()
	var lift := Ease.arc(Ease.span(t, 0.2, 3.2))
	var up := lerpf(12.0, 172.0, Ease.in_out(Ease.span(t, 0.0, 0.6)))
	f.body.turn = dir * 1440.0 * Ease.in_out_cubic(Ease.span(t, 0.0, 3.2))
	f.body.y = 0.38 * lift * lift
	f.body.scale_x *= 1.0 - 0.08 * lift
	f.body.scale_y *= 1.0 + 0.08 * lift
	set_arms(f, up, 6.0, up, 6.0)
	if t > 3.2:
		# Landed, and rather dizzy.
		var w := (t - 3.2) / 0.8
		var arms := lerpf(172.0, 70.0, Ease.in_out(w * 2.0))
		f.body.lean = 10.0 * sin(w * TAU * 2.0) * (1.0 - w)
		f.body.squash(0.10 * Ease.decay(w, 5.0) * Ease.in_out(Ease.span(w, 0.0, 0.1)))
		set_arms(f, arms, 6.0, arms, 6.0)
		f.limbs.head_tilt = -f.body.lean * 0.6
		f.limbs.face = LimbPose.Face.DIZZY
	return f
