class_name SpriteClip
## One animation of a picture character, loaded and ready to draw: its frames, how long
## each one is shown, and where the feet are.
##
## The frames arrive as [Image]s (made on a background thread by [SpritePackLoader]) and
## are turned into GPU textures the first time each one is drawn, which has to happen on
## the main thread. After that the [Image] is let go, so a frame is only held once.

## Time in seconds at which each frame ends (so the last value is the clip's length).
var ends := PackedFloat64Array()
## Whether the clip repeats. A clip that does not loop holds its last frame.
var loop := true
## The point between the feet, in pixels of a frame.
var anchor_x := 0.0
var anchor_y := 0.0
## Where the hand holds a fishing rod ("grip" in character.json), in pixels of a frame; NAN when
## the clip does not say. The same in every frame of the clip.
var grip_x := NAN
var grip_y := NAN
## The colour of the picture there (for the fist the app draws round the rod's handle), or
## transparent when the picture has no hand there.
var grip_colour := Color.TRANSPARENT
## The colour the picture mostly is (the idle clip's, see [member CharacterBase.main_colour]).
var main_colour := Color.TRANSPARENT
## Size of the drawn part of the character, in pixels of a frame.
var content_width := 1.0
var content_height := 1.0
## Extra scale so this clip matches the idle clip's size on screen.
var scale := 1.0
## How much the frames were shrunk when they were loaded (1 = not at all).
var shrink := 1.0
## Width and height of every frame, in pixels.
var frame_size := Vector2i(1, 1)
## The clip's key in its pack ("idle", "dance_ice_skate"...).
var key := ""
## Where a hat sits in each frame: the middle of the top of the head (x, y) and how wide the head is
## there (z), in pixels of a frame, worked out from the pictures as they are loaded (see
## [HatSpots]); x is NAN in a frame with nothing drawn. Empty when the clip was made without them.
var hats := PackedVector3Array()
## How wide a hat is in each frame, as a share of its width, in a clip whose buddy turns round in
## some frames (see [member HatSpots.Rule.turn]); empty in every other clip (1 in every frame).
var hat_turns := PackedFloat32Array()


## True if the clip says where a hand holds a fishing rod.
func has_grip() -> bool:
	return is_finite(grip_x) and is_finite(grip_y)
## How long decoding took, in milliseconds (for the log and the pack checker).
var decode_ms := 0.0
## A number no other clip loaded while the app runs has, so a picture can be told apart from
## the same-numbered picture of another clip (see [method SpriteCharacter.picture_key]).
var serial := 0

# How many clips have been made so far. Clips are made on background threads (several packs can
# be decoding at once), so the count is only ever read and changed under _count_lock: two clips
# can never be given the same serial.
static var _clips_made := 0
static var _count_lock := Mutex.new()

var _images: Array[Image] = []
var _textures: Array[Texture2D] = []


## Makes a clip from its frames, which must all be [param size] pixels. Safe to call from any
## thread.
static func create(images: Array[Image], size: Vector2i) -> SpriteClip:
	var clip := SpriteClip.new()
	clip.serial = _next_serial()
	clip._images = images
	clip.frame_size = size
	clip._textures.resize(images.size())
	return clip


## A serial number no clip has had before, whichever thread asks.
static func _next_serial() -> int:
	_count_lock.lock()
	_clips_made += 1
	var serial_now := _clips_made
	_count_lock.unlock()
	return serial_now


## How many frames the clip has.
func frame_count() -> int:
	return _images.size()


## How long one run of the clip takes, in seconds.
func duration() -> float:
	return ends[ends.size() - 1] if ends.size() > 0 else 0.0


## Memory the frames take up once unpacked, in bytes (4 bytes per pixel).
func bytes() -> int:
	return frame_size.x * frame_size.y * 4 * _images.size()


## Which frame (counting from 0) is shown [param time] seconds into the clip.
func frame_index(time: float) -> int:
	var count := _images.size()
	if count <= 1:
		return 0
	var length := duration()
	var t := fmod(time, length) if loop else minf(time, length - 0.000001)
	if t < 0.0:
		t = 0.0
	# The first frame whose end time is later than t.
	return mini(ends.bsearch(t, false), count - 1)


## The frame to show [param time] seconds into the clip.
func frame_at(time: float) -> Texture2D:
	var i := frame_index(time)
	if _textures[i] == null:
		_textures[i] = ImageTexture.create_from_image(_images[i])
		# The texture has its own copy now (on the graphics card), so this one can go.
		_images[i] = null
	return _textures[i]


## Lets go of every frame.
func dispose() -> void:
	_images.clear()
	_textures.clear()
	hats.clear()
	hat_turns.clear()
