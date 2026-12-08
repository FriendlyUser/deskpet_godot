class_name MateMenu
## The right-click menu of a mate. It is built fresh every time it opens, so it always
## shows the current state (which character, which tempo, what is switched on...).
##
## Each menu item is given a number (its "id"); [member _actions] remembers which function
## to run for each id, and [method _on_id_pressed] runs it when the item is clicked.
##
## Every text in the menu comes from [Labels] (keys starting "menu."), so it can all be
## renamed in config/labels.json or in Buddy Studio's Labels tab without changing this file.
## Which tool items appear is decided by [BuddyConfig], and by what the device can do
## ([Platform]): a phone has no folders to open and no desktop to stay on top of.
##
## [b]How it is laid out.[/b] A short menu, in four groups with a line between them, the rest in
## submenus no more than two deep:
## [br]- First, only while something calls for an answer: a reminder, a timer or a break reminder
##   that is showing, and its answers.
## [br]- [b]Reminders[/b]: what is next ("Next: Dentist, in 25 min", greyed: it only tells),
##   "New reminder...", "Reminders and calendar..." and the Timer submenu. What the buddy does for
##   its user comes first.
## [br]- [b]Play[/b]: "Dance!" (or "Stop dancing"), then the Dance, Play and Games submenus; while it
##   fishes, or a game of hide and seek is on, the way to stop that, out in the open.
## [br]- [b]The buddy[/b]: Character, Look (size, hat, colour), Mates (adding, removing, and what
##   the mates do about each other) and Options (the switches, in labelled groups).
## [br]- Last: Settings..., Help (the guide and About) and Quit.

var _stage: MateStage
var _popup: PopupMenu
var _actions: Dictionary = {}  # item id -> Callable
var _next_id := 0

# The submenus that are filled in again when a move is switched on or off.
var _moves_menu: PopupMenu
var _routines_menu: PopupMenu
var _routines_parent: PopupMenu  # (the menu "Routine" is in, and where in it)
var _routines_index := -1
var _actions_menu: PopupMenu
var _actions_parent: PopupMenu
var _actions_index := -1
var _checklist: PopupMenu
var _checklist_keys: Dictionary = {}  # item id -> settings key of the move
var _checklist_built_in: Dictionary = {}  # item id -> true for built-in moves


func _init(stage: MateStage) -> void:
	_stage = stage


## Builds the menu and shows it where the mouse is. [param from_tray] adds "Call the mates
## back" at the top, for the tray icon (a mate that can be right-clicked is on screen already).
func open(from_tray: bool = false) -> void:
	if _popup != null and is_instance_valid(_popup):
		_popup.queue_free()
	_actions.clear()
	_next_id = 0
	# (A hat or colours the build has just unlocked, or no longer has, show now: see Features.)
	_stage.apply_look()
	_popup = _new_menu()
	if from_tray:
		_add_item(_popup, Labels.text("menu.call_back"), _stage.app.call_mates_back)
		_popup.add_separator()
	_build()
	# Once the menu has closed, it is let go of, with what its items would do (see _closed).
	_popup.popup_hide.connect(_closed.bind(_popup), CONNECT_DEFERRED)
	_stage.add_child(_popup)
	_popup.reset_size()
	# Inside a room the menu is drawn in the app's own window, so it goes by the window's
	# pixels; on the desktop it is a window of its own, placed by the screen's.
	_popup.position = Vector2i(_stage.window.get_mouse_position()) if _stage.window.gui_embed_subwindows \
			else DisplayServer.mouse_get_position()
	_popup.popup()


## Lets go of what the menu's items would do. Many of them are small functions that use this
## menu, which keeps it (and the mate's brain and character with it) alive for as long as they
## are held, so they are only held while the menu is open. Called when it closes, and by the
## mate's stage when the mate goes.
func forget() -> void:
	_actions.clear()
	_checklist_keys.clear()
	_checklist_built_in.clear()


## The menu [param popup] has closed (called just after, once an item chosen in it has been
## carried out): what its items would do is let go of ([method forget]), and the menu and its
## submenus are freed. The menu is built afresh each time it opens; kept, a closed one was some
## 130 nodes per mate, doing nothing. A menu opened again since is a new one, and is left alone.
## ([param popup] is untyped, as it may be a menu freed already.)
func _closed(popup: Variant) -> void:
	if not is_instance_valid(popup) or popup != _popup:
		return
	forget()
	_popup.queue_free()
	_popup = null
	_moves_menu = null
	_routines_menu = null
	_actions_menu = null
	_checklist = null


## True while the menu (or one of its submenus) is showing.
func is_open() -> bool:
	return _popup != null and is_instance_valid(_popup) and _popup.visible


# ---- Building blocks ------------------------------------------------------------------

func _new_menu() -> PopupMenu:
	var menu := PopupMenu.new()
	menu.id_pressed.connect(_on_id_pressed)
	if _stage.inside:
		# Rows tall enough for a finger.
		menu.add_theme_constant_override("v_separation", 16)
		menu.add_theme_font_size_override("font_size", 16)
	else:
		# As big as the screen the mate is on wants things (a menu window does not grow with its
		# content scale, so its text and rows are made bigger instead).
		var scale := Platform.ui_scale_on(_stage.screen())
		if not is_equal_approx(scale, 1.0):
			menu.add_theme_font_size_override("font_size", roundi(ThemeDB.fallback_font_size * scale))
			menu.add_theme_constant_override("v_separation", roundi(4 * scale))
			menu.add_theme_constant_override("h_separation", roundi(4 * scale))
			menu.add_theme_constant_override("item_start_padding", roundi(2 * scale))
			menu.add_theme_constant_override("item_end_padding", roundi(2 * scale))
	return menu


func _add_item(menu: PopupMenu, label: String, action: Callable) -> int:
	var id := _take_id()
	menu.add_item(label, id)
	_actions[id] = action
	return id


func _add_check(menu: PopupMenu, label: String, checked: bool, action: Callable) -> int:
	var id := _take_id()
	menu.add_check_item(label, id)
	menu.set_item_checked(menu.get_item_index(id), checked)
	_actions[id] = action
	return id


func _add_radio(menu: PopupMenu, label: String, checked: bool, action: Callable) -> int:
	var id := _take_id()
	menu.add_radio_check_item(label, id)
	menu.set_item_checked(menu.get_item_index(id), checked)
	_actions[id] = action
	return id


func _add_submenu(menu: PopupMenu, label: String) -> PopupMenu:
	var sub := _new_menu()
	menu.add_submenu_node_item(label, sub, _take_id())
	return sub


func _take_id() -> int:
	_next_id += 1
	return _next_id


func _on_id_pressed(id: int) -> void:
	if _actions.has(id):
		var action: Callable = _actions[id]
		action.call()


# ---- The menu itself ------------------------------------------------------------------

func _build() -> void:
	var app := _stage.app
	var brain := _stage.brain
	var menu := _popup

	var config := BuddyConfig.current()
	var breaks := app.break_reminders()  # (null while the build has none)

	var keeper := app.reminders()  # (null while the build has none)
	if keeper != null and keeper.is_on() and not keeper.showing.is_empty():
		# A reminder is waiting for an answer: the answers come first, here too (the note a mate
		# holds up has the same buttons).
		var about := keeper.showing
		_add_item(menu, Labels.text("menu.remind_done", {"title": ReminderText.title(about).left(40)}),
			func() -> void: keeper.answer("done"))
		if str(about["link"]) != "":
			_add_item(menu, Labels.text("remind.open"), func() -> void: keeper.answer("open"))
		_add_item(menu, Labels.text("menu.remind_snooze", {"minutes": int(keeper.book.options["snooze"])}),
			func() -> void: keeper.answer("snooze"))
		menu.add_separator()
	if _add_timer_answers(menu):
		menu.add_separator()  # (a timer rings, or a focus session calls: the answers come first)
	elif _stage.reminding() and not _stage.ringing() and breaks != null:
		# A break reminder is showing: "not now" comes first.
		var id := _stage.character.id
		_add_item(menu, Labels.text("menu.break_snooze", {"minutes": BreakReminders.SNOOZE_MINUTES}), func() -> void:
			breaks.snooze(id)
			_stage.view.dismiss_note())
		menu.add_separator()
	if brain.hidden:
		# Behind a bush in hide and seek (the menu was opened from a bush): only what suits a mate
		# nobody can see. Dancing or a treat would give its hiding place away.
		_add_stops(menu)
		_add_last(menu)
		return

	# What the buddy does for its user comes first: reminders and timers.
	if _add_reminders(menu, keeper):
		menu.add_separator()

	# Play: dancing (the one thing most often wanted, out in the open), and the rest in submenus.
	_add_item(menu, Labels.text("menu.stop_dancing") if brain.is_dancing() else Labels.text("menu.dance"), _stage.toggle_dance)
	_add_dance_menu(menu)
	_add_play_menu(menu)
	_add_stops(menu)
	_add_games(menu)
	_fill_dances()
	menu.add_separator()

	# The buddy: who it is, how it looks, the other mates, and the switches.
	var characters := _add_submenu(menu, Labels.text("menu.character"))
	for info in app.library.available():
		var label := info.display_name
		if app.library.error_for(info.id) != "":
			label = Labels.text("menu.character_broken", {"name": info.display_name})
		var id := info.id
		_add_radio(characters, label, info.id == _stage.character.id, func() -> void: _stage.set_character(id))
	characters.add_separator()
	if config.studio_in_menu and not _stage.inside:
		_add_item(characters, Labels.text("menu.studio"), func() -> void: app.open_studio("buddies", _stage))
	if config.accept_dropped_files and Platform.can_pick_files():
		_add_item(characters, Labels.text("menu.import"), func() -> void: app.choose_files_to_import(_stage))
	if config.character_tools_in_menu:
		if Platform.can_open_folders():
			_add_item(characters, Labels.text("menu.open_characters_folder"), app.open_characters_folder)
			if config.inbox() != "":
				_add_item(characters, Labels.text("menu.open_inbox"), app.open_inbox_folder)
		_add_item(characters, Labels.text("menu.reload_characters"), app.reload_characters)
		_add_item(characters, Labels.text("menu.check_characters"), func() -> void: app.show_character_report(_stage))
	_add_looks(menu)
	_add_mates(menu)
	_add_options(menu, breaks, keeper)
	_add_last(menu)


## The end of the menu: Settings, Help (the in-app guide, and who made the app: always there)
## and Quit. (No Quit on a web page, which is left by closing it: the app would stop, and leave
## its last picture on the page.)
func _add_last(menu: PopupMenu) -> void:
	var app := _stage.app
	menu.add_separator()
	if BuddyConfig.current().settings_in_menu:
		_add_item(menu, Labels.text("menu.settings"), func() -> void: app.open_studio("settings", _stage))
	var help := _add_submenu(menu, Labels.text("menu.group_help"))
	_add_item(help, Labels.text("menu.help"), func() -> void: app.open_help("", _stage))
	_add_item(help, Labels.text("menu.about"), func() -> void: app.open_help(HelpPages.ABOUT_ID, _stage))
	if not Platform.in_browser():
		_add_item(menu, Labels.text("menu.quit"), app.quit)


## The reminders, first in the menu where the build has them ([Reminders], [Timers]): what is
## next, greyed (it only tells), while reminders are on and something comes up within a week;
## "New reminder..."; "Reminders and calendar..."; and the Timer submenu. False, with nothing
## added, where the build has neither.
func _add_reminders(menu: PopupMenu, keeper: Reminders) -> bool:
	var app := _stage.app
	var any := false
	if keeper != null:
		if app.settings.reminders:
			var now := ReminderBook.now()
			var next := keeper.book.upcoming(now, 7, 1)
			if not next.is_empty():
				var soon := ReminderText.how_soon(int(next[0]["start"]), now)
				_add_shown(menu, Labels.text("menu.reminders_next", {"title": ReminderText.title(next[0]).left(40),
					"when": soon if soon != "" else ReminderText.when(next[0], now)}))
		_add_item(menu, Labels.text("menu.reminders_new"), app.new_reminder)
		_add_item(menu, Labels.text("menu.reminders_open"), app.open_reminders)
		any = true
	if app.mate_timers() != null:
		_add_timers(menu)
		any = true
	return any


## The Dance submenu: one move, a routine, the moves to use, the dance party and the tempo.
func _add_dance_menu(menu: PopupMenu) -> void:
	var app := _stage.app
	var dance := _add_submenu(menu, Labels.text("menu.group_dance"))
	_moves_menu = _add_submenu(dance, Labels.text("menu.dance_move"))
	_routines_menu = _add_submenu(dance, Labels.text("menu.routine"))
	_routines_parent = dance
	_routines_index = dance.item_count - 1
	_checklist = _add_submenu(dance, Labels.text("menu.moves_to_use"))
	_fill_checklist()
	dance.add_separator()
	_add_check(dance, Labels.text("menu.party"), app.conductor.party_on,
		func() -> void: app.set_party(not app.conductor.party_on))
	var tempo := _add_submenu(dance, Labels.text("menu.tempo"))
	for bpm: int in AppSettings.TEMPOS:
		_add_radio(tempo, Labels.text("menu.tempo_bpm", {"bpm": bpm}), absf(app.settings.bpm - bpm) < 0.5,
			func() -> void: app.set_tempo(bpm))


## The Play submenu: petting and treats (where the build and the player have them, see
## [Features]; on a touch screen these are the only way to them), the toys, sitting down and
## napping, the character's own actions, and climbing onto a window or getting down.
func _add_play_menu(menu: PopupMenu) -> void:
	var brain := _stage.brain
	var settings := _stage.app.settings
	var play := _add_submenu(menu, Labels.text("menu.group_play"))
	if Features.on("petting", settings):
		_add_item(play, Labels.text("menu.pet"), func() -> void: brain.pet(true))
	if Features.on("feeding", settings) and not brain.is_fishing():
		# (Not while it fishes: its hands are full.)
		var treats := _add_submenu(play, Labels.text("menu.treat"))
		for treat: String in MateBrain.TREATS:
			_add_item(treats, Labels.text("menu.treat_%s" % treat), func() -> void: brain.feed(treat))
	_add_line(play)
	_add_toys(play)
	_add_line(play)
	_add_item(play, Labels.text("menu.sit"), brain.sit)
	_add_item(play, Labels.text("menu.nap"), brain.sleep)
	# The character's own actions, such as taking a bow: not dances, so no beat and no notes.
	_actions_menu = null
	if not brain.all_actions().is_empty():
		_actions_menu = _add_submenu(play, Labels.text("menu.actions"))
		_actions_parent = play
		_actions_index = play.item_count - 1
	_add_perching(play)


## The Look submenu: the size, and the hat and the colour where the build has them.
func _add_looks(menu: PopupMenu) -> void:
	var look := _add_submenu(menu, Labels.text("menu.group_look"))
	var sizes := _add_submenu(look, Labels.text("menu.size"))
	for scale: float in MateSettings.SIZES:
		_add_radio(sizes, Labels.text("menu.size_percent", {"percent": roundi(scale * 100.0)}),
			absf(_stage.settings.scale - scale) < 0.01, func() -> void: _stage.set_scale(scale))
	_add_hats_and_colours(look)


## The Mates submenu: adding a mate, and with more than one, removing this one and what the mates
## do about one another.
func _add_mates(menu: PopupMenu) -> void:
	var app := _stage.app
	var settings := app.settings
	var mates := _add_submenu(menu, Labels.text("menu.group_mates"))
	var add := _add_submenu(mates, Labels.text("menu.add_mate"))
	for info in app.library.available():
		var id := info.id
		_add_item(add, info.display_name, func() -> void: app.add_mate(id))
	if app.stages.size() > 1:
		_add_item(mates, Labels.text("menu.remove_mate"), func() -> void: app.remove_mate(_stage))
		mates.add_separator()
		_add_check(mates, Labels.text("menu.collide"), settings.collide, func() -> void: _toggle_setting("collide"))
		_add_check(mates, Labels.text("menu.mingle"), settings.mingle, func() -> void: _toggle_setting("mingle"))


## The Options submenu: the switches, in labelled groups. What the mate does by itself, and
## whether sounds are played ([Sounds]); the switch for every reminder and the mate's own break
## reminder; and, on the desktop, staying on top and letting clicks through.
func _add_options(menu: PopupMenu, breaks: BreakReminders, keeper: Reminders) -> void:
	var app := _stage.app
	var settings := app.settings
	var brain := _stage.brain
	var options := _add_submenu(menu, Labels.text("menu.group_options"))
	options.add_separator(Labels.text("menu.section_behaviour"))
	_add_check(options, Labels.text("menu.wander"), settings.wander, func() -> void: _toggle_setting("wander"))
	_add_check(options, Labels.text("menu.auto_dance"), settings.auto_dance, func() -> void: _toggle_setting("auto_dance"))
	if not brain.all_actions().is_empty():
		_add_check(options, Labels.text("menu.auto_actions"), settings.auto_actions, func() -> void: _toggle_setting("auto_actions"))
	_add_check(options, Labels.text("menu.gravity"), settings.gravity, func() -> void: _toggle_setting("gravity"))
	_add_check(options, Labels.text("menu.effects"), settings.effects, func() -> void: _toggle_setting("effects"))
	if Sounds.offered():
		# (The sound of a reminder, a timer and a break: off here, they all keep quiet.)
		_add_check(options, Labels.text("menu.sounds"), settings.sounds, func() -> void: _toggle_setting("sounds"))
	if keeper != null:
		# The one switch for every reminder (the window with the calendar is at the top). A build
		# without reminders says nothing of them: its break reminder stays with the rest.
		options.add_separator(Labels.text("menu.section_reminders"))
		_add_check(options, Labels.text("menu.reminders"), settings.reminders,
			func() -> void: app.set_reminders(not settings.reminders))
	if breaks != null:
		var id := _stage.character.id
		var on: bool = BreakReminders.settings_for(settings, id)["on"]
		_add_check(options, Labels.text("menu.break_reminder"), on, func() -> void: app.set_break_reminder(id, not on))
	if not _stage.inside:
		options.add_separator(Labels.text("menu.section_desktop"))
		_add_check(options, Labels.text("menu.always_on_top"), settings.always_on_top,
			func() -> void: app.set_always_on_top(not settings.always_on_top))
		_add_check(options, Labels.text("menu.click_through"), settings.click_through,
			func() -> void: _toggle_setting("click_through"))
	elif AndroidBackground.available() or OS.has_feature("android"):
		# On a phone, a mate can go on living over the other apps while this one is out of sight.
		_add_check(options, Labels.text("app.background"), settings.background_mate,
			func() -> void: app.set_background_mate(not settings.background_mate))


## A line between groups of [param menu], unless it would be the first thing in it or follow
## another line.
func _add_line(menu: PopupMenu) -> void:
	if menu.item_count > 0 and not menu.is_item_separator(menu.item_count - 1):
		menu.add_separator()


## While it fishes, or a game of hide and seek is on: the way to stop that ("Stop fishing", "Stop
## hide and seek"), out in the open rather than in a submenu.
func _add_stops(menu: PopupMenu) -> void:
	var app := _stage.app
	if app.fishing_of(_stage) != null:
		_add_item(menu, Labels.text("menu.fish_stop"), func() -> void: app.stop_fishing(_stage))
	if app.hide_and_seek != null:
		_add_item(menu, Labels.text("menu.seek_stop"), app.stop_hide_and_seek)


## The Games submenu, of the games that can be started now: "Race the mates..." ([RaceView]),
## "Go fishing" ([Fishing]: not while it fishes, nor up on a window, as the pond goes on the floor)
## and hide and seek ([HideAndSeek]), against the player and with another mate on the same screen,
## each only where switched on. While a game of hide and seek is on, none of them but the race (the
## way to end the game is out in the open: see [method _add_stops]). Left out when it would be empty.
func _add_games(menu: PopupMenu) -> void:
	var app := _stage.app
	var games := _new_menu()
	if Features.on("racing", app.settings):
		_add_item(games, Labels.text("menu.race"), app.open_race)
	if app.hide_and_seek == null:
		if app.fishing_of(_stage) == null and Fishing.switched_on(app.settings) and not _stage.brain.perched():
			_add_item(games, Labels.text("menu.fish"), func() -> void: app.start_fishing(_stage))
		if HideAndSeek.switched_on(HideAndSeek.Mode.PLAYER, app.settings):
			_add_item(games, Labels.text("menu.seek_play"), func() -> void: app.start_hide_and_seek(_stage))
		if HideAndSeek.switched_on(HideAndSeek.Mode.MATES, app.settings):
			var partner := app.hide_and_seek_partner(_stage)
			if partner != null:
				var name := partner.character.display_name
				_add_item(games, Labels.text("menu.seek_mates", {"name": name}), func() -> void:
					if is_instance_valid(partner) and partner.brain != null:
						app.start_hide_and_seek(partner, _stage))
	if games.item_count == 0:
		games.free()
		return
	menu.add_submenu_node_item(Labels.text("menu.group_games"), games, _take_id())


## "Climb onto a window" on the floor, where there is a window it can get up onto, or "Get down" up
## on one ([method MateBrain.climb_onto], [method MateBrain.get_down]); only while the mates perch
## ([member BuddyDesktopApp.perches]).
func _add_perching(menu: PopupMenu) -> void:
	var brain := _stage.brain
	if _stage.app.perches == null or brain.ledges == null or brain.playing:
		return
	_stage.app.perches.refresh_now()  # (the windows as they are now, not up to a few seconds ago)
	if brain.perched():
		_add_item(menu, Labels.text("menu.get_down"), func() -> void: brain.get_down())
	elif brain.can_climb() and not _stage.app.conductor.party_on:
		# (Not in the dance party, which would have it back dancing before it got there.)
		_add_item(menu, Labels.text("menu.climb"), func() -> void: brain.climb_onto())


## The answers to a mate that rings ([Timers]), first in its menu: "Stop the timer" and "Ring again
## in 5 minutes" for a timer; "5 more minutes of focus" and "End the focus session" while a focus
## session calls a break; "Start the next focus session" and "End the focus session" once the break
## is over. False, with nothing added, while it does not ring.
func _add_timer_answers(menu: PopupMenu) -> bool:
	var timers := _stage.app.mate_timers()  # (null while the build has none)
	var brain := _stage.brain
	if timers == null or not timers.ringing(brain):
		return false
	var more := {"minutes": Timers.ADD_MINUTES}
	match timers.of(brain).phase:
		Timers.Phase.TIMER:
			_add_item(menu, Labels.text("menu.timer_stop"), func() -> void: timers.stop(brain))
			_add_item(menu, Labels.text("menu.timer_snooze", more), func() -> void: timers.snooze(brain))
		Timers.Phase.BREAK:
			_add_item(menu, Labels.text("menu.timer_focus_more", more), func() -> void: timers.snooze(brain))
			_add_item(menu, Labels.text("menu.timer_focus_end"), func() -> void: timers.stop(brain))
		_:
			_add_item(menu, Labels.text("menu.timer_focus_next"), func() -> void: timers.skip(brain))
			_add_item(menu, Labels.text("menu.timer_focus_end"), func() -> void: timers.stop(brain))
	return true


## The Timer submenu, where the build has timers ([Timers]). With nothing counting (or a timer that
## has rung): the lengths, the timers for something (tea, pasta, a power nap) and a focus session
## of the lengths the Settings page has. While a timer counts: the time left, "Add 5 minutes" and
## "Cancel the timer". In a focus session: where it is, the way on, and "End the focus session".
## Then how many stretches of focus have run to the end today, if any.
func _add_timers(menu: PopupMenu) -> void:
	var timers := _stage.app.mate_timers()
	if timers == null:
		return
	var brain := _stage.brain
	var settings := _stage.app.settings
	var sub := _add_submenu(menu, Labels.text("menu.timer"))
	var countdown := timers.of(brain)
	if countdown == null or (countdown.phase == Timers.Phase.TIMER and countdown.ringing):
		for minutes: int in Timers.MINUTES:
			var label := Labels.text("menu.timer_one_minute") if minutes == 1 else Labels.text("menu.timer_minutes", {"minutes": minutes})
			_add_item(sub, label, func() -> void: timers.start(brain, minutes))
		sub.add_separator()
		for preset: Array in Timers.PRESETS:
			var id: String = preset[0]
			var length: int = preset[1]
			_add_item(sub, Labels.text("menu.timer_%s" % id, {"minutes": length}), func() -> void: timers.start(brain, length, id))
		sub.add_separator()
		_add_item(sub, Labels.text("menu.timer_focus", {"focus": settings.focus_minutes, "rest": settings.focus_break_minutes}),
			func() -> void: timers.start_focus(brain))
	else:
		var time := {"time": Timers.clock(countdown.shown_seconds())}
		match countdown.phase:
			Timers.Phase.TIMER:
				_add_shown(sub, Labels.text("menu.timer_left", time))
				_add_item(sub, Labels.text("menu.timer_add", {"minutes": Timers.ADD_MINUTES}), func() -> void: timers.add_minutes(brain))
				_add_item(sub, Labels.text("menu.timer_cancel"), func() -> void: timers.stop(brain))
			Timers.Phase.FOCUS:
				_add_shown(sub, Labels.text("menu.timer_focus_left", time))
				_add_item(sub, Labels.text("menu.timer_break_now"), func() -> void: timers.skip(brain))
			Timers.Phase.BREAK:
				_add_shown(sub, Labels.text("menu.timer_break_left", time))
				_add_item(sub, Labels.text("menu.timer_focus_now"), func() -> void: timers.skip(brain))
			Timers.Phase.READY:
				_add_item(sub, Labels.text("menu.timer_focus_next"), func() -> void: timers.skip(brain))
		if countdown.phase != Timers.Phase.TIMER:
			_add_item(sub, Labels.text("menu.timer_focus_end"), func() -> void: timers.stop(brain))
	if timers.focused_today() > 0:
		sub.add_separator()
		_add_shown(sub, Labels.text("menu.timer_focus_count", {"count": timers.focused_today()}))


## Adds an item that only tells something ("12:34 left"): greyed out, and a click does nothing.
func _add_shown(menu: PopupMenu, label: String) -> void:
	menu.add_item(label, _take_id())
	menu.set_item_disabled(menu.item_count - 1, true)


## The toys, where the build and the player have them ([Features]): "Poke with a stick", "Go to bed"
## and "Bounce on the trampoline" ([method MateBrain.poke_with_stick], [method MateBrain.go_to_bed],
## [method MateBrain.bounce]). Not while it fishes or plays a game: its hands are full, or it is
## busy hiding and seeking (it can still be poked with a stick, as with a click).
func _add_toys(menu: PopupMenu) -> void:
	var brain := _stage.brain
	var settings := _stage.app.settings
	if Features.on("stick", settings):
		_add_item(menu, Labels.text("menu.stick"), func() -> void: brain.poke_with_stick())
	if brain.playing:
		return
	if Features.on("bed", settings) and not brain.in_bed():
		_add_item(menu, Labels.text("menu.bed"), func() -> void: brain.go_to_bed())
	if Features.on("trampoline", settings) and brain.state != MateBrain.State.BOUNCE:
		_add_item(menu, Labels.text("menu.trampoline"), func() -> void: brain.bounce())


## "Hat" and "Colour": the hats the mate can wear ([HatArt]) and the colours it can be shown in
## ([ColourVariants]), each with "No hat" or "Its own colours" first, where the build has them.
func _add_hats_and_colours(menu: PopupMenu) -> void:
	if Features.in_build("hats"):
		var hats := _add_submenu(menu, Labels.text("menu.hat"))
		for hat: String in [""] + HatArt.HATS:
			_add_radio(hats, HatArt.shown_name(hat), _stage.settings.hat == hat, func() -> void: _stage.set_hat(hat))
			if hat == "":
				hats.add_separator()
	if Features.in_build("colours"):
		var colours := _add_submenu(menu, Labels.text("menu.colour"))
		for colour: String in [""] + ColourVariants.VARIANTS:
			_add_radio(colours, ColourVariants.shown_name(colour), _stage.settings.colour == colour,
				func() -> void: _stage.set_colour(colour))
			if colour == "":
				colours.add_separator()


## Flips one of the on/off settings (by its name in [AppSettings]) and saves.
func _toggle_setting(setting: String) -> void:
	var settings := _stage.app.settings
	settings.set(setting, not settings.get(setting))
	settings.save()


## Fills in the "Dance move", "Routine" and "Actions" submenus, leaving out moves and actions
## that are switched off. "Actions" is only there for a character that has actions.
func _fill_dances() -> void:
	var brain := _stage.brain
	_moves_menu.clear()
	for move in brain.available_moves():
		var chosen := move
		_add_item(_moves_menu, Labels.move_name(move), func() -> void: _dance_twice(chosen))

	if _actions_menu != null:
		_actions_menu.clear()
		for action in brain.available_actions():
			var id := action.id
			_add_item(_actions_menu, action.display_name, func() -> void: brain.do_action(id))
		_actions_parent.set_item_disabled(_actions_index, _actions_menu.item_count == 0)

	# A routine plays without its switched-off moves, and is left out if that leaves none.
	_routines_menu.clear()
	var built_in := _stage.app.settings.built_in_moves()
	for routine in Routine.all():
		var steps := routine.resolve_enabled(built_in)
		if not steps.is_empty():
			_add_item(_routines_menu, routine.display_name, func() -> void: brain.start_dance(steps))
	_routines_parent.set_item_disabled(_routines_index, _routines_menu.item_count == 0)


## Dances [param move] twice in a row (a single run of some moves is over very quickly).
func _dance_twice(move: DanceMove) -> void:
	var twice: Array[DanceMove] = []
	twice.append(move)
	twice.append(move)
	_stage.brain.start_dance(twice)


## Fills in the "Moves to use" checklist: this character's own dances and the built-in
## moves, each ticked if it is switched on. It stays open while boxes are ticked, so several
## can be changed in one go. The last built-in move still on cannot be switched off, so
## there is always something to dance.
func _fill_checklist() -> void:
	var brain := _stage.brain
	_checklist.hide_on_checkable_item_selection = false
	_checklist.hide_on_item_selection = false
	_checklist_keys.clear()
	_checklist_built_in.clear()

	var own: Array[DanceMove] = []
	var built_in: Array[DanceMove] = []
	for move in brain.all_moves():
		if move.clip == "":
			built_in.append(move)
		else:
			own.append(move)

	if not own.is_empty():
		_checklist.add_separator(Labels.text("menu.own_dances", {"name": _stage.character.display_name}))
		for move in own:
			_add_checklist_box(move, false)
	if not brain.all_actions().is_empty():
		_checklist.add_separator(Labels.text("menu.own_actions", {"name": _stage.character.display_name}))
		for action in brain.all_actions():
			var key := brain.action_key(action)
			var id := _add_check(_checklist, action.display_name, false, func() -> void: _toggle_move(key, false))
			_checklist_keys[id] = key
			_checklist_built_in[id] = false
	_checklist.add_separator(Labels.text("menu.built_in_moves"))
	for move in built_in:
		_add_checklist_box(move, true)
	_checklist.add_separator()
	_add_item(_checklist, Labels.text("menu.all_moves_on"), _switch_all_moves_on)
	_refresh_checklist()


func _add_checklist_box(move: DanceMove, is_built_in: bool) -> void:
	var key := _stage.brain.key_of(move)
	var id := _add_check(_checklist, Labels.move_name(move), false, func() -> void: _toggle_move(key, is_built_in))
	_checklist_keys[id] = key
	_checklist_built_in[id] = is_built_in


## Switches a move on or off, unless it is the last built-in move still on.
func _toggle_move(key: String, is_built_in: bool) -> void:
	var settings := _stage.app.settings
	if not (is_built_in and _is_last_built_in(key)):
		settings.set_move_enabled(key, not settings.move_enabled(key))
	_moves_changed()


func _switch_all_moves_on() -> void:
	for key: String in _checklist_keys.values():
		_stage.app.settings.set_move_enabled(key, true)
	_moves_changed()


## True if [param key] is the only built-in move still switched on.
func _is_last_built_in(key: String) -> bool:
	var settings := _stage.app.settings
	if not settings.move_enabled(key):
		return false
	var on := 0
	for id: int in _checklist_keys.keys():
		if _checklist_built_in[id] and settings.move_enabled(_checklist_keys[id]):
			on += 1
	return on <= 1


func _refresh_checklist() -> void:
	var settings := _stage.app.settings
	for id: int in _checklist_keys.keys():
		var key: String = _checklist_keys[id]
		var index := _checklist.get_item_index(id)
		_checklist.set_item_checked(index, settings.move_enabled(key))
		_checklist.set_item_disabled(index, _checklist_built_in[id] and _is_last_built_in(key))


func _moves_changed() -> void:
	_stage.app.settings.save()
	_fill_dances()
	_refresh_checklist()
