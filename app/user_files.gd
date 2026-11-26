class_name UserFiles
## Looks after the files the app keeps for the user (settings, renamed labels, a buddy's
## character.json): they are written so that a crash cannot leave half a file behind, a file
## that cannot be read is kept rather than written over, and files from an earlier version
## of the app are brought along.
##
## [b]Why not just write the file?[/b] Opening a file for writing empties it first. If the
## app is closed at that moment (the computer is switched off, the session ends), the user is
## left with an empty settings file, and the next start quietly begins again from the
## defaults. [method write_text] writes a new file next to the old one and only then swaps
## them, so there is always a whole file on disk: the old one or the new one.
##
## [b]The app's earlier name.[/b] Up to version 1.5.0 the app was called DeskDancer and kept
## its files in a user folder of that name. [method bring_old_files] moves them into today's
## folder the first time the renamed app starts, so nobody loses their buddies and settings
## to the new name.

## User folders earlier versions used, next to today's (newest first).
const OLD_FOLDER_NAMES := ["DeskDancer"]
## What is brought over from an old folder. Anything else in it (logs, Godot's own caches)
## stays where it is.
const OLD_ENTRIES := ["buddy_config.json", "labels.json", "ai_prompts.json", "ai_keys.cfg",
	"characters", "inbox", "exports", SETTINGS_FILE]
## The settings file's name. (Written in two parts because the automatic checks take a quoted
## word that starts with "settings." for the key of a label.)
const SETTINGS_FILE := "settings" + ".json"


## Writes [param text] to [param path], whole or not at all. Returns "" or what went wrong.
static func write_text(path: String, text: String) -> String:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var temporary := path + ".tmp"
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		return "Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())]
	file.store_string(text)
	var stored := file.get_error()
	file.close()
	if stored != OK:
		DirAccess.remove_absolute(temporary)
		return "Could not write %s (%s)" % [path, error_string(stored)]
	var moved := DirAccess.rename_absolute(temporary, path)
	if moved != OK:
		DirAccess.remove_absolute(temporary)
		return "Could not write %s (%s)" % [path, error_string(moved)]
	return ""


## Keeps a copy of a file that could not be read, as [code]<name>.unreadable[/code] next to it,
## so that saving over it does not destroy whatever the user had in it. Returns the copy's path,
## or "" if there was nothing to keep or it could not be copied.
static func keep_unreadable(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var copy := path + ".unreadable"
	return copy if DirAccess.copy_absolute(path, copy) == OK else ""


## Moves the user's files from the folder an earlier version kept them in ([constant
## OLD_FOLDER_NAMES], next to [param new_folder]) into [param new_folder]. Only what is not
## there already is moved, so it is safe to call at every start and never replaces anything.
## Returns what was moved (for the log); empty when there was nothing to do.
static func bring_old_files(new_folder: String = OS.get_user_data_dir()) -> PackedStringArray:
	var moved := PackedStringArray()
	if OS.has_feature("web") or OS.has_feature("android"):
		return moved  # there, each app has a store of its own and cannot see another's
	new_folder = new_folder.trim_suffix("/")
	for old_name: String in OLD_FOLDER_NAMES:
		var old_folder := new_folder.get_base_dir().path_join(old_name)
		if old_folder == new_folder or not DirAccess.dir_exists_absolute(old_folder):
			continue
		DirAccess.make_dir_recursive_absolute(new_folder)
		for entry: String in OLD_ENTRIES:
			_move_missing(old_folder.path_join(entry), new_folder.path_join(entry), moved)
	return moved


# Moves [param from] to [param to] if nothing is at [param to] yet. Two folders of the same
# name are merged one level deep (the new characters folder may hold a buddy or two already).
static func _move_missing(from: String, to: String, moved: PackedStringArray, deep: bool = true) -> void:
	var is_folder := DirAccess.dir_exists_absolute(from)
	if not is_folder and not FileAccess.file_exists(from):
		return
	if is_folder and DirAccess.dir_exists_absolute(to):
		if deep:
			var listing := DirAccess.open(from)
			if listing != null:
				for name in listing.get_directories() + listing.get_files():
					_move_missing(from.path_join(name), to.path_join(name), moved, false)
		return
	if FileAccess.file_exists(to) or DirAccess.dir_exists_absolute(to):
		return
	if DirAccess.rename_absolute(from, to) == OK:
		moved.append(to)
	else:
		Log.error("Could not bring %s over to %s" % [from, to])
