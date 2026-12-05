class_name SpritePackLoader
## Turns a folder of images into a [SpriteCharacter].
##
## It works from the file names alone: [code]idle.png[/code], [code]walk_8x1.png[/code] (a sprite
## sheet 8 frames across), a [code]dance_spin/[/code] folder of frames, and so on. An optional
## [code]character.json[/code] fine-tunes it. The full format is explained, with examples, in
## [code]docs/MAKING_CHARACTERS.md[/code].
##
## Nothing in here returns an error code you could forget to check: functions that can fail
## return either the thing asked for, or a [String] explaining what went wrong in plain words.
## [codeblock]
## var result = SpritePackLoader.load_pack("kori", "res://characters/kori")
## if result is String:
##     print("Could not load: ", result)
## [/codeblock]

const MANIFEST_NAME := "character.json"

## File types Godot can read as pictures.
const IMAGE_EXTENSIONS := ["png", "webp", "jpg", "jpeg", "bmp", "tga", "svg"]
## File types people often try that Godot cannot read. They are found, so that a clear
## message can be shown instead of the file being silently ignored.
const UNSUPPORTED_EXTENSIONS := ["gif"]

## The most frames one animation may have.
const MAX_FRAMES_PER_CLIP := 400
## Pictures bigger than this many pixels in total are refused (64 megapixels).
const MAX_PIXELS := 64000000
## The most pixels one animation's frames may add up to (96 megapixels, 384 MB once they are
## unpacked). A sheet cut into a grid can never pass it; a list of frame rectangles or a
## folder of frames could ask for far more than the pictures on disk suggest.
const MAX_CLIP_PIXELS := 96000000
## The longest side a frame rectangle may have, and the furthest it may start from the corner.
const MAX_SIDE := 32768
## character.json files (and the other settings files) longer than this are refused.
const MAX_JSON_CHARACTERS := 2000000

## Frames longer than this on their longest side are shrunk when a pack is loaded. The
## shrink is cancelled out when drawing, so it changes how sharp a mate is, never how big.
static var max_frame_side := 640

## Other names people use for the standard clips.
const ALIASES := {
	"stand": "idle", "standing": "idle", "default": "idle", "rest": "idle",
	"walking": "walk", "run": "walk", "running": "walk",
	"sitting": "sit",
	"sleeping": "sleep", "nap": "sleep",
	"dragging": "drag", "held": "drag", "hold": "drag", "grab": "drag", "pickup": "drag",
	"falling": "fall",
	"dancing": "dance",
}

## The clips the app uses for particular things. A name starting with "action" is one of the
## character's actions (see [ActionClip]); any other name becomes a dance.
const KNOWN_CLIPS := ["idle", "walk", "sit", "sleep", "drag", "fall", "react_pet", "react_eat", "fish_hold", "fish_reel",
	"fish_stow", "fish_unstow", "fish_walk"]
## Clip keys that start with this are actions: played once through at their own speed.
const ACTION_PREFIX := "action"
## Clips that are played once through, like an action, unless character.json says they loop.
const PLAYED_ONCE := ["fish_stow", "fish_unstow"]


## True if the clip key [param key] is one of the character's actions ("action_take_a_bow").
static func is_action(key: String) -> bool:
	return key.begins_with(ACTION_PREFIX)


## Where one clip's frames come from, as read from the file names and character.json.
class ClipSource:
	var key := ""
	## A single image or a sprite sheet, relative to the pack folder ("" if a folder is used).
	var file := ""
	## A folder of frames, relative to the pack folder ("" if a file is used).
	var folder := ""
	var columns := 1
	var rows := 1
	## How many cells of the sheet are used (0 = all of them, from [member start] on).
	var count := 0
	## The first cell of the sheet this clip uses, counting from 0. This is what lets
	## several clips share one big picture (a "sprite map").
	var start := 0
	## Instead of a grid: the exact rectangle of each frame inside the picture, for sprite
	## maps whose frames are packed wherever they fit.
	var rects: Array[Rect2i] = []
	## Frames per second (0 = use the pack's).
	var fps := 0.0
	## Seconds each frame is shown, if character.json lists them (overrides fps).
	var durations := PackedFloat64Array()
	var loop := true
	## True when character.json says whether the clip loops. (An action that does not say plays
	## once; every other clip repeats.)
	var loop_given := false
	var display_name := ""
	var scale := 1.0
	var has_anchor := false
	var anchor := Vector2.ZERO
	## Where a hand holds a fishing rod, in the sheet frame's pixels like the anchor ("grip").
	var has_grip := false
	var grip := Vector2.ZERO
	## Only the first frame is used, and held: an idle clip borrowed from another clip.
	var still := false
	## For an action that goes somewhere: where it takes the mate ("travel" in character.json).
	var travel: ClipTravel = null

	## A copy of this source that shows only its first frame, held, under [param new_key]: an idle borrowed from another clip.
	func copy_as_still(new_key: String) -> ClipSource:
		var c := ClipSource.new()
		c.key = new_key
		c.file = file
		c.folder = folder
		c.columns = columns
		c.rows = rows
		c.count = count
		c.start = start
		c.rects = rects
		c.fps = fps
		c.durations = durations
		c.still = true
		return c

	## This clip as an entry for the "clips" part of character.json.
	func to_manifest() -> Dictionary:
		var d := {}
		if folder != "":
			d["folder"] = folder
		else:
			d["file"] = file
			if not rects.is_empty():
				var list := []
				for r in rects:
					list.append([r.position.x, r.position.y, r.size.x, r.size.y])
				d["frames"] = list
			elif columns * rows > 1:
				d["columns"] = columns
				d["rows"] = rows
				if start > 0:
					d["start"] = start
				if count > 0:
					d["count"] = count
		if not durations.is_empty():
			var ms := []
			for seconds in durations:
				ms.append(roundi(seconds * 1000.0))
			d["durations"] = ms
		elif fps > 0.0:
			d["fps"] = fps
		if not loop:
			d["loop"] = false
		if display_name != "":
			d["name"] = display_name
		if not is_equal_approx(scale, 1.0):
			d["scale"] = scale
		if has_anchor:
			d["anchor"] = [anchor.x, anchor.y]
		if has_grip:
			d["grip"] = [grip.x, grip.y]
		if travel != null:
			d["travel"] = travel.to_pairs()
		return d


## Settings for the whole pack, from character.json.
class PackOptions:
	var display_name := ""
	var height := 150.0
	var facing := 1
	var pixel_art := false
	var fps := 10.0
	## -1 = decide automatically, 0 = never, 1 = always.
	var remove_background := -1
	var has_key_color := false
	var key_color := Color.WHITE
	var tolerance := 28
	var normalize := false
	## Where the mouth is ("mouth" in character.json; see [member CharacterBase.mouth]).
	var mouth := CharacterBase.DEFAULT_MOUTH
	## Where the face is in each fishing clip ("faces" in character.json; see
	## [member CharacterBase.faces]).
	var faces := {}
	## Where a hat sits in the clips that say so ("hats" in character.json; see
	## [member SpriteCharacter.hats]).
	var hats := {}
	## How wide a hat is drawn, in character heights ("hatWidth" in character.json; see
	## [member CharacterBase.hat_width]); 0 to work it out from the idle picture.
	var hat_width := 0.0
	## Anything on top of the head narrower than this (in heights) has the hat put on the head under
	## it, not on top of it ("hatUnder" in character.json; see [constant HatSpots.THIN]).
	var hat_under := HatSpots.THIN
	## Where the top of the head usually is when the buddy stands about, in character heights from
	## the feet (x right, y down): from the idle clip, once it is loaded (see [method HatSpots.steady]).
	var hat_home := Vector2(NAN, NAN)
	## The colours of its skin ("skin" in character.json; see [member CharacterBase.skin]).
	var skin := PackedColorArray()
	## The colour it mostly is ("mainColour" in character.json; see [member CharacterBase.main_colour]);
	## transparent to work it out from the idle picture.
	var main_colour := Color.TRANSPARENT
	## False when some of the pack's pictures can only be read through Godot's importer
	## (see [method read_image]); those are then decoded on the main thread.
	var background_decoding := true


# ---- Finding packs ----------------------------------------------------------------

## True if [param path] is a picture file (or a GIF, which is reported as unsupported).
static func is_image(path: String) -> bool:
	var ext := path.get_extension().to_lower()
	return IMAGE_EXTENSIONS.has(ext) or UNSUPPORTED_EXTENSIONS.has(ext)


## True when the folder holds at least one image, directly or one folder down.
static func looks_like_pack(dir: String) -> bool:
	for file in list_files(dir):
		if is_image(file):
			return true
	for sub in list_dirs(dir):
		for file in list_files(dir.path_join(sub)):
			if is_image(file):
				return true
	return false


## The files in a folder, sorted in natural order ("frame2" before "frame10").
## Works for [code]res://[/code] folders in exported games too, where Godot keeps
## [code].import[/code] and [code].remap[/code] files in place of the originals.
static func list_files(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	var access := DirAccess.open(dir)
	if access == null:
		return out
	access.include_hidden = false
	for file in access.get_files():
		var name := file
		if name.ends_with(".import"):
			name = name.trim_suffix(".import")
		elif name.ends_with(".remap"):
			name = name.trim_suffix(".remap")
		if name.begins_with(".") or out.has(name):
			continue
		out.append(name)
	return natural_sort(out)


## The sub-folders of a folder that can hold clips (not starting with "." or "_"),
## in natural order.
static func list_dirs(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	var access := DirAccess.open(dir)
	if access == null:
		return out
	for sub in access.get_directories():
		if not sub.begins_with(".") and not sub.begins_with("_"):
			out.append(sub)
	return natural_sort(out)


## True if a file exists, whether it is a plain file or one Godot imported.
static func file_exists(path: String) -> bool:
	return FileAccess.file_exists(path) or (path.begins_with("res://") and ResourceLoader.exists(path))


## Reads the pack's name from character.json without loading any pictures.
## Falls back to the folder name.
static func read_display_name(dir: String) -> String:
	var manifest := dir.path_join(MANIFEST_NAME)
	if FileAccess.file_exists(manifest):
		var data: Variant = parse_json(FileAccess.get_file_as_string(manifest))
		if data is Dictionary and (data as Dictionary).get("name") is String:
			var name: String = (data as Dictionary)["name"]
			if name.strip_edges() != "":
				return name
	return dir.trim_suffix("/").get_file()


# ---- Loading a pack -----------------------------------------------------------------

## Opens a pack: reads its settings, checks every clip's files and decodes the idle clip.
## Returns a [SpriteCharacter], or a [String] saying what is wrong.
static func load_pack(character_id: String, dir: String) -> Variant:
	var options := PackOptions.new()
	var sources: Dictionary = {}  # clip key -> ClipSource, in the order they were found
	var claimed: Dictionary = {}  # files and folders already used by character.json

	var manifest_path := dir.path_join(MANIFEST_NAME)
	if FileAccess.file_exists(manifest_path):
		var problem: String = _read_manifest(manifest_path, options, sources, claimed)
		if problem != "":
			return problem

	_discover(dir, sources, claimed)
	if sources.is_empty():
		return "No image files found in this folder."
	# An action, and putting away or taking out what it holds to fish, are played once through,
	# unless character.json says they loop.
	for src: ClipSource in sources.values():
		if (is_action(src.key) or PLAYED_ONCE.has(src.key)) and not src.loop_given:
			src.loop = false
	options.background_decoding = _readable_directly(dir, sources)

	# Every clip's files are checked now, which finds a missing one while the pack is being
	# loaded and says how long each clip runs, without decoding a single picture.
	var seconds: Dictionary = {}
	for src: ClipSource in sources.values():
		var measured: Variant = _measure_clip(dir, src, options)
		if measured is String:
			return "Clip '%s': %s" % [src.key, measured]
		var ends := _end_times(measured)
		seconds[src.key] = ends[ends.size() - 1]

	if not sources.has("idle"):
		# No idle supplied: stand still on the first frame of whatever there is.
		var donor: ClipSource = null
		for src: ClipSource in sources.values():
			if KNOWN_CLIPS.has(src.key):
				donor = src
				break
		if donor == null:
			donor = sources.values()[0]
		sources["idle"] = donor.copy_as_still("idle")
		seconds["idle"] = 1.0

	# The idle clip is decoded here and now: the mate is measured by it, and every other
	# clip is sized against it. The rest wait until they are wanted.
	var idle_result: Variant = decode_clip(dir, sources["idle"], options, 0.0, 1.0)
	if idle_result is String:
		return "The idle clip could not be read: %s" % idle_result
	var idle: SpriteClip = idle_result
	var idle_height := idle.content_height
	var idle_shrink := idle.shrink
	options.hat_home = HatSpots.usual(idle)

	var keys: Array = sources.keys()
	keys.erase("idle")
	keys.push_front("idle")
	var clips: Dictionary = {}
	var travels: Dictionary = {}
	for key: String in keys:
		var src: ClipSource = sources[key]
		if src.travel != null:
			travels[key] = src.travel
		var menu_name := src.display_name if src.display_name != "" else pretty_name(key)
		# Decoding is done later, maybe more than once, so it is packed into a Callable that
		# remembers everything it needs (".bind" fills in the arguments ahead of time).
		var decode := Callable(SpritePackLoader, "decode_clip").bind(dir, src, options, idle_height, idle_shrink)
		var verify := Callable(SpritePackLoader, "verify_clip").bind(dir, src, options)
		var ready: SpriteClip = idle if key == "idle" else null
		clips[key] = LazyClip.new(key, menu_name, seconds[key], dir, decode, ready, options.background_decoding, verify)

	var name := options.display_name if options.display_name != "" else dir.trim_suffix("/").get_file()
	Log.info("Opened %s: %d clips; the idle one has %d frames, %.1f MB, decoded in %d ms" % [
		dir, clips.size(), idle.frame_count(), idle.bytes() / 1e6, int(idle.decode_ms)])
	var made: Variant = SpriteCharacter.create(character_id, name, clips, options.height, options.facing, options.pixel_art,
		options.background_decoding, travels)
	if made is SpriteCharacter:
		(made as SpriteCharacter).mouth = options.mouth
		(made as SpriteCharacter).faces = options.faces
		(made as SpriteCharacter).hats = options.hats
		(made as SpriteCharacter).skin = options.skin
		(made as SpriteCharacter).main_colour = options.main_colour if options.main_colour.a > 0.0 else idle.main_colour
		if options.hat_width > 0.0:
			(made as SpriteCharacter).hat_width = options.hat_width
	return made


## True if every picture of the pack can be read as a plain file. Pictures inside the
## project that Godot imported as textures (rather than "Keep File") cannot, once the game
## is exported; reading those needs the main thread.
static func _readable_directly(dir: String, sources: Dictionary) -> bool:
	if not dir.begins_with("res://"):
		return true
	for src: ClipSource in sources.values():
		if src.file != "" and not FileAccess.file_exists(dir.path_join(src.file)):
			return false
		if src.folder != "":
			var folder := dir.path_join(src.folder)
			for file in list_files(folder):
				if is_image(file) and not FileAccess.file_exists(folder.path_join(file)):
					return false
	return true


# ---- character.json and file discovery ----------------------------------------------

## Reads character.json into [param options] and [param sources]. Returns "" if all went
## well, otherwise what is wrong with the file.
static func _read_manifest(path: String, options: PackOptions, sources: Dictionary, claimed: Dictionary) -> String:
	var json := JSON.new()
	var error := json.parse(strip_json_extras(FileAccess.get_file_as_string(path)))
	if error != OK:
		return "%s is not valid JSON: %s (line %d)" % [MANIFEST_NAME, json.get_error_message(), json.get_error_line()]
	if not json.data is Dictionary:
		return "%s must contain a JSON object: { ... }" % MANIFEST_NAME
	var root: Dictionary = json.data

	if root.get("name") is String and (root["name"] as String).strip_edges() != "":
		options.display_name = root["name"]
	if _is_number(root.get("height")):
		options.height = clampf(float(root["height"]), 24.0, 1000.0)
	if root.get("facing") is String:
		options.facing = -1 if (root["facing"] as String).to_lower() == "left" else 1
	if root.get("pixelArt") is bool:
		options.pixel_art = root["pixelArt"]
	var mouth: Variant = root.get("mouth")
	if mouth is Array and (mouth as Array).size() == 2 and _is_number(mouth[0]) and _is_number(mouth[1]):
		options.mouth = Vector2(clampf(float(mouth[0]), -1.0, 1.0), clampf(float(mouth[1]), 0.0, 1.5))
	var faces: Variant = root.get("faces")
	if faces is Dictionary:
		for clip: Variant in faces:
			var face: Variant = faces[clip]
			if clip is String and face is Array and (face as Array).size() == 3 and _is_number(face[0]) \
					and _is_number(face[1]) and _is_number(face[2]) and float(face[2]) > 0.0:
				options.faces[clip] = Vector3(clampf(float(face[0]), -1.0, 1.0), clampf(float(face[1]), 0.0, 1.5),
						clampf(float(face[2]), 0.01, 1.0))
	var hats: Variant = root.get("hats")
	if hats is Dictionary:
		for clip: Variant in hats:
			var spot: Variant = _hat_entry(hats[clip])
			if clip is String and spot != null:
				options.hats[normalise_key(clip)[0]] = spot
	if _is_number(root.get("hatWidth")) and float(root["hatWidth"]) > 0.0:
		options.hat_width = clampf(float(root["hatWidth"]), 0.05, 1.5)
	if _is_number(root.get("hatUnder")):
		options.hat_under = clampf(float(root["hatUnder"]), 0.02, 0.8)
	var skin: Variant = root.get("skin")
	if skin is Array:
		for colour: Variant in skin:
			if colour is String and Color.html_is_valid(colour) and options.skin.size() < ColourVariants.MOST_SKIN_COLOURS:
				options.skin.append(Color.html(colour))
	if root.get("mainColour") is String and Color.html_is_valid(root["mainColour"]):
		options.main_colour = Color.html(root["mainColour"])
	if _is_number(root.get("fps")):
		options.fps = float(root["fps"])
	if _is_number(root.get("tolerance")):
		options.tolerance = int(clampf(float(root["tolerance"]), 0.0, 200.0))
	if root.get("normalize") is bool:
		options.normalize = root["normalize"]

	if root.has("removeBackground"):
		var rb: Variant = root["removeBackground"]
		if rb is bool:
			options.remove_background = 1 if rb else 0
		elif rb is String and (rb as String).to_lower() != "auto":
			var text: String = rb
			if not Color.html_is_valid(text):
				return "removeBackground: '%s' is not a colour like \"#00ff00\"." % text
			options.key_color = Color.html(text)
			options.has_key_color = true
			options.remove_background = 1

	if not root.get("clips") is Dictionary:
		return ""
	var clips: Dictionary = root["clips"]
	for clip_name: String in clips.keys():
		var parsed := normalise_key(clip_name)
		var src := ClipSource.new()
		src.key = parsed[0]
		var row := -1  # set by "row": the clip is one whole row of the sheet
		var value: Variant = clips[clip_name]
		if value is String:
			src.file = value
		elif value is Dictionary:
			var c: Dictionary = value
			if c.get("file") is String:
				src.file = c["file"]
			if c.get("folder") is String:
				src.folder = c["folder"]
			src.columns = int(clampf(_number(c, "columns", 1.0), 1.0, 256.0))
			src.rows = int(clampf(_number(c, "rows", 1.0), 1.0, 256.0))
			src.count = int(clampf(_number(c, "count", 0.0), 0.0, 65536.0))
			src.start = int(clampf(_number(c, "start", 0.0), 0.0, 65536.0))
			if _is_number(c.get("row")):
				row = int(clampf(float(c["row"]), 0.0, 255.0))
			var frame_list: Variant = c.get("frames")
			if frame_list is Array:
				for entry: Variant in frame_list:
					if not (entry is Array and (entry as Array).size() == 4 and _is_number(entry[0])
							and _is_number(entry[1]) and _is_number(entry[2]) and _is_number(entry[3])):
						return "Clip '%s': every entry of \"frames\" must be [x, y, width, height]." % clip_name
					for number: Variant in entry:
						if float(number) < 0.0 or float(number) > MAX_SIDE:
							return "Clip '%s': a frame in \"frames\" is outside the picture." % clip_name
					src.rects.append(Rect2i(int(entry[0]), int(entry[1]), int(entry[2]), int(entry[3])))
			src.fps = _number(c, "fps", 0.0)
			if c.get("loop") is bool:
				src.loop = c["loop"]
				src.loop_given = true
			if is_action(src.key):
				# (Pairs that are not two numbers are left out; with none left, it goes nowhere.)
				src.travel = ClipTravel.from_pairs(c.get("travel"))
			if c.get("name") is String:
				src.display_name = c["name"]
			src.scale = clampf(_number(c, "scale", 1.0), 0.05, 20.0)
			var anchor: Variant = c.get("anchor")
			if anchor is Array and (anchor as Array).size() == 2 and _is_number(anchor[0]) and _is_number(anchor[1]):
				src.has_anchor = true
				src.anchor = Vector2(float(anchor[0]), float(anchor[1]))
			var grip: Variant = c.get("grip")
			if grip is Array and (grip as Array).size() == 2 and _is_number(grip[0]) and _is_number(grip[1]) \
					and absf(float(grip[0])) <= MAX_SIDE and absf(float(grip[1])) <= MAX_SIDE:
				src.has_grip = true
				src.grip = Vector2(float(grip[0]), float(grip[1]))
			var durations: Variant = c.get("durations")
			if durations is Array:
				for ms: Variant in durations:
					if not _is_number(ms):
						return "Clip '%s': every entry of \"durations\" must be a number of milliseconds." % clip_name
					src.durations.append(maxf(float(ms), 1.0) / 1000.0)
		if src.file == "" and src.folder == "":
			return "Clip '%s' needs a \"file\" or a \"folder\"." % clip_name

		# The sheet layout can also come from the file name (walk_8x1.png).
		if src.file != "" and src.columns == 1 and src.rows == 1 and src.rects.is_empty():
			var from_name := normalise_key(src.file.get_basename())
			src.columns = from_name[1]
			src.rows = from_name[2]
		if row >= 0:
			# "row": 2 means "the whole of the third row of the sheet" (rows count from 0).
			src.start = row * src.columns
			if src.count == 0:
				src.count = src.columns

		for place: String in [src.file, src.folder]:
			if _leaves_folder(place):
				return "Clip '%s': \"%s\" is not inside the buddy's own folder." % [clip_name, place]
		# (A folder whose every picture is named here, such as "sheets/" for "sheets/walk_4x1.png",
		# is not a folder of frames of its own either: see has_unclaimed_pictures.)
		claimed[place_key(src.file if src.file != "" else src.folder)] = true
		sources[src.key] = src
	return ""


## [param place] (a file or folder named in character.json, or found in a buddy's folder) in the
## form used to tell whether two of them are the same: "frames/", "./frames" and "frames" are one
## folder, and so, where the system does not tell capital letters from small ones in file names
## (Windows, macOS), are "Frames" and "frames".
static func place_key(place: String) -> String:
	var path := place.replace("\\", "/").simplify_path()
	if OS.has_feature("windows") or OS.has_feature("macos") or OS.has_feature("ios"):
		path = path.to_lower()
	return path


## True if [param place], a file or folder named in character.json, points anywhere but
## inside the buddy's folder: a full path, or one that climbs out with "..".
static func _leaves_folder(place: String) -> bool:
	var path := place.replace("\\", "/")
	return path.begins_with("/") or path.contains(":") or path.split("/").has("..")


static func _is_number(value: Variant) -> bool:
	return value is float or value is int


static func _number(d: Dictionary, key: String, fallback: float) -> float:
	var value: Variant = d.get(key)
	return float(value) if _is_number(value) else fallback


## Turns a file or folder name into a clip key, and reads a sheet size from the end of it.
## Returns [key, columns, rows]: "Walk Cycle_8x1" gives ["walk_cycle", 8, 1].
## Names the app does not know become extra dances, so no animation goes to waste.
static func normalise_key(raw: String) -> Array:
	var columns := 1
	var rows := 1
	var key := raw.strip_edges().to_lower().replace(" ", "_").replace("-", "_")
	# A key is used as a file name (exports, sprites added to a buddy), so nothing that means
	# something in a path may be in one: no "/", no "..", no drive letters.
	for unsafe: String in ["/", "\\", ":", ".", "*", "?", "\"", "<", ">", "|"]:
		key = key.replace(unsafe, "_")
	var sheet := RegEx.create_from_string("_(\\d+)x(\\d+)$")
	var m := sheet.search(key)
	if m != null:
		columns = clampi(m.get_string(1).to_int(), 1, 256)
		rows = clampi(m.get_string(2).to_int(), 1, 256)
		key = key.substr(0, m.get_start())
	while key.begins_with("_"):
		key = key.substr(1)
	while key.ends_with("_"):
		key = key.substr(0, key.length() - 1)
	if key == "":
		key = "idle"
	if ALIASES.has(key):
		key = ALIASES[key]
	if not KNOWN_CLIPS.has(key) and not key.begins_with("dance") and not is_action(key):
		key = "dance_" + key
	return [key, columns, rows]


## Adds every image file and frame folder not already listed in character.json. A folder counts
## as listed when character.json names it, or names every picture in it (see
## [method has_unclaimed_pictures]).
static func _discover(dir: String, sources: Dictionary, claimed: Dictionary) -> void:
	for file in list_files(dir):
		if not is_image(file) or claimed.has(place_key(file)):
			continue
		var parsed := normalise_key(file.get_basename())
		var key: String = parsed[0]
		if sources.has(key):
			continue
		var src := ClipSource.new()
		src.key = key
		src.file = file
		src.columns = parsed[1]
		src.rows = parsed[2]
		sources[key] = src
	for sub in list_dirs(dir):
		# A folder of frames is a clip, unless its name starts with "." or "_": those are the
		# pack author's own working files (a "_source" folder, say) and stay out of it.
		if claimed.has(place_key(sub)) or not has_unclaimed_pictures(dir, sub, claimed):
			continue
		var key: String = normalise_key(sub)[0]
		if sources.has(key):
			continue
		var src := ClipSource.new()
		src.key = key
		src.folder = sub
		sources[key] = src


## True if the folder [param sub] of [param dir] holds a picture that character.json does not
## name ([param claimed], in the form [method place_key] gives). A folder whose every picture is
## named there ("sheets/" holding only "sheets/walk_4x1.png") is only where those pictures are
## kept. One with a picture more is still a folder of frames: "idle/" with f1, f2 and f3 is the
## idle animation even when another animation borrows "idle/f2.png" as a still pose.
static func has_unclaimed_pictures(dir: String, sub: String, claimed: Dictionary) -> bool:
	for file in list_files(dir.path_join(sub)):
		if is_image(file) and not claimed.has(place_key(sub.path_join(file))):
			return true
	return false


## "dance_ice_skate" becomes "Ice Skate", and "action_take_a_bow" "Take A Bow".
static func pretty_name(key: String) -> String:
	var kind := ACTION_PREFIX if is_action(key) else "dance"
	var rest := key.trim_prefix(kind + "_") if key.begins_with(kind + "_") else key
	var words := PackedStringArray()
	for word in rest.split("_", false):
		words.append(word.substr(0, 1).to_upper() + word.substr(1))
	var name := " ".join(words)
	return name if name != "" else ("Action" if is_action(key) else "Dance")


# ---- Reading the frames ---------------------------------------------------------------

## Works out how long each frame of a clip is shown, without decoding any pictures.
## Returns a [PackedFloat64Array] of seconds, or a [String] saying what is wrong.
static func _measure_clip(dir: String, src: ClipSource, options: PackOptions) -> Variant:
	var frame_count := 0
	if src.folder != "":
		var folder := dir.path_join(src.folder)
		if DirAccess.open(folder) == null:
			return "Folder not found: %s" % src.folder
		for file in list_files(folder):
			if is_image(file):
				var problem := _unreadable_reason(folder.path_join(file))
				if problem != "":
					return problem
				frame_count += 1
	else:
		var path := dir.path_join(src.file)
		if not file_exists(path):
			return "File not found: %s" % src.file
		var problem := _unreadable_reason(path)
		if problem != "":
			return problem
		var cells := src.columns * src.rows
		if not src.rects.is_empty():
			frame_count = src.rects.size()
		elif cells <= 1:
			frame_count = 1
		else:
			# A clip may use only part of the sheet: "count" cells, beginning at cell "start".
			var available := maxi(cells - src.start, 0)
			frame_count = mini(src.count, available) if src.count > 0 else available
			if frame_count == 0:
				return "\"start\" is %d, but the %dx%d sheet only has %d cells." % [src.start, src.columns, src.rows, cells]
	if frame_count == 0:
		return "No frames found."
	frame_count = mini(frame_count, MAX_FRAMES_PER_CLIP)
	if src.still:
		return PackedFloat64Array([1.0])

	var fps := clampf(src.fps if src.fps > 0.0 else options.fps, 0.5, 120.0)
	var durations := PackedFloat64Array()
	for i in range(frame_count):
		if not src.durations.is_empty():
			durations.append(src.durations[mini(i, src.durations.size() - 1)])
		else:
			durations.append(1.0 / fps)
	return durations


## Explains why Godot cannot read a file that looks like a picture, or returns "".
static func _unreadable_reason(path: String) -> String:
	var ext := path.get_extension().to_lower()
	if UNSUPPORTED_EXTENSIONS.has(ext):
		return ("%s is a GIF, which has to be converted before the app can play it. Drop it on a "
			+ "mate, put it in the inbox folder, or use Buddy Studio > Add sprites, and it is turned "
			+ "into a sprite sheet for you (see docs/MAKING_CHARACTERS.md).") % path.get_file()
	if ext == "webp" and _is_animated_webp(path):
		return ("%s is an animated WebP. Godot only reads the first picture of one, so turn it "
			+ "into a sprite sheet with tools/convert_animation.py (see docs/MAKING_CHARACTERS.md).") % path.get_file()
	return ""


## True for a WebP file with more than one frame (its header has the "animation" flag set).
static func _is_animated_webp(path: String) -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() < 21:
		return false
	var header := file.get_buffer(21)
	file.close()
	# "RIFF" .... "WEBP" "VP8X" .... then a byte of flags; 0x02 means "animated".
	var is_extended := header.slice(0, 4).get_string_from_ascii() == "RIFF" \
			and header.slice(8, 12).get_string_from_ascii() == "WEBP" \
			and header.slice(12, 16).get_string_from_ascii() == "VP8X"
	return is_extended and (header[20] & 0x02) != 0


## Reads a picture file's bytes and decodes them by the file's type. (Reading the bytes
## ourselves, rather than Image.load, also works inside an exported game.)
static func _load_image_bytes(image: Image, path: String) -> Error:
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.is_empty():
		return ERR_FILE_CANT_READ
	if _png_pixels(bytes) > MAX_PIXELS:
		# A PNG says how big it is in its first bytes. One that is far too big is turned
		# away here, before unpacking it takes gigabytes of memory.
		return ERR_OUT_OF_MEMORY
	match path.get_extension().to_lower():
		"png":
			return image.load_png_from_buffer(bytes)
		"webp":
			return image.load_webp_from_buffer(bytes)
		"jpg", "jpeg":
			return image.load_jpg_from_buffer(bytes)
		"bmp":
			return image.load_bmp_from_buffer(bytes)
		"tga":
			return image.load_tga_from_buffer(bytes)
		"svg":
			return image.load_svg_from_buffer(bytes)
	return ERR_FILE_UNRECOGNIZED


## Reads one picture. Returns an RGBA [Image], or a [String] saying what went wrong.
static func read_image(path: String) -> Variant:
	var problem := _unreadable_reason(path)
	if problem != "":
		return problem
	var image: Image = null
	if FileAccess.file_exists(path):
		image = Image.new()
		var error := _load_image_bytes(image, path)
		if error == ERR_OUT_OF_MEMORY:
			return "%s is too large." % path.get_file()
		if error != OK:
			return "Could not read %s (%s). Is it really a picture?" % [path.get_file(), error_string(error)]
	elif path.begins_with("res://") and ResourceLoader.exists(path):
		# Inside an exported game a picture Godot imported as a texture only exists in that
		# form, and getting the picture back out of a texture needs the main thread.
		if OS.get_thread_caller_id() != OS.get_main_thread_id():
			return "%s can only be read on the main thread." % path.get_file()
		var resource := ResourceLoader.load(path)
		if resource is Image:
			image = resource
		elif resource is Texture2D:
			image = (resource as Texture2D).get_image()
		if image == null:
			return "Could not read %s." % path.get_file()
	else:
		return "File not found: %s" % path.get_file()
	if image.get_width() <= 0 or image.get_height() <= 0 or image.get_width() * image.get_height() > MAX_PIXELS:
		return "%s is too large." % path.get_file()
	if image.is_compressed():
		image.decompress()
	if image.has_mipmaps():
		image.clear_mipmaps()
	if image.get_format() != Image.FORMAT_RGBA8:
		image.convert(Image.FORMAT_RGBA8)
	return image


## Decodes one clip and measures it. This is where the time goes when a pack is loaded, and
## none of it touches the screen, so it can run on a background thread.
## Returns a [SpriteClip], or a [String] saying what went wrong.
static func decode_clip(dir: String, src: ClipSource, options: PackOptions, idle_height: float, idle_shrink: float) -> Variant:
	var started := Time.get_ticks_usec()
	var measured: Variant = _measure_clip(dir, src, options)
	if measured is String:
		return measured
	var durations: PackedFloat64Array = measured
	var wanted := durations.size()

	var read: Variant = read_frames(dir, src, options, wanted)
	if read is String:
		return read
	var frames: Array[Image] = read
	if frames.is_empty():
		return "No frames found."
	if frames.size() < durations.size():
		durations.resize(frames.size())

	var clip := _build_clip(src, frames, durations, options, idle_height, idle_shrink)
	clip.decode_ms = (Time.get_ticks_usec() - started) / 1000.0
	return clip


## Finds out whether a clip can be decoded, without the work that cannot go wrong: its
## pictures are read and cut into frames, but not trimmed, smoothed or measured. Returns ""
## if it can be, otherwise what is wrong. (Opening a pack checks every clip with this, in the
## background, so a damaged one is reported straight away.)
static func verify_clip(dir: String, src: ClipSource, options: PackOptions) -> String:
	var measured: Variant = _measure_clip(dir, src, options)
	if measured is String:
		return measured
	var read: Variant = read_frames(dir, src, options, (measured as PackedFloat64Array).size())
	if read is String:
		return read
	return "No frames found." if (read as Array).is_empty() else ""


## Reads the pictures of a clip, uncropped: up to [param wanted] frames from its folder,
## its sprite sheet or sprite map. Returns an [code]Array[Image][/code], or a [String]
## saying what went wrong. (The animation editor uses this too.)
static func read_frames(dir: String, src: ClipSource, options: PackOptions, wanted: int) -> Variant:
	var frames: Array[Image] = []
	if src.folder != "":
		var folder := dir.path_join(src.folder)
		var pixels := 0
		for file in list_files(folder):
			if frames.size() >= wanted:
				break
			if not is_image(file):
				continue
			var one: Variant = read_image(folder.path_join(file))
			if one is String:
				return one
			var image: Image = one
			pixels += image.get_width() * image.get_height()
			if pixels > MAX_CLIP_PIXELS:
				return _too_many_pixels(src.folder + "/")
			_maybe_remove_background(image, options)
			frames.append(image)
		return frames

	var read: Variant = read_image(dir.path_join(src.file))
	if read is String:
		return read
	var sheet: Image = read
	_maybe_remove_background(sheet, options)
	var whole := Rect2i(0, 0, sheet.get_width(), sheet.get_height())
	if not src.rects.is_empty():
		# A sprite map with a rectangle for each frame.
		var pixels := 0
		for i in range(mini(wanted, src.rects.size())):
			var rect := src.rects[i]
			pixels += rect.size.x * rect.size.y
			if pixels > MAX_CLIP_PIXELS:
				return _too_many_pixels(src.file)
			if rect.size.x < 1 or rect.size.y < 1 or not whole.encloses(rect):
				return "Frame %d of \"frames\" (%d, %d, %d, %d) is not inside %s, which is %dx%d." % [
					i + 1, rect.position.x, rect.position.y, rect.size.x, rect.size.y, src.file, whole.size.x, whole.size.y]
			frames.append(sheet.get_region(rect))
	elif src.columns * src.rows <= 1:
		frames.append(sheet)
	else:
		# Cut the sheet into cells, read left to right, top to bottom.
		@warning_ignore("integer_division")
		var cell_w := sheet.get_width() / src.columns
		@warning_ignore("integer_division")
		var cell_h := sheet.get_height() / src.rows
		if cell_w < 1 or cell_h < 1:
			return "%s is smaller than its %dx%d grid." % [src.file, src.columns, src.rows]
		for i in range(wanted):
			var cell := src.start + i
			var cell_x := (cell % src.columns) * cell_w
			@warning_ignore("integer_division")
			var cell_y := (cell / src.columns) * cell_h
			frames.append(sheet.get_region(Rect2i(cell_x, cell_y, cell_w, cell_h)))
	return frames


static func _too_many_pixels(what: String) -> String:
	return "The frames of %s add up to more than %d million pixels. Use fewer or smaller frames." % [
		what, MAX_CLIP_PIXELS / 1000000]


## How many pixels a PNG says it has (width x height, from its header), or 0 if [param bytes]
## is not a PNG.
static func _png_pixels(bytes: PackedByteArray) -> int:
	if bytes.size() < 24 or bytes[0] != 0x89 or bytes[1] != 0x50 or bytes[2] != 0x4E or bytes[3] != 0x47:
		return 0
	var width := (bytes[16] << 24) | (bytes[17] << 16) | (bytes[18] << 8) | bytes[19]
	var height := (bytes[20] << 24) | (bytes[21] << 16) | (bytes[22] << 8) | bytes[23]
	return width * height


## Everything a pack is made of, without loading it: its settings and where each clip's
## frames come from (from character.json and the file names). Returns a Dictionary with
## "options" (a PackOptions) and "sources" (clip key -> ClipSource), or a [String] saying
## what is wrong with character.json. (The animation editor starts from this.)
static func describe_pack(dir: String) -> Variant:
	var options := PackOptions.new()
	var sources: Dictionary = {}
	var claimed: Dictionary = {}
	var manifest_path := dir.path_join(MANIFEST_NAME)
	if FileAccess.file_exists(manifest_path):
		var problem: String = _read_manifest(manifest_path, options, sources, claimed)
		if problem != "":
			return problem
	_discover(dir, sources, claimed)
	return {"options": options, "sources": sources}


## How long each frame of a clip is shown, in seconds, exactly as the app will play it.
## Returns a [PackedFloat64Array], or a [String] saying what is wrong with the clip.
## (The exporter in toolkit/ uses this, so a GIF keeps the timing of the animation.)
static func clip_durations(dir: String, src: ClipSource, options: PackOptions) -> Variant:
	return _measure_clip(dir, src, options)


## How many frames a clip has, or a [String] saying what is wrong with it.
static func count_frames(dir: String, src: ClipSource, options: PackOptions) -> Variant:
	var measured: Variant = _measure_clip(dir, src, options)
	if measured is String:
		return measured
	return (measured as PackedFloat64Array).size()


## The time at which each frame ends, given how long each one is shown.
static func _end_times(durations: PackedFloat64Array) -> PackedFloat64Array:
	var ends := PackedFloat64Array()
	var t := 0.0
	for d in durations:
		t += maxf(d, 1.0 / 240.0)
		ends.append(t)
	return ends


## Trims the empty margins off the frames, shrinks them if they are very large, finds the
## feet, and works out how big to draw them so they match the idle clip.
static func _build_clip(src: ClipSource, frames: Array[Image], durations: PackedFloat64Array,
		options: PackOptions, idle_height: float, idle_shrink: float) -> SpriteClip:
	# Frames in one clip must share a size so they can share an anchor.
	var frame_w := 0
	var frame_h := 0
	for image in frames:
		frame_w = maxi(frame_w, image.get_width())
		frame_h = maxi(frame_h, image.get_height())

	# The smallest box that holds everything drawn in any of the frames.
	var bounds := Rect2i()
	var found := false
	for used: Rect2i in Parallel.map(frames, func(image: Image) -> Rect2i: return image.get_used_rect()):
		if used.size.x <= 0 or used.size.y <= 0:
			continue
		bounds = used if not found else bounds.merge(used)
		found = true
	# Everything drawn, however faintly: this much of each frame is kept.
	var drawn := bounds
	if found:
		# What counts as the drawing, for its size and where its feet are.
		bounds = _ignore_faint_edges(frames, bounds)
		found = bounds.size.x > 0 and bounds.size.y > 0
	if not found:
		bounds = Rect2i(0, 0, frame_w, frame_h)
		drawn = bounds

	# Trim the empty margin, leaving a pixel of breathing room for smooth edges. The faint
	# edges are kept: cutting them off would leave a straight line through a soft glow or shadow.
	var crop_left := maxi(0, drawn.position.x - 1)
	var crop_top := maxi(0, drawn.position.y - 1)
	var crop_right := mini(frame_w, drawn.end.x + 1)
	var crop_bottom := mini(frame_h, drawn.end.y + 1)
	var crop := Rect2i(crop_left, crop_top, crop_right - crop_left, crop_bottom - crop_top)

	var shrink := 1.0
	var longest := maxi(crop.size.x, crop.size.y)
	if not options.pixel_art and longest > max_frame_side:
		shrink = float(max_frame_side) / longest
	var out_w := maxi(1, roundi(crop.size.x * shrink))
	var out_h := maxi(1, roundi(crop.size.y * shrink))

	var content_w := bounds.size.x * shrink
	var content_h := bounds.size.y * shrink
	# Everything is drawn relative to the idle clip. Clips are assumed to share its pixel
	# scale, so any difference in how much each was shrunk is cancelled out; or heights are
	# matched outright when the pack asks for that.
	var scale := src.scale
	if src.key != "idle":
		if options.normalize and idle_height > 0.0:
			scale *= idle_height / maxf(1.0, content_h)
		else:
			scale *= idle_shrink / shrink
	# How many of this clip's pixels make one character height (the idle clip's height), for
	# finding where a hat goes (see HatSpots.find).
	var unit := idle_height / scale if src.key != "idle" and idle_height > 0.0 else content_h

	var pixel_art := options.pixel_art
	# Where a hat sits is not looked for at all in a build that leaves hats out (see Features): the
	# clip then has no hat places, which is no hat anywhere in it (see SpriteCharacter.hat_spot). (Not
	# Features.in_build: this can run on another thread, where no unlocker may be asked.)
	var hatted := not Features.left_out("hats")
	# What character.json says about the clip's hats, if it says how to put them right. A clip whose
	# buddy turns round in some frames, where its hat turns with it, also needs how wide the buddy is
	# in each frame (see HatSpots.Rule.turn).
	var given: Variant = options.hats.get(src.key)
	var rule: HatSpots.Rule = given if given is HatSpots.Rule else null
	var turns := hatted and rule != null and not rule.turn.is_empty()
	var kept: Array[Image] = []
	var places := PackedVector3Array()
	var breadths := PackedFloat32Array()
	# Every frame is worked on by itself, so they are shared out over a few threads: this is
	# where most of the time of loading a clip goes.
	for done: Array in Parallel.map(frames, func(image: Image) -> Array:
			var cell := image.get_region(crop)
			if shrink < 1.0:
				cell.resize(out_w, out_h, Image.INTERPOLATE_LANCZOS)
			# Where a hat sits, from the picture as it is now (its smaller copies are not made yet).
			var spots := HatSpots.find(cell, unit, options.hat_under) if hatted else PackedVector3Array()
			var breadth := HatSpots.breadth(cell, unit) if turns else NAN
			# Give the invisible pixels round the edge the colour of their visible neighbours, so
			# smoothing when the picture is scaled does not leave a dark rim round the character.
			cell.fix_alpha_edges()
			if not pixel_art:
				# Smaller copies for when the mate is drawn small, so it stays smooth.
				cell.generate_mipmaps()
			return [cell, spots, breadth]):
		kept.append(done[0])
		places.append_array(done[1])
		breadths.append(done[2])
	var anchor_x: float
	var anchor_y: float
	if src.has_anchor:
		anchor_x = (src.anchor.x - crop.position.x) * shrink
		anchor_y = (src.anchor.y - crop.position.y) * shrink
	else:
		# The feet are assumed to be at the bottom middle of the drawing.
		anchor_x = (bounds.position.x + bounds.size.x / 2.0 - crop.position.x) * shrink
		anchor_y = (bounds.end.y - crop.position.y) * shrink

	var clip := SpriteClip.create(kept, Vector2i(out_w, out_h))
	clip.key = src.key
	clip.hats = HatSpots.steady(rule.blanked(places) if rule != null else places, unit, Vector2(anchor_x, anchor_y),
			options.hat_home)
	if turns:
		clip.hats = rule.turned(clip.hats)
		clip.hat_turns = rule.turns_of(places, breadths, clip.hats, unit)
	clip.ends = _end_times(durations)
	clip.loop = src.loop
	clip.anchor_x = anchor_x
	clip.anchor_y = anchor_y
	if src.has_grip:
		clip.grip_x = (src.grip.x - crop.position.x) * shrink
		clip.grip_y = (src.grip.y - crop.position.y) * shrink
		clip.grip_colour = _colour_at(kept[0], Vector2(clip.grip_x, clip.grip_y)) if not kept.is_empty() else Color.TRANSPARENT
	if src.key == "idle" and not kept.is_empty() and options.main_colour.a <= 0.0:
		# (What a colour variant turns: see ColourVariants. Once, from the first picture.)
		clip.main_colour = ColourVariants.main_colour_of(kept[0], options.skin)
	clip.content_width = content_w
	clip.content_height = content_h
	clip.scale = scale
	clip.shrink = shrink
	return clip


## Shrinks [param bounds] past rows and columns where every pixel of every frame is almost
## invisible (12 or less out of 255), so a faint smudge of shadow or anti-aliasing does not
## count as part of the drawing.
static func _ignore_faint_edges(frames: Array[Image], bounds: Rect2i) -> Rect2i:
	var x0 := bounds.position.x
	var y0 := bounds.position.y
	var x1 := bounds.end.x
	var y1 := bounds.end.y
	while y0 < y1 and _is_faint(frames, Rect2i(x0, y0, x1 - x0, 1)):
		y0 += 1
	while y1 > y0 and _is_faint(frames, Rect2i(x0, y1 - 1, x1 - x0, 1)):
		y1 -= 1
	while x0 < x1 and _is_faint(frames, Rect2i(x0, y0, 1, y1 - y0)):
		x0 += 1
	while x1 > x0 and _is_faint(frames, Rect2i(x1 - 1, y0, 1, y1 - y0)):
		x1 -= 1
	return Rect2i(x0, y0, x1 - x0, y1 - y0)


## True if no pixel inside [param area] of any frame is more than faintly visible.
static func _is_faint(frames: Array[Image], area: Rect2i) -> bool:
	for image in frames:
		var data := image.get_region(area).get_data()  # RGBA bytes: every 4th one is alpha
		for i in range(3, data.size(), 4):
			if data[i] > 12:
				return false
	return true


# ---- Where a hat sits (see HatSpots) ------------------------------------------------

## A clip's entry in "hats" in character.json (see [member SpriteCharacter.hats]): [code]false[/code]
## for no hat in that clip; [code][x, y, width][/code] (or with a tilt in degrees, forward, as a fourth
## number) for one place in every frame, in character heights, x forward of the middle and y up from
## the feet, like "mouth"; or [code]{"shift": [x, y], "tilt": degrees, "width": w, "hide": [[first,
## last], ...], "hold": [[first, last], ...], "turn": [[first, last], ...]}[/code] (any of them) to
## put right the place found in each frame (see [HatSpots.Rule]). Returns false, a Vector4, a Rule, or null if it is
## none of those.
static func _hat_entry(value: Variant) -> Variant:
	if value is bool and not value:
		return false
	if value is Dictionary:
		var d: Dictionary = value
		var rule := HatSpots.Rule.new()
		var shift: Variant = d.get("shift")
		if shift is Array and (shift as Array).size() == 2 and _is_number(shift[0]) and _is_number(shift[1]):
			rule.shift = Vector2(clampf(float(shift[0]), -1.0, 1.0), clampf(float(shift[1]), -1.0, 1.0))
		if _is_number(d.get("tilt")):
			rule.tilt = clampf(float(d["tilt"]), -180.0, 180.0)
		if _is_number(d.get("width")):
			rule.width = clampf(float(d["width"]), 0.0, 1.5)
		rule.hide = _frame_ranges(d.get("hide"))
		rule.hold = _frame_ranges(d.get("hold"))
		rule.turn = _frame_ranges(d.get("turn"))
		return rule
	if not value is Array:
		return null
	var list: Array = value
	if list.size() < 3 or list.size() > 4:
		return null
	for number: Variant in list:
		if not _is_number(number):
			return null
	return Vector4(clampf(float(list[0]), -1.0, 1.0), clampf(float(list[1]), -0.5, 2.0), clampf(float(list[2]), 0.05, 1.5),
			clampf(float(list[3]), -180.0, 180.0) if list.size() == 4 else 0.0)


## Ranges of frames from character.json: [code][first, last][/code], or a list of them; each first
## and last frame counting from 0. Anything else is left out.
static func _frame_ranges(value: Variant) -> Array[Vector2i]:
	var ranges: Array[Vector2i] = []
	if not value is Array:
		return ranges
	var list: Array = value
	if list.size() == 2 and _is_number(list[0]) and _is_number(list[1]):
		list = [list]
	for each: Variant in list:
		if each is Array and (each as Array).size() == 2 and _is_number(each[0]) and _is_number(each[1]):
			var first := clampi(int(each[0]), 0, MAX_FRAMES_PER_CLIP)
			ranges.append(Vector2i(first, clampi(int(each[1]), first, MAX_FRAMES_PER_CLIP)))
	return ranges


# ---- Background removal ---------------------------------------------------------------

static func _maybe_remove_background(image: Image, options: PackOptions) -> void:
	if options.remove_background == 0:
		return
	if options.has_key_color:
		_flood_remove(image, options.key_color, options.tolerance)
		return
	# Otherwise only pictures with no transparency at all whose four corners agree on a
	# colour are touched. Art that already has transparency is never altered.
	if image.detect_alpha() != Image.ALPHA_NONE:
		return
	var corner: Variant = _corner_colour(image, options.tolerance)
	if corner != null:
		_flood_remove(image, corner, options.tolerance)


## The colour of the top-left corner, if all four corners are (nearly) that colour.
static func _corner_colour(image: Image, tolerance: int) -> Variant:
	var w := image.get_width()
	var h := image.get_height()
	var a := image.get_pixel(0, 0)
	for other in [image.get_pixel(w - 1, 0), image.get_pixel(0, h - 1), image.get_pixel(w - 1, h - 1)]:
		if _colour_distance(other, a.r8, a.g8, a.b8) > tolerance:
			return null
	return a


static func _colour_distance(c: Color, r: int, g: int, b: int) -> int:
	return maxi(absi(c.r8 - r), maxi(absi(c.g8 - g), absi(c.b8 - b)))


## Erases the background colour starting from the edges of the picture and working inwards,
## so patches of the same colour inside the character (white eyes on a white backdrop) survive.
static func _flood_remove(image: Image, key: Color, tolerance: int) -> void:
	var w := image.get_width()
	var h := image.get_height()
	var data := image.get_data()  # RGBA, 4 bytes per pixel, row by row
	var visited := PackedByteArray()
	visited.resize(w * h)
	var soft := int(tolerance * 2.2) + 1
	var key_channels := [key.r8, key.g8, key.b8]

	# Pixels still to look at, starting with every pixel round the border.
	var todo := PackedInt32Array()
	for x in range(w):
		todo.append(x)
		todo.append((h - 1) * w + x)
	for y in range(h):
		todo.append(y * w)
		todo.append(y * w + w - 1)

	while not todo.is_empty():
		var i := todo[todo.size() - 1]
		todo.resize(todo.size() - 1)
		if visited[i] != 0:
			continue
		visited[i] = 1

		var o := i * 4
		var alpha := data[o + 3]
		var d := 0
		if alpha != 0:
			d = maxi(absi(data[o] - key.r8), maxi(absi(data[o + 1] - key.g8), absi(data[o + 2] - key.b8)))
		if d <= tolerance:
			# Background: clear it, and carry on to its neighbours.
			data[o] = 0
			data[o + 1] = 0
			data[o + 2] = 0
			data[o + 3] = 0
			var x := i % w
			@warning_ignore("integer_division")
			var y := i / w
			if x > 0:
				todo.append(i - 1)
			if x < w - 1:
				todo.append(i + 1)
			if y > 0:
				todo.append(i - w)
			if y < h - 1:
				todo.append(i + w)
		elif d < soft:
			# An edge pixel that is partly background. Keep a matching share of it and take
			# the background colour back out, so no halo of it is left round the character.
			var keep := float(d - tolerance) / float(soft - tolerance)
			var new_alpha := int(alpha * keep)
			for c in range(3):
				var premultiplied := data[o + c] * alpha / 255.0
				var cleaned := clampf(premultiplied - float(key_channels[c]) * (1.0 - keep), 0.0, 255.0 * keep)
				data[o + c] = clampi(roundi(cleaned * 255.0 / new_alpha), 0, 255) if new_alpha > 0 else 0
			data[o + 3] = new_alpha

	image.set_data(w, h, false, Image.FORMAT_RGBA8, data)


# ---- Small helpers --------------------------------------------------------------------

## Godot's JSON reader is strict. People writing character.json by hand often leave
## comments or a comma after the last item, so those are taken out first.
static func strip_json_extras(text: String) -> String:
	return _strip_trailing_commas(_strip_comments(text))


## Removes // line comments and /* block comments */, leaving text inside "strings" alone.
static func _strip_comments(text: String) -> String:
	var out := PackedStringArray()
	var i := 0
	var n := text.length()
	var in_string := false
	while i < n:
		var ch := text[i]
		if in_string:
			out.append(ch)
			if ch == "\\" and i + 1 < n:
				# An escaped character, such as \" inside a string, is kept as it is.
				out.append(text[i + 1])
				i += 1
			elif ch == "\"":
				in_string = false
			i += 1
		elif ch == "\"":
			in_string = true
			out.append(ch)
			i += 1
		elif ch == "/" and i + 1 < n and text[i + 1] == "/":
			while i < n and text[i] != "\n":
				i += 1
		elif ch == "/" and i + 1 < n and text[i + 1] == "*":
			i += 2
			while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
				i += 1
			i += 2
		else:
			out.append(ch)
			i += 1
	return "".join(out)


## Removes a comma that comes straight before a closing } or ], leaving "strings" alone.
static func _strip_trailing_commas(text: String) -> String:
	var out := PackedStringArray()
	var i := 0
	var n := text.length()
	var in_string := false
	while i < n:
		var ch := text[i]
		if in_string:
			out.append(ch)
			if ch == "\\" and i + 1 < n:
				out.append(text[i + 1])
				i += 1
			elif ch == "\"":
				in_string = false
		elif ch == "\"":
			in_string = true
			out.append(ch)
		elif ch == ",":
			var j := i + 1
			while j < n and text[j] in [" ", "\t", "\r", "\n"]:
				j += 1
			if j >= n or (text[j] != "}" and text[j] != "]"):
				out.append(ch)
		else:
			out.append(ch)
		i += 1
	return "".join(out)


## Parses JSON leniently (see [method strip_json_extras]). Returns null if it is not valid.
static func parse_json(text: String) -> Variant:
	if text.length() > MAX_JSON_CHARACTERS:
		return null
	var json := JSON.new()
	if json.parse(strip_json_extras(text)) != OK:
		return null
	return json.data


## Sorts names so that "frame2" comes before "frame10", ignoring upper and lower case.
static func natural_sort(names: PackedStringArray) -> PackedStringArray:
	var list := Array(names)
	list.sort_custom(Callable(SpritePackLoader, "_natural_less"))
	return PackedStringArray(list)


static func _natural_less(a: String, b: String) -> bool:
	return a.naturalnocasecmp_to(b) < 0


## The colour of [param image] round [param at] (its pixels): the average of the solid pixels in a
## small square there, or transparent when most of them are see-through (no hand there).
static func _colour_at(image: Image, at: Vector2) -> Color:
	var total := Color(0.0, 0.0, 0.0, 0.0)
	var solid := 0
	var looked := 0
	var cx := roundi(at.x)
	var cy := roundi(at.y)
	for y in range(cy - 2, cy + 3):
		for x in range(cx - 2, cx + 3):
			if x < 0 or y < 0 or x >= image.get_width() or y >= image.get_height():
				continue
			looked += 1
			var c := image.get_pixel(x, y)
			if c.a >= 0.5:
				total += Color(c.r, c.g, c.b, 1.0)
				solid += 1
	if looked == 0 or solid * 2 < looked:
		return Color.TRANSPARENT
	return Color(total.r / solid, total.g / solid, total.b / solid, 1.0)
