class_name BushArt
## Draws a bush from [HideAndSeek]: one of the bush pictures in [code]res://art/bushes/[/code],
## mirrored or not, springing up when the game starts and swaying while it rustles. The same
## drawing is used everywhere a bush is seen: its own window on the desktop, the room inside the
## app's window, and the window of a mate walking behind it (see [MateView]), so the pieces
## line up exactly.
##
## The pictures are cut out of one picture of a grass bush by
## [code]art/bushes/_source/make_bushes.py[/code]. They are read the first time a bush is drawn,
## and kept while the app runs (three small pictures).

## Where the pictures are: bush_1.webp, bush_2.webp... (one for each [constant HideAndSeek.LOOKS]).
const FOLDER := "res://art/bushes/"
## How far the top of a rustling bush sways, in its heights (each way).
const SWAY := 0.07
## How much room to leave round a bush for its sway, in its widths, on each side.
const MARGIN := 0.1

static var _textures: Array[Texture2D] = []


## The picture for bush look [param look], or null if it cannot be read.
static func texture(look: int) -> Texture2D:
	if _textures.is_empty():
		for i in range(HideAndSeek.LOOKS):
			var path := FOLDER + "bush_%d.webp" % (i + 1)
			var image := Image.new()
			var bytes := FileAccess.get_file_as_bytes(path)
			var texture: Texture2D = null
			if not bytes.is_empty() and image.load_webp_from_buffer(bytes) == OK:
				image.generate_mipmaps()
				texture = ImageTexture.create_from_image(image)
			else:
				Log.info("Could not read the bush picture %s" % path)
			_textures.append(texture)
	return _textures[clampi(look, 0, _textures.size() - 1)]


## How big a window (or a part of one) must be to hold [param bush] with room for its sway, and
## where its top-left corner goes, given the bush's rectangle [param rect].
static func frame_for(rect: Rect2) -> Rect2:
	var margin := Vector2(rect.size.x * MARGIN, rect.size.y * 0.04)
	return Rect2(rect.position - margin, rect.size + 2.0 * margin)


## Draws [param bush] in [param rect], shifted by [param offset] (what to take away from the
## mates' units to get the canvas's own).
static func draw(canvas: CanvasItem, bush: HideAndSeek.Bush, rect: Rect2, offset: Vector2) -> void:
	var picture := texture(bush.look)
	if picture == null:
		return
	var grown := Ease.out_back(bush.grown())
	var r := Rect2(rect.position - offset, rect.size)
	# Grows up out of the floor, from the middle of its bottom edge.
	var foot := Vector2(r.position.x + r.size.x / 2.0, r.end.y)
	var size := r.size * Vector2(lerpf(0.3, 1.0, grown), grown)
	# Rustling, the top sways from side to side and the whole bush shakes a little: a skew that
	# keeps the bottom where it is.
	var sway := 0.0
	if bush.rustle > 0.0:
		var t := HideAndSeek.RUSTLE_SECONDS - bush.rustle
		sway = SWAY * sin(t * 34.0) * Ease.clamp01(bush.rustle / HideAndSeek.RUSTLE_SECONDS * 1.6)
	# (Mirrored by the transform: a picture drawn with a negative width is not mirrored.)
	var across := -1.0 if bush.flip else 1.0
	var xform := Transform2D(Vector2(across, 0.0), Vector2(sway, 1.0), foot)
	canvas.draw_set_transform_matrix(xform)
	canvas.draw_texture_rect(picture, Rect2(Vector2(-size.x / 2.0, -size.y), size), false)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## Draws a prompt: a dark rounded box with a gold edge, a small gold [param title] and the
## [param text] below it, centred on [param centre] (canvas pixels) and at most [param widest]
## across. [param height] sets the size of the writing (the mates' height, as for their notes).
## Returns the box it drew in.
static func draw_prompt(canvas: CanvasItem, title: String, text: String, centre: Vector2, widest: float,
		height: float, alpha: float = 1.0) -> Rect2:
	var box := prompt_box(title, text, widest, height)
	box.position = centre - box.size / 2.0
	var title_size := _title_size(height)
	var text_size := _text_size(height)
	var font := ThemeDB.fallback_font
	var style := StyleBoxFlat.new()
	style.set_corner_radius_all(10)
	style.set_border_width_all(2)
	style.bg_color = Color(0.106, 0.114, 0.227, 0.94 * alpha)
	style.border_color = Color(1.0, 0.82, 0.4, alpha)
	canvas.draw_style_box(style, box)
	var inner := box.size.x - 20.0
	var x := box.position.x + 10.0
	canvas.draw_string(font, Vector2(x, box.position.y + 7.0 + title_size), title, HORIZONTAL_ALIGNMENT_CENTER,
			inner, title_size, Color(1.0, 0.82, 0.4, alpha))
	canvas.draw_multiline_string(font, Vector2(x, box.position.y + 10.0 + title_size + font.get_ascent(text_size)), text,
			HORIZONTAL_ALIGNMENT_CENTER, inner, text_size, 3, Color(1, 1, 1, alpha))
	return box


## The size of the box [method draw_prompt] draws (its position is not used).
static func prompt_box(title: String, text: String, widest: float, height: float) -> Rect2:
	var font := ThemeDB.fallback_font
	var title_size := _title_size(height)
	var text_size := _text_size(height)
	var title_w := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x
	var text_one := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var inner := minf(maxf(title_w, text_one), widest - 20.0)
	var text_box := font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_CENTER, inner, text_size, 3)
	return Rect2(Vector2.ZERO, Vector2(ceilf(maxf(inner, text_box.x) + 20.0), ceilf(title_size + text_box.y + 18.0)))


static func _title_size(height: float) -> int:
	return clampi(roundi(height * 0.085), 11, 18)


static func _text_size(height: float) -> int:
	return clampi(roundi(height * 0.12), 13, 24)
