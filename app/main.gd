class_name BuddyDesktopApp
extends Node
## The app: owns everything the mates share (settings, characters, the beat clock and the
## dance party) and every mate on the desktop. This script is on the root node of
## [code]main.tscn[/code], the scene [code]boot.tscn[/code] goes on to as Godot starts (see
## [code]app/boot.gd[/code] for why there are two).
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
## [br]- [MeetUps]: the mates on the desktop, which meet up now and then to dance together.
## [br]- [MateStage]: one per mate; a window with a [MateBrain] (what it does) and a
##   [MateView] (how it is drawn). [MateCrowd] lets mates on the same screen bump into each other.
## [br]- [BreakReminders]: each buddy, now and then, reminds the user to take a break.
## [br]- [Timers]: a timer or a focus session on a mate, counting down above it, ringing when it is up.
## [br]- [Reminders]: the user's own timers and dates, and the calendars they added: a mate holds
##   up a note when one is due ([ReminderPrompt]); [RemindersView] is the window with the calendar.
## [br]- [Sounds]: the short sound a reminder, a timer or a break plays, each in a copy of the app
##   started for it alone ([SoundHelper], through [code]boot.tscn[/code]).
## [br]- [Platform]: what this device can do. On a phone the mates live inside the app's own
##   window, in a [MateRoom], and the Settings page fills the screen.
## [br]- [Achievements] and [SteamService]: goals reached by living with the buddies, and, on
##   Steam, Steam's achievements, rich presence and Workshop. Steam is optional: without the
##   GodotSteam add-on or an App ID, it is simply off.
## [br]- [TrayIcon] and [Autostart]: the icon by the clock, and starting when the user logs in.
## [br]- [FullscreenWatch] and [DesktopInfo]: getting out of the way of a full-screen game or
##   video, what the rest of the desktop is doing, and keeping the mates out of the taskbar (from
##   the DesktopWatch extension).
## [br]- [Labels]: every text, in the language the user picked (or the computer's).
## [br]- The frame-rate governor ([method choose_frame_rate]): a buddy is on screen all day, so
##   the app draws only as often as what is on screen needs.

## Everything remembered between runs.
var settings := AppSettings.new()
## Every character the user can pick.
var library := CharacterLibrary.new()
## The shared beat.
var clock := BeatClock.new()
## The dance party.
var conductor: Conductor
## The mates on the desktop, for meeting up and dancing together.
var meet_ups: MeetUps
## The break reminders (null until the mates are on the desktop, and while the build has none:
## see [method break_reminders]).
var breaks: BreakReminders
## The timers and focus sessions (null until the mates are on the desktop, and while the build has
## none: see [method mate_timers]).
var timers: Timers
## The user's reminders and calendars, and the mate that says them (null in a build without
## them: see [method reminders]).
var remind: Reminders
## What plays the sound of a reminder, a timer or a break ([Sounds]). Always there: whether
## anything is heard is its own business ([method Sounds.is_on]).
var sounds: Sounds
## The reminders' notifications on a phone ([PhoneNotifications]); null until the app has started.
var phone_notifications: PhoneNotifications
## The Reminders window ([RemindersView]) while it is open, and the window or layer it is in.
var reminders_view: RemindersView
var _reminders_holder: Node
## One stage per mate. The first one lives in the app's main window.
var stages: Array[MateStage] = []
## The options the app was started with.
var options: CommandLine
## Runs imports in the background. (Made once the app knows it is staying: a command-line
## job quits before it would be used.)
var jobs: BackgroundJobs
## The room the mates live in when they share the app's window (see [Platform]); null on a desktop.
var room: MateRoom
## Steam (switched off when the app is not on Steam).
var steam: SteamService
## The player's achievements.
var achievements: Achievements
## The icon by the clock (null where the system has none).
var tray: TrayIcon
## Watches for full-screen games and videos (null where that cannot be seen).
var fullscreen: FullscreenWatch
## The other programs' windows the mates can perch on ([Perches]), or null: inside a room, where they
## cannot be seen ([method Perches.supported]), or with perching switched off ([Features] "perching").
var perches: Perches
## The game of hide and seek going on, or null ([HideAndSeek]; shown by a [HideAndSeekView]).
var hide_and_seek: HideAndSeek
## The mates' race ([RaceView]) while its window is open, or null.
var race_view: RaceView
var _race_holder: Node
var _seek_view: HideAndSeekView
## Every mate fishing ([Fishing]), and what has been fished out and lies about ([FishingCatch]),
## both shown by a [FishingView] while there are any.
var fishing: Array[Fishing] = []
var catches: Array[FishingCatch] = []
var _fishing_view: FishingView

var _release_timer: Timer
var _minute_timer: Timer
var _presence_timer: Timer
var _frame_rate_timer: Timer
var _taskbar_timer: Timer
var _settings_timer: Timer
# The brain that last did something, so an achievement is shown by the mate that earned it. (A
# weak reference: it never keeps a brain whose mate has been taken away.)
var _last_active: WeakRef = null
var _inbox_timer: Timer
# True while the inbox is being checked, so two checks never overlap.
var _inbox_busy := false
# Buddy Studio while it is open, and what holds it: a Window on a computer, a layer drawn
# over the mates on a phone.
var _studio: Node
var _studio_holder: Node
# Buddy Studio when it is the whole app (--studio): closing the window asks it first.
var _studio_only: Node
# The frame the mates last bumped into each other in (see bump_mates).
var _bumped_frame := -1
# True while the dance party asked for on the command line (--dance) is on: nobody started it,
# so what the mates dance in it is not counted towards the achievements.
var _party_from_options := false
# --fish: the mate to send fishing once it has landed (every mate drops in from above as the app
# starts). And --fish-soon: bites come ten times as soon for the whole run, so nothing caught in it
# counts towards the achievements.
var _fish_once_landed: MateStage
var _quick_bites := false
# While one thing done counts towards several achievements at once ([method _count_together]), and
# the stage that has told one unlocked by it: a second is told after the first, not in its place.
var _counting_together := false
var _told_together: MateStage
# The fastest screen's refresh rate, once looked up (see _fastest_refresh); -1 until then.
var _refresh := -1.0
# What "Float over apps" was set to when the app last acted on it, so that saving another
# setting does not start or stop the floating mate again (see apply_settings).
var _background_was := false
# True after Android's settings for drawing over other apps were opened for the user: coming
# back with it allowed carries on what was asked for (the mate starts and the app leaves).
var _asked_for_overlay := false


func _ready() -> void:
	# Godot's own ways out (--quit-after, a script's quit) skip quit_now(); the root window going
	# is the last the app hears of them, and the background work must stop then too.
	get_tree().root.tree_exiting.connect(_on_shutting_down)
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
	if options.play_sound != "":
		# A copy of the app started to play one sound and quit (see SoundHelper, and Sounds, which
		# starts it): nothing else of the app is started in it.
		set_process(false)
		var helper := SoundHelper.new()
		helper.name = "SoundHelper"
		helper.path = options.play_sound
		helper.volume = options.volume
		add_child(helper)
		return
	Platform.force_inside = options.inside
	if options.help:
		# (Only the options for what the build has: --fish in a build without fishing does nothing.)
		print(CommandLine.help_text(BuddyConfig.load_all(options.config_file)) + "\n" + Credits.line())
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
		var code := BatchCommands.run(options, library)
		_finish_background_work()
		get_tree().quit(code)
		return
	jobs = BackgroundJobs.new()
	add_child(jobs)
	if options.fresh:
		settings = AppSettings.new()
		settings.persist = false
	else:
		settings = AppSettings.load_from_disk()
	# (The floating mate, on Android, is started or stopped only when this changes.)
	_background_was = settings.background_mate
	Engine.max_fps = settings.fps_limit()
	# Draw a frame only when something on screen changed. A mate that stands still is then not
	# drawn again (see MateStage and MatePicture), Buddy Studio only when something in it
	# changes (DrawWhenChanged), and the system is not asked to put an unchanged window on the
	# screen again (on Windows each new frame of a see-through window makes the desktop
	# compositor redo it).
	# Not on phones and tablets: there the app stopped answering touches with it on (the
	# Android try-out in CI, Godot 4.8), and the frame-rate cap already keeps the room calm.
	OS.low_processor_usage_mode = not Platform.is_mobile()
	Platform.interface_scale = settings.ui_scale
	Sounds.chosen = settings.sounds_folder
	_watch_settings()
	if _start_steam():
		return  # Steam is starting the game again; this copy quits
	# The language comes after Steam, whose language it follows unless the user chose one.
	Labels.use_language(Labels.resolve(settings.language))
	_start_achievements()
	if DesktopInfo.watch() != null:
		Log.info("DesktopWatch %s: asks %s; per-monitor DPI %s" % [DesktopInfo.watch().call("version"),
			DesktopInfo.watch().call("backend"), "yes" if DesktopInfo.per_monitor_dpi() else "no"])
	if options.studio:
		# Buddy Studio on its own (--studio): the same Studio as in the menu, in this window.
		_run_studio_only()
		return
	settings.shows_mates = true
	# Closing the window goes through quit(), which asks Buddy Studio first if it is open with
	# changes not saved yet.
	get_tree().auto_accept_quit = false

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
	try_on_look()
	clock.set_bpm(settings.bpm)
	conductor = Conductor.new(clock)
	# The party dances only the moves that are switched on.
	conductor.pool = func() -> Array[DanceMove]: return settings.built_in_moves()
	meet_ups = MeetUps.new(clock, conductor)
	# Break reminders, unless the build leaves them out (see Features): then there is no menu item,
	# Settings card or reminder, as everything else asks for them through this.
	break_reminders()
	# Timers and focus sessions, the same way.
	mate_timers()
	# Reminders and the calendar, the same way.
	reminders()
	# On a phone, the reminders that come due while the app is out of sight are shown as
	# notifications (see PhoneNotifications: it does nothing where there is nothing to show them).
	phone_notifications = PhoneNotifications.new()
	phone_notifications.name = "PhoneNotifications"
	phone_notifications.app = self
	add_child(phone_notifications)

	# The app's own _process (the mates bumping into each other) comes after every mate has moved.
	process_priority = 100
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
	steam.workshop_changed.connect(_rescan)
	if not inside:
		tray = TrayIcon.make(self)
		if FullscreenWatch.supported():
			fullscreen = FullscreenWatch.new()
			fullscreen.name = "FullscreenWatch"
			fullscreen.changed.connect(func(_covered: Array[Rect2i]) -> void: _apply_fullscreen())
			add_child(fullscreen)
		apply_perching()
	# The frame-rate governor: looked at four times a second.
	_frame_rate_timer = Timer.new()
	_frame_rate_timer.wait_time = 0.25
	_frame_rate_timer.timeout.connect(_update_frame_rate)
	add_child(_frame_rate_timer)
	_frame_rate_timer.start()
	# Godot sets a window's styles again now and then (Windows), and a window manager forgets a
	# window's state when it is hidden (X11): every two seconds, the mates are kept out of the
	# taskbar again where needed (which costs nothing when they are out of it already).
	if not inside and DesktopInfo.can_hide_from_taskbar() and DesktopInfo.mates_in_taskbar():
		_taskbar_timer = Timer.new()
		_taskbar_timer.wait_time = 2.0
		_taskbar_timer.timeout.connect(apply_taskbar)
		add_child(_taskbar_timer)
		_taskbar_timer.start()
	# Steam's "what are you doing", for the player's friends.
	_presence_timer = Timer.new()
	_presence_timer.wait_time = 10.0
	_presence_timer.timeout.connect(_update_presence)
	add_child(_presence_timer)
	_presence_timer.start()
	_update_presence.call_deferred()


## Every change to the settings is passed on (see [method apply_settings]), however it was
## made: the Settings page, a mate's menu, or another copy of the app (Buddy Studio on its own
## and the mates can run at once), whose saves are looked for every couple of seconds.
func _watch_settings() -> void:
	settings.changed.connect(apply_settings)
	_settings_timer = Timer.new()
	_settings_timer.wait_time = 2.0
	_settings_timer.timeout.connect(settings.take_over_saved)
	add_child(_settings_timer)
	_settings_timer.start()


# ---- Steam and achievements ---------------------------------------------------------------

## Starts Steam, if this build is on Steam (see [SteamService]). Returns true if the app must
## quit because Steam is starting it again.
func _start_steam() -> bool:
	var config := BuddyConfig.current()
	steam = SteamService.new()
	steam.name = "Steam"
	add_child(steam)
	SteamService.use(steam)
	if steam.start(config.steam_app_id, config.steam_restart_through_steam):
		_finish_background_work()
		get_tree().quit()
		return true
	return false


## Reads the achievements and their progress, and lines them up with Steam's.
func _start_achievements() -> void:
	achievements = Achievements.load_all()
	achievements.enabled = BuddyConfig.current().achievements
	achievements.persist = not options.fresh
	Achievements.use(achievements)
	achievements.sync_with_steam(steam)
	achievements.unlocked.connect(_on_achievement_unlocked)
	# Time spent together, a minute at a time; saved every few minutes and when the app quits.
	_minute_timer = Timer.new()
	_minute_timer.wait_time = 60.0
	_minute_timer.timeout.connect(func() -> void:
		if not stages.is_empty() and _all_paused():
			return  # (a full-screen game is in front: that is not time spent together)
		achievements.add("minutes")
		if achievements.value("minutes") % 5 == 0:
			achievements.save())
	add_child(_minute_timer)
	_minute_timer.start()


## What a mate's brain tells of ([signal MateBrain.happened]), passed on to [method on_mate_event]
## while the brain is still there. The brain comes as a weak reference: see
## [method MateStage.setup].
func on_brain_event(what: String, detail: String, brain_ref: WeakRef) -> void:
	var brain: MateBrain = brain_ref.get_ref()
	if brain != null:
		on_mate_event(what, detail, brain)


## Counts what a mate did towards the achievements (see [signal MateBrain.happened]).
func on_mate_event(what: String, detail: String, brain: MateBrain) -> void:
	_last_active = weakref(brain)
	if _party_from_options and (what == "dance" or what == "move"):
		if conductor.party_on:
			return
		_party_from_options = false
	match what:
		"poke":
			achievements.add("pokes")
		"wake_up":
			achievements.add("wake_ups")
		"dance":
			achievements.add("dances")
		"move":
			# A built-in move's key is its id; a character's own dance is "character/clip".
			achievements.saw("own_dances" if detail.contains("/") else "moves_seen", detail)
		"throw":
			achievements.add("throws")
		"nap":
			achievements.add("naps")
		"pet":
			achievements.add("pets")
		"treat":
			achievements.add("treats")
			achievements.saw("treats_seen", detail)
		"full":
			achievements.add("full_ups")
		"dizzy":
			achievements.add("dizzies")
		"perch":
			achievements.add("perches")


## A mate is showing the character [param id].
func note_character(id: String) -> void:
	if achievements == null:
		return
	achievements.saw("characters_seen", id)
	if SteamService.is_workshop_id(id):
		achievements.saw("workshop_buddies", id)


func _on_achievement_unlocked(definition: Achievements.Definition) -> void:
	var title := Labels.text("app.achievement_unlocked")
	var stage: MateStage = null
	var last: MateBrain = _last_active.get_ref() if _last_active != null else null
	for each in stages:
		if last != null and each.brain == last:
			stage = each
	if stage == null and not stages.is_empty():
		stage = stages[0]
	if stage != null:
		if _counting_together and _told_together == stage:
			stage.announce_after(title, definition.shown_name())
		else:
			stage.announce(title, definition.shown_name())
			_told_together = stage if _counting_together else null
	elif _studio != null:
		_studio.call("say", "%s: %s" % [title, definition.shown_name()])


## Counts one thing done towards each of [param stats]: should that unlock two achievements at once
## (in a build whose list asks for the tenth catch and for the first coin, say), each is told in turn.
func _count_together(stats: PackedStringArray) -> void:
	_counting_together = true
	for stat in stats:
		achievements.add(stat)
	_counting_together = false
	_told_together = null


# ---- Full-screen games, and the frame rate ---------------------------------------------------

## Starts looking at the other programs' windows for the mates to perch on ([member perches]), or
## stops, as the build, the player's switch and the system say. (Stopped, the mates up on a window
## fall off it: their stages hand them no ledges.)
func apply_perching() -> void:
	var wanted := room == null and Features.on("perching", settings) and Perches.supported()
	if wanted == (perches != null):
		return
	if wanted:
		# (Not the mates hidden for a full-screen game: no window is looked at for them meanwhile.)
		perches = Perches.new(func() -> Array: return stages.filter(func(stage: MateStage) -> bool: return not stage.paused).map(
			func(stage: MateStage) -> MateBrain: return stage.brain))
		add_child(perches)
	else:
		# (At once, not on each stage's next frame: a stage paused for a full-screen game has none,
		# and its brain must not keep hold of a Perches that is gone.)
		for stage in stages:
			if stage.brain != null and stage.brain.ledges == perches:
				stage.brain.ledges = null
		perches.queue_free()
		perches = null


## Hides and stops the mates that are in the way of a full-screen game or video, and brings back
## the others (see [FullscreenWatch]).
func _apply_fullscreen() -> void:
	var covered: Array[Rect2i] = fullscreen.covered if fullscreen != null else []
	for stage in stages:
		stage.set_paused(settings.pause_for_fullscreen and FullscreenWatch.in_the_way(stage.screen_rect(), covered))
	if _fishing_view != null:
		_fishing_view.set_covered(_covered_by_games())  # (a boot or a coin lying there goes out of sight)
	apply_taskbar()


# Where a full-screen game or video is that the mates get out of the way of (none when they do not).
func _covered_by_games() -> Array[Rect2i]:
	var none: Array[Rect2i] = []
	if fullscreen == null or not settings.pause_for_fullscreen:
		return none
	return fullscreen.covered


## Keeps every mate's window out of the taskbar, or puts them back in, as
## [member AppSettings.hide_from_taskbar] says (where the system allows it: see
## [method DesktopInfo.can_hide_from_taskbar]). Only windows that are not that way already are
## changed. Buddy Studio's window always stays in the taskbar.
func apply_taskbar() -> void:
	if room != null or not DesktopInfo.can_hide_from_taskbar():
		return
	for stage in stages:
		if stage.window != null and stage.window.visible:
			DesktopInfo.set_in_taskbar(stage.window, not settings.hide_from_taskbar)


func _all_paused() -> bool:
	for stage in stages:
		if not stage.paused:
			return false
	return true


## Sets how often the app draws, from what is on screen now (see [method choose_frame_rate]).
func _update_frame_rate() -> void:
	var busiest := -1
	for stage in stages:
		busiest = maxi(busiest, stage.activity())
	if hide_and_seek != null and hide_and_seek.lively():
		busiest = 2
	if race_view != null and race_view.racing():
		busiest = maxi(busiest, 1)  # (and at most RaceView.RACE_FPS frames a second: see below)
	for caught in catches:
		if caught.moving():
			busiest = 2
	var on_battery := settings.battery_saver and DesktopInfo.power_source() == 1
	var rate := choose_frame_rate(settings.fps_limit(), _studio != null or stages.is_empty(), busiest, on_battery)
	if race_view != null and race_view.racing() and busiest <= 1 and _studio == null:
		# Only the race moves: the runners need no more than RACE_FPS (their walking clips run at
		# about 10), and the race's window is big, so each frame costs more than a mate's.
		rate = RaceView.RACE_FPS if rate == 0 else mini(rate, RaceView.RACE_FPS)
	Engine.max_fps = rate
	OS.low_processor_usage_mode_sleep_usec = rest_between_frames(rate, _fastest_refresh() if rate == 0 else 0.0)


## How many frames a second to draw at most (0 = no limit). [param cap] is the Smoothness the
## user chose; [param busiest] the busiest mate's [method MateStage.activity]. A mate that
## moves gets the full [param cap]; resting ones 30 (a picture buddy's own animations run at
## about 10 frames a second, and a standing buddy only breathes); sleeping ones 15; and while
## every mate is hidden for a full-screen game, 5. Buddy Studio, while open, gets the full cap.
## [param on_battery] limits it all to 30. (This is how often the app looks; a resting mate is
## only drawn on the frames where it would look different: see [MatePicture].)
static func choose_frame_rate(cap: int, studio_open: bool, busiest: int, on_battery: bool) -> int:
	var wanted := cap
	if not studio_open:
		match busiest:
			-1:
				wanted = 5
			0:
				wanted = 15
			1:
				wanted = 30
	if wanted == 0 or (cap > 0 and wanted > cap):
		wanted = cap
	if on_battery and (wanted == 0 or wanted > 30):
		wanted = 30
	return wanted


## How long the app waits before it looks at the mates again, in microseconds ([member
## OS.low_processor_usage_mode_sleep_usec]), when it draws at most [param rate] frames a second
## (0 = as fast as the screen) and the fastest screen shows [param refresh] a second (0 if not
## known). Godot's usual wait, 6.9 ms, would hold the app to 145 frames a second, so "As smooth as
## the screen" waits less on a faster screen (a 165 or 240 Hz one). Any other rate is kept by
## [member Engine.max_fps], and the usual wait is shorter than that.
static func rest_between_frames(rate: int, refresh: float) -> int:
	var usual: int = ProjectSettings.get_setting("application/run/low_processor_mode_sleep_usec", 6900)
	if rate == 0 and is_finite(refresh) and refresh > 0.0:
		return mini(usual, int(1000000.0 / refresh))
	return usual


## The refresh rate of the fastest screen, in frames a second (0 if no screen says: a screen
## that does not know gives -1, or on X11 without a refresh rate not even a number). Looked up
## once, the first time "As smooth as the screen" needs it.
func _fastest_refresh() -> float:
	if _refresh < 0.0:
		_refresh = 0.0
		for screen in range(DisplayServer.get_screen_count()):
			var refresh := DisplayServer.screen_get_refresh_rate(screen)
			if is_finite(refresh) and refresh > _refresh:
				_refresh = refresh
	return _refresh


## Tells Steam what the first mate is up to (shown to the player's friends).
func _update_presence() -> void:
	if not steam.running or stages.is_empty():
		return
	var brain := stages[0].brain
	var buddy := stages[0].character.display_name
	if _studio != null:
		steam.set_presence("Status_Studio", {"buddy": buddy})
	elif brain.is_acting():
		steam.set_presence("Status_Acting", {"buddy": buddy, "action": brain.current_action_name()})
	elif conductor.party_on:
		steam.set_presence("Status_Party", {"buddy": buddy, "mates": str(stages.size())})
	elif brain.is_dancing():
		steam.set_presence("Status_Dancing", {"buddy": buddy, "move": brain.current_move_name()})
	elif brain.state == MateBrain.State.SLEEP:
		steam.set_presence("Status_Napping", {"buddy": buddy})
	else:
		steam.set_presence("Status_Idle", {"buddy": buddy})


## Shows Buddy Studio in the app's own window instead of the mates. Used by --studio, which the
## launchers in a finished build ("Open Buddy Studio.cmd" on Windows, "open-buddy-studio.sh" on
## Linux) pass, and which works on macOS with: open BuddyStudioDesktop.app --args --studio
func _run_studio_only() -> void:
	var window := get_window()
	window.min_size = Vector2i(800, 560)  # (in points: scaled for the screen by make_window_ordinary)
	StudioUI.make_window_ordinary(window, Labels.text("app.studio_title"), Vector2i(1280, 820))
	# (Buddy Studio is only drawn when something in it changes: see low_processor_usage_mode.)
	_studio_only = _new_studio("settings", null, false)
	add_child(_studio_only)
	_update_frame_rate()  # (so Smoothness and the battery saver apply from the start, not only after a change)
	# Closing the window quits only once unsaved animation changes are saved or let go.
	get_tree().auto_accept_quit = false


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
			# (Asked once this notification has been passed on, so the question Buddy Studio
			# may put up is not handed the same close request.)
			if _studio_only != null:
				_studio_only.call_deferred("close_when_done", quit)
			else:
				call_deferred("quit")
		NOTIFICATION_WM_GO_BACK_REQUEST:
			# A phone's Back button closes whatever is on top: a menu or a message box, then a
			# game, the reminders, the Settings page, then the app. With "Float over apps"
			# switched on, it leaves the mate floating over the other apps instead of closing.
			go_back()
		NOTIFICATION_APPLICATION_PAUSED:
			# A phone may close an app that is out of sight without telling it again.
			if conductor != null:
				settings.save()
			if settings.background_mate:
				if AndroidBackground.is_mate_running():
					AndroidBackground.set_overlay_visible(true)
				elif AndroidBackground.has_overlay_permission():
					start_background_mate(false, false)
			# (And does not run it meanwhile: the reminders that come due are left with the phone.)
			if phone_notifications != null:
				phone_notifications.gone()
			# Out of sight, the room stops moving and drawing. The floating mate is native and
			# goes on by itself; the foreground service keeps Android from freezing this app,
			# so without this it would keep ticking and drawing behind the overlay. (Only on a
			# phone: a computer's app goes on behind other windows, and a web page is throttled
			# by the browser itself.)
			if Platform.is_mobile():
				set_out_of_sight(get_tree(), true)
		NOTIFICATION_APPLICATION_RESUMED:
			# The app is in front again: the floating mate hides (the room has one already), and
			# one that could not start before, for want of a permission, starts now.
			set_out_of_sight(get_tree(), false)
			_update_frame_rate()
			if AndroidBackground.is_mate_running():
				AndroidBackground.set_overlay_visible(false)
			if settings.background_mate and AndroidBackground.has_overlay_permission() \
					and not AndroidBackground.is_mate_running():
				# Back from allowing it, after it was asked for: carry on, which leaves the app.
				var leaving := _asked_for_overlay
				start_background_mate(leaving, false)
				if not leaving:
					# (Started from here the app is in front: the floating mate waits until it is not.)
					AndroidBackground.set_overlay_visible(false)
			_asked_for_overlay = false
			if phone_notifications != null:
				phone_notifications.back()


## Stops the app while it is out of sight on a phone ([param out]): the scene tree is paused and
## it draws one frame a second, and both are let go when it is back. [param tree] is the scene
## tree (the tests give theirs, as they have no app of their own running in it).
static func set_out_of_sight(tree: SceneTree, out: bool) -> void:
	if tree == null:
		return
	if out:
		Engine.max_fps = 1
		tree.paused = true
	else:
		tree.paused = false


## What a phone's Back button does: closes whatever is on top, one thing at a time (a menu or a
## message box, the race, the reminders, the Settings page). With nothing open it leaves the app:
## to the floating mate when that is switched on ([AndroidBackground]), else it closes it.
## Returns true while the app stays open, and false when it is to close.
func go_back() -> bool:
	if _close_menus_and_messages():
		return true
	if race_view != null:
		close_race()
		return true
	if reminders_view != null:
		close_reminders()
		return true
	if _studio != null:
		close_studio()
		return true
	if settings.background_mate and AndroidBackground.available():
		start_background_mate(true, true)
		return true
	quit()
	return false


## Closes every menu and message box that is open. Returns true if there was one.
func _close_menus_and_messages() -> bool:
	var closed := false
	var tree := get_tree()
	if tree == null:
		return closed  # (not on the scene: a check of one part, or a unit of the app)
	for node in tree.root.find_children("*", "Window", true, false):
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
## computer (--inside) it is an ordinary window the shape of a phone; in a browser it is the
## page, whatever size that is.
func _set_up_room() -> void:
	var root := get_window()
	root.transparent_bg = false
	if Platform.in_browser():
		# The browser's zoom, and a move to another screen, change how many pixels make one of
		# the page's: the page changes size then, which is when to ask again.
		root.size_changed.connect(func() -> void:
			var scale := Platform.ui_scale()
			if not is_equal_approx(root.content_scale_factor, scale):
				root.content_scale_factor = scale)
	elif not Platform.is_mobile():
		# Phone-shaped with --inside; the shape of the screen in a Steam Deck's gaming mode.
		var shape := Vector2i(1280, 800) if Platform.in_gaming_mode() else Vector2i(412, 892)
		StudioUI.make_window_ordinary(root, Labels.app_name(), shape, false)
	root.content_scale_factor = Platform.ui_scale()
	# Menus and message boxes are drawn inside the room too, as a phone has no other windows.
	root.gui_embed_subwindows = true
	get_tree().quit_on_go_back = false  # (see _notification)
	room = MateRoom.new()
	room.settings_pressed.connect(func() -> void: open_studio("settings", stages[0] if not stages.is_empty() else null))
	room.reminders_pressed.connect(open_reminders)
	room.close_pressed.connect(quit)
	room.background_pressed.connect(set_background_mate)
	add_child(room)
	room.set_background(settings.background_mate)
	# (Only where the floating mate can really run: not on the web, where there is no Android code.)
	room.set_background_visible(AndroidBackground.available())
	room.set_reminders_visible(Features.on("reminders", settings))


func _spawn_saved_mates() -> void:
	var count := settings.mates.size()
	for i in range(count):
		var fraction := (i + 1.0) / (count + 1.0) if count > 1 else -1.0
		_spawn(settings.mates[i], fraction)
	start_as_asked()


## Carries out --hat and --colour: a hat or colours to try on, on every mate, for this run only (as
## --character is), so nothing changed in the run is saved. Only where the build has hats or colour
## variants ([Features]): in a build without them, each of those options does nothing at all.
func try_on_look() -> void:
	var hat := options.hat if Features.in_build("hats") else ""
	var colour := options.colour if Features.in_build("colours") else ""
	if hat == "" and colour == "":
		return
	for mate in settings.mates:
		if hat != "":
			mate.hat = "" if hat == "none" else hat
		if colour != "":
			mate.colour = "" if colour == "own" else colour
	settings.persist = false


## Carries out --dance, --nap, --hide-and-seek, --race, --fish and --timer: for showing the mates off, and for
## measuring what each costs.
## The first two count towards no achievement (Party Starter, Nap Time...): nobody started that
## party or caught that nap, it was asked for on the command line.
func start_as_asked() -> void:
	var counting := achievements.enabled
	achievements.enabled = false
	if options.dance:
		set_party(true)
		_party_from_options = true
	if options.nap:
		for stage in stages:
			stage.start_nap()
	if options.hide_and_seek and not stages.is_empty():
		var partner := hide_and_seek_partner(stages[0])
		if partner != null:
			start_hide_and_seek(partner, stages[0])
		else:
			start_hide_and_seek(stages[0])
	if options.race and not stages.is_empty():
		open_race()
		if race_view != null:
			race_view.start_race.call_deferred()  # (once its window has been laid out)
	if options.fish and not stages.is_empty():
		if options.fish_soon:
			Fishing.wait_scale = 0.1
			_quick_bites = true
		_fish_once_landed = stages[0]  # (see _process)
	if options.timer > 0 and not stages.is_empty() and mate_timers() != null:
		timers.start(stages[0].brain, options.timer)
	achievements.enabled = counting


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
	meet_ups.add(stage.brain)
	achievements.at_least("most_mates", stages.size())
	if fullscreen != null:
		_apply_fullscreen.call_deferred()
	# (Once the window is on the screen: a window manager only takes its state from a window it shows.)
	apply_taskbar.call_deferred()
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


# ---- Bumping into each other -----------------------------------------------------------

func _process(delta: float) -> void:
	bump_mates(delta)
	if _fish_once_landed != null:
		_fish_when_landed()
	if hide_and_seek != null:
		_play_hide_and_seek(delta)
	if not fishing.is_empty() or not catches.is_empty() or _fishing_view != null:
		_go_fishing(delta)  # (and once all is gone, its windows go: see _drop_fishing)


## Lets the mates that share a screen (or the room) bump into each other ([MateCrowd]). Called
## every frame from [method _process], which comes after every mate's own (see [member
## Node.process_priority] in [method _ready]); should the mates ever be moved from elsewhere,
## call it once they all have. It does its work once a frame, however often it is called. Mates
## hidden for a full-screen game are left out. The window of every mate the bumping moved follows
## it straight away ([method MateStage.follow_brain]).
func bump_mates(delta: float) -> void:
	var frame := Engine.get_process_frames()
	if frame == _bumped_frame or stages.size() < 2 or not settings.collide:
		return
	_bumped_frame = frame
	var taking_part: Array[MateStage] = []
	var brains: Array[MateBrain] = []
	var was := PackedFloat64Array()
	for stage in stages:
		if stage.brain != null and not stage.paused:
			taking_part.append(stage)
			brains.append(stage.brain)
			was.append(stage.brain.foot_x)
			was.append(stage.brain.foot_y)
	MateCrowd.step(brains, delta)
	for i in range(brains.size()):
		if brains[i].foot_x != was[2 * i] or brains[i].foot_y != was[2 * i + 1]:
			taking_part[i].follow_brain()


# ---- Commands (from the menus) ---------------------------------------------------------

## Adds another mate showing the character [param id].
func add_mate(id: String) -> void:
	var mate := MateSettings.new(id)
	settings.mates.append(mate)
	settings.save()
	_spawn(mate)


## Drops every mate back in at the bottom of the main screen: for mates that walked off a
## screen that was then unplugged, or got lost some other way (from the tray icon). Then asks again
## which mates are in a full-screen game's way, where they are now: one dropped in there steps aside
## at once, and one aside for a game that is dropped in clear of it comes back.
func call_mates_back() -> void:
	stop_hide_and_seek()  # (a mate behind a bush comes out first)
	for each in fishing:
		each.stop()
	for i in range(stages.size()):
		stages[i].place_on_screen((i + 1.0) / (stages.size() + 1.0))
	if fullscreen != null:
		_apply_fullscreen()


## Takes a mate off the desktop (there is always at least one left).
func remove_mate(stage: MateStage) -> void:
	if stages.size() <= 1:
		return
	if hide_and_seek != null and hide_and_seek.has_player(stage.brain):
		stop_hide_and_seek()
	_drop_fishing(stage.brain)
	if timers != null:
		timers.drop(stage.brain)  # (before its stage takes over another mate's brain, below)
	settings.mates.erase(stage.settings)
	meet_ups.remove(stage.brain)
	if room != null:
		# In a room the mates share one window, so only the mate goes.
		stages.erase(stage)
		stage.queue_free()
	elif stage.window == get_window():
		# The main window cannot close while the app runs, so it takes over the last mate
		# instead, and that mate's own window goes.
		var last: MateStage = stages[stages.size() - 1]
		stage.take_over_from(last)
		stage.view.fishing = last.view.fishing  # (still fishing, it draws its rod in its new window)
		stage.view.timer = last.view.timer  # (and its timer's chip)
		stages.erase(last)
		last.brain = null  # the main window's stage drives it now
		last.window.queue_free()
	else:
		stages.erase(stage)
		stage.window.queue_free()
	if _studio != null and not stages.has(_studio.get("stage")):
		# The Settings page was about the mate that went: it shows another one instead.
		_studio.call("set_stage", stages[0])
	settings.save()


# ---- The race -----------------------------------------------------------------------------

## Opens the mates' race ([RaceView]): a window of its own on the desktop, a layer over the room
## inside one. Already open, it comes to the front.
func open_race() -> void:
	if not Features.on("racing", settings):
		return
	if race_view != null:
		if _race_holder is Window:
			StudioUI.bring_to_front(_race_holder as Window)
		return
	race_view = RaceView.new()
	race_view.setup(self)
	race_view.close_requested.connect(close_race)
	if room != null:
		var layer := CanvasLayer.new()
		layer.layer = 9  # above the mates, below the Settings page
		layer.add_child(race_view)
		_race_holder = layer
		add_child(layer)
	else:
		var window := Window.new()
		window.title = Labels.text("race.title")
		window.min_size = Vector2i(480, 320)
		window.transparent = false
		window.transparent_bg = false
		window.always_on_top = false
		window.unfocusable = false
		window.add_child(race_view)
		window.close_requested.connect(close_race)
		_race_holder = window
		add_child(window)
		StudioUI.show_on_current_screen(window, Vector2i(640, 400))
		# Drawn only when something in it changes (on every frame of a race, as its racers move).
		DrawWhenChanged.attach(window)
	Log.info("Race opened")


## Closes the race, stopping a race that is on.
func close_race() -> void:
	if race_view != null:
		race_view.stop_race()
	if _race_holder != null:
		_race_holder.queue_free()
	race_view = null
	_race_holder = null


# ---- Hide and seek ---------------------------------------------------------------------

## Starts a game of hide and seek ([HideAndSeek]): [param hiding]'s mate hides, and the player
## seeks; or, given [param seeking], that mate seeks. A game already on stops first. Returns false
## (and says why above the mate) when there is no room on the floor for the bushes.
func start_hide_and_seek(hiding: MateStage, seeking: MateStage = null) -> bool:
	stop_hide_and_seek()
	# (A mate fishing puts its rod away to play.)
	for player in [hiding, seeking]:
		if player != null:
			_drop_fishing((player as MateStage).brain)
	var mode := HideAndSeek.Mode.MATES if seeking != null else HideAndSeek.Mode.PLAYER
	if not HideAndSeek.switched_on(mode, settings) or hiding.brain == null or hiding.paused:
		return false
	var other := seeking.brain if seeking != null else null
	if not HideAndSeek.fits(hiding.brain, other):
		hiding.view.announce(Labels.text("seek.title"), Labels.text("seek.no_room"))
		return false
	hide_and_seek = HideAndSeek.new(mode, hiding.brain, other)
	hide_and_seek.happened.connect(_on_seek_event)
	_seek_view = HideAndSeekView.new()
	_seek_view.name = "HideAndSeek"
	add_child(_seek_view)
	_seek_view.setup(self, hide_and_seek)
	for stage in stages:
		stage.view.game = hide_and_seek
		stage.redraw()
	Log.info("Hide and seek: %s hides among %d bushes" % [hiding.character.id, hide_and_seek.bushes.size()])
	return true


## Ends the game of hide and seek, if one is on: the hider comes out and the bushes go.
func stop_hide_and_seek() -> void:
	if hide_and_seek == null:
		return
	var game := hide_and_seek
	hide_and_seek = null
	game.stop()
	if _seek_view != null:
		_seek_view.close()
		_seek_view.queue_free()
		_seek_view = null
	for stage in stages:
		stage.view.game = null
		stage.redraw()


## The player clicked bush [param index] of the game on.
func click_bush(index: int) -> void:
	if hide_and_seek != null:
		hide_and_seek.click_bush(index)


## A click at [param at] (in the mates' units) where a hidden mate is: it goes to the bush there.
func click_game_at(at: Vector2) -> void:
	if hide_and_seek != null:
		click_bush(hide_and_seek.bush_at(at))


## The stage showing [param brain], or null.
func stage_of(brain: MateBrain) -> MateStage:
	for stage in stages:
		if stage.brain == brain:
			return stage
	return null


## Another mate [param stage]'s mate could play hide and seek with: the nearest one in the same
## place (the same screen, or the room), not hidden for a full-screen game. Null if there is none.
func hide_and_seek_partner(stage: MateStage) -> MateStage:
	var best: MateStage = null
	for other in stages:
		if other == stage or other.paused or other.brain == null or stage.brain == null:
			continue
		if not MateCrowd.same_place(stage.brain, other.brain):
			continue
		if best == null or absf(other.brain.foot_x - stage.brain.foot_x) < absf(best.brain.foot_x - stage.brain.foot_x):
			best = other
	return best


## Moves the game on, once every mate has moved: ends it if a mate in it went away or was hidden
## for a full-screen game.
func _play_hide_and_seek(delta: float) -> void:
	for brain in [hide_and_seek.hider, hide_and_seek.seeker]:
		if brain == null:
			continue
		var stage := stage_of(brain)
		if stage == null or stage.paused:
			stop_hide_and_seek()
			return
	hide_and_seek.update(delta)
	if not hide_and_seek.running():
		stop_hide_and_seek()
		return
	_seek_view.refresh()


## Counts what happened in a game towards the achievements.
func _on_seek_event(what: String, tries: int) -> void:
	Log.info("Hide and seek: %s, after %d %s" % [what, tries, "bush" if tries == 1 else "bushes"])
	match what:
		"found":
			achievements.add("seek_finds")
			if tries == 1:
				achievements.add("seek_first_tries")
		"mates_found":
			achievements.add("mate_seeks")


# ---- Fishing ---------------------------------------------------------------------------

## Sends [param stage]'s mate fishing ([Fishing]): a pond appears beside it, on the side with room
## and clear of anyone else fishing there (it walks over to where there is room, if it must).
## Returns false (and says why above the mate) when there is no room for a pond anywhere on its
## floor, or it is not on the floor (with gravity off); and false when fishing is switched off, or
## the mate is hidden in a game, carried, or hidden for a full-screen game.
func start_fishing(stage: MateStage) -> bool:
	if not Fishing.switched_on(settings) or stage.brain == null or stage.paused or stage.brain.hidden:
		return false
	if hide_and_seek != null and hide_and_seek.has_player(stage.brain):
		stop_hide_and_seek()
	_drop_fishing(stage.brain)
	if stage.brain.on_floor() and not Fishing.stands_on_floor(stage.brain):
		stage.view.announce(Labels.text("fish.title"), Labels.text("fish.no_floor"))
		return false
	var taken := _fishing_taken(stage.brain)
	var where := Fishing.plan(stage.brain, room != null, taken)
	if where.is_empty():
		stage.view.announce(Labels.text("fish.title"), Labels.text("fish.no_room"))
		return false
	var session := Fishing.new(stage.brain)
	# (Listened to from the start: a buddy that fishes where it stands has its pond at once. The
	# session is bound as a weak reference: the connection belongs to the session, so binding the
	# session itself kept it, with its brain and its buddy, until the app quit.)
	session.happened.connect(_on_session_event.bind(weakref(session)))
	session.landed.connect(func(caught: FishingCatch) -> void: catches.append(caught))
	if not session.begin(where, taken):
		return false
	fishing.append(session)
	stage.view.fishing = session
	stage.redraw()
	if _fishing_view == null:
		_fishing_view = FishingView.new()
		_fishing_view.name = "Fishing"
		add_child(_fishing_view)
		_fishing_view.setup(self)
		_fishing_view.set_covered(_covered_by_games())
	Log.info("Fishing: %s goes fishing" % stage.character.id)
	return true


# The floor others fishing beside [param brain] use already (see Fishing.plan).
func _fishing_taken(brain: MateBrain) -> Array[Vector2]:
	var taken: Array[Vector2] = []
	for session in fishing:
		if session.brain != brain and session.running() and MateCrowd.same_place(session.brain, brain) \
				and absf(session.brain.floor_y - brain.floor_y) <= 1.0:
			taken.append(session.span())
	return taken


## Has [param stage]'s mate put its rod away, if it is fishing (the pond dries up).
func stop_fishing(stage: MateStage) -> void:
	var session := fishing_of(stage)
	if session != null:
		session.stop()


## [param stage]'s mate's fishing, or null when it is not fishing.
func fishing_of(stage: MateStage) -> Fishing:
	for session in fishing:
		if stage != null and session.brain == stage.brain and session.running():
			return session
	return null


## A click on [param caught] at [param at] (in the mates' units): a boot is kicked, a coin picked up.
func click_catch(caught: FishingCatch, at: Vector2) -> void:
	caught.click(at)


## The catch lying at [param at] (in the mates' units), the one on top where several overlap, or
## null.
func catch_at(at: Vector2) -> FishingCatch:
	for i in range(catches.size() - 1, -1, -1):
		if catches[i].picked < 0.0 and not catches[i].carried and catches[i].hit(at):
			return catches[i]
	return null


## Moves the fishing and the catches on, once every mate has moved.
func _go_fishing(delta: float) -> void:
	var brains: Array = []
	for stage in stages:
		if stage.brain != null and not stage.paused:
			brains.append(stage.brain)
	for session in fishing.duplicate():
		var stage := stage_of(session.brain)
		if stage == null:
			session.drop()  # (its mate was taken away, and what it held with it)
			fishing.erase(session)
			continue
		if stage.paused:
			session.stop()
		var held: FishingCatch = session.carrying
		session.update(delta, brains)
		if session.carrying != held:
			# Its catch has come into its hands (or gone from them): the mate's window shows that in
			# this frame, as the catch's own window hides, though the mates' frames came before this.
			stage.redraw_if_changed()
		if not session.running():
			fishing.erase(session)
			if stage.view.fishing == session:
				stage.view.fishing = null
			stage.redraw()
	FishingCatch.step(catches, brains, delta)
	if _fishing_view != null:
		_fishing_view.refresh()
		if fishing.is_empty() and catches.is_empty():
			_fishing_view.close()
			_fishing_view.queue_free()
			_fishing_view = null


## Ends [param brain]'s fishing at once, without packing up (it is going away, or off to play).
func _drop_fishing(brain: MateBrain) -> void:
	for session in fishing.duplicate():
		if session.brain == brain:
			session.drop()
			fishing.erase(session)
			var stage := stage_of(brain)
			if stage != null and stage.view.fishing == session:
				stage.view.fishing = null
				stage.redraw()
			brain.stop_fishing()


## --fish: sends the first mate fishing once it has landed (see start_as_asked).
func _fish_when_landed() -> void:
	var stage := _fish_once_landed
	if not stages.has(stage) or stage.brain == null:
		_fish_once_landed = null  # (it went before it landed)
	elif stage.brain.on_floor():
		_fish_once_landed = null
		if start_fishing(stage) and not _quick_bites:
			fishing_of(stage).first_wait = Fishing.WAIT.y  # (see Fishing.first_wait)


# What a fishing trip tells of ([signal Fishing.happened]), passed on to _on_fish_event while the
# trip is still there. The trip comes as a weak reference: see start_fishing.
func _on_session_event(what: String, detail: String, session_ref: WeakRef) -> void:
	var session: Fishing = session_ref.get_ref()
	if session != null:
		_on_fish_event(what, detail, session)


## Says what was caught, and counts it towards the achievements.
func _on_fish_event(what: String, detail: String, session: Fishing) -> void:
	if what == "no_room":
		# (Its walk to the pond was cut short, and there was no room where it ended up.)
		var at := stage_of(session.brain)
		if at != null:
			at.view.announce(Labels.text("fish.title"), Labels.text("fish.no_room"))
		return
	if what == "fish" and not _quick_bites:
		# (Its pond has come: it has gone fishing. An achievement's note goes above it.)
		_last_active = weakref(session.brain)
		achievements.add("fishing_trips")
		return
	if what != "catch":
		return
	Log.info("Fishing: caught %s" % ("a coin" if detail == "coin" else "an old boot"))
	# What it caught, above the mate (unless a break reminder shows there: that matters more)...
	var stage := stage_of(session.brain)
	if stage != null and not stage.reminding():
		stage.view.announce(Labels.text("fish.title"), Labels.text("fish.coin" if detail == "coin" else "fish.boot"), 2.5)
	if _quick_bites:
		return
	# ...and then the achievements: the note of one unlocked takes its place, above this mate.
	_last_active = weakref(session.brain)
	_count_together(PackedStringArray(["catches", "coins" if detail == "coin" else "boots"]))


## Starts or stops the dance party.
func set_party(on: bool) -> void:
	_party_from_options = false
	if on and not conductor.party_on:
		achievements.add("parties")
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


## The break reminders, made or taken away to follow the build (see [Features]), or null while
## the build has none. Asked each time a mate's menu or the Settings page is built, so a feature
## that waits for an unlock (a DLC bought while the app runs) comes and goes with it.
func break_reminders() -> BreakReminders:
	var wanted := Features.in_build("break_reminders")
	if wanted and breaks == null:
		breaks = BreakReminders.new()
		breaks.name = "BreakReminders"
		breaks.app = self
		add_child(breaks)
	elif not wanted and breaks != null:
		breaks.queue_free()
		breaks = null
	return breaks


## Switches the break reminder of the buddy [param id] on or off, and starts it counting from now.
func set_break_reminder(id: String, on: bool) -> void:
	BreakReminders.change(settings, id, {"on": on})
	settings.save()
	if breaks != null:
		breaks.restart(id)


## The timers and focus sessions ([Timers]), made or taken away to follow the build as
## [method break_reminders] does, or null while the build has none. Taken away, every timer stops.
func mate_timers() -> Timers:
	var wanted := Features.in_build("timers")
	if wanted and timers == null:
		timers = Timers.new()
		timers.name = "Timers"
		timers.app = self
		add_child(timers)
	elif not wanted and timers != null:
		timers.stop_all()  # (no chip is left on a mate)
		timers.queue_free()
		timers = null
	return timers


## What plays the sounds ([Sounds]), made the first time it is asked for.
func sound_player() -> Sounds:
	if sounds == null:
		sounds = Sounds.new()
		sounds.name = "Sounds"
		add_child(sounds)
	sounds.settings = settings
	return sounds


## The reminders ([Reminders]), made or taken away to follow the build (see [Features]), or null
## while the build has none. Asked each time a mate's menu or the Settings page is built, as
## [method break_reminders] is.
func reminders() -> Reminders:
	var wanted := Features.in_build("reminders")
	if wanted and remind == null:
		remind = Reminders.new()
		remind.name = "Reminders"
		remind.app = self
		add_child(remind)
		if not remind.is_inside_tree():
			remind.open_book()  # (the app is not on the scene: the tests' own)
	elif not wanted and remind != null:
		close_reminders()
		remind.queue_free()
		remind = null
	return remind


## Switches every reminder on or off (a mate's menu, the Settings page, the note a mate holds up).
func set_reminders(on: bool) -> void:
	settings.reminders = on
	settings.save()


## Opens the Reminders window ready for a new reminder ("New reminder..." in a mate's menu): the
## cursor is in the title of the form that adds one.
func new_reminder() -> void:
	open_reminders()
	if reminders_view != null and reminders_view.title_edit != null:
		reminders_view.title_edit.grab_focus.call_deferred()


## Opens the Reminders window ([RemindersView]): the calendar, what is coming up, the user's own
## reminders and their calendars. A window of its own on the desktop, a layer over the room
## inside one. Already open, it comes to the front.
func open_reminders() -> void:
	if reminders() == null:
		return
	if reminders_view != null:
		if _reminders_holder is Window:
			StudioUI.bring_to_front(_reminders_holder as Window)
		return
	reminders_view = RemindersView.new()
	reminders_view.setup(self)
	reminders_view.close_requested.connect(close_reminders)
	if room != null:
		var layer := CanvasLayer.new()
		layer.layer = 9  # above the mates, below the Settings page
		layer.add_child(reminders_view)
		_reminders_holder = layer
		add_child(layer)
	else:
		var window := Window.new()
		window.title = Labels.text("remind.title")
		window.min_size = Vector2i(400, 420)
		window.transparent = false
		window.transparent_bg = false
		window.always_on_top = false
		window.unfocusable = false
		window.add_child(reminders_view)
		window.close_requested.connect(close_reminders)
		_reminders_holder = window
		add_child(window)
		StudioUI.show_on_current_screen(window, Vector2i(860, 760))
		# Drawn only when something in it changes, not on every frame a mate is drawn.
		DrawWhenChanged.attach(window)
	Log.info("Reminders opened")


## Closes the Reminders window, if it is open.
func close_reminders() -> void:
	if _reminders_holder != null:
		_reminders_holder.queue_free()
		Log.info("Reminders closed")
	reminders_view = null
	_reminders_holder = null


## Passes on the settings that something other than [AppSettings] has to know about: the
## tempo to the clock, the frame rate and the interface size, "always on top" and the taskbar to
## the windows, the folder of the user's own sounds to [Sounds], and the language to [Labels]. (The rest are read from [member settings] as they
## are needed.) Called after any setting changed ([signal AppSettings.changed]).
func apply_settings() -> void:
	if not is_equal_approx(clock.get_bpm(), clampf(settings.bpm, 40.0, 240.0)):
		clock.set_bpm(settings.bpm)
	Sounds.chosen = settings.sounds_folder
	_update_frame_rate()
	if not is_equal_approx(Platform.interface_scale, settings.ui_scale):
		Platform.interface_scale = settings.ui_scale
		var studio_window := _studio_window()
		if studio_window != null:
			StudioUI.ScaleFollower.rescale(studio_window)
	if hide_and_seek != null and not HideAndSeek.switched_on(hide_and_seek.mode, settings):
		stop_hide_and_seek()  # (switched off on the Settings page)
	if race_view != null and not Features.on("racing", settings):
		close_race()
	if remind != null:
		remind.tick()  # (switched off: the note a mate holds up goes at once)
	if sounds != null and not Features.on("sounds", settings):
		sounds.stop()  # (and a sound that is playing stops at once)
	# A toy switched off on the Settings page goes: the mate gets out of bed, or off the trampoline.
	for stage in stages:
		var brain := stage.brain
		if brain != null and ((brain.stick_t >= 0.0 and not Features.on("stick", settings))
				or (brain.toy == MateBrain.Toy.BED and not Features.on("bed", settings))
				or (brain.toy == MateBrain.Toy.TRAMPOLINE and not Features.on("trampoline", settings))):
			brain.put_toys_away()
	if not Fishing.switched_on(settings):
		# (Switched off on the Settings page: the rods go, and what lies about fades away at once.)
		for each in fishing:
			each.stop()
		for c in catches:
			c.age = maxf(c.age, FishingCatch.LONGEST_SECONDS)
	apply_perching()
	for stage in stages:
		stage.apply_look()  # (the hats and colours, as far as the build has them now)
	# The floating mate, on Android, follows the switch: started when it is turned on, stopped
	# when it is turned off. It only starts here when the switch really changed (see
	# _background_was), so saving anything else does not start it again.
	if settings.background_mate != _background_was:
		_background_was = settings.background_mate
		if settings.background_mate:
			start_background_mate(false)
		else:
			AndroidBackground.stop_mate()
	if room != null:
		room.set_background(settings.background_mate)
		room.set_reminders_visible(Features.on("reminders", settings))
	if room == null:
		for stage in stages:
			# (A mate hidden for a full-screen game is put back on top when it comes back.)
			var on_top := settings.always_on_top and not stage.paused
			if stage.window.always_on_top != on_top:
				stage.window.always_on_top = on_top
		if _fishing_view != null:
			_fishing_view.set_on_top(settings.always_on_top)
		if fullscreen != null:
			_apply_fullscreen()
		apply_taskbar()
	var language := Labels.resolve(settings.language)
	if language != Labels.language():
		_change_language(language)


## Shows everything in the language [param code] from now on. The menus are made afresh each time
## they open. (Buddy Studio is made again by its Settings page, which asks first if another tab may
## hold work that is not saved yet: see [method BuddyStudio.relabel].)
func _change_language(code: String) -> void:
	Labels.use_language(code)
	Log.info("Language: %s" % code)
	if room != null:
		room.update_labels()


# ---- The mate floating over other apps (Android) ----------------------------------------------

## Turns "Float over apps" on or off: the setting is remembered, and on Android a mate is sent
## to walk over the user's other apps (with [param leave] the app itself goes to the background
## first). Off, the floating mate stops. Called by the room's button, the Settings page's switch
## and a mate's Back button.
func set_background_mate(on: bool) -> void:
	_background_was = on
	if settings.background_mate != on:
		settings.background_mate = on
		settings.save()
	if room != null:
		room.set_background(on)
	if on:
		start_background_mate(true)
	else:
		AndroidBackground.stop_mate()


## Starts the floating mate, if it is not running, with the first mate's pictures; and, with
## [param leave], sends the app to the background so that it is what the user sees. With
## [param ask], the user is asked for what is missing (drawing over other apps, notifications)
## and told what to do. Returns true when the mate runs.
func start_background_mate(leave: bool = false, ask: bool = true) -> bool:
	if not AndroidBackground.available():
		if ask:
			_tell_in_app(Labels.text("app.background_unavailable"))
		return false
	if not AndroidBackground.has_overlay_permission():
		if ask:
			AndroidBackground.request_overlay_permission()
			_asked_for_overlay = true
			_tell_in_app(Labels.text("app.overlay_permission", {"app": Labels.app_name()}))
		return false
	if ask and not AndroidBackground.has_notification_permission():
		AndroidBackground.request_notification_permission()
	var config := AndroidBackground.mate_config(stages[0]) if not stages.is_empty() else {}
	if not AndroidBackground.start_mate(config):
		return false
	if leave:
		AndroidBackground.move_to_background()
	return true


## Says [param text] where the user will see it: as a short Android message, and above the first
## mate (or in the room) when the app is in front.
func _tell_in_app(text: String) -> void:
	AndroidBackground.toast(text)
	if not stages.is_empty() and stages[0].brain != null:
		stages[0].view.announce(Labels.app_name(), text, 5.0)


## The window Buddy Studio is in while it is open in one: a window of its own, or with
## --studio the app's own. Null when it is closed, or drawn over the mates in a room.
func _studio_window() -> Window:
	if _studio_holder is Window:
		return _studio_holder
	return get_window() if options != null and options.studio else null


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
					achievements.add("buddies_made")
					Log.info(result.summary())
				else:
					Log.error("Inbox: " + result.summary())
			if added:
				_rescan())


## Adds [param files] (pictures, GIFs, folders, .zip files) as buddies in the background, then
## switches [param stage]'s mate to the first one added. Problems are shown in a message box.
func import_files(files: PackedStringArray, stage: MateStage) -> void:
	if not BuddyConfig.current().accept_dropped_files:
		return
	# A calendar file (.ics) dropped on a mate is added to the reminders, not made into a buddy.
	var calendars := PackedStringArray()
	var others := PackedStringArray()
	for file in files:
		if file.get_extension().to_lower() in ["ics", "ical", "icalendar"] and reminders() != null:
			calendars.append(file)
		else:
			others.append(file)
	if not calendars.is_empty():
		add_calendar_files(calendars, stage)
	files = others
	if files.is_empty():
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
			achievements.add("buddies_made")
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


## Adds calendar files (.ics) to the reminders, and has [param stage]'s mate say how it went.
func add_calendar_files(files: PackedStringArray, stage: MateStage) -> void:
	var keeper := reminders()
	if keeper == null:
		return
	var added := 0
	var events := 0
	var problem := ""
	for file in files:
		var result := keeper.add_file(file)
		if result["problem"] == "":
			added += 1
			events += int(result["events"])
		else:
			problem = result["problem"]
	if is_instance_valid(stage) and stage.brain != null:
		if added > 0:
			stage.announce(Labels.text("remind.title"), Labels.text("remind.calendar_read", {"count": events}))
		else:
			stage.announce(Labels.text("remind.title"), Labels.text("remind.problem_%s" % problem))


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
		window.close_requested.connect(_close_studio_when_done)
		_studio_holder = window
		add_child(window)
		StudioUI.show_on_current_screen(window, Vector2i(560, 760) if compact else Vector2i(1280, 820))
		# Drawn only when something in it changes, not on every frame a mate is drawn.
		DrawWhenChanged.attach(window)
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


## Closes Buddy Studio's window once nothing would be lost: the Studio asks first if it has
## animation changes that are not saved yet.
func _close_studio_when_done() -> void:
	if _studio != null:
		_studio.call("close_when_done", close_studio)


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


## Closes the app (from a mate's menu, the tray icon's menu, or closing the window). If Buddy
## Studio is open with animation changes that are not saved yet, it asks first, and the app
## goes on running if the user goes back to them.
func quit() -> void:
	if _studio != null and is_instance_valid(_studio):
		_studio.call("close_when_done", quit_now)
	else:
		quit_now()


## Saves the settings and closes the app straight away.
func quit_now() -> void:
	if meet_ups != null:
		meet_ups.clear()
	if conductor != null:
		settings.save()
	if achievements != null:
		achievements.save()
	if steam != null:
		steam.shut_down()
	if tray != null:
		tray.queue_free()
	if sounds != null:
		sounds.stop()  # (a sound still playing would go on after the app has gone)
	ReminderText.forget()
	# Imports still running are left to finish, so no buddy is left half-written.
	if jobs != null:
		jobs.finish_all()
	_finish_background_work()
	# Quitting is asked for first, and then Android is told to close the app's task for good
	# (the floating mate is stopped with it); elsewhere that does nothing.
	get_tree().quit()
	AndroidBackground.finish_app()


## Lets no new background work start, waits for what is under way (see [BackgroundWork]), and
## closes every character, so the mates draw nothing and decode nothing more in the frames
## drawn before the app is gone. Godot cannot shut down while background work is still waiting
## for a thread, so every way out of the app comes through here. The buddies' own work is called
## off first, so what they had queued does not hold the app up.
func _finish_background_work() -> void:
	library.call_off_all()
	BackgroundWork.stop()
	library.close_all()


# Godot is shutting down without asking the app first (--quit-after does): the background work is
# finished all the same, or a clip still waiting for a thread would hang Godot as it shuts down.
func _on_shutting_down() -> void:
	if not BackgroundWork.is_stopped():
		_finish_background_work()
