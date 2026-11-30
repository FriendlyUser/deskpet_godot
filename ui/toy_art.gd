class_name ToyArt
## Draws the toys a mate can be given ([MateBrain.Toy]): a bed to sleep in, a trampoline to bounce
## on, and the stick that pokes it ([method MateBrain.poke_with_stick]). Everything is drawn in
## code, from simple shapes, so it is as sharp at every size and needs no pictures.
##
## The toys stand on the floor under the mate, in its own window ([MateView]), which is wide enough
## for them and tall enough for the bounces: so a toy needs no window of its own, and works inside a
## room just the same. Each is drawn in two layers: [method add_behind] before the mate (the
## headboard, the pillow and the sheet; the trampoline's legs at the back, its mat and its springs)
## and [method add_in_front] after it (the blanket and the foot of the bed; the front of the
## trampoline's frame), so the mate is in bed under the blanket, or on the mat inside the frame.
##
## Sizes are in the mate's heights, worked out from [MateBrain]'s constants (the bed
## [constant MateBrain.BED_WIDTH] wide, its mattress [constant MateBrain.BED_LIFT] high, and so on),
## so the mate's feet are always where the mattress or the mat is.

## The bed's colours: a wooden frame, a white pillow and sheet, and a blue patchwork quilt.
const WOOD := Color("#c58a55")
const WOOD_DARK := Color("#8a5a33")
const WOOD_LIGHT := Color("#dfa871")
const PILLOW := Color("#fbf7ef")
const PILLOW_SHADE := Color("#ddd3c2")
const SHEET := Color("#f1e8d6")
const QUILT := Color("#6c9ee6")
const QUILT_DARK := Color("#4a78c2")
const QUILT_LIGHT := Color("#9cc0f4")
## The trampoline's colours: blue pads round a dark mat on grey legs, with silver springs.
const PAD := Color("#3f86e0")
const PAD_LIGHT := Color("#8cc0ff")
const PAD_DARK := Color("#2a5fa8")
const MAT := Color("#2a2d38")
const MAT_LINE := Color("#4a5064")
const LEG := Color("#8a93a6")
const LEG_DARK := Color("#5e6678")
const SPRING := Color("#c9ced8")
## The stick: brown bark, paler bare wood at the tip, and a leaf.
const BARK := Color("#7d4f27")
const BARK_LIGHT := Color("#a8743f")
const BARE_WOOD := Color("#e0bb86")
const LEAF := Color("#5ccf6a")

## Where the trampoline's frame is, round the mat: its middle, how far above the floor (in
## heights), and its half width and half depth as seen (a flat oval: it is seen from a little above).
const RIM_Y := 0.19
const RIM := Vector2(0.55, 0.1)
## The mat inside it (half width and half depth).
const MAT_SIZE := Vector2(0.47, 0.075)
## How far up the mate the quilt comes, above the mattress (in heights): over its lap.
const QUILT_UP := 0.25
## The stick's length and thickness, in heights, and how far it slants down away from the mate
## (radians).
const STICK_LENGTH := 0.55
const STICK_WIDTH := 0.042
const STICK_SLANT := 0.32
## The parts of the toys that look the same in every frame once a toy is all there ([method _kept]).
enum Layer { BED_BACK, BED_FRONT, TRAMPOLINE_BACK, TRAMPOLINE_FRONT }
## For how many of the mates' heights those parts are kept at most: each buddy and size makes a
## height of its own, and this is enough for a crowd of different buddies with a toy out at once
## (all four layers take about 120 KB at an everyday height). Past that, the height
## kept longest is let go of first.
const KEPT_HEIGHTS := 16

# The parts kept by _kept: height in pixels -> an Array with a ShapeBatch (or null) for each Layer,
# oldest first (a Dictionary keeps the order things went into it).
static var _kept_layers := {}


## Adds the parts of [param brain]'s toy that are behind the mate to [param batch]. [param at] is
## where the toy stands (the middle of it on the floor) in the canvas's pixels; [param h] the mate's
## height in pixels.
static func add_behind(batch: ShapeBatch, brain: MateBrain, at: Vector2, h: float) -> void:
	var look := _look(brain, at, h)
	if look.is_empty():
		return
	var xform: Transform2D = look[0]
	var alpha: float = look[1]
	var whole := brain.toy_shown >= 1.0  # (all there: full size and not faded, as the kept parts are)
	match brain.toy:
		MateBrain.Toy.BED:
			if whole:
				batch.add_batch(_kept(Layer.BED_BACK, h), xform)
			else:
				_bed_back(batch, h, xform, alpha)
		MateBrain.Toy.TRAMPOLINE:
			if whole:
				batch.add_batch(_kept(Layer.TRAMPOLINE_BACK, h), xform)
			else:
				_trampoline_frame_back(batch, h, xform, alpha)
			# (The mat gives under each landing, so it is made afresh in every frame.)
			_trampoline_mat(batch, h, xform, alpha, brain.toy_sag)


## Adds the parts of [param brain]'s toy that are in front of the mate to [param batch] (see
## [method add_behind]).
static func add_in_front(batch: ShapeBatch, brain: MateBrain, at: Vector2, h: float) -> void:
	var look := _look(brain, at, h)
	if look.is_empty():
		return
	var xform: Transform2D = look[0]
	var alpha: float = look[1]
	var whole := brain.toy_shown >= 1.0
	match brain.toy:
		MateBrain.Toy.BED:
			if whole:
				batch.add_batch(_kept(Layer.BED_FRONT, h), xform)
			else:
				_bed_front(batch, h, xform, alpha)
		MateBrain.Toy.TRAMPOLINE:
			if whole:
				batch.add_batch(_kept(Layer.TRAMPOLINE_FRONT, h), xform)
			else:
				_trampoline_front(batch, h, xform, alpha)


# One part of a toy that is all there (full size and not faded), for a mate [param h] pixels tall,
# in the toy's own pixels (its middle on the floor at 0, 0): made the first time it is asked for,
# then kept. Once a toy is all there it looks the same in every frame but for where it stands, which
# add_behind and add_in_front move it to as they copy it ([method ShapeBatch.add_batch]), and for
# the trampoline's mat, made afresh. A bed is 40 shapes: about 0.8 ms a frame to work out, on a
# 4-core computer, and a few microseconds to copy (about 0.1 ms in front of a buddy drawn in code,
# whose shapes come before it in the batch). The copies are exactly the shapes worked out afresh.
static func _kept(layer: Layer, h: float) -> ShapeBatch:
	var layers: Variant = _kept_layers.get(h)
	if layers == null:
		if _kept_layers.size() >= KEPT_HEIGHTS:
			_kept_layers.erase(_kept_layers.keys()[0])  # (the height kept longest)
		layers = [null, null, null, null]
		_kept_layers[h] = layers
	var kept: ShapeBatch = (layers as Array)[layer]
	if kept == null:
		kept = ShapeBatch.new()
		match layer:
			Layer.BED_BACK:
				_bed_back(kept, h, Transform2D.IDENTITY, 1.0)
			Layer.BED_FRONT:
				_bed_front(kept, h, Transform2D.IDENTITY, 1.0)
			Layer.TRAMPOLINE_BACK:
				_trampoline_frame_back(kept, h, Transform2D.IDENTITY, 1.0)
			Layer.TRAMPOLINE_FRONT:
				_trampoline_front(kept, h, Transform2D.IDENTITY, 1.0)
		(layers as Array)[layer] = kept
	return kept


## Adds the stick to [param batch], if there is one about: it comes in from one side of the mate
## and pokes it in the middle of its side. [param feet] is where the mate's feet are in the canvas's
## pixels, [param half_width] how far its side is from them, in pixels.
static func add_stick(batch: ShapeBatch, brain: MateBrain, feet: Vector2, h: float, half_width: float) -> void:
	if brain.stick_t < 0.0:
		return
	var reach := MateBrain.stick_reach(brain.stick_t)
	if reach.y <= 0.0:
		return
	var side := float(brain.stick_side)
	# It pokes about the middle of the mate (on a toy, the middle of it up there).
	var tip := Vector2(feet.x + side * (half_width + (1.0 - reach.x) * 0.2 * h),
		feet.y - (0.42 + maxf(0.0, brain.toy_top())) * h)
	var out := Vector2(side * cos(STICK_SLANT), sin(STICK_SLANT))
	var across := Vector2(-out.y, out.x) * side
	var length := STICK_LENGTH * h
	var path := PackedVector2Array()
	for i in range(9):
		var t := i / 8.0
		path.append(tip + out * length * t - across * sin(t * PI) * 0.035 * h)
	var thick := maxf(1.5, STICK_WIDTH * h)
	batch.add_stroke(path, _faded(BARK, reach.y), thick)
	var shine := PackedVector2Array()
	for i in range(1, 8):
		shine.append(path[i] - across * thick * 0.22)
	batch.add_stroke(shine, _faded(BARK_LIGHT, reach.y), maxf(1.0, thick * 0.3))
	# A twig off it, with a leaf at its end.
	var fork := path[5]
	var twig_end := fork + (out * 0.55 - across * 0.85).normalized() * 0.13 * h
	batch.add_stroke(PackedVector2Array([fork, twig_end]), _faded(BARK, reach.y), maxf(1.0, thick * 0.55))
	var leaf_turn := (twig_end - fork).angle() - 0.5 * side
	batch.add_fill(Painter.ellipse_pixels(Vector2.ZERO, 0.08 * h, 0.034 * h), _faded(LEAF, reach.y),
		Transform2D(leaf_turn, twig_end + Vector2.from_angle(leaf_turn) * 0.065 * h))
	# The bare tip it pokes with.
	batch.add_fill(Painter.ellipse_pixels(tip, thick * 0.55, thick * 0.5), _faded(BARE_WOOD, reach.y))


# The toy's placing and how much of it shows: [transform from the toy's own pixels (its middle on
# the floor at 0, 0) to the canvas's, alpha], or [] when there is nothing to draw. Springing up it
# grows from small, a little past its size and back; folding away it shrinks the same way.
static func _look(brain: MateBrain, at: Vector2, h: float) -> Array:
	if brain.toy == MateBrain.Toy.NONE or brain.toy_shown <= 0.0 or h <= 0.0:
		return []
	var s := brain.toy_shown
	var size := 1.0
	if s < 1.0:
		# (Springing up it overshoots a little; folding away it just shrinks.)
		size = lerpf(0.35, 1.0, Ease.out_back(s) if brain.toy_out() else Ease.in_out(s))
	return [Transform2D(0.0, Vector2(size, size), 0.0, at), Ease.clamp01(s * 2.5)]


# ---- The bed -----------------------------------------------------------------------------------

# The headboard with its posts, the sheet and the pillow (behind the mate).
static func _bed_back(batch: ShapeBatch, h: float, xform: Transform2D, alpha: float) -> void:
	var line := maxf(1.0, 0.012 * h)
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -0.005 * h), 0.7 * h, 0.06 * h), _faded(Color.BLACK, 0.18 * alpha), xform)
	# The headboard: an arched panel between two posts, with a paler panel let into it.
	var board := _arch(0.53 * h, -0.05 * h, -0.64 * h, -0.8 * h)
	batch.add_fill(board, _faded(WOOD, alpha), xform)
	batch.add_outline(board, _faded(WOOD_DARK, alpha), line, xform)
	var panel := _arch(0.42 * h, -0.3 * h, -0.6 * h, -0.71 * h)
	batch.add_fill(panel, _faded(WOOD_LIGHT, alpha), xform)
	batch.add_outline(panel, _faded(WOOD_DARK, 0.6 * alpha), line, xform)
	for x: float in [-0.56, 0.56]:
		_post(batch, Vector2(x * h, 0.0), 0.09 * h, 0.86 * h, h, xform, alpha)
	# The sheet over the mattress, and the pillow at the head of the bed.
	var sheet := PackedVector2Array([Vector2(-0.52 * h, -0.37 * h), Vector2(0.52 * h, -0.37 * h),
		Vector2(0.6 * h, -0.12 * h), Vector2(-0.6 * h, -0.12 * h)])
	batch.add_fill(sheet, _faded(SHEET, alpha), xform)
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -0.42 * h), 0.36 * h, 0.05 * h), _faded(PILLOW_SHADE, alpha), xform)
	var pillow := Painter.round_rect_pixels(Vector2(0.0, -0.5 * h), 0.76 * h, 0.22 * h, 0.1 * h)
	batch.add_fill(pillow, _faded(PILLOW, alpha), xform)
	batch.add_outline(pillow, _faded(PILLOW_SHADE, alpha), line, xform)
	# (A dent in the middle of it, where the mate leans back.)
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -0.47 * h), 0.2 * h, 0.04 * h), _faded(PILLOW_SHADE, 0.55 * alpha), xform)


# The quilt over the mate's lap, with its sheet turned down over the top, and the foot of the bed.
static func _bed_front(batch: ShapeBatch, h: float, xform: Transform2D, alpha: float) -> void:
	var line := maxf(1.0, 0.012 * h)
	var top := -(MateBrain.BED_LIFT + QUILT_UP)  # (the hem: the mate is under the quilt up to its middle)
	var quilt := PackedVector2Array()
	for i in range(13):
		var x := lerpf(-0.58, 0.58, i / 12.0)
		# A little higher over the mate's knees, in the middle.
		quilt.append(Vector2(x, top - 0.035 * exp(-x * x * 18.0)) * h)
	quilt.append(Vector2(0.63, -0.05) * h)
	for i in range(1, 12):
		var x := lerpf(0.63, -0.63, i / 12.0)
		quilt.append(Vector2(x, -0.035 + 0.015 * (1.0 - x * x / 0.4)) * h)
	quilt.append(Vector2(-0.63, -0.05) * h)
	batch.add_fill(quilt, _faded(QUILT, alpha), xform)
	# Patchwork: paler squares in a chequer, below the hem.
	var xs := [-0.6, -0.3, 0.0, 0.3, 0.6]
	var ys := [top + 0.05, lerpf(top + 0.05, -0.045, 0.5), -0.045]
	for row in range(ys.size() - 1):
		for col in range(xs.size() - 1):
			if (row + col) % 2 == 0:
				var a := Vector2(xs[col] + 0.012, ys[row] + 0.012)
				var b := Vector2(xs[col + 1] - 0.012, ys[row + 1] - 0.008)
				batch.add_fill(Painter.round_rect_pixels((a + b) * 0.5 * h, (b.x - a.x) * h, (b.y - a.y) * h, 0.02 * h),
					_faded(QUILT_LIGHT, 0.75 * alpha), xform)
	batch.add_outline(quilt, _faded(QUILT_DARK, alpha), line, xform)
	# The sheet turned down over the top of the quilt.
	var hem := PackedVector2Array()
	for i in range(13):
		var x := lerpf(-0.585, 0.585, i / 12.0)
		hem.append(Vector2(x, top - 0.035 * exp(-x * x * 18.0) - 0.005) * h)
	for i in range(13):
		var x := lerpf(0.6, -0.6, i / 12.0)
		hem.append(Vector2(x, top + 0.055 - 0.03 * exp(-x * x * 18.0)) * h)
	batch.add_fill(hem, _faded(PILLOW, alpha), xform)
	batch.add_outline(hem, _faded(PILLOW_SHADE, alpha), line, xform)
	# The foot of the bed: a low rail between two short posts.
	var rail := Painter.round_rect_pixels(Vector2(0.0, -0.075 * h), 1.22 * h, 0.075 * h, 0.03 * h)
	batch.add_fill(rail, _faded(WOOD, alpha), xform)
	batch.add_outline(rail, _faded(WOOD_DARK, alpha), line, xform)
	for x: float in [-0.6, 0.6]:
		_post(batch, Vector2(x * h, 0.0), 0.085 * h, 0.24 * h, h, xform, alpha)


# An arch: straight sides [param half] either side of the middle from [param bottom] up to
# [param shoulder], and a curved top rising to [param crown] in the middle.
static func _arch(half: float, bottom: float, shoulder: float, crown: float) -> PackedVector2Array:
	var points := PackedVector2Array([Vector2(-half, bottom)])
	for i in range(17):
		var t := i / 16.0
		points.append(Vector2(lerpf(-half, half, t), lerpf(shoulder, crown, sin(t * PI))))
	points.append(Vector2(half, bottom))
	return points


# A bedpost [param width] wide and [param tall] high standing at [param foot], with a round knob.
static func _post(batch: ShapeBatch, foot: Vector2, width: float, tall: float, h: float, xform: Transform2D,
		alpha: float) -> void:
	var post := Painter.round_rect_pixels(foot - Vector2(0.0, tall / 2.0), width, tall, width * 0.3)
	batch.add_fill(post, _faded(WOOD_DARK, alpha), xform)
	batch.add_fill(Painter.round_rect_pixels(foot - Vector2(width * 0.15, tall / 2.0), width * 0.3, tall * 0.85, width * 0.15),
		_faded(WOOD, alpha), xform)
	var knob := foot - Vector2(0.0, tall + width * 0.35)
	batch.add_fill(Painter.ellipse_pixels(knob, width * 0.62, width * 0.58), _faded(WOOD, alpha), xform)
	batch.add_outline(Painter.ellipse_pixels(knob, width * 0.62, width * 0.58), _faded(WOOD_DARK, alpha), maxf(1.0, 0.01 * h), xform)
	batch.add_fill(Painter.ellipse_pixels(knob - Vector2(width * 0.2, width * 0.2), width * 0.18, width * 0.14),
		_faded(WOOD_LIGHT, alpha), xform)


# ---- The trampoline ----------------------------------------------------------------------------

# Its shadow, its back legs, the back of its frame and its springs: the parts behind the mate that
# stay as they are while it bounces (the mat, which gives, is _trampoline_mat).
static func _trampoline_frame_back(batch: ShapeBatch, h: float, xform: Transform2D, alpha: float) -> void:
	var middle := Vector2(0.0, -RIM_Y * h)
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -0.005 * h), 0.62 * h, 0.06 * h), _faded(Color.BLACK, 0.18 * alpha), xform)
	for x: float in [-0.38, 0.38]:
		batch.add_fill(Painter.capsule_pixels(Vector2(x * h, -(RIM_Y + 0.07) * h), Vector2(x * h, -0.035 * h), 0.018 * h),
			_faded(LEG_DARK, alpha), xform)
	# The back half of the frame.
	batch.add_stroke(_rim(middle, h, PI, TAU), _faded(PAD_DARK, alpha), 0.062 * h, xform)
	batch.add_stroke(_rim(middle - Vector2(0.0, 0.012 * h), h, PI * 1.08, PI * 1.92), _faded(PAD, alpha), 0.04 * h, xform)
	# The springs, from the edge of the mat out to the frame.
	for i in range(16):
		var a := (i + 0.5) * TAU / 16.0
		var inner := middle + Vector2(cos(a) * MAT_SIZE.x, sin(a) * MAT_SIZE.y) * h * 0.97
		var outer := middle + Vector2(cos(a) * RIM.x, sin(a) * RIM.y) * h * 0.97
		batch.add_stroke(PackedVector2Array([inner, outer]), _faded(SPRING, alpha), maxf(1.0, 0.012 * h), xform)


# Its mat, pressed down by [param sag] (0 to 1), with the ring round its middle: over the springs.
static func _trampoline_mat(batch: ShapeBatch, h: float, xform: Transform2D, alpha: float, sag: float) -> void:
	var middle := Vector2(0.0, -RIM_Y * h)
	# The mat: its middle gives under a landing.
	var dip := MateBrain.MAT_GIVE * sag * h
	var mat := PackedVector2Array()
	for i in range(32):
		var a := i * TAU / 32.0
		var p := Vector2(cos(a) * MAT_SIZE.x, sin(a) * MAT_SIZE.y) * h
		var middling := 1.0 - (p.x / (MAT_SIZE.x * h)) * (p.x / (MAT_SIZE.x * h))
		p.y += dip * middling * (1.0 if sin(a) > 0.0 else 0.45)
		mat.append(middle + p)
	batch.add_fill(mat, _faded(MAT, alpha), xform)
	var ring := PackedVector2Array()
	for i in range(24):
		var a := i * TAU / 24.0
		var p := Vector2(cos(a) * MAT_SIZE.x * 0.62, sin(a) * MAT_SIZE.y * 0.62) * h
		p.y += dip * (1.0 - 0.6 * 0.6 * cos(a) * cos(a)) * (1.0 if sin(a) > 0.0 else 0.45)
		ring.append(middle + p)
	batch.add_outline(ring, _faded(MAT_LINE, alpha), maxf(1.0, 0.01 * h), xform)


# Its front legs and the front of its frame.
static func _trampoline_front(batch: ShapeBatch, h: float, xform: Transform2D, alpha: float) -> void:
	var middle := Vector2(0.0, -RIM_Y * h)
	for x: float in [-0.47, 0.47]:
		batch.add_fill(Painter.capsule_pixels(Vector2(x * h, -(RIM_Y - 0.05) * h), Vector2(x * h, -0.01 * h), 0.022 * h),
			_faded(LEG, alpha), xform)
		batch.add_fill(Painter.ellipse_pixels(Vector2(x * h, -0.008 * h), 0.04 * h, 0.014 * h), _faded(LEG_DARK, alpha), xform)
	batch.add_stroke(_rim(middle, h, 0.0, PI), _faded(PAD_DARK, alpha), 0.066 * h, xform)
	batch.add_stroke(_rim(middle - Vector2(0.0, 0.01 * h), h, 0.0, PI), _faded(PAD, alpha), 0.048 * h, xform)
	batch.add_stroke(_rim(middle - Vector2(0.0, 0.022 * h), h, PI * 0.12, PI * 0.88), _faded(PAD_LIGHT, 0.8 * alpha), 0.014 * h, xform)


# Points along the frame's oval round [param middle], from angle [param from] to [param to]
# (radians; 0 is its right end, PI/2 the front).
static func _rim(middle: Vector2, h: float, from: float, to: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	var steps := 20
	for i in range(steps + 1):
		var a := lerpf(from, to, float(i) / steps)
		points.append(middle + Vector2(cos(a) * RIM.x, sin(a) * RIM.y) * h)
	return points


## [param colour] with its transparency multiplied by [param alpha].
static func _faded(colour: Color, alpha: float) -> Color:
	return Color(colour.r, colour.g, colour.b, colour.a * Ease.clamp01(alpha))
