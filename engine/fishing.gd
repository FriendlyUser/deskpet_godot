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
## bank, where it tumbles about ([FishingCatch]). Once that has come to rest the buddy puts its
## rod down, goes to get it ([member carrying]) and picks it up: a coin makes it cheer, a boot shake
## its head, and the catch vanishes. Back at its spot it takes up its rod and casts again, and so
## on, until [method stop] (the mate's menu) or until something else takes the buddy away (carried
## off, set dancing...): then the rod goes and the pond dries up.
##
## [b]Where things are.[/b] Like [MateBrain], in the mates' units: screen pixels on the desktop, the
## room's own inside a room. The pond lies on the buddy's floor, just clear of the buddy's own
## window (see [method pond_gap]), so on the desktop each window shows its own part. A hat that
## makes the window wider puts the pond further off; one put on as the buddy fishes has it pack up,
## as a change of size does (its pond does not move).
##
## [b]Taking part.[/b] The buddy's brain is in [constant MateBrain.State.FISH], with
## [member MateBrain.playing] set: it makes no plans of its own and joins no party. It shows its
## fish_hold clip, and fish_reel while reeling in (a buddy without them stands as usual and props
## its rod: see [FishingRod]). A buddy with a fish_stow clip first puts away what it holds (a sword,
## a lute), and takes it out again with fish_unstow as it packs up ([member MateBrain.fish_step]).
## To fetch its catch it walks ([constant MateBrain.State.WALK]), in its fish_walk clip if it has
## put something away (see fish_stow above). Other mates walking along the floor turn round at the
## pond's edge.
##
## [b]Resting.[/b] While it only waits, what is drawn changes at most [constant WAITING_FPS] times a
## second, and only when something drawn has moved by half a pixel or more ([member serial],
## [member rod_serial]); the app need not draw faster for it ([member MateBrain.fishing_busy]). A
## nibble, being quick, changes it every frame while it lasts.

enum Phase { WALKING, SETTING_UP, CASTING, WAITING, BITING, REELING, LANDING, CHEERING, FETCHING, PICKING_UP,
	RETURNING, TAKING_UP, PACKING_UP, OVER }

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
## Inside a room: the bank between the front of the buddy and its pond, in heights. A catch is
## flicked out onto it, so it must be wide enough for one to land on and lie there, out of the water.
const ROOM_BANK := 0.45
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
## Fetching its catch: how long it watches it come to rest first, at most; how long it may take to
## get to it; and how far from where it fishes it goes for it, in its heights.
const SETTLE_WAIT := 2.5
const FETCH_SECONDS := 10.0
const FETCH_FURTHEST := 4.0
## Picking it up: bending down and lifting it into its hands (seconds). Then, with it in its hands,
## it cheers or shakes its head this long, and the catch vanishes over the next
## [constant FishingCatch.PICKED_SECONDS].
const PICK_SECONDS := 0.8
const HOLD_SECONDS := 1.3
## Back at its spot, it takes up its rod this long before it casts again.
const TAKE_UP_SECONDS := 0.35
## How many times it sets off again when its walk to its catch, or back, is cut short (another
## mate in its way, say), and how long it stands first, facing that way.
const MOST_RETRIES := 2
const RETRY_PAUSE := 0.8
## A catch within reach that has stayed within this much of a place (in heights) for this long
## (seconds) is picked up, come to rest or not: one wedged between a wall and the buddy's head,
## say, jiggles there for ever.
const STILL_ROOM := 0.04
const STILL_SECONDS := 0.5
## Stopped as it bends down to its catch, it straightens up over this long (seconds).
const STRAIGHTEN_SECONDS := 0.3
## Reeling in, the buddy tugs this many times a second; the buddies' reeling clips (two tugs to
## each 0.8-second loop, starting at the bite) lean back furthest this far into each tug (seconds),
## and the rod lifts and bends most then too.
const TUGS := 2.5
const TUG_PEAK := 0.17
## The longest it waits for its fishing clips to be read before it casts anyway (seconds).
const READY_WAIT := 3.0
## Sent fishing part way through its idle clip, a buddy that puts something away carries on with it
## till it comes round to its first frame, where fish_stow starts, so as not to jump from one to the
## other: if that is no more than this many seconds off (see _idle_come_round). Within this much of
## the first frame counts as there.
const ROUND_WAIT := 5.5
const ROUND_SLACK := 0.2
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
## The catch in its hands, from when it picks it up until it has vanished (the buddy's own view
## draws it, in front of the buddy); null the rest of the time.
var carrying: FishingCatch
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
var _still_at := Vector2.INF  # where its catch has been lately, and since when (see STILL_ROOM)
var _still_from := 0.0
var _others: Array = []  # the mates update() was last given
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
var _caught: FishingCatch  # its last catch, until it has it in its hands or gives up on it
var _set_off := false      # it has put its rod down and gone for its catch (or is on its way back)
var _going_to := 0.0       # where it last set off for (NAN: it has not yet)
var _retries := 0
var _blocked_at := -1.0    # when its walk was cut short (it stands till it sets off again)
var _stow_left := 0.0      # stopped half way through putting away what it holds: how long that has to go
var _stoop_from := 0.0     # how far it was bent down when it was stopped
var _rod_was_down := false  # stopped while its rod was put down (for its catch): not taken up again
var _rod_shown_down := false  # (whether the rod was put down when last drawn, and how much pond there was)
var _shown_grown := -1.0
var _pick_from := Vector2.ZERO  # where the catch lay when it picked it up
var _with_catch := false   # cheering with its catch in its hands (rather than at the pond)
var _stow_from := -1.0     # when it began to put away what it holds (its fish_stow clip)
var _unstow := false       # taking out what it put away, as it packs up
var _unstow_from := -1.0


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
## window on the desktop, so the pond and the buddy are each drawn in a window of their own. That
## window is the wider of 1.7 heights and the buddy's width plus one ([MateStage] makes it so), and
## wider still for a hat with a brim or a tall one ([member MateBrain.side_room]). Inside a room
## ([param inside]), where there are no windows to keep apart, [constant ROOM_BANK] in front of the
## buddy.
static func pond_gap(brain: MateBrain, inside: bool = false) -> float:
	var character := brain.get_character()
	var aspect := clampf(character.aspect_ratio if character != null else 0.66, 0.3, 2.5)
	if inside:
		return MateCrowd.half_width(brain) / maxf(brain.height, 1.0) + ROOM_BANK
	return maxf(maxf(0.85, 0.5 * (aspect + 1.0)), brain.side_room) + 0.06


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
	var step := brain.fish_step
	var stowed_for := _t - _stow_from if step == "stow" else 0.0
	_rod_was_down = _away()
	_dry_from = grown
	_set_phase(Phase.PACKING_UP)
	cast_out = false
	taut = false
	hooked = -1
	under = 0.0
	brain.reeling = false
	brain.fishing_busy = true
	_stoop_from = brain.stoop  # (bent down to its catch, it straightens up: see _update_packing_up)
	_caught = null
	_set_off = false
	_with_catch = false
	var here := brain.state == MateBrain.State.FISH or brain.state == MateBrain.State.WALK \
			or brain.state == MateBrain.State.IDLE
	if carrying != null:
		# What it had in its hands vanishes, as it would have, where it was: in its own window, as
		# the buddy may be moved meanwhile (carried off, or called back) and its own with it.
		carrying.let_go()
		carrying = null
	# It takes out again what it put away (or was putting away: it finishes that first) with its
	# fish_unstow clip, if it is still there to: not carried off, nor changed into another buddy.
	var character := brain.get_character()
	var same := character != null and character == _character
	_unstow = (brain.prop_away or step == "stow") and here and same and character.has_clip(MateBrain.FISH_UNSTOW_CLIP)
	_unstow_from = -1.0
	_stow_left = maxf(character.clip_seconds(MateBrain.FISH_STOW_CLIP) - stowed_for, 0.0) if _unstow and step == "stow" else 0.0
	# On its way to its catch or back, it stops where it is.
	if brain.state == MateBrain.State.WALK or (_unstow and brain.state != MateBrain.State.FISH):
		brain.fish(brain.facing)
	if _unstow:
		brain.fish_step = "stow" if _stow_left > 0.0 else ""
		character.prepare(MateBrain.FISH_UNSTOW_CLIP)
	else:
		brain.prop_away = false
		# Nothing to take out (or no way to): if it had yet to put its thing away, had put its rod
		# down for its catch, or is another buddy now, it stands as itself at once, with no rod. So it
		# does if its window has grown (a hat put on, see _window_grown): the window may now reach
		# over the pond, whose own window then frames the pond alone, and the rod, as it is wound in,
		# would for a moment reach past the buddy's window, where nothing draws it. Otherwise it winds
		# in its line and puts the rod away as the pond dries up.
		brain.fish_step = "stand" if step != "" or _rod_was_down or not same or _window_grown() else ""


## Ends it at once, with nothing more to show: the app has taken the buddy for something else (a
## game), or away. A catch in its hands vanishes.
func drop() -> void:
	if carrying != null:
		carrying.let_go()  # (in its own window: the buddy's view lets go of this fishing now)
	carrying = null
	_caught = null
	_set_phase(Phase.OVER)


## True until the pond has dried up and the buddy is back to itself.
func running() -> bool:
	return phase != Phase.OVER


## True while something quick happens (anything but waiting for a bite): the app draws every frame.
func lively() -> bool:
	return phase != Phase.WAITING and phase != Phase.WALKING and phase != Phase.OVER


## True while the buddy holds its rod (it is drawn). Not while it waits for its fishing clip to be
## read, as it sets up: the rod would be drawn propped on a stick meanwhile, then jump into its hand.
## Nor while it puts away or takes out what it holds, nor while its rod is put down ([method
## rod_down]). Nor once it has been changed into another buddy: the rod went with the one that held it.
func holding() -> bool:
	if brain.state != MateBrain.State.FISH or phase == Phase.WALKING or phase == Phase.OVER \
			or brain.get_character() != _character or brain.fish_step != "" or rod_down():
		return false
	return phase != Phase.SETTING_UP or _clip_ready() or _t >= READY_WAIT


## True while its rod is put down: on its way to its catch, picking it up and holding it, and on its
## way back; and as it takes out again what it put away, packing up. (Stopped with its rod put down
## for its catch, it does not take it up again either: see [method stop], which keeps
## [method holding] false then.)
func rod_down() -> bool:
	return _away() or (phase == Phase.PACKING_UP and _unstow)


# True while it may be away from its spot: gone for its catch, picking it up, holding it, or on its
# way back.
func _away() -> bool:
	return (phase == Phase.FETCHING and _set_off) or phase == Phase.PICKING_UP or phase == Phase.RETURNING \
			or (phase == Phase.CHEERING and _with_catch)


# True once the buddy's [param clip] can be shown (or it has none: a buddy without a holding clip
# props its rod).
func _clip_ready(clip: String = MateBrain.FISH_HOLD_CLIP) -> bool:
	var character := brain.get_character()
	return character == null or character.readiness(clip) != CharacterBase.Readiness.COMING


## Moves it on by [param dt] seconds. [param others] are the other mates (they turn round at the
## pond's edge).
func update(dt: float, others: Array = []) -> void:
	if phase == Phase.OVER:
		return
	dt = clampf(dt, 0.0, 0.1)
	_t += dt
	_clock += dt
	_others = others
	alert = maxf(0.0, alert - dt)
	# Taken away from the pond (carried off, set dancing), pushed off its spot, or its world changed
	# under it: it packs up. (Fetching its catch, it may walk, and stand anywhere.)
	if phase != Phase.WALKING and phase != Phase.PACKING_UP and (_taken_away() or _world_changed()):
		stop()
	if carrying != null and carrying.gone():
		carrying = null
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
		Phase.FETCHING:
			_update_fetching()
		Phase.PICKING_UP:
			_update_picking_up()
		Phase.RETURNING:
			_update_returning()
		Phase.TAKING_UP:
			_update_taking_up()
		Phase.PACKING_UP:
			_update_packing_up()
	if phase != Phase.OVER:
		# Gone for its catch, it keeps its spot (the other mates leave it free); and it shows at
		# once the clip this frame's fishing calls for, so that its rod is drawn at that clip's grip.
		brain.keep_free_to = _stood.x if _away() else NAN
		brain.show_fish_clip()
	_age_ripples(dt)
	_move_drops(dt)
	_keep_off(others)
	var down := rod_down()
	if down != _rod_shown_down:
		_rod_shown_down = down
		rod_serial += 1
		serial += 1
	if down and phase != Phase.OVER:
		# Its rod put down: only the pond itself is drawn, and only it can change.
		_shown_look = PackedInt32Array()
		if grown != _shown_grown or not ripples.is_empty() or not drops.is_empty():
			_shown_grown = grown
			serial += 1
	elif phase == Phase.WAITING and _nibble_t < 0.0:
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
	if absf(brain.foot_x - _spot) <= maxf(2.0, 0.05 * brain.height) and brain.on_floor() and not _window_grown():
		_set_up()
	elif brain.state == MateBrain.State.IDLE and _replans < MOST_REPLANS:
		# Turned back on the way (another mate in it), or its window grown meanwhile (a hat put on): it
		# looks again, from where it stands now.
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


# True if something has taken the buddy from its fishing (carried off, set dancing, asleep...), or
# pushed it off its spot. Away from its spot for its catch it may walk and stand anywhere, too.
func _taken_away() -> bool:
	if _away():
		return brain.state != MateBrain.State.FISH and brain.state != MateBrain.State.WALK \
				and brain.state != MateBrain.State.IDLE
	return brain.state != MateBrain.State.FISH or absf(brain.foot_x - _stood.x) > 0.1 * brain.height \
			or absf(brain.foot_y - _stood.y) > 1.0


# True if its world has changed under it since it set up: its floor, its screen's edges (another
# screen, a change of screens), its size or its character, or its window (see _window_grown).
func _world_changed() -> bool:
	return absf(brain.floor_y - _floor) > 1.0 or absf(brain.height - _height) > 0.5 or brain.get_character() != _character \
			or absf(brain.left_x - _edges.x) > 1.0 or absf(brain.right_x - _edges.y) > 1.0 \
			or absf(brain.top_y - _edges.z) > 1.0 or _window_grown()


# True if the buddy's window has grown since it planned where to fish (a hat put on, or a wider one)
# and now wants its pond further away than it is: the pond would lie nearer the window than
# pond_gap keeps it, or under the window, where the rod and the line are cut off at the window's
# edge (see FishingView.pond_frame). (Half a pixel's grace.)
func _window_grown() -> bool:
	return (pond_gap(brain, _inside) - _gap) * brain.height > 0.5


func _set_up() -> bool:
	# A buddy with something in its hands puts it away first, with its fish_stow clip (once that
	# can be shown: till then it carries on as it was; see _idle_come_round). Said before it takes
	# up fishing, so that its idle clip runs on rather than start again.
	var stows := brain.get_character() != null and brain.get_character().has_clip(MateBrain.FISH_STOW_CLIP) \
			and not brain.prop_away
	if stows:
		brain.fish_step = "idle"
	if not brain.fish(side):
		brain.fish_step = ""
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
	_stow_from = -1.0
	happened.emit("fish", "")
	return true


func _update_setting_up() -> void:
	grown = Ease.out_back(clampf(_t / SET_UP_SECONDS, 0.0, 1.0))
	if brain.fish_step == "idle" and (_clip_ready(MateBrain.FISH_STOW_CLIP) or _t >= READY_WAIT) and _idle_come_round():
		brain.fish_step = "stow"
		_stow_from = _t
	elif brain.fish_step == "stow" and _t - _stow_from >= _character.clip_seconds(MateBrain.FISH_STOW_CLIP):
		brain.fish_step = ""
		brain.prop_away = true
	float_at = hang_point()
	if _t >= SET_UP_SECONDS and brain.fish_step == "" and (_clip_ready() or _t >= READY_WAIT):
		grown = 1.0
		_cast()


# True when its idle clip is at its first frame (where fish_stow starts), or will not come round to
# it for more than ROUND_WAIT: it puts its thing away now. Till then it carries on with its idle.
func _idle_come_round() -> bool:
	var length := _character.clip_seconds("idle") if _character != null else 0.0
	if brain.clip() != "idle" or length <= 0.0:
		return true
	var into := fposmod(brain.clip_time, length)
	return into < ROUND_SLACK or length - into > ROUND_WAIT


func _cast() -> void:
	brain.show_fish_clip()  # (it casts from its rod's tip, at the grip of the clip it fishes in)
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
		_set_phase(Phase.FETCHING)
		brain.reeling = false
		_set_off = false
		_with_catch = false
		_retries = 0


func _let_go(at: Vector2) -> void:
	var h := brain.height
	var kind: FishingCatch.Kind = FishingCatch.Kind.COIN if hooked == FishingCatch.Kind.COIN else FishingCatch.Kind.BOOT
	hooked = -1
	taut = false
	cast_out = false
	# Flicked onto the bank, between the pond and the buddy (now and then as far as the buddy).
	var speed := Vector2(-side * _rng.randf_range(0.3, 1.0) * h, -1.3 * h)
	var caught := FishingCatch.make(kind, at, speed, h, brain, _rng)
	_caught = caught
	if brain.get_character() != null and brain.get_character().has_clip(MateBrain.FISH_WALK_CLIP):
		brain.get_character().prepare(MateBrain.FISH_WALK_CLIP)  # (to go and get it in)
	catches += 1
	landed.emit(caught)
	happened.emit("catch", "coin" if kind == FishingCatch.Kind.COIN else "boot")


## Cheering (a coin) or shaking its head (a boot): with its catch in its hands, which then
## vanishes, and back it goes to its spot; or, if it did not get it, at the pond, rod in hand.
func _update_cheering() -> void:
	if _with_catch:
		if carrying != null:
			_hold(held_at())
			if _t >= HOLD_SECONDS and carrying.picked < 0.0:
				carrying.vanish()
		if _t >= HOLD_SECONDS + FishingCatch.PICKED_SECONDS:
			carrying = null
			_with_catch = false
			_return()
		return
	rod_angle = lerpf(70.0, 80.0, Ease.in_out(clampf(_t / 0.6, 0.0, 1.0)))
	rod_bend = 0.0
	brain.reeling = false
	float_at = hang_point()
	if _t >= CHEER_SECONDS:
		_cast()


# A coin makes it cheer; an old boot, shake its head.
func _react() -> void:
	if _kind == FishingCatch.Kind.COIN:
		brain.cheer()
	else:
		brain.shrug()


## Fetching its catch: it watches it come to rest (for SETTLE_WAIT at most), then puts its rod down
## and walks over to it, going after it should it be knocked about, until it is near enough to pick
## it up. It gives up on one that has gone, has been picked up, or is out of its reach.
func _update_fetching() -> void:
	var c := _caught
	if not _fetchable(c):
		_give_up()
		return
	var h := brain.height
	if c.pos.distance_to(_still_at) > STILL_ROOM * h:
		_still_at = c.pos
		_still_from = _clock
	var still := _clock - _still_from >= STILL_SECONDS
	if not _set_off:
		if c.moving() and not still and _t < SETTLE_WAIT:
			rod_angle = lerpf(rod_angle, 75.0, 0.1)  # (watching it, rod still in hand)
			rod_bend = 0.0
			float_at = hang_point()
			return
		_set_off = true
		_retries = 0
		_blocked_at = -1.0
		_going_to = NAN
		_t = 0.0
	# It goes up to it, as near as it can without knocking it: picks it up from there, or from
	# where it stands if it is near enough already.
	var way := 1 if c.pos.x >= brain.foot_x else -1
	var near_edge := c.pos.x
	for p in c.corners_now():
		near_edge = minf(near_edge, p.x) if way > 0 else maxf(near_edge, p.x)
	var half := MateCrowd.half_width(brain)
	var stand := clampf(near_edge - way * (half + 0.03 * h), brain.left_x, brain.right_x)
	# Not into its pond: it goes as far as the bank, and picks it up from there if it can reach.
	var bank := (pond.position.x - half) if side > 0 else (pond.end.x + half)
	var off_bank := (stand - bank) * side > 0.0
	if off_bank:
		stand = bank
	var there := absf(brain.foot_x - stand) <= 0.05 * h
	var in_reach := _within_reach(c)
	# (Come to rest low down, on the floor or near it: not flying past, nor at the top of a bounce;
	# or staying put within its reach, wherever that is.)
	var lying := (c.asleep and c.pos.y >= brain.foot_y - 0.6 * h) or (still and in_reach)
	if lying and ((there and (in_reach or not off_bank)) or (brain.state != MateBrain.State.WALK and in_reach)):
		_pick_up(c, way)
		return
	if (there and off_bank and lying) or _t >= FETCH_SECONDS:
		_give_up()  # (out on its pond or beyond it, or too long)
		return
	if there:
		if brain.state == MateBrain.State.WALK:
			brain.fish(way)  # (there before it: it waits for it to come down, facing it)
		return
	var heading := 0 if absf(stand - brain.foot_x) < 1.0 else (1 if stand > brain.foot_x else -1)
	if brain.state == MateBrain.State.WALK and brain.walking_direction() == heading and heading != 0:
		_blocked_at = -1.0
		if absf(stand - _going_to) > 0.15 * h:
			_going_to = stand
			brain.walk_to(stand)  # (it has been knocked along meanwhile: after it)
		return
	# Not on its way there: just setting off, or its walk cut short (another mate in its way, say).
	var first := is_nan(_going_to)
	_going_to = stand
	if not _walk_on(stand, first):
		_give_up()


# Sets it off for [param x]: at once if [param first]. Otherwise its walk there was cut short
# (turned back by another mate in its way, say): it stands a moment first, facing that way, and
# sets off again, at most [constant MOST_RETRIES] times (as often as it takes if [param patient]).
# False once it has tried that often.
func _walk_on(x: float, first: bool = false, patient: bool = false) -> bool:
	if not first:
		if brain.state != MateBrain.State.WALK and brain.state != MateBrain.State.IDLE \
				and brain.state != MateBrain.State.FISH:
			return true  # (hopping at a click, say: it goes on once that is over)
		if _blocked_at < 0.0:
			_blocked_at = _t
			brain.fish(1 if x > brain.foot_x else -1)  # (it stops, facing where it was going)
			return true
		if _t - _blocked_at < RETRY_PAUSE:
			return true
		if _retries >= MOST_RETRIES and not patient:
			return false
		_retries += 1
	_blocked_at = -1.0
	brain.walk_to(x)
	return true


# True while [param c] is there to fetch: not gone, not picked up, not fading, lying on the buddy's
# floor and on its screen, and not too far from where it fishes.
func _fetchable(c: FishingCatch) -> bool:
	return c != null and not c.gone() and c.picked < 0.0 and c.fading < 0.0 and not c.carried \
			and absf(c.floor_y - brain.floor_y) <= 1.0 and c.pos.x >= brain.left_x and c.pos.x <= brain.right_x \
			and absf(c.pos.x - _stood.x) <= FETCH_FURTHEST * brain.height


# True if [param c] is near enough to pick up from where the buddy stands: in front of it or
# against it, and no higher than its head.
func _within_reach(c: FishingCatch) -> bool:
	var h := brain.height
	return absf(c.pos.x - brain.foot_x) <= MateCrowd.half_width(brain) + c.reach() + 0.1 * h \
			and c.pos.y >= brain.foot_y - 1.3 * h


# It has not got its catch (gone, picked up by the player, or out of its reach): back to its spot,
# or, if it never left it, a cheer or a shake of the head at the pond, and it casts again.
func _give_up() -> void:
	_caught = null
	if _set_off or absf(brain.foot_x - _stood.x) > 0.05 * brain.height:
		_return()
	else:
		_set_phase(Phase.CHEERING)
		_with_catch = false
		_react()


# Near enough: it bends down and lifts its catch into its hands.
func _pick_up(c: FishingCatch, way: int) -> void:
	brain.fish(way)
	_set_phase(Phase.PICKING_UP)
	_caught = null
	carrying = c
	_pick_from = c.pos
	c.carry()


## Picking up its catch: it bends down to it and back up, and the catch rises into its hands.
func _update_picking_up() -> void:
	var u := clampf(_t / PICK_SECONDS, 0.0, 1.0)
	brain.stoop = sin(PI * u)
	if carrying != null and carrying.picked < 0.0:
		_hold(_pick_from.lerp(held_at(), Ease.in_out(clampf((u - 0.25) / 0.75, 0.0, 1.0))))
		# (A boot lying on its side turns upright as it is lifted: never through the floor.)
		var lowest := -INF
		for corner in carrying.corners_now():
			lowest = maxf(lowest, corner.y)
		if lowest > carrying.floor_y:
			carrying.pos.y -= lowest - carrying.floor_y
	if _t >= PICK_SECONDS:
		brain.stoop = 0.0
		_set_phase(Phase.CHEERING)
		_with_catch = true
		_react()


# Puts the catch it carries at [param at].
func _hold(at: Vector2) -> void:
	if carrying != null and carrying.picked < 0.0:
		carrying.hold_at(at)


## Where the buddy's hands are now, in the mates' units: where it holds its rod, for a buddy that
## says (see [method CharacterBase.grip]); otherwise in front of it, a little under half its height
## up.
func hands() -> Vector2:
	var b := brain
	var character := b.get_character()
	var feet := Vector2(b.foot_x, b.foot_y)
	if character != null and character.grip(FishingRod.frame_of(b, b.height)).is_finite():
		return FishingRod.pose(b, character, feet, b.height, FishingRod.HOLD_ANGLE, 0.0).grip
	return feet + Vector2(b.facing * 0.3, -(b.body.y + 0.45)) * b.height


## Where it holds its catch: hanging from its hands ([method hands]), a boot by its top and a coin by
## its edge, so that it hides the buddy's face no more than its hands do.
func held_at() -> Vector2:
	var at := hands()
	if carrying != null:
		at.y += (0.4 if carrying.kind == FishingCatch.Kind.BOOT else 0.35) * carrying.size
	return at


# Back to its spot.
func _return() -> void:
	_set_phase(Phase.RETURNING)
	_retries = 0
	_blocked_at = -1.0
	_going_to = _stood.x
	if absf(brain.foot_x - _stood.x) > maxf(2.0, 0.05 * brain.height) and not _standing_in_way(_stood.x):
		brain.walk_to(_stood.x)


## On its way back to its spot: there it faces the pond again and takes up its rod. Another mate
## standing in its way (asleep there, say), it waits, facing its spot, for it to go; one that walks
## into it turns it back a moment (see _walk_on). It packs up if it cannot get back within
## [constant FETCH_SECONDS].
func _update_returning() -> void:
	var heading := 0 if absf(_stood.x - brain.foot_x) < 1.0 else (1 if _stood.x > brain.foot_x else -1)
	if brain.state == MateBrain.State.WALK and brain.walking_direction() == heading and heading != 0:
		_blocked_at = -1.0
		return
	if absf(brain.foot_x - _stood.x) <= maxf(2.0, 0.08 * brain.height):
		# (Near enough: as near as it may be nudged while it fishes; see _taken_away.)
		brain.fish(side)
		_set_phase(Phase.TAKING_UP)
		rod_angle = 80.0
		rod_bend = 0.0
		float_at = hang_point()
		return
	if _t >= FETCH_SECONDS:
		stop()
		return
	if _standing_in_way(_stood.x):
		# (Asleep there, say: it waits, facing its spot, rather than walking into it again and again.)
		if brain.state == MateBrain.State.WALK:
			brain.fish(heading)
		return
	if not _walk_on(_stood.x, false, true):
		stop()


# True when another mate stands still between [member brain] and [param x], where the buddy would
# walk into it (going by [member _others], the mates [method update] was last given).
func _standing_in_way(x: float) -> bool:
	if not brain.bumps_into_others():
		return false  # (it walks through them: see MateCrowd)
	# (The floor it would cover: from its front now to its front at x.)
	var half := MateCrowd.half_width(brain)
	var from := x - half if x < brain.foot_x else brain.foot_x + half
	var to := brain.foot_x - half if x < brain.foot_x else x + half
	for other: Variant in _others:
		if not other is MateBrain or other == brain:
			continue
		var mate := other as MateBrain
		if mate.state == MateBrain.State.WALK or mate.state == MateBrain.State.FALL \
				or mate.state == MateBrain.State.DRAG or not mate.bumps_into_others() \
				or not MateCrowd.same_place(brain, mate) or MateCrowd.playing_together(brain, mate) \
				or absf(mate.foot_y - brain.foot_y) > 2.0:
			continue
		var w := MateCrowd.half_width(mate)
		if mate.foot_x + w > from and mate.foot_x - w < to:
			return true
	return false


## Back at its spot it takes up its rod; then it casts again.
func _update_taking_up() -> void:
	rod_angle = 80.0
	rod_bend = 0.0
	float_at = hang_point()
	if _t >= TAKE_UP_SECONDS:
		_cast()


## Putting the rod away: the float is wound in and the pond dries up, then the buddy is itself again.
func _update_packing_up() -> void:
	var u := clampf(_t / PACK_SECONDS, 0.0, 1.0)
	grown = _dry_from * (1.0 - Ease.in_cubic(u))
	rod_angle = lerpf(rod_angle, 85.0, 0.2)
	brain.stoop = _stoop_from * (1.0 - Ease.in_out(clampf(_t / STRAIGHTEN_SECONDS, 0.0, 1.0)))
	if holding():
		float_at = hang_point()
	var done := _t >= PACK_SECONDS
	if brain.get_character() != _character:
		# Changed into another buddy meanwhile: that one has nothing put away, and stands as itself.
		_unstow = false
		brain.prop_away = false
		brain.fish_step = "stand"
	if _unstow and _t >= _stow_left and _unstow_from < 0.0:
		if brain.fish_step == "stow":
			brain.fish_step = ""  # (put away now: so it stands till its fish_unstow can be shown)
			brain.prop_away = true
		# Taking out what it put away, once its clip can be shown.
		if _clip_ready(MateBrain.FISH_UNSTOW_CLIP) or _t >= _stow_left + READY_WAIT:
			_unstow_from = _t
			brain.fish_step = "unstow"
			brain.prop_away = false
	if _unstow:
		done = done and _unstow_from >= 0.0 and _t - _unstow_from >= _character.clip_seconds(MateBrain.FISH_UNSTOW_CLIP)
	if done:
		_finish()


func _finish() -> void:
	ripples.clear()
	drops.clear()
	grown = 0.0
	carrying = null
	_caught = null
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
		# (Players in a game, and a buddy on its way to fish further along, go past: see MateCrowd.
		# One fetching its catch does not.)
		if way == 0 or (mate.playing and not mate.fishing_trip) or absf(mate.foot_y - _stood.y) > 2.0:
			continue
		var x := mate.foot_x
		if x >= pond.position.x and x <= pond.end.x:
			continue
		var front := x + way * MateCrowd.half_width(mate)
		if front >= pond.position.x and front <= pond.end.x:
			mate.walk_blocked(way)
