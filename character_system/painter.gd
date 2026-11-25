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
## [method fill_on]), not by Godot's line anti-aliasing, so characters look the same in
## every Godot 4 version.

## The canvas being drawn on.
var canvas: CanvasItem
## Pixels per character unit (the body height in pixels).
var unit := 150.0

## Width, in pixels, of the soft rim that smooths the edge of every shape.
const FEATHER := 1.0

var _xform := Transform2D.IDENTITY
var _stack: Array[Transform2D] = []


## [param target] is the node being drawn on, [param xform] the transform that puts the
## feet in place, and [param pixels_per_unit] the body height in pixels.
func _init(target: CanvasItem, xform: Transform2D, pixels_per_unit: float) -> void:
	canvas = target
	unit = pixels_per_unit
	_xform = xform
	canvas.draw_set_transform_matrix(_xform)


## Converts a point in character units to the painter's pixel space.
func p(x: float, y: float) -> Vector2:
	return Vector2(x * unit, -y * unit)


# ---- Transforms -------------------------------------------------------------------

## Applies an extra transform (in pixel space) to everything drawn until [method pop].
func push_transform(local: Transform2D) -> void:
	_stack.append(_xform)
	_xform = _xform * local
	canvas.draw_set_transform_matrix(_xform)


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
	canvas.draw_set_transform_matrix(_xform)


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
		outline_on(canvas, points, stroke, stroke_width * unit)


## An ellipse centred on ([param cx], [param cy]) with radii [param rx] and [param ry].
## Give [param stroke_width] > 0 to outline it.
func oval(fill: Color, cx: float, cy: float, rx: float, ry: float,
		stroke: Color = Color.TRANSPARENT, stroke_width: float = 0.0) -> void:
	var points := ellipse_pixels(p(cx, cy), rx * unit, ry * unit)
	if fill.a > 0.0:
		fill_pixels(points, fill)
	if stroke_width > 0.0 and stroke.a > 0.0:
		outline_on(canvas, points, stroke, stroke_width * unit)


## Part of an ellipse drawn as a thick line. Angles are in degrees: 0 points right and
## 90 points up. [param segments] is how many straight pieces it is made of.
func arc(color: Color, width: float, cx: float, cy: float, rx: float, ry: float,
		from_degrees: float, to_degrees: float, segments: int = 12) -> void:
	var prev := Vector2.ZERO
	for i in range(segments + 1):
		var a := (from_degrees + (to_degrees - from_degrees) * i / float(segments)) * Ease.DEG
		var pt := Vector2(cx + cos(a) * rx, cy + sin(a) * ry)
		if i > 0:
			line(color, width, prev.x, prev.y, pt.x, pt.y)
		prev = pt


## A filled shape through the given points (in character units).
func polygon(color: Color, points: PackedVector2Array) -> void:
	var pixels := PackedVector2Array()
	for pt in points:
		pixels.append(p(pt.x, pt.y))
	fill_pixels(pixels, color)


# ---- Lower level: shapes in pixel space ---------------------------------------------

## Fills a shape given in pixel space (see [method fill_on]).
func fill_pixels(points: PackedVector2Array, color: Color) -> void:
	fill_on(canvas, points, color)


## Fills a shape given in pixel space on any canvas. The shape must be convex or
## star-shaped around its middle (true for circles, boxes, hearts and stars), which lets it
## be drawn as a fan of triangles that cannot fail.
##
## The edge is smoothed by a thin rim that fades from the colour to nothing (a "feather"),
## built into the shape itself. That looks the same in every Godot version, and it works
## for see-through colours too.
static func fill_on(canvas: CanvasItem, points: PackedVector2Array, color: Color) -> void:
	var n := points.size()
	if n < 3:
		return
	var centre := Vector2.ZERO
	for pt in points:
		centre += pt
	centre /= n
	var normals := outward_normals(points)
	# The rim straddles the true edge: half inside, half outside. Tiny shapes get a thinner
	# one so their inside does not turn inside out.
	var reach := 0.0
	for pt in points:
		reach = maxf(reach, centre.distance_to(pt))
	var half := minf(FEATHER * 0.5, reach * 0.25)

	# Vertex 0 is the middle; 1..n are the solid edge; n+1..2n are the faded-out rim.
	var vertices := PackedVector2Array([centre])
	var colors := PackedColorArray([color])
	var clear := Color(color.r, color.g, color.b, 0.0)
	for i in range(n):
		vertices.append(points[i] - normals[i] * half)
		colors.append(color)
	for i in range(n):
		vertices.append(points[i] + normals[i] * half)
		colors.append(clear)
	var indices := PackedInt32Array()
	for i in range(n):
		var j := (i + 1) % n
		# A slice of the solid middle...
		indices.append(0)
		indices.append(1 + i)
		indices.append(1 + j)
		# ...and the piece of rim outside it (two triangles).
		indices.append(1 + i)
		indices.append(1 + n + i)
		indices.append(1 + n + j)
		indices.append(1 + i)
		indices.append(1 + n + j)
		indices.append(1 + j)
	RenderingServer.canvas_item_add_triangle_array(canvas.get_canvas_item(), indices, vertices, colors)


## The points of an ellipse in pixel space, enough of them for a smooth outline.
static func ellipse_pixels(centre: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var segments := clampi(int(maxf(absf(rx), absf(ry)) * 0.8), 12, 64)
	var points := PackedVector2Array()
	for i in range(segments):
		var a := TAU * i / float(segments)
		points.append(centre + Vector2(cos(a) * rx, sin(a) * ry))
	return points


## Draws a closed outline through the points (pixel space), [param width] pixels thick,
## centred on the shape's edge and with smoothed sides. It is built from triangles rather
## than Godot's line drawing, so it is the same thickness in every Godot version.
static func outline_on(canvas: CanvasItem, points: PackedVector2Array, color: Color, width: float) -> void:
	var n := points.size()
	if n < 3 or width <= 0.0:
		return
	var normals := outward_normals(points)
	# Four rings of points, from inside to outside: faded, solid, solid, faded.
	var core := maxf(width - FEATHER, 0.0) * 0.5
	var edge := core + FEATHER
	var solid := color
	if width < FEATHER:
		# Thinner than the rim itself: draw it fainter instead.
		solid = Color(color.r, color.g, color.b, color.a * width / FEATHER)
	var clear := Color(color.r, color.g, color.b, 0.0)
	var offsets := [-edge, -core, core, edge]
	var ring_colors := [clear, solid, solid, clear]

	var vertices := PackedVector2Array()
	var colors := PackedColorArray()
	for r in range(4):
		var offset: float = offsets[r]
		var ring_color: Color = ring_colors[r]
		for i in range(n):
			vertices.append(points[i] + normals[i] * offset)
			colors.append(ring_color)
	var indices := PackedInt32Array()
	for r in range(3):
		for i in range(n):
			var j := (i + 1) % n
			var a := r * n + i
			var b := r * n + j
			var c := (r + 1) * n + i
			var d := (r + 1) * n + j
			indices.append(a)
			indices.append(c)
			indices.append(d)
			indices.append(a)
			indices.append(d)
			indices.append(b)
	RenderingServer.canvas_item_add_triangle_array(canvas.get_canvas_item(), indices, vertices, colors)


## For each point of a closed shape, the direction pointing straight out of the shape
## (length 1, or a little longer at corners so outlines keep their thickness there).
static func outward_normals(points: PackedVector2Array) -> PackedVector2Array:
	var n := points.size()
	# Which way round the points go decides which side is "out".
	var area := 0.0
	for i in range(n):
		area += points[i].cross(points[(i + 1) % n])
	var side := 1.0 if area > 0.0 else -1.0
	var normals := PackedVector2Array()
	for i in range(n):
		var before := (points[i] - points[(i - 1 + n) % n]).normalized()
		var after := (points[(i + 1) % n] - points[i]).normalized()
		var n1 := Vector2(before.y, -before.x) * side
		var n2 := Vector2(after.y, -after.x) * side
		var normal := (n1 + n2).normalized()
		if normal == Vector2.ZERO:
			normal = n1 if n1 != Vector2.ZERO else Vector2.UP
		# At a corner the average direction is shorter than it should be; stretch it (up to double).
		normals.append(normal / maxf(normal.dot(n1), 0.5))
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
