extends VBoxContainer
## BUDDY STUDIO, Labels tab: rename any text the app shows (the menu, dance moves, routines,
## messages, and the Studio itself), or translate all of it.
##
## Double-click a line in the "Your text" column to change it. Words in braces, such as {name},
## are filled in by the app; keep them where you want the value to appear. Saving writes either
## user://labels.json (this computer) or, from the Godot editor, res://config/labels.json
## (shipped with every build). The menu uses the new text the next time it opens; window
## titles change the next time the app starts. See [Labels] for how it works.

var _studio: Node
var _filter: LineEdit
var _guessed: Label  # says when the filter showed the closest labels instead (a typo)
var _tree: Tree
var _target: OptionButton
var _targets := PackedStringArray()
var _edited := {}  # key -> text typed in this session (kept while the filter changes)


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	_build()
	_fill()


func _build() -> void:
	add_theme_constant_override("separation", 6)
	add_child(StudioUI.heading(Labels.text("studio.labels_heading")))
	var bar := HBoxContainer.new()
	bar.add_child(StudioUI.label(Labels.text("studio.labels_filter")))
	_filter = StudioUI.line_edit("", "menu.")
	_filter.custom_minimum_size = Vector2(280, 0)
	_filter.text_changed.connect(func(_t: String) -> void: _fill())
	bar.add_child(_filter)
	bar.add_child(StudioUI.label("   " + Labels.text("studio.labels_target")))
	_targets = PackedStringArray([BuddyConfig.USER_LABELS])
	_target = StudioUI.options([Labels.text("studio.labels_target_user")])
	if OS.has_feature("editor"):
		_targets.append(BuddyConfig.PROJECT_LABELS)
		_target.add_item(Labels.text("studio.labels_target_project"))
	bar.add_child(_target)
	bar.add_child(StudioUI.button(Labels.text("studio.save"), _save))
	bar.add_child(StudioUI.button(Labels.text("studio.labels_reset"), func() -> void:
		_edited.clear()
		for entry: Array in Labels.entries():
			_edited[entry[0]] = entry[1]
		_fill()))
	add_child(bar)
	_guessed = StudioUI.note("")
	_guessed.visible = false
	add_child(_guessed)

	_tree = Tree.new()
	_tree.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_tree.columns = 3
	_tree.column_titles_visible = true
	_tree.hide_root = true
	_tree.set_column_title(0, Labels.text("studio.labels_key"))
	_tree.set_column_title(1, Labels.text("studio.labels_default"))
	_tree.set_column_title(2, Labels.text("studio.labels_yours"))
	_tree.set_column_expand_ratio(0, 2)
	_tree.set_column_expand_ratio(1, 3)
	_tree.set_column_expand_ratio(2, 3)
	_tree.item_edited.connect(func() -> void:
		var item := _tree.get_edited()
		_edited[item.get_text(0)] = item.get_text(2))
	add_child(_tree)


## Lists every label whose key, default or current text contains the filter. If none does,
## the filter may be mistyped, and the labels whose key is closest to it are listed instead
## ([method StudioUI.closest]).
func _fill() -> void:
	_tree.clear()
	var root := _tree.create_item()
	var wanted := _filter.text.strip_edges().to_lower()
	var current := Labels.overrides()
	var shown := _list(wanted, current, root)
	_guessed.visible = false
	if shown == 0 and wanted.length() >= 3:
		var keys := PackedStringArray()
		for entry: Array in Labels.entries():
			keys.append(entry[0])
		var guesses := StudioUI.closest(wanted, keys, 8)
		if not guesses.is_empty():
			_list("", current, root, guesses)
			_guessed.text = Labels.text("studio.search_guessed", {"typed": _filter.text.strip_edges(), "found": guesses[0]})
			_guessed.visible = true


## Adds a row for every label that has [param wanted] in its key or text (or, if
## [param only] is given, for those keys, in that order), and returns how many.
func _list(wanted: String, current: Dictionary, root: TreeItem, only: PackedStringArray = PackedStringArray()) -> int:
	var entries := Labels.entries()
	if not only.is_empty():
		var by_key := {}
		for entry: Array in entries:
			by_key[entry[0]] = entry
		entries = []
		for key in only:
			if by_key.has(key):
				entries.append(by_key[key])
	var count := 0
	for entry: Array in entries:
		var key: String = entry[0]
		var default_text: String = entry[1]
		var yours: String = _edited.get(key, current.get(key, default_text))
		if wanted != "" and not (key.to_lower().contains(wanted) or default_text.to_lower().contains(wanted)
				or yours.to_lower().contains(wanted)):
			continue
		count += 1
		var item := _tree.create_item(root)
		item.set_text(0, key)
		item.set_text(1, default_text.replace("\n", " / "))
		item.set_tooltip_text(1, default_text)
		item.set_text(2, yours)
		item.set_editable(2, true)
		# Labels with several lines are edited in a box that keeps the line breaks.
		item.set_edit_multiline(2, default_text.contains("\n"))
		if yours != default_text:
			item.set_custom_color(2, StudioUI.ACCENT)
	return count


func _save() -> void:
	var renamed := Labels.overrides()
	renamed.merge(_edited, true)
	var path := _targets[_target.selected]
	var problem := BuddyConfig.save_labels(path, renamed)
	if problem != "":
		_studio.say(problem, true)
		return
	var count := 0
	for key: String in renamed.keys():
		if renamed[key] != Labels.default_text(key):
			count += 1
	_studio.say(Labels.text("studio.labels_saved", {"count": count, "path": ProjectSettings.globalize_path(path)}))
	_edited.clear()
	_fill()
