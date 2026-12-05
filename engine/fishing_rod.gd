class_name FishingRod
## Where a fishing buddy's rod is: worked out the same way everywhere it is drawn (the mate's own
## window, the pond's window, a room) and where the float is placed, so the pieces line up.
##
## [b]Held.[/b] A buddy whose clip says where its hands are ([method CharacterBase.grip]: the
## "grip" of its fish_hold and fish_reel clips, or a drawn buddy's hand) holds the rod there. The
## rod runs from [constant BUTT] heights behind the grip to [constant LENGTH] heights ahead of it,
## [member angle] degrees above level, towards the way the buddy faces, and its tip bends down by
## [member bend] rod lengths while a fish (or a boot) pulls. It moves with the buddy's body (a hop,
## a lean). A fist in the colour of the hand there ([method CharacterBase.grip_colour]) is drawn
## over the handle, so the hand seems to hold it. Held up high (landing a catch, casting), it is
## never drawn steeper than the angle that keeps it clear of the buddy's face ([method steepest]).
## [br][b]Propped.[/b] A buddy that does not say (one made from pictures without fishing clips)
## props its rod on a forked stick stuck in the ground in front of it, the butt on the floor.
##
## The numbers are the buddy's heights and degrees, and must stay the same as ROD in
## tools/fishing_preview.py, which the artists use to place the hands.

const LENGTH := 1.0          ## From the grip to the tip.
const BUTT := 0.2            ## From the grip back to the end of the handle.
const HANDLE := 0.08         ## How far the cork handle goes on past the grip.
const REEL_AT := 0.07        ## Where the reel hangs under the rod, past the grip.
const REEL_R := 0.034        ## The reel's size.
const WIDTH := Vector2(0.024, 0.008)  ## Thick at the butt, thin at the tip.
const HOLD_ANGLE := 35.0     ## While waiting for a bite.
const REEL_ANGLE := 60.0     ## While reeling in.
const REEL_BEND := 0.22      ## How far the tip bends down while reeling in, in rod lengths.
const FIST_R := 0.042        ## The fist drawn over the handle at the grip.
const POINTS := 25           ## Points along the rod, from the butt to the tip.
## Propped: how far in front of the body the butt rests, in heights, and how far along the rod
## (from the butt) the forked stick holds it up.
const PROP_OUT := 0.08
const PROP_AT := 0.42

## One rod, placed: everything needed to draw it.
class Pose:
	## The rod from the butt to the tip ([constant POINTS] of them), in the canvas's pixels.
	var points := PackedVector2Array()
	## True while held in the buddy's hand; false while propped on its stick.
	var held := false
	## Where the hand is (held), in the canvas's pixels.
	var grip := Vector2.ZERO
	## The fist's colour (transparent: no fist) and size, in pixels.
	var fist := Color.TRANSPARENT
	var fist_r := 0.0
	## Propped: the stick, from the floor up to the fork under the rod.
	var stick_from := Vector2.ZERO
	var stick_to := Vector2.ZERO
	## The rod's thickness at the butt and at the tip, in pixels.
	var width := Vector2.ONE

	## The tip of the rod, where the line starts.
	func tip() -> Vector2:
		return points[points.size() - 1]

	## The point [param along] of the way from the butt to the tip (0 to 1).
	func at(along: float) -> Vector2:
		var i := clampf(along, 0.0, 1.0) * (points.size() - 1)
		var k := mini(int(i), points.size() - 2)
		return points[k].lerp(points[k + 1], i - k)


static var _frame := CharacterFrame.new()


## The rod of [param brain]'s buddy, [param character], drawn [param h] pixels tall with its feet
## at [param feet] (in the canvas's pixels: see [method MateView.feet_in_window]) at
## [param angle] degrees above level, bent by [param bend]. The fist round its handle is in the colour
## variant [param variant] ("" for the buddy's own colours: see [ColourVariants]), as the hand is.
static func pose(brain: MateBrain, character: CharacterBase, feet: Vector2, h: float, angle: float, bend: float,
		variant: String = "") -> Pose:
	var rod := Pose.new()
	rod.width = WIDTH * h
	var frame := frame_of(brain, h)
	var grip := character.grip(frame) if character != null else Vector2(NAN, NAN)
	var a := deg_to_rad(angle)
	var local := PackedVector2Array()
	if grip.is_finite():
		rod.held = true
		a = deg_to_rad(minf(angle, steepest(grip, character.face_round(frame.clip), character.natural_facing)))
		var xform := MateRenderer.character_transform(character, h, feet, brain.body, brain.facing)
		# In the picture's own pixels, before it is turned round: forward is the way it faces.
		var d := Vector2(character.natural_facing * cos(a), -sin(a))
		local = _curve(grip * h, d, h, bend)
		for i in range(local.size()):
			local[i] = xform * local[i]
		rod.grip = xform * (grip * h)
		var colour := character.grip_colour(frame)
		if colour.a > 0.0:
			rod.fist = ColourVariants.apply(colour, variant, character)
			rod.fist_r = FIST_R * h
	else:
		var aspect := clampf(character.aspect_ratio if character != null else 0.66, 0.3, 2.5)
		var butt := Vector2(feet.x + brain.facing * (0.5 * aspect + PROP_OUT) * h, feet.y - 0.02 * h)
		var d := Vector2(brain.facing * cos(a), -sin(a))
		local = _curve(butt + d * BUTT * h, d, h, bend)
		rod.grip = butt + d * BUTT * h
		rod.stick_to = butt + d * PROP_AT * h
		rod.stick_from = Vector2(rod.stick_to.x, feet.y)
	rod.points = local
	return rod


## How steep a rod held at [param grip] may be, in degrees above level, to keep clear of the face:
## [param grip] in character heights as [method CharacterBase.grip] gives it, [param face] as
## [method CharacterBase.face_round] gives it, for a character whose picture faces [param forward]
## (+1 right, -1 left). INF for a face below the rod as it waits for a bite; never below
## [constant HOLD_ANGLE], the angle it waits at (a face behind the buddy gives one past upright).
static func steepest(grip: Vector2, face: Vector3, forward: float) -> float:
	if face.z <= 0.0:
		return INF
	var to := Vector2(face.x - forward * grip.x, face.y + grip.y)  # (forward, up)
	var clear := face.z + WIDTH.x / 2.0  # (the rod is that thick)
	var reach := to.length()
	if reach <= clear:
		return HOLD_ANGLE  # (the hands are at the face: as low as it fishes)
	var middle := rad_to_deg(atan2(to.y, to.x))
	var half := rad_to_deg(asin(clear / reach))
	if middle + half <= HOLD_ANGLE:
		return INF
	return maxf(middle - half, HOLD_ANGLE)


## Where [param brain]'s rod tip is, in the mates' units (screen pixels on the desktop), at
## [param angle] degrees and [param bend]: for placing the float.
static func tip(brain: MateBrain, angle: float, bend: float) -> Vector2:
	return pose(brain, brain.get_character(), Vector2(brain.foot_x, brain.foot_y), brain.height, angle, bend).tip()


## The rod from the butt to the tip as a gentle curve (a straight line when [param bend] is 0),
## around [param grip] and pointing along [param d], [param h] pixels being one height.
static func _curve(grip: Vector2, d: Vector2, h: float, bend: float) -> PackedVector2Array:
	var butt := grip - d * BUTT * h
	var straight := grip + d * LENGTH * h
	# Bent: the tip comes down (towards the line) and the middle bows.
	var tip_at := straight + Vector2(0.0, bend * LENGTH * h)
	var mid := (butt + straight) / 2.0
	var out := PackedVector2Array()
	out.resize(POINTS)
	for i in range(POINTS):
		var t := float(i) / (POINTS - 1)
		out[i] = (1.0 - t) * (1.0 - t) * butt + 2.0 * (1.0 - t) * t * mid + t * t * tip_at
	return out


## What [param brain]'s character needs to know to say where its hands are now (the same object
## every time, filled in afresh; see [method MateView.current_frame]).
static func frame_of(brain: MateBrain, h: float) -> CharacterFrame:
	_frame.clip = brain.clip()
	_frame.clip_time = brain.clip_time
	_frame.limbs = brain.limbs
	_frame.time = brain.time
	_frame.beat = brain.beat
	_frame.energy = brain.energy
	_frame.trail = brain.trail
	_frame.height = h
	return _frame
