extends DrawnCharacter
## TEMPLATE: a character drawn in code. Copy this file to make your own.
##
## 1. Make a folder for your character in res://characters, for example
##    res://characters/blobby/ (lower case, no spaces: the folder name is the character's id).
## 2. Copy this file into it and rename the copy to character.gd. The name matters: the app
##    looks for a file called exactly character.gd.
## 3. Run the project. Your character is in the right-click menu under Character.
##    (Or open res://tools/character_preview.tscn and press F6 to see it dance on its own.)
##
## This one is "Blobby", a round little blob with stubby arms and legs. Everything about it
## is in this one file, so change anything you like and run again to see the result.
##
## HOW DRAWING WORKS
## [method paint] is called for every frame. It gets a Painter (p) and the pose (frame).
## You draw with the painter's shapes: p.oval, p.box, p.line, p.tube, p.arc, p.polygon.
## Sizes and positions are in "character units":
##   - 1.0 is the full height of the character,
##   - x = 0 is the middle, negative x is to the left,
##   - y = 0 is the floor between the feet, and y grows UPWARDS.
## So p.oval(RED, 0.0, 0.5, 0.1, 0.1) draws a red ball half way up the middle.
## Shapes are drawn in order, so draw the things at the back first.
##
## The pose (frame.limbs) tells you where the arms and legs are, which way the eyes look,
## and which face to pull. The dance moves set these for you; you only decide how they look.

# ---- Colours: change these to restyle the character -----------------------------------
const OUTLINE := Color("#2a1b3d")
const BODY := Color("#ffb347")
const BODY_SHADE := Color("#f08a24")
const BELLY := Color("#ffe0b0")
const LIMB := Color("#f08a24")
const EYE_WHITE := Color("#ffffff")
const PUPIL := Color("#2a1b3d")
const CHEEK := Color("#ff6f91")
const SHINE := Color("#ffffff80")  # the last two digits are the transparency: 80 is half

## How thick the outlines are, in character units.
const OUTLINE_WIDTH := 0.012


## Set up the character's details here.
func _init() -> void:
	display_name = "Blobby"   # the name in the menu
	preferred_height = 140.0  # how tall it is on screen at 100% size, in pixels
	aspect_ratio = 0.8        # its width divided by its height (used for its shadow)
	is_rigged = true          # true: the brain sends arm and leg angles for us to draw
	natural_facing = 1        # 1 if the drawing looks to the right, -1 if to the left
	mouth = Vector2(0.0, 0.38)  # where a treat is held: forward of the middle, up from the feet
	hat_width = 0.45          # how wide a hat it wears is, as a share of its height (see hat_spot)
	hat_height = 0.75         # how high the top of its head is, standing (where hat_spot puts a hat)
	main_colour = BODY        # the colour a colour variant turns into the variant's own colour


## Draws one frame of the character.
func paint(p: Painter, frame: CharacterFrame) -> void:
	var limbs := frame.limbs
	# Crouching lowers the body (limbs.crouch is 0 standing, 1 sitting on the floor).
	var body_y := 0.42 - 0.18 * limbs.crouch  # the middle of the round body

	# Back to front: legs, body, face, arms.
	_draw_leg(p, -1, body_y, limbs.leg_l, limbs.lift_l)
	_draw_leg(p, 1, body_y, limbs.leg_r, limbs.lift_r)
	_draw_body(p, body_y, frame)
	_draw_face(p, body_y + limbs.head_bob, limbs, frame.time)
	_draw_arm(p, -1, body_y, limbs.arm_l, limbs.elbow_l)
	_draw_arm(p, 1, body_y, limbs.arm_r, limbs.elbow_r)


## Where a hat sits, if the player gives it one: on the top of its round body (which goes down as it
## crouches, as in paint). x and y are in heights from the point between the feet, with y DOWN this
## time (so above the feet is below 0); then how wide the hat is, and how far it tilts (degrees).
func hat_spot(frame: CharacterFrame) -> Vector4:
	var top := 0.42 - 0.18 * frame.limbs.crouch + 0.33
	return Vector4(0.0, -top, hat_width, 0.0)


## The round body, with a lighter belly and a shine on top.
func _draw_body(p: Painter, body_y: float, frame: CharacterFrame) -> void:
	# Breathe a little: the body gets slightly wider and shorter, and back again.
	var breathe := 0.008 * sin(frame.time * 2.0)
	p.oval(BODY, 0.0, body_y, 0.34 + breathe, 0.33 - breathe, OUTLINE, OUTLINE_WIDTH)
	p.oval(BODY_SHADE, 0.0, body_y - 0.2, 0.2, 0.08)
	p.oval(BELLY, 0.0, body_y - 0.1, 0.2, 0.16)
	p.oval(SHINE, -0.14, body_y + 0.18, 0.07, 0.04)


## One leg. [param side] is -1 for the left leg and 1 for the right one.
## [param angle] swings it out sideways (degrees) and [param lift] (0..1) pulls the foot up.
func _draw_leg(p: Painter, side: int, body_y: float, angle: float, lift: float) -> void:
	var hip_x := side * 0.13
	var hip_y := body_y - 0.2
	var length := maxf(0.05, (hip_y - 0.04) * (1.0 - 0.5 * lift))
	var a := deg_to_rad(angle)
	# sin and cos turn the angle into a direction: straight down when the angle is 0.
	var foot_x := hip_x + side * sin(a) * length
	var foot_y := hip_y - cos(a) * length
	p.tube(LIMB, 0.07, hip_x, hip_y, foot_x, foot_y, OUTLINE, OUTLINE_WIDTH)
	p.oval(BODY_SHADE, foot_x + side * 0.02, foot_y, 0.06, 0.035, OUTLINE, OUTLINE_WIDTH)


## One arm, made of an upper arm and a forearm with a round hand at the end.
## [param angle]: 0 hangs down, 90 points sideways, 180 points up. [param elbow] bends it.
func _draw_arm(p: Painter, side: int, body_y: float, angle: float, elbow: float) -> void:
	var shoulder_x := side * 0.3
	var shoulder_y := body_y + 0.02
	var a1 := deg_to_rad(angle)
	var a2 := deg_to_rad(angle + elbow)
	var elbow_x := shoulder_x + side * sin(a1) * 0.12
	var elbow_y := shoulder_y - cos(a1) * 0.12
	var hand_x := elbow_x + side * sin(a2) * 0.11
	var hand_y := elbow_y - cos(a2) * 0.11
	p.tube(LIMB, 0.06, shoulder_x, shoulder_y, elbow_x, elbow_y, OUTLINE, OUTLINE_WIDTH)
	p.tube(LIMB, 0.06, elbow_x, elbow_y, hand_x, hand_y, OUTLINE, OUTLINE_WIDTH)
	p.oval(BODY, hand_x, hand_y, 0.045, 0.045, OUTLINE, OUTLINE_WIDTH)


## The eyes, cheeks and mouth. Each [enum LimbPose.Face] gets its own expression.
func _draw_face(p: Painter, body_y: float, limbs: LimbPose, time: float) -> void:
	# The face slides a little towards where the eyes are looking.
	var look_x := limbs.look_x * 0.03
	var look_y := limbs.look_y * 0.02
	var eye_y := body_y + 0.08 + look_y
	var mouth_y := body_y - 0.04 + look_y
	var left_x := -0.1 + look_x
	var right_x := 0.1 + look_x

	# Rosy cheeks, whatever the expression.
	p.oval(CHEEK, left_x - 0.06, mouth_y + 0.03, 0.035, 0.02)
	p.oval(CHEEK, right_x + 0.06, mouth_y + 0.03, 0.035, 0.02)

	match limbs.face:
		LimbPose.Face.HAPPY, LimbPose.Face.LOVE:
			# Happy eyes are upside-down U shapes; the mouth is a wide smile.
			p.arc(PUPIL, 0.02, left_x, eye_y - 0.01, 0.035, 0.035, 20.0, 160.0)
			p.arc(PUPIL, 0.02, right_x, eye_y - 0.01, 0.035, 0.035, 20.0, 160.0)
			p.arc(PUPIL, 0.02, look_x, mouth_y + 0.02, 0.06, 0.05, 200.0, 340.0)
		LimbPose.Face.SLEEPY:
			p.line(PUPIL, 0.018, left_x - 0.035, eye_y, left_x + 0.035, eye_y)
			p.line(PUPIL, 0.018, right_x - 0.035, eye_y, right_x + 0.035, eye_y)
			p.oval(PUPIL, look_x, mouth_y, 0.015, 0.012)
		LimbPose.Face.DIZZY:
			# Spinning spiral eyes: arcs that turn with time.
			var turn := fmod(time * 400.0, 360.0)
			p.arc(PUPIL, 0.015, left_x, eye_y, 0.035, 0.035, turn, turn + 300.0)
			p.arc(PUPIL, 0.015, right_x, eye_y, 0.035, 0.035, -turn, -turn + 300.0)
			p.arc(PUPIL, 0.018, look_x, mouth_y, 0.04, 0.02, 200.0, 340.0)
		_:
			# Normal, wide, cool and wink all use round eyes here. Try giving each its own!
			var open := maxf(limbs.eye_open, 0.1)  # 0 = shut (blinking), 1 = open
			var size := 1.25 if limbs.face == LimbPose.Face.WIDE else 1.0
			p.oval(EYE_WHITE, left_x, eye_y, 0.045 * size, 0.055 * size * open, OUTLINE, OUTLINE_WIDTH)
			p.oval(EYE_WHITE, right_x, eye_y, 0.045 * size, 0.055 * size * open, OUTLINE, OUTLINE_WIDTH)
			if open > 0.3:
				p.oval(PUPIL, left_x + look_x * 0.5, eye_y, 0.022, 0.028 * open)
				p.oval(PUPIL, right_x + look_x * 0.5, eye_y, 0.022, 0.028 * open)
			p.arc(PUPIL, 0.018, look_x, mouth_y + 0.015, 0.035, 0.03, 210.0, 330.0)
