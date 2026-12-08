class_name HatArt
## The hats a mate can wear ([member MateSettings.hat]), drawn in code from simple shapes like the
## toys ([ToyArt]), so they are as sharp at every size and need no pictures.
##
## A hat is built in pixels around the middle of its base, which sits on the top of the head at
## (0, 0), with up as -y and the back of the head at +x; [param width] is how wide it is drawn there,
## and the hat is sized from it.
## The transform [param xform] then puts it on the head where the head is in this frame
## ([method CharacterBase.hat_spot]): it is the body's own transform ([method
## MateRenderer.character_transform]) times the spot's, so the hat leans, spins, squashes and turns
## round with the buddy, and a hat that is not the same on both sides (the bow, the witch's tip, the
## floppy Santa hat) is mirrored when the buddy turns to face the other way. Where a picture buddy
## spins round like a coin, its hat narrows with it ([method CharacterBase.hat_turn]). On a mate that
## is moving, the hat follows its head a moment late, tips and settles ([HatSway]).
##
## A hat looks the same in every frame but for where it is, so it is worked out once for a width
## and kept ([method add_kept]), as the toys' parts are: about 10 to 20 shapes, a few hundred
## microseconds to work out and a few microseconds to copy. Each mate's view keeps its own hat
## ([HatArt.Kept]), and the race each racer's, so however many mates wear hats, none is worked out
## again until it changes.

## Every hat, in the order the menu offers them. "" is no hat.
const HATS := ["party", "crown", "top_hat", "cowboy", "witch", "bobble", "chef", "santa", "flowers", "bow"]

## How far down the head a hat comes, as a share of its width: it sits on the head, not on top of
## the hair's very tip.
const SINK := 0.1
## How wide (pixels) a hat is drawn to measure how tall and how wide it is ([method height_of],
## [method side_of]): wide enough that the smooth rim round each shape, a pixel wide at any size,
## hardly counts.
const MEASURED_WIDTH := 1000.0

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

## How many times a hat has been worked out for [method add_kept] so far, in the whole app (handy for
## tests).
static var worked_out := 0

# How big each hat is (see height_of and side_of), worked out the first time it is asked for: hat ->
# Vector2(how far it reaches to its further side, how tall it is), as shares of its width.
static var _sizes := {}
# The box round each hat (see box_of), worked out along with its size: hat -> Rect2.
static var _boxes := {}


## A hat kept to be drawn again and again ([method add_kept]): its shapes, worked out for the hat and
## the width it was last asked for. Each [MateView] keeps one for its mate's hat, and the race one
## for each racer's.
class Kept:
	## The hat (its place in [constant HATS]) and the width (whole pixels) [member shapes] are for;
	## (-1, 0) before the first.
	var key := Vector2i(-1, 0)
	## The hat's shapes, round the middle of its base (see [method HatArt.add]).
	var shapes := ShapeBatch.new()


## The menu's name for [param hat] ("" for none).
static func shown_name(hat: String) -> String:
	return Labels.text("hat.none" if hat == "" else "hat." + hat)


## True if [param hat] is one of [constant HATS] (or "", no hat).
static func is_known(hat: String) -> bool:
	return hat == "" or hat in HATS


## Adds [param hat] to [param batch], about [param width] pixels wide at its base (to the whole
## pixel), placed by [param xform] (see the class description): copied from [param kept], which is
## worked out again only when the hat or its width in whole pixels is not the one it was last asked
## for. Exactly the shapes [method add] would add for that whole width. Nothing for "" or a hat it
## does not know.
static func add_kept(batch: ShapeBatch, hat: String, width: float, xform: Transform2D, kept: Kept) -> void:
	var which := HATS.find(hat)
	var pixels := roundi(width)
	if which < 0 or pixels <= 0:
		return
	var key := Vector2i(which, pixels)
	if kept.key != key:
		kept.shapes.clear()
		add(kept.shapes, hat, pixels, Transform2D.IDENTITY)
		kept.key = key
		worked_out += 1
	batch.add_batch(kept.shapes, xform)


## The transform that puts a hat on the head at [param spot] ([method CharacterBase.hat_spot]) of a
## character [param h] pixels tall whose pictures face [param forward] (1 right, -1 left: its
## [member CharacterBase.natural_facing]), in the character's own pixels (its feet at the origin,
## before it is turned round): there, tilted as the spot says, sunk into it a little ([constant SINK]),
## and turned so that its +x side (the Santa hat's flop, the witch hat's tip) is at the back of the
## head; [param turn] of its width across, as the head turns round ([method
## CharacterBase.hat_turn]). Times the character's own transform it is the [param xform] for
## [method add].
static func place(spot: Vector4, h: float, forward: int = 1, turn: float = 1.0) -> Transform2D:
	return Transform2D(deg_to_rad(spot.w), Vector2(spot.x, spot.y) * h) * Transform2D(0.0, Vector2(0.0, SINK * spot.z * h)) \
			* Transform2D(Vector2((-1.0 if forward >= 0 else 1.0) * turn, 0.0), Vector2(0.0, 1.0), Vector2.ZERO)


## How far [param hat], [param width] wide, reaches above the top of the head it sits on (in the
## same units as the width): what the mate's window needs above the head for it.
static func reach_of(hat: String, width: float) -> float:
	return maxf(0.0, height_of(hat) - SINK) * width if hat != "" else 0.0


## Adds [param hat] to [param batch], [param width] pixels wide at its base, placed by [param xform]
## (see the class description), worked out afresh (see [method add_kept]). Nothing for "" or a hat it
## does not know.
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


## How tall [param hat] stands above the middle of its base, as a share of its width (for making room
## for it in the mate's window: see [method reach_of]): the highest point of its shapes ([method add]),
## worked out once for each hat, [constant MEASURED_WIDTH] pixels wide, and kept. 0 for "" or a hat
## it does not know.
static func height_of(hat: String) -> float:
	return _size_of(hat).y


## How far [param hat] reaches out to the side of the middle of its base, on whichever side it reaches
## further, as a share of its width: from a third (the party hat) to nearly all of it (the cowboy hat's
## brim), for making room for it in the mate's window (see [method MateView.hat_overhang]). Worked out
## with [method height_of]. 0 for "" or a hat it does not know.
static func side_of(hat: String) -> float:
	return _size_of(hat).x


## The box round all of [param hat], as shares of its width, round the middle of its base (up is -y,
## as it is drawn: see the class description): for keeping a hat that sways inside its mate's window
## ([method MateView._add_hat]). Worked out with [method height_of]. Empty for "" or a hat it does
## not know.
static func box_of(hat: String) -> Rect2:
	_size_of(hat)
	return _boxes.get(hat, Rect2())


# How far hat reaches to its further side and how tall it is, as shares of its width (see side_of and
# height_of): from its shapes, MEASURED_WIDTH pixels wide, the first time it is asked for.
static func _size_of(hat: String) -> Vector2:
	var known: Variant = _sizes.get(hat)
	if known != null:
		return known
	if not HATS.has(hat):
		return Vector2.ZERO
	var shapes := ShapeBatch.new()
	add(shapes, hat, MEASURED_WIDTH, Transform2D.IDENTITY)
	var size := Vector2.ZERO
	var box := Rect2()
	for corner in shapes.vertices:
		size = Vector2(maxf(size.x, absf(corner.x)), maxf(size.y, -corner.y))
		box = box.expand(corner)
	_sizes[hat] = size / MEASURED_WIDTH
	_boxes[hat] = Rect2(box.position / MEASURED_WIDTH, box.size / MEASURED_WIDTH)
	return _sizes[hat]


# A cone from a base [param w] wide at [param base_y] up to a tip at [param tip_y], leaning to the
# side by [param lean].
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
	var half := 0.47 * w
	# One gold shape: the band, and five points along its top (it is star-shaped round its middle,
	# so it is one fill and one outline), with a pearl on each point.
	var crown := PackedVector2Array([Vector2(-half, 0.05 * w), Vector2(half, 0.05 * w)])
	var tops := PackedVector2Array()
	for i in range(5):
		var x := lerpf(half - 0.05 * w, -half + 0.05 * w, i / 4.0)
		var tall := 0.6 if i == 2 else (0.5 if i == 1 or i == 3 else 0.44)
		if i > 0:
			crown.append(Vector2(x + 0.106 * w, -0.2 * w))
		crown.append(Vector2(x, -tall * w))
		tops.append(Vector2(x, -tall * w - 0.02 * w))
	crown.insert(2, Vector2(half, -0.26 * w))
	crown.append(Vector2(-half, -0.26 * w))
	batch.add_fill(crown, GOLD, xform)
	batch.add_outline(crown, GOLD_DARK, line, xform)
	for at in tops:
		batch.add_fill(Painter.ellipse_pixels(at, 0.045 * w, 0.045 * w), GOLD_LIGHT, xform)
	# Three jewels in the band, on a lighter stripe.
	batch.add_fill(Painter.round_rect_pixels(Vector2(0.0, -0.07 * w), 2.0 * half - 0.06 * w, 0.06 * w, 0.03 * w), GOLD_LIGHT, xform)
	var jewels := [SAPPHIRE, RUBY, EMERALD]
	for i in range(3):
		batch.add_fill(Painter.ellipse_pixels(Vector2((i - 1) * 0.3 * w, -0.07 * w), 0.065 * w, 0.065 * w), jewels[i], xform)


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
	# Five flowers along an arch over the head, the middle one biggest, with leaves between them.
	# Each flower is one shape, its five petals round the edge of it, and a middle.
	for i in range(4):
		var t := (i + 0.5) / 4.0
		var at := Vector2(lerpf(-0.42, 0.42, t), -0.02 - 0.12 * sin(t * PI)) * w
		batch.add_fill(_leaf(at, 0.08 * w, 0.035 * w, (t - 0.5) * 1.2 + (PI if i < 2 else 0.0)), LEAF, xform)
	for i in range(5):
		var t := i / 4.0
		var at := Vector2(lerpf(-0.46, 0.46, t), -0.06 - 0.12 * sin(t * PI)) * w
		var r := (0.13 if i == 2 else 0.11) * w
		batch.add_fill(_flower(at, r, i * 0.7), PETALS[i % PETALS.size()], xform)
		batch.add_fill(Painter.ellipse_pixels(at, 0.32 * r, 0.32 * r), FLOWER_MIDDLE, xform)


# A flower [param r] across from its middle [param at] to the tips of its five round petals, turned
# by [param turn] (radians): one shape (it is star-shaped round its middle).
static func _flower(at: Vector2, r: float, turn: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	var count := clampi(roundi(r * 1.6), 25, 60)
	for k in range(count):
		var a := k * TAU / count
		points.append(at + Vector2.from_angle(a + turn) * r * (0.6 + 0.4 * absf(cos(2.5 * a))))
	return points


# A leaf [param length] long and [param thick] wide, pointed at both ends, from [param at] out along
# the angle [param turn] (radians).
static func _leaf(at: Vector2, length: float, thick: float, turn: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	var along := Vector2.from_angle(turn)
	var across := Vector2(-along.y, along.x)
	for k in range(13):
		var t := k / 12.0
		points.append(at + along * (t * length) + across * (sin(t * PI) * thick))
	for k in range(1, 12):
		var t := 1.0 - k / 12.0
		points.append(at + along * (t * length) - across * (sin(t * PI) * thick))
	return points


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
