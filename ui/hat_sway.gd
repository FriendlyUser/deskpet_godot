class_name HatSway
## How a mate's hat moves on its head while the mate moves ([HatArt], [method MateView._add_hat]).
##
## A hat used to be fixed to the head like a sticker: it went exactly where the head went, in the
## same frame, and never tipped. On a picture buddy the head's place is read from each of its
## pictures ([HatSpots]), a few pixels to one side or the other from one to the next, so the hat
## slid about on the head as the buddy walked.
##
## Here the hat has a little weight, in two ways.
## [br]- [b]It does not jump from one picture's place to the next's[/b] ([member slip], [method
##   slip_by]): it glides there, in a tenth of a second or so, so the few pixels the head's place
##   jumps about by are smoothed away while the nod of a walk still shows.
## [br]- [b]It is held to its place on the head by a spring[/b] ([member lag], [method step]), so it
##   follows the head a moment late: left behind as the mate sets off, carried on a little as it
##   stops, pressed down as it lands and lifted as it falls, rocking gently as the mate walks. What
##   it is behind by shows as the hat moved part of that way, tipped over the rest (its top is
##   behind by more than its brim), and squashed or stretched a little: see [method placed].
## [br]It all settles in about half a second.
##
## [b]A mate at rest wears its hat as before.[/b] Once the hat has caught up it is [i]settled[/i]:
## [member lag] and [member slip] are exactly zero, the hat is exactly where it always was, and the
## mate is drawn no more often than without this. Only the head's own movement stirs it: a mate
## standing about gives it none for its breathing pictures, so its hat stays settled.

## How fast the spring is (radians a second: about four swings a second) and how soon they die away
## (1 would be no swinging at all).
const SPRING := 26.0
const DAMPING := 0.42
## How long (seconds) the hat takes to pick up the head's steady speed: a mate walking at an even
## pace wears its hat upright, not trailing behind it.
const PICKS_UP := 0.12
## The furthest the hat is ever behind, in character heights.
const FURTHEST := 0.05
## How much of that the whole hat moves by, sideways and down onto the head; and up off it (less: it
## must not leave the head).
const SLIDES := 0.6
const LIFTS := 0.3
## The most it tips, in degrees; and a hat lower than this (character heights) tips as one this tall.
const TIPS := 11.0
const LOW := 0.3
## How much it squashes for each height it is pressed down by (and stretches, lifted), and the most.
const SQUASHES := 1.6
const SQUASHED := 0.1
## The hat is settled once it is within this of its place (heights), and it and the head are within
## this of one speed (heights a second): a third of a pixel at most, for a mate 150 pixels tall.
const SETTLED := 0.002
const SETTLED_SPEED := 0.05
## A head that moves more than this in one frame (heights) has been put somewhere else (another
## screen, a new place in the room), and a frame longer than this (seconds) was a pause: the hat
## goes with it, settled.
const PUT_ELSEWHERE := 1.0
const PAUSE := 0.25
## The spring is worked out in steps no longer than this (seconds), however long the frame.
const STEP := 1.0 / 120.0
## How fast the hat glides to where a new picture has the head (radians a second, with no swinging:
## most of the way in a tenth of a second), and the furthest it is ever from there, in character
## heights: to the side or down onto the head, and up off it (less: it must not leave the head).
const GLIDES := 24.0
const SLIPS := 0.04
const SLIPS_UP := 0.02

## Where the hat is from where the head has it, in character heights, on the screen (x right, y
## down). Zero while it is settled.
var lag := Vector2.ZERO

## Where the hat's place on the head is from where the mate's picture has it, in character heights,
## in the character's own drawing (as [method CharacterBase.hat_spot]: x right, y down, before it is
## turned to face the other way). Zero while it is settled.
var slip := Vector2.ZERO

# How fast the hat goes and the head's speed as the hat has picked it up, in heights a second.
var _speed := Vector2.ZERO
var _head_speed := Vector2.ZERO
# How fast the slip changes, in heights a second.
var _slip_speed := Vector2.ZERO


## True while the hat is not where the head has it: the mate is then drawn as it moves.
func swaying() -> bool:
	return lag != Vector2.ZERO or slip != Vector2.ZERO


## Puts the hat where the head has it, at once: for a mate put somewhere else, or another hat.
func settle() -> void:
	lag = Vector2.ZERO
	slip = Vector2.ZERO
	_speed = Vector2.ZERO
	_head_speed = Vector2.ZERO
	_slip_speed = Vector2.ZERO


## Moves time on by [param delta] seconds, in which the picture's place for the hat moved by [param
## moved] (character heights, in the character's own drawing): the hat stays where it was and glides
## there. (For a mate at rest, nothing: its hat goes with its pictures as it always did, once it has
## glided to where they have it.)
func slip_by(delta: float, moved: Vector2) -> void:
	if delta <= 0.0:
		return
	if delta > PAUSE or not moved.is_finite():
		slip = Vector2.ZERO
		_slip_speed = Vector2.ZERO
		return
	slip -= moved
	var steps := clampi(ceili(delta / STEP), 1, 32)
	var dt := delta / steps
	for _i in range(steps):
		_slip_speed += (-GLIDES * GLIDES * slip - 2.0 * GLIDES * _slip_speed) * dt
		slip += _slip_speed * dt
	var far := slip.length()
	if far > SLIPS:
		slip *= SLIPS / far
	if slip.y < -SLIPS_UP:
		slip.y = -SLIPS_UP
	if far < SETTLED and _slip_speed.length() < SETTLED_SPEED:
		slip = Vector2.ZERO
		_slip_speed = Vector2.ZERO


## Moves time on by [param delta] seconds, in which the hat's place on the head moved by [param
## moved] (character heights, on the screen): everything the hat should feel. (The mate's travel,
## its jumps and the way it leans and spins, always; where its pictures have its head, glided to as
## [method slip_by] has it, only while it is on the move.)
func step(delta: float, moved: Vector2) -> void:
	if delta <= 0.0:
		return
	if delta > PAUSE or moved.length() > PUT_ELSEWHERE or not moved.is_finite():
		lag = Vector2.ZERO
		_speed = Vector2.ZERO
		_head_speed = Vector2.ZERO
		return
	var steps := clampi(ceili(delta / STEP), 1, 32)
	var dt := delta / steps
	var head := moved / delta
	var picked_up := 1.0 - exp(-dt / PICKS_UP)
	for _i in range(steps):
		_head_speed += (head - _head_speed) * picked_up
		_speed += (-SPRING * SPRING * lag + 2.0 * DAMPING * SPRING * (_head_speed - _speed)) * dt
		lag += (_speed - head) * dt
	var far := lag.length()
	if far > FURTHEST:
		# As far behind as it gets: it goes along with the head from here.
		lag *= FURTHEST / far
		var outward := lag / FURTHEST
		var leaving := (_speed - head).dot(outward)
		if leaving > 0.0:
			_speed -= outward * leaving
	elif far < SETTLED and (_speed - _head_speed).length() < SETTLED_SPEED and (head - _head_speed).length() < SETTLED_SPEED:
		lag = Vector2.ZERO
		_speed = _head_speed


## The hat's transform [param xform] (the one that puts it on the head: see [method HatArt.place])
## with [param swayed] of its [member lag] (1 all of it, 0 none): moved, tipped about the middle of
## its base, and squashed. [param h] is the character's height in pixels and [param tall] the hat's,
## in character heights. Exactly [param xform] with no lag. (Its [member slip] is in where
## [param xform] has the hat already: see [method MateView._add_hat].)
func placed(xform: Transform2D, h: float, tall: float, swayed: float = 1.0) -> Transform2D:
	if lag == Vector2.ZERO or swayed <= 0.0:
		return xform
	var behind := lag * swayed
	var up := xform.basis_xform(Vector2(0.0, -1.0))
	if up.length_squared() < 0.000001:
		return xform
	up = up.normalized()
	var side := Vector2(-up.y, up.x)
	var across := behind.dot(side)
	var pressed := behind.dot(-up)
	# The middle of the hat is behind by all of the lag: its base by a part of it, and the rest is
	# the hat tipping over. (A low hat, a bow or a ring of flowers, would have to tip right over for
	# that: it tips as far as a hat LOW heights tall, and no hat further than TIPS.)
	var tip := clampf(rad_to_deg((1.0 - SLIDES) * across / (0.5 * maxf(tall, LOW))), -TIPS, TIPS)
	var shift := side * across * SLIDES + (-up) * pressed * (SLIDES if pressed > 0.0 else LIFTS)
	var squash := clampf(pressed * SQUASHES, -SQUASHED, SQUASHED)
	var base := xform.origin
	return Transform2D(deg_to_rad(tip), base + shift * h) * Transform2D(0.0, -base) * xform \
			* Transform2D(Vector2(1.0 + 0.5 * squash, 0.0), Vector2(0.0, 1.0 - squash), Vector2.ZERO)
