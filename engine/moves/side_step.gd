extends DanceMove
## Side Step: two steps one way, four back, two home, with a clap on each landing.

## Which way each of the eight steps goes: +1 or -1.
const STEP_DIRS := [1, 1, -1, -1, -1, -1, 1, 1]


func _init() -> void:
	id = "sidestep"
	display_name = "Side Step"
	beats = 8


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := happy()
	var i := clampi(int(floorf(t)), 0, 7)  # which step we are on
	var b := t - i                         # 0..1 through this step
	# Add up the steps already taken, then the part of the current one.
	var x := 0.0
	for k in range(i):
		x += STEP_DIRS[k]
	x += STEP_DIRS[i] * Ease.in_out(Ease.span(b, 0.0, 0.55))
	var hop := Ease.arc(Ease.span(b, 0.0, 0.55))
	var d: int = dir * STEP_DIRS[i]

	f.body.x = dir * 0.2 * x
	f.body.y = 0.07 * hop
	f.body.lean = d * 7.0 * hop
	f.body.squash(0.09 * Ease.decay(b - 0.55, 10.0) if b > 0.55 else -0.03 * hop)

	# Swing out the leg on the side we are stepping towards.
	if d > 0:
		f.limbs.leg_r = 3.0 + 24.0 * hop
		f.limbs.lift_r = 0.3 * hop
	else:
		f.limbs.leg_l = 3.0 + 24.0 * hop
		f.limbs.lift_l = 0.3 * hop

	var clap := Ease.arc(Ease.span(b, 0.5, 0.95))
	set_arms(f, lerpf(55.0, 30.0, clap), lerpf(40.0, -150.0, clap), lerpf(55.0, 30.0, clap), lerpf(40.0, -150.0, clap))
	f.limbs.head_tilt = d * 5.0 * hop
	return f
