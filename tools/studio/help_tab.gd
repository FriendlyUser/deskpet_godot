extends VBoxContainer
## BUDDY STUDIO, Help tab: the in-app guide. Every page explains one part of the app in plain
## words, with this computer's real folders filled in, and the last page is "About and
## credits". The pages come from [HelpPages] (text files in res://config/help/ that anyone can
## edit or translate), so this tab only shows them.
##
## On a wide window the pages are listed on the left; on a narrow one (a phone, or the
## Settings-only window) they are picked from a list at the top. Links open in the browser,
## and the author's e-mail address opens the e-mail program.

var _studio: Node
var _pages: Array[Dictionary] = []
var _visible_pages: Array[Dictionary] = []  # the pages that match the search
var _search: LineEdit
var _list: ItemList        # wide windows
var _picker: OptionButton  # narrow windows
var _text: RichTextLabel
var _empty: Label
var _words := PackedStringArray()  # every word the pages use, for fixing typos in a search


## Called by Buddy Studio before the tab is first shown, with the Studio itself.
func setup(studio: Node) -> void:
	_studio = studio
	_pages = HelpPages.pages()
	var seen := {}
	var word := RegEx.create_from_string("[a-z][a-z'-]{3,}")
	for page in _pages:
		for found in word.search_all(_plain(page["text"]) + " " + str(page["title"]).to_lower()):
			seen[found.get_string()] = true
	_words = PackedStringArray(seen.keys())
	_build(bool(studio.get("compact")) or Platform.inside_window())
	_filter("")


func _build(narrow: bool) -> void:
	add_theme_constant_override("separation", 8)
	_search = StudioUI.line_edit("", Labels.text("studio.help_search"))
	_search.clear_button_enabled = true
	_search.text_changed.connect(_filter)
	add_child(_search)

	_text = RichTextLabel.new()
	_text.bbcode_enabled = true
	_text.selection_enabled = true
	_text.context_menu_enabled = true
	_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_text.add_theme_constant_override("line_separation", 4)
	# File names and options (`like this` in the pages) in a fixed-width font.
	var mono := SystemFont.new()
	mono.font_names = PackedStringArray(["Consolas", "Menlo", "DejaVu Sans Mono", "monospace"])
	_text.add_theme_font_override("mono_font", mono)
	_text.meta_clicked.connect(_open_link)
	_empty = StudioUI.note(Labels.text("studio.help_none"))
	_empty.visible = false

	if narrow:
		_picker = OptionButton.new()
		_picker.fit_to_longest_item = false
		_picker.item_selected.connect(func(index: int) -> void: _show(index))
		add_child(_picker)
		add_child(_empty)
		add_child(_text)
		return

	var split := HSplitContainer.new()
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.split_offset = 260
	add_child(split)
	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(240, 0)
	split.add_child(left)
	_list = ItemList.new()
	_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_list.item_selected.connect(func(index: int) -> void: _show(index))
	left.add_child(_list)
	left.add_child(_empty)
	var page := PanelContainer.new()
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	split.add_child(page)
	page.add_child(_text)


## Shows the page with this id (a file name without ".txt", or "about").
func show_topic(id: String) -> void:
	_search.text = ""
	_filter("")
	for i in range(_visible_pages.size()):
		if _visible_pages[i]["id"] == id:
			_select(i)
			return


## Lists the pages whose title or text contains [param query] (all of them for ""). If none
## does, the query may be mistyped: each word the pages do not use is swapped for the closest
## one they do ([method StudioUI.corrected]), and the pages with that are shown instead.
func _filter(query: String) -> void:
	var wanted := query.strip_edges().to_lower()
	_visible_pages = _pages_with(wanted)
	_empty.text = Labels.text("studio.help_none")
	if _visible_pages.is_empty() and wanted.length() >= 3:
		var guess := StudioUI.corrected(wanted, _words)
		if guess != "":
			_visible_pages = _pages_with(guess)
			if not _visible_pages.is_empty():
				_empty.text = Labels.text("studio.search_guessed", {"typed": query.strip_edges(), "found": guess})
	if _list != null:
		_list.clear()
		for page in _visible_pages:
			_list.add_item(page["title"])
	else:
		_picker.clear()
		for page in _visible_pages:
			_picker.add_item(page["title"])
	_empty.visible = _visible_pages.is_empty() or _empty.text != Labels.text("studio.help_none")
	if _visible_pages.is_empty():
		_text.text = ""
	else:
		_select(0)


func _select(index: int) -> void:
	if _list != null:
		_list.select(index)
		_list.ensure_current_is_visible()
	else:
		_picker.select(index)
	_show(index)


func _show(index: int) -> void:
	if index < 0 or index >= _visible_pages.size():
		return
	_text.text = _visible_pages[index]["text"]
	_text.scroll_to_line(0)


## The pages whose title or text contains [param wanted] (lower case); every page for "".
func _pages_with(wanted: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for page in _pages:
		if wanted == "" or str(page["title"]).to_lower().contains(wanted) or _plain(page["text"]).contains(wanted):
			out.append(page)
	return out


## A page's text without its rich-text tags, in lower case, for searching.
func _plain(bbcode: String) -> String:
	var tags := RegEx.create_from_string("\\[[^\\]]*\\]")
	return tags.sub(bbcode, "", true).to_lower()


## Links open in the browser; the e-mail address in the e-mail program.
func _open_link(meta: Variant) -> void:
	var address := str(meta)
	if address.begins_with("http://") or address.begins_with("https://") or address.begins_with("mailto:"):
		OS.shell_open(address)
