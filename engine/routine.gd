class_name Routine
## A named sequence of moves, picked from the menu under "Routine".
##
## To add your own, add a line to [method all] with a label key and a list of move ids
## (the [code]id[/code] of each move, see [code]res://engine/moves/[/code]), and add the key
## with its menu name to [constant Labels.DEFAULTS] (so it can be renamed like every label).

## The name shown in the menu.
var display_name := ""
## The ids of the moves, in the order they are danced.
var move_ids: PackedStringArray = PackedStringArray()


func _init(menu_name: String = "", ids: PackedStringArray = PackedStringArray()) -> void:
	display_name = menu_name
	move_ids = ids


## Every routine, in menu order.
static func all() -> Array[Routine]:
	var list: Array[Routine] = []
	list.append(Routine.new(Labels.text("routine.disco_fever"), PackedStringArray(["strut", "disco", "sway", "twirl", "sidestep", "disco", "twirl"])))
	list.append(Routine.new(Labels.text("routine.street"), PackedStringArray(["poplock", "shuffle", "headbang", "moonwalk", "backflip"])))
	list.append(Routine.new(Labels.text("routine.acrobat"), PackedStringArray(["starjump", "cartwheel", "tornado", "backflip", "twirl"])))
	list.append(Routine.new(Labels.text("routine.chill"), PackedStringArray(["sway", "bounce", "wiggle", "sidestep", "sway"])))
	return list


## The moves of this routine. Ids that do not match a move are skipped.
func resolve() -> Array[DanceMove]:
	var moves: Array[DanceMove] = []
	for id in move_ids:
		var move := Moves.find(id)
		if move != null:
			moves.append(move)
	return moves


## The routine without the moves that are switched off ([param switched_on] lists the ones
## that are on). Empty if that leaves nothing.
func resolve_enabled(switched_on: Array[DanceMove]) -> Array[DanceMove]:
	var moves: Array[DanceMove] = []
	for move in resolve():
		if switched_on.has(move):
			moves.append(move)
	return moves
