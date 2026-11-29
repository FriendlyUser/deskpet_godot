class_name ActionClip
## An animation clip made by an artist that is something the mate [i]does[/i] rather than a dance:
## having a drink, taking a bow, running off and back. Its key starts with "action", such as
## [code]"action_take_a_bow"[/code].
##
## A dance is danced to the beat, repeated for as long as the move lasts, with music notes and a
## glowing floor. An action is played once through at its own speed, with no notes and no floor,
## and then the mate goes back to standing about (see [method MateBrain.do_action]). It can take
## the mate across the screen ([member travel]).

## The clip's key, always starting with "action", e.g. [code]"action_take_a_bow"[/code].
var id := ""
## The name shown in the "Actions" menu.
var display_name := ""
## How long one run of the clip takes, in seconds.
var seconds := 1.0
## Where the action takes the mate, or [code]null[/code] for one done on the spot.
var travel: ClipTravel = null


func _init(clip_id: String = "", menu_name: String = "", length_seconds: float = 1.0, where: ClipTravel = null) -> void:
	id = clip_id
	display_name = menu_name
	seconds = length_seconds
	travel = where
