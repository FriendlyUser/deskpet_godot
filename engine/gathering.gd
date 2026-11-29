class_name Gathering
## Mates who have met and are dancing together: the one routine they all dance, in step, and
## who is there. Two mates that meet say hello with a hop and a heart each, then dance
## [constant MOVES] moves together, with confetti to start; any other mate that comes by joins in.
## It is over when the routine is. Made by [method MeetUps.gather].
##
## The members are held by weak references: a brain holds its gathering, and the gathering must
## not hold the brain back in return, or neither would ever be let go of.

## How many moves a get-together dances.
const MOVES := 5
## How long they have to say hello before the dancing starts, at the least, in seconds.
const HELLO_SECONDS := 1.1

## The routine they dance, shared by every member.
var session: DanceSession
## The beat the dancing starts on.
var start_beat := 0.0
## The beat it is over by.
var end_beat := 0.0

var _members: Array[WeakRef] = []


func _init(dance: DanceSession, start: float, end: float) -> void:
	session = dance
	start_beat = start
	end_beat = end


## True once the routine is over.
func over(beat: float) -> bool:
	return session == null or session.finished or beat >= end_beat


## The mates at the get-together, in the order they came.
func members() -> Array[MateBrain]:
	var list: Array[MateBrain] = []
	for ref in _members:
		var mate: MateBrain = ref.get_ref()
		if mate != null:
			list.append(mate)
	return list


## Has [param mate] join (once). Tells the mate, with how many were there before it.
func add(mate: MateBrain) -> void:
	var there := members()
	if there.has(mate):
		return
	_members.append(weakref(mate))
	mate.join_gathering(self, there.size())


## Lets [param mate] go (called by the mate as it leaves).
func remove(mate: MateBrain) -> void:
	for i in range(_members.size() - 1, -1, -1):
		var held: Object = _members[i].get_ref()
		if held == null or held == mate:
			_members.remove_at(i)
