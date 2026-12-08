class_name SoundHelper
extends Node
## PLAYS ONE SOUND AND QUITS: what a second copy of the app does when it is started with
## [code]--play-sound <file>[/code] (see [Sounds], which starts it).
##
## The app itself runs with Godot's "Dummy" audio driver, so that no sound output is kept open and
## no mixing thread wakes up a thousand times a second all day for a buddy that plays a sound a
## few times a day. A sound is played by a copy of the app started for it alone, with the
## system's real audio driver and no window ([code]--headless --audio-driver <driver>[/code]),
## which is gone again a moment after the sound ends. Nothing else of the app is started in that
## copy: no settings are read, no mates, no Steam.
##
## [method load_stream] is also how the app reads a sound where it plays it itself (on a phone).

## The longest a sound is played for, in seconds: one that is longer (or that loops) is cut off.
const MOST_SECONDS := 30.0
## How long after the sound ends the copy stays, in seconds, so that the end of it is heard.
const TAIL_SECONDS := 0.25
## A sound that is cut off fades out over this long, in seconds.
const FADE_SECONDS := 0.4

## The sound: a file's path, or a [code]res://[/code] path for one that comes with the app.
var path := ""
## How loud, from 0 (silent) to 1 (as the file is).
var volume := 1.0

var _player: AudioStreamPlayer
var _left := MOST_SECONDS
var _ending := false


## The sound in the file at [param path] (WAV, Ogg Vorbis or MP3; a [code]res://[/code] path for
## one that comes with the app), or null if it is not there or cannot be read as one.
static func load_stream(path: String) -> AudioStream:
	if path.begins_with("res://"):
		return (load(path) as AudioStream) if ResourceLoader.exists(path) else null
	if not FileAccess.file_exists(path):
		return null
	match path.get_extension().to_lower():
		"wav":
			return AudioStreamWAV.load_from_file(path)
		"ogg":
			return AudioStreamOggVorbis.load_from_file(path)
		"mp3":
			return AudioStreamMP3.load_from_file(path)
	return null


## The sound in [param bytes], the whole of a file of the kind [param kind] ("wav", "ogg" or
## "mp3"), or null if they cannot be read as one.
static func stream_from(bytes: PackedByteArray, kind: String) -> AudioStream:
	if bytes.is_empty():
		return null
	match kind.to_lower():
		"wav":
			return AudioStreamWAV.load_from_buffer(bytes)
		"ogg":
			return AudioStreamOggVorbis.load_from_buffer(bytes)
		"mp3":
			return AudioStreamMP3.load_from_buffer(bytes)
	return null


## How loud a volume from 0 to 1 is, in decibels, as an audio player takes it.
static func decibels(volume: float) -> float:
	return linear_to_db(clampf(volume, 0.0001, 1.0))


func _ready() -> void:
	# (Nothing is drawn, so nothing holds the loop back: without this it would spin a whole core.)
	Engine.max_fps = 30
	var stream := load_stream(path)
	if stream == null:
		printerr("--play-sound: %s is not a sound that can be played" % path)
		get_tree().quit(1)
		return
	_player = AudioStreamPlayer.new()
	_player.stream = stream
	_player.volume_db = decibels(volume)
	add_child(_player)
	_player.finished.connect(_end)
	_player.play()


func _process(delta: float) -> void:
	_left -= delta
	if not _ending and _left < FADE_SECONDS and _player != null:
		# (Cut off: it fades out over the last moment rather than stopping with a click.)
		_player.volume_db = decibels(volume * maxf(_left, 0.0) / FADE_SECONDS)
	if _left > 0.0:
		return
	if _ending:
		get_tree().quit()
	else:
		_end()


# The sound is over (or has gone on long enough): the copy quits once the last of it is out.
func _end() -> void:
	if _ending:
		return
	_ending = true
	_left = TAIL_SECONDS
	if _player != null and _player.playing:
		_player.stop()
