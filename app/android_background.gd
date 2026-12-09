class_name AndroidBackground
## The mate that walks over the user's other apps on Android: one place for the rest of the app
## to ask for it.
##
## [b]What runs it.[/b] A small Android plugin written for this app (Kotlin, in
## [code]android_plugin/[/code], packaged by [code]addons/pocket_buddies_android/[/code]): a
## foreground service with a floating window of its own, drawn over whatever the user has open.
## It is only in Android builds that were made with Gradle, and only where the user allows the
## app to draw over other apps. This class finds it by name ([constant SINGLETON]); when it is not
## there, every call here does nothing and says so, so the app runs the same on a computer, on
## the web and on an iPhone.
##
## [b]The reminders.[/b] The phone's reminder notifications are [PhoneNotifications]', put up by
## the notification library ([code]native/phone_notify[/code]); the floating mate only hops and
## holds up the same words when one rings ([code]android_plugin/[/code]). Nothing here schedules
## an alarm of its own.
##
## [b]Testing.[/b] [member fake] stands in for the Android code: any Object with the same method
## names (the tests give one that writes down what it is asked). So starting, hiding, stopping
## and exporting a mate's pictures are all tried without a phone.

## The name of the Android plugin's singleton ([code]Engine.get_singleton[/code]).
const SINGLETON := "PocketBuddiesAndroid"
## Where a mate's pictures are written for the floating mate to draw: a folder of its own in the
## app's user folder. The Android code is given the whole path, as it knows nothing of
## [code]user://[/code].
const FOLDER := "user://background_mate"
## The clips sent to the floating mate, in this order: they are the ones that show whatever it
## does (a buddy that has none of them is only drawn in the floating mate's own simple way).
const CLIPS := ["idle", "walk", "hop", "dance", "sleep"]
## At most this many pictures of each clip (a phone draws a small mate: more would only cost
## memory and time to export).
const MOST_FRAMES := 8

## Stands in for the Android plugin in tests: an Object with the plugin's method names (see the
## class description). Null in the app, which then asks the real plugin.
static var fake: Object = null
## True while the floating mate's service runs, as last told (or asked of the phone).
static var running := false
## True while the floating mate is on screen: not hidden behind the app itself.
static var showing := false
## The config last handed to [method start_mate] (tests read it; the name of the frames folder).
static var last_config := {}
## True after [method move_to_background] was asked for, until the app is back.
static var went_back := false


## The Android plugin, or null where there is none: on a computer, the web, an iPhone, or an
## Android build made without it. [member fake] answers instead in tests.
static func plugin() -> Object:
	if fake != null:
		return fake
	if not OS.has_feature("android") or not Engine.has_singleton(SINGLETON):
		return null
	return Engine.get_singleton(SINGLETON)


## True when the floating mate can be asked for here: the Android code is there (or a stand-in
## for it in a test). The user's own permission for it is asked for separately
## ([method has_overlay_permission]).
static func available() -> bool:
	return plugin() != null


## Where the app's window is on the screen, in screen pixels: its top left. (0, 0) on a computer
## and the web, and in an Android app that fills the screen (immersive). With
## [code]screen/immersive_mode[/code] off, Android puts the window below the status bar (0, 136 on
## a 1080 x 2400 phone), and what is drawn at a place in the window is that much lower on the
## screen: what the try-out on a phone taps, as adb works in screen pixels.
static func screen_origin() -> Vector2i:
	var said: Variant = _ask("content_origin", [], "0,0")
	if said is String:
		var parts := (said as String).split(",")
		if parts.size() == 2 and parts[0].is_valid_int() and parts[1].is_valid_int():
			return Vector2i(parts[0].to_int(), parts[1].to_int())
	return Vector2i.ZERO


## True for what Java gives back for a boolean: a bool, or a whole number (0 or 1).
static func _yes(value: Variant) -> bool:
	if value is bool:
		return value
	if value is int:
		return int(value) != 0
	return false


## Calls [param method] of the Android code with [param args], or gives [param fallback] when
## there is no code or it has no such method (an older plugin, say).
## [br]A Java singleton does not list its own Java methods among the ones every object has
## ([method Object.has_method] is false for them), so [code]has_java_method[/code] is asked
## instead, where the Android code has it. Calling a method that is not there would be an error.
static func _ask(method: String, args: Array = [], fallback: Variant = null) -> Variant:
	var p := plugin()
	if p == null:
		return fallback
	if p.has_method("has_java_method"):
		if not _yes(p.call("has_java_method", method)):
			return fallback
	elif not p.has_method(method):
		return fallback
	return p.callv(method, args)


# ---- The user's permission ---------------------------------------------------------------------

## True if the app may draw over other apps ("Display over other apps" in Android's settings).
## False where there is no Android code: there is nothing to draw.
static func has_overlay_permission() -> bool:
	var said: Variant = _ask("has_overlay_permission", [], false)
	return _yes(said)


## Opens the Android settings where the user allows the app to draw over other apps. When they
## come back, the app checks again (see [method has_overlay_permission]).
static func request_overlay_permission() -> void:
	_ask("request_overlay_permission")


## True if the app may post notifications (Android 13 and later asks).
static func has_notification_permission() -> bool:
	var said: Variant = _ask("has_notification_permission", [], true)
	if said is bool or said is int:
		return _yes(said)
	return true


## Asks for the notification permission.
static func request_notification_permission() -> void:
	_ask("request_notification_permission")


## Says [param text] in a short Android message at the bottom of the screen (for what the user
## must do in another screen, such as allowing the app to draw over other apps).
static func toast(text: String) -> void:
	_ask("toast", [text])


# ---- The floating mate ------------------------------------------------------------------------

## Starts the floating mate with [param config] (as [method mate_config] makes it), or keeps the
## one already running and gives it the new config. Returns true when it runs. Nothing happens
## without the Android code, or without the user's permission to draw over other apps.
static func start_mate(config: Dictionary = {}) -> bool:
	last_config = config.duplicate(true)
	set_notification_labels(str(last_config.get("name", "")))
	var took: Variant = _ask("start_background_mate", [JSON.stringify(last_config)], false)
	running = _yes(took)
	if running:
		showing = true
	return running


## Stops the floating mate, and takes its notification away. Always safe to call.
static func stop_mate() -> void:
	_ask("stop_background_mate")
	running = false
	showing = false


## True while the floating mate runs: asked of the phone where it can say, else as last told.
static func is_mate_running() -> bool:
	var said: Variant = _ask("is_background_mate_running", [], null)
	if said is bool or said is int:
		return _yes(said)
	return running


## Shows or hides the floating mate without stopping it: hidden while the app is in front (the
## mate is in the room then, and two of it would be one too many), shown again when the app goes
## to the background.
static func set_overlay_visible(on: bool) -> void:
	var want := on and is_mate_running()
	_ask("set_overlay_visible", [want])
	showing = want


# ---- The phone's own notification -------------------------------------------------------------

## The texts the floating mate's notification uses, from [Labels] (the Android code has no
## labels of its own: everything the user reads is written here, in their language).
static func notification_labels(mate_name: String = "") -> Dictionary:
	return {
		"stop": Labels.text("app.notify_stop"),
		"floating_channel": Labels.text("app.notify_channel"),
		"floating_channel_note": Labels.text("app.notify_channel_note"),
		"floating": Labels.text("app.notify_floating", {"name": mate_name if mate_name != "" else Labels.app_name()}),
	}


## Gives the Android code the words for its notification (see [method notification_labels]).
static func set_notification_labels(mate_name: String = "") -> void:
	_ask("set_notification_labels", [JSON.stringify(notification_labels(mate_name))])


# ---- Away from the app -------------------------------------------------------------------------

## Sends the Godot app to the background, so that the floating mate is what the user sees. On a
## computer it does nothing.
static func move_to_background() -> void:
	_ask("move_to_background")
	went_back = true


## Closes the Godot app for good on Android (its task is removed, not left in the background),
## after stopping the floating mate. Other platforms close the app as they always do.
static func finish_app() -> void:
	stop_mate()
	_ask("finish_app")
	went_back = false


# ---- What the floating mate draws ------------------------------------------------------------------

## The mate in [param stage] as the floating mate draws it: {"id", "name", "height" (in points),
## "pixel_art", "colour", "folder" (the whole path the pictures are in) and "frames" (clip ->
## the picture files' names, in the folder)}. A picture buddy has its pictures written under
## [param folder] as PNGs (at most [constant MOST_FRAMES] of each clip in [constant CLIPS]); a
## buddy drawn in code has none, and the Android code draws a simple mate instead. An empty
## Dictionary when there is no mate to send.
static func mate_config(stage: MateStage, folder: String = FOLDER) -> Dictionary:
	if stage == null or stage.character == null:
		return {}
	var character := stage.character
	var config := {
		"id": character.id,
		"name": character.display_name,
		"height": stage.view.character_height if stage.view != null else character.preferred_height,
		"pixel_art": character.pixel_art,
		"colour": "#" + character.main_colour.to_html(false) if character.main_colour.a > 0.0 else "",
		"folder": ProjectSettings.globalize_path(folder),
		"frames": {},
	}
	if character is SpriteCharacter:
		make_folder(folder)
		clear_frames(folder)
		var frames := {}
		for clip in CLIPS:
			var names := save_frames(character as SpriteCharacter, clip, folder)
			if not names.is_empty():
				frames[clip] = names
		config["frames"] = frames
	return config


## Makes [param folder] (and its parents), if it is not there yet.
static func make_folder(folder: String) -> void:
	if not DirAccess.dir_exists_absolute(folder):
		DirAccess.make_dir_recursive_absolute(folder)


## Removes the PNG pictures [param folder] holds (an earlier mate's), leaving anything else.
static func clear_frames(folder: String) -> void:
	var access := DirAccess.open(folder)
	if access == null:
		return
	for file in access.get_files():
		if file.to_lower().ends_with(".png"):
			access.remove(file)


## Writes the pictures of the [param clip] of [param character] under [param folder], as
## [code]<clip>_<number>.png[/code], and gives their names: at most [constant MOST_FRAMES] of
## them. None when the character has no such clip, or its pictures could not be read.
static func save_frames(character: SpriteCharacter, clip: String, folder: String) -> Array[String]:
	var names: Array[String] = []
	if character == null or not character.has_clip(clip):
		return names
	var lazy := character.get_clip(clip)
	if lazy == null:
		return names
	var pictures := lazy.frames(true)
	if pictures == null:
		return names
	var count := mini(pictures.frame_count(), MOST_FRAMES)
	for i in range(count):
		# The time each picture is shown from: its frame's own end, the one before it, just after.
		var at := 0.0 if i == 0 else pictures.ends[i - 1] + 0.0001
		var texture := pictures.frame_at(at)
		if texture == null:
			continue
		var image := texture.get_image()
		if image == null:
			continue
		var name := "%s_%d.png" % [clip, i]
		if image.save_png(folder.path_join(name)) == OK:
			names.append(name)
	return names
