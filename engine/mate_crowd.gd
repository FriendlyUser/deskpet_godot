class_name MateCrowd
## Lets mates that share a screen bump into each other, instead of walking, landing and standing
## straight through one another.
##
## Every [MateBrain] moves as if it were alone. Once all of them have moved for the frame, the app
## calls [method step] with the lot, and whatever overlaps is sorted out:
## [br]- Mates on the floor (standing, walking, sitting, asleep or dancing) that overlap are eased
##   apart, a little each frame, so nobody jumps: never through a screen edge and never off the
##   floor. The bigger mate gives way less. Dancers in the dance party are only nudged, so the
##   choreography is kept.
## [br]- A mate that walks into another turns round (or stops), and the other one wobbles.
## [br]- A thrown or falling mate that hits another from the side bounces off it: the two share
##   out their sideways speed (the one that was hit slides back a little and wobbles) and the
##   flier hops up a little. One that comes down hard on another's head bounces off to the side;
##   one that comes down gently slips down beside it, and where there is no room for it on the
##   floor, the others make room once it has landed.
## [br]- A mate carried by the mouse pushes the others aside but is not moved itself.
## [br]Only mates in the same place meet: on the desktop each screen is a place of its own (the
## brains of mates on different monitors have different edges), and in a [MateRoom] the room is one.
##
## A mate's body is a box standing on its feet: [method half_width] either side of them, and
## [constant BODY_HEIGHT] of its height tall. [method step] is static and works on the brains
## alone, so the same brains always give the same result, and it can be tested without windows.
## It looks at each pair of mates once a frame, which costs next to nothing for a few mates.

## How much of the character's drawn width counts as its body. (Pictures have some empty space
## and stray bits round the edges, so mates may stand shoulder to shoulder.)
const BODY_WIDTH := 0.8
## How tall the body is, in character heights.
const BODY_HEIGHT := 0.9
## The gap left between two mates once they have been eased apart, in character heights (of the
## smaller one), so that they come to rest instead of touching and parting for ever.
const GAP := 0.03
## How quickly overlapping mates are eased apart: each second, all but e^-EASE_RATE of the overlap
## goes (as long as that is not faster than [constant EASE_SPEED]).
const EASE_RATE := 6.0
## The fastest two mates are eased apart, between them, in the bigger one's heights per second
## (walking is 0.55).
const EASE_SPEED := 2.0
## [constant EASE_RATE] while a mate carried by the mouse does the pushing (it has to keep up).
const CARRIED_EASE_RATE := 25.0
## [constant EASE_SPEED] while a mate carried by the mouse does the pushing.
const CARRIED_EASE_SPEED := 8.0
## How readily a dancer in the dance party gives way, against 1 for any other mate on the floor.
const PARTY_GIVE := 0.2
## How bouncy a hit between two mates is: 0 stops dead, 1 bounces back as fast as it came.
const BOUNCE := 0.5
## A mate standing on the floor is this many times harder to knock aside than its size alone
## says, because its feet grip the floor: so a thrown mate bounces back off one its own size.
const FOOTING := 3.0
## The upward speed a flier bounces off another mate with, in its heights per second (enough for
## a hop of about a fifth of its height). A gentler hit gives a smaller hop (see [constant HOP_SPEED]).
const HOP := 2.4
## A flier that hits another from the side at least this fast (heights per second) hops up by the
## whole [constant HOP]; slower, by less. So a flier squeezed between two mates soon stops hopping.
const HOP_SPEED := 4.0
## A mate coming down on another's head at least this fast (heights per second) bounces off it;
## slower, it slips down beside it, and the two are eased apart on the floor. So it never keeps
## bouncing from head to head where there is no room for it on the floor.
const HEAD_BOUNCE_SPEED := 3.0
## The least sideways speed a mate that lands on another's head slides off with (heights per second).
const SLIDE_OFF := 1.6
## How far above another's head (in that mate's heights) a flier's feet may have been a frame
## before for it to count as coming down on top rather than hitting it from the side.
const HEAD_ROOM := 0.12


## Sorts out every pair of [param brains] that bump into each other this frame, [param dt]
## seconds long. Call it once a frame, after every brain has moved. Brains that are null, or whose
## "Mates bump into each other" switch is off, are left alone.
static func step(brains: Array[MateBrain], dt: float) -> void:
	if is_nan(dt):
		return
	dt = clampf(dt, 0.0, 0.1)  # (a long pause is not one giant step, as in MateBrain.update)
	if dt <= 0.0:
		return
	# Each body's half width, worked out once (0 for a mate that is left alone).
	var widths := PackedFloat64Array()
	widths.resize(brains.size())
	for i in range(brains.size()):
		var brain := brains[i]
		widths[i] = half_width(brain) if brain != null and brain.bumps_into_others() else 0.0
	for i in range(brains.size()):
		if widths[i] <= 0.0:
			continue
		var a := brains[i]
		for j in range(i + 1, brains.size()):
			if widths[j] <= 0.0:
				continue
			var b := brains[j]
			# A quick look first, as most mates are not touching. (Fliers are fast enough to go right
			# through another between two frames, so they are always looked at properly.)
			if absf(a.foot_x - b.foot_x) >= widths[i] + widths[j] and a.state != MateBrain.State.FALL \
					and b.state != MateBrain.State.FALL:
				continue
			if same_place(a, b):
				_meet(a, b, dt)


## True when two mates are in the same place (the same screen, or the same room), going by the
## edges their stages gave them.
static func same_place(a: MateBrain, b: MateBrain) -> bool:
	return is_equal_approx(a.left_x, b.left_x) and is_equal_approx(a.right_x, b.right_x) \
			and is_equal_approx(a.top_y, b.top_y)


## Half the width of [param brain]'s body, in pixels: from its character's shape (the width of the
## part of the stage that takes clicks, less the margin round it) and its height. Never more than
## its height.
static func half_width(brain: MateBrain) -> float:
	var character := brain.get_character()
	var aspect := character.aspect_ratio if character != null and is_finite(character.aspect_ratio) else 0.66
	aspect = clampf(aspect, 0.3, 2.5)  # (as a picture buddy's is; a drawn one sets its own)
	return maxf(0.5 * aspect, 0.2 + 0.2 * aspect) * BODY_WIDTH * maxf(brain.height, 1.0)


## How much a mate overlaps another sideways, in pixels (0 or less: they are apart).
static func overlap(a: MateBrain, b: MateBrain) -> float:
	return half_width(a) + half_width(b) - absf(a.foot_x - b.foot_x)


# ---- The kinds of meeting ------------------------------------------------------------------

## Two mates in the same place: sorts out whatever kind of bump it is.
static func _meet(a: MateBrain, b: MateBrain, dt: float) -> void:
	var a_flies := a.state == MateBrain.State.FALL
	var b_flies := b.state == MateBrain.State.FALL
	if a_flies and b_flies:
		_fliers_meet(a, b, dt)
	elif a_flies:
		_flier_hits(a, b, dt)
	elif b_flies:
		_flier_hits(b, a, dt)
	elif a.state != MateBrain.State.DRAG or b.state != MateBrain.State.DRAG:
		_ease_apart(a, b, dt)


## Two mates that are not in the air (one of them may be carried by the mouse): if they overlap,
## eases them apart, and a mate that walked into the other turns round.
static func _ease_apart(a: MateBrain, b: MateBrain, dt: float) -> void:
	var depth := overlap(a, b)
	if depth <= 0.0 or _overlap_y(a, b) <= 0.0:
		return
	# Which way b is from a. Mates exactly on top of each other part with the first on the left.
	var side := 1 if b.foot_x >= a.foot_x else -1
	var carried := a.state == MateBrain.State.DRAG or b.state == MateBrain.State.DRAG
	_walked_into(a, b, side)
	_walked_into(b, a, -side)
	if carried:
		# Whoever the mate in the mouse's hand pushes aside wobbles.
		if a.state == MateBrain.State.DRAG:
			b.bump(side, 0.5)
		else:
			a.bump(-side, 0.5)

	var give_a := _give(a)
	var give_b := _give(b)
	# Two dancers in the party are only nudged apart; anyone else at the usual pace.
	var gentle := maxf(give_a, give_b)
	if gentle <= 0.0:
		return
	var rate := CARRIED_EASE_RATE if carried else EASE_RATE
	var speed := CARRIED_EASE_SPEED if carried else EASE_SPEED
	# How far apart they move this frame, between them.
	var want := minf((depth + GAP * minf(a.height, b.height)) * (1.0 - exp(-rate * dt)),
			speed * maxf(a.height, b.height) * dt) * gentle
	# The share each one moves: the lighter one moves more. A party dancer moves no more than its
	# give allows, whatever its size.
	var ease_a := give_a / _mass(a)
	var ease_b := give_b / _mass(b)
	var share_a := ease_a / (ease_a + ease_b)
	var limit_a := want * give_a / gentle
	var limit_b := want * give_b / gentle
	var to_a := minf(want * share_a, limit_a)
	# (a moves towards -side and b towards +side; shove returns how far each really went.)
	var moved_a := -side * a.shove(-side * to_a)
	var moved_b := side * b.shove(side * minf(want - to_a, limit_b))
	# What one could not do (up against a screen edge, or only to be nudged), the other does if it can.
	var short := want - moved_a - moved_b
	if short > 0.0 and moved_b < limit_b:
		moved_b += side * b.shove(side * minf(short, limit_b - moved_b))
		short = want - moved_a - moved_b
	if short > 0.0 and moved_a < limit_a:
		a.shove(-side * minf(short, limit_a - moved_a))


## [param walker] has run into [param other], which is on [param side] of it (+1: to the right).
## If it was walking that way, it turns round (or stops), and the other one wobbles.
static func _walked_into(walker: MateBrain, other: MateBrain, side: int) -> void:
	if walker.walking_direction() == side:
		walker.walk_blocked(side)
		other.bump(side, 0.45)


## A thrown or falling mate [param flier] meets [param other], which is on the floor or carried by
## the mouse: it comes down on other's head and bounces off to the side, or hits it from the side
## and bounces back.
static func _flier_hits(flier: MateBrain, other: MateBrain, dt: float) -> void:
	var speed := flier.velocity()
	# Where the flier was a frame ago (near enough).
	var before := Vector2(flier.foot_x, flier.foot_y) - speed * dt
	var dx := flier.foot_x - other.foot_x
	var dx_before := before.x - other.foot_x
	# So fast that it went right through the other between two frames?
	var through := dx * dx_before < 0.0
	if absf(dx) >= half_width(flier) + half_width(other) and not through:
		return
	var top := _top(other)
	if flier.foot_y <= top or flier.foot_y - BODY_HEIGHT * flier.height >= _bottom(other):
		return  # above it or below it
	if before.y <= top + HEAD_ROOM * other.height and speed.y > 0.0 and not through:
		_land_on_head(flier, other, speed, top)
	else:
		_hit_side(flier, other, speed, dt, dx_before if dx_before != 0.0 else dx)


## [param flier] came down on top of [param other]: if it came down hard enough, it bounces up and
## slides off to whichever side has room for it, and the other is squashed a little.
static func _land_on_head(flier: MateBrain, other: MateBrain, speed: Vector2, top: float) -> void:
	if speed.y < HEAD_BOUNCE_SPEED * flier.height:
		return  # it slips down beside the other instead (see _hit_side)
	var side := 1 if flier.foot_x >= other.foot_x else -1
	if not _fits_beside(flier, other, side):
		side = -side
		if not _fits_beside(flier, other, side):
			return  # no room either side (a very narrow screen): it simply lands
	var away := Vector2(side * maxf(absf(speed.x) * 0.6, SLIDE_OFF * flier.height),
			-maxf(speed.y * BOUNCE, HOP * flier.height))
	flier.fly(Vector2(flier.foot_x, top), away)
	other.bump(0, clampf(speed.y / (8.0 * other.height), 0.3, 1.0))


## True if [param flier] fits beside [param other] on [param side] without going past a screen edge.
static func _fits_beside(flier: MateBrain, other: MateBrain, side: int) -> bool:
	var x := other.foot_x + side * (half_width(flier) + half_width(other))
	return x >= flier.min_x() and x <= flier.max_x()


## [param flier] hit [param other] from the side ([param from] below 0: from the left).
## [br]- If it has just run into it (it went in no further than it moved this frame), the two share
##   out their sideways speed (the other slides and wobbles), the flier hops up a little, and it
##   is put back beside the other.
## [br]- If it was in there already (squeezed between two mates, or against a screen edge), it
##   stops moving further in and is eased out, so it comes down where it is, to be eased apart on
##   the floor, instead of being thrown from one mate to the other.
static func _hit_side(flier: MateBrain, other: MateBrain, speed: Vector2, dt: float, from: float) -> void:
	var side := 1.0 if from >= 0.0 else -1.0  # which side of the other the flier is on
	var closing := (speed.x - other.velocity().x) * side  # below 0 while they come together
	var gap := GAP * minf(flier.height, other.height)
	var beside := other.foot_x + side * (half_width(flier) + half_width(other) + gap)
	var depth := (beside - flier.foot_x) * side  # how far it has to go to be beside the other
	var just_hit := closing < 0.0 and depth <= -closing * dt + 2.0 * gap
	var after := speed
	if just_hit:
		var give_flier := 1.0 / _mass(flier)
		var give_other := _give(other) / (_mass(other) * FOOTING)
		var push := -(1.0 + BOUNCE) * closing / (give_flier + give_other)
		after.x += push * give_flier * side
		after.y = minf(after.y, -HOP * flier.height * minf(1.0, -closing / (HOP_SPEED * flier.height)))
		other.slide(-push * give_other * side)
		other.bump(int(-side), clampf(-closing / (8.0 * other.height), 0.3, 1.0))
	elif closing < 0.0:
		after.x -= closing * side  # no further in: as fast as the other, that way
	var out := depth if just_hit else EASE_SPEED * flier.height * dt
	flier.fly(Vector2(move_toward(flier.foot_x, beside, out), flier.foot_y), after)


## Two mates in the air bump into each other: if they have just run into each other, they share
## out their sideways speed and part; if they were overlapping already, they are eased apart.
static func _fliers_meet(a: MateBrain, b: MateBrain, dt: float) -> void:
	if overlap(a, b) <= 0.0 or _overlap_y(a, b) <= 0.0:
		return
	var speed_a := a.velocity()
	var speed_b := b.velocity()
	# Which side b is on, going by where they were a frame ago.
	var apart_before := (b.foot_x - speed_b.x * dt) - (a.foot_x - speed_a.x * dt)
	var side := 1.0 if apart_before >= 0.0 else -1.0
	var give_a := 1.0 / _mass(a)
	var give_b := 1.0 / _mass(b)
	var closing := (speed_b.x - speed_a.x) * side  # below 0 while they come together
	var gap := GAP * minf(a.height, b.height)
	var need := half_width(a) + half_width(b) + gap - (b.foot_x - a.foot_x) * side
	var just_hit := closing < 0.0 and need <= -closing * dt + 2.0 * gap
	if just_hit:
		var push := -(1.0 + BOUNCE) * closing / (give_a + give_b)
		speed_a.x -= push * give_a * side
		speed_b.x += push * give_b * side
	else:
		if closing < 0.0:
			# No further in: they go on together, at the speed they have between them.
			var shared := (speed_a.x * give_b + speed_b.x * give_a) / (give_a + give_b)
			speed_a.x = shared
			speed_b.x = shared
		need = minf(need, EASE_SPEED * maxf(a.height, b.height) * dt)
	var share_a := give_a / (give_a + give_b)
	a.fly(Vector2(a.foot_x - side * need * share_a, a.foot_y), speed_a)
	b.fly(Vector2(b.foot_x + side * need * (1.0 - share_a), b.foot_y), speed_b)


# ---- Bodies ----------------------------------------------------------------------------------

## How heavy a mate is (its body's area, in square pixels): the heavier one gives way less.
static func _mass(brain: MateBrain) -> float:
	return maxf(half_width(brain) * maxf(brain.height, 1.0), 0.01)


## How readily [param brain] gives way when two mates are eased apart: not at all while carried by
## the mouse (or in the air), [constant PARTY_GIVE] while dancing in the party, otherwise fully.
static func _give(brain: MateBrain) -> float:
	if not brain.on_floor():
		return 0.0
	if brain.in_party():
		return PARTY_GIVE
	return 1.0


## The bottom of [param brain]'s body: its feet, lifted by however high it is jumping.
static func _bottom(brain: MateBrain) -> float:
	return brain.foot_y - maxf(0.0, brain.body.y) * brain.height


## The top of [param brain]'s body.
static func _top(brain: MateBrain) -> float:
	return _bottom(brain) - BODY_HEIGHT * brain.height


## How much two mates' bodies overlap up and down, in pixels (0 or less: one is above the other).
static func _overlap_y(a: MateBrain, b: MateBrain) -> float:
	return minf(_bottom(a), _bottom(b)) - maxf(_top(a), _top(b))
