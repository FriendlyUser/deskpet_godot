class_name FishingCatch
## Something fished out of a pond ([Fishing]): an old boot or a coin. Once it comes off the hook it
## tumbles onto the floor and lies about for a while, then fades away. It knows nothing about
## windows or drawing ([FishingView] shows it).
##
## [b]Physics.[/b] Each is a solid body with a speed and a spin, falling as the mates do. The boot
## is its outline (a dozen corners round the picture, [constant BOOT_HULL]): wherever a corner
## goes into the floor, a screen edge or a mate, it is pushed back out there, so the boot bounces,
## tips over and comes to rest on a side it can lie on. The coin is a disc that rolls; in the air
## it spins round its upright axis too. They bump into each other, and into the mates: a boot that
## lands on a mate's head bounces off it (and the mate wobbles), and a mate walking into one pushes
## it along. Everything is worked out in [constant STEPS] small steps a frame, so a fast one never
## goes through the floor.
##
## [b]Resting.[/b] Once it has lain still for a moment, on the floor or on another catch asleep
## there, it is asleep: nothing is worked out for it, and nothing is drawn again, until something
## knocks it (a mate, another catch, a click) or the catch under it is knocked away. One asleep
## stays put when another rests against it, as if fixed. After [constant REST_SECONDS] asleep it
## fades out over [constant FADE_SECONDS], and whatever it does, it fades once it is
## [constant LONGEST_SECONDS] old. At most [constant MOST] lie about at once; the oldest goes first.
## Its floor and its screen's edges are those of the mates on its screen now (the floor can move).
##
## [b]Clicks.[/b] A boot clicked is kicked away from where it was clicked; a coin clicked is
## picked up (it rises with a sparkle and fades).
##
## [b]Fetched.[/b] The buddy that caught it comes to get it ([Fishing]): from when it picks it up,
## the catch is [member carried], out of all this, and goes wherever the buddy holds it
## ([method hold_at]), until it vanishes in a sparkle ([method vanish]).
##
## [b]Where things are.[/b] In the mates' units (screen pixels on the desktop, the room's inside a
## room), with y going down; [member pos] is its middle and [member angle] its turn, clockwise on
## the screen, in radians.

enum Kind { BOOT, COIN }

## The boot's outline, from art/fishing/_source/make_fishing.py (which prints it): corners round
## the picture of the boot, in its heights from the middle of the picture, x to the right and y
## down, as the picture is drawn (the toe on the left). Its sole is flat (the picture is seen a
## little from above, so the bottom of its heel is drawn higher than the front of its sole), so a
## boot can stand as it is drawn rather than rock back onto its heel.
const BOOT_HULL := [Vector2(-0.479, 0.226), Vector2(0.006, -0.490), Vector2(0.387, -0.494),
	Vector2(0.483, -0.448), Vector2(0.500, -0.285), Vector2(0.529, 0.293), Vector2(0.429, 0.494),
	Vector2(-0.040, 0.494), Vector2(-0.303, 0.473), Vector2(-0.475, 0.427), Vector2(-0.529, 0.377)]
## The boot picture's width over its height.
const BOOT_ASPECT := 1.071
## Where the boot's weight is, in its heights from the middle of the picture: low, in its thick
## sole, and a little towards the heel. So a boot often comes to rest standing on its sole, as a
## real one does, and otherwise on its front or its back, never on its top. [member pos] is this
## point.
const BOOT_WEIGHT := Vector2(0.06, 0.16)
## How big each is, in the heights of the buddy that caught it: the boot picture's height, and
## the coin's width.
const BOOT_SIZE := 0.34
const COIN_SIZE := 0.2
## How much of its speed into a surface each keeps, bouncing back (0 to 1), and how much it grips.
const BOUNCE := [0.3, 0.42]
const GRIP := [0.65, 0.5]
## A coin is lighter than a boot (a boot is 1).
const COIN_MASS := 0.35
## How fast a coin spins round its upright axis in the air, in turns a second.
const COIN_SPIN := 2.2
## Steps of the physics in each frame.
const STEPS := 4
## Asleep once it has hardly moved for this long (seconds): no further than STILL_DISTANCE of its
## heights, nor (a boot) turned more than STILL_TURN radians. (A coin rolling on the spot, pressed
## against something, has not moved.)
const SETTLE_SECONDS := 0.35
const STILL_DISTANCE := 0.04
const STILL_TURN := 0.1
## Another catch knocking into one asleep wakes it if it comes this fast (heights a second), over
## and above what gravity adds in a frame (one resting on it presses on it that hard all the time).
const WAKE_SPEED := 1.0
## How long it lies about once asleep, and how long it takes to fade (seconds).
const REST_SECONDS := 45.0
const FADE_SECONDS := 1.5
## However it lies, a catch fades once it is this old (seconds): one kept moving between others and
## a mate would otherwise never go.
const LONGEST_SECONDS := REST_SECONDS + 20.0
## Nothing bounces back from a knock slower than this (heights a second): a rebound that slow would
## rise less than a pixel, and a catch kept bouncing like that would never settle.
const SLOW_BOUNCE := 0.5
## The fastest a mate can send a catch, in heights a second (a click kicks a boot at under 5): a
## catch sent faster could go right through the thinnest mate between two frames at 30 a second.
const FASTEST := 6.0
## A coin picked up rises and fades over this long (seconds).
const PICKED_SECONDS := 0.7
## The most that lie about at once.
const MOST := 8
## Gravity, as for the mates, in heights per second squared.
const GRAVITY := MateBrain.GRAVITY_ACCEL
## A knock this fast (in heights a second) makes a mate wobble.
const KNOCK_SPEED := 1.6
## How much of a mate (from its feet, in its heights) a catch can bump into.
const MATE_TALL := 0.9

var kind: Kind = Kind.BOOT
## The boot picture's height, or the coin's width, in the mates' units.
var size := 50.0
## The height of the buddy that caught it (its speeds and gravity go by that).
var height := 150.0
## Its middle (for a boot, where its weight is: see [constant BOOT_WEIGHT]).
var pos := Vector2.ZERO
var vel := Vector2.ZERO
var angle := 0.0
## Its turning speed, in radians a second (clockwise on the screen).
var spin := 0.0
## A coin: how far round its upright axis it has turned (radians), and how fast it turns.
var turn := 0.0
var turn_speed := 0.0
## A boot drawn the other way round (its toe on the right).
var flip := false
## The floor, the screen's edges and its top, in the mates' units (from the buddy that caught it).
var floor_y := 1080.0
var left_x := 0.0
var right_x := 1920.0
var top_y := 0.0
## True while it lies still: nothing is worked out for it until it is knocked.
var asleep := false
## True while a buddy has it in its hands ([method carry]): nothing is worked out for it, it takes
## no clicks, and it goes where it is held ([method hold_at]).
var carried := false
## Seconds asleep; seconds since it came off the hook.
var rested := 0.0
var age := 0.0
## Picked up (a coin), or vanishing from a buddy's hands, or fading out: seconds since that began
## (-1 while not).
var picked := -1.0
var fading := -1.0
## Changes whenever it would be drawn differently.
var serial := 0

var _still := 0.0          # seconds it has hardly moved, and where it was (and how it was turned)
var _still_at := Vector3.ZERO  # when that began: x, y, angle (and for a coin, its turn, below)
var _still_turn := 0.0
var _unheld := 1.0          # seconds since it was last held up (see _advance), and by what (null:
var _held_by: FishingCatch  # the floor)
var _on_floor := false
var _on_wall := false        # against the screen's left or right edge, or within a pixel of it (in the last sub-step)
var _on_catch: FishingCatch  # one asleep it rests on, this frame (found as the catches meet)
var _resting_on: FishingCatch  # the one it fell asleep on (it wakes if that one is knocked away)
var _leaning: MateBrain     # a still mate it leant on this frame, and the one it fell asleep leaning
var _leant_on: MateBrain    # on, and where that one stood then (it wakes if that mate moves)
var _leant_at := Vector2.ZERO
var _beside := false        # against a still mate's side this frame (wedged there, it is held up)
var _held_ago := 0.0        # carried: seconds since it was last held
var _rises := true          # picked up, it rises as it vanishes (not one let go of by its buddy)


## A boot or a coin ([param what]), [param buddy_height] being the height of the buddy that caught
## it, at [param at] going at [param speed], kept inside [param brain]'s floor and screen edges.
static func make(what: Kind, at: Vector2, speed: Vector2, buddy_height: float, brain: MateBrain,
		rng: RandomNumberGenerator = null) -> FishingCatch:
	var c := FishingCatch.new()
	c.kind = what
	c.height = maxf(buddy_height, 1.0)
	c.size = (BOOT_SIZE if what == Kind.BOOT else COIN_SIZE) * c.height
	c.pos = at
	c.vel = speed
	c.floor_y = brain.floor_y
	c.left_x = brain.left_x
	c.right_x = brain.right_x
	c.top_y = brain.top_y
	var r := rng if rng != null else RandomNumberGenerator.new()
	if rng == null:
		r.randomize()
	if what == Kind.BOOT:
		c.flip = r.randf() < 0.5
		c.angle = r.randf_range(-0.6, 0.6)
		c.spin = r.randf_range(2.0, 5.0) * (1.0 if r.randf() < 0.5 else -1.0)
	else:
		c.turn_speed = COIN_SPIN * TAU * (1.0 if r.randf() < 0.5 else -1.0)
	return c


## True once it has faded away (or been picked up), and can be forgotten.
func gone() -> bool:
	return (fading >= FADE_SECONDS) or (picked >= PICKED_SECONDS)


## How visible it is now, from 1 down to 0 as it fades or is picked up.
func alpha() -> float:
	if picked >= 0.0:
		return 1.0 - clampf(picked / PICKED_SECONDS, 0.0, 1.0)
	if fading >= 0.0:
		return 1.0 - clampf(fading / FADE_SECONDS, 0.0, 1.0)
	return 1.0


## True while it moves (or fades): drawn again every frame.
func moving() -> bool:
	return not asleep or picked >= 0.0 or fading >= 0.0


## How far from its middle it reaches, at most, in the mates' units.
func reach() -> float:
	if kind == Kind.COIN:
		return size * 0.5
	return size * 0.5 * sqrt(1.0 + BOOT_ASPECT * BOOT_ASPECT)


## True if [param point] (in the mates' units) is on it.
func hit(point: Vector2) -> bool:
	if kind == Kind.COIN:
		return point.distance_to(pos) <= size * 0.55
	var corners := corners_now()
	return Geometry2D.is_point_in_polygon(point, corners)


## The boot's corners where they are now, in the mates' units (the coin's edge, for a coin).
func corners_now() -> PackedVector2Array:
	var out := PackedVector2Array()
	if kind == Kind.COIN:
		for i in range(12):
			out.append(pos + Vector2.from_angle(TAU * i / 12.0) * size * 0.5)
		return out
	var across := -1.0 if flip else 1.0
	for corner: Vector2 in BOOT_HULL:
		var local := corner - BOOT_WEIGHT
		out.append(pos + (Vector2(local.x * across, local.y) * size).rotated(angle))
	return out


## A click on it at [param at]: a boot is kicked away from there, a coin is picked up. Returns
## true if it was a coin picked up.
func click(at: Vector2) -> bool:
	if picked >= 0.0 or carried:
		return false
	if kind == Kind.COIN:
		picked = 0.0
		asleep = false
		serial += 1
		return true
	var away := -1.0 if at.x > pos.x else 1.0
	vel = Vector2(away * 2.2, -4.2) * height
	spin = away * 9.0
	_wake()
	return false


## Taken up by a buddy ([Fishing]): from now on it goes where it is held ([method hold_at]), out of
## the physics, and takes no clicks.
func carry() -> void:
	carried = true
	asleep = false
	vel = Vector2.ZERO
	spin = 0.0
	turn_speed = 0.0
	fading = -1.0
	# (Out of the physics for good: what it rested or leant on means nothing now. Kept, a mate it
	# leant on would be kept with it, even once taken away.)
	_held_by = null
	_on_catch = null
	_resting_on = null
	_leaning = null
	_leant_on = null
	serial += 1


## Puts it, carried, at [param at], turning it a little further upright (a boot) or face on (a
## coin) each time.
func hold_at(at: Vector2) -> void:
	pos = at
	_held_ago = 0.0
	angle = lerp_angle(angle, 0.0, 0.25)
	if kind == Kind.COIN:
		turn = lerp_angle(turn, roundf(turn / PI) * PI, 0.25)
	serial += 1


## Let go of by its buddy, which no longer draws it (it has stopped fishing, or gone): it
## vanishes where it is, in its own window again.
func let_go() -> void:
	carried = false
	_rises = false
	vanish()
	serial += 1


## Vanishes where it is, in a sparkle (as a coin picked up does, but without rising): gone in
## [constant PICKED_SECONDS].
func vanish() -> void:
	if picked < 0.0:
		picked = 0.0
		asleep = false
		serial += 1


## Moves every catch in [param catches] on by [param dt] seconds, bumping into one another and
## into the mates in [param brains] (those on the same floor). Takes away the ones that are gone,
## and, past [constant MOST], fades the oldest.
static func step(catches: Array[FishingCatch], brains: Array, dt: float) -> void:
	dt = clampf(dt, 0.0, 0.1)
	var lying := 0
	for i in range(catches.size() - 1, -1, -1):
		var c := catches[i]
		if c.picked < 0.0 and c.fading < 0.0 and not c.carried:
			lying += 1
			if lying > MOST:
				c.fading = 0.0
	for c in catches:
		if not c.carried:
			c._follow(brains)
		c._advance(dt)
	if catches.size() > 1:
		for i in range(catches.size()):
			for k in range(i + 1, catches.size()):
				catches[i]._meet(catches[k], dt)
	for c in catches:
		if c.picked < 0.0 and not c.carried:
			for brain: Variant in brains:
				if brain is MateBrain:
					c._against_mate(brain)
	# One asleep on a catch that has been knocked away (or has gone), or leaning on a mate that has
	# moved away, wakes, and falls.
	for c in catches:
		if c.asleep and c._resting_on != null and (not c._resting_on.asleep or c._resting_on.gone()):
			c._wake()
		elif c.asleep and c._leant_on != null and (Vector2(c._leant_on.foot_x, c._leant_on.foot_y).distance_to(c._leant_at) > 1.0
				or not c._leant_on.on_floor() or not brains.has(c._leant_on)):
			c._wake()
	for i in range(catches.size() - 1, -1, -1):
		if catches[i].gone():
			catches.remove_at(i)


func _advance(dt: float) -> void:
	age += dt
	if picked >= 0.0:
		picked += dt
		if not carried and _rises:
			pos.y -= 1.6 * height * dt  # (a coin picked up rises; one let go of, or in a buddy's hands, stays)
		serial += 1
		return
	if carried:
		# (Where it goes is the buddy's doing: see hold_at. One no longer held, its buddy gone
		# meanwhile, vanishes.)
		_held_ago += dt
		if _held_ago > 1.0:
			let_go()
		return
	if age >= LONGEST_SECONDS and fading < 0.0:
		fading = 0.0
	if fading >= 0.0:
		fading += dt
		serial += 1
	if asleep:
		rested += dt
		if rested >= REST_SECONDS and fading < 0.0:
			fading = 0.0
		return
	var h := dt / STEPS
	for i in range(STEPS):
		_step(h)
	serial += 1
	# Asleep once it has hardly moved for a moment, held up (on the floor, on a catch asleep there,
	# or wedged against the screen's edge or a still mate): going slowly, or kept in one place
	# (squeezed between a mate and another catch). (One rocking on the spot leaves the floor for a
	# frame now and then: that is still held up.)
	var on_sleeper := _on_catch != null and _on_catch.asleep
	if _on_floor or on_sleeper or _on_wall or _beside:
		_unheld = 0.0
		_held_by = _on_catch if on_sleeper and not _on_floor else null
	else:
		_unheld += dt
	var held := _unheld < 0.1
	var kept := _still > 0.0 and Vector2(_still_at.x, _still_at.y).distance_to(pos) < STILL_DISTANCE * height \
			and (kind == Kind.COIN or absf(angle - _still_at.z) < STILL_TURN) and absf(turn - _still_turn) < 0.3
	if held and not kept:
		_still = 0.0
		_still_at = Vector3(pos.x, pos.y, angle)
		_still_turn = turn
	if held:
		_still += dt
		if _still >= SETTLE_SECONDS and _steady():
			asleep = true
			_resting_on = _held_by
			_leant_on = _leaning
			if _leaning != null:
				_leant_at = Vector2(_leaning.foot_x, _leaning.foot_y)
			vel = Vector2.ZERO
			spin = 0.0
			turn_speed = 0.0
			rested = 0.0
	else:
		_still = 0.0
	_on_catch = null  # (found again as the catches meet, and the mates are met, this frame)
	_leaning = null
	_beside = false


func _step(dt: float) -> void:
	vel.y += GRAVITY * height * dt
	vel *= exp(-0.15 * dt)
	pos += vel * dt
	angle += spin * dt
	_on_floor = false
	_on_wall = false
	if kind == Kind.COIN:
		turn += turn_speed * dt
		_coin_contacts(dt)
	else:
		_boot_contacts()


func _mass() -> float:
	return COIN_MASS if kind == Kind.COIN else 1.0


func _inertia() -> float:
	if kind == Kind.COIN:
		return _mass() * pow(size * 0.5, 2.0) / 2.0
	var w := size * BOOT_ASPECT
	# (A little less than a box of the picture's size: the boot does not fill its picture.)
	return _mass() * (w * w + size * size) / 12.0 * 0.8


## The boot's corners against the floor, the screen's edges and its top: each one gone through
## pushes back where it is, which bounces and turns the boot.
func _boot_contacts() -> void:
	for pass_number in range(2):
		var corners := corners_now()
		var deepest := {}
		for p in corners:
			if p.y > floor_y:
				_push(p, Vector2.UP, p.y - floor_y, deepest, "floor")
				_on_floor = true
			if p.x < left_x:
				_push(p, Vector2.RIGHT, left_x - p.x, deepest, "left")
			elif p.x > right_x:
				_push(p, Vector2.LEFT, p.x - right_x, deepest, "right")
			if p.x <= left_x + 1.0 or p.x >= right_x - 1.0:
				_on_wall = true
			if p.y < top_y:
				_push(p, Vector2.DOWN, top_y - p.y, deepest, "top")
		for side: String in deepest:
			var out: Array = deepest[side]
			pos += (out[0] as Vector2) * float(out[1]) * 0.85


## The coin against the floor and the edges. On the floor it rolls (its grip turns it), and stops
## spinning round its upright axis (wedged against an edge or a mate, too), coming to rest with a
## face turned to the front.
func _coin_contacts(dt: float) -> void:
	var r := size * 0.5
	var deepest := {}
	if pos.y + r > floor_y:
		_push(pos + Vector2(0.0, r), Vector2.UP, pos.y + r - floor_y, deepest, "floor")
		_on_floor = true
	if pos.x - r < left_x:
		_push(pos + Vector2(-r, 0.0), Vector2.RIGHT, left_x - (pos.x - r), deepest, "left")
	elif pos.x + r > right_x:
		_push(pos + Vector2(r, 0.0), Vector2.LEFT, pos.x + r - right_x, deepest, "right")
	if pos.y - r < top_y:
		_push(pos + Vector2(0.0, -r), Vector2.DOWN, top_y - (pos.y - r), deepest, "top")
	for side: String in deepest:
		var out: Array = deepest[side]
		pos += (out[0] as Vector2) * float(out[1])
	_on_wall = pos.x - r <= left_x + 1.0 or pos.x + r >= right_x - 1.0
	if _on_floor or _on_wall or _beside:
		# Rolling slows (on the floor); the spin round its upright axis dies away, to the nearest
		# face, on the floor or wedged against the screen's edge or a mate's side.
		if _on_floor:
			vel.x *= exp(-0.9 * dt)
		spin *= exp(-0.9 * dt)
		_face_front(dt)


## One point of contact at [param p], pushed out along [param n] by [param depth]: the speed
## into the surface there bounces back (by [constant BOUNCE]) and the speed along it is held
## back (by [constant GRIP]), both through the body, so it turns as well. Remembers the deepest
## push for each surface in [param deepest], to move the body out once.
func _push(p: Vector2, n: Vector2, depth: float, deepest: Dictionary, surface: String, wall_speed: Vector2 = Vector2.ZERO,
		bounce: float = -1.0) -> void:
	var r := p - pos
	var inv_m := 1.0 / _mass()
	var inv_i := 1.0 / maxf(_inertia(), 0.0001)
	var at_point := vel + Vector2(-spin * r.y, spin * r.x) - wall_speed
	var into := at_point.dot(n)
	if into < 0.0:
		var rn := r.cross(n)
		var e := float(BOUNCE[kind]) if bounce < 0.0 else bounce
		if -into < SLOW_BOUNCE * height:
			e = 0.0
		var j := -(1.0 + e) * into / (inv_m + rn * rn * inv_i)
		_apply(n * j, r)
		# Grip: the speed along the surface at that point is held back, at most as hard as the push.
		var t := Vector2(-n.y, n.x)
		at_point = vel + Vector2(-spin * r.y, spin * r.x) - wall_speed
		var along := at_point.dot(t)
		var rt := r.cross(t)
		var jt := clampf(-along / (inv_m + rt * rt * inv_i), -float(GRIP[kind]) * j, float(GRIP[kind]) * j)
		_apply(t * jt, r)
	var known: Array = deepest.get(surface, [n, 0.0])
	if depth > float(known[1]):
		deepest[surface] = [n, depth]


# A coin's spin round its upright axis dies away, to the nearest face (lying on something).
func _face_front(dt: float) -> void:
	turn_speed *= exp(-6.0 * dt)
	turn = lerpf(turn, roundf(turn / PI) * PI, 1.0 - exp(-5.0 * dt))


# Rubbing against another catch: it stops turning, as on the floor.
func _rub(dt: float) -> void:
	spin *= exp(-6.0 * dt)
	if kind == Kind.COIN:
		_face_front(dt)


func _apply(impulse: Vector2, r: Vector2) -> void:
	vel += impulse / _mass()
	spin += r.cross(impulse) / maxf(_inertia(), 0.0001)


## Lifts it out of the floor, should a push from another catch or a mate have put any of it below.
func _keep_above_floor() -> void:
	var lowest := pos.y + size * 0.5
	if kind == Kind.BOOT:
		lowest = -INF
		for p in corners_now():
			lowest = maxf(lowest, p.y)
	if lowest > floor_y:
		pos.y -= lowest - floor_y
		if vel.y > 0.0:
			vel.y = 0.0


func _wake() -> void:
	if asleep:
		asleep = false
		_still = 0.0
		_resting_on = null
		_leant_on = null
	rested = 0.0
	if fading >= 0.0 and picked < 0.0 and age < LONGEST_SECONDS:
		fading = -1.0
	serial += 1


# True if it can lie as it is: a coin, or a boot lying on another catch or leaning on a still mate
# or the screen's edge, always; a boot on the floor only with its weight over the part of it
# touching the floor (one balanced on a corner, or tipping over slowly, has not come to rest).
func _steady() -> bool:
	if kind == Kind.COIN or _held_by != null or _leaning != null or _on_wall:
		return true
	var lo := INF
	var hi := -INF
	for p in corners_now():
		if p.y >= floor_y - 2.0:
			lo = minf(lo, p.x)
			hi = maxf(hi, p.x)
	return pos.x >= lo and pos.x <= hi


# Takes its floor and its screen's edges from a mate on the screen it is on now ([param brains]),
# and wakes, to fall or be lifted, when they have moved (the floor raised in Settings, a room laid
# out again as a phone turns).
func _follow(brains: Array) -> void:
	var on: MateBrain = null
	for each: Variant in brains:
		var b := each as MateBrain
		if b != null and pos.x >= b.left_x and pos.x <= b.right_x and pos.y >= b.top_y and (on == null or b.top_y > on.top_y):
			on = b
	if on == null or (absf(on.floor_y - floor_y) <= 1.0 and absf(on.left_x - left_x) <= 1.0 and absf(on.right_x - right_x) <= 1.0):
		return
	floor_y = on.floor_y
	left_x = on.left_x
	right_x = on.right_x
	top_y = on.top_y
	_keep_above_floor()
	_wake()


## Two catches that touch push apart, as balls of their reach would (lighter coins move more). One
## asleep stays put, as if fixed, unless the knock is hard enough to wake it; one resting on it is
## held up by it (see [method _advance]).
func _meet(other: FishingCatch, dt: float) -> void:
	if picked >= 0.0 or other.picked >= 0.0 or carried or other.carried or (asleep and other.asleep):
		return
	if absf(floor_y - other.floor_y) > 1.0:
		return  # (on another screen's floor)
	var gap := (reach() + other.reach()) * 0.82
	var d := other.pos - pos
	var apart := d.length()
	if apart >= gap or apart <= 0.0001:
		return
	var n := d / apart
	# (One asleep has no speed and does not move, unless the knock wakes it. What gravity adds in a
	# frame is no knock: one resting on another presses on it that hard every frame.)
	var closing := ((Vector2.ZERO if asleep else vel) - (Vector2.ZERO if other.asleep else other.vel)).dot(n)
	var resting := GRAVITY * height * dt
	if closing > WAKE_SPEED * height + resting:
		_wake()
		other._wake()
	var inv1 := 0.0 if asleep else 1.0 / _mass()
	var inv2 := 0.0 if other.asleep else 1.0 / other._mass()
	if closing > 0.0:
		var e := 0.3 if closing >= SLOW_BOUNCE * height + resting else 0.0
		var j := (1.0 + e) * closing / (inv1 + inv2)
		vel -= n * j * inv1
		other.vel += n * j * inv2
	# Apart again, each by its share (all of it by the one that moves, when the other lies still).
	var push := gap - apart
	var mine := inv1 / (inv1 + inv2)
	pos -= n * push * mine
	other.pos += n * push * (1.0 - mine)
	# Rubbing together, they stop each other turning, as the floor does.
	if not asleep:
		_rub(dt)
	if not other.asleep:
		other._rub(dt)
	# Held up by one asleep underneath.
	if other.asleep and n.y > 0.3:
		_on_catch = other
	elif asleep and n.y < -0.3:
		other._on_catch = self
	_keep_above_floor()
	other._keep_above_floor()


## The box [param brain]'s buddy keeps catches out of, and that they come to rest against, in the
## mates' units: as wide as it is when it bumps into other mates, and as tall as its body.
static func mate_box(brain: MateBrain) -> Rect2:
	var hw := MateCrowd.half_width(brain)
	var top := brain.foot_y - (MATE_TALL + maxf(brain.body.y, 0.0)) * brain.height
	return Rect2(brain.foot_x - hw, top, 2.0 * hw, brain.foot_y - top)


## This catch against a mate: the mate is a solid block, standing on its floor ([constant
## MATE_TALL] of its height tall, as wide as it bumps into others). A catch going into it bounces
## off (a mate walking into it pushes it along), and a hard knock makes the mate wobble.
func _against_mate(brain: MateBrain) -> void:
	if brain.hidden or not brain.bumps_into_others() or absf(brain.floor_y - floor_y) > 1.0:
		return
	var hw := MateCrowd.half_width(brain)
	var box := mate_box(brain)
	var me := Rect2(pos - Vector2.ONE * reach(), Vector2.ONE * reach() * 2.0)
	if not box.intersects(me):
		return
	var mate_speed := brain.velocity()
	if absf(brain.foot_speed) > absf(mate_speed.x):
		mate_speed.x = brain.foot_speed  # (a dance move or an action that travels)
	var before := vel
	var touched := false
	var deepest := {}
	var points := corners_now()
	for p in points:
		if not box.has_point(p):
			continue
		# Out the nearest way: to the left, to the right or over the top. A head is round: what lands
		# on it is pushed off to the side it is on, as a mate dropped on another slides off.
		var to_left := p.x - box.position.x
		var to_right := box.end.x - p.x
		var to_top := p.y - box.position.y
		var least := minf(to_top, minf(to_left, to_right))
		var n := Vector2.UP if least == to_top else (Vector2.LEFT if least == to_left else Vector2.RIGHT)
		var still := mate_speed.length() < 0.05 * height
		if still and n != Vector2.UP:
			_beside = true  # (not on its head: one balanced there would be left in the air by a hop)
		if n == Vector2.UP:
			var off := clampf((pos.x - brain.foot_x) / maxf(hw, 1.0), -1.0, 1.0)
			if absf(off) < 0.05:
				off = 0.05 if spin >= 0.0 else -0.05
			n = Vector2(signf(off) * (0.35 + 0.4 * absf(off)), -1.0).normalized()
		if still:
			_leaning = brain
		if asleep and still:
			continue  # (a mate standing beside a boot lying still leaves it be)
		_wake()
		# A still mate is a wall it can come to rest against; a moving one knocks it.
		_push(p, n, least, deepest, "mate", mate_speed, 0.0 if still else -1.0)
		touched = true
	for surface: String in deepest:
		var out: Array = deepest[surface]
		pos += (out[0] as Vector2) * float(out[1]) * 0.85
	if touched:
		vel = vel.limit_length(FASTEST * height)
		_keep_above_floor()
		var knock := (vel - before).length() / maxf(height, 1.0)
		if knock >= KNOCK_SPEED:
			var side := 0 if vel.y < -absf(vel.x) else (-1 if pos.x > brain.foot_x else 1)
			brain.bump(side, clampf(knock / 6.0, 0.2, 0.8))
