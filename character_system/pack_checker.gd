class_name PackChecker
## Checks a character folder and writes a plain-language report about it: what was found,
## what each animation looks like, and what could be better.
##
## Use it from the app (right-click a mate, then Character > Check characters...), from the
## character preview tool, or from the command line:
## [codeblock]
## godot --path . -- --check-character "C:/path/to/my-character"
## [/codeblock]


## Builds the report for the character folder at [param folder].
static func report_for_folder(folder: String) -> String:
	var lines := PackedStringArray()
	var id := folder.trim_suffix("/").get_file().to_lower()
	lines.append("Character folder: %s" % folder)

	if ResourceLoader.exists(folder.path_join(CharacterLibrary.DRAWN_SCRIPT)):
		lines.append("This is a drawn character (it has a %s script)." % CharacterLibrary.DRAWN_SCRIPT)
		if not folder.begins_with(CharacterLibrary.APP_FOLDER):
			lines.append("PROBLEM: drawn characters are only loaded from res://characters, inside the project.")
		return "\n".join(lines)

	if DirAccess.open(folder) == null:
		lines.append("PROBLEM: the folder does not exist or cannot be opened.")
		return "\n".join(lines)
	if not SpritePackLoader.looks_like_pack(folder):
		lines.append("PROBLEM: no pictures found. Put at least an idle.png in the folder.")
		return "\n".join(lines)

	var result: Variant = SpritePackLoader.load_pack(id, folder)
	if result is String:
		lines.append("PROBLEM: the character cannot be loaded: %s" % result)
		return "\n".join(lines)
	var character: SpriteCharacter = result
	character.load_now(true)

	lines.append("Name: %s" % character.display_name)
	lines.append("Height on screen: %d pixels at 100%% size" % int(character.preferred_height))
	lines.append("Artwork faces: %s" % ("right" if character.natural_facing > 0 else "left"))
	lines.append("")
	lines.append("Animations:")

	var keys: Array = character.clip_names()
	keys.sort()
	var total_bytes := 0
	for key: String in keys:
		var lazy := character.get_clip(key)
		var clip := lazy.frames(true)
		if clip == null:
			lines.append("  %-18s PROBLEM: %s" % [key, lazy.failure()])
			continue
		total_bytes += clip.bytes()
		var label := key
		if key.begins_with("dance"):
			label = "%s (\"%s\")" % [key, lazy.display_name]
		lines.append("  %-18s %3d frames, %5.2f s, %dx%d px, feet at (%d, %d)%s" % [
			label, clip.frame_count(), clip.duration(), clip.frame_size.x, clip.frame_size.y,
			int(clip.anchor_x), int(clip.anchor_y), "" if clip.loop else ", plays once"])
		if not is_equal_approx(clip.shrink, 1.0):
			lines.append("  %-18s note: shrunk to %d%% on loading because it is larger than %d px" % [
				"", int(clip.shrink * 100.0), SpritePackLoader.max_frame_side])

	lines.append("")
	lines.append("Memory if every animation is loaded at once: %.1f MB" % (total_bytes / 1e6))

	var tips := PackedStringArray()
	for wanted in ["walk", "sit", "sleep", "drag", "fall"]:
		if not character.has_clip(wanted):
			tips.append("No '%s' animation: the idle picture is moved about instead (that is fine)." % wanted)
	if character.dance_clips.is_empty():
		tips.append("No dances of its own: add a picture named dance_something to give it one.")
	var problem := character.problem()
	if problem != "":
		tips.insert(0, "PROBLEM: %s" % problem)
	if not tips.is_empty():
		lines.append("")
		lines.append("Notes:")
		for tip in tips:
			lines.append("  - " + tip)
	else:
		lines.append("")
		lines.append("Everything looks good.")

	character.close()
	return "\n".join(lines)


## Builds one report covering every character in the library.
static func report_for_library(library: CharacterLibrary) -> String:
	var parts := PackedStringArray()
	for info in library.available():
		if info.drawn:
			parts.append("%s: drawn in code (%s)" % [info.display_name, info.folder])
		else:
			parts.append(report_for_folder(info.folder))
	return "\n\n------------------------------------------------------------\n\n".join(parts)
