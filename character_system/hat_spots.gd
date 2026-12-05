class_name HatSpots
## Where a hat sits on a picture buddy's head ([HatArt], [method CharacterBase.hat_spot]), found in
## its pictures as they are loaded.
##
## A picture buddy's head moves about from one frame to the next (a breath, a bob, a hop in a dance),
## so each frame is looked at as it is loaded ([method find], from [SpritePackLoader], on the thread
## loading it), while its picture is still in memory: once it is a texture on the graphics card it is
## gone from here. What is found is kept with the clip ([member SpriteClip.hats]): three numbers a
## frame. Each frame's place is found twice, on the drawing as a whole and on the buddy's own piece of
## it, and [method steady] picks between them, frame by frame, so that the hat stays on the head: past
## a ball it juggles, a moon rising behind it, lightning striking it, or its own head flying off.
## A pack can put right what it finds for a clip in character.json ("hats", see [Rule]), and say
## where its buddy spins round like a coin, so that the hat turns round with it.

## The drawing is looked at in about this many rows per character height (a few pixels at a time).
const ROWS := 64.0
## A pixel at least this opaque (out of 255) is part of the drawing...
const SOLID := 128
## ...and one at most this opaque is empty space. (In between: a soft glow, or see-through glass or
## ice, which is part of the buddy but not something to rest a hat on.)
const EMPTY := 24
## Something less than this tall (in character heights) with at least [constant GAP] of empty
## space below it is floating above the buddy (a ball it juggles, a note, a sparkle), not its head.
const RUN := 0.06
const GAP := 0.03
## Anything sticking up that is narrower than this (in heights) is not the head: a sword held up,
## ears, horns, a tuft or the tips of a flame.
const THIN := 0.16
## The middle of the head is the middle of what is within this much (heights) of its top...
const BAND := 0.1
## ...and its width is measured this far below its top. (Ears or a bun of hair can make that too
## wide or too narrow for a hat: "hatWidth" in character.json then says how wide.)
const DEPTH := 0.06
## A frame whose head is further than this (heights) from where it is in both the frame before and
## the frame after, while those two agree, was misread: it is put between them (see [method steady]).
const JUMP := 0.07
## How far (heights) a head can move from one frame to the next and still be the same head (as far
## again for each frame in between where nothing was found), and for how many frames in a row a hat
## stays where it was when every place found jumps further than that.
const STEP := 0.12
const HOLD := 6
## The narrowest a hat gets in a frame where the buddy turns round ([member Rule.turn]), as a share
## of its width: where the buddy is seen edge on.
const EDGE_ON := 0.12
## How far down from its top (heights) the buddy's width is measured, as it turns round (see
## [method breadth]): its head, and not a sword held out lower down.
const BREADTH_BAND := 0.25


## Where a hat would sit on the drawing in [param cell] (one frame as it is kept, before its smaller
## copies are made), found twice: on the drawing as a whole, and on the buddy's own piece of it (the
## biggest piece of it all joined together, which leaves out a moon rising behind it, lightning, a
## ball in the air...). Each is the middle of the top of the head (x, y) and how wide the head is just
## below that (z), in the cell's pixels, with x NAN when nothing is found. Which of the two is the
## head is up to the frames round it ([method steady]): a head that flies off, as Frankie's does, is
## followed. [param unit] is how many of the cell's pixels make one character height, and anything
## sticking up that is narrower than [param thin] of a height is not the top of the head ([constant
## THIN] unless the pack says).
## [br]How: the top of the drawing is found in columns a few pixels apart, from above, passing over
## anything small floating above it; anything thinner than [param thin] sticking up is then taken off
## that outline (a morphological opening, along it); the head's top is the highest part left, and its
## middle the middle of what is near that top. The buddy's own piece is found on a grid twice as
## coarse. It all takes about half a millisecond a frame (from a third of one to nearly one, by how
## big the buddy's pictures are), once, as the frame is loaded; a build without hats does not look
## at all (see [SpritePackLoader]).
static func find(cell: Image, unit: float, thin: float = THIN) -> PackedVector3Array:
	var spots := PackedVector3Array([Vector3(NAN, NAN, NAN), Vector3(NAN, NAN, NAN)])
	var w := cell.get_width()
	var h := cell.get_height()
	if w < 2 or h < 2 or unit < 4.0 or cell.get_format() != Image.FORMAT_RGBA8 or cell.has_mipmaps():
		return spots
	var data := cell.get_data()  # RGBA bytes, row by row: every 4th one is alpha
	var step := maxi(1, floori(unit / ROWS))
	var cols := ceili(float(w) / step)
	var run := maxi(step, roundi(RUN * unit))
	var gap := maxi(step, roundi(GAP * unit))
	# The top of the drawing as a whole in each column (h: nothing in it), passing over small things
	# floating above it.
	var whole := PackedInt32Array()
	whole.resize(cols)
	for c in range(cols):
		var x := mini(c * step + (step >> 1), w - 1)
		var y := 0
		var first := h
		while y < h:
			if data[(y * w + x) * 4 + 3] < SOLID:
				y += step
				continue
			var end := y + step
			while end < h and end - y < run and data[(end * w + x) * 4 + 3] >= SOLID:
				end += step
			if end - y >= run or end >= h:
				first = y
				break
			var clear := end
			while clear < h and clear - end < gap and data[(clear * w + x) * 4 + 3] <= EMPTY:
				clear += step
			if clear - end < gap and clear < h:
				first = y  # (not much empty space below it: part of the buddy after all)
				break
			y = clear
		whole[c] = first
	spots[0] = _head_top(data, w, h, whole, step, unit, thin)
	# The top of the buddy itself: the biggest piece of the drawing, all of it joined together.
	var grid := step * 2
	var joined := _main_piece_tops(data, w, h, grid)
	spots[1] = _head_top(data, w, h, joined, grid, unit, thin)
	return spots


## How wide the top of the buddy's own piece of the drawing in [param cell] is (the biggest piece of
## it all joined together, as in [method find]: what reaches up to within [constant BREADTH_BAND] of
## its highest point), in the cell's pixels: in a frame where it spins round like a coin, how far
## round it is (see [member Rule.turn]). NAN for a cell [method find] cannot look at, or an empty one.
static func breadth(cell: Image, unit: float) -> float:
	var w := cell.get_width()
	var h := cell.get_height()
	if w < 2 or h < 2 or unit < 4.0 or cell.get_format() != Image.FORMAT_RGBA8 or cell.has_mipmaps():
		return NAN
	var grid := 2 * maxi(1, floori(unit / ROWS))
	var tops := _main_piece_tops(cell.get_data(), w, h, grid)
	var top := h
	for each in tops:
		top = mini(top, each)
	if top >= h:
		return NAN
	var reach := top + roundi(BREADTH_BAND * unit)
	var count := 0
	for each in tops:
		if each <= reach:
			count += 1
	return count * grid


## The top of the biggest piece of the drawing in [param data] ([param w] by [param h] RGBA pixels)
## in every [param grid]th column, looking at every [param grid]th pixel: the pieces are what is
## solid and joined together (corners count), found row by row as runs of solid pixels that touch
## runs in the row above. [param h] for a column the piece is not in.
static func _main_piece_tops(data: PackedByteArray, w: int, h: int, grid: int) -> PackedInt32Array:
	var cols := ceili(float(w) / grid)
	var rows := ceili(float(h) / grid)
	var first := PackedInt32Array()  # each run: its first column, last column and row
	var last := PackedInt32Array()
	var row_of := PackedInt32Array()
	var parent := PackedInt32Array()
	var above := PackedInt32Array()  # the runs in the row above
	for r in range(rows):
		var y := mini(r * grid + (grid >> 1), h - 1)
		var here := PackedInt32Array()
		var c := 0
		while c < cols:
			if data[(y * w + mini(c * grid + (grid >> 1), w - 1)) * 4 + 3] < SOLID:
				c += 1
				continue
			var start := c
			while c < cols and data[(y * w + mini(c * grid + (grid >> 1), w - 1)) * 4 + 3] >= SOLID:
				c += 1
			var id := first.size()
			first.append(start)
			last.append(c - 1)
			row_of.append(r)
			parent.append(id)
			for other in above:
				if first[other] <= c and last[other] >= start - 1:
					var a := _root(parent, id)
					var b := _root(parent, other)
					if a != b:
						parent[maxi(a, b)] = mini(a, b)
			here.append(id)
		above = here
	# The biggest piece, by how many cells it covers.
	var sizes := {}
	var biggest := -1
	for id in range(first.size()):
		var root := _root(parent, id)
		sizes[root] = int(sizes.get(root, 0)) + last[id] - first[id] + 1
		if biggest < 0 or int(sizes[root]) > int(sizes[biggest]):
			biggest = root
	var tops := PackedInt32Array()
	tops.resize(cols)
	tops.fill(h)
	for id in range(first.size()):
		if _root(parent, id) != biggest:
			continue
		var y := row_of[id] * grid + (grid >> 1)
		for k in range(first[id], last[id] + 1):
			tops[k] = mini(tops[k], y)
	return tops


## The first of the runs joined to run [param id] (see [method _main_piece_tops]), from [param parent].
static func _root(parent: PackedInt32Array, id: int) -> int:
	while parent[id] != id:
		id = parent[id]
	return id


## The middle of the top of the head (x, y) and how wide it is (z), in pixels of the frame
## [param data] ([param w] by [param h] RGBA pixels), from the top of the drawing in every [param step]th column
## ([param tops]; see [method find] for the rest). NAN when there is nothing.
static func _head_top(data: PackedByteArray, w: int, h: int, tops: PackedInt32Array, step: int, unit: float,
		thin: float) -> Vector3:
	var cols := tops.size()
	var outline := _without_thin(tops, maxi(1, roundi(thin * 0.5 * unit / step)), h)
	var top := h
	for c in range(cols):
		top = mini(top, outline[c])
	if top >= h:
		return Vector3(NAN, NAN, NAN)
	# The middle of the head: of what is near its top, the higher the more it counts.
	var band := BAND * unit
	var sum := 0.0
	var weight := 0.0
	for c in range(cols):
		var near := top + band - outline[c]
		if outline[c] < h and near > 0.0:
			sum += c * near
			weight += near
	var centre := sum / weight
	var middle := clampi(roundi(centre), 0, cols - 1)
	var x := clampf(centre * step + (step >> 1), 0.0, w - 1.0)
	# Its top there, to the pixel: of the columns round the middle, half as far each way as the
	# thinnest head, the one in the middle of the way up (so a thin spike there does not count),
	# looking only just above and below where the outline has it.
	var from := maxi(0, outline[middle] - 2 * step)
	var to := mini(h, outline[middle] + 2 * step)
	var spread := maxi(1, roundi(thin * 0.25 * unit))
	var found := PackedInt32Array()
	for each in range(maxi(0, roundi(x) - spread), mini(w, roundi(x) + spread + 1), maxi(1, step >> 1)):
		var y := from
		while y < to and data[(y * w + each) * 4 + 3] < SOLID:
			y += 1
		found.append(y)
	found.sort()
	var y := found[found.size() >> 1] if not found.is_empty() else outline[middle]
	if y >= to:
		y = outline[middle]
	# How wide the head is a little way down.
	var depth := mini(h, outline[middle] + roundi(DEPTH * unit))
	var left := middle
	while left > 0 and outline[left - 1] <= depth:
		left -= 1
	var right := middle
	while right < cols - 1 and outline[right + 1] <= depth:
		right += 1
	return Vector3(x, y, (right - left + 1) * step)


## The outline [param tops] (the top of the drawing in each column, [param none] for an empty one)
## without what sticks up and is narrower than [param r] columns each way: each column's top is the
## lowest top of the columns round it (past the edges counts as empty), then the highest of those
## round it (a morphological opening, along the outline).
static func _without_thin(tops: PackedInt32Array, r: int, none: int) -> PackedInt32Array:
	var cols := tops.size()
	var lowest := PackedInt32Array()
	lowest.resize(cols)
	for c in range(cols):
		var most := none if c < r or c + r >= cols else 0
		for k in range(maxi(0, c - r), mini(cols, c + r + 1)):
			most = maxi(most, tops[k])
		lowest[c] = most
	var outline := PackedInt32Array()
	outline.resize(cols)
	for c in range(cols):
		var least := none
		for k in range(maxi(0, c - r), mini(cols, c + r + 1)):
			least = mini(least, lowest[k])
		outline[c] = least
	return outline


## Where the hat goes in each frame of a clip, from the two places found in each ([param found], two
## per frame, see [method find]): the top of the buddy itself, while it carries on from the frame
## before; or else the top of the drawing as a whole, if that does (a head flying off, as Frankie's
## does, keeps its hat); or else, when both jump at once, the place in the frame before, for up to
## [constant HOLD] frames (something was joined to its head for a moment: a moon rising behind it,
## say), and then wherever the head has gone (of the two, the one nearer where it usually is), but
## for a jump down, which is followed at once (a dive: nothing is left up where the head was). The
## first frame takes the one nearer [param home], where the head is when the buddy stands about, in
## character heights from the feet at [param anchor] (the drawing as a whole when that is not known
## yet: in the idle clip itself). Then a frame that was misread on its own is put right: one whose
## head is more than [constant JUMP] heights from where it is in both the frames round it, while those
## two agree, is put between them. (The clip goes round: the first frame's neighbour before it is the
## last.) [param unit] is how many pixels make one character height.
static func steady(found: PackedVector3Array, unit: float, anchor: Vector2, home: Vector2) -> PackedVector3Array:
	var n := found.size() >> 1
	var picked := PackedVector3Array()
	picked.resize(n)
	var near := STEP * unit
	var last := Vector3(NAN, NAN, NAN)
	if home.is_finite():
		last = Vector3(anchor.x + home.x * unit, anchor.y + home.y * unit, 0.0)
	var held := 0
	var since := 1  # how many frames ago the place in last was found
	for i in range(n):
		var whole := found[2 * i]
		var joined := found[2 * i + 1]
		var spot := joined if joined.is_finite() else whole
		# (A head can have gone further in the frames where nothing was found.)
		var reach := near * since
		if not last.is_finite():
			spot = whole if whole.is_finite() else joined
		elif i == 0:
			if whole.is_finite() and (not joined.is_finite() or _apart(whole, last) < _apart(joined, last)):
				spot = whole
		elif joined.is_finite() and _apart(joined, last) <= reach:
			spot = joined
		elif whole.is_finite() and _apart(whole, last) <= reach:
			spot = whole
		elif spot.is_finite() and spot.y - last.y > absf(spot.x - last.x):
			pass  # (Further down: nothing is left up where it was, so the hat goes down with the head.)
		elif held < HOLD and spot.is_finite():
			picked[i] = last
			held += 1
			continue
		elif home.is_finite() and whole.is_finite() and joined.is_finite():
			# (Held as long as it may be: wherever the head is now, the one nearer where it usually is.)
			var usual_place := Vector3(anchor.x + home.x * unit, anchor.y + home.y * unit, 0.0)
			spot = whole if _apart(whole, usual_place) < _apart(joined, usual_place) else joined
		held = 0
		picked[i] = spot
		if spot.is_finite():
			last = spot
			since = 1
		else:
			since += 1
	var out := picked.duplicate()
	if n < 3:
		return out
	var jump := JUMP * unit
	for i in range(n):
		var before := picked[(i + n - 1) % n]
		var after := picked[(i + 1) % n]
		var here := picked[i]
		if not (before.is_finite() and after.is_finite()):
			continue
		var between := (before + after) * 0.5
		if not here.is_finite() or (_apart(before, after) <= jump and _apart(here, between) > jump):
			out[i] = between
	return out


## How wide the head is in frame [param i] of what [method find] found in a clip's frames
## ([param found], two places a frame): on the buddy's own piece if it was found there, else on the
## drawing as a whole; NAN if neither found it.
static func _head_width(found: PackedVector3Array, i: int) -> float:
	var joined := found[2 * i + 1]
	if joined.is_finite():
		return joined.z
	var whole := found[2 * i]
	return whole.z if whole.is_finite() else NAN


## The middle one of [param numbers] once they are in order, leaving out NANs; NAN if none is left.
static func _middle_of(numbers: PackedFloat32Array) -> float:
	var kept := PackedFloat32Array()
	for each in numbers:
		if not is_nan(each):
			kept.append(each)
	if kept.is_empty():
		return NAN
	kept.sort()
	return kept[kept.size() >> 1]


## How far apart the places [param a] and [param b] are (x and y only).
static func _apart(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.y - b.y).length()


## Where the hat usually sits in [param clip] (the middle one of its frames' places, across and up
## and down each), in character heights from the feet, x right and y down; NAN if it has none.
static func usual(clip: SpriteClip) -> Vector2:
	var xs := PackedFloat32Array()
	var ys := PackedFloat32Array()
	for spot in clip.hats:
		if spot.is_finite():
			xs.append(spot.x)
			ys.append(spot.y)
	if xs.is_empty() or clip.content_height <= 0.0:
		return Vector2(NAN, NAN)
	xs.sort()
	ys.sort()
	var unit := clip.content_height
	return Vector2((xs[xs.size() >> 1] - clip.anchor_x) / unit, (ys[ys.size() >> 1] - clip.anchor_y) / unit)


## How the hats of one clip are put right ("hats" in character.json, an entry in braces): the place
## found in each frame moved, tilted or sized, or the hat left off, held where it was, or turned
## round with the buddy, for some of its frames (counting from 0). What is found in those frames is
## left out when the hats are steadied ([method blanked]). See [member SpriteCharacter.hats].
class Rule:
	extends RefCounted
	## Added to the place found, in character heights: x forward, y up.
	var shift := Vector2.ZERO
	## How far the hat tilts forward, in degrees.
	var tilt := 0.0
	## How wide it is, in heights (0: the character's own [member CharacterBase.hat_width]).
	var width := 0.0
	## Frames with no hat: each a first and a last frame.
	var hide: Array[Vector2i] = []
	## Frames where the hat stays where it is in the frame before them (the buddy cartwheels under it,
	## or something is held up over its head): each a first and a last frame.
	var hold: Array[Vector2i] = []
	## Frames where the buddy turns round, as a card would (it spins round like a coin), and the top of
	## its head is hard to find as it is seen from the side: the hat goes straight from where it is in
	## the frame before them to where it is in the frame after them ([method turned]) and turns round
	## with the buddy, narrowing as it does ([method turns_of]). Each a first and a last frame.
	var turn: Array[Vector2i] = []

	## The frame whose place the hat takes in frame [param i] of a clip of [param count] frames: -1 for
	## none.
	func frame_for(i: int, count: int) -> int:
		for each in hide:
			if i >= each.x and i <= each.y:
				return -1
		for each in hold:
			if i >= each.x and i <= each.y:
				return (each.x - 1 + count) % maxi(1, count)
		return i

	## What [method HatSpots.find] found in a clip's frames ([param found], two places a frame) without
	## what it found in the frames where the hat is left off, held or turned round ([member hide],
	## [member hold], [member turn]), for [method HatSpots.steady]: what is in the way of the head
	## there (bats, a sword swung over it, the buddy seen edge on) would mislead it about the frames
	## round them.
	func blanked(found: PackedVector3Array) -> PackedVector3Array:
		var out := found.duplicate()
		var n := found.size() >> 1
		for ranges: Array[Vector2i] in [hide, hold, turn]:
			for each in ranges:
				for i in range(maxi(0, each.x), mini(n - 1, each.y) + 1):
					out[2 * i] = Vector3(NAN, NAN, NAN)
					out[2 * i + 1] = Vector3(NAN, NAN, NAN)
		return out

	## The places [param hats] of a clip's frames ([member SpriteClip.hats]) with those in the frames
	## where the buddy turns round ([member turn]) put on the straight line from the place in the frame
	## before them to the place in the frame after them (the clip goes round: the frame before the
	## first is the last). Where only one of those two has a place, that one; where neither does, they
	## are left as they are.
	func turned(hats: PackedVector3Array) -> PackedVector3Array:
		var n := hats.size()
		var out := hats.duplicate()
		for each in turn:
			var first := maxi(0, each.x)
			var last := mini(n - 1, each.y)
			if first > last:
				continue
			var before := hats[(first - 1 + n) % n]
			var after := hats[(last + 1) % n]
			if not before.is_finite():
				before = after
			if not after.is_finite():
				after = before
			if not before.is_finite():
				continue
			for i in range(first, last + 1):
				out[i] = before.lerp(after, float(i - first + 1) / (last - first + 2))
		return out

	## How wide the hat is in each frame of a clip, as a share of its width: 1, but in the frames where
	## the buddy turns round ([member turn]), where it is as narrow as the buddy is there compared with
	## the clip's other frames: as the top of the buddy ([method HatSpots.breadth], [param breadths]),
	## or as its head where one is found by the hat's place in that frame ([param hats], after [method
	## turned]; what [method HatSpots.find] found is [param found], two places a frame), whichever
	## is narrower; never narrower than [constant HatSpots.EDGE_ON]. [param unit] is how many pixels
	## make one character height. Empty when no frames turn.
	func turns_of(found: PackedVector3Array, breadths: PackedFloat32Array, hats: PackedVector3Array,
			unit: float) -> PackedFloat32Array:
		var n := breadths.size()
		var shares := PackedFloat32Array()
		if turn.is_empty() or n == 0 or found.size() < 2 * n or hats.size() < n:
			return shares
		var turning := PackedByteArray()
		turning.resize(n)
		for each in turn:
			for i in range(maxi(0, each.x), mini(n - 1, each.y) + 1):
				turning[i] = 1
		# How wide the head and the buddy usually are: in the frames where it does not turn (or in all
		# of them, if it turns in all of them).
		var all_turn := turning.count(0) == 0
		var heads := PackedFloat32Array()
		var bodies := PackedFloat32Array()
		for i in range(n):
			if turning[i] == 0 or all_turn:
				heads.append(HatSpots._head_width(found, i))
				bodies.append(breadths[i])
		var head := HatSpots._middle_of(heads)
		var body := HatSpots._middle_of(bodies)
		shares.resize(n)
		shares.fill(1.0)
		var near := HatSpots.STEP * unit
		for i in range(n):
			if turning[i] == 0:
				continue
			var share := breadths[i] / body if body > 0.0 and not is_nan(breadths[i]) else HatSpots.EDGE_ON
			for candidate: Vector3 in [found[2 * i + 1], found[2 * i]]:
				if candidate.is_finite() and HatSpots._apart(candidate, hats[i]) <= near:
					if head > 0.0:
						share = minf(share, candidate.z / head)
					break
			shares[i] = clampf(share, HatSpots.EDGE_ON, 1.0)
		return shares
