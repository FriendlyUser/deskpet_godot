class_name AppSettings
## Everything the app remembers between runs. Saved as JSON in
## [code]user://settings.json[/code] (see [Log] for where [code]user://[/code] is).

const FILE_PATH := "user://settings.json"

## Every mate on the desktop. There is always at least one.
var mates: Array[MateSettings] = [MateSettings.new()]
## Tempo of the music, in beats per minute.
var bpm := 120.0
## Walk about on its own.
var wander := true
## Break into a dance on its own now and then.
var auto_dance := true
## Fall to the floor when dropped in mid-air.
var gravity := true
## Music notes, sparkles, confetti and the like.
var effects := true
## Stay above other windows.
var always_on_top := true
## Let clicks on the empty space around a mate reach the windows underneath.
var click_through := true
## Dance moves the user switched off. A built-in move is listed by its id ("backflip") and a
## character's own dance by the character and its clip ("kori/dance_meltdown"), so switching
## one off leaves other characters' dances alone. A move that is switched off is left out of
## the Dance move menu, random dances, dancing on its own, the dance party and routines.
var disabled_moves := PackedStringArray()
## False for throwaway runs (tests, [code]--fresh[/code]) that must not overwrite the saved settings.
var persist := true


## Reads the saved settings, or returns the defaults if there are none or they are broken.
static func load_from_disk() -> AppSettings:
	var s := AppSettings.new()
	if not FileAccess.file_exists(FILE_PATH):
		return s
	var text := FileAccess.get_file_as_string(FILE_PATH)
	var data: Variant = JSON.parse_string(text)
	if not data is Dictionary:
		Log.error("Could not read %s, using the default settings" % FILE_PATH)
		return s
	var d: Dictionary = data
	if d.get("mates") is Array:
		var list: Array[MateSettings] = []
		for entry in d["mates"]:
			list.append(MateSettings.from_dict(entry))
		if not list.is_empty():
			s.mates = list
	var saved_bpm: Variant = d.get("bpm")
	if saved_bpm is float or saved_bpm is int:
		s.bpm = clampf(float(saved_bpm), 40.0, 240.0)
	s.wander = _read_bool(d, "wander", s.wander)
	s.auto_dance = _read_bool(d, "auto_dance", s.auto_dance)
	s.gravity = _read_bool(d, "gravity", s.gravity)
	s.effects = _read_bool(d, "effects", s.effects)
	s.always_on_top = _read_bool(d, "always_on_top", s.always_on_top)
	s.click_through = _read_bool(d, "click_through", s.click_through)
	if d.get("disabled_moves") is Array:
		for key in d["disabled_moves"]:
			if key is String and not s.disabled_moves.has((key as String).to_lower()):
				s.disabled_moves.append((key as String).to_lower())
	# Something must be left to dance: a file that switches off every built-in move
	# switches none of them off.
	var any_on := false
	for move in Moves.all():
		if s.move_enabled(move.id):
			any_on = true
	if not any_on:
		for move in Moves.all():
			s.set_move_enabled(move.id, true)
	return s


## True unless the move with this settings key (see [member disabled_moves]) was switched off.
func move_enabled(key: String) -> bool:
	return not disabled_moves.has(key.to_lower())


## Switches a move on or off. Call [method save] afterwards to remember it.
func set_move_enabled(key: String, on: bool) -> void:
	var lower := key.to_lower()
	while disabled_moves.has(lower):
		disabled_moves.remove_at(disabled_moves.find(lower))
	if not on:
		disabled_moves.append(lower)


## The built-in moves still switched on. The menu never lets the last of them go, but should
## the settings file switch every one off, they all count as on: there is always something
## to dance.
func built_in_moves() -> Array[DanceMove]:
	var on: Array[DanceMove] = []
	for move in Moves.all():
		if move_enabled(move.id):
			on.append(move)
	return on if not on.is_empty() else Moves.all()


## [param d][[param key]] if it is a true/false value, otherwise [param fallback].
static func _read_bool(d: Dictionary, key: String, fallback: bool) -> bool:
	var value: Variant = d.get(key)
	if value is bool:
		return value
	return fallback


## Writes the settings to disk (unless [member persist] is off).
func save() -> void:
	if not persist:
		return
	var mate_list: Array = []
	for m in mates:
		mate_list.append(m.to_dict())
	var data := {
		"mates": mate_list,
		"bpm": bpm,
		"wander": wander,
		"auto_dance": auto_dance,
		"gravity": gravity,
		"effects": effects,
		"always_on_top": always_on_top,
		"click_through": click_through,
		"disabled_moves": Array(disabled_moves),
	}
	var file := FileAccess.open(FILE_PATH, FileAccess.WRITE)
	if file == null:
		Log.error("Could not save the settings to %s (error %d)" % [FILE_PATH, FileAccess.get_open_error()])
		return
	file.store_string(JSON.stringify(data, "\t"))
	file.close()
