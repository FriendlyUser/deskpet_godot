extends SceneTree
## Checks what DesktopWatch says about the other programs' windows (windows() and window_rect(),
## which the mates perch on) against real windows: on X11 with a window manager, xmessage windows
## are raised, moved, minimised and sent to other desktops with xdotool, and what the library
## reports is compared with what xwininfo and xprop say. Linux, in a virtual screen with openbox,
## as the automatic build runs it (Godot runs headless: the library opens a connection of its own
## to $DISPLAY):
## [codeblock]
## xvfb-run -a -s "-screen 0 1920x1080x24 -noreset" sh -c 'openbox --sm-disable &
##   until xprop -root _NET_SUPPORTING_WM_CHECK | grep -q "window id"; do sleep 0.1; done
##   godot --headless --path . -s tests/desktop/windows_check.gd'
## [/codeblock]
## Needs openbox, xdotool, and xmessage, xprop and xwininfo (x11-utils), and python3 for one
## property xprop cannot set. It only touches the windows it opens, and closes them at the end.
## It quits with 0 when every check passed and 1 otherwise (also without an X11 display, a window
## manager or a tool it needs).

const TITLE := "DesktopWatch check "
## The invisible margin a window that draws its own title bar keeps round it for its shadow
## (_GTK_FRAME_EXTENTS): left, right, top, bottom.
const SHADOW := [10, 10, 8, 12]
## Turns a window's decorations off the way a GTK program that draws its own title bar does:
## _MOTIF_WM_HINTS of its own type (xprop can only set CARDINAL ones, which window managers ignore),
## with "decorations" given and none asked for. The window manager then gives it no frame. (Python,
## run with python3 -c: OS.execute hands its arguments to the shell in double quotes, so this has
## none of those, and no $, backquote or backslash either.)
const UNDECORATE := """
import ctypes, sys
x = ctypes.CDLL('libX11.so.6')
x.XOpenDisplay.restype = ctypes.c_void_p
x.XOpenDisplay.argtypes = [ctypes.c_char_p]
x.XInternAtom.restype = ctypes.c_ulong
x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
x.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int,
	ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
x.XCloseDisplay.argtypes = [ctypes.c_void_p]
display = x.XOpenDisplay(None)
if not display:
	sys.exit('No X display')
hints = x.XInternAtom(display, b'_MOTIF_WM_HINTS', 0)
values = (ctypes.c_long * 5)(2, 0, 0, 0, 0)  # flags: decorations given; functions; decorations: none
x.XChangeProperty(display, int(sys.argv[1]), hints, hints, 32, 0, values, 5)  # (0: PropModeReplace)
x.XCloseDisplay(display)
"""

var _watch: RefCounted
var _pids: Array[int] = []  # the xmessage windows opened, closed at the end
var _passed := 0
var _failed := 0


func _initialize() -> void:
	if _ready_to_check():
		_check_windows()
	for pid in _pids:
		OS.kill(pid)
	_watch = null
	print("%d passed, %d failed" % [_passed, _failed])
	print("OK" if _failed == 0 else "FAILED")
	quit(0 if _failed == 0 else 1)


func _check(ok: bool, what: String, detail: Variant = "") -> bool:
	if ok:
		_passed += 1
		print("  PASSED  " + what)
	else:
		_failed += 1
		print("  FAILED  %s%s" % [what, "" if str(detail) == "" else " (%s)" % str(detail)])
	return ok


## A command's output, run with "timeout 5" (one xdotool call has been seen to hang for good); ""
## if it failed.
func _run(command: Array) -> String:
	var output := []
	var code := OS.execute("timeout", PackedStringArray(["5"] + command), output)
	return str(output[0]) if code == 0 and not output.is_empty() else ""


## Asks again every 50 ms, for up to five seconds, until [param condition] is true: whether it
## became so. (The window manager carries out what xdotool asks a moment later.)
func _wait_for(condition: Callable) -> bool:
	var give_up := Time.get_ticks_msec() + 5000
	while not condition.call():
		if Time.get_ticks_msec() > give_up:
			return false
		OS.delay_msec(50)
	return true


## The numbers in a CARDINAL property of a window (or of the root window, for id 0), read with
## xprop; [] when it has none.
func _cardinals(id: int, property: String) -> Array[int]:
	var text := _run(["xprop", "-root", property] if id == 0 else ["xprop", "-id", str(id), property])
	var numbers: Array[int] = []
	if text.begins_with(property + "(CARDINAL) ="):
		for part in text.get_slice("=", 1).split(","):
			numbers.append(int(part.strip_edges()))
	return numbers


## Where X11 says a window is, inside its frame (xwininfo).
func _client_rect(id: int) -> Rect2i:
	var info := _run(["xwininfo", "-id", str(id)])
	var field := func(label: String) -> int:
		for line in info.split("\n"):
			if line.strip_edges().begins_with(label):
				return int(line.get_slice(":", 1).strip_edges())
		return 0
	return Rect2i(field.call("Absolute upper-left X"), field.call("Absolute upper-left Y"), field.call("Width"),
			field.call("Height"))


## Where X11 says a window is, its frame and title bar included: its own outline (xwininfo) grown
## by the frame the window manager draws round it (_NET_FRAME_EXTENTS: left, right, top, bottom).
func _framed_rect(id: int) -> Rect2i:
	var client := _client_rect(id)
	var frame := _cardinals(id, "_NET_FRAME_EXTENTS")
	if frame.size() != 4:
		return client
	return Rect2i(client.position.x - frame[0], client.position.y - frame[2], client.size.x + frame[0] + frame[1],
			client.size.y + frame[2] + frame[3])


## The window's entry in windows(), or {} if it is not listed.
func _listed(id: int) -> Dictionary:
	for entry: Dictionary in _watch.call("windows"):
		if int(entry.get("id", 0)) == id:
			return entry
	return {}


## Where the window is in windows() (0: in front of all the others), or -1.
func _place(id: int) -> int:
	var list: Array = _watch.call("windows")
	for i in list.size():
		if int((list[i] as Dictionary).get("id", 0)) == id:
			return i
	return -1


func _where(id: int) -> Dictionary:
	return _watch.call("window_rect", id)


## Opens an xmessage window with its top-left corner at (x, y), and returns its X11 id once the
## window manager has framed it and windows() lists it (0 if that did not happen).
func _open_window(letter: String, x: int, y: int) -> int:
	var title := TITLE + letter
	var pid := OS.create_process("xmessage", PackedStringArray(["-name", "desktop_watch_check", "-title", title,
			"-geometry", "+%d+%d" % [x, y], "A window for tests/desktop/windows_check.gd (%s)" % letter]))
	if pid <= 0:
		return 0
	_pids.append(pid)
	var give_up := Time.get_ticks_msec() + 5000
	while Time.get_ticks_msec() < give_up:
		var id := int(_run(["xdotool", "search", "--name", "^%s$" % title]).strip_edges().get_slice("\n", 0))
		if id != 0 and _cardinals(id, "_NET_FRAME_EXTENTS").size() == 4 and not _listed(id).is_empty():
			return id
		OS.delay_msec(50)
	return 0


## What the checks need: the library, an X11 display with a window manager that has more than one
## desktop, and the tools. Each missing one is a failed check.
func _ready_to_check() -> bool:
	var ok := _check(ClassDB.class_exists("DesktopWatch"), "the DesktopWatch library is loaded")
	if not ok:
		return false
	_watch = ClassDB.instantiate("DesktopWatch")
	print("DesktopWatch %s, backend %s, DISPLAY %s" % [_watch.call("version"), _watch.call("backend"),
			OS.get_environment("DISPLAY")])
	ok = _check(_watch.has_method("windows") and _watch.has_method("window_rect"), "it has windows() and window_rect()")
	ok = _check(_watch.call("backend") == "x11", "it is asking X11 (DISPLAY is set and Xlib is there)") and ok
	for tool in ["xmessage", "xdotool", "xprop", "xwininfo", "python3"]:
		ok = _check(OS.execute("sh", PackedStringArray(["-c", "command -v " + tool])) == 0, tool + " is installed") and ok
	if not ok:
		return false
	ok = _check(_run(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK"]).contains("window id"),
			"a window manager is running (start openbox first: see the top of this file)")
	var desktops := _cardinals(0, "_NET_NUMBER_OF_DESKTOPS")
	return _check(not desktops.is_empty() and desktops[0] >= 2, "it has more than one desktop", desktops) and ok


func _check_windows() -> void:
	var a := _open_window("A", 200, 150)
	var b := _open_window("B", 700, 300)
	var c := _open_window("C", 1200, 500)
	if not _check(a != 0 and b != 0 and c != 0, "three xmessage windows open, and windows() lists them", [a, b, c]):
		return

	# Every entry is well formed.
	var all_good := true
	for entry: Dictionary in _watch.call("windows"):
		all_good = all_good and int(entry.get("id", 0)) != 0 and entry.get("rect") is Rect2i \
				and (entry["rect"] as Rect2i).has_area() and entry.get("own") is bool and entry.get("maximised") is bool
	_check(all_good, "every entry has an id, a rect with an area, and own and maximised", _watch.call("windows"))

	# Its outline: the window itself grown by the frame and title bar openbox draws round it.
	var frame := _cardinals(a, "_NET_FRAME_EXTENTS")
	_check(frame.size() == 4 and frame[2] > 0, "openbox gives the window a frame with a title bar", frame)
	var entry := _listed(a)
	_check(entry.get("rect") == _framed_rect(a), "its rect is its own outline (xwininfo) grown by _NET_FRAME_EXTENTS",
			"%s, X11: %s" % [entry.get("rect"), _framed_rect(a)])
	_check(entry.get("own") == false and entry.get("maximised") == false, "it is not this program's, and not maximised", entry)
	var where := _where(a)
	_check(where.get("ok") == true and where.get("shown") == true and where.get("rect") == entry.get("rect"),
			"window_rect() says the same as windows()", where)

	# The one in front first.
	_run(["xdotool", "windowraise", str(a)])
	_check(_wait_for(func() -> bool: return _place(a) == 0), "raised, it comes first", _place(a))
	_run(["xdotool", "windowraise", str(b)])
	_check(_wait_for(func() -> bool: return _place(b) == 0 and _place(a) == 1), "another one raised comes before it",
			[_place(b), _place(a)])

	# Moved: window_rect() follows (openbox puts the frame's corner where it was asked to).
	_run(["xdotool", "windowmove", str(a), "500", "400"])
	var moved := _wait_for(func() -> bool: return (_where(a).get("rect", Rect2i()) as Rect2i).position == Vector2i(500, 400))
	_check(moved and _where(a).get("rect") == _framed_rect(a), "moved to (500, 400), window_rect() follows",
			"%s, X11: %s" % [_where(a).get("rect"), _framed_rect(a)])
	_check(_listed(a).get("rect") == _where(a).get("rect"), "and windows() agrees", _listed(a))

	# Minimised: left out, and not shown; back when it is brought back.
	_run(["xdotool", "windowminimize", str(a)])
	_check(_wait_for(func() -> bool: return _listed(a).is_empty()), "minimised, it is left out of windows()")
	_check(_where(a).get("ok") == true and _where(a).get("shown") == false, "and window_rect() says it is not shown",
			_where(a))
	_run(["xdotool", "windowactivate", str(a)])
	_check(_wait_for(func() -> bool: return not _listed(a).is_empty() and _where(a).get("shown") == true),
			"brought back, it is listed and shown again")

	# On another desktop: left out. On all of them (sticky: _NET_WM_DESKTOP 0xFFFFFFFF, which Xlib
	# hands back sign-extended on a 64-bit system): listed again.
	_run(["xdotool", "set_desktop_for_window", str(a), "1"])
	_check(_wait_for(func() -> bool: return _listed(a).is_empty()), "moved to another desktop, it is left out")
	_check(_where(a).get("shown") == false, "and window_rect() says it is not shown", _where(a))
	_run(["xdotool", "set_desktop_for_window", str(a), "-1"])
	_check(_wait_for(func() -> bool: return _cardinals(a, "_NET_WM_DESKTOP") == [0xFFFFFFFF]),
			"xdotool puts it on all desktops (_NET_WM_DESKTOP = 0xFFFFFFFF)", _cardinals(a, "_NET_WM_DESKTOP"))
	_check(_wait_for(func() -> bool: return not _listed(a).is_empty()), "on all desktops, it is listed again")
	_check(_where(a).get("shown") == true, "and window_rect() says it is shown", _where(a))

	# A window with a frame: a _GTK_FRAME_EXTENTS on it (a shadow margin) changes nothing.
	var framed := _framed_rect(b)
	_run(["xprop", "-id", str(b), "-f", "_GTK_FRAME_EXTENTS", "32c", "-set", "_GTK_FRAME_EXTENTS",
			"%d,%d,%d,%d" % SHADOW])
	_check(_cardinals(b, "_GTK_FRAME_EXTENTS") == SHADOW and _listed(b).get("rect") == framed
			and _where(b).get("rect") == framed, "a framed window's _GTK_FRAME_EXTENTS is not taken off it",
			"%s, X11: %s" % [_listed(b).get("rect"), framed])

	# A window without a frame, as a GTK program that draws its own title bar has: its outline is
	# its own, less the shadow margin it says it keeps round it.
	var said := []
	var undecorated := OS.execute("timeout", PackedStringArray(["5", "python3", "-c", UNDECORATE, str(c)]), said, true) == 0
	_check(undecorated and _wait_for(func() -> bool: return _cardinals(c, "_NET_FRAME_EXTENTS") == [0, 0, 0, 0]),
			"with its decorations turned off (_MOTIF_WM_HINTS), openbox gives it no frame",
			_cardinals(c, "_NET_FRAME_EXTENTS") if undecorated else said)
	_check(_wait_for(func() -> bool: return _listed(c).get("rect") == _client_rect(c)),
			"without a frame, its rect is its own outline", "%s, X11: %s" % [_listed(c).get("rect"), _client_rect(c)])
	_run(["xprop", "-id", str(c), "-f", "_GTK_FRAME_EXTENTS", "32c", "-set", "_GTK_FRAME_EXTENTS",
			"%d,%d,%d,%d" % SHADOW])
	var own := _client_rect(c)
	var inside := Rect2i(own.position.x + SHADOW[0], own.position.y + SHADOW[2], own.size.x - SHADOW[0] - SHADOW[1],
			own.size.y - SHADOW[2] - SHADOW[3])
	_check(_wait_for(func() -> bool: return _listed(c).get("rect") == inside and _where(c).get("rect") == inside),
			"and with _GTK_FRAME_EXTENTS %s, exactly that is taken off it" % [SHADOW],
			"%s, wanted %s" % [_listed(c).get("rect"), inside])

	# Closed: gone from windows(), and window_rect() says it is not there.
	OS.kill(_pids.pop_back())
	_check(_wait_for(func() -> bool: return _listed(c).is_empty() and not _where(c).has("rect")),
			"closed, it is left out, and window_rect() has no rect for it", _where(c))
	_check(_where(c).get("ok") == true and _where(c).get("shown") == false, "and says it is not shown", _where(c))
