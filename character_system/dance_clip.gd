class_name DanceClip
## An animation clip made by an artist that is offered as a dance move,
## such as Kori's "Ice Skate".

## The clip's key, always starting with "dance", e.g. [code]"dance_ice_skate"[/code].
var id := ""
## The name shown in the "Dance move" menu.
var display_name := ""
## How long one run of the clip takes, in seconds.
var seconds := 1.0


func _init(clip_id: String = "", menu_name: String = "", length_seconds: float = 1.0) -> void:
	id = clip_id
	display_name = menu_name
	seconds = length_seconds
