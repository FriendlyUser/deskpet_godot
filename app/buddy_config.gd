class_name BuddyConfig
## The toolkit's settings for a build: where buddies live, where new ones are saved, the
## inbox that adds buddies automatically, where exports go, and what is shown to users.
##
## [b]Who sets what.[/b]
## [br]- [b]Game makers[/b] edit [code]res://config/buddy_config.json[/code]. It ships inside every
##   build, and every setting in it is explained with a comment.
## [br]- [b]Users[/b] choose where their own characters are saved on the Settings page, which
##   writes [code]user://buddy_config.json[/code] (see [method set_characters_folder]). The same
##   file can hold any of the other settings too.
## [br]- [b]Scripts and installers[/b] can add [code]--config <file>[/code] on the command line.
## [br]Each file is laid over the one before (defaults, then the project's file, then the user's,
## then the command line's). A file only needs the settings it changes.
## [br][b]Features are the build's to give.[/b] The user's file and the command line's can switch a
## feature off (see [Features]: the "features" object, and older switches such as
## [member allow_api_keys]), but never on: only the project's file says what the build has, so a
## store build that leaves a feature out, or keeps it for an unlock, cannot be talked round by a
## file the player writes.
##
## [b]Paths.[/b] A folder can be written as any of:
## [br]- [code]{user}/characters[/code]: the app's user folder (see [Log] for where that is).
## [br]- [code]{exe}/characters[/code]: next to the program, for "portable" builds on a USB stick.
##   (When run from the Godot editor, [code]{exe}[/code] is the project folder.)
## [br]- [code]{documents}/My Buddies[/code], [code]{desktop}/Buddies[/code]: the user's Documents or
##   Desktop folder.
## [br]- [code]res://characters[/code]: inside the project (read-only in an exported build).
## [br]- [code]user://...[/code], or a full path such as [code]D:/Buddies[/code].
##
## [b]Labels[/b] (every text the app shows) are configured in separate files; see [Labels].
##
## Everywhere else in the code, read the settings with [code]BuddyConfig.current()[/code].

## The project's settings, shipped with every build.
const PROJECT_FILE := "res://config/buddy_config.json"
## This computer's settings (the Settings page writes this one). Tests point it somewhere else.
static var user_file := "user://buddy_config.json"
## The project's renamed labels, shipped with every build.
const PROJECT_LABELS := "res://config/labels.json"
## This computer's renamed labels.
const USER_LABELS := "user://labels.json"

## Folders searched for buddies, in order. When two folders hold a buddy with the same folder
## name, the earlier one wins; that is how a user's copy replaces a bundled buddy.
var characters_search := PackedStringArray(["{user}/characters", "{exe}/characters", "res://characters"])
## Where new, copied and imported buddies are saved. Must be a folder users can write to.
var characters_save_to := "{user}/characters"
## The buddy a brand new mate starts as (a folder name).
var default_character := "panda"
## A folder watched for new buddies: drop a folder, ZIP, picture or GIF in it and it is added
## to [member characters_save_to] by itself, then moved to the inbox's "_done" folder.
var inbox_folder := "{user}/inbox"
## False switches the inbox off completely.
var inbox_enabled := true
## How often the running app looks in the inbox, in seconds. 0 = only at start-up and when
## the characters are reloaded.
var inbox_watch_seconds := 5.0
## What happens when something in the inbox has the same name as a buddy that is already in
## [member characters_save_to]: "update" adds and replaces files in it (keeping the rest),
## "replace" deletes the old one first, "new" keeps both (the new one gets a number).
var inbox_mode := "update"
## Pictures, GIFs, folders and ZIP files dropped on a mate become a new buddy.
var accept_dropped_files := true
## Where Buddy Studio and the command line save GIF and PNG exports.
var exports_folder := "{user}/exports"
## Show "Settings..." in the right-click menu.
var settings_in_menu := true
## Show "Buddy Studio..." in the right-click menu. Builds for people who should not edit
## buddies can switch it off; "Settings..." then opens the Settings page on its own.
var studio_in_menu := true
## Show the folder and checking items in the Character menu.
var character_tools_in_menu := true
## Let users add their OWN Google Gemini or Anthropic key in Buddy Studio (the "AI keys" tab),
## and use it from the AI prompts tab. The toolkit never ships a key; switch this off for builds
## that should never contact an AI service at all.
var allow_api_keys := true
## The game's App ID in Steamworks (0 = not on Steam). Steam is only used when the GodotSteam
## add-on is in the build too; see [SteamService] and docs/STEAM.md.
var steam_app_id := 0
## When the program was started some other way than by Steam (a double-click, "Start when I log
## in"), have Steam start it again, so achievements, the Workshop and playtime always work.
var steam_restart_through_steam := true
## Show the Steam Workshop buddies the player subscribed to, and "Share on the Workshop" in
## Buddy Studio (only on Steam).
var steam_workshop := true
## Keep achievements (always on this computer; on Steam too, when there is Steam).
var achievements := true
## The features this build has, from the "features" object: feature id -> true, false or an
## unlock rule such as "steam_dlc:123456". Ask [method Features.in_build] rather than reading this.
var features := Features.defaults()

# The settings in use, the extra file they were read with, and the files they came from.
static var _current: BuddyConfig = null
static var _extra_file := ""
var _sources := PackedStringArray()


## The settings in use. Read from the files the first time it is asked for.
static func current() -> BuddyConfig:
	if _current == null:
		_current = load_all()
	return _current


## Makes [param config] the settings in use (and applies its labels). Tests and tools use
## this to run with known settings.
static func use(config: BuddyConfig) -> void:
	_current = config


## Reads the defaults, the project's file and the user's file (and [param extra_file], if
## given) and applies the renamed labels. Problems are logged and skipped, never fatal.
static func load_all(extra_file: String = "") -> BuddyConfig:
	_extra_file = extra_file
	var config := BuddyConfig.new()
	for path in [PROJECT_FILE, user_file, extra_file]:
		if path != "" and FileAccess.file_exists(path):
			# (Only the project's file says what the build has; the others can only take away.)
			config.apply_file(path, path != PROJECT_FILE)
	var labels := {}
	for path in [PROJECT_LABELS, USER_LABELS]:
		labels.merge(read_json_object(path), true)
	Labels.set_overrides(labels)
	return config


## Lays the settings in a JSON file over these. Returns "" or what was wrong with the file.
## [param players_own] is true for a file the player can write (see [method apply]).
func apply_file(path: String, players_own: bool = false) -> String:
	var data: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		var problem := "%s is not a JSON object, so it was ignored" % path
		Log.error(problem)
		return problem
	apply(data, players_own)
	_sources.append(path)
	return ""


## Lays the settings in [param data] over these. Unknown keys and values of the wrong type
## are ignored, so an old or hand-written file can never break the app. With [param players_own]
## (settings from a file the player can write, not the build's own), a feature can be switched
## off but never on, and an unlock rule cannot be set: see "Features are the build's to give".
func apply(data: Dictionary, players_own: bool = false) -> void:
	var search: Variant = data.get("characters_search")
	if search is Array:
		var list := PackedStringArray()
		for entry: Variant in search:
			if entry is String and (entry as String).strip_edges() != "":
				list.append((entry as String).strip_edges())
		characters_search = list
	characters_save_to = _string(data, "characters_save_to", characters_save_to)
	default_character = _string(data, "default_character", default_character).to_lower()
	inbox_folder = _string(data, "inbox_folder", inbox_folder)
	inbox_enabled = _feature(data, "inbox_enabled", inbox_enabled, players_own)
	var watch: Variant = data.get("inbox_watch_seconds")
	if watch is float or watch is int:
		inbox_watch_seconds = clampf(float(watch), 0.0, 3600.0)
	var mode := _string(data, "inbox_mode", inbox_mode).to_lower()
	if mode in ["update", "replace", "new"]:
		inbox_mode = mode
	accept_dropped_files = _feature(data, "accept_dropped_files", accept_dropped_files, players_own)
	exports_folder = _string(data, "exports_folder", exports_folder)
	settings_in_menu = _bool(data, "settings_in_menu", settings_in_menu)
	studio_in_menu = _bool(data, "studio_in_menu", studio_in_menu)
	character_tools_in_menu = _bool(data, "character_tools_in_menu", character_tools_in_menu)
	allow_api_keys = _feature(data, "allow_api_keys", allow_api_keys, players_own)
	var app_id: Variant = data.get("steam_app_id")
	if (app_id is float or app_id is int) and float(app_id) >= 0.0:
		steam_app_id = int(app_id)
	steam_restart_through_steam = _bool(data, "steam_restart_through_steam", steam_restart_through_steam)
	steam_workshop = _feature(data, "steam_workshop", steam_workshop, players_own)
	achievements = _feature(data, "achievements", achievements, players_own)
	var wanted: Variant = data.get("features")
	if wanted is Dictionary:
		for id: Variant in (wanted as Dictionary).keys():
			var known := Features.find(str(id))
			var value: Variant = wanted[id]
			if known != null and players_own and value is bool and value == true:
				pass  # (only the build can say a feature is there: true here changes nothing)
			elif known != null and players_own and value is String:
				Log.error("\"features\": \"%s\": only the build's own settings can make a feature wait for an unlock, so it was ignored" % id)
			elif known != null and known.config_key == "" and Features.is_valid_value(value):
				features[known.id] = (value as String).strip_edges() if value is String else value
			elif known != null and value is bool:
				# One of the older switches ("achievements"...), named by its feature id instead.
				set(known.config_key, value)
			elif known != null and known.config_key != "" and value is String:
				# The older switches cannot wait for an unlock: rather than give it away, leave it out.
				set(known.config_key, false)
				Log.error("\"features\": \"%s\" can only be true or false (only the features kept in \"features\" can wait for an unlock), so this build leaves it out" % id)
			elif known == null:
				Log.error("\"features\": \"%s\" is not a feature, so it was ignored" % id)
			else:
				Log.error("\"features\": \"%s\": %s is not true, false or \"unlocker:value\", so it was ignored" % [id, value])


## These settings as a Dictionary, in the same form as the JSON files.
func to_dict() -> Dictionary:
	return {
		"characters_search": Array(characters_search),
		"characters_save_to": characters_save_to,
		"default_character": default_character,
		"inbox_folder": inbox_folder,
		"inbox_enabled": inbox_enabled,
		"inbox_watch_seconds": inbox_watch_seconds,
		"inbox_mode": inbox_mode,
		"accept_dropped_files": accept_dropped_files,
		"exports_folder": exports_folder,
		"settings_in_menu": settings_in_menu,
		"studio_in_menu": studio_in_menu,
		"character_tools_in_menu": character_tools_in_menu,
		"allow_api_keys": allow_api_keys,
		"steam_app_id": steam_app_id,
		"steam_restart_through_steam": steam_restart_through_steam,
		"steam_workshop": steam_workshop,
		"achievements": achievements,
		"features": features.duplicate(),
	}


## The files these settings were read from, in order.
func sources() -> PackedStringArray:
	return _sources


# ---- Folders ----------------------------------------------------------------------------

## The folders searched for buddies, resolved (see [method resolve_path]) and without repeats.
## [param extra] (from [code]--characters[/code] on the command line) comes first.
func search_folders(extra: String = "") -> PackedStringArray:
	var out := PackedStringArray()
	var raw := PackedStringArray()
	if extra != "":
		raw.append(extra)
	raw.append_array(characters_search)
	for entry in raw:
		var folder := resolve_path(entry)
		if folder != "" and not out.has(folder):
			out.append(folder)
	return out


## Where new buddies are saved, resolved.
func save_folder() -> String:
	return resolve_path(characters_save_to)


## The inbox folder, resolved ("" when the inbox is switched off).
func inbox() -> String:
	return resolve_path(inbox_folder) if inbox_enabled else ""


## The exports folder, resolved.
func exports() -> String:
	return resolve_path(exports_folder)


## Turns a folder as written in the settings into one Godot can open: the tokens
## [code]{user}[/code], [code]{exe}[/code], [code]{documents}[/code] and [code]{desktop}[/code]
## are replaced, back slashes become forward ones, and a full path inside the project becomes a
## [code]res://[/code] path (so the project's own folder is recognised however it is written).
## A path with no token and no drive or [code]xxx://[/code] prefix is taken to be next to the
## program, like [code]{exe}[/code].
static func resolve_path(raw: String) -> String:
	var path := raw.strip_edges().replace("\\", "/")
	if path == "":
		return ""
	for token: String in ["{user}", "{exe}", "{documents}", "{desktop}"]:
		if path.begins_with(token):
			var base := _token_folder(token)
			if base == "":
				return ""  # that place does not exist on this system (no Documents folder, say)
			var rest := path.substr(token.length()).lstrip("/")
			path = base if rest == "" else _join(base, rest)
			break
	if not path.contains("://") and not path.is_absolute_path():
		path = _join(_program_folder(), path)
	path = path.simplify_path()
	if not path.begins_with("res://") and not path.begins_with("user://") and OS.has_feature("editor"):
		# A folder inside the project, written as a full path, is the res:// folder.
		var local := ProjectSettings.localize_path(path)
		if local.begins_with("res://"):
			path = local
	return path.trim_suffix("/") if not path.ends_with("://") else path


# The folders the tokens stand for, once each has been asked for.
static var _token_folders := {}


## The folder [param token] stands for ("" if this system has no such place). Remembered after
## the first time: asking the system for the Documents folder starts another program on some
## systems, and folders are resolved many times a minute (the inbox, every menu).
static func _token_folder(token: String) -> String:
	if not _token_folders.has(token):
		var folder := ""
		match token:
			"{user}":
				folder = "user://"
			"{exe}":
				folder = _program_folder()
			"{documents}":
				folder = OS.get_system_dir(OS.SYSTEM_DIR_DOCUMENTS).replace("\\", "/")
			"{desktop}":
				folder = OS.get_system_dir(OS.SYSTEM_DIR_DESKTOP).replace("\\", "/")
		_token_folders[token] = folder
	return _token_folders[token]


## The folder holding the program. From the Godot editor that is the project folder, so
## "{exe}/characters" means the same folder in development as next to the finished program.
static func _program_folder() -> String:
	if OS.has_feature("editor"):
		return ProjectSettings.globalize_path("res://").trim_suffix("/")
	return OS.get_executable_path().get_base_dir().replace("\\", "/")


## Joins two parts of a path with exactly one "/" between them.
static func _join(base: String, rest: String) -> String:
	if base.ends_with("/"):
		return base + rest
	return base + "/" + rest


## True if new files can be written into [param folder] (it is not inside an exported
## build's read-only package).
static func is_writable(folder: String) -> bool:
	if folder.begins_with("res://"):
		return OS.has_feature("editor")
	return true


# ---- Saving the user's settings -----------------------------------------------------------

## Saves [param changes] into the user's settings file, keeping whatever else is in it, then
## applies them to the settings in use. Returns "" or what went wrong.
static func save_user_settings(changes: Dictionary) -> String:
	var data := read_json_object(user_file)
	if data.is_empty() and FileAccess.file_exists(user_file) and FileAccess.get_file_as_string(user_file).strip_edges() != "":
		# The file is there but could not be read (a slip of the pen in a hand-written
		# file, say). It is about to be replaced, so what was in it is kept next to it.
		UserFiles.keep_unreadable(user_file)
	data.merge(changes, true)
	var problem := write_json(user_file, data)
	if problem == "":
		current().apply(changes, true)
	return problem


## Makes [param folder] the place this computer's characters are saved, and the first place
## they are looked for; the folders the build itself searches stay searched after it, so the
## characters that come with the app are still there. An empty [param folder] goes back to the
## build's own folders. Returns "" or what went wrong (and then nothing is changed).
static func set_characters_folder(folder: String) -> String:
	var path := folder.strip_edges().replace("\\", "/")
	var data := read_json_object(user_file)
	if path == "":
		data.erase("characters_save_to")
		data.erase("characters_search")
	else:
		var resolved := resolve_path(path)
		if resolved == "" or not is_writable(resolved):
			return "Characters cannot be saved in %s" % path
		if not DirAccess.dir_exists_absolute(resolved) and DirAccess.make_dir_recursive_absolute(resolved) != OK:
			return "Could not make the folder %s" % ProjectSettings.globalize_path(resolved)
		var search: Array = [path]
		for entry in build_settings().characters_search:
			if resolve_path(entry) != resolved:
				search.append(entry)
		data["characters_save_to"] = path
		data["characters_search"] = search
	var problem := write_json(user_file, data)
	if problem == "":
		use(load_all(_extra_file))
	return problem


## True if this computer saves its characters where the build says, rather than in a folder
## chosen with [method set_characters_folder].
static func uses_build_characters_folder() -> bool:
	return current().save_folder() == build_settings().save_folder()


## The settings as the build has them, before this computer's own file is laid over them.
static func build_settings() -> BuddyConfig:
	var config := BuddyConfig.new()
	if FileAccess.file_exists(PROJECT_FILE):
		config.apply_file(PROJECT_FILE)
	return config


## Saves the renamed labels to [param path] ([constant USER_LABELS] or [constant PROJECT_LABELS])
## and starts using them. Only labels that differ from their default are written to the user's
## file; the project's file lists every label, so game makers can see them all in one place.
static func save_labels(path: String, renamed: Dictionary) -> String:
	var data := {}
	if path == PROJECT_LABELS:
		for entry: Array in Labels.entries():
			data[entry[0]] = renamed.get(entry[0], entry[1])
	else:
		for key: String in renamed.keys():
			if renamed[key] is String and renamed[key] != Labels.default_text(key):
				data[key] = renamed[key]
	var problem := write_json(path, data)
	if problem == "":
		var all := read_json_object(PROJECT_LABELS)
		all.merge(read_json_object(USER_LABELS), true)
		Labels.set_overrides(all)
	return problem


# ---- JSON helpers ---------------------------------------------------------------------------

## Reads a JSON object from [param path] (comments allowed). An empty Dictionary if the file is
## missing or is not a JSON object.
static func read_json_object(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var data: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(path))
	if data is Dictionary:
		return data
	Log.error("%s is not a JSON object, so it was ignored" % path)
	return {}


## Writes [param data] to [param path] as tidy JSON, keeping the order of its keys.
## Returns "" or what went wrong.
static func write_json(path: String, data: Variant) -> String:
	return UserFiles.write_text(path, JSON.stringify(data, "  ", false) + "\n")


static func _string(d: Dictionary, key: String, fallback: String) -> String:
	var value: Variant = d.get(key)
	return value if value is String and (value as String).strip_edges() != "" else fallback


## A setting that says whether the build has a feature: from a file the player can write
## ([param players_own]) it can only switch the feature off. A string here (an unlock rule, which
## only the features in the "features" object can have) leaves the feature out, so it is never
## given away by mistake.
static func _feature(d: Dictionary, key: String, current: bool, players_own: bool) -> bool:
	if d.get(key) is String:
		Log.error("\"%s\" can only be true or false (only the features kept in \"features\" can wait for an unlock), so it is switched off" % key)
		return false
	var wanted := _bool(d, key, current)
	return (current and wanted) if players_own else wanted


static func _bool(d: Dictionary, key: String, fallback: bool) -> bool:
	var value: Variant = d.get(key)
	return value if value is bool else fallback
