extends SceneTree
## Checks that the DesktopWatch GDExtension (addons/desktop_watch) loads on this system and
## answers. The automatic build runs it on a Windows machine, with Godot's Windows build:
## [codeblock]
## godot --headless -s tests/check_native.gd
## [/codeblock]
## Exits with 1 if the library did not load, or on Windows did not make the program per-monitor
## DPI aware.


func _initialize() -> void:
	var ok := ClassDB.class_exists("DesktopWatch")
	print("DesktopWatch loaded: %s" % ok)
	if ok:
		var watch: RefCounted = ClassDB.instantiate("DesktopWatch")
		print("version %s, backend %s, per-monitor DPI %s" % [watch.call("version"), watch.call("backend"), watch.call("per_monitor_dpi")])
		print("window in front: %s" % [watch.call("foreground_window")])
		print("power source %d, notification state %d, desktop scale %s" % [watch.call("power_source"),
			watch.call("notification_state"), watch.call("desktop_scale")])
		if OS.get_name() == "Windows":
			ok = watch.call("backend") == "win32" and bool(watch.call("per_monitor_dpi")) \
					and bool((watch.call("foreground_window") as Dictionary).get("ok", false))
			print("Windows: per-monitor DPI %s, screen %d DPI %d" % [watch.call("per_monitor_dpi"), 0, DisplayServer.screen_get_dpi(0)])
	print("OK" if ok else "FAILED")
	quit(0 if ok else 1)
