class_name MateSettings
## The saved settings of one mate on the desktop.

## The sizes offered in the menu and on the Settings page (1 = 100%).
const SIZES := [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]

## Which character this mate is: the name of a folder in a characters folder,
## such as [code]"kori"[/code] or [code]"remix"[/code].
var character := ""
## Size multiplier on top of the character's own preferred height (1 = 100%).
var scale := 1.0


## An empty [param character_id] means the default character (set in [BuddyConfig]).
func _init(character_id: String = "", size_scale: float = 1.0) -> void:
	character = character_id if character_id != "" else CharacterLibrary.default_id()
	scale = size_scale


## Turns these settings into a Dictionary that can be saved as JSON.
func to_dict() -> Dictionary:
	return {"character": character, "scale": scale}


## Reads settings saved by [method to_dict]. Anything missing or broken gets its default.
static func from_dict(data: Variant) -> MateSettings:
	var m := MateSettings.new()
	if data is Dictionary:
		var d: Dictionary = data
		if d.get("character") is String and d["character"] != "":
			m.character = d["character"]
		if d.get("scale") is float or d.get("scale") is int:
			m.scale = clampf(float(d["scale"]), 0.25, 4.0)
	return m
