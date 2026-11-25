class_name MateSettings
## The saved settings of one mate on the desktop.

## Which character this mate is: the name of a folder in a characters folder,
## such as [code]"kori"[/code] or [code]"remix"[/code].
var character := CharacterLibrary.DEFAULT_ID
## Size multiplier on top of the character's own preferred height (1 = 100%).
var scale := 1.0


func _init(character_id: String = CharacterLibrary.DEFAULT_ID, size_scale: float = 1.0) -> void:
	character = character_id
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
