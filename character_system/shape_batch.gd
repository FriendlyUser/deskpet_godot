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


## Adds a line [param width] pixels thick along [param points] (pixel space: a path that does
## not close up), with round ends and smoothed sides, as one shape. Its sides are those of an
## outline ([method add_outline]) and its ends those of a line drawn with a filled capsule. Made
## in one piece instead of one capsule per straight part, it has far fewer triangles (an arc of
## Remix's: about 100 instead of 360), and nothing of it is drawn twice where the path bends, so a
## see-through colour is just as see-through all along it. [param xform] is applied to the
## finished line (see the class description).
func add_stroke(points: PackedVector2Array, color: Color, width: float,
		xform: Transform2D = Transform2D.IDENTITY) -> void:
	var path := _without_repeats(points)
	var radius := width * 0.5
	if path.size() < 2:
		if path.size() == 1 and width > 0.0:
			add_fill(Painter.capsule_pixels(path[0], path[0], radius), color, xform)
		return
	if width <= 0.0:
		return
	var n := path.size()
	var core := maxf(width - FEATHER, 0.0) * 0.5
	var edge := core + FEATHER
	var solid := color
	if width < FEATHER:
		solid = Color(color.r, color.g, color.b, color.a * width / FEATHER)
	var clear_colour := Color(color.r, color.g, color.b, 0.0)
	var sides := _path_sides(path)

	# The sides: four rails along the path, from one side to the other: faded, solid, solid, faded.
	var rails := PackedVector2Array()
	rails.resize(4 * n)
	var reach: Array[float] = [-edge, -core, core, edge]
	for k in range(4):
		for i in range(n):
			rails[k * n + i] = path[i] + sides[i] * reach[k]
	var base := vertices.size()
	vertices.append_array(rails if xform == Transform2D.IDENTITY else xform * rails)
	colors.append_array(_colour_run(clear_colour, n))
	colors.append_array(_colour_run(solid, 2 * n))
	colors.append_array(_colour_run(clear_colour, n))
	for k in range(3):
		for i in range(n - 1):
			var a := base + k * n + i
			var c := a + n
			indices.append_array([a, c, c + 1, a, c + 1, a + 1])

	# The two round ends, each half a circle out past its end of the path.
	var steps := clampi(int(radius * 0.8), 4, 16)
	_add_cap(path[n - 1], sides[n - 1], (path[n - 1] - path[n - 2]).normalized(), core, edge, steps, solid, clear_colour, xform)
	_add_cap(path[0], -sides[0], (path[0] - path[1]).normalized(), core, edge, steps, solid, clear_colour, xform)
	shapes += 1


## For each point of the path [param path], the direction straight out to one side of it (the
## same side all along): at a bend, between the two pieces' directions and a little longer, so
## the line keeps its thickness there (up to double, like [method Painter.outward_normals]).
static func _path_sides(path: PackedVector2Array) -> PackedVector2Array:
	var n := path.size()
	var across := PackedVector2Array()
	across.resize(n - 1)
	for i in range(n - 1):
		var along := (path[i + 1] - path[i]).normalized()
		across[i] = Vector2(-along.y, along.x)
	var sides := PackedVector2Array()
	sides.resize(n)
	sides[0] = across[0]
	sides[n - 1] = across[n - 2]
	for i in range(1, n - 1):
		var before := across[i - 1]
		var side := (before + across[i]).normalized()
		if side == Vector2.ZERO:
			side = before
		sides[i] = side / maxf(side.dot(before), 0.5)
	return sides


## Adds a round end of a line at [param end]: half a circle from [param side] round
## through [param out] (the way the path leaves, both length 1) to the other side, solid out to
## [param core] and fading out to [param edge], as the line's sides are.
func _add_cap(end: Vector2, side: Vector2, out: Vector2, core: float, edge: float, steps: int,
		solid: Color, clear_colour: Color, xform: Transform2D) -> void:
	var corners := PackedVector2Array()
	corners.resize(2 * steps + 3)
	corners[0] = end
	for s in range(steps + 1):
		var a := PI * s / float(steps)
		var way := side * cos(a) + out * sin(a)
		corners[1 + s] = end + way * core
		corners[2 + steps + s] = end + way * edge
	var base := vertices.size()
	vertices.append_array(corners if xform == Transform2D.IDENTITY else xform * corners)
	colors.append_array(_colour_run(solid, steps + 2))
	colors.append_array(_colour_run(clear_colour, steps + 1))
	for s in range(steps):
		var a := base + 1 + s
		var c := a + steps + 1
		indices.append_array([base, a, a + 1, a, c, c + 1, a, c + 1, a + 1])


## [param count] copies of [param color], for the corners of a line (see [method add_stroke]).
static func _colour_run(color: Color, count: int) -> PackedColorArray:
	var run := PackedColorArray()
	run.resize(count)
	run.fill(color)
	return run


## [param points] without any point that sits on top of the one before it.
static func _without_repeats(points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for pt in points:
		if out.is_empty() or out[out.size() - 1].distance_squared_to(pt) > 0.0001:
			out.append(pt)
	return out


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
