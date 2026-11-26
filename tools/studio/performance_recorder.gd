class_name PerformanceRecorder
extends SubViewport
## Records a buddy doing something (standing, walking, a dance move...) as a list of
## transparent pictures, for GIF and PNG export. It works for every kind of character, including
## ones drawn in code like Remix, because it draws the mate exactly as the desktop does
## ([MateRenderer]) into an off-screen picture (this SubViewport) and reads that back.
##
## Time is controlled, not real: each frame moves the mate on by exactly 1/fps seconds and waits
## for that frame to be drawn, so the recording is smooth however slow the computer is.
## [codeblock]
## var recorder := PerformanceRecorder.new()
## add_child(recorder)
## var clip = await recorder.record(character, PerformanceRecorder.Action.DANCE, Moves.find("moonwalk"), 4.0, 20.0, 200.0)
## # clip is a FrameExporter.Clip, or a String saying what went wrong
## [/codeblock]
## It needs a real window to draw into, so it does not work in headless mode.

## What the mate does while it is recorded.
enum Action { STAND, WALK, SIT, NAP, RANDOM_DANCES, DANCE }

## Draw the shadow under the mate.
var shadow := true
## Draw the notes, sparkles and hearts.
var effects := true

var _canvas: Node2D
var _brain: MateBrain
var _character: CharacterBase
var _frame := CharacterFrame.new()
var _height := 150.0
var _feet := Vector2.ZERO


func _init() -> void:
	transparent_bg = true
	disable_3d = true
	render_target_update_mode = SubViewport.UPDATE_DISABLED
	size = Vector2i(64, 64)
	_canvas = Node2D.new()
	_canvas.draw.connect(_draw_mate)
	add_child(_canvas)


## Records [param seconds] of [param character] doing [param action] (with [param move] for
## DANCE) at [param fps] frames a second, drawn [param height] pixels tall. Returns a
## [FrameExporter.Clip], or a [String] saying what went wrong. Must be awaited.
func record(character: CharacterBase, action: Action, move: DanceMove, seconds: float, fps: float,
		height: float, bpm: float = 120.0) -> Variant:
	if DisplayServer.get_name() == "headless":
		return "Recording needs a window to draw into; it does not work in headless mode."
	_character = character
	_height = clampf(height, 24.0, 1200.0)
	fps = clampf(fps, 1.0, 60.0)
	var count := clampi(ceili(seconds * fps), 1, GifDecoder.MAX_FRAMES)
	var step := 1.0 / fps
	if character is SpriteCharacter:
		(character as SpriteCharacter).load_now(true)  # every animation ready before the first frame

	# A stage like a mate's window: room for arms and side steps, and for a backflip above.
	var stage_w := ceili(maxf(1.7 * _height, (character.aspect_ratio + 1.0) * _height))
	var stage_h := ceili(1.95 * _height)
	size = Vector2i(stage_w, stage_h)
	_feet = Vector2(stage_w / 2.0, stage_h - roundf(0.14 * _height))
	canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST if character.pixel_art \
			else Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	# A brain of its own, with its own clock that only moves when told to.
	var now := [0.0]
	var clock := BeatClock.new()
	clock.time_source = func() -> float: return now[0]
	clock.set_bpm(bpm)
	var settings := AppSettings.new()
	settings.persist = false
	settings.wander = false
	settings.auto_dance = false
	settings.effects = effects
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	_brain = MateBrain.new(clock, Conductor.new(clock), settings, character, rng)
	_brain.height = _height
	_brain.left_x = -1000000.0
	_brain.right_x = 1000000.0
	_brain.top_y = -1000000.0
	_brain.floor_y = 0.0
	_brain.place(0.0, 0.0)
	_brain.wake()
	match action:
		Action.WALK:
			_brain.walk_to(1000000.0)
		Action.SIT:
			_brain.sit()
		Action.NAP:
			_brain.sleep()
		Action.RANDOM_DANCES:
			_brain.start_random_dance(8)
		Action.DANCE:
			if move != null:
				var moves: Array[DanceMove] = []
				for i in range(16):
					moves.append(move)
				_brain.start_dance(moves)
	# Let it settle into what it was asked to do, so the recording does not start mid-blend.
	for i in range(int(fps * 0.5)):
		now[0] += step
		_brain.update(step)

	var clip := FrameExporter.Clip.new()
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for i in range(count):
		now[0] += step
		_brain.update(step)
		_canvas.queue_redraw()
		await RenderingServer.frame_post_draw
		var image := get_texture().get_image()
		if image == null or image.is_empty():
			render_target_update_mode = SubViewport.UPDATE_DISABLED
			return "The picture could not be read back from the graphics card."
		clip.frames.append(image)
		clip.durations.append(step)
	render_target_update_mode = SubViewport.UPDATE_DISABLED
	_brain = null
	return clip


## Draws the mate the way [MateView] does on the desktop, following its feet so a walking mate
## stays in the middle of the picture (just as a mate's window follows it across the screen).
func _draw_mate() -> void:
	if _brain == null or _character == null:
		return
	var origin := Vector2(_brain.foot_x, _brain.floor_y) - _feet
	var feet := Vector2(_brain.foot_x, _brain.foot_y) - origin
	if shadow:
		var airborne := _brain.state == MateBrain.State.DRAG or _brain.state == MateBrain.State.FALL
		var lift := maxf(0.0, (_brain.floor_y - _brain.foot_y) / _brain.height) if airborne else _brain.body.y
		MateRenderer.draw_floor(_canvas, Vector2(feet.x, _feet.y), _height, _character.aspect_ratio, lift,
			_brain.energy, _brain.beat)
	_frame.clip = _brain.clip()
	_frame.clip_time = _brain.clip_time
	_frame.limbs = _brain.limbs
	_frame.time = _brain.time
	_frame.beat = _brain.beat
	_frame.energy = _brain.energy
	_frame.trail = _brain.trail
	MateRenderer.draw_character(_canvas, _character, _height, feet, _brain.body, _brain.facing, _frame)
	if effects:
		for p in _brain.particles.items:
			MateRenderer.draw_particle(_canvas, p, Vector2(p.x, p.y) - origin, _height)
