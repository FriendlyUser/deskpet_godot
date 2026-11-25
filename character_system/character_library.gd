class_name CharacterLibrary
## Finds every character the user can pick, and loads them when they are wanted.
##
## Characters are folders inside a "characters" folder. Three places are searched, in this
## order, and the first folder with a given name wins (so a user can replace a bundled
## character by making a folder of the same name in their own characters folder):
## [br]1. a folder given on the command line with [code]--characters <folder>[/code]
## [br]2. the user's own folder, [code]user://characters[/code] (see [Log] for where that is)
## [br]3. the characters that ship with the app, [code]res://characters[/code]
##
## A folder is a [b]picture character[/b] if it holds images, and a [b]drawn character[/b]
## if it holds a [code]character.gd[/code] script (only inside [code]res://characters[/code],
## because loading scripts from a user's folder would let anyone run code on their computer).
## Folders whose names start with "." or "_" are skipped; that is where templates and working
## files live.

## The character drawn in code that every other one falls back to. It is always there.
const BUILT_IN_ID := "remix"
## What a brand new mate starts as.
const DEFAULT_ID := "kori"
## The characters that ship with the app.
const APP_FOLDER := "res://characters"
## The user's own characters.
const USER_FOLDER := "user://characters"
## The script a drawn character's folder must contain.
const DRAWN_SCRIPT := "character.gd"

## How long a clip stays in memory after it was last drawn, in seconds.
const CLIP_LIFETIME := 60.0


## A character the user can pick, before any of its pictures are loaded.
class CharacterInfo:
	## The folder name, used as the id (e.g. "kori").
	var id := ""
	## The name shown in the menu.
	var display_name := ""
	## Where the folder is.
	var folder := ""
	## True for a drawn character (a character.gd script), false for a picture character.
	var drawn := false

	func _init(character_id: String, name: String, path: String, is_drawn: bool) -> void:
		id = character_id
		display_name = name
		folder = path
		drawn = is_drawn


## Extra folder to search, from the command line. Empty for none.
var extra_folder := ""
## True while mates are on screen: a picture character then only decodes the clips it is
## showing, and lets them go again later. Tools that want every frame up front turn it off.
var clips_on_demand := true

var _available: Array[CharacterInfo] = []
var _loaded: Dictionary = {}  # id -> CharacterBase
var _errors: Dictionary = {}  # id -> String
var _built_in: CharacterBase


func _init() -> void:
	_built_in = _make_drawn(BUILT_IN_ID, APP_FOLDER.path_join(BUILT_IN_ID))
	if _built_in == null:
		# Should never happen: the built-in character is part of the app. A blank character
		# keeps the app running so the problem can be seen in the log.
		Log.error("The built-in character could not be created")
		_built_in = DrawnCharacter.new()
		_built_in.id = BUILT_IN_ID
		_built_in.display_name = "Built-in"


## Every character found by the last [method scan].
func available() -> Array[CharacterInfo]:
	return _available


## The character that is always there.
func built_in() -> CharacterBase:
	return _built_in


## Why a character could not be loaded, or what is wrong with one of its clips ("" if nothing).
func error_for(id: String) -> String:
	var key := id.to_lower()
	if _errors.has(key):
		return _errors[key]
	if _loaded.has(key):
		return (_loaded[key] as CharacterBase).problem()
	return ""


## Looks through the character folders again. Characters loaded before are let go of and
## read afresh the next time they are asked for.
func scan() -> void:
	for character: CharacterBase in _loaded.values():
		character.close()
	_loaded.clear()
	_errors.clear()

	var list: Array[CharacterInfo] = []
	var seen := {}
	list.append(CharacterInfo.new(BUILT_IN_ID, _built_in.display_name, APP_FOLDER.path_join(BUILT_IN_ID), true))
	seen[BUILT_IN_ID] = true

	for root in [extra_folder, USER_FOLDER, APP_FOLDER]:
		if root == "" or DirAccess.open(root) == null:
			continue
		var in_app: bool = root == APP_FOLDER
		for sub in SpritePackLoader.list_dirs(root):
			var id := sub.to_lower()
			if seen.has(id):
				if id == BUILT_IN_ID and not in_app:
					Log.error("%s/%s was skipped: '%s' is the name of the built-in character" % [root, sub, BUILT_IN_ID])
				continue
			var folder: String = root.path_join(sub)
			if in_app and ResourceLoader.exists(folder.path_join(DRAWN_SCRIPT)):
				var drawn := _make_drawn(id, folder)
				if drawn != null:
					seen[id] = true
					list.append(CharacterInfo.new(id, drawn.display_name, folder, true))
					_loaded[id] = drawn
				continue
			if not SpritePackLoader.looks_like_pack(folder):
				continue
			seen[id] = true
			list.append(CharacterInfo.new(id, SpritePackLoader.read_display_name(folder), folder, false))
	_available = list


## The [CharacterInfo] with this id, or null.
func find(id: String) -> CharacterInfo:
	var key := id.to_lower()
	for info in _available:
		if info.id == key:
			return info
	return null


## Loads a character, falling back to the built-in one if it is missing or broken.
## A picture character comes back ready to be shown, with its idle clip in memory.
func load_character(id: String) -> CharacterBase:
	var key := id.to_lower()
	if key == "" or key == BUILT_IN_ID:
		return _built_in

	var character: CharacterBase = _loaded.get(key)
	if character == null:
		var info := find(key)
		if info == null:
			# The default character is a pack on disk. A copy of the app without it has
			# nothing wrong with it; the built-in one just stands in.
			if key == DEFAULT_ID:
				Log.info("The default character '%s' is not installed; using the built-in one" % key)
			else:
				_errors[key] = "Character folder not found."
				Log.error("Character '%s' was not found; using the built-in one" % key)
			return _built_in

		var result: Variant = SpritePackLoader.load_pack(info.id, info.folder)
		if result is String:
			_errors[key] = result
			Log.error("Could not load character '%s' from %s: %s" % [key, info.folder, result])
			return _built_in
		character = result
		_loaded[key] = character
		_errors.erase(key)
		# Only the idle clip has been decoded. The rest are gone through in the background
		# so that a damaged one is reported now, as the pack is loaded.
		if clips_on_demand and character is SpriteCharacter:
			(character as SpriteCharacter).check_clips()

	# A character nobody has drawn for a while has let go of its frames, so this may be where
	# its idle clip is read again.
	if character is SpriteCharacter:
		var sprite := character as SpriteCharacter
		if not sprite.load_now(not clips_on_demand) or (not clips_on_demand and sprite.problem() != ""):
			_loaded.erase(key)
			_errors[key] = sprite.problem() if sprite.problem() != "" else "The idle clip could not be read."
			sprite.close()
			Log.error("Character '%s' cannot be used (%s); using the built-in one" % [key, _errors[key]])
			return _built_in
	return character


## Lets go of the frames of clips that nothing has drawn for [param unused_for] seconds, and
## returns how many bytes that freed. They come back by themselves the next time they are drawn.
func release_unused_clips(unused_for: float = CLIP_LIFETIME) -> int:
	var freed := 0
	for character: CharacterBase in _loaded.values():
		freed += character.release_unused(unused_for)
	return freed


## Finishes all background work. Call before the app quits.
func close_all() -> void:
	for character: CharacterBase in _loaded.values():
		character.close()


## Creates the user's characters folder, with a short how-to in it, and returns its full path
## on disk (ready to open in the file manager).
static func ensure_user_folder() -> String:
	DirAccess.make_dir_recursive_absolute(USER_FOLDER)
	var readme := USER_FOLDER.path_join("README.txt")
	if not FileAccess.file_exists(readme):
		var file := FileAccess.open(readme, FileAccess.WRITE)
		if file != null:
			file.store_string("\n".join(PackedStringArray([
				"DeskDancer characters",
				"=====================",
				"",
				"Each character is a folder in here. Put your own image files in it:",
				"",
				"    my-character/",
				"        idle.png              the only file you really need (transparent background)",
				"        walk_8x1.png          optional animations: walk, sit, sleep, drag, fall",
				"        dance_spin_6x1.png    anything else becomes an extra dance move",
				"",
				"Animations are sprite sheets: one picture holding a grid of frames, with the grid",
				"size in the name (walk_8x1.png is 8 frames across, 1 row down). A folder of",
				"numbered frames works as well: walk/001.png, walk/002.png, ...",
				"GIF and animated WebP files cannot be read; turn them into sprite sheets first.",
				"",
				"Then right-click the mate and choose Character > Reload characters.",
				"",
				"An optional character.json sets the name, size, frame rate and more.",
				"",
			])))
			file.close()
	return ProjectSettings.globalize_path(USER_FOLDER)


func _make_drawn(id: String, folder: String) -> CharacterBase:
	var path := folder.path_join(DRAWN_SCRIPT)
	if not ResourceLoader.exists(path):
		return null
	var script := load(path) as GDScript
	if script == null or not script.can_instantiate():
		Log.error("%s could not be loaded; check it for mistakes in the Godot editor" % path)
		return null
	var made: Variant = script.new()
	if not made is CharacterBase:
		Log.error("%s must start with \"extends DrawnCharacter\"" % path)
		return null
	var character: CharacterBase = made
	character.id = id
	if character.display_name == "":
		character.display_name = folder.get_file()
	return character
