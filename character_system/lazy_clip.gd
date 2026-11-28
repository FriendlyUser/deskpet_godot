class_name LazyClip
## One of a picture character's animations, loaded only when it is needed.
##
## What the clip is called and how long it runs are known as soon as the pack is opened.
## Its frames are decoded the first time something asks for them, on a background thread
## (through [BackgroundWork]) so the mate does not stutter, and can be let go of again when
## the clip has not been shown for a while. Apart from the decoding itself, everything here
## happens on the main thread.

## The clip's key, e.g. [code]"walk"[/code] or [code]"dance_ice_skate"[/code].
var key := ""
## The name shown in the menu (for dances).
var display_name := ""
## How long one run of the clip takes, in seconds.
var seconds := 1.0
## When the frames were last asked for, in milliseconds since the app started.
var last_wanted := 0

# A Callable that decodes the clip and returns a SpriteClip, or a String saying what went wrong.
var _decode: Callable
# A Callable that only finds out whether the clip can be decoded: "" if it can, otherwise why
# not. (Optional: without one, checking decodes the clip in full.)
var _verify: Callable
var _where := ""
var _frames: SpriteClip = null
var _failure := ""
var _task_id := -1
var _task_result: Variant = null
var _mutex := Mutex.new()
var _unreadable := ""
var _background := true
var _closed := false  # see close()


## [param decode] must return a [SpriteClip], or a [String] with the reason it could not.
## [param ready] is the decoded clip, if it has been decoded already. With [param background]
## false the clip is always decoded on the main thread, when it is first drawn. [param verify],
## if given, says whether the clip can be decoded ("" if it can) more cheaply than decoding it.
func _init(clip_key: String, menu_name: String, length_seconds: float, folder: String,
		decode: Callable, ready: SpriteClip = null, background: bool = true, verify: Callable = Callable()) -> void:
	_background = background
	_verify = verify
	key = clip_key
	display_name = menu_name
	seconds = length_seconds
	_where = "'%s' clip of %s" % [clip_key, folder]
	_decode = decode
	_frames = ready


## Why the frames could not be decoded, if that was tried and went wrong (else empty).
func failure() -> String:
	if _failure != "":
		return _failure
	_mutex.lock()
	var unreadable := _unreadable
	_mutex.unlock()
	return unreadable


## True while the frames are in memory.
func in_memory() -> bool:
	return _frames != null


## Memory the frames take up, in bytes.
func bytes() -> int:
	return _frames.bytes() if _frames != null else 0


## Starts decoding in the background, unless that is done, under way or failed before.
func fetch() -> void:
	last_wanted = Time.get_ticks_msec()
	if _background and _frames == null and _task_id < 0 and failure() == "" and not _closed:
		_start_task()


## The frames, if they are in memory. If they are not, decoding starts and the answer for
## now is [code]null[/code]. With [param wait] true the call only returns once it is done.
func frames(wait: bool = false) -> SpriteClip:
	last_wanted = Time.get_ticks_msec()
	if _frames != null or failure() != "" or _closed:
		return _frames
	if _background and _task_id < 0 and not wait:
		_start_task()
		if _task_id < 0:
			return null  # the app is quitting, and no new work starts (see BackgroundWork)
	if _task_id >= 0 and not wait and not WorkerThreadPool.is_task_completed(_task_id):
		return null

	var result: Variant
	if _task_id >= 0:
		WorkerThreadPool.wait_for_task_completion(_task_id)
		_task_id = -1
		result = _task_result
		_task_result = null
	else:
		result = _decode.call()

	if result is SpriteClip:
		_frames = result
		Log.info("Loaded the %s: %d frames, %.1f MB, decoded in %d ms" % [
			_where, _frames.frame_count(), _frames.bytes() / 1e6, int(_frames.decode_ms)])
	else:
		_failure = str(result) if result is String else "Unknown error"
		Log.error("Could not load the %s: %s" % [_where, _failure])
	return _frames


## Finds out whether the clip can be decoded at all (reading its pictures, and throwing them
## away again). Meant to be run on a background thread; it only leaves its verdict in
## [method failure].
func check() -> void:
	var reason := ""
	if _verify.is_valid():
		reason = str(_verify.call())
	else:
		var result: Variant = _decode.call()
		if not result is SpriteClip:
			reason = str(result) if result is String else "Unknown error"
	if reason != "":
		_mutex.lock()
		_unreadable = reason
		_mutex.unlock()
		Log.error("Could not load the %s: %s" % [_where, reason])


## Lets go of the frames and returns how many bytes that freed. They are decoded again the
## next time they are wanted.
func release() -> int:
	var freed := bytes()
	if _frames != null:
		Log.info("Let go of the %s (%.1f MB)" % [_where, freed / 1e6])
		_frames.dispose()
		_frames = null
	if _task_id >= 0:
		# Still being decoded: wait for it (it is usually nearly done) and throw it away.
		WorkerThreadPool.wait_for_task_completion(_task_id)
		_task_id = -1
		_task_result = null
	return freed


## Lets go of the frames for good: after this the clip is never decoded again, and
## [method frames] answers [code]null[/code]. For a character that is being thrown away (see
## [method SpriteCharacter.close]).
func close() -> void:
	release()
	_closed = true


func _start_task() -> void:
	_task_result = null
	_task_id = BackgroundWork.post(_run_decode, "Decode %s" % _where)


# Runs on a background thread.
func _run_decode() -> void:
	_task_result = _decode.call()
