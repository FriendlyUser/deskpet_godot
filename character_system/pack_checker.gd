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
		var hand := ", hand on the rod at (%d, %d)" % [int(clip.grip_x), int(clip.grip_y)] if clip.has_grip() else ""
		lines.append("  %-18s %3d frames, %5.2f s, %dx%d px, feet at (%d, %d)%s%s%s" % [
			label, clip.frame_count(), clip.duration(), clip.frame_size.x, clip.frame_size.y,
			int(clip.anchor_x), int(clip.anchor_y), hand, _hat_of(character, clip), "" if clip.loop else ", plays once"])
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
	# Fishing: each clip it has for it should say where the hand holds the rod, on the picture.
	for fishing_clip: String in [MateBrain.FISH_HOLD_CLIP, MateBrain.FISH_REEL_CLIP]:
		if not character.has_clip(fishing_clip):
			continue
		var frames := character.get_clip(fishing_clip).frames(true)
		if frames == null:
			continue
		if not frames.has_grip():
			tips.append("%s has no \"grip\" (or it is not two numbers): its rod is propped on a stick in front of it, not held. See docs/MAKING_CHARACTERS.md, Fishing." % fishing_clip)
		elif frames.grip_colour.a <= 0.0:
			tips.append("The \"grip\" of %s is not on the picture: no hand is drawn round its rod." % fishing_clip)
		elif not character.faces.has(fishing_clip):
			tips.append("\"faces\" in character.json does not say where the face is in %s: it is taken to be round the mouth, and the rod held up may cross the face. See docs/MAKING_CHARACTERS.md, Fishing." % fishing_clip)
	# Putting away what it holds, to fish: the clips for it go together.
	if character.has_clip(MateBrain.FISH_STOW_CLIP) or character.has_clip(MateBrain.FISH_UNSTOW_CLIP):
		var without := {
			MateBrain.FISH_STOW_CLIP: "it never puts anything away, so fish_unstow is not shown either",
			MateBrain.FISH_UNSTOW_CLIP: "what it put away is back in its hands at once when it stops fishing",
			MateBrain.FISH_WALK_CLIP: "it fetches its catch in its walk clip, with what it put away back in its hands",
			MateBrain.FISH_HOLD_CLIP: "it fishes in its idle clip, with what it put away back in its hands",
		}
		for wanted: String in without.keys():
			if not character.has_clip(wanted):
				tips.append("It has a fish_stow or fish_unstow clip but no %s: %s. See docs/MAKING_CHARACTERS.md, Fishing." % [wanted, without[wanted]])
	elif character.has_clip(MateBrain.FISH_WALK_CLIP):
		tips.append("It has a fish_walk clip but no fish_stow: fish_walk is only shown while it has put something away to fish, so it is never shown (nor is it a dance). See docs/MAKING_CHARACTERS.md, Fishing.")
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


## Where a hat sits in [param clip] of [param character], for its line in the report: where it is
## usually (the middle one of its frames' places), in the frame's pixels, or that the pack says
## where, or that it has none (see [member SpriteCharacter.hats]). Nothing in a build that leaves hats
## out ([method Features.left_out]), which does not look for where one would sit. (Not
## [method Features.in_build]: Buddy Studio writes this report on another thread, where no unlocker
## may be asked.)
static func _hat_of(character: SpriteCharacter, clip: SpriteClip) -> String:
	if Features.left_out("hats"):
		return ""
	var given: Variant = character.hats.get(clip.key)
	if given is bool:
		return ", no hat"
	if given is Vector4:
		return ", hat where character.json says"
	var usual := HatSpots.usual(clip)
	if not usual.is_finite():
		return ", no hat"
	var unit := clip.content_height
	return ", hat at (%d, %d)%s" % [roundi(clip.anchor_x + usual.x * unit), roundi(clip.anchor_y + usual.y * unit),
		" (put right in character.json)" if given != null else ""]


## Builds one report covering every character in the library.
static func report_for_library(library: CharacterLibrary) -> String:
	var parts := PackedStringArray()
	for info in library.available():
		if info.drawn:
			parts.append("%s: drawn in code (%s)" % [info.display_name, info.folder])
		else:
			parts.append(report_for_folder(info.folder))
	return "\n\n------------------------------------------------------------\n\n".join(parts)
