class_name FrameExporter
## Saves animation frames as an animated GIF, a PNG sprite sheet, or numbered PNG files.
## Buddy Studio's Export tab, the importer and the [code]--export[/code] command line all use it.
##
## [codeblock]
## # The frames and timing of one of a character's animations:
## var clip = FrameExporter.clip_frames("user://characters/my-cat", "walk")
## if clip is String:
##     print(clip)  # what went wrong
## else:
##     var request := FrameExporter.Request.new()
##     request.format = FrameExporter.Format.GIF
##     var written = FrameExporter.save_frames(clip.frames, clip.durations, "user://exports/my-cat_walk", request)
##     # written is a PackedStringArray of the files saved, or a String saying what went wrong
## [/codeblock]
##
## [b]Names.[/b] A sprite sheet is saved as [code]<name>_<columns>x<rows>.png[/code], the same
## pattern the app reads, so an exported sheet can go straight into a character's folder.

## What to save.
enum Format {
	GIF,     ## one animated .gif
	SHEET,   ## one .png holding every frame in a grid
	FRAMES,  ## a folder of .png files, one per frame (001.png, 002.png...)
}

## The widest picture a sprite sheet may be, in pixels (Godot's own limit is 16384).
const MAX_SHEET_SIDE := 16384


## Everything about an export apart from the frames.
class Request:
	var format := Format.GIF
	## Size multiplier: 0.5 halves the width and height.
	var scale := 1.0
	## Keep hard pixel edges when scaling (for pixel art).
	var pixel_art := false
	## For sprite sheets: frames across, at most (see [method FrameExporter.grid_for]).
	var columns := 8
	## For GIFs: transparency, background colour, looping.
	var gif := GifEncoder.Options.new()


## The frames and timing of an animation, ready to export.
class Clip:
	var frames: Array[Image] = []
	## Seconds each frame is shown.
	var durations := PackedFloat64Array()


## A frame shown for less than this, at the very end of an animation, that is the first frame
## once more, is not exported (see [method clip_frames]).
const AGAIN_UNDER := 1.0 / 60.0


## Reads the frames of the animation [param key] of the picture character in [param dir],
## exactly as the app plays them (background removed, the same frame times), but uncropped.
## Returns a [FrameExporter.Clip], or a [String] saying what went wrong.
## [br][br]One thing is left out. Some packs end a looping animation with its first frame once
## more, shown for a moment (see timings() in tools/paper_puppet.py): that keeps the app, which
## draws at fixed instants, from stumbling as the animation starts again. A GIF or a sheet has
## no use for it, and a GIF cannot even time so short a frame, so the first frame gets that
## moment back instead and the copy is dropped.
static func clip_frames(dir: String, key: String) -> Variant:
	var described: Variant = SpritePackLoader.describe_pack(dir)
	if described is String:
		return described
	var sources: Dictionary = described["sources"]
	var options: SpritePackLoader.PackOptions = described["options"]
	if not sources.has(key):
		return "There is no animation called '%s' in %s." % [key, dir]
	var src: SpritePackLoader.ClipSource = sources[key]
	var measured: Variant = SpritePackLoader.clip_durations(dir, src, options)
	if measured is String:
		return measured
	var durations: PackedFloat64Array = measured
	var read: Variant = SpritePackLoader.read_frames(dir, src, options, durations.size())
	if read is String:
		return read
	var clip := Clip.new()
	clip.frames = read
	durations.resize(clip.frames.size())
	var last := clip.frames.size() - 1
	if last >= 2 and durations[last] < AGAIN_UNDER and same_picture(clip.frames[last], clip.frames[0]):
		durations[0] += durations[last]
		durations.resize(last)
		clip.frames.resize(last)
	clip.durations = durations
	return clip


## True if two frames show the same picture: the same size, as see-through in the same places,
## and the same colour wherever anything shows. (What colour a wholly see-through pixel has
## does not count: a picture file need not keep that.)
static func same_picture(a: Image, b: Image) -> bool:
	if a.get_size() != b.get_size() or a.get_format() != Image.FORMAT_RGBA8 or b.get_format() != Image.FORMAT_RGBA8:
		return false
	var x := a.get_data()
	var y := b.get_data()
	if x == y:
		return true
	# Four bytes a pixel: red, green, blue, and how solid it is. (Only the picture itself is
	# compared, not the smaller copies of it an image may carry after it.)
	for i in range(0, a.get_width() * a.get_height() * 4, 4):
		if x[i + 3] != y[i + 3]:
			return false
		if x[i + 3] != 0 and (x[i] != y[i] or x[i + 1] != y[i + 1] or x[i + 2] != y[i + 2]):
			return false
	return true


## The names of every animation of the picture character in [param dir], sorted, or a
## [String] saying what is wrong with its character.json.
static func clip_keys(dir: String) -> Variant:
	var described: Variant = SpritePackLoader.describe_pack(dir)
	if described is String:
		return described
	var keys: Array = (described["sources"] as Dictionary).keys()
	keys.sort()
	return PackedStringArray(keys)


## Saves [param frames] as [param request] says. [param base_path] is the file to write
## without its extension (for FRAMES, the folder to fill). Returns a [PackedStringArray] of the
## files written, or a [String] saying what went wrong. Safe to call on a background thread.
static func save_frames(frames: Array[Image], durations: PackedFloat64Array, base_path: String, request: Request) -> Variant:
	if frames.is_empty():
		return "There are no frames to export."
	var images := scaled(frames, request.scale, request.pixel_art)
	DirAccess.make_dir_recursive_absolute(base_path.get_base_dir())
	match request.format:
		Format.GIF:
			var path := base_path + ".gif"
			var problem := GifEncoder.save(images, durations, path, request.gif)
			return problem if problem != "" else PackedStringArray([path])
		Format.SHEET:
			var sheet := make_sheet(images, request.columns)
			if sheet.has("error"):
				return sheet["error"]
			var path := "%s_%dx%d.png" % [base_path, sheet["columns"], sheet["rows"]]
			var error := (sheet["image"] as Image).save_png(path)
			if error != OK:
				return "Could not write %s (%s)" % [path, error_string(error)]
			return PackedStringArray([path])
		Format.FRAMES:
			DirAccess.make_dir_recursive_absolute(base_path)
			var written := PackedStringArray()
			var digits := maxi(3, str(images.size()).length())
			for i in range(images.size()):
				var path := base_path.path_join(str(i + 1).pad_zeros(digits) + ".png")
				var error := images[i].save_png(path)
				if error != OK:
					return "Could not write %s (%s)" % [path, error_string(error)]
				written.append(path)
			return written
	return "Unknown export format."


## Copies of [param frames] resized by [param scale] (the originals are left alone).
static func scaled(frames: Array[Image], scale: float, pixel_art: bool = false) -> Array[Image]:
	var out: Array[Image] = []
	for frame in frames:
		var image := frame.duplicate() as Image
		if image.is_compressed():
			image.decompress()
		if image.has_mipmaps():
			image.clear_mipmaps()
		if image.get_format() != Image.FORMAT_RGBA8:
			image.convert(Image.FORMAT_RGBA8)
		if not is_equal_approx(scale, 1.0) and scale > 0.0:
			var w := maxi(1, roundi(image.get_width() * scale))
			var h := maxi(1, roundi(image.get_height() * scale))
			image.resize(w, h, Image.INTERPOLATE_NEAREST if pixel_art else Image.INTERPOLATE_LANCZOS)
		out.append(image)
	return out


## The grid for [param count] frames with at most [param wanted] columns: [columns, rows].
## A grid that is exactly full is preferred (the app then needs no "count" to know where the
## frames end): the most columns from [param wanted] down to half of it that divide the frames
## evenly; failing that, one row if it fits; failing that, [param wanted] columns with the last
## row part-empty.
static func grid_for(count: int, wanted: int, cell_width: int = 1) -> Array:
	count = maxi(count, 1)
	wanted = clampi(wanted, 1, 256)
	if count <= wanted:
		return [count, 1]
	for columns in range(wanted, maxi(1, ceili(wanted / 2.0)) - 1, -1):
		if count % columns == 0:
			@warning_ignore("integer_division")
			return [columns, count / columns]
	if count <= 256 and count * cell_width <= MAX_SHEET_SIDE:
		return [count, 1]
	return [wanted, ceili(float(count) / wanted)]


## Lays [param frames] out in a grid (see [method grid_for]). Every cell is the size of the
## largest frame; smaller frames sit at the top left of theirs. Returns a Dictionary with
## "image", "columns", "rows" and "count", or with "error" if the sheet would be too big.
static func make_sheet(frames: Array[Image], wanted_columns: int) -> Dictionary:
	var cell_w := 1
	var cell_h := 1
	for frame in frames:
		cell_w = maxi(cell_w, frame.get_width())
		cell_h = maxi(cell_h, frame.get_height())
	var grid := grid_for(frames.size(), wanted_columns, cell_w)
	var columns: int = grid[0]
	var rows: int = grid[1]
	if columns * cell_w > MAX_SHEET_SIDE or rows * cell_h > MAX_SHEET_SIDE:
		return {"error": "The sheet would be %d x %d pixels, more than %d. Export it smaller, or with fewer columns." % [
			columns * cell_w, rows * cell_h, MAX_SHEET_SIDE]}
	var sheet := Image.create_empty(columns * cell_w, rows * cell_h, false, Image.FORMAT_RGBA8)
	for i in range(frames.size()):
		var frame := frames[i]
		if frame.get_format() != Image.FORMAT_RGBA8:
			frame = frame.duplicate() as Image
			frame.convert(Image.FORMAT_RGBA8)
		@warning_ignore("integer_division")
		var at := Vector2i((i % columns) * cell_w, (i / columns) * cell_h)
		sheet.blit_rect(frame, Rect2i(Vector2i.ZERO, frame.get_size()), at)
	return {"image": sheet, "columns": columns, "rows": rows, "count": frames.size()}


## The character.json entry for a sprite sheet made by [method make_sheet]: the file, its grid,
## the frame count when the last row is part-empty, and the timing ("fps" when every frame
## lasts the same, otherwise "durations" in milliseconds).
static func manifest_entry(file: String, sheet: Dictionary, durations: PackedFloat64Array) -> Dictionary:
	var entry := {"file": file, "columns": sheet["columns"], "rows": sheet["rows"]}
	if int(sheet["count"]) < int(sheet["columns"]) * int(sheet["rows"]):
		entry["count"] = sheet["count"]
	var ms := []
	var uniform := true
	for d in durations:
		ms.append(maxi(1, roundi(d * 1000.0)))
		if ms[ms.size() - 1] != ms[0]:
			uniform = false
	if not ms.is_empty():
		if uniform:
			entry["fps"] = snappedf(1000.0 / float(ms[0]), 0.001)
		else:
			entry["durations"] = ms
	return entry
