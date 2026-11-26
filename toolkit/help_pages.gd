class_name HelpPages
## The in-app help: the pages shown in Buddy Studio's Help tab (and, on a phone or in a build
## that hides the Studio, behind the Help button of the Settings page).
##
## [b]Where the pages come from.[/b] Each page is a plain text file in [code]res://config/help/[/code],
## shown in the order of the file names (01-getting-started.txt, 02-...). The first line is the
## page's title, written [code]# Title[/code]; the rest is the page. Game makers can rewrite, add,
## remove or translate pages without touching code, and they ship inside every build. The
## "About and credits" page is made here, in code ([method about_page]), so it is always there.
##
## [b]How pages are written[/b] (a small part of Markdown, turned into Godot's rich text):
## [codeblock]
## ## A heading
## Plain text. **Bold**, *italic*, `a file name`, and [a link](https://example.com).
## - a bullet point
## | A table | with a header row |
## | --- | --- |
## | and | rows |
## [/codeblock]
## Words in braces are filled in with this computer's real values, so the help can say exactly
## where things are: {app} {version} {characters_folder} {user_folder} {inbox} {exports}
## {settings_file} {author} {email}.

## The folder the pages are read from.
const FOLDER := "res://config/help"
## The id of the page made in code.
const ABOUT_ID := "about"

## Heading colour (Buddy Studio's accent).
const HEADING_COLOR := "#3cf2ff"
## Colour of file names and options (`like this` in the pages).
const CODE_COLOR := "#ffd98a"


## Every page, in order: an Array of {"id", "title", "text"} where "text" is ready for a
## RichTextLabel (BBCode, with the placeholders filled in). The About page comes last.
static func pages() -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	var values := placeholders()
	for file in SpritePackLoader.list_files(FOLDER):
		if file.get_extension().to_lower() != "txt":
			continue
		var page := parse(FileAccess.get_file_as_string(FOLDER.path_join(file)), values)
		if page.is_empty():
			continue
		page["id"] = file.get_basename()
		list.append(page)
	list.append(about_page(values))
	return list


## Reads one page's text: {"title", "text"}, or an empty Dictionary if it has no "# Title" line.
static func parse(source: String, values: Dictionary) -> Dictionary:
	var lines := source.replace("\r\n", "\n").split("\n")
	var start := 0
	while start < lines.size() and lines[start].strip_edges() == "":
		start += 1
	if start >= lines.size() or not lines[start].begins_with("# "):
		return {}
	var title := fill(lines[start].substr(2).strip_edges(), values)
	var body := "\n".join(lines.slice(start + 1))
	return {"title": title, "text": fill_rich(to_bbcode(body), values)}


## The words in braces that pages may use, with this computer's values.
static func placeholders() -> Dictionary:
	var config := BuddyConfig.current()
	var inbox := config.inbox()
	return {
		"app": Labels.app_name(),
		"version": Credits.version(),
		"characters_folder": ProjectSettings.globalize_path(config.save_folder()),
		"user_folder": ProjectSettings.globalize_path("user://"),
		"inbox": ProjectSettings.globalize_path(inbox) if inbox != "" else "(switched off in this build)",
		"exports": ProjectSettings.globalize_path(config.exports()),
		"settings_file": ProjectSettings.globalize_path(AppSettings.file_path),
		"author": Credits.AUTHOR,
		"email": Credits.EMAIL,
	}


## [param text] with every known {placeholder} filled in. Unknown ones are left as they are.
static func fill(text: String, values: Dictionary) -> String:
	return text.format(values)


## The same for text that has already been turned into rich text by [method to_bbcode]. The
## values go in last and as plain text, so a folder called "my *new* [stuff] | notes" is shown
## exactly like that instead of being read as bold, a tag or a table.
static func fill_rich(bbcode: String, values: Dictionary) -> String:
	var plain := {}
	for key: Variant in values.keys():
		plain[key] = _escape_brackets(str(values[key]))
	return bbcode.format(plain)


## The "About and credits" page. Made in code (from [Credits] and [Labels]), so it is always in
## the help, whatever is in config/help/.
static func about_page(values: Dictionary) -> Dictionary:
	var lines := PackedStringArray([
		"## " + Labels.text("help.about_heading"),
		Labels.text("help.about_intro"),
		"",
		"| | |",
		"| --- | --- |",
		"| %s | %s |" % [Labels.text("help.about_version"), Credits.version()],
		"| %s | **%s** |" % [Labels.text("help.about_made_by"), Credits.AUTHOR],
		"| %s | [%s](mailto:%s) |" % [Labels.text("help.about_contact"), Credits.EMAIL, Credits.EMAIL],
		"",
		Labels.text("help.about_more", {"email": "[%s](mailto:%s)" % [Credits.EMAIL, Credits.EMAIL]}),
		"",
		"## " + Labels.text("help.about_thanks_heading"),
		Labels.text("help.about_thanks"),
	])
	return {"id": ABOUT_ID, "title": Labels.text("help.about_title"),
		"text": fill_rich(to_bbcode("\n".join(lines)), values)}


# ---- The little Markdown -------------------------------------------------------------------

## Turns the help's Markdown into BBCode for a RichTextLabel. Square brackets that are not part
## of a link are shown as they are (escaped), so text such as "[x, y]" cannot break the page.
static func to_bbcode(markdown: String) -> String:
	var out := PackedStringArray()
	var table := PackedStringArray()  # the rows of a table being collected
	for raw in markdown.split("\n"):
		var line := raw.rstrip(" \t")
		if line.strip_edges().begins_with("|"):
			table.append(line.strip_edges())
			continue
		if not table.is_empty():
			out.append(_table(table))
			table.clear()
		if line.begins_with("## "):
			out.append("[font_size=19][color=%s][b]%s[/b][/color][/font_size]" % [HEADING_COLOR, _inline(line.substr(3))])
		elif line.begins_with("- "):
			out.append("[indent]•  %s[/indent]" % _inline(line.substr(2)))
		else:
			out.append(_inline(line))
	if not table.is_empty():
		out.append(_table(table))
	return "\n".join(out).strip_edges()


## A Markdown table as a BBCode table. The row of dashes is skipped; the row before it is bold.
static func _table(rows: PackedStringArray) -> String:
	var cells_per_row: Array = []
	var header := -1
	for row in rows:
		var cells := row.trim_prefix("|").trim_suffix("|").split("|")
		var joined := "".join(cells).strip_edges()
		if joined == "":
			continue  # a row with nothing in it (such as a header left blank)
		if joined.replace("-", "").replace(":", "").replace(" ", "") == "":
			header = cells_per_row.size() - 1  # the "| --- |" rule: the row above it is the header
			continue
		cells_per_row.append(cells)
	var columns := 1
	for cells: PackedStringArray in cells_per_row:
		columns = maxi(columns, cells.size())
	var text := "[table=%d]" % columns
	for r in range(cells_per_row.size()):
		var cells: PackedStringArray = cells_per_row[r]
		for c in range(columns):
			var content := _inline(cells[c].strip_edges()) if c < cells.size() else ""
			if r == header and content != "":
				content = "[b]%s[/b]" % content
			text += "[cell]%s    [/cell]" % content
	return text + "[/table]"


## Bold, italic, code and links inside one line; every other square bracket is escaped.
static func _inline(text: String) -> String:
	# Code and links are lifted out first and put back last, so nothing inside them is read
	# as anything else: `*.png` stays a file name, and a link's address stays an address.
	var kept: Array[String] = []
	var marked := text.replace(_MARK, "")
	marked = _lift(marked, _pattern("`([^`]+)`"), kept, func(m: RegExMatch) -> String:
		return "[code][color=%s]%s[/color][/code]" % [CODE_COLOR, _escape_brackets(m.get_string(1))])
	# (An address with a square bracket in it is not a link: it could close the tag early.)
	marked = _lift(marked, _pattern("\\[([^\\]]+)\\]\\(([^)\\s\\[\\]]+)\\)"), kept, func(m: RegExMatch) -> String:
		return "[url=%s]%s[/url]" % [m.get_string(2), _escape_brackets(m.get_string(1))])
	marked = _escape_brackets(marked)
	marked = _pattern("\\*\\*([^*]+)\\*\\*").sub(marked, "[b]$1[/b]", true)
	marked = _pattern("\\*([^*]+)\\*").sub(marked, "[i]$1[/i]", true)
	for i in range(kept.size()):
		marked = marked.replace(_MARK + str(i) + _MARK, kept[i])
	return marked


# What stands in for a lifted-out piece while the rest of the line is converted: its number
# between two of these (a character no page contains).
const _MARK := "\u0001"
# The patterns above, each compiled once.
static var _patterns := {}


static func _pattern(source: String) -> RegEx:
	if not _patterns.has(source):
		_patterns[source] = RegEx.create_from_string(source)
	return _patterns[source]


## [param text] with every match of [param pattern] replaced by a stand-in, and what
## [param convert] makes of the match added to [param kept] for putting back later.
static func _lift(text: String, pattern: RegEx, kept: Array[String], convert: Callable) -> String:
	var out := ""
	var at := 0
	for m in pattern.search_all(text):
		out += text.substr(at, m.get_start() - at) + _MARK + str(kept.size()) + _MARK
		kept.append(convert.call(m))
		at = m.get_end()
	return out + text.substr(at)


## Square brackets shown as they are, rather than read as rich-text tags.
static func _escape_brackets(text: String) -> String:
	return text.replace("[", "\u0002").replace("]", "\u0003").replace("\u0002", "[lb]").replace("\u0003", "[rb]")
