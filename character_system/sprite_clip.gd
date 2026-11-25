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
## Size of the drawn part of the character, in pixels of a frame.
var content_width := 1.0
var content_height := 1.0
## Extra scale so this clip matches the idle clip's size on screen.
var scale := 1.0
## How much the frames were shrunk when they were loaded (1 = not at all).
var shrink := 1.0
## Width and height of every frame, in pixels.
var frame_size := Vector2i(1, 1)
## How long decoding took, in milliseconds (for the log and the pack checker).
var decode_ms := 0.0

var _images: Array[Image] = []
var _textures: Array[Texture2D] = []


## Makes a clip from its frames, which must all be [param size] pixels.
static func create(images: Array[Image], size: Vector2i) -> SpriteClip:
	var clip := SpriteClip.new()
	clip._images = images
	clip.frame_size = size
	clip._textures.resize(images.size())
	return clip


## How many frames the clip has.
func frame_count() -> int:
	return _images.size()


## How long one run of the clip takes, in seconds.
func duration() -> float:
	return ends[ends.size() - 1] if ends.size() > 0 else 0.0


## Memory the frames take up once unpacked, in bytes (4 bytes per pixel).
func bytes() -> int:
	return frame_size.x * frame_size.y * 4 * _images.size()


## The frame to show [param time] seconds into the clip.
func frame_at(time: float) -> Texture2D:
	var i := 0
	var count := _images.size()
	if count > 1:
		var length := duration()
		var t := fmod(time, length) if loop else minf(time, length - 0.000001)
		if t < 0.0:
			t = 0.0
		# The first frame whose end time is later than t.
		i = mini(ends.bsearch(t, false), count - 1)
	if _textures[i] == null:
		_textures[i] = ImageTexture.create_from_image(_images[i])
		# The texture has its own copy now (on the graphics card), so this one can go.
		_images[i] = null
	return _textures[i]


## Lets go of every frame.
func dispose() -> void:
	_images.clear()
	_textures.clear()
