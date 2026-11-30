class_name FishingArt
## Draws fishing ([Fishing], [FishingCatch]): the pond and its ripples, the rod and its line, the
## float, splashes, what is on the hook, and the catches lying about. The same drawing is used
## everywhere it is seen (the buddy's own window, the pond's window and each catch's window on the
## desktop, and the room inside the app's window), so the pieces line up exactly where one window
## ends and the next begins.
##
## The pond, the boot and the coin are cut out of the owner's pictures by
## [code]art/fishing/_source/make_fishing.py[/code]; the rod, the line, the float and the water's
## ripples and drops are drawn in code. The pictures are read the first time they are drawn, and
## kept while the app runs (three small pictures). They are drawn smoothly, with their mipmaps (they
## are shown far smaller than they are), the same in every window whatever its own filter: in a
## pixel-art buddy's window too, where a boot on the hook crosses into the pond's.

## Where the pictures are.
const FOLDER := "res://art/fishing/"
## Frames in the coin's turn (coin_16x1.webp), and how wide its face is in them.
const COIN_FRAMES := 16
const COIN_FACE := 128.0

const CORK := Color8(205, 168, 110)
const CORK_LINE := Color8(110, 78, 46)
const BLANK := Color8(126, 52, 40)
const BLANK_LINE := Color8(58, 24, 20)
const REEL := Color8(150, 160, 172)
const REEL_LINE := Color8(66, 74, 86)
const TIP := Color8(240, 70, 60)
const LINE := Color8(235, 240, 245, 200)
const FLOAT_TOP := Color8(230, 50, 50)
const FLOAT_BOTTOM := Color8(250, 250, 250)
const FLOAT_LINE := Color8(70, 30, 30)
const STICK := Color8(112, 80, 48)
const RIPPLE := Color(0.86, 0.94, 1.0)
const DROP := Color(0.84, 0.94, 1.0)
const SHADOW := Color(0.0, 0.0, 0.0, 0.22)

static var _pond: Texture2D
static var _boot: Texture2D
static var _coin: Array[Texture2D] = []
static var _read := false


## Reads the three pictures, once.
static func _read_pictures() -> void:
	if _read:
		return
	_read = true
	_pond = _texture("pond.webp")
	_boot = _texture("boot.webp")
	var sheet := _image("coin_%dx1.webp" % COIN_FRAMES)
	if sheet != null:
		var w := sheet.get_width() / COIN_FRAMES
		for i in range(COIN_FRAMES):
			var frame := sheet.get_region(Rect2i(i * w, 0, w, sheet.get_height()))
			frame.generate_mipmaps()
			_coin.append(_smooth(ImageTexture.create_from_image(frame)))


static func _image(file: String) -> Image:
	var bytes := FileAccess.get_file_as_bytes(FOLDER + file)
	var image := Image.new()
	if bytes.is_empty() or image.load_webp_from_buffer(bytes) != OK:
		Log.info("Could not read the fishing picture %s" % (FOLDER + file))
		return null
	return image


static func _texture(file: String) -> Texture2D:
	var image := _image(file)
	if image == null:
		return null
	image.generate_mipmaps()
	return _smooth(ImageTexture.create_from_image(image))


# [param texture], drawn with its mipmaps wherever it is drawn (see the top).
static func _smooth(texture: Texture2D) -> Texture2D:
	var wrapped := CanvasTexture.new()
	wrapped.diffuse_texture = texture
	wrapped.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return wrapped


## The pond picture (null if it cannot be read).
static func pond_texture() -> Texture2D:
	_read_pictures()
	return _pond


## The coin turned [param turn] radians round its upright axis (null if it cannot be read).
static func coin_frame(turn: float) -> Texture2D:
	_read_pictures()
	if _coin.is_empty():
		return null
	var i := posmod(roundi(turn / TAU * COIN_FRAMES), COIN_FRAMES)
	return _coin[i]


# ---- The pond ---------------------------------------------------------------------------------

## Draws [param fishing]'s pond and its ripples, shifted by [param offset] (what to take away from
## the mates' units to get the canvas's own).
static func draw_pond(canvas: CanvasItem, fishing: Fishing, offset: Vector2) -> void:
	if fishing.grown <= 0.0:
		return
	var picture := pond_texture()
	var r := Rect2(fishing.pond.position - offset, fishing.pond.size)
	var grown := fishing.grown
	var size := r.size * Vector2(lerpf(0.35, 1.0, grown), clampf(grown, 0.0, 1.2))
	var centre := r.get_center()
	var alpha := clampf(grown * 1.6, 0.0, 1.0)
	if picture != null:
		canvas.draw_texture_rect(picture, Rect2(centre - size / 2.0, size), false, Color(1, 1, 1, alpha))
	else:
		canvas.draw_set_transform(centre, 0.0, Vector2(1.0, size.y / maxf(size.x, 1.0)))
		canvas.draw_circle(Vector2.ZERO, size.x / 2.0, Color(0.27, 0.51, 0.67, alpha))
		canvas.draw_set_transform_matrix(Transform2D.IDENTITY)
	draw_ripples(canvas, fishing, offset)


## Draws [param fishing]'s ripples: rings spreading over the water and fading, seen lying flat
## like the pond.
static func draw_ripples(canvas: CanvasItem, fishing: Fishing, offset: Vector2) -> void:
	var h := fishing.brain.height
	var squash := 1.0 / (Fishing.POND_ASPECT * 0.8)
	for ripple in fishing.ripples:
		var t := clampf(ripple.z / Fishing.RIPPLE_SECONDS, 0.0, 1.0)
		var radius := ripple.w * h * (0.25 + 0.75 * Ease.out_cubic(t))
		var colour := Color(RIPPLE, 0.75 * (1.0 - t) * clampf(fishing.grown, 0.0, 1.0))
		canvas.draw_set_transform(Vector2(ripple.x, ripple.y) - offset, 0.0, Vector2(1.0, squash))
		canvas.draw_arc(Vector2.ZERO, radius, 0.0, TAU, 28, colour, maxf(1.0, 0.012 * h), true)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


# ---- The rod, the line and the float ---------------------------------------------------------

## Draws everything [param fishing]'s buddy holds or has on its line: the rod ([param rod], placed
## in the canvas's pixels by [method FishingRod.pose]), the line, the float or what is on the hook,
## and (with [param drops]) the drops of water splashed up. [param offset] is what to take away
## from the mates' units to get the canvas's own.
static func draw_gear(canvas: CanvasItem, fishing: Fishing, rod: FishingRod.Pose, offset: Vector2, drops: bool = true) -> void:
	var h := fishing.brain.height
	if not rod.held:
		canvas.draw_line(rod.stick_from, rod.stick_to, STICK, maxf(1.5, 0.016 * h), true)
		for s in [-1.0, 1.0]:
			canvas.draw_line(rod.stick_to, rod.stick_to + Vector2(s * 0.03, -0.045) * h, STICK, maxf(1.2, 0.012 * h), true)
	_draw_rod(canvas, rod, h)
	var tip := rod.tip()
	var end := fishing.float_at - offset
	var line_w := maxf(1.0, 0.006 * h)
	if fishing.hooked >= 0:
		var hook := fishing.hook_at - offset
		canvas.draw_line(tip, hook, LINE, line_w, true)
		_draw_hooked(canvas, fishing, hook)
	elif fishing.taut:
		canvas.draw_line(tip, end, LINE, line_w, true)
	elif fishing.cast_out:
		# Slack: the line hangs in a curve between the tip and the float.
		var points := PackedVector2Array()
		var sag := minf(0.12 * h, 0.25 * tip.distance_to(end))
		for i in range(17):
			var t := i / 16.0
			points.append(tip.lerp(end, t) + Vector2(0.0, sag * sin(PI * t)))
		canvas.draw_polyline(points, LINE, line_w, true)
	else:
		canvas.draw_line(tip, end, LINE, line_w, true)
	if fishing.hooked < 0 and fishing.under < 1.0:
		_draw_float(canvas, end, h, fishing.under, fishing.cast_out and fishing.phase == Fishing.Phase.WAITING)
	if drops:
		for d in fishing.drops:
			var fade := clampf(1.0 - d.age / 1.5, 0.0, 1.0)
			canvas.draw_circle(d.pos - offset, maxf(1.0, 0.009 * h), Color(DROP, 0.9 * fade), true, -1.0, true)


static func _draw_rod(canvas: CanvasItem, rod: FishingRod.Pose, h: float) -> void:
	var pts := rod.points
	if pts.size() < 2:
		return
	var total := FishingRod.BUTT + FishingRod.LENGTH
	var handle_end := roundi((FishingRod.BUTT + FishingRod.HANDLE) / total * (pts.size() - 1))
	var w0 := rod.width.x
	var w1 := rod.width.y
	_thick_line(canvas, pts.slice(handle_end), w0 * 0.8, w1, BLANK, BLANK_LINE)
	_thick_line(canvas, pts.slice(0, handle_end + 1), w0 * 1.25, w0 * 1.1, CORK, CORK_LINE)
	var reel_at := pts[roundi((FishingRod.BUTT + FishingRod.REEL_AT) / total * (pts.size() - 1))]
	var r := FishingRod.REEL_R * h
	var centre := reel_at + Vector2(0.0, 1.3 * r)
	canvas.draw_circle(centre, r, REEL, true, -1.0, true)
	canvas.draw_circle(centre, r, REEL_LINE, false, maxf(1.0, 0.006 * h), true)
	canvas.draw_circle(pts[pts.size() - 1], maxf(1.0, 0.008 * h), TIP, true, -1.0, true)
	if rod.fist.a > 0.0:
		canvas.draw_circle(rod.grip, rod.fist_r, rod.fist, true, -1.0, true)
		canvas.draw_circle(rod.grip, rod.fist_r, rod.fist.darkened(0.45), false, maxf(1.0, 0.007 * h), true)


## A tapered stroke along [param points], from [param w0] wide to [param w1], with an outline.
static func _thick_line(canvas: CanvasItem, points: PackedVector2Array, w0: float, w1: float, fill: Color, edge: Color) -> void:
	var n := points.size()
	if n < 2:
		return
	var left := PackedVector2Array()
	var right := PackedVector2Array()
	for i in range(n):
		var a := points[maxi(i - 1, 0)]
		var b := points[mini(i + 1, n - 1)]
		var d := (b - a).normalized()
		var normal := Vector2(-d.y, d.x)
		var w := lerpf(w0, w1, float(i) / (n - 1)) / 2.0
		left.append(points[i] + normal * w)
		right.append(points[i] - normal * w)
	right.reverse()
	var outline := left + right
	canvas.draw_colored_polygon(outline, fill)
	outline.append(outline[0])
	canvas.draw_polyline(outline, edge, maxf(1.0, minf(w0, 2.0) * 0.5), true)


## The float: red on top, white below, with a little dark stem, sinking as [param under] goes to 1;
## a ring on the water round it while it floats.
static func _draw_float(canvas: CanvasItem, at: Vector2, h: float, under: float, ring: bool) -> void:
	var r := Fishing.FLOAT_R * h
	var flat := 1.0 - clampf(under, 0.0, 1.0)
	if ring:
		canvas.draw_set_transform(at + Vector2(0.0, 0.2 * r), 0.0, Vector2(1.0, 0.3))
		canvas.draw_arc(Vector2.ZERO, 1.5 * r, 0.0, TAU, 24, Color(RIPPLE, 0.55), maxf(1.0, 0.01 * h), true)
		canvas.draw_set_transform_matrix(Transform2D.IDENTITY)
	canvas.draw_set_transform(at, 0.0, Vector2(1.0, flat))
	canvas.draw_line(Vector2(0.0, -r), Vector2(0.0, -1.6 * r), FLOAT_LINE, maxf(1.0, 0.008 * h), true)
	_half_disc(canvas, r, true, FLOAT_TOP)
	_half_disc(canvas, r, false, FLOAT_BOTTOM)
	canvas.draw_arc(Vector2.ZERO, r, 0.0, TAU, 20, FLOAT_LINE, maxf(1.0, 0.005 * h), true)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


static func _half_disc(canvas: CanvasItem, r: float, top: bool, colour: Color) -> void:
	var points := PackedVector2Array()
	for i in range(13):
		var a := PI * i / 12.0
		points.append(Vector2(cos(a) * r, (-sin(a) if top else sin(a)) * r))
	canvas.draw_colored_polygon(points, colour)


## What is on the hook, hanging below the end of the line at [param hook] while it is landed.
static func _draw_hooked(canvas: CanvasItem, fishing: Fishing, hook: Vector2) -> void:
	var h := fishing.brain.height
	if fishing.hooked == FishingCatch.Kind.COIN:
		var size := FishingCatch.COIN_SIZE * h
		_draw_coin(canvas, hook + Vector2(0.0, 0.5 * size), size, fishing.hooked_turn, 0.0, 1.0)
	else:
		var size := FishingCatch.BOOT_SIZE * h
		var swing := 0.35 * sin(fishing.hooked_turn)
		_draw_boot(canvas, hook + Vector2(0.0, 0.42 * size).rotated(swing), size, swing, false, 1.0)


# ---- What lies about -------------------------------------------------------------------------

## Draws [param caught], with its shadow on the floor, shifted by [param offset].
static func draw_catch(canvas: CanvasItem, caught: FishingCatch, offset: Vector2) -> void:
	var alpha := caught.alpha()
	if alpha <= 0.0:
		return
	var at := caught.pos - offset
	if caught.picked < 0.0:
		# The shadow stays on the floor, smaller the higher it is.
		var up := maxf(0.0, caught.floor_y - (caught.pos.y + caught.size * 0.5))
		var near := 1.0 - clampf(up / (caught.height * 1.2), 0.0, 1.0)
		if near > 0.02:
			var rx := caught.size * (0.55 if caught.kind == FishingCatch.Kind.BOOT else 0.4) * (0.6 + 0.4 * near)
			canvas.draw_set_transform(Vector2(at.x, caught.floor_y - offset.y), 0.0, Vector2(1.0, 0.22))
			canvas.draw_circle(Vector2.ZERO, rx, Color(SHADOW, SHADOW.a * near * alpha), true, -1.0, true)
			canvas.draw_set_transform_matrix(Transform2D.IDENTITY)
	if caught.kind == FishingCatch.Kind.COIN:
		_draw_coin(canvas, at, caught.size, caught.turn, caught.angle, alpha)
	else:
		_draw_boot(canvas, at, caught.size, caught.angle, caught.flip, alpha)
	if caught.picked >= 0.0:
		# (Picked up, or vanishing from a buddy's hands.)
		_draw_sparkles(canvas, at, caught.size, caught.picked / FishingCatch.PICKED_SECONDS)


static func _draw_boot(canvas: CanvasItem, at: Vector2, size: float, angle: float, flip: bool, alpha: float) -> void:
	_read_pictures()
	var w := size * FishingCatch.BOOT_ASPECT
	canvas.draw_set_transform(at, angle, Vector2(-1.0 if flip else 1.0, 1.0))
	# (Placed by where its weight is, as the physics has it: see FishingCatch.BOOT_WEIGHT.)
	var box := Rect2(Vector2(-w / 2.0, -size / 2.0) - FishingCatch.BOOT_WEIGHT * size, Vector2(w, size))
	if _boot != null:
		canvas.draw_texture_rect(_boot, box, false, Color(1, 1, 1, alpha))
	else:
		canvas.draw_rect(box, Color(0.4, 0.28, 0.18, alpha))
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


static func _draw_coin(canvas: CanvasItem, at: Vector2, size: float, turn: float, angle: float, alpha: float) -> void:
	var frame := coin_frame(turn)
	canvas.draw_set_transform(at, angle, Vector2.ONE)
	if frame != null:
		var k := size / COIN_FACE
		var fs := Vector2(frame.get_width(), frame.get_height()) * k
		canvas.draw_texture_rect(frame, Rect2(-fs / 2.0, fs), false, Color(1, 1, 1, alpha))
	else:
		canvas.draw_circle(Vector2.ZERO, size / 2.0, Color(0.78, 0.6, 0.35, alpha), true, -1.0, true)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## A few sparkles round a coin being picked up, [param t] of the way through (0 to 1).
static func _draw_sparkles(canvas: CanvasItem, at: Vector2, size: float, t: float) -> void:
	var fade := 1.0 - clampf(t, 0.0, 1.0)
	for i in range(5):
		var a := TAU * i / 5.0 + t * 2.0
		var p := at + Vector2.from_angle(a) * size * (0.55 + 0.5 * t)
		var s := size * 0.12 * (0.6 + 0.4 * sin(t * 12.0 + i))
		var star := PackedVector2Array([p + Vector2(0, -s), p + Vector2(s * 0.3, 0), p + Vector2(0, s), p + Vector2(-s * 0.3, 0)])
		canvas.draw_colored_polygon(star, Color(1.0, 0.95, 0.7, fade))


## The "!" over a buddy's head at a bite: a white bubble, at [param at] (its bottom middle).
static func draw_alert(canvas: CanvasItem, at: Vector2, h: float, alpha: float) -> void:
	var r := maxf(8.0, 0.11 * h)
	var centre := at - Vector2(0.0, r)
	canvas.draw_circle(centre, r, Color(1, 1, 1, 0.95 * alpha), true, -1.0, true)
	canvas.draw_circle(centre, r, Color(0.106, 0.114, 0.227, alpha), false, maxf(1.5, 0.012 * h), true)
	var red := Color(0.9, 0.2, 0.15, alpha)
	canvas.draw_line(centre + Vector2(0.0, -0.55 * r), centre + Vector2(0.0, 0.2 * r), red, maxf(2.0, 0.24 * r), true)
	canvas.draw_circle(centre + Vector2(0.0, 0.5 * r), maxf(1.2, 0.14 * r), red, true, -1.0, true)
