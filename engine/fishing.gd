class_name Fishing
## A buddy fishing at a pond beside it, until it is stopped. It knows nothing about windows or
## drawing: it moves the buddy's brain and the float, and says what [FishingView] shows. The app
## calls [method update] every frame, once every mate has moved.
##
## [b]How it goes.[/b] A pond appears on the floor beside the buddy, on the side with room for it
## (a buddy with no room on either side first walks to where there is). The buddy casts: the rod
## swings back over its shoulder and forward, and the float flies out and lands in the water with
## a splash. Then it waits, a long while ([constant WAIT] seconds): the float bobs, ripples spread,
## and now and then something nibbles (the float dips). At last the float goes right under: a bite.
## The buddy reels in, leaning back and tugging, the rod bent, while what it hooked comes through
## the water towards the bank. It lifts it out, an old boot or a coin, and flicks it onto the
## bank, where it tumbles about ([FishingCatch]). A coin makes it cheer; a boot, shake its head.
## Then it casts again, and so on, until [method stop] (the mate's menu) or until something else
## takes the buddy away (carried off, set dancing...): then the rod goes and the pond dries up.
##
## [b]Where things are.[/b] Like [MateBrain], in the mates' units: screen pixels on the desktop, the
## room's own inside a room. The pond lies on the buddy's floor, just clear of the buddy's own
## window (see [method pond_gap]), so on the desktop each window shows its own part.
##
## [b]Taking part.[/b] The buddy's brain is in [constant MateBrain.State.FISH], with
## [member MateBrain.playing] set: it makes no plans of its own and joins no party. It shows its
## fish_hold clip, and fish_reel while reeling in (a buddy without them stands as usual and props
## its rod: see [FishingRod]). Other mates walking along the floor turn round at the pond's edge.
##
## [b]Resting.[/b] While it only waits, what is drawn changes at most [constant WAITING_FPS] times a
## second, and only when something drawn has moved by half a pixel or more ([member serial],
## [member rod_serial]); the app need not draw faster for it ([member MateBrain.fishing_busy]). A
## nibble, being quick, changes it every frame while it lasts.

enum Phase { WALKING, SETTING_UP, CASTING, WAITING, BITING, REELING, LANDING, CHEERING, PACKING_UP, OVER }

## How wide the pond is, in the buddy's heights, and its width over its height as drawn (it lies
## on the floor, so it is seen squashed). Inside a narrow room it may be as little as
## [constant POND_NARROWEST] wide.
const POND_WIDTH := 1.6
const POND_NARROWEST := 1.0
const POND_ASPECT := 3.2
## How far the pond's near edge comes below the buddy's feet, in its heights.
const POND_SINK := 0.05
## Room kept between the pond and the screen's edge, in heights.
const POND_MARGIN := 0.08
## How long a bite takes to come, at least and at most (seconds).
const WAIT := Vector2(20.0, 60.0)
## How many nibbles come before it, at least and at most.
const NIBBLES := Vector2i(1, 4)
## How long each part takes (seconds).
const SET_UP_SECONDS := 0.6
const CAST_SECONDS := 1.1
const BITE_SECONDS := 0.6
const REEL_SECONDS := 2.4
const LAND_SECONDS := 1.0
const CHEER_SECONDS := 2.2
const PACK_SECONDS := 0.7
## Reeling in, the buddy tugs this many times a second; the buddies' reeling clips (two tugs to
## each 0.8-second loop, starting at the bite) lean back furthest this far into each tug (seconds),
## and the rod lifts and bends most then too.
const TUGS := 2.5
const TUG_PEAK := 0.17
## The longest it waits for its fishing clips to be read before it casts anyway (seconds).
const READY_WAIT := 3.0
## How many times it looks again for room when its walk to the pond is cut short, before it gives up.
const MOST_REPLANS := 2
## How likely a catch is to be a coin (the rest are boots).
const COIN_CHANCE := 0.4
## While only waiting for a bite, what is drawn changes this many times a second.
const WAITING_FPS := 8.0
## The float hangs this far below the rod's tip when it is out of the water, in heights.
const HANG := 0.12
## The float's size (its radius), in heights.
const FLOAT_R := 0.032
## The most ripples and splashed drops at once.
const MOST_RIPPLES := 10
const MOST_DROPS := 24
## How long a ripple takes to spread and fade (seconds).
const RIPPLE_SECONDS := 1.4

## Every wait for a bite is multiplied by this: for the desktop tour and quick looks
## ([code]--fish-soon[/code] makes it 0.1). Not a setting.
static var wait_scale := 1.0

## Something worth knowing happened: "fish" (it began), "cast", "bite", or "catch" (detail "boot" or
## "coin").
signal happened(what: String, detail: String)
## A catch came off the hook, and lies about from now on: the app keeps it ([FishingCatch]).
signal landed(caught: FishingCatch)

## One drop of splashed water.
class Drop:
	var pos := Vector2.ZERO
	var vel := Vector2.ZERO
	var age := 0.0

## The buddy fishing.
var brain: MateBrain
## Which side of the buddy the pond is on: 1 to its right, -1 to its left.
var side := 1
var phase: Phase = Phase.SETTING_UP
## The pond, in the mates' units (the picture is drawn in it).
var pond := Rect2()
## How much of the pond there is, from 0 (none yet, or dried up) to 1.
var grown := 0.0
## The rod: degrees above level, and how far its tip bends down (see [FishingRod]).
var rod_angle := 80.0
var rod_bend := 0.0
## Where the float is now, and how far under the water (0 floating, 1 out of sight).
var float_at := Vector2.ZERO
var under := 0.0
## True while the line runs to the float in the water (or in the air, cast); false while the float
## hangs at the rod's tip.
var cast_out := false
## True while the line is pulled tight (reeling in, landing the catch).
var taut := false
## While reeling in: where the end of the line is, under the water. While landing: where the catch
## hangs from it.
var hook_at := Vector2.ZERO
## What is on the hook while it is landed (a [enum FishingCatch.Kind]), or -1, and how it hangs.
var hooked := -1
var hooked_turn := 0.0
## Ripples on the water: x, y, age (seconds), size (its widest, in heights).
var ripples: Array[Vector4] = []
## Drops of water splashed up.
var drops: Array[Drop] = []
## Seconds left of the "!" shown over the buddy's head at a bite.
var alert := 0.0
## How many things it has caught this time.
var catches := 0
## Changes whenever what is drawn changes (see "Resting" above): anything, and the rod, the line,
## the float and what is on the hook only (all the buddy's own window draws of it).
var serial := 0
var rod_serial := 0

var _rng: RandomNumberGenerator
var _t := 0.0             # seconds in this phase
var _clock := 0.0         # seconds since it began
var _shown_tick := -1
var _shown_look := PackedInt32Array()
var _reel_asked := false   # (its reeling clip asked for, a moment before the bite)
var _spot := 0.0          # where the buddy stands to fish (WALKING)
var _gap := 1.0           # how far the pond is from the feet, and how wide it is (heights)
var _width := POND_WIDTH
var _floor := 0.0         # the floor it fishes on
var _inside := false      # inside a room, and the floor others fishing used when it began (to plan
var _taken: Array[Vector2] = []  # again, should its walk to the pond be cut short)
var _replans := 0
# Where it stood, and the world it fished in, when it set up: it packs up if any of that changes.
var _stood := Vector2.ZERO
var _height := 0.0
var _edges := Vector3.ZERO  # its screen's left_x, right_x and top_y
var _character: CharacterBase
var _dry_from := 1.0      # how much of the pond there was when it began to dry up
var _rest := Vector2.ZERO  # where the float lies in the water
var _shore := Vector2.ZERO  # where the catch comes out of the water
var _wait := 30.0
## When 0 or more, the first wait for a bite takes this long (in seconds, before [member wait_scale])
## rather than a time picked at random: [code]--fish[/code] makes it the longest, [constant WAIT].y,
## so that a measurement of a buddy waiting for a bite never takes in a reel-in.
var first_wait := -1.0
var _nibbles := PackedFloat64Array()
var _nibble_t := -1.0
var _ripple_in := 2.0
var _wake_in := 0.0
var _kind := FishingCatch.Kind.BOOT
var _cast_from := Vector2.ZERO
var _thrown := false


func _init(fishing: MateBrain, rng: RandomNumberGenerator = null) -> void:
	brain = fishing
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	_rng = rng


## True if the feature is in the build and the player has it on.
static func switched_on(settings: AppSettings = null) -> bool:
	return Features.on("fishing", settings)


## How far the pond's near edge is from the buddy's feet, in its heights: clear of the buddy's own
## window on the desktop ([MateStage] makes it the wider of 1.7 heights and its width plus one),
## so the pond and the buddy are each drawn in a window of their own. Inside a room ([param
## inside]), where there are no windows to keep apart, just clear of the buddy.
static func pond_gap(brain: MateBrain, inside: bool = false) -> float:
	var character := brain.get_character()
	var aspect := clampf(character.aspect_ratio if character != null else 0.66, 0.3, 2.5)
	if inside:
		return MateCrowd.half_width(brain) / maxf(brain.height, 1.0) + 0.12
	return maxf(0.85, 0.5 * (aspect + 1.0)) + 0.06


## Where [param brain]'s buddy can fish: [code]{"side": 1 or -1, "x": where to stand, "gap": how far
## the pond is from its feet, "width": how wide the pond is (both in its heights), "inside": as
## given}[/code], or an
## empty Dictionary when there is no room for a pond beside it anywhere on its floor. [param taken]
## is the floor other buddies fishing there use already (each from [method span]): a pond never
## goes where another buddy fishes, or where its pond lies. It stays where it is if there is room on
## either side (the way it faces first); otherwise it walks to the nearest place with room.
## [param inside] is true inside a room ([method pond_gap]), where a narrow floor makes do with a
## smaller pond.
static func plan(brain: MateBrain, inside: bool = false, taken: Array[Vector2] = []) -> Dictionary:
	var h := brain.height
	var gap := pond_gap(brain, inside)
	var lo := brain.min_x()
	var hi := brain.max_x()
	if hi - lo < 0.0:
		return {}
	var back := MateCrowd.half_width(brain) + POND_MARGIN * h  # (its back, with room behind it)
	var here := clampf(brain.foot_x, lo, hi)
	var widths: Array[float] = [POND_WIDTH]
	if inside:
		widths.append(POND_NARROWEST)
	var free := _free_floor(brain, taken)
	for width in widths:
		var need := (gap + width + POND_MARGIN) * h
		var best := {}
		var walk := INF
		var sides: Array[int] = [brain.facing, -brain.facing]
		for s in sides:
			for span in free:
				# Where its feet may go in this part of the floor with the pond that way: its back
				# clear of what is taken behind it (or at the screen's edge), the pond clear of what
				# is taken in front.
				var least := maxf(lo, (lo if span.x <= brain.left_x else span.x + back) if s > 0 else span.x + need)
				var most := minf(hi, (span.y - need) if s > 0 else (hi if span.y >= brain.right_x else span.y - back))
				if least > most:
					continue
				var x := clampf(here, least, most)
				if absf(x - here) < walk:
					walk = absf(x - here)
					var room := (span.y - x) if s > 0 else (x - span.x)
					best = {"side": s, "x": x, "gap": gap, "width": _fit(width, room, gap, h, inside), "inside": inside}
		if not best.is_empty():
			return best
	return {}


# The parts of [param brain]'s floor that are not [param taken], left to right.
static func _free_floor(brain: MateBrain, taken: Array[Vector2]) -> Array[Vector2]:
	var spans := taken.duplicate()
	spans.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x < b.x)
	var out: Array[Vector2] = []
	var from := brain.left_x
	for t: Vector2 in spans:
		if t.x > from:
			out.append(Vector2(from, minf(t.x, brain.right_x)))
		from = maxf(from, t.y)
	if brain.right_x > from:
		out.append(Vector2(from, brain.right_x))
	return out


# The pond's width: [param width], or inside a room as wide as the room allows up to the usual.
static func _fit(width: float, room: float, gap: float, h: float, inside: bool) -> float:
	if not inside:
		return width
	return clampf(room / maxf(h, 1.0) - gap - POND_MARGIN, width, POND_WIDTH)


## Starts fishing at [param where] (see [method plan]; [param taken] as given to it, to plan again
## should the walk there be cut short). Returns false if the buddy cannot: carried off, in the air
## (see [method stands_on_floor]), hidden in a game.
func begin(where: Dictionary, taken: Array[Vector2] = []) -> bool:
	if where.is_empty() or not stands_on_floor(brain) or brain.hidden:
		return false
	side = int(where["side"])
	_spot = float(where["x"])
	_gap = float(where.get("gap", pond_gap(brain)))
	_width = float(where.get("width", POND_WIDTH))
	_inside = bool(where.get("inside", false))
	_taken = taken
	_floor = brain.floor_y
	brain.playing = true
	if absf(brain.foot_x - _spot) > 1.0:
		_set_phase(Phase.WALKING)
		brain.walk_to(_spot)
		return true
	return _set_up()


## True if [param brain]'s buddy stands on its floor: not carried, falling or (with gravity off)
## standing in mid-air, where there is nowhere for a pond.
static func stands_on_floor(brain: MateBrain) -> bool:
	return brain.on_floor() and absf(brain.foot_y - brain.floor_y) <= 1.0


## The part of the floor this takes up, in the mates' units (from x, to x): from the buddy's back
## to the far edge of its pond, with a little room round it. Another buddy fishes clear of it (see
## [method plan]).
func span() -> Vector2:
	var h := brain.height
	var x := _spot if phase == Phase.WALKING else _stood.x
	var near := x - side * MateCrowd.half_width(brain)
	var far := x + side * (_gap + _width) * h
	var margin := POND_MARGIN * h
	return Vector2(minf(near, far) - margin, maxf(near, far) + margin)


## Puts the rod away and lets the pond dry up. Does nothing if it is already doing so.
func stop() -> void:
	if phase == Phase.PACKING_UP or phase == Phase.OVER:
		return
	_dry_from = grown
	_set_phase(Phase.PACKING_UP)
	cast_out = false
	taut = false
	hooked = -1
	under = 0.0
	brain.reeling = false
	brain.fishing_busy = true


## True until the pond has dried up and the buddy is back to itself.
func running() -> bool:
	return phase != Phase.OVER


## True while something quick happens (anything but waiting for a bite): the app draws every frame.
func lively() -> bool:
	return phase != Phase.WAITING and phase != Phase.WALKING and phase != Phase.OVER


## True while the buddy holds its rod (it is drawn). Not while it waits for its fishing clip to be
## read, as it sets up: the rod would be drawn propped on a stick meanwhile, then jump into its hand.
## Nor once it has been changed into another buddy: the rod went with the one that held it.
func holding() -> bool:
	if brain.state != MateBrain.State.FISH or phase == Phase.WALKING or phase == Phase.OVER \
			or brain.get_character() != _character:
		return false
	return phase != Phase.SETTING_UP or _clip_ready() or _t >= READY_WAIT


# True once the buddy's holding clip can be shown (or it has none: it props its rod).
func _clip_ready() -> bool:
	var character := brain.get_character()
	return character == null or character.readiness(MateBrain.FISH_HOLD_CLIP) != CharacterBase.Readiness.COMING


## Moves it on by [param dt] seconds. [param others] are the other mates (they turn round at the
## pond's edge).
func update(dt: float, others: Array = []) -> void:
	if phase == Phase.OVER:
		return
	dt = clampf(dt, 0.0, 0.1)
	_t += dt
	_clock += dt
	alert = maxf(0.0, alert - dt)
	# Taken away from the pond (carried off, set dancing), pushed off its spot, or its world changed
	# under it: it packs up.
	if phase != Phase.WALKING and phase != Phase.PACKING_UP and (brain.state != MateBrain.State.FISH or _moved()):
		stop()
	match phase:
		Phase.WALKING:
			_update_walking()
		Phase.SETTING_UP:
			_update_setting_up()
		Phase.CASTING:
			_update_casting()
		Phase.WAITING:
			_update_waiting(dt)
		Phase.BITING:
			_update_biting()
		Phase.REELING:
			_update_reeling(dt)
		Phase.LANDING:
			_update_landing()
		Phase.CHEERING:
			_update_cheering()
		Phase.PACKING_UP:
			_update_packing_up()
	_age_ripples(dt)
	_move_drops(dt)
	_keep_off(others)
	if phase == Phase.WAITING and _nibble_t < 0.0:
		# Only so often while it waits, and only what has moved (see "Resting").
		var tick := floori(_clock * WAITING_FPS)
		if tick != _shown_tick:
			_shown_tick = tick
			var look := _look()
			if look != _shown_look:
				_shown_look = look
				rod_serial += 1
				serial += 1
			elif not ripples.is_empty() or not drops.is_empty():
				serial += 1  # (only the pond's window draws those)
	else:
		_shown_look = PackedInt32Array()
		rod_serial += 1
		serial += 1


# The rod, the line and the float as they are drawn now, rounded to half a pixel (the rod by how
# far its tip moves).
func _look() -> PackedInt32Array:
	var half_pixel := 0.5 / maxf(brain.height * FishingRod.LENGTH, 1.0)
	return PackedInt32Array([roundi(deg_to_rad(rod_angle) / half_pixel), roundi(rod_bend / half_pixel),
		roundi(float_at.x * 2.0), roundi(float_at.y * 2.0), roundi(under * 20.0)])


## Where the float hangs when it is out of the water: just under the rod's tip.
func hang_point() -> Vector2:
	return FishingRod.tip(brain, rod_angle, rod_bend) + Vector2(0.0, HANG * brain.height)


# ---- The parts --------------------------------------------------------------------------------

func _update_walking() -> void:
	if brain.state == MateBrain.State.WALK:
		return
	if absf(brain.foot_x - _spot) <= maxf(2.0, 0.05 * brain.height) and brain.on_floor():
		_set_up()
	elif brain.state == MateBrain.State.IDLE and _replans < MOST_REPLANS:
		# Turned back on the way (another mate in it): it looks again, from where it stands now.
		_replans += 1
		var where := plan(brain, _inside, _taken)
		if not begin(where, _taken):
			_no_room()
	elif brain.state == MateBrain.State.IDLE:
		_no_room()
	else:
		_finish()  # (called away on the way: carried off, set dancing...)


# No room for a pond after all: it says so ("no_room": the app shows a note), and is itself again.
func _no_room() -> void:
	happened.emit("no_room", "")
	_finish()


# True if it has been pushed off its spot, or its world has changed under it since it set up: its
# floor, its screen's edges (another screen, a change of screens), its size or its character.
func _moved() -> bool:
	var h := brain.height
	return absf(brain.floor_y - _floor) > 1.0 or absf(h - _height) > 0.5 or brain.get_character() != _character \
			or absf(brain.left_x - _edges.x) > 1.0 or absf(brain.right_x - _edges.y) > 1.0 \
			or absf(brain.top_y - _edges.z) > 1.0 or absf(brain.foot_x - _stood.x) > 0.1 * h \
			or absf(brain.foot_y - _stood.y) > 1.0


func _set_up() -> bool:
	if not brain.fish(side):
		_finish()
		return false
	_floor = brain.floor_y
	_stood = Vector2(brain.foot_x, brain.foot_y)
	_height = brain.height
	_edges = Vector3(brain.left_x, brain.right_x, brain.top_y)
	_character = brain.get_character()
	var h := brain.height
	var w := _width * h
	var near := brain.foot_x + side * _gap * h
	var bottom := brain.foot_y + POND_SINK * h
	pond = Rect2(minf(near, near + side * w), bottom - w / POND_ASPECT, w, w / POND_ASPECT)
	_set_phase(Phase.SETTING_UP)
	brain.fishing_busy = true
	rod_angle = 80.0
	float_at = hang_point()
	happened.emit("fish", "")
	return true


func _update_setting_up() -> void:
	grown = Ease.out_back(clampf(_t / SET_UP_SECONDS, 0.0, 1.0))
	float_at = hang_point()
	if _t >= SET_UP_SECONDS and (_clip_ready() or _t >= READY_WAIT):
		grown = 1.0
		_cast()


func _cast() -> void:
	_set_phase(Phase.CASTING)
	brain.reeling = false
	brain.fishing_busy = true
	cast_out = false
	taut = false
	hooked = -1
	under = 0.0
	var h := brain.height
	var tip := FishingRod.tip(brain, FishingRod.HOLD_ANGLE, 0.0)
	var near := pond.position.x if side > 0 else pond.end.x
	# Beyond the tip, out in the water, so that reeling in brings the catch a good way to the bank.
	var a := near + side * 0.35 * pond.size.x
	var b := near + side * 0.75 * pond.size.x
	_rest = Vector2(clampf(tip.x + side * 0.35 * h, minf(a, b), maxf(a, b)), pond.position.y + 0.5 * pond.size.y)
	_shore = Vector2(near + side * 0.12 * pond.size.x, pond.position.y + 0.62 * pond.size.y)
	_wait = (first_wait if first_wait >= 0.0 else _rng.randf_range(WAIT.x, WAIT.y)) * wait_scale
	first_wait = -1.0
	_nibbles.clear()
	var count := _rng.randi_range(NIBBLES.x, NIBBLES.y)
	for i in range(count):
		var at := _rng.randf_range(minf(3.0, _wait * 0.2), maxf(_wait - 2.0, _wait * 0.5))
		if at < _wait - 0.8:
			_nibbles.append(at)
	_nibbles.sort()
	_nibble_t = -1.0
	_ripple_in = 1.5
	_thrown = false
	_reel_asked = false
	happened.emit("cast", "")


## The cast: the rod goes back over the shoulder, then forward; the float flies from the tip in an
## arc and lands in the water.
func _update_casting() -> void:
	var t := _t
	if t < 0.3:
		rod_angle = lerpf(80.0, 118.0, Ease.in_out(t / 0.3))
	elif t < 0.5:
		rod_angle = lerpf(118.0, 30.0, Ease.out_cubic((t - 0.3) / 0.2))
	else:
		rod_angle = lerpf(30.0, FishingRod.HOLD_ANGLE, Ease.in_out(clampf((t - 0.5) / 0.6, 0.0, 1.0)))
	rod_bend = 0.06 * sin(clampf((t - 0.3) / 0.5, 0.0, 1.0) * PI)
	const LET_GO := 0.42
	const LANDS := 0.95
	if t < LET_GO:
		float_at = hang_point()
		_cast_from = float_at
	elif t < LANDS:
		cast_out = true
		# A throw from the tip to the water: up first, then down.
		var u := (t - LET_GO) / (LANDS - LET_GO)
		var line := _cast_from.lerp(_rest, u)
		float_at = line - Vector2(0.0, 0.55 * brain.height * 4.0 * u * (1.0 - u))
	else:
		if not _thrown:
			_thrown = true
			float_at = _rest
			_splash(_rest, 5, 0.6)
			_ripple(_rest, 0.2)
		float_at = _rest
	if t >= CAST_SECONDS:
		_set_phase(Phase.WAITING)
		brain.fishing_busy = false


## Waiting for a bite: the float bobs, ripples spread, and now and then something nibbles.
func _update_waiting(dt: float) -> void:
	var h := brain.height
	# (Worked out from the time to the nearest WAITING_FPS-th of a second, so that every window
	# drawing it in between agrees.)
	var tick := floorf(_clock * WAITING_FPS) / WAITING_FPS
	rod_angle = FishingRod.HOLD_ANGLE + 1.2 * sin(tick * 0.9)
	rod_bend = 0.0
	under = 0.0
	if not _nibbles.is_empty() and _t >= _nibbles[0]:
		_nibbles.remove_at(0)
		_nibble_t = 0.0
		_ripple(_rest, 0.12)
	if _nibble_t >= 0.0:
		_nibble_t += dt
		var dip := Ease.arc(clampf(_nibble_t / 0.45, 0.0, 1.0))
		under = 0.35 * dip
		rod_bend = 0.04 * dip
		if _nibble_t >= 0.45:
			_nibble_t = -1.0
	_ripple_in -= dt
	if _ripple_in <= 0.0:
		_ripple_in = _rng.randf_range(2.5, 5.5)
		_ripple(_rest, 0.1)
	float_at = _rest + Vector2(0.0, 0.006 * h * sin(tick * 2.4) + under * FLOAT_R * h)
	if not _reel_asked and _t >= _wait - 1.5:
		# (Its reeling clip, unseen for the whole wait, may have been let go of: read it again now.)
		_reel_asked = true
		var character := brain.get_character()
		if character != null:
			character.prepare(MateBrain.FISH_REEL_CLIP)
	if _t >= _wait:
		_bite()


func _bite() -> void:
	_set_phase(Phase.BITING)
	brain.fishing_busy = true
	brain.reeling = true
	alert = 0.9
	_kind = FishingCatch.Kind.COIN if _rng.randf() < COIN_CHANCE else FishingCatch.Kind.BOOT
	_splash(_rest, 6, 0.7)
	_ripple(_rest, 0.24)
	happened.emit("bite", "")


## The float goes right under, and the rod comes up hard.
func _update_biting() -> void:
	var u := clampf(_t / 0.18, 0.0, 1.0)
	under = u
	float_at = _rest + Vector2(0.0, under * FLOAT_R * brain.height)
	rod_angle = lerpf(FishingRod.HOLD_ANGLE, FishingRod.REEL_ANGLE, Ease.out_cubic(clampf(_t / 0.3, 0.0, 1.0)))
	rod_bend = FishingRod.REEL_BEND * 0.7 * Ease.clamp01(_t / 0.3)
	brain.reel_tug = _tug(_t)  # (a drawn buddy's arms pull from the bite, as the reeling clips do)
	hook_at = float_at
	taut = true
	if _t >= BITE_SECONDS:
		_set_phase(Phase.REELING)
		_wake_in = 0.0


## Reeling in: the buddy tugs, the rod bends, and the catch comes through the water to the bank.
func _update_reeling(dt: float) -> void:
	var h := brain.height
	var tug := _tug(_t + BITE_SECONDS)
	brain.reel_tug = tug
	# (Eased in over the first moment, from where the bite left the rod, so that it does not jump.)
	var k := Ease.clamp01(_t / 0.15)
	rod_angle = FishingRod.REEL_ANGLE + 4.0 * tug * k
	rod_bend = FishingRod.REEL_BEND * lerpf(0.7, 0.8 + 0.25 * tug, k)
	var u := Ease.in_out(clampf(_t / REEL_SECONDS, 0.0, 1.0))
	hook_at = _rest.lerp(_shore, u) + Vector2(0.0, 0.03 * h)
	under = 1.0
	float_at = hook_at
	taut = true
	_wake_in -= dt
	if _wake_in <= 0.0:
		_wake_in = 0.22
		_ripple(hook_at - Vector2(0.0, 0.03 * h), 0.09)
	if _t >= REEL_SECONDS:
		_set_phase(Phase.LANDING)
		hooked = _kind
		hooked_turn = 0.0
		_splash(_shore, 9, 1.0)
		_ripple(_shore, 0.26)


# How hard the buddy tugs [param since_bite] seconds after the bite, from 0 to 1: in step with its
# reeling clip, which begins at the bite (see TUG_PEAK).
func _tug(since_bite: float) -> float:
	return 0.5 + 0.5 * sin((since_bite - TUG_PEAK + 0.25 / TUGS) * TAU * TUGS)


## Landing it: out of the water it comes, swinging up on the line towards the bank, until it comes
## off the hook there and falls (a [FishingCatch] from then on).
func _update_landing() -> void:
	var h := brain.height
	const LET_GO := 0.62
	var u := clampf(_t / LET_GO, 0.0, 1.0)
	rod_angle = lerpf(FishingRod.REEL_ANGLE, 88.0, Ease.out_cubic(u))
	rod_bend = FishingRod.REEL_BEND * (1.0 - 0.6 * u)
	var top := Vector2(_shore.x - side * 0.5 * h, brain.foot_y - 0.85 * h)
	var bend_at := Vector2(_shore.x, top.y - 0.1 * h)
	if _t < LET_GO:
		var e := Ease.out_cubic(u)
		hook_at = (1.0 - e) * (1.0 - e) * _shore + 2.0 * (1.0 - e) * e * bend_at + e * e * top
		hooked_turn += 0.18
		taut = true
		cast_out = true
		float_at = hook_at
		under = 0.0
	else:
		if hooked >= 0:
			_let_go(top)
		rod_angle = lerpf(88.0, 70.0, Ease.in_out(clampf((_t - LET_GO) / (LAND_SECONDS - LET_GO), 0.0, 1.0)))
		rod_bend = 0.0
		float_at = hang_point()
	if _t >= LAND_SECONDS:
		_set_phase(Phase.CHEERING)
		if _kind == FishingCatch.Kind.COIN:
			brain.cheer()
		else:
			brain.shrug()


func _let_go(at: Vector2) -> void:
	var h := brain.height
	var kind: FishingCatch.Kind = FishingCatch.Kind.COIN if hooked == FishingCatch.Kind.COIN else FishingCatch.Kind.BOOT
	hooked = -1
	taut = false
	cast_out = false
	# Flicked onto the bank, between the pond and the buddy (now and then as far as the buddy).
	var speed := Vector2(-side * _rng.randf_range(0.3, 1.0) * h, -1.3 * h)
	var caught := FishingCatch.make(kind, at, speed, h, brain, _rng)
	catches += 1
	landed.emit(caught)
	happened.emit("catch", "coin" if kind == FishingCatch.Kind.COIN else "boot")


func _update_cheering() -> void:
	rod_angle = lerpf(70.0, 80.0, Ease.in_out(clampf(_t / 0.6, 0.0, 1.0)))
	rod_bend = 0.0
	brain.reeling = false
	float_at = hang_point()
	if _t >= CHEER_SECONDS:
		_cast()


## Putting the rod away: the float is wound in and the pond dries up, then the buddy is itself again.
func _update_packing_up() -> void:
	var u := clampf(_t / PACK_SECONDS, 0.0, 1.0)
	grown = _dry_from * (1.0 - Ease.in_cubic(u))
	rod_angle = lerpf(rod_angle, 85.0, 0.2)
	if holding():
		float_at = hang_point()
	if _t >= PACK_SECONDS:
		_finish()


func _finish() -> void:
	ripples.clear()
	drops.clear()
	grown = 0.0
	_set_phase(Phase.OVER)
	brain.stop_fishing()


func _set_phase(next: Phase) -> void:
	phase = next
	_t = 0.0


# ---- Water ---------------------------------------------------------------------------------

func _ripple(at: Vector2, size: float) -> void:
	if ripples.size() >= MOST_RIPPLES:
		ripples.remove_at(0)
	ripples.append(Vector4(at.x, at.y, 0.0, size))


func _splash(at: Vector2, count: int, strength: float) -> void:
	var h := brain.height
	for i in range(count):
		if drops.size() >= MOST_DROPS:
			drops.remove_at(0)
		var d := Drop.new()
		d.pos = at
		var a := _rng.randf_range(-PI * 0.85, -PI * 0.15)
		d.vel = Vector2.from_angle(a) * _rng.randf_range(1.2, 2.6) * h * strength
		drops.append(d)


func _age_ripples(dt: float) -> void:
	for i in range(ripples.size() - 1, -1, -1):
		var r := ripples[i]
		r.z += dt
		if r.z >= RIPPLE_SECONDS:
			ripples.remove_at(i)
		else:
			ripples[i] = r


func _move_drops(dt: float) -> void:
	var h := brain.height
	for i in range(drops.size() - 1, -1, -1):
		var d := drops[i]
		d.age += dt
		d.vel.y += MateBrain.GRAVITY_ACCEL * h * dt
		d.pos += d.vel * dt
		if d.age > 0.25 and d.pos.y >= pond.position.y + 0.5 * pond.size.y or d.age > 1.5:
			drops.remove_at(i)


## Mates walking along the floor turn round at the pond's edge rather than walk across it (one
## already on it, dropped there, may walk off). Not those a game walks about, nor another buddy on
## its way to fish: they go where they must. Nor a mate walking higher up (with gravity off).
func _keep_off(others: Array) -> void:
	if grown <= 0.0:
		return
	for other: Variant in others:
		if not other is MateBrain or other == brain:
			continue
		var mate := other as MateBrain
		var way := mate.walking_direction()
		if way == 0 or mate.playing or absf(mate.foot_y - _stood.y) > 2.0:
			continue
		var x := mate.foot_x
		if x >= pond.position.x and x <= pond.end.x:
			continue
		var front := x + way * MateCrowd.half_width(mate)
		if front >= pond.position.x and front <= pond.end.x:
			mate.walk_blocked(way)
