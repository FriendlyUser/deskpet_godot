class_name GifDecoder
## Reads animated GIF files, in plain GDScript. Godot itself cannot open GIFs, so this is what
## lets people drop a GIF straight onto a mate, into the inbox or into Buddy Studio: the
## importer ([BuddyImporter]) turns it into a sprite sheet the app can load.
##
## [codeblock]
## var result = GifDecoder.decode_file("C:/Downloads/dance.gif")
## if result is String:
##     print("Could not read it: ", result)
## else:
##     var gif: GifDecoder.Decoded = result
##     print(gif.frames.size(), " frames, ", gif.total_seconds(), " seconds")
## [/codeblock]
##
## Every frame comes back as a whole picture the size of the GIF, exactly as a browser would
## show it at that moment: GIFs often store only the part of each frame that changed, and say
## how to clear it afterwards ("disposal"), and all of that is worked out here.

## The most frames read from one GIF (the app's limit for one animation is the same).
const MAX_FRAMES := 400
## GIFs larger than this many pixels are refused (16 megapixels).
const MAX_PIXELS := 16000000
## The most pixels all the frames together may have: what fits in one sprite sheet the app
## can read back (see [constant SpritePackLoader.MAX_PIXELS]). Every frame is kept as a whole
## picture, so without this a few kilobytes of GIF could ask for tens of gigabytes of memory.
const MAX_TOTAL_PIXELS := SpritePackLoader.MAX_PIXELS


## A decoded GIF.
class Decoded:
	## Every frame, RGBA, all the same size.
	var frames: Array[Image] = []
	## How long each frame is shown, in seconds.
	var durations := PackedFloat64Array()
	var width := 0
	var height := 0
	## How often the GIF says to play: 0 = for ever, 1 = once (no "loop" note), 2 = twice...
	var loop_count := 1
	## True if frames past [constant MAX_FRAMES] were left out.
	var truncated := false

	## How long one run of the animation takes, in seconds.
	func total_seconds() -> float:
		var t := 0.0
		for d in durations:
			t += d
		return t


## Reads the GIF at [param path]. Returns an [GifDecoder.Decoded], or a [String] saying what went wrong.
static func decode_file(path: String) -> Variant:
	if not FileAccess.file_exists(path):
		return "File not found: %s" % path
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.is_empty():
		return "Could not read %s" % path.get_file()
	var result: Variant = decode(bytes)
	if result is String:
		return "%s: %s" % [path.get_file(), result]
	return result


## True if [param bytes] start like a GIF file.
static func is_gif(bytes: PackedByteArray) -> bool:
	if bytes.size() < 6:
		return false
	var signature := bytes.slice(0, 6).get_string_from_ascii()
	return signature == "GIF87a" or signature == "GIF89a"


## Decodes a GIF held in memory. Returns an [GifDecoder.Decoded], or a [String] saying what went wrong.
## Safe to call on a background thread.
static func decode(bytes: PackedByteArray) -> Variant:
	if not is_gif(bytes) or bytes.size() < 13:
		return "This is not a GIF file."
	var n := bytes.size()
	var gif := Decoded.new()
	gif.width = _u16(bytes, 6)
	gif.height = _u16(bytes, 8)
	if gif.width <= 0 or gif.height <= 0:
		return "The GIF says it is %d x %d pixels." % [gif.width, gif.height]
	if gif.width * gif.height > MAX_PIXELS:
		return "The GIF is too large (%d x %d pixels)." % [gif.width, gif.height]
	var flags := bytes[10]
	var pos := 13
	var global_palette := PackedByteArray()
	if flags & 0x80:
		var size := 2 << (flags & 7)
		if pos + size * 3 > n:
			return "The file ends in the middle of its colour table."
		global_palette = bytes.slice(pos, pos + size * 3)
		pos += size * 3

	# 1. Every frame's place, colours and packed pixels, read without unpacking them yet.
	var parts: Array[Dictionary] = []
	# What the next frame's Graphic Control Extension said (it applies to one frame only).
	var transparent := -1
	var delay_cs := 0
	var disposal := 0

	while pos < n:
		var block := bytes[pos]
		pos += 1
		if block == 0x3B:
			break  # the end of the file
		elif block == 0x21:
			# An extension: graphic control (timing and transparency), the "loop" note, or
			# something unimportant (comments, plain text) that is skipped.
			if pos >= n:
				break
			var label := bytes[pos]
			pos += 1
			if label == 0xF9 and pos + 5 <= n and bytes[pos] >= 4:
				var packed := bytes[pos + 1]
				disposal = (packed >> 2) & 7
				delay_cs = _u16(bytes, pos + 2)
				transparent = bytes[pos + 4] if (packed & 1) else -1
			elif label == 0xFF and pos + 12 <= n and bytes[pos] == 11:
				var app := bytes.slice(pos + 1, pos + 12).get_string_from_ascii()
				# NETSCAPE2.0 (or ANIMEXTS1.0): sub-block 1 holds the repeat count, 0 = for ever.
				if (app == "NETSCAPE2.0" or app == "ANIMEXTS1.0") and pos + 17 <= n and bytes[pos + 13] == 1:
					var repeats := _u16(bytes, pos + 14)
					gif.loop_count = 0 if repeats == 0 else repeats + 1
			pos = _skip_sub_blocks(bytes, pos)
		elif block == 0x2C:
			if pos + 9 > n:
				break
			if parts.size() >= MAX_FRAMES:
				gif.truncated = true
				break
			var left := _u16(bytes, pos)
			var top := _u16(bytes, pos + 2)
			var fw := _u16(bytes, pos + 4)
			var fh := _u16(bytes, pos + 6)
			var image_flags := bytes[pos + 8]
			pos += 9
			var palette := global_palette
			if image_flags & 0x80:
				var size := 2 << (image_flags & 7)
				if pos + size * 3 > n:
					break
				palette = bytes.slice(pos, pos + size * 3)
				pos += size * 3
			if pos >= n:
				break
			var min_code_size := bytes[pos]
			pos += 1
			var data := PackedByteArray()
			pos = _read_sub_blocks(bytes, pos, data)
			if fw * fh > MAX_PIXELS:
				return "A frame of the GIF is too large."
			if (parts.size() + 1) * gif.width * gif.height > MAX_TOTAL_PIXELS:
				@warning_ignore("integer_division")
				return "The GIF is too big to turn into a buddy: its frames are %d x %d pixels, which leaves room for %d of them. Make it smaller or shorter." % [
					gif.width, gif.height, MAX_TOTAL_PIXELS / (gif.width * gif.height)]
			parts.append({"left": left, "top": top, "width": fw, "height": fh, "palette": palette,
				"data": data, "min_code_size": min_code_size, "interlaced": (image_flags & 0x40) != 0,
				"transparent": transparent, "delay_cs": delay_cs, "disposal": disposal})
			transparent = -1
			delay_cs = 0
			disposal = 0
		else:
			break  # not a block a GIF may contain: stop at what was read so far

	if parts.is_empty():
		return "No pictures were found in the GIF."

	# 2. The pixels of every frame, unpacked several frames at a time: that is most of the work,
	# and each frame's are unpacked by themselves.
	var unpacked := Parallel.map(parts, func(part: Dictionary) -> PackedByteArray:
		var fw: int = part["width"]
		var fh: int = part["height"]
		var indices := _lzw_decode(part["data"], part["min_code_size"], fw * fh)
		return _deinterlace(indices, fw, fh) if part["interlaced"] else indices)

	# 3. The picture as it stands, built up frame by frame (RGBA bytes): each frame is painted
	# over what the ones before it left, so this goes in order.
	var canvas := PackedByteArray()
	canvas.resize(gif.width * gif.height * 4)
	for i in range(parts.size()):
		var part := parts[i]
		var left: int = part["left"]
		var top: int = part["top"]
		var fw: int = part["width"]
		var fh: int = part["height"]
		var after: int = part["disposal"]  # what to do once the frame has been shown
		var shown_cs: int = part["delay_cs"]
		var before := canvas.duplicate() if after == 3 else PackedByteArray()
		_paint(canvas, gif.width, gif.height, unpacked[i], left, top, fw, fh, part["palette"], part["transparent"])
		unpacked[i] = PackedByteArray()  # done with
		# A copy, so painting the next frame cannot change this one.
		gif.frames.append(Image.create_from_data(gif.width, gif.height, false, Image.FORMAT_RGBA8, canvas.duplicate()))
		# Browsers show a frame time of 0 or 1 hundredth of a second as a tenth of a second.
		gif.durations.append(0.1 if shown_cs <= 1 else shown_cs / 100.0)
		# Clear up after the frame, as it asked.
		if after == 2:
			_clear(canvas, gif.width, gif.height, left, top, fw, fh)
		elif after == 3:
			canvas = before
	return gif


## Copies one frame's pixels onto the canvas, leaving its see-through pixels alone.
static func _paint(canvas: PackedByteArray, width: int, height: int, indices: PackedByteArray,
		left: int, top: int, fw: int, fh: int, palette: PackedByteArray, transparent: int) -> void:
	@warning_ignore("integer_division")
	var colours := palette.size() / 3
	var x_end := mini(left + fw, width)
	var y_end := mini(top + fh, height)
	for y in range(top, y_end):
		var row := (y - top) * fw
		var o := (y * width + left) * 4
		for x in range(left, x_end):
			var index := indices[row + x - left]
			if index != transparent and index < colours:
				canvas[o] = palette[index * 3]
				canvas[o + 1] = palette[index * 3 + 1]
				canvas[o + 2] = palette[index * 3 + 2]
				canvas[o + 3] = 255
			o += 4


## Makes a rectangle of the canvas see-through (disposal method 2, as browsers do it).
static func _clear(canvas: PackedByteArray, width: int, height: int, left: int, top: int, fw: int, fh: int) -> void:
	var x_end := mini(left + fw, width)
	var y_end := mini(top + fh, height)
	for y in range(top, y_end):
		var o := (y * width + left) * 4
		for x in range(left, x_end):
			canvas[o] = 0
			canvas[o + 1] = 0
			canvas[o + 2] = 0
			canvas[o + 3] = 0
			o += 4


## Undoes GIF's interlacing, which stores rows in four passes: every 8th row from row 0, every
## 8th from row 4, every 4th from row 2, then every 2nd from row 1.
static func _deinterlace(indices: PackedByteArray, width: int, height: int) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(indices.size())
	var source_row := 0
	for pass_start_step in [[0, 8], [4, 8], [2, 4], [1, 2]]:
		var y: int = pass_start_step[0]
		while y < height:
			var from := source_row * width
			var to := y * width
			for x in range(width):
				if from + x < indices.size():
					out[to + x] = indices[from + x]
			source_row += 1
			y += pass_start_step[1]
	return out


## Decompresses GIF LZW data into [param pixel_count] palette indices. Damaged data stops the
## frame early (the rest stays index 0) rather than failing the whole file.
static func _lzw_decode(data: PackedByteArray, min_code_size: int, pixel_count: int) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(pixel_count)
	if min_code_size < 1 or min_code_size > 11:
		return out
	var clear_code := 1 << min_code_size
	var eoi_code := clear_code + 1
	var code_size := min_code_size + 1
	var mask := (1 << code_size) - 1
	var next_code := eoi_code + 1
	# The table: each code is an earlier code ("prefix") plus one more index ("suffix").
	var prefix := PackedInt32Array()
	prefix.resize(4096)
	var suffix := PackedByteArray()
	suffix.resize(4096)
	for i in range(mini(clear_code, 256)):
		suffix[i] = i
	var stack := PackedByteArray()
	stack.resize(4097)

	var previous := -1
	var first := 0
	var written := 0
	var bits := 0
	var bit_count := 0
	var at := 0
	var size := data.size()
	while written < pixel_count:
		while bit_count < code_size:
			if at >= size:
				return out
			bits |= data[at] << bit_count
			at += 1
			bit_count += 8
		var code := bits & mask
		bits >>= code_size
		bit_count -= code_size

		if code == clear_code:
			code_size = min_code_size + 1
			mask = (1 << code_size) - 1
			next_code = eoi_code + 1
			previous = -1
			continue
		if code == eoi_code:
			break
		if previous == -1:
			if code >= clear_code:
				break  # damaged: the first code after a clear must be a plain index
			out[written] = suffix[code]
			written += 1
			previous = code
			first = suffix[code]
			continue

		var this_code := code
		var depth := 0
		if code >= next_code:
			if code > next_code:
				break  # damaged
			# The code being defined right now: the previous string plus its own first index.
			stack[depth] = first
			depth += 1
			code = previous
		while code > eoi_code and depth < 4096:
			stack[depth] = suffix[code]
			depth += 1
			code = prefix[code]
		first = suffix[code]
		stack[depth] = first
		depth += 1
		while depth > 0 and written < pixel_count:
			depth -= 1
			out[written] = stack[depth]
			written += 1
		if next_code < 4096:
			prefix[next_code] = previous
			suffix[next_code] = first
			next_code += 1
			if next_code == (1 << code_size) and code_size < 12:
				code_size += 1
				mask = (1 << code_size) - 1
		previous = this_code
	return out


## Collects the data sub-blocks starting at [param pos] into [param into]; returns where they end.
static func _read_sub_blocks(bytes: PackedByteArray, pos: int, into: PackedByteArray) -> int:
	var n := bytes.size()
	while pos < n:
		var length := bytes[pos]
		pos += 1
		if length == 0:
			break
		into.append_array(bytes.slice(pos, mini(pos + length, n)))
		pos += length
	return pos


## Skips the sub-blocks starting at [param pos]; returns where they end.
static func _skip_sub_blocks(bytes: PackedByteArray, pos: int) -> int:
	var n := bytes.size()
	while pos < n:
		var length := bytes[pos]
		pos += 1
		if length == 0:
			break
		pos += length
	return pos


## A 16-bit number, low byte first.
static func _u16(bytes: PackedByteArray, pos: int) -> int:
	if pos + 1 >= bytes.size():
		return 0
	return bytes[pos] | (bytes[pos + 1] << 8)
