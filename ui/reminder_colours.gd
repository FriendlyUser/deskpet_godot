class_name ReminderColours
## THE COLOURS A REMINDER CAN HAVE: gold (what every note had before there was a choice), and
## seven more. A reminder of the user's own, and a calendar, each keep one ([ReminderBook]): the
## note a buddy holds up for it has its border and its top line in that colour
## ([ReminderPrompt]), and the Reminders window marks it with a dot of it ([RemindersView]).
## (These are not the colours a buddy is shown in: see [ColourVariants] for those.)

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

static var _dots := {}


## The ids of the colours, in the order they are offered.
static func ids() -> PackedStringArray:
	return PackedStringArray(COLOURS.keys())


## [param value] as a colour's id: itself if it is one, and [constant DEFAULT] for anything else
## (nothing at all, a colour from a newer version, something typed into the file by hand).
static func checked(value: Variant) -> String:
	return (value as String) if value is String and COLOURS.has(value) else DEFAULT


## The colour with the id [param id] ([constant DEFAULT]'s for one that is not known).
static func colour(id: String) -> Color:
	return COLOURS.get(id, COLOURS[DEFAULT])


## The colour's name, as the lists show it ("Gold").
static func shown_name(id: String) -> String:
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
