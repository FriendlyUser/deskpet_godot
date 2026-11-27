class_name TrayIcon
extends StatusIndicator
## The app's icon by the clock (the Windows notification area, the macOS menu bar, and Linux
## desktops that have a tray). A buddy has no window in the taskbar and lets clicks through, so
## this is always somewhere to find it: clicking the icon opens the first mate's menu, with
## "Call the mates back" at the top for mates that walked off a screen that was unplugged.
##
## Made only where the system has a tray ([constant DisplayServer.FEATURE_STATUS_INDICATOR]);
## elsewhere [method make] returns null and the app carries on without one.

## True once the icon is in the tray (the Settings page offers ghost mode only then).
static var shown := false

var _app: BuddyDesktopApp


## Puts the icon in the tray for [param app], or returns null where there is no tray.
static func make(app: BuddyDesktopApp) -> TrayIcon:
	if not DisplayServer.has_feature(DisplayServer.FEATURE_STATUS_INDICATOR):
		return null
	var tray := TrayIcon.new()
	tray._app = app
	tray.tooltip = Labels.app_name()
	var icon: Variant = load(ProjectSettings.get_setting("application/config/icon", "res://icon.svg"))
	if icon is Texture2D:
		tray.icon = icon
	tray.pressed.connect(tray._on_pressed)
	app.add_child(tray)
	shown = true
	return tray


func _on_pressed(_button: int, _position: Vector2i) -> void:
	if _app.stages.is_empty():
		return
	_app.stages[0].open_menu(true)
