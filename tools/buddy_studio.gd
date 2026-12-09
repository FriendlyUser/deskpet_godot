extends Control
## BUDDY STUDIO: the settings, and everything for making and changing buddies, in one window.
##
## Open it from a mate (right-click > Settings..., or Character > Buddy Studio...), start the
## app with [code]--studio[/code], or in the Godot editor open res://tools/buddy_studio.tscn and
## press F6 (Run Current Scene).
##
## The tabs:
## [br]- [b]Settings[/b]: the switches, where your characters are saved, and how settings are
##   saved (tools/studio/settings_tab.gd).
## [br]- [b]Buddies[/b]: every buddy, where it lives, and buttons to make, import, copy, rename and
##   delete them, add sprites to one, or open its folder. Pictures, GIFs, folders and .zip files
##   can also be dragged onto the window.
## [br]- [b]Animations[/b]: the animation editor (tools/animation_editor.gd): point each animation at
##   its pictures, set the grid, speed and feet, and save.
## [br]- [b]Preview[/b]: the buddy doing anything it can do (tools/character_preview.gd).
## [br]- [b]Export GIF / PNG[/b]: save animations, or a recorded performance, as files.
## [br]- [b]AI prompts[/b]: prompts to paste into any AI image tool. (No AI is built in.)
## [br]- [b]AI keys[/b]: where a user can add their OWN Google Gemini or Anthropic key, so the AI
##   prompts tab can write descriptions and draw pictures with it. Optional, never shipped with
##   a key, and left out when config/buddy_config.json says "allow_api_keys": false.
## [br]- [b]Labels[/b]: rename any text the app shows.
## [br]- [b]Help[/b]: the in-app guide to everything above, and "About and credits"
##   (tools/studio/help_tab.gd; the pages are text files in res://config/help/, see [HelpPages]).
##
## [b]Compact.[/b] With [member compact] set, the Studio is the Settings page alone, with a Close
## button and a Help button that swaps the page for the help: that is what a phone shows (see
## [Platform]), and what "Settings..." opens in a build whose [BuddyConfig] hides the Studio.
##
## [b]Quick to open.[/b] A tab is only built the first time it is shown, the tabs share one
## [CharacterLibrary] and one selected buddy (picking a buddy in one tab picks it in the
## others), and slow jobs (imports, exports, checks) run on a background thread via
## [method run_job], so the window never freezes.

## Emitted when the list of buddies may have changed (after an import, a rename...).
signal characters_changed
## Emitted when another buddy is picked. [param info] may be null when there are none.
signal selection_changed(info: CharacterLibrary.CharacterInfo)
## Emitted when the Settings tab changed something: [param what] is the name of the setting in
## [AppSettings] ("wander", "bpm"...), or "reset" when they all went back to their defaults.
signal settings_changed(what: String)
## Emitted by the Close button (compact only). Whoever shows the Studio takes it away.
signal close_requested

## The tabs, in order, and the label each one's title comes from. Each tab is built by
## [method _make_tab] the first time it is shown. (A build can leave the "keys" tab out; see
## [member BuddyConfig.allow_api_keys].)
const TABS := ["settings", "buddies", "animations", "preview", "export", "ai", "keys", "labels", "help"]
const TAB_TITLES := ["studio.tab_settings", "studio.tab_buddies", "studio.tab_animations", "studio.tab_preview",
	"studio.tab_export", "studio.tab_ai", "studio.tab_keys", "studio.tab_labels", "studio.tab_help"]

## True when the app is showing the Studio; false when it was run on its own (F6), in which
## case it reads the settings and sets up the window itself.
var hosted := false
## Only the Settings page, with a Close button. Set it before the Studio is added to the scene.
var compact := false
## Compact, and only the help: no Settings page behind it. For a build that hides Settings
## (see [member BuddyConfig.settings_in_menu]), whose Help must not be a way round that.
var help_only := false
## The settings the Settings tab changes. The app passes its own; otherwise they are read from disk.
var settings: AppSettings = null
## The mate that opened the Studio, if any: the Settings tab can change its character and size.
var stage: MateStage = null
## The tab to start on (one of [constant TABS]).
var start_tab := "settings"
## Every buddy, shared by the tabs.
var library := CharacterLibrary.new()
## Runs slow work in the background (see [method run_job]).
var jobs: BackgroundJobs

var _selected: CharacterLibrary.CharacterInfo = null
var _status: Label
var _tabs: TabContainer
var _shown := PackedStringArray()  # the names of the tabs this Studio has, in the order they are shown
var _built := {}  # tab name -> the Control built for it
# Compact only: the column the page sits in, and the button that swaps Settings and Help.
var _compact_column: VBoxContainer
var _help_button: Button
# For --verbose (see _log_buttons): whether scrolling is being listened for, and whether a
# fresh list of the buttons is already on its way.
var _logs_after_scrolling := false
var _log_is_due := false


func _ready() -> void:
	if not hosted:
		# Run on its own (F6): read the settings the app would, and use an ordinary window.
		BuddyConfig.use(BuddyConfig.load_all())
		StudioUI.make_window_ordinary(get_window(), Labels.text("app.studio_title"), Vector2i(1280, 820))
	if settings == null:
		settings = AppSettings.load_from_disk()
		Sounds.chosen = settings.sounds_folder
	if not hosted:
		Labels.use_language(Labels.resolve(settings.language))
	theme = StudioUI.make_theme(Platform.inside_window())
	jobs = BackgroundJobs.new()
	add_child(jobs)
	library.scan()
	# Start on the buddy of the mate that opened the Studio, else the one a new mate starts as.
	var wanted := stage.settings.character if stage != null else CharacterLibrary.default_id()
	_selected = library.find(wanted)
	if _selected == null and not library.available().is_empty():
		_selected = library.available()[0]
	_build()
	if not Platform.inside_window():
		get_window().files_dropped.connect(add_paths)
	if Log.verbose and compact:
		_log_buttons()


## With --verbose, says where each button of the Settings page is, in screen pixels, once the
## page has been laid out. The automatic test on a phone presses them by these.
func _log_buttons() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	if not _logs_after_scrolling:
		# A page longer than the screen: the buttons are somewhere else once it is scrolled,
		# so they are listed again whenever it comes to rest.
		_logs_after_scrolling = true
		for scroller: ScrollContainer in find_children("*", "ScrollContainer", true, false):
			scroller.get_v_scroll_bar().value_changed.connect(_log_buttons_soon)
	var scale := get_window().content_scale_factor
	# (The window may not start at the screen's top left: below the status bar on Android.)
	var origin := AndroidBackground.screen_origin()
	for button: Button in find_children("*", "Button", true, false):
		if button.text != "" and button.is_visible_in_tree():
			var press := Vector2(origin) + (button.global_position + button.size / 2.0) * scale
			Log.info("Settings button \"%s\" at %d,%d" % [button.text, press.x, press.y])
	# Then (last, so the buttons above are all in the log by the time this is) the part of the
	# page in sight, how long the whole page is, and the middle of its scroll bar's handle. The
	# test brings a button lower down into sight by dragging that handle with a finger, as a
	# person would: a finger on one of the page's cards does not move the page.
	for scroller: ScrollContainer in find_children("*", "ScrollContainer", true, false):
		if not scroller.is_visible_in_tree():
			continue
		var shown := scroller.get_global_rect()
		var bar := scroller.get_v_scroll_bar()
		var line := "Settings page shows %d to %d of %d" % [origin.y + shown.position.y * scale, origin.y + shown.end.y * scale, bar.max_value * scale]
		if bar.visible and bar.max_value > bar.min_value:
			# (The handle covers the part of the bar that the part in sight is of the whole page.)
			var track := bar.get_global_rect()
			var middle := (bar.value - bar.min_value + bar.page / 2.0) / (bar.max_value - bar.min_value)
			var handle := Vector2(origin) + Vector2(track.get_center().x, track.position.y + track.size.y * middle) * scale
			line += "; the handle of its scroll bar at %d,%d" % [handle.x, handle.y]
		else:
			line += "; no scroll bar"
		Log.info(line)


# Lists the buttons again a moment after the page was scrolled (not once for every pixel).
func _log_buttons_soon(_scrolled_to: float = 0.0) -> void:
	if _log_is_due:
		return
	_log_is_due = true
	await get_tree().create_timer(0.6).timeout
	_log_is_due = false
	_log_buttons()


func _build() -> void:
	var background := ColorRect.new()
	background.color = StudioUI.BACKGROUND
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)

	# On a phone the page keeps clear of the status bar and the camera cut-out.
	var keep_clear := Platform.safe_margins(get_window())
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	var sides := ["left", "top", "right", "bottom"]
	for i in range(4):
		margin.add_theme_constant_override("margin_" + sides[i], 10 + roundi(keep_clear[i]))
	add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	margin.add_child(column)

	# Title bar: the name, and a line saying what just happened. Compact, the window may be
	# as narrow as a phone, so that line goes underneath and a Close button takes its place.
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation", 12)
	# Compact, the window may be as narrow as a phone: the heading is just "Settings" (the
	# window's own title, set by the app, still says "<app> - Settings").
	var title := StudioUI.heading(Labels.text("app.studio_title" if not compact
			else "studio.tab_help" if help_only else "studio.tab_settings"))
	title.add_theme_font_size_override("font_size", 22)
	bar.add_child(title)
	column.add_child(bar)
	_status = StudioUI.note("")
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if compact:
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		title.clip_text = true
		StudioUI.fit_text(title)
		bar.add_child(StudioUI.button(Labels.text("studio.close"), func() -> void: close_requested.emit()))
		_status.visible = false  # (shown when there is something to say)
		column.add_child(_status)
	else:
		_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		_status.autowrap_mode = TextServer.AUTOWRAP_OFF
		_status.clip_text = true
		StudioUI.fit_text(_status)
		bar.add_child(_status)

	if compact:
		_compact_column = column
		if help_only:
			_show_compact_page("help")
			return
		_show_compact_page("settings")
		# The help is one button away, next to Close.
		_help_button = StudioUI.button(Labels.text("studio.help_button"), func() -> void:
			show_tab("settings" if _compact_help_showing() else "help"))
		bar.add_child(_help_button)
		bar.move_child(_help_button, bar.get_child_count() - 2)
		if start_tab == "help":
			show_tab("help")
		return

	_tabs = TabContainer.new()
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(_tabs)
	for i in range(TABS.size()):
		if TABS[i] == "keys" and not BuddyConfig.current().allow_api_keys:
			continue
		# An empty holder for now: what goes in it is made when the tab is first shown.
		var holder := MarginContainer.new()
		holder.name = TABS[i]
		_tabs.add_child(holder)
		_tabs.set_tab_title(_shown.size(), Labels.text(TAB_TITLES[i]))
		_shown.append(TABS[i])
	_tabs.tab_changed.connect(func(index: int) -> void: tab(_shown[index]))
	show_tab(start_tab)
	tab(_shown[_tabs.current_tab])


## The Control of the tab called [param key] (one of [constant TABS]), building it if this is
## the first time it is wanted. Null when there is no such tab (as in [member compact]).
func tab(key: String) -> Control:
	if _built.has(key):
		return _built[key]
	if _tabs == null or not _shown.has(key):
		return null
	var made := _make_tab(key)
	_built[key] = made
	_tabs.get_child(_shown.find(key)).add_child(made)
	# The editor and the preview keep a list of their own; put them on the buddy that is picked.
	if _selected != null and made.has_method("open_folder"):
		made.call("open_folder", _selected.folder)
	return made


## Builds the tab called [param key]. Tabs written for the Studio get [code]setup(studio)[/code]
## called, and read what is picked from the Studio themselves.
func _make_tab(key: String) -> Control:
	var made: Control
	match key:
		"settings":
			made = preload("res://tools/studio/settings_tab.gd").new()
		"buddies":
			made = preload("res://tools/studio/buddies_tab.gd").new()
		"export":
			made = preload("res://tools/studio/export_tab.gd").new()
		"ai":
			made = preload("res://tools/studio/ai_tab.gd").new()
		"keys":
			made = preload("res://tools/studio/keys_tab.gd").new()
		"labels":
			made = preload("res://tools/studio/labels_tab.gd").new()
		"help":
			made = preload("res://tools/studio/help_tab.gd").new()
		"animations":
			made = preload("res://tools/animation_editor.tscn").instantiate()
			made.connect("export_requested", func(folder: String, clip: String) -> void:
				tab("export").call("show_clip", folder, clip)
				show_tab("export"))
			made.connect("prompt_requested", func(folder: String, clip: String) -> void:
				tab("ai").call("show_clip", folder, clip)
				show_tab("ai"))
			made.connect("saved", func(_folder: String) -> void: refresh())
			# A buddy picked in the editor's own list is picked in the other tabs too.
			made.connect("character_picked", select_folder)
		"preview":
			made = preload("res://tools/character_preview.tscn").instantiate()
	if made.has_method("setup"):
		made.call("setup", self)
	else:
		# The editor and the preview also run on their own; here they share the Studio's buddies.
		made.set("embedded", true)
		made.set("library", library)
		if key == "preview":
			made.set("player", settings)
	return made


## The tab that is showing (one of [constant TABS]).
func current_tab() -> String:
	if compact:
		return "help" if _compact_help_showing() else "settings"
	if _tabs != null and _tabs.current_tab >= 0 and _tabs.current_tab < _shown.size():
		return _shown[_tabs.current_tab]
	return start_tab


## True if a tab where something typed in can be left unsaved (the AI prompts, the AI key, the
## labels, the export) has been opened, so building the Studio again could lose it. (The Animations
## tab asks about its own changes: see [method close_when_done].)
func may_hold_unsaved_work() -> bool:
	for key in ["ai", "keys", "labels", "export"]:
		if _built.has(key):
			return true
	return false


## Builds every page again, in the language that is now in use, and goes back to the tab that was
## showing. Anything typed in and not saved is lost (see [method may_hold_unsaved_work]): call it
## through [method close_when_done], and deferred from a page of the Studio, which is thrown away.
func relabel() -> void:
	var showing := current_tab()
	for child in get_children():
		if child != jobs:
			remove_child(child)
			child.queue_free()
	_built.clear()
	_shown.clear()
	_tabs = null
	_compact_column = null
	_help_button = null
	start_tab = showing
	_build()
	if not Platform.inside_window():
		get_window().title = Labels.text("app.studio_title" if not compact else "app.help_title" if help_only
				else "app.settings_title")


## Switches to the tab called [param key] (one of [constant TABS]). Compact, only "settings"
## and "help" exist, and the Help button swaps between them.
func show_tab(key: String) -> void:
	if compact:
		if key == "help" or (key == "settings" and not help_only):
			_show_compact_page(key)
		return
	if _tabs != null and _shown.has(key):
		_tabs.current_tab = _shown.find(key)


## Opens the help on the page with this id (see [HelpPages]); "about" is About and credits.
func show_help(page_id: String = "") -> void:
	show_tab("help")
	var help := tab("help")
	if help != null and page_id != "":
		help.call("show_topic", page_id)


## Compact: shows the Settings page or the help in the one column, building each the first
## time it is wanted.
func _show_compact_page(key: String) -> void:
	if _compact_column == null:
		return
	if not _built.has(key):
		var page := _make_tab(key)
		page.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_compact_column.add_child(page)
		_built[key] = page
	for other: String in ["settings", "help"]:
		if _built.has(other):
			(_built[other] as Control).visible = other == key
	if _help_button != null:
		_help_button.text = Labels.text("studio.help_back") if key == "help" else Labels.text("studio.help_button")


func _compact_help_showing() -> bool:
	return _built.has("help") and (_built["help"] as Control).visible


# ---- Shared state -----------------------------------------------------------------------------

## The buddy picked, or null.
func selected() -> CharacterLibrary.CharacterInfo:
	return _selected


## Picks [param info] in every tab.
func select(info: CharacterLibrary.CharacterInfo) -> void:
	_selected = info
	selection_changed.emit(info)
	if info != null:
		for key: String in ["animations", "preview"]:
			if _built.has(key):
				_built[key].call("open_folder", info.folder)


## Makes [param mate] the mate the Settings tab changes the character and size of.
func set_stage(mate: MateStage) -> void:
	if mate != null and mate != stage:
		stage = mate
		if _built.has("settings"):
			_built["settings"].call("refresh")


## Picks the buddy with this id (if there is one).
func select_id(id: String) -> void:
	var info := library.find(id)
	if info != null:
		select(info)


## Picks the buddy in [param folder] (if there is one).
func select_folder(folder: String) -> void:
	for info in library.available():
		if info.folder == folder:
			select(info)
			return


## Calls [param close] once nothing would be lost by closing the Studio (or quitting the app):
## the Animations tab asks first if it has changes that are not saved yet, and is brought to the
## front to do so, as the app may be quitting from a mate's menu with the Studio behind other
## windows. Nothing happens if the user goes back to the changes.
func close_when_done(close: Callable) -> void:
	var editor: Node = _built.get("animations")
	if editor != null and editor.call("has_unsaved_changes"):
		show_tab("animations")
		StudioUI.bring_to_front(get_window())
		editor.call("finish_editing", close)
	else:
		close.call()


## The pictures and folders of frames in [param folder] that changes not saved yet in the
## Animations tab still use, for adding [param paths] to that buddy from another tab: adding
## leaves them where they are (see [method BuddyImporter.add_files]). Empty when that tab was
## not opened, or has nothing waiting to be saved for that buddy.
func pictures_in_use(folder: String, paths: PackedStringArray) -> PackedStringArray:
	var editor: Node = _built.get("animations")
	return editor.call("pictures_in_use", folder, paths) if editor != null else PackedStringArray()


## Looks for buddies again (after something was added or changed) and picks [param select_after]
## (an id), or the buddy that was picked before. If that one has gone, the one the Animations tab
## moved on to is picked (see [method _instead_of_gone]). [param added] says pictures were just
## added to a buddy from another tab (see [method report_added]); the Animations tab is told.
func refresh(select_after: String = "", added: Dictionary = {}) -> void:
	var keep := select_after if select_after != "" else (_selected.id if _selected != null else "")
	library.scan()
	if _built.has("animations"):
		_built["animations"].call("refresh", added)
	if _built.has("preview"):
		_built["preview"].call("refresh")
	characters_changed.emit()
	var info := library.find(keep)
	if info == null:
		info = _instead_of_gone()
	select(info)


## The buddy to pick when the one picked is not there any more (it was deleted, say): the one the
## Animations tab moved on to, if it has been opened, so every tab shows the same buddy (that tab
## only shows buddies made of pictures, and the first buddy is the drawn one built into the app);
## else the first buddy. Null when there are none.
func _instead_of_gone() -> CharacterLibrary.CharacterInfo:
	var editor: Node = _built.get("animations")
	if editor != null:
		var folder: String = editor.call("edited_folder")
		for info in library.available():
			if info.folder == folder:
				return info
	return library.available()[0] if not library.available().is_empty() else null


## Shows a message in the title bar.
func say(text: String, problem: bool = false) -> void:
	_status.text = text
	if compact:
		_status.visible = text != ""
	_status.add_theme_color_override("font_color", StudioUI.WARNING if problem else StudioUI.MUTED)
	if problem:
		Log.error(text)


## Copies [param text] to the clipboard and says so.
func copy_to_clipboard(text: String) -> void:
	DisplayServer.clipboard_set(text)
	say(Labels.text("studio.copied"))


## Runs [param work] on a background thread, then [param done] with its result on the main
## thread. Used for imports and exports, which can take a few seconds for big animations.
func run_job(work: Callable, done: Callable) -> void:
	say(Labels.text("studio.working"))
	jobs.run(work, done, "Buddy Studio job")


# ---- Adding buddies ---------------------------------------------------------------------------

## Asks for pictures, GIFs or .zip files and adds them as a new buddy. With [param adopt], the
## mate that opened the Studio then becomes that buddy.
func add_from_files(adopt: bool = false) -> void:
	StudioUI.pick(self, Labels.text("app.import_title"), FileDialog.FILE_MODE_OPEN_FILES, StudioUI.buddy_file_filters(),
		func(paths: PackedStringArray) -> void: add_paths(paths, adopt))


## Adds [param paths] (pictures, GIFs, folders, .zip files) as new buddies. Files dragged onto
## the Studio end up here too.
func add_paths(paths: PackedStringArray, adopt: bool = false) -> void:
	var dest := CharacterLibrary.save_folder()
	run_job(func() -> Array: return BuddyImporter.import_paths(paths, dest, BuddyImporter.Mode.NEW),
		func(results: Variant) -> void: report_import(results, adopt))


## Shows what adding [param paths] (pictures and GIFs) to the buddy in [param folder] from one of
## the tabs other than Animations did ([param results]: what [method BuddyImporter.add_files]
## gave), as [method report_import] does. If they were added, the Animations tab takes the new
## pictures in the way its own Add pictures does (see its [code]refresh[/code]): an animation
## renamed there whose old name they have is no clash, and Undo is kept.
func report_added(folder: String, paths: PackedStringArray, results: Array) -> void:
	var moved := PackedStringArray()
	var added := false
	for result: BuddyImporter.Result in results:
		moved.append_array(result.set_aside)
		added = added or result.ok
	report_import(results, false, {"folder": folder, "paths": paths, "moved": moved} if added else {})


## Shows what an import did, and picks the first buddy it added or changed. With [param adopt],
## the mate that opened the Studio becomes that buddy. [param added] is passed on to
## [method refresh] (see [method report_added]). The whole report is shown in a message box when
## something could not be added, when there was more than one buddy, or when a file was moved
## into a buddy's _removed folder (see [member BuddyImporter.Result.set_aside]), so it is known
## where it went; otherwise the first line is said.
func report_import(results: Array, adopt: bool = false, added: Dictionary = {}) -> void:
	var lines := PackedStringArray()
	var first := ""
	var problems := false
	var moved_aside := false
	for result: BuddyImporter.Result in results:
		lines.append(result.summary())
		Log.info(result.summary())
		if result.ok:
			Achievements.current().add("buddies_made")
		if result.ok and first == "":
			first = result.id
		problems = problems or not result.ok
		moved_aside = moved_aside or (result.ok and not result.set_aside.is_empty())
	refresh(first, added)
	if adopt and first != "" and stage != null and is_instance_valid(stage) and stage.brain != null:
		stage.set_character(first)
		characters_changed.emit()  # (so the Settings tab shows the mate's new character)
	say(lines[0].get_slice("\n", 0) if not lines.is_empty() else "", problems)
	if problems or lines.size() > 1 or moved_aside:
		StudioUI.tell(self, Labels.text("app.import_title"), "\n\n".join(lines))


func _exit_tree() -> void:
	library.close_all()
