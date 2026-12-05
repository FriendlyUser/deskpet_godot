class_name Painter
## Drawing helpers for characters drawn in code.
##
## Everything is measured in [b]character units[/b]: 1.0 is the full body height, x points
## right and y points [b]up[/b] from the point between the feet (like in maths class).
## The painter converts that into pixels for you, so a character drawn with it is sharp
## at any size.
##
## [codeblock]
## p.oval(Color.WHITE, 0.0, 0.5, 0.2, 0.2)                    # a white ball half way up
## p.box(Color.RED, 0.0, 0.2, 0.3, 0.4, 0.05, Color.BLACK, 0.01) # a red rounded box, outlined
## p.line(Color.BLUE, 0.05, -0.1, 0.0, -0.2, 0.3)              # a thick blue line with round ends
## [/codeblock]
##
## Colours with transparency are drawn exactly once per shape, so they do not get darker
## where parts of a shape overlap. Edges are smoothed by the painter itself (see
## [ShapeBatch]), not by Godot's line anti-aliasing, so characters look the same in
## every Godot 4 version.
##
## The shapes are not drawn one by one: they are collected in a [ShapeBatch] ([member shapes]),
## already turned and placed, and drawn together, in the order they were drawn, when the
## character is finished (see [method flush]). That is one draw call for the whole character
## instead of one per shape.
##
## You may still draw on [member canvas] yourself (with [code]p.canvas.draw_texture[/code], say),
## as characters made before the shapes were collected do: asking for [member canvas] draws the
## shapes so far first, so what you draw lands on top of them, placed and turned like them. Ask
## for it each time ([code]p.canvas.draw_...[/code]) rather than keeping it in a variable of your
## own, so that it is ready for the shapes drawn and the turns made since.

## The canvas being drawn on. Asking for it gets it ready to be drawn on directly, like the
## painter's shapes: every shape so far is drawn on it first, and it is set to draw with the
## painter's transform as it is now (see [method flush]). It is left as it is when nothing has
## changed since it was last asked for, so a transform of your own set on it holds until then.
var canvas: CanvasItem:
	get:
		if not shapes.is_empty() or not _canvas_ready or _canvas_xform != _xform:
			flush()
		return _canvas
	set(value):
		_canvas = value
		_canvas_ready = false
## Pixels per character unit (the body height in pixels).
var unit := 150.0
## The shapes drawn so far that are not on the canvas yet (see [method flush]).
var shapes: ShapeBatch
## The colour variant the character is painted in ([ColourVariants]), or null for its own colours:
## every colour of every shape goes through it. (Not what is drawn on [member canvas] directly.)
var recolour: ColourVariants.Look = null

## Width, in pixels, of the soft rim that smooths the edge of every shape.
const FEATHER := ShapeBatch.FEATHER

var _xform := Transform2D.IDENTITY
var _stack: Array[Transform2D] = []
# The canvas itself (see canvas), and whether it was last set to draw with _canvas_xform by flush().
var _canvas: CanvasItem
var _canvas_ready := false
var _canvas_xform := Transform2D.IDENTITY


## [param target] is the node being drawn on, [param xform] the transform that puts the
## feet in place, and [param pixels_per_unit] the body height in pixels. The shapes go into
## [param batch] if one is given (to be drawn with whatever else is in it), else into a batch
## of the painter's own.
func _init(target: CanvasItem, xform: Transform2D, pixels_per_unit: float, batch: ShapeBatch = null) -> void:
	_canvas = target
	unit = pixels_per_unit
	shapes = batch if batch != null else ShapeBatch.new()
	_xform = xform


## Draws every shape so far onto the canvas, in one go, and sets the canvas to draw with the
## painter's transform as it is now (the feet in place, and any [method push_rotation] still
## in force). Done for you when the character is finished, and whenever [member canvas] is
## asked for.
func flush() -> void:
	shapes.draw_on(_canvas)
	# (The same as canvas.draw_set_transform_matrix, without its check that this is inside
	# _draw(), so a test can draw a character without a screen.)
	RenderingServer.canvas_item_add_set_transform(_canvas.get_canvas_item(), _xform)
	_canvas_ready = true
	_canvas_xform = _xform


## Converts a point in character units to the painter's pixel space.
func p(x: float, y: float) -> Vector2:
	return Vector2(x * unit, -y * unit)


# ---- Transforms -------------------------------------------------------------------

## Applies an extra transform (in pixel space) to everything drawn until [method pop].
func push_transform(local: Transform2D) -> void:
	_stack.append(_xform)
	_xform = _xform * local


## Rotates everything drawn until [method pop] by [param degrees] (positive turns
## clockwise on screen) about the point ([param pivot_x], [param pivot_y]) in character units.
func push_rotation(pivot_x: float, pivot_y: float, degrees: float) -> void:
	var pivot := p(pivot_x, pivot_y)
	var to_origin := Transform2D(0.0, -pivot)
	var turn := Transform2D(degrees * Ease.DEG, Vector2.ZERO)
	var back := Transform2D(0.0, pivot)
	push_transform(back * turn * to_origin)


## Undoes the last [method push_transform] or [method push_rotation].
func pop() -> void:
	if _stack.is_empty():
		push_error("Painter.pop() called more times than push_transform()")
		return
	_xform = _stack.pop_back()


# ---- Shapes (all sizes in character units) ------------------------------------------

## A straight line [param width] thick with rounded ends.
func line(color: Color, width: float, x1: float, y1: float, x2: float, y2: float) -> void:
	fill_pixels(capsule_pixels(p(x1, y1), p(x2, y2), width * unit * 0.5), color)


## A line with a dark outline around it, like a tube or a limb.
func tube(color: Color, width: float, x1: float, y1: float, x2: float, y2: float,
		outline: Color, outline_width: float) -> void:
	line(outline, width + outline_width * 2.0, x1, y1, x2, y2)
	line(color, width, x1, y1, x2, y2)


## A rounded box centred on ([param cx], [param cy]), [param w] wide, [param h] tall,
## with corners of radius [param r]. Give [param stroke_width] > 0 to outline it.
func box(fill: Color, cx: float, cy: float, w: float, h: float, r: float,
		stroke: Color = Color.TRANSPARENT, stroke_width: float = 0.0) -> void:
	var points := round_rect_pixels(p(cx, cy), w * unit, h * unit, r * unit)
	if fill.a > 0.0:
		fill_pixels(points, fill)
	if stroke_width > 0.0 and stroke.a > 0.0:
		outline_pixels(points, stroke, stroke_width * unit)


## An ellipse centred on ([param cx], [param cy]) with radii [param rx] and [param ry].
## Give [param stroke_width] > 0 to outline it.
func oval(fill: Color, cx: float, cy: float, rx: float, ry: float,
		stroke: Color = Color.TRANSPARENT, stroke_width: float = 0.0) -> void:
	var points := ellipse_pixels(p(cx, cy), rx * unit, ry * unit)
	if fill.a > 0.0:
		fill_pixels(points, fill)
	if stroke_width > 0.0 and stroke.a > 0.0:
		outline_pixels(points, stroke, stroke_width * unit)


## Part of an ellipse drawn as a thick line with rounded ends (a whole turn or more is a ring).
## Angles are in degrees: 0 points right and 90 points up. [param segments] is how many straight
## pieces it is made of.
##
## A solid colour is drawn as one shape (see [method ShapeBatch.add_stroke]): the same line, with
## far fewer triangles than a line for each piece. A see-through colour is still drawn as a line
## for each piece, overlapping where they meet, which makes it denser there: that is how glows
## drawn like this were made to look (Remix's face, say), so they keep that look.
##
## A solid ring is one turn round, in [param segments] pieces, however far round it was asked to
## go: going on past the start only covers the same ground again, and a ring that stopped part
## of the way round a second time would have to cut across the ellipse to close up.
func arc(color: Color, width: float, cx: float, cy: float, rx: float, ry: float,
		from_degrees: float, to_degrees: float, segments: int = 12) -> void:
	if segments < 1:
		return
	var span := to_degrees - from_degrees
	if color.a < 1.0:
		var points := _arc_points(cx, cy, rx, ry, from_degrees, span, segments)
		for i in range(segments):
			line(color, width, points[i].x, points[i].y, points[i + 1].x, points[i + 1].y)
		return
	if absf(span) >= 360.0 and segments >= 3 and rx != 0.0 and ry != 0.0:
		# Round and back to the start: a ring, with no ends to round off.
		var ring := _arc_pixels(cx, cy, rx, ry, from_degrees, signf(span) * 360.0, segments)
		ring.remove_at(segments)
		outline_pixels(ring, color, width * unit)
	else:
		shapes.add_stroke(_arc_pixels(cx, cy, rx, ry, from_degrees, span, segments), _shown(color), width * unit, _xform)


## The [param segments] + 1 points of an arc (see [method arc]) from [param from_degrees] round
## by [param span] degrees, in character units.
static func _arc_points(cx: float, cy: float, rx: float, ry: float, from_degrees: float, span: float,
		segments: int) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in range(segments + 1):
		var a := (from_degrees + span * i / float(segments)) * Ease.DEG
		points.append(Vector2(cx + cos(a) * rx, cy + sin(a) * ry))
	return points


## Like [method _arc_points], but in the painter's pixel space.
func _arc_pixels(cx: float, cy: float, rx: float, ry: float, from_degrees: float, span: float,
		segments: int) -> PackedVector2Array:
	var pixels := PackedVector2Array()
	for pt in _arc_points(cx, cy, rx, ry, from_degrees, span, segments):
		pixels.append(p(pt.x, pt.y))
	return pixels


## A filled shape through the given points (in character units).
func polygon(color: Color, points: PackedVector2Array) -> void:
	var pixels := PackedVector2Array()
	for pt in points:
		pixels.append(p(pt.x, pt.y))
	fill_pixels(pixels, color)


# ---- Lower level: shapes in pixel space ---------------------------------------------

## Fills a shape given in pixel space (see [method ShapeBatch.add_fill]).
func fill_pixels(points: PackedVector2Array, color: Color) -> void:
	shapes.add_fill(points, _shown(color), _xform)


## Outlines a shape given in pixel space, [param width] pixels thick (see
## [method ShapeBatch.add_outline]).
func outline_pixels(points: PackedVector2Array, color: Color, width: float) -> void:
	shapes.add_outline(points, _shown(color), width, _xform)


## [param color] as it is painted: in the colour variant, if there is one ([member recolour]).
func _shown(color: Color) -> Color:
	return color if recolour == null else recolour.apply(color)


## Fills a shape given in pixel space on any canvas, straight away and on its own, with the
## transform the canvas is drawing with (see [method ShapeBatch.add_fill]). To draw many
## shapes, put them in a [ShapeBatch] instead: that is one draw call for them all.
static func fill_on(canvas: CanvasItem, points: PackedVector2Array, color: Color) -> void:
	var one := ShapeBatch.new()
	one.add_fill(points, color)
	one.draw_here(canvas)


# Everything below depends only on how many points a shape has, so it is worked out once per
# point count and kept: the triangles of a filled or outlined shape, and points round a circle.
# Characters drawn in code draw over a hundred shapes a frame, so this is where their time went.
static var _fill_triangles := {}     # point count -> PackedInt32Array
static var _outline_triangles := {}  # point count -> PackedInt32Array
static var _circles := {}            # segments -> PackedVector2Array round a circle of radius 1
static var _half_circles := {}       # steps -> PackedVector2Array: half a circle, steps + 1 points
static var _quarters := {}           # steps -> Array of 4 PackedVector2Array: each corner's quarter


## The triangles of a filled shape (see [method ShapeBatch.add_fill]): [indices, vertices, colours], or an empty
## Array if the shape has fewer than 3 points.
static func fill_mesh(points: PackedVector2Array, color: Color) -> Array:
	var n := points.size()
	if n < 3:
		return []
	var centre := Vector2.ZERO
	for pt in points:
		centre += pt
	centre /= n
	# The rim straddles the true edge: half inside, half outside. Tiny shapes get a thinner
	# one so their inside does not turn inside out.
	var reach := 0.0
	for pt in points:
		reach = maxf(reach, centre.distance_to(pt))
	var half := minf(FEATHER * 0.5, reach * 0.25)
	var normals := outward_normals(points)

	# Vertex 0 is the middle; 1..n are the solid edge; n+1..2n are the faded-out rim.
	var vertices := PackedVector2Array()
	vertices.resize(1 + 2 * n)
	vertices[0] = centre
	for i in range(n):
		var out := normals[i] * half
		vertices[1 + i] = points[i] - out
		vertices[1 + n + i] = points[i] + out
	var colors := _filled(1 + n, color)
	colors.append_array(_filled(n, Color(color.r, color.g, color.b, 0.0)))
	return [_fill_indices(n), vertices, colors]


## For a fan of [param n] points with its rim: a slice of the solid middle and the piece of rim
## outside it (two triangles) for each side.
static func _fill_indices(n: int) -> PackedInt32Array:
	var cached: Variant = _fill_triangles.get(n)
	if cached != null:
		return cached
	var indices := PackedInt32Array()
	for i in range(n):
		var j := (i + 1) % n
		indices.append_array([0, 1 + i, 1 + j, 1 + i, 1 + n + i, 1 + n + j, 1 + i, 1 + n + j, 1 + j])
	_fill_triangles[n] = indices
	return indices


## The points of an ellipse in pixel space, enough of them for a smooth outline.
static func ellipse_pixels(centre: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var segments := clampi(int(maxf(absf(rx), absf(ry)) * 0.8), 12, 64)
	var circle: Variant = _circles.get(segments)
	if circle == null:
		var made := PackedVector2Array()
		for i in range(segments):
			var a := TAU * i / float(segments)
			made.append(Vector2(cos(a), sin(a)))
		_circles[segments] = made
		circle = made
	return Transform2D(Vector2(rx, 0.0), Vector2(0.0, ry), centre) * (circle as PackedVector2Array)


## Draws a closed outline through the points (pixel space), [param width] pixels thick,
## straight away and on its own, with the transform the canvas is drawing with (see
## [method ShapeBatch.add_outline]). It is built from triangles rather than Godot's line
## drawing, so it is the same thickness in every Godot version.
static func outline_on(canvas: CanvasItem, points: PackedVector2Array, color: Color, width: float) -> void:
	var one := ShapeBatch.new()
	one.add_outline(points, color, width)
	one.draw_here(canvas)


## The triangles of an outline (see [method ShapeBatch.add_outline]): [indices, vertices, colours], or an empty Array if
## there is nothing to draw.
static func outline_mesh(points: PackedVector2Array, color: Color, width: float) -> Array:
	var n := points.size()
	if n < 3 or width <= 0.0:
		return []
	var normals := outward_normals(points)
	# Four rings of points, from inside to outside: faded, solid, solid, faded.
	var core := maxf(width - FEATHER, 0.0) * 0.5
	var edge := core + FEATHER
	var solid := color
	if width < FEATHER:
		# Thinner than the rim itself: draw it fainter instead.
		solid = Color(color.r, color.g, color.b, color.a * width / FEATHER)
	var clear := Color(color.r, color.g, color.b, 0.0)

	var vertices := PackedVector2Array()
	vertices.resize(4 * n)
	for i in range(n):
		var pt := points[i]
		var nm := normals[i]
		vertices[i] = pt + nm * -edge
		vertices[n + i] = pt + nm * -core
		vertices[2 * n + i] = pt + nm * core
		vertices[3 * n + i] = pt + nm * edge
	var colors := _filled(n, clear)
	colors.append_array(_filled(2 * n, solid))
	colors.append_array(_filled(n, clear))
	return [_outline_indices(n), vertices, colors]


## [param n] copies of [param color].
static func _filled(n: int, color: Color) -> PackedColorArray:
	var out := PackedColorArray()
	out.resize(n)
	out.fill(color)
	return out


## Two triangles joining each pair of neighbouring rings, for an outline of [param n] points.
static func _outline_indices(n: int) -> PackedInt32Array:
	var cached: Variant = _outline_triangles.get(n)
	if cached != null:
		return cached
	var indices := PackedInt32Array()
	for r in range(3):
		for i in range(n):
			var j := (i + 1) % n
			var a := r * n + i
			var b := r * n + j
			var c := (r + 1) * n + i
			var d := (r + 1) * n + j
			indices.append_array([a, c, d, a, d, b])
	_outline_triangles[n] = indices
	return indices


## For each point of a closed shape, the direction pointing straight out of the shape
## (length 1, or a little longer at corners so outlines keep their thickness there).
static func outward_normals(points: PackedVector2Array) -> PackedVector2Array:
	var n := points.size()
	# Which way round the points go decides which side is "out".
	var area := 0.0
	for i in range(n - 1):
		area += points[i].cross(points[i + 1])
	area += points[n - 1].cross(points[0])
	var side := 1.0 if area > 0.0 else -1.0
	# The direction of each side, from point i to point i + 1 (each worked out once: it is the
	# way out of one point and the way into the next).
	var sides := PackedVector2Array()
	sides.resize(n)
	for i in range(n - 1):
		sides[i] = (points[i + 1] - points[i]).normalized()
	sides[n - 1] = (points[0] - points[n - 1]).normalized()
	var normals := PackedVector2Array()
	normals.resize(n)
	var before := sides[n - 1]
	for i in range(n):
		var after := sides[i]
		var n1 := Vector2(before.y, -before.x) * side
		var n2 := Vector2(after.y, -after.x) * side
		var normal := (n1 + n2).normalized()
		if normal == Vector2.ZERO:
			normal = n1 if n1 != Vector2.ZERO else Vector2.UP
		# At a corner the average direction is shorter than it should be; stretch it (up to double).
		normals[i] = normal / maxf(normal.dot(n1), 0.5)
		before = after
	return normals


## A rounded rectangle in pixel space, centred on [param centre].
static func round_rect_pixels(centre: Vector2, w: float, h: float, r: float) -> PackedVector2Array:
	w = absf(w)
	h = absf(h)
	r = clampf(r, 0.0, minf(w, h) / 2.0)
	var half := Vector2(w / 2.0, h / 2.0)
	var steps := clampi(int(r * 0.5), 2, 10)
	var quarters: Variant = _quarters.get(steps)
	if quarters == null:
		var made := []
		for c in range(4):
			var quarter := PackedVector2Array()
			for s in range(steps + 1):
				var a := (c + s / float(steps)) * (PI / 2.0)
				quarter.append(Vector2(cos(a), sin(a)))
			made.append(quarter)
		_quarters[steps] = made
		quarters = made
	# Corner centres, going clockwise on screen from the bottom right.
	var corners := [
		centre + Vector2(half.x - r, half.y - r),
		centre + Vector2(-half.x + r, half.y - r),
		centre + Vector2(-half.x + r, -half.y + r),
		centre + Vector2(half.x - r, -half.y + r),
	]
	var points := PackedVector2Array()
	for c in range(4):
		points.append_array(Transform2D(Vector2(r, 0.0), Vector2(0.0, r), corners[c]) * (quarters[c] as PackedVector2Array))
	# Points only ever coincide where a side or the corners have no length; otherwise every
	# point is well clear of the one before.
	if r >= 1.0 and w - 2.0 * r > 0.02 and h - 2.0 * r > 0.02:
		return points
	return dedupe(points)


## A line with round ends, as a single shape, in pixel space.
static func capsule_pixels(a: Vector2, b: Vector2, radius: float) -> PackedVector2Array:
	radius = absf(radius)
	var along := b - a
	var dir := along.normalized() if along.length() > 0.0001 else Vector2.RIGHT
	var normal := Vector2(-dir.y, dir.x)
	var start := normal.angle()
	var steps := clampi(int(radius * 0.8), 4, 16)
	var arc: Variant = _half_circles.get(steps)
	if arc == null:
		var made := PackedVector2Array()
		for s in range(steps + 1):
			var t := -PI * s / float(steps)
			made.append(Vector2(cos(t), sin(t)))
		_half_circles[steps] = made
		arc = made
	var size := Vector2(radius, radius)
	# Half circle round the end, then half circle round the start.
	var points := Transform2D(start, size, 0.0, b) * (arc as PackedVector2Array)
	points.append_array(Transform2D(start + PI, size, 0.0, a) * (arc as PackedVector2Array))
	# Points only coincide when the two ends do, or the line is too thin to see.
	if along.length() > 0.02 and radius > 0.02:
		return points
	return dedupe(points)


## Removes points that sit on top of the one before, which would make zero-size triangles.
static func dedupe(points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for pt in points:
		if out.is_empty() or out[out.size() - 1].distance_squared_to(pt) > 0.0001:
			out.append(pt)
	if out.size() > 1 and out[0].distance_squared_to(out[out.size() - 1]) <= 0.0001:
		out.remove_at(out.size() - 1)
	return out
