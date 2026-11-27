class_name BatchCommands
## Carries out the command line's automation options (see [CommandLine]): adding buddies,
## exports, prompts and labels, without showing a mate. Each job prints a plain report and
## [method run] returns an exit code (0 = everything worked), so scripts can check it.
##
## Example: add every .zip in a downloads folder as a buddy (Windows PowerShell):
## [codeblock]
## Get-ChildItem *.zip | ForEach-Object { .\BuddyStudioDesktop.exe --add-character $_.FullName }
## [/codeblock]

## Does every job asked for in [param options], in a fixed order. Returns the exit code.
static func run(options: CommandLine, library: CharacterLibrary) -> int:
	var failed := false
	# (A plain folder name is taken from the folder the command was run in, like --out and
	# --add-character, not from next to the program.)
	var dest := _local_path(options.destination) if options.destination != "" else CharacterLibrary.save_folder()
	var mode := mode_from_text(options.mode)

	if options.write_labels != "":
		var path := _local_path(options.write_labels)
		# The raw text of each label, {placeholders} and all, so the file can be edited and read back.
		var all := {}
		for entry: Array in Labels.entries():
			all[entry[0]] = Labels.overrides().get(entry[0], entry[1])
		var problem := BuddyConfig.write_json(path, all)
		print(problem if problem != "" else "Wrote %d labels to %s" % [all.size(), path])
		failed = failed or problem != ""

	if options.list_labels:
		var all := {}
		for entry: Array in Labels.entries():
			all[entry[0]] = Labels.overrides().get(entry[0], entry[1])
		print(JSON.stringify(all, "  ", false))

	if options.new_character != "":
		var result := BuddyImporter.create(options.new_character, dest, "template")
		print(result.summary())
		failed = failed or not result.ok

	if not options.add_characters.is_empty():
		var paths := PackedStringArray()
		for path in options.add_characters:
			paths.append(_local_path(path))
		for result in BuddyImporter.import_paths(paths, dest, mode, options.name):
			print(result.summary())
			failed = failed or not result.ok

	if options.import_inbox:
		var inbox := BuddyConfig.current().inbox()
		if inbox == "":
			print("The inbox is switched off (inbox_enabled in the settings).")
		else:
			var inbox_mode := mode_from_text(BuddyConfig.current().inbox_mode)
			var results := BuddyImporter.process_inbox(inbox, dest, inbox_mode)
			# Something put in the inbox a moment ago may still be being written, and is left
			# for later. A script that has just put it there means "now", so wait for it.
			var settling := BuddyImporter.settling_in_inbox(inbox)
			if settling > 0:
				print("Waiting %d seconds for %d thing(s) still arriving in the inbox..." % [BuddyImporter.SETTLE_SECONDS + 1, settling])
				OS.delay_msec((BuddyImporter.SETTLE_SECONDS + 1) * 1000)
				results.append_array(BuddyImporter.process_inbox(inbox, dest, inbox_mode))
			if results.is_empty():
				print("Nothing waiting in %s" % ProjectSettings.globalize_path(inbox))
			for result in results:
				print(result.summary())
				failed = failed or not result.ok

	if options.check_character != "":
		var report := PackChecker.report_for_folder(_find_folder(options.check_character, library))
		print(report)
		# A script that checks a buddy before shipping it needs to hear about a problem.
		failed = failed or report.contains("PROBLEM:")

	if options.list_characters:
		library.scan()
		for info in library.available():
			print("%-20s %-24s %s%s" % [info.id, info.display_name, info.folder,
				"  (drawn in code)" if info.drawn else ""])

	if options.export_character != "":
		failed = _export(options, library) or failed

	if options.ai_prompt != "":
		print(_prompts(options, library))
	return 1 if failed else 0


## Saves the animations asked for. Returns true if anything failed.
static func _export(options: CommandLine, library: CharacterLibrary) -> bool:
	var folder := _find_folder(options.export_character, library)
	if not DirAccess.dir_exists_absolute(folder) or ResourceLoader.exists(folder.path_join(CharacterLibrary.DRAWN_SCRIPT)):
		print("Could not export '%s': it is not a picture character's folder. (Characters drawn in code can be exported as a performance from Buddy Studio.)" % options.export_character)
		return true
	var request := FrameExporter.Request.new()
	match options.export_format:
		"sheet", "png":
			request.format = FrameExporter.Format.SHEET
		"frames":
			request.format = FrameExporter.Format.FRAMES
		_:
			request.format = FrameExporter.Format.GIF
	request.scale = options.scale
	request.pixel_art = BuddyImporter.read_manifest(folder).get("pixelArt", false) == true
	if options.background != "" and options.background.to_lower() != "transparent":
		if not Color.html_is_valid(options.background):
			print("--background: '%s' is not a colour like \"#ffffff\"." % options.background)
			return true
		request.gif.transparent = false
		request.gif.background = Color.html(options.background)
	var keys := PackedStringArray()
	if options.clip == "all":
		var listed: Variant = FrameExporter.clip_keys(folder)
		if listed is String:
			print(listed)
			return true
		keys = listed
	else:
		keys.append(SpritePackLoader.normalise_key(options.clip)[0])
	var out := _local_path(options.out_folder) if options.out_folder != "" else BuddyConfig.current().exports()
	var failed := false
	var id := folder.trim_suffix("/").get_file()
	for key in keys:
		var clip: Variant = FrameExporter.clip_frames(folder, key)
		if clip is String:
			print("%s: %s" % [key, clip])
			failed = true
			continue
		var frames: FrameExporter.Clip = clip
		var written: Variant = FrameExporter.save_frames(frames.frames, frames.durations, out.path_join("%s_%s" % [id, key]), request)
		if written is String:
			print("%s: %s" % [key, written])
			failed = true
		else:
			for path: String in written:
				print("Saved %s" % ProjectSettings.globalize_path(path))
	return failed


## AI prompts for an existing buddy (its saved brief), or for a new one of that name.
static func _prompts(options: CommandLine, library: CharacterLibrary) -> String:
	var folder := _find_folder(options.ai_prompt, library)
	var brief: AiPrompt.Brief
	var keys := AiPrompt.standard_keys()
	if DirAccess.dir_exists_absolute(folder):
		brief = AiPrompt.load_brief(folder)
		var listed: Variant = FrameExporter.clip_keys(folder)
		if listed is PackedStringArray and not (listed as PackedStringArray).is_empty():
			keys = listed
	else:
		brief = AiPrompt.Brief.new()
		brief.name = options.ai_prompt
	if options.clip != "all":
		return AiPrompt.animation_prompt(brief, SpritePackLoader.normalise_key(options.clip)[0])
	return AiPrompt.pack_prompt(brief, keys)


## A folder given on the command line, or the folder of the buddy with that id.
static func _find_folder(text: String, library: CharacterLibrary) -> String:
	var path := _local_path(text)
	if DirAccess.dir_exists_absolute(path):
		return path
	library.scan()
	var info := library.find(text)
	return info.folder if info != null else path


## A path typed on the command line: relative paths are relative to the folder the command was
## run in (not to Godot's), and back slashes are fine.
static func _local_path(text: String) -> String:
	var path := text.strip_edges().replace("\\", "/")
	if path.begins_with("{"):
		return BuddyConfig.resolve_path(path)  # {user}/..., {exe}/... and so on
	if path == "" or path.contains("://") or path.is_absolute_path():
		return path
	return _working_folder().path_join(path)


## The folder the command was run in. On Linux and macOS the shell says so in $PWD (Godot's
## own working folder is the project when it is started with --path). Elsewhere it is the
## working folder of the program itself.
static func _working_folder() -> String:
	var shell := OS.get_environment("PWD")
	if shell != "" and not OS.has_feature("windows"):
		return shell
	var here := DirAccess.open(".")
	if here != null:
		return here.get_current_dir().replace("\\", "/")
	return ProjectSettings.globalize_path("res://").trim_suffix("/")


## The importer mode named by "new", "update" or "replace" (anything else is "new").
static func mode_from_text(text: String) -> BuddyImporter.Mode:
	match text:
		"update":
			return BuddyImporter.Mode.UPDATE
		"replace":
			return BuddyImporter.Mode.REPLACE
	return BuddyImporter.Mode.NEW
