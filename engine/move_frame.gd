class_name MoveFrame
## One instant of a pose: the whole-body transform plus the limb angles.
##
## Dance moves return one of these for every moment of the move, and the brain blends
## them together. See [BodyPose] and [LimbPose] for what each part means.

## Where the body is and how it is turned or squashed.
var body := BodyPose.new()
## The arms, legs and face (only used by rigged characters).
var limbs := LimbPose.new()


## Standing still in the relaxed rest pose.
static func neutral() -> MoveFrame:
	return MoveFrame.new()


## Returns an independent copy of this frame (its body and limbs are copied too).
func copy() -> MoveFrame:
	var f := MoveFrame.new()
	f.body = body.copy()
	f.limbs = limbs.copy()
	return f


## Blends from frame [param a] (t = 0) to frame [param b] (t = 1).
static func blend(a: MoveFrame, b: MoveFrame, t: float) -> MoveFrame:
	var f := MoveFrame.new()
	f.body = BodyPose.blend(a.body, b.body, t)
	f.limbs = LimbPose.blend(a.limbs, b.limbs, t)
	return f
