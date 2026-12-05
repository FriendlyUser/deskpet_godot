class_name MateRenderer
## Drawing shared by every mate: the character in its body pose, the shadow and party
## lights on the floor, and the particles. Used by [MateView] and the preview tool.
##
## All positions here are in pixels of the canvas being drawn on.
##
## Each function can be given a [ShapeBatch] ([param shapes]): the shapes then go into it, to be
## drawn later together with everything else in it, in one draw call ([MateView] draws the
## shadow, a character drawn in code and the sparkles like that). Without one, they are drawn
## straight away.

## The 4-pointed star used for sparkles, as points around (0, 0) with a radius of 1.
const STAR_K := 0.26


## Builds the whole-body transform for a [BodyPose]. The result works in a space with the
## feet at the origin; it still needs moving to where the feet are on screen.
## [param flip] is -1 to mirror the character, 1 otherwise.
static func body_transform(b: BodyPose, h: float, flip: float) -> Transform2D:
	# Fake 3D turn: squeeze the width by the cosine of the angle (90 degrees shows the edge).
	var turn := cos(b.turn * Ease.DEG)
	var m := Transform2D(Vector2(b.scale_x * turn * flip, 0.0), Vector2(0.0, b.scale_y), Vector2.ZERO)
	if b.skew != 0.0:
		# y is negative above the feet, so subtracting skew * y pushes the head to the right.
		m = Transform2D(Vector2(1.0, 0.0), Vector2(-b.skew, 1.0), Vector2.ZERO) * m
	if b.lean != 0.0:
		m = Transform2D(b.lean * Ease.DEG, Vector2.ZERO) * m
	if b.spin != 0.0:
		# Spin about the middle of the body rather than the feet.
		var centre := -0.5 * h * b.scale_y
		m = Transform2D(0.0, Vector2(0.0, centre)) * Transform2D(b.spin * Ease.DEG, Vector2.ZERO) \
				* Transform2D(0.0, Vector2(0.0, -centre)) * m
	return m


## The transform [param character] is drawn with, [param h] pixels tall with its feet at
## [param feet] (in the canvas's pixels), in the pose [param body], facing [param facing]: from the
## character's own space (its feet at the origin, as it is drawn before it is turned round, in
## pixels) to the canvas. Whatever goes with the body (its hat, the rod in its hand) uses the same,
## so it leans, spins, squashes and turns round with it.
static func character_transform(character: CharacterBase, h: float, feet: Vector2, body: BodyPose, facing: int) -> Transform2D:
	var flip := -1.0 if facing * character.natural_facing < 0 else 1.0
	return Transform2D(0.0, Vector2(feet.x, feet.y - body.y * h)) * body_transform(body, h, flip)


## Draws [param character] [param h] pixels tall with its feet at [param feet]. A character
## drawn in code adds its shapes to [param shapes], when given; anything else is drawn straight
## away, on top of what is in [param shapes] (which is drawn first).
static func draw_character(canvas: CanvasItem, character: CharacterBase, h: float, feet: Vector2,
		body: BodyPose, facing: int, frame: CharacterFrame, shapes: ShapeBatch = null) -> void:
	var xform := character_transform(character, h, feet, body, facing)
	if shapes != null and character is DrawnCharacter:
		(character as DrawnCharacter).add_shapes(shapes, canvas, xform, h, frame)
	else:
		if shapes != null:
			shapes.draw_on(canvas)
		character.draw_character(canvas, xform, h, frame)
	# (No transform from here on. The same as canvas.draw_set_transform_matrix, without its check
	# that this is inside _draw(), so a test can draw a character without a screen.)
	RenderingServer.canvas_item_add_set_transform(canvas.get_canvas_item(), Transform2D.IDENTITY)


## A soft contact shadow, plus a pulsing pool of coloured light while dancing.
## [param lift] is how far above the floor the feet are, in character heights.
static func draw_floor(canvas: CanvasItem, floor_point: Vector2, h: float, aspect: float, lift: float,
		energy: float, beat: float, shapes: ShapeBatch = null) -> void:
	var near := 1.0 - Ease.clamp01(lift / 1.6)
	if near <= 0.01:
		return
	var rx := (0.2 + 0.2 * aspect) * h * (0.6 + 0.4 * near)
	var ry := rx * 0.2
	var batch := shapes if shapes != null else ShapeBatch.new()

	if energy > 0.02:
		var colour := ParticleSystem.neon(int(absf(floorf(beat))))
		var hit := exp(-Ease.frac(beat) * 3.5)
		_ellipse(batch, floor_point, rx * (1.5 + 0.25 * hit), ry * (1.5 + 0.25 * hit),
			_faded(colour, energy * (0.10 + 0.14 * hit)))
		_ellipse(batch, floor_point, rx * 1.1, ry * 1.1, _faded(colour, energy * (0.16 + 0.22 * hit)))
	_ellipse(batch, floor_point, rx, ry, _faded(Color.BLACK, 0.24 * near))
	if shapes == null:
		batch.draw_on(canvas)


## Draws one particle at [param at] (canvas pixels). [param h] is the character height.
static func draw_particle(canvas: CanvasItem, p: Particle, at: Vector2, h: float, shapes: ShapeBatch = null) -> void:
	var batch := shapes if shapes != null else ShapeBatch.new()
	_add_particle(batch, p, at, h)
	if shapes == null:
		batch.draw_on(canvas)
		# (No transform from here on, even when nothing was drawn.)
		RenderingServer.canvas_item_add_set_transform(canvas.get_canvas_item(), Transform2D.IDENTITY)


## Adds the shapes of one particle at [param at] (canvas pixels) to [param batch].
static func _add_particle(batch: ShapeBatch, p: Particle, at: Vector2, h: float) -> void:
	var age := p.age()
	var size := p.size * h
	var fade := Ease.clamp01(minf(age * 8.0, (1.0 - age) * 2.5))
	match p.kind:
		Particle.Kind.NOTE:
			# A quaver: a round head and a stem with a flag, bobbing as it floats up.
			var drift := sin(age * 7.0 + p.wobble) * size * 0.5
			var place := Transform2D(p.rot + sin(age * 5.0 + p.wobble) * 0.25, Vector2(at.x + drift, at.y))
			var colour := _faded(p.color, fade)
			batch.add_fill(Painter.ellipse_pixels(Vector2.ZERO, size * 0.5, size * 0.38), colour, place)
			batch.add_fill(Painter.capsule_pixels(Vector2(size * 0.42, 0.0), Vector2(size * 0.42, -size * 1.5), size * 0.1), colour, place)
			batch.add_fill(Painter.capsule_pixels(Vector2(size * 0.42, -size * 1.5), Vector2(size * 0.98, -size * 1.1), size * 0.1), colour, place)

		Particle.Kind.STAR:
			var s := size * (0.4 + 0.6 * sin(Ease.clamp01(age) * PI))
			batch.add_fill(_star_points(s), _faded(p.color, fade), Transform2D(p.rot, at))

		Particle.Kind.HEART:
			var drift := sin(age * 6.0 + p.wobble) * size * 0.4
			var s := size * (0.5 + 0.5 * Ease.out_back(age * 4.0))
			batch.add_fill(_heart_points(s), _faded(p.color, fade), Transform2D(0.0, Vector2(at.x + drift, at.y)))

		Particle.Kind.ZZZ:
			var s := size * (0.6 + 0.9 * age)
			var x := at.x + sin(age * 5.0 + p.wobble) * size * 0.4
			var y := at.y
			var radius := maxf(1.0, s * 0.22) / 2.0
			var colour := _faded(p.color, fade * 0.9)
			batch.add_fill(Painter.capsule_pixels(Vector2(x - s / 2.0, y - s / 2.0), Vector2(x + s / 2.0, y - s / 2.0), radius), colour)
			batch.add_fill(Painter.capsule_pixels(Vector2(x + s / 2.0, y - s / 2.0), Vector2(x - s / 2.0, y + s / 2.0), radius), colour)
			batch.add_fill(Painter.capsule_pixels(Vector2(x - s / 2.0, y + s / 2.0), Vector2(x + s / 2.0, y + s / 2.0), radius), colour)

		Particle.Kind.CONFETTI:
			# Squeezing one side by a sine makes the flat paper look as if it is tumbling.
			var tumble := sin(p.rot * 1.7 + p.wobble)
			var points := PackedVector2Array([
				Vector2(-size / 2.0, -size * 0.32 * tumble), Vector2(size / 2.0, -size * 0.32 * tumble),
				Vector2(size / 2.0, size * 0.32 * tumble), Vector2(-size / 2.0, size * 0.32 * tumble),
			])
			if absf(tumble) > 0.02:
				batch.add_fill(points, _faded(p.color, Ease.clamp01((1.0 - age) * 3.0)), Transform2D(p.rot, at))

		Particle.Kind.RING:
			# A ring on the floor that spreads out and fades, for landings and stomps.
			var grow := Ease.out_cubic(age)
			var rx := size * (1.0 + 2.2 * grow)
			var ry := rx * 0.22
			batch.add_outline(Painter.ellipse_pixels(at, rx, ry), _faded(p.color, 0.55 * (1.0 - age)),
				maxf(1.0, h * 0.022 * (1.0 - age)))

		Particle.Kind.TREAT:
			_add_treat(batch, p, at, size * (1.0 - 0.22 * p.bites), Ease.clamp01((1.0 - age) * 12.0))

		Particle.Kind.CRUMB:
			var r := maxf(1.0, size * 0.5)
			batch.add_fill(Painter.ellipse_pixels(at, r, r * 0.8), _faded(p.color, Ease.clamp01((1.0 - age) * 3.0)))

		Particle.Kind.LEAF:
			# A leaf: pointed at both ends, with a paler vein, tumbling as it falls.
			var tumble := 0.35 + 0.65 * absf(sin(p.rot * 1.3 + p.wobble))
			var place := Transform2D(p.rot, at)
			var colour := _faded(p.color, Ease.clamp01((1.0 - age) * 3.0))
			batch.add_fill(_leaf_points(size, tumble), colour, place)
			batch.add_fill(Painter.capsule_pixels(Vector2(-size * 0.42, 0.0), Vector2(size * 0.42, 0.0), maxf(0.5, size * 0.04)),
				_faded(p.color.lightened(0.45), Ease.clamp01((1.0 - age) * 3.0)), place)


## The treat colours: a biscuit, an apple, a cupcake and a carrot, all drawn from simple shapes.
const BISCUIT := Color("#d9a35b")
const BISCUIT_DARK := Color("#7a4a26")
const APPLE := Color("#e8433f")
const APPLE_SHINE := Color("#ff9a8f")
const STEM := Color("#6b4423")
const LEAF := Color("#5ccf6a")
const WRAPPER := Color("#3cc6d8")
const FROSTING := Color("#fff2f6")
const CHERRY := Color("#e0245e")
const CARROT := Color("#f28c28")
const CARROT_DARK := Color("#c8641a")
const CARROT_TOP := Color("#43b45a")


## Adds a treat of [param s] pixels across, centred on [param at], to [param batch]: which one is
## [member Particle.variant] (0 a biscuit, 1 an apple, 2 a cupcake, 3 a carrot).
static func _add_treat(batch: ShapeBatch, p: Particle, at: Vector2, s: float, alpha: float) -> void:
	var place := Transform2D(p.rot, at)
	match p.variant:
		1:
			batch.add_fill(Painter.ellipse_pixels(Vector2.ZERO, s * 0.5, s * 0.46), _faded(APPLE, alpha), place)
			batch.add_fill(Painter.ellipse_pixels(Vector2(-s * 0.18, -s * 0.14), s * 0.1, s * 0.07), _faded(APPLE_SHINE, alpha), place)
			batch.add_fill(Painter.capsule_pixels(Vector2(0.0, -s * 0.4), Vector2(s * 0.05, -s * 0.66), maxf(1.0, s * 0.05)), _faded(STEM, alpha), place)
			batch.add_fill(Painter.ellipse_pixels(Vector2(s * 0.2, -s * 0.56), s * 0.15, s * 0.07), _faded(LEAF, alpha), place)
		2:
			batch.add_fill(PackedVector2Array([Vector2(-s * 0.42, -s * 0.05), Vector2(s * 0.42, -s * 0.05),
				Vector2(s * 0.3, s * 0.45), Vector2(-s * 0.3, s * 0.45)]), _faded(WRAPPER, alpha), place)
			batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -s * 0.12), s * 0.48, s * 0.2), _faded(FROSTING, alpha), place)
			batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -s * 0.3), s * 0.3, s * 0.16), _faded(FROSTING, alpha), place)
			batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -s * 0.48), s * 0.1, s * 0.1), _faded(CHERRY, alpha), place)
		3:
			# Held slanting, its point down and away, its leaves up.
			var slant := Transform2D(p.rot + 0.6, at)
			for turn: float in [-0.45, 0.0, 0.45]:
				batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -s * 0.18), s * 0.06, s * 0.18), _faded(CARROT_TOP, alpha),
					slant * Transform2D(turn, Vector2(0.0, -s * 0.36)))
			var root := PackedVector2Array()
			for i in range(9):
				var a := PI + i * PI / 8.0
				root.append(Vector2(cos(a) * s * 0.2, -s * 0.3 + sin(a) * s * 0.1))
			root.append(Vector2(s * 0.12, s * 0.15))
			root.append(Vector2(s * 0.03, s * 0.5))
			root.append(Vector2(-s * 0.03, s * 0.5))
			root.append(Vector2(-s * 0.12, s * 0.15))
			batch.add_fill(root, _faded(CARROT, alpha), slant)
			for ridge: Vector2 in [Vector2(-0.12, -0.12), Vector2(0.1, 0.02), Vector2(-0.07, 0.18)]:
				var from := ridge * s
				batch.add_fill(Painter.capsule_pixels(from, from + Vector2(s * 0.09, 0.0), maxf(0.5, s * 0.018)),
					_faded(CARROT_DARK, alpha), slant)
		_:
			batch.add_fill(Painter.ellipse_pixels(Vector2.ZERO, s * 0.5, s * 0.46), _faded(BISCUIT, alpha), place)
			for spot: Vector2 in [Vector2(-0.2, -0.15), Vector2(0.16, -0.2), Vector2(0.05, 0.12), Vector2(-0.16, 0.2), Vector2(0.24, 0.1)]:
				batch.add_fill(Painter.ellipse_pixels(spot * s, s * 0.06, s * 0.05), _faded(BISCUIT_DARK, alpha), place)



## [param colour] with its transparency multiplied by [param alpha].
static func _faded(colour: Color, alpha: float) -> Color:
	return Color(colour.r, colour.g, colour.b, colour.a * Ease.clamp01(alpha))


## Adds a filled ellipse centred on [param centre] (canvas pixels) to [param batch].
static func _ellipse(batch: ShapeBatch, centre: Vector2, rx: float, ry: float, colour: Color) -> void:
	batch.add_fill(Painter.ellipse_pixels(centre, rx, ry), colour)


## A 4-pointed sparkle [param s] pixels from the middle to each point.
static func _star_points(s: float) -> PackedVector2Array:
	var k := STAR_K * s
	return PackedVector2Array([
		Vector2(0.0, -s), Vector2(k, -k), Vector2(s, 0.0), Vector2(k, k),
		Vector2(0.0, s), Vector2(-k, k), Vector2(-s, 0.0), Vector2(-k, -k),
	])


## A leaf [param s] pixels long, [param thin] (0 to 1) as wide as it can be: two arcs meeting
## at a point at each end.
static func _leaf_points(s: float, thin: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in range(9):
		var t := i / 8.0
		points.append(Vector2((t - 0.5) * s, -sin(t * PI) * 0.24 * s * thin))
	for i in range(1, 8):
		var t := 1.0 - i / 8.0
		points.append(Vector2((t - 0.5) * s, sin(t * PI) * 0.24 * s * thin))
	return points


## A heart about [param s] pixels across, made of two curves.
static func _heart_points(s: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	points.append_array(_cubic(Vector2(0.0, 0.9), Vector2(-1.5, -0.1), Vector2(-0.75, -1.25), Vector2(0.0, -0.45), s))
	points.append_array(_cubic(Vector2(0.0, -0.45), Vector2(0.75, -1.25), Vector2(1.5, -0.1), Vector2(0.0, 0.9), s))
	return Painter.dedupe(points)


## Points along a curve from [param a] to [param d], pulled towards [param b] and [param c],
## all scaled by [param s].
static func _cubic(a: Vector2, b: Vector2, c: Vector2, d: Vector2, s: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in range(13):
		var t := i / 12.0
		points.append(a.bezier_interpolate(b, c, d, t) * s)
	return points
