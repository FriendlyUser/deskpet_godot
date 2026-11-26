@tool
extends EditorScript
## NEW CHARACTER: makes a folder for a new character, copied from a template, ready for you
## to change.
##
## (Buddy Studio does the same and more, without editing code: open tools/buddy_studio.tscn
## and press F6, then "New buddy...". This script is kept for people who prefer it.)
##
## How to use it:
## 1. Open this file in Godot's script editor.
## 2. Change NAME and KIND just below.
## 3. Choose File > Run (or press Ctrl+Shift+X). The Output panel says what was made.
##
## KIND "pictures" copies the example picture pack: replace its images with your own.
## KIND "drawn" copies the drawn-in-code template ("Blobby"): change its shapes and colours.

## The character's name, as the menu will show it.
const NAME := "My Character"
## "pictures" for a character made of image files, or "drawn" for one drawn in code.
const KIND := "pictures"

const TEMPLATES := "res://characters/_templates"
const DESTINATION := "res://characters"


func _run() -> void:
	var id := _make_id(NAME)
	if id == "":
		push_error("NAME must contain at least one letter or number.")
		return
	var folder := DESTINATION.path_join(id)
	if DirAccess.dir_exists_absolute(folder):
		push_error("%s already exists. Choose another NAME, or delete that folder first." % folder)
		return

	match KIND:
		"pictures":
			_copy_folder(TEMPLATES.path_join("image_pack"), folder)
			_set_manifest_name(folder.path_join(SpritePackLoader.MANIFEST_NAME), NAME)
			print("Made %s from the picture template." % folder)
			print("Replace the pictures in it with your own (keep the file names, or see")
			print("docs/MAKING_CHARACTERS.md for every name you can use), then run the project.")
		"drawn":
			DirAccess.make_dir_recursive_absolute(folder)
			var source := FileAccess.get_file_as_string(TEMPLATES.path_join("drawn_character_template.gd"))
			source = source.replace("display_name = \"Blobby\"", "display_name = \"%s\"" % NAME.c_escape())
			var file := FileAccess.open(folder.path_join(CharacterLibrary.DRAWN_SCRIPT), FileAccess.WRITE)
			if file == null:
				push_error("Could not write %s" % folder.path_join(CharacterLibrary.DRAWN_SCRIPT))
				return
			file.store_string(source)
			file.close()
			print("Made %s/%s from the drawn template." % [folder, CharacterLibrary.DRAWN_SCRIPT])
			print("Open it, change the colours and shapes, then run the project.")
		_:
			push_error("KIND must be \"pictures\" or \"drawn\".")
			return

	print("Tip: open res://tools/character_preview.tscn and press F6 to try it out.")
	EditorInterface.get_resource_filesystem().scan()


## "My Cool Character!" becomes "my-cool-character".
func _make_id(text: String) -> String:
	var id := ""
	for ch in text.strip_edges().to_lower():
		if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9"):
			id += ch
		elif not id.ends_with("-") and id != "":
			id += "-"
	return id.trim_suffix("-")


## Copies a folder and everything in it.
func _copy_folder(from: String, to: String) -> void:
	DirAccess.make_dir_recursive_absolute(to)
	var dir := DirAccess.open(from)
	if dir == null:
		push_error("Template not found: %s" % from)
		return
	for file in dir.get_files():
		DirAccess.copy_absolute(from.path_join(file), to.path_join(file))
	for sub in dir.get_directories():
		_copy_folder(from.path_join(sub), to.path_join(sub))


## Puts the character's name into its character.json.
func _set_manifest_name(path: String, name: String) -> void:
	var text := FileAccess.get_file_as_string(path)
	text = text.replace("\"name\": \"My Character\"", "\"name\": \"%s\"" % name.c_escape())
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(text)
		file.close()
