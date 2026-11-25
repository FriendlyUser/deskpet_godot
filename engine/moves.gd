class_name Moves
## The library of built-in dance moves.
##
## To add a move of your own: write a script in [code]res://engine/moves/[/code] that
## [code]extends DanceMove[/code] (copy [code]bounce.gd[/code] to start), then add a
## [code]preload[/code] line for it below and add it to the list in [method all].

const BOUNCE = preload("res://engine/moves/bounce.gd")
const SWAY = preload("res://engine/moves/sway.gd")
const DISCO_POINT = preload("res://engine/moves/disco_point.gd")
const SIDE_STEP = preload("res://engine/moves/side_step.gd")
const SHUFFLE = preload("res://engine/moves/shuffle.gd")
const WIGGLE = preload("res://engine/moves/wiggle.gd")
const HEADBANG = preload("res://engine/moves/headbang.gd")
const POP_LOCK = preload("res://engine/moves/pop_lock.gd")
const STAR_JUMP = preload("res://engine/moves/star_jump.gd")
const TWIRL = preload("res://engine/moves/twirl.gd")
const TORNADO = preload("res://engine/moves/tornado.gd")
const BACKFLIP = preload("res://engine/moves/backflip.gd")
const CARTWHEEL = preload("res://engine/moves/cartwheel.gd")
const MOONWALK = preload("res://engine/moves/moonwalk.gd")
const STRUT = preload("res://engine/moves/strut.gd")

# Built once, the first time it is asked for, and shared from then on.
static var _all: Array[DanceMove] = []


## Every built-in move, in the order the menu shows them.
static func all() -> Array[DanceMove]:
	if _all.is_empty():
		var list: Array[DanceMove] = []
		list.append(BOUNCE.new())
		list.append(SWAY.new())
		list.append(DISCO_POINT.new())
		list.append(SIDE_STEP.new())
		list.append(SHUFFLE.new())
		list.append(WIGGLE.new())
		list.append(HEADBANG.new())
		list.append(POP_LOCK.new())
		list.append(STAR_JUMP.new())
		list.append(TWIRL.new())
		list.append(TORNADO.new())
		list.append(BACKFLIP.new())
		list.append(CARTWHEEL.new())
		list.append(MOONWALK.new())
		list.append(STRUT.new())
		_all = list
	return _all


## The built-in move with this [param id], or [code]null[/code] if there is none.
static func find(id: String) -> DanceMove:
	for move in all():
		if move.id == id:
			return move
	return null


## Wraps an artist-made animation clip so it can be queued like any other move.
static func from_clip(clip_id: String, menu_name: String, length_beats: float) -> DanceMove:
	return ClipMove.new(clip_id, menu_name, length_beats)
