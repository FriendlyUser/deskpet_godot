extends Control
## TUTORIAL VIDEO: a scripted tour of Buddy Studio Desktop and Buddy Studio, made to be recorded with
## Godot's built-in Movie Maker. Re-render it whenever the app changes, so the video always
## shows the app as it is:
## [codeblock]
## sh tools/tutorial/render_video.sh path/to/godot
## [/codeblock]
## That script records it at 1280x800 (it puts movie_override.cfg in place as override.cfg for the
## run, because the project's own window is the small see-through mate window) and turns it into
## docs/tutorial.mp4 with ffmpeg. Open this scene and press F6 to watch the tour live instead.
## The scene quits by itself at the end.
##
## [b]How it works.[/b] [constant STEPS] is the script: each step has a caption, how long it
## lasts, and the name of a function below that sets the scene up. Time is counted from the
## frames themselves ([member _time]), not the clock on the wall, because Movie Maker draws
## frames as fast as it can, not in real time; the dancing buddies and the Preview tab follow
## that same time, so they stay on the beat in the video.
##
## It works on a scratch characters folder (user://_tutorial), so recording it never touches the
## buddies on this computer. To change the video, edit [constant STEPS] and the captions in it.

## The script: [function to call, seconds, caption]. Captions may use {app}, {author}, {email}.
const STEPS := [
	["_title", 5.0, ""],
	["_show_dancers", 6.0, "Eighteen buddies come with {app}: Panda, Remix the DJ, Kori the ice cube, Ember the fireball, Sherlock the detective, Dracula the vampire, Frankie the little monster, Twiga the baby giraffe, Kibo the baby gorilla..."],
	["_show_more_dancers", 6.0, "...Hana the anime girl, Pebble the penguin, Scarecrow and his crow, Jester the court jester, the Lightbulb, Lark the bard, Rowan the swordsman, Biscuit the corgi puppy and Mochi the calico cat."],
	["_more_dancing", 6.0, "On your desktop: click a buddy to say hello, double-click to dance, drag to carry it, right-click for the menu."],
	["_studio_settings", 5.0, "Buddy Studio: right-click a buddy > Character > Buddy Studio... Settings is its first tab."],
	["_studio_buddies", 5.0, "Buddies: every buddy, with its files checked. Make, import, copy, rename and delete them."],
	["_studio_import", 6.0, "Drop a picture or an animated GIF on a buddy (or here) and it becomes a new buddy."],
	["_studio_animations", 7.0, "Animations: set the grid, the speed and where the feet are, by pointing and clicking."],
	["_studio_preview", 7.0, "Preview: watch any buddy do anything it can do, at any size and tempo."],
	["_studio_export", 5.0, "Export GIF / PNG: any animation, or a recorded performance, as a GIF or PNG."],
	["_studio_ai", 5.0, "AI prompts for any image tool. Nothing is sent anywhere unless you add your own key."],
	["_studio_labels", 4.0, "Labels: rename or translate every word {app} shows."],
	["_studio_help", 4.0, "Help inside the app, with every folder on your own computer."],
	["_studio_about", 4.0, "About and credits."],
	["_end", 6.0, ""],
]

## Where the tour keeps its buddies (deleted again at the end).
const SCRATCH := "user://_tutorial"
const GIF := "res://tests/fixtures/external_encoder.gif"

var _time := 0.0
var _step := -1
var _step_end := 0.0
var _caption: Label
var _caption_panel: PanelContainer
var _card: Control       # the title and end cards
var _stage: Control      # the dancing buddies
var _studio: Control     # Buddy Studio
var _clock := BeatClock.new()
var _dancers: Array[MateBrain] = []
var _characters: Array[CharacterBase] = []
var _library: CharacterLibrary   # where the dancers come from (every animation loaded up front)
var _conductor: Conductor

## The buddies on the stage: the first nine, then the other nine.
const FIRST_DANCERS := ["panda", "remix", "kori", "ember", "sherlock", "dracula", "frankie", "twiga", "kibo"]
const MORE_DANCERS := ["hana", "pebble", "scarecrow", "jester", "lightbulb", "lark", "rowan", "biscuit", "mochi"]
var _frame := CharacterFrame.new()


func _ready() -> void:
	# A scratch characters folder, so the tour never changes the buddies on this computer.
	_remove_tree(SCRATCH)
	var config := BuddyConfig.new()
	config.characters_search = PackedStringArray([SCRATCH.path_join("characters"), "res://characters"])
	config.characters_save_to = SCRATCH.path_join("characters")
	config.inbox_enabled = false
	config.exports_folder = SCRATCH.path_join("exports")
	BuddyConfig.use(config)
	StudioUI.make_window_ordinary(get_window(), Labels.text("app.studio_title"), Vector2i(1280, 800))
	_clock.time_source = func() -> float: return _time
	# Buddy Studio asks Steam about Workshop buddies. As in the app, one SteamService lives in
	# the scene (so it goes when the scene does) and is the one everything asks.
	var steam := SteamService.new()
	steam.name = "Steam"
	add_child(steam)
	SteamService.use(steam)

	var background := ColorRect.new()
	background.color = StudioUI.BACKGROUND
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)

	# The caption bar along the bottom, above everything else.
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	_caption_panel = PanelContainer.new()
	_caption_panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_caption_panel.offset_top = -86
	# A caption that needs a third line makes the bar taller upwards, not off the bottom.
	_caption_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.06, 0.12, 0.88)
	style.content_margin_left = 28
	style.content_margin_right = 28
	style.content_margin_top = 14
	style.content_margin_bottom = 14
	_caption_panel.add_theme_stylebox_override("panel", style)
	layer.add_child(_caption_panel)
	_caption = Label.new()
	_caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_caption.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_caption.add_theme_font_size_override("font_size", 24)
	_caption.add_theme_color_override("font_color", Color.WHITE)
	_caption_panel.add_child(_caption)
	_next_step()


func _process(delta: float) -> void:
	_time += delta
	for brain in _dancers:
		brain.update(delta)
	if _stage != null:
		_stage.queue_redraw()
	if _time >= _step_end:
		_next_step()


func _next_step() -> void:
	_step += 1
	if _step >= STEPS.size():
		_finish()
		return
	var step: Array = STEPS[_step]
	_step_end = _time + float(step[1])
	var caption := str(step[2]).format({"app": Labels.app_name(), "author": Credits.AUTHOR, "email": Credits.EMAIL})
	_caption.text = caption
	_caption_panel.visible = caption != ""
	call(str(step[0]))


func _finish() -> void:
	set_process(false)
	for character in _characters:
		character.close()
	if _studio != null:
		_studio.queue_free()
	_remove_tree(SCRATCH)
	BackgroundWork.stop()  # (Godot cannot quit while background work is queued)
	get_tree().quit()


# ---- The steps -------------------------------------------------------------------------------

func _title() -> void:
	_card = _make_card(Labels.app_name(), "A quick tour",
		"Made by %s" % Credits.AUTHOR)


func _show_dancers() -> void:
	_clear_card()
	var canvas := Control.new()
	canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	# Bound to its own canvas, so a last redraw after it is taken away cannot go astray.
	canvas.draw.connect(_draw_stage.bind(canvas))
	add_child(canvas)
	_stage = canvas
	_library = CharacterLibrary.new()
	_library.clips_on_demand = false  # every animation ready before the first frame
	_library.workshop = []
	_library.scan()
	_conductor = Conductor.new(_clock)
	_place_dancers(FIRST_DANCERS)
	_dance(["", "twirl", "", "", "", "", "", "", ""])  # Remix twirls; the others dance their own way, in step


func _show_more_dancers() -> void:
	_place_dancers(MORE_DANCERS)
	_dance(["", "", "", "", "", "", "", "", ""])


func _more_dancing() -> void:
	# Each one's own dance.
	_dance(["dance_twirl", "dance_fish_snack", "dance_hoedown", "dance_juggling_act", "dance_disco_glow", "dance_jig",
			"dance_whirlwind", "dance_good_dog", "dance_lucky_cat"])


## Puts the buddies [param ids] on the stage, side by side, in place of the ones there.
func _place_dancers(ids: Array) -> void:
	for character in _characters:
		character.close()
	_characters.clear()
	_dancers.clear()
	var settings := AppSettings.new()
	settings.persist = false
	settings.wander = false
	settings.auto_dance = false
	for i in range(ids.size()):
		var character := _library.load_character(ids[i])
		_characters.append(character)
		var rng := RandomNumberGenerator.new()
		rng.seed = 11 + i
		var brain := MateBrain.new(_clock, _conductor, settings, character, rng)
		# Side by side across the stage (with a margin, for a tail or a cape at either end), as
		# tall as leaves each of them room (117 pixels nine at a time).
		brain.height = minf(190.0, 1050.0 / ids.size())
		brain.left_x = 0.0
		brain.right_x = 1280.0
		brain.top_y = 0.0
		brain.floor_y = 600.0
		brain.place(50.0 + 1180.0 * (i + 0.5) / ids.size(), 600.0)
		# A buddy whose picture looks to the left (Hana, Biscuit) is shown as its picture has it.
		brain.facing = character.natural_facing
		brain.wake()
		_dancers.append(brain)


func _studio_settings() -> void:
	_dancers.clear()
	if _stage != null:
		_stage.queue_free()
		_stage = null
	_studio = load("res://tools/buddy_studio.tscn").instantiate()
	_studio.set("hosted", true)
	var settings := AppSettings.new()
	settings.persist = false
	_studio.set("settings", settings)
	add_child(_studio)
	_studio.call("show_tab", "settings")


func _studio_buddies() -> void:
	_studio.call("select_id", "kori")
	_studio.call("show_tab", "buddies")


func _studio_import() -> void:
	# The test GIF, under a friendlier name: the new buddy is named after its file.
	var file := ProjectSettings.globalize_path(SCRATCH.path_join("Sparky.gif"))
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	DirAccess.copy_absolute(ProjectSettings.globalize_path(GIF), file)
	_studio.call("add_paths", PackedStringArray([file]))


func _studio_animations() -> void:
	_studio.call("select_id", "kori")
	_studio.call("show_tab", "animations")
	var editor: Node = _studio.call("tab", "animations")
	var keys: Array = editor.get("_keys")
	var walk := keys.find("walk")
	if walk >= 0:
		(editor.get("_clip_list") as ItemList).select(walk)
		editor.call("_on_clip_selected", walk)
	editor.call("_toggle_play")


func _studio_preview() -> void:
	_studio.call("select_id", "ember")
	_studio.call("show_tab", "preview")
	var preview: Node = _studio.call("tab", "preview")
	# Follow the tour's clock, so the dancing keeps the beat in the recording.
	(preview.get("clock") as BeatClock).time_source = func() -> float: return _time
	var actions := preview.get("_action_list") as OptionButton
	# The list holds the actions, a separator, then the dances.
	var first_dance: int = (preview.get_script() as Script).get_script_constant_map()["ACTIONS"].size() + 1
	if actions.item_count > first_dance:
		actions.select(first_dance)
		preview.call("_on_action_selected", first_dance)


func _studio_export() -> void:
	_studio.call("show_tab", "export")


func _studio_ai() -> void:
	_studio.call("select_id", "kori")
	_studio.call("show_tab", "ai")
	var ai: Node = _studio.call("tab", "ai")
	if ai != null:
		ai.call("_write_prompt")


func _studio_labels() -> void:
	_studio.call("show_tab", "labels")


func _studio_help() -> void:
	_studio.call("show_help", "01-getting-started")


func _studio_about() -> void:
	_studio.call("show_help", HelpPages.ABOUT_ID)


func _end() -> void:
	if _studio != null:
		_studio.queue_free()
		_studio = null
	_card = _make_card("Make it your own",
		"Help inside the app  ·  docs/TUTORIALS.md  ·  docs/EXTENDING.md",
		"Made by %s  ·  %s" % [Credits.AUTHOR, Credits.EMAIL])


# ---- Drawing ------------------------------------------------------------------------------------

## Starts each dancer on a move: a built-in move's id, or "" for the buddy's own first dance.
## Starts each dancer on [param moves] (one each, in order): a built-in move's id, one of its
## own dances by clip name ("dance_jig"), or "" for its first one.
func _dance(moves: Array) -> void:
	for i in range(_dancers.size()):
		var brain := _dancers[i]
		var wanted: String = moves[i] if i < moves.size() else ""
		var chosen: DanceMove = brain.all_moves()[0]
		if wanted.begins_with("dance"):
			for move in brain.all_moves():
				if move.clip == wanted:
					chosen = move
		elif wanted != "":
			chosen = Moves.find(wanted)
		var list: Array[DanceMove] = []
		for n in range(8):
			list.append(chosen)
		brain.start_dance(list)


## The dancers on a soft night-sky floor, drawn the way the desktop draws them.
func _draw_stage(canvas: Control) -> void:
	var area := canvas.size
	var top := Color("#1b1d3a")
	var bottom := Color("#3a2f6b")
	canvas.draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(area.x, 0), area, Vector2(0, area.y)]),
		PackedColorArray([top, top, bottom, bottom]))
	canvas.draw_line(Vector2(0, 600), Vector2(area.x, 600), Color(1, 1, 1, 0.18), 2.0)
	for i in range(_dancers.size()):
		var brain := _dancers[i]
		var character := _characters[i]
		var feet := Vector2(brain.foot_x, brain.foot_y)
		MateRenderer.draw_floor(canvas, Vector2(feet.x, brain.floor_y), brain.height, character.aspect_ratio,
			brain.body.y, brain.energy, brain.beat)
		_frame.clip = brain.clip()
		_frame.clip_time = brain.clip_time
		_frame.limbs = brain.limbs
		_frame.time = brain.time
		_frame.beat = brain.beat
		_frame.energy = brain.energy
		_frame.trail = brain.trail
		MateRenderer.draw_character(canvas, character, brain.height, feet, brain.body, brain.facing, _frame)
		for p in brain.particles.items:
			MateRenderer.draw_particle(canvas, p, Vector2(p.x, p.y), brain.height)


## A full-screen card with a big title and two lines under it.
func _make_card(title: String, line_1: String, line_2: String) -> Control:
	_clear_card()
	var card := VBoxContainer.new()
	card.set_anchors_preset(Control.PRESET_FULL_RECT)
	card.alignment = BoxContainer.ALIGNMENT_CENTER
	card.add_theme_constant_override("separation", 18)
	for entry in [[title, 56, StudioUI.ACCENT], [line_1, 28, StudioUI.TEXT], [line_2, 22, StudioUI.MUTED]]:
		var label := Label.new()
		label.text = entry[0]
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size", entry[1])
		label.add_theme_color_override("font_color", entry[2])
		card.add_child(label)
	add_child(card)
	return card


func _clear_card() -> void:
	if _card != null:
		_card.queue_free()
		_card = null


static func _remove_tree(path: String) -> void:
	var access := DirAccess.open(path)
	if access == null:
		return
	access.include_hidden = true
	for file in access.get_files():
		DirAccess.remove_absolute(path.path_join(file))
	for sub in access.get_directories():
		_remove_tree(path.path_join(sub))
	DirAccess.remove_absolute(path)
