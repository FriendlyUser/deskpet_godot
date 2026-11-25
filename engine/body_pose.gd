class_name BodyPose
## The whole-body part of a pose: where the character is and how it is turned or squashed.
##
## Every character can use this, whether it is drawn in code (like Remix) or made from
## pictures (like Kori), because it moves the drawing as a whole.
##
## Distances are measured in [b]character heights[/b], not pixels, so the same dance
## move looks right at every size. [code]y = 0.5[/code] means "half a body height above
## the floor".
##
## [b]Note for beginners:[/b] a BodyPose is an object, so two variables can point at the
## same one. Call [method copy] when you want an independent copy you can change safely.

## Sideways offset from where the move started (positive is to the right).
var x := 0.0
## Height above the floor.
var y := 0.0
## Rotation about the feet, in degrees. Positive tips the head to the right.
var lean := 0.0
## Rotation about the middle of the body, in degrees (flips and cartwheels).
var spin := 0.0
## Pretend 3D turn about the up-and-down axis, in degrees (twirls). 90 shows the edge.
var turn := 0.0
## Horizontal size multiplier (1 = normal).
var scale_x := 1.0
## Vertical size multiplier (1 = normal).
var scale_y := 1.0
## Horizontal shear. Positive pushes the head to the right while the feet stay put.
var skew := 0.0
## Which way to face: +1 right, -1 left, 0 leaves the current facing alone.
var facing := 0


## A pose that changes nothing: standing still at full size.
static func identity() -> BodyPose:
	return BodyPose.new()


## Squashes (positive [param amount]: shorter and wider) or stretches
## (negative: taller and thinner) the body, like a rubber ball.
func squash(amount: float) -> void:
	scale_y *= 1.0 - amount
	scale_x *= 1.0 + amount * 0.7


## Returns an independent copy of this pose.
func copy() -> BodyPose:
	var p := BodyPose.new()
	p.x = x
	p.y = y
	p.lean = lean
	p.spin = spin
	p.turn = turn
	p.scale_x = scale_x
	p.scale_y = scale_y
	p.skew = skew
	p.facing = facing
	return p


## This pose with the sideways travel removed and full rotations unwound.
## Used as the starting point when blending from one move into the next.
func settled() -> BodyPose:
	var p := copy()
	p.x = 0.0
	p.spin = Ease.wrap_degrees(spin)
	p.turn = Ease.wrap_degrees(turn)
	return p


## Blends from pose [param a] (t = 0) to pose [param b] (t = 1).
static func blend(a: BodyPose, b: BodyPose, t: float) -> BodyPose:
	var p := BodyPose.new()
	p.x = lerpf(a.x, b.x, t)
	p.y = lerpf(a.y, b.y, t)
	p.lean = lerpf(a.lean, b.lean, t)
	p.spin = lerpf(a.spin, b.spin, t)
	p.turn = lerpf(a.turn, b.turn, t)
	p.scale_x = lerpf(a.scale_x, b.scale_x, t)
	p.scale_y = lerpf(a.scale_y, b.scale_y, t)
	p.skew = lerpf(a.skew, b.skew, t)
	p.facing = b.facing if b.facing != 0 else a.facing
	return p
