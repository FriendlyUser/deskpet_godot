class_name ParticleSystem
## Keeps track of a mate's particles, moves them along and removes them when they expire.

## The most particles alive at once; extra ones are simply not added.
const MAX := 180

## The bright party colours used for notes, sparkles and confetti.
## Use [method neon] to get one of them as a [Color].
const NEON := [
	Color("#ff5fd2"), Color("#3cf2ff"), Color("#ffe45c"), Color("#8cff7a"), Color("#ff8a5c"), Color("#b69cff"),
]

## Every living particle.
var items: Array[Particle] = []


## Colour number [param index] of [constant NEON], wrapping round past the end.
static func neon(index: int) -> Color:
	return NEON[posmod(index, NEON.size())]


## Adds a particle, unless there are already [constant MAX] of them.
func add(p: Particle) -> void:
	if items.size() < MAX:
		items.append(p)


## True while there is a particle that moves quickly: anything but the "Z"s that float slowly
## up from a sleeping mate. Only quick ones keep the frame-rate governor at full speed (see
## [method MateStage.activity]); a sleeping mate's Zs are drawn smoothly enough at its slow rate.
func any_quick() -> bool:
	for p in items:
		if p.kind != Particle.Kind.ZZZ:
			return true
	return false


## Moves every particle on by [param dt] seconds and removes the ones that have expired.
func update(dt: float) -> void:
	# Walk backwards so removing an item does not skip the next one.
	for i in range(items.size() - 1, -1, -1):
		var p := items[i]
		p.life -= dt
		if p.life <= 0.0:
			items.remove_at(i)
			continue
		p.vy += p.gravity * dt
		p.x += p.vx * dt
		p.y += p.vy * dt
		p.rot += p.vrot * dt
		if p.kind == Particle.Kind.CONFETTI or p.kind == Particle.Kind.LEAF:
			# Air resistance makes confetti and leaves flutter down instead of dropping like a stone.
			p.vx *= exp(-1.6 * dt)
			p.vy *= exp(-1.2 * dt)


## Removes every particle at once.
func clear() -> void:
	items.clear()
