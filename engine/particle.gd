class_name Particle
## One little effect sprite: a music note, a star, a heart, a "Z", a piece of confetti, a ring
## on the floor, a treat being eaten or a crumb from it, or a leaf (from a bush in hide and seek).
##
## Positions are in [b]screen pixels[/b], so a particle stays where it was thrown while the
## mate moves on. Sizes are in character heights, so effects scale with the mate.

## The kinds of particle the renderer knows how to draw.
enum Kind { NOTE, STAR, HEART, ZZZ, CONFETTI, RING, TREAT, CRUMB, LEAF }

var kind: Kind = Kind.STAR
## Position in screen pixels.
var x := 0.0
var y := 0.0
## Velocity in pixels per second.
var vx := 0.0
var vy := 0.0
## Downward acceleration in pixels per second squared.
var gravity := 0.0
## Seconds left to live.
var life := 1.0
## How many seconds it lived for in total.
var max_life := 1.0
## Rotation in radians, and how fast it changes per second.
var rot := 0.0
var vrot := 0.0
## Size in character heights.
var size := 0.05
var color := Color.WHITE
## Phase offset for the sideways drift of floating particles.
var wobble := 0.0
## For a treat: which one (its place in [constant MateBrain.TREATS]), and how many bites have
## been taken out of it (each makes it smaller).
var variant := 0
var bites := 0


## 0 when the particle is born, 1 when it disappears.
func age() -> float:
	return 1.0 - life / max_life
