class_name DrawnCharacter
extends CharacterBase
## Base class for characters drawn entirely in code, like Remix the DJ.
##
## Drawn characters stay sharp at any size and every limb follows the choreography,
## because the [MateBrain] hands them a full [LimbPose] for every frame.
##
## [b]How to make one[/b]
## [br]1. Make a folder in [code]res://characters/[/code], e.g. [code]res://characters/blobby/[/code].
## [br]2. Copy [code]res://characters/_templates/drawn_character_template.gd[/code] into it and
##    rename the copy to [code]character.gd[/code] (that exact name).
## [br]3. Change the name, the colours and [method paint]. The app finds it automatically.
##
## [method paint] works in character units with y pointing up: see [Painter].

## How far (pixels) a little animation may move from one drawing to the next (see
## [member ambient_speed]): less than the eye can see.
const AMBIENT_STEP := 0.5

## How many times a second a drawn character is drawn anew while it stands still, for its own
## little animations that the pose does not show (Remix's chest lights, say). 0 for a character
## that draws the same thing for the same pose. (While it moves it is drawn every frame anyway.)
var ambient_fps := 10.0
## Instead of [member ambient_fps]: how fast the fastest of those little animations moves, in
## character heights per second. The character is then drawn anew just often enough that none
## of it moves half a pixel at a time, whatever size it is drawn at (a bigger buddy is drawn
## more often). 0 to use [member ambient_fps].
var ambient_speed := 0.0


func _init() -> void:
	is_rigged = true


## How many times a second the character is drawn anew for its own little animations, at the
## size [param frame] is drawn at (see [member ambient_fps] and [member ambient_speed]).
func ticks_per_second(frame: CharacterFrame) -> float:
	if ambient_speed > 0.0:
		return ambient_speed * frame.height / AMBIENT_STEP
	return ambient_fps


## Ticks [method ticks_per_second] times a second (see [method CharacterBase.picture_key]).
func picture_key(frame: CharacterFrame) -> int:
	var rate := ticks_per_second(frame)
	return floori(frame.time * rate) if rate > 0.0 else 0


## Draw your character here using [param p] (a [Painter]). [param frame] holds the pose:
## [code]frame.limbs[/code] has the arm, leg and head angles and the [enum LimbPose.Face].
func paint(_p: Painter, _frame: CharacterFrame) -> void:
	pass


## Draws the character for one frame (see [method CharacterBase.draw_character]): all its
## shapes in one go, once [method paint] is done, in the colour variant [code]frame.colour[/code]
## says, if any.
func draw_character(canvas: CanvasItem, xform: Transform2D, height: float, frame: CharacterFrame) -> void:
	var painter := Painter.new(canvas, xform, height)
	painter.recolour = ColourVariants.look(frame.colour, self) if frame.colour != "" else null
	paint(painter, frame)
	painter.flush()


## Like [method draw_character], but leaves the character's shapes in [param shapes], after
## whatever is in it already, to be drawn later together with whatever comes after them (the
## shadow below and the sparkles above, in one draw call: see [MateView]). Should [method paint]
## draw on the painter's canvas itself, what is in [param shapes] so far is drawn there first
## (see [member Painter.canvas]).
func add_shapes(shapes: ShapeBatch, canvas: CanvasItem, xform: Transform2D, height: float, frame: CharacterFrame) -> void:
	var painter := Painter.new(canvas, xform, height, shapes)
	painter.recolour = ColourVariants.look(frame.colour, self) if frame.colour != "" else null
	paint(painter, frame)
