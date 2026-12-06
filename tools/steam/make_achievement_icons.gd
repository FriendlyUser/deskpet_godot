extends SceneTree
## Makes a 256 x 256 PNG icon for every achievement in config/achievements.json, ready to upload
## in Steamworks (App Admin > Stats & Achievements > Achievements: each achievement's "Achieved
## icon"; Steamworks can make the grey "Unachieved" one from it). They are a starting point
## made from Kori and Ember's own pictures; swap in drawn ones whenever you like. The folder is
## emptied of icons first, so that it holds one for each achievement in the list and no other.
## Run from the project folder:
## [codeblock]
## godot --headless -s tools/steam/make_achievement_icons.gd
## [/codeblock]
## The icons go in steam/achievement_icons/, which Godot leaves out of the game.

const OUT := "res://steam/achievement_icons"
const SIZE := 256
## Background colours, taken in turn.
const COLOURS := ["#3cf2ff", "#ff6fb5", "#ffd166", "#7cf29a", "#a78bfa", "#ff8a5b"]
## Achievements shown with a picture of their own rather than a buddy: id -> [picture, frames
## across it (the first is used)]. None that ships has one; a list of your own might, such as
## [code]"FIRST_COIN": ["res://art/fishing/coin_16x1.webp", 16][/code].
const OWN_PICTURES := {}


func _initialize() -> void:
	var achievements := Achievements.new()
	achievements.read_list(Achievements.LIST_FILE)
	var buddies: Array[Image] = []
	for id in ["kori", "ember"]:
		var image := StudioUI.thumbnail_image("res://characters".path_join(id), 150)
		if image != null:
			image.convert(Image.FORMAT_RGBA8)
			buddies.append(image)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	# (An icon of an achievement that is no longer in the list is not left behind.)
	for file in DirAccess.get_files_at(OUT):
		if file.get_extension() == "png":
			DirAccess.remove_absolute(ProjectSettings.globalize_path(OUT.path_join(file)))
	var made := 0
	for i in range(achievements.definitions.size()):
		var d := achievements.definitions[i]
		var picture: Image = buddies[i % buddies.size()] if not buddies.is_empty() else null
		if OWN_PICTURES.has(d.id):
			picture = _own_picture(OWN_PICTURES[d.id][0], OWN_PICTURES[d.id][1])
		var icon := _icon(Color(COLOURS[i % COLOURS.size()]), picture)
		if icon.save_png(ProjectSettings.globalize_path(OUT.path_join(d.id + ".png"))) == OK:
			made += 1
	print("Made %d icons in %s" % [made, ProjectSettings.globalize_path(OUT)])
	quit(0 if made == achievements.definitions.size() else 1)


## The first frame of the picture at [param path] ([param frames] frames side by side), made to
## fit the badge as the buddies do.
func _own_picture(path: String, frames: int) -> Image:
	var image := Image.new()
	if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(path)) != OK:
		return null
	image = image.get_region(Rect2i(0, 0, image.get_width() / frames, image.get_height()))
	image.convert(Image.FORMAT_RGBA8)
	var k := 150.0 / maxf(image.get_width(), image.get_height())
	image.resize(maxi(1, roundi(image.get_width() * k)), maxi(1, roundi(image.get_height() * k)), Image.INTERPOLATE_LANCZOS)
	return image


## A round badge: a soft glow of [param colour] on dark blue, a gold ring, and the buddy.
func _icon(colour: Color, buddy: Image) -> Image:
	var icon := Image.create_empty(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	var centre := Vector2(SIZE, SIZE) / 2.0
	var dark := Color("#1b1d3a")
	var gold := Color("#ffd166")
	for y in range(SIZE):
		for x in range(SIZE):
			var r := (Vector2(x, y) + Vector2(0.5, 0.5)).distance_to(centre) / (SIZE / 2.0)
			var c := dark.lerp(colour, clampf(1.0 - r * 1.1, 0.0, 1.0) * 0.75)
			if r > 0.90 and r <= 0.97:
				c = gold
			elif r > 0.97:
				c = dark.darkened(0.3)
			icon.set_pixel(x, y, c)
	if buddy != null:
		var at := Vector2i((SIZE - buddy.get_width()) / 2, (SIZE - buddy.get_height()) / 2 + 6)
		icon.blend_rect(buddy, Rect2i(Vector2i.ZERO, buddy.get_size()), at)
	return icon
