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
		shapes.add_stroke(_arc_pixels(cx, cy, rx, ry, from_degrees, span, segments), color, width * unit, _xform)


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
	shapes.add_fill(points, color, _xform)


## Outlines a shape given in pixel space, [param width] pixels thick (see
## [method ShapeBatch.add_outline]).
func outline_pixels(points: PackedVector2Array, color: Color, width: float) -> void:
	shapes.add_outline(points, color, width, _xform)


## Fills a shape given in pixel space on any canvas, straight away and on its own, with the
## transform the canvas is drawing with (see [method ShapeBatch.add_fill]). To draw many
## shapes, put them in a [ShapeBatch] instead: that is one draw call for them all.
static func fill_on(canvas: CanvasItem, points: PackedVector2Array, color: Color) -> void:
	var one := ShapeBatch.new()
	one.add_fill(points, color)
	one.draw_here(canvas)


## The points of an ellipse in pixel space, enough of them for a smooth outline.
static func ellipse_pixels(centre: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var segments := clampi(int(maxf(absf(rx), absf(ry)) * 0.8), 12, 64)
	var points := PackedVector2Array()
	for i in range(segments):
		var a := TAU * i / float(segments)
		points.append(centre + Vector2(cos(a) * rx, sin(a) * ry))
	return points


## Draws a closed outline through the points (pixel space), [param width] pixels thick,
## straight away and on its own, with the transform the canvas is drawing with (see
## [method ShapeBatch.add_outline]). It is built from triangles rather than Godot's line
## drawing, so it is the same thickness in every Godot version.
static func outline_on(canvas: CanvasItem, points: PackedVector2Array, color: Color, width: float) -> void:
	var one := ShapeBatch.new()
	one.add_outline(points, color, width)
	one.draw_here(canvas)


## For each point of a closed shape, the direction pointing straight out of the shape
## (length 1, or a little longer at corners so outlines keep their thickness there).
static func outward_normals(points: PackedVector2Array) -> PackedVector2Array:
	var n := points.size()
	# Which way round the points go decides which side is "out".
	var area := 0.0
	for i in range(n):
		area += points[i].cross(points[(i + 1) % n])
	var side := 1.0 if area > 0.0 else -1.0
	# The direction straight out of each edge (edge i runs from point i to the next one), worked
	# out once: each point needs the edges on both sides of it.
	var edges := PackedVector2Array()
	edges.resize(n)
	for i in range(n):
		var along := (points[(i + 1) % n] - points[i]).normalized()
		edges[i] = Vector2(along.y, -along.x) * side
	var normals := PackedVector2Array()
	normals.resize(n)
	var n1 := edges[n - 1]
	for i in range(n):
		var n2 := edges[i]
		var normal := (n1 + n2).normalized()
		if normal == Vector2.ZERO:
			normal = n1 if n1 != Vector2.ZERO else Vector2.UP
		# At a corner the average direction is shorter than it should be; stretch it (up to double).
		normals[i] = normal / maxf(normal.dot(n1), 0.5)
		n1 = n2
	return normals


## A rounded rectangle in pixel space, centred on [param centre].
static func round_rect_pixels(centre: Vector2, w: float, h: float, r: float) -> PackedVector2Array:
	w = absf(w)
	h = absf(h)
	r = clampf(r, 0.0, minf(w, h) / 2.0)
	var half := Vector2(w / 2.0, h / 2.0)
	var points := PackedVector2Array()
	var steps := clampi(int(r * 0.5), 2, 10)
	# Corner centres, going clockwise on screen from the bottom right.
	var corners := [
		centre + Vector2(half.x - r, half.y - r),
		centre + Vector2(-half.x + r, half.y - r),
		centre + Vector2(-half.x + r, -half.y + r),
		centre + Vector2(half.x - r, -half.y + r),
	]
	for c in range(4):
		var corner: Vector2 = corners[c]
		for s in range(steps + 1):
			var a := (c + s / float(steps)) * (PI / 2.0)
			points.append(corner + Vector2(cos(a), sin(a)) * r)
	return dedupe(points)


## A line with round ends, as a single shape, in pixel space.
static func capsule_pixels(a: Vector2, b: Vector2, radius: float) -> PackedVector2Array:
	radius = absf(radius)
	var along := b - a
	var dir := along.normalized() if along.length() > 0.0001 else Vector2.RIGHT
	var normal := Vector2(-dir.y, dir.x)
	var start := normal.angle()
	var steps := clampi(int(radius * 0.8), 4, 16)
	var points := PackedVector2Array()
	# Half circle round the end, then half circle round the start.
	for s in range(steps + 1):
		var t := start - PI * s / float(steps)
		points.append(b + Vector2(cos(t), sin(t)) * radius)
	for s in range(steps + 1):
		var t := start + PI - PI * s / float(steps)
		points.append(a + Vector2(cos(t), sin(t)) * radius)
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
