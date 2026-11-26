extends DanceMove
## Shuffle: the running man, quick alternating knees, turning round half way.


func _init() -> void:
	id = "shuffle"
	display_name = "Shuffle"
	beats = 4


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var f := happy()
	var s := Ease.sin_turns(t)
	f.body.x = 0.05 * Ease.sin_turns(t / 2.0)
	f.body.y = 0.035 * absf(s)
	f.body.lean = 4.0 * s
	f.body.squash(0.035 * Ease.cos_turns(t * 2.0))
	# Face one way for two beats, then the other.
	f.body.facing = dir if int(floorf(t / 2.0)) % 2 == 0 else -dir
	f.limbs.leg_l = 3.0 + 20.0 * maxf(0.0, s)
	f.limbs.lift_l = 0.6 * maxf(0.0, s)
	f.limbs.leg_r = 3.0 + 20.0 * maxf(0.0, -s)
	f.limbs.lift_r = 0.6 * maxf(0.0, -s)
	set_arms(f, 45.0 - 30.0 * s, 70.0, 45.0 + 30.0 * s, 70.0)
	return f
