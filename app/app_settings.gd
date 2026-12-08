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
## written back to what it was. (See [method save].) The app also looks every couple of seconds
## ([method take_over_saved]), so a switch flipped in one copy reaches the other straight away.
##
## [b]Who is told.[/b] [signal changed] is emitted after every change (each change is followed
## by [method save]) and when another copy's changes were taken over: the app passes them on to
## the clock and the windows, and an open Settings page shows them.

## Something in these settings changed: [method save] was called (as it is after every change),
## or changes another copy of the app saved were taken over.
signal changed

## Where the settings are saved. (Tests point this somewhere else.)
static var file_path := "user://settings.json"

## The on/off settings, by name. They are saved under the same names.
const SWITCHES := ["wander", "auto_dance", "gravity", "effects", "always_on_top", "click_through", "auto_save",
	"pause_for_fullscreen", "battery_saver", "collide", "auto_actions", "mingle", "keep_on_floor",
	"hide_from_taskbar", "petting", "feeding", "moods", "hide_and_seek", "hide_and_seek_mates", "racing", "fishing",
	"stick", "bed", "trampoline", "perching", "reminders", "sounds", "background_mate"]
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
## Pet a mate by stroking it with the pointer, or with Pet in its menu. Only while the build has
## petting too: ask [method Features.on], not this (the same for the next two).
var petting := true
## Give a mate treats, from its menu or with a middle-click.
var feeding := true
## A mate is full up for a while after a few treats, and dizzy after too many pokes in a row.
var moods := true
## Hide and seek against the player, from a mate's menu ([HideAndSeek]). Only while the build has
## it too: ask [method HideAndSeek.switched_on], not this (the same for the next one).
var hide_and_seek := true
## Hide and seek for two mates together.
var hide_and_seek_mates := true
## The mates' race ([RaceView]).
var racing := true
## Fishing, from a mate's menu ([Fishing]). Only while the build has it too: ask
## [method Fishing.switched_on], not this.
var fishing := true
## The toys in a mate's menu ([method MateBrain.poke_with_stick], [method MateBrain.go_to_bed] and
## [method MateBrain.bounce]). Only while the build has them too: ask [method Features.on], not these.
var stick := true
var bed := true
var trampoline := true
## The mates perch on other programs' windows ([Perches]): they climb up onto them now and then, and
## land on them when dropped. Only where the build has it and the windows can be seen: ask
## [method Features.on] and [method Perches.supported], not this.
var perching := true
## Mates on the same screen bump into each other, instead of walking through one another (see
## [MateCrowd]).
var collide := true
## Stay above other windows.
var always_on_top := true
## Let clicks on the empty space around a mate reach the windows underneath.
var click_through := true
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
## Reminders: a mate holds up a note when one of the user's own reminders is due, or an event
## of a calendar they added ([Reminders]; what there is to be reminded of is kept apart, in the
## [ReminderBook]). Off, nothing is said until it is on again. Only while the build has
## reminders too: ask [method Features.on], not this.
var reminders := true
## On Android, keep a mate floating over the user's other apps while this one is in the
## background ([AndroidBackground]), and let the phone ring for reminders meanwhile. Nothing
## happens on a computer, the web or an iPhone, where there is no Android code to run it.
var background_mate := false
## Sounds: a reminder, a timer that rings and a buddy calling a break each play a short sound
## ([Sounds]). Off, they are silent. Only while the build has sounds too, and this computer can
## play one: ask [method Sounds.is_on], not this.
var sounds := true
## How loud the sounds are, in percent: 0 (silent) to 100 (as the sound file is).
var sound_volume := Sounds.DEFAULT_VOLUME
## The usual sound of a reminder, of a timer that rings, and of a buddy calling a break: one of
## the sounds that come with the app, [constant Sounds.NONE], or one of the user's own (see
## [method Sounds.is_choice]). A reminder or a calendar can be given a sound of its own instead
## ([ReminderBook]).
var reminder_sound: String = Sounds.DEFAULTS["reminder"]
var timer_sound: String = Sounds.DEFAULTS["timer"]
var break_sound: String = Sounds.DEFAULTS["break"]
## The folder the user's own sounds are read from, as a whole path, or "" for the usual one
## beside the settings ([member Sounds.folder]). Chosen on the Settings page. A folder that is
## not there is not used: see [method Sounds.folder_in_use].
var sounds_folder := ""
## Break reminders, each buddy its own: character id -> {"on", "minutes", "message", "act"}
## (see [BreakReminders]). A buddy that is not listed reminds no one.
var break_reminders := {}
## A focus session ([Timers]): how long each stretch of focus lasts, and each break after one, in
## minutes (one of [constant Timers.FOCUS_MINUTES], and of [constant Timers.BREAK_MINUTES]).
var focus_minutes := Timers.DEFAULT_FOCUS
var focus_break_minutes := Timers.DEFAULT_BREAK
## How many stretches of focus ran to the end on the day [member focused_day] (a date as
## "2026-12-01", or "" for none yet): kept so that a restart keeps the day's count (see
## [method Timers.focused_today]).
var focused_count := 0
var focused_day := ""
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
## True in the copy of the app that shows the mates. Its list of mates (which characters, how
## big) is then its own: another copy's save never replaces it, because each mate on the
## desktop holds on to its own entry in it. (Buddy Studio on its own shows no mates, so it
## does take over the mates' changes, and does not write old ones back.)
var shows_mates := false

# These settings, in their saved form, as they were when this copy last read or wrote the
# file: a setting that still has that value has not been changed here since (see save).
var _base := {}
# The file's text when this copy last read or wrote it ("" when there was none).
var _file_text := ""


## Reads the saved settings, or returns the defaults if there are none or they are broken.
static func load_from_disk() -> AppSettings:
	var s := AppSettings.new()
	# (With no file yet, this copy starts from the defaults: a setting another copy changes
	# before this one first saves is still taken over.)
	s._base = s._saved_form()
	if not FileAccess.file_exists(file_path):
		return s
	s._file_text = _read_text()
	var data: Variant = JSON.parse_string(s._file_text)
	if not data is Dictionary:
		var kept := UserFiles.keep_unreadable(file_path)
		Log.error("Could not read %s, using the default settings%s" % [file_path,
			" (what was in it is kept in %s)" % kept if kept != "" else ""])
		return s
	s.apply(data)
	s._base = s._saved_form()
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
	var focus: Variant = d.get("focus_minutes")
	if (focus is int or focus is float) and Timers.FOCUS_MINUTES.has(int(focus)):
		focus_minutes = int(focus)
	var rest: Variant = d.get("focus_break_minutes")
	if (rest is int or rest is float) and Timers.BREAK_MINUTES.has(int(rest)):
		focus_break_minutes = int(rest)
	var saved_volume: Variant = d.get("sound_volume")
	if (saved_volume is int or saved_volume is float) and is_finite(float(saved_volume)):
		sound_volume = clampi(roundi(float(saved_volume)), 0, 100)
	for kind: String in Sounds.KINDS:
		# (The usual sound is a sound, or none: it cannot itself be "the usual sound".)
		var saved_sound: Variant = d.get("%s_sound" % kind)
		if Sounds.is_choice(saved_sound) and saved_sound != Sounds.USUAL:
			set("%s_sound" % kind, saved_sound)
	var saved_folder: Variant = d.get("sounds_folder")
	if saved_folder is String:
		# (A path that cannot be one, such as a folder's bare name, is the usual folder.)
		sounds_folder = Sounds.checked_folder(saved_folder)
	var focused: Variant = d.get("focused_count")
	if (focused is int or focused is float) and is_finite(float(focused)):
		focused_count = int(clampf(float(focused), 0.0, 1440.0))  # (at most one a minute)
	if d.get("focused_day") is String and (d["focused_day"] as String).length() <= 10:
		focused_day = d["focused_day"]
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


# The settings file's text, or "" if there is none.
static func _read_text() -> String:
	return FileAccess.get_file_as_string(file_path) if FileAccess.file_exists(file_path) else ""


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


## Puts the tempo, every switch, the floor, the language, the moves, the break reminders, the
## lengths of a focus session, and the volume, the usual sounds and the folder the user's own
## sounds are read from back to how a new copy of the app has them. The mates themselves
## (which characters, how big) are kept, and so is the day's count of stretches of focus. Call
## [method save] afterwards.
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
	focus_minutes = fresh.focus_minutes
	focus_break_minutes = fresh.focus_break_minutes
	sound_volume = fresh.sound_volume
	for kind: String in Sounds.KINDS:
		set("%s_sound" % kind, fresh.get("%s_sound" % kind))
	sounds_folder = fresh.sounds_folder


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
	data["focus_minutes"] = focus_minutes
	data["focus_break_minutes"] = focus_break_minutes
	data["focused_count"] = focused_count
	data["focused_day"] = focused_day
	data["sound_volume"] = sound_volume
	for kind: String in Sounds.KINDS:
		data["%s_sound" % kind] = get("%s_sound" % kind)
	data["sounds_folder"] = sounds_folder
	return data


# These settings in the form they have once written and read back (numbers and lists as JSON
# reads them), so they can be compared with what is in the file.
func _saved_form() -> Dictionary:
	return JSON.parse_string(JSON.stringify(to_dict()))


## Writes the settings to disk, and emits [signal changed]. Nothing is written when
## [member persist] is off, or when [member auto_save] is off and [param now] is not true (the
## change is then only noted in [member unsaved]). Returns "" or what went wrong.
func save(now: bool = false) -> String:
	var problem := _write(now)
	changed.emit()
	return problem


# The writing half of save(): returns "" or what went wrong.
func _write(now: bool) -> String:
	if not persist:
		return ""
	if not auto_save and not now:
		unsaved = true
		return ""
	# Whatever another copy of the app saved since this one last looked, and this one has not
	# changed, is taken over first; what this copy changed wins.
	_take_over(_read_text())
	var mine := _saved_form()
	var text := JSON.stringify(mine, "\t", false)
	var problem := UserFiles.write_text(file_path, text)
	if problem != "":
		Log.error(problem)
		return problem
	_base = mine
	_file_text = text
	unsaved = false
	return ""


## Takes over what another copy of the app saved since this one last read or wrote the file,
## leaving alone what this copy changed since. The app calls it every couple of seconds.
## Emits [signal changed] if anything here changed.
func take_over_saved() -> void:
	if persist and _take_over(_read_text()):
		changed.emit()


# Takes over the settings in [param text] (the file as it is now) that differ from this copy's
# and that this copy has not changed since it last read or wrote the file. Only those are
# applied, so everything else (the mates' own entries above all) stays as it is. Returns true
# if any setting here changed.
func _take_over(text: String) -> bool:
	if text == _file_text:
		return false
	_file_text = text
	var theirs: Variant = JSON.parse_string(text) if text != "" else null
	if not theirs is Dictionary:
		if text != "":
			# Broken while the app runs (edited by hand, say): the next save writes over it, so
			# what is in it is kept first, as it is when the app starts.
			var kept := UserFiles.keep_unreadable(file_path)
			Log.error("Could not read %s, so nothing in it was taken over%s" % [file_path,
				" (what was in it is kept in %s)" % kept if kept != "" else ""])
		return false
	var before := _saved_form()
	var taken := {}
	for key: String in before.keys():
		if key == "mates" and shows_mates:
			continue
		# (A value of the wrong kind, such as "wander": "no" typed into the file by hand, is
		# passed on too: apply() leaves it out, and the rest of the change is still taken over.)
		if theirs.has(key) and same_value(before[key], _base.get(key)) and not same_value(theirs[key], before[key]):
			taken[key] = theirs[key]
	if taken.is_empty():
		return false
	apply(taken)
	var after := _saved_form()
	for key: String in taken.keys():
		_base[key] = after[key]
	return not same_value(after, before)


## True when [param a] and [param b] are the same setting value: the same kind of value, and
## equal (any two numbers count as one kind). Safe for values read from a file edited by hand,
## where GDScript's own [code]==[/code] would stop with an error for, say, "no" and true.
static func same_value(a: Variant, b: Variant) -> bool:
	var numbers := (a is int or a is float) and (b is int or b is float)
	return (numbers or typeof(a) == typeof(b)) and a == b
