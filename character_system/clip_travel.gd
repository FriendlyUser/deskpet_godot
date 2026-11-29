class_name ClipTravel
## Where an action takes the mate while it plays: how far it has got at given times, in
## character heights, with straight lines between (see [ActionClip]).
##
## Distances are as the art is drawn, positive to the right of the picture; shown the other way
## round, the mate goes the other way. The pictures themselves stay centred on the mate, so a clip
## of someone running off shows them running on the spot, and this is what moves them. Written in
## character.json as a list of [code][seconds, distance][/code] pairs:
## [codeblock]
## "action_dash": { "file": "dash.png", "travel": [[1.0, 0], [3.0, -2.5], [5.0, 0]] }
## [/codeblock]

## No action takes the mate further than this from where it started, in heights.
const MAX_HEIGHTS := 20.0
## The most pairs one travel may have (a hand-made file can list one per frame).
const MAX_KEYS := 4000

## The furthest it gets to the left of where it started, as drawn (0 or less).
var min_heights := 0.0
## The furthest it gets to the right of where it started, as drawn (0 or more).
var max_heights := 0.0

var _seconds := PackedFloat64Array()
var _heights := PackedFloat64Array()


## A travel from [param keys], a list of [code][seconds, heights][/code] pairs in any order. Pairs
## that are not two finite numbers, or come before the start, are left out; it always starts at 0
## at time 0. Returns null if no pair is usable.
static func from_pairs(keys: Variant) -> ClipTravel:
	if not keys is Array:
		return null
	var pairs: Array = []
	for key: Variant in keys:
		if pairs.size() >= MAX_KEYS:
			break
		if not (key is Array and (key as Array).size() == 2 and _is_number(key[0]) and _is_number(key[1])):
			continue
		var at := float(key[0])
		var far := float(key[1])
		if is_finite(at) and is_finite(far) and at >= 0.0:
			pairs.append([at, clampf(far, -MAX_HEIGHTS, MAX_HEIGHTS)])
	if pairs.is_empty():
		return null
	pairs.sort_custom(func(a: Array, b: Array) -> bool: return float(a[0]) < float(b[0]))
	if float(pairs[0][0]) > 0.0:
		pairs.push_front([0.0, 0.0])
	var travel := ClipTravel.new()
	for pair: Array in pairs:
		travel._seconds.append(float(pair[0]))
		travel._heights.append(float(pair[1]))
		travel.min_heights = minf(travel.min_heights, float(pair[1]))
		travel.max_heights = maxf(travel.max_heights, float(pair[1]))
	return travel


## Where it ends up, in heights.
func end_heights() -> float:
	return _heights[_heights.size() - 1]


## How far the mate has got, in heights, [param seconds] into the action.
func at(seconds: float) -> float:
	var count := _seconds.size()
	if seconds <= _seconds[0]:
		return _heights[0]
	if seconds >= _seconds[count - 1]:
		return _heights[count - 1]
	var next := _seconds.bsearch(seconds, false)  # the first time after "seconds"
	var span := _seconds[next] - _seconds[next - 1]
	if span <= 0.0:
		return _heights[next]
	return lerpf(_heights[next - 1], _heights[next], (seconds - _seconds[next - 1]) / span)


## The pairs, as character.json has them.
func to_pairs() -> Array:
	var list: Array = []
	for i in range(_seconds.size()):
		list.append([_seconds[i], _heights[i]])
	return list


static func _is_number(value: Variant) -> bool:
	return value is float or value is int
