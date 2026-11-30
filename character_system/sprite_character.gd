class_name SpriteCharacter
extends CharacterBase
## A character made from image files, like Kori the ice cube.
##
## You do not write code for one of these: make a folder of pictures and the
## [SpritePackLoader] turns it into a SpriteCharacter (see [code]docs/MAKING_CHARACTERS.md[/code]).
##
## Only the idle clip is kept in memory all the time. Each other clip is decoded the first
## time the mate does what it is for, with the idle picture standing in for the moment that
## takes, and is dropped again by [method release_unused] once it has not been shown for a while.

## Which clip stands in when the one asked for was not supplied.
const FALLBACKS := {
	"fall": ["drag"],
	"drag": ["fall"],
	"sleep": ["sit"],
}

var _clips: Dictionary = {}  # clip key (String) -> LazyClip
var _idle: LazyClip
var _idle_height := 1.0
var _check_task := -1  # -1: not checked yet, -2: closed (see close())
var _checking: LazyClip.Job = null  # the check under way (with _check_task)
var _background := true


## Makes a character from its clips. The idle clip must be decoded already; returns a
## [String] saying what is wrong if it cannot be read.
## With [param background] false its clips are decoded on the main thread. [param travels] says
## where each action that goes somewhere takes the mate: clip key -> [ClipTravel].
static func create(character_id: String, name: String, clips: Dictionary, height: float, facing: int,
		is_pixel_art: bool, background: bool = true, travels: Dictionary = {}) -> Variant:
	var c := SpriteCharacter.new()
	c._background = background
	c.id = character_id
	c.display_name = name
	c.preferred_height = height
	c.natural_facing = facing
	c.pixel_art = is_pixel_art
	c.is_rigged = false
	c._clips = clips
	c._idle = clips["idle"]
	# Everything is drawn relative to the idle clip, so its measurements are kept for good,
	# whatever happens to its frames later.
	var idle := c._idle.frames(true)
	if idle == null:
		return "The idle clip could not be read."
	c._idle_height = maxf(1.0, idle.content_height)
	c.aspect_ratio = clampf(idle.content_width / maxf(1.0, idle.content_height), 0.3, 2.5)

	var dance_keys: Array[String] = []
	for key: String in clips.keys():
		if key.begins_with("dance"):
			dance_keys.append(key)
	dance_keys.sort()
	for key in dance_keys:
		var clip: LazyClip = clips[key]
		c.dance_clips.append(DanceClip.new(key, clip.display_name, clip.seconds))
	var action_keys: Array[String] = []
	for key: String in clips.keys():
		if key.begins_with("action"):
			action_keys.append(key)
	action_keys.sort()
	for key in action_keys:
		var clip: LazyClip = clips[key]
		c.action_clips.append(ActionClip.new(key, clip.display_name, clip.seconds, travels.get(key)))
	return c


## True if the character has its own [param clip] animation (see [method CharacterBase.has_clip]).
func has_clip(clip: String) -> bool:
	return _clips.has(clip)


## The names of every clip the pack has.
func clip_names() -> Array:
	return _clips.keys()


## The clip with this key, or [code]null[/code].
func get_clip(clip: String) -> LazyClip:
	return _clips.get(clip)


## How long its [param clip] lasts, in seconds; 0 for one it does not have.
func clip_seconds(clip: String) -> float:
	return (_clips[clip] as LazyClip).seconds if _clips.has(clip) else 0.0


## The clips whose frames are in memory right now.
func clips_in_memory() -> Array[String]:
	var keys: Array[String] = []
	for clip: LazyClip in _clips.values():
		if clip.in_memory():
			keys.append(clip.key)
	return keys


## Memory the frames in memory take up, in bytes.
func bytes_in_memory() -> int:
	var total := 0
	for clip: LazyClip in _clips.values():
		total += clip.bytes()
	return total


## What is wrong with the pack, if one of its clips turned out not to be decodable.
func problem() -> String:
	for clip: LazyClip in _clips.values():
		var reason := clip.failure()
		if reason != "":
			return "Clip '%s': %s" % [clip.key, reason]
	return ""


## The clip that is drawn when [param clip] is asked for.
func _resolve(clip: String) -> LazyClip:
	if _clips.has(clip):
		return _clips[clip]
	if FALLBACKS.has(clip):
		for alternative: String in FALLBACKS[clip]:
			if _clips.has(alternative):
				return _clips[alternative]
	return _idle


## Starts loading the frames [param clip] will need (see [method CharacterBase.prepare]).
func prepare(clip: String) -> void:
	_resolve(clip).fetch()


## Whether [param clip]'s frames can be drawn now (see [method CharacterBase.readiness]). Asking
## takes in frames read in the background, or starts reading them (a pack whose pictures can only
## be read on the main thread reads them there and then, as drawing would). A clip the pack does
## not have is drawn with the idle picture, which is always there.
func readiness(clip: String) -> Readiness:
	var wanted := _resolve(clip)
	if wanted.frames() != null:
		return Readiness.READY
	return Readiness.LOST if wanted.failure() != "" else Readiness.COMING


## Makes sure frames are in memory before returning: those of the idle clip, which nothing
## can be drawn without, or with [param every_clip] those of every clip.
## Returns false if the idle clip cannot be read.
func load_now(every_clip: bool = false) -> bool:
	if _idle.frames(true) == null:
		return false
	if not every_clip:
		return true
	# Set them all going, then wait for each in turn.
	for clip: LazyClip in _clips.values():
		clip.fetch()
	for clip: LazyClip in _clips.values():
		clip.frames(true)
	return true


## Decodes every clip once in the background, to find out whether each can be. Opening a
## pack only decodes its idle clip, so this is what reports a damaged clip while the pack
## is being loaded rather than whenever the mate first happens to need it. What it finds
## goes to the log and to [method problem]. The thread doing it is handed each clip's
## [method LazyClip.checking], not the character, so the character can be let go of at any
## moment: the check then stops after the clip it is on.
func check_clips() -> void:
	if not _background:
		return  # its pictures can only be read on the main thread, so they are not checked ahead
	if _check_task != -1:
		return
	var checks: Array[Callable] = []
	for clip: LazyClip in _clips.values():
		if clip != _idle:
			checks.append(clip.checking())
	_checking = LazyClip.Job.new()
	_check_task = BackgroundWork.post(Callable(SpriteCharacter, "_check_each").bind([checks, _checking]),
			"Check %s" % id)
	if _check_task < 0:
		_checking = null


## True once [method check_clips] has been through every clip.
func is_checked() -> bool:
	return _check_task >= 0 and WorkerThreadPool.is_task_completed(_check_task)


# Runs on a background thread: each check in handed ([checks, Job]) in turn, until the Job is
# called off. Empties handed first, as LazyClip._decode_for does (see LazyClip).
static func _check_each(handed: Array) -> void:
	var checks: Array[Callable] = handed[0]
	var job: LazyClip.Job = handed[1]
	handed.clear()
	for check in checks:
		if job.is_called_off():
			return
		check.call()


## Lets go of the frames of every clip that has not been asked for in at least
## [param unused_for] seconds, and returns how many bytes that freed. Drawing asks for the
## idle clip every frame, so a character that is on screen never loses that one.
func release_unused(unused_for: float) -> int:
	var since := Time.get_ticks_msec() - int(unused_for * 1000.0)
	var freed := 0
	for clip: LazyClip in _clips.values():
		if clip.last_wanted <= since:
			freed += clip.release()
	return freed


## Calls off its background work and waits for it to end (a check under way stops after the
## clip it is on; work still waiting for a thread does nothing when it gets one), and lets go of
## every frame, for good: after this the character draws nothing and decodes nothing, even if
## something still asks it to. Call before throwing the character away. (Throwing it away
## without this is safe too, and does not wait: see [method check_clips] and [LazyClip].)
## [br]All of its work is called off before any of it is waited for, so none of what it had
## queued runs: it waits only for what is running already (a decode or a check of one clip on each
## of the pool's threads for such work) and for other work queued ahead of its own.
func close() -> void:
	call_off()
	if _check_task >= 0:
		WorkerThreadPool.wait_for_task_completion(_check_task)
		_checking = null
	_check_task = -2  # never started again
	for clip: LazyClip in _clips.values():
		clip.close()


## The first half of [method close], which does not wait: calls off the check and the decoding of
## every clip, queued or under way, and starts nothing more (see [method CharacterBase.call_off]).
func call_off() -> void:
	if _check_task >= 0:
		_checking.call_off()
	elif _check_task == -1:
		_check_task = -2  # never started
	for clip: LazyClip in _clips.values():
		clip.call_off()


## A character let go of without [method close] calls off its check all the same, and leaves its
## task to [BackgroundWork], without waiting (see [method BackgroundWork.forget]). Each of its
## clips does the same with its own decoding as it goes.
func _notification(what: int) -> void:
	# (Members only: see LazyClip._notification.)
	if what == NOTIFICATION_PREDELETE and _check_task >= 0:
		_checking.call_off()
		BackgroundWork.forget(_check_task)


## Which picture [param frame] shows: the clip drawn (or the idle clip standing in for it) and
## its frame (see [method CharacterBase.picture_key]).
func picture_key(frame: CharacterFrame) -> int:
	var clip := _clip_for(frame.clip)
	if clip == null:
		return -1
	return clip.serial * 65536 + clip.frame_index(frame.clip_time)


## The clip drawn when [param wanted] is asked for: that one once its frames are in memory, and
## the idle clip until then (and for clips the pack does not have). Null if not even the idle
## clip can be read.
func _clip_for(wanted: String) -> SpriteClip:
	# The idle clip stands in while another is being decoded, so it is wanted every time.
	var idle := _idle.frames(true)
	var lazy := _resolve(wanted)
	if lazy != _idle:
		var frames := lazy.frames()
		if frames != null:
			return frames
	return idle


## Where the hand holds a fishing rod in the clip [param frame] shows (see
## [method CharacterBase.grip]): its "grip", or NAN for a clip that has none (or is still being read).
func grip(frame: CharacterFrame) -> Vector2:
	var clip := _clip_for(frame.clip)
	if clip == null or not clip.has_grip():
		return Vector2(NAN, NAN)
	var k := clip.scale / _idle_height
	return Vector2((clip.grip_x - clip.anchor_x) * k, (clip.grip_y - clip.anchor_y) * k)


## The colour of the picture at the grip (see [method CharacterBase.grip_colour]).
func grip_colour(frame: CharacterFrame) -> Color:
	var clip := _clip_for(frame.clip)
	return clip.grip_colour if clip != null and clip.has_grip() else Color.TRANSPARENT


## Draws the character for one frame (see [method CharacterBase.draw_character]).
func draw_character(canvas: CanvasItem, xform: Transform2D, height: float, frame: CharacterFrame) -> void:
	var clip := _clip_for(frame.clip)
	# Without an idle clip there is nothing to show. That only happens if its files have
	# gone since the pack was opened, and it is in the log.
	if clip == null:
		return

	var texture := clip.frame_at(frame.clip_time)
	var s := height / _idle_height * clip.scale
	canvas.draw_set_transform_matrix(xform)
	canvas.draw_texture_rect(texture,
		Rect2(-clip.anchor_x * s, -clip.anchor_y * s, clip.frame_size.x * s, clip.frame_size.y * s), false)
