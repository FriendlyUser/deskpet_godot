class_name CharacterLibrary
## Finds every character the user can pick, and loads them when they are wanted.
##
## Characters are folders inside a "characters" folder. Several places are searched, in this
## order, and the first folder with a given name wins (so a user can replace a bundled
## character by making a folder of the same name in their own characters folder):
## [br]1. a folder given on the command line with [code]--characters <folder>[/code]
## [br]2. the folders listed in [code]characters_search[/code] in [BuddyConfig]; out of the box
##   that is the user's own folder ([code]user://characters[/code]), a [code]characters[/code]
##   folder next to the program, and the characters that ship with the app
##   ([code]res://characters[/code]).
## [br]3. on Steam, the Workshop buddies the player subscribed to ([SteamService]). Each is known
##   as "workshop-" and its item number, and is read-only (Steam replaces its files when its
##   author updates it); "Make an editable copy" in Buddy Studio gives the player one to change.
##
## A folder is a [b]picture character[/b] if it holds images, and a [b]drawn character[/b]
## if it holds a [code]character.gd[/code] script (only inside the project, in a
## [code]res://[/code] folder, because loading scripts from a user's folder would let any
## download run code on their computer).
## Folders whose names start with "." or "_" are skipped; that is where templates and working
## files live.

## The character drawn in code that every other one falls back to. It is always there.
const BUILT_IN_ID := "remix"
## What a brand new mate starts as when [BuddyConfig] does not say (see [method default_id]).
const DEFAULT_ID := "panda"
## The characters that ship with the app.
const APP_FOLDER := "res://characters"
## The user's own characters, out of the box. The folder actually used for new characters is
## [code]characters_save_to[/code] in [BuddyConfig] (see [method save_folder]).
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
	## True if its files can be changed here (false for characters inside an exported build,
	## and for Workshop buddies, whose files belong to Steam).
	var writable := false
	## The Steam Workshop item this buddy came from (0 for any other buddy).
	var workshop_id := 0

	func _init(character_id: String, name: String, path: String, is_drawn: bool, from_workshop: int = 0) -> void:
		id = character_id
		display_name = name
		folder = path
		drawn = is_drawn
		workshop_id = from_workshop
		writable = from_workshop == 0 and BuddyConfig.is_writable(path)

	## True for a character that ships inside the app (a res:// folder).
	func is_bundled() -> bool:
		return folder.begins_with("res://")

	## True for a character that came from the Steam Workshop.
	func is_workshop() -> bool:
		return workshop_id != 0


## Extra folder to search, from the command line. Empty for none.
var extra_folder := ""
## The folders to search, in order. Empty (the usual) means "the ones in [BuddyConfig]";
## tests and tools can set their own.
var folders := PackedStringArray()
## The Workshop buddies, when a test or tool sets them itself; null (the usual) asks Steam.
var workshop: Variant = null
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
	_close_loaded()
	_errors.clear()

	var list: Array[CharacterInfo] = []
	var seen := {}
	list.append(CharacterInfo.new(BUILT_IN_ID, _built_in.display_name, APP_FOLDER.path_join(BUILT_IN_ID), true))
	seen[BUILT_IN_ID] = true

	for root in search_folders():
		if DirAccess.open(root) == null:
			continue
		# Code is only ever loaded from inside the project.
		var in_app: bool = root.begins_with("res://")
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

	# Buddies from the Steam Workshop come last, so a copy in the user's own folder wins.
	for item in workshop_items():
		var id: String = item["id"]
		var folder: String = item["folder"]
		if seen.has(id) or not SpritePackLoader.looks_like_pack(folder):
			continue
		seen[id] = true
		list.append(CharacterInfo.new(id, SpritePackLoader.read_display_name(folder), folder, false, int(item["file_id"])))
	_available = list


## The Workshop buddies to list: an Array of {"id", "file_id", "folder"}. Out of the box they come
## from [SteamService] (none without Steam, or when [code]steam_workshop[/code] is off in
## [BuddyConfig]); tests and tools can set [member workshop] instead.
func workshop_items() -> Array[Dictionary]:
	if workshop is Array:
		var given: Array[Dictionary] = []
		given.assign(workshop)
		return given
	if not BuddyConfig.current().steam_workshop:
		return []
	return SteamService.current().workshop_buddies()


## The folders searched by [method scan], in order: the command line's, then [member folders]
## (or, if that is empty, the ones in [BuddyConfig]).
func search_folders() -> PackedStringArray:
	if folders.is_empty():
		return BuddyConfig.current().search_folders(extra_folder)
	var out := PackedStringArray()
	for folder in ([extra_folder] if extra_folder != "" else []) + Array(folders):
		if not out.has(folder):
			out.append(folder)
	return out


## The character a brand new mate starts as (from [BuddyConfig]).
static func default_id() -> String:
	var id := BuddyConfig.current().default_character
	return id if id != "" else DEFAULT_ID


## The folder new and imported characters are saved in (from [BuddyConfig]).
static func save_folder() -> String:
	return BuddyConfig.current().save_folder()


## The [CharacterInfo] with this id, or null.
func find(id: String) -> CharacterInfo:
	var key := id.to_lower()
	for info in _available:
		if info.id == key:
			return info
	return null


## The buddy [param id]'s own dances and then its actions, as [code][clip key, menu name][/code]
## pairs, in the order the buddy lists them (nothing for a buddy that is not there). A picture
## buddy's are read from its files, as the animation editor reads them, without loading a single
## picture: loading the buddy just for its list made the Settings page slow to open on a phone.
## (One drawn in code has no pictures to load.) The files are read each time: remember the answer
## where it is asked for often.
func own_moves_of(id: String) -> Array:
	var list: Array = []
	var info := find(id)
	if info != null and info.drawn:
		var character := load_character(id)
		for clip in character.dance_clips:
			list.append([clip.id, clip.display_name])
		for action in character.action_clips:
			list.append([action.id, action.display_name])
	elif info != null:
		var described: Variant = SpritePackLoader.describe_pack(info.folder)
		if described is Dictionary:
			var sources: Dictionary = described["sources"]
			var keys: Array = sources.keys()
			keys.sort()
			for kind in ["dance", SpritePackLoader.ACTION_PREFIX]:
				for key: String in keys:
					if key.begins_with(kind):
						var src: SpritePackLoader.ClipSource = sources[key]
						list.append([key, src.display_name if src.display_name != "" else SpritePackLoader.pretty_name(key)])
	return list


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
			if key == default_id():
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


## Finishes all background work and closes every character loaded so far (see
## [method CharacterBase.close]). Call before the app quits. A character asked for after this
## is read afresh.
func close_all() -> void:
	_close_loaded()


## Calls off the background work of every character loaded so far, without waiting for it (see
## [method CharacterBase.call_off]): what they had queued does nothing when a thread gets to it,
## and they start nothing more. [method close_all] then waits for what is still running. Called
## as the app quits, before [method BackgroundWork.stop] waits for all background work.
func call_off_all() -> void:
	for character: CharacterBase in _loaded.values():
		character.call_off()


## Closes every character loaded so far and forgets them. Their background work is all called off
## first ([method call_off_all]), and only then is each one closed, which waits: that way none of
## the work they had queued runs while the first is waited for.
func _close_loaded() -> void:
	call_off_all()
	for character: CharacterBase in _loaded.values():
		character.close()
	_loaded.clear()


## Creates the folder new characters are saved in, with a short how-to in it, and returns
## its full path on disk (ready to open in the file manager).
static func ensure_user_folder() -> String:
	return ensure_folder(save_folder())


## Creates [param folder] (a characters folder) with a short how-to in it, if it is writable,
## and returns its full path on disk.
static func ensure_folder(folder: String) -> String:
	if BuddyConfig.is_writable(folder):
		DirAccess.make_dir_recursive_absolute(folder)
	var readme := folder.path_join("README.txt")
	if BuddyConfig.is_writable(folder) and not FileAccess.file_exists(readme):
		var file := FileAccess.open(readme, FileAccess.WRITE)
		if file != null:
			file.store_string("\n".join(PackedStringArray([
				"Buddy Studio Desktop characters",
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
				"Animated GIFs are converted for you: drop them on a mate, put them in the inbox",
				"folder, or use Buddy Studio > Add sprites. (Animated WebP files cannot be read.)",
				"",
				"Then right-click the mate and choose Character > Reload characters.",
				"",
				"An optional character.json sets the name, size, frame rate and more.",
				"Buddy Studio (right-click a mate) does all of this by pointing and clicking.",
				"",
			])))
			file.close()
	return ProjectSettings.globalize_path(folder)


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
