class_name AppSettings
## Everything the app remembers between runs. Saved as JSON in
## [code]user://settings.json[/code] (see [Log] for where [code]user://[/code] is).
##
## Each change is written straight away, unless the user has switched [member auto_save] off
## on the Settings page; then changes last until the app quits, or until "Save now" is pressed.
##
## [b]Safe to save.[/b] The file is written whole or not at all ([method UserFiles.write_text]),
## and a file that cannot be read is kept as [code]settings.json.unreadable[/code] before
## anything is saved over it.
##
## [b]Two copies of the app.[/b] Buddy Studio can be started on its own ([code]--studio[/code])
## while the mates are running, and both save this file. So a save first looks at what is on
## disk: a setting the other copy changed, and this one did not, is taken over rather than
## written back to what it was. (See [method save].)

## Where the settings are saved. (Tests point this somewhere else.)
static var file_path := "user://settings.json"

## The on/off settings, by name. They are saved under the same names.
const SWITCHES := ["wander", "auto_dance", "gravity", "effects", "always_on_top", "click_through", "auto_save",
	"ghost", "pause_for_fullscreen", "battery_saver", "auto_actions", "collide", "mingle", "keep_on_floor",
	"hide_from_taskbar"]
## The tempos offered in the menu and on the Settings page, in beats per minute.
const TEMPOS := [80, 100, 120, 140, 160]
## The frame rates offered on the Settings page. 0 means "as fast as the screen refreshes".
## A buddy is on screen all day, so the app draws at most 60 frames a second out of the box:
## on a 144 Hz screen that is less than half the work, and looks the same.
const FRAME_RATES := [30, 60, 0]
## The interface sizes offered on the Settings page (1 = 100%). 0 follows each screen's own scale.
const UI_SCALES := [0.0, 1.0, 1.25, 1.5, 1.75, 2.0]
## The highest the floor can be set, in points above the bottom of the screen's usable area.
const MOST_FLOOR_HEIGHT := 4000.0

## Every mate on the desktop. There is always at least one.
var mates: Array[MateSettings] = [MateSettings.new()]
## Tempo of the music, in beats per minute.
var bpm := 120.0
## The most frames drawn per second (one of [constant FRAME_RATES]; 0 = no limit).
var fps := 60
## Walk about on its own.
var wander := true
## Break into a dance on its own now and then.
var auto_dance := true
## Now and then do one of the character's own actions, such as taking a bow, unasked.
var auto_actions := true
## With more than one mate: they bump into one another. One that is thrown bounces off the others
## and knocks them flying, one that is carried pushes them along, and two in the same place step apart.
var collide := true
## With more than one mate: they seek each other out, and when two meet they say hello and dance
## together for a while.
var mingle := true
## Fall to the floor when dropped in mid-air.
var gravity := true
## The floor: nothing takes a mate below it. A mate carried down past the floor stays on it and is
## slid along it, and one that is thrown, dropped, knocked about, dancing or in the middle of an
## action never has its feet under it. Switched off, a mate can be carried below where it stands,
## and comes back up when it is let go (and [member floor_height] is not used).
var keep_on_floor := true
## How far above the bottom of the screen's usable area (the top of the taskbar or the Dock) the
## floor is, in points (pixels before the screen's scaling). At 0, the usual, the mates stand on
## the taskbar; anything more and they stand that far up the screen, on nothing that can be seen.
## It is never so high that a mate standing on it would not fit on the screen (see [method floor_rise]).
var floor_height := 0.0
## Music notes, sparkles, confetti and the like.
var effects := true
## Stay above other windows.
var always_on_top := true
## Let clicks on the empty space around a mate reach the windows underneath.
var click_through := true
## Let every click through, the mates too ("ghost mode"). Only offered where there is a tray icon,
## which is then the way back.
var ghost := false
## Hide the mates (and stop them) while a full-screen game or video is in front on their screen.
var pause_for_fullscreen := true
## Draw at most 30 frames a second while the computer runs on battery.
var battery_saver := true
## Keep the mates' windows out of the taskbar (and the Alt+Tab list), where the system lets the
## app say so (Windows, and Linux under X11; see [method DesktopInfo.can_hide_from_taskbar]).
var hide_from_taskbar := true
## The language the app is shown in: a code such as "en", "zh_CN" or "ja" (see
## [method Labels.languages]), or "" to follow the computer's (or Steam's) language.
var language := ""
## Break reminders, each buddy its own: character id -> {"on", "minutes", "message", "act"}
## (see [BreakReminders]). A buddy that is not listed reminds no one.
var break_reminders := {}
## How big Buddy Studio, menus and message boxes are (one of [constant UI_SCALES]; 0 = each
## screen's own scale).
var ui_scale := 0.0
## Write every change to disk as it is made. When off, [method save] only remembers that
## something changed ([member unsaved]) until it is called with [code]true[/code].
var auto_save := true
## Dance moves the user switched off. A built-in move is listed by its id ("backflip") and a
## character's own dance by the character and its clip ("kori/dance_meltdown"), so switching
## one off leaves other characters' dances alone. A move that is switched off is left out of
## the Dance move menu, random dances, dancing on its own, the dance party and routines.
var disabled_moves := PackedStringArray()
## False for throwaway runs (tests, [code]--fresh[/code]) that must not overwrite the saved settings.
var persist := true
## True when something changed that has not been written to disk (only with [member auto_save] off).
var unsaved := false

# The file as it was when it was last read or written by this copy of the app (see save).
var _on_disk := {}


## Reads the saved settings, or returns the defaults if there are none or they are broken.
static func load_from_disk() -> AppSettings:
	var s := AppSettings.new()
	if not FileAccess.file_exists(file_path):
		return s
	var data: Variant = _read_file()
	if not data is Dictionary:
		var kept := UserFiles.keep_unreadable(file_path)
		Log.error("Could not read %s, using the default settings%s" % [file_path,
			" (what was in it is kept in %s)" % kept if kept != "" else ""])
		return s
	s.apply(data)
	s._on_disk = data
	return s


## Takes over the settings in [param d] (a Dictionary as [method to_dict] makes, or as read
## from the file). Anything missing or of the wrong kind is left as it is.
func apply(d: Dictionary) -> void:
	if d.get("mates") is Array:
		var list: Array[MateSettings] = []
		for entry in d["mates"]:
			list.append(MateSettings.from_dict(entry))
		if not list.is_empty():
			mates = list
	var saved_bpm: Variant = d.get("bpm")
	if saved_bpm is float or saved_bpm is int:
		bpm = clampf(float(saved_bpm), 40.0, 240.0)
	var saved_scale: Variant = d.get("ui_scale")
	if (saved_scale is float or saved_scale is int) and UI_SCALES.has(float(saved_scale)):
		ui_scale = float(saved_scale)
	var saved_fps: Variant = d.get("fps")
	if (saved_fps is float or saved_fps is int) and FRAME_RATES.has(int(saved_fps)):
		fps = int(saved_fps)
	var saved_floor: Variant = d.get("floor_height")
	if (saved_floor is float or saved_floor is int) and is_finite(float(saved_floor)):
		floor_height = clampf(float(saved_floor), 0.0, MOST_FLOOR_HEIGHT)
	if d.get("language") is String and (d["language"] as String).length() <= 16:
		language = d["language"]
	if d.get("break_reminders") is Dictionary:
		break_reminders = {}
		for id: Variant in (d["break_reminders"] as Dictionary).keys():
			var entry: Variant = BreakReminders.checked(d["break_reminders"][id])
			if id is String and entry != null:
				break_reminders[(id as String).to_lower()] = entry
	for switch: String in SWITCHES:
		if d.get(switch) is bool:
			set(switch, d[switch])
	if d.get("disabled_moves") is Array:
		disabled_moves = PackedStringArray()
		for key in d["disabled_moves"]:
			if key is String and not disabled_moves.has((key as String).to_lower()):
				disabled_moves.append((key as String).to_lower())
	# Something must be left to dance: a file that switches off every built-in move
	# switches none of them off.
	var any_on := false
	for move in Moves.all():
		if move_enabled(move.id):
			any_on = true
	if not any_on:
		for move in Moves.all():
			set_move_enabled(move.id, true)


# The settings file as a Dictionary, or null if it is missing or cannot be read.
static func _read_file() -> Variant:
	if not FileAccess.file_exists(file_path):
		return null
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(file_path))
	return data if data is Dictionary else null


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


## The frame-rate limit to give Godot ([member Engine.max_fps]; 0 = none).
func fps_limit() -> int:
	return fps if FRAME_RATES.has(fps) else 60


## How far the floor is raised on one screen, in that screen's own pixels: [member floor_height]
## at the screen's [param scaling], kept between nothing and what leaves a mate
## [param mate_height] pixels tall (and a little more) below the top of a usable area [param room]
## pixels high. 0 when [member keep_on_floor] is off.
func floor_rise(scaling: float, room: float, mate_height: float) -> float:
	if not keep_on_floor or not is_finite(floor_height) or floor_height <= 0.0:
		return 0.0
	return roundf(clampf(floor_height * scaling, 0.0, maxf(0.0, room - 1.1 * mate_height)))


## Puts the tempo, every switch, the floor, the language, the moves and the break reminders back
## to how a new copy of the app has them. The mates themselves (which characters, how big) are
## kept. Call [method save] afterwards.
func reset_to_defaults() -> void:
	var fresh := AppSettings.new()
	bpm = fresh.bpm
	fps = fresh.fps
	ui_scale = fresh.ui_scale
	floor_height = fresh.floor_height
	language = fresh.language
	for switch: String in SWITCHES:
		set(switch, fresh.get(switch))
	disabled_moves = PackedStringArray()
	break_reminders = {}


## These settings as a Dictionary, in the form they are saved in.
func to_dict() -> Dictionary:
	var mate_list: Array = []
	for m in mates:
		mate_list.append(m.to_dict())
	var data := {"mates": mate_list, "bpm": bpm, "fps": fps, "ui_scale": ui_scale, "floor_height": floor_height,
		"language": language}
	for switch: String in SWITCHES:
		data[switch] = get(switch)
	data["disabled_moves"] = Array(disabled_moves)
	data["break_reminders"] = break_reminders.duplicate(true)
	return data


## Writes the settings to disk. Nothing is written when [member persist] is off, or when
## [member auto_save] is off and [param now] is not true (the change is then only noted in
## [member unsaved]). Returns "" or what went wrong.
func save(now: bool = false) -> String:
	if not persist:
		return ""
	if not auto_save and not now:
		unsaved = true
		return ""
	# What this copy has now, in the form it has on disk (numbers and lists as JSON reads them).
	var mine: Dictionary = JSON.parse_string(JSON.stringify(to_dict()))
	var theirs: Variant = _read_file()
	if theirs is Dictionary and theirs != _on_disk:
		# Another copy of the app saved since this one last looked. Whatever it changed that
		# this copy did not is taken over; what this copy changed wins.
		var changed_here := false
		for key: String in mine.keys():
			if theirs.has(key) and mine[key] == _on_disk.get(key) and theirs[key] != mine[key]:
				mine[key] = theirs[key]
				changed_here = true
		if changed_here:
			apply(mine)
			mine = JSON.parse_string(JSON.stringify(to_dict()))
	var problem := UserFiles.write_text(file_path, JSON.stringify(mine, "\t", false))
	if problem != "":
		Log.error(problem)
		return problem
	_on_disk = mine
	unsaved = false
	return ""
