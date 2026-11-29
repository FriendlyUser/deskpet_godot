extends SceneTree
## Checks that the app's two native libraries load on this system: DesktopWatch
## (addons/desktop_watch), which must also answer, and GodotSteam (addons/godotsteam), with
## Valve's Steam API beside it. The automatic build runs it on a Windows machine, with Godot's
## Windows build:
## [codeblock]
## godot --headless -s tests/check_native.gd
## [/codeblock]
## Exits with 1 if either did not load, or on Windows DesktopWatch did not make the program
## per-monitor DPI aware, or does not have its taskbar and idle-time calls (which refuse a window
## that is not there). Steam itself is not started.


func _initialize() -> void:
	var ok := ClassDB.class_exists("DesktopWatch")
	print("DesktopWatch loaded: %s" % ok)
	if ok:
		var watch: RefCounted = ClassDB.instantiate("DesktopWatch")
		print("version %s, backend %s, per-monitor DPI %s" % [watch.call("version"), watch.call("backend"), watch.call("per_monitor_dpi")])
		print("window in front: %s" % [watch.call("foreground_window")])
		print("power source %d, notification state %d, desktop scale %s" % [watch.call("power_source"),
			watch.call("notification_state"), watch.call("desktop_scale")])
		var calls := watch.has_method("set_in_taskbar") and watch.has_method("in_taskbar") and watch.has_method("seconds_since_input")
		print("taskbar and idle-time calls: %s; no window: in taskbar %s, keep out %s; seconds since input %s" % [calls,
			watch.call("in_taskbar", 0) if calls else "-", watch.call("set_in_taskbar", 0, false) if calls else "-",
			watch.call("seconds_since_input") if calls else "-"])
		ok = ok and calls and int(watch.call("in_taskbar", 0)) == -1 and not bool(watch.call("set_in_taskbar", 0, false))
		if OS.get_name() == "Windows":
			ok = watch.call("backend") == "win32" and bool(watch.call("per_monitor_dpi")) \
					and bool((watch.call("foreground_window") as Dictionary).get("ok", false))
			print("Windows: per-monitor DPI %s, screen %d DPI %d" % [watch.call("per_monitor_dpi"), 0, DisplayServer.screen_get_dpi(0)])

	# GodotSteam registers the "Steam" singleton only if its library, and Valve's steam_api it
	# needs, both loaded. Asking whether Steam is running needs no Steam and starts nothing.
	var steam := SteamService.plugin_present()
	print("GodotSteam loaded: %s" % steam)
	if steam:
		print("Steam running on this machine: %s" % Engine.get_singleton("Steam").call("isSteamRunning"))
	ok = ok and steam
	print("OK" if ok else "FAILED")
	quit(0 if ok else 1)
