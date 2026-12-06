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
##
## [b]Features.[/b] Lines between [code]@if feeding[/code] and [code]@end[/code] are only shown when
## the build has that feature, and lines between [code]@if not feeding[/code] and [code]@end[/code]
## only when it has not (see [method Features.filter_help]), so the help never tells of something
## a build leaves out. A page that is all inside one is left out altogether.

## The folder the pages are read from.
const FOLDER := "res://config/help"
## The id of the page made in code.
const ABOUT_ID := "about"
## The id of the open-source licenses page, also made in code (see [method licenses_page]).
const LICENSES_ID := "licenses"

## Heading colour (Buddy Studio's accent).
const HEADING_COLOR := "#3cf2ff"
## Colour of file names and options (`like this` in the pages).
const CODE_COLOR := "#ffd98a"


## Every page, in order: an Array of {"id", "title", "text"} where "text" is ready for a
## RichTextLabel (BBCode, with the placeholders filled in). The open-source licenses come
## next to last, and the About page last.
static func pages() -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	var values := placeholders()
	for file in SpritePackLoader.list_files(FOLDER):
		if file.get_extension().to_lower() != "txt":
			continue
		var page := parse(Features.filter_help(FileAccess.get_file_as_string(FOLDER.path_join(file))), values)
		if page.is_empty():
			continue
		page["id"] = file.get_basename()
		list.append(page)
	list.append(licenses_page())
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
	])
	# (Only in the build the privacy policy is written for: see Credits.has_privacy_policy.)
	if Credits.has_privacy_policy():
		lines.append_array([
			"## " + Labels.text("help.about_privacy_heading"),
			Labels.text("help.about_privacy", {"link": "[%s](%s)" % [Credits.PRIVACY_URL, Credits.PRIVACY_URL]}),
			"",
		])
	lines.append_array([
		"## " + Labels.text("help.about_ai_heading"),
		Labels.text("help.about_ai"),
		"",
	])
	# (The pictures of a game the build leaves out are not in it to be told of.)
	if Features.in_build("hide_and_seek") or Features.in_build("hide_and_seek_mates"):
		lines.append_array([Labels.text("help.about_ai_bushes"), ""])
	if Features.in_build("fishing"):
		lines.append_array([Labels.text("help.about_ai_fishing"), ""])
	lines.append_array([
		Labels.text("help.about_ai_in_app" if BuddyConfig.current().allow_api_keys else "help.about_ai_none"),
		"",
		"## " + Labels.text("help.about_thanks_heading"),
		Labels.text("help.about_thanks"),
		"",
		Labels.text("help.about_licenses"),
	])
	return {"id": ABOUT_ID, "title": Labels.text("help.about_title"),
		"text": fill_rich(to_bbcode("\n".join(lines)), values)}


## The "Open-source licenses" page: the notices the licenses of the parts the app is built from
## ask to go with every copy of it. Made in code from what is actually in this build (see
## [method license_sections]). Shipping a build without these notices would break the MIT
## license the Godot Engine is under. The same notices are written next to the program in every
## desktop build as THIRD_PARTY_NOTICES.txt ([method notices_text]).
static func licenses_page() -> Dictionary:
	var parts := PackedStringArray()
	parts.append(to_bbcode("## %s\n%s" % [Labels.text("help.licenses_heading"), Labels.text("help.licenses_intro")]))
	for section in license_sections():
		if section.get("components") is Array:
			var lines := PackedStringArray()
			for component: Dictionary in section["components"]:
				lines.append("[b]%s[/b]" % _escape_brackets(component["name"]))
				for line: String in component["lines"]:
					lines.append(_escape_brackets(line))
				lines.append("")
			parts.append(_heading(section["title"]) + "\n" + "\n".join(lines).strip_edges())
		elif section.get("small", false):
			parts.append("[b]%s[/b]\n%s" % [_escape_brackets(section["title"]), _escape_brackets(section["text"])])
		else:
			parts.append(_license_section(section["title"], section["text"]))
	return {"id": LICENSES_ID, "title": Labels.text("help.licenses_title"), "text": "\n\n".join(parts)}


## The open-source notices of what is in this build, in order: an Array of {"title", "text"}
## (and "small": true for one of the license texts at the end), with one section of
## {"title", "components"} listing every library inside the Godot engine and its copyright.
## [br]- the Godot engine's own license;
## [br]- the license file(s) of every add-on in [code]res://addons[/code]: DesktopWatch (godot-cpp,
##   and the MinGW-w64 and GCC runtimes in its Windows build) and GodotSteam, when they are in
##   the build;
## [br]- a note on the Steamworks SDK when it is in the build;
## [br]- the libraries inside the Godot engine, and the text of each license they use.
static func license_sections() -> Array[Dictionary]:
	var sections: Array[Dictionary] = []
	sections.append({"title": "Godot Engine", "text": Engine.get_license_text().strip_edges()})
	for addon in SpritePackLoader.list_dirs("res://addons"):
		for file in SpritePackLoader.list_files("res://addons".path_join(addon)):
			var lower := file.to_lower()
			if lower.begins_with("license") or lower.begins_with("copying"):
				var text := FileAccess.get_file_as_string("res://addons".path_join(addon).path_join(file))
				sections.append({"title": addon, "text": text.strip_edges()})
	if SteamService.plugin_present():
		sections.append({"title": "Steamworks SDK", "text": Labels.text("help.licenses_steamworks")})
	var components: Array = []
	for component: Dictionary in Engine.get_copyright_info():
		var lines := PackedStringArray()
		for part: Dictionary in component.get("parts", []):
			for holder: String in part.get("copyright", PackedStringArray()):
				lines.append("Copyright (c) " + holder)
			lines.append("License: " + str(part.get("license", "")))
		components.append({"name": str(component.get("name", "")), "lines": lines})
	sections.append({"title": Labels.text("help.licenses_components"), "components": components})
	var texts := Engine.get_license_info()
	var names := texts.keys()
	names.sort()
	sections.append({"title": Labels.text("help.licenses_texts"), "text": ""})
	for license_name: String in names:
		sections.append({"title": license_name, "text": str(texts[license_name]).strip_edges(), "small": true})
	return sections


## The notices of [method license_sections] as plain text, for THIRD_PARTY_NOTICES.txt.
static func notices_text() -> String:
	var out := PackedStringArray([
		"%s: open-source licenses" % Labels.app_name(),
		"=".repeat(Labels.app_name().length() + 23),
		"",
		Labels.text("help.licenses_intro"),
		"",
	])
	for section in license_sections():
		var title: String = section["title"]
		out.append("")
		out.append(title)
		out.append(("-" if section.get("small", false) else "=").repeat(title.length()))
		out.append("")
		if section.get("components") is Array:
			for component: Dictionary in section["components"]:
				out.append(component["name"])
				for line: String in component["lines"]:
					out.append("    " + line)
				out.append("")
		elif str(section["text"]) != "":
			out.append(str(section["text"]))
	return "\n".join(out).strip_edges() + "\n"


static func _license_section(title: String, text: String) -> String:
	return "%s\n%s" % [_heading(title), _escape_brackets(text.strip_edges())]


static func _heading(text: String) -> String:
	return "[font_size=19][color=%s][b]%s[/b][/color][/font_size]" % [HEADING_COLOR, _escape_brackets(text)]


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
		elif line.begins_with("  - "):
			# (A point under the one above it: what is in a submenu of the menu, say.)
			out.append("[indent][indent]◦  %s[/indent][/indent]" % _inline(line.substr(4)))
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
