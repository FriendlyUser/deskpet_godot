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


## How many times a second a drawn character is drawn anew while it stands still, for its own
## little animations that the pose does not show (Remix's chest lights, say). 0 for a character
## that draws the same thing for the same pose. (While it moves it is drawn every frame anyway.)
var ambient_fps := 10.0


func _init() -> void:
	is_rigged = true


## Ticks [member ambient_fps] times a second (see [method CharacterBase.picture_key]).
func picture_key(frame: CharacterFrame) -> int:
	return floori(frame.time * ambient_fps) if ambient_fps > 0.0 else 0


## Draw your character here using [param p] (a [Painter]). [param frame] holds the pose:
## [code]frame.limbs[/code] has the arm, leg and head angles and the [enum LimbPose.Face].
func paint(_p: Painter, _frame: CharacterFrame) -> void:
	pass


## Draws the character for one frame (see [method CharacterBase.draw_character]).
func draw_character(canvas: CanvasItem, xform: Transform2D, height: float, frame: CharacterFrame) -> void:
	var painter := Painter.new(canvas, xform, height)
	paint(painter, frame)
