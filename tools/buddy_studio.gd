extends Control
## BUDDY STUDIO: everything for making and changing buddies, in one window.
##
## Open it from a mate (right-click > Character > Buddy Studio...), or in the Godot editor open
## res://tools/buddy_studio.tscn and press F6 (Run Current Scene).
##
## The tabs:
## [br]- [b]Buddies[/b]: every buddy, where it lives, and buttons to make, import, copy, rename and
##   delete them, or add sprites to one. Pictures, GIFs, folders and .zip files can also be
##   dragged onto the window.
## [br]- [b]Animations[/b]: the animation editor (tools/animation_editor.gd): point each animation at
##   its pictures, set the grid, speed and feet, and save.
## [br]- [b]Preview[/b]: the buddy doing anything it can do (tools/character_preview.gd).
## [br]- [b]Export GIF / PNG[/b]: save animations, or a recorded performance, as files.
## [br]- [b]AI prompts[/b]: prompts to paste into any AI image tool. (No AI is built in.)
## [br]- [b]AI keys[/b]: where a user can add their OWN Google Gemini or Anthropic key, so the AI
##   prompts tab can write descriptions and draw pictures with it. Optional, never shipped with
##   a key, and hidden when config/buddy_config.json says "allow_api_keys": false.
## [br]- [b]Labels[/b]: rename any text the app shows.
## [br]- [b]Folders[/b]: where buddies live, the inbox, and where exports go.
##
## The tabs share one [CharacterLibrary] and one selected buddy: picking a buddy in one tab
## picks it in the others. Long jobs (imports, exports) run on a background thread via
## [method run_job], so the window never freezes.

## Emitted when the list of buddies may have changed (after an import, a rename...).
signal characters_changed
## Emitted when another buddy is picked. [param info] may be null when there are none.
signal selection_changed(info: CharacterLibrary.CharacterInfo)

const TabBuddies := preload("res://tools/studio/buddies_tab.gd")
const TabExport := preload("res://tools/studio/export_tab.gd")
const TabAi := preload("res://tools/studio/ai_tab.gd")
const TabLabels := preload("res://tools/studio/labels_tab.gd")
const TabFolders := preload("res://tools/studio/folders_tab.gd")
const TabKeys := preload("res://tools/studio/keys_tab.gd")
const AnimationEditorScene := preload("res://tools/animation_editor.tscn")
const PreviewScene := preload("res://tools/character_preview.tscn")

## True when the app opened the Studio in a window of its own; false when it was run on its
## own (F6), in which case it sets up the window itself.
var hosted := false
## Every buddy, shared by the tabs.
var library := CharacterLibrary.new()

var _selected: CharacterLibrary.CharacterInfo = null
var _status: Label
var _tabs: TabContainer
var _editor: Control
var _preview: Control
var _export_tab: Control
var _ai_tab: Control
var _jobs: Array[Dictionary] = []


func _ready() -> void:
	if not hosted:
		# Run on its own (F6): read the settings the app would, and use an ordinary window.
		BuddyConfig.use(BuddyConfig.load_all())
		_make_window_ordinary()
	theme = StudioUI.make_theme()
	_build()
	get_window().files_dropped.connect(_on_files_dropped)
	library.scan()
	characters_changed.emit()
	# The default buddy is picked first; it is the one people are most likely to look at.
	var start := library.find(CharacterLibrary.default_id())
	select(start if start != null else (library.available()[0] if not library.available().is_empty() else null))


func _make_window_ordinary() -> void:
	StudioUI.make_window_ordinary(get_window(), Labels.text("app.studio_title"), Vector2i(1280, 820))


func _build() -> void:
	var background := ColorRect.new()
	background.color = StudioUI.BACKGROUND
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 10)
	add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	margin.add_child(column)

	# Title bar: the Studio's name and a line saying what just happened.
	var bar := HBoxContainer.new()
	var title := StudioUI.heading(Labels.text("app.studio_title"))
	title.add_theme_font_size_override("font_size", 22)
	bar.add_child(title)
	_status = StudioUI.note("")
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_status.autowrap_mode = TextServer.AUTOWRAP_OFF
	_status.clip_text = true
	bar.add_child(_status)
	column.add_child(bar)

	_tabs = TabContainer.new()
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(_tabs)

	_add_tab(TabBuddies.new(), "studio.tab_buddies")
	_editor = AnimationEditorScene.instantiate()
	_editor.set("embedded", true)
	_add_tab(_editor, "studio.tab_animations")
	_editor.connect("export_requested", func(folder: String, clip: String) -> void:
		_export_tab.call("show_clip", folder, clip)
		show_tab(_export_tab))
	_editor.connect("prompt_requested", func(folder: String, clip: String) -> void:
		_ai_tab.call("show_clip", folder, clip)
		show_tab(_ai_tab))
	_editor.connect("saved", func(_folder: String) -> void: refresh())
	_preview = PreviewScene.instantiate()
	_preview.set("embedded", true)
	_add_tab(_preview, "studio.tab_preview")
	_export_tab = TabExport.new()
	_add_tab(_export_tab, "studio.tab_export")
	_ai_tab = TabAi.new()
	_add_tab(_ai_tab, "studio.tab_ai")
	if BuddyConfig.current().allow_api_keys:
		_add_tab(TabKeys.new(), "studio.tab_keys")
	_add_tab(TabLabels.new(), "studio.tab_labels")
	_add_tab(TabFolders.new(), "studio.tab_folders")

	# The editor and the preview have lists of their own; keep them on the same buddy.
	selection_changed.connect(func(info: CharacterLibrary.CharacterInfo) -> void:
		if info != null:
			_editor.call("open_folder", info.folder)
			_preview.call("open_folder", info.folder))


## Adds a tab; tabs written for the Studio get [code]setup(studio)[/code] called first.
func _add_tab(tab: Control, label_key: String) -> void:
	if tab.has_method("setup"):
		tab.call("setup", self)
	_tabs.add_child(tab)
	_tabs.set_tab_title(_tabs.get_tab_count() - 1, Labels.text(label_key))


## Switches to [param tab].
func show_tab(tab: Control) -> void:
	_tabs.current_tab = tab.get_index()


# ---- Shared state -----------------------------------------------------------------------------

## The buddy picked, or null.
func selected() -> CharacterLibrary.CharacterInfo:
	return _selected


## Picks [param info] in every tab.
func select(info: CharacterLibrary.CharacterInfo) -> void:
	_selected = info
	selection_changed.emit(info)


## Picks the buddy with this id (if there is one).
func select_id(id: String) -> void:
	var info := library.find(id)
	if info != null:
		select(info)


## Looks for buddies again (after something was added or changed) and picks [param select_after]
## (an id), or the buddy that was picked before.
func refresh(select_after: String = "") -> void:
	var keep := select_after if select_after != "" else (_selected.id if _selected != null else "")
	library.scan()
	_editor.call("refresh")
	_preview.call("refresh")
	characters_changed.emit()
	var info := library.find(keep)
	if info == null and not library.available().is_empty():
		info = library.available()[0]
	select(info)


## Shows a message in the title bar.
func say(text: String, problem: bool = false) -> void:
	_status.text = text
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
	var job := {"result": [], "done": done}
	job["task"] = WorkerThreadPool.add_task(func() -> void: (job["result"] as Array).append(work.call()),
		false, "Buddy Studio job")
	_jobs.append(job)


## Shows what an import did, and picks the first buddy it added or changed.
func report_import(results: Array) -> void:
	var lines := PackedStringArray()
	var first := ""
	var problems := false
	for result: BuddyImporter.Result in results:
		lines.append(result.summary())
		if result.ok and first == "":
			first = result.id
		problems = problems or not result.ok
	refresh(first)
	say(lines[0].get_slice("\n", 0) if not lines.is_empty() else "", problems)
	if problems or lines.size() > 1:
		StudioUI.tell(self, Labels.text("app.import_title"), "\n\n".join(lines))


func _process(_delta: float) -> void:
	for job in _jobs.duplicate():
		if WorkerThreadPool.is_task_completed(job["task"]):
			WorkerThreadPool.wait_for_task_completion(job["task"])
			_jobs.erase(job)
			var result: Variant = (job["result"] as Array)[0] if not (job["result"] as Array).is_empty() else null
			(job["done"] as Callable).call(result)


func _exit_tree() -> void:
	# A job still running is allowed to finish, so nothing is left half-written.
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job["task"])
	_jobs.clear()
	library.close_all()


## Files dragged onto the Studio become a new buddy.
func _on_files_dropped(files: PackedStringArray) -> void:
	var dest := CharacterLibrary.save_folder()
	run_job(func() -> Array: return BuddyImporter.import_paths(files, dest, BuddyImporter.Mode.NEW),
		func(results: Variant) -> void: report_import(results))
