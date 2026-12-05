class_name MateCrowd
## Lets mates that share a screen bump into each other, instead of walking, landing and standing
## straight through one another.
##
## Every [MateBrain] moves as if it were alone. Once all of them have moved for the frame, the app
## calls [method step] with the lot, and whatever overlaps is sorted out:
## [br]- Mates on the floor (standing, walking, sitting, asleep or dancing) that overlap, or stand
##   closer than a small gap, are eased apart, a little each frame, so nobody jumps: never through
##   a screen edge and never off the floor. The bigger mate gives way less. Dancers in the dance party are only nudged, so the
##   choreography is kept.
## [br]- A mate that walks into another turns round (or stops), and the other one wobbles. (One on
##   its way up onto a window or down off one walks past the others on its floor instead: see
##   [method passing].)
## [br]- A thrown or falling mate that hits another from the side bounces off it: the two share
##   out their sideways speed (the one that was hit slides back a little and wobbles) and the
##   flier hops up a little. (One leaping up onto a window leaps past the mates on the screen's
##   floor: see [method passing].) One that comes down hard on another's head bounces off to the
##   side that has room for it (room just wide enough for its body will do); one that comes down
##   gently sits on the head and slides off that way. Thrown along, it goes on the way it is going
##   and flies on at its own speed where it can: thrown fast, it skims over the head, and over any
##   mates standing close beyond it, to a gap it fits into somewhere that way; slower, it slides
##   across and flies on from the edge, falling on from there. Once it has ridden over heads for
##   [constant SKIM_TIME] in one flight, it only goes on off the heads it is over, where the gap is
##   right past them: with the gap further along than that, it comes down where it is, among the
##   mates it is over (not sent back the way it came), and they make room for it. (Thrown gently
##   along a row, more slowly than it would slide off, it may instead slide back off the first
##   head, as one let go of there does.) With no gap that way at all, it slides off as one let go
##   of there does, to whichever side has room. Only where neither side has room does it come down
##   where it is at once, and the others make room for it once it has landed.
## [br]- A mate carried by the mouse pushes the others aside but is not moved itself, and the mates
##   it pushes push those behind them just as quickly. One carried right across another sweeps it
##   along the way it is going.
## [br]- Mates never walk through each other, so each wanders along its own stretch of floor, up
##   to its neighbours: every mate on the floor is told where that stretch ends
##   ([method MateBrain.set_free_span]), so that it does not set off for a spot behind another.
##   Throwing a mate, or carrying it, over the others changes their order.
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
## smaller one), so that they come to rest instead of touching and parting for ever. Two closer
## than that are eased apart too, gently, so that a mate pressed between two others is not pushed
## from one to the other and back on alternate frames.
const GAP := 0.03
## How near the gap ([constant GAP], in pixels) two mates on the floor may be for the easing to
## stop, so that they come to rest at last instead of creeping ever nearer it.
const GAP_SLACK := 0.05
## How near to just touching (in pixels) a flier and another mate may be and still count as
## touching rather than overlapping: so that a slot only just wide enough for a flier is room for
## it, and one put down there is not knocked about by rounding errors.
const TOUCH_SLACK := 0.01
## How quickly overlapping mates are eased apart: each second, all but e^-EASE_RATE of the overlap
## goes (as long as that is not faster than [constant EASE_SPEED]).
const EASE_RATE := 6.0
## The fastest two mates are eased apart, between them, in the bigger one's heights per second
## (walking is 0.55).
const EASE_SPEED := 2.0
## [constant EASE_RATE] while a mate carried by the mouse does the pushing (it has to keep up).
const CARRIED_EASE_RATE := 25.0
## [constant EASE_SPEED] while a mate carried by the mouse does the pushing. Mates it pushes into
## others push them just as quickly (see [method _pushed_by_hand]).
const CARRIED_EASE_SPEED := 8.0
## How far back (seconds) to look at where a mate carried by the mouse was, to tell whether it has
## been swept right across another's middle (see [method _carried_side]).
const SWEEP_LOOK_BACK := 0.12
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
## A flier that runs into another from the side more slowly than this (heights per second) does
## not hop at all: so one pushed along against another (squeezed between it and a mate walking
## into it) comes down, instead of hovering on a little hop every frame.
const HOP_LEAST := 1.0
## A mate coming down on another's head at least this fast (heights per second) bounces off it;
## slower, it slips down beside it, and the two are eased apart on the floor. So it never keeps
## bouncing from head to head where there is no room for it on the floor.
const HEAD_BOUNCE_SPEED := 3.0
## How fast a mate that comes down gently on another's head slides off it, in heights per second
## (of the bigger of the two, so that a small mate gets off a big one's head as quickly). One thrown
## along faster than that skims over the head at its own speed instead, where it has a gap to skim
## on to (see [method _gap_ahead]). (One that comes down hard bounces off at least this fast, in
## its own heights.)
const SLIDE_OFF := 1.6
## A mate that comes down gently on another's head with a sideways speed of its own faster than
## this, in its own heights per second (thrown along, or knocked that way), goes off the way it is
## going if there is room there, rather than to the side it is nearer, and leaves the head at its
## own speed (see [method _land_on_head]). Slower, it counts as let go of there: a hand that drifts
## a little as it lets go does not throw it.
const THROWN_ALONG := 0.5
## How long (seconds, all told in one flight) a mate thrown along may ride over the others' heads,
## skimming over them to reach a gap it fits into further along or sliding across one, before it
## only finishes the heads it is over. Once it has ridden that long, it goes on off them where it has
## room right past them, the way it is going (so it rides on over this head and at most the next,
## at no less than [constant SLIDE_OFF]); otherwise it comes down where it is, among them, and they
## make room for it. So it never hovers over a crowd for long, nor is sent back the way it came (see
## [method _out_of_time]). (A slower one that could not get across a head in the time it has left,
## or one caught only by the near corner of a head with room behind it, slides off as one let go of
## there does.)
const SKIM_TIME := 1.0
## How far below the top of another's head (in that mate's heights) the feet of a flier coming in
## from the side may have been a frame before, for it to count as coming down on top rather than
## hitting it from the side (and no further than it fell in that frame: see [method _over_corner]).
const HEAD_ROOM := 0.12
## How far into another's head (in that mate's heights) the feet of a flier that was right over
## it may have been a frame before, for it still to be coming down on the head rather than in the
## other's body already (where it came down because there was no room beside it).
const HEAD_SINK := 0.02


## Sorts out every pair of [param brains] that bump into each other this frame, [param dt]
## seconds long, then tells each mate on the floor how far it can walk ([method _share_out_floor]).
## Call it once a frame, after every brain has moved. Brains that are null, or whose "Mates bump
## into each other" switch is off, are left alone.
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
	var by_hand := _pushed_by_hand(brains, widths)
	for i in range(brains.size()):
		if widths[i] <= 0.0:
			continue
		var a := brains[i]
		for j in range(i + 1, brains.size()):
			if widths[j] <= 0.0:
				continue
			var b := brains[j]
			# A quick look first, as most mates are not touching, nor even within GAP of each other.
			# (Fliers are fast enough to go right through another between two frames, so they are
			# always looked at properly.)
			if absf(a.foot_x - b.foot_x) >= widths[i] + widths[j] + GAP * minf(a.height, b.height) \
					and a.state != MateBrain.State.FALL and b.state != MateBrain.State.FALL:
				continue
			if same_place(a, b) and not playing_together(a, b) and not passing(a, b):
				_meet(a, b, dt, brains, not by_hand.is_empty() and (by_hand[i] != 0 or by_hand[j] != 0))
	_share_out_floor(brains, widths)


## True when two mates are both in a game ([HideAndSeek]) or fishing ([Fishing]): they pass each
## other on their way round the bushes or to a spot by the water, rather than bumping, or a game
## would be held up by a buddy fishing in the way. (Mates in neither still bump into them, and a
## buddy fishing stands its ground: see [method _give].)
static func playing_together(a: MateBrain, b: MateBrain) -> bool:
	return a.playing and b.playing


## True when two mates pass each other rather than bumping:
## [br]- Both stand on the same floor (the screen's, or the same window's), and one of them is on its
##   way up onto a window or down off one ([method MateBrain.on_its_way]): it walks past the other,
##   so that it is not turned back, and gets where it was sent. Neither is pushed aside.
## [br]- One is leaping up onto a window ([method MateBrain.leaping]), and the other is on the
##   screen's floor, which it leapt from: so one standing where it leapt from, or just past it, does
##   not knock it back down.
## [br]Any other mate in the air, or carried by the mouse, still bumps into them, as a leaper does
## into the mates up on windows.
static func passing(a: MateBrain, b: MateBrain) -> bool:
	if a.leaping() or b.leaping():
		var other := b if a.leaping() else a
		return other.on_floor() and other.ledge_id() == 0
	return (a.on_its_way() or b.on_its_way()) and a.on_floor() and b.on_floor() and a.ledge_id() == b.ledge_id()


## True when two mates are in the same place (the same screen, or the same room), going by the
## edges their stages gave them.
static func same_place(a: MateBrain, b: MateBrain) -> bool:
	return is_equal_approx(a.left_x, b.left_x) and is_equal_approx(a.right_x, b.right_x) \
			and is_equal_approx(a.top_y, b.top_y)


## Half the width of [param brain]'s body, in pixels: from its character's shape (the width of the
## part of the stage that takes clicks, less the margin round it) and its height. Never more than
## its height. A mate in bed or on a trampoline takes up the toy's width: the others keep off it.
static func half_width(brain: MateBrain) -> float:
	var character := brain.get_character()
	var aspect := character.aspect_ratio if character != null and is_finite(character.aspect_ratio) else 0.66
	aspect = clampf(aspect, 0.3, 2.5)  # (as a picture buddy's is; a drawn one sets its own)
	var body := maxf(0.5 * aspect, 0.2 + 0.2 * aspect) * BODY_WIDTH * maxf(brain.height, 1.0)
	if brain.toy_out():
		return maxf(body, 0.5 * brain.toy_width() * BODY_WIDTH * maxf(brain.height, 1.0))
	return body


## How much a mate overlaps another sideways, in pixels (0 or less: they are apart).
static func overlap(a: MateBrain, b: MateBrain) -> float:
	return half_width(a) + half_width(b) - absf(a.foot_x - b.foot_x)


# ---- The kinds of meeting ------------------------------------------------------------------

## Two mates in the same place: sorts out whatever kind of bump it is. [param crowd] is every
## mate, for a flier to find room beside the one it lands on. [param by_hand] is true when either
## is being pushed by a mate carried by the mouse ([method _pushed_by_hand]).
static func _meet(a: MateBrain, b: MateBrain, dt: float, crowd: Array[MateBrain], by_hand: bool) -> void:
	var a_flies := a.state == MateBrain.State.FALL
	var b_flies := b.state == MateBrain.State.FALL
	if a_flies and b_flies:
		_fliers_meet(a, b, dt)
	elif a_flies:
		_flier_hits(a, b, dt, crowd)
	elif b_flies:
		_flier_hits(b, a, dt, crowd)
	elif a.state != MateBrain.State.DRAG or b.state != MateBrain.State.DRAG:
		_ease_apart(a, b, dt, by_hand)


## Two mates that are not in the air (one of them may be carried by the mouse): if they overlap,
## or are closer than [constant GAP], eases them apart, and if they overlap, a mate that walked
## into the other turns round. With [param by_hand] true (either is being pushed by a carried
## mate) they part as quickly as a carried mate pushes.
static func _ease_apart(a: MateBrain, b: MateBrain, dt: float, by_hand: bool) -> void:
	var depth := overlap(a, b)
	var gap := GAP * minf(a.height, b.height)
	if depth + gap <= GAP_SLACK or _overlap_y(a, b) <= 0.0:
		return
	# Which way b is from a. Mates exactly on top of each other part with the first on the left.
	var side := 1 if b.foot_x >= a.foot_x else -1
	var carried := a.state == MateBrain.State.DRAG or b.state == MateBrain.State.DRAG
	if carried:
		side = _carried_side(a, b, side)
	if depth > 0.0:  # (bumping into each other, rather than only closer than the gap)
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
	var rate := CARRIED_EASE_RATE if carried or by_hand else EASE_RATE
	var speed := CARRIED_EASE_SPEED if carried or by_hand else EASE_SPEED
	# How far apart they move this frame, between them.
	var want := minf((depth + gap) * (1.0 - exp(-rate * dt)), speed * maxf(a.height, b.height) * dt) * gentle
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


## Which way [param b] is pushed from [param a] (+1: to the right) when one of the two is carried by
## the mouse: [param side], the way it is from it, unless the carried one has just been swept right
## across the other's middle (it was on the far side of it [constant SWEEP_LOOK_BACK] seconds ago).
## Then the other is pushed on the way the carried one is going, instead of being shoved one way
## while it is met and straight back the other way once its middle is passed.
static func _carried_side(a: MateBrain, b: MateBrain, side: int) -> int:
	var held := a if a.state == MateBrain.State.DRAG else b
	var other := b if held == a else a
	var was := held.foot_x - held.velocity().x * SWEEP_LOOK_BACK
	var then := signf(other.foot_x - was)  # which side of the carried one the other was on
	if then == 0.0 or then == signf(other.foot_x - held.foot_x):
		return side
	return int(then) if other == b else -int(then)


## Which of [param brains] are being pushed by a mate carried by the mouse, directly or through
## the mates in between (1, or 0; [param widths] as in [method step]). Those push the mates they
## are pushed into as quickly as the carried one pushes them ([constant CARRIED_EASE_SPEED]), so a
## carried mate never shoves one mate right through another. Empty when nobody is carried, which
## is nearly always.
static func _pushed_by_hand(brains: Array[MateBrain], widths: PackedFloat64Array) -> PackedByteArray:
	var marks := PackedByteArray()
	for i in range(brains.size()):
		if widths[i] > 0.0 and brains[i].state == MateBrain.State.DRAG:
			marks.resize(brains.size())
			marks[i] = 1
	if marks.is_empty():
		return marks
	# Spread from mate to mate on the floor, through every overlap, until nobody new is reached.
	var spreading := true
	while spreading:
		spreading = false
		for i in range(brains.size()):
			for j in range(i + 1, brains.size()):
				if marks[i] == marks[j] or widths[i] <= 0.0 or widths[j] <= 0.0:
					continue
				var a := brains[i]
				var b := brains[j]
				var pushed := b if marks[i] != 0 else a
				if pushed.on_floor() and overlap(a, b) > 0.0 and _overlap_y(a, b) > 0.0 and same_place(a, b):
					marks[i] = 1
					marks[j] = 1
					spreading = true
	return marks


## [param walker] has run into [param other], which is on [param side] of it (+1: to the right).
## If it was walking that way, it turns round (or stops), and the other one wobbles.
static func _walked_into(walker: MateBrain, other: MateBrain, side: int) -> void:
	if walker.walking_direction() == side:
		walker.walk_blocked(side)
		other.bump(side, 0.45)


## A thrown or falling mate [param flier] meets [param other], which is on the floor or carried by
## the mouse: it comes down on other's head and goes off to the side, or hits it from the side
## and bounces back. [param crowd] is every mate (see [method _land_on_head]).
static func _flier_hits(flier: MateBrain, other: MateBrain, dt: float, crowd: Array[MateBrain]) -> void:
	var speed := flier.velocity()
	# Where the flier was a frame ago, sideways (near enough).
	var dx := flier.foot_x - other.foot_x
	var dx_before := (flier.foot_x - speed.x * dt) - other.foot_x
	var reach := half_width(flier) + half_width(other)
	# So fast that it went right through the other between two frames: clear of it on one side a
	# frame ago, and now level with it or past it? (One that was over the other already and moves
	# across its middle, such as a mate sliding off a head, has not gone through it.)
	var through := dx * dx_before < 0.0 and absf(dx_before) >= reach
	if absf(dx) >= reach - TOUCH_SLACK and not through:
		return
	var top := _top(other)
	if flier.foot_y <= top or flier.foot_y - BODY_HEIGHT * flier.height >= _bottom(other):
		return  # above it or below it
	# Still going up as it comes in from the side, its feet just under the top of the head (by no
	# more than it would rise in another frame, and no more than HEAD_ROOM of the other's height: up
	# to 18 px under a mate 150 px tall): it goes on up over the corner instead of bouncing off it,
	# lifted onto the top keeping its speed, so that it is over the head from now on however long
	# the next frame is (see _rises_over_corner). (A flier moves a long way between two frames, the
	# more so the lower the frame rate, so one whose arc clears the corner can be seen a little under
	# it first.)
	if speed.y < 0.0 and absf(dx_before) >= reach and not through \
			and _rises_over_corner(flier.foot_y - top, speed.y, dt, flier, other):
		flier.fly(Vector2(flier.foot_x, top), speed, flier.own_speed())
		return
	# Coming down on its head: from above it a frame ago, or, coming in from the side, over its
	# corner (see _over_corner). (One that was in the other's body already, having come down where
	# there was no room beside it, is not landing on it again, however fast it now falls.) Where its
	# feet were a frame ago, and how far it fell in that frame: see MateBrain.fall_in_frame.
	var fell := MateBrain.fall_in_frame(speed.y, flier.height, dt)
	var was_y := flier.foot_y - fell
	var from_above := was_y <= top + HEAD_SINK * other.height \
			or (absf(dx_before) >= reach and _over_corner(was_y - top - HEAD_SINK * other.height, fell, other))
	if from_above and speed.y > 0.0 and not through:
		_land_on_head(flier, other, speed, top, dt, crowd)
	else:
		_hit_side(flier, other, speed, dt, dx_before if dx_before != 0.0 else dx)


## True if [param flier], coming in from the side going up at [param rise] pixels a second (less
## than 0), its feet [param below] pixels under the top of [param other]'s head, goes on up over
## the corner rather than hitting the side: no more than [constant HEAD_ROOM] of the other's height
## under it, and no more than it would rise in another frame as long as this one, [param dt]
## seconds (slowing as it goes up), so that its arc clears the corner. (As [method _over_corner]
## is for one coming down.) One further under the top, or near the top of its throw, hits the side.
static func _rises_over_corner(below: float, rise: float, dt: float, flier: MateBrain, other: MateBrain) -> bool:
	var next_rise := -MateBrain.fall_in_frame(rise + MateBrain.GRAVITY_ACCEL * flier.height * dt, flier.height, dt)
	return below <= HEAD_ROOM * other.height and below <= next_rise


## True if a flier that comes in from the side, its feet [param below] pixels under the top of
## [param other]'s head a frame ago (less [constant HEAD_SINK]), having fallen [param fell] pixels
## in the frame since, counts as coming down on the head rather than hitting it from the side: no
## more than [constant HEAD_ROOM] under it, and no more than it fell in that frame, so it was over
## the head the frame before. (One drifting across with hardly any fall, as off the next mate's
## head, hits the side, rather than being lifted up onto the head.)
static func _over_corner(below: float, fell: float, other: MateBrain) -> bool:
	return below <= HEAD_ROOM * other.height and below <= fell


## [param flier] came down on top of [param other], and goes off to whichever side has room for it
## (see [method _side_with_room], which looks at every mate in [param crowd]):
## [br]- Coming down hard ([constant HEAD_BOUNCE_SPEED] or faster), it bounces up and off that way,
##   and the other is squashed a little.
## [br]- Coming down gently, it sits on the head and slides off it that way (the other is squashed
##   a very little), so it never sinks into the other's body: to the side it is nearer, or, thrown
##   along ([method _thrown_along]), the way it is going. As it comes to the edge of the head
##   (within this frame, [param dt] seconds, of sliding off it), it is put down in the room beside
##   the other ([method _room_beside]) and falls straight on from there: so it never slides on
##   past a gap only just wide enough for it, onto the next head and back again. One thrown along
##   flies on from the edge at its own sideways speed instead, falling on from where it is, where
##   that brings it down in the room beside, clear of where it would be put down
##   ([method _lands_clear]). (So a mate walking the same way more quickly soon meets its side and
##   turns round, rather than carrying it along at head height beside it.)
## [br]- Coming down gently while thrown along faster than it would slide off ([constant SLIDE_OFF]),
##   it skims over the head at its own speed instead, the way it was thrown, and flies on past it:
##   as long as there is a gap it fits into somewhere that way, beside this mate or beyond the
##   mates next to it ([method _gap_ahead]). With none, it slides off as one let go of there does.
## [br]- Coming down gently, still thrown along, once it has ridden over heads, thrown along, for
##   [constant SKIM_TIME] in this flight, it goes on off the heads it is over where there is room
##   just past them, the way it is going; otherwise it comes down where it is (not skimming on, nor
##   sent back the way it came), and the others make room for it on the floor. (Caught only by the
##   near corner of a head, slowly, with room behind it, it slides back off that corner as it would
##   with time to spare: see [method _out_of_time].) One no longer thrown along by then (such as one
##   sliding back off a corner) is as one let go of there.
## [br]Where neither side has room (mates packed tight, or a very narrow screen), one coming down
## hard bounces straight up, lower each time, and then, like a gentle one, it comes down where it
## is, and the others make room for it on the floor.
static func _land_on_head(flier: MateBrain, other: MateBrain, speed: Vector2, top: float, dt: float,
		crowd: Array[MateBrain]) -> void:
	# (How fast it came down on the head, whatever the length of the frame: see _speed_at_top.)
	var landing := _speed_at_top(flier, speed.y, top, dt)
	var hard := landing >= HEAD_BOUNCE_SPEED * flier.height
	# How fast it slides off a head (in the bigger one's heights, so a small mate is soon off a big one).
	var slide := SLIDE_OFF * maxf(flier.height, other.height)
	var own := flier.own_speed()
	# (Out of time, the way it is still thrown along. One no longer thrown along by then, such as one
	# sliding back off a corner, counts as let go of there: below.)
	var late := _own_along(flier) if not hard and flier.skim_time() + 0.5 * dt >= SKIM_TIME else 0
	if late != 0:
		_out_of_time(flier, other, speed, top, dt, crowd, slide, late)
		return
	var along := 0 if hard else _thrown_along(flier, other, slide)
	if along != 0 and absf(own) > slide:
		if _gap_ahead(flier, other, along, crowd):
			# Thrown along: it sits on the head only for as long as it takes to skim over it (so it never
			# sinks in), keeping its own speed, rather than being stopped beside it or turned round.
			other.bump(0, 0.3)
			flier.skim(Vector2(flier.foot_x, top), speed.x, dt)
			return
		along = 0  # (with nowhere to come down that way, as one let go of there)
	var nearer := 1 if flier.foot_x >= other.foot_x else -1
	var side := _side_with_room(flier, other, crowd, along if along != 0 else nearer)
	var up := -maxf(landing * BOUNCE, HOP * flier.height)
	if hard:
		other.bump(0, clampf(landing / (8.0 * other.height), 0.3, 1.0))
	if side == 0:
		# Nowhere to go: one coming down hard bounces straight up, lower each time, and then comes
		# down where it is (rather than onto the next mate's head, and from there onto the next).
		# One coming down gently comes down where it is at once, no longer sliding (as when the room
		# it was sliding off towards has just been taken).
		flier.fly(Vector2(flier.foot_x, top if hard else flier.foot_y), Vector2(0.0, up if hard else speed.y))
		return  # (see _hit_side)
	if hard:
		# (Sent the way there is room, it keeps some of its own sideways speed. Bounced off at the least
		# speed, the head gave it all it has: coming down on the next head, it is as if let go of there.)
		var keeps := 0.6 * minf(absf(own), absf(speed.x))
		var least := SLIDE_OFF * flier.height
		flier.fly(Vector2(flier.foot_x, top), Vector2(side * maxf(absf(speed.x) * 0.6, least), up),
				side * keeps if keeps > least else 0.0)
		return
	_slide_off(flier, other, speed, top, dt, crowd, side, side == along, slide)


## How fast (pixels a second) [param flier], falling at [param fall] pixels a second at the end of
## this frame ([param dt] seconds), was falling as its feet came down to [param top], the top of a
## head, during the frame: gravity has sped it up since. So whether it comes down hard on the head,
## and how high it bounces off, goes by the throw, not by how long the frames are.
static func _speed_at_top(flier: MateBrain, fall: float, top: float, dt: float) -> float:
	var gravity := MateBrain.GRAVITY_ACCEL * flier.height
	var since := maxf(flier.foot_y - top, 0.0)  # (how far it has come down past the top)
	return maxf(sqrt(maxf(fall * fall - 2.0 * gravity * since, 0.0)), fall - gravity * dt)


## [param flier], come down gently on [param other]'s head, goes off it towards [param side] (+1:
## the right), where there is room for it (see [method _land_on_head]), sliding off at
## [param slide] pixels a second, or, [param thrown] along that way, at its own speed if that is
## faster. Within this frame ([param dt] seconds) of the edge, it is put down in the room beside
## the other, or, thrown along, flies on from the edge where that brings it down there.
static func _slide_off(flier: MateBrain, other: MateBrain, speed: Vector2, top: float, dt: float,
		crowd: Array[MateBrain], side: int, thrown: bool, slide: float) -> void:
	other.bump(0, 0.3)
	# Thrown along the way it goes off, it crosses the head at least as fast as it slides off and
	# keeps its own speed for when it leaves it; slid off any other way, the head stops its own.
	var own := flier.own_speed()
	var going := maxf(absf(own), slide) if thrown else slide
	# (How far it is from the other's middle, on the side it is going: below 0 while it still has
	# the middle to cross.)
	var out := (flier.foot_x - other.foot_x) * side
	var reach := half_width(flier) + half_width(other)
	if out + going * dt < reach:
		if thrown:
			flier.skim(Vector2(flier.foot_x, top), side * going, dt)
		else:
			flier.fly(Vector2(flier.foot_x, top), Vector2(side * going, 0.0), 0.0)
	elif thrown and _lands_clear(flier, other, side, crowd):
		# Off the edge, flying on at its own speed and falling on from where it is (not put back on
		# top with no fall: so if the other walks after it more quickly, it soon meets its side and
		# turns round, instead of carrying it along beside its head).
		flier.fly(Vector2(other.foot_x + side * reach, flier.foot_y), Vector2(own, speed.y))
	else:
		# Put down beside it, falling straight on as it was (so that if the other walks into it, it is
		# only put back beside it, not lifted up onto the head again, and the other turns round or stops).
		flier.fly(Vector2(_room_beside(flier, other, side, crowd), flier.foot_y), Vector2(0.0, speed.y))


## [param flier] came down gently on [param other]'s head, still thrown along towards [param along]
## (+1: the right; see [method _own_along]), once it had ridden over heads, thrown along, for
## [constant SKIM_TIME] in this flight ([param slide] as in [method _land_on_head]). Caught only by
## the near corner of this head, more slowly than it would slide off ([method _on_near_corner]),
## with room behind it, it slides back off that corner, as one let go of there does (and as it
## would with time to spare: see [method _thrown_along]), rather than riding across a head it has
## only just reached. Otherwise, with room just ahead of it, the way it is going
## ([method _room_just_ahead]), it finishes the heads it is over: across this one, if the room is
## beside it, and off its edge, as one thrown along that way does ([method _slide_off]); or on over
## it, if the room is beside a head further along that it is over too. Otherwise it comes down
## where it is, among them (rather than being sent back the way it came, or skimming on over more
## heads), and they make room for it on the floor. So it never stops dead on the last head of a row
## and drops through it, with the floor beside that head free.
static func _out_of_time(flier: MateBrain, other: MateBrain, speed: Vector2, top: float, dt: float,
		crowd: Array[MateBrain], slide: float, along: int) -> void:
	if _on_near_corner(flier, other, along, slide) and _fits_beside(flier, other, -along, crowd):
		_slide_off(flier, other, speed, top, dt, crowd, -along, false, slide)
		return
	var ahead := _room_just_ahead(flier, other, along, crowd)
	var side := signi(ahead)
	if ahead == 0:
		# (Keeping its own speed, so that it is still thrown along next frame and comes down here too,
		# rather than being taken for one let go of over this head and sent back across it.)
		flier.fly(Vector2(flier.foot_x, flier.foot_y), Vector2(0.0, speed.y), flier.own_speed())
	elif absi(ahead) == 1:  # (the room is beside this head)
		_slide_off(flier, other, speed, top, dt, crowd, side, true, slide)
	else:
		other.bump(0, 0.3)
		flier.skim(Vector2(flier.foot_x, top), side * maxf(absf(flier.own_speed()), slide), dt)


## Whether [param flier], over [param other]'s head and thrown along towards [param side] (+1: the
## right; see [method _own_along]), has room to come down just past the heads it is over, that way:
## [param side] if it fits in beside this head (+1 or -1), twice [param side] if it fits in beside
## the last of the mates beyond it that it is over too (+2 or -2: in a row standing close together,
## it is nearly always over two heads at once), 0 if it has no room there.
static func _room_just_ahead(flier: MateBrain, other: MateBrain, side: int, crowd: Array[MateBrain]) -> int:
	var under := other
	for k in range(crowd.size()):
		var next := _first_in_way(flier, under, side, crowd)
		if not is_nan(_room_up_to(flier, under, side, next)):
			return side if under == other else 2 * side
		if next == null or absf(flier.foot_x - next.foot_x) >= half_width(flier) + half_width(next) - TOUCH_SLACK:
			return 0
		under = next
	return 0


## Which way (+1: the right) [param flier], coming down gently on [param other]'s head, is thrown
## along: the way its own sideways speed goes ([method MateBrain.own_speed]), if that is faster
## than [constant THROWN_ALONG] (less what it has lost while riding over heads thrown along, so
## one that is thrown along as it comes down on a head stays so all the way across). 0 if it is
## not: let go of there (or only slid along by a head). Also 0 for one moving more slowly than it would slide off ([param slide]) that is caught only by
## the near corner of the head, its middle not yet over it: it slides back off that corner, as one
## let go of there does, rather than carrying on over a head it has only just reached. And 0 for
## one that would ride over heads for longer than [constant SKIM_TIME] in all, getting across this
## one at that speed.
static func _thrown_along(flier: MateBrain, other: MateBrain, slide: float) -> int:
	var along := _own_along(flier)
	if along != 0 and absf(flier.own_speed()) <= slide:
		var to_go := (other.foot_x - flier.foot_x) * along + half_width(flier) + half_width(other)
		if _on_near_corner(flier, other, along, slide) or flier.skim_time() + to_go / slide > SKIM_TIME:
			return 0
	return along


## Which way (+1: the right) [param flier] is thrown along: the way its own sideways speed goes
## ([method MateBrain.own_speed]), if that is faster than [constant THROWN_ALONG] (less what it has
## lost while riding over heads thrown along, so one that is thrown along as it comes down on a head
## stays so all the way across). 0 if it is not: let go of there (or only slid along by a head).
static func _own_along(flier: MateBrain) -> int:
	var own := flier.own_speed()
	if absf(own) <= THROWN_ALONG * flier.height * exp(-MateBrain.AIR_DRAG * flier.skim_time()):
		return 0
	return 1 if own > 0.0 else -1


## True if [param flier], thrown along towards [param along] (+1: the right) more slowly than it
## would slide off ([param slide], as in [method _land_on_head]), is caught only by the near corner
## of [param other]'s head, its middle not yet over it. (False with [param along] 0.)
static func _on_near_corner(flier: MateBrain, other: MateBrain, along: int, slide: float) -> bool:
	return along != 0 and absf(flier.own_speed()) <= slide \
			and (flier.foot_x - other.foot_x) * along <= -half_width(other)


## True if [param flier], thrown along fast over [param other]'s head towards [param side] (+1: the
## right), has somewhere to skim on to: a gap it fits into before the screen edge, beside the other
## or beside one of the mates on the floor beyond it, taken in turn (it skims over those standing
## closer together than that). However far along the gap is: if it does not get there within
## [constant SKIM_TIME], it comes down among them on the way (see [method _land_on_head]).
static func _gap_ahead(flier: MateBrain, other: MateBrain, side: int, crowd: Array[MateBrain]) -> bool:
	var under := other
	for k in range(crowd.size()):
		var next := _first_in_way(flier, under, side, crowd)
		if not is_nan(_room_up_to(flier, under, side, next)):
			return true
		if next == null:
			return false
		under = next
	return false


## True if [param flier], going off the edge of [param other]'s head on [param side] (+1: the right)
## at its own sideways speed ([method MateBrain.own_speed]), and falling on from where it is as fast
## as it is falling now, comes down in the room beside the other: further out than it would be put
## down there ([method _room_beside]), and no further than the end of the room (the next mate that
## way, or the screen edge).
static func _lands_clear(flier: MateBrain, other: MateBrain, side: int, crowd: Array[MateBrain]) -> bool:
	var next := _first_in_way(flier, other, side, crowd)
	var put := _room_up_to(flier, other, side, next)
	if is_nan(put):
		return false
	var fall := maxf(flier.floor_y - flier.foot_y, 0.0)
	var falling := maxf(flier.velocity().y, 0.0)
	var gravity := MateBrain.GRAVITY_ACCEL * maxf(flier.height, 1.0)
	var time := (sqrt(falling * falling + 2.0 * gravity * fall) - falling) / gravity
	var carried := absf(flier.own_speed()) * (1.0 - exp(-MateBrain.AIR_DRAG * time)) / MateBrain.AIR_DRAG
	# (Distances out from the other's middle.)
	var lands := half_width(flier) + half_width(other) + carried
	return lands > (put - other.foot_x) * side and lands <= _room_end(flier, other, side, next)


## Which side of [param other] (+1: the right) a flier that comes down on its head goes off to:
## [param first] if it fits there ([method _fits_beside]), otherwise the other side if it fits
## there; 0 if it fits on neither.
static func _side_with_room(flier: MateBrain, other: MateBrain, crowd: Array[MateBrain], first: int) -> int:
	if _fits_beside(flier, other, first, crowd):
		return first
	if _fits_beside(flier, other, -first, crowd):
		return -first
	return 0


## True if [param flier] fits beside [param other] on [param side] (see [method _room_beside]).
static func _fits_beside(flier: MateBrain, other: MateBrain, side: int, crowd: Array[MateBrain]) -> bool:
	return not is_nan(_room_beside(flier, other, side, crowd))


## Where [param flier]'s feet go to stand beside [param other] on [param side] (+1: the right), in
## screen pixels, or NAN if its body does not fit there: between the other and the screen edge, and
## clear of every other mate in [param crowd] that stands on the floor there (or, with gravity off,
## in mid-air anywhere below the flier's head: see [method _first_in_way]). With room to spare it
## goes at [method _spot_beside], [constant GAP] from the other. In a slot too narrow for a gap on
## both sides it goes in the middle (by a screen edge, right up to the edge), and once it has
## landed, the others are eased apart from it on the floor.
static func _room_beside(flier: MateBrain, other: MateBrain, side: int, crowd: Array[MateBrain]) -> float:
	return _room_up_to(flier, other, side, _first_in_way(flier, other, side, crowd))


## [method _room_beside], where [param next] is the first mate in the way there (null: none before
## the screen edge; see [method _first_in_way]).
static func _room_up_to(flier: MateBrain, other: MateBrain, side: int, next: MateBrain) -> float:
	# Distances out from the other's middle, the way the flier goes: touching the other (near), and
	# where the room ends (far: the screen edge, or touching the next mate, which wants a gap of its
	# own, far_gap).
	var near := half_width(flier) + half_width(other)
	var far := _room_end(flier, other, side, next)
	var far_gap := 0.0 if next == null else GAP * minf(flier.height, next.height)
	if not (far >= near - TOUCH_SLACK):
		return NAN
	var gap := GAP * minf(flier.height, other.height)
	if near + gap + far_gap <= far:
		return _spot_beside(flier, other, side)
	return other.foot_x + side * (near + (far - near) * gap / (gap + far_gap))


## How far out from [param other]'s middle towards [param side] (+1: the right), in pixels,
## [param flier]'s feet may go before it touches [param next], the first mate in the way there, or
## reaches the screen edge (with [param next] null).
static func _room_end(flier: MateBrain, other: MateBrain, side: int, next: MateBrain) -> float:
	if next == null:
		return (flier.max_x() - other.foot_x) if side > 0 else (other.foot_x - flier.min_x())
	return (next.foot_x - other.foot_x) * side - half_width(flier) - half_width(next)


## The first mate in [param crowd] in [param flier]'s way beside [param other] on [param side]
## (+1: the right), going out from the other that way: of those standing on the floor there (or,
## with gravity off, in mid-air anywhere below the flier's head), the one it would touch first.
## Null if it would reach the screen edge first.
static func _first_in_way(flier: MateBrain, other: MateBrain, side: int, crowd: Array[MateBrain]) -> MateBrain:
	var reach := half_width(flier)
	var near := reach + half_width(other)
	var far := _room_end(flier, other, side, null)
	var first: MateBrain = null
	var head := _top(flier)
	for mate in crowd:
		if mate == null or mate == flier or mate == other or not mate.on_floor() or not mate.bumps_into_others():
			continue
		if _bottom(mate) <= head or not same_place(mate, flier):
			continue
		var out := (mate.foot_x - other.foot_x) * side
		var clear := reach + half_width(mate)
		if out + clear > near and out - clear < far:  # (in the way, and nearer than the room's end so far)
			far = out - clear
			first = mate
	return first


## Where [param flier]'s feet go to stand beside [param other] on [param side] (+1: the right),
## with [constant GAP] between them, in screen pixels.
static func _spot_beside(flier: MateBrain, other: MateBrain, side: int) -> float:
	return other.foot_x + side * (half_width(flier) + half_width(other) + GAP * minf(flier.height, other.height))


## [param flier] hit [param other] from the side ([param from] below 0: from the left).
## [br]- If it has just run into it (it went in no further than it moved this frame), the two share
##   out their sideways speed (the other slides and wobbles), the flier hops up a little (as hard
##   as it ran into the other itself: one walked into as it comes down, or that only nudged it,
##   does not hop), and it is put back beside the other. A mate walking into it turns round, or
##   stops, as it would on the floor.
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
		# It hops as hard as it ran into the other itself: one that the other ran into (walking into
		# it as it comes down), or that only nudged it, is only pushed aside, and falls on.
		var ran_in := -speed.x * side
		if ran_in >= HOP_LEAST * flier.height:
			after.y = minf(after.y, -HOP * flier.height * minf(1.0, ran_in / (HOP_SPEED * flier.height)))
		other.slide(-push * give_other * side)
		other.bump(int(-side), clampf(-closing / (8.0 * other.height), 0.3, 1.0))
		_walked_into(other, flier, int(side))  # (a mate walking into it turns round, or stops)
	elif closing < 0.0:
		after.x -= closing * side  # no further in: as fast as the other, that way
	var out := depth if just_hit else EASE_SPEED * flier.height * dt
	flier.fly(Vector2(move_toward(flier.foot_x, beside, out), flier.foot_y), after, _own_after(flier, speed.x, after.x))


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
	a.fly(Vector2(a.foot_x - side * need * share_a, a.foot_y), speed_a, _own_after(a, a.velocity().x, speed_a.x))
	b.fly(Vector2(b.foot_x + side * need * (1.0 - share_a), b.foot_y), speed_b, _own_after(b, b.velocity().x, speed_b.x))


## How much of its sideways speed is [param flier]'s own ([method MateBrain.own_speed]) once a bump
## has changed it from [param before] to [param after] (pixels per second): all of the new speed,
## or, if the bump only eased it out and left its speed as it was, as much as before (so a mate
## sliding off a head at a speed the head lent it does not take that speed for its own).
static func _own_after(flier: MateBrain, before: float, after: float) -> float:
	return flier.own_speed() if after == before else after


# ---- Room to walk ----------------------------------------------------------------------------

## Tells every mate on the floor in [param brains] the stretch of floor it can walk along without
## bumping into another ([method MateBrain.set_free_span]): up to the nearest mate on either side
## in the same place, less the room the two bodies need (and [constant GAP]). A walking mate counts
## as being where it is heading already, so two never set off for the same spot; mates carried or
## in the air take no room. [param widths] are the half widths from [method step] (0: left alone).
static func _share_out_floor(brains: Array[MateBrain], widths: PackedFloat64Array) -> void:
	var count := brains.size()
	# Where each mate on the floor is and is heading (its leftmost and rightmost), and how far it
	# can go each way so far. (A mate that is not on the floor, or is left alone, has no width here.)
	var width := widths.duplicate()
	var left := PackedFloat64Array()
	var right := PackedFloat64Array()
	var from_x := PackedFloat64Array()
	var to_x := PackedFloat64Array()
	left.resize(count)
	right.resize(count)
	from_x.resize(count)
	to_x.resize(count)
	for i in range(count):
		if width[i] <= 0.0 or not brains[i].on_floor():
			width[i] = 0.0
			continue
		# (Its walk, or the journey an action is taking it on: see MateBrain.reach().)
		var reach := brains[i].reach()
		left[i] = reach.x
		right[i] = reach.y
		from_x[i] = -INF
		to_x[i] = INF
	for i in range(count):
		if width[i] <= 0.0:
			continue
		var a := brains[i]
		for j in range(i + 1, count):
			if width[j] <= 0.0 or not same_place(a, brains[j]) or not _level(a, brains[j]) or playing_together(a, brains[j]):
				continue
			var b := brains[j]
			var room := width[i] + width[j] + GAP * minf(a.height, b.height)
			# (Of two mates in exactly the same spot the first counts as the one on the left, as in
			# _ease_apart.)
			if b.foot_x >= a.foot_x:
				to_x[i] = minf(to_x[i], left[j] - room)
				from_x[j] = maxf(from_x[j], right[i] + room)
			else:
				from_x[i] = maxf(from_x[i], right[j] + room)
				to_x[j] = minf(to_x[j], left[i] - room)
	for i in range(count):
		if width[i] > 0.0:
			brains[i].set_free_span(from_x[i], to_x[i])


# ---- Bodies ----------------------------------------------------------------------------------

## How heavy a mate is (its body's area, in square pixels): the heavier one gives way less.
static func _mass(brain: MateBrain) -> float:
	return maxf(half_width(brain) * maxf(brain.height, 1.0), 0.01)


## How readily [param brain] gives way when two mates are eased apart: not at all while carried by
## the mouse (or in the air), nor while it fishes (it stands its ground at its pond, and the other
## gives way) or is on a toy (a bed or a trampoline stays put), [constant PARTY_GIVE] while dancing
## in the party, otherwise fully.
static func _give(brain: MateBrain) -> float:
	if not brain.on_floor() or brain.state == MateBrain.State.FISH or brain.toy_out():
		return 0.0
	if brain.in_party():
		return PARTY_GIVE
	return 1.0


## The bottom of [param brain]'s body: its feet, lifted by however high it is jumping (but the floor
## for a mate on a toy, which stands on the floor).
static func _bottom(brain: MateBrain) -> float:
	if brain.toy_out():
		return brain.foot_y
	return brain.foot_y - maxf(0.0, brain.body.y) * brain.height


## The top of [param brain]'s body.
static func _top(brain: MateBrain) -> float:
	return _bottom(brain) - BODY_HEIGHT * brain.height


## How much two mates' bodies overlap up and down, in pixels (0 or less: one is above the other).
static func _overlap_y(a: MateBrain, b: MateBrain) -> float:
	return minf(_bottom(a), _bottom(b)) - maxf(_top(a), _top(b))


## True if two mates standing where their feet are would be level enough to bump into each other:
## their bodies overlap up and down, leaving out any jump (so a dancer in mid-leap still takes its
## room on the floor). Mates on the floor always are; with gravity off, one parked in mid-air
## above another is not.
static func _level(a: MateBrain, b: MateBrain) -> bool:
	return minf(a.foot_y, b.foot_y) > maxf(a.foot_y - BODY_HEIGHT * a.height, b.foot_y - BODY_HEIGHT * b.height)
