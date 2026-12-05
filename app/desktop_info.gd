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
## The extension also keeps the mates' own windows out of the taskbar ([method set_in_taskbar]),
## says how long since the keyboard or mouse was last used ([method seconds_since_input]), for
## the break reminders, and where the other programs' windows are ([method windows]), for the
## mates to perch on ([Perches]).
##
## Tests replace the answers with [member fake].

## Answers used instead of asking the system, for tests: keys "foreground" (Dictionary),
## "power" (int), "scale" (float), "input" (float, seconds since the last key or mouse),
## "taskbar" (a Dictionary that [method set_in_taskbar] fills in: the window's instance id ->
## shown) and "windows" (an Array like [method windows]'s). Empty = ask the system.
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


## True where a mate's window would have a button of its own in the taskbar unless it is kept out:
## Windows. (On Linux, Godot makes a window that takes no focus one the window manager does not
## look after, which never has a button; on a Mac the whole app has one icon in the Dock.)
static func mates_in_taskbar() -> bool:
	return fake.has("taskbar") or OS.get_name() == "Windows"


## True where the mates' windows can be kept out of the taskbar: Windows, and Linux under X11
## (not native Wayland). On a Mac the whole app has one icon in the Dock either way.
static func can_hide_from_taskbar() -> bool:
	if fake.has("taskbar"):
		return true
	if watch() == null or not watch().has_method("set_in_taskbar") or DisplayServer.get_name() == "Wayland":
		return false
	return str(watch().call("backend")) in ["win32", "x11"]


## Puts [param window] in the taskbar ([param shown] true) or keeps it out of it. Does nothing
## when it is that way already, so it can be asked again whenever the window may have changed (Godot
## sets a window's styles again when, say, "always on top" changes). False where it cannot be done.
static func set_in_taskbar(window: Window, shown: bool) -> bool:
	if window == null:
		return false
	if fake.has("taskbar"):
		(fake["taskbar"] as Dictionary)[window.get_instance_id()] = shown
		return true
	if window.get_window_id() == DisplayServer.INVALID_WINDOW_ID or not can_hide_from_taskbar():
		return false
	var handle := DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE, window.get_window_id())
	return handle != 0 and bool(watch().call("set_in_taskbar", handle, shown))


## Whether [param window] has a button in the taskbar: 1 yes, 0 no, -1 cannot be told.
static func in_taskbar(window: Window) -> int:
	if window == null:
		return -1
	if fake.has("taskbar"):
		var seen: Variant = (fake["taskbar"] as Dictionary).get(window.get_instance_id())
		return -1 if seen == null else (1 if seen else 0)
	if window.get_window_id() == DisplayServer.INVALID_WINDOW_ID or not can_hide_from_taskbar():
		return -1
	var handle := DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE, window.get_window_id())
	return int(watch().call("in_taskbar", handle)) if handle != 0 else -1


## Seconds since the keyboard or mouse was last used, anywhere on the desktop, or -1 where that
## cannot be told: on a Mac, under Wayland (an X11 program there only hears about its own input, so
## it would think the user was away while they typed into other programs), or without the extension.
static func seconds_since_input() -> float:
	if fake.has("input"):
		return float(fake["input"])
	if watch() == null or not watch().has_method("seconds_since_input") or DisplayServer.get_name() == "Wayland":
		return -1.0
	if _wayland_session():
		return -1.0
	return float(watch().call("seconds_since_input"))


# True in a Wayland session, also for an X11 program running there (through XWayland), which only
# hears about its own input and only sees the other X11 programs' windows. (Not on Windows.)
static func _wayland_session() -> bool:
	if OS.get_name() == "Windows":
		return false
	return OS.get_environment("WAYLAND_DISPLAY") != "" or OS.get_environment("XDG_SESSION_TYPE").to_lower() == "wayland"


## True where the other programs' windows can be seen, for the mates to perch on: Windows, and
## Linux under X11 with a window manager that follows the standard (not Wayland, which keeps other
## windows to itself, nor an X11 program under Wayland, which would only see the other X11 ones;
## not a Mac, a phone or the web, which have no extension).
static func can_see_windows() -> bool:
	if fake.has("windows"):
		return true
	# (Not without a screen either, --headless, where the mates stand on a pretend one: the real
	# windows of the computer's own display would have nothing to do with it.)
	if watch() == null or not watch().has_method("windows") or DisplayServer.get_name() in ["Wayland", "headless"]:
		return false
	if _wayland_session():
		return false
	return str(watch().call("backend")) in ["win32", "x11"]


## Every window a person can see on the desktop now, the one in front first: an Array of
## {"id": int, "rect": Rect2i (in Godot's screen coordinates, title bar and frame included),
## "own": bool (one of this app's), "maximised": bool}. Empty where that cannot be asked (see
## [method can_see_windows]). Tests set [code]fake["windows"][/code] to an Array like it.
static func windows() -> Array:
	if fake.has("windows"):
		return (fake["windows"] as Array).duplicate(true)
	if not can_see_windows():
		return []
	var found: Variant = watch().call("windows")
	return found if found is Array else []


## Where the window [param id] (from [method windows]) is now: {"shown": bool, "rect": Rect2i}, with
## shown false once it has gone or cannot be seen (minimised, moved to another desktop). Far cheaper
## than [method windows], for following the window a mate stands on. Tests answer from
## [code]fake["windows"][/code].
static func window_rect(id: int) -> Dictionary:
	if fake.has("windows"):
		for each: Dictionary in fake["windows"]:
			if int(each.get("id", 0)) == id:
				return {"shown": true, "rect": each["rect"]}
		return {"shown": false}
	if not can_see_windows():
		return {"shown": false}
	var found: Variant = watch().call("window_rect", id)
	if not found is Dictionary or not bool((found as Dictionary).get("ok", false)):
		return {"shown": false}
	return {"shown": bool(found.get("shown", false)), "rect": found.get("rect", Rect2i())}
