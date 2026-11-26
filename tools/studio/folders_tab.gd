extends HBoxContainer
## BUDDY STUDIO, Folders tab: where buddies live, the inbox, and where exports go, for this
## computer. Saved to user://buddy_config.json, which is laid over the build's own
## res://config/buddy_config.json (see [BuddyConfig] for every setting and how folders are written).

var _studio: Node
var _search: ItemList
var _paths := PackedStringArray()  # the folders as written, in the order searched
var _save_to: LineEdit
var _inbox: LineEdit
var _inbox_on: CheckBox
var _watch: SpinBox
var _mode: OptionButton
var _exports: LineEdit

const MODES := ["update", "replace", "new"]


func setup(studio: Node) -> void:
	_studio = studio
	_build()
	_load()


func _build() -> void:
	add_theme_constant_override("separation", 16)
	var left := VBoxContainer.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.add_theme_constant_override("separation", 6)
	add_child(left)
	left.add_child(StudioUI.heading(Labels.text("studio.folders_heading")))
	left.add_child(StudioUI.label(Labels.text("studio.folders_search")))
	_search = ItemList.new()
	_search.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left.add_child(_search)
	var row := HBoxContainer.new()
	row.add_child(StudioUI.button(Labels.text("studio.folders_add"), func() -> void:
		StudioUI.pick(self, Labels.text("studio.folders_add"), FileDialog.FILE_MODE_OPEN_DIR, PackedStringArray(),
			func(paths: PackedStringArray) -> void:
				_paths.insert(0, paths[0].replace("\\", "/"))
				_show_search())))
	row.add_child(StudioUI.button(Labels.text("studio.folders_remove"), func() -> void: _move(0)))
	row.add_child(StudioUI.button(Labels.text("studio.folders_up"), func() -> void: _move(-1)))
	row.add_child(StudioUI.button(Labels.text("studio.folders_down"), func() -> void: _move(1)))
	left.add_child(row)
	left.add_child(StudioUI.note("{user} = %s    {exe} = %s\n{documents}, {desktop}, res://..., or any full path." % [
		ProjectSettings.globalize_path("user://"), ProjectSettings.globalize_path(BuddyConfig.resolve_path("{exe}"))]))

	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 6)
	add_child(right)
	_save_to = _folder_field(right, "studio.folders_save_to")
	_inbox = _folder_field(right, "studio.folders_inbox")
	_inbox_on = StudioUI.check(Labels.text("studio.folders_inbox_on"), true)
	right.add_child(_inbox_on)
	_watch = StudioUI.spin(0, 3600, 1, 5)
	StudioUI.field(right, Labels.text("studio.folders_watch"), _watch, 120)
	_mode = StudioUI.options(MODES)
	StudioUI.field(right, Labels.text("studio.folders_mode"), _mode, 120)
	_exports = _folder_field(right, "studio.folders_exports")
	var buttons := HBoxContainer.new()
	buttons.add_child(StudioUI.button(Labels.text("studio.save"), _save))
	buttons.add_child(StudioUI.button(Labels.text("studio.folders_process"), _process_inbox))
	right.add_child(buttons)


## A caption, a text box for a folder, and Browse / Open buttons.
func _folder_field(parent: Container, key: String) -> LineEdit:
	parent.add_child(StudioUI.label(Labels.text(key)))
	var row := HBoxContainer.new()
	var edit := StudioUI.line_edit()
	edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(edit)
	row.add_child(StudioUI.button(Labels.text("studio.browse"), func() -> void:
		StudioUI.pick(self, Labels.text(key), FileDialog.FILE_MODE_OPEN_DIR, PackedStringArray(),
			func(paths: PackedStringArray) -> void: edit.text = paths[0].replace("\\", "/"))))
	row.add_child(StudioUI.button(Labels.text("studio.open"), func() -> void:
		var folder := BuddyConfig.resolve_path(edit.text)
		DirAccess.make_dir_recursive_absolute(folder)
		OS.shell_open(ProjectSettings.globalize_path(folder))))
	parent.add_child(row)
	return edit


func _load() -> void:
	var config := BuddyConfig.current()
	_paths = config.characters_search.duplicate()
	_show_search()
	_save_to.text = config.characters_save_to
	_inbox.text = config.inbox_folder
	_inbox_on.button_pressed = config.inbox_enabled
	_watch.value = config.inbox_watch_seconds
	_mode.select(maxi(0, MODES.find(config.inbox_mode)))
	_exports.text = config.exports_folder


## Lists the search folders, each with where it really is and whether it is there yet.
func _show_search() -> void:
	var picked := _search.get_selected_items()
	_search.clear()
	for path in _paths:
		var resolved := BuddyConfig.resolve_path(path)
		var there := DirAccess.dir_exists_absolute(resolved)
		_search.add_item("%s   ->   %s %s" % [path, ProjectSettings.globalize_path(resolved),
			"" if there else Labels.text("studio.folders_missing")])
	if not picked.is_empty() and picked[0] < _paths.size():
		_search.select(picked[0])


## Moves the picked folder up (-1) or down (1) the list, or removes it (0).
func _move(direction: int) -> void:
	var picked := _search.get_selected_items()
	if picked.is_empty():
		return
	var index := picked[0]
	var path := _paths[index]
	_paths.remove_at(index)
	if direction != 0:
		var to := clampi(index + direction, 0, _paths.size())
		_paths.insert(to, path)
		_show_search()
		_search.select(to)
	else:
		_show_search()


func _save() -> void:
	var problem := BuddyConfig.save_user_settings({
		"characters_search": Array(_paths),
		"characters_save_to": _save_to.text.strip_edges(),
		"inbox_folder": _inbox.text.strip_edges(),
		"inbox_enabled": _inbox_on.button_pressed,
		"inbox_watch_seconds": _watch.value,
		"inbox_mode": MODES[_mode.selected],
		"exports_folder": _exports.text.strip_edges(),
	})
	if problem != "":
		_studio.say(problem, true)
		return
	_studio.say(Labels.text("studio.folders_saved", {"path": ProjectSettings.globalize_path(BuddyConfig.USER_FILE)}))
	_studio.refresh()
	_load()


func _process_inbox() -> void:
	var config := BuddyConfig.current()
	var inbox := config.inbox()
	if inbox == "":
		return
	var dest := CharacterLibrary.save_folder()
	var mode := BatchCommands.mode_from_text(config.inbox_mode)
	_studio.run_job(func() -> Array: return BuddyImporter.process_inbox(inbox, dest, mode),
		func(results: Variant) -> void:
			if (results as Array).is_empty():
				_studio.say(Labels.text("studio.folders_inbox_empty", {"path": ProjectSettings.globalize_path(inbox)}))
			else:
				_studio.report_import(results))
