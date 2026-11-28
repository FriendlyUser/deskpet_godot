class_name ShapeBatch
## Filled shapes and outlines collected one after another, then drawn all at once
## ([method draw_on]) instead of one by one.
##
## Why: Godot's compatibility renderer (the one this app uses) cannot put two shapes made of
## triangles into one draw call. Each shape drawn on its own costs a draw call of its own, and
## new vertex and index buffers made for it on every redraw. Remix, drawn in code, is made of
## about 110 shapes, so drawing him one shape at a time meant about 110 draw calls and 220 new
## buffers each time he was drawn. That is cheap on a graphics card, but costly where pictures
## are drawn in software (Windows' WARP renderer, Mesa's llvmpipe on Linux), and it all comes
## out of the CPU. A batch holds every shape's triangles in one list, in the order they were
## added, so they are drawn exactly as before, one on top of the other, in one draw call.
##
## Shapes are added in pixel space with an optional transform ([param xform]). The triangles
## are worked out before the transform is applied, exactly as Godot would draw them with that
## transform set (see [method CanvasItem.draw_set_transform_matrix]), so a shape looks the same
## whether it is batched or drawn on its own.
##
## Edges are smoothed by a thin rim that fades from the colour to nothing (a "feather"), built
## into the shape itself, [constant FEATHER] pixels wide. That looks the same in every Godot
## version, and it works for see-through colours too.

## Width, in pixels, of the soft rim that smooths the edge of every shape.
const FEATHER := 1.0

## Every corner of every triangle so far, in the pixels of the canvas the batch is drawn on.
var vertices := PackedVector2Array()
## The colour at each of [member vertices].
var colors := PackedColorArray()
## The triangles: three indices into [member vertices] each.
var indices := PackedInt32Array()
## How many shapes are in the batch (each filled shape and each outline counts as one).
var shapes := 0

## How many batches have been drawn so far, in the whole app: each one is one draw call
## (handy for tests and measurements).
static var sent := 0


## True when there is nothing to draw.
func is_empty() -> bool:
	return indices.is_empty()


## Throws away everything in the batch.
func clear() -> void:
	vertices.clear()
	colors.clear()
	indices.clear()
	shapes = 0


## Adds a filled shape through [param points] (pixel space), in [param color], with a smooth
## edge. The shape must be convex or star-shaped around its middle (true for circles, boxes,
## hearts and stars), which lets it be drawn as a fan of triangles that cannot fail.
## [param xform] is applied to the finished shape (see the class description).
func add_fill(points: PackedVector2Array, color: Color, xform: Transform2D = Transform2D.IDENTITY) -> void:
	var n := points.size()
	if n < 3:
		return
	var centre := Vector2.ZERO
	for pt in points:
		centre += pt
	centre /= n
	var normals := Painter.outward_normals(points)
	# The rim straddles the true edge: half inside, half outside. Tiny shapes get a thinner
	# one so their inside does not turn inside out.
	var reach := 0.0
	for pt in points:
		reach = maxf(reach, centre.distance_squared_to(pt))
	var half := minf(FEATHER * 0.5, sqrt(reach) * 0.25)

	# Corner 0 is the middle; 1..n are the solid edge; n+1..2n are the faded-out rim.
	var corners := PackedVector2Array()
	corners.resize(2 * n + 1)
	corners[0] = centre
	for i in range(n):
		var push := normals[i] * half
		corners[1 + i] = points[i] - push
		corners[1 + n + i] = points[i] + push
	var base := vertices.size()
	vertices.append_array(corners if xform == Transform2D.IDENTITY else xform * corners)
	_add_colours(color, n + 1)
	_add_colours(Color(color.r, color.g, color.b, 0.0), n)
	for i in range(n):
		var a := base + 1 + i
		var b := base + 1 + (i + 1) % n
		# A slice of the solid middle...
		indices.append(base)
		indices.append(a)
		indices.append(b)
		# ...and the piece of rim outside it (two triangles).
		indices.append(a)
		indices.append(a + n)
		indices.append(b + n)
		indices.append(a)
		indices.append(b + n)
		indices.append(b)
	shapes += 1


## Adds a closed outline through [param points] (pixel space), [param width] pixels thick,
## centred on the shape's edge and with smoothed sides. Thinner than the rim itself, it is drawn
## fainter instead. [param xform] is applied to the finished outline (see the class description).
func add_outline(points: PackedVector2Array, color: Color, width: float,
		xform: Transform2D = Transform2D.IDENTITY) -> void:
	var n := points.size()
	if n < 3 or width <= 0.0:
		return
	var normals := Painter.outward_normals(points)
	# Four rings of points, from inside to outside: faded, solid, solid, faded.
	var core := maxf(width - FEATHER, 0.0) * 0.5
	var edge := core + FEATHER
	var solid := color
	if width < FEATHER:
		solid = Color(color.r, color.g, color.b, color.a * width / FEATHER)
	var clear_colour := Color(color.r, color.g, color.b, 0.0)

	var rings := PackedVector2Array()
	rings.resize(4 * n)
	for i in range(n):
		var pt := points[i]
		var normal := normals[i]
		rings[i] = pt - normal * edge
		rings[n + i] = pt - normal * core
		rings[2 * n + i] = pt + normal * core
		rings[3 * n + i] = pt + normal * edge
	var base := vertices.size()
	vertices.append_array(rings if xform == Transform2D.IDENTITY else xform * rings)
	_add_colours(clear_colour, n)
	_add_colours(solid, 2 * n)
	_add_colours(clear_colour, n)
	for r in range(3):
		var ring := base + r * n
		for i in range(n):
			var a := ring + i
			var b := ring + (i + 1) % n
			indices.append(a)
			indices.append(a + n)
			indices.append(b + n)
			indices.append(a)
			indices.append(b + n)
			indices.append(b)
	shapes += 1


## Draws everything in the batch onto [param canvas] as one piece, in the order it was added,
## and empties the batch. Its corners are in the canvas's own pixels, so the canvas's drawing
## transform is set back to none first, and left like that. Call it from the canvas's
## [code]_draw()[/code].
func draw_on(canvas: CanvasItem) -> void:
	if is_empty():
		return
	# (The same as canvas.draw_set_transform_matrix, without its check that this is inside
	# _draw(), so a test can draw a character without a screen.)
	RenderingServer.canvas_item_add_set_transform(canvas.get_canvas_item(), Transform2D.IDENTITY)
	draw_here(canvas)


## Like [method draw_on], but draws the batch with whatever transform the canvas is drawing
## with now (see [method CanvasItem.draw_set_transform_matrix]).
func draw_here(canvas: CanvasItem) -> void:
	if is_empty():
		return
	RenderingServer.canvas_item_add_triangle_array(canvas.get_canvas_item(), indices, vertices, colors)
	sent += 1
	clear()


## Adds [param count] copies of [param color] to [member colors].
func _add_colours(color: Color, count: int) -> void:
	var some := PackedColorArray()
	some.resize(count)
	some.fill(color)
	colors.append_array(some)
