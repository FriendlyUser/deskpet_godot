class_name AiPrompt
## Writes prompts for AI image and animation tools, so anyone can make a buddy's pictures with
## whichever AI they already use. [b]Nothing here calls an AI, sends anything anywhere, or costs
## anything[/b]: it only builds text for the user to copy (Buddy Studio's "AI prompts" tab).
##
## The prompts are written to get pictures the app can use straight away: the exact grid of a
## sprite sheet, the size of each frame, the file name to save it as, feet at the bottom middle
## of every frame, the same size in every frame, and a background the app can remove.
##
## [b]Changing the wording.[/b] The text comes from [constant TEMPLATES]. To change it without
## touching code, put any of the same keys in [code]res://config/ai_prompts.json[/code] (ships with
## the build) or [code]user://ai_prompts.json[/code] (this computer). Words in braces are filled
## in: {name} {description} {personality} {style} {colours} {background} {facing} {frame}
## {columns} {rows} {frames} {sheet_width} {sheet_height} {motion} {file} {animation}.

## The project's prompt wording (optional; overrides [constant TEMPLATES]).
const PROJECT_FILE := "res://config/ai_prompts.json"
## This computer's prompt wording (optional; overrides the project's).
const USER_FILE := "user://ai_prompts.json"
## Where a buddy's brief (the answers in the AI prompts tab) is kept, inside its folder. The
## app ignores folders starting with "_".
const BRIEF_FILE := "_ai/brief.json"

## Art styles offered in Buddy Studio. Anything else can be typed in.
const STYLES := [
	"cute chibi cartoon, clean bold outlines, flat colours with soft cel shading",
	"pixel art, 64x64 sprite look, crisp hard pixel edges, limited palette, no anti-aliasing",
	"soft 3D clay render, rounded shapes, gentle studio lighting",
	"hand-drawn watercolour with ink outlines",
	"anime cel-shaded, expressive face, bright colours",
	"minimal vector mascot, geometric shapes, flat colours, no gradients",
]

## The usual grid for each kind of animation: [columns, rows]. Short animations need fewer frames.
const GRIDS := {
	"idle": [8, 1], "walk": [8, 1], "sit": [4, 1], "sleep": [4, 1],
	"drag": [4, 1], "fall": [4, 1], "dance": [8, 2],
}

## What happens in each standard animation. A dance not listed here gets [code]"dance_other"[/code].
const MOTIONS := {
	"idle": "standing still and relaxed, breathing gently, blinking once in the middle; the last frame leads smoothly back into the first so it loops without a jump",
	"walk": "a complete walking cycle, walking on the spot (the character stays in the middle of its frame and does not travel across it); the last frame leads smoothly back into the first",
	"sit": "sitting on the floor, settled and comfortable, with a small looping movement such as swinging feet or a slow sway",
	"sleep": "curled up asleep on the floor, eyes closed, slow breathing that loops smoothly",
	"drag": "being picked up and held in the air from above, legs dangling, looking surprised",
	"fall": "falling through the air, arms and legs flailing, surprised expression",
	"dance": "dancing energetically to music with a loopable move; the last frame leads smoothly back into the first",
	"dance_other": "performing a dance move called \"{animation}\", full of energy and character; the last frame leads smoothly back into the first",
}

## The wording of every prompt. See the class description for how to change it.
const TEMPLATES := {
	"background_transparent": "a fully transparent background (a PNG with an alpha channel): no floor, no shadow, no scenery",
	"background_green": "a flat, solid pure green (#00FF00) background with no gradient, no floor shadow and no scenery; do not use that green anywhere on the character",
	"rules": "Rules for every frame:\n- Exactly the same character in every frame: same proportions, colours, outfit and size.\n- The whole character is inside its cell, with a small empty margin, and nothing crosses into a neighbouring cell.\n- The character stands on the bottom of its cell: the point between its feet is at the bottom centre of every cell, at the same height in every frame.\n- Side view facing {facing}.\n- No text, letters, numbers, watermarks, borders, grid lines or frame numbers.\n- Background: {background}.",
	"reference": "Character design sheet for a desktop pet called \"{name}\".\n{description}\nPersonality: {personality}.\nArt style: {style}. Main colours: {colours}.\n\nShow the character three times in a row, the same size, standing on the same line: facing {facing} (side view), facing the viewer, and from behind. Full body, centred, nothing cut off.\nNo text, labels or scenery. Background: {background}.\n\nThis picture is the reference for every animation, so keep the design simple, clear and easy to repeat exactly.",
	"sheet": "Sprite sheet for a 2D desktop pet called \"{name}\": {motion}.\n{description}\nPersonality: {personality}.\nArt style: {style}. Main colours: {colours}.\n\nLayout: one image of {sheet_width} x {sheet_height} pixels, divided into an invisible grid {columns} frames across and {rows} down ({frames} frames in all, each {frame} x {frame} pixels). Read the frames left to right, then top to bottom, as one smooth animation.\n\n{rules}\n\nIf you have a reference picture of {name}, match it exactly.\nSave it as: {file}",
	"gif": "Short looping animation of a 2D desktop pet called \"{name}\": {motion}.\n{description}\nArt style: {style}. Main colours: {colours}.\nSide view facing {facing}, full body, centred, standing on the bottom of the frame, the camera completely still. {frames} frames, square {frame} x {frame} pixels. Background: {background}.\nExport as an animated GIF named {gif_file}.",
	"describe": "You are helping someone design a 2D desktop pet: a small animated character that lives on their computer screen. Write one paragraph of 40 to 70 words describing only how it looks, clearly enough for an artist or an image AI to draw it the same way every time: body shape, face, colours, clothes or accessories, and anything distinctive. Keep it simple and cute enough to animate.\n\nName: {name}\nTheir notes: {description}\nPersonality: {personality}\nArt style: {style}\nMain colours: {colours}\n\nReply with the description only: no title, no quotes, no lists.",
	"pack_intro": "Pictures for a desktop pet called \"{name}\". Make each of the images below separately, keeping the character identical in all of them (use the first as the reference for the rest). Save each one under the name given, put them all in one folder, then drop the folder on the app (or into its inbox folder).",
	"pack_heading": "=== {file} ===",
}


## Everything the prompts say about a buddy. Saved inside the buddy's folder (see [constant BRIEF_FILE]).
class Brief:
	var name := "My Buddy"
	var description := "A small round creature with big friendly eyes and stubby arms and legs."
	var personality := "cheerful, curious and a little clumsy"
	var style: String = STYLES[0]
	var colours := "warm orange with a cream belly"
	## "transparent", or "green" for a solid green background the app removes by itself.
	var background := "transparent"
	## Which way the character faces in the pictures ("right" or "left"). Should match
	## "facing" in its character.json.
	var facing := "right"
	## Width and height of one frame, in pixels.
	var frame_size := 256

	## This brief as a Dictionary, in the form it is saved in (_ai/brief.json).
	func to_dict() -> Dictionary:
		return {"name": name, "description": description, "personality": personality, "style": style,
			"colours": colours, "background": background, "facing": facing, "frame_size": frame_size}

	## A brief read back from [method to_dict]'s Dictionary; anything missing keeps its default.
	static func from_dict(d: Dictionary) -> Brief:
		var b := Brief.new()
		for key in ["name", "description", "personality", "style", "colours", "background", "facing"]:
			if d.get(key) is String:
				b.set(key, d[key])
		if d.get("frame_size") is float or d.get("frame_size") is int:
			b.frame_size = clampi(int(d["frame_size"]), 16, 2048)
		if b.background != "green":
			b.background = "transparent"
		if b.facing != "left":
			b.facing = "right"
		return b


## A prompt for a character reference ("model") sheet: make this first, then use it as the
## reference picture for every animation.
static func reference_prompt(brief: Brief) -> String:
	return _fill("reference", brief, {})


## A prompt for one animation as a sprite sheet of [param columns] x [param rows] frames
## (0 = the usual grid for that animation, see [constant GRIDS]).
static func animation_prompt(brief: Brief, key: String, columns: int = 0, rows: int = 0) -> String:
	return _fill("sheet", brief, _animation_values(brief, key, columns, rows))


## The request sent to the user's own AI (with their key, see [AiClient]) to turn their notes
## into a clear description to draw from.
static func description_request(brief: Brief) -> String:
	return _fill("describe", brief, {})


## A prompt for one animation made by an AI video or animation tool, saved as a GIF (which the
## app converts by itself when it is added).
static func gif_prompt(brief: Brief, key: String, columns: int = 0, rows: int = 0) -> String:
	return _fill("gif", brief, _animation_values(brief, key, columns, rows))


## Prompts for a whole buddy: the reference sheet, then every animation in [param keys], each
## under the file name to save it as.
static func pack_prompt(brief: Brief, keys: PackedStringArray) -> String:
	var parts := PackedStringArray([_fill("pack_intro", brief, {})])
	parts.append(_fill("pack_heading", brief, {"file": "reference.png (keep it outside the buddy's folder)"}))
	parts.append(reference_prompt(brief))
	for key in keys:
		var values := _animation_values(brief, key, 0, 0)
		parts.append(_fill("pack_heading", brief, values))
		parts.append(animation_prompt(brief, key))
	return "\n\n".join(parts)


## The usual grid for an animation: [columns, rows].
static func recommended_grid(key: String) -> Array:
	if GRIDS.has(key):
		return GRIDS[key]
	return GRIDS["dance"] if key.begins_with("dance") else [8, 1]


## The file name a sheet should be saved as, which tells the app its grid: "walk_8x1.png".
static func file_name_for(key: String, columns: int, rows: int) -> String:
	return "%s_%dx%d.png" % [key, columns, rows]


## The animations every buddy should have, plus a couple of dances.
static func standard_keys() -> PackedStringArray:
	return PackedStringArray(["idle", "walk", "sit", "sleep", "drag", "fall", "dance", "dance_spin"])


# ---- Briefs ----------------------------------------------------------------------------------

## The brief saved in the buddy's folder [param dir], or a new one named after the buddy.
static func load_brief(dir: String) -> Brief:
	var saved := BuddyConfig.read_json_object(dir.path_join(BRIEF_FILE))
	var brief := Brief.from_dict(saved) if not saved.is_empty() else Brief.new()
	if saved.is_empty() and dir != "":
		brief.name = SpritePackLoader.read_display_name(dir)
		var manifest := BuddyImporter.read_manifest(dir)
		if manifest.get("facing") is String:
			brief.facing = "left" if (manifest["facing"] as String).to_lower() == "left" else "right"
	return brief


## Saves [param brief] in the buddy's folder. Returns "" or what went wrong.
static func save_brief(dir: String, brief: Brief) -> String:
	return BuddyConfig.write_json(dir.path_join(BRIEF_FILE), brief.to_dict())


# ---- Filling in -------------------------------------------------------------------------------

## The wording of every prompt: [constant TEMPLATES], then the project's file, then the user's.
static func templates() -> Dictionary:
	var all := TEMPLATES.duplicate()
	for path in [PROJECT_FILE, USER_FILE]:
		var overrides := BuddyConfig.read_json_object(path)
		for key: Variant in overrides.keys():
			if key is String and overrides[key] is String:
				all[key] = overrides[key]
	return all


static func _animation_values(brief: Brief, key: String, columns: int, rows: int) -> Dictionary:
	var grid := recommended_grid(key)
	var c: int = columns if columns > 0 else grid[0]
	var r: int = rows if rows > 0 else grid[1]
	var motion: String
	if MOTIONS.has(key):
		motion = MOTIONS[key]
	else:
		motion = (MOTIONS["dance_other"] as String).replace("{animation}", SpritePackLoader.pretty_name(key))
	return {
		"animation": SpritePackLoader.pretty_name(key),
		"motion": motion,
		"columns": c,
		"rows": r,
		"frames": c * r,
		"sheet_width": c * brief.frame_size,
		"sheet_height": r * brief.frame_size,
		"file": file_name_for(key, c, r),
		"gif_file": key + ".gif",
	}


static func _fill(template: String, brief: Brief, extra: Dictionary) -> String:
	var words := templates()
	var values := {
		"name": brief.name.strip_edges(),
		"description": brief.description.strip_edges(),
		"personality": brief.personality.strip_edges(),
		"style": brief.style.strip_edges(),
		"colours": brief.colours.strip_edges(),
		"facing": brief.facing,
		"frame": brief.frame_size,
		"background": words["background_green"] if brief.background == "green" else words["background_transparent"],
	}
	values.merge(extra, true)
	# The rules are a template of their own, filled in first so they can use the same words.
	values["rules"] = (words["rules"] as String).format(values)
	return (words.get(template, "") as String).format(values).strip_edges()
