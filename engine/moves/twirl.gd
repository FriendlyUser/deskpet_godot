extends DanceMove
## Twirl: wind up, spin twice in the air, land in a ta-da pose.


func _init() -> void:
	id = "twirl"
	display_name = "Twirl"
	beats = 4
	add_effect(1.0, Fx.SPARKLE)
	add_effect(3.0, Fx.STOMP)


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := happy()
	if t < 1.0:
		# Beat 1: crouch and lean away, arms coming out.
		var a := Ease.arc(t)
		var c := Ease.in_out(t)
		f.body.squash(0.14 * a)
		f.body.lean = -6.0 * dir * a
		set_arms(f, lerpf(12.0, 80.0, c), 10.0, lerpf(12.0, 80.0, c), 10.0)
	elif t < 3.0:
		# Beats 2 and 3: two full turns in the air, arms rising.
		var u := (t - 1.0) / 2.0
		var up := lerpf(80.0, 168.0, Ease.in_out(Ease.span(u, 0.0, 0.3)))
		f.body.turn = dir * 720.0 * Ease.in_out(u)
		f.body.y = 0.16 * Ease.arc(u)
		f.body.squash(-0.07 * Ease.arc(u))
		set_arms(f, up, 10.0, up, 10.0)
	else:
		# Beat 4: land with a wobble, one hand on the hip, and a wink.
		var v := t - 3.0
		var k := Ease.out_back(Ease.span(v, 0.0, 0.3))
		f.body.squash(0.16 * Ease.decay(v, 6.0) * cos(v * 11.0))
		set_arms(f, lerpf(168.0, 38.0, k), lerpf(10.0, -115.0, k), lerpf(168.0, 160.0, k), 10.0)
		f.limbs.head_tilt = 8.0 * k
		f.limbs.face = LimbPose.Face.WINK
	return f
