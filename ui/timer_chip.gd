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

## How far above the mate's feet the bottom of the chip is, in the mate's heights: just above the
## top of the box round the mate (see [method MateStage._body_rect]), a little below where a note's
## bottom edge is.
const LIFT := 1.22
## The chip, as dark as a note; and the face of its dial.
const BACK := Color(0.106, 0.114, 0.227, 0.92)
const FACE := Color("#fbf7ef")
## The colour of what it counts: a timer (the gold of a note's title), focus, and a break.
const TIMER := Color(1.0, 0.82, 0.4)
const FOCUS := Color("#ff6f5e")
const BREAK := Color("#5ccf6a")


## Draws [param countdown]'s chip on [param canvas] (in its _draw), its bottom middle at
## [param at] (the window's pixels), for a mate [param h] pixels tall. It stays inside the window.
static func draw(canvas: CanvasItem, countdown: Timers.Countdown, at: Vector2, h: float) -> void:
	var font := ThemeDB.fallback_font
	var size := clampi(roundi(h * 0.085), 11, 18)
	var text := countdown.chip
	# (As wide as it would be with every figure a 0: the chip keeps its width while the time goes.)
	var measured := text
	for figure in "123456789":
		measured = measured.replace(figure, "0")
	var text_w := font.get_string_size(measured, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var radius := roundf(size * 0.5)
	var pad := roundf(size * 0.5)
	var gap := roundf(size * 0.35)
	var box_h := roundf(size * 1.55)
	var box_w := ceilf(pad + 2.0 * radius + gap + text_w + pad)
	var room := canvas.get_viewport_rect().size
	var left := clampf(roundf(at.x - box_w / 2.0), 2.0, maxf(2.0, room.x - box_w - 2.0))
	var top := clampf(roundf(at.y - box_h), 2.0, maxf(2.0, room.y - box_h - 2.0))
	var box := Rect2(left, top, box_w, box_h)
	var colour := colour_of(countdown)

	var shapes := ShapeBatch.new()
	var pill := Painter.round_rect_pixels(box.get_center(), box.size.x, box.size.y, box.size.y / 2.0)
	shapes.add_fill(pill, BACK)
	shapes.add_outline(pill, colour, maxf(1.5, size * 0.1))
	var dial := Vector2(left + pad + radius, box.get_center().y)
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
	shapes.draw_on(canvas)
	var share := dial_share(countdown)
	if share > 0.0:
		# The time left, as a slice of the face from twelve o'clock round: drawn as an arc as thick as
		# the face's radius, which is a slice with smooth edges.
		canvas.draw_arc(dial, radius * 0.5, -PI / 2.0, -PI / 2.0 + TAU * share, maxi(4, ceili(48.0 * share)), colour,
			radius, true)
	var baseline := box.position.y + (box_h - font.get_ascent(size) - font.get_descent(size)) / 2.0 + font.get_ascent(size)
	var ink := TIMER if countdown.phase == Timers.Phase.TIMER and countdown.ringing else Color.WHITE
	canvas.draw_string(font, Vector2(left + pad + 2.0 * radius + gap, roundf(baseline)), text, HORIZONTAL_ALIGNMENT_LEFT, -1,
		size, ink)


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
