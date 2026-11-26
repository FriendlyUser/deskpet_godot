extends DanceMove
## Backflip: crouch, a full backwards somersault, and stick the landing.


func _init() -> void:
	id = "backflip"
	display_name = "Backflip"
	beats = 4
	add_effect(2.5, Fx.CONFETTI)
	add_effect(2.5, Fx.STOMP)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := MoveFrame.neutral()
	if t < 1.0:
		# Crouch down, ready to jump.
		var a := Ease.in_out(t)
		f.body.squash(0.24 * a)
		set_arms(f, lerpf(12.0, 35.0, a), lerpf(10.0, -30.0, a), lerpf(12.0, 35.0, a), lerpf(10.0, -30.0, a))
		f.limbs.crouch = 0.35 * a
		f.limbs.face = LimbPose.Face.WIDE
	elif t < 2.5:
		# In the air: a parabola up and down while spinning a full turn.
		var u := (t - 1.0) / 1.5
		var launch := lerpf(0.24, -0.12, Ease.in_out(Ease.span(u, 0.0, 0.15)))
		var tuck := 0.08 * Ease.arc(u)
		var up := lerpf(35.0, 170.0, Ease.in_out(Ease.span(u, 0.0, 0.2)))
		f.body.y = 0.6 * 4.0 * u * (1.0 - u)
		f.body.spin = -dir * 360.0 * Ease.in_out(u)
		f.body.squash(lerpf(launch, tuck, Ease.in_out(Ease.span(u, 0.15, 0.5))))
		set_arms(f, up, 10.0, up, 10.0)
		f.limbs.crouch = 0.35 * (1.0 - Ease.span(u, 0.0, 0.15))
		f.limbs.lift_l = 0.6 * Ease.arc(u)
		f.limbs.lift_r = f.limbs.lift_l
		f.limbs.face = LimbPose.Face.WIDE
	elif t < 3.2:
		# Landing: a springy wobble that dies away.
		var v := (t - 2.5) / 0.7
		f.body.squash(0.26 * Ease.decay(v, 3.5) * cos(v * 8.0) * Ease.in_out(Ease.span(v, 0.0, 0.1)))
		set_arms(f, lerpf(170.0, 150.0, v), 10.0, lerpf(170.0, 150.0, v), 10.0)
		f.limbs.crouch = 0.3 * Ease.decay(v, 4.0) * Ease.in_out(Ease.span(v, 0.0, 0.1))
		f.limbs.face = LimbPose.Face.HAPPY
	else:
		# Ta-da, with a little bounce.
		var w := (t - 3.2) / 0.8
		f.body.y = 0.06 * Ease.arc(w)
		set_arms(f, 150.0, 10.0, 150.0, 10.0)
		f.limbs.face = LimbPose.Face.HAPPY
	return f
