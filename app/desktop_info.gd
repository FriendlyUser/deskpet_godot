class_name DesktopInfo
## What the rest of the desktop is doing: is a full-screen game or video in front, is the
## computer on battery, and how big does the user like things on each screen.
##
## Most of it comes from the DesktopWatch GDExtension ([code]addons/desktop_watch[/code], C++
## source in [code]native/desktop_watch[/code]), which only ever [i]asks[/i] the system, with
## the ordinary read-only calls any program may make: on Windows GetForegroundWindow and
## GetWindowRect (polled about once a second, never hooked), on Linux the window manager's
## standard X11 properties. No hooks, nothing injected into other programs, so anti-cheat
## software has nothing to object to. Where the extension is not built (macOS) or cannot ask
## (Wayland), the answers say "do not know" and the features that need them stay out of sight.
##
## Tests replace the answers with [member fake].

## Answers used instead of asking the system, for tests: keys "foreground" (Dictionary),
## "power" (int) and "scale" (float). Empty = ask the system.
static var fake: Dictionary = {}

static var _watch: RefCounted = null
static var _tried := false
static var _power := -1
static var _power_checked_at := -1000000


## The DesktopWatch extension, or null where it is not in the build.
static func watch() -> RefCounted:
	if not _tried:
		_tried = true
		if ClassDB.class_exists("DesktopWatch"):
			_watch = ClassDB.instantiate("DesktopWatch")
	return _watch


## True where the window in front can be asked about (the full-screen pause needs it): Windows,
## and X11 (not Wayland, which keeps that to itself). Decided by the system alone, not by asking
## once, so an app started at log-in before the window manager is up still gets the watch.
static func can_see_foreground() -> bool:
	if fake.has("foreground"):
		return true
	if watch() == null or DisplayServer.get_name() == "Wayland":
		return false
	return str(watch().call("backend")) in ["win32", "x11"]


## The window in front: {"ok", "window", "own", "desktop", "fullscreen", "rect", "screen_rect"}
## (see native/desktop_watch/src/desktop_watch.h), or {"ok": false} where it cannot be asked.
static func foreground() -> Dictionary:
	if fake.has("foreground"):
		return fake["foreground"]
	if watch() == null:
		return {"ok": false}
	return watch().call("foreground_window")


## 1 on battery, 0 on mains power, -1 when it cannot be told. Asked at most once a minute.
static func power_source() -> int:
	if fake.has("power"):
		return int(fake["power"])
	var now := Time.get_ticks_msec()
	if now - _power_checked_at < 60000:
		return _power
	_power_checked_at = now
	_power = _ask_power_source()
	return _power


static func _ask_power_source() -> int:
	match OS.get_name():
		"Windows":
			return int(watch().call("power_source")) if watch() != null else -1
		"Linux", "FreeBSD":
			return power_from_sysfs("/sys/class/power_supply")
		"macOS":
			var output: Array = []
			if OS.execute("/usr/bin/pmset", ["-g", "batt"], output, true) == 0 and not output.is_empty():
				return power_from_pmset(str(output[0]))
	return -1


## Linux's answer: any mains supply that is plugged in means mains; a battery with no mains
## plugged in means battery. [param root] is normally /sys/class/power_supply.
static func power_from_sysfs(root: String) -> int:
	var dir := DirAccess.open(root)
	if dir == null:
		return -1
	var battery := false
	var mains_seen := false
	for supply in dir.get_directories():
		var kind := _read_line(root.path_join(supply).path_join("type"))
		if kind == "Mains" or kind == "USB":
			mains_seen = true
			if _read_line(root.path_join(supply).path_join("online")) == "1":
				return 0
		elif kind == "Battery":
			battery = true
	if battery:
		return 1
	return 0 if mains_seen else -1


## macOS's answer, from "pmset -g batt" (which starts "Now drawing from 'AC Power'" or
## "'Battery Power'").
static func power_from_pmset(text: String) -> int:
	if text.contains("'Battery Power'"):
		return 1
	if text.contains("'AC Power'"):
		return 0
	return -1


static func _read_line(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	return FileAccess.get_file_as_string(path).strip_edges()


## The interface scale the user chose for the whole desktop, where the system keeps one apart
## from each screen's (X11: Xft.dpi, or GDK_SCALE / QT_SCALE_FACTOR), or 0 when Godot's
## answer for each screen should be used.
static func desktop_scale() -> float:
	if fake.has("scale"):
		return float(fake["scale"])
	if watch() != null:
		var from_x11 := float(watch().call("desktop_scale"))
		if from_x11 > 0.0:
			return from_x11
	for variable in ["GDK_SCALE", "QT_SCALE_FACTOR"]:
		var value := OS.get_environment(variable)
		if value.is_valid_float() and float(value) >= 0.5:
			return float(value)
	return 0.0


## True if the extension made this program per-monitor DPI aware (Windows): then Godot reports
## each screen's own scale, and nothing is stretched by Windows.
static func per_monitor_dpi() -> bool:
	return watch() != null and bool(watch().call("per_monitor_dpi"))
