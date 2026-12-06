class_name Platform
## What this device can do, in one place, so the rest of the app never has to ask "is this a
## phone?" itself.
##
## On a computer each mate is a little see-through window of its own that walks about the
## desktop. A phone or tablet cannot do that, so there the app has a [b]smaller feature set[/b]:
## [br]- the mates live [b]inside[/b] the app's own window, on a floor drawn by [MateRoom];
## [br]- a finger does what the mouse does: tap to poke, double-tap to dance, drag to carry, and
##   hold still to open the menu (there is no right-click);
## [br]- the Settings page fills the screen, and leaves out what needs a desktop: opening a
##   folder in the file manager, choosing another folder, Buddy Studio's editors, always-on-top
##   and click-through.
##
## Start the app with [code]--inside[/code] on a computer to try all of that without a phone.
##
## [b]A browser.[/b] The web build has one canvas on a page and no windows at all, so the mates
## live inside it too, in a room that fills the page ([method in_browser]). The mouse works as on
## a computer (a right-click opens the menu), and a finger as on a phone.
##
## [b]Steam Deck.[/b] In its gaming mode (and any other "gamescope" session) there is no desktop:
## one window at a time fills the screen. The mates then live inside the app's window too, a
## landscape one, the way they do on a phone. In the Deck's desktop mode they are on the desktop
## as on any computer.

## Set by [code]--inside[/code] on the command line: behave like a phone on a computer.
static var force_inside := false
## The interface size the user chose on the Settings page (1 = 100%), or 0 to follow each
## screen's own scale. The app keeps this in step with [member AppSettings.ui_scale].
static var interface_scale := 0.0
## For the tests only, which set it and put it back: true or false makes
## [method click_through_clips_drawing] answer that on any system, so that both ways of letting
## clicks through can be tried anywhere. Null (as the app always leaves it) asks the system.
static var clips_drawing_for_tests: Variant = null
## For the tests only, which set it and put it back: true or false makes [method in_browser]
## answer that on any system. Null (as the app always leaves it) asks the system.
static var browser_for_tests: Variant = null


## True on phones and tablets (Android and iOS).
static func is_mobile() -> bool:
	return OS.has_feature("mobile")


## True in the web build, which runs on a page in a browser.
static func in_browser() -> bool:
	if browser_for_tests != null:
		return browser_for_tests
	return OS.has_feature("web")


## True when the mates live inside the app's own window instead of in windows of their own.
static func inside_window() -> bool:
	return force_inside or is_mobile() or in_gaming_mode() or in_browser()


## True in a Steam Deck's gaming mode, or any other session run by gamescope (Valve's
## full-screen compositor), where see-through windows that walk about a desktop cannot work.
static func in_gaming_mode() -> bool:
	if OS.get_name() != "Linux":
		return false
	return OS.get_environment("XDG_CURRENT_DESKTOP").to_lower() == "gamescope" \
			or OS.get_environment("GAMESCOPE_WAYLAND_DISPLAY") != ""


## True where a folder can be shown in the system's file manager.
static func can_open_folders() -> bool:
	return not is_mobile() and not in_browser()


## True where the app does not run at all while it is out of sight, and carries on from where it was
## when it is back: on phones and tablets (the screen off, or another app in front) and on the web
## (another tab in front). A computer runs it on behind other windows, and stops it only to sleep.
static func stops_out_of_sight() -> bool:
	return is_mobile() or in_browser()


## True where the user can be asked for a file to add (the system's own file picker). Phones
## have one too; it hands back a "content://" address, which [BuddyImporter] knows how to read.
static func can_pick_files() -> bool:
	if in_browser():
		return false
	return not is_mobile() or DisplayServer.has_feature(DisplayServer.FEATURE_NATIVE_DIALOG_FILE)


## How many screen pixels make one unit of the interface. 1 on a computer. On a phone the
## screen is small and dense, so everything is scaled up to the size Android itself uses for
## text and buttons (160 units to the inch). In a browser the page's canvas is as many pixels as
## the screen has, so it is the browser's own figure for how many of them make one of the
## page's (2 on a Retina screen, 3 on many phones; it also follows the page's zoom).
static func ui_scale() -> float:
	if in_browser() and not is_mobile():
		return clampf(DisplayServer.screen_get_scale(), 1.0, 4.0)
	if not is_mobile():
		return 1.0
	return clampf(DisplayServer.screen_get_dpi() / 160.0, 1.0, 4.0)


## How many pixels make one "point" on [param screen] of a computer: 1 at 100%, 1.5 at 150%
## (Windows' display scaling), 2 on a Retina Mac or a 200% Wayland screen. Each screen can
## have its own, so a mate or a window that moves to another screen asks again.
## [br]- Windows: the screen's DPI / 96, which is also Godot's screen scale there since 4.8. (The
##   DesktopWatch extension makes the app per-monitor DPI aware, so this is each screen's own;
##   without it Windows reports the main screen's for all of them and stretches windows on the
##   others.)
## [br]- macOS and Wayland: Godot's screen scale.
## [br]- X11: the scale the desktop set for X11 programs (Xft.dpi, or GDK_SCALE), or Godot's
##   screen scale if that is larger (since 4.8 it reads KDE's setting; elsewhere it is 1). The
##   same for every screen, as X11 has no scale per screen.
static func screen_scale(screen: int) -> float:
	if is_mobile():
		return ui_scale()
	var s := DisplayServer.screen_get_scale(screen)
	match OS.get_name():
		"Windows":
			s = maxf(s, DisplayServer.screen_get_dpi(screen) / 96.0)
		"Linux", "FreeBSD":
			if DisplayServer.get_name() == "X11":
				var desktop := DesktopInfo.desktop_scale()
				if desktop > 0.0:
					s = maxf(s, desktop)
	return clampf(s, 1.0, 4.0)


## How big Buddy Studio, menus and message boxes are drawn on [param screen]: the size chosen
## on the Settings page, or that screen's own scale ([method screen_scale]).
static func ui_scale_on(screen: int) -> float:
	if is_mobile():
		return ui_scale()
	if interface_scale > 0.0:
		return clampf(interface_scale, 0.5, 4.0)
	return screen_scale(screen)


## True where letting clicks through part of a window also stops anything being drawn there
## (Windows, where Godot does it with a window region). On Linux (X11) and macOS only clicks are
## affected, so the clickable part can simply be the mate.
static func click_through_clips_drawing() -> bool:
	if clips_drawing_for_tests != null:
		return clips_drawing_for_tests
	return OS.get_name() == "Windows"


## How far the system's bars and the camera cut-out reach into [param window] from each edge,
## as [code][left, top, right, bottom][/code] in the window's own units. All zero on a computer.
static func safe_margins(window: Window) -> Array[float]:
	var none: Array[float] = [0.0, 0.0, 0.0, 0.0]
	if not is_mobile():
		return none
	var safe := DisplayServer.get_display_safe_area()
	var size := DisplayServer.window_get_size(window.get_window_id())
	if safe.size.x <= 0 or safe.size.y <= 0 or size.x <= 0 or size.y <= 0:
		return none
	var scale := maxf(window.content_scale_factor, 0.01)
	# Never more than a fifth of the screen, whatever the system reports.
	var most := Vector2(size) * 0.2
	var margins: Array[float] = [
		clampf(safe.position.x, 0.0, most.x) / scale,
		clampf(safe.position.y, 0.0, most.y) / scale,
		clampf(size.x - safe.end.x, 0.0, most.x) / scale,
		clampf(size.y - safe.end.y, 0.0, most.y) / scale,
	]
	return margins


## The name a phone's file picker shows for the file at a "content://" [param address] (such as
## "walk_8x1.png"), or "" if the phone will not say. The address itself often holds only a
## number, and the name matters: it says which animation a picture is, and its grid.
## (Android only; asked of Android's own ContentResolver, as Godot has no call for it.)
static func content_name(address: String) -> String:
	var found: Variant = _ask_android_for_name(address) if OS.has_feature("android") else null
	return found if found is String else ""


# Kept apart from content_name(): if Android refuses any step here, only this function stops,
# and the caller carries on without a name.
static func _ask_android_for_name(address: String) -> Variant:
	if not Engine.has_singleton("AndroidRuntime"):
		return null
	var activity: Variant = Engine.get_singleton("AndroidRuntime").call("getActivity")
	var uri_class: Variant = JavaClassWrapper.wrap("android.net.Uri")
	if activity == null or uri_class == null:
		return null
	var resolver: Variant = activity.call("getContentResolver")
	var uri: Variant = uri_class.call("parse", address)
	if resolver == null or uri == null:
		return null
	var cursor: Variant = resolver.call("query", uri, PackedStringArray(["_display_name"]), null, null)
	if cursor == null:
		return null
	var found: Variant = null
	if cursor.call("moveToFirst"):
		found = cursor.call("getString", 0)
	cursor.call("close")
	return found


## Shows [param folder] in the file manager, creating it first if it is not there yet.
## Returns "" or what went wrong.
static func open_folder(folder: String) -> String:
	var path := ProjectSettings.globalize_path(folder)
	if not can_open_folders():
		return "Folders cannot be opened on this device: %s" % path
	if not DirAccess.dir_exists_absolute(path):
		DirAccess.make_dir_recursive_absolute(path)
	var error := OS.shell_open(path)
	if error != OK:
		return "Could not open the folder %s (%s)" % [path, error_string(error)]
	return ""
