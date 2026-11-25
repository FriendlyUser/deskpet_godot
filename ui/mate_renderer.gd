class_name MateRenderer
## Drawing shared by every mate: the character in its body pose, the shadow and party
## lights on the floor, and the particles. Used by [MateView] and the preview tool.
##
## All positions here are in pixels of the canvas being drawn on.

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


## Draws [param character] [param h] pixels tall with its feet at [param feet].
static func draw_character(canvas: CanvasItem, character: CharacterBase, h: float, feet: Vector2,
		body: BodyPose, facing: int, frame: CharacterFrame) -> void:
	var flip := -1.0 if facing * character.natural_facing < 0 else 1.0
	var place := Transform2D(0.0, Vector2(feet.x, feet.y - body.y * h))
	character.draw_character(canvas, place * body_transform(body, h, flip), h, frame)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## A soft contact shadow, plus a pulsing pool of coloured light while dancing.
## [param lift] is how far above the floor the feet are, in character heights.
static func draw_floor(canvas: CanvasItem, floor_point: Vector2, h: float, aspect: float, lift: float,
		energy: float, beat: float) -> void:
	var near := 1.0 - Ease.clamp01(lift / 1.6)
	if near <= 0.01:
		return
	var rx := (0.2 + 0.2 * aspect) * h * (0.6 + 0.4 * near)
	var ry := rx * 0.2

	if energy > 0.02:
		var colour := ParticleSystem.neon(int(absf(floorf(beat))))
		var hit := exp(-Ease.frac(beat) * 3.5)
		_ellipse(canvas, floor_point, rx * (1.5 + 0.25 * hit), ry * (1.5 + 0.25 * hit),
			_faded(colour, energy * (0.10 + 0.14 * hit)))
		_ellipse(canvas, floor_point, rx * 1.1, ry * 1.1, _faded(colour, energy * (0.16 + 0.22 * hit)))
	_ellipse(canvas, floor_point, rx, ry, _faded(Color.BLACK, 0.24 * near))


## Draws one particle at [param at] (canvas pixels). [param h] is the character height.
static func draw_particle(canvas: CanvasItem, p: Particle, at: Vector2, h: float) -> void:
	var age := p.age()
	var size := p.size * h
	var fade := Ease.clamp01(minf(age * 8.0, (1.0 - age) * 2.5))
	match p.kind:
		Particle.Kind.NOTE:
			# A quaver: a round head and a stem with a flag, bobbing as it floats up.
			var drift := sin(age * 7.0 + p.wobble) * size * 0.5
			canvas.draw_set_transform_matrix(
				Transform2D(p.rot + sin(age * 5.0 + p.wobble) * 0.25, Vector2(at.x + drift, at.y)))
			var colour := _faded(p.color, fade)
			Painter.fill_on(canvas, Painter.ellipse_pixels(Vector2.ZERO, size * 0.5, size * 0.38), colour)
			Painter.fill_on(canvas, Painter.capsule_pixels(Vector2(size * 0.42, 0.0), Vector2(size * 0.42, -size * 1.5), size * 0.1), colour)
			Painter.fill_on(canvas, Painter.capsule_pixels(Vector2(size * 0.42, -size * 1.5), Vector2(size * 0.98, -size * 1.1), size * 0.1), colour)

		Particle.Kind.STAR:
			var s := size * (0.4 + 0.6 * sin(Ease.clamp01(age) * PI))
			canvas.draw_set_transform_matrix(Transform2D(p.rot, at))
			Painter.fill_on(canvas, _star_points(s), _faded(p.color, fade))

		Particle.Kind.HEART:
			var drift := sin(age * 6.0 + p.wobble) * size * 0.4
			var s := size * (0.5 + 0.5 * Ease.out_back(age * 4.0))
			canvas.draw_set_transform_matrix(Transform2D(0.0, Vector2(at.x + drift, at.y)))
			Painter.fill_on(canvas, _heart_points(s), _faded(p.color, fade))

		Particle.Kind.ZZZ:
			var s := size * (0.6 + 0.9 * age)
			var x := at.x + sin(age * 5.0 + p.wobble) * size * 0.4
			var y := at.y
			var radius := maxf(1.0, s * 0.22) / 2.0
			var colour := _faded(p.color, fade * 0.9)
			canvas.draw_set_transform_matrix(Transform2D.IDENTITY)
			Painter.fill_on(canvas, Painter.capsule_pixels(Vector2(x - s / 2.0, y - s / 2.0), Vector2(x + s / 2.0, y - s / 2.0), radius), colour)
			Painter.fill_on(canvas, Painter.capsule_pixels(Vector2(x + s / 2.0, y - s / 2.0), Vector2(x - s / 2.0, y + s / 2.0), radius), colour)
			Painter.fill_on(canvas, Painter.capsule_pixels(Vector2(x - s / 2.0, y + s / 2.0), Vector2(x + s / 2.0, y + s / 2.0), radius), colour)

		Particle.Kind.CONFETTI:
			# Squeezing one side by a sine makes the flat paper look as if it is tumbling.
			var tumble := sin(p.rot * 1.7 + p.wobble)
			var points := PackedVector2Array([
				Vector2(-size / 2.0, -size * 0.32 * tumble), Vector2(size / 2.0, -size * 0.32 * tumble),
				Vector2(size / 2.0, size * 0.32 * tumble), Vector2(-size / 2.0, size * 0.32 * tumble),
			])
			if absf(tumble) > 0.02:
				canvas.draw_set_transform_matrix(Transform2D(p.rot, at))
				Painter.fill_on(canvas, points, _faded(p.color, Ease.clamp01((1.0 - age) * 3.0)))

		Particle.Kind.RING:
			# A ring on the floor that spreads out and fades, for landings and stomps.
			var grow := Ease.out_cubic(age)
			var rx := size * (1.0 + 2.2 * grow)
			var ry := rx * 0.22
			canvas.draw_set_transform_matrix(Transform2D.IDENTITY)
			Painter.outline_on(canvas, Painter.ellipse_pixels(at, rx, ry), _faded(p.color, 0.55 * (1.0 - age)),
				maxf(1.0, h * 0.022 * (1.0 - age)))
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## [param colour] with its transparency multiplied by [param alpha].
static func _faded(colour: Color, alpha: float) -> Color:
	return Color(colour.r, colour.g, colour.b, colour.a * Ease.clamp01(alpha))


static func _ellipse(canvas: CanvasItem, centre: Vector2, rx: float, ry: float, colour: Color) -> void:
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)
	Painter.fill_on(canvas, Painter.ellipse_pixels(centre, rx, ry), colour)


## A 4-pointed sparkle [param s] pixels from the middle to each point.
static func _star_points(s: float) -> PackedVector2Array:
	var k := STAR_K * s
	return PackedVector2Array([
		Vector2(0.0, -s), Vector2(k, -k), Vector2(s, 0.0), Vector2(k, k),
		Vector2(0.0, s), Vector2(-k, k), Vector2(-s, 0.0), Vector2(-k, -k),
	])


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
