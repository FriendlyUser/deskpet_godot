class_name MateView
extends Node2D
## The drawing surface inside a mate's window. [method _draw] paints the shadow, the character
## and the particles from what the [MateBrain] worked out. The [MateStage] asks for that
## ([method CanvasItem.queue_redraw]) only when the mate would look different from what is on
## screen: see [method picture] and [MatePicture].

## The brain whose mate is drawn.
var brain: MateBrain
## The character to draw.
var character: CharacterBase
## Character height in pixels.
var character_height := 150.0
## Where the window's top-left corner is on the screen, in pixels. The brain works in screen
## pixels, so this is subtracted to get positions inside the window.
var origin := Vector2.ZERO
## True when the window follows the mate about (on the desktop). The feet are then drawn on a
## whole pixel of the window, which moves by whole pixels too: a mate walking along looks the
## same inside its window from one frame to the next, and need not be drawn again for that.
var whole_pixels := false

## A game of hide and seek going on, or null. Its bushes are always in front of the mates: the
## ones that cover this mate are drawn over it here too (see [HideAndSeekView]).
var game: HideAndSeek
## This mate's fishing, or null. The rod in its hand, and the parts of the line and the float that
## are inside this window, are drawn here (the pond's own window draws the rest: see [FishingView]).
var fishing: Fishing
## The catch it held up in its hands when it was last drawn (see [member Fishing.carrying]), or
## null: what the desktop tour checks.
var drawn_catch: FishingCatch
## This mate's timer or focus session, or null ([Timers] sets it): its chip ([TimerChip]) is drawn
## above the mate's head while no note shows there.
var timer: Timers.Countdown

## How long (milliseconds) the timer's chip may go on showing a time gone by, waiting for the mate
## to be drawn anyway, before it is drawn for itself (see [member MatePicture.soon]).
const CHIP_WAIT_MS := 900

## The most lines a note's text is broken into (see [method announce]).
const NOTE_LINES := 3

var _frame := CharacterFrame.new()
# The shapes of one drawing, collected so they are drawn together (see _draw).
var _shapes := ShapeBatch.new()

# A note shown above the mate for a few seconds (see announce()).
var _note_title := ""
var _note_text := ""
var _note_left := 0.0
var _note_age := 0.0
var _note_box: StyleBoxFlat
# The timer's chip last drawn ([member Timers.Countdown.serial]; -1 for none), and since when
# (milliseconds) the chip has said something newer (-1 while it has not).
var _chip_drawn := -1
var _chip_behind_since := -1


## Shows a little note above the mate for [param seconds]: [param title] small and gold (such
## as "Achievement unlocked"), [param text] below it. A new note replaces the last.
func announce(title: String, text: String, seconds: float = 5.0) -> void:
	_note_title = title
	_note_text = text
	_note_left = seconds
	_note_age = 0.0
	queue_redraw()


## True while a note is showing.
func announcing() -> bool:
	return _note_left > 0.0


## Fades out the note that is showing, if there is one.
func dismiss_note() -> void:
	if _note_left > 0.5:
		_note_left = 0.5


func _process(delta: float) -> void:
	if _note_left > 0.0:
		_note_left -= delta
		_note_age += delta


## Picks smooth or pixel-sharp scaling to suit the character's artwork.
func use_character(new_character: CharacterBase) -> void:
	character = new_character
	if character.pixel_art:
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	else:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	queue_redraw()


## Draws the shadow, the character and the particles, back to front. Everything made of shapes
## is collected in one [ShapeBatch] and drawn in one go: the shadow, a character drawn in code
## and the particles are then one draw call, however many shapes they have. (A picture
## character's picture goes between the shadow and the particles, so for it they are two.)
## Fewer draw calls matter most where pictures are drawn in software, without a graphics card.
func _draw() -> void:
	if brain == null or character == null:
		return
	var h := character_height
	var feet := feet_in_window()
	_shapes.clear()
	_chip_drawn = -1  # (none, unless the timer's chip is drawn below)
	if brain.hidden:
		# Behind a bush in hide and seek: only the leaves it throws up are seen.
		_draw_particles(h)
		return

	# A bed or a trampoline under the mate: the parts behind it first (see ToyArt).
	var toy := brain.toy
	var toy_at := toy_point()
	if toy != MateBrain.Toy.NONE:
		ToyArt.add_behind(_shapes, brain, toy_at, h)

	# In the air (or climbing up a window) the shadow stays on the floor, or on the window's top edge
	# it would come down on, and shrinks the higher the mate is. On a trampoline it is on the mat; in
	# bed there is none (the quilt is over it).
	var airborne := brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL or brain.climbing_up()
	var ground := brain.ground_below() if airborne else 0.0
	var floor_y := ground - origin.y if airborne else feet.y
	var lift := maxf(0.0, (ground - brain.foot_y) / brain.height) if airborne else brain.body.y
	if toy == MateBrain.Toy.TRAMPOLINE and brain.state == MateBrain.State.BOUNCE:
		floor_y = toy_at.y - brain.toy_top() * h
		lift = maxf(0.0, brain.body.y - brain.toy_top())
	if not (toy == MateBrain.Toy.BED and brain.in_bed()):
		MateRenderer.draw_floor(self, Vector2(feet.x, floor_y), h, character.aspect_ratio, lift, brain.energy, brain.beat, _shapes)

	MateRenderer.draw_character(self, character, h, feet, brain.body, brain.facing, current_frame(), _shapes)
	if toy != MateBrain.Toy.NONE:
		ToyArt.add_in_front(_shapes, brain, toy_at, h)
	if brain.stick_t >= 0.0:
		ToyArt.add_stick(_shapes, brain, feet, h, MateCrowd.half_width(brain) * 1.05)

	var covers := covering_bushes()
	if not covers.is_empty():
		_shapes.draw_on(self)
		for bush in covers:
			BushArt.draw(self, bush, bush.rect(game.floor_y), origin)
	if fishing != null and fishing.holding():
		_shapes.draw_on(self)
		var rod := FishingRod.pose(brain, character, feet, h, fishing.rod_angle, fishing.rod_bend)
		FishingArt.draw_gear(self, fishing, rod, origin)
		if fishing.alert > 0.0:
			FishingArt.draw_alert(self, feet - Vector2(0.0, (brain.body.y + 1.2) * h), h, clampf(fishing.alert * 3.0, 0.0, 1.0))
	drawn_catch = null
	if fishing != null and fishing.carrying != null:
		# Its catch in its hands, as it fetches it: in front of it.
		_shapes.draw_on(self)
		FishingArt.draw_catch(self, fishing.carrying, origin)
		drawn_catch = fishing.carrying
	_draw_particles(h)

	if shows_timer():
		TimerChip.draw(self, timer, feet - Vector2(0.0, (maxf(0.0, brain.body.y) + TimerChip.LIFT) * h), h)
		_chip_drawn = timer.serial
	if _note_left > 0.0:
		_draw_note(feet, h)


func _draw_particles(h: float) -> void:
	for p in brain.particles.items:
		MateRenderer.draw_particle(self, p, Vector2(p.x, p.y) - origin, h, _shapes)
	_shapes.draw_on(self)


## Where the mate's toy stands (the middle of it, on the floor), in the window's pixels: on whole
## pixels as the feet are (see [member whole_pixels]).
func toy_point() -> Vector2:
	var at := Vector2(brain.toy_x, brain.toy_y) - origin
	return at.round() if whole_pixels else at


## The bushes of [member game] in front of the mate where it is now, left to right (none when
## there is no game, or the mate is hidden).
func covering_bushes() -> Array[HideAndSeek.Bush]:
	var found: Array[HideAndSeek.Bush] = []
	if game == null or not game.running() or brain.hidden:
		return found
	var h := brain.height
	var reach := maxf(0.6, 0.6 * character.aspect_ratio + 0.2) * h
	var body := Rect2(brain.foot_x - reach, brain.foot_y - (brain.body.y + 1.5) * h, 2.0 * reach, (brain.body.y + 1.6) * h)
	for bush in game.bushes:
		if BushArt.frame_for(bush.rect(game.floor_y)).intersects(body):
			found.append(bush)
	return found


## What the character needs to know to draw the brain's pose now. (The same object every time,
## filled in afresh.)
func current_frame() -> CharacterFrame:
	_frame.clip = brain.clip()
	_frame.clip_time = brain.clip_time
	_frame.limbs = brain.limbs
	_frame.time = brain.time
	_frame.beat = brain.beat
	_frame.energy = brain.energy
	_frame.trail = brain.trail
	_frame.height = character_height
	return _frame


## Where the feet are drawn, in the window's pixels (see [member whole_pixels]).
func feet_in_window() -> Vector2:
	var feet := Vector2(brain.foot_x, brain.foot_y) - origin
	return feet.round() if whole_pixels else feet


## What this view would draw now, to compare with what it drew last (see [MatePicture]).
## Null until it has a brain and a character.
func picture() -> MatePicture:
	if brain == null or character == null:
		return null
	var picture := MatePicture.take(brain, character, character_height, feet_in_window(), current_frame(), announcing())
	if fishing != null and fishing.holding():
		# The rod, the line and the float: drawn again whenever they change (see Fishing.rod_serial;
		# the pond's ripples are drawn in its own window).
		picture.key.append(fishing.rod_serial)
		picture.lively = picture.lively or fishing.lively()
	if fishing != null and fishing.carrying != null:
		picture.key.append(fishing.carrying.serial)
		picture.lively = true
	if brain.toy != MateBrain.Toy.NONE or brain.stick_t >= 0.0:
		# A toy: drawn again whenever it changes (it springs up, folds away, its mat gives, or the
		# stick moves: then every frame).
		picture.key.append(brain.toy)
		picture.lively = picture.lively or brain.toy_busy()
	if shows_timer():
		# A timer's chip says something new once a second at most. That is drawn along with the mate
		# when it is drawn anyway (a breath, its own clip), or by itself once it has waited
		# CHIP_WAIT_MS: never on every frame, so a mate that only counts down still rests. A chip
		# that comes, or goes, is drawn at once.
		picture.soon.append(timer.serial)
		var now := Time.get_ticks_msec()
		if timer.serial == _chip_drawn:
			_chip_behind_since = -1
		elif _chip_behind_since < 0:
			_chip_behind_since = now
		picture.late = _chip_drawn < 0 or (_chip_behind_since >= 0 and now - _chip_behind_since >= CHIP_WAIT_MS)
	else:
		picture.late = true
	if brain.hidden:
		picture.key.append(1)
	elif game != null:
		# Behind bushes: drawn again whenever one of them moves, or the game changes.
		for bush in covering_bushes():
			picture.key.append(game.serial)
			picture.lively = picture.lively or bush.moving()
	return picture


## True while this mate's timer chip is drawn: it has a timer ([member timer]), no note shows (a
## note says more, where the chip would be), it is not hiding behind a bush, and no bite's alert
## shows where the chip would be (see [method FishingArt.draw_alert]).
func shows_timer() -> bool:
	return timer != null and timer.brain == brain and _note_left <= 0.0 and not brain.hidden \
			and (fishing == null or fishing.alert <= 0.0)


## Draws the note from announce() above the mate's head, inside the window, fading in and out.
func _draw_note(feet: Vector2, h: float) -> void:
	var font := ThemeDB.fallback_font
	var room := get_viewport_rect().size
	var widest := minf(room.x - 8.0, maxf(3.0 * h, 220.0))
	var title_size := clampi(roundi(h * 0.075), 10, 16)
	var text_size := clampi(roundi(h * 0.1), 12, 20)
	# Shrink a long name until it fits the window. A text too long for one line even then (a break
	# reminder's message) goes onto more lines instead, at most NOTE_LINES of them.
	while text_size > 11 and font.get_string_size(_note_text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x > widest - 16.0:
		text_size -= 1
	var lines := 1
	var text_w := font.get_string_size(_note_text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var text_h := float(text_size)
	if text_w > widest - 16.0:
		text_size = clampi(roundi(h * 0.08), 11, 16)
		var wrapped := font.get_multiline_string_size(_note_text, HORIZONTAL_ALIGNMENT_CENTER, widest - 18.0, text_size, NOTE_LINES)
		text_w = wrapped.x
		text_h = wrapped.y
		lines = NOTE_LINES
	var title_w := font.get_string_size(_note_title, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x
	var size := Vector2(minf(maxf(title_w, text_w) + 18.0, widest), title_size + text_h + 16.0)
	var top := feet.y - (brain.body.y + 1.3) * h - size.y
	var box := Rect2(Vector2(clampf(feet.x - size.x / 2.0, 4.0, maxf(4.0, room.x - size.x - 4.0)), maxf(4.0, top)), size)
	var alpha := clampf(minf(_note_age * 4.0, _note_left * 2.0), 0.0, 1.0)
	if _note_box == null:
		_note_box = StyleBoxFlat.new()
		_note_box.set_corner_radius_all(8)
		_note_box.set_border_width_all(2)
	_note_box.bg_color = Color(0.106, 0.114, 0.227, 0.94 * alpha)
	_note_box.border_color = Color(1.0, 0.82, 0.4, alpha)
	draw_style_box(_note_box, box)
	var x := box.position.x + 9.0
	var inner := box.size.x - 18.0
	draw_string(font, Vector2(x, box.position.y + 6.0 + title_size), _note_title, HORIZONTAL_ALIGNMENT_CENTER,
			inner, title_size, Color(1.0, 0.82, 0.4, alpha))
	if lines == 1:
		draw_string(font, Vector2(x, box.position.y + 8.0 + title_size + text_size), _note_text, HORIZONTAL_ALIGNMENT_CENTER,
				inner, text_size, Color(1, 1, 1, alpha))
	else:
		draw_multiline_string(font, Vector2(x, box.position.y + 8.0 + title_size + font.get_ascent(text_size)), _note_text,
				HORIZONTAL_ALIGNMENT_CENTER, inner, text_size, NOTE_LINES, Color(1, 1, 1, alpha))
