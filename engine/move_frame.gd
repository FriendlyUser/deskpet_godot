class_name MoveFrame
## One instant of a pose: the whole-body transform plus the limb angles.
##
## Dance moves return one of these for every moment of the move, and the brain blends
## them together. See [BodyPose] and [LimbPose] for what each part means.

## Where the body is and how it is turned or squashed.
var body: BodyPose
## The arms, legs and face (only used by rigged characters).
var limbs: LimbPose


## A frame made of [param with_body] and [param with_limbs] (themselves, not copies), or of the
## relaxed rest pose where they are left out. (A frame is made for every mate on every frame, so
## no pose is made only to be thrown away.)
func _init(with_body: BodyPose = null, with_limbs: LimbPose = null) -> void:
	body = with_body if with_body != null else BodyPose.new()
	limbs = with_limbs if with_limbs != null else LimbPose.new()


## Standing still in the relaxed rest pose.
static func neutral() -> MoveFrame:
	return MoveFrame.new()


## Returns an independent copy of this frame (its body and limbs are copied too).
func copy() -> MoveFrame:
	return MoveFrame.new(body.copy(), limbs.copy())


## Blends from frame [param a] (t = 0) to frame [param b] (t = 1).
static func blend(a: MoveFrame, b: MoveFrame, t: float) -> MoveFrame:
	return MoveFrame.new(BodyPose.blend(a.body, b.body, t), LimbPose.blend(a.limbs, b.limbs, t))
