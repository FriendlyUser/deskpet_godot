extends DanceMove
## Moonwalk: glide backwards while facing the other way, then spin and point.


func _init() -> void:
	id = "moonwalk"
	display_name = "Moonwalk"
	beats = 8
	travels = true
	add_effect(7.1, Fx.SPARKLE)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := MoveFrame.neutral()
	f.limbs.face = LimbPose.Face.COOL
	var g := minf(t, 6.0)
	# Travel in pulses (the sine), not at a steady speed, so it reads as steps.
	f.body.x = dir * 0.24 * (g - 0.14 * sin(g * TAU))
	f.body.facing = -dir
	if t < 6.0:
		var s := Ease.sin_turns(t)
		f.body.lean = -dir * 7.0
		f.body.squash(0.025 * Ease.sin_turns(t * 2.0))
		f.limbs.leg_l = 4.0 + 12.0 * maxf(0.0, s)
		f.limbs.lift_l = 0.35 * maxf(0.0, s)
		f.limbs.leg_r = 4.0 + 12.0 * maxf(0.0, -s)
		f.limbs.lift_r = 0.35 * maxf(0.0, -s)
		set_arms(f, 22.0 + 14.0 * s, 25.0, 22.0 - 14.0 * s, 25.0)
		f.limbs.head_tilt = -dir * 4.0
	else:
		# The last two beats: spin round once and strike a pose.
		var u := (t - 6.0) / 2.0
		var k := Ease.out_back(Ease.span(u, 0.55, 0.75))
		f.body.turn = 360.0 * Ease.in_out(Ease.span(u, 0.0, 0.55))
		f.body.y = 0.08 * Ease.arc(Ease.span(u, 0.0, 0.55))
		f.body.lean = lerpf(-dir * 7.0, dir * 8.0, k)
		f.body.squash(-0.05 * k)
		set_arms(f, lerpf(22.0, 32.0, k), lerpf(25.0, -112.0, k), lerpf(22.0, 162.0, k), lerpf(25.0, 0.0, k))
		f.limbs.head_tilt = dir * 6.0 * k
	return f
