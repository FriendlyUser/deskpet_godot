extends DanceMove
## Pop & Lock: snap into a new stiff pose on every beat.

## The eight poses, one per beat. See [method DanceMove.key] for what the numbers mean:
## lean, squash, left arm, left elbow, right arm, right elbow, head tilt.
var _keys: Array[MoveFrame] = []


func _init() -> void:
	id = "poplock"
	display_name = "Pop & Lock"
	beats = 8
	add_effect(7.0, Fx.SPARKLE)
	_keys.append(key(-12.0, 0.00, 165.0, 0.0, 25.0, 0.0, -8.0))
	_keys.append(key(12.0, 0.00, 25.0, 0.0, 165.0, 0.0, 8.0))
	_keys.append(key(0.0, 0.16, 90.0, 90.0, 90.0, 90.0, 0.0, LimbPose.Face.COOL, 0.0, 0.2))
	_keys.append(key(0.0, -0.08, 90.0, -90.0, 90.0, 90.0, -10.0))
	_keys.append(key(-8.0, 0.00, 90.0, 90.0, 90.0, -90.0, 10.0))
	_keys.append(key(9.0, 0.10, 40.0, -112.0, 150.0, 0.0, 12.0, LimbPose.Face.COOL, -0.08))
	_keys.append(key(0.0, 0.20, 30.0, -125.0, 30.0, -125.0, 0.0, LimbPose.Face.COOL, 0.0, 0.3))
	_keys.append(key(0.0, -0.12, 160.0, 0.0, 160.0, 0.0, 0.0, LimbPose.Face.HAPPY))


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(t: float, dir: int) -> MoveFrame:
	var i := clampi(int(floorf(t)), 0, 7)
	var b := t - i
	var from: MoveFrame = MoveFrame.neutral() if i == 0 else _keys[i - 1]
	# Snap from the previous pose into this one in the first fifth of the beat, overshooting a little.
	var f := MoveFrame.blend(from, _keys[i], Ease.out_back(Ease.span(b, 0.0, 0.22)))
	f.limbs.face = _keys[i].limbs.face
	f.limbs.eye_open = 1.0
	if i == 7:
		f.body.y = 0.12 * Ease.arc(Ease.span(b, 0.0, 0.8))
	if dir < 0:
		# Mirror the poses when dancing the other way.
		f.body.lean = -f.body.lean
		f.body.skew = -f.body.skew
	return f
