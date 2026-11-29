class_name HideAndSeek
## A game of hide and seek among 3 to 6 bushes on the floor. It knows nothing about windows or
## drawing: it moves the mates' brains, keeps the bushes and says what the prompt shows. The app
## calls [method update] every frame while a game is on, and [HideAndSeekView] draws it.
##
## [b]Against the player[/b] ([constant Mode.PLAYER]). Bushes spring up along the floor and the
## buddy runs behind one of them, in plain view. Then, a few times, every bush rustles at once,
## and under cover of that the buddy may sneak along to another bush. The player keeps track and
## clicks the bush they think it is behind. A wrong bush only rustles (after a few, the right one
## gives a little rustle now and then, as a hint); the right one and the buddy pops out beside it
## and celebrates. A new round starts a moment later. A player who leaves the game alone for
## [constant GIVE_UP_SECONDS] gets the buddy back on its own, and the bushes go.
##
## [b]Two mates[/b] ([constant Mode.MATES]). One mate counts, sitting down, while the other runs
## off and hides behind a bush. Then the seeker walks from bush to bush, rustling each one, until
## it finds the hider. Both celebrate, and they swap roles for the next round.
##
## The game goes on until [method stop] (the mate's menu, or the game switched off on the Settings
## page), or until a mate taking part is taken away, hidden for a full-screen game, moved to
## another screen, or the room it is in changes size.
##
## [b]The bushes are in front.[/b] Every mate that walks past a bush goes behind it, whoever it is,
## so the look never depends on which window the system puts on top (see [HideAndSeekView]). A mate
## found, or one looking behind a bush, stands beside the bush rather than in front of it.
##
## [b]Where things are.[/b] Like [MateBrain], in the units the mates' stages use: screen pixels
## on the desktop, the room's own units inside a room. Bushes stand on the hider's floor
## ([member floor_y]); [member Bush.x] is the middle of a bush.
##
## [b]Taking part.[/b] A brain in the game has [member MateBrain.playing] set: it makes no plans
## of its own (no wandering, meeting up or joining a party), and the game walks it about. Two mates
## in a game pass each other rather than bumping ([method MateCrowd.playing_together]). Clicks,
## double-clicks, dragging and the menu still work on a mate that can be seen. A mate that is
## carried off or set dancing in the middle of a walk sets off again once it is back on its feet.
## A mate behind a bush cannot be petted or fed (the hearts would give it away), and a click there
## is a click on the bush.

enum Mode { PLAYER, MATES }
## Where the round has got to.
## [br][constant Phase.HIDING]: the hider is on its way to a bush (the seeker counts, with mates).
## [br][constant Phase.SNEAKING]: every bush rustles now and then; the hider may change bush.
## [br][constant Phase.SEEKING]: the player clicks bushes, or the seeker walks round them.
## [br][constant Phase.FOUND]: found; a celebration, then the next round.
## [br][constant Phase.OVER]: the game has finished (see [method stop]).
enum Phase { HIDING, SNEAKING, SEEKING, FOUND, OVER }

## The fewest and the most bushes.
const FEWEST := 3
const MOST := 6
## How tall a bush is, at most and at least, in the hider's heights.
const TALLEST := 1.05
const SHORTEST := 0.85
## A bush is at least this much wider than the widest mate in the game...
const WIDER_THAN_MATE := 1.15
## ...unless the floor is too narrow for three such bushes (a phone): then at least this wide, in
## the widest mate's widths. (A mate behind a bush is not drawn, so it hides all the same.)
const TIGHT_SHARE := 0.6
## How much of its height a bush stands below the floor line, so the feet behind it are covered.
const SINK := 0.06
## The space kept between two bushes, at the least, in bush widths.
const GAP := 0.25
## How fast the mates walk in the game, in their usual walking speeds: they hurry to hide.
const HURRY := 1.9
## How long one rustle of a bush lasts (seconds).
const RUSTLE_SECONDS := 0.6
## How many times every bush rustles at once while the buddy sneaks about (at least, at most).
const SNEAKS := Vector2i(2, 4)
## The pause after each rustle of every bush, while sneaking (seconds).
const SNEAK_PAUSE := 0.7
## How likely the buddy is to change bush at each rustle.
const SNEAK_CHANCE := 0.7
## How long the celebration lasts before the next round (seconds).
const FOUND_SECONDS := 4.5
## How long the seeker counts, with eyes shut (seconds).
const COUNT_SECONDS := 4.0
## How long the seeker stops at each bush to look behind it (seconds).
const LOOK_SECONDS := 0.9
## A player who has not clicked a bush for this long is taken to have stopped playing (seconds).
const GIVE_UP_SECONDS := 90.0
## After this many wrong bushes, the buddy's bush gives a little rustle now and then, as a hint.
const HINT_AFTER := 3
const HINT_EVERY := 4.0
## How many looks there are of a bush (the pictures art/bushes/bush_1.webp and on).
const LOOKS := 3
## How wide each look of a bush is, for its height (the pictures' own shapes).
const LOOK_ASPECT: Array[float] = [1.52, 1.15, 0.79]

## Something the players should see changed: the bushes, their places, or the prompt.
signal changed
## The game has finished; the bushes can go.
signal finished
## Something worth counting happened, for achievements: "found" (the player found the buddy;
## [param detail] is how many bushes it took), "mates_found" (one mate found the other).
signal happened(what: String, detail: int)


## One bush on the floor.
class Bush:
	## The middle of the bush, and its size, in the mates' units (see [HideAndSeek]).
	var x := 0.0
	var width := 1.0
	var height := 1.0
	## Which picture it is (0 to [constant LOOKS] - 1), and whether it is mirrored.
	var look := 0
	var flip := false
	## Seconds of rustling left (0 when still), and how long it has been growing in (it springs
	## up when the game starts: see [method grown]).
	var rustle := 0.0
	var age := 0.0

	## The rectangle the bush is drawn in, standing on [param floor_y].
	func rect(floor_y: float) -> Rect2:
		var bottom := floor_y + HideAndSeek.SINK * height
		return Rect2(x - width / 2.0, bottom - height, width, height)

	## How far grown in it is, 0 to 1 (it springs up over a third of a second).
	func grown() -> float:
		return Ease.clamp01(age / 0.35)

	## True while it moves (growing in or rustling), and must be drawn again every frame.
	func moving() -> bool:
		return rustle > 0.0 or age < 0.35


var mode: Mode = Mode.PLAYER
var phase: Phase = Phase.HIDING
## The bushes, from left to right.
var bushes: Array[Bush] = []
## The floor the bushes stand on.
var floor_y := 0.0
## The mate who hides, and the one who seeks (null when the player seeks).
var hider: MateBrain
var seeker: MateBrain
## The bush the hider is behind, or -1 while it is not behind one yet.
var hidden_in := -1
## The bush the hider is making for (it is behind it once it gets there).
var heading_to := -1
## The bushes clicked (or looked behind) so far this round.
var tries := 0
## Rounds finished so far.
var rounds := 0
## The prompt to show: a label key ([Labels]) and what fills it in. Empty for none.
var prompt_key := ""
var prompt_args := {}
## Bumped every time [signal changed] is emitted, so views can tell they are out of date.
var serial := 0

var _rng: RandomNumberGenerator
var _phase_time := 0.0
var _sneaks_left := 0
var _sneak_wait := 0.0
var _idle_time := 0.0
var _hint_in := 0.0
# How long the round has gone on, for the seeker's counting.
var _round_time := 0.0
# The bushes the seeker has still to look behind, nearest first, and whether it is looking now.
var _to_search: Array[int] = []
var _looking := 0.0
# The world the game was set up in, to notice when it changes (see _world_moved).
var _left := 0.0
var _right := 0.0
var _top := 0.0


## Sets up a game in [param game_mode], with [param hiding] hiding and [param seeking] seeking
## ([constant Mode.MATES] only). Places the bushes along [param hiding]'s floor and starts the
## first round. Check [method fits] first: with too little floor for [constant FEWEST] bushes the
## game is over before it starts.
func _init(game_mode: Mode, hiding: MateBrain, seeking: MateBrain = null, rng: RandomNumberGenerator = null) -> void:
	mode = game_mode
	hider = hiding
	seeker = seeking if game_mode == Mode.MATES else null
	_rng = rng
	if _rng == null:
		_rng = RandomNumberGenerator.new()
		_rng.randomize()
	_left = hider.left_x
	_right = hider.right_x
	_top = hider.top_y
	floor_y = hider.floor_y
	_place_bushes()
	if bushes.size() < FEWEST:
		phase = Phase.OVER
		return
	for brain in _players():
		brain.playing = true
	_start_round()


## The feature ([Features]) that has the game in [param game_mode]: "hide_and_seek", or
## "hide_and_seek_mates" for two mates.
static func feature(game_mode: Mode) -> String:
	return "hide_and_seek_mates" if game_mode == Mode.MATES else "hide_and_seek"


## True if the game in [param game_mode] may be played: the build has it, and the player has not
## switched it off in [param settings] (see [method Features.on]). This is the one place that asks:
## the mate's menu offers only the games switched on here, and the app starts no other.
static func switched_on(game_mode: Mode, settings: AppSettings = null) -> bool:
	return Features.on(feature(game_mode), settings)


## True when there is floor enough for a game with [param hiding] (and [param seeking]): room for
## at least [constant FEWEST] bushes side by side.
static func fits(hiding: MateBrain, seeking: MateBrain = null) -> bool:
	return most_bushes(hiding, seeking) >= FEWEST


## How many bushes fit along [param hiding]'s floor, at most [constant MOST]: the first stands
## as far left as a mate can go, the last as far right, and the rest evenly between, each wide
## enough to hide the widest mate in the game, with [constant GAP] between them.
static func most_bushes(hiding: MateBrain, seeking: MateBrain = null) -> int:
	return _fit(hiding, seeking, _narrowest_bush(hiding, seeking, _tight(hiding, seeking)))


## How many bushes [param narrowest] wide fit along [param hiding]'s floor (at most [constant MOST]).
static func _fit(hiding: MateBrain, seeking: MateBrain, narrowest: float) -> int:
	var span := hiding.max_x() - hiding.min_x()
	return mini(MOST, 1 + floori(span / (narrowest * (1.0 + GAP))))


## True when the floor is too narrow for three bushes wider than the mates (see [constant TIGHT_SHARE]).
static func _tight(hiding: MateBrain, seeking: MateBrain) -> bool:
	return _fit(hiding, seeking, _narrowest_bush(hiding, seeking, false)) < FEWEST


## True while the game is on.
func running() -> bool:
	return phase != Phase.OVER


## True while anything in the game moves on its own, so the app draws often enough to show it.
func lively() -> bool:
	if phase == Phase.OVER:
		return false
	if phase == Phase.HIDING or phase == Phase.SNEAKING or phase == Phase.FOUND:
		return true
	for bush in bushes:
		if bush.moving():
			return true
	return mode == Mode.MATES


## The mates taking part.
func _players() -> Array[MateBrain]:
	var list: Array[MateBrain] = []
	if hider != null:
		list.append(hider)
	if seeker != null:
		list.append(seeker)
	return list


## True if [param brain] is taking part.
func has_player(brain: MateBrain) -> bool:
	return brain != null and (brain == hider or brain == seeker)


## Ends the game: the hider comes out from wherever it is, the mates go back to doing as they
## please, and [signal finished] tells the view to tidy the bushes away.
func stop() -> void:
	if phase == Phase.OVER:
		return
	if hider != null and hider.hidden:
		_come_out(false)
	for brain in _players():
		brain.playing = false
		brain.walk_speed = 1.0
		brain.eyes_shut = false
	phase = Phase.OVER
	_say("")
	finished.emit()


## Moves the game on by [param dt] seconds.
func update(dt: float) -> void:
	if phase == Phase.OVER:
		return
	if _world_moved():
		stop()
		return
	_phase_time += dt
	_round_time += dt
	for bush in bushes:
		bush.age += dt
		if bush.rustle > 0.0:
			bush.rustle = maxf(0.0, bush.rustle - dt)
	match phase:
		Phase.HIDING:
			_update_hiding()
		Phase.SNEAKING:
			_update_sneaking(dt)
		Phase.SEEKING:
			if mode == Mode.PLAYER:
				_update_player_seeking(dt)
			else:
				_update_mate_seeking(dt)
		Phase.FOUND:
			if _phase_time >= FOUND_SECONDS:
				_next_round()


## The player clicked bush [param index]. It rustles; while the player is seeking, the right
## bush ends the round. Returns true if that found the buddy.
func click_bush(index: int) -> bool:
	if phase == Phase.OVER or index < 0 or index >= bushes.size():
		return false
	rustle(index)
	_idle_time = 0.0
	if mode != Mode.PLAYER or phase != Phase.SEEKING:
		return false
	tries += 1
	if index == hidden_in:
		_found()
		happened.emit("found", tries)
		return true
	_say("seek.not_here", {"name": _name(hider)})
	return false


## The bush at [param point] (in the mates' units), or -1. Where two overlap, the one in front
## (drawn later: the one to the right) wins.
func bush_at(point: Vector2) -> int:
	for i in range(bushes.size() - 1, -1, -1):
		if hit(i, point):
			return i
	return -1


## True if [param point] is on bush [param index]: inside the dome its blades make, which is a
## little narrower than its picture at the top.
func hit(index: int, point: Vector2) -> bool:
	var r := bushes[index].rect(floor_y)
	if not r.has_point(point):
		return false
	# A half ellipse standing on the bottom edge, as tall as the bush and nearly as wide.
	var cx := r.position.x + r.size.x / 2.0
	var dx := (point.x - cx) / (0.48 * r.size.x)
	var dy := (r.end.y - point.y) / r.size.y
	return dx * dx + dy * dy <= 1.0


## Starts bush [param index] rustling.
func rustle(index: int) -> void:
	if index < 0 or index >= bushes.size():
		return
	bushes[index].rustle = RUSTLE_SECONDS
	_changed()


# ---- Setting up ----------------------------------------------------------------------

## The narrowest a bush may be: a little wider than the widest mate in the game, or on a
## [param tight] floor a little narrower.
static func _narrowest_bush(hiding: MateBrain, seeking: MateBrain, tight: bool) -> float:
	var widest := MateCrowd.half_width(hiding) * 2.0
	if seeking != null:
		widest = maxf(widest, MateCrowd.half_width(seeking) * 2.0)
	return widest * (TIGHT_SHARE if tight else WIDER_THAN_MATE)


## Puts the bushes along the floor: between 3 and 6 of them (as many as fit, at the most), picked
## at random. The first stands as far left as a mate can go, the last as far right, and the rest
## evenly between, give or take a little. Each looks different from its neighbour, some are
## mirrored, and they are not all the same height. On a narrow floor (a phone) they are smaller.
func _place_bushes() -> void:
	bushes.clear()
	var fit := most_bushes(hider, seeker)
	if fit < FEWEST:
		return
	var count := _rng.randi_range(FEWEST, fit)
	var lo := hider.min_x()
	var hi := hider.max_x()
	var narrowest := _narrowest_bush(hider, seeker, _tight(hider, seeker))
	var spacing := (hi - lo) / (count - 1)
	var last_look := -1
	for i in range(count):
		var bush := Bush.new()
		bush.look = _rng.randi_range(0, LOOKS - 1)
		if bush.look == last_look:
			bush.look = (bush.look + 1 + _rng.randi_range(0, LOOKS - 2)) % LOOKS
		last_look = bush.look
		bush.flip = _rng.randf() < 0.5
		bush.height = lerpf(SHORTEST, TALLEST, _rng.randf()) * hider.height
		bush.width = bush.height * LOOK_ASPECT[bush.look]
		if bush.width < narrowest:
			# Too narrow to hide the mate: the same bush, bigger.
			bush.height *= narrowest / bush.width
			bush.width = narrowest
		var widest := maxf(narrowest, spacing / (1.0 + GAP))
		if bush.width > widest:
			# Too wide for the floor: the same bush, smaller.
			bush.height *= widest / bush.width
			bush.width = widest
		var slack := maxf(0.0, spacing - bush.width * (1.0 + GAP))
		bush.x = clampf(lo + spacing * i + (_rng.randf() - 0.5) * slack, lo, hi)
		# Wholly on the screen, where there is room for that.
		bush.x = clampf(bush.x, minf(hider.left_x + bush.width * 0.5, hi), maxf(hider.right_x - bush.width * 0.5, lo))
		bushes.append(bush)
	_changed()


## True if the place the game was set up in has changed: a mate dropped on another screen, or the
## room turned round.
func _world_moved() -> bool:
	for brain in _players():
		if not is_equal_approx(brain.left_x, _left) or not is_equal_approx(brain.right_x, _right) \
				or not is_equal_approx(brain.top_y, _top):
			return true
	return absf(hider.floor_y - floor_y) > 0.25 * hider.height


# ---- A round ------------------------------------------------------------------------

func _start_round() -> void:
	tries = 0
	_round_time = 0.0
	hidden_in = -1
	_idle_time = 0.0
	_hint_in = HINT_EVERY
	# Any bush but the one it is standing at, or the one the seeker counts at.
	var choices: Array[int] = []
	for i in range(bushes.size()):
		var near_hider := absf(bushes[i].x - hider.foot_x) < bushes[i].width * 0.5
		var near_seeker := seeker != null and absf(bushes[i].x - seeker.foot_x) < bushes[i].width * 0.5 + MateCrowd.half_width(seeker)
		if not near_hider and not near_seeker:
			choices.append(i)
	if choices.is_empty():
		for i in range(bushes.size()):
			choices.append(i)
	heading_to = choices[_rng.randi_range(0, choices.size() - 1)]
	hider.walk_speed = HURRY
	_send(hider, bushes[heading_to].x)
	if mode == Mode.MATES:
		seeker.walk_speed = HURRY
		seeker.count(COUNT_SECONDS + 30.0)
		_say("seek.counting", {"name": _name(seeker), "hider": _name(hider)})
	else:
		_say("seek.hiding", {"name": _name(hider)})
	_set_phase(Phase.HIDING)


func _update_hiding() -> void:
	_keep_counting()
	if hider.hidden:
		return
	if _arrived(hider, bushes[heading_to].x):
		hidden_in = heading_to
		hider.hide_away()
		rustle(hidden_in)
		if mode == Mode.PLAYER:
			_sneaks_left = _rng.randi_range(SNEAKS.x, SNEAKS.y)
			_sneak_wait = 0.4
			_say("seek.watch", {"name": _name(hider)})
			_set_phase(Phase.SNEAKING)
		else:
			# The seeker finishes counting (see _update_mate_seeking), however soon the hider hid.
			_set_phase(Phase.SEEKING)
		return
	_keep_going(hider, bushes[heading_to].x)


func _update_sneaking(dt: float) -> void:
	_sneak_wait -= dt
	if _sneak_wait > 0.0:
		return
	if _sneaks_left <= 0:
		_say("seek.find", {"name": _name(hider)})
		_set_phase(Phase.SEEKING)
		return
	_sneaks_left -= 1
	for i in range(bushes.size()):
		bushes[i].rustle = RUSTLE_SECONDS
	if bushes.size() > 1 and _rng.randf() < SNEAK_CHANCE:
		# To a bush next to it, mostly: easier to follow, and a mate cannot go far in a moment.
		var step := -1 if _rng.randf() < 0.5 else 1
		if hidden_in + step < 0 or hidden_in + step >= bushes.size():
			step = -step
		hidden_in += step
		hider.place(bushes[hidden_in].x, hider.foot_y)
	_sneak_wait = RUSTLE_SECONDS + SNEAK_PAUSE
	_changed()


func _update_player_seeking(dt: float) -> void:
	_idle_time += dt
	if _idle_time >= GIVE_UP_SECONDS:
		# Nobody is playing any more: the buddy comes out by itself, and the game ends.
		stop()
		return
	if tries >= HINT_AFTER:
		_hint_in -= dt
		if _hint_in <= 0.0:
			_hint_in = HINT_EVERY
			rustle(hidden_in)


func _found() -> void:
	_come_out(true)
	rounds += 1
	if mode == Mode.PLAYER:
		_say("seek.found_first" if tries == 1 else "seek.found", {"name": _name(hider), "tries": tries})
	else:
		seeker.cheer()
		_say("seek.mate_found", {"name": _name(seeker), "hider": _name(hider)})
	_set_phase(Phase.FOUND)


## The hider pops out beside its bush (and, with [param happy], celebrates): on the side away
## from the seeker, or with more floor.
func _come_out(happy: bool) -> void:
	var bush := bushes[hidden_in] if hidden_in >= 0 else null
	var x := hider.foot_x
	if bush != null:
		var side := 1.0 if bush.x - hider.min_x() < hider.max_x() - bush.x else -1.0
		if seeker != null:
			side = 1.0 if seeker.foot_x < bush.x else -1.0
		x = clampf(bush.x + side * clear_of(hider, bush), hider.min_x(), hider.max_x())
	hider.come_out(x)
	if happy:
		hider.cheer()
	hidden_in = -1
	_changed()


func _next_round() -> void:
	if mode == Mode.MATES:
		# They swap: the one who found is the one who hides now.
		var was := hider
		hider = seeker
		seeker = was
	_start_round()


# ---- Two mates: the seeker walks round the bushes ----------------------------------------

## The seeker opens its eyes and makes a list of the bushes to look behind: the nearest first,
## then on along the row, then back for the rest.
func _start_search() -> void:
	seeker.eyes_shut = false
	seeker.stand_up()
	_to_search.clear()
	var order: Array[int] = []
	for i in range(bushes.size()):
		order.append(i)
	var from := seeker.foot_x
	order.sort_custom(func(a: int, b: int) -> bool: return absf(bushes[a].x - from) < absf(bushes[b].x - from))
	var first := order[0]
	var step := 1 if _rng.randf() < 0.5 else -1
	if first + step < 0 or first + step >= bushes.size():
		step = -step
	var i := first
	while i >= 0 and i < bushes.size():
		_to_search.append(i)
		i += step
	i = first - step
	while i >= 0 and i < bushes.size():
		_to_search.append(i)
		i -= step
	_looking = 0.0
	_say("seek.coming", {"name": _name(seeker)})


func _update_mate_seeking(dt: float) -> void:
	if _round_time < COUNT_SECONDS:
		_keep_counting()
		return
	if seeker.eyes_shut:
		_start_search()
		return
	if _to_search.is_empty():
		_start_search()  # (it missed: round again)
		return
	var target: int = _to_search[0]
	var spot := _beside(seeker, target)
	if _looking > 0.0:
		_looking -= dt
		if _looking <= 0.0:
			_to_search.pop_front()
			tries += 1
			if target == hidden_in:
				_found()
				happened.emit("mates_found", tries)
		return
	if _arrived(seeker, spot):
		_looking = LOOK_SECONDS
		seeker.face(1 if bushes[target].x >= seeker.foot_x else -1)
		rustle(target)
		return
	_keep_going(seeker, spot)


## Where [param brain] stands to look behind bush [param index]: just beside it, on the side it
## comes from.
func _beside(brain: MateBrain, index: int) -> float:
	var bush := bushes[index]
	var side := -1.0 if brain.foot_x < bush.x else 1.0
	return clampf(bush.x + side * clear_of(brain, bush), brain.min_x(), brain.max_x())


## How far from the middle of [param bush] the feet of [param brain] must be for the mate to
## stand clear of it, beside it.
static func clear_of(brain: MateBrain, bush: Bush) -> float:
	return bush.width * 0.42 + MateCrowd.half_width(brain) * 0.8


# ---- Helpers ---------------------------------------------------------------------------

## While the seeker counts, it sits with its eyes shut: should it be standing (it was poked, or
## had only just landed when the game began), it sits down again.
func _keep_counting() -> void:
	if seeker != null and _round_time < COUNT_SECONDS and seeker.state == MateBrain.State.IDLE:
		seeker.count(COUNT_SECONDS + 30.0)


## Sets [param brain] walking to [param x].
func _send(brain: MateBrain, x: float) -> void:
	brain.walk_to(x)


## Sets [param brain] off towards [param x] again if it has stopped short: it was carried, poked
## out of a walk, or set dancing. Leaves it be while it is busy with that.
func _keep_going(brain: MateBrain, x: float) -> void:
	if brain.state == MateBrain.State.IDLE or brain.state == MateBrain.State.SIT:
		_send(brain, x)


## True once [param brain] is standing at [param x] (as near as it can get).
func _arrived(brain: MateBrain, x: float) -> bool:
	if not brain.on_floor() or brain.state == MateBrain.State.WALK:
		return false
	var reachable := clampf(x, brain.min_x(), brain.max_x())
	return absf(brain.foot_x - reachable) <= 0.05 * brain.height + 1.0


func _set_phase(next: Phase) -> void:
	phase = next
	_phase_time = 0.0
	_changed()


func _say(key: String, args: Dictionary = {}) -> void:
	prompt_key = key
	prompt_args = args
	_changed()


func _changed() -> void:
	serial += 1
	changed.emit()


func _name(brain: MateBrain) -> String:
	var character := brain.get_character()
	return character.display_name if character != null else ""
