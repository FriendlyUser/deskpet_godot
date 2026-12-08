class_name Sounds
extends Node
## SOUNDS: the short sound the app plays when a reminder comes up, a timer rings or a buddy calls
## a break.
##
## [b]Which sound.[/b] Four come with the app ([constant BUILT_IN]): a chime, an alarm clock,
## someone eating (for a meal) and a lullaby (for bedtime). The user can add their own: WAV, Ogg
## Vorbis and MP3 files kept in a folder ([method add_file], or dropped into the folder by
## hand). Wherever a sound is chosen, the choice is kept as one word ([method is_choice]):
## [br]- [constant USUAL] (""): the usual sound for that kind of thing, chosen on the Settings
##   page ([member AppSettings.reminder_sound], [member AppSettings.timer_sound],
##   [member AppSettings.break_sound]);
## [br]- [constant NONE]: no sound;
## [br]- the id of one that comes with the app ("chime");
## [br]- [constant OWN] and a file's name ("file:Gong.ogg") for one of the user's own.
## A sound of the user's own whose file has gone is played as the usual one, and failing that as
## the one the app starts with ([constant DEFAULTS]).
##
## [b]Which folder.[/b] The user's own sounds are in [member folder], beside the settings, unless
## they chose a folder of their own on the Settings page ([member chosen], kept as
## [member AppSettings.sounds_folder]): then they are read from that one instead
## ([method folder_in_use]), the files at its top only, the same kinds of file and the same
## limits. The files in a folder the user chose are theirs: the app never deletes one
## ([method remove_file]) and never writes over one ([method add_file]). A chosen folder that
## is not there (a drive that is unplugged, a folder that was moved) is not used: the usual one
## is, until it is back ([method chosen_gone]). A reminder set to play a file that is not in the
## folder in use plays the usual sound, as for any file that has gone.
##
## [b]When.[/b] [method play] plays only while sounds are switched on ([member AppSettings.sounds],
## and the build has them: see [Features]) and the volume is above nothing
## ([member AppSettings.sound_volume]). [method try_out] is the "Play" button beside a choice: it
## plays whatever the switch says, so that a sound can be heard before it is switched on. One sound
## plays at a time: a new one takes the place of one still playing, and [method stop] ends it (as
## when the note it rang for is answered). A sound longer than
## [constant SoundHelper.MOST_SECONDS] is cut off there.
##
## [b]How.[/b] The app runs with Godot's "Dummy" audio driver (see [SoundHelper] for why), so on a
## computer a sound is played by a second copy of the app that is started for that one sound and
## quits when it is over ([method helper_command]). Where the app has a real audio driver (a
## phone; or a computer on which it was started with one), it plays the sound itself. Where it
## can do neither (a web page), there are no sounds, and nothing offers any ([method can_play]).

## The sounds that come with the app: [code]res://sounds/<id>.wav[/code].
const BUILT_IN := ["chime", "alarm", "eating", "sleeping"]
## The three kinds of thing that play a sound, each with a usual sound of its own in [AppSettings]
## ("<kind>_sound"), and the sound each has in a new copy of the app.
const KINDS := ["reminder", "timer", "break"]
const DEFAULTS := {"reminder": "chime", "timer": "alarm", "break": "chime"}
## The features ([Features]) each kind belongs to: a build that leaves them all out never plays
## it. (A break is called by a buddy's break reminder, and by a focus session, which is a timer.)
const FEATURES := {"reminder": ["reminders"], "timer": ["timers"], "break": ["break_reminders", "timers"]}
## The choices that are not a sound: the usual one for that kind of thing, and none at all.
const USUAL := ""
const NONE := "none"
## What the choice of one of the user's own sounds starts with: the file's name follows.
const OWN := "file:"
## The kinds of sound file that can be added (by their extension).
const FILE_KINDS := ["wav", "ogg", "mp3"]
## The biggest sound file that can be added, in bytes, the most of them that are listed, and the
## longest a choice can be, in characters.
const MOST_FILE_BYTES := 10 * 1024 * 1024
const MOST_OWN := 50
const MOST_CHOICE := 140
## The longest path a folder of the user's choice can have, in characters.
const MOST_FOLDER := 1000
## The volumes offered on the Settings page, in percent, and what a new copy of the app has.
const VOLUMES := [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
const DEFAULT_VOLUME := 70
## The audio driver the copy that plays a sound is started with, by [method OS.get_name]. (Should
## the system not have it, Godot goes on to the next one it knows by itself.)
const DRIVERS := {"Windows": "WASAPI", "macOS": "CoreAudio", "Linux": "PulseAudio", "FreeBSD": "PulseAudio",
	"NetBSD": "PulseAudio", "OpenBSD": "PulseAudio", "BSD": "PulseAudio"}

## Where the user's own sounds are kept unless they chose another folder: the usual folder,
## beside the settings. (Tests point this somewhere else.)
static var folder := "user://sounds"
## The folder the user chose for their own sounds, or "" for the usual one ([member folder]).
## The app keeps this in step with [member AppSettings.sounds_folder].
static var chosen := ""
## For tests: everything goes on as if sounds were played, but none is, and no copy of the app
## is started. (The same holds, whatever this says, in a copy of the app run without a screen:
## nobody is there to hear it. See [method heard].)
static var silent := false

## The app's settings: the switch, the volume and the usual sounds.
var settings: AppSettings
## For tests: called with (path, volume) instead of playing anything. (The path is as
## [method path_of] gives it; the volume from 0 to 1.)
var player := Callable()
## What was last played, for tests and the log: {"choice", "path", "volume", "kind"}; empty
## before the first. And how many sounds were started in all.
var last := {}
var played := 0

var _stream_player: AudioStreamPlayer
var _cut_off: Timer
var _helper := -1  # the process id of the copy that is playing a sound, or -1
var _gone := PackedInt32Array()  # copies that were stopped, until the system has let go of them
var _reaper: Timer
var _serial := 0
var _playing := 0  # the number play() gave for the sound that is playing; 0 when none is


func _exit_tree() -> void:
	stop()


# ---- Which sounds there are ---------------------------------------------------------------------

## True where a sound can be played at all: the app has a real audio driver, or can start a copy
## of itself that has ([method helper_command]).
static func can_play() -> bool:
	return plays_itself() or DRIVERS.has(OS.get_name())


## False where a sound that is "played" is not really: [member silent] says so, or the app runs
## without a screen (the tests, a tool).
static func heard() -> bool:
	return not silent and DisplayServer.get_name() != "headless"


## True where the app plays a sound itself, having a real audio driver (see the top of this file).
static func plays_itself() -> bool:
	return AudioServer.get_driver_name() != "Dummy"


## The kinds of thing ([constant KINDS]) this build has, and so can play a sound for.
static func kinds_in_build() -> PackedStringArray:
	var out := PackedStringArray()
	for kind: String in KINDS:
		if (FEATURES[kind] as Array).any(func(feature: String) -> bool: return Features.in_build(feature)):
			out.append(kind)
	return out


## True where sounds are offered at all (their switch, their card on the Settings page, the
## sound of a reminder): the build has them and something that plays one, and this computer can
## play a sound. (Whether they are switched on is another matter: see [method is_on].)
static func offered() -> bool:
	return Features.in_build("sounds") and can_play() and not kinds_in_build().is_empty()


## [param value] as a folder of the user's choice: a whole path ("/home/me/Sounds",
## "C:/Users/me/Sounds") of at most [constant MOST_FOLDER] characters, or "" (the usual folder)
## for anything else. The folder need not be there: it may come back.
static func checked_folder(value: Variant) -> String:
	if not value is String:
		return ""
	var path := (value as String).strip_edges()
	if path == "" or path.length() > MOST_FOLDER or not path.is_absolute_path():
		return ""
	for at in range(path.length()):
		if path.unicode_at(at) < 32:
			return ""
	return path


## True while the user's own sounds are read from a folder they chose ([member chosen]), which
## is there.
static func in_chosen_folder() -> bool:
	return chosen != "" and DirAccess.dir_exists_absolute(chosen)


## True if the user chose a folder that is not there (any more): the usual folder is used until
## it is back.
static func chosen_gone() -> bool:
	return chosen != "" and not DirAccess.dir_exists_absolute(chosen)


## The folder the user's own sounds are read from: the one they chose while it is there, the
## usual one otherwise.
static func folder_in_use() -> String:
	return chosen if in_chosen_folder() else folder


## The names of the user's own sound files (those at the top of [method folder_in_use]), in
## alphabetical order (at most [constant MOST_OWN]). Reads the folder each time it is asked.
static func own_files() -> PackedStringArray:
	var out := PackedStringArray()
	var access := DirAccess.open(folder_in_use())
	if access == null:
		return out
	for file in access.get_files():
		if FILE_KINDS.has(file.get_extension().to_lower()) and is_choice(OWN + file):
			out.append(file)
	var sorted := Array(out)
	sorted.sort_custom(func(a: String, b: String) -> bool: return a.naturalnocasecmp_to(b) < 0)
	return PackedStringArray(sorted.slice(0, MOST_OWN))


## True for what can be kept as the choice of a sound: [constant USUAL], [constant NONE], one of
## [constant BUILT_IN], or [constant OWN] and the plain name of a sound file (no folders in it).
## The file need not be there: it may come back.
static func is_choice(value: Variant) -> bool:
	if not value is String or (value as String).length() > MOST_CHOICE:
		return false
	var choice := value as String
	if choice == USUAL or choice == NONE or BUILT_IN.has(choice):
		return true
	if not choice.begins_with(OWN):
		return false
	var file := choice.substr(OWN.length())
	return file != "" and file == file.get_file() and file.validate_filename() == file and not file.begins_with(".") \
			and FILE_KINDS.has(file.get_extension().to_lower()) and file.get_basename() != ""


## [param value] as a choice of sound: itself if it is one, [constant USUAL] for anything else.
static func checked(value: Variant) -> String:
	return (value as String) if is_choice(value) else USUAL


## The name of a choice of sound, as the lists show it: "Chime", "No sound", the name of the
## user's own file without its ending (with a word of warning if the file has gone), or, for
## [constant USUAL], "The usual sound (Chime)" with [param usual] the choice it stands for.
static func shown_name(choice: String, usual: String = "") -> String:
	if choice == USUAL:
		return Labels.text("sound.usual", {"name": shown_name(usual if usual != USUAL else DEFAULTS["reminder"])})
	if choice == NONE or BUILT_IN.has(choice):
		return Labels.text("sound.%s" % choice)
	var file := choice.substr(OWN.length())
	return file.get_basename() if path_of(choice) != "" else Labels.text("sound.missing", {"name": file.get_basename()})


## The choices a list of sounds offers, as [code][choice, name][/code] pairs: the usual sound
## (only when [param usual], the choice it stands for, is given: a list that chooses the usual
## sound itself has none), no sound, the sounds that come with the app, the user's own, and then
## [param chosen] if it is none of those (a file that has gone).
static func choices(chosen: String = NONE, usual: String = "") -> Array:
	var out: Array = []
	if usual != "":
		out.append([USUAL, shown_name(USUAL, usual)])
	out.append([NONE, shown_name(NONE)])
	for id: String in BUILT_IN:
		out.append([id, shown_name(id)])
	for file in own_files():
		out.append([OWN + file, shown_name(OWN + file)])
	if is_choice(chosen) and not out.any(func(entry: Array) -> bool: return entry[0] == chosen):
		out.append([chosen, shown_name(chosen)])
	return out


## Where the sound of a choice is: a [code]res://[/code] path for one that comes with the app, the
## file's own path for one of the user's that is there, and "" for anything else (no sound, the
## usual sound, a file that has gone).
static func path_of(choice: String) -> String:
	if BUILT_IN.has(choice):
		return "res://sounds/%s.wav" % choice
	if choice.begins_with(OWN) and is_choice(choice):
		var path := folder_in_use().path_join(choice.substr(OWN.length()))
		return path if FileAccess.file_exists(path) else ""
	return ""


# ---- The user's own sounds ----------------------------------------------------------------------

## Copies the sound file at [param path] into the folder in use ([method folder_in_use]), so
## that it can be chosen. Returns {"problem", "choice"}: "problem" is "" or one of "kind" (not a
## WAV, Ogg or MP3 file), "too_big", "unreadable" (it cannot be read as a sound), "too_many",
## "exists", "not_saved"; "choice" is what to keep to choose it ("file:Gong.ogg"). In the usual
## folder a file of the same name is replaced. In a folder the user chose it never is: if a
## different file of that name is there, that one is left as it is and the problem is "exists"
## (the same file, such as one added from that very folder, is fine, and nothing is written).
## [param called] is the file's name where its path does not say (a phone's file picker hands
## back an address with only a number in it: see [method Platform.content_name]).
static func add_file(path: String, called: String = "") -> Dictionary:
	var failed := {"problem": "", "choice": ""}
	var from := called.get_file() if called != "" else path.get_file()
	var kind := from.get_extension().to_lower()
	var name := "%s.%s" % [from.get_basename().validate_filename().strip_edges().lstrip("."), kind]
	if not FILE_KINDS.has(kind) or not is_choice(OWN + name):
		failed["problem"] = "kind"
		return failed
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		failed["problem"] = "unreadable"
		return failed
	var size := file.get_length()
	var bytes := file.get_buffer(mini(size, MOST_FILE_BYTES + 1))
	file.close()
	if size > MOST_FILE_BYTES:
		failed["problem"] = "too_big"
		return failed
	var stream := SoundHelper.stream_from(bytes, kind)
	if stream == null or stream.get_length() <= 0.0:
		failed["problem"] = "unreadable"
		return failed
	var known := own_files()
	if not known.has(name) and known.size() >= MOST_OWN:
		failed["problem"] = "too_many"
		return failed
	var into := folder_in_use()
	if in_chosen_folder() and FileAccess.file_exists(into.path_join(name)):
		if not _holds(into.path_join(name), bytes):
			failed["problem"] = "exists"
			return failed
		return {"problem": "", "choice": OWN + name}
	DirAccess.make_dir_recursive_absolute(into)
	var saved := FileAccess.open(into.path_join(name), FileAccess.WRITE)
	if saved == null:
		failed["problem"] = "not_saved"
		return failed
	saved.store_buffer(bytes)
	saved.close()
	return {"problem": "", "choice": OWN + name}


# True if the file at [param path] holds exactly [param bytes].
static func _holds(path: String, bytes: PackedByteArray) -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() != bytes.size():
		return false
	return file.get_buffer(bytes.size()) == bytes


## Deletes one of the user's own sounds (by its file's name) from the usual folder. Returns
## false if it was not there, and always in a folder the user chose: the files there are theirs,
## and the app deletes none of them. What was set to play it plays the usual sound from then on.
static func remove_file(name: String) -> bool:
	if in_chosen_folder() or not is_choice(OWN + name) or not FileAccess.file_exists(folder.path_join(name)):
		return false
	return DirAccess.remove_absolute(folder.path_join(name)) == OK


# ---- Playing ------------------------------------------------------------------------------------

## True while sounds are switched on and can be heard: the build has them, the player has not
## switched them off, the volume is above nothing, and this computer can play one.
func is_on() -> bool:
	return settings != null and Features.on("sounds", settings) and settings.sound_volume > 0 and (can_play() or player.is_valid())


## The sound that is played for [param choice], for a thing of the kind [param kind] (one of
## [constant KINDS]): the choice itself, the usual sound of that kind for [constant USUAL] or for
## a file that has gone, and the app's own for that kind if the usual one has gone too. Either
## one of [constant BUILT_IN], [constant OWN] and a file that is there, or [constant NONE].
func resolve(choice: String, kind: String = "reminder") -> String:
	if not KINDS.has(kind):
		kind = "reminder"
	if choice == NONE:
		return NONE
	if path_of(choice) != "":
		return choice
	var usual := usual_of(kind)
	if usual == NONE or path_of(usual) != "":
		return usual
	return DEFAULTS[kind]


## The usual sound for things of the kind [param kind], as the Settings page has it.
func usual_of(kind: String) -> String:
	var chosen: Variant = settings.get("%s_sound" % kind) if settings != null and KINDS.has(kind) else null
	return (chosen as String) if is_choice(chosen) and chosen != USUAL else str(DEFAULTS.get(kind, DEFAULTS["reminder"]))


## Plays the sound of [param choice] for a thing of the kind [param kind], if sounds are on
## ([method is_on]). Returns a number for [method stop] to end this very sound, or 0 if nothing
## was played.
func play(choice: String, kind: String = "reminder") -> int:
	return _start(choice, kind) if is_on() else 0


## The "Play" button beside a choice: plays it whether sounds are switched on or not, at the
## volume set (at the usual volume, while the volume is at nothing). Returns as [method play].
func try_out(choice: String, kind: String = "reminder") -> int:
	return _start(choice, kind) if can_play() or player.is_valid() else 0


func _start(choice: String, kind: String) -> int:
	var sound := resolve(choice, kind)
	var path := path_of(sound)
	stop()
	if path == "":
		return 0
	var percent := settings.sound_volume if settings != null and settings.sound_volume > 0 else DEFAULT_VOLUME
	var volume := clampf(percent / 100.0, 0.0, 1.0)
	last = {"choice": sound, "path": path, "volume": volume, "kind": kind}
	played += 1
	_serial += 1
	if player.is_valid():
		player.call(path, volume)
	elif not heard():
		pass  # (as if it played, until it is stopped)
	elif plays_itself():
		if not _play_here(path, volume):
			return 0
	elif not _play_in_a_copy(path, volume):
		return 0
	_playing = _serial
	return _serial


## Ends the sound that is playing: the one [method play] gave [param which] for, or whichever it
## is when left out.
func stop(which: int = 0) -> void:
	if _playing == 0 or (which != 0 and which != _playing):
		return
	_playing = 0
	if _stream_player != null:
		_stream_player.stop()
	if _cut_off != null:
		_cut_off.stop()
	if _helper > 0:
		if OS.is_process_running(_helper):
			OS.kill(_helper)
			_gone.append(_helper)  # (asked after once more, below, so that the system forgets it)
		_helper = -1
		_look_after_copies()


## True while a sound started here is still playing (as far as can be told: a test's stand-in
## plays until it is stopped).
func playing() -> bool:
	if _playing == 0:
		return false
	if _helper > 0 and not OS.is_process_running(_helper):
		_helper = -1
		_playing = 0
	elif _stream_player != null and _helper <= 0 and not player.is_valid() and heard() and not _stream_player.playing:
		_playing = 0
	return _playing != 0


# The app plays the sound itself: it has a real audio driver.
func _play_here(path: String, volume: float) -> bool:
	var stream := SoundHelper.load_stream(_real_path(path))
	if stream == null:
		Log.error("Could not read the sound %s" % path.get_file())
		return false
	if _stream_player == null:
		_stream_player = AudioStreamPlayer.new()
		add_child(_stream_player)
		_cut_off = Timer.new()
		_cut_off.one_shot = true
		_cut_off.timeout.connect(func() -> void: stop())
		add_child(_cut_off)
	_stream_player.stream = stream
	_stream_player.volume_db = SoundHelper.decibels(volume)
	if not _stream_player.is_inside_tree():
		return false
	_stream_player.play()
	_cut_off.start(SoundHelper.MOST_SECONDS)
	return true


# A copy of the app plays the sound, and quits (see SoundHelper).
func _play_in_a_copy(path: String, volume: float) -> bool:
	var command := helper_command(_real_path(path), volume)
	if command.is_empty():
		return false
	_helper = OS.create_process(command[0], command.slice(1))
	if _helper <= 0:
		_helper = -1
		Log.error("Could not start a copy of the app to play a sound")
		return false
	_look_after_copies()
	return true


# Asks after the copies of the app that were started, now and every two seconds while there is
# one: that is how the system comes to forget a copy that has ended (on Linux and macOS a
# program that has ended stays listed until the one that started it asks after it).
func _look_after_copies() -> void:
	for i in range(_gone.size() - 1, -1, -1):
		if not OS.is_process_running(_gone[i]):
			_gone.remove_at(i)
	var waiting := not _gone.is_empty() or (_helper > 0 and playing())
	if not is_inside_tree():
		return
	if _reaper == null:
		_reaper = Timer.new()
		_reaper.wait_time = 2.0
		_reaper.timeout.connect(_look_after_copies)
		add_child(_reaper)
	if waiting and _reaper.is_stopped():
		_reaper.start()
	elif not waiting:
		_reaper.stop()


# A path another program can open: user:// spelled out. (res:// stays: the copy has the app's
# own files too.)
static func _real_path(path: String) -> String:
	return ProjectSettings.globalize_path(path) if path.begins_with("user://") else path


## The command that starts a copy of the app to play the sound at [param path] at
## [param volume] (0 to 1) and quit: the program first, then what it is given. Empty where there
## is no audio driver to give it ([constant DRIVERS]).
static func helper_command(path: String, volume: float) -> PackedStringArray:
	var driver: String = DRIVERS.get(OS.get_name(), "")
	if driver == "":
		return PackedStringArray()
	var command := PackedStringArray([OS.get_executable_path(), "--headless", "--audio-driver", driver])
	if OS.has_feature("editor"):
		# (Run from the Godot editor, the program is Godot itself, which has to be told the project.)
		command.append_array(["--path", ProjectSettings.globalize_path("res://")])
	command.append_array(["--", "--play-sound", path, "--volume", "%.3f" % clampf(volume, 0.0, 1.0)])
	return command
