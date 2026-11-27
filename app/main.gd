class_name BuddyDesktopApp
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
##   inbox folder. Imports run in the background ([BackgroundJobs]) so the mates never stutter.
## [br]- Buddy Studio ([code]tools/buddy_studio.tscn[/code]): the Settings page and the tools for
##   making buddies, in a window of its own.
## [br]- [BeatClock] and [Conductor]: the music's beat and the dance party.
## [br]- [MateStage]: one per mate; a window with a [MateBrain] (what it does) and a
##   [MateView] (how it is drawn).
## [br]- [Platform]: what this device can do. On a phone the mates live inside the app's own
##   window, in a [MateRoom], and the Settings page fills the screen.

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
## Runs imports in the background. (Made once the app knows it is staying: a command-line
## job quits before it would be used.)
var jobs: BackgroundJobs
## The room the mates live in when they share the app's window (see [Platform]); null on a desktop.
var room: MateRoom

var _release_timer: Timer
var _inbox_timer: Timer
# True while the inbox is being checked, so two checks never overlap.
var _inbox_busy := false
# Buddy Studio while it is open, and what holds it: a Window on a computer, a layer drawn
# over the mates on a phone.
var _studio: Node
var _studio_holder: Node
# The frame rate while anything moves (the project's own, normally 60), and how long every
# mate has been quiet. See _process.
var _full_fps := 60
var _quiet_for := 0.0

## How long every mate must have been quiet before the frame rate drops, in seconds. (A short
## wait keeps it from going up and down when a mate pauses for a moment.)
const QUIET_AFTER := 0.5


func _ready() -> void:
	options = CommandLine.parse_current()
	if options.problem != "":
		# A slip on the command line stops here, with a non-zero exit code for scripts,
		# rather than starting the mates as if nothing had been asked for.
		printerr(options.problem + "\nTry --help for every option.")
		get_tree().quit(2)
		return
	# (An exported game given --verbose directly never sees it: Godot keeps that one for
	# itself. Asking Godot whether it is being verbose covers both.)
	Log.verbose = options.verbose or OS.is_stdout_verbose()
	Platform.force_inside = options.inside
	if options.help:
		print(CommandLine.HELP_TEXT + "\n" + Credits.line())
		get_tree().quit()
		return

	# Files from when the app had another name come along first, before anything is read.
	for brought in UserFiles.bring_old_files():
		Log.info("Brought over from an earlier version: %s" % brought)
	# The build's settings and labels come next: everything else reads them.
	if options.config_file != "" and not FileAccess.file_exists(options.config_file):
		printerr("--config: there is no file %s" % options.config_file)
		get_tree().quit(2)
		return
	BuddyConfig.use(BuddyConfig.load_all(options.config_file))
	library.extra_folder = options.characters_folder
	if options.is_batch():
		# A job for a script (adding buddies, exporting...): do it and quit, no mates.
		get_tree().quit(BatchCommands.run(options, library))
		return
	jobs = BackgroundJobs.new()
	add_child(jobs)
	if options.fresh:
		settings = AppSettings.new()
		settings.persist = false
	else:
		settings = AppSettings.load_from_disk()
	if options.studio:
		# Buddy Studio on its own (--studio): the same Studio as in the menu, in this window.
		_run_studio_only()
		return

	var inside := Platform.inside_window()
	if Engine.is_embedded_in_editor() and not inside:
		# Godot is showing the game inside the editor, where a see-through window that walks
		# about the desktop cannot work. Say how to switch that off, and stop there.
		_show_embedding_help()
		return

	library.scan()
	if options.character != "":
		var only: Array[MateSettings] = []
		only.append(MateSettings.new(options.character))
		settings.mates = only
		settings.persist = false
	clock.set_bpm(settings.bpm)
	conductor = Conductor.new(clock)
	_full_fps = int(ProjectSettings.get_setting("application/run/max_fps", 60))
	# The party dances only the moves that are switched on.
	conductor.pool = func() -> Array[DanceMove]: return settings.built_in_moves()

	if inside:
		_set_up_room()
	else:
		_set_up_main_window()
	# Every so often, pictures that have not been shown for a while are let go of.
	_release_timer = Timer.new()
	_release_timer.wait_time = 10.0
	_release_timer.timeout.connect(func() -> void: library.release_unused_clips())
	add_child(_release_timer)
	_release_timer.start()

	# The inbox: checked once now, then every few seconds if the settings say so. (Not on a
	# phone, where nobody else can put anything in the app's own folders.)
	var config := BuddyConfig.current()
	if config.inbox() != "" and not Platform.is_mobile():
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
## launchers in a finished build ("Open Buddy Studio.cmd" on Windows, "open-buddy-studio.sh" on
## Linux) pass, and which works on macOS with: open BuddyStudioDesktop.app --args --studio
func _run_studio_only() -> void:
	var window := get_window()
	StudioUI.make_window_ordinary(window, Labels.text("app.studio_title"), Vector2i(1280, 820))
	window.min_size = Vector2i(800, 560)
	add_child(_new_studio("settings", null, false))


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
	match what:
		NOTIFICATION_WM_CLOSE_REQUEST:
			quit()
		NOTIFICATION_WM_GO_BACK_REQUEST:
			# A phone's Back button closes whatever is on top: a menu or a message box, then
			# the Settings page, then the app.
			if _close_menus_and_messages():
				pass
			elif _studio != null:
				close_studio()
			else:
				quit()
		NOTIFICATION_APPLICATION_PAUSED:
			# A phone may close an app that is out of sight without telling it again.
			if conductor != null:
				settings.save()


## Draws at the full frame rate while anything moves, and at [member BuddyConfig.quiet_fps] once
## every mate has been quiet for [constant QUIET_AFTER] seconds: standing about, sitting or
## asleep, nothing held, no dance, no menu and no Buddy Studio. Most of what the app costs
## while it sits on the desktop all day is drawing its windows, so that roughly halves it.
func _process(delta: float) -> void:
	if stages.is_empty():
		return
	var quiet_fps := BuddyConfig.current().quiet_fps
	var lively := quiet_fps <= 0 or _studio != null
	if not lively:
		for stage in stages:
			if stage.wants_full_speed():
				lively = true
				break
	_quiet_for = 0.0 if lively else _quiet_for + delta
	var fps := _full_fps if _quiet_for < QUIET_AFTER else quiet_fps
	if _full_fps > 0 and fps > _full_fps:
		fps = _full_fps  # never faster than the project's own limit
	if Engine.max_fps != fps:
		Engine.max_fps = fps


## Closes every menu and message box that is open. Returns true if there was one.
func _close_menus_and_messages() -> bool:
	var closed := false
	for node in get_tree().root.find_children("*", "Window", true, false):
		var window := node as Window
		if not window.visible:
			continue
		if window is Popup:
			window.hide()
			closed = true
		elif window is AcceptDialog and not window is FileDialog:
			window.hide()
			(window as AcceptDialog).canceled.emit()  # (as if Cancel was pressed: it tidies itself away)
			closed = true
	return closed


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


## The app's own window becomes a room that every mate lives in (see [Platform]). On a
## computer (--inside) it is an ordinary window the shape of a phone.
func _set_up_room() -> void:
	var root := get_window()
	root.transparent_bg = false
	if not Platform.is_mobile():
		StudioUI.make_window_ordinary(root, Labels.app_name(), Vector2i(412, 892))
	root.content_scale_factor = Platform.ui_scale()
	# Menus and message boxes are drawn inside the room too, as a phone has no other windows.
	root.gui_embed_subwindows = true
	get_tree().quit_on_go_back = false  # (see _notification)
	room = MateRoom.new()
	room.settings_pressed.connect(func() -> void: open_studio("settings", stages[0] if not stages.is_empty() else null))
	add_child(room)


func _spawn_saved_mates() -> void:
	var count := settings.mates.size()
	for i in range(count):
		var fraction := (i + 1.0) / (count + 1.0) if count > 1 else -1.0
		_spawn(settings.mates[i], fraction)


func _spawn(mate: MateSettings, fraction: float = -1.0) -> MateStage:
	var host := get_window()
	if not stages.is_empty() and room == null:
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
	# Files dropped on the mate become a new buddy, which this mate then shows. (The window
	# can outlive the mate, when another mate takes it over or the mates share a room; then
	# the buddy goes to whichever mate comes first.)
	if host != get_window() or stages.size() == 1:
		var mate_ref: WeakRef = weakref(stage)
		host.files_dropped.connect(func(files: PackedStringArray) -> void:
			var onto: MateStage = mate_ref.get_ref()
			if onto == null and not stages.is_empty():
				onto = stages[0]
			import_files(files, onto))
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
	if room != null:
		# In a room the mates share one window, so only the mate goes.
		stages.erase(stage)
		stage.queue_free()
	elif stage.window == get_window():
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
	settings.save()
	apply_settings()


## Keeps the mates above other windows, or not.
func set_always_on_top(on: bool) -> void:
	settings.always_on_top = on
	settings.save()
	apply_settings()


## Passes on the settings that something other than [AppSettings] has to know about: the
## tempo to the clock, and "always on top" to the windows. (The rest are read from
## [member settings] as they are needed.) Called after any setting changed.
func apply_settings() -> void:
	if not is_equal_approx(clock.get_bpm(), clampf(settings.bpm, 40.0, 240.0)):
		clock.set_bpm(settings.bpm)
	if room == null:
		for stage in stages:
			stage.window.always_on_top = settings.always_on_top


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
		_open_folder(inbox)


func _open_folder(folder: String) -> void:
	var problem := Platform.open_folder(folder)
	if problem != "":
		Log.error(problem)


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
	jobs.run(func() -> Array: return BuddyImporter.process_inbox(inbox, dest, mode),
		func(results: Variant) -> void:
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
	jobs.run(func() -> Array: return BuddyImporter.import_paths(files, dest, BuddyImporter.Mode.NEW),
		func(results: Variant) -> void: _show_import_results(results, stage))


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
		StudioUI.tell(stage, Labels.text("app.import_title"), text)


## Asks for pictures, GIFs or .zip files to add as a buddy (Character > Add a buddy from a file...).
func choose_files_to_import(stage: MateStage) -> void:
	StudioUI.pick(stage, Labels.text("app.import_title"), FileDialog.FILE_MODE_OPEN_FILES, StudioUI.buddy_file_filters(),
		func(paths: PackedStringArray) -> void: import_files(paths, stage))


# ---- Buddy Studio and the Settings page ----------------------------------------------------

## Opens Buddy Studio on the tab called [param tab] ("settings", "buddies"...), or brings it to
## the front. [param stage] is the mate whose menu asked for it: the Settings page can change
## that mate's character and size.
##
## On a computer the Studio gets a window of its own, on the screen the mouse is on (so with
## several monitors it opens where the user is looking). On a phone, and in builds whose
## [BuddyConfig] hides the Studio, it is the Settings page alone. Whatever is made or changed
## in it shows up on the desktop straight away.
func open_studio(tab: String = "settings", stage: MateStage = null) -> void:
	if _studio != null:
		_studio.call("set_stage", stage)
		_studio.call("show_tab", tab)
		if _studio_holder is Window:
			StudioUI.bring_to_front(_studio_holder as Window)
		return
	var config := BuddyConfig.current()
	var compact := room != null or not config.studio_in_menu
	# A build that takes Settings out of the menu has Help left in it: that opens the help
	# alone. (A phone's Settings is a button in the room, so there it is always in reach.)
	var help_only := compact and room == null and not config.settings_in_menu
	_studio = _new_studio(tab, stage, compact)
	_studio.set("help_only", help_only)
	if room != null:
		var layer := CanvasLayer.new()
		layer.layer = 10  # above the mates
		layer.add_child(_studio)
		_studio_holder = layer
		add_child(layer)
	else:
		var window := Window.new()
		window.title = Labels.text("app.studio_title" if not compact else "app.help_title" if help_only else "app.settings_title")
		window.min_size = Vector2i(420, 480) if compact else Vector2i(800, 560)
		window.transparent = false
		window.transparent_bg = false
		window.always_on_top = false
		window.unfocusable = false
		window.add_child(_studio)
		window.close_requested.connect(close_studio)
		_studio_holder = window
		add_child(window)
		StudioUI.show_on_current_screen(window, Vector2i(560, 760) if compact else Vector2i(1280, 820))
	_studio.connect("close_requested", close_studio)
	_studio.connect("settings_changed", func(_what: String) -> void: apply_settings())
	_studio.connect("characters_changed", _rescan)
	Log.info("Settings opened")


## Opens the in-app help (Buddy Studio's Help tab; on a phone, the help behind the Settings
## page's Help button), on the page with this id: "" for the first page, "about" for About and
## credits. See [HelpPages].
func open_help(page_id: String = "", stage: MateStage = null) -> void:
	open_studio("help", stage)
	if _studio != null:
		_studio.call("show_help", page_id)


## Closes Buddy Studio (or the Settings page), if it is open.
func close_studio() -> void:
	if _studio_holder != null:
		_studio_holder.queue_free()
		Log.info("Settings closed")
	_studio = null
	_studio_holder = null


## Makes a Buddy Studio that works on this app's settings.
func _new_studio(tab: String, stage: MateStage, compact: bool) -> Node:
	var studio: Node = load("res://tools/buddy_studio.tscn").instantiate()
	studio.set("hosted", true)  # the build's settings, and any --config, are read already
	studio.set("compact", compact)
	studio.set("settings", settings)
	studio.set("stage", stage)
	studio.set("start_tab", tab)
	(studio.get("library") as CharacterLibrary).extra_folder = options.characters_folder
	return studio


## Shows a window with a report on every character: what was found, and what is wrong.
func show_character_report(near: MateStage) -> void:
	StudioUI.tell_report(near, Labels.text("app.report_title"), PackChecker.report_for_library(library))


## Saves the settings and closes the app.
func quit() -> void:
	if conductor != null:
		settings.save()
	# Imports still running are left to finish, so no buddy is left half-written.
	if jobs != null:
		jobs.finish_all()
	library.close_all()
	get_tree().quit()
