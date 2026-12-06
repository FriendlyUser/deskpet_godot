class_name ReminderColours
## THE COLOURS A REMINDER CAN HAVE: gold (what every note had before there was a choice), seven
## more, and any colour of the user's own. A reminder of the user's own, and a calendar, each
## keep one ([ReminderBook]): the note a buddy holds up for it has its border and its top line in
## that colour ([ReminderPrompt]), and the Reminders window marks it with a dot of it
## ([RemindersView]). (These are not the colours a buddy is shown in: see [ColourVariants] for
## those.)
##
## A colour is kept as a word: the id of one of the eight ("red"), or, for a colour of the
## user's own, "#" and its six hex digits in lower case ("#12abef"). A colour of the user's own
## stays one even when it is the same as one of the eight ("#ffd166" is not turned into "gold").

## The colour of a reminder that was given none.
const DEFAULT := "gold"
## Every colour by its id, in the order they are offered. Each is light enough to be read on the
## note's dark background.
const COLOURS := {
	"gold": Color("ffd166"),
	"red": Color("ff6b6b"),
	"orange": Color("ff9f43"),
	"green": Color("5fd38d"),
	"teal": Color("3fd6c8"),
	"blue": Color("6ea8ff"),
	"purple": Color("b794f6"),
	"pink": Color("ff8fc7"),
}

## The least luma (0.299 red + 0.587 green + 0.114 blue, each 0 to 255) of words on the note's
## dark background (see [method readable]). Each of the eight is above it.
const TEXT_LUMA := 140.0

static var _dots := {}


## The ids of the colours, in the order they are offered.
static func ids() -> PackedStringArray:
	return PackedStringArray(COLOURS.keys())


## True if [param value] is a colour of the user's own: "#" and six hex digits, in capitals or
## not ("#12ABEF").
static func is_custom(value: Variant) -> bool:
	if not (value is String):
		return false
	var text := value as String
	if text.length() != 7 or text[0] != "#":
		return false
	for at in range(1, 7):
		if not "0123456789abcdefABCDEF".contains(text[at]):
			return false
	return true


## True if [param value] is a colour a reminder can have: the id of one of the eight, or a
## colour of the user's own ([method is_custom]).
static func is_choice(value: Variant) -> bool:
	return value is String and (COLOURS.has(value) or is_custom(value))


## [param value] as a colour a reminder can have: itself if it is the id of one of the eight, in
## lower case if it is a colour of the user's own ("#12ABEF" is "#12abef"), and
## [constant DEFAULT] for anything else (nothing at all, a colour from a newer version,
## something typed into the file by hand).
static func checked(value: Variant) -> String:
	if value is String and COLOURS.has(value):
		return value as String
	if is_custom(value):
		return (value as String).to_lower()
	return DEFAULT


## How [param picked], a colour from the colour picker, is kept: "#" and its six hex digits in
## lower case (it has no see-through part).
static func custom(picked: Color) -> String:
	return "#" + Color(picked.r, picked.g, picked.b).to_html(false).to_lower()


## The colour kept as [param id] ([constant DEFAULT]'s for one that is not known).
static func colour(id: String) -> Color:
	if COLOURS.has(id):
		return COLOURS[id]
	if is_custom(id):
		return Color.html(id)
	return COLOURS[DEFAULT]


## [param shade] made light enough for words on the note's dark background: mixed with white
## just far enough that its luma is [constant TEXT_LUMA], or itself if it is that light already
## (each of the eight is). A dark colour of the user's own keeps its border and its dot as
## chosen, and has its words in this.
static func readable(shade: Color) -> Color:
	var luma := 255.0 * (0.299 * shade.r + 0.587 * shade.g + 0.114 * shade.b)
	if luma >= TEXT_LUMA:
		return shade
	var white := (TEXT_LUMA - luma) / (255.0 - luma)
	# (Each part rounded up to a whole step of 255, so that the luma is not a shade under.)
	return Color(_mixed(shade.r, white), _mixed(shade.g, white), _mixed(shade.b, white), shade.a)


static func _mixed(part: float, white: float) -> float:
	return minf(1.0, ceilf(255.0 * lerpf(part, 1.0, white) - 0.0001) / 255.0)


## The colour of the words on the note of a reminder whose colour is [param id]: that colour,
## made light enough to read ([method readable]).
static func text_colour(id: String) -> Color:
	return readable(colour(id))


## The colour's name, as the lists show it: "Gold", or "Custom (#12abef)" for a colour of the
## user's own.
static func shown_name(id: String) -> String:
	if is_custom(id):
		return Labels.text("remind.colour_custom", {"hex": checked(id)})
	return Labels.text("remind.colour_%s" % checked(id))


## A round dot of the colour [param id], [param size] pixels across: the mark of a reminder in a
## list, and beside each colour where one is chosen. (Made once for each colour and size.)
static func dot(id: String, size: int = 14) -> Texture2D:
	var key := "%s/%d" % [checked(id), size]
	if not _dots.has(key):
		var image := Image.create_empty(size, size, false, Image.FORMAT_RGBA8)
		var fill := colour(id)
		var middle := (size - 1) / 2.0
		var radius := size / 2.0 - 1.0
		for y in range(size):
			for x in range(size):
				# (A soft edge, a pixel wide.)
				var cover := clampf(radius + 0.5 - Vector2(x - middle, y - middle).length(), 0.0, 1.0)
				image.set_pixel(x, y, Color(fill.r, fill.g, fill.b, cover))
		_dots[key] = ImageTexture.create_from_image(image)
	return _dots[key]
