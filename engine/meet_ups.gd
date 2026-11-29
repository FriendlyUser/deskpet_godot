class_name MeetUps
## The mates that share a desktop, for meeting up. Each mate's [MateBrain] looks here for the
## others: one that sees another a little way off walks over, and the two say hello and dance
## together (see [Gathering]). A mate on its own, or with "Meet up and dance together" off, behaves
## as it always has. (Bumping into each other is [MateCrowd]'s.)
##
## The app keeps one ([member BuddyDesktopApp.meet_ups]) and adds each mate's brain to it as the
## mate comes onto the desktop. A brain only keeps a weak reference to it, so the two never keep
## each other alive.

## Every mate's brain, in the order they came.
var mates: Array[MateBrain] = []

var _clock: BeatClock
var _conductor: Conductor
var _rng := RandomNumberGenerator.new()


func _init(clock: BeatClock, conductor: Conductor) -> void:
	_clock = clock
	_conductor = conductor
	_rng.randomize()


## Adds a mate (once).
func add(mate: MateBrain) -> void:
	if mates.has(mate):
		return
	mates.append(mate)
	mate.join_meet_ups(self)


## Takes a mate out, and out of any get-together it was at.
func remove(mate: MateBrain) -> void:
	if not mates.has(mate):
		return
	mates.erase(mate)
	mate.leave_gathering(false)
	mate.join_meet_ups(null)


## Takes every mate out (when the app quits).
func clear() -> void:
	for mate in mates.duplicate():
		remove(mate)


## Two mates have met. If [param other] is already at a get-together that is still going,
## [param one] joins it. Otherwise they start one: a short routine of moves done on the spot,
## which begins on a beat a moment from now, once they have said hello.
func gather(one: MateBrain, other: MateBrain) -> Gathering:
	var going := other.gathering()
	if going != null and not going.over(_clock.beat()):
		going.add(one)
		return going

	# On the spot, so that nobody dances off through anybody else. Should every such move be
	# switched off, whatever is left has to do.
	var pool: Array = _conductor.pool.call()
	var still: Array[DanceMove] = []
	for move: DanceMove in pool:
		if not move.travels:
			still.append(move)
	if still.is_empty():
		still.assign(pool)
	var routine: Array[DanceMove] = []
	var total := 0.0
	for _i in range(Gathering.MOVES):
		var pick: DanceMove = still[_rng.randi_range(0, still.size() - 1)]
		while still.size() > 1 and not routine.is_empty() and pick == routine[routine.size() - 1]:
			pick = still[_rng.randi_range(0, still.size() - 1)]
		routine.append(pick)
		total += pick.beats

	var start := ceilf(_clock.beat() + Gathering.HELLO_SECONDS * _clock.get_bpm() / 60.0)
	var gathering := Gathering.new(DanceSession.from_list(start, routine), start, start + total)
	gathering.add(one)
	gathering.add(other)
	return gathering
