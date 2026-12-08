extends ScrollContainer
## THE SETTINGS PAGE: the handful of things most people want to change, on one clean page.
##
## It is the first tab of Buddy Studio on a computer, and the whole of the settings screen on a
## phone (see [Platform]). The cards:
## [br]- [b]This mate[/b]: which character it is and how big, the hat it wears ([HatArt]) and the
##   colours it is shown in ([ColourVariants]) where the build has them, and a button that opens
##   that character in the Studio's editor (only when a mate opened the page).
## [br]- [b]What the mates do[/b]: wandering, dancing and doing actions on their own, bumping into
##   each other and meeting up, gravity, sparkles, the tempo.
## [br]- [b]Petting and treats[/b]: a switch for each of petting, treats and moods, and how to
##   use them. Only the ones the build has ([Features]); no card at all when it has none.
## [br]- [b]Toys[/b]: the same for the stick, the bed and the trampoline in a mate's menu
##   ([method MateBrain.poke_with_stick], [method MateBrain.go_to_bed], [method MateBrain.bounce]).
## [br]- [b]Games[/b]: the same for hide and seek, alone and for two mates ([HideAndSeek]), the
##   mates' race ([RaceView]) and fishing ([Fishing]).
## [br]- [b]Break reminders[/b]: each buddy's own ([BreakReminders]): whether it reminds, how often,
##   what it says and what it does. Not there when the build leaves break reminders out.
## [br]- [b]Timers[/b]: how long a focus session's stretches of focus and its breaks last
##   ([Timers]), and how a timer is used. Not there when the build leaves timers out.
## [br]- [b]Reminders and calendar[/b]: the one switch for every reminder ([Reminders]), and a
##   button that opens the window with the calendar ([RemindersView]). Not there when the build
##   leaves reminders out.
## [br]- [b]Sounds[/b]: the switch for the sounds ([Sounds]), how loud they are, the usual sound
##   of a reminder, of a timer and of a break, each with a "Play" button, and the player's own
##   sound files: the folder they are read from (choose another, go back to the usual one, scan
##   it again, open it) and the files in it (add, play, and in the usual folder remove). Only
##   where sounds are offered ([method Sounds.offered]).
## [br]- [b]On the desktop[/b]: always on top, click-through, the floor's height, the taskbar,
##   starting when the user logs in (computers only).
## [br]- [b]Language[/b]: the language the app is shown in ([Labels]).
## [br]- [b]Your characters[/b]: [i]where they are saved[/i], with buttons to open that folder,
##   choose another one, and add a character from a file.
## [br]- [b]Achievements[/b]: how many are unlocked, and each one's progress ([Achievements]).
## [br]- [b]Saving[/b]: whether changes are saved as they are made, "Save now", "Reset to
##   defaults", and where the settings file is.
##
## Everything takes effect straight away. The switches live in [AppSettings] (settings.json) and
## the characters folder in [BuddyConfig] (buddy_config.json); the page tells the Studio what
## changed with [signal BuddyStudio.settings_changed], and the app does the rest. A change made
## anywhere else (a mate's menu, or another copy of the app) shows on the page at once
## ([signal AppSettings.changed]).

## The features shown on the Games card rather than the Petting and treats card...
const GAMES := ["hide_and_seek", "hide_and_seek_mates", "racing", "fishing"]
## ...and those on the Toys card.
const TOYS := ["stick", "bed", "trampoline"]
## The features whose switches are on the On the desktop card, where the system allows them.
const DESKTOP := ["perching"]

var _studio: Node
var _settings: AppSettings
var _loading := false  # true while the controls are being filled in, so that is not taken for a change

var _switches := {}  # setting name -> CheckButton
var _characters: Array[CharacterLibrary.CharacterInfo] = []
var _character: OptionButton
var _size: OptionButton
var _hat: OptionButton  # (null when the build has no hats)
var _colour: OptionButton  # (null when the build has no colour variants)
var _tempo: OptionButton
var _fps: OptionButton
var _ui_scale: OptionButton
var _autostart: CheckButton
var _floor: SpinBox
var _language: OptionButton
var _language_codes := PackedStringArray()  # the code of each of _language's items ("" = automatic)
# The Break reminders card: which buddy's reminder is shown, and its controls.
var _break_id := ""
var _break_ids := PackedStringArray()
var _break_acts := PackedStringArray()  # what each of _break_act's items stands for
var _break_buddy: OptionButton
var _break_on: CheckButton
var _break_every: OptionButton
var _break_message: LineEdit
var _break_act: OptionButton
var _break_status: Label
# The Timers card's choices: how long a stretch of focus is, and a break (null without the card).
var _focus: OptionButton
var _rest: OptionButton
# The Sounds card (all null or empty without it): how loud, the usual sound of each kind of thing
# (see Sounds.KINDS), and the user's own sounds.
var _volume: OptionButton
var _usual_sounds := {}  # kind -> its OptionButton
var _usual_ids := {}  # kind -> what each of that list's items stands for
var _shown_usual := {}  # kind -> what that list was last filled with
var _own_sound_list: ItemList
var _own_sound_files := PackedStringArray()  # the file each of _own_sound_list's items stands for
var _sound_status: Label
var _sound_folder: Label  # the folder the user's own sounds are read from
var _sound_folder_gone: Label  # says so while a folder they chose is not there
var _choose_sound_folder: Button  # (null on a phone and on the web)
var _usual_sound_folder: Button  # (shown only while another folder is chosen)
var _remove_sound: Button  # (not shown in a folder the user chose: nothing is deleted from it)
var _sound_chosen_note: Label  # says whose the files are, while a folder the user chose is in use
var _own_player: Sounds  # this page's own player of sounds, where no mates are about
var _own_moves := {}  # buddy id -> its own dances and actions, as [id, name] pairs (see _own_moves_of)
var _achievement_count: Label
var _achievement_list: VBoxContainer
var _folder: Label
var _usual_folder: Button
var _auto_note: Label
var _status: Label


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	_settings = studio.settings
	studio.characters_changed.connect(refresh)
	_build()
	refresh()
	# The menu can change the same settings while this page is out of sight.
	visibility_changed.connect(func() -> void:
		if is_visible_in_tree():
			refresh())
	# ...or while it is in front.
	_settings.changed.connect(_on_settings_changed)


func _build() -> void:
	horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var desktop := not Platform.inside_window()
	var has_mate: bool = _studio.stage != null

	# One column on a phone (or in the small Settings window); two side by side in the Studio.
	var left: VBoxContainer
	var right: VBoxContainer
	if _studio.compact:
		left = _column(self)
		right = left
	else:
		var columns := HBoxContainer.new()
		columns.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		columns.add_theme_constant_override("separation", 12)
		add_child(columns)
		left = _column(columns)
		right = _column(columns)

	if has_mate:
		var mate := StudioUI.card(left, Labels.text("settings.mate"))
		_character = OptionButton.new()
		_character.item_selected.connect(_on_character_selected)
		StudioUI.field(mate, Labels.text("settings.character"), _character, 150, 110)
		_size = OptionButton.new()
		for scale: float in MateSettings.SIZES:
			_size.add_item(Labels.text("menu.size_percent", {"percent": roundi(scale * 100.0)}))
		_size.item_selected.connect(_on_size_selected)
		StudioUI.field(mate, Labels.text("settings.size"), _size, 150, 110)
		if Features.in_build("hats"):
			_hat = OptionButton.new()
			for hat: String in [""] + HatArt.HATS:
				_hat.add_item(HatArt.shown_name(hat))
			_hat.item_selected.connect(_on_hat_selected)
			StudioUI.field(mate, Labels.text("settings.hat"), _hat, 150, 110)
		if Features.in_build("colours"):
			_colour = OptionButton.new()
			for colour: String in [""] + ColourVariants.VARIANTS:
				_colour.add_item(ColourVariants.shown_name(colour))
			_colour.item_selected.connect(_on_colour_selected)
			StudioUI.field(mate, Labels.text("settings.colour"), _colour, 150, 110)
		if not desktop:
			mate.add_child(StudioUI.note(Labels.text("settings.touch_help")))
		elif not _studio.compact:
			# Straight to the tools for changing this character, in the Studio's other tabs.
			StudioUI.button_row(mate).add_child(StudioUI.button(Labels.text("settings.edit_character"), _edit_character))

	var behaviour := StudioUI.card(left, Labels.text("settings.behaviour"))
	for switch: String in ["wander", "auto_dance", "auto_actions", "gravity", "effects"]:
		_add_switch(behaviour, switch, "menu." + switch)
	_add_switch(behaviour, "collide", "settings.collide")
	_add_switch(behaviour, "mingle", "menu.mingle")
	_tempo = OptionButton.new()
	for bpm: int in AppSettings.TEMPOS:
		_tempo.add_item(Labels.text("menu.tempo_bpm", {"bpm": bpm}))
	_tempo.item_selected.connect(_on_tempo_selected)
	StudioUI.field(behaviour, Labels.text("settings.tempo"), _tempo, 150, 110)
	_fps = OptionButton.new()
	for rate: int in AppSettings.FRAME_RATES:
		_fps.add_item(Labels.text("settings.fps_value", {"fps": rate}) if rate > 0 else Labels.text("settings.fps_screen"))
	_fps.item_selected.connect(_on_fps_selected)
	StudioUI.field(behaviour, Labels.text("settings.frame_rate"), _fps, 150, 110)

	_build_interactions(left, desktop)
	_build_interactions(left, desktop, "toys")
	_build_interactions(left, desktop, "games")
	# (The app makes or drops its break reminders as the build says, a DLC bought meanwhile, say.)
	var app := _app()
	var has_breaks := (app.break_reminders() != null) if app != null else Features.in_build("break_reminders")
	if has_breaks:
		_build_breaks(left)
	# (Timers too.)
	if (app.mate_timers() != null) if app != null else Features.in_build("timers"):
		_build_timers(left, desktop)
	if (app.reminders() != null) if app != null else Features.in_build("reminders"):
		_build_reminders(left)
	if not desktop:
		_build_phone(left)
	if Sounds.offered():
		_build_sounds(left)

	if desktop:
		var window := StudioUI.card(left, Labels.text("settings.window"))
		_add_switch(window, "always_on_top", "menu.always_on_top")
		_add_switch(window, "click_through", "menu.click_through")
		if DesktopInfo.can_hide_from_taskbar() and DesktopInfo.mates_in_taskbar():
			_add_switch(window, "hide_from_taskbar", "settings.hide_from_taskbar")
		_floor = StudioUI.spin(0.0, AppSettings.MOST_FLOOR_HEIGHT, 10.0, _settings.floor_height)
		_floor.suffix = Labels.text("settings.floor_pixels")
		_floor.value_changed.connect(_on_floor_changed)
		StudioUI.field(window, Labels.text("settings.floor_height"), _floor, 150, 110)
		window.add_child(StudioUI.note(Labels.text("settings.floor_note")))
		if FullscreenWatch.supported():
			_add_switch(window, "pause_for_fullscreen", "settings.pause_for_fullscreen")
			window.add_child(StudioUI.note(Labels.text("settings.pause_note")))
		if Features.in_build("perching") and Perches.supported():
			_add_switch(window, "perching", "settings.perching")
			window.add_child(StudioUI.note(Labels.text("settings.perching_note")))
		_add_switch(window, "battery_saver", "settings.battery_saver")
		_ui_scale = OptionButton.new()
		for size: float in AppSettings.UI_SCALES:
			_ui_scale.add_item(Labels.text("settings.ui_scale_value", {"percent": roundi(size * 100.0)}) if size > 0.0
					else Labels.text("settings.ui_scale_auto"))
		_ui_scale.item_selected.connect(_on_ui_scale_selected)
		StudioUI.field(window, Labels.text("settings.ui_scale"), _ui_scale, 150, 110)
		if Autostart.supported():
			_autostart = StudioUI.switch(Labels.text("settings.autostart"), _on_autostart)
			window.add_child(_autostart)
			window.add_child(StudioUI.note(Labels.text("settings.autostart_note")))

	var language := StudioUI.card(right, Labels.text("settings.language"))
	_language = OptionButton.new()
	_language_codes = PackedStringArray([""])
	var automatic := ""
	for entry: Array in Labels.languages():
		if entry[0] == Labels.resolve(""):
			automatic = entry[1]
	_language.add_item(Labels.text("settings.language_auto", {"language": automatic}))
	for entry: Array in Labels.languages():
		_language_codes.append(entry[0])
		_language.add_item(entry[1])
	_language.item_selected.connect(_on_language_selected)
	language.add_child(_language)
	if Labels.language() != Labels.ENGLISH:
		language.add_child(StudioUI.note(Labels.text("settings.language_note")))

	var characters := StudioUI.card(right, Labels.text("settings.characters"))
	characters.add_child(StudioUI.label(Labels.text("settings.characters_saved_in"), true))
	_folder = StudioUI.path_label(characters)
	var folder_buttons := StudioUI.button_row(characters)
	if Platform.can_open_folders():
		folder_buttons.add_child(StudioUI.button(Labels.text("settings.open_folder"), _open_characters_folder))
	folder_buttons.add_child(StudioUI.button(Labels.text("settings.copy_path"), func() -> void:
		_studio.copy_to_clipboard(StudioUI.shown_path(_folder))))
	if Platform.can_open_folders():
		# (Only where there are folders of the user's own to choose from: not on a phone or the web.)
		folder_buttons.add_child(StudioUI.button(Labels.text("settings.change_folder"), _choose_folder))
		_usual_folder = StudioUI.button(Labels.text("settings.usual_folder"), func() -> void: _set_folder(""))
		folder_buttons.add_child(_usual_folder)
	var character_buttons := StudioUI.button_row(characters)
	if Platform.can_pick_files() and BuddyConfig.current().accept_dropped_files:
		character_buttons.add_child(StudioUI.button(Labels.text("settings.add_character"), func() -> void:
			_studio.add_from_files(true)))
	character_buttons.add_child(StudioUI.button(Labels.text("menu.reload_characters"), func() -> void:
		_studio.refresh()
		_studio.say(Labels.text("settings.reloaded", {"count": _studio.library.available().size()}))))
	if SteamService.current().running and BuddyConfig.current().steam_workshop:
		# Other players' buddies: subscribed ones show up here by themselves once Steam has them.
		character_buttons.add_child(StudioUI.button(Labels.text("settings.workshop_browse"), func() -> void:
			SteamService.current().open_workshop()))

	if Achievements.current().enabled:
		var trophies := StudioUI.card(right, Labels.text("settings.achievements"))
		_achievement_count = StudioUI.label("", true)
		trophies.add_child(_achievement_count)
		_achievement_list = VBoxContainer.new()
		_achievement_list.add_theme_constant_override("separation", 2)
		trophies.add_child(_achievement_list)

	var saving := StudioUI.card(right, Labels.text("settings.saving"))
	_add_switch(saving, "auto_save", "settings.auto_save")
	_auto_note = StudioUI.note(Labels.text("settings.auto_save_off"))
	saving.add_child(_auto_note)
	var save_buttons := StudioUI.button_row(saving)
	save_buttons.add_child(StudioUI.button(Labels.text("settings.save_now"), _save_now))
	save_buttons.add_child(StudioUI.button(Labels.text("settings.reset"), func() -> void:
		StudioUI.confirm(self, Labels.text("settings.reset"), Labels.text(_reset_question()), _reset)))
	saving.add_child(StudioUI.label(Labels.text("settings.saved_in"), true))
	StudioUI.show_path(StudioUI.path_label(saving), ProjectSettings.globalize_path(AppSettings.file_path))
	if Platform.can_open_folders():
		StudioUI.button_row(saving).add_child(StudioUI.button(Labels.text("settings.open_folder"), func() -> void:
			_say_problem(Platform.open_folder(AppSettings.file_path.get_base_dir()))))
	_status = StudioUI.note("")
	saving.add_child(_status)

	if not desktop:
		# On a phone the page is scrolled with a finger, which its cards, switches and drop-downs
		# used to keep to themselves. (On a computer the mouse wheel scrolls it, as before.)
		StudioUI.let_fingers_scroll(self)


## The Petting and treats card: a switch for each of the features the player can switch off that
## this build has (see [method Features.player_switches]), each with a note on how it is used.
## Nothing at all when the build has none of them.
## With [param group] "games", the Games card instead: the same for the games ([constant GAMES]);
## with "toys", the Toys card ([constant TOYS]).
func _build_interactions(column: Container, desktop: bool, group: String = "") -> void:
	var features: Array[Features.Feature] = []
	for f in Features.player_switches():
		if _group_of(f.id) == group:
			features.append(f)
	if features.is_empty():
		return
	var card := StudioUI.card(column, Labels.text(_interactions_title(group)))
	for f in features:
		_add_switch(card, f.player_switch, f.label_key)
		var how := "settings.%s_note" % f.id
		if f.id == "moods":
			# Only what this build has: treats make a mate full up, a pat puts a dizzy one right.
			how += ("_full" if Features.in_build("feeding") else "") + ("_pat" if Features.in_build("petting") else "")
		elif not desktop and Labels.DEFAULTS.has(how + "_touch"):
			how += "_touch"
		card.add_child(StudioUI.note(Labels.text(how)))


# Which card the switch of the feature [param id] is on: "games", "toys", "desktop" (On the desktop,
# made by hand where the system allows it) or "" (Petting and treats).
static func _group_of(id: String) -> String:
	if GAMES.has(id):
		return "games"
	if TOYS.has(id):
		return "toys"
	if id == "reminders":
		return "reminders"  # (a card of its own: see _build_reminders)
	if id == "sounds":
		return "sounds"  # (and so have the sounds: see _build_sounds)
	if DESKTOP.has(id):
		return "desktop"
	return ""


# The title of the Petting and treats card (or the Games card, or the Toys card), naming only what
# the build has.
static func _interactions_title(group: String) -> String:
	if group == "games":
		return "settings.games"
	if group == "toys":
		return "settings.toys"
	var petting := Features.in_build("petting")
	var feeding := Features.in_build("feeding")
	if petting and feeding:
		return "settings.interact"
	return "settings.petting" if petting else "settings.feeding" if feeding else "settings.moods"


## The Reminders and calendar card: the switch for every reminder, and the way to the window
## where they are made and the calendar is ([method BuddyDesktopApp.open_reminders]; only in the
## copy of the app that shows the mates, as they are the ones that say the reminders).
func _build_reminders(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("remind.title"))
	_add_switch(card, "reminders", "settings.reminders")
	card.add_child(StudioUI.note(Labels.text("settings.reminders_note")))
	var app := _app()
	if app != null and app.remind != null:
		StudioUI.button_row(card).add_child(StudioUI.button(Labels.text("menu.reminders_open"), app.open_reminders))


## The This phone card, on a phone (or in a room on a computer): the mate that floats over the
## other apps ([AndroidBackground]), and a way out of the app, which a phone has no window to
## close. The reminders have their own card above.
func _build_phone(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("settings.phone"))
	if AndroidBackground.available() or OS.has_feature("android"):
		_add_switch(card, "background_mate", "settings.background_mate")
		card.add_child(StudioUI.note(Labels.text("settings.background_mate_note")))
		if AndroidBackground.available():
			StudioUI.button_row(card).add_child(StudioUI.button(Labels.text("settings.background_start"),
				func() -> void:
					var app := _app()
					if app != null:
						app.start_background_mate(true)
					else:
						_studio.say(Labels.text("app.background_unavailable"))))
	StudioUI.button_row(card).add_child(StudioUI.button(Labels.text("settings.quit"), _quit))
	card.add_child(StudioUI.note(Labels.text("settings.quit_note")))


## Quits the app (and the floating mate with it), or closes Buddy Studio when it runs alone.
func _quit() -> void:
	var app := _app()
	if app != null:
		app.quit()
	elif _studio.has_signal("close_requested"):
		_studio.close_requested.emit()


## The Sounds card: the switch, how loud, the usual sound of each kind of thing the build has
## that plays one, and the user's own sound files ([Sounds]): the folder they are read from,
## with buttons to choose another one ([method set_sounds_folder]), to go back to the usual one,
## to read the folder again ([method scan_sounds]) and to open it; the files in it; and buttons
## to add one, to play the one picked and (in the usual folder only) to remove it.
func _build_sounds(column: Container) -> void:
	var card := StudioUI.card(column, Labels.text("settings.sounds_title"))
	_add_switch(card, "sounds", "settings.sounds")
	card.add_child(StudioUI.note(Labels.text("settings.sounds_note")))
	_volume = OptionButton.new()
	for percent: int in Sounds.VOLUMES:
		_volume.add_item(Labels.text("settings.sound_volume_value", {"percent": percent}))
	_volume.item_selected.connect(func(index: int) -> void:
		if not _loading and index >= 0 and index < Sounds.VOLUMES.size():
			_settings.sound_volume = Sounds.VOLUMES[index]
			_changed("sound_volume"))
	StudioUI.field(card, Labels.text("settings.sound_volume"), _volume, 190, 110)
	for kind in Sounds.kinds_in_build():
		var list := OptionButton.new()
		list.fit_to_longest_item = false
		list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		list.item_selected.connect(_on_usual_sound_selected.bind(kind))
		var row := HBoxContainer.new()
		row.add_child(list)
		row.add_child(StudioUI.button(Labels.text("settings.sound_play"), func() -> void: try_sound(Sounds.USUAL, kind)))
		StudioUI.field(card, Labels.text("settings.sound_%s" % kind), row, 190, 110)
		_usual_sounds[kind] = list

	card.add_child(StudioUI.heading(Labels.text("settings.sound_own")))
	card.add_child(StudioUI.label(Labels.text("settings.sound_folder"), true))
	_sound_folder = StudioUI.path_label(card)
	_sound_folder_gone = StudioUI.note("")
	card.add_child(_sound_folder_gone)
	var folder_buttons := StudioUI.button_row(card)
	if Platform.can_pick_files() and not Platform.is_mobile() and not Platform.in_browser():
		# (Only where there are folders of the user's own to choose from: not on a phone or the web.)
		_choose_sound_folder = StudioUI.button(Labels.text("settings.sound_choose_folder"), func() -> void:
			StudioUI.pick(self, Labels.text("settings.sound_choose_folder_title"), FileDialog.FILE_MODE_OPEN_DIR,
				PackedStringArray(), func(paths: PackedStringArray) -> void:
					if not paths.is_empty():
						set_sounds_folder(paths[0])))
		folder_buttons.add_child(_choose_sound_folder)
	_usual_sound_folder = StudioUI.button(Labels.text("settings.usual_folder"), func() -> void: set_sounds_folder(""))
	folder_buttons.add_child(_usual_sound_folder)
	folder_buttons.add_child(StudioUI.button(Labels.text("settings.sound_scan"), scan_sounds))
	if Platform.can_open_folders():
		folder_buttons.add_child(StudioUI.button(Labels.text("settings.open_folder"), func() -> void:
			_say_problem(Platform.open_folder(Sounds.folder_in_use()))))
	_own_sound_list = ItemList.new()
	_own_sound_list.custom_minimum_size = Vector2(0, 80)
	_own_sound_list.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	card.add_child(_own_sound_list)
	var buttons := StudioUI.button_row(card)
	if Platform.can_pick_files():
		buttons.add_child(StudioUI.button(Labels.text("settings.sound_add"), func() -> void:
			StudioUI.pick(self, Labels.text("settings.sound_add_title"), FileDialog.FILE_MODE_OPEN_FILE,
				PackedStringArray(["*.wav, *.ogg, *.mp3 ; %s ; audio/*" % Labels.text("settings.sound_file_kind")]),
				func(paths: PackedStringArray) -> void:
					if not paths.is_empty():
						add_sound(paths[0]))))
	buttons.add_child(StudioUI.button(Labels.text("settings.sound_play"), func() -> void:
		if _picked_sound() != "":
			try_sound(Sounds.OWN + _picked_sound())))
	_remove_sound = StudioUI.button(Labels.text("remind.remove"), func() -> void:
		if _picked_sound() != "":
			remove_sound(_picked_sound()))
	buttons.add_child(_remove_sound)
	_sound_status = StudioUI.note("")
	card.add_child(_sound_status)
	_sound_chosen_note = StudioUI.note(Labels.text("settings.sound_chosen_note"))
	card.add_child(_sound_chosen_note)
	@warning_ignore("integer_division")
	card.add_child(StudioUI.note(Labels.text("settings.sound_own_note",
		{"megabytes": Sounds.MOST_FILE_BYTES / (1024 * 1024), "seconds": roundi(SoundHelper.MOST_SECONDS)})))


## What plays the page's sounds: the app's own player, or one of the page's own where Buddy
## Studio runs without the mates.
func sound_player() -> Sounds:
	var app := _app()
	if app != null:
		return app.sound_player()
	if _own_player == null:
		_own_player = Sounds.new()
		add_child(_own_player)
	_own_player.settings = _settings
	return _own_player


## A "Play" button: plays [param choice] as a thing of the kind [param kind] would, whether sounds
## are switched on or not.
func try_sound(choice: String, kind: String = "reminder") -> void:
	sound_player().try_out(choice, kind)


## Reads the user's own sounds from [param folder] from now on ("" = the usual folder, beside
## the settings), and says how many are in it. A folder that is not there, or a path that cannot
## be one, is not taken: the page says so, and nothing changes. Nothing is copied or moved: the
## sounds in the folder that was in use stay where they are.
func set_sounds_folder(folder: String) -> void:
	var wanted := Sounds.checked_folder(folder)
	if folder != "" and (wanted == "" or not DirAccess.dir_exists_absolute(wanted)):
		_sound_status.text = Labels.text("settings.sound_folder_problem")
		return
	_settings.sounds_folder = wanted
	Sounds.chosen = wanted
	Log.info("The user's own sounds are now read from %s" % ("a folder they chose" if wanted != "" else "the usual folder"))
	_say_problem(_settings.save())  # (and the lists of sounds elsewhere show what is in it)
	_studio.settings_changed.emit("sounds_folder")
	_show_saving()
	_show_sounds()
	_sound_status.text = Labels.text("settings.sound_scanned", {"count": Sounds.own_files().size()})


## "Scan again": reads the folder of the user's own sounds again, so that a file put into it by
## hand (or taken out of it) shows here and in every list of sounds, and says how many are in it.
func scan_sounds() -> void:
	_show_sounds()
	_settings.changed.emit()  # (the lists of sounds elsewhere are filled in again)
	_sound_status.text = Labels.text("settings.sound_scanned", {"count": Sounds.own_files().size()})


## Adds the sound file at [param path] to the user's own, and says how it went. (In a folder the
## user chose, a different file of the same name is never replaced: see [method Sounds.add_file].)
func add_sound(path: String) -> void:
	var result := Sounds.add_file(path, Platform.content_name(path) if path.begins_with("content://") else "")
	if result["problem"] != "":
		@warning_ignore("integer_division")
		_sound_status.text = Labels.text("settings.sound_problem_%s" % result["problem"],
			{"megabytes": Sounds.MOST_FILE_BYTES / (1024 * 1024)})
	else:
		_sound_status.text = Labels.text("settings.sound_added", {"name": Sounds.shown_name(result["choice"])})
		Log.info("A sound was added")
	_show_sounds()
	if result["problem"] == "":
		_settings.changed.emit()  # (the lists of sounds elsewhere offer it from now on)
		_own_sound_list.select(maxi(0, _own_sound_files.find(str(result["choice"]).substr(Sounds.OWN.length()))))


## Removes the user's own sound in the file called [param name]. What played it plays the usual
## sound from now on. (Not in a folder the user chose: nothing is ever deleted from it.)
func remove_sound(name: String) -> void:
	if Sounds.remove_file(name):
		_sound_status.text = Labels.text("settings.sound_removed", {"name": name.get_basename()})
		Log.info("A sound was removed")
		_settings.changed.emit()  # (the lists of sounds elsewhere no longer offer it)
	_show_sounds()


func _picked_sound() -> String:
	var picked := _own_sound_list.get_selected_items()
	return _own_sound_files[picked[0]] if not picked.is_empty() and picked[0] < _own_sound_files.size() else ""


func _on_usual_sound_selected(index: int, kind: String) -> void:
	var ids: PackedStringArray = _usual_ids.get(kind, PackedStringArray())
	if _loading or index < 0 or index >= ids.size():
		return
	_settings.set("%s_sound" % kind, ids[index])
	_changed("%s_sound" % kind)


## Fills in the Sounds card: how loud, each usual sound, the folder the user's own are read
## from, and the user's own. (A list is only filled in again when what it offers or what is
## chosen has changed: one that is open would close under the pointer.)
func _show_sounds() -> void:
	if _volume == null:
		return  # (there is no card)
	var was_loading := _loading
	_loading = true
	# (Where Buddy Studio runs without the mates, nothing else keeps this in step.)
	Sounds.chosen = _settings.sounds_folder
	StudioUI.show_path(_sound_folder, ProjectSettings.globalize_path(Sounds.folder_in_use()))
	_sound_folder_gone.visible = Sounds.chosen_gone()
	_sound_folder_gone.text = Labels.text("settings.sound_folder_gone", {"path": Sounds.chosen}) if Sounds.chosen_gone() else ""
	_usual_sound_folder.visible = _settings.sounds_folder != ""
	_remove_sound.visible = not Sounds.in_chosen_folder()
	_sound_chosen_note.visible = Sounds.in_chosen_folder()
	_volume.select(_nearest(Sounds.VOLUMES, _settings.sound_volume))
	var files := Sounds.own_files()
	for kind: String in _usual_sounds.keys():
		var chosen := str(_settings.get("%s_sound" % kind))
		var choices := Sounds.choices(chosen)
		if _shown_usual.get(kind) == [choices, chosen]:
			continue
		_shown_usual[kind] = [choices, chosen]
		var list: OptionButton = _usual_sounds[kind]
		var ids := PackedStringArray()
		list.clear()
		for choice: Array in choices:
			ids.append(choice[0])
			list.add_item(choice[1])
		list.select(maxi(0, ids.find(chosen)))
		_usual_ids[kind] = ids
	if files != _own_sound_files or _own_sound_list.item_count != files.size():
		var picked := _picked_sound()
		_own_sound_files = files
		_own_sound_list.clear()
		for file in files:
			_own_sound_list.add_item(file.get_basename())
			_own_sound_list.set_item_tooltip(_own_sound_list.item_count - 1, file)
		if files.has(picked):
			_own_sound_list.select(files.find(picked))
	_loading = was_loading


## The Break reminders card: one buddy's reminder at a time, picked at the top.
func _build_breaks(column: Container) -> void:
	var breaks := StudioUI.card(column, Labels.text("settings.breaks"))
	var mate := _mate()
	_break_id = mate.settings.character.to_lower() if mate != null else CharacterLibrary.default_id()
	_break_buddy = OptionButton.new()
	_break_buddy.item_selected.connect(func(index: int) -> void:
		if not _loading and index >= 0 and index < _break_ids.size():
			_break_id = _break_ids[index]
			_refresh_breaks())
	StudioUI.field(breaks, Labels.text("settings.break_buddy"), _break_buddy, 150, 110)
	_break_on = StudioUI.switch(Labels.text("menu.break_reminder"), func(on: bool) -> void: _change_break({"on": on}, true))
	breaks.add_child(_break_on)
	_break_every = OptionButton.new()
	for minutes: int in BreakReminders.MINUTES:
		_break_every.add_item(Labels.text("settings.break_minutes", {"minutes": minutes}))
	_break_every.item_selected.connect(func(index: int) -> void:
		_change_break({"minutes": BreakReminders.MINUTES[index]}, true))
	StudioUI.field(breaks, Labels.text("settings.break_every"), _break_every, 150, 110)
	_break_message = StudioUI.line_edit()
	_break_message.max_length = BreakReminders.MOST_MESSAGE
	# Saved when the typing is done, not at every key.
	_break_message.text_submitted.connect(func(_text: String) -> void: _save_break_message())
	_break_message.focus_exited.connect(_save_break_message)
	StudioUI.field(breaks, Labels.text("settings.break_message"), _break_message, 150, 110)
	_break_act = OptionButton.new()
	_break_act.item_selected.connect(func(index: int) -> void:
		if index >= 0 and index < _break_acts.size():
			_change_break({"act": _break_acts[index]}, false))
	StudioUI.field(breaks, Labels.text("settings.break_act"), _break_act, 150, 110)
	StudioUI.button_row(breaks).add_child(StudioUI.button(Labels.text("settings.break_try"), _try_break))
	_break_status = StudioUI.note("")
	breaks.add_child(_break_status)
	breaks.add_child(StudioUI.note(Labels.text("settings.break_note")))
	if DesktopInfo.seconds_since_input() >= 0.0:
		breaks.add_child(StudioUI.note(Labels.text("settings.break_away_note", {"minutes": roundi(BreakReminders.AWAY_SECONDS / 60.0)})))


## The Timers card: how long a focus session's stretches of focus last, and its breaks ([Timers]),
## and how to start a timer ([param desktop]: with a mouse, else with a finger).
func _build_timers(column: Container, desktop: bool) -> void:
	var card := StudioUI.card(column, Labels.text("settings.timers"))
	_focus = OptionButton.new()
	for minutes: int in Timers.FOCUS_MINUTES:
		_focus.add_item(Labels.text("settings.timer_minutes", {"minutes": minutes}))
	_focus.item_selected.connect(func(index: int) -> void:
		if not _loading and index >= 0 and index < Timers.FOCUS_MINUTES.size():
			_settings.focus_minutes = Timers.FOCUS_MINUTES[index]
			_changed("focus_minutes"))
	StudioUI.field(card, Labels.text("settings.timer_focus"), _focus, 150, 110)
	_rest = OptionButton.new()
	for minutes: int in Timers.BREAK_MINUTES:
		_rest.add_item(Labels.text("settings.timer_minutes", {"minutes": minutes}))
	_rest.item_selected.connect(func(index: int) -> void:
		if not _loading and index >= 0 and index < Timers.BREAK_MINUTES.size():
			_settings.focus_break_minutes = Timers.BREAK_MINUTES[index]
			_changed("focus_break_minutes"))
	StudioUI.field(card, Labels.text("settings.timer_break"), _rest, 150, 110)
	card.add_child(StudioUI.note(Labels.text("settings.timer_note" if desktop else "settings.timer_note_touch")))
	if Features.in_build("break_reminders"):
		card.add_child(StudioUI.note(Labels.text("settings.timer_breaks_note")))


## The key of the question "Reset to defaults" asks: it names the break reminders and the lengths
## of a focus session only where the build has them.
static func _reset_question() -> String:
	if Features.in_build("timers"):
		return "settings.reset_confirm_timers" if Features.in_build("break_reminders") else "settings.reset_confirm_timers_no_breaks"
	return "settings.reset_confirm" if Features.in_build("break_reminders") else "settings.reset_confirm_no_breaks"


func _column(parent: Container) -> VBoxContainer:
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation", 12)
	parent.add_child(column)
	return column


func _add_switch(card: Container, setting: String, label_key: String) -> void:
	var switch := StudioUI.switch(Labels.text(label_key), _on_switch.bind(setting))
	card.add_child(switch)
	_switches[setting] = switch


# ---- Showing what is set ------------------------------------------------------------------------

## Fills every control in from the settings as they are now.
func refresh() -> void:
	_own_moves.clear()  # (the characters may have changed)
	_show_settings()
	_loading = true
	if _autostart != null:
		_autostart.button_pressed = Autostart.is_on()
	_loading = false
	_show_achievements()
	StudioUI.show_path(_folder, ProjectSettings.globalize_path(BuddyConfig.current().save_folder()))
	if _usual_folder != null:
		_usual_folder.disabled = BuddyConfig.uses_build_characters_folder()


## Fills in the controls for what is in [AppSettings], and the mate's character and size.
## (Quick: it is done after every change, wherever it was made.)
func _show_settings() -> void:
	_loading = true
	for setting: String in _switches.keys():
		(_switches[setting] as CheckButton).button_pressed = _settings.get(setting)
	_show_choice(_tempo, AppSettings.TEMPOS, _settings.bpm, Labels.text("menu.tempo_bpm", {"bpm": roundi(_settings.bpm)}))
	_fps.select(maxi(0, AppSettings.FRAME_RATES.find(_settings.fps_limit())))
	if _ui_scale != null:
		_ui_scale.select(maxi(0, AppSettings.UI_SCALES.find(_settings.ui_scale)))
	if _floor != null:
		_floor.value = _settings.floor_height
	_language.select(maxi(0, _language_codes.find(_settings.language)))
	_refresh_breaks()
	_show_sounds()
	if _focus != null:
		_focus.select(maxi(0, Timers.FOCUS_MINUTES.find(_settings.focus_minutes)))
		_rest.select(maxi(0, Timers.BREAK_MINUTES.find(_settings.focus_break_minutes)))
	var mate := _mate()
	if _character != null and mate != null:
		_characters = _studio.library.available().duplicate()
		_character.clear()
		for info in _characters:
			_character.add_item(info.display_name)
			if info.id == mate.settings.character.to_lower():
				_character.select(_character.item_count - 1)
		_show_choice(_size, MateSettings.SIZES, mate.settings.scale,
			Labels.text("menu.size_percent", {"percent": roundi(mate.settings.scale * 100.0)}))
		if _hat != null:
			_hat.select(([""] + HatArt.HATS).find(mate.settings.hat))
		if _colour != null:
			_colour.select(([""] + ColourVariants.VARIANTS).find(mate.settings.colour))
	_loading = false
	_show_saving()


## The settings changed (here, in a mate's menu, or in another copy of the app): the page shows
## them, if it is in sight. (Out of sight, it catches up when it is shown again.)
func _on_settings_changed() -> void:
	if is_visible_in_tree() and not _loading:
		_show_settings()


## Fills in the Break reminders card for the buddy [member _break_id].
func _refresh_breaks() -> void:
	if _break_buddy == null:
		return  # (the build leaves break reminders out, so there is no card)
	var was_loading := _loading
	_loading = true
	_break_ids.clear()
	_break_buddy.clear()
	var name := _break_id
	for info in _studio.library.available():
		_break_ids.append(info.id.to_lower())
		_break_buddy.add_item(info.display_name)
		if info.id.to_lower() == _break_id:
			_break_buddy.select(_break_buddy.item_count - 1)
			name = info.display_name
	if not _break_ids.has(_break_id) and not _break_ids.is_empty():
		_break_id = _break_ids[0]
		_break_buddy.select(0)
	var entry := BreakReminders.settings_for(_settings, _break_id)
	_break_on.button_pressed = entry["on"]
	_break_every.select(maxi(0, BreakReminders.MINUTES.find(int(entry["minutes"]))))
	if not _break_message.has_focus():
		# (Not while it is being typed into: a change made elsewhere must not take the typing away.)
		_break_message.text = entry["message"]
	_break_message.placeholder_text = BreakReminders.message_for(_break_id)

	# What it does: a hop, a dance, or one of this buddy's own dances and actions.
	_break_act.clear()
	_break_acts = PackedStringArray([BreakReminders.ACT_HOP, BreakReminders.ACT_DANCE])
	_break_act.add_item(Labels.text("settings.break_act_hop"))
	_break_act.add_item(Labels.text("settings.break_act_dance"))
	for own: Array in _own_moves_of(_break_id):
		_break_acts.append(own[0])
		_break_act.add_item(own[1])
	_break_act.select(maxi(0, _break_acts.find(entry["act"])))
	for control: Control in [_break_every, _break_message, _break_act]:
		control.modulate.a = 1.0 if entry["on"] else 0.6

	var app := _app()
	_break_status.visible = app != null and app.breaks != null and entry["on"]
	if _break_status.visible:
		if app.timers != null and app.timers.focusing():
			_break_status.text = Labels.text("settings.timer_breaks_wait")  # (see BreakReminders.tick)
		elif app.breaks.on_desktop(_break_id):
			_break_status.text = Labels.text("settings.break_next", {"minutes": maxi(1, ceili(app.breaks.seconds_left(_break_id) / 60.0))})
		else:
			_break_status.text = Labels.text("settings.break_waiting", {"name": name})
	_loading = was_loading


## The buddy [param id]'s own dances and then its actions, as [code][clip key, menu name][/code]
## pairs (see [method CharacterLibrary.own_moves_of]). Remembered until the characters change.
func _own_moves_of(id: String) -> Array:
	if not _own_moves.has(id):
		_own_moves[id] = _studio.library.own_moves_of(id)
	return _own_moves[id]


## Changes the reminder of the buddy shown on the Break reminders card. With [param restart] its
## time starts counting again from now (for "on" and "every").
func _change_break(changes: Dictionary, restart: bool) -> void:
	if _loading:
		return
	BreakReminders.change(_settings, _break_id, changes)
	var app := _app()
	if restart and app != null and app.breaks != null:
		app.breaks.restart(_break_id)
	_changed("break_reminders")
	_refresh_breaks()


func _save_break_message() -> void:
	var typed := _break_message.text.strip_edges()
	if typed != str(BreakReminders.settings_for(_settings, _break_id)["message"]):
		_change_break({"message": typed}, false)


## "Try it now": the buddy reminds straight away, if it is on the desktop.
func _try_break() -> void:
	_save_break_message()
	var app := _app()
	if app == null or app.breaks == null or not app.breaks.remind(_break_id):
		var shown := _break_buddy.get_item_text(_break_buddy.selected) if _break_buddy.selected >= 0 else _break_id
		_studio.say(Labels.text("settings.break_not_here", {"name": shown}))


## The app whose mates are on the desktop, or null when Buddy Studio runs without them. (Asked
## while the page is being built too, before it is in the scene tree.)
func _app() -> BuddyDesktopApp:
	var mate := _mate()
	if mate != null:
		return mate.app
	var tree := Engine.get_main_loop() as SceneTree
	if tree == null:
		return null
	for child in tree.root.get_children():
		if child is BuddyDesktopApp:
			return child
	return null


## Fills in the Achievements card: how many, then each one with its progress. A hidden one
## keeps its description to itself until it is unlocked.
func _show_achievements() -> void:
	if _achievement_list == null:
		return
	var all := Achievements.current()
	var shown := all.shown()
	_achievement_count.text = Labels.text("settings.achievements_count", {"count": all.unlocked_count(), "total": shown.size()})
	if all.on_steam():
		_achievement_count.text += " " + Labels.text("settings.achievements_steam")
	for child in _achievement_list.get_children():
		child.queue_free()
	for d in shown:
		var done := all.is_unlocked(d.id)
		var row := HBoxContainer.new()
		var what := StudioUI.label("%s - %s" % [d.shown_name(), d.shown_description() if done or not d.hidden
				else Labels.text("settings.achievement_hidden")], true)
		what.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(what)
		var progress := Labels.text("settings.achievement_done") if done \
				else "%d / %d" % [mini(all.value(d.stat), d.goal), d.goal]
		row.add_child(StudioUI.label(progress))
		row.modulate.a = 1.0 if done else 0.6
		_achievement_list.add_child(row)


## The mate this page was opened for, if it is still on the desktop.
func _mate() -> MateStage:
	# (Looked at as a Variant first: a mate that was removed is a freed object, which a typed
	# variable refuses to hold.)
	var mate: Variant = _studio.get("stage")
	if mate == null or not is_instance_valid(mate):
		return null
	return mate if (mate as MateStage).brain != null else null


## The index of the entry of [param choices] closest to [param value].
static func _nearest(choices: Array, value: float) -> int:
	var best := 0
	for i in range(choices.size()):
		if absf(float(choices[i]) - value) < absf(float(choices[best]) - value):
			best = i
	return best


## Shows [param value] in [param box], whose items are [param choices]: the item that is that
## value or, for a value none of them is (as a settings file edited by hand can have), that
## value itself as [param text] with no item picked, rather than a neighbour that is not set.
static func _show_choice(box: OptionButton, choices: Array, value: float, text: String) -> void:
	var index := _nearest(choices, value)
	if is_equal_approx(float(choices[index]), value):
		box.select(index)
	else:
		box.select(-1)
		box.text = text


## Says whether what is on the page has been written to disk.
func _show_saving(message: String = "") -> void:
	_auto_note.visible = not _settings.auto_save
	if not _settings.persist:
		_status.text = Labels.text("settings.status_throwaway")
	elif message != "":
		_status.text = message
	elif _settings.unsaved:
		_status.text = Labels.text("settings.status_unsaved")
	else:
		_status.text = Labels.text("settings.status_saved")


func _say_problem(problem: String) -> void:
	if problem != "":
		_studio.say(problem, true)


# ---- Changing things ------------------------------------------------------------------------------

## Remembers that [param setting] changed, and lets the app act on it.
func _changed(setting: String, save_now: bool = false) -> void:
	Log.info("Setting %s is now %s" % [setting, _settings.get(setting)])
	_say_problem(_settings.save(save_now))
	_studio.settings_changed.emit(setting)
	_show_saving()


func _on_switch(on: bool, setting: String) -> void:
	if _loading:
		return
	_settings.set(setting, on)
	# Switching automatic saving on or off is itself saved, so the choice is still there next time.
	_changed(setting, setting == "auto_save")


func _on_tempo_selected(index: int) -> void:
	if not _loading:
		_settings.bpm = AppSettings.TEMPOS[index]
		_changed("bpm")


func _on_fps_selected(index: int) -> void:
	if not _loading:
		_settings.fps = AppSettings.FRAME_RATES[index]
		_changed("fps")


func _on_ui_scale_selected(index: int) -> void:
	if not _loading:
		_settings.ui_scale = AppSettings.UI_SCALES[index]
		_changed("ui_scale")


func _on_floor_changed(value: float) -> void:
	if not _loading:
		_settings.floor_height = value
		_changed("floor_height")


func _on_language_selected(index: int) -> void:
	if _loading or index < 0 or index >= _language_codes.size() or _language_codes[index] == _settings.language:
		return
	var before := Labels.language()
	_settings.language = _language_codes[index]
	_changed("language")
	_show_language_from(before)


## After the language setting changed: if the language to show is not [param before] any more,
## shows Buddy Studio again in the new one. Building it again could lose work not saved yet, so it
## asks first: about what is typed into another tab, and the Animations tab about its own changes
## (Save, Don't save, Cancel). Without a yes, the Studio changes the next time it opens.
func _show_language_from(before: String) -> void:
	var wanted := Labels.resolve(_settings.language)
	if wanted == before:
		return
	if Labels.language() != wanted:
		Labels.use_language(wanted)  # (the app does this itself when it is there to hear the change)
	var studio := _studio
	var remake := func() -> void:
		studio.call("close_when_done", func() -> void: studio.relabel.call_deferred())
	if _studio.may_hold_unsaved_work():
		StudioUI.confirm(self, Labels.text("settings.language"), Labels.text("settings.language_reopen"), remake)
	else:
		remake.call()


func _on_autostart(on: bool) -> void:
	if _loading:
		return
	var problem := Autostart.set_on(on)
	_say_problem(problem)
	if problem == "":
		_studio.say(Labels.text("settings.autostart_on" if on else "settings.autostart_off"))
	_loading = true
	_autostart.button_pressed = Autostart.is_on()
	_loading = false


func _on_character_selected(index: int) -> void:
	var mate := _mate()
	if not _loading and mate != null and index >= 0 and index < _characters.size():
		mate.set_character(_characters[index].id)
		_show_saving()


## Opens the mate's character in the Animations tab (or, for a character drawn in code, which
## has no pictures to edit, shows it in the Buddies tab).
func _edit_character() -> void:
	var mate := _mate()
	if mate == null:
		return
	_studio.select_id(mate.settings.character)
	var picked: CharacterLibrary.CharacterInfo = _studio.selected()
	_studio.show_tab("buddies" if picked == null or picked.drawn else "animations")


func _on_size_selected(index: int) -> void:
	var mate := _mate()
	if not _loading and mate != null:
		mate.set_scale(MateSettings.SIZES[index])
		_show_saving()


func _on_hat_selected(index: int) -> void:
	var mate := _mate()
	if not _loading and mate != null:
		mate.set_hat(([""] + HatArt.HATS)[index])
		_show_saving()


func _on_colour_selected(index: int) -> void:
	var mate := _mate()
	if not _loading and mate != null:
		mate.set_colour(([""] + ColourVariants.VARIANTS)[index])
		_show_saving()


func _save_now() -> void:
	var problem := _settings.save(true)
	_say_problem(problem)
	if problem == "":
		_show_saving(Labels.text("settings.status_saved_to", {"path": ProjectSettings.globalize_path(AppSettings.file_path)}))


func _reset() -> void:
	var before := Labels.language()
	_settings.reset_to_defaults()
	_say_problem(_settings.save(true))
	_studio.settings_changed.emit("reset")
	refresh()
	_show_saving(Labels.text("settings.status_reset"))
	_show_language_from(before)


# ---- Where the characters are saved -------------------------------------------------------------

func _open_characters_folder() -> void:
	# (Made first if it is not there yet, with a short how-to inside.)
	_say_problem(Platform.open_folder(CharacterLibrary.ensure_user_folder()))


func _choose_folder() -> void:
	StudioUI.pick(self, Labels.text("settings.change_folder_title"), FileDialog.FILE_MODE_OPEN_DIR, PackedStringArray(),
		func(paths: PackedStringArray) -> void: _set_folder(paths[0]))


## Saves characters in [param folder] from now on ("" = the folder the build uses).
func _set_folder(folder: String) -> void:
	var problem := BuddyConfig.set_characters_folder(folder)
	if problem != "":
		_studio.say(problem, true)
		return
	_studio.refresh()  # (looks in the new folder, and tells the app to)
	_studio.say(Labels.text("settings.folder_changed", {"path": StudioUI.shown_path(_folder)}))
