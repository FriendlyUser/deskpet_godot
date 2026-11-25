class_name DanceSession
## A queue of dance moves being performed, one after the other, in time with the beat.
##
## One session can be shared by several mates, which is how the dance party keeps
## everyone on the same step. Make one with [method from_list] (a set list of moves that
## ends) or [method endless] (random moves forever).

## The move being danced right now.
var current: DanceMove
## The beat on which [member current] started.
var start_beat := 0.0
## Suggested travel direction for the current move (+1 right, -1 left).
## It flips after every move that travels, so a party zig-zags instead of drifting away.
var dir := 1
## Goes up by one every time the session moves on to a new move.
var serial := 0
## True once the last move has finished, or [method stop] was called.
var finished := false

var _queue: Array[DanceMove] = []
var _pool := Callable()  # returns the moves an endless session may pick from
var _endless := false
var _rng: RandomNumberGenerator


## A session that dances [param moves] in order, starting at [param beat], then ends.
## Returns [code]null[/code] if the list is empty.
static func from_list(beat: float, moves: Array[DanceMove]) -> DanceSession:
	if moves.is_empty():
		return null
	var session := DanceSession.new()
	session._queue = moves.duplicate()
	session.current = session._queue.pop_front()
	session.start_beat = beat
	return session


## A session that keeps picking random moves forever, never the same move twice in a row
## (unless there is only one). [param pool] is a [Callable] that returns the moves to pick
## from as an [code]Array[DanceMove][/code]. It is asked again before every move, so a move
## switched off part way through is not picked again. It must never return an empty list.
static func endless(beat: float, pool: Callable, rng: RandomNumberGenerator) -> DanceSession:
	var session := DanceSession.new()
	session._pool = pool
	session._endless = true
	session._rng = rng
	var first: Array = pool.call()
	session.current = first[rng.randi_range(0, first.size() - 1)]
	session.start_beat = beat
	return session


## Moves on to whichever move should be playing at [param beat].
## Safe to call as often as you like.
func update(beat: float) -> void:
	while not finished and beat >= start_beat + current.beats:
		var next := _next_move()
		if next == null:
			finished = true
			break
		if current.travels:
			dir = -dir
		start_beat += current.beats
		current = next
		serial += 1


## Ends the session; the mates dancing it go back to what they were doing.
func stop() -> void:
	finished = true


func _next_move() -> DanceMove:
	if not _endless:
		if _queue.is_empty():
			return null
		return _queue.pop_front()
	var moves: Array = _pool.call()
	var pick: DanceMove = moves[_rng.randi_range(0, moves.size() - 1)]
	while moves.size() > 1 and pick == current:
		pick = moves[_rng.randi_range(0, moves.size() - 1)]
	return pick
