class_name TimerChip
## The little chip above a mate's head that shows its timer or focus session ([Timers]): a small
## dial and what is left. The dial is the time left as a slice of a clock face, emptying as the
## time goes; beside it, "4:59" for a timer, "Focus 24:59" or "Break 4:59" in a focus session. A
## timer that has rung and not been stopped says "Time's up!", with an exclamation mark on its
## dial; a focus session waiting for the player after a break says "Ready?", with a play sign.
## Its edge and its slice are gold for a timer, tomato red for focus and leaf green for a break.
##
## [MateView] draws it above the mate's head while no note shows there (a note says more). What it
## says changes once a second at most, and is drawn along with the mate when the mate is drawn
## anyway, or by itself after a moment ([member MatePicture.soon]): never on every frame, so a mate
## that only counts down still rests.
##
## A mate that is drawn on every frame anyway (one that dances) draws its chip on every frame too,
## so the chip is cheap to draw: what stays the same while the time goes (the pill, its edge, the
## dial's face and its sign, and how wide the text is) is worked out once for each wording and size
## and kept ([method kept]), and only copied to where the chip is. Just the slice of time left and
## the text are drawn afresh: about 20 microseconds a chip on a 4-core computer, where working it
## all out every time took about 85.

## How far above the mate's feet the bottom of the chip is, in the mate's heights: just above the
## top of the box round the mate (see [method MateStage._body_rect]), a little below where a note's
## bottom edge is. Like those, it goes up by as much again as the mate's hat reaches above the mate
## ([method MateView.hat_room]), so that it never covers the hat.
const LIFT := 1.22
## The chip, as dark as a note; and the face of its dial.
const BACK := Color(0.106, 0.114, 0.227, 0.92)
const FACE := Color("#fbf7ef")
## The colour of what it counts: a timer (the gold of a note's title), focus, and a break.
const TIMER := Color(1.0, 0.82, 0.4)
const FOCUS := Color("#ff6f5e")
const BREAK := Color("#5ccf6a")
## How many chips are kept at most (each wording, at each size and in each colour, see
## [method kept]): one for each mate that counts, and plenty for a crowd of them. Past that, the
## one kept longest is let go of first.
const KEPT_CHIPS := 16

# The chips kept by kept(): [the wording with every figure a 0, the text's size, the phase, whether
# it is a timer that went off] -> Kept, oldest first (a Dictionary keeps the order things went
# into it).
static var _kept := {}
# The shapes of the chip being drawn: a kept chip's, moved to where it is (see draw).
static var _shapes := ShapeBatch.new()


## What stays the same of a chip while its time goes (see [method kept]), with the chip's top left
## corner at (0, 0).
class Kept:
	## The pill, its edge, the dial's face and the sign on it.
	var shapes := ShapeBatch.new()
	## How big the chip is, in pixels.
	var size := Vector2.ZERO
	## The middle of its dial, and the dial's radius.
	var dial := Vector2.ZERO
	var radius := 0.0
	## Where its text starts, on the text's baseline.
	var text_at := Vector2.ZERO


## Draws [param countdown]'s chip on [param canvas] (in its _draw), its bottom middle at
## [param at] (the window's pixels), for a mate [param h] pixels tall. It stays inside the window.
static func draw(canvas: CanvasItem, countdown: Timers.Countdown, at: Vector2, h: float) -> void:
	var size := text_size(h)
	var parts := kept(countdown, size)
	var corner := _corner(parts.size, at, canvas.get_viewport_rect().size)
	_shapes.add_batch(parts.shapes, Transform2D(0.0, corner))
	_shapes.draw_on(canvas)
	var share := dial_share(countdown)
	if share > 0.0:
		# The time left, as a slice of the face from twelve o'clock round: drawn as an arc as thick as
		# the face's radius, which is a slice with smooth edges.
		canvas.draw_arc(corner + parts.dial, parts.radius * 0.5, -PI / 2.0, -PI / 2.0 + TAU * share,
			maxi(4, ceili(48.0 * share)), colour_of(countdown), parts.radius, true)
	var ink := TIMER if countdown.phase == Timers.Phase.TIMER and countdown.ringing else Color.WHITE
	canvas.draw_string(ThemeDB.fallback_font, corner + parts.text_at, countdown.chip, HORIZONTAL_ALIGNMENT_LEFT, -1, size, ink)


## The box round [param countdown]'s chip where [method draw] draws it, its bottom middle at
## [param at], for a mate [param h] pixels tall, in a window [param room] pixels in size.
static func box(countdown: Timers.Countdown, at: Vector2, h: float, room: Vector2) -> Rect2:
	var parts := kept(countdown, text_size(h))
	return Rect2(_corner(parts.size, at, room), parts.size)


## The size of a chip's text for a mate [param h] pixels tall (the rest of the chip goes by it).
static func text_size(h: float) -> int:
	return clampi(roundi(h * 0.085), 11, 18)


## What stays the same of [param countdown]'s chip while its time goes, with text [param size]
## big: worked out the first time it is asked for, and kept (at most [constant KEPT_CHIPS] chips).
## A chip is as wide as it would be with every figure a 0, so it keeps its width while the time
## goes, and one kept chip does for every time with as many figures ("4:59" to "0:00").
static func kept(countdown: Timers.Countdown, size: int) -> Kept:
	var key := [_measured(countdown.chip), size, countdown.phase, countdown.phase == Timers.Phase.TIMER and countdown.ringing]
	var parts: Kept = _kept.get(key)
	if parts == null:
		if _kept.size() >= KEPT_CHIPS:
			_kept.erase(_kept.keys()[0])  # (the one kept longest)
		parts = work_out(countdown, size)
		_kept[key] = parts
	return parts


## What stays the same of [param countdown]'s chip while its time goes, with text [param size] big,
## worked out afresh (see [method kept]): its shapes with the chip's top left corner at
## [param corner].
static func work_out(countdown: Timers.Countdown, size: int, corner: Vector2 = Vector2.ZERO) -> Kept:
	var font := ThemeDB.fallback_font
	var text_w := font.get_string_size(_measured(countdown.chip), HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var radius := roundf(size * 0.5)
	var pad := roundf(size * 0.5)
	var gap := roundf(size * 0.35)
	var box_h := roundf(size * 1.55)
	var box_w := ceilf(pad + 2.0 * radius + gap + text_w + pad)
	var parts := Kept.new()
	parts.size = Vector2(box_w, box_h)
	parts.dial = Vector2(pad + radius, box_h / 2.0)
	parts.radius = radius
	var baseline := (box_h - font.get_ascent(size) - font.get_descent(size)) / 2.0 + font.get_ascent(size)
	parts.text_at = Vector2(pad + 2.0 * radius + gap, roundf(baseline))
	var colour := colour_of(countdown)
	var shapes := parts.shapes
	var pill := Painter.round_rect_pixels(corner + parts.size / 2.0, box_w, box_h, box_h / 2.0)
	shapes.add_fill(pill, BACK)
	shapes.add_outline(pill, colour, maxf(1.5, size * 0.1))
	var dial := corner + parts.dial
	shapes.add_fill(Painter.ellipse_pixels(dial, radius, radius), FACE)
	if countdown.phase == Timers.Phase.READY:
		# A play sign: ready to start the next stretch of focus.
		var r := radius * 0.62
		shapes.add_fill(PackedVector2Array([dial + Vector2(-0.45 * r, -0.8 * r), dial + Vector2(0.85 * r, 0.0),
			dial + Vector2(-0.45 * r, 0.8 * r)]), colour)
	elif countdown.phase == Timers.Phase.TIMER and countdown.ringing:
		# An exclamation mark: it went off.
		shapes.add_fill(Painter.capsule_pixels(dial + Vector2(0.0, -0.55 * radius), dial + Vector2(0.0, 0.12 * radius),
			maxf(1.0, radius * 0.16)), BACK)
		shapes.add_fill(Painter.ellipse_pixels(dial + Vector2(0.0, 0.5 * radius), maxf(1.0, radius * 0.17),
			maxf(1.0, radius * 0.17)), BACK)
	return parts


## The colour of [param countdown]'s chip: gold for a timer, tomato red for focus (and the wait
## after a break), leaf green for a break.
static func colour_of(countdown: Timers.Countdown) -> Color:
	match countdown.phase:
		Timers.Phase.FOCUS, Timers.Phase.READY:
			return FOCUS
		Timers.Phase.BREAK:
			return BREAK
	return TIMER


## How much of the dial is a slice of time left, from 0 to 1: the whole seconds the chip shows, out
## of the whole count. 0 for a timer that went off and for the wait after a break (their dials have
## a sign instead).
static func dial_share(countdown: Timers.Countdown) -> float:
	if countdown.phase == Timers.Phase.READY or countdown.total <= 0.0 \
			or (countdown.phase == Timers.Phase.TIMER and countdown.ringing):
		return 0.0
	return clampf(countdown.shown_seconds() / countdown.total, 0.0, 1.0)


# Where the top left corner of a chip [param size] in size goes, its bottom middle at [param at],
# inside a window [param room] in size.
static func _corner(size: Vector2, at: Vector2, room: Vector2) -> Vector2:
	return Vector2(clampf(roundf(at.x - size.x / 2.0), 2.0, maxf(2.0, room.x - size.x - 2.0)),
		clampf(roundf(at.y - size.y), 2.0, maxf(2.0, room.y - size.y - 2.0)))


# [param text] with every figure a 0: what a chip's width is measured by.
static func _measured(text: String) -> String:
	var measured := text
	for figure in "123456789":
		measured = measured.replace(figure, "0")
	return measured
