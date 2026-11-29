class_name MateBrain
## Decides what one mate is doing and where it is.
##
## The brain knows nothing about windows or drawing. Every frame the stage tells it how
## big the usable screen area is (in screen pixels) and calls [method update]; the brain
## then works out where the feet are ([member foot_x], [member foot_y]), the pose
## ([member body], [member limbs]), which animation clip to show and which particles to throw.
##
## It is a small "state machine": the mate is always in exactly one [enum State], and each
## state has its own function below ([method _idle_frame], [method _walk_frame], ...)
## that produces the pose for that state.
##
## Each brain moves as if it were alone; bumping into the other mates is worked out by
## [MateCrowd] once every brain has moved, through the methods under "Other mates" below.

## What the mate is doing.
enum State { IDLE, WALK, SIT, SLEEP, DANCE, DRAG, FALL }

## Something worth knowing about happened, for achievements and the like ([Achievements]):
## "poke" (a click), "wake_up" (a click woke it), "dance" (a dance began), "move" (a move began;
## [param detail] is its settings key, see [method key_of]), "throw" (let go while moving fast)
## and "nap".
signal happened(what: String, detail: String)

## How fast the mouse must be moving when it lets go for that to count as a throw, in character
## heights per second.
const THROW_SPEED := 8.0

const WALK_SPEED := 0.55     ## Walking speed in character heights per second.
const GRAVITY_ACCEL := 15.0  ## Falling acceleration in character heights per second squared.
## How quickly a mate in the air slows down sideways: each second, its sideways speed falls to
## e^-AIR_DRAG of what it was.
const AIR_DRAG := 0.4
const EDGE_MARGIN := 0.42    ## How close the feet may get to a screen edge, in character heights.
## The fastest a mate knocked by another slides along the floor, in character heights per second
## (see [method slide]).
const MAX_SLIDE := 4.0
## How quickly a slide along the floor slows down (per second; higher stops sooner).
const SLIDE_FRICTION := 7.0
## Bumps from other mates closer together than this (seconds) count as one (see [method bump]).
const BUMP_REST := 0.6
## How long (seconds) what [MateCrowd] last said about the floor free for this mate is believed
## (see [method set_free_span]). The crowd says it on every frame; once it stops (the switch
## turned off, or the other mates gone), the mate soon has the whole screen to itself again.
const FREE_SPAN_LIFE := 0.25
## The shortest walk a mate sets off on by itself, in character heights.
const SHORTEST_WALK := 0.8
## How much room (in character heights) a mate needs along its free stretch of floor, on one
## side, to pick dance moves that travel across the floor by itself (the longest built-in one
## goes about 1.5): hemmed in by the others, it picks moves that stay on the spot.
const TRAVEL_ROOM := 1.6

# ---- The world, in screen pixels. The stage refreshes these before every update. ----

## Character height in pixels.
var height := 150.0
## Left edge of the usable screen area.
var left_x := 0.0
## Right edge of the usable screen area.
var right_x := 1920.0
## Top edge of the usable screen area.
var top_y := 0.0
## The floor the mate stands on (usually just above the taskbar).
var floor_y := 1080.0

# ---- Output, read by the stage and the renderer. ----

## Where the point between the feet is, in screen pixels.
var foot_x := 0.0
var foot_y := 0.0
## What the mate is doing.
var state: State = State.IDLE
## The whole-body pose for this frame.
var body := BodyPose.identity()
## The limb pose for this frame (only rigged characters use it).
var limbs := LimbPose.rest()
## Which way the mate faces: +1 right, -1 left.
var facing := 1
## Seconds since the current clip started.
var clip_time := 0.0
## Seconds since the mate was created; drives breathing and other ambient motion.
var time := 0.0
## The beat this frame, from the shared [BeatClock].
var beat := 0.0
## Eases between 0 (resting) and 1 (dancing). Used for the floor lights.
var energy := 0.0
## Angle in degrees that loose parts (cables, drawstrings) trail behind the body.
var trail := 0.0
## This mate's particles.
var particles := ParticleSystem.new()

var _clock: BeatClock
var _conductor: Conductor
var _settings: AppSettings
var _rng: RandomNumberGenerator
var _character: CharacterBase

var _base_x := 0.0
var _base_y := 0.0
var _state_time := 0.0
var _state_duration := 2.0
var _awake := 0.0
var _clip := "idle"

var _last := MoveFrame.neutral()
var _blend_from := MoveFrame.neutral()
var _blend_t := 1.0
var _blend_dur := 0.0

var _session: DanceSession = null
var _seen_serial := -1
var _move_dir := 1
var _prev_move_t := 0.0
var _last_note_beat := -9223372036854775807

var _walk_target := 0.0
var _walk_phase := 0.0
var _drag_x := 0.0
var _drag_y := 0.0
var _swing := 0.0
var _swing_v := 0.0
var _vx := 0.0
var _vy := 0.0
# In this flight (since drop()): how much of the sideways speed is its own, from the throw or a
# knock, rather than lent it by a mate's head it slides over (see own_speed()), in pixels per
# second; and how long it has ridden along over heads so far, thrown along, in seconds (see skim()).
var _own_vx := 0.0
var _skim_t := 0.0
# Recent drag positions (time, x, y), used to work out the throwing speed. Kept in
# 64-bit float arrays so they stay precise even after the app has run for days.
var _sample_t := PackedFloat64Array()
var _sample_x := PackedFloat64Array()
var _sample_y := PackedFloat64Array()

var _land_t := 10.0
var _impact := 0.0
var _poke_t := 10.0
# A bump from another mate (see bump()): how long ago, which way it was pushed, and how hard.
var _bump_t := 10.0
var _bump_side := 0
var _bump_strength := 0.0
# Sliding along the floor after being knocked by a thrown mate, in pixels per second.
var _slide_v := 0.0
# The stretch of floor this mate can walk along without bumping into another (see
# set_free_span), and how long ago the crowd said so.
var _free_from := -INF
var _free_to := INF
var _free_age := INF
# True while the walk is one the mate chose itself (wandering), which is ended early when another
# mate is in the way; false for a walk it was sent on (walk_to).
var _wandering := false
var _blink_in := 2.0
var _blink_t := 0.0
var _zzz_in := 0.0
var _hover := false
var _look_x := 0.0
var _look_y := 0.0
var _prev_foot_x := 0.0
var _trail_v := 0.0


func _init(clock: BeatClock, conductor: Conductor, settings: AppSettings, character: CharacterBase,
		rng: RandomNumberGenerator = null) -> void:
	_clock = clock
	_conductor = conductor
	_settings = settings
	_character = character
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	_rng = rng


# ---- Character ------------------------------------------------------------------

## The character this brain drives.
func get_character() -> CharacterBase:
	return _character


## Swaps the character. A dance made of the old character's own clips is stopped,
## because those clips mean nothing to the new one.
func set_character(value: CharacterBase) -> void:
	_character = value
	if _session != null and _session != _conductor.session:
		_stop_own_session()


## The animation clip to show this frame ("idle", "walk", "dance_ice_skate"...).
func clip() -> String:
	return _clip


## True while dancing.
func is_dancing() -> bool:
	return state == State.DANCE


## The menu name of the move being danced, or an empty string.
func current_move_name() -> String:
	if state == State.DANCE and _session != null:
		return _session.current.display_name
	return ""


## Puts the feet at this screen position, without any animation.
func place(x: float, y: float) -> void:
	_base_x = x
	foot_x = x
	_prev_foot_x = x
	_base_y = y
	foot_y = y


## Lets go of the mate in mid-air so it falls to the floor, with an optional push (pixels per
## second; a push that is not a number is left out).
func drop(vx: float = 0.0, vy: float = 0.0) -> void:
	_vx = vx if is_finite(vx) else 0.0
	_vy = vy if is_finite(vy) else 0.0
	_own_vx = _vx
	_skim_t = 0.0
	# A new mate drops in before its first frame is drawn, so this is early notice.
	_character.prepare("fall")
	_set_state(State.FALL, 0.0, 0.1)


# ---- Commands (called from the menu and the mouse) --------------------------------

## Every dance this mate knows, switched on or not: the character's own clips first, then
## the built-in moves.
func all_moves() -> Array[DanceMove]:
	var list: Array[DanceMove] = []
	for dance_clip in _character.dance_clips:
		# Repeat a short clip until the move lasts at least four beats.
		var length := maxf(0.25, dance_clip.seconds * _clock.get_bpm() / 60.0)
		var total := length
		while total < 4.0:
			total += length
		list.append(Moves.from_clip(dance_clip.id, dance_clip.display_name, total))
	list.append_array(Moves.all())
	return list


## The dances this mate does: its own and the built-in ones, less any the user switched off
## (in the "Moves to use" menu). Never empty, because some built-in move is always on.
func available_moves() -> Array[DanceMove]:
	var built_in := _settings.built_in_moves()
	var list: Array[DanceMove] = []
	for move in all_moves():
		var on := built_in.has(move) if move.clip == "" else _settings.move_enabled(key_of(move))
		if on:
			list.append(move)
	return list


## How a move is named in the settings: a built-in move by its id ("backflip"), and a
## character's own dance by the character and its clip ("kori/dance_meltdown"), because
## its clips belong to that character alone.
func key_of(move: DanceMove) -> String:
	if move.clip == "":
		return move.id
	return "%s/%s" % [_character.id, move.id]


## Dances these moves in order, then goes back to idling.
func start_dance(moves: Array[DanceMove]) -> void:
	# The later moves are still beats away: time for their pictures to be loaded.
	for move in moves:
		_character.prepare(move.clip if move.clip != "" else "dance")
	var session := DanceSession.from_list(_clock.beat(), moves)
	if session != null:
		_begin_session(session)


## Dances [param count] different moves picked at random.
## With [param allow_travel] false, moves that walk across the floor are left out.
func start_random_dance(count: int = 4, allow_travel: bool = true) -> void:
	var pool: Array[DanceMove] = []
	for move in available_moves():
		if allow_travel or not move.travels:
			pool.append(move)
	var picks: Array[DanceMove] = []
	while picks.size() < count and not pool.is_empty():
		var index := _rng.randi_range(0, pool.size() - 1)
		picks.append(pool[index])
		pool.remove_at(index)
	start_dance(picks)


## Stops dancing and goes back to idling.
func stop_dance() -> void:
	if state != State.DANCE:
		return
	_stop_own_session()
	_set_state(State.IDLE, _random_idle(), 0.3)


## Sits down for a while.
func sit() -> void:
	_stop_own_session()
	_set_state(State.SIT, 6.0 + _rng.randf() * 8.0, 0.35)


## Takes a nap of [param seconds], or of 25 to 55 seconds picked at random when that is 0.
## (A click wakes the mate either way.)
func sleep(seconds: float = 0.0) -> void:
	_stop_own_session()
	_zzz_in = 0.8
	_set_state(State.SLEEP, seconds if seconds > 0.0 else 25.0 + _rng.randf() * 30.0, 0.5)
	happened.emit("nap", "")


## Walks over to [param x] (screen pixels), kept inside the screen edges.
func walk_to(x: float) -> void:
	_stop_own_session()
	_walk_target = _clamp_x(x)
	_wandering = false
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)


## Wakes up from a nap.
func wake() -> void:
	_awake = 0.0
	_set_state(State.IDLE, _random_idle(), 0.3)


## The mouse has picked the mate up.
func begin_drag() -> void:
	_stop_own_session()
	_drag_x = foot_x
	_drag_y = foot_y
	_swing = 0.0
	_swing_v = 0.0
	_sample_t.clear()
	_sample_x.clear()
	_sample_y.clear()
	# What is carried is dropped sooner or later.
	_character.prepare("fall")
	_set_state(State.DRAG, 0.0, 0.12)


## The mouse is carrying the mate: put the feet here.
func drag_to(x: float, y: float) -> void:
	_drag_x = x
	_drag_y = y


## The mouse has let go. The mate is thrown with the speed the mouse was moving at.
func end_drag() -> void:
	if state != State.DRAG:
		return
	var moving := _drag_velocity()
	var vx := moving.x
	var vy := moving.y
	var limit := 26.0 * height
	vx = clampf(vx, -limit, limit)
	vy = clampf(vy, -limit, limit)
	_awake = 0.0
	if Vector2(vx, vy).length() >= THROW_SPEED * height:
		happened.emit("throw", "")

	if not _settings.gravity or _base_y >= floor_y - 1.0:
		if _base_y > floor_y:
			_base_y = floor_y
		_impact = 0.35
		_land_t = 0.0
		_set_state(State.IDLE, _random_idle(), 0.2)
	else:
		drop(vx, vy)


## A burst of confetti, for good news (an achievement). Nothing when effects are switched off.
func celebrate() -> void:
	if _settings.effects:
		_emit(DanceMove.Fx.CONFETTI)
		_emit(DanceMove.Fx.SPARKLE)


## A single click: a happy little hop and some hearts.
func poke() -> void:
	_poke_t = 0.0
	_emit(DanceMove.Fx.HEARTS)
	happened.emit("poke", "")
	if state == State.SLEEP:
		happened.emit("wake_up", "")
		wake()
	elif state == State.SIT:
		_set_state(State.IDLE, _random_idle(), 0.3)


## The mouse is over the mate ([param hover] true) and where it is, from -1 to 1 each
## way, so the eyes can follow it.
func set_hover(hover: bool, look_x: float = 0.0, look_y: float = 0.0) -> void:
	_hover = hover
	_look_x = clampf(look_x, -1.0, 1.0)
	_look_y = clampf(look_y, -1.0, 1.0)


# ---- Other mates (called by [MateCrowd], once every brain has moved) ---------------------------

## True when this mate bumps into the others (the "Mates bump into each other" switch).
func bumps_into_others() -> bool:
	return _settings.collide


## True while the mate is on the floor (or, with gravity off, standing in mid-air): standing,
## walking, sitting, asleep or dancing. False while it is carried or falling.
func on_floor() -> bool:
	return state == State.IDLE or state == State.WALK or state == State.SIT \
			or state == State.SLEEP or state == State.DANCE


## True while dancing in the dance party, in step with every other mate.
func in_party() -> bool:
	return state == State.DANCE and _session != null and _session == _conductor.session


## The furthest left the feet may go, in screen pixels (clear of the screen edge).
func min_x() -> float:
	return left_x + EDGE_MARGIN * height


## The furthest right the feet may go, in screen pixels (clear of the screen edge).
func max_x() -> float:
	return right_x - EDGE_MARGIN * height


## Which way the mate is walking: +1 right, -1 left, or 0 when it is not walking.
func walking_direction() -> int:
	if state != State.WALK:
		return 0
	return 1 if _walk_target - _base_x >= 0.0 else -1


## Where the feet are heading, in screen pixels: the end of the walk while walking, otherwise
## where they are. (The other mates leave room for a walk that has begun: see [method set_free_span].)
func heading_for() -> float:
	return _walk_target if state == State.WALK else foot_x


## [MateCrowd] tells the mate, on every frame, the stretch of floor it can walk along without
## bumping into another mate: from [param from_x] to [param to_x] (screen pixels, for its feet;
## -INF and INF where nobody is in the way). Wandering then only picks somewhere in that stretch,
## so a walk is not begun only to be cut short (see [method free_span]), and a walk the mate
## chose itself that now heads past it, because another mate came into the way, ends at its edge
## instead of bumping into the other. (A walk it was sent on with [method walk_to] is left as it is.)
func set_free_span(from_x: float, to_x: float) -> void:
	if is_nan(from_x) or is_nan(to_x):
		return
	_free_from = from_x
	_free_to = to_x
	_free_age = 0.0
	if state == State.WALK and _wandering:
		if _walk_target >= _base_x:
			_walk_target = maxf(_base_x, minf(_walk_target, to_x))
		else:
			_walk_target = minf(_base_x, maxf(_walk_target, from_x))


## The stretch of floor this mate can walk along without bumping into another, as x (from) and
## y (to), in screen pixels for its feet, inside the screen edges: what [MateCrowd] last said (see
## [method set_free_span]), or the whole screen when the mate is on its own or the mates do not
## bump into each other. With mates on both sides close by, x can be more than y.
func free_span() -> Vector2:
	var lo := min_x()
	var hi := max_x()
	if _free_age < FREE_SPAN_LIFE and _settings.collide:
		return Vector2(maxf(lo, _free_from), minf(hi, _free_to))
	return Vector2(lo, hi)


## How fast the mate is moving, in screen pixels per second: thrown or falling, carried by the
## mouse, walking, or sliding along the floor after a knock. Zero when it stays where it is.
func velocity() -> Vector2:
	match state:
		State.FALL:
			return Vector2(_vx, _vy)
		State.DRAG:
			return _drag_velocity()
		State.WALK:
			return Vector2(walking_direction() * WALK_SPEED * height + _slide_v, 0.0)
	return Vector2(_slide_v, 0.0)


## Moves a mate that is on the floor sideways by up to [param dx] pixels, never past the screen
## edges, and returns how far it really went. Used to ease mates apart; a mate in the air or
## carried by the mouse is not moved (0 is returned).
func shove(dx: float) -> float:
	if dx == 0.0 or not on_floor() or is_nan(dx):
		return 0.0
	var to := foot_x + dx
	# (A mate already past an edge, because the screen shrank, is not pushed further out; the
	# next update brings it back in.)
	if dx > 0.0:
		to = minf(to, maxf(max_x(), foot_x))
	else:
		to = maxf(to, minf(min_x(), foot_x))
	var moved := to - foot_x
	_base_x += moved
	foot_x = to
	return moved


## Gives a mate on the floor a push of [param vx] pixels per second that slides it along for a
## moment, slowing as it goes: how it feels being hit by a thrown mate.
func slide(vx: float) -> void:
	if not on_floor() or is_nan(vx):
		return
	var limit := MAX_SLIDE * height
	_slide_v = clampf(_slide_v + vx, -limit, limit)


## Another mate bumped into this one, pushing it towards [param side] (+1 right, -1 left, 0 from
## above): a little wobble and a surprised face. [param strength] goes from 0 (a brush) to 1 (a
## hard knock); a hard one wakes it from a nap. Bumps closer together than [constant BUMP_REST]
## seconds count as one, and a mate in the air or carried by the mouse does not wobble.
func bump(side: int, strength: float) -> void:
	if not on_floor() or _bump_t < BUMP_REST or is_nan(strength):
		return
	_bump_t = 0.0
	_bump_side = signi(side)
	_bump_strength = clampf(strength, 0.0, 1.0)
	if state == State.SLEEP and strength >= 0.75:
		wake()


## The mate walked into another one on [param side] (+1: it is to the right): it turns round
## and walks back the way it came, or, with no room behind it, stops. Nothing happens unless
## it is walking that way.
func walk_blocked(side: int) -> void:
	if walking_direction() == 0 or walking_direction() != side:
		return
	var room := (_base_x - min_x()) if side > 0 else (max_x() - _base_x)
	if room >= height and _rng.randf() < 0.75:
		_walk_target = _base_x - side * minf(room, (0.8 + _rng.randf() * 1.6) * height)
		_walk_phase = 0.0
		_set_state(State.WALK, 0.0, 0.2)
	else:
		_set_state(State.IDLE, _random_idle(), 0.25)


## While falling or thrown: puts the feet at [param at] and sets the speed to [param speed]
## (screen pixels, and pixels per second), as when it bounces off another mate. The feet stay
## inside the screen edges and never go below the floor. [param own_vx] is how much of the
## sideways speed is its own ([method own_speed]); left out, all of it is. (A mate's head it slides
## over lends it more, or turns it round.) Does nothing unless falling.
func fly(at: Vector2, speed: Vector2, own_vx: float = NAN) -> void:
	if state != State.FALL or not at.is_finite() or not speed.is_finite():
		return
	var limit := 26.0 * height
	_vx = clampf(speed.x, -limit, limit)
	_vy = clampf(speed.y, -limit, limit)
	_own_vx = _vx if not is_finite(own_vx) else clampf(own_vx, -limit, limit)
	_base_x = _clamp_x(at.x)
	_base_y = minf(at.y, floor_y)
	foot_x = _base_x
	foot_y = _base_y


## While falling or thrown: how much of its sideways speed (pixels per second) is its own, from
## the throw or from a knock, rather than lent it for sliding off another mate's head (see
## [method fly]). 0 unless falling.
func own_speed() -> float:
	return _own_vx if state == State.FALL else 0.0


## Thrown along over another mate's head: puts the feet at [param at], on top of it, going
## sideways at [param vx] pixels a second and no longer falling (its own speed stays as it was:
## the head may lend it more, see [method fly]), and counts these [param dt] seconds towards
## [method skim_time]. Does nothing unless falling.
func skim(at: Vector2, vx: float, dt: float) -> void:
	if state != State.FALL or not is_finite(dt):
		return
	fly(at, Vector2(vx, 0.0), _own_vx)
	_skim_t += maxf(dt, 0.0)


## How long, in this flight, it has ridden along over other mates' heads, thrown along (seconds;
## see [method skim]). 0 unless falling.
func skim_time() -> float:
	return _skim_t if state == State.FALL else 0.0


## How far a mate in the air, [param h] pixels tall, goes down in a frame [param dt] seconds long
## at the end of which it is falling at [param vy] pixels a second (both below 0: going up).
## Gravity speeds it up evenly through the frame, so it moves at its average speed in that time:
## a throw follows the same arc whatever the frame rate, rather than one a little lower the
## longer the frames are.
static func fall_in_frame(vy: float, h: float, dt: float) -> float:
	return (vy - 0.5 * GRAVITY_ACCEL * h * dt) * dt


# ---- Simulation -------------------------------------------------------------------

## Moves the simulation on by [param dt] seconds. Call once per frame.
func update(dt: float) -> void:
	dt = clampf(dt, 0.0, 0.1)  # a long pause (window dragged, laptop asleep) is not one giant step
	time += dt
	_state_time += dt
	clip_time += dt
	_awake += dt
	_free_age += dt
	beat = _clock.beat()

	if on_floor():
		# The floor can move: gravity toggled, taskbar resized, or dropped on another monitor.
		if _base_y > floor_y:
			_base_y = floor_y
		elif _settings.gravity and _base_y < floor_y - 1.0:
			drop()

		var party := _conductor.session
		if _conductor.party_on and party != null and _session != party and state != State.FALL:
			_begin_session(party)
	# Knocked by a thrown mate: sliding along the floor for a moment.
	if _slide_v != 0.0:
		_slide_along(dt)

	var target: MoveFrame = null  # (every state makes its own)
	var next_clip := "idle"
	match state:
		State.IDLE:
			target = _idle_frame()
			if _state_time >= _state_duration:
				_choose_next()
		State.WALK:
			target = _walk_frame(dt)
			next_clip = "walk"
		State.SIT:
			target = _sit_frame()
			next_clip = "sit"
			if _state_time >= _state_duration:
				_set_state(State.IDLE, _random_idle(), 0.35)
		State.SLEEP:
			target = _sleep_frame(dt)
			next_clip = "sleep"
			if _state_time >= _state_duration:
				wake()
		State.DANCE:
			# _dance_frame returns the pose and the clip to show, packed in an Array.
			var result := _dance_frame()
			target = result[0]
			next_clip = result[1]
		State.DRAG:
			target = _drag_frame(dt)
			next_clip = "drag"
		State.FALL:
			target = _fall_frame(dt)
			next_clip = "fall"
	if target == null:
		target = MoveFrame.neutral()

	if next_clip != _clip:
		_clip = next_clip
		clip_time = 0.0

	var frame: MoveFrame
	if _blend_t < _blend_dur:
		# Cross-fade from the pose we were in towards the new one.
		_blend_t += dt
		frame = MoveFrame.blend(_blend_from, target, Ease.in_out(_blend_t / _blend_dur))
	else:
		frame = target.copy()
	# Remember the pose before the short reactions below are layered on top.
	_last = frame.copy()

	# A squash when landing from a fall.
	if _land_t < 1.2:
		_land_t += dt
		frame.body.squash(0.24 * _impact * Ease.decay(_land_t, 7.0) * cos(_land_t * 13.0))
	# A happy hop after a click.
	if _poke_t < 0.9:
		_poke_t += dt
		var hop := Ease.arc(_poke_t / 0.38)
		frame.body.y += 0.14 * hop
		var landing := 0.10 * Ease.decay(_poke_t - 0.38, 9.0) if _poke_t > 0.38 else 0.0
		frame.body.squash(-0.05 * hop + landing)
		if state != State.SLEEP:
			frame.limbs.face = LimbPose.Face.LOVE
	# A wobble after another mate bumped into this one.
	if _bump_t < 1.0:
		_bump_t += dt
		_add_bump_wobble(frame)

	# Blink every few seconds.
	_blink_in -= dt
	if _blink_in <= 0.0:
		_blink_t = 0.13
		_blink_in = 2.4 + _rng.randf() * 3.2
	if _blink_t > 0.0:
		_blink_t -= dt
		frame.limbs.eye_open = minf(frame.limbs.eye_open, 0.08)

	if frame.body.facing != 0:
		facing = frame.body.facing
	body = frame.body
	limbs = frame.limbs

	var x := _base_x + frame.body.x * height
	if state != State.DRAG:
		x = _clamp_x(x)
	foot_x = x
	foot_y = _base_y

	# Loose parts lag behind sideways movement, on a soft spring.
	var speed := (foot_x - _prev_foot_x) / dt / height if dt > 0.0 else 0.0
	_prev_foot_x = foot_x
	var trail_target := clampf(-speed * 16.0 - frame.body.lean * 0.6, -55.0, 55.0)
	_trail_v += ((trail_target - trail) * 70.0 - _trail_v * 9.0) * dt
	trail = clampf(trail + _trail_v * dt, -70.0, 70.0)

	var wanted_energy := 1.0 if state == State.DANCE else 0.0
	energy = lerpf(energy, wanted_energy, 1.0 - exp(-dt * 5.0))

	# A music note on every beat while dancing, alternating sides.
	if state == State.DANCE and _settings.effects:
		var whole := int(floorf(beat))
		if whole != _last_note_beat:
			_last_note_beat = whole
			_emit_note(1 if whole % 2 == 0 else -1)

	particles.update(dt)


func _clamp_x(x: float) -> float:
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	if hi > lo:
		return clampf(x, lo, hi)
	return (left_x + right_x) / 2.0


## Moves the mate on along the floor while it slides from a knock (see [method slide]), slowing
## all the time, and stopping at a screen edge.
func _slide_along(dt: float) -> void:
	if not on_floor():
		_slide_v = 0.0
		return
	var step := _slide_v * dt
	if absf(shove(step)) < absf(step) * 0.5:
		_slide_v = 0.0  # up against an edge
		return
	_slide_v *= exp(-SLIDE_FRICTION * dt)
	if absf(_slide_v) < 0.05 * height:
		_slide_v = 0.0


## Layers the wobble from a bump (see [method bump]) on top of this frame's pose: the body rocks
## the way it was pushed (or squashes, when bumped from above), and the eyes go wide.
func _add_bump_wobble(frame: MoveFrame) -> void:
	var fade := _bump_strength * Ease.decay(_bump_t, 5.0)
	var rock := cos(_bump_t * 17.0)
	if _bump_side != 0:
		frame.body.lean += _bump_side * 9.0 * fade * rock
		frame.body.squash(0.03 * fade * absf(rock))
	else:
		frame.body.squash(0.12 * fade * rock)
	if state != State.SLEEP and _bump_t < 0.45:
		frame.limbs.face = LimbPose.Face.WIDE


func _random_idle() -> float:
	return 2.5 + _rng.randf() * 5.0


func _set_state(new_state: State, duration: float, blend: float) -> void:
	_start_blend(blend)
	# Leaving the dance floor always drops the session, so a party can pull the mate back in later.
	if new_state != State.DANCE:
		_session = null
	state = new_state
	_state_time = 0.0
	_state_duration = duration


## Freezes the current pose as the start of a cross-fade and makes "here" the new origin.
func _start_blend(seconds: float) -> void:
	_base_x = foot_x
	_blend_from = _last.copy()
	_blend_from.body = _last.body.settled()
	_blend_t = 0.0
	_blend_dur = seconds


func _stop_own_session() -> void:
	# The shared party session is not ours to stop; leaving it is enough.
	if _session != null and _session != _conductor.session:
		_session.stop()
	_session = null


func _begin_session(session: DanceSession) -> void:
	_session = session
	_seen_serial = -1
	_awake = 0.0
	if state != State.DANCE:
		_set_state(State.DANCE, 0.0, 0.2)
		happened.emit("dance", "")


## Picks what to do next once idling has gone on long enough.
func _choose_next() -> void:
	var r := _rng.randf()
	if _settings.wander and r < 0.45 and _try_start_walk():
		return
	if _settings.auto_dance and r < 0.63:
		start_random_dance(1 + _rng.randi_range(0, 1), _room_to_travel())
		return
	if r < 0.78:
		sit()
	elif r < 0.86 and _awake > 120.0:
		sleep()
	else:
		_set_state(State.IDLE, _random_idle(), 0.0)


## Picks somewhere to wander to and sets off, returning true; or returns false to do something
## else. On its own a mate may pick anywhere on the screen (and does something else when that is
## too close by). Next to other mates it only picks a spot along its free stretch of floor
## ([method free_span]) at least [constant SHORTEST_WALK] of its height away, so the others never
## cut its walk short; and when the others leave it no such spot (see [method _look_round]), it
## turns round instead, which counts as its move (true).
func _try_start_walk() -> bool:
	var lo := min_x()
	var hi := max_x()
	if hi - lo < height:
		return false
	var free := free_span()
	var shortest := SHORTEST_WALK * height
	var target: float
	if free == Vector2(lo, hi):
		target = lo + _rng.randf() * (hi - lo)
		if absf(target - _base_x) < shortest:
			return false
	else:
		# The parts of the free stretch far enough away, to the left and to the right.
		var left := maxf(0.0, _base_x - shortest - free.x)
		var right := maxf(0.0, free.y - _base_x - shortest)
		if left + right < 1.0:
			_look_round()
			return true
		var pick := _rng.randf() * (left + right)
		target = free.x + pick if pick < left else _base_x + shortest + (pick - left)
	_walk_target = target
	_wandering = true
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)
	return true


## True if a mate choosing a dance by itself may pick moves that travel across the floor: always
## when it has the screen to itself (or the mates do not bump into each other), otherwise only
## with room for them ([constant TRAVEL_ROOM]) on one side of its free stretch of floor
## ([method free_span]), so that it does not dance into the others and shove them along.
func _room_to_travel() -> bool:
	var free := free_span()
	if free == Vector2(min_x(), max_x()):
		return true
	return maxf(free.y - foot_x, foot_x - free.x) >= TRAVEL_ROOM * height


## Hemmed in by the other mates (or by them and a screen edge), with nowhere to wander to: the
## mate turns round to look the other way, and stands a little while before choosing again.
func _look_round() -> void:
	facing = -facing
	_set_state(State.IDLE, 1.5 + _rng.randf() * 2.5, 0.0)


## While the mouse is over the mate, it smiles and looks at the pointer.
func _apply_hover(f: MoveFrame) -> void:
	if not _hover:
		return
	f.limbs.face = LimbPose.Face.HAPPY
	f.limbs.look_x = _look_x
	f.limbs.look_y = _look_y


func _idle_frame() -> MoveFrame:
	var f := MoveFrame.neutral()
	var breath := sin(time * 1.9)
	f.body.squash(0.012 * breath)
	f.limbs.arm_l = 12.0 + 2.5 * breath
	f.limbs.arm_r = f.limbs.arm_l
	f.limbs.head_tilt = 5.0 * sin(time * 0.43) * sin(time * 0.17)
	f.limbs.head_bob = 0.004 * breath
	f.limbs.look_x = 0.6 * sin(time * 0.31) * sin(time * 0.11)
	_apply_hover(f)
	return f


func _walk_frame(dt: float) -> MoveFrame:
	var dx := _walk_target - _base_x
	var d := 1 if dx >= 0.0 else -1
	var step := WALK_SPEED * height * dt
	if absf(dx) <= step:
		# Arrived.
		_base_x = _walk_target
		foot_x = _clamp_x(_base_x)
		_set_state(State.IDLE, _random_idle(), 0.25)
		return _idle_frame()

	_base_x += d * step
	_walk_phase += dt * 1.9
	var s := sin(_walk_phase * TAU)

	var f := MoveFrame.neutral()
	f.body.facing = d
	if _character.is_rigged:
		f.body.y = 0.025 * absf(s)
		f.body.lean = d * 3.0
		f.limbs.leg_l = 3.0 + 10.0 * maxf(0.0, s)
		f.limbs.lift_l = 0.5 * maxf(0.0, s)
		f.limbs.leg_r = 3.0 + 10.0 * maxf(0.0, -s)
		f.limbs.lift_r = 0.5 * maxf(0.0, -s)
		f.limbs.arm_l = 16.0 + 14.0 * s
		f.limbs.arm_r = 16.0 - 14.0 * s
		f.limbs.elbow_l = 28.0
		f.limbs.elbow_r = 28.0
		f.limbs.head_tilt = 3.0 * s
		f.limbs.look_x = d * 0.7
	elif not _character.has_clip("walk"):
		# No walk animation supplied: waddle the still picture instead.
		f.body.lean = 6.0 * s
		f.body.y = 0.035 * absf(s)
		f.body.squash(0.03 * cos(_walk_phase * 2.0 * TAU))
	return f


func _sit_frame() -> MoveFrame:
	var f := MoveFrame.neutral()
	var breath := sin(time * 1.7)
	f.limbs.crouch = 1.0
	f.limbs.leg_l = 68.0
	f.limbs.leg_r = 68.0
	f.limbs.arm_l = 28.0
	f.limbs.arm_r = 28.0
	f.limbs.elbow_l = -40.0
	f.limbs.elbow_r = -40.0
	f.limbs.head_tilt = 4.0 * sin(time * 0.6)
	# A picture with no sitting clip pretends by squashing down a little.
	var fake := not _character.is_rigged and not _character.has_clip("sit")
	f.body.squash(0.012 * breath + (0.10 if fake else 0.0))
	_apply_hover(f)
	return f


func _sleep_frame(dt: float) -> MoveFrame:
	var f := MoveFrame.neutral()
	var breath := sin(time * 1.1)
	var fake := not _character.is_rigged and not _character.has_clip("sleep")
	f.limbs.crouch = 1.0
	f.limbs.leg_l = 68.0
	f.limbs.leg_r = 68.0
	f.limbs.arm_l = 20.0
	f.limbs.arm_r = 20.0
	f.limbs.elbow_l = -20.0
	f.limbs.elbow_r = -20.0
	f.limbs.head_tilt = 13.0 + 2.0 * breath
	f.limbs.head_bob = -0.02
	f.limbs.eye_open = 0.0
	f.limbs.face = LimbPose.Face.SLEEPY
	f.body.squash(0.02 * breath + (0.14 if fake else 0.0))
	if fake:
		f.body.lean = 7.0

	# A floating "Z" every second and a half.
	_zzz_in -= dt
	if _zzz_in <= 0.0 and _settings.effects:
		_zzz_in = 1.5
		var p := Particle.new()
		p.kind = Particle.Kind.ZZZ
		p.x = foot_x + 0.22 * height
		p.y = foot_y - 0.75 * height
		p.vx = 0.10 * height
		p.vy = -0.22 * height
		p.life = 2.4
		p.max_life = 2.4
		p.size = 0.07
		p.color = Color("#b9c4ff")
		p.wobble = _rng.randf() * TAU
		particles.add(p)
	return f


## Returns [pose, clip name] for the move being danced right now. Once the dance is over, the
## pose is the idle one (as [method _walk_frame] gives on arriving): going back to idling has
## already made where the last pose left the feet the new spot to stand on, so the last pose
## itself would move them on by its sway for one frame and then straight back.
func _dance_frame() -> Array:
	var s := _session
	if s == null:
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]

	s.update(beat)
	if s.finished:
		_session = null
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]

	var t := beat - s.start_beat
	if s.serial != _seen_serial:
		# A new move has started: blend into it and choose which way it goes.
		_seen_serial = s.serial
		_start_blend(minf(0.3, 0.35 * 60.0 / _clock.get_bpm()))
		_move_dir = _pick_direction(s)
		_prev_move_t = t - 0.000001
		happened.emit("move", key_of(s.current))

	var f := s.current.evaluate(t, _move_dir)
	if _settings.effects:
		for effect in s.current.effects:
			var at: float = effect["beat"]
			if at > _prev_move_t and at <= t:
				_emit(effect["fx"])
	_prev_move_t = t
	var move_clip := s.current.clip if s.current.clip != "" else "dance"
	return [f, move_clip]


## Travelling moves head towards whichever side has room for them: up to the screen edge, and, for
## a mate dancing on its own, up to the other mates as well ([method free_span]), so that it does
## not dance straight into one and shove it along the floor. (In the dance party every dancer goes
## the shared way, unless a screen edge is in the way.)
func _pick_direction(s: DanceSession) -> int:
	var shared := s == _conductor.session
	var free := Vector2(min_x(), max_x()) if shared else free_span()
	var room_right := free.y - foot_x
	var room_left := foot_x - free.x
	var preferred: int
	if shared:
		preferred = s.dir
	else:
		preferred = 1 if room_right >= room_left else -1
	if not s.current.travels:
		return preferred

	var need := absf(s.current.net_travel(1)) * height
	var room_preferred := room_right if preferred > 0 else room_left
	var room_other := room_left if preferred > 0 else room_right
	if room_preferred >= need:
		return preferred
	if room_other >= need:
		return -preferred
	return 1 if room_right >= room_left else -1


## How fast the mouse has been carrying the mate lately (pixels per second): the throwing speed.
func _drag_velocity() -> Vector2:
	var n := _sample_t.size()
	if n >= 2:
		var duration := _sample_t[n - 1] - _sample_t[0]
		if duration > 0.015:
			return Vector2((_sample_x[n - 1] - _sample_x[0]) / duration, (_sample_y[n - 1] - _sample_y[0]) / duration)
	return Vector2.ZERO


func _drag_frame(dt: float) -> MoveFrame:
	var vx := (_drag_x - _base_x) / dt if dt > 0.0 else 0.0
	_base_x = _drag_x
	_base_y = _drag_y
	_sample_t.append(time)
	_sample_x.append(_drag_x)
	_sample_y.append(_drag_y)
	while _sample_t.size() > 2 and time - _sample_t[0] > 0.12:
		_sample_t.remove_at(0)
		_sample_x.remove_at(0)
		_sample_y.remove_at(0)

	# Held by the scruff, the feet swing out behind the direction of travel.
	var target := clampf(vx / height * 9.0, -40.0, 40.0)
	_swing_v += ((target - _swing) * 90.0 - _swing_v * 9.0) * dt
	_swing = clampf(_swing + _swing_v * dt, -60.0, 60.0)

	var f := MoveFrame.neutral()
	f.body.spin = _swing
	f.body.squash(-0.04)
	f.limbs.arm_l = 26.0 + absf(_swing) * 0.4
	f.limbs.arm_r = f.limbs.arm_l
	f.limbs.leg_l = 6.0 - _swing * 0.3
	f.limbs.leg_r = 6.0 + _swing * 0.3
	f.limbs.lift_l = 0.15
	f.limbs.lift_r = 0.15
	f.limbs.head_tilt = -_swing * 0.3
	f.limbs.face = LimbPose.Face.WIDE
	return f


## Moves a falling or thrown mate on by [param dt] seconds: gravity, the air slowing it sideways,
## bouncing off the screen edges and landing on the floor. Returns its pose.
func _fall_frame(dt: float) -> MoveFrame:
	_vy += GRAVITY_ACCEL * height * dt
	var slowing := exp(-AIR_DRAG * dt)
	_vx *= slowing
	_own_vx *= slowing
	_base_x += _vx * dt
	_base_y += fall_in_frame(_vy, height, dt)

	# Bounce off the sides and the top of the screen. (What it bounces off with is all its own.)
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	if hi > lo:
		if _base_x < lo:
			_base_x = lo
			_vx = absf(_vx) * 0.55
			_own_vx = _vx
		elif _base_x > hi:
			_base_x = hi
			_vx = -absf(_vx) * 0.55
			_own_vx = _vx
	if _base_y < top_y + height and _vy < 0.0:
		_base_y = top_y + height
		_vy = absf(_vy) * 0.3

	var spin_target := clampf(_vx / height * 6.0, -35.0, 35.0)
	_swing_v += ((spin_target - _swing) * 60.0 - _swing_v * 8.0) * dt
	_swing += _swing_v * dt

	var f := MoveFrame.neutral()
	f.body.spin = _swing
	f.body.squash(-0.05)
	f.limbs.arm_l = 150.0 + 20.0 * sin(time * 18.0)
	f.limbs.arm_r = 150.0 + 20.0 * sin(time * 18.0 + 2.0)
	f.limbs.leg_l = 10.0 + 10.0 * sin(time * 14.0)
	f.limbs.leg_r = 10.0 + 10.0 * sin(time * 14.0 + 3.0)
	f.limbs.face = LimbPose.Face.WIDE

	if _base_y >= floor_y:
		_base_y = floor_y
		if _vy > 5.5 * height:
			# A hard landing gets one bounce.
			_vy = -_vy * 0.36
			_vx *= 0.7
			_own_vx *= 0.7
			_emit(DanceMove.Fx.STOMP)
		else:
			_impact = clampf(_vy / (6.0 * height), 0.3, 1.0)
			_land_t = 0.0
			_vx = 0.0
			_vy = 0.0
			_emit(DanceMove.Fx.STOMP)
			_set_state(State.IDLE, 1.2 + _rng.randf() * 2.0, 0.18)
	return f


# ---- Effects --------------------------------------------------------------------

func _random_neon() -> Color:
	return ParticleSystem.neon(_rng.randi_range(0, ParticleSystem.NEON.size() - 1))


func _emit_note(side: int) -> void:
	var p := Particle.new()
	p.kind = Particle.Kind.NOTE
	p.x = foot_x + side * (0.30 + _rng.randf() * 0.12) * height
	p.y = foot_y - (0.72 + body.y + _rng.randf() * 0.15) * height
	p.vx = side * (0.10 + _rng.randf() * 0.18) * height
	p.vy = -(0.42 + _rng.randf() * 0.2) * height
	p.life = 1.5
	p.max_life = 1.5
	p.size = 0.075 + _rng.randf() * 0.03
	p.rot = (_rng.randf() - 0.5) * 0.5
	p.color = _random_neon()
	p.wobble = _rng.randf() * TAU
	particles.add(p)


func _emit(kind: DanceMove.Fx) -> void:
	if not _settings.effects:
		return
	var cx := foot_x
	var cy := foot_y - (body.y + 0.5) * height
	match kind:
		DanceMove.Fx.SPARKLE:
			for _i in range(8):
				var a := _rng.randf() * TAU
				var v := (0.5 + _rng.randf() * 0.8) * height
				var life := 0.5 + _rng.randf() * 0.35
				var p := Particle.new()
				p.kind = Particle.Kind.STAR
				p.x = cx + cos(a) * 0.28 * height
				p.y = cy + sin(a) * 0.34 * height
				p.vx = cos(a) * v
				p.vy = sin(a) * v
				p.life = life
				p.max_life = life
				p.size = 0.045 + _rng.randf() * 0.05
				p.vrot = (_rng.randf() - 0.5) * 6.0
				p.color = _random_neon()
				particles.add(p)

		DanceMove.Fx.CONFETTI:
			for _i in range(28):
				var life := 1.2 + _rng.randf() * 0.8
				var p := Particle.new()
				p.kind = Particle.Kind.CONFETTI
				p.x = cx + (_rng.randf() - 0.5) * 0.4 * height
				p.y = foot_y - 0.15 * height
				p.vx = (_rng.randf() - 0.5) * 2.6 * height
				p.vy = -(1.8 + _rng.randf() * 1.9) * height
				p.gravity = 4.2 * height
				p.life = life
				p.max_life = life
				p.size = 0.035 + _rng.randf() * 0.03
				p.rot = _rng.randf() * TAU
				p.vrot = (_rng.randf() - 0.5) * 22.0
				p.color = _random_neon()
				particles.add(p)

		DanceMove.Fx.STOMP:
			var p := Particle.new()
			p.kind = Particle.Kind.RING
			p.x = cx
			p.y = foot_y
			p.life = 0.45
			p.max_life = 0.45
			p.size = 0.22
			p.color = Color.WHITE
			particles.add(p)

		DanceMove.Fx.HEARTS:
			for _i in range(3):
				var life := 1.0 + _rng.randf() * 0.5
				var p := Particle.new()
				p.kind = Particle.Kind.HEART
				p.x = cx + (_rng.randf() - 0.5) * 0.5 * height
				p.y = foot_y - (0.85 + _rng.randf() * 0.1) * height
				p.vx = (_rng.randf() - 0.5) * 0.25 * height
				p.vy = -(0.35 + _rng.randf() * 0.25) * height
				p.life = life
				p.max_life = life
				p.size = 0.06 + _rng.randf() * 0.03
				p.color = Color("#ff6b9d")
				p.wobble = _rng.randf() * TAU
				particles.add(p)
