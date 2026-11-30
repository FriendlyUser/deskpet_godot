class_name ColourVariants
## The colour variants a mate can be shown in ([member MateSettings.colour]): the same buddy in other
## colours, chosen in its menu or on the Settings page. "" is its own colours.
##
## [b]What a variant does.[/b] Each one has a colour of its own (rose, gold, mint...). The colour a
## buddy mostly is ([member CharacterBase.main_colour]) is turned round the colour wheel to it, and
## every other colour of the buddy is turned round by as much, so its colours keep how they go
## together, as a palette swap does: a "Mint" Kori is a mint-green ice cube, a "Mint" Ember a green
## flame, and each buddy's "Rose" is rose-coloured whatever colour it was. The turn is made in the
## YIQ colour space (lightness Y, and two colour axes I and Q), so shading and outlines stay as they
## were. How light the colours are is then changed along a curve of the variant's own: "Gold" lifts
## dark colours (a dark yellow would be olive), "Midnight" is darker and "Snow" paler. Greys, which
## have no colour to turn, are given a little of the variant's (a "Sky" Kibo is a blue-grey gorilla),
## but not black outlines or white highlights. Skin is left as it is ([member CharacterBase.skin]):
## a person's hair and clothes change colour, their face and hands never turn green or blue.
##
## [b]How it is drawn.[/b] One variant for one character is a [ColourVariants.Look]: the turn and the
## colourfulness (a 2x2 matrix on I and Q), the lightness curve, what greys are given, and the skin to
## leave alone. A buddy drawn in code ([DrawnCharacter]) is recoloured as it is painted: each colour
## of each shape goes through [method Look.apply] (kept, so each colour is worked out once), and it
## is still drawn in one go. A picture buddy's picture is drawn through a small shader that does the
## same sums ([method Look.material]) on a canvas item of its own ([MateView]); nothing else in its
## window (the shadow, a toy, a hat, sparkles, a note) goes through it. That costs a few sums more per
## pixel of the picture, on the graphics card (or a few percent more of a picture's drawing where
## the pictures are drawn in software), and only when the picture is drawn again.

## Every variant, in the order the menu offers them. "" is the buddy's own colours.
const VARIANTS := ["rose", "gold", "mint", "sky", "lilac", "midnight", "snow"]
## The most skin colours a character can name ("skin" in character.json).
const MOST_SKIN_COLOURS := 4
## Each variant: [the hue its own colour has, in degrees round YIQ's colour plane (rose about 35,
## gold -18, mint -140, sky 172, lilac 100); how colourful colours are made (1 = as they were); then
## the lightness curve: y becomes lift + scale * y^gamma; and how much colour greys are given].
const PARAMETERS := {
	"rose": [36.0, 1.0, 0.0, 1.0, 0.9, 0.12],
	"gold": [-18.0, 1.3, 0.04, 1.0, 0.65, 0.12],
	"mint": [-140.0, 0.95, 0.02, 1.0, 0.85, 0.1],
	"sky": [172.0, 1.0, 0.0, 1.0, 0.9, 0.12],
	"lilac": [100.0, 0.95, 0.0, 1.0, 0.9, 0.12],
	"midnight": [150.0, 0.9, 0.0, 0.7, 1.25, 0.14],
	"snow": [172.0, 0.3, 0.3, 0.72, 1.0, 0.03],
}
## How many looks (each variant for each character) are kept at most (see [method look]).
const KEPT_LOOKS := 32
## How near a colour must be to a skin colour (in YIQ, with lightness counting for less) to be left
## alone entirely, and how far away it is recoloured in full.
const SKIN_NEAR := 0.05
const SKIN_FAR := 0.11

## RGB to YIQ, and back: rows of numbers, as written in books.
const _TO_YIQ := [Vector3(0.299, 0.587, 0.114), Vector3(0.596, -0.274, -0.322), Vector3(0.211, -0.523, 0.312)]
const _FROM_YIQ := [Vector3(1.0, 0.956, 0.621), Vector3(1.0, -0.272, -0.647), Vector3(1.0, -1.106, 1.703)]

## The shader that recolours a picture: the same sums as [method Look.apply], per pixel. (GLSL's
## matrices are given column by column.) The two gaps in it (%s) are filled in with
## [constant SKIN_CODE] for a character with skin colours, which leaves the pixels near those as they
## are, and with nothing for one with none, whose pixels then skip those sums.
const SHADER_CODE := """shader_type canvas_item;

uniform mat2 turn = mat2(1.0);
uniform vec3 curve = vec3(0.0, 1.0, 1.0);
uniform vec2 tint = vec2(0.0);
%s
const mat3 TO_YIQ = mat3(vec3(0.299, 0.596, 0.211), vec3(0.587, -0.274, -0.523), vec3(0.114, -0.322, 0.312));
const mat3 FROM_YIQ = mat3(vec3(1.0, 1.0, 1.0), vec3(0.956, -0.272, -1.106), vec3(0.621, -0.647, 1.703));

void fragment() {
	vec3 yiq = TO_YIQ * COLOR.rgb;
	float grey = (1.0 - smoothstep(0.0, 0.1, length(yiq.yz))) * smoothstep(0.05, 0.3, yiq.x) * (1.0 - smoothstep(0.75, 0.98, yiq.x));
	vec3 turned = FROM_YIQ * vec3(curve.x + curve.y * pow(max(yiq.x, 0.0), curve.z), turn * yiq.yz + tint * grey);
	float keep = 0.0;
%s	COLOR.rgb = clamp(mix(turned, COLOR.rgb, keep), 0.0, 1.0);
}
"""
## What [constant SHADER_CODE] has for a character with skin colours: the colours, and each pixel
## near one of them left as it is.
const SKIN_CODE := ["uniform vec3 skin[4];\n", """	for (int k = 0; k < 4; k++) {
		vec3 d = yiq - skin[k];
		d.x *= 0.4;
		keep = max(keep, 1.0 - smoothstep(%s, %s, length(d)));
	}
"""]

## Where an unused skin colour is put: so far from every colour that nothing is near it.
const NO_SKIN := Vector3(10.0, 10.0, 10.0)


## One variant as it applies to one character: what each of its colours turns into.
class Look:
	extends RefCounted
	## The variant ([constant VARIANTS]).
	var variant := ""
	## The turn round the colour wheel and how colourful colours are made, as a matrix on YIQ's I and
	## Q (its x and y columns, as [Transform2D] keeps them).
	var turn := Transform2D.IDENTITY
	## The lightness curve: Y becomes x + y * Y^z.
	var curve := Vector3(0.0, 1.0, 1.0)
	## What greys are given, in YIQ's I and Q.
	var tint := Vector2.ZERO
	## The skin colours left alone, in YIQ ([constant NO_SKIN] for none), always [constant
	## MOST_SKIN_COLOURS] of them.
	var skin := PackedVector3Array()
	# Colours worked out so far: Color -> Color (a drawn character has a few dozen).
	var _done := {}
	var _material: ShaderMaterial = null

	## [param colour] in this variant (its transparency kept).
	func apply(colour: Color) -> Color:
		var known: Variant = _done.get(colour)
		if known != null:
			return known
		var rgb := Vector3(colour.r, colour.g, colour.b)
		var yiq := ColourVariants.to_yiq(rgb)
		var iq := Vector2(yiq.y, yiq.z)
		var grey := (1.0 - smoothstep(0.0, 0.1, iq.length())) * smoothstep(0.05, 0.3, yiq.x) * (1.0 - smoothstep(0.75, 0.98, yiq.x))
		var light := curve.x + curve.y * pow(maxf(yiq.x, 0.0), curve.z)
		var colourful := turn.basis_xform(iq) + tint * grey
		var turned := ColourVariants.from_yiq(Vector3(light, colourful.x, colourful.y))
		var keep := 0.0
		for each in skin:
			var d := yiq - each
			d.x *= 0.4
			keep = maxf(keep, 1.0 - smoothstep(SKIN_NEAR, SKIN_FAR, d.length()))
		var out := turned.lerp(rgb, keep).clamp(Vector3.ZERO, Vector3.ONE)
		var result := Color(out.x, out.y, out.z, colour.a)
		if _done.size() < 1024:
			_done[colour] = result
		return result

	## The material that draws a picture in this look (made once, and kept with it).
	func material() -> ShaderMaterial:
		if _material == null:
			_material = ShaderMaterial.new()
			var skinned := skin[0] != ColourVariants.NO_SKIN
			_material.shader = ColourVariants.shader(skinned)
			_material.set_shader_parameter("turn", turn)
			_material.set_shader_parameter("curve", curve)
			_material.set_shader_parameter("tint", tint)
			if skinned:
				_material.set_shader_parameter("skin", skin)
		return _material


static var _shaders: Array[Shader] = [null, null]  # without skin, with skin
# The looks made so far: "<variant> <character's main colour> <skin colours>" -> Look, oldest first.
static var _looks := {}


## The menu's name for [param colour] ("" for the buddy's own colours).
static func shown_name(colour: String) -> String:
	return Labels.text("colour.own" if colour == "" else "colour." + colour)


## True if [param colour] is one of [constant VARIANTS] (or "", its own colours).
static func is_known(colour: String) -> bool:
	return colour == "" or colour in VARIANTS


## The variant [param colour] as it applies to [param character], or null for its own colours (or a
## variant it does not know). Made the first time it is asked for, then kept (at most
## [constant KEPT_LOOKS] of them; the one kept longest is let go of first).
static func look(colour: String, character: CharacterBase) -> Look:
	if colour == "" or not PARAMETERS.has(colour) or character == null:
		return null
	var main := character.main_colour
	var key := "%s %s %s" % [colour, main.to_html(), character.skin]
	var kept: Look = _looks.get(key)
	if kept != null:
		return kept
	if _looks.size() >= KEPT_LOOKS:
		_looks.erase(_looks.keys()[0])
	kept = make_look(colour, main, character.skin)
	_looks[key] = kept
	return kept


## The variant [param colour] for a character that is mostly [param main] (transparent: greys
## only) with skin of the colours [param skin_colours] (see [method look], which keeps them).
static func make_look(colour: String, main: Color, skin_colours: PackedColorArray) -> Look:
	var p: Array = PARAMETERS[colour]
	var target := deg_to_rad(float(p[0]))
	var main_yiq := to_yiq(Vector3(main.r, main.g, main.b))
	# A buddy with no colour of its own to speak of is not turned: its greys take the variant's.
	var angle := 0.0
	if main.a > 0.0 and Vector2(main_yiq.y, main_yiq.z).length() > 0.01:
		angle = target - atan2(main_yiq.z, main_yiq.y)
	var made := Look.new()
	made.variant = colour
	made.turn = Transform2D(angle, Vector2.ZERO).scaled(Vector2(float(p[1]), float(p[1])))
	made.curve = Vector3(float(p[2]), float(p[3]), float(p[4]))
	made.tint = Vector2.from_angle(target) * float(p[5])
	for each in skin_colours:
		if made.skin.size() < MOST_SKIN_COLOURS:
			made.skin.append(to_yiq(Vector3(each.r, each.g, each.b)))
	while made.skin.size() < MOST_SKIN_COLOURS:
		made.skin.append(NO_SKIN)
	return made


## [param colour] in the variant [param variant] of [param character] ("" leaves it as it is).
static func apply(colour: Color, variant: String, character: CharacterBase) -> Color:
	var chosen := look(variant, character)
	return chosen.apply(colour) if chosen != null else colour


## The shader the looks' materials use: [param skinned] for a character with skin colours, which it
## leaves as they are (each made once).
static func shader(skinned: bool = false) -> Shader:
	var which := 1 if skinned else 0
	if _shaders[which] == null:
		var made := Shader.new()
		made.code = SHADER_CODE % ([SKIN_CODE[0], SKIN_CODE[1] % [SKIN_NEAR, SKIN_FAR]] if skinned else ["", ""])
		_shaders[which] = made
	return _shaders[which]


## [param rgb] in YIQ: lightness (Y) and two colour axes (I: orange to blue, Q: purple to green).
static func to_yiq(rgb: Vector3) -> Vector3:
	return Vector3(_TO_YIQ[0].dot(rgb), _TO_YIQ[1].dot(rgb), _TO_YIQ[2].dot(rgb))


## [param yiq] back in RGB (see [method to_yiq]).
static func from_yiq(yiq: Vector3) -> Vector3:
	return Vector3(_FROM_YIQ[0].dot(yiq), _FROM_YIQ[1].dot(yiq), _FROM_YIQ[2].dot(yiq))


## The colour a picture is mostly, apart from its skin: the hue most of its colourful pixels have
## (in bins of 10 degrees round YIQ's colour plane, the commonest with those either side), at the
## average lightness and colour of the pixels within 15 degrees of it. From about [param samples]
## of its solid pixels, spread over [param image] (RGBA8; only its full-size pixels are read); pixels
## near one of [param skin_colours] and greys do not count. Transparent when there is almost no
## colour in it. (An average of all the colours would do for a buddy of one colour, but two colours
## opposite each other, as a red coat and green trousers are, would come to a grey.)
static func main_colour_of(image: Image, skin_colours: PackedColorArray, samples: int = 2000) -> Color:
	var w := image.get_width()
	var h := image.get_height()
	if w <= 0 or h <= 0 or image.get_format() != Image.FORMAT_RGBA8:
		return Color.TRANSPARENT
	var data := image.get_data()
	var skin := PackedVector3Array()
	for each in skin_colours:
		skin.append(to_yiq(Vector3(each.r, each.g, each.b)))
	var stride := maxi(1, floori(sqrt(float(w * h) / samples)))
	var bins := PackedFloat32Array()
	bins.resize(36)
	var hues := PackedFloat32Array()
	var colours := PackedVector3Array()
	var solid := 0
	for y in range(0, h, stride):
		for x in range(0, w, stride):
			var o := (y * w + x) * 4
			if data[o + 3] < 128:
				continue
			solid += 1
			var yiq := to_yiq(Vector3(data[o], data[o + 1], data[o + 2]) / 255.0)
			var chroma := Vector2(yiq.y, yiq.z).length()
			if chroma < 0.03 or _near(yiq, skin, SKIN_FAR):
				continue
			var hue := atan2(yiq.z, yiq.y)
			bins[int((hue + PI) / TAU * 36.0) % 36] += 1.0
			hues.append(hue)
			colours.append(yiq)
	if hues.size() * 10 < solid:
		return Color.TRANSPARENT  # (hardly any colour: a grey buddy)
	var peak := 0
	var best := -1.0
	for i in range(36):
		var around := bins[(i + 35) % 36] + bins[i] + bins[(i + 1) % 36]
		if around > best:
			best = around
			peak = i
	var centre := (peak + 0.5) / 36.0 * TAU - PI
	var sum := Vector3.ZERO
	var count := 0
	for i in range(hues.size()):
		if absf(angle_difference(hues[i], centre)) <= deg_to_rad(15.0):
			sum += colours[i]
			count += 1
	if count == 0:
		return Color.TRANSPARENT
	var rgb := from_yiq(sum / count).clamp(Vector3.ZERO, Vector3.ONE)
	return Color(rgb.x, rgb.y, rgb.z, 1.0)


## True if [param yiq] is within [param reach] of one of [param skin] (all in YIQ, the lightness
## counting for less: shading).
static func _near(yiq: Vector3, skin: PackedVector3Array, reach: float) -> bool:
	for each in skin:
		var d := yiq - each
		d.x *= 0.4
		if d.length() < reach:
			return true
	return false
