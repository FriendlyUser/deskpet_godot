extends HSplitContainer
## BUDDY STUDIO, Buddies tab: the list of every buddy, and buttons to make, import, copy,
## rename and delete them, or to add sprites to one.
##
## All the work is done by [BuddyImporter]; this tab only asks the questions and shows the
## answers. The little pictures in the list are made in the background, and a buddy's files are
## only checked when "Check its files" is pressed, so picking a buddy is instant. Buddies that ship inside a finished build cannot be changed in place, so the tab
## offers "Make an editable copy" for those: the copy goes in the user's own folder and, because
## that folder is searched first, can even keep the original's name and replace it.

var _studio: Node
var _list: ItemList
var _infos: Array[CharacterLibrary.CharacterInfo] = []
var _picture: TextureRect
var _details: Label
var _report: TextEdit
var _buttons: Dictionary = {}  # label key -> Button, to enable and disable them
var _thumbnails: Dictionary = {}  # folder -> Texture2D (made once, in the background)
var _thumbnails_wanted := false  # true while a background job is making them


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	studio.characters_changed.connect(_fill)
	studio.selection_changed.connect(_show)
	_build()
	_fill()
	_show(studio.selected())


func _build() -> void:
	split_offset = 420

	# Left: the list and the buttons.
	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(380, 0)
	left.add_theme_constant_override("separation", 6)
	add_child(left)
	left.add_child(StudioUI.heading(Labels.text("studio.buddies_heading")))
	_list = ItemList.new()
	_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_list.fixed_icon_size = Vector2i(48, 48)
	_list.icon_mode = ItemList.ICON_MODE_LEFT
	_list.item_selected.connect(func(index: int) -> void: _studio.select(_infos[index]))
	left.add_child(_list)
	var grid := GridContainer.new()
	grid.columns = 2
	left.add_child(grid)
	for key in ["studio.new_buddy", "studio.import_folder", "studio.import_files", "studio.add_sprites",
			"studio.duplicate", "studio.rename", "studio.delete", "studio.open_folder", "studio.check", "studio.reload"]:
		var b := StudioUI.button(Labels.text(key), _on_button.bind(key))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(b)
		_buttons[key] = b
	left.add_child(StudioUI.note(Labels.text("studio.drop_hint")))

	# Right: the buddy's picture, where it lives, and the checker's report.
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 8)
	add_child(right)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 14)
	right.add_child(top)
	var frame := PanelContainer.new()
	frame.custom_minimum_size = Vector2(180, 180)
	top.add_child(frame)
	_picture = TextureRect.new()
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	frame.add_child(_picture)
	_details = StudioUI.label("", true)
	_details.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_details.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(_details)
	_report = StudioUI.report_box()
	_report.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_report.placeholder_text = Labels.text("studio.check_hint")
	right.add_child(_report)


# ---- The list ------------------------------------------------------------------------------------

func _fill() -> void:
	_infos = _studio.library.available().duplicate()
	_list.clear()
	var missing := PackedStringArray()
	for info in _infos:
		if info.drawn and not _thumbnails.has(info.folder):
			_thumbnails[info.folder] = StudioUI.thumbnail(info)
		elif not _thumbnails.has(info.folder):
			missing.append(info.folder)
		var where := Labels.text("studio.where_builtin") if info.is_bundled() else Labels.text("studio.where_user")
		var kind := Labels.text("studio.kind_drawn") if info.drawn else Labels.text("studio.kind_pictures")
		_list.add_item("%s   (%s, %s)" % [info.display_name, kind, where], _thumbnails.get(info.folder))
	_make_thumbnails(missing)


## Makes the little pictures for [param folders] on a background thread (each means reading a
## whole sprite sheet), then puts them in the list.
func _make_thumbnails(folders: PackedStringArray) -> void:
	if folders.is_empty() or _thumbnails_wanted:
		return
	_thumbnails_wanted = true
	_studio.jobs.run(func() -> Dictionary:
		var images := {}
		for folder in folders:
			images[folder] = StudioUI.thumbnail_image(folder)
		return images,
		func(images: Variant) -> void:
			_thumbnails_wanted = false
			for folder: String in (images as Dictionary).keys():
				var image: Image = images[folder]
				_thumbnails[folder] = ImageTexture.create_from_image(image) if image != null else null
			for i in range(_infos.size()):
				_list.set_item_icon(i, _thumbnails.get(_infos[i].folder))
			var now: CharacterLibrary.CharacterInfo = _studio.selected()
			if now != null:
				_picture.texture = _thumbnails.get(now.folder)
			# Buddies that turned up while these were being made are done next.
			var later := PackedStringArray()
			for info in _infos:
				if not _thumbnails.has(info.folder):
					later.append(info.folder)
			_make_thumbnails(later))


func _show(info: CharacterLibrary.CharacterInfo) -> void:
	var index := _infos.find(info)
	if index >= 0:
		_list.select(index)
		_list.ensure_current_is_visible()
	var none := info == null
	for key: String in _buttons.keys():
		(_buttons[key] as Button).disabled = none and key not in ["studio.new_buddy", "studio.import_folder",
			"studio.import_files", "studio.reload"]
	_report.text = ""
	if none:
		_picture.texture = null
		_details.text = ""
		return
	var editable := info.writable and not (info.drawn and info.id == CharacterLibrary.BUILT_IN_ID)
	(_buttons["studio.rename"] as Button).disabled = not editable
	(_buttons["studio.delete"] as Button).disabled = not editable
	(_buttons["studio.add_sprites"] as Button).disabled = not info.writable or info.drawn
	# A buddy inside a finished build lives in its package, not in a folder on disk.
	(_buttons["studio.open_folder"] as Button).disabled = not info.writable or not Platform.can_open_folders()
	_picture.texture = _thumbnails.get(info.folder)
	var where := ProjectSettings.globalize_path(info.folder) if info.writable \
			else Labels.text("studio.read_only", {"name": info.display_name})
	_details.text = "%s\nid: %s\n%s\n%s" % [info.display_name, info.id, where,
		(Labels.text("studio.where_builtin") if info.is_bundled() else Labels.text("studio.where_user"))]


## Writes the checker's report on [param info]. The full check decodes every animation, so it
## runs in the background.
func _check(info: CharacterLibrary.CharacterInfo) -> void:
	if info.drawn:
		_report.text = PackChecker.report_for_folder(info.folder)
		return
	_report.text = Labels.text("studio.working")
	var folder := info.folder
	_studio.run_job(func() -> String: return PackChecker.report_for_folder(folder),
		func(text: Variant) -> void:
			var now: CharacterLibrary.CharacterInfo = _studio.selected()
			if now != null and now.folder == folder:
				_report.text = str(text)
			_studio.say(""))


# ---- The buttons -----------------------------------------------------------------------------------

func _on_button(key: String) -> void:
	var info: CharacterLibrary.CharacterInfo = _studio.selected()
	var dest := CharacterLibrary.save_folder()
	match key:
		"studio.new_buddy":
			_ask_new_buddy()
		"studio.import_folder":
			StudioUI.pick(self, Labels.text(key), FileDialog.FILE_MODE_OPEN_DIR, PackedStringArray(),
				func(paths: PackedStringArray) -> void: _studio.add_paths(paths))
		"studio.import_files":
			_studio.add_from_files()
		"studio.add_sprites":
			if info == null:
				return
			var folder := info.folder
			StudioUI.pick(self, Labels.text(key), FileDialog.FILE_MODE_OPEN_FILES, StudioUI.buddy_file_filters(),
				func(paths: PackedStringArray) -> void:
					_studio.run_job(func() -> Array: return [BuddyImporter.add_files(folder, paths)],
						func(results: Variant) -> void: _studio.report_import(results)))
		"studio.duplicate":
			if info == null:
				return
			var folder := info.folder
			StudioUI.ask_text(self, Labels.text("studio.duplicate"), Labels.text("studio.new_name"),
				Labels.text("studio.duplicate_title", {"name": info.display_name}),
				func(new_name: String) -> void:
					# A drawn character can only be copied inside the project.
					var target := CharacterLibrary.APP_FOLDER if info.drawn else dest
					_studio.run_job(func() -> Array: return [BuddyImporter.duplicate_character(folder, target, new_name)],
						func(results: Variant) -> void: _studio.report_import(results)))
		"studio.rename":
			if info == null:
				return
			var folder := info.folder
			StudioUI.ask_text(self, Labels.text("studio.rename_title"), Labels.text("studio.new_name"), info.display_name,
				func(new_name: String) -> void:
					var problem := BuddyImporter.rename_character(folder, new_name)
					if problem != "":
						_studio.say(problem, true)
					else:
						_studio.refresh()
						_studio.say(Labels.text("studio.done_renamed", {"name": new_name})))
		"studio.delete":
			if info == null:
				return
			var folder := info.folder
			var old_name := info.display_name
			StudioUI.confirm(self, Labels.text("studio.delete"),
				Labels.text("studio.delete_confirm", {"name": old_name, "folder": ProjectSettings.globalize_path(folder)}),
				func() -> void:
					var problem := BuddyImporter.delete_character(folder)
					if problem != "":
						_studio.say(problem, true)
					else:
						_thumbnails.erase(folder)
						_studio.refresh()
						_studio.say(Labels.text("studio.done_deleted", {"name": old_name})))
		"studio.open_folder":
			if info != null:
				var problem := Platform.open_folder(info.folder)
				if problem != "":
					_studio.say(problem, true)
		"studio.check":
			if info != null:
				_check(info)
		"studio.reload":
			_studio.refresh()


## The "New buddy" dialog: a name, what to start from, and where to save it.
func _ask_new_buddy() -> void:
	var dialog := ConfirmationDialog.new()
	dialog.title = Labels.text("studio.new_title")
	dialog.ok_button_text = Labels.text("studio.ok")
	dialog.cancel_button_text = Labels.text("studio.cancel")
	var form := VBoxContainer.new()
	form.custom_minimum_size = Vector2(560, 0)
	dialog.add_child(form)
	var name_edit := StudioUI.line_edit("", "My Buddy")
	StudioUI.field(form, Labels.text("studio.new_name"), name_edit)
	var starts := ["template", "files"]
	var start := StudioUI.options([Labels.text("studio.new_from_template"), Labels.text("studio.new_from_files")])
	if OS.has_feature("editor"):
		starts.append("drawn")
		start.add_item(Labels.text("studio.new_from_drawn"))
	StudioUI.field(form, Labels.text("studio.new_start"), start)
	# Where it can go: the usual folder, and (from the editor) inside the project to ship it.
	var places := PackedStringArray([CharacterLibrary.save_folder()])
	if OS.has_feature("editor") and not places.has(CharacterLibrary.APP_FOLDER):
		places.append(CharacterLibrary.APP_FOLDER)
	var where := StudioUI.options(Array(places))
	StudioUI.field(form, Labels.text("studio.new_where"), where)
	dialog.register_text_enter(name_edit)
	dialog.confirmed.connect(func() -> void:
		var chosen := name_edit.text.strip_edges()
		var kind: String = starts[start.selected]
		var dest := places[where.selected] if kind != "drawn" else CharacterLibrary.APP_FOLDER
		dialog.queue_free()
		if chosen == "":
			_studio.say(Labels.text("studio.new_name") + "?", true)
			return
		if kind == "files":
			StudioUI.pick(self, Labels.text("studio.new_from_files"), FileDialog.FILE_MODE_OPEN_FILES,
				StudioUI.buddy_file_filters(), func(paths: PackedStringArray) -> void:
					_studio.run_job(func() -> Array: return [BuddyImporter.import_files(paths, dest, BuddyImporter.Mode.NEW, chosen)],
						func(results: Variant) -> void: _studio.report_import(results)))
		else:
			_studio.run_job(func() -> Array: return [BuddyImporter.create(chosen, dest, kind)],
				func(results: Variant) -> void: _studio.report_import(results)))
	dialog.canceled.connect(dialog.queue_free)
	add_child(dialog)
	dialog.popup_centered(Vector2i(600, 200))
	name_edit.grab_focus()
