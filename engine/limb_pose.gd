class_name LimbPose
## Arm, leg, head and face settings for characters that have a skeleton ("rigged"
## characters), such as Remix, who is drawn in code.
##
## Picture-based characters (like Kori) ignore this and only use [BodyPose].
## Angles are in degrees.
##
## A new LimbPose starts in the relaxed "rest" pose: arms hanging loosely, eyes open.

## The facial expressions a rigged character can show.
enum Face { NORMAL, HAPPY, WIDE, SLEEPY, DIZZY, WINK, COOL, LOVE }

## Left shoulder angle: 0 hangs straight down, 90 points out sideways, 180 points up.
var arm_l := 12.0
## Right shoulder angle (same scale as [member arm_l]).
var arm_r := 12.0
## Left elbow bend, added to the shoulder angle. Negative folds the forearm in towards the chest.
var elbow_l := 10.0
## Right elbow bend.
var elbow_r := 10.0
## Left hip angle. Positive swings the leg outwards.
var leg_l := 3.0
## Right hip angle.
var leg_r := 3.0
## 0..1, how far the left foot is pulled up.
var lift_l := 0.0
## 0..1, how far the right foot is pulled up.
var lift_r := 0.0
## 0..1, lowers the hips (1 = sitting on the floor).
var crouch := 0.0
## Head rotation in degrees.
var head_tilt := 0.0
## Vertical head offset in character heights.
var head_bob := 0.0
## Where the eyes look, sideways, from -1 (left) to 1 (right).
var look_x := 0.0
## Where the eyes look, up and down, from -1 (down) to 1 (up).
var look_y := 0.0
## 0 = eyes shut, 1 = wide open.
var eye_open := 1.0
## The facial expression.
var face: Face = Face.NORMAL


## The relaxed standing pose.
static func rest() -> LimbPose:
	return LimbPose.new()


## Returns an independent copy of this pose.
func copy() -> LimbPose:
	var p := LimbPose.new()
	p.arm_l = arm_l
	p.arm_r = arm_r
	p.elbow_l = elbow_l
	p.elbow_r = elbow_r
	p.leg_l = leg_l
	p.leg_r = leg_r
	p.lift_l = lift_l
	p.lift_r = lift_r
	p.crouch = crouch
	p.head_tilt = head_tilt
	p.head_bob = head_bob
	p.look_x = look_x
	p.look_y = look_y
	p.eye_open = eye_open
	p.face = face
	return p


## Blends from pose [param a] (t = 0) to pose [param b] (t = 1).
## The face switches over half way, because expressions cannot be blended.
static func blend(a: LimbPose, b: LimbPose, t: float) -> LimbPose:
	var p := LimbPose.new()
	p.arm_l = lerpf(a.arm_l, b.arm_l, t)
	p.arm_r = lerpf(a.arm_r, b.arm_r, t)
	p.elbow_l = lerpf(a.elbow_l, b.elbow_l, t)
	p.elbow_r = lerpf(a.elbow_r, b.elbow_r, t)
	p.leg_l = lerpf(a.leg_l, b.leg_l, t)
	p.leg_r = lerpf(a.leg_r, b.leg_r, t)
	p.lift_l = lerpf(a.lift_l, b.lift_l, t)
	p.lift_r = lerpf(a.lift_r, b.lift_r, t)
	p.crouch = lerpf(a.crouch, b.crouch, t)
	p.head_tilt = lerpf(a.head_tilt, b.head_tilt, t)
	p.head_bob = lerpf(a.head_bob, b.head_bob, t)
	p.look_x = lerpf(a.look_x, b.look_x, t)
	p.look_y = lerpf(a.look_y, b.look_y, t)
	p.eye_open = lerpf(a.eye_open, b.eye_open, t)
	p.face = a.face if t < 0.5 else b.face
	return p
