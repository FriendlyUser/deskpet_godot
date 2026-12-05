extends SceneTree
## Checks that the app's two native libraries load on this system: DesktopWatch
## (addons/desktop_watch), which must also answer, and GodotSteam (addons/godotsteam), with
## Valve's Steam API beside it. The automatic build runs it on a Windows machine, with Godot's
## Windows build:
## [codeblock]
## godot --headless -s tests/check_native.gd
## [/codeblock]
## Exits with 1 if either did not load, or DesktopWatch does not have its taskbar, idle-time and
## window calls (which refuse a window that is not there, list each window with an id, an outline
## and an owner, and agree on where the first one is), or on Windows it did not make the program
## per-monitor DPI aware. Steam itself is not started.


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
		# The windows the mates perch on: a list (perhaps empty on a machine with no desktop), and
		# where one of them is, which says a window that is not there is not shown.
		var windows_calls := watch.has_method("windows") and watch.has_method("window_rect")
		var seen: Variant = watch.call("windows") if windows_calls else null
		var nowhere: Variant = watch.call("window_rect", 0) if windows_calls else null
		print("window calls: %s; windows seen: %s; window 0: %s" % [windows_calls, seen.size() if seen is Array else "-", nowhere])
		# (Without a display to ask, as on Linux with no X11, the answer is {"ok": false}: not shown.)
		ok = ok and windows_calls and seen is Array and nowhere is Dictionary and not bool((nowhere as Dictionary).get("shown", false))
		# Each window listed has an id, an outline with an area and an owner; and where the first
		# one is now (the cheaper call, for following it) is where the list says it is.
		if seen is Array:
			for entry: Variant in seen:
				var window: Dictionary = entry if entry is Dictionary else {}
				ok = ok and int(window.get("id", 0)) != 0 and window.get("rect") is Rect2i \
						and (window["rect"] as Rect2i).has_area() and window.get("own") is bool
			if not (seen as Array).is_empty():
				var first: Dictionary = seen[0]
				var now: Dictionary = watch.call("window_rect", first.get("id", 0))
				print("first window: %s; where it is now: %s" % [first, now])
				ok = ok and bool(now.get("ok", false)) and now.get("rect") == first.get("rect")
		if OS.get_name() == "Windows":
			ok = ok and watch.call("backend") == "win32" and bool(watch.call("per_monitor_dpi")) \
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
