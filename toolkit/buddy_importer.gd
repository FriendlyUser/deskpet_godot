class_name BuddyImporter
## Adds, updates, copies, renames and deletes picture characters ("buddies") on disk. This is
## the one place that writes into characters folders, and everything that adds buddies uses it:
## [br]- dropping files on a mate, and Character > "Add a buddy from a file..." ([BuddyDesktopApp])
## [br]- the inbox folder, checked automatically ([method process_inbox])
## [br]- Buddy Studio's Buddies and Animations tabs
## [br]- the command line: [code]--add-character[/code], [code]--new-character[/code], [code]--import-inbox[/code]
##
## [b]What it accepts.[/b] A character folder; a folder holding several character folders; a
## .zip of either; or loose pictures and animated GIFs (which together become one buddy). A
## phone's file picker hands over "content://" addresses instead of paths; those are copied
## in first ([method fetch]).
## Animated GIFs are turned into sprite sheets on the way in ([GifDecoder]), and the original
## is kept in the buddy's [code]_originals[/code] folder, which the app ignores.
##
## [b]Safe by design.[/b] Every change is built in a hidden staging folder next to the
## destination (next to the folder it leads to, for a buddy's folder that is a link), then
## checked by loading it exactly as the app will. Only if that works is the old folder swapped
## for the new one, so a broken download can never damage a buddy that already works. Nothing
## here ever runs code from a download.
##
## [b]When a buddy of that name already exists[/b], [enum Mode] decides: NEW keeps both (the new
## one gets a number), UPDATE adds the new files to the existing buddy (replacing files with the
## same name, and pointing its animations at new pictures), REPLACE starts it afresh (the old
## folder, with everything in it, is deleted once the new one is in place; a buddy's folder that
## is a link to a folder elsewhere is replaced by a folder of its own, and the folder it led to
## is left as it is).
## [b]Updating deletes none of the buddy's files.[/b] A file that a new one takes the place of is
## moved into the buddy's [constant SET_ASIDE] folder, which the app does not look in:
## [br]- one with the same name and other bytes (walk_8x1.png, once Replace gives walk
## run_8x1.png; a GIF's sheet and its original, once a GIF of the same name is added again).
## But when Replace gives an animation a picture of the name of one that only changes not saved
## yet use for another animation (sit.png, borrowed by an animation added in Buddy Studio), that
## one stays where it is for it, and the new picture gets a name of its own (sit_2.png), which
## character.json then names. (Animations that share a picture in character.json share it on
## purpose, as on a sprite map, so they all show the new one.)
## [br]- an animation's old picture (sleep.png, once sleep_4x1.png is added for an animation
## found by its file name), unless character.json names it or changes not saved yet use it:
## then it stays where it is.
## [br]- the old picture of an animation character.json lists, once nothing uses it and its name
## would make the app take it for an animation of its own (sit_2.png, once sit is given another).
## [br]- Godot's own file for a picture moved there (sleep.png.import) goes with it, unless a new
## picture of that name takes its place (then it stays, for that one); and one whose file is not
## there any more (ghost.png.import, which would stop the app loading the buddy).
## [br]Everything else stays as it is: hidden files and folders (.git, .gitignore...), Godot's own
## files ([constant SKIP_EXTENSIONS]: a picture's .import file keeps how Godot imports it), and
## each file's permissions (a script stays one that can be run, where the system has them). A
## link inside the buddy's folder to a file or folder elsewhere (a symbolic link, or a junction on
## Windows) stays a link, and nothing is written through one: a link that a new file of its name
## takes the place of is moved into [constant SET_ASIDE] as a link, and a linked folder that a new
## file goes into (updating from a folder, as the inbox does) becomes a folder of the buddy's own
## first, a copy of what it led to; what a link leads to is never changed. (Where a link cannot be
## made again, as on Windows without Developer Mode or an administrator, it becomes a copy of what
## it leads to, and that is noted.) A buddy's folder that is itself a link to a folder elsewhere is updated where
## that folder is, and the link goes on leading to it; one that cannot be followed for certain
## (it leads nowhere, or cannot be read or opened) is refused, and nothing is changed.
## Left out of the new folder are only the importer's own ".staging-" and ".old-" folders; and
## character.json is written anew, with what it said and what changed, so // comments in it are
## not kept.
##
## Every function returns [BuddyImporter.Result]s (or a [String] problem), never throws, and is
## safe to run on a background thread.

## What to do when the destination already has a buddy of that name. See the class description.
enum Mode { NEW, UPDATE, REPLACE }

## The example picture character copied by [method create] with "template".
const TEMPLATE_PICTURES := "res://characters/_templates/image_pack"
## The drawn-in-code template copied by [method create] with "drawn".
const TEMPLATE_DRAWN := "res://characters/_templates/drawn_character_template.gd"
## Where converted GIFs are kept inside a buddy (the app ignores folders starting with "_").
const ORIGINALS := "_originals"
## Where files that are taken out of a buddy are moved, inside its folder, rather than deleted:
## a file a new one of the same name takes the place of, an animation's old picture once a new
## one takes its place (here), and the pictures of animations removed in Buddy Studio
## (tools/animation_editor.gd). The app ignores it.
const SET_ASIDE := "_removed"
## Inbox sub-folders for what was added and what could not be.
const DONE := "_done"
const FAILED := "_failed"
## Files changed less than this many seconds ago are left in the inbox for now: they may
## still be being copied in.
const SETTLE_SECONDS := 2
## The most a .zip may unpack to, in megabytes.
const ZIP_LIMIT_MB := 512
## Columns of the sprite sheets made from GIFs (fewer when the frames do not fill them).
const SHEET_COLUMNS := 8
## What a ".import" file must say so Godot exports a picture as it is (see the README's
## "Exporting"). Written next to pictures saved inside the project.
const KEEP_IMPORT := "[remap]\n\nimporter=\"keep\"\n"
## Godot's own bookkeeping files. They are never copied from outside, nor into a new buddy; a
## buddy being updated keeps its own (see [method _copy_own]).
const SKIP_EXTENSIONS := ["import", "uid", "remap"]
## The most links followed one after another to find where a buddy's folder really is (see
## [method _resolved]); more, and they are taken to lead round in a circle.
const MAX_LINKS := 40
## The deepest a buddy's folder is copied (see [method _copy_own]): deeper, and a link inside it
## is taken to lead back into it.
const MAX_DEPTH := 32
## The only kinds of file taken from a folder or .zip someone hands the app: pictures, GIFs,
## character.json (and a buddy's other notes). Everything else is left behind, above all
## anything Godot could run or load: a script or a scene in a download is not a picture.
const WANTED_EXTENSIONS := ["png", "webp", "jpg", "jpeg", "bmp", "tga", "svg", "gif", "json", "txt", "md"]
## Where files handed over as "content://" addresses are copied to while they are added.
const FETCHED := "user://.fetched"
## The kinds of file [method kind_of] can tell apart, by the end of their names.
const FETCHABLE := ["png", "gif", "jpg", "jpeg", "webp", "zip"]


## What happened to one buddy.
class Result:
	## True if the buddy was added or changed and loads correctly.
	var ok := false
	## Its folder name (the id the app knows it by), and its name in the menu.
	var id := ""
	var display_name := ""
	## Where it now lives ("" if nothing was written).
	var folder := ""
	## What it was made from.
	var source := ""
	## Why it failed ("" if it did not).
	var error := ""
	## What was done along the way, and anything worth knowing.
	var notes := PackedStringArray()
	## What was moved into the buddy's [constant SET_ASIDE] folder, each by where it was in the
	## buddy's folder ("sleep.png", "wave", "_originals/wave.gif"), so Buddy Studio can tell
	## which pictures that changes not saved yet use have gone (see [method _set_aside]).
	var set_aside := PackedStringArray()

	## One or more lines for a message box or a log.
	func summary() -> String:
		var head := ("Added %s (%s) in %s" % [display_name, id, folder]) if ok \
				else ("Could not add %s: %s" % [source.get_file() if source != "" else "it", error])
		if notes.is_empty():
			return head
		return head + "\n  - " + "\n  - ".join(notes)


# ---- Adding buddies ---------------------------------------------------------------------------

## Adds everything in [param paths] to [param dest_root]: each folder and .zip is one buddy (or
## several, for a collection), and loose pictures and GIFs together make one more. [param name],
## if given, names the buddy (when there is only one).
static func import_paths(paths: PackedStringArray, dest_root: String, mode: Mode = Mode.NEW, name: String = "") -> Array[Result]:
	var results: Array[Result] = []
	var loose := PackedStringArray()
	# Files that arrive as "content://" addresses are copied here first, then tidied away.
	var fetched := FETCHED.path_join(str(Time.get_ticks_usec()))
	var unnamed := false
	for raw in paths:
		var path := raw.replace("\\", "/").trim_suffix("/")
		if path.begins_with("content://"):
			path = fetch(path, fetched)
			unnamed = true
			if path == "":
				results.append(_failure(raw, "This file could not be read, or is not a picture, GIF or .zip."))
				continue
		if DirAccess.dir_exists_absolute(path):
			results.append_array(import_folder(path, dest_root, mode, name))
		elif path.get_extension().to_lower() == "zip":
			results.append_array(import_zip(path, dest_root, mode, name))
		elif SpritePackLoader.is_image(path) and FileAccess.file_exists(path):
			loose.append(path)
		else:
			results.append(_failure(path, "Not found, or not a picture, GIF, .zip or folder."))
	if not loose.is_empty():
		# Several pictures from a phone's picker have no folder to be named after.
		results.append(import_files(loose, dest_root, mode, "My Buddy" if name == "" and unnamed and loose.size() > 1 else name))
	if DirAccess.dir_exists_absolute(fetched):
		_remove_tree(fetched)
	return results


## A phone's file picker hands back a "content://" address rather than a path: it may have no
## file name to speak of, and no extension. This copies such a file into the folder
## [param into] under a proper name and returns where it put it. Any other [param path] is
## returned as it is. Returns "" if the file cannot be read, or is not a picture, GIF or .zip.
static func fetch(path: String, into: String) -> String:
	if not path.begins_with("content://"):
		return path
	var bytes := FileAccess.get_file_as_bytes(path)
	var kind := kind_of(bytes)
	if kind == "":
		return ""
	DirAccess.make_dir_recursive_absolute(into)
	var file := fetched_name(path, kind)
	var number := 2
	while FileAccess.file_exists(into.path_join(file)):
		file = "%s-%d.%s" % [fetched_name(path, kind).get_basename(), number, kind]
		number += 1
	var out := FileAccess.open(into.path_join(file), FileAccess.WRITE)
	if out == null:
		return ""
	out.store_buffer(bytes)
	out.close()
	return into.path_join(file)


## What kind of file [param bytes] is, going by how it starts: "png", "gif", "jpg", "webp" or
## "zip", or "" for anything else.
static func kind_of(bytes: PackedByteArray) -> String:
	if bytes.size() < 12:
		return ""
	var start := bytes.slice(0, 4)
	if start == PackedByteArray([0x89, 0x50, 0x4E, 0x47]):
		return "png"
	if start.get_string_from_ascii() == "GIF8":
		return "gif"
	if start == PackedByteArray([0x50, 0x4B, 0x03, 0x04]):
		return "zip"
	if start.get_string_from_ascii() == "RIFF" and bytes.slice(8, 12).get_string_from_ascii() == "WEBP":
		return "webp"
	if bytes[0] == 0xFF and bytes[1] == 0xD8:
		return "jpg"
	return ""


## The file name to keep a "content://" [param address] under, given what [param kind] of file
## it is. The name the user knows it by is used when the phone will say it, or when the address
## carries it (".../primary%3ADownload%2Fwalk_8x1.gif" is "walk_8x1.gif"), so the animation and
## its grid are still read from the name; an address that is only the phone's own number for
## the file becomes "buddy".
static func fetched_name(address: String, kind: String) -> String:
	var last := Platform.content_name(address)
	if last == "":
		last = address.get_slice("?", 0).uri_decode().replace("\\", "/").get_file()
		last = last.get_slice(":", last.get_slice_count(":") - 1)
	var base := last.get_basename() if FETCHABLE.has(last.get_extension().to_lower()) else last
	base = base.strip_edges().validate_filename()
	if base.is_valid_int() or make_id(base) == "":
		base = "buddy"
	return "%s.%s" % [base, kind]


## Adds the character folder [param src] (or, for a folder of character folders, each of them).
static func import_folder(src: String, dest_root: String, mode: Mode = Mode.NEW, name: String = "") -> Array[Result]:
	var results: Array[Result] = []
	var packs := packs_in(src)
	if packs.is_empty():
		results.append(_failure(src, "No pictures were found in this folder."))
		return results
	for pack in packs:
		results.append(_install(pack, PackedStringArray(), dest_root, mode,
			name if packs.size() == 1 else "", pack.get_file(), true, "", false))
	return results


## Adds the buddy (or buddies) inside a .zip file. Entries that try to escape the folder they
## are unpacked into ("../") are skipped.
static func import_zip(path: String, dest_root: String, mode: Mode = Mode.NEW, name: String = "") -> Array[Result]:
	var results: Array[Result] = []
	var zip := ZIPReader.new()
	if zip.open(path) != OK:
		results.append(_failure(path, "This .zip file could not be opened."))
		return results
	var temp := "user://.buddy_import_tmp".path_join("%d_%d" % [Time.get_ticks_usec(), randi() % 100000])
	# The zip's own name becomes the folder name, so a zip of loose pictures is named after it.
	var root := temp.path_join(path.get_file().get_basename())
	var total := 0
	var skipped := 0
	var left_out := PackedStringArray()
	var problem := ""
	for entry in zip.get_files():
		var clean := entry.replace("\\", "/")
		if clean.ends_with("/"):
			continue  # a folder; folders are made as their files are written
		var parts := clean.split("/")
		if clean.begins_with("/") or clean.contains(":") or parts.has("..") or parts.has("."):
			skipped += 1
			continue
		if clean.begins_with("__MACOSX/") or clean.get_file().begins_with("."):
			continue
		if not WANTED_EXTENSIONS.has(clean.get_extension().to_lower()):
			left_out.append(clean.get_file())
			continue  # (and never unpacked: it cannot take up memory either)
		var bytes := zip.read_file(entry)
		total += bytes.size()
		if total > ZIP_LIMIT_MB * 1024 * 1024:
			problem = "The .zip unpacks to more than %d MB." % ZIP_LIMIT_MB
			break
		var out := root.path_join(clean)
		DirAccess.make_dir_recursive_absolute(out.get_base_dir())
		var file := FileAccess.open(out, FileAccess.WRITE)
		if file == null:
			problem = "Could not unpack %s." % clean
			break
		file.store_buffer(bytes)
		file.close()
	zip.close()
	if problem == "":
		if DirAccess.dir_exists_absolute(root):
			results = import_folder(root, dest_root, mode, name)
		else:
			problem = "The .zip file is empty."
	_remove_tree(temp)
	if problem != "":
		results.clear()
		results.append(_failure(path, problem))
		return results
	for result in results:
		result.source = path
		if skipped > 0:
			result.notes.append("%d entries of the .zip were skipped because they point outside it." % skipped)
		if not left_out.is_empty():
			result.notes.append(_left_out_note(left_out))
	return results


## Makes one buddy from loose pictures and animated GIFs. Each file becomes the animation its
## name says (walk.gif is "walk", see docs/MAKING_CHARACTERS.md); if none of them names a
## standard animation, the first becomes the idle one.
static func import_files(files: PackedStringArray, dest_root: String, mode: Mode = Mode.NEW, name: String = "") -> Result:
	if files.is_empty():
		return _failure("", "No files were given.")
	var hint := name
	if hint == "":
		hint = files[0].get_file().get_basename() if files.size() == 1 else files[0].get_base_dir().get_file()
		hint = _strip_sheet_suffix(hint)
	return _install("", files, dest_root, mode, name, hint, true, "", false)


## Adds pictures and GIFs to the existing buddy in [param character_dir] ("add sprites").
## A file named after an animation the buddy already has replaces that animation's pictures.
## With [param clip_key] the files become that animation, whatever they are called: one picture
## or GIF, or several pictures as its frames (a new folder named after it; see
## [method _place_frames]). [param in_use] are pictures and folders (named as character.json
## would name them) that changes not saved yet still use, such as an animation renamed in Buddy
## Studio: an animation's old picture among them stays where it is rather than being moved
## aside (see [method _remove_superseded]). A file that a new one of the same name takes the
## place of is moved aside whatever uses it, and the new one takes its name (see
## [method _write_into]); but with [param clip_key] (Replace), one among [param in_use] that
## character.json does not list for another animation stays, and the new picture gets a name of
## its own (see [method _borrowed_places]).
static func add_files(character_dir: String, files: PackedStringArray, clip_key: String = "",
		in_use: PackedStringArray = PackedStringArray()) -> Result:
	var dir := character_dir.trim_suffix("/")
	if ResourceLoader.exists(dir.path_join(CharacterLibrary.DRAWN_SCRIPT)):
		return _failure(dir, "This buddy is drawn in code; pictures cannot be added to it.")
	if not _folder_there(dir):  # (a link that leads nowhere is refused with a message of its own)
		return _failure(dir, "The buddy's folder was not found.")
	if files.is_empty():
		return _failure(dir, "No files were given.")
	# The folder is used exactly as it is named, whatever its name looks like.
	return _install("", files, dir.get_base_dir(), Mode.UPDATE, "", dir.get_file(), false, clip_key, true, in_use)


## Makes a new buddy called [param name] in [param dest_root]. [param start] is "template" (a
## copy of the example pictures, to replace one by one) or "drawn" (the drawn-in-code template,
## which only works inside the project, from the Godot editor).
static func create(name: String, dest_root: String, start: String = "template") -> Result:
	if name.strip_edges() == "":
		return _failure("", "Give the buddy a name.")
	if start == "drawn":
		return _create_drawn(name, dest_root)
	return _install(TEMPLATE_PICTURES, PackedStringArray(), dest_root, Mode.NEW, name, name, false, "", false)


## Copies the buddy in [param src_dir] to [param dest_root] under a new [param name], so it can
## be changed without touching the original ("update an existing model" safely). A buddy that
## ships with the app is copied this way before it is edited.
static func duplicate_character(src_dir: String, dest_root: String, name: String) -> Result:
	var src := src_dir.trim_suffix("/")
	if ResourceLoader.exists(src.path_join(CharacterLibrary.DRAWN_SCRIPT)):
		return _copy_drawn(src, dest_root, name)
	return _install(src, PackedStringArray(), dest_root, Mode.NEW, name, name, false, "", false)


# ---- Renaming and deleting ----------------------------------------------------------------------

## Changes the name the menu shows for the buddy in [param dir]. Its folder (and so its id and
## the settings that refer to it) stays the same. Returns "" or what went wrong.
static func rename_character(dir: String, name: String) -> String:
	var clean := name.strip_edges()
	if clean == "":
		return "Give the buddy a name."
	if not BuddyConfig.is_writable(dir):
		return "This buddy is part of the app and cannot be changed here. Make an editable copy first."
	var script_path := dir.path_join(CharacterLibrary.DRAWN_SCRIPT)
	if FileAccess.file_exists(script_path):
		var source := FileAccess.get_file_as_string(script_path)
		var regex := RegEx.create_from_string("display_name\\s*=\\s*\"(?:[^\"\\\\]|\\\\.)*\"")
		if regex.search(source) == null:
			return "Could not find display_name = \"...\" in %s." % script_path
		source = regex.sub(source, "display_name = \"%s\"" % clean.c_escape())
		return _write_text(script_path, source)
	return set_display_name(dir, clean)


## Sets "name" in the character.json of [param dir], keeping its comments when possible.
## Returns "" or what went wrong.
static func set_display_name(dir: String, name: String) -> String:
	var path := dir.path_join(SpritePackLoader.MANIFEST_NAME)
	if not FileAccess.file_exists(path):
		return write_manifest(dir, {"name": name})
	var text := FileAccess.get_file_as_string(path)
	var edited := _name_set_in_text(text, name)
	if edited != "":
		return _write_text(path, edited)
	var data: Variant = SpritePackLoader.parse_json(text)
	if not data is Dictionary:
		return "%s has a mistake in it; fix it first." % path
	(data as Dictionary)["name"] = name
	return write_manifest(dir, data)


## Moves the buddy in [param dir] to the recycle bin (so it can be got back). Returns "" or what
## went wrong. Buddies inside an exported build, and the built-in drawn one, cannot be deleted.
static func delete_character(dir: String) -> String:
	if not BuddyConfig.is_writable(dir):
		return "This buddy is part of the app and cannot be deleted."
	if dir.trim_suffix("/").get_file().to_lower() == CharacterLibrary.BUILT_IN_ID and dir.begins_with("res://"):
		return "The built-in character is needed by the app and cannot be deleted."
	if not DirAccess.dir_exists_absolute(dir):
		return "The folder was not found."
	var error := OS.move_to_trash(ProjectSettings.globalize_path(dir))
	if error != OK:
		return "Could not move %s to the recycle bin (%s)." % [dir, error_string(error)]
	return ""


# ---- The inbox ------------------------------------------------------------------------------------

# What is in the inbox but could not be moved out of it after it was dealt with: its path,
# and when it last changed. (The inbox is only ever checked by one job at a time.)
static var _stuck := {}


## How many things in [param inbox] are still being written (changed in the last
## [constant SETTLE_SECONDS] seconds), which [method process_inbox] leaves for later.
static func settling_in_inbox(inbox: String) -> int:
	var access := DirAccess.open(inbox) if inbox != "" else null
	if access == null:
		return 0
	var now := int(Time.get_unix_time_from_system())
	var count := 0
	for path in _inbox_items(access, inbox):
		if _newest_change(path) > now - SETTLE_SECONDS:
			count += 1
	return count


## The folders, ZIP files and pictures waiting in the inbox (not its _done and _failed folders).
static func _inbox_items(access: DirAccess, inbox: String) -> PackedStringArray:
	var items := PackedStringArray()
	for sub in access.get_directories():
		if not sub.begins_with(".") and not sub.begins_with("_"):
			items.append(inbox.path_join(sub))
	for file in access.get_files():
		var ext := file.get_extension().to_lower()
		if not file.begins_with(".") and (ext == "zip" or SpritePackLoader.is_image(file)):
			items.append(inbox.path_join(file))
	return items


## Adds everything waiting in the [param inbox] folder to [param dest_root], then moves each
## original into the inbox's _done folder (or _failed, with a .txt note saying why). Things
## changed in the last couple of seconds are left for next time, as they may still be arriving.
static func process_inbox(inbox: String, dest_root: String, mode: Mode = Mode.UPDATE) -> Array[Result]:
	var results: Array[Result] = []
	if inbox == "":
		return results
	ensure_inbox(inbox)
	var access := DirAccess.open(inbox)
	if access == null:
		return results
	var now := int(Time.get_unix_time_from_system())
	for path in _inbox_items(access, inbox):
		var changed := _newest_change(path)
		if changed > now - SETTLE_SECONDS:
			continue
		if _stuck.get(path, -1) == changed:
			continue  # dealt with already, but it could not be moved away (see below)
		var batch := import_paths(PackedStringArray([path]), dest_root, mode)
		var all_ok := not batch.is_empty()
		var lines := PackedStringArray()
		for result in batch:
			all_ok = all_ok and result.ok
			lines.append(result.summary())
		var target_dir := inbox.path_join(DONE if all_ok else FAILED)
		DirAccess.make_dir_recursive_absolute(target_dir)
		var target := _free_name(target_dir, path.get_file())
		if DirAccess.rename_absolute(path, target) != OK:
			# Still open in another program, or the folder cannot be written to. It stays
			# where it is, and is left alone until it changes: adding it again every few
			# seconds would make a new copy each time and keep the mates reloading.
			_stuck[path] = changed
			Log.error("Could not move %s out of the inbox; it will be tried again when it changes" % path)
			results.append_array(batch)
			continue
		_stuck.erase(path)
		if not all_ok:
			_write_text(target + ".txt", "\n\n".join(lines) + "\n")
		results.append_array(batch)
	return results


## Creates the inbox folder with a short how-to in it.
static func ensure_inbox(inbox: String) -> void:
	DirAccess.make_dir_recursive_absolute(inbox)
	var readme := inbox.path_join("README.txt")
	if FileAccess.file_exists(readme):
		return
	_write_text(readme, "\n".join(PackedStringArray([
		"INBOX: buddies put here are added automatically.",
		"",
		"Drop any of these in this folder while the app is running (or before it starts):",
		"  - a character folder (pictures, GIFs and an optional character.json)",
		"  - a .zip of a character folder, or of several",
		"  - a single picture or animated GIF (it becomes a new buddy)",
		"",
		"After a few seconds it is added to your characters folder and moved into _done.",
		"Anything that could not be added goes into _failed, with a .txt file saying why.",
		"",
		"A folder with the same name as an existing buddy updates that buddy (this can be",
		"changed with inbox_mode in the settings), so to improve a buddy, drop in a folder",
		"named after it holding just the new or changed files.",
		"",
	])))


# ---- Checking -------------------------------------------------------------------------------------

## Loads the picture character in [param dir] exactly as the app would, decoding every one of
## its animations, and returns "" if all is well or what is wrong.
static func validate(dir: String) -> String:
	var loaded: Variant = SpritePackLoader.load_pack("check", dir)
	if loaded is String:
		return loaded
	var character: SpriteCharacter = loaded
	var problem := ""
	for key: String in character.clip_names():
		var lazy := character.get_clip(key)
		if lazy.frames(true) == null:
			problem = "Animation '%s': %s" % [key, lazy.failure()]
			break
	character.close()
	return problem


## Gets the picture buddy in [param dir] ready to share on the Steam Workshop: checks it the way
## [method validate] does, then copies what a player needs into [param staging] (emptied first):
## the pictures, folders of frames and character.json. Working files are left out: folders
## whose names start with "_" (a script's _source, _originals...), hidden files and Godot's
## bookkeeping files. Returns "" or what is wrong.
static func stage_for_workshop(dir: String, staging: String) -> String:
	if not SpritePackLoader.looks_like_pack(dir):
		return "Only buddies made of pictures can be shared."
	var problem := validate(dir)
	if problem != "":
		return "Fix this first: %s" % problem
	_remove_tree(staging)
	DirAccess.make_dir_recursive_absolute(staging)
	for file in SpritePackLoader.list_files(dir):
		if SKIP_EXTENSIONS.has(file.get_extension().to_lower()):
			continue
		var copied := _copy_file(dir.path_join(file), staging.path_join(file))
		if copied != "":
			return copied
	var result := Result.new()
	for sub in SpritePackLoader.list_dirs(dir):  # (skips "_" and "." folders)
		var deeper := _copy_tree(dir.path_join(sub), staging.path_join(sub), null, result)
		if deeper != "":
			return deeper
	return ""


## Which folders inside [param dir] are characters: [param dir] itself if it holds pictures or a
## character.json, otherwise each sub-folder that is clearly a character (a collection). A
## folder of plain frame folders (idle/001.png...) counts as one character.
static func packs_in(dir: String) -> PackedStringArray:
	var packs := PackedStringArray()
	if _is_pack_root(dir):
		packs.append(dir)
		return packs
	for sub in _all_dirs(dir):
		if sub.begins_with("_"):
			continue
		var path := dir.path_join(sub)
		if _clearly_a_pack(path):
			packs.append(path)
	if packs.is_empty() and SpritePackLoader.looks_like_pack(dir):
		packs.append(dir)  # only frame folders: one character
	return packs


# ---- character.json --------------------------------------------------------------------------------

## The character.json of [param dir] as a Dictionary (comments allowed); empty if there is none
## or it cannot be read.
static func read_manifest(dir: String) -> Dictionary:
	var path := dir.path_join(SpritePackLoader.MANIFEST_NAME)
	if not FileAccess.file_exists(path):
		return {}
	var data: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(path))
	return data if data is Dictionary else {}


## Writes [param data] as the character.json of [param dir]. Returns "" or what went wrong.
static func write_manifest(dir: String, data: Dictionary) -> String:
	return BuddyConfig.write_json(dir.path_join(SpritePackLoader.MANIFEST_NAME), data)


# ---- Names ------------------------------------------------------------------------------------------

## "My Cool Buddy!" becomes "my-cool-buddy": lower case letters and digits, with dashes.
## Empty if [param text] has no letters or digits a folder name can use.
static func make_id(text: String) -> String:
	var id := ""
	for ch in text.strip_edges().to_lower():
		if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9"):
			id += ch
		elif id != "" and not id.ends_with("-"):
			id += "-"
	return id.trim_suffix("-")


## [param id] if [param root] has no folder of that name, otherwise id-2, id-3...
static func unique_id(root: String, id: String) -> String:
	if not DirAccess.dir_exists_absolute(root.path_join(id)):
		return id
	var n := 2
	while DirAccess.dir_exists_absolute(root.path_join("%s-%d" % [id, n])):
		n += 1
	return "%s-%d" % [id, n]


## A name for the menu from a file or folder name: "cool_cat" becomes "Cool Cat"; a name that
## already has capitals or spaces is kept as it is.
static func pretty(hint: String) -> String:
	var text := _strip_sheet_suffix(hint).strip_edges()
	if text == "":
		return "My Buddy"
	if text != text.to_lower() or text.contains(" "):
		return text
	var words := PackedStringArray()
	for word in text.replace("_", " ").replace("-", " ").split(" ", false):
		words.append(word.substr(0, 1).to_upper() + word.substr(1))
	return " ".join(words) if not words.is_empty() else "My Buddy"


# ---- The installer itself ------------------------------------------------------------------------------

## Builds a buddy in a staging folder, checks it, and swaps it in. Everything above ends here.
## [param src_dir]: a character folder to copy ("" for none). [param files]: loose pictures and
## GIFs. [param name]: the menu name ("" = keep or work one out from [param hint]).
## [param first_becomes_idle]: if no file names a standard animation, the first is the idle one.
## [param clip_key]: make the single loose file this animation.
## [param exact_folder]: [param hint] is the existing folder's name, used as it is.
## [param in_use]: pictures that are not to be moved aside (see [method add_files]).
static func _install(src_dir: String, files: PackedStringArray, dest_root: String, mode: Mode, name: String,
		hint: String, first_becomes_idle: bool, clip_key: String, exact_folder: bool,
		in_use: PackedStringArray = PackedStringArray()) -> Result:
	var result := Result.new()
	result.source = src_dir if src_dir != "" else ", ".join(files)
	dest_root = dest_root.trim_suffix("/")
	if not BuddyConfig.is_writable(dest_root):
		result.error = "%s is read-only in a finished build. Choose another folder for new buddies." % dest_root
		return result
	CharacterLibrary.ensure_folder(dest_root)
	if not DirAccess.dir_exists_absolute(dest_root):
		result.error = "The folder %s could not be created." % dest_root
		return result

	# The source's own character.json, if it has one.
	var src_manifest := {}
	var src_manifest_text := ""
	if src_dir != "" and FileAccess.file_exists(src_dir.path_join(SpritePackLoader.MANIFEST_NAME)):
		src_manifest_text = FileAccess.get_file_as_string(src_dir.path_join(SpritePackLoader.MANIFEST_NAME))
		var parsed: Variant = SpritePackLoader.parse_json(src_manifest_text)
		if not parsed is Dictionary:
			result.error = "Its character.json has a mistake in it (check the commas and quotes)."
			return result
		src_manifest = parsed

	# The folder name (id), and whether that buddy exists already.
	var id := hint if exact_folder else make_id(name if name != "" else hint)
	if id == "":
		id = "buddy"
	if id.to_lower() == CharacterLibrary.BUILT_IN_ID and not exact_folder:
		id += "-2"
		result.notes.append("'%s' is the built-in character's name, so this one is '%s'." % [CharacterLibrary.BUILT_IN_ID, id])
	var dest := dest_root.path_join(id)
	var exists := _folder_there(dest)
	if mode == Mode.NEW and (exists or (not exact_folder and _is_taken_elsewhere(id, dest_root))):
		# A new buddy never takes the place of one that is there: not in this folder, and not
		# of one that comes with the app either (a picture called kori.png dropped on a mate
		# would otherwise quietly replace Kori in the menu). It gets a name of its own.
		var wanted := id
		var number := 2
		while _folder_there(dest_root.path_join(id)) or (not exact_folder and _is_taken_elsewhere(id, dest_root)):
			id = "%s-%d" % [wanted, number]
			number += 1
		dest = dest_root.path_join(id)
		exists = false
	if exists and ResourceLoader.exists(dest.path_join(CharacterLibrary.DRAWN_SCRIPT)):
		result.error = "%s is drawn in code; it cannot be replaced by pictures." % id
		return result

	# A buddy's folder may be a link to a folder kept elsewhere: updating it changes that folder,
	# so the link goes on leading to the buddy (see _real_folder). One that cannot be followed
	# for certain is refused, and nothing is changed.
	var real := dest
	if exists and mode == Mode.UPDATE and _is_link(dest):
		real = _real_folder(dest)
		var refused := _link_refused(dest, real, dest_root)
		if refused != "":
			result.error = refused
			return result
	elif exists and mode == Mode.REPLACE and _is_link(dest):
		var led_to := _real_folder(dest)
		result.notes.append("%s was a link to %s: it is now a folder of its own, and the folder it led to is left as it is." % [
			dest, led_to if led_to != "" else "a folder that could not be found"])
	var staging := real.get_base_dir().path_join(".staging-%s-%d" % [id, Time.get_ticks_usec()])
	if DirAccess.make_dir_recursive_absolute(staging) != OK:
		result.error = "Could not make a folder in %s to build the new files in." % real.get_base_dir()
		return result
	var problem := _build(result, staging, src_dir, files, real, mode, name, hint, first_becomes_idle,
		clip_key, src_manifest, src_manifest_text, id, in_use)
	if problem == "":
		problem = validate(staging)
	if problem == "" and dest_root.begins_with("res://"):
		_write_keep_imports(staging)
	if problem == "":
		# (Updating keeps the buddy's hidden files, such as a .git folder; REPLACE starts afresh.)
		problem = _swap_in(staging, real, result, mode == Mode.UPDATE)
	if problem != "":
		_remove_tree(staging)
		result.error = problem
		return result
	result.ok = true
	result.id = id
	result.folder = dest
	result.display_name = SpritePackLoader.read_display_name(dest)
	return result


## Fills the staging folder. Returns "" or what went wrong.
static func _build(result: Result, staging: String, src_dir: String, files: PackedStringArray, dest: String,
		mode: Mode, name: String, hint: String, first_becomes_idle: bool, clip_key: String,
		src_manifest: Dictionary, src_manifest_text: String, id: String, in_use: PackedStringArray) -> String:
	# 1. Start from the buddy as it is (when updating).
	var manifest := {}
	var seeded := false
	if mode == Mode.UPDATE:
		var seed := dest if DirAccess.dir_exists_absolute(dest) else _find_existing(id, dest.get_base_dir())
		if seed != "":
			# (The buddy's own folder is copied as it is, links and Godot's files included; one
			# from another characters folder, the app's own say, as a new buddy is.)
			var copied := _copy_own(seed, staging, result) if seed == dest else _copy_tree(seed, staging, null, result)
			if copied == "" and seed == dest:
				_set_aside_orphans(staging, result)
			if copied != "":
				return copied
			manifest = read_manifest(seed)
			seeded = true
			var kept := _keep_unreadable_manifest(seed, staging, result)
			if kept != "":
				return kept
			if seed != dest:
				result.notes.append("Started from the existing %s in %s." % [id, seed.get_base_dir()])

	# 2. The new pictures. "changed" collects (clip key -> new file or folder) for animations
	# whose pictures are new; "converted" collects character.json entries written as they are
	# (GIFs, and folders of frames).
	var changed := {}
	var converted := {}
	if src_dir != "":
		var copied := _copy_tree(src_dir, staging, converted, result)
		if copied != "":
			return copied
		for file in SpritePackLoader.list_files(src_dir):
			if SpritePackLoader.is_image(file) and file.get_extension().to_lower() != "gif":
				changed[SpritePackLoader.normalise_key(file.get_basename())[0]] = {"file": file}
		for sub in SpritePackLoader.list_dirs(src_dir):
			changed[SpritePackLoader.normalise_key(sub)[0]] = {"folder": sub}

	var idle_from := ""
	if clip_key != "" and files.size() > 1:
		# Several pictures for one animation: its frames.
		var frames: Variant = _place_frames(files, staging, clip_key)
		if frames is String:
			return frames
		converted[clip_key] = frames
		result.notes.append("%d pictures are now the frames of '%s' (%s/)." % [files.size(), clip_key, frames["folder"]])
		files = PackedStringArray()
	if not files.is_empty():
		if clip_key != "" and files.size() == 1:
			idle_from = files[0]
		elif first_becomes_idle and not seeded:
			var names_a_standard := false
			for file in files:
				var key: String = SpritePackLoader.normalise_key(file.get_file().get_basename())[0]
				if SpritePackLoader.KNOWN_CLIPS.has(key) or file.get_file().to_lower().begins_with("dance"):
					names_a_standard = true
			if not names_a_standard:
				idle_from = files[0]
	# Replace gives one animation new pictures, not the others: a picture of the name the new one
	# gets, which only changes not saved yet use for another animation, stays theirs (see
	# _borrowed_places and _beside_if_borrowed).
	var borrowed := _borrowed_places(manifest, clip_key, in_use) if clip_key != "" else {}
	var beside := {}  # the pictures that stayed theirs so (in the form SpritePackLoader.place_key gives)
	for file in files:
		var target_key := ""
		if file == idle_from:
			target_key = clip_key if clip_key != "" else "idle"
		var placed: Variant = _place_file(file, staging, target_key, result, borrowed if target_key == clip_key else {})
		if placed is String:
			return placed
		var entry: Dictionary = placed
		if entry.has("beside"):
			beside[SpritePackLoader.place_key(entry["beside"])] = true
		if entry.has("converted"):
			converted[entry["key"]] = entry["converted"]
		else:
			changed[entry["key"]] = {"file": entry["file"]}

	# 3. character.json: what was there, pointed at the new pictures, then the source's own
	# settings, then the converted GIFs. Settings that only fit the old pictures (frame timing,
	# where the feet are) are dropped when an animation gets new pictures; its menu name stays.
	var clips: Dictionary = manifest.get("clips", {}) if manifest.get("clips") is Dictionary else {}
	var left := {}  # clip key -> the picture or folder it had, for animations listed there given new ones
	for key: String in changed.keys():
		if clips.has(key) and clips[key] is Dictionary:
			var old: Dictionary = clips[key]
			var new_entry: Dictionary = changed[key]
			if old.get("file", "") != new_entry.get("file", "") or old.get("folder", "") != new_entry.get("folder", ""):
				left[key] = _listed_place(old)
				clips[key] = _keep_identity(old, new_entry)
				var what: String = new_entry["file"] if new_entry.has("file") else new_entry["folder"] + "/"
				if not beside.has(SpritePackLoader.place_key(old.get("file", ""))):  # (that was said)
					result.notes.append("'%s' now uses %s." % [key, what])
		elif _remove_superseded(staging, key, changed[key], clips, in_use, result, beside):
			# An old picture of it stays in the folder, so the app is told which one to use.
			clips[key] = (changed[key] as Dictionary).duplicate()
	for key: String in src_manifest.keys():
		if key == "clips" and src_manifest[key] is Dictionary:
			for clip: String in (src_manifest["clips"] as Dictionary).keys():
				clips[SpritePackLoader.normalise_key(clip)[0]] = src_manifest["clips"][clip]
		else:
			manifest[key] = src_manifest[key]
	for key: String in converted.keys():
		var before: Variant = clips.get(key)
		if before != null:
			left[key] = _listed_place(before)
		clips[key] = _keep_identity(before, converted[key]) if before is Dictionary else converted[key]
	_set_aside_left(staging, left, clips, in_use, beside, result)
	if not clips.is_empty():
		manifest["clips"] = clips
	elif manifest.has("clips"):
		manifest.erase("clips")

	var wanted_name := name.strip_edges()
	if wanted_name == "" and not (manifest.get("name") is String and (manifest["name"] as String).strip_edges() != ""):
		wanted_name = pretty(hint)

	# Write it, keeping the source's comments when nothing but its name changes.
	var manifest_path := staging.path_join(SpritePackLoader.MANIFEST_NAME)
	var unlinked := _no_link_at(staging, SpritePackLoader.MANIFEST_NAME, result)
	if unlinked != "":
		return unlinked
	# (Without a starting point or converted GIFs, the manifest is exactly the source's.)
	var plain_copy := src_manifest_text != "" and not seeded and converted.is_empty()
	if plain_copy:
		var text := src_manifest_text
		if wanted_name != "":
			text = _name_set_in_text(text, wanted_name)
		if text != "":
			return _write_text(manifest_path, text)
	if wanted_name != "":
		manifest["name"] = wanted_name
	if manifest.is_empty():
		return ""
	return write_manifest(staging, manifest)


## Moves the pictures the animation [param key] had before it was given [param now]
## ({"file"} or {"folder"}) into the buddy's [constant SET_ASIDE] folder (inside
## [param staging]), which the app does not look in: nothing is deleted. An animation that
## character.json says nothing about is found by its file name, and of two files for one
## animation (walk_2x1.png and a new walk_4x1.png) the app would go on using whichever name
## sorts first: the old one, as likely as not. A picture that character.json points at (a
## shared sprite map, say) stays where it is; so does one in [param in_use] (changes not saved
## yet use it), and a folder that holds either. What was moved is noted in [param result].
## Returns true if a picture of the animation stayed for one of those reasons (or could not be
## moved), or is among [param stays] (places that stay where they are, as was said already; in
## the form [method SpritePackLoader.place_key] gives): the animation must then be listed in
## character.json, so the app does not go on finding the old picture by its name.
static func _remove_superseded(staging: String, key: String, now: Dictionary, clips: Dictionary,
		in_use: PackedStringArray, result: Result, stays: Dictionary = {}) -> bool:
	var kept := {}  # (in the form SpritePackLoader.place_key gives)
	for value: Variant in clips.values():
		var listed: Variant = value if value is String else (value as Dictionary).get("file", (value as Dictionary).get("folder")) if value is Dictionary else null
		if listed is String:
			kept[SpritePackLoader.place_key((listed as String).trim_suffix("/"))] = false
	for place in in_use:
		kept[SpritePackLoader.place_key(place.trim_suffix("/"))] = true
	var stayed := false
	var new_place: String = now.get("file", now.get("folder", ""))
	var superseded := PackedStringArray()
	for file in SpritePackLoader.list_files(staging):
		if file != now.get("file", "") and SpritePackLoader.is_image(file) and SpritePackLoader.normalise_key(file.get_basename())[0] == key:
			superseded.append(file)
	for folder in _all_dirs(staging):
		if folder != now.get("folder", "") and not folder.begins_with("_") and SpritePackLoader.normalise_key(folder)[0] == key:
			superseded.append(folder)
	for place in superseded:
		if stays.has(SpritePackLoader.place_key(place)):
			stayed = true
			continue
		var why := _kept_because(place, kept)
		if why == "listed":
			continue  # (character.json names it, so the app does not take it for this animation)
		if why == "used":
			stayed = true
			result.notes.append("%s stays where it is, as another animation uses it, and character.json now says '%s' uses %s." % [
				place, key, new_place])
			continue
		var moved := _set_aside(staging, place, result)
		if moved == "":
			stayed = true
			result.notes.append("%s could not be moved aside, so it stays; character.json now says '%s' uses %s." % [place, key, new_place])
		else:
			result.notes.append("%s takes the place of %s for '%s', so %s was moved into %s%s." % [new_place, place, key,
				place, SET_ASIDE, (" (as %s)" % moved) if moved != place.get_file() else ""])
	return stayed


## Moves into [constant SET_ASIDE] (inside [param staging]) the pictures and folders of frames
## that animations character.json lists had before they were given new ones ([param left]: clip
## key -> what it used), if nothing uses them now and the app would take them for animations of
## their own: their names give one that character.json does not list (the picture sit_2.png,
## which Replace named so, would be "dance_sit_2"). Nothing uses one that the animations as
## character.json will list them ([param clips]) and the changes not saved yet ([param in_use])
## do not use, and that is not among [param stays] (see [method _remove_superseded]). One whose
## name is that of an animation listed (walk_8x1.png, once walk uses walk_4x1.png) is left where
## it is: the app does not take it for one. What was moved is noted in [param result].
static func _set_aside_left(staging: String, left: Dictionary, clips: Dictionary, in_use: PackedStringArray,
		stays: Dictionary, result: Result) -> void:
	if left.is_empty():
		return
	var kept := {}  # (as _remove_superseded has it)
	var listed := {}  # the animations character.json lists, by key
	for clip: String in clips.keys():
		listed[SpritePackLoader.normalise_key(clip)[0]] = true
		var place := _listed_place(clips[clip])
		if place != "":
			kept[SpritePackLoader.place_key(place.trim_suffix("/"))] = false
	for place in in_use:
		kept[SpritePackLoader.place_key(place.trim_suffix("/"))] = true
	for key: String in left.keys():
		var place := str(left[key]).replace("\\", "/").simplify_path().trim_suffix("/")
		if place == "" or place.contains("/") or place.begins_with(".") or stays.has(SpritePackLoader.place_key(place)) \
				or _kept_because(place, kept) != "":
			continue
		var found := _found_as(staging, place)
		if found == "" or listed.has(found):
			continue
		var moved := _set_aside(staging, place, result)
		if moved != "":
			result.notes.append("%s, which '%s' used before, was moved into %s%s, so the app does not take it for an animation of its own." % [
				place, key, SET_ASIDE, (" (as %s)" % moved) if moved != place.get_file() else ""])


## The picture or folder a character.json clip entry ([param value]: a [String], or a
## [Dictionary] with "file" or "folder") names, or "".
static func _listed_place(value: Variant) -> String:
	if value is String:
		return value
	if value is Dictionary:
		var place: Variant = (value as Dictionary).get("file", (value as Dictionary).get("folder"))
		if place is String:
			return place
	return ""


## The animation the app would make of [param place] (a picture or folder at the top of
## [param dir], a buddy's folder) if character.json did not name it, or "" if it would make
## none: a folder whose name starts with "_" or "." holds the buddy's own working files.
static func _found_as(dir: String, place: String) -> String:
	var path := dir.path_join(place)
	if DirAccess.dir_exists_absolute(path):
		if place.begins_with("_") or place.begins_with("."):
			return ""
		for file in SpritePackLoader.list_files(path):
			if SpritePackLoader.is_image(file):
				return SpritePackLoader.normalise_key(place)[0]
		return ""
	if SpritePackLoader.is_image(place) and FileAccess.file_exists(path):
		return SpritePackLoader.normalise_key(place.get_basename())[0]
	return ""


## Why [param place] (a file or folder at the top of a buddy's folder) is not to be moved aside:
## "listed" if character.json names it (so the app does not find it as an animation of its own);
## "used" if changes not saved yet use it, or it is a folder holding something either uses; or
## "" if it can go. [param kept] maps places (in the form [method SpritePackLoader.place_key]
## gives) to true for those in use, false for those character.json names.
static func _kept_because(place: String, kept: Dictionary) -> String:
	var it := SpritePackLoader.place_key(place)
	if kept.has(it) and not kept[it]:
		return "listed"
	for other: String in kept.keys():
		if other == it or other.begins_with(it + "/"):
			return "used"
	return ""


## Moves [param place], a file or folder in [param dir] ("sleep.png", or "_originals/wave.gif"
## deeper down), into its [constant SET_ASIDE] folder, at the same place in there, under a name
## not taken there yet ("sleep (2).png" if an earlier sleep.png is there). A link is moved as
## it is, so what it leads to stays where it is. With [param bookkeeping], Godot's own files
## for it ([constant SKIP_EXTENSIONS]: sleep.png.import...) go with it, under its new name.
## What was moved is listed in [param result] (see [member Result.set_aside]). Returns the name
## it has there, or "" if it could not be moved (it then stays where it is).
static func _set_aside(dir: String, place: String, result: Result = null, bookkeeping: bool = true) -> String:
	if _no_link_on_the_way(dir, place, result) != "" or _no_link_on_the_way(dir, SET_ASIDE.path_join(place), result) != "":
		return ""
	var aside := dir.path_join(SET_ASIDE)
	DirAccess.make_dir_recursive_absolute(aside.path_join(place).get_base_dir())
	var sidecars := PackedStringArray()
	if bookkeeping:
		for extension: String in SKIP_EXTENSIONS:
			if FileAccess.file_exists(dir.path_join(place) + "." + extension):
				sidecars.append("." + extension)
	var target := _free_name(aside, place, sidecars)
	if DirAccess.rename_absolute(dir.path_join(place), target) != OK:
		return ""
	for sidecar in sidecars:
		DirAccess.rename_absolute(dir.path_join(place) + sidecar, target + sidecar)
	if result != null:
		result.set_aside.append(place)
	return target.get_file()


## Writes [param bytes] as the file [param place] in [param dir] (the staging folder of a buddy).
## A file of that name there already with other bytes is not written over: it is moved into
## [constant SET_ASIDE] first (see [method _set_aside]; Godot's own files for it stay, for the
## new one), and that is noted in [param result]. One with the same bytes is left as it is.
## Nothing is written through a link (see [method _no_link_on_the_way]): a link of that name is
## moved aside the same way, unless what it leads to has the same bytes. Returns "" or what went
## wrong; if the old file cannot be moved aside, nothing is written, so the add fails rather
## than lose it.
static func _write_into(dir: String, place: String, bytes: PackedByteArray, result: Result) -> String:
	var unlinked := _no_link_on_the_way(dir, place, result)
	if unlinked != "":
		return unlinked
	var path := dir.path_join(place)
	if FileAccess.file_exists(path) or _marked_as_link(path):
		if FileAccess.file_exists(path) and FileAccess.get_file_as_bytes(path) == bytes:
			return ""
		var moved := _set_aside(dir, place, result, false)
		if moved == "":
			return "Could not move the old %s aside, so it was not written over." % place
		if result != null:
			result.notes.append("The old %s was moved into %s%s." % [place, SET_ASIDE,
				(" (as %s)" % moved) if moved != place.get_file() else ""])
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return "Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())]
	file.store_buffer(bytes)
	file.close()
	return ""


## Copies the file [param from] as [param place] in [param dir], the way [method _write_into]
## writes it: an old file of that name with other bytes is moved aside first. Returns "" or what
## went wrong.
static func _copy_into(from: String, dir: String, place: String, result: Result) -> String:
	var bytes: Variant = _bytes_of(from)
	if bytes is String:
		return bytes
	return _write_into(dir, place, bytes, result)


## True if a buddy called [param id] is in one of the characters folders other than
## [param dest_root].
static func _is_taken_elsewhere(id: String, dest_root: String) -> bool:
	for folder in BuddyConfig.current().search_folders():
		if folder.trim_suffix("/") != dest_root.trim_suffix("/") and DirAccess.dir_exists_absolute(folder.path_join(id)):
			return true
	return false


## Copies [param file] into [param staging]. A GIF becomes a sprite sheet. With [param target_key]
## the file is renamed to that animation (keeping any _8x1 grid in its name). An old file it
## would write over is moved aside first (see [method _write_into]), unless it is among
## [param borrowed]: then it stays, and the new one gets a name of its own (see
## [method _beside_if_borrowed]).
## Returns {"key", "file"} or {"key", "converted": character.json entry}, or a [String] problem;
## with "beside": the old picture that stayed so.
static func _place_file(file: String, staging: String, target_key: String, result: Result,
		borrowed: Dictionary = {}) -> Variant:
	var base := file.get_file().get_basename()
	var ext := file.get_extension().to_lower()
	if ext == "gif":
		var key: String = target_key if target_key != "" else SpritePackLoader.normalise_key(base)[0]
		var converted: Variant = convert_gif(file, staging, key, result, borrowed)
		if converted is String:
			return converted
		var placed := {"key": key, "converted": converted}
		if converted.has("beside"):
			placed["beside"] = converted["beside"]
			(converted as Dictionary).erase("beside")
		return placed
	var parsed := SpritePackLoader.normalise_key(base)
	var key: String = parsed[0]
	var target_name := file.get_file()
	if target_key != "":
		key = target_key
		var grid := "_%dx%d" % [parsed[1], parsed[2]] if int(parsed[1]) * int(parsed[2]) > 1 else ""
		target_name = "%s%s.%s" % [target_key, grid, ext]
	var bytes: Variant = _bytes_of(file)
	if bytes is String:
		return bytes
	var name := _beside_if_borrowed(staging, target_name, bytes, borrowed, key, result)
	var written := _write_into(staging, name, bytes, result)
	if written != "":
		return written
	var placed := {"key": key, "file": name}
	if name != target_name:
		placed["beside"] = target_name
	return placed


## The places of the pictures and folders that only changes not saved yet use for animations
## other than [param clip_key] ([param in_use], see [method add_files]): those [param manifest]
## (character.json) does not list for any animation but [param clip_key]. (Animations that share
## a picture in the saved files share it on purpose, as several animations on one sprite map do,
## so they all show a new picture of its name.) As Dictionary keys, in the form
## [method SpritePackLoader.place_key] gives.
static func _borrowed_places(manifest: Dictionary, clip_key: String, in_use: PackedStringArray) -> Dictionary:
	var shared := {}
	var clips: Variant = manifest.get("clips")
	if clips is Dictionary:
		for clip: String in (clips as Dictionary).keys():
			var place := _listed_place(clips[clip])
			if place != "" and SpritePackLoader.normalise_key(clip)[0] != clip_key:
				shared[SpritePackLoader.place_key(place.trim_suffix("/"))] = true
	var out := {}
	for place in in_use:
		var it := SpritePackLoader.place_key(place.trim_suffix("/"))
		if not shared.has(it):
			out[it] = true
	return out


## The name to write the new picture [param bytes] for the animation [param key] under in
## [param dir]: [param place], unless a picture of that name with other pixels is there and is
## among [param borrowed] (only changes not saved yet use it, for another animation: see
## [method _borrowed_places]). Then that one stays as it is for the animation that uses it, and
## the new picture gets a name of its own (see [method _free_picture_name]), which is noted in
## [param result]; character.json is then to say [param key] uses it.
static func _beside_if_borrowed(dir: String, place: String, bytes: PackedByteArray, borrowed: Dictionary,
		key: String, result: Result) -> String:
	var path := dir.path_join(place)
	if not borrowed.has(SpritePackLoader.place_key(place)) or not FileAccess.file_exists(path) \
			or FileAccess.get_file_as_bytes(path) == bytes:
		return place
	var free := _free_picture_name(dir, place)
	if result != null:
		result.notes.append("%s stays where it is, as another animation uses it: the new picture is %s, and character.json says '%s' uses it." % [
			place, free, key])
	return free


## A name like [param place] (a picture at the top of [param dir]) that is not taken there yet,
## with its grid still at the end, so the grid is still read from it: "sit_2.png" for sit.png,
## "walk_2_8x1.png" for walk_8x1.png.
static func _free_picture_name(dir: String, place: String) -> String:
	var stem := place.get_basename()
	var grid := ""
	var found := RegEx.create_from_string("_\\d+x\\d+$").search(stem)
	if found != null:
		grid = found.get_string()
		stem = stem.substr(0, found.get_start())
	var number := 2
	var name := "%s_%d%s.%s" % [stem, number, grid, place.get_extension()]
	while FileAccess.file_exists(dir.path_join(name)) or DirAccess.dir_exists_absolute(dir.path_join(name)):
		number += 1
		name = "%s_%d%s.%s" % [stem, number, grid, place.get_extension()]
	return name


## Copies several pictures into a new folder of frames in [param staging] for the animation
## [param key], numbered in the order of their names (001.png, 002.png...). The folder is named
## after the animation; if the buddy has a folder of that name already, the new one gets a
## number, so old frames are never mixed in or lost. Returns the character.json entry
## ({"folder": name}), or a [String] problem.
static func _place_frames(files: PackedStringArray, staging: String, key: String) -> Variant:
	for file in files:
		if not SpritePackLoader.IMAGE_EXTENSIONS.has(file.get_extension().to_lower()):
			return "%s cannot be one frame of an animation: pick pictures (a GIF is a whole animation, so add it on its own)." % file.get_file()
	var base := _safe_base(key)
	var folder := base
	var number := 2
	while _folder_there(staging.path_join(folder)) or FileAccess.file_exists(staging.path_join(folder)):
		folder = "%s_%d" % [base, number]
		number += 1
	var ordered := Array(files)
	ordered.sort_custom(func(a: String, b: String) -> bool: return SpritePackLoader._natural_less(a.get_file(), b.get_file()))
	for i in range(ordered.size()):
		var picture: String = ordered[i]
		var copied := _copy_file(picture, staging.path_join(folder).path_join("%03d.%s" % [i + 1, picture.get_extension().to_lower()]))
		if copied != "":
			return copied
	return {"folder": folder}


## When the buddy being updated ([param seed]) has a character.json that cannot be read, a new
## one is written; the old one is kept beside it as character.json.unreadable (copied into
## [param staging]; an older one of that name goes into [constant SET_ASIDE]), so whatever was in
## it can still be fixed and put back. Returns "" or what went wrong.
static func _keep_unreadable_manifest(seed: String, staging: String, result: Result) -> String:
	var path := seed.path_join(SpritePackLoader.MANIFEST_NAME)
	if not FileAccess.file_exists(path) or SpritePackLoader.parse_json(FileAccess.get_file_as_string(path)) is Dictionary:
		return ""
	var copied := _copy_into(path, staging, SpritePackLoader.MANIFEST_NAME + ".unreadable", result)
	if copied == "":
		result.notes.append("Its character.json had a mistake in it, so a new one was written; the old one is kept as %s.unreadable." % SpritePackLoader.MANIFEST_NAME)
	return copied


## Turns an animated GIF into a sprite sheet inside [param dest_dir] (a buddy's folder, or its
## staging copy), keeps the original in [constant ORIGINALS], and returns the character.json
## entry for it (or a [String] problem). A sheet or original of the same name with other bytes
## there already (the GIF was added before) is moved into [constant SET_ASIDE] first, not
## written over (see [method _write_into]); unless it is a sheet among [param borrowed] (see
## [method _borrowed_places]): then it stays, the new sheet gets a name of its own, and the entry
## says which one stayed, as "beside" (see [method _beside_if_borrowed]).
static func convert_gif(gif_path: String, dest_dir: String, key: String, result: Result = null,
		borrowed: Dictionary = {}) -> Variant:
	var decoded: Variant = GifDecoder.decode_file(gif_path)
	if decoded is String:
		return decoded
	var gif: GifDecoder.Decoded = decoded
	var sheet := FrameExporter.make_sheet(gif.frames, SHEET_COLUMNS)
	if sheet.has("error"):
		return "%s: %s" % [gif_path.get_file(), sheet["error"]]
	var wanted := "%s_%dx%d.png" % [_safe_base(key), sheet["columns"], sheet["rows"]]
	var bytes := (sheet["image"] as Image).save_png_to_buffer()
	var file := _beside_if_borrowed(dest_dir, wanted, bytes, borrowed, key, result)
	var written := _write_into(dest_dir, file, bytes, result)
	if written != "":
		return written
	var kept := _copy_into(gif_path, dest_dir, ORIGINALS.path_join(gif_path.get_file()), result)
	if kept != "":
		return kept
	var entry := FrameExporter.manifest_entry(file, sheet, gif.durations)
	if gif.loop_count == 1 and not SpritePackLoader.KNOWN_CLIPS.has(key):
		entry["loop"] = false  # a GIF made to play once is a dance that plays once
	if result != null:
		result.notes.append("%s: %d frames turned into %s." % [gif_path.get_file(), gif.frames.size(), file])
		if gif.truncated:
			result.notes.append("%s has more than %d frames; the rest were left out." % [gif_path.get_file(), GifDecoder.MAX_FRAMES])
	if file != wanted:
		entry["beside"] = wanted
	return entry


## A new character.json entry for an animation that keeps the old one's menu name, looping and
## size (things about the animation, not about its old pictures).
static func _keep_identity(old: Variant, new_entry: Dictionary) -> Dictionary:
	var entry := new_entry.duplicate(true)
	if old is Dictionary:
		for keep in ["name", "loop", "scale"]:
			if (old as Dictionary).has(keep) and not entry.has(keep):
				entry[keep] = old[keep]
	return entry


## Makes the drawn-in-code template into res://characters/<id>/character.gd.
static func _create_drawn(name: String, dest_root: String) -> Result:
	var result := Result.new()
	result.source = TEMPLATE_DRAWN
	if not dest_root.begins_with("res://") or not OS.has_feature("editor"):
		result.error = "Drawn characters are code, so they can only be made inside the project, from the Godot editor."
		return result
	var source := FileAccess.get_file_as_string(TEMPLATE_DRAWN)
	source = source.replace("display_name = \"Blobby\"", "display_name = \"%s\"" % name.strip_edges().c_escape())
	return _write_drawn(result, source, name, dest_root)


## Copies a drawn character's script under a new name (inside the project only).
static func _copy_drawn(src: String, dest_root: String, name: String) -> Result:
	var result := Result.new()
	result.source = src
	if not dest_root.begins_with("res://") or not OS.has_feature("editor"):
		result.error = "Drawn characters are code, so they can only be copied inside the project, from the Godot editor."
		return result
	var source := FileAccess.get_file_as_string(src.path_join(CharacterLibrary.DRAWN_SCRIPT))
	var regex := RegEx.create_from_string("display_name\\s*=\\s*\"(?:[^\"\\\\]|\\\\.)*\"")
	source = regex.sub(source, "display_name = \"%s\"" % name.strip_edges().c_escape())
	return _write_drawn(result, source, name, dest_root)


static func _write_drawn(result: Result, source: String, name: String, dest_root: String) -> Result:
	var id := make_id(name)
	if id == "":
		id = "buddy"
	id = unique_id(dest_root, id)
	var folder := dest_root.path_join(id)
	DirAccess.make_dir_recursive_absolute(folder)
	var problem := _write_text(folder.path_join(CharacterLibrary.DRAWN_SCRIPT), source)
	if problem != "":
		result.error = problem
		return result
	result.ok = true
	result.id = id
	result.folder = folder
	result.display_name = name.strip_edges()
	result.notes.append("Open %s in the Godot editor to change its shapes and colours, then run the project again." % folder.path_join(CharacterLibrary.DRAWN_SCRIPT))
	return result


# ---- Files and folders ----------------------------------------------------------------------------------

static func _left_out_note(files: PackedStringArray) -> String:
	return "Left out, because buddies are made of pictures only: %s%s" % [", ".join(files.slice(0, 5)),
		" and %d more" % (files.size() - 5) if files.size() > 5 else ""]


## Copies the folder [param from] into [param to]. With [param gifs] (a Dictionary), animated
## GIFs at the top of the folder are converted (their entries go into it) instead of copied;
## GIFs deeper down are skipped with a note. Skips Godot's bookkeeping files and hidden files.
## A file of the same name already in [param to] (a buddy being updated from a folder) is not
## written over if its bytes differ: it is moved into the [constant SET_ASIDE] folder of
## [param root] (the top of [param to]; see [method _write_into]). Returns "" or what went wrong.
static func _copy_tree(from: String, to: String, gifs: Variant, result: Result, depth: int = 0, root: String = "") -> String:
	if root == "":
		root = to
	DirAccess.make_dir_recursive_absolute(to)
	for file in SpritePackLoader.list_files(from):
		if SKIP_EXTENSIONS.has(file.get_extension().to_lower()):
			continue
		if gifs != null and not WANTED_EXTENSIONS.has(file.get_extension().to_lower()):
			# From outside (not a copy of a buddy that is installed already): pictures only.
			result.notes.append(_left_out_note(PackedStringArray([file])))
			continue
		if depth == 0 and file == SpritePackLoader.MANIFEST_NAME and gifs != null:
			continue  # the installer writes character.json itself
		if file.get_extension().to_lower() == "gif" and gifs != null:
			if depth > 0:
				result.notes.append("Skipped %s: GIFs inside a folder of frames are not used. Put it at the top of the buddy's folder." % from.path_join(file))
				continue
			var key: String = SpritePackLoader.normalise_key(file.get_basename())[0]
			var converted: Variant = convert_gif(from.path_join(file), to, key, result)
			if converted is String:
				return converted
			(gifs as Dictionary)[key] = converted
			continue
		var copied := _copy_into(from.path_join(file), root, to.path_join(file).trim_prefix(root + "/"), result)
		if copied != "":
			return copied
	for sub in _all_dirs(from):
		var deeper := _copy_tree(from.path_join(sub), to.path_join(sub), gifs, result, depth + 1, root)
		if deeper != "":
			return deeper
	return ""


## Copies one file. Pictures inside an exported build that Godot imported as textures are
## saved back out as pictures. With [param marks], the copy also gets the file's permissions (so
## a script stays one that can be run; where the system has them, not on Windows) and its hidden
## mark (where the system has one, as Windows and macOS do). Returns "" or what went wrong.
static func _copy_file(from: String, to: String, marks: bool = false) -> String:
	var read: Variant = _bytes_of(from)
	if read is String:
		return read
	var bytes: PackedByteArray = read
	DirAccess.make_dir_recursive_absolute(to.get_base_dir())
	var file := FileAccess.open(to, FileAccess.WRITE)
	if file == null:
		return "Could not write %s (%s)" % [to, error_string(FileAccess.get_open_error())]
	file.store_buffer(bytes)
	file.close()
	if marks:
		var permissions := FileAccess.get_unix_permissions(from)
		if permissions != 0:
			FileAccess.set_unix_permissions(to, permissions)
		if FileAccess.get_hidden_attribute(from):
			FileAccess.set_hidden_attribute(to, true)
	return ""


## What is in the file [param from], as [method _copy_file] copies it (a picture inside an
## exported build is saved back out as a picture), or a [String] saying what went wrong. A file
## that is there but cannot be read is a problem, not an empty file: copied as one, it would be
## lost once the old folder is taken away.
static func _bytes_of(from: String) -> Variant:
	if FileAccess.file_exists(from):
		var bytes := FileAccess.get_file_as_bytes(from)
		if bytes.is_empty() and FileAccess.get_open_error() != OK:
			return "Could not read %s (%s)." % [from, error_string(FileAccess.get_open_error())]
		return bytes
	if not (from.begins_with("res://") and SpritePackLoader.is_image(from)):
		return "File not found: %s" % from
	var image: Variant = SpritePackLoader.read_image(from)
	if image is String:
		return image
	match from.get_extension().to_lower():
		"png":
			return (image as Image).save_png_to_buffer()
		"webp":
			return (image as Image).save_webp_to_buffer(false)
		"jpg", "jpeg":
			return (image as Image).save_jpg_to_buffer(0.92)
	return "Could not copy %s out of the app." % from.get_file()


static func _write_text(path: String, text: String) -> String:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return "Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())]
	file.store_string(text)
	file.close()
	return ""


## Puts the staging folder where [param dest] is, keeping the old one until the new one is in
## place (and putting it back if that fails). With [param carry], the hidden files and folders at
## the top of the old one (.git, .gitignore...), which the staging copy leaves out, are moved
## into the new one first (see [method _carry_hidden]); if one cannot be, the old folder is kept
## beside it rather than deleted, and that is noted in [param result]. Returns "" or what went
## wrong.
static func _swap_in(staging: String, dest: String, result: Result = null, carry: bool = false) -> String:
	var old := ""
	if _folder_there(dest):  # (a link that leads nowhere is moved away too, see _install)
		old = dest.get_base_dir().path_join(".old-%s-%d" % [dest.get_file(), Time.get_ticks_usec()])
		if DirAccess.rename_absolute(dest, old) != OK:
			return "Could not replace %s: is one of its files open in another program?" % dest
	if DirAccess.rename_absolute(staging, dest) != OK:
		if old != "":
			DirAccess.rename_absolute(old, dest)
		return "Could not move the new files into %s." % dest
	if old == "":
		return ""
	var stuck := _carry_hidden(old, dest) if carry else PackedStringArray()
	if stuck.is_empty():
		_remove_tree(old)
	elif result != null:
		result.notes.append("Could not move %s into the new folder, so the old folder is kept as %s." % [
			", ".join(stuck), ProjectSettings.globalize_path(old)])
	return ""


## Moves the hidden files and folders at the top of [param old] (a buddy's folder being
## replaced) into [param new], its new folder: those the staging copy leaves out (see
## [method _hidden_in]), such as a .git folder or a .gitignore. Returns the ones that could not be
## moved (one of that name is in [param new] already, or the move failed).
static func _carry_hidden(old: String, new: String) -> PackedStringArray:
	var stuck := PackedStringArray()
	var hidden := _hidden_in(old)
	for name: String in (hidden["files"] as PackedStringArray) + (hidden["folders"] as PackedStringArray):
		var target := new.path_join(name)
		if FileAccess.file_exists(target) or DirAccess.dir_exists_absolute(target) \
				or DirAccess.rename_absolute(old.path_join(name), target) != OK:
			stuck.append(name)
	return stuck


## Copies the buddy's own folder [param from] (one being updated) into [param to], its staging
## copy, as it is: Godot's own files ([constant SKIP_EXTENSIONS]: a picture's .import file keeps
## how Godot imports it) and the hidden files deeper down included, each file with its
## permissions and hidden mark (see [method _copy_file]), and each link inside it (a symbolic
## link, or a junction on Windows) as a link to the same place, not a copy of what it leads to
## (see [method _copy_link]). Left out at the top ([param depth] 0) are the hidden files and
## folders, which are moved across once the new folder is in place (see [method _carry_hidden]),
## and the importer's own ".staging-" and ".old-" folders. Returns "" or what went wrong.
static func _copy_own(from: String, to: String, result: Result, depth: int = 0) -> String:
	if depth > MAX_DEPTH:
		return "%s goes too deep (does a link inside it lead back into it?)." % from
	DirAccess.make_dir_recursive_absolute(to)
	var access := DirAccess.open(from)
	if access == null:
		return "Could not read %s." % from
	access.include_hidden = true
	var moved_later := _hidden_in(from) if depth == 0 else {"files": PackedStringArray(), "folders": PackedStringArray()}
	var real := ""  # (where this folder really is, worked out once there is a link in it; see _is_link)
	for file in access.get_files():
		if (moved_later["files"] as PackedStringArray).has(file):
			continue
		if access.is_link(file) and real == "":
			real = _resolved(from)
		var copied := _copy_link(from.path_join(file), to.path_join(file), result, depth) \
				if access.is_link(file) and _is_link(from.path_join(file), real) \
				else _copy_file(from.path_join(file), to.path_join(file), true)
		if copied != "":
			return copied
	for sub in access.get_directories():
		if depth == 0 and ((moved_later["folders"] as PackedStringArray).has(sub) or sub.begins_with(".staging-") or sub.begins_with(".old-")):
			continue
		if access.is_link(sub) and real == "":
			real = _resolved(from)
		var deeper := _copy_link(from.path_join(sub), to.path_join(sub), result, depth) \
				if access.is_link(sub) and _is_link(from.path_join(sub), real) \
				else _copy_own(from.path_join(sub), to.path_join(sub), result, depth + 1)
		if deeper != "":
			return deeper
	return ""


## Moves into [constant SET_ASIDE] each of Godot's own files ([constant SKIP_EXTENSIONS]) under
## [param dir] (the staging copy of a buddy, see [method _copy_own]) whose file is not there
## (ghost.png.import, once ghost.png has gone): the app would look for that file, and not load the
## buddy. Nothing in what a link leads to, nor in [constant SET_ASIDE] itself, is moved. What was
## moved is noted in [param result]. [param inside] is the path so far (for the folders in it).
static func _set_aside_orphans(dir: String, result: Result, inside: String = "") -> void:
	var here := dir.path_join(inside) if inside != "" else dir
	var access := DirAccess.open(here)
	if access == null:
		return
	access.include_hidden = true
	for file in access.get_files():
		var place := inside.path_join(file) if inside != "" else file
		if SKIP_EXTENSIONS.has(file.get_extension().to_lower()) and not _name_taken(here.path_join(file.get_basename())) \
				and _set_aside(dir, place, result, false) != "" and result != null:
			result.notes.append("%s was moved into %s, as %s is not there." % [place, SET_ASIDE, place.get_basename()])
	for sub in access.get_directories():
		if not (inside == "" and sub == SET_ASIDE) and not _is_link(here.path_join(sub)):
			_set_aside_orphans(dir, result, inside.path_join(sub) if inside != "" else sub)


## Makes [param to] a link to the place the link [param from] (inside a buddy being updated)
## leads to, saying it as [param from] says it, so a folder of frames other buddies share stays
## one they share. The new link must show what [param from] shows (the system says so; for a link
## that leads nowhere, it must say the same). Where a link cannot be made so (on Windows, making
## one takes Developer Mode or an administrator), [param to] is a copy of what [param from] leads to
## instead, as every link inside a buddy used to become, and that is noted in [param result].
## [param depth] is how deep [param from] is (see [method _copy_own]). Returns "" or what went
## wrong.
static func _copy_link(from: String, to: String, result: Result, depth: int) -> String:
	var text := _link_text(from)
	var here := DirAccess.open(to.get_base_dir())
	if text != "" and here != null and here.create_link(text, ProjectSettings.globalize_path(to)) == OK:
		var leads_somewhere := FileAccess.file_exists(from) or DirAccess.dir_exists_absolute(from)
		if (leads_somewhere and here.is_equivalent(ProjectSettings.globalize_path(to), ProjectSettings.globalize_path(from))) \
				or (not leads_somewhere and _link_text(to) == text):
			return ""
		DirAccess.remove_absolute(to)  # (the link made, never what it leads to)
	if result != null:
		result.notes.append("%s, a link to %s, could not be kept as a link, so the buddy now has a copy of what it leads to." % [
			from.get_file(), text if text != "" else "somewhere that could not be read"])
	if DirAccess.dir_exists_absolute(from):
		return _copy_own(from, to, result, depth + 1)
	return _copy_file(from, to, true)


## The files and folders directly in [param dir] that copying a buddy leaves out (see
## [method _copy_tree] and [method _copy_own]): the hidden ones, whose names start with "." (a
## .git folder, a .gitignore) or that the system marks as hidden (as Windows and macOS can).
## Not among them are the importer's own folders (".staging-...", ".old-..."), which are never
## kept. Returns {"files": [...], "folders": [...]}.
static func _hidden_in(dir: String) -> Dictionary:
	var files := PackedStringArray()
	var folders := PackedStringArray()
	var access := DirAccess.open(dir)
	if access != null:
		access.include_hidden = false
		var shown_files := access.get_files()
		var shown_folders := access.get_directories()
		access.include_hidden = true
		for file in access.get_files():
			if file.begins_with(".") or not shown_files.has(file):
				files.append(file)
		for sub in access.get_directories():
			if (sub.begins_with(".") or not shown_folders.has(sub)) and not sub.begins_with(".staging-") \
					and not sub.begins_with(".old-"):
				folders.append(sub)
	return {"files": files, "folders": folders}


## Deletes a folder and everything in it (only ever used on staging and temporary folders, and
## on a buddy's old folder once its new one is in place). A link to a folder elsewhere (a
## symbolic link, or a junction on Windows), whether [param path] itself or one inside it, is
## taken away itself: what it leads to is never touched, as that may be a folder of frames other
## buddies share, or the user's own copy of the buddy. Whatever the system marks as a link is
## taken away as one first: that takes away a link itself, never what it leads to, and does not
## take away a folder with anything in it. Only if it is still there and leads nowhere else (on
## Windows, an ordinary folder a cloud drive keeps in step is marked so: see [method _is_link])
## is what is in it deleted; a link that could not be taken away is left as it is.
static func _remove_tree(path: String) -> void:
	path = path.trim_suffix("/")
	if _marked_as_link(path):
		DirAccess.remove_absolute(path)
		if not _folder_there(path) or _is_link(path):
			return
	var access := DirAccess.open(path)
	if access == null:
		return
	access.include_hidden = true
	for file in access.get_files():
		DirAccess.remove_absolute(path.path_join(file))  # (a link to a file is taken away itself)
	for sub in access.get_directories():
		_remove_tree(path.path_join(sub))  # (a link among them is taken away itself, see above)
	DirAccess.remove_absolute(path)


## True if a folder is at [param path], or something the system marks as a link (see
## [method _marked_as_link]), even one that leads nowhere.
static func _folder_there(path: String) -> bool:
	return DirAccess.dir_exists_absolute(path) or _marked_as_link(path)


## True if the system marks [param path] itself as a link: a symbolic link; or, on Windows, any
## "reparse point", which a junction is, but so are some ordinary folders (those a cloud drive
## keeps in step). [method _is_link] tells which of them lead elsewhere.
static func _marked_as_link(path: String) -> bool:
	path = path.trim_suffix("/")
	var parent := DirAccess.open(path.get_base_dir())
	return parent != null and parent.is_link(path.get_file())


## What the link [param path] says it leads to, as it says it: from where it is
## ("../own/kori") or in full; or "" if that cannot be read (see [method _link_answer]).
static func _link_text(path: String) -> String:
	path = path.trim_suffix("/")
	var parent := DirAccess.open(path.get_base_dir())
	if parent == null:
		return ""
	return _link_answer(parent.read_link(path.get_file()), OS.has_feature("windows"))


## What [method DirAccess.read_link]'s answer [param raw] means: where the link leads, or "" if
## it could not be read. Elsewhere that is the answer as it is ("" when it fails). On Windows
## ([param windows]) the system always says it in full, every link on the way followed, with "/";
## when it cannot read the link, Godot gives back the path itself in the system's own form, with
## "\" (\\?\C:\...), which is no answer; and a network share comes as "UNC/server/share/...".
static func _link_answer(raw: String, windows: bool) -> String:
	if not windows:
		return raw
	if raw.contains("\\"):
		return ""
	if raw.begins_with("UNC/"):
		return "/" + raw.trim_prefix("UNC")  # (//server/share/...)
	return raw


## True if [param path] is itself a link to somewhere else (a symbolic link, or a junction on
## Windows), rather than what it leads to. Windows marks some ordinary folders in the same way,
## such as those a cloud drive keeps in step: they lead to themselves, so they are no links.
## One the system marks as a link but whose link cannot be read counts as one, so it is never
## gone into or taken for a folder of the buddy's own (see [method _real_folder]).
## [param parent], if given, is where the folder [param path] is in really is (see
## [method _resolved]), to save working it out again for each thing in one folder.
static func _is_link(path: String, parent: String = "") -> bool:
	path = path.trim_suffix("/")
	if not _marked_as_link(path):
		return false
	var text := _link_text(path)
	if parent == "":
		parent = _resolved(path.get_base_dir())
	if text == "" or parent == "":
		return true
	var target := parent.path_join(text) if text.is_relative_path() else text
	return not _same_path(target.simplify_path(), parent.path_join(path.get_file()))


## The full path of [param path] with every link on the way followed, from the top down, as the
## system follows them: so a link that says where it leads from where it is ("../own/kori") is
## followed from where it really is, also when the folder it is in is reached through another
## link (a data folder moved to another disk and linked back, say), and ".." goes up from where
## a link led. "" if a link on the way cannot be read, or links lead round in a circle.
static func _resolved(path: String) -> String:
	return _follow(ProjectSettings.globalize_path(path), [MAX_LINKS])


## [method _resolved] for the full path [param full], with [param left] (an [Array] holding one
## [int]) the number of links that may still be followed on the way.
static func _follow(full: String, left: Array) -> String:
	if OS.has_feature("windows"):
		full = full.replace("\\", "/")
	var top := _top_of(full)
	if top == "":
		return ""
	var at := top
	for part in full.substr(top.length()).split("/", false):
		if part == ".":
			continue
		if part == "..":
			if at.length() > top.length():
				at = at.get_base_dir()
			continue
		var next := at.path_join(part)
		if _marked_as_link(next):
			var text := _link_text(next)
			if text == "":
				return ""
			var target := at.path_join(text) if text.is_relative_path() else text
			if not _same_path(target.simplify_path(), next):  # (one that leads to itself is no link, see _is_link)
				left[0] = int(left[0]) - 1
				if int(left[0]) < 0:
					return ""
				next = _follow(target, left)
				if next == "":
					return ""
		at = next
	return at


## Where the full path [param full] starts: "/", a drive ("C:/") or a network share
## ("//server/share"); "" if it is not a full path.
static func _top_of(full: String) -> String:
	if full.begins_with("//"):
		var parts := full.substr(2).split("/", false)
		return "//%s/%s" % [parts[0], parts[1]] if parts.size() >= 2 else ""
	if full.begins_with("/"):
		return "/"
	if full.length() >= 3 and full[1] == ":" and full[2] == "/":
		return full.substr(0, 3)
	return ""


## True if the full paths [param a] and [param b] name the same place as text (ignoring case on
## Windows, as the system does there).
static func _same_path(a: String, b: String) -> bool:
	a = a.trim_suffix("/")
	b = b.trim_suffix("/")
	return a.to_lower() == b.to_lower() if OS.has_feature("windows") else a == b


## Where the buddy's folder [param dir], a link to a folder elsewhere (a symbolic link, or a
## junction on Windows; a link to a link too), really is: the folder it leads to, every link on
## the way followed as the system follows them (see [method _resolved]). The buddy's files are
## changed there, and the link stays as it is. The system must say it is the very folder the
## link shows. "" if the link leads nowhere, cannot be read or followed, leads round in a circle,
## or the folder it leads to cannot be opened.
static func _real_folder(dir: String) -> String:
	var real := _resolved(dir)
	if real == "" or not DirAccess.dir_exists_absolute(real) or DirAccess.open(real) == null:
		return ""
	var shown := ProjectSettings.globalize_path(dir.trim_suffix("/"))
	var access := DirAccess.open(shown)
	if access == null or not access.is_equivalent(shown, real):
		return ""
	return real


## Why the buddy in [param dest], a link in the characters folder [param dest_root] to the folder
## [param real] (see [method _real_folder]), cannot be updated, or "": a link that leads nowhere
## or cannot be followed for certain, or one to a folder that holds the characters folder itself
## (updating it would build all of that anew). Both are worked out with every link on the way
## followed (see [method _resolved]), so a characters folder reached through a link is no way
## round this.
static func _link_refused(dest: String, real: String, dest_root: String) -> String:
	if real == "":
		return "%s is a link to a folder that could not be found or opened, so nothing was changed." % dest
	var root := _resolved(dest_root)
	if root == "":
		root = ProjectSettings.globalize_path(dest_root).simplify_path()
	var inside := _same_path(root, real) or (root.to_lower() if OS.has_feature("windows") else root).begins_with(
		(real.to_lower() if OS.has_feature("windows") else real).trim_suffix("/") + "/")
	if inside:
		return "%s is a link to %s, which holds the characters folder itself, so nothing was changed." % [dest, real]
	return ""


## Makes sure that nothing at [param place] inside [param dir] (the staging copy of a buddy, see
## [method _copy_own]) is reached through a link: a folder on the way there that is a link to a
## folder elsewhere is made a folder of its own first, holding a copy of what it leads to (see
## [method _copy_own]), so writing or moving a file there never changes what the link leads to
## (a folder of frames other buddies share, say). That is noted in [param result]. Returns "" or
## what went wrong.
static func _no_link_on_the_way(dir: String, place: String, result: Result) -> String:
	var parts := place.split("/", false)
	var at := dir
	for i in range(parts.size() - 1):
		at = at.path_join(parts[i])
		if not _is_link(at):
			continue
		var text := _link_text(at)
		var copy := at.get_base_dir().path_join(".unlinked-%s-%d" % [parts[i], Time.get_ticks_usec()])
		var copied := _copy_own(at, copy, result, 1)
		if copied != "" or DirAccess.remove_absolute(at) != OK or DirAccess.rename_absolute(copy, at) != OK:
			_remove_tree(copy)
			return "Could not make %s, a link to %s, a folder of its own to add to: %s" % [place.get_base_dir(), text,
				copied if copied != "" else "it could not be moved"]
		if result != null:
			result.notes.append("%s was a link to %s; as a file was added in it, the buddy now has a folder of its own there, a copy of it, and what the link led to is left as it is." % [
				at.trim_prefix(dir + "/"), text])
	return ""


## Moves a link at [param place] in [param dir] (the staging copy of a buddy) into
## [constant SET_ASIDE] (see [method _set_aside]) before a file is written there, so the file is
## not written into what the link leads to: character.json kept elsewhere and linked in, say.
## That is noted in [param result]. Returns "" or what went wrong.
static func _no_link_at(dir: String, place: String, result: Result) -> String:
	if not _marked_as_link(dir.path_join(place)):
		return ""
	var text := _link_text(dir.path_join(place))
	var moved := _set_aside(dir, place, result, false)
	if moved == "":
		return "Could not move %s, a link, aside to write a new one." % place
	if result != null:
		result.notes.append("%s was a link to %s: the link was moved into %s%s, and a file of the buddy's own written in its place." % [
			place, text if text != "" else "somewhere that could not be read", SET_ASIDE,
			(" (as %s)" % moved) if moved != place.get_file() else ""])
	return ""


## Every sub-folder that is not hidden (names starting with "_" included, unlike
## [method SpritePackLoader.list_dirs], so working folders are copied too).
static func _all_dirs(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	var access := DirAccess.open(dir)
	if access == null:
		return out
	access.include_hidden = false  # (see _hidden_in)
	for sub in access.get_directories():
		if not sub.begins_with("."):
			out.append(sub)
	return SpritePackLoader.natural_sort(out)


## Writes a "keep" .import file next to every picture under [param dir] (see [constant KEEP_IMPORT]).
## Nothing is written into what a link inside it leads to, nor next to a link.
static func _write_keep_imports(dir: String) -> void:
	for file in SpritePackLoader.list_files(dir):
		if SpritePackLoader.is_image(file) and not FileAccess.file_exists(dir.path_join(file + ".import")) \
				and not _is_link(dir.path_join(file)):
			_write_text(dir.path_join(file + ".import"), KEEP_IMPORT)
	for sub in _all_dirs(dir):
		if not _is_link(dir.path_join(sub)):
			_write_keep_imports(dir.path_join(sub))


## The picture character with this id in another characters folder, to start an update from
## (so updating a bundled buddy keeps all of its animations). "" if there is none.
static func _find_existing(id: String, dest_root: String) -> String:
	for folder in BuddyConfig.current().search_folders():
		if folder == dest_root:
			continue
		var candidate := folder.path_join(id)
		if DirAccess.dir_exists_absolute(candidate) and not ResourceLoader.exists(candidate.path_join(CharacterLibrary.DRAWN_SCRIPT)) \
				and SpritePackLoader.looks_like_pack(candidate):
			return candidate
	return ""


## True if [param dir] holds a character.json or pictures of its own.
static func _is_pack_root(dir: String) -> bool:
	if FileAccess.file_exists(dir.path_join(SpritePackLoader.MANIFEST_NAME)):
		return true
	for file in SpritePackLoader.list_files(dir):
		if SpritePackLoader.is_image(file):
			return true
	return false


## True if [param dir] is clearly a whole character rather than a folder of frames: it has a
## character.json, folders of frames of its own, or a picture named after a standard animation.
static func _clearly_a_pack(dir: String) -> bool:
	if FileAccess.file_exists(dir.path_join(SpritePackLoader.MANIFEST_NAME)):
		return true
	for sub in SpritePackLoader.list_dirs(dir):
		for file in SpritePackLoader.list_files(dir.path_join(sub)):
			if SpritePackLoader.is_image(file):
				return true
	for file in SpritePackLoader.list_files(dir):
		if SpritePackLoader.is_image(file):
			var key: String = SpritePackLoader.normalise_key(file.get_basename())[0]
			if SpritePackLoader.KNOWN_CLIPS.has(key) or key == "dance" or file.to_lower().begins_with("dance"):
				return true
	return false


## The most recent time anything in [param path] was changed (seconds since 1970).
static func _newest_change(path: String) -> int:
	if not DirAccess.dir_exists_absolute(path):
		return FileAccess.get_modified_time(path)
	var newest := 0
	var access := DirAccess.open(path)
	if access == null:
		return newest
	for file in access.get_files():
		newest = maxi(newest, FileAccess.get_modified_time(path.path_join(file)))
	for sub in access.get_directories():
		newest = maxi(newest, _newest_change(path.path_join(sub)))
	return newest


## A name in [param dir] like [param name] that is not taken yet ("cat.gif", "cat (2).gif"...),
## nor with any of [param endings] after it (".import", for Godot's own file that goes with it).
static func _free_name(dir: String, name: String, endings: PackedStringArray = PackedStringArray()) -> String:
	var candidate := dir.path_join(name)
	var n := 2
	while _name_taken(candidate, endings):
		var ext := name.get_extension()
		var stem := name.get_basename() if ext != "" else name
		candidate = dir.path_join("%s (%d)%s" % [stem, n, ("." + ext) if ext != "" else ""])
		n += 1
	return candidate


## True if something is at [param path] (a file, a folder, or a link, even one that leads
## nowhere), or at [param path] with any of [param endings] after it.
static func _name_taken(path: String, endings: PackedStringArray = PackedStringArray()) -> bool:
	for ending in PackedStringArray([""]) + endings:
		if FileAccess.file_exists(path + ending) or DirAccess.dir_exists_absolute(path + ending) or _marked_as_link(path + ending):
			return true
	return false


## "Walk Cycle_8x1" without its grid: "Walk Cycle".
static func _strip_sheet_suffix(text: String) -> String:
	var regex := RegEx.create_from_string("[_ -]\\d+x\\d+$")
	return regex.sub(text, "")


## A clip key made safe for a file name ("dance_ice_skate").
static func _safe_base(key: String) -> String:
	var out := ""
	for ch in key.to_lower():
		out += ch if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9") or ch == "_" else "_"
	return out if out != "" else "clip"


## [param text] (a character.json) with its "name" set to [param name], everything else
## (comments included) exactly as it was. "" if that could not be done safely; the result is
## always checked by reading it back.
static func _name_set_in_text(text: String, name: String) -> String:
	var data: Variant = SpritePackLoader.parse_json(text)
	if not data is Dictionary:
		return ""
	var before: Dictionary = data
	var quoted := JSON.stringify(name)
	if before.get("name") is String:
		var regex := RegEx.create_from_string("\"name\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*\"")
		for m in regex.search_all(text):
			var attempt := text.substr(0, m.get_start()) + "\"name\": " + quoted + text.substr(m.get_end())
			if _only_name_differs(before, attempt, name):
				return attempt
		return ""
	var at := text.find("{")
	while at >= 0:
		var attempt := text.substr(0, at + 1) + "\n  \"name\": " + quoted + "," + text.substr(at + 1)
		if _only_name_differs(before, attempt, name):
			return attempt
		at = text.find("{", at + 1)
	return ""


static func _only_name_differs(before: Dictionary, text: String, name: String) -> bool:
	var after: Variant = SpritePackLoader.parse_json(text)
	if not after is Dictionary:
		return false
	var expected := before.duplicate(true)
	expected["name"] = name
	return after == expected


static func _failure(source: String, error: String) -> Result:
	var result := Result.new()
	result.source = source
	result.error = error
	return result
