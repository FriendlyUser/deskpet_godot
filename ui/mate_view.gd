class_name MateView
extends Node2D
## The drawing surface inside a mate's window. Every frame the [MateStage] calls
## [method CanvasItem.queue_redraw], and [method _draw] paints the shadow, the character
## and the particles from what the [MateBrain] worked out.

## The brain whose mate is drawn.
var brain: MateBrain
## The character to draw.
var character: CharacterBase
## Character height in pixels.
var character_height := 150.0
## Where the window's top-left corner is on the screen, in pixels. The brain works in screen
## pixels, so this is subtracted to get positions inside the window.
var origin := Vector2.ZERO

var _frame := CharacterFrame.new()


## Picks smooth or pixel-sharp scaling to suit the character's artwork.
func use_character(new_character: CharacterBase) -> void:
	character = new_character
	if character.pixel_art:
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	else:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	queue_redraw()


func _draw() -> void:
	if brain == null or character == null:
		return
	var h := character_height
	var feet := Vector2(brain.foot_x, brain.foot_y) - origin

	# In the air the shadow stays on the floor and shrinks the higher the mate is.
	var airborne := brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL
	var floor_y := brain.floor_y - origin.y if airborne else feet.y
	var lift := maxf(0.0, (brain.floor_y - brain.foot_y) / brain.height) if airborne else brain.body.y
	MateRenderer.draw_floor(self, Vector2(feet.x, floor_y), h, character.aspect_ratio, lift, brain.energy, brain.beat)

	_frame.clip = brain.clip()
	_frame.clip_time = brain.clip_time
	_frame.limbs = brain.limbs
	_frame.time = brain.time
	_frame.beat = brain.beat
	_frame.energy = brain.energy
	_frame.trail = brain.trail
	MateRenderer.draw_character(self, character, h, feet, brain.body, brain.facing, _frame)

	for p in brain.particles.items:
		MateRenderer.draw_particle(self, p, Vector2(p.x, p.y) - origin, h)
