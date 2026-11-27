extends SceneTree
## Writes THIRD_PARTY_NOTICES.txt: the open-source licenses of everything in the build (the
## Godot engine and the libraries inside it, and every add-on), the same notices as the app's
## Help > Open-source licenses page. The automatic build puts it next to the program in every
## desktop package and Steam depot. Run from the project folder:
## [codeblock]
## godot --headless -s tools/write_notices.gd                 # writes THIRD_PARTY_NOTICES.txt here
## godot --headless -s tools/write_notices.gd -- out/NOTICES.txt
## [/codeblock]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var path := args[0] if not args.is_empty() else ProjectSettings.globalize_path("res://THIRD_PARTY_NOTICES.txt")
	BuddyConfig.use(BuddyConfig.load_all())
	var text := HelpPages.notices_text()
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		printerr("Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	file.store_string(text)
	file.close()
	print("Wrote %s (%d lines)" % [path, text.count("\n")])
	quit(0)
