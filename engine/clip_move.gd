class_name ClipMove
extends DanceMove
## A dance move made from an animation clip drawn by an artist (for example Kori's
## "Ice Skate"). The pictures do all the moving, so the pose itself stays neutral and happy.


## [param clip_id] is the clip's key (such as [code]"dance_ice_skate"[/code]),
## [param menu_name] the menu name and [param length_beats] how long it plays.
func _init(clip_id: String = "dance", menu_name: String = "Dance", length_beats: float = 4.0) -> void:
	id = clip_id
	display_name = menu_name
	beats = length_beats
	clip = clip_id


## This move's pose [param t] beats after it started (see [method DanceMove.evaluate]).
func evaluate(_t: float, _dir: int) -> MoveFrame:
	return happy()
