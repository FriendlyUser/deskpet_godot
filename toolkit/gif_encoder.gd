class_name GifEncoder
## Writes animated GIF files, in plain GDScript (no plugins, no external programs).
##
## [codeblock]
## var options := GifEncoder.Options.new()
## options.transparent = true
## var bytes := GifEncoder.encode(frames, durations, options)   # frames: Array[Image]
## var problem := GifEncoder.save(frames, durations, "user://exports/walk.gif", options)
## [/codeblock]
## [param durations] are seconds per frame, the same as everywhere else in the toolkit.
##
## [b]How a GIF works, briefly.[/b] A GIF has a palette of at most 256 colours, and every frame
## is a grid of palette numbers, squeezed with LZW compression. So writing one takes three steps:
## [br]1. [b]Choose the palette[/b] ([method _build_palette]): count the colours used in every frame
##   and split them into up to 255 groups of similar colours ("median cut"); each group's
##   average becomes one palette colour. One more entry is kept for "see-through".
## [br]2. [b]Map every pixel[/b] to its nearest palette colour ([method _indices_of]).
## [br]3. [b]Compress[/b] each frame ([method _lzw]) and write the blocks the GIF format wants.
##
## GIF transparency is all or nothing: a pixel is either see-through or solid. Pixels less
## opaque than [member Options.alpha_threshold] become see-through; the rest are solid. Soft
## edges therefore look best over a background colour like the one they will be shown on, which
## is what [member Options.transparent] = false (with a [member Options.background]) gives.

## Settings for [method encode].
class Options:
	## True keeps the see-through parts see-through. False paints everything over [member background].
	var transparent := true
	## The colour behind the frames when [member transparent] is false.
	var background := Color.WHITE
	## Pixels less opaque than this (0-255) become see-through, when [member transparent] is true.
	var alpha_threshold := 128
	## How many times the animation plays: 0 = for ever, 1 = once, 2 = twice...
	var loop_count := 0
	## The most colours in the palette (2-256, one fewer when [member transparent] is true).
	var max_colors := 256


## The most pixels sampled to choose the palette. More is slower and hardly any better.
const PALETTE_SAMPLES := 400000
## The shortest frame time a GIF can show reliably, in hundredths of a second. (Browsers slow
## down anything shorter to a tenth of a second.)
const MIN_DELAY_CS := 2


## Encodes [param frames] as an animated GIF and saves it to [param path].
## Returns "" if it worked, otherwise what went wrong.
static func save(frames: Array[Image], durations: PackedFloat64Array, path: String, options: Options = null) -> String:
	var bytes := encode(frames, durations, options)
	if bytes.is_empty():
		return "There were no frames to save."
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return "Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())]
	file.store_buffer(bytes)
	file.close()
	return ""


## Encodes [param frames] (shown for [param durations] seconds each) as an animated GIF.
## Frames of different sizes are placed at the top left of a canvas big enough for all of
## them. Returns the file's bytes (empty if there are no frames). Safe to call on a
## background thread.
static func encode(frames: Array[Image], durations: PackedFloat64Array, options: Options = null) -> PackedByteArray:
	if options == null:
		options = Options.new()
	if frames.is_empty():
		return PackedByteArray()

	# 1. Every frame as RGBA on a canvas of the same size (over the background, if wanted).
	var width := 1
	var height := 1
	for frame in frames:
		width = maxi(width, frame.get_width())
		height = maxi(height, frame.get_height())
	width = mini(width, 65535)
	height = mini(height, 65535)
	var canvases: Array[PackedByteArray] = []
	for frame in frames:
		canvases.append(_prepare(frame, width, height, options))

	# 2. The palette, and a quick way to find each colour's place in it.
	var threshold := clampi(options.alpha_threshold, 1, 255) if options.transparent else 0
	var max_colors := clampi(options.max_colors, 2, 256) - (1 if options.transparent else 0)
	var built := _build_palette(canvases, threshold, max_colors)
	var palette: PackedByteArray = built[0]  # r, g, b, r, g, b...
	var lookup: PackedInt32Array = built[1]  # 15-bit colour -> palette index (-1 = not yet known)
	@warning_ignore("integer_division")
	var colours := palette.size() / 3
	var transparent_index := colours if options.transparent else -1
	var used := colours + (1 if options.transparent else 0)
	# The palette in the file must have 2, 4, 8 ... 256 entries.
	var bits := 1
	while (1 << bits) < used:
		bits += 1
	var table := palette.duplicate()
	table.resize((1 << bits) * 3)  # the extra entries (and the see-through one) are black

	# 3. The file: header, palette, "loop" note, then each frame.
	var out := PackedByteArray()
	out.append_array("GIF89a".to_ascii_buffer())
	_u16(out, width)
	_u16(out, height)
	out.append(0x80 | ((bits - 1) << 4) | (bits - 1))  # has a palette; its size
	out.append(maxi(transparent_index, 0))  # background colour index
	out.append(0)  # pixel aspect ratio: square
	out.append_array(table)
	if options.loop_count != 1:
		# The NETSCAPE2.0 block says how often to repeat: 0 means for ever.
		out.append_array(PackedByteArray([0x21, 0xFF, 0x0B]))
		out.append_array("NETSCAPE2.0".to_ascii_buffer())
		out.append_array(PackedByteArray([0x03, 0x01]))
		_u16(out, 0 if options.loop_count <= 0 else options.loop_count - 1)
		out.append(0)

	var min_code_size := maxi(2, bits)
	# Every frame's pixels, as palette indices packed with LZW: most of the work, and each frame
	# is done by itself, so several are done at a time. Each thread keeps its own copy of the
	# colour lookup, which it fills in as it meets colours the palette sampling did not see.
	var packed := Parallel.map_parts(canvases, func(part: Array) -> Array:
		var own_lookup := lookup.duplicate()
		var done := []
		for canvas: PackedByteArray in part:
			done.append(_lzw(_indices_of(canvas, palette, own_lookup, threshold, transparent_index), min_code_size))
		return done)

	var elapsed := 0.0  # seconds, so rounding to hundredths never drifts over a long clip
	var written_cs := 0
	for i in range(canvases.size()):
		elapsed += maxf(durations[i] if i < durations.size() else 0.1, 0.0)
		var delay := maxi(MIN_DELAY_CS, roundi(elapsed * 100.0) - written_cs)
		written_cs += delay
		# Graphic Control Extension: how long to show the frame, and which index is see-through.
		# Disposal 2 ("clear to background") stops see-through frames piling up on each other.
		out.append_array(PackedByteArray([0x21, 0xF9, 0x04]))
		out.append(((2 if options.transparent else 1) << 2) | (1 if options.transparent else 0))
		_u16(out, mini(delay, 65535))
		out.append(maxi(transparent_index, 0))
		out.append(0)
		# Image Descriptor: the frame covers the whole canvas, no palette of its own.
		out.append(0x2C)
		_u16(out, 0)
		_u16(out, 0)
		_u16(out, width)
		_u16(out, height)
		out.append(0)
		out.append(min_code_size)
		_sub_blocks(out, packed[i])
	out.append(0x3B)  # the end
	return out


## The frame as RGBA bytes on a [param width] x [param height] canvas.
static func _prepare(frame: Image, width: int, height: int, options: Options) -> PackedByteArray:
	var source := frame.duplicate() as Image
	if source.is_compressed():
		source.decompress()
	if source.has_mipmaps():
		source.clear_mipmaps()
	if source.get_format() != Image.FORMAT_RGBA8:
		source.convert(Image.FORMAT_RGBA8)
	var area := Rect2i(0, 0, mini(source.get_width(), width), mini(source.get_height(), height))
	var canvas := Image.create_empty(width, height, false, Image.FORMAT_RGBA8)
	if options.transparent:
		canvas.blit_rect(source, area, Vector2i.ZERO)
	else:
		var solid := options.background
		solid.a = 1.0
		canvas.fill(solid)
		canvas.blend_rect(source, area, Vector2i.ZERO)  # proper alpha blending, done by Godot
	return canvas.get_data()


## Chooses up to [param max_colors] colours for every frame, by "median cut" on 15-bit colours
## (5 bits each of red, green and blue). Returns [palette bytes, lookup table].
static func _build_palette(canvases: Array[PackedByteArray], threshold: int, max_colors: int) -> Array:
	# Count how often each 15-bit colour is used, and add up its exact colours for averaging.
	var counts := PackedInt64Array()
	counts.resize(32768)
	var sum_r := PackedInt64Array()
	sum_r.resize(32768)
	var sum_g := PackedInt64Array()
	sum_g.resize(32768)
	var sum_b := PackedInt64Array()
	sum_b.resize(32768)
	var total := 0
	for data in canvases:
		@warning_ignore("integer_division")
		total += data.size() / 4
	var step := maxi(1, ceili(float(total) / PALETTE_SAMPLES)) * 4
	for data in canvases:
		for o in range(0, data.size(), step):
			if data[o + 3] < threshold:
				continue
			var r := data[o]
			var g := data[o + 1]
			var b := data[o + 2]
			var key := ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)
			counts[key] += 1
			sum_r[key] += r
			sum_g[key] += g
			sum_b[key] += b

	# The colours actually used.
	var keys := PackedInt32Array()
	for key in range(32768):
		if counts[key] > 0:
			keys.append(key)
	if keys.is_empty():
		keys.append(0)  # an entirely see-through animation still needs one colour
		counts[0] = 1

	# Split the colours into boxes until there are enough, always splitting the box that
	# spans the widest range of colour (weighted by how many pixels it covers). Each box is
	# measured once, when it is made: [score, axis to split along].
	var boxes: Array[PackedInt32Array] = [keys]
	var measures: Array = [_measure(keys, counts)]
	while boxes.size() < max_colors:
		var best := -1
		var best_score := 0.0
		for i in range(boxes.size()):
			var score: float = measures[i][0]
			if score > best_score:
				best_score = score
				best = i
		if best < 0:
			break  # every box holds a single colour: nothing left to split
		var halves := _split(boxes[best], measures[best][1], counts)
		boxes[best] = halves[0]
		measures[best] = _measure(halves[0], counts)
		boxes.append(halves[1])
		measures.append(_measure(halves[1], counts))

	# Each box becomes one palette colour: the average of the pixels in it.
	var palette := PackedByteArray()
	var lookup := PackedInt32Array()
	lookup.resize(32768)
	lookup.fill(-1)
	for i in range(boxes.size()):
		var n := 0
		var r := 0
		var g := 0
		var b := 0
		for key in boxes[i]:
			n += counts[key]
			r += sum_r[key]
			g += sum_g[key]
			b += sum_b[key]
			lookup[key] = i
		n = maxi(n, 1)
		palette.append(clampi(roundi(float(r) / n), 0, 255))
		palette.append(clampi(roundi(float(g) / n), 0, 255))
		palette.append(clampi(roundi(float(b) / n), 0, 255))
	return [palette, lookup]


## How much [param box] deserves splitting, and along which channel: [score, axis]
## (axis 0 = red, 1 = green, 2 = blue). The score is the widest spread of colour times the
## square root of the pixels covered; a box of one colour scores 0 and is never split.
static func _measure(box: PackedInt32Array, counts: PackedInt64Array) -> Array:
	if box.size() < 2:
		return [0.0, 0]
	var r_lo := 31
	var r_hi := 0
	var g_lo := 31
	var g_hi := 0
	var b_lo := 31
	var b_hi := 0
	var population := 0
	for key in box:
		var r := (key >> 10) & 31
		var g := (key >> 5) & 31
		var b := key & 31
		r_lo = mini(r_lo, r)
		r_hi = maxi(r_hi, r)
		g_lo = mini(g_lo, g)
		g_hi = maxi(g_hi, g)
		b_lo = mini(b_lo, b)
		b_hi = maxi(b_hi, b)
		population += counts[key]
	var axis := 0
	var spread := r_hi - r_lo
	if g_hi - g_lo > spread:
		axis = 1
		spread = g_hi - g_lo
	if b_hi - b_lo > spread:
		axis = 2
		spread = b_hi - b_lo
	return [float(spread) * sqrt(float(maxi(population, 1))), axis]


## Splits [param box] in two along [param axis], at the point where half the pixels are on
## each side. Both halves always get at least one colour.
static func _split(box: PackedInt32Array, axis: int, counts: PackedInt64Array) -> Array:
	var shift := 10 - axis * 5
	var per_value := PackedInt64Array()
	per_value.resize(32)
	var population := 0
	var lowest := 31
	var highest := 0
	for key in box:
		var v := (key >> shift) & 31
		per_value[v] += counts[key]
		population += counts[key]
		lowest = mini(lowest, v)
		highest = maxi(highest, v)
	# The value at which half the pixels have been passed, kept below the highest value so
	# the upper half is never empty.
	var cut := lowest
	var running := 0
	for v in range(lowest, highest):
		running += per_value[v]
		cut = v
		if running * 2 >= population:
			break
	var low := PackedInt32Array()
	var high := PackedInt32Array()
	for key in box:
		if ((key >> shift) & 31) <= cut:
			low.append(key)
		else:
			high.append(key)
	return [low, high]


## Turns RGBA bytes into palette indices.
static func _indices_of(data: PackedByteArray, palette: PackedByteArray, lookup: PackedInt32Array,
		threshold: int, transparent_index: int) -> PackedByteArray:
	@warning_ignore("integer_division")
	var count := data.size() / 4
	var out := PackedByteArray()
	out.resize(count)
	var o := 0
	for i in range(count):
		if transparent_index >= 0 and data[o + 3] < threshold:
			out[i] = transparent_index
		else:
			var r := data[o]
			var g := data[o + 1]
			var b := data[o + 2]
			var key := ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)
			var index := lookup[key]
			if index < 0:
				# A colour the palette sampling did not see: find the nearest one, once for each
				# 15-bit colour. (For the middle of that colour's cell rather than for whichever
				# pixel came first, so the answer is the same whatever order the frames go in.)
				index = _nearest(palette, ((r >> 3) << 3) | 4, ((g >> 3) << 3) | 4, ((b >> 3) << 3) | 4)
				lookup[key] = index
			out[i] = index
		o += 4
	return out


## The palette index whose colour is closest to (r, g, b).
static func _nearest(palette: PackedByteArray, r: int, g: int, b: int) -> int:
	var best := 0
	var best_distance := 1 << 30
	@warning_ignore("integer_division")
	var colours := palette.size() / 3
	for i in range(colours):
		var dr := palette[i * 3] - r
		var dg := palette[i * 3 + 1] - g
		var db := palette[i * 3 + 2] - b
		var distance := dr * dr * 3 + dg * dg * 4 + db * db * 2  # eyes are most sensitive to green
		if distance < best_distance:
			best_distance = distance
			best = i
	return best


## Compresses palette indices with GIF's variable-length LZW. The timing of growing the code
## size follows the GIF specification (and every common decoder): the encoder grows it just
## before adding the first table entry that needs the extra bit.
static func _lzw(indices: PackedByteArray, min_code_size: int) -> PackedByteArray:
	var out := PackedByteArray()
	var clear_code := 1 << min_code_size
	var eoi_code := clear_code + 1
	var code_size := min_code_size + 1
	var next_code := eoi_code + 1
	# The table maps (code so far, next index) to a code. Rather than emptying it whenever it
	# fills up, each entry is stamped with a "generation", and a new generation starts afresh.
	var codes := PackedInt32Array()
	codes.resize(1 << 20)
	var stamps := PackedInt32Array()
	stamps.resize(1 << 20)
	var generation := 1

	var bits := 0     # bits waiting to be written, lowest first
	var bit_count := 0
	bits |= clear_code << bit_count
	bit_count += code_size
	if indices.is_empty():
		indices = PackedByteArray([0])
	var prefix := int(indices[0])
	for i in range(1, indices.size()):
		var k := int(indices[i])
		var key := (prefix << 8) | k
		if stamps[key] == generation:
			prefix = codes[key]
			continue
		bits |= prefix << bit_count
		bit_count += code_size
		while bit_count >= 8:
			out.append(bits & 0xFF)
			bits >>= 8
			bit_count -= 8
		if next_code == 4096:
			# The table is full: tell the decoder to start again, and do the same.
			bits |= clear_code << bit_count
			bit_count += code_size
			while bit_count >= 8:
				out.append(bits & 0xFF)
				bits >>= 8
				bit_count -= 8
			next_code = eoi_code + 1
			code_size = min_code_size + 1
			generation += 1
		else:
			if next_code >= (1 << code_size):
				code_size += 1
			stamps[key] = generation
			codes[key] = next_code
			next_code += 1
		prefix = k
	bits |= prefix << bit_count
	bit_count += code_size
	bits |= eoi_code << bit_count
	bit_count += code_size
	while bit_count > 0:
		out.append(bits & 0xFF)
		bits >>= 8
		bit_count -= 8
	return out


## Appends [param data] as GIF "sub-blocks" (a length byte, then up to 255 bytes), ending
## with an empty block.
static func _sub_blocks(out: PackedByteArray, data: PackedByteArray) -> void:
	var at := 0
	while at < data.size():
		var length := mini(255, data.size() - at)
		out.append(length)
		out.append_array(data.slice(at, at + length))
		at += length
	out.append(0)


## Appends a 16-bit number, low byte first.
static func _u16(out: PackedByteArray, value: int) -> void:
	out.append(value & 0xFF)
	out.append((value >> 8) & 0xFF)
