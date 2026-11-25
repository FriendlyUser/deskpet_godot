class_name DeskDancerApp
extends Node
## The app: owns everything the mates share (settings, characters, the beat clock and the
## dance party) and every mate on the desktop. This script is on the root node of
## [code]main.tscn[/code], the scene Godot starts with.
##
## How the pieces fit together:
## [br]- [AppSettings]: what is remembered between runs.
## [br]- [CharacterLibrary]: finds and loads characters (Remix, Kori, the user's own).
## [br]- [BeatClock] and [Conductor]: the music's beat and the dance party.
## [br]- [MateStage]: one per mate; a window with a [MateBrain] (what it does) and a
##   [MateView] (how it is drawn).

## Everything remembered between runs.
var settings := AppSettings.new()
## Every character the user can pick.
var library := CharacterLibrary.new()
## The shared beat.
var clock := BeatClock.new()
## The dance party.
var conductor: Conductor
## One stage per mate. The first one lives in the app's main window.
var stages: Array[MateStage] = []
## The options the app was started with.
var options: CommandLine

var _release_timer: Timer


func _ready() -> void:
	options = CommandLine.parse_current()
	Log.verbose = options.verbose
	if options.help:
		print(CommandLine.HELP_TEXT)
		get_tree().quit()
		return

	library.extra_folder = options.characters_folder
	if options.check_character != "":
		print(PackChecker.report_for_folder(options.check_character))
		get_tree().quit()
		return

	if Engine.is_embedded_in_editor():
		# Godot is showing the game inside the editor, where a see-through window that walks
		# about the desktop cannot work. Say how to switch that off, and stop there.
		_show_embedding_help()
		return

	library.scan()
	if options.fresh:
		settings = AppSettings.new()
		settings.persist = false
	else:
		settings = AppSettings.load_from_disk()
	if options.character != "":
		var only: Array[MateSettings] = []
		only.append(MateSettings.new(options.character))
		settings.mates = only
		settings.persist = false
	clock.set_bpm(settings.bpm)
	conductor = Conductor.new(clock)
	# The party dances only the moves that are switched on.
	conductor.pool = func() -> Array[DanceMove]: return settings.built_in_moves()

	_set_up_main_window()
	# Every so often, pictures that have not been shown for a while are let go of.
	_release_timer = Timer.new()
	_release_timer.wait_time = 10.0
	_release_timer.timeout.connect(func() -> void: library.release_unused_clips())
	add_child(_release_timer)
	_release_timer.start()

	# The mates are added once this node has finished starting up.
	_spawn_saved_mates.call_deferred()


## Explains, inside the editor's game view, how to let the mates out onto the desktop.
func _show_embedding_help() -> void:
	var background := ColorRect.new()
	background.color = Color("#1b1d3a")
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)
	var message := Label.new()
	message.text = "\n".join(PackedStringArray([
		"DeskDancer lives on your desktop, not inside the Godot editor.",
		"",
		"To let it out:",
		"1. Stop the project (F8).",
		"2. Click \"Game\" at the top of the editor.",
		"3. Open the menu at the right-hand end of the bar (three dots).",
		"4. Untick \"Embed Game on Next Play\".",
		"5. Press F5 again. The mate drops in at the bottom of your screen.",
	]))
	message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	message.set_anchors_preset(Control.PRESET_FULL_RECT)
	message.offset_left = 16.0
	message.offset_top = 12.0
	message.offset_right = -16.0
	add_child(message)
	print(message.text)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		quit()


## The app's own window becomes the first mate's stage: see-through, no frame, on top.
func _set_up_main_window() -> void:
	var root := get_window()
	root.transparent_bg = true
	root.transparent = true
	root.borderless = true
	root.unresizable = true
	root.unfocusable = true
	root.always_on_top = settings.always_on_top
	root.title = "DeskDancer"


func _spawn_saved_mates() -> void:
	var count := settings.mates.size()
	for i in range(count):
		var fraction := (i + 1.0) / (count + 1.0) if count > 1 else -1.0
		_spawn(settings.mates[i], fraction)


func _spawn(mate: MateSettings, fraction: float = -1.0) -> MateStage:
	var host: Window
	if stages.is_empty():
		host = get_window()
	else:
		host = Window.new()
		host.title = "DeskDancer"
		host.transparent = true
		host.transparent_bg = true
		host.borderless = true
		host.unresizable = true
		host.unfocusable = true
		host.always_on_top = settings.always_on_top
		host.size = Vector2i(64, 64)
		add_child(host)
	var stage := MateStage.new()
	stage.name = "Mate%d" % (stages.size() + 1)
	if host == get_window():
		add_child(stage)
	else:
		host.add_child(stage)
	stage.setup(self, host, mate)
	stage.place_on_screen(fraction)
	stages.append(stage)
	return stage


# ---- Commands (from the menus) ---------------------------------------------------------

## Adds another mate showing the character [param id].
func add_mate(id: String) -> void:
	var mate := MateSettings.new(id)
	settings.mates.append(mate)
	settings.save()
	_spawn(mate)


## Takes a mate off the desktop (there is always at least one left).
func remove_mate(stage: MateStage) -> void:
	if stages.size() <= 1:
		return
	settings.mates.erase(stage.settings)
	if stage.window == get_window():
		# The main window cannot close while the app runs, so it takes over the last mate
		# instead, and that mate's own window goes.
		var last: MateStage = stages[stages.size() - 1]
		stage.take_over_from(last)
		stages.erase(last)
		last.brain = null  # the main window's stage drives it now
		last.window.queue_free()
	else:
		stages.erase(stage)
		stage.window.queue_free()
	settings.save()


## Starts or stops the dance party.
func set_party(on: bool) -> void:
	conductor.set_party(on)


## Changes the tempo for every mate.
func set_tempo(bpm: float) -> void:
	settings.bpm = bpm
	clock.set_bpm(bpm)
	settings.save()


## Keeps the mates above other windows, or not.
func set_always_on_top(on: bool) -> void:
	settings.always_on_top = on
	for stage in stages:
		stage.window.always_on_top = on
	settings.save()


## Looks for characters again (after the user added or changed one) and reloads every mate's.
func reload_characters() -> void:
	library.scan()
	for stage in stages:
		stage.reload_character()


## Opens the user's characters folder in the file manager, creating it if needed.
func open_characters_folder() -> void:
	var path := CharacterLibrary.ensure_user_folder()
	var error := OS.shell_open(path)
	if error != OK:
		Log.error("Could not open the characters folder %s (%s)" % [path, error_string(error)])


## Shows a window with a report on every character: what was found, and what is wrong.
func show_character_report(near: MateStage) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = "DeskDancer characters"
	dialog.dialog_text = ""
	var text := TextEdit.new()
	text.text = PackChecker.report_for_library(library)
	text.editable = false
	text.custom_minimum_size = Vector2(760, 520)
	# A fixed-width font keeps the columns of the report lined up.
	var mono := SystemFont.new()
	mono.font_names = PackedStringArray(["Consolas", "Menlo", "DejaVu Sans Mono", "monospace"])
	text.add_theme_font_override("font", mono)
	dialog.add_child(text)
	dialog.confirmed.connect(dialog.queue_free)
	dialog.canceled.connect(dialog.queue_free)
	near.add_child(dialog)
	var screen := DisplayServer.get_primary_screen()
	var area := DisplayServer.screen_get_usable_rect(screen)
	dialog.popup(Rect2i(area.position + (area.size - Vector2i(800, 600)) / 2, Vector2i(800, 600)))


## Saves the settings and closes the app.
func quit() -> void:
	if conductor != null:
		settings.save()
	library.close_all()
	get_tree().quit()
