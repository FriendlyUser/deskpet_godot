extends ScrollContainer
## THE SETTINGS PAGE: the handful of things most people want to change, on one clean page.
##
## It is the first tab of Buddy Studio on a computer, and the whole of the settings screen on a
## phone (see [Platform]). The cards:
## [br]- [b]This mate[/b]: which character it is and how big, and a button that opens that
##   character in the Studio's editor (only when a mate opened the page).
## [br]- [b]What the mates do[/b]: wandering, dancing on their own, gravity, sparkles, the tempo.
## [br]- [b]On the desktop[/b]: always on top, click-through, starting when the user logs in
##   (computers only).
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

var _studio: Node
var _settings: AppSettings
var _loading := false  # true while the controls are being filled in, so that is not taken for a change

var _switches := {}  # setting name -> CheckButton
var _characters: Array[CharacterLibrary.CharacterInfo] = []
var _character: OptionButton
var _size: OptionButton
var _tempo: OptionButton
var _fps: OptionButton
var _ui_scale: OptionButton
var _autostart: CheckButton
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
		if not desktop:
			mate.add_child(StudioUI.note(Labels.text("settings.touch_help")))
		elif not _studio.compact:
			# Straight to the tools for changing this character, in the Studio's other tabs.
			StudioUI.button_row(mate).add_child(StudioUI.button(Labels.text("settings.edit_character"), _edit_character))

	var behaviour := StudioUI.card(left, Labels.text("settings.behaviour"))
	for switch: String in ["wander", "auto_dance", "gravity", "effects"]:
		_add_switch(behaviour, switch, "menu." + switch)
	_add_switch(behaviour, "collide", "settings.collide")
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

	if desktop:
		var window := StudioUI.card(left, Labels.text("settings.window"))
		_add_switch(window, "always_on_top", "menu.always_on_top")
		_add_switch(window, "click_through", "menu.click_through")
		if TrayIcon.shown:
			_add_switch(window, "ghost", "menu.ghost")
			window.add_child(StudioUI.note(Labels.text("settings.ghost_note")))
		if FullscreenWatch.supported():
			_add_switch(window, "pause_for_fullscreen", "settings.pause_for_fullscreen")
			window.add_child(StudioUI.note(Labels.text("settings.pause_note")))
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
		StudioUI.confirm(self, Labels.text("settings.reset"), Labels.text("settings.reset_confirm"), _reset)))
	saving.add_child(StudioUI.label(Labels.text("settings.saved_in"), true))
	StudioUI.show_path(StudioUI.path_label(saving), ProjectSettings.globalize_path(AppSettings.file_path))
	if Platform.can_open_folders():
		StudioUI.button_row(saving).add_child(StudioUI.button(Labels.text("settings.open_folder"), func() -> void:
			_say_problem(Platform.open_folder(AppSettings.file_path.get_base_dir()))))
	_status = StudioUI.note("")
	saving.add_child(_status)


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
	_loading = false
	_show_saving()


## The settings changed (here, in a mate's menu, or in another copy of the app): the page shows
## them, if it is in sight. (Out of sight, it catches up when it is shown again.)
func _on_settings_changed() -> void:
	if is_visible_in_tree() and not _loading:
		_show_settings()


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
		var what := StudioUI.label("%s - %s" % [d.name, d.description if done or not d.hidden else Labels.text("settings.achievement_hidden")], true)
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


func _save_now() -> void:
	var problem := _settings.save(true)
	_say_problem(problem)
	if problem == "":
		_show_saving(Labels.text("settings.status_saved_to", {"path": ProjectSettings.globalize_path(AppSettings.file_path)}))


func _reset() -> void:
	_settings.reset_to_defaults()
	_say_problem(_settings.save(true))
	_studio.settings_changed.emit("reset")
	refresh()
	_show_saving(Labels.text("settings.status_reset"))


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
