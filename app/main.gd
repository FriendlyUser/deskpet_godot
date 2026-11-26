class_name DeskDancerApp
extends Node
## The app: owns everything the mates share (settings, characters, the beat clock and the
## dance party) and every mate on the desktop. This script is on the root node of
## [code]main.tscn[/code], the scene Godot starts with.
##
## How the pieces fit together:
## [br]- [BuddyConfig] and [Labels]: the build's settings (where buddies live, the inbox...) and
##   every text the app shows. Both are read from config/ first thing.
## [br]- [AppSettings]: what is remembered between runs.
## [br]- [CharacterLibrary]: finds and loads characters (Remix, Kori, the user's own).
## [br]- [BuddyImporter]: adds buddies dropped on a mate, chosen from the menu, or left in the
##   inbox folder. Imports run on a background thread so the mates never stutter.
## [br]- Buddy Studio ([code]tools/buddy_studio.tscn[/code]): opens in a window of its own.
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
var _inbox_timer: Timer
var _studio_window: Window

# Imports running on a background thread: each is {"task": id, "results": [Array], "done": Callable}.
var _jobs: Array[Dictionary] = []
# True while the inbox is being checked, so two checks never overlap.
var _inbox_busy := false


func _ready() -> void:
	options = CommandLine.parse_current()
	Log.verbose = options.verbose
	if options.help:
		print(CommandLine.HELP_TEXT)
		get_tree().quit()
		return

	# The build's settings and labels come first: everything else reads them.
	BuddyConfig.use(BuddyConfig.load_all(options.config_file))
	library.extra_folder = options.characters_folder
	if options.is_batch():
		# A job for a script (adding buddies, exporting...): do it and quit, no mates.
		get_tree().quit(BatchCommands.run(options, library))
		return
	if options.studio:
		# Buddy Studio on its own (--studio): the same Studio as in the menu, in this window.
		_run_studio_only()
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

	# The inbox: checked once now, then every few seconds if the settings say so.
	var config := BuddyConfig.current()
	if config.inbox() != "":
		check_inbox()
		if config.inbox_watch_seconds > 0.0:
			_inbox_timer = Timer.new()
			_inbox_timer.wait_time = maxf(config.inbox_watch_seconds, 1.0)
			_inbox_timer.timeout.connect(check_inbox)
			add_child(_inbox_timer)
			_inbox_timer.start()

	# The mates are added once this node has finished starting up.
	_spawn_saved_mates.call_deferred()


## Shows Buddy Studio in the app's own window instead of the mates. Used by --studio, which the
## launchers in a finished build ("DeskDancer Studio.cmd" on Windows, "deskdancer-studio.sh" on
## Linux) pass, and which works on macOS with: open DeskDancer.app --args --studio
func _run_studio_only() -> void:
	var window := get_window()
	StudioUI.make_window_ordinary(window, Labels.text("app.studio_title"), Vector2i(1280, 820))
	window.min_size = Vector2i(800, 560)
	var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
	studio.set("hosted", true)  # the settings, and any --config, are read already
	(studio.get("library") as CharacterLibrary).extra_folder = options.characters_folder
	add_child(studio)


## Explains, inside the editor's game view, how to let the mates out onto the desktop.
func _show_embedding_help() -> void:
	var background := ColorRect.new()
	background.color = Color("#1b1d3a")
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)
	var message := Label.new()
	message.text = Labels.text("app.embedded_help")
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


## Finishes background imports: hands their results to whoever asked, on the main thread.
func _process(_delta: float) -> void:
	for job in _jobs.duplicate():
		if WorkerThreadPool.is_task_completed(job["task"]):
			WorkerThreadPool.wait_for_task_completion(job["task"])
			_jobs.erase(job)
			var done: Callable = job["done"]
			done.call(job["results"])


## Runs [param work] (which returns an Array of [BuddyImporter.Result]) on a background thread,
## then calls [param done] with those results on the main thread.
func _run_in_background(work: Callable, done: Callable) -> void:
	var job := {"results": [], "done": done}
	job["task"] = WorkerThreadPool.add_task(func() -> void:
		(job["results"] as Array).append_array(work.call()), false, "Import buddies")
	_jobs.append(job)


## The app's own window becomes the first mate's stage: see-through, no frame, on top.
func _set_up_main_window() -> void:
	var root := get_window()
	root.transparent_bg = true
	root.transparent = true
	root.borderless = true
	root.unresizable = true
	root.unfocusable = true
	root.always_on_top = settings.always_on_top
	root.title = Labels.app_name()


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
		host.title = Labels.app_name()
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
	# Files dropped on the mate become a new buddy, which this mate then shows.
	host.files_dropped.connect(func(files: PackedStringArray) -> void: import_files(files, stage))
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
## The inbox is checked too.
func reload_characters() -> void:
	_rescan()
	check_inbox()


func _rescan() -> void:
	library.scan()
	for stage in stages:
		stage.reload_character()


## Opens the user's characters folder in the file manager, creating it if needed.
func open_characters_folder() -> void:
	_open_folder(CharacterLibrary.ensure_user_folder())


## Opens the inbox folder in the file manager, creating it if needed.
func open_inbox_folder() -> void:
	var inbox := BuddyConfig.current().inbox()
	if inbox != "":
		BuddyImporter.ensure_inbox(inbox)
		_open_folder(ProjectSettings.globalize_path(inbox))


func _open_folder(path: String) -> void:
	var error := OS.shell_open(path)
	if error != OK:
		Log.error("Could not open the folder %s (%s)" % [path, error_string(error)])


# ---- Adding buddies --------------------------------------------------------------------

## Adds whatever is in the inbox folder, in the background. Buddies that were added show up in
## the menu straight away; anything that could not be added is in the inbox's _failed folder.
func check_inbox() -> void:
	var config := BuddyConfig.current()
	var inbox := config.inbox()
	if inbox == "" or _inbox_busy:
		return
	_inbox_busy = true
	var dest := CharacterLibrary.save_folder()
	var mode := BatchCommands.mode_from_text(config.inbox_mode)
	_run_in_background(func() -> Array: return BuddyImporter.process_inbox(inbox, dest, mode),
		func(results: Array) -> void:
			_inbox_busy = false
			var added := false
			for result: BuddyImporter.Result in results:
				if result.ok:
					added = true
					Log.info(result.summary())
				else:
					Log.error("Inbox: " + result.summary())
			if added:
				_rescan())


## Adds [param files] (pictures, GIFs, folders, .zip files) as buddies in the background, then
## switches [param stage]'s mate to the first one added. Problems are shown in a message box.
func import_files(files: PackedStringArray, stage: MateStage) -> void:
	if not BuddyConfig.current().accept_dropped_files or files.is_empty():
		return
	var dest := CharacterLibrary.save_folder()
	_run_in_background(func() -> Array: return BuddyImporter.import_paths(files, dest, BuddyImporter.Mode.NEW),
		func(results: Array) -> void: _show_import_results(results, stage))


func _show_import_results(results: Array, stage: MateStage) -> void:
	var added := PackedStringArray()
	var problems := PackedStringArray()
	var first_id := ""
	for result: BuddyImporter.Result in results:
		if result.ok:
			added.append(result.display_name)
			if first_id == "":
				first_id = result.id
			Log.info(result.summary())
		else:
			problems.append(result.summary())
			Log.error(result.summary())
	if first_id != "":
		_rescan()
		if is_instance_valid(stage) and stage.brain != null:
			stage.set_character(first_id)
			stage.brain.poke()
	if not problems.is_empty() and is_instance_valid(stage):
		var text := Labels.text("app.import_failed", {"reason": "\n\n".join(problems)})
		if not added.is_empty():
			text = Labels.text("app.import_done", {"names": ", ".join(added)}) + "\n\n" + text
		_message(stage, Labels.text("app.import_title"), text)


## Asks for pictures, GIFs or .zip files to add as a buddy (Character > Add a buddy from a file...).
func choose_files_to_import(stage: MateStage) -> void:
	var dialog := FileDialog.new()
	dialog.title = Labels.text("app.import_title")
	dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILES
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.use_native_dialog = true
	dialog.filters = PackedStringArray(["*.png, *.gif, *.zip, *.webp, *.jpg, *.jpeg ; Pictures, GIFs and ZIP files"])
	dialog.files_selected.connect(func(paths: PackedStringArray) -> void:
		dialog.queue_free()
		import_files(paths, stage))
	dialog.canceled.connect(dialog.queue_free)
	stage.add_child(dialog)
	dialog.popup_centered(Vector2i(900, 600))


## A simple message box near [param stage].
func _message(stage: MateStage, title: String, text: String) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = title
	dialog.dialog_text = text
	dialog.confirmed.connect(dialog.queue_free)
	dialog.canceled.connect(dialog.queue_free)
	stage.add_child(dialog)
	dialog.popup_centered()


## Opens Buddy Studio in a window of its own (or brings it to the front), on the screen the
## mouse is on, so with several monitors it opens where the user is looking. Closing it reloads
## the characters, so whatever was made or changed in it shows up straight away.
func open_studio() -> void:
	if _studio_window != null and is_instance_valid(_studio_window):
		StudioUI.bring_to_front(_studio_window)
		return
	var window := Window.new()
	window.title = Labels.text("app.studio_title")
	window.min_size = Vector2i(800, 560)
	window.transparent = false
	window.transparent_bg = false
	window.always_on_top = false
	window.unfocusable = false
	var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
	studio.set("hosted", true)
	window.add_child(studio)
	window.close_requested.connect(func() -> void:
		window.queue_free()
		_studio_window = null
		_rescan())
	add_child(window)
	StudioUI.show_on_current_screen(window, Vector2i(1280, 820))
	_studio_window = window


## Shows a window with a report on every character: what was found, and what is wrong.
func show_character_report(near: MateStage) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = Labels.text("app.report_title")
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
	# Imports still running are left to finish, so no buddy is left half-written.
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job["task"])
	_jobs.clear()
	library.close_all()
	get_tree().quit()
