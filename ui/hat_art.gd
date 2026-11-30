class_name HatArt
## The hats a mate can wear ([member MateSettings.hat]), drawn in code from simple shapes like the
## toys ([ToyArt]), so they are as sharp at every size and need no pictures.
##
## A hat is built in pixels around the middle of its base, which sits on the top of the head at
## (0, 0), with up as -y; [param width] is the head's width there, and the hat is sized from it. The
## transform [param xform] then puts the hat on the head where it is in this frame, turned with it
## (see [method MateView.hat_transform]); it never scales, so a hat's soft edge stays one pixel wide
## however big the mate is.

## Every hat, in the order the menu offers them. "" is no hat.
const HATS := ["party", "crown", "top_hat", "cowboy", "witch", "bobble", "chef", "santa", "flowers", "bow"]

## How far down the head a hat comes, as a share of its width: it sits on the head, not on top of
## the hair's very tip.
const SINK := 0.1

const PARTY := Color("#ff6fb1")
const PARTY_DOTS := [Color("#ffe066"), Color("#6fd8ff"), Color("#9cf07a")]
const GOLD := Color("#f6c443")
const GOLD_DARK := Color("#c9902a")
const GOLD_LIGHT := Color("#fff0a8")
const RUBY := Color("#e0435b")
const SAPPHIRE := Color("#3f7fe0")
const EMERALD := Color("#36b36a")
const TOP_HAT := Color("#2b2b33")
const TOP_HAT_LIGHT := Color("#4a4a57")
const BAND_RED := Color("#c8323c")
const COWBOY := Color("#a8693a")
const COWBOY_DARK := Color("#7a4a26")
const COWBOY_LIGHT := Color("#c98b55")
const WITCH := Color("#5b3a8c")
const WITCH_DARK := Color("#3f2766")
const BUCKLE := Color("#f2d16b")
const BOBBLE := Color("#3fa7a0")
const BOBBLE_DARK := Color("#2c7d78")
const BOBBLE_BALL := Color("#fbf7ef")
const CHEF := Color("#fbfbf8")
const CHEF_SHADE := Color("#dcdcd6")
const SANTA := Color("#d8343f")
const SANTA_DARK := Color("#a52530")
const FUR := Color("#fbf7ef")
const FUR_SHADE := Color("#e2dccf")
const PETALS := [Color("#ff8fb8"), Color("#ffd166"), Color("#a7c7ff"), Color("#ffb3d9"), Color("#c3f0a0")]
const FLOWER_MIDDLE := Color("#ffef9a")
const LEAF := Color("#5ccf6a")
const BOW := Color("#ff5a8a")
const BOW_DARK := Color("#d63c6c")
const OUTLINE := Color(0.12, 0.1, 0.14, 0.55)


## The menu's name for [param hat] ("" for none).
static func shown_name(hat: String) -> String:
	return Labels.text("hat.none" if hat == "" else "hat." + hat)


## True if [param hat] is one of [constant HATS] (or "", no hat).
static func is_known(hat: String) -> bool:
	return hat == "" or hat in HATS


## Adds [param hat] to [param batch], [param width] pixels wide at its base, placed by [param xform]
## (see the class description). Nothing for "" or a hat it does not know.
static func add(batch: ShapeBatch, hat: String, width: float, xform: Transform2D) -> void:
	if width <= 0.0:
		return
	var w := width
	var line := maxf(1.0, 0.03 * w)
	match hat:
		"party":
			_party(batch, w, line, xform)
		"crown":
			_crown(batch, w, line, xform)
		"top_hat":
			_top_hat(batch, w, line, xform)
		"cowboy":
			_cowboy(batch, w, line, xform)
		"witch":
			_witch(batch, w, line, xform)
		"bobble":
			_bobble(batch, w, line, xform)
		"chef":
			_chef(batch, w, line, xform)
		"santa":
			_santa(batch, w, line, xform)
		"flowers":
			_flowers(batch, w, xform)
		"bow":
			_bow(batch, w, line, xform)


## How tall [param hat] stands above the top of the head, as a share of its width (for making room
## for it in the mate's window).
static func height_of(hat: String) -> float:
	match hat:
		"party", "witch", "santa":
			return 1.15
		"top_hat", "chef":
			return 0.9
		"crown", "cowboy", "bobble":
			return 0.6
		"flowers", "bow":
			return 0.35
	return 0.0


# A cone of [param color] from a base [param w] wide at [param base_y] up to a tip at [param tip],
# leaning to the side by [param lean].
static func _cone(w: float, base_y: float, tip_y: float, lean: float) -> PackedVector2Array:
	return PackedVector2Array([Vector2(-0.5 * w, base_y), Vector2(0.5 * w, base_y), Vector2(lean, tip_y)])


static func _party(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	var base := 0.05 * w
	var tip := -1.05 * w
	var cone := _cone(0.62 * w, base, tip, 0.04 * w)
	batch.add_fill(cone, PARTY, xform)
	batch.add_outline(cone, OUTLINE, line, xform)
	# Dots in three colours, smaller towards the tip.
	var dots := [Vector2(-0.12, -0.12), Vector2(0.13, -0.2), Vector2(-0.04, -0.42), Vector2(0.08, -0.62), Vector2(-0.02, -0.82)]
	for i in range(dots.size()):
		var at: Vector2 = dots[i] * w
		var r := (0.055 - 0.007 * i) * w
		batch.add_fill(Painter.ellipse_pixels(at, r, r), PARTY_DOTS[i % PARTY_DOTS.size()], xform)
	# The pompom on the tip, and the elastic's knot at the base.
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.04 * w, tip - 0.02 * w), 0.09 * w, 0.09 * w), PARTY_DOTS[0], xform)
	batch.add_fill(Painter.round_rect_pixels(Vector2(0.0, base), 0.64 * w, 0.07 * w, 0.03 * w), PARTY_DOTS[1], xform)


static func _crown(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	var half := 0.42 * w
	# Five points along the top, each a triangle, standing on the band.
	for i in range(5):
		var x := lerpf(-half, half, i / 4.0)
		var tall := 0.42 if i == 2 else (0.34 if i == 1 or i == 3 else 0.28)
		var spike := PackedVector2Array([Vector2(x - 0.13 * w, -0.16 * w), Vector2(x + 0.13 * w, -0.16 * w), Vector2(x, -tall * w - 0.16 * w)])
		batch.add_fill(spike, GOLD, xform)
		batch.add_outline(spike, GOLD_DARK, line, xform)
		batch.add_fill(Painter.ellipse_pixels(Vector2(x, -tall * w - 0.17 * w), 0.04 * w, 0.04 * w), GOLD_LIGHT, xform)
	var band := Painter.round_rect_pixels(Vector2(0.0, -0.06 * w), 2.0 * half + 0.1 * w, 0.22 * w, 0.03 * w)
	batch.add_fill(band, GOLD, xform)
	batch.add_outline(band, GOLD_DARK, line, xform)
	# Three jewels in the band.
	var jewels := [RUBY, SAPPHIRE, EMERALD]
	for i in range(3):
		var at := Vector2((i - 1) * 0.3 * w, -0.06 * w)
		batch.add_fill(Painter.ellipse_pixels(at, 0.06 * w, 0.06 * w), jewels[(i + 1) % 3], xform)
		batch.add_fill(Painter.ellipse_pixels(at - Vector2(0.02, 0.02) * w, 0.02 * w, 0.02 * w), GOLD_LIGHT, xform)


static func _top_hat(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	var brim := Painter.ellipse_pixels(Vector2(0.0, 0.0), 0.62 * w, 0.1 * w)
	batch.add_fill(brim, TOP_HAT, xform)
	batch.add_outline(brim, OUTLINE, line, xform)
	var crown := Painter.round_rect_pixels(Vector2(0.0, -0.42 * w), 0.66 * w, 0.8 * w, 0.06 * w)
	batch.add_fill(crown, TOP_HAT, xform)
	batch.add_outline(crown, OUTLINE, line, xform)
	batch.add_fill(Painter.round_rect_pixels(Vector2(-0.2 * w, -0.5 * w), 0.08 * w, 0.6 * w, 0.04 * w), TOP_HAT_LIGHT, xform)
	batch.add_fill(Painter.round_rect_pixels(Vector2(0.0, -0.13 * w), 0.67 * w, 0.14 * w, 0.02 * w), BAND_RED, xform)


static func _cowboy(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	# The brim, curled up at both ends.
	var brim := Painter.ellipse_pixels(Vector2(0.0, -0.02 * w), 0.82 * w, 0.13 * w)
	batch.add_fill(brim, COWBOY, xform)
	batch.add_outline(brim, COWBOY_DARK, line, xform)
	for side: float in [-1.0, 1.0]:
		var curl := Painter.ellipse_pixels(Vector2(side * 0.74 * w, -0.12 * w), 0.12 * w, 0.08 * w)
		batch.add_fill(curl, COWBOY, xform)
		batch.add_outline(curl, COWBOY_DARK, line, xform)
	var crown := Painter.round_rect_pixels(Vector2(0.0, -0.3 * w), 0.7 * w, 0.5 * w, 0.18 * w)
	batch.add_fill(crown, COWBOY, xform)
	batch.add_outline(crown, COWBOY_DARK, line, xform)
	# The dent on top, and the band.
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -0.5 * w), 0.16 * w, 0.05 * w), COWBOY_DARK, xform)
	batch.add_fill(Painter.round_rect_pixels(Vector2(0.0, -0.12 * w), 0.71 * w, 0.1 * w, 0.03 * w), COWBOY_DARK, xform)
	batch.add_fill(Painter.round_rect_pixels(Vector2(-0.18 * w, -0.33 * w), 0.06 * w, 0.28 * w, 0.03 * w), COWBOY_LIGHT, xform)


static func _witch(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	var brim := Painter.ellipse_pixels(Vector2(0.0, 0.0), 0.8 * w, 0.12 * w)
	batch.add_fill(brim, WITCH_DARK, xform)
	batch.add_outline(brim, OUTLINE, line, xform)
	# A tall cone whose tip bends over to one side.
	var cone := PackedVector2Array([Vector2(-0.38 * w, -0.04 * w), Vector2(0.38 * w, -0.04 * w), Vector2(0.12 * w, -0.78 * w),
		Vector2(0.0, -0.86 * w)])
	batch.add_fill(cone, WITCH, xform)
	batch.add_outline(cone, OUTLINE, line, xform)
	var tip := PackedVector2Array([Vector2(0.0, -0.86 * w), Vector2(0.12 * w, -0.78 * w), Vector2(0.36 * w, -1.12 * w)])
	batch.add_fill(tip, WITCH, xform)
	batch.add_outline(tip, OUTLINE, line, xform)
	batch.add_fill(Painter.round_rect_pixels(Vector2(0.0, -0.13 * w), 0.68 * w, 0.13 * w, 0.02 * w), WITCH_DARK, xform)
	var buckle := Painter.round_rect_pixels(Vector2(0.0, -0.13 * w), 0.16 * w, 0.14 * w, 0.02 * w)
	batch.add_outline(buckle, BUCKLE, maxf(1.0, 0.035 * w), xform)


static func _bobble(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	# The dome of the hat: the top half of an ellipse.
	var dome := PackedVector2Array()
	for i in range(17):
		var a := PI + i * PI / 16.0
		dome.append(Vector2(cos(a) * 0.5 * w, -0.08 * w + sin(a) * 0.5 * w))
	batch.add_fill(dome, BOBBLE, xform)
	batch.add_outline(dome, BOBBLE_DARK, line, xform)
	# The folded-up band, with ribs.
	var band := Painter.round_rect_pixels(Vector2(0.0, -0.04 * w), 1.04 * w, 0.18 * w, 0.06 * w)
	batch.add_fill(band, BOBBLE_DARK, xform)
	for i in range(7):
		var x := lerpf(-0.42, 0.42, i / 6.0) * w
		batch.add_stroke(PackedVector2Array([Vector2(x, -0.1 * w), Vector2(x, 0.02 * w)]), BOBBLE, maxf(1.0, 0.025 * w), xform)
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.0, -0.6 * w), 0.13 * w, 0.13 * w), BOBBLE_BALL, xform)


static func _chef(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	# Three puffs over a tall band.
	for puff: Array in [[Vector2(-0.26, -0.62), 0.27], [Vector2(0.26, -0.62), 0.27], [Vector2(0.0, -0.74), 0.32]]:
		var at: Vector2 = puff[0] * w
		var r: float = puff[1] * w
		batch.add_fill(Painter.ellipse_pixels(at, r, r * 0.9), CHEF, xform)
		batch.add_outline(Painter.ellipse_pixels(at, r, r * 0.9), CHEF_SHADE, line, xform)
	var band := Painter.round_rect_pixels(Vector2(0.0, -0.22 * w), 0.74 * w, 0.44 * w, 0.06 * w)
	batch.add_fill(band, CHEF, xform)
	batch.add_outline(band, CHEF_SHADE, line, xform)
	for x: float in [-0.18, 0.0, 0.18]:
		batch.add_stroke(PackedVector2Array([Vector2(x * w, -0.38 * w), Vector2(x * w, -0.06 * w)]), CHEF_SHADE,
			maxf(1.0, 0.02 * w), xform)


static func _santa(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	# A floppy cone that falls over to one side, a white fur band and a bobble.
	var cone := PackedVector2Array([Vector2(-0.45 * w, -0.06 * w), Vector2(0.45 * w, -0.06 * w), Vector2(0.2 * w, -0.66 * w),
		Vector2(-0.08 * w, -0.72 * w)])
	batch.add_fill(cone, SANTA, xform)
	batch.add_outline(cone, SANTA_DARK, line, xform)
	var flop := PackedVector2Array([Vector2(-0.08 * w, -0.72 * w), Vector2(0.2 * w, -0.66 * w), Vector2(0.55 * w, -0.5 * w)])
	batch.add_fill(flop, SANTA, xform)
	batch.add_outline(flop, SANTA_DARK, line, xform)
	var band := Painter.round_rect_pixels(Vector2(0.0, -0.05 * w), 1.0 * w, 0.2 * w, 0.1 * w)
	batch.add_fill(band, FUR, xform)
	batch.add_outline(band, FUR_SHADE, line, xform)
	batch.add_fill(Painter.ellipse_pixels(Vector2(0.58 * w, -0.48 * w), 0.12 * w, 0.12 * w), FUR, xform)
	batch.add_outline(Painter.ellipse_pixels(Vector2(0.58 * w, -0.48 * w), 0.12 * w, 0.12 * w), FUR_SHADE, line, xform)


static func _flowers(batch: ShapeBatch, w: float, xform: Transform2D) -> void:
	# Seven small flowers along an arch over the head, with a few leaves between them.
	for i in range(7):
		var t := i / 6.0
		var at := Vector2(lerpf(-0.48, 0.48, t), -0.06 - 0.1 * sin(t * PI)) * w
		if i % 2 == 1:
			batch.add_fill(Painter.ellipse_pixels(at + Vector2(0.0, 0.05 * w), 0.07 * w, 0.035 * w), LEAF, xform)
		var petal_r := 0.055 * w
		var colour: Color = PETALS[i % PETALS.size()]
		for k in range(5):
			var a := k * TAU / 5.0 + i
			batch.add_fill(Painter.ellipse_pixels(at + Vector2.from_angle(a) * 0.06 * w, petal_r, petal_r), colour, xform)
		batch.add_fill(Painter.ellipse_pixels(at, 0.04 * w, 0.04 * w), FLOWER_MIDDLE, xform)


static func _bow(batch: ShapeBatch, w: float, line: float, xform: Transform2D) -> void:
	# Two loops and two tails either side of a knot, sitting a little to one side of the top.
	var knot := Vector2(0.12 * w, -0.12 * w)
	for side: float in [-1.0, 1.0]:
		var loop := PackedVector2Array([knot, knot + Vector2(side * 0.34, -0.2) * w, knot + Vector2(side * 0.4, 0.0) * w,
			knot + Vector2(side * 0.34, 0.16) * w])
		batch.add_fill(loop, BOW, xform)
		batch.add_outline(loop, BOW_DARK, line, xform)
		var tail := PackedVector2Array([knot, knot + Vector2(side * 0.16, 0.3) * w, knot + Vector2(side * 0.06, 0.32) * w])
		batch.add_fill(tail, BOW_DARK, xform)
	batch.add_fill(Painter.ellipse_pixels(knot, 0.08 * w, 0.08 * w), BOW_DARK, xform)
