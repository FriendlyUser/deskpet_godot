extends DrawnCharacter
## Remix: a small DJ robot in a hoodie, drawn entirely in code so it stays sharp at any
## size and every limb can be posed by the choreography.
##
## All measurements are fractions of the character's height, with y pointing up from the
## point between the feet (see [Painter]). The drawing order is back to front: legs, body,
## arms, then the head on top.
##
## This is the character every other one falls back to if it cannot be loaded, so it must
## always work. It is also the best example to learn from when you make your own drawn
## character (start from [code]res://characters/_templates/drawn_character_template.gd[/code]).

# ---- Colours ----
const OUTLINE := Color("#15162e")
const SHELL := Color("#5a5fcf")
const SHELL_LIGHT := Color("#8388f2")
const VISOR := Color("#0e1024")
const GLOSS := Color("#ffffff26")
const LED := Color("#ff7adb")
const LED_GLOW := Color("#ff5fd24c")
const HOODIE := Color("#20c9b5")
const HOODIE_DARK := Color("#14998b")
const LIMB := Color("#2b2e55")
const WHITE := Color("#f4f5fb")
const GREY := Color("#c3c7de")
const PINK := Color("#ff5fd2")
## The five bars of the chest equaliser.
const EQ_BARS := [Color("#ff5fd2"), Color("#ffe45c"), Color("#3cf2ff"), Color("#8cff7a"), Color("#ff8a5c")]

## Thickness of the dark outline round every part.
const OUTLINE_WIDTH := 0.013
## How far above the middle of his head the top of his headphones' band is, where a hat sits.
const HAT_ABOVE := 0.26


func _init() -> void:
	display_name = "Remix the DJ"
	aspect_ratio = 0.66
	preferred_height = 150.0
	mouth = Vector2(0.0, 0.64)  # (where a treat is eaten: the middle of the face, below the visor's eyes)
	is_rigged = true
	pixel_art = false
	natural_facing = 1
	# Standing still, only the chest equaliser moves by itself, and slowly: a bar's top at most
	# 0.042 x 0.12 x 2.3 = 0.0116 heights a second (see paint). Drawing Remix anew just often
	# enough for that (3.5 times a second at 150 pixels tall) looks the same as 10 times a second.
	ambient_speed = 0.0116
	hat_width = 0.42  # (a little narrower than his head, between the ear cups)
	hat_height = 0.95  # (the top of his headphones, standing: see hat_spot)
	main_colour = SHELL.lerp(HOODIE, 0.5)  # (his shell and his hoodie: what a colour variant turns)


## Draws Remix for one frame, standing upright and facing right (see [method DrawnCharacter.paint]).
func paint(p: Painter, frame: CharacterFrame) -> void:
	var limbs := frame.limbs
	# The hips drop when crouching; the body sits on the hips.
	var hip_y := 0.265 - 0.15 * limbs.crouch
	var torso_bottom := hip_y - 0.03
	var torso_top := _torso_top(limbs)  # (hip_y + 0.25)
	# A flash on every beat while dancing, used by the headphone lights.
	var pulse := frame.energy * exp(-Ease.frac(frame.beat) * 4.0)

	_draw_leg(p, -1, hip_y, limbs.leg_l, limbs.lift_l)
	_draw_leg(p, 1, hip_y, limbs.leg_r, limbs.lift_r)
	_draw_torso(p, torso_bottom, torso_top, frame)
	_draw_arm(p, -1, torso_top, limbs.arm_l, limbs.elbow_l)
	_draw_arm(p, 1, torso_top, limbs.arm_r, limbs.elbow_r)

	# The head pivots on the neck.
	p.push_rotation(0.0, torso_top - 0.01, limbs.head_tilt)
	_draw_head(p, torso_top + 0.175 + limbs.head_bob, limbs, pulse, frame.time)
	p.pop()


## One leg and its sneaker. [param side] is -1 for the left leg and +1 for the right.
func _draw_leg(p: Painter, side: int, hip_y: float, angle: float, lift: float) -> void:
	var full_length := 0.205
	var ankle_min := 0.058
	var a := angle * Ease.DEG
	var length := full_length * (1.0 - 0.55 * Ease.clamp01(lift))
	var c := maxf(cos(a), 0.25)
	# Telescopic legs: they shorten rather than poke through the floor when the hips drop.
	if hip_y - c * length < ankle_min:
		length = maxf(0.02, (hip_y - ankle_min) / c)

	var hip_x := side * 0.078
	var ax := hip_x + side * sin(a) * length
	var ay := hip_y - cos(a) * length
	p.tube(LIMB, 0.066, hip_x, hip_y, ax, ay, OUTLINE, OUTLINE_WIDTH)

	# Sneaker, toe turned out a little and following the leg when it swings wide.
	p.push_rotation(ax, ay, -side * angle * 0.55)
	var cx := ax + side * 0.022
	var cy := ay - 0.014
	p.box(WHITE, cx, cy, 0.168, 0.086, 0.04, OUTLINE, OUTLINE_WIDTH)
	p.line(PINK, 0.02, cx - 0.058, cy - 0.03, cx + 0.058, cy - 0.03)
	p.line(GREY, 0.011, cx - side * 0.012, cy + 0.02, cx + side * 0.03, cy + 0.02)
	p.line(GREY, 0.011, cx - side * 0.005, cy, cx + side * 0.04, cy)
	p.pop()


func _draw_torso(p: Painter, bottom: float, top: float, frame: CharacterFrame) -> void:
	var mid := (bottom + top) / 2.0
	var h := top - bottom
	p.box(HOODIE, 0.0, mid, 0.31, h, 0.085, OUTLINE, OUTLINE_WIDTH)
	# Hem and kangaroo pocket.
	p.box(HOODIE_DARK, 0.0, bottom + 0.028, 0.27, 0.034, 0.017)
	p.box(HOODIE_DARK, 0.0, bottom + 0.098, 0.17, 0.066, 0.03)

	# Chest equaliser: idles with a flicker, jumps with the beat while dancing.
	var eq_y := bottom + 0.19
	p.box(VISOR, 0.0, eq_y, 0.168, 0.074, 0.02)
	for i in range(5):
		var idle := 0.2 + 0.12 * sin(frame.time * 2.3 + i * 1.7)
		var live := 0.25 + 0.75 * absf(sin(frame.beat * PI + i * 0.9)) * (0.6 + 0.4 * sin(frame.time * 9.0 + i * 2.1))
		var level := Ease.clamp01(lerpf(idle, live, frame.energy))
		var bar_h := 0.012 + 0.042 * level
		var bar_color: Color = EQ_BARS[i]
		p.box(bar_color, (i - 2) * 0.028, eq_y - 0.027 + bar_h / 2.0, 0.018, bar_h, 0.005)

	# Hood bunched around the neck, with drawstrings that swing behind the motion.
	p.oval(HOODIE_DARK, 0.0, top + 0.002, 0.175, 0.052, OUTLINE, OUTLINE_WIDTH)
	var swing := frame.trail * Ease.DEG
	for side in [-1, 1]:
		var x: float = side * 0.05
		var y := top - 0.035
		var ex := x + sin(swing) * 0.085
		var ey := y - cos(swing) * 0.085
		p.line(WHITE, 0.014, x, y, ex, ey)
		p.oval(PINK, ex, ey, 0.013, 0.013)


## Where the top of his body is (his shoulders), in the painter's units: lower as he crouches.
static func _torso_top(limbs: LimbPose) -> float:
	return 0.265 - 0.15 * limbs.crouch + 0.25


## Where Remix's front (right) hand is, holding a fishing rod (see [method CharacterBase.grip]).
func grip(frame: CharacterFrame) -> Vector2:
	var limbs := frame.limbs
	var torso_top := _torso_top(limbs)
	var arm := _arm(1, torso_top, limbs.arm_r, limbs.elbow_r)
	# (The painter's y goes up; a grip's goes down.)
	return Vector2(arm[3].x, -arm[3].y)


## The white glove at the grip.
func grip_colour(_frame: CharacterFrame) -> Color:
	return WHITE


## Where his hat sits (see [method CharacterBase.hat_spot]): on the top of his headphones' band,
## turning with his head about his neck, as [method paint] turns it, and going down as he crouches.
func hat_spot(frame: CharacterFrame) -> Vector4:
	var limbs := frame.limbs
	var torso_top := _torso_top(limbs)
	# (The painter's y goes up; a hat spot's goes down.)
	var pivot := Vector2(0.0, -(torso_top - 0.01))
	var top := Vector2(0.0, -(torso_top + 0.175 + limbs.head_bob + HAT_ABOVE))
	var at := pivot + (top - pivot).rotated(limbs.head_tilt * Ease.DEG)
	return Vector4(at.x, at.y, hat_width, limbs.head_tilt)


## Where one arm's shoulder, elbow, wrist and hand are, in the painter's units: [param side] is -1
## (left) or +1 (right).
func _arm(side: int, torso_top: float, angle: float, elbow: float) -> Array[Vector2]:
	# Raised arms fan out into a V and stretch a little so the hands clear the big head.
	var shoulder := angle if angle <= 110.0 else 110.0 + (angle - 110.0) * 0.6
	var stretch := 1.0 + 0.45 * Ease.span(shoulder, 95.0, 150.0)
	var upper := 0.15 * stretch
	var fore := 0.14 * stretch
	var a1 := shoulder * Ease.DEG
	var a2 := (shoulder + elbow) * Ease.DEG
	var s := Vector2(side * 0.16, torso_top - 0.055)
	var e := s + Vector2(side * sin(a1) * upper, -cos(a1) * upper)
	var w := e + Vector2(side * sin(a2) * fore, -cos(a2) * fore)
	var hand := w + Vector2(side * sin(a2) * 0.03, -cos(a2) * 0.03)
	return [s, e, w, hand]


## One arm in a hoodie sleeve with a round white glove. [param side] is -1 (left) or +1 (right).
func _draw_arm(p: Painter, side: int, torso_top: float, angle: float, elbow: float) -> void:
	var arm := _arm(side, torso_top, angle, elbow)
	var sx := arm[0].x
	var sy := arm[0].y
	var ex := arm[1].x
	var ey := arm[1].y
	var wx := arm[2].x
	var wy := arm[2].y
	var hx := arm[3].x
	var hy := arm[3].y

	# Outline pass first so the two sleeve segments read as one shape.
	p.line(OUTLINE, 0.074 + OUTLINE_WIDTH * 2.0, sx, sy, ex, ey)
	p.line(OUTLINE, 0.074 + OUTLINE_WIDTH * 2.0, ex, ey, wx, wy)
	p.line(HOODIE, 0.074, sx, sy, ex, ey)
	p.line(HOODIE, 0.074, ex, ey, wx, wy)
	# Cuff.
	p.line(HOODIE_DARK, 0.078, lerpf(ex, wx, 0.8), lerpf(ey, wy, 0.8), wx, wy)
	p.oval(WHITE, hx, hy, 0.047, 0.047, OUTLINE, OUTLINE_WIDTH)


func _draw_head(p: Painter, cy: float, limbs: LimbPose, pulse: float, time: float) -> void:
	# Headphone band behind the shell.
	p.arc(OUTLINE, 0.042 + OUTLINE_WIDTH * 2.0, 0.0, cy + 0.01, 0.275, 0.215, 12.0, 168.0)
	p.arc(WHITE, 0.042, 0.0, cy + 0.01, 0.275, 0.215, 12.0, 168.0)

	p.box(SHELL, 0.0, cy, 0.50, 0.36, 0.125, OUTLINE, OUTLINE_WIDTH)
	p.box(SHELL_LIGHT, 0.0, cy + 0.148, 0.34, 0.028, 0.014)

	# The visor, with two streaks of shine.
	var vy := cy - 0.008
	p.box(VISOR, 0.0, vy, 0.405, 0.24, 0.085)
	p.line(GLOSS, 0.022, -0.155, vy + 0.07, -0.10, vy + 0.094)
	p.line(GLOSS, 0.014, -0.075, vy + 0.098, -0.06, vy + 0.101)

	_draw_face(p, vy, limbs, time)

	# Ear cups in front, with a ring that throbs on the beat.
	for side in [-1, 1]:
		var x: float = side * 0.262
		p.box(WHITE, x, cy - 0.005, 0.095, 0.18, 0.045, OUTLINE, OUTLINE_WIDTH)
		var glow := 0.022 + 0.014 * pulse
		p.oval(LED_GLOW, x, cy - 0.005, glow + 0.016, 0.05 + glow * 0.9)
		p.oval(PINK, x, cy - 0.005, 0.02 + 0.006 * pulse, 0.048 + 0.008 * pulse)


# ---- LED face ---------------------------------------------------------------------
# Every LED shape is drawn twice: a wide see-through glow, then the bright line on top.

func _led_line(p: Painter, width: float, x1: float, y1: float, x2: float, y2: float) -> void:
	p.line(LED_GLOW, width * 2.6, x1, y1, x2, y2)
	p.line(LED, width, x1, y1, x2, y2)


func _led_arc(p: Painter, width: float, cx: float, cy: float, rx: float, ry: float, from: float, to: float) -> void:
	p.arc(LED_GLOW, width * 2.6, cx, cy, rx, ry, from, to)
	p.arc(LED, width, cx, cy, rx, ry, from, to)


func _led_box(p: Painter, cx: float, cy: float, w: float, h: float) -> void:
	var r := minf(w, h) / 2.0
	p.box(LED_GLOW, cx, cy, w + 0.034, h + 0.034, r + 0.017)
	p.box(LED, cx, cy, w, h, r)


func _led_heart(p: Painter, cx: float, cy: float, s: float) -> void:
	for layer in [[LED_GLOW, 1.45], [LED, 1.0]]:
		var color: Color = layer[0]
		var r: float = s * 0.3 * layer[1]
		# Two round lobes and a triangle pointing down.
		p.oval(color, cx - r * 0.85, cy + r * 0.45, r, r)
		p.oval(color, cx + r * 0.85, cy + r * 0.45, r, r)
		p.polygon(color, PackedVector2Array([
			Vector2(cx - r * 1.78, cy + r * 0.12),
			Vector2(cx + r * 1.78, cy + r * 0.12),
			Vector2(cx, cy - r * 1.85),
		]))


func _draw_face(p: Painter, vy: float, limbs: LimbPose, time: float) -> void:
	var stroke := 0.02
	# The whole face shifts a little towards where the eyes are looking.
	var look_x := limbs.look_x * 0.022
	var look_y := limbs.look_y * 0.014
	var ey := vy + 0.022 + look_y
	var my := vy - 0.058 + look_y * 0.5
	var open := maxf(limbs.eye_open, 0.12)
	var ex_l := -0.095 + look_x
	var ex_r := 0.095 + look_x
	var mx := look_x * 0.6

	match limbs.face:
		LimbPose.Face.HAPPY:
			_led_arc(p, stroke, ex_l, ey - 0.018, 0.036, 0.04, 20.0, 160.0)
			_led_arc(p, stroke, ex_r, ey - 0.018, 0.036, 0.04, 20.0, 160.0)
			# Open-mouthed grin: a filled "D" lying on its back (flat on top, round below).
			p.oval(LED_GLOW, mx, my + 0.004, 0.06, 0.045)
			var grin := PackedVector2Array()
			for i in range(13):
				var a := PI * i / 12.0
				grin.append(Vector2(mx + 0.044 * cos(a), my + 0.016 - 0.042 * sin(a)))
			p.polygon(LED, grin)

		LimbPose.Face.WIDE:
			_led_arc(p, stroke, ex_l, ey, 0.036, 0.042, 0.0, 360.0)
			_led_arc(p, stroke, ex_r, ey, 0.036, 0.042, 0.0, 360.0)
			_led_arc(p, stroke * 0.9, mx, my, 0.018, 0.02, 0.0, 360.0)

		LimbPose.Face.SLEEPY:
			_led_line(p, stroke, ex_l - 0.034, ey - 0.008, ex_l + 0.034, ey - 0.016)
			_led_line(p, stroke, ex_r - 0.034, ey - 0.016, ex_r + 0.034, ey - 0.008)
			_led_arc(p, stroke * 0.8, mx, my + 0.004, 0.014, 0.012, 0.0, 360.0)

		LimbPose.Face.DIZZY:
			# Crossed-out eyes that wobble, and a zig-zag mouth.
			for x in [ex_l, ex_r]:
				var wob: float = sin(time * 14.0 + x * 20.0) * 0.006
				_led_line(p, stroke, x - 0.03, ey + 0.03 + wob, x + 0.03, ey - 0.03 - wob)
				_led_line(p, stroke, x - 0.03, ey - 0.03 - wob, x + 0.03, ey + 0.03 + wob)
			for i in range(4):
				var x0 := mx - 0.048 + i * 0.024
				var up := 0.012 if i % 2 == 0 else -0.012
				_led_line(p, stroke * 0.8, x0, my - up, x0 + 0.024, my + up)

		LimbPose.Face.WINK:
			_led_box(p, ex_l, ey, 0.056, 0.094 * open)
			_led_arc(p, stroke, ex_r, ey - 0.018, 0.036, 0.04, 20.0, 160.0)
			_led_arc(p, stroke, mx, my + 0.022, 0.042, 0.034, 205.0, 335.0)

		LimbPose.Face.COOL:
			# Visor shades: one solid bar with a notch for the nose, and a smirk.
			_led_box(p, look_x, ey, 0.30, 0.062)
			p.box(VISOR, look_x, ey - 0.024, 0.036, 0.03, 0.012)
			p.line(VISOR, 0.012, ex_l - 0.03, ey + 0.012, ex_l + 0.012, ey + 0.012)
			p.line(VISOR, 0.012, ex_r - 0.012, ey + 0.012, ex_r + 0.03, ey + 0.012)
			_led_line(p, stroke * 0.9, mx - 0.03, my - 0.006, mx + 0.034, my + 0.012)

		LimbPose.Face.LOVE:
			_led_heart(p, ex_l, ey, 0.085 * (0.5 + 0.5 * open))
			_led_heart(p, ex_r, ey, 0.085 * (0.5 + 0.5 * open))
			_led_arc(p, stroke, mx, my + 0.022, 0.042, 0.034, 205.0, 335.0)

		_:
			# Normal: two tall pill eyes and a small smile.
			_led_box(p, ex_l, ey, 0.056, 0.094 * open)
			_led_box(p, ex_r, ey, 0.056, 0.094 * open)
			_led_arc(p, stroke * 0.9, mx, my + 0.018, 0.034, 0.024, 210.0, 330.0)
