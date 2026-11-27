class_name Autostart
## "Start when I log in": the switch on the Settings page that has the computer start the app
## each time the user logs in. It is off until the user switches it on.
##
## Each system keeps the list in its own place, and that is the only record of the choice:
## [br]- [b]Windows[/b]: a value named after the app under
##   [code]HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run[/code];
## [br]- [b]macOS[/b]: a launch agent, [code]~/Library/LaunchAgents/<bundle id>.plist[/code];
## [br]- [b]Linux[/b]: a desktop entry in [code]~/.config/autostart/[/code] (the freedesktop.org
##   standard most desktops follow).
## [br]The program is started directly. On Steam, [SteamService] then has Steam start it again
## (see [code]steam_restart_through_steam[/code] in [BuddyConfig]), so achievements and the
## Workshop work and the playtime counts.
##
## Not offered from the Godot editor (it would start the editor at every log-in), nor on phones
## and the web.

## The Windows registry key the value goes under.
const WINDOWS_KEY := "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run"

## Tests point this at a scratch folder instead of the real home folder.
static var home_override := ""


## True where the switch can be offered.
static func supported() -> bool:
	if OS.has_feature("editor") or OS.has_feature("mobile") or OS.has_feature("web"):
		return false
	return OS.get_name() in ["Windows", "macOS", "Linux", "FreeBSD"]


## True if the app is set to start when the user logs in.
static func is_on() -> bool:
	if not supported():
		return false
	if OS.get_name() == "Windows":
		var output: Array = []
		return OS.execute("reg", ["query", WINDOWS_KEY, "/v", entry_name()], output, true) == 0
	return FileAccess.file_exists(entry_file())


## Switches starting at log-in on or off. Returns "" or what went wrong.
static func set_on(on: bool) -> String:
	if not supported():
		return "Starting when you log in is not available here."
	if OS.get_name() == "Windows":
		var args := ["add", WINDOWS_KEY, "/v", entry_name(), "/t", "REG_SZ", "/d", windows_command(), "/f"] if on \
				else ["delete", WINDOWS_KEY, "/v", entry_name(), "/f"]
		var output: Array = []
		var code := OS.execute("reg", args, output, true)
		if code != 0 and (on or is_on()):
			return "Windows did not take the change (%s)" % " ".join(output).strip_edges()
		return ""
	var path := entry_file()
	if not on:
		if FileAccess.file_exists(path) and DirAccess.remove_absolute(path) != OK:
			return "Could not remove %s" % path
		return ""
	var text := launch_agent(bundle_id(), program_arguments()) if OS.get_name() == "macOS" \
			else desktop_entry(Labels.app_name(), program_arguments())
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return "Could not write %s (%s)" % [path, error_string(FileAccess.get_open_error())]
	file.store_string(text)
	file.close()
	return ""


# ---- What is written --------------------------------------------------------------------------

## The name the app is listed under (Windows) and its file is named after (Linux).
static func entry_name() -> String:
	return Labels.app_name()


## The program and its arguments, as the system should start it: the program itself, or on
## macOS the app bundle around it, opened with [code]open[/code] like a double-click would.
static func program_arguments() -> PackedStringArray:
	var exe := OS.get_executable_path()
	if OS.get_name() == "macOS":
		var marker := exe.find(".app/Contents/MacOS/")
		if marker >= 0:
			return PackedStringArray(["/usr/bin/open", "-a", exe.substr(0, marker + 4)])
	return PackedStringArray([exe])


## The command written in the Windows registry: the program's path in quotes.
static func windows_command() -> String:
	return "\"%s\"" % OS.get_executable_path().replace("/", "\\")


## The app's bundle id on macOS (the launch agent is named after it), from the app's own
## Info.plist; the app's name made safe for a file name elsewhere.
static func bundle_id() -> String:
	if _bundle_id == "":
		_bundle_id = _file_safe(entry_name())
		if OS.get_name() == "macOS":
			var output: Array = []
			var info := OS.get_executable_path().get_base_dir().get_base_dir().path_join("Info")
			if OS.execute("/usr/bin/defaults", ["read", info, "CFBundleIdentifier"], output, true) == 0 \
					and not output.is_empty() and str(output[0]).strip_edges() != "":
				_bundle_id = str(output[0]).strip_edges()
	return _bundle_id

static var _bundle_id := ""


## Where the launch agent (macOS) or desktop entry (Linux) is written.
static func entry_file() -> String:
	var home := home_override if home_override != "" else OS.get_environment("HOME")
	if OS.get_name() == "macOS":
		return home.path_join("Library/LaunchAgents").path_join(bundle_id() + ".plist")
	var config := OS.get_environment("XDG_CONFIG_HOME")
	if config == "" or home_override != "":
		config = home.path_join(".config")
	return config.path_join("autostart").path_join(_file_safe(entry_name()) + ".desktop")


## A freedesktop.org desktop entry that starts [param args] at log-in.
static func desktop_entry(app_name: String, args: PackedStringArray) -> String:
	var quoted := PackedStringArray()
	for arg in args:
		quoted.append(_desktop_quote(arg))
	return "\n".join(PackedStringArray([
		"[Desktop Entry]",
		"Type=Application",
		"Name=%s" % app_name,
		"Comment=Starts %s when you log in" % app_name,
		"Exec=%s" % " ".join(quoted),
		"Terminal=false",
		"X-GNOME-Autostart-enabled=true",
		"",
	]))


## A macOS launch agent that starts [param args] at log-in.
static func launch_agent(label: String, args: PackedStringArray) -> String:
	var lines := PackedStringArray([
		"<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
		"<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">",
		"<plist version=\"1.0\">",
		"<dict>",
		"\t<key>Label</key>",
		"\t<string>%s</string>" % label.xml_escape(),
		"\t<key>ProgramArguments</key>",
		"\t<array>",
	])
	for arg in args:
		lines.append("\t\t<string>%s</string>" % arg.xml_escape())
	lines.append_array(PackedStringArray([
		"\t</array>",
		"\t<key>RunAtLoad</key>",
		"\t<true/>",
		"</dict>",
		"</plist>",
		"",
	]))
	return "\n".join(lines)


# Quotes one argument of a desktop entry's Exec line, as its specification asks. ("%" starts a
# field code there, so a real one is doubled.)
static func _desktop_quote(raw: String) -> String:
	var arg := raw.replace("%", "%%")
	var plain := true
	for c in " \t\"'\\><~|&;$*?#()`":
		if arg.contains(c):
			plain = false
	if plain and arg != "":
		return arg
	var escaped := arg.replace("\\", "\\\\").replace("\"", "\\\"").replace("`", "\\`").replace("$", "\\$")
	# In a desktop file a backslash is itself escaped once more.
	return "\"%s\"" % escaped.replace("\\", "\\\\")


static func _file_safe(text: String) -> String:
	var out := ""
	for c in text.to_lower():
		out += c if (c >= "a" and c <= "z") or (c >= "0" and c <= "9") else "-"
	return out.strip_edges().trim_prefix("-").trim_suffix("-")
