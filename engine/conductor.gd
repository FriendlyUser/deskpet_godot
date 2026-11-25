class_name Conductor
## Runs the non-stop dance party that every mate joins when it is switched on
## (right-click a mate, then "Dance party").

## True while the party is on.
var party_on := false
## The shared session every mate dances while the party is on, otherwise [code]null[/code].
var session: DanceSession = null
## The moves the party picks from: a [Callable] returning an [code]Array[DanceMove][/code].
## The app points it at the built-in moves that are switched on. It must never return an
## empty list.
var pool: Callable

var _clock: BeatClock
var _rng := RandomNumberGenerator.new()


func _init(clock: BeatClock) -> void:
	_clock = clock
	_rng.randomize()
	pool = func() -> Array[DanceMove]: return Moves.all()


## Starts ([param on] = true) or stops the party.
func set_party(on: bool) -> void:
	if on == party_on:
		return
	party_on = on
	if session != null:
		session.stop()
	if on:
		session = DanceSession.endless(_clock.beat(), pool, _rng)
	else:
		session = null
