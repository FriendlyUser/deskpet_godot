class_name AndroidBackground
## The mate that walks over the user's other apps on Android, and the phone's own reminder
## notifications: one place for the rest of the app to ask for them.
##
## [b]What runs it.[/b] A small Android plugin written for this app (Kotlin, in
## [code]android_plugin/[/code], packaged by [code]addons/pocket_buddies_android/[/code]): a
## foreground service with a floating window of its own, drawn over whatever the user has open.
## It is only in Android builds that were made with Gradle, and only where the user allows the
## app to draw over other apps. This class finds it by name ([constant SINGLETON]); when it is not
## there, every call here does nothing and says so, so the app runs the same on a computer, on
## the web and on an iPhone.
##
## [b]What is kept here.[/b] Which reminders were handed to the phone ([member scheduled]), so
## that syncing again only changes what changed. What is due is worked out by [ReminderBook]
## ([method reminder_entries]); the entries are JSON going to the Android code, which knows
## nothing of buddies or calendars.
##
## [b]Testing.[/b] [member fake] stands in for the Android code: any Object with the same method
## names (the tests give one that writes down what it is asked). So starting, hiding, stopping,
## exporting a mate's pictures and syncing reminders are all tried without a phone.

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
## At most this many break reminders of each buddy are handed to the phone: the next one, and
## the ones after it, so breaks go on ringing while the app is out of sight ([BreakReminders]).
const BREAKS_AHEAD := 3
## At most this many reminders are handed to the phone at once (Android itself takes no more
## than 500 alarms; this leaves room for the breaks, and for the app's own).
const MOST_SCHEDULED := 32

## Stands in for the Android plugin in tests: an Object with the plugin's method names (see the
## class description). Null in the app, which then asks the real plugin.
static var fake: Object = null
## True while the floating mate's service runs, as last told (or asked of the phone).
static var running := false
## True while the floating mate is on screen: not hidden behind the app itself.
static var showing := false
## What the phone has been given to ring for, by id: {"at" (Unix time in ms), "title", "body"}.
## In the app this is what was last handed over in this run; the phone keeps its own copy.
static var scheduled := {}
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


## Calls [param method] of the Android code with [param args], or gives [param fallback] when
## there is no code or it has no such method (an older plugin, say).
static func _ask(method: String, args: Array = [], fallback: Variant = null) -> Variant:
	var p := plugin()
	if p == null or not p.has_method(method):
		return fallback
	return p.callv(method, args)


# ---- The user's permission ---------------------------------------------------------------------

## True if the app may draw over other apps ("Display over other apps" in Android's settings).
## False where there is no Android code: there is nothing to draw.
static func has_overlay_permission() -> bool:
	var said: Variant = _ask("has_overlay_permission", [], false)
	return said == true


## Opens the Android settings where the user allows the app to draw over other apps. When they
## come back, the app checks again (see [method has_overlay_permission]).
static func request_overlay_permission() -> void:
	_ask("request_overlay_permission")


## True if the app may post notifications (Android 13 and later asks).
static func has_notification_permission() -> bool:
	var said: Variant = _ask("has_notification_permission", [], true)
	return said if said is bool else true


## Asks for the notification permission.
static func request_notification_permission() -> void:
	_ask("request_notification_permission")


## Says [param text] in a short Android message at the bottom of the screen (for what the user
## must do in another screen, such as allowing the app to draw over other apps).
static func toast(text: String) -> void:
	_ask("toast", [text])


## Tells the Android code whether the Godot app itself is in front, so that the floating mate
## does not repeat a reminder the app is already showing, and its notification is quiet then.
static func set_app_in_front(front: bool) -> void:
	_ask("set_app_in_front", [front])


# ---- The floating mate ------------------------------------------------------------------------

## Starts the floating mate with [param config] (as [method mate_config] makes it), or keeps the
## one already running and gives it the new config. Returns true when it runs. Nothing happens
## without the Android code, or without the user's permission to draw over other apps.
static func start_mate(config: Dictionary = {}) -> bool:
	last_config = config.duplicate(true)
	set_notification_labels(str(last_config.get("name", "")))
	var took: Variant = _ask("start_background_mate", [JSON.stringify(last_config)], false)
	running = took == true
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
	if said is bool:
		return said
	return running


## Shows or hides the floating mate without stopping it: hidden while the app is in front (the
## mate is in the room then, and two of it would be one too many), shown again when the app goes
## to the background.
static func set_overlay_visible(on: bool) -> void:
	var want := on and is_mate_running()
	_ask("set_overlay_visible", [want])
	showing = want


## Has the floating mate hop and show a note with [param title] and [param body] above its head
## (a reminder that came while the app was out of sight). Returns true if the Android code took
## it.
static func show_reminder(title: String, body: String) -> bool:
	var took: Variant = _ask("show_overlay_reminder", [title, body], false)
	return took == true


# ---- The phone's own notifications ------------------------------------------------------------

## The texts the Android notifications use, from [Labels] (the Android code has no labels of
## its own: everything the user reads is written here, in their language).
static func notification_labels(mate_name: String = "") -> Dictionary:
	return {
		"stop": Labels.text("app.notify_stop"),
		"dismiss": Labels.text("app.notify_dismiss"),
		"snooze": Labels.text("app.notify_snooze"),
		"open": Labels.text("app.notify_open"),
		"floating_channel": Labels.text("app.notify_channel"),
		"floating_channel_note": Labels.text("app.notify_channel_note"),
		"reminders_channel": Labels.text("app.notify_reminders_channel"),
		"reminders_channel_note": Labels.text("app.notify_reminders_note"),
		"floating": Labels.text("app.notify_floating", {"name": mate_name if mate_name != "" else Labels.app_name()}),
	}


## Gives the Android code the words for its notifications (see [method notification_labels]).
static func set_notification_labels(mate_name: String = "") -> void:
	_ask("set_notification_labels", [JSON.stringify(notification_labels(mate_name))])


## Schedules a notification for the reminder [param id] at [param at_ms] (Unix time in
## milliseconds), saying [param title] and [param body]. Returns true if the phone took it.
static func schedule_reminder(id: String, at_ms: int, title: String, body: String) -> bool:
	if id == "" or at_ms <= 0:
		return false
	var took: Variant = _ask("schedule_reminder", [id, at_ms, title, body], false)
	var ok: bool = took == true
	if ok:
		scheduled[id] = {"at": at_ms, "title": title, "body": body}
	return ok


## Takes the notification for [param id] off the phone's list.
static func cancel_reminder(id: String) -> void:
	_ask("cancel_reminder", [id])
	scheduled.erase(id)


## Takes every reminder this app handed to the phone off its list.
static func cancel_all_reminders() -> void:
	_ask("cancel_all_reminders")
	scheduled.clear()


## The reminders to put on the phone's own list: what is coming up in [param book] in the next
## [param days] days, earliest first, each as {"id", "at" (Unix time in ms), "title", "body"}.
## [param now] is the app's clock, as [ReminderBook] keeps it. A reminder that is due already is
## left out: the app itself says it.
static func reminder_entries(book: ReminderBook, now: int, days: int = 7,
		most: int = MOST_SCHEDULED) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if book == null:
		return out
	for what in book.upcoming(now, days, most):
		var due := int(what["due"])
		if due <= now:
			continue
		out.append({
			"id": str(what["key"]),
			"at": (due - book.clock_bias) * 1000,
			"title": ReminderText.title(what),
			"body": ReminderText.when(what, now),
		})
	return out


## The next break reminders of every buddy that has one switched on, while the floating mate
## can show them: {"id" ("break_" and the buddy, then a number), "at" (Unix time in ms),
## "title", "body"}. Each buddy gets its next one and the ones after it
## ([constant BREAKS_AHEAD]). [param now] is the app's clock, as [ReminderBook] keeps it;
## [param bias] is its distance from UTC.
static func break_entries(app: BuddyDesktopApp, now: int, bias: int = -1) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if app == null or app.breaks == null:
		return out
	if bias < 0:
		bias = ReminderBook.bias()
	var seen := {}
	for stage in app.stages:
		if stage == null or stage.character == null:
			continue
		var id := stage.character.id.to_lower()
		if seen.has(id):
			continue
		seen[id] = true
		var left := app.breaks.seconds_left(id)
		if left < 0.0 or not app.breaks.on_desktop(id):
			continue
		var entry := BreakReminders.settings_for(app.settings, id)
		var every := int(entry["minutes"]) * 60
		for i in range(BREAKS_AHEAD):
			out.append({
				"id": "break_%s_%d" % [id, i],
				"at": (now - bias + roundi(left) + every * i) * 1000,
				"title": Labels.text("break.title", {"name": stage.character.display_name}),
				"body": BreakReminders.message_for(id, entry["message"]),
			})
	return out


## Makes the phone's list match [param entries] (see [method reminder_entries]): takes off what
## is no longer wanted, puts on what is new or changed, and leaves the rest alone. Returns what
## it did, for the log and the tests: {"added", "removed", "kept"}.
static func sync_reminders(entries: Array[Dictionary]) -> Dictionary:
	var wanted := {}
	for entry in entries:
		var id := str(entry.get("id", ""))
		if id != "" and int(entry.get("at", 0)) > 0:
			wanted[id] = entry
	var removed := PackedStringArray()
	for id: String in scheduled.keys():
		if not wanted.has(id):
			cancel_reminder(id)
			removed.append(id)
	var added := PackedStringArray()
	var kept := 0
	for id: String in wanted.keys():
		var want: Dictionary = wanted[id]
		var was: Dictionary = scheduled.get(id, {})
		if int(was.get("at", 0)) == int(want["at"]) and str(was.get("title", "")) == str(want["title"]) \
				and str(was.get("body", "")) == str(want["body"]):
			kept += 1
			continue
		if schedule_reminder(id, int(want["at"]), str(want["title"]), str(want["body"])):
			added.append(id)
	return {"added": added, "removed": removed, "kept": kept}


## Hands the phone everything it should ring for: the user's reminders and the calendars
## ([method reminder_entries]), and the break reminders while a mate may float over other apps
## ([method break_entries]). Call it when reminders change, when the app goes to the background,
## and when the floating mate starts. [param now] is the app's clock when a test gives one.
static func sync_from_app(app: BuddyDesktopApp, now: int = -1) -> Dictionary:
	var entries: Array[Dictionary] = []
	if app != null:
		var at := now if now >= 0 else ReminderBook.now()
		if app.remind != null and app.remind.book != null and app.settings.reminders:
			entries.append_array(reminder_entries(app.remind.book, at))
		if app.settings.background_mate:
			entries.append_array(break_entries(app, at))
		set_notification_labels(stage_name(app))
	return sync_reminders(entries)


## The name of the first mate, for the notifications (the app's name when there is none).
static func stage_name(app: BuddyDesktopApp) -> String:
	if app != null:
		for stage in app.stages:
			if stage != null and stage.character != null:
				return stage.character.display_name
	return ""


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
