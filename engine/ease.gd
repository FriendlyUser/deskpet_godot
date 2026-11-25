class_name Ease
## Small maths helpers shared by the dance moves, the brain and the renderer.
##
## Every function here is [code]static[/code], so you call it on the class itself and never
## need to create an object first:
## [codeblock]
## var smooth := Ease.in_out(0.25)   # 0.15625
## var wave := Ease.sin_turns(0.25)  # 1.0, a quarter of the way round a full circle
## [/codeblock]
##
## Most of these take a "progress" value [code]t[/code] that runs from 0 (start) to 1 (end)
## and return a reshaped progress value. They are what make the motion look springy and
## natural instead of robotic.

## Multiply degrees by this to get radians ([code]PI / 180[/code]).
const DEG := PI / 180.0


## Keeps [param t] inside 0..1.
static func clamp01(t: float) -> float:
	return clampf(t, 0.0, 1.0)


## The fractional part of a number: [code]frac(3.25)[/code] is [code]0.25[/code].
## Handy for "how far through the current beat are we?".
static func frac(t: float) -> float:
	return t - floorf(t)


## Maps [param t] from the range [param a]..[param b] onto 0..1, clamped.
## [code]span(t, 2, 4)[/code] is 0 until t reaches 2, then climbs to 1 as t reaches 4.
static func span(t: float, a: float, b: float) -> float:
	return clamp01((t - a) / (b - a))


## Smooth start and smooth stop ("smoothstep").
static func in_out(t: float) -> float:
	t = clamp01(t)
	return t * t * (3.0 - 2.0 * t)


## Like [method in_out], but with a stronger acceleration and braking.
static func in_out_cubic(t: float) -> float:
	t = clamp01(t)
	if t < 0.5:
		return 4.0 * t * t * t
	return 1.0 - pow(-2.0 * t + 2.0, 3.0) / 2.0


## Starts fast, then slows down to a gentle stop.
static func out_cubic(t: float) -> float:
	t = clamp01(t)
	var u := 1.0 - t
	return 1.0 - u * u * u


## Starts slowly, then speeds up.
static func in_cubic(t: float) -> float:
	t = clamp01(t)
	return t * t * t


## Overshoots the end a little and settles back: a snappy "pop" into place.
static func out_back(t: float) -> float:
	t = clamp01(t)
	var c1 := 1.70158
	var c3 := c1 + 1.0
	var u := t - 1.0
	return 1.0 + c3 * u * u * u + c1 * u * u


## Sine of a value measured in whole turns (1.0 = one full cycle).
## [code]sin_turns(beat)[/code] completes one wave every beat.
static func sin_turns(turns: float) -> float:
	return sin(turns * TAU)


## Cosine of a value measured in whole turns (1.0 = one full cycle).
static func cos_turns(turns: float) -> float:
	return cos(turns * TAU)


## Half a sine wave: goes 0 → 1 → 0 as [param t] goes 0 → 1. Perfect for a hop.
static func arc(t: float) -> float:
	return sin(clamp01(t) * PI)


## Exponential decay that starts at 1 when [param t] is 0 and fades towards 0.
## Returns 0 before [param t] reaches 0. [param rate] says how quickly it fades.
static func decay(t: float, rate: float) -> float:
	if t < 0.0:
		return 0.0
	return exp(-t * rate)


## Wraps an angle in degrees into the range (-180, 180].
static func wrap_degrees(d: float) -> float:
	d = fmod(d, 360.0)
	if d > 180.0:
		d -= 360.0
	if d <= -180.0:
		d += 360.0
	return d
