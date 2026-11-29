class_name MateRace
## A race round an oval track, run by the mates the player picked. It knows nothing about windows
## or drawing: it keeps where each racer is, who is ahead and who has finished. [RaceWindow] shows
## it, from above and zoomed right out, and calls [method update] every frame while it runs.
##
## [b]How a race goes.[/b] A countdown (3, 2, 1, Go!), then [member laps] laps of the track. Each
## racer has a pace of its own, a little faster or slower than the others, and now and then puts
## on a spurt or eases off, so the order changes as they go. On the last lap each may find a burst
## for the finish. One a long way behind is helped along a little, so races stay close. When every
## racer has finished (or [constant WAIT_AFTER_WINNER] seconds after the winner), the race is over
## and [member results] says who came where.
##
## [b]The track.[/b] An oval like a real race track's, two straights and two round ends:
## [method point_at] turns a distance round it (0 at the start line,
## at the bottom middle, and 1 a whole lap; on the screen the racers run anticlockwise) into a
## point in a 2 by 1 box centred on 0, 0, which the view scales to fit its window. Each
## racer runs in a lane of its own, spread from the inside of the track to the outside
## ([member Racer.lane]).
##
## [b]Cost.[/b] A few sums for each racer, each frame, while the race runs; nothing at all
## otherwise. The racers are not the mates on the desktop: those stand and watch while their
## race runs ([member MateBrain.playing]), and the winner cheers at the end.

enum Phase { COUNTDOWN, RACING, OVER }

## The most racers in one race (and so the number of lanes).
const MOST := 6
## How long the countdown lasts (seconds).
const COUNTDOWN_SECONDS := 3.0
## How long a lap takes at the usual pace (seconds).
const LAP_SECONDS := 9.0
## How much faster or slower than the usual pace a racer can be, all race long.
const PACE_SPREAD := 0.06
## How much a spurt or an easing off changes the pace, at most, and how long each lasts.
const SURGE := 0.14
const SURGE_SECONDS := Vector2(1.0, 2.6)
## On the last lap, how much faster a racer's finishing burst can make it.
const FINAL_BURST := 0.18
## A racer more than this far behind the leader (in laps) is helped along, up to this much.
const CATCH_UP_FROM := 0.25
const CATCH_UP := 0.12
## How far past the line (in laps) each finisher stops, for each place: the winner nearest.
const FINISH_GAP := 0.025
## The race ends this long after the winner crosses the line, whoever is still running.
const WAIT_AFTER_WINNER := 8.0
## The oval, as a race track is: two straights joined by a half circle at each end. Half the
## length of a straight, and the radius of the ends at the middle of the lanes, in the view's box.
const STRAIGHT := 0.56
const RADIUS := 0.34
## How far apart the lanes are, in the view's box.
const LANE_GAP := 0.035

## The race is over; [member results] holds who came where.
signal finished


## One racer.
class Racer:
	## The mate's character id and its name, to draw it and to show it.
	var character_id := ""
	var name := ""
	## The mate on the desktop it stands for (it watches, and cheers if it wins). May be null.
	var brain: MateBrain
	## Its lane: 0 the inside one.
	var lane := 0
	## How far it has gone, in laps (0 at the start; [member MateRace.laps] at the finish).
	var distance := 0.0
	## Its pace for the whole race, its spurt now, and its finishing burst (multipliers on 1).
	var pace := 1.0
	var surge := 0.0
	var burst := 0.0
	## Seconds until its spurt changes.
	var surge_in := 0.0
	## The time it finished in (seconds after Go), and its place (1 = first); 0 until it does.
	var time := 0.0
	var place := 0

	## True once it has crossed the line for the last time.
	func done() -> bool:
		return place > 0


var phase: Phase = Phase.COUNTDOWN
## How many laps the race is.
var laps := 3
## The racers, in their lanes (inside first).
var racers: Array[Racer] = []
## The racers that finished, first first (filled in as they cross the line).
var results: Array[Racer] = []
## Seconds since the countdown began.
var clock := 0.0

var _rng: RandomNumberGenerator
var _over_at := INF


## A race of [param race_laps] laps for [param entries]: each an Array of [character id, name,
## brain or null]. At most [constant MOST] race; the rest are left out.
func _init(entries: Array, race_laps: int = 3, rng: RandomNumberGenerator = null) -> void:
	laps = maxi(1, race_laps)
	_rng = rng
	if _rng == null:
		_rng = RandomNumberGenerator.new()
		_rng.randomize()
	var field := entries.slice(0, MOST)
	for entry: Array in field:
		var racer := Racer.new()
		racer.character_id = str(entry[0])
		racer.name = str(entry[1])
		racer.brain = entry[2] if entry.size() > 2 else null
		# Spread over the lanes, inside to outside, so they do not run on top of each other.
		racer.lane = roundi(racers.size() * (MOST - 1) / float(maxi(1, field.size() - 1))) if field.size() > 1 else (MOST - 1) / 2
		racer.pace = 1.0 + (_rng.randf() * 2.0 - 1.0) * PACE_SPREAD
		racer.surge_in = _rng.randf_range(SURGE_SECONDS.x, SURGE_SECONDS.y)
		racers.append(racer)
	for brain in _brains():
		brain.playing = true  # it stands and watches its race


## True until the race is over.
func running() -> bool:
	return phase != Phase.OVER


## Seconds since Go (0 during the countdown).
func race_time() -> float:
	return maxf(0.0, clock - COUNTDOWN_SECONDS)


## The whole number the countdown shows now (3, 2, 1), or 0 once it is over.
func countdown() -> int:
	return ceili(COUNTDOWN_SECONDS - clock) if phase == Phase.COUNTDOWN else 0


## Moves the race on by [param dt] seconds.
func update(dt: float) -> void:
	if phase == Phase.OVER:
		return
	dt = clampf(dt, 0.0, 0.1)  # (a long pause is not one giant step)
	clock += dt
	if phase == Phase.COUNTDOWN:
		if clock >= COUNTDOWN_SECONDS:
			phase = Phase.RACING
		return
	var leader := leading_distance()
	for racer in racers:
		if racer.done():
			continue
		racer.surge_in -= dt
		if racer.surge_in <= 0.0:
			racer.surge_in = _rng.randf_range(SURGE_SECONDS.x, SURGE_SECONDS.y)
			racer.surge = (_rng.randf() * 2.0 - 1.0) * SURGE
		if racer.burst == 0.0 and racer.distance >= laps - 1:
			racer.burst = _rng.randf() * FINAL_BURST
		var behind := leader - racer.distance
		var help := clampf((behind - CATCH_UP_FROM) / CATCH_UP_FROM, 0.0, 1.0) * CATCH_UP
		var speed := (racer.pace + racer.surge + racer.burst + help) / LAP_SECONDS
		racer.distance += speed * dt
		if racer.distance >= laps:
			_finish(racer, dt, speed)
	if results.size() == racers.size() or race_time() >= _over_at:
		_end()


## Ends the race now (the window was closed): the mates go back to doing as they please.
func stop() -> void:
	if phase != Phase.OVER:
		_end()


## How far the racer in front has gone, in laps.
func leading_distance() -> float:
	var most := 0.0
	for racer in racers:
		most = maxf(most, racer.distance)
	return most


## The racers in race order: the ones that finished, in their places, then the rest, furthest first.
func standings() -> Array[Racer]:
	var order: Array[Racer] = results.duplicate()
	var running_now: Array[Racer] = []
	for racer in racers:
		if not racer.done():
			running_now.append(racer)
	running_now.sort_custom(func(a: Racer, b: Racer) -> bool: return a.distance > b.distance)
	order.append_array(running_now)
	return order


## The lap the leader is on (1 to [member laps]).
func lap() -> int:
	return clampi(floori(leading_distance()) + 1, 1, laps)


## Where on the oval a racer in [param lane] is, [param distance] laps from the start, in the
## view's box (x from -1 to 1, y from -0.5 to 0.5, y down). The start line is at the bottom middle.
static func point_at(distance: float, lane: int) -> Vector2:
	return path_point(distance, RADIUS + (lane - (MOST - 1) * 0.5) * LANE_GAP)


## The point [param distance] laps round an oval whose ends have radius [param radius] (its
## straights as long as the track's), from the bottom middle, running right along the bottom
## straight, up round the right-hand end, left along the top and down round the left-hand end:
## on the screen, anticlockwise. The same distance on ovals of different radius gives points side
## by side across the track, which is what draws the kerbs and the lane lines.
static func path_point(distance: float, radius: float) -> Vector2:
	var whole := 4.0 * STRAIGHT + TAU * radius
	var along := (distance - floorf(distance)) * whole
	if along < STRAIGHT:
		return Vector2(along, radius)
	along -= STRAIGHT
	if along < PI * radius:
		var a := along / radius
		return Vector2(STRAIGHT + sin(a) * radius, cos(a) * radius)
	along -= PI * radius
	if along < 2.0 * STRAIGHT:
		return Vector2(STRAIGHT - along, -radius)
	along -= 2.0 * STRAIGHT
	if along < PI * radius:
		var a := along / radius
		return Vector2(-STRAIGHT - sin(a) * radius, -cos(a) * radius)
	along -= PI * radius
	return Vector2(-STRAIGHT + along, radius)


## Which way a racer at [param distance] is running: -1 left, 1 right (to face its picture).
static func heading_at(distance: float) -> int:
	var ahead := path_point(distance + 0.002, RADIUS)
	return 1 if ahead.x >= path_point(distance, RADIUS).x else -1


func _finish(racer: Racer, dt: float, speed: float) -> void:
	# When, within this frame, it crossed the line.
	var over := (racer.distance - laps) / maxf(speed, 0.0001)
	racer.time = race_time() - clampf(over, 0.0, dt)
	results.append(racer)
	racer.place = results.size()
	# It stops a little past the line, further for each place, so the finishers stand apart.
	racer.distance = laps + FINISH_GAP * racer.place
	if racer.place == 1:
		_over_at = race_time() + WAIT_AFTER_WINNER
		if racer.brain != null:
			racer.brain.cheer()


func _end() -> void:
	# Whoever is still running is placed where they are.
	for racer in standings():
		if not racer.done():
			results.append(racer)
			racer.place = results.size()
	phase = Phase.OVER
	for brain in _brains():
		brain.playing = false
	finished.emit()


func _brains() -> Array[MateBrain]:
	var list: Array[MateBrain] = []
	for racer in racers:
		if racer.brain != null and not list.has(racer.brain):
			list.append(racer.brain)
	return list
