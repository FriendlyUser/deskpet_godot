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
## [b]The other mates.[/b] A brain in a [Crowd] (every mate on the desktop is in the app's) takes
## notice of the others: a thrown mate bounces off them and knocks them flying, a carried one
## pushes them along, two standing on the same spot step apart ([method _collide]), and a mate
## that sees another a little way off walks over to it, says hello, and dances with it
## ([method _mingle], [Gathering]). [member AppSettings.collide] and [member AppSettings.mingle]
## switch these off.
##
## [b]The floor.[/b] [member floor_y] is the level the mate stands on. With
## [member AppSettings.keep_on_floor] on, nothing takes it below: carried down past the floor it
## slides along it, and no dance, action or knock puts its feet under it.

## What the mate is doing. [constant ACT] is one of the character's own actions (see
## [ActionClip]): played once through, off the beat, with no notes and no dance floor.
enum State { IDLE, WALK, SIT, SLEEP, DANCE, ACT, DRAG, FALL }

## Something worth knowing about happened, for achievements and the like ([Achievements]):
## "poke" (a click), "wake_up" (a click woke it), "dance" (a dance began), "move" (a move began;
## [param detail] is its settings key, see [method key_of]), "action" (an action began;
## [param detail] is its settings key, see [method action_key]), "throw" (let go while moving
## fast) and "nap".
signal happened(what: String, detail: String)

## How fast the mouse must be moving when it lets go for that to count as a throw, in character
## heights per second.
const THROW_SPEED := 8.0

const WALK_SPEED := 0.55     ## Walking speed in character heights per second.
const GRAVITY_ACCEL := 15.0  ## Falling acceleration in character heights per second squared.
const EDGE_MARGIN := 0.42    ## How close the feet may get to a screen edge, in character heights.
const BODY_TALL := 0.88      ## How much of its height a mate takes up when another runs into it.
const KNOCK_SPEED := 3.2     ## Hit faster than this (heights per second), a mate is knocked flying.
const NOTICE_FROM := 4.5     ## How far off (in heights) a mate sees another and goes over to it.
## How long an action waits for its pictures before it is given up on, in seconds.
const LONGEST_ACTION_WAIT := 10.0
## What [method remind] does to catch the eye: a happy hop and hearts...
const ACT_HOP := "hop"
## ...or a short dance of the built-in moves that stay on the spot.
const ACT_DANCE := "dance"

# ---- The world, in screen pixels. The stage refreshes these before every update. ----

## Character height in pixels.
var height := 150.0
## Left edge of the usable screen area.
var left_x := 0.0
## Right edge of the usable screen area.
var right_x := 1920.0
## Top edge of the usable screen area.
var top_y := 0.0
## The floor the mate stands on (usually just above the taskbar). With
## [member AppSettings.keep_on_floor] on, nothing takes the mate below it.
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
# Recent drag positions (time, x, y), used to work out the throwing speed. Kept in
# 64-bit float arrays so they stay precise even after the app has run for days.
var _sample_t := PackedFloat64Array()
var _sample_x := PackedFloat64Array()
var _sample_y := PackedFloat64Array()

var _land_t := 10.0
var _impact := 0.0
var _poke_t := 10.0
var _blink_in := 2.0
var _blink_t := 0.0
var _zzz_in := 0.0
var _hover := false
var _look_x := 0.0
var _look_y := 0.0
var _prev_foot_x := 0.0
var _trail_v := 0.0

# The character's action being done (State.ACT). It waits for its pictures before it starts,
# and is played as drawn (side 1) or the other way round (-1), whichever leaves it room to go
# where it goes.
var _action: ActionClip = null
var _action_waiting := false
var _action_wait := 0.0
var _action_side := 1

# The other mates: bumping into them, and meeting them.
var _crowd: WeakRef = null
var _shove := 0.0        # pixels a second it is being slid along the floor
var _drag_speed := 0.0   # how fast it is being carried sideways, pixels a second
var _bump_rest := 0.0    # seconds before it can bump again
var _mingle_rest := 0.0  # seconds before it wants company again
var _greet_in := -1.0    # seconds until it says hello at a get-together
var _gathering: Gathering = null
var _visiting: WeakRef = null  # the mate it is walking over to
var _visit_side := 1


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


## Swaps the character. A dance made of the old character's own clips is stopped, because
## those clips mean nothing to the new one, and so is an action, unless the new character has
## an action by that name too.
func set_character(value: CharacterBase) -> void:
	_character = value
	if _session != null and _session != _conductor.session and (_gathering == null or _session != _gathering.session):
		_stop_own_session()
	if state == State.ACT and (_action == null or _find_action(_action.id) == null):
		_set_state(State.IDLE, _random_idle(), 0.3)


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


## True while the mate is doing one of its character's actions.
func is_acting() -> bool:
	return state == State.ACT


## The menu name of the action being done, or an empty string.
func current_action_name() -> String:
	return _action.display_name if state == State.ACT and _action != null else ""


## The other mates on the desktop, if this one is among them (see [Crowd]), else null.
func crowd() -> Crowd:
	return _crowd.get_ref() if _crowd != null else null


## Called by [Crowd] as this mate joins it ([param new_crowd] null as it leaves).
func join_crowd(new_crowd: Crowd) -> void:
	_crowd = weakref(new_crowd) if new_crowd != null else null


## The get-together this mate is at (saying hello, or dancing), or null.
func gathering() -> Gathering:
	return _gathering


## Half the width it takes up when another mate runs into it, in pixels.
func half_width() -> float:
	return 0.37 * height * clampf(_character.aspect_ratio, 0.45, 1.15)


## How fast it is moving sideways through the air or in the hand, in pixels a second.
func velocity_x() -> float:
	if state == State.FALL:
		return _vx
	if state == State.DRAG:
		return _drag_speed
	return 0.0


## Puts the feet at this screen position, without any animation.
func place(x: float, y: float) -> void:
	_base_x = x
	foot_x = x
	_prev_foot_x = x
	_base_y = y
	foot_y = y


## Lets go of the mate in mid-air so it falls to the floor, with an optional push.
func drop(vx: float = 0.0, vy: float = 0.0) -> void:
	_vx = vx
	_vy = vy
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


## Every action this mate's character has, switched on or not.
func all_actions() -> Array[ActionClip]:
	return _character.action_clips


## The character's actions, less any the user switched off (in "Moves to use"). Often empty.
func available_actions() -> Array[ActionClip]:
	var list: Array[ActionClip] = []
	for action in all_actions():
		if _settings.move_enabled(action_key(action)):
			list.append(action)
	return list


## How an action is named in the settings: by the character and its clip
## ("kori/action_skate_off"), as its clips are no one else's.
func action_key(action: ActionClip) -> String:
	return "%s/%s" % [_character.id, action.id]


func _find_action(id: String) -> ActionClip:
	for action in all_actions():
		if action.id == id:
			return action
	return null


## Does one of the character's actions: plays its clip once from the start, at its own speed,
## and then goes back to standing about. It keeps no beat, so there are no notes and no dance
## floor, and a dance party leaves the mate be until it is done. Being picked up, or told to sit,
## nap or dance, cuts it short. An action that goes somewhere takes the mate there, and is played
## the other way round if that is the way with room for it. It starts once its pictures have been
## read, so that none of it is missed; until then the mate stands as it was. Returns false if the
## character has no action [param id].
func do_action(id: String) -> bool:
	var action := _find_action(id)
	if action == null:
		return false
	_stop_own_session()
	_character.prepare(action.id)
	_action = action
	_awake = 0.0
	_action_waiting = true
	_action_wait = 0.0
	_action_side = _side_with_room(action.travel) if action.travel != null else 1
	_set_state(State.ACT, action.seconds, 0.25)
	return true


## Does one of the actions that are switched on, picked at random. False if there are none.
func start_random_action() -> bool:
	var pool := available_actions()
	if pool.is_empty():
		return false
	return do_action(pool[_rng.randi_range(0, pool.size() - 1)].id)


## Which way round to play an action that travels: as it is showing now (1 as drawn, -1
## mirrored) if that keeps it on the screen, and if not, whichever way goes less far off it.
func _side_with_room(travel: ClipTravel) -> int:
	var now := -1 if facing * _character.natural_facing < 0 else 1
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	var over := func(side: int) -> float:
		var a := foot_x + side * travel.min_heights * height
		var b := foot_x + side * travel.max_heights * height
		return maxf(0.0, lo - minf(a, b)) + maxf(0.0, maxf(a, b) - hi)
	return -now if float(over.call(-now)) < float(over.call(now)) - 1.0 else now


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
	leave_gathering(true)
	_stop_own_session()
	_set_state(State.IDLE, _random_idle(), 0.3)


## Sits down for a while.
func sit() -> void:
	_stop_own_session()
	_set_state(State.SIT, 6.0 + _rng.randf() * 8.0, 0.35)


## Takes a nap.
func sleep() -> void:
	_stop_own_session()
	_zzz_in = 0.8
	_set_state(State.SLEEP, 25.0 + _rng.randf() * 30.0, 0.5)
	happened.emit("nap", "")


## Walks over to [param x] (screen pixels), kept inside the screen edges.
func walk_to(x: float) -> void:
	_stop_own_session()
	_walk_target = _clamp_x(x)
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
	_drag_speed = 0.0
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
	var vx := 0.0
	var vy := 0.0
	var n := _sample_t.size()
	if n >= 2:
		var duration := _sample_t[n - 1] - _sample_t[0]
		if duration > 0.015:
			vx = (_sample_x[n - 1] - _sample_x[0]) / duration
			vy = (_sample_y[n - 1] - _sample_y[0]) / duration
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


## Catches the user's eye for a break reminder ([BreakReminders]): [param act] is [constant ACT_HOP]
## (a happy hop and hearts), [constant ACT_DANCE] (a short dance on the spot), or the id of one of
## the character's own dances or actions. A mate that is sitting or napping gets up first; one that
## is carried, falling or at a dance party only throws out hearts.
func remind(act: String) -> void:
	_emit(DanceMove.Fx.HEARTS)
	if state == State.DRAG or state == State.FALL or _conductor.party_on:
		return
	if state == State.SLEEP or state == State.SIT:
		wake()
	if act == ACT_DANCE:
		start_random_dance(1, false)
		return
	if do_action(act):
		return
	for move in all_moves():
		if move.clip != "" and move.clip == act:
			var twice: Array[DanceMove] = [move, move]
			start_dance(twice)
			return
	_poke_t = 0.0  # the hop it does when it is clicked


## The mouse is over the mate ([param hover] true) and where it is, from -1 to 1 each
## way, so the eyes can follow it.
func set_hover(hover: bool, look_x: float = 0.0, look_y: float = 0.0) -> void:
	_hover = hover
	_look_x = clampf(look_x, -1.0, 1.0)
	_look_y = clampf(look_y, -1.0, 1.0)


# ---- Simulation -------------------------------------------------------------------

## Moves the simulation on by [param dt] seconds. Call once per frame.
func update(dt: float) -> void:
	dt = clampf(dt, 0.0, 0.1)  # a long pause (window dragged, laptop asleep) is not one giant step
	time += dt
	_state_time += dt
	clip_time += dt
	_awake += dt
	beat = _clock.beat()

	if _bump_rest > 0.0:
		_bump_rest -= dt
	if _mingle_rest > 0.0:
		_mingle_rest -= dt
	var others := crowd()
	if others != null and others.mates.size() > 1:
		if _settings.collide:
			_collide(others, dt)
		_mingle(others)
	elif _gathering != null:
		leave_gathering(false)

	var on_floor := state == State.IDLE or state == State.WALK or state == State.SIT \
			or state == State.SLEEP or state == State.DANCE or state == State.ACT
	if on_floor:
		# Shoved along the floor, it slides a little way and stops.
		if absf(_shove) > 0.02 * height:
			_base_x += _shove * dt
			_shove *= exp(-7.0 * dt)
		else:
			_shove = 0.0

		# The floor can move: gravity toggled, taskbar resized, or dropped on another monitor.
		if _base_y > floor_y:
			_base_y = floor_y
		elif _settings.gravity and _base_y < floor_y - 1.0:
			drop()

		# A mate in the middle of an action finishes it before it joins in.
		var party := _conductor.session
		if _conductor.party_on and party != null and _session != party and state != State.FALL and state != State.ACT:
			_begin_session(party)

	var target := MoveFrame.neutral()
	var next_clip := "idle"
	match state:
		State.IDLE:
			target = _idle_frame()
			if _gathering != null:
				_greet(_gathering, target, dt)
			elif _state_time >= _state_duration:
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
		State.ACT:
			var acted := _act_frame(dt)
			target = acted[0]
			next_clip = acted[1]
		State.DRAG:
			target = _drag_frame(dt)
			next_clip = "drag"
		State.FALL:
			target = _fall_frame(dt)
			next_clip = "fall"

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

	# Blink every few seconds.
	_blink_in -= dt
	if _blink_in <= 0.0:
		_blink_t = 0.13
		_blink_in = 2.4 + _rng.randf() * 3.2
	if _blink_t > 0.0:
		_blink_t -= dt
		frame.limbs.eye_open = minf(frame.limbs.eye_open, 0.08)

	# Nothing takes a mate below the floor: not where it is, and not what it is doing there.
	if _settings.keep_on_floor:
		if _base_y > floor_y:
			_base_y = floor_y
		if frame.body.y < 0.0:
			frame.body.y = 0.0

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


func _random_idle() -> float:
	return 2.5 + _rng.randf() * 5.0


func _set_state(new_state: State, duration: float, blend: float) -> void:
	_start_blend(blend)
	# Leaving the dance floor always drops the session, so a party can pull the mate back in later.
	if new_state != State.DANCE:
		_session = null
	# Standing and dancing are what is done at a get-together; anything else is leaving it.
	if new_state != State.IDLE and new_state != State.DANCE:
		leave_gathering(true)
	if new_state != State.WALK:
		_visiting = null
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
	# A routine it shares with others, the party's or a get-together's, goes on without it;
	# leaving it is enough.
	if _session != null and _session != _conductor.session and (_gathering == null or _session != _gathering.session):
		_session.stop()
	_session = null


func _begin_session(session: DanceSession) -> void:
	# Any dance but the get-together's own is a reason to leave it.
	if _gathering != null and session != _gathering.session:
		leave_gathering(true)
	_session = session
	_seen_serial = -1
	_awake = 0.0
	if state != State.DANCE:
		_set_state(State.DANCE, 0.0, 0.2)
		happened.emit("dance", "")


## Picks what to do next once idling has gone on long enough.
func _choose_next() -> void:
	var r := _rng.randf()
	# Sometimes the walk it would have gone on is over to another mate.
	if _settings.wander and r < 0.16 and _try_visit():
		return
	if _settings.wander and r < 0.45 and _try_start_walk():
		return
	if _settings.auto_dance and r < 0.63:
		start_random_dance(1 + _rng.randi_range(0, 1))
		return
	# A character with no actions sits down instead, as it always has.
	if _settings.auto_actions and r >= 0.63 and r < 0.68 and start_random_action():
		return
	if r < 0.78:
		sit()
	elif r < 0.86 and _awake > 120.0:
		sleep()
	else:
		_set_state(State.IDLE, _random_idle(), 0.0)


func _try_start_walk() -> bool:
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	if hi - lo < height:
		return false
	var target := lo + _rng.randf() * (hi - lo)
	if absf(target - _base_x) < 0.8 * height:
		return false
	_walk_target = target
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)
	return true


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
	# Walking over to another mate, it heads for wherever that one is now.
	var friend: MateBrain = _visiting.get_ref() if _visiting != null else null
	if friend != null and friend.open_to(self):
		_walk_target = _clamp_x(friend.foot_x + _visit_side * _meeting_gap(friend))
	else:
		_visiting = null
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


## Returns [pose, clip name] for the move being danced right now.
func _dance_frame() -> Array:
	var s := _session
	if s == null:
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_last, "idle"]

	s.update(beat)
	if s.finished:
		if _gathering != null and s == _gathering.session:
			leave_gathering(true)
		_session = null
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_last, "idle"]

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


## Travelling moves head towards whichever side has room for them.
func _pick_direction(s: DanceSession) -> int:
	var room_right := right_x - EDGE_MARGIN * height - foot_x
	var room_left := foot_x - left_x - EDGE_MARGIN * height
	var shared := s == _conductor.session or (_gathering != null and s == _gathering.session)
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


## Returns [pose, clip name] for the action being done right now.
func _act_frame(dt: float) -> Array:
	if _action == null:
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]
	if _action_waiting:
		# Its pictures are still being read: stand as before until they are there. If they cannot
		# be read, or are taking for ever, there is nothing to act out.
		_action_wait += dt
		var pictures := _character.readiness(_action.id)
		if pictures != CharacterBase.Readiness.READY:
			if pictures == CharacterBase.Readiness.COMING and _action_wait < LONGEST_ACTION_WAIT:
				_state_time = 0.0
			else:
				_set_state(State.IDLE, _random_idle(), 0.0)
			return [_idle_frame(), "idle"]
		_action_waiting = false
		_start_blend(0.2)
		# Straight from the first frame, even when it is the same action again.
		_state_time = 0.0
		_clip = _action.id
		clip_time = 0.0
		happened.emit("action", action_key(_action))

	if _state_time >= _state_duration:
		# Where it has got to is where it now stands.
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]

	# The clip has all the motion in it, so the brain adds none of its own, bar taking the mate
	# where the action goes.
	var f := MoveFrame.neutral()
	if _action.travel != null:
		f.body.x = _action_side * _action.travel.at(_state_time)
		f.body.facing = _action_side * _character.natural_facing
	return [f, _action.id]


func _drag_frame(dt: float) -> MoveFrame:
	var vx := (_drag_x - _base_x) / dt if dt > 0.0 else 0.0
	_drag_speed = lerpf(_drag_speed, vx, 1.0 - exp(-dt * 18.0))
	_base_x = _drag_x
	# Carried down past the floor, it stays on the floor and is slid along it.
	_base_y = minf(_drag_y, floor_y) if _settings.keep_on_floor else _drag_y
	_sample_t.append(time)
	_sample_x.append(_base_x)
	_sample_y.append(_base_y)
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


func _fall_frame(dt: float) -> MoveFrame:
	_vy += GRAVITY_ACCEL * height * dt
	_vx *= exp(-0.4 * dt)
	_base_x += _vx * dt
	_base_y += _vy * dt

	# Bounce off the sides and the top of the screen.
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	if hi > lo:
		if _base_x < lo:
			_base_x = lo
			_vx = absf(_vx) * 0.55
		elif _base_x > hi:
			_base_x = hi
			_vx = -absf(_vx) * 0.55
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
			_emit(DanceMove.Fx.STOMP)
		else:
			_impact = clampf(_vy / (6.0 * height), 0.3, 1.0)
			_land_t = 0.0
			_vx = 0.0
			_vy = 0.0
			_emit(DanceMove.Fx.STOMP)
			_set_state(State.IDLE, 1.2 + _rng.randf() * 2.0, 0.18)
	return f


# ---- The other mates ------------------------------------------------------------

## True for a mate that is staying where it is: not walking by, and not being taken somewhere by
## a dance or an action.
func standing() -> bool:
	if state == State.IDLE or state == State.SIT or state == State.SLEEP:
		return true
	return state == State.DANCE and _session != null and not _session.current.travels


## Keeps this mate out of the others. In the air it bounces off whatever it hits, and what it
## hits is knocked flying, or shoved if it was hit gently. On the floor it is pushed along by a
## mate that is being carried, or batted away by one swung at it, and two mates standing in the
## same place step apart. A mate that is walking, or that a dance or an action is taking
## somewhere, goes past the others as if behind them.
func _collide(others: Crowd, dt: float) -> void:
	if state == State.DRAG:
		return  # in the hand, it is the others that give way
	for other in others.mates:
		if other == self:
			continue
		# Each is a box standing on its feet. They have collided if the boxes overlap.
		var dx := foot_x - other.foot_x
		var over_x := half_width() + other.half_width() - absf(dx)
		if over_x <= 0.0:
			continue
		var bottom := foot_y - body.y * height
		var theirs := other.foot_y - other.body.y * other.height
		var over_y := minf(bottom, theirs) - maxf(bottom - BODY_TALL * height, theirs - BODY_TALL * other.height)
		if over_y <= 0.0:
			continue
		var away := 1 if dx > 0.0 else -1 if dx < 0.0 else (-1 if others.index_of(self) < others.index_of(other) else 1)

		if state == State.FALL:
			_bounce(other, away, over_x, over_y, bottom, theirs)
		elif other.state == State.DRAG:
			_give_way(other, away, over_x)
		elif standing() and other.standing():
			_base_x += away * minf(over_x / 2.0, 2.2 * height * dt)


## In the air, and into another mate: off it, and it feels the blow.
func _bounce(other: MateBrain, away: int, over_x: float, over_y: float, bottom: float, theirs: float) -> void:
	# Coming down on top of it: up off its head, and to one side.
	if _vy > 0.0 and over_y < over_x and bottom < theirs - 0.45 * other.height:
		_base_y -= over_y
		if _bump_rest > 0.0:
			return
		_bump_rest = 0.12
		var hard := absf(_vy) / height
		_vy = -maxf(absf(_vy) * 0.5, 4.5 * height)
		_vx += away * (1.0 + _rng.randf()) * height
		other.squashed(clampf(hard / 9.0, 0.4, 1.0))
		_bonk(foot_x, theirs - BODY_TALL * other.height)
		return

	_base_x += away * over_x
	var closing := -away * (_vx - other.velocity_x())  # how fast the two are coming together
	if closing <= 0.0 or _bump_rest > 0.0:
		return
	_bump_rest = 0.12
	_vx = other.velocity_x() + away * closing * 0.5
	_bonk(foot_x - away * half_width(), minf(bottom, theirs) - 0.5 * minf(height, other.height))
	other.hit(-away * closing)


## On the floor, with a mate that is being carried pushed into this one.
func _give_way(other: MateBrain, away: int, over_x: float) -> void:
	var swing := other.velocity_x() * away  # how fast it is being swung this way
	if swing > KNOCK_SPEED * height and _settings.gravity and _bump_rest <= 0.0:
		_bonk(foot_x - away * half_width(), foot_y - 0.5 * height)
		knock(away * swing * 0.6, -(2.2 + minf(swing / height * 0.25, 4.0)) * height)
		return
	_base_x += away * over_x
	if _bump_rest <= 0.0 and swing > 0.4 * height:
		_bump_rest = 0.5
		squashed(0.35)


## Another mate has run into this one, at [param speed] pixels a second (less than nothing is
## from the right). Hit hard, it is knocked flying; hit gently, it is shoved along the floor.
func hit(speed: float) -> void:
	_bump_rest = 0.12
	if state == State.DRAG:
		return
	if state == State.FALL:
		_vx += speed * 0.5
		return
	if absf(speed) > KNOCK_SPEED * height and _settings.gravity:
		knock(speed * 0.55, -minf(1.5 + absf(speed) / height * 0.3, 7.0) * height)
	else:
		_shove += speed * 0.45
		squashed(0.5)


## Sends the mate flying, as when another is thrown at it. It drops whatever it was doing.
func knock(vx: float, vy: float) -> void:
	_stop_own_session()
	_awake = 0.0
	_swing = 0.0
	_swing_v = 0.0
	_shove = 0.0
	_bump_rest = 0.15
	# Clear of the floor, or it would land before it had left.
	_base_y = minf(_base_y, floor_y) - 2.0
	drop(vx, minf(vy, -0.5 * height))


## Squashes and springs back, as it does on landing: something has come down on it or bumped it.
func squashed(strength: float) -> void:
	_impact = strength
	_land_t = 0.0


## A few stars where two mates have knocked together.
func _bonk(x: float, y: float) -> void:
	if not _settings.effects:
		return
	for _i in range(5):
		var a := _rng.randf() * TAU
		var v := (0.5 + _rng.randf() * 0.7) * height
		var life := 0.35 + _rng.randf() * 0.25
		var p := Particle.new()
		p.kind = Particle.Kind.STAR
		p.x = x
		p.y = y
		p.vx = cos(a) * v
		p.vy = sin(a) * v - 0.3 * height
		p.life = life
		p.max_life = life
		p.size = 0.04 + _rng.randf() * 0.035
		p.vrot = (_rng.randf() - 0.5) * 8.0
		p.color = Color("#ffe27a")
		particles.add(p)


## How far apart two mates stand when they get together, feet to feet, in pixels.
func _meeting_gap(other: MateBrain) -> float:
	return half_width() + other.half_width() + 0.2 * maxf(height, other.height)


## Whether [param asker] could get together with this mate now.
func open_to(asker: MateBrain) -> bool:
	# On the same floor: another monitor's can be higher or lower.
	if absf(foot_y - asker.foot_y) > 0.4 * minf(height, asker.height):
		return false
	if _gathering != null:
		return not _gathering.over(beat) and (state == State.IDLE or state == State.DANCE)
	return _mingle_rest <= 0.0 and (state == State.IDLE or state == State.WALK or state == State.SIT)


## Has this mate take notice of the others. One that is right beside it, it gets together with:
## they say hello and dance (see [Gathering]). One that is a little way off, it walks over to.
## After a get-together it has had enough company for a while.
func _mingle(others: Crowd) -> void:
	if not _settings.mingle or _conductor.party_on:
		# Not wanted; or the party is on, and everyone is dancing already.
		leave_gathering(false)
		return
	if _gathering != null or _mingle_rest > 0.0 or (state != State.IDLE and state != State.WALK):
		return

	var nearest: MateBrain = null
	var best := INF
	for other in others.mates:
		if other == self or not other.open_to(self):
			continue
		var far := absf(other.foot_x - foot_x) - _meeting_gap(other)  # further apart than they would stand, by this much
		if far < best:
			best = far
			nearest = other
	if nearest == null:
		return

	if best <= 0.25 * height:
		if state == State.WALK:
			_set_state(State.IDLE, _random_idle(), 0.25)
		others.gather(self, nearest)
	elif state == State.IDLE and _settings.wander and _state_time > 0.8 and best <= NOTICE_FROM * height:
		_visit(nearest)


## Sets off to see one of the other mates, wherever on the floor it is. False if there is none to see.
func _try_visit() -> bool:
	var others := crowd()
	if not _settings.mingle or _mingle_rest > 0.0 or _conductor.party_on or others == null or others.mates.size() < 2:
		return false
	var open: Array[MateBrain] = []
	for other in others.mates:
		if other != self and other.open_to(self):
			open.append(other)
	if open.is_empty():
		return false
	_visit(open[_rng.randi_range(0, open.size() - 1)])
	return state == State.WALK


## Walks over to stand beside [param other], on the side of it this one is on already.
func _visit(other: MateBrain) -> void:
	var side := 1 if foot_x >= other.foot_x else -1
	var target := _clamp_x(other.foot_x + side * _meeting_gap(other))
	if absf(target - _base_x) < 0.1 * height:
		return  # as near as it can get
	_walk_target = target
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)
	_visiting = weakref(other)
	_visit_side = side


## Called by a [Gathering] as this mate joins it; [param place] is how many were there first.
func join_gathering(joined: Gathering, place: int) -> void:
	if _gathering != joined:
		leave_gathering(false)
	if state == State.WALK or state == State.SIT:
		_set_state(State.IDLE, _random_idle(), 0.3)
	_gathering = joined
	_visiting = null
	_awake = 0.0
	# They say hello one after another, not all at once.
	_greet_in = 0.1 + 0.3 * mini(place, 3)


## Leaves the get-together, if it is at one. With [param rest], it wants no more company for a while.
func leave_gathering(rest: bool) -> void:
	if _gathering == null:
		return
	var leaving := _gathering
	_gathering = null
	leaving.remove(self)
	if rest:
		_mingle_rest = 35.0 + _rng.randf() * 25.0


## At a get-together, before the dancing: turns to the others, says hello with a happy hop, and
## starts dancing on the beat the get-together starts on.
func _greet(at: Gathering, f: MoveFrame, dt: float) -> void:
	var friend: MateBrain = null
	var members := at.members()
	for member in members:
		if member != self:
			friend = member
			break
	if friend == null or at.over(beat):
		# Left on its own there, or it is all over.
		leave_gathering(friend != null)
		return

	f.body.facing = 1 if friend.foot_x >= foot_x else -1
	f.limbs.look_x = 0.8 * f.body.facing
	f.limbs.face = LimbPose.Face.HAPPY
	if _greet_in >= 0.0:
		_greet_in -= dt
		if _greet_in < 0.0:
			_poke_t = 0.0  # the hop it does when it is clicked
			_emit(DanceMove.Fx.HEARTS)
	if beat >= at.start_beat:
		if not members.is_empty() and members[0] == self:
			_emit(DanceMove.Fx.CONFETTI)
		_begin_session(at.session)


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
