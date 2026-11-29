class_name LazyClip
## One of a picture character's animations, loaded only when it is needed.
##
## What the clip is called and how long it runs are known as soon as the pack is opened.
## Its frames are decoded the first time something asks for them, on a background thread
## (through [BackgroundWork]) so the mate does not stutter, and can be let go of again when
## the clip has not been shown for a while. Apart from the decoding itself, everything here
## happens on the main thread.
##
## The thread decoding a clip, or checking it (see [method checking]), is only ever handed what
## that needs (a [Job] and the clip's decoding [Callable]), never the clip. So a clip can be let
## go of at any moment, even while it is being decoded: it is gone straight away, on the thread
## that let go of it, without waiting; its decoding is called off if it has not started, what it
## decodes is thrown away if it has, and [BackgroundWork] waits for the task in its place.
## ([method close] and [method release] call it off too, and do wait: after them nothing of the
## clip is left running. [method call_off] calls it off without waiting.)
##
## The work is handed what it needs in an [Array] that it empties as it starts. Godot keeps a
## task's [Callable], and all that is bound to it, until something waits for the task, and a
## task nobody waited for is only let go of as Godot shuts down, after the scripts have gone: a
## script object still bound to it then would crash the app on its way out.


## One piece of work in the background, for a clip or a character: whether it has been called
## off, and what it came to. Shared by whoever posted the work and the thread doing it, so that
## neither keeps the other. Safe to use from any thread.
class Job:
	var _lock := Mutex.new()
	var _called_off := false
	var _result: Variant = null

	## Asks the work to stop (or not to start), and lets go of what it came to, if anything.
	func call_off() -> void:
		_lock.lock()
		_called_off = true
		_result = null
		_lock.unlock()

	## True once [method call_off] has been called.
	func is_called_off() -> bool:
		_lock.lock()
		var off := _called_off
		_lock.unlock()
		return off

	## Keeps what the work came to, unless the work has been called off.
	func finish(result: Variant) -> void:
		_lock.lock()
		if not _called_off:
			_result = result
		_lock.unlock()

	## What the work came to: what [method finish] kept, or null.
	func result() -> Variant:
		_lock.lock()
		var kept: Variant = _result
		_lock.unlock()
		return kept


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
var _job: Job = null  # the decoding under way (with _task_id)
var _verdict := Job.new()  # why the clip cannot be decoded, once checking() has found out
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
	var unreadable: Variant = _verdict.result()
	return unreadable if unreadable is String else ""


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
		result = _job.result()
		_job = null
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
## away again), here and now. It only leaves its verdict in [method failure]. To do it on a
## background thread, post [method checking] instead.
func check() -> void:
	checking().call()


## What [method check] does, as a [Callable] that does not hold on to the clip, to be called on
## a background thread (see [method SpriteCharacter.check_clips]). It leaves its verdict where
## [method failure] finds it, even if the clip has been let go of by then.
func checking() -> Callable:
	return Callable(LazyClip, "_check_pictures").bind(_verify, _decode, _where, _verdict)


# Finds out whether a clip can be decoded, with verify if there is one, and leaves the reason it
# cannot in verdict. May run on any thread: it is handed all it needs, not the clip.
static func _check_pictures(verify: Callable, decode: Callable, where: String, verdict: Job) -> void:
	var reason := ""
	if verify.is_valid():
		reason = str(verify.call())
	else:
		var result: Variant = decode.call()
		if not result is SpriteClip:
			reason = str(result) if result is String else "Unknown error"
	if reason != "":
		verdict.finish(reason)
		Log.error("Could not load the %s: %s" % [where, reason])


## Lets go of the frames and returns how many bytes that freed. They are decoded again the
## next time they are wanted. Decoding still under way, or still waiting for a thread, is
## called off and waited for (once called off, it does nothing when a thread gets to it).
func release() -> int:
	var freed := bytes()
	if _frames != null:
		Log.info("Let go of the %s (%.1f MB)" % [_where, freed / 1e6])
		_frames.dispose()
		_frames = null
	if _task_id >= 0:
		_job.call_off()
		WorkerThreadPool.wait_for_task_completion(_task_id)
		_task_id = -1
		_job = null
	return freed


## Lets go of the frames for good: after this the clip is never decoded again, and
## [method frames] answers [code]null[/code]. For a character that is being thrown away (see
## [method SpriteCharacter.close]).
func close() -> void:
	call_off()
	release()


## The first half of [method close], which does not wait: calls off the decoding, if it is
## queued or under way, and decodes nothing more after this. [method close] then waits for it
## and lets go of the frames. Closing several clips, call this on each of them before closing
## any: then none of their queued decoding runs while the first is waited for (Godot starts the
## next task in the queue as soon as one ends, before the wait is over).
func call_off() -> void:
	_closed = true
	if _job != null:
		_job.call_off()


func _start_task() -> void:
	_job = Job.new()
	_task_id = BackgroundWork.post(Callable(LazyClip, "_decode_for").bind([_job, _decode]), "Decode %s" % _where)
	if _task_id < 0:
		_job = null


# Runs on a background thread: decodes the clip for the Job in handed ([Job, decode Callable]),
# unless it has been called off. Handed all it needs, so the clip may be let go of meanwhile;
# empties handed first (see the class description).
static func _decode_for(handed: Array) -> void:
	var job: Job = handed[0]
	var decode: Callable = handed[1]
	handed.clear()
	if not job.is_called_off():
		job.finish(decode.call())


## A clip let go of without [method close] calls off its decoding all the same, and leaves its
## task to [BackgroundWork] (see [method BackgroundWork.forget]): it never waits here, whichever
## thread lets go of it.
func _notification(what: int) -> void:
	# (Members only, and no method of the clip's own: as a RefCounted object is deleted, GDScript
	# cannot call its methods any more, as "self" is already null.)
	if what == NOTIFICATION_PREDELETE and _task_id >= 0:
		_job.call_off()
		BackgroundWork.forget(_task_id)
