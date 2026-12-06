class_name PhoneNotifications
extends Node
## NOTIFICATIONS FOR REMINDERS ON A PHONE: a reminder that comes due while the app is out of
## sight is put up by the phone as a notification, and tapping that opens the app, where a mate
## says it.
##
## A phone does not run an app that is out of sight ([method Platform.stops_out_of_sight]), so
## [Reminders] cannot look at its book then, and a reminder used to be said only when the app was
## next opened. Now, as the app goes out of sight ([method gone]), every reminder that comes due
## in the next [constant DAYS] days ([method plan]) is handed to the phone with its time, and the
## phone puts up a notification then by itself. As the app comes back ([method back]) what was
## handed over is taken back, and the notifications that are up are taken down: the mates say the
## reminders from here on, as they always have ([method Reminders.tick]).
##
## [b]What a mate says after a tap.[/b] Whatever is due, as ever. A reminder the book would no
## longer say by then is said all the same, in a plain note ([method _say_missed]), so that a tap
## never opens onto nothing: a timer that repeats, which starts counting afresh when the app starts
## ([method ReminderBook.wake]), and a date that repeats and is more than an hour past.
##
## [b]Where.[/b] On Android, in a build made with Godot's Gradle build (see
## [code]native/phone_notify[/code], whose library [code]addons/phone_notify.aar[/code] it takes
## in): [AndroidBackend]. Nowhere else yet: [member backend] is then null and none of this does
## anything. Android asks the user's leave to show notifications (Android 13 and later): the app
## asks for it the first time there is a reminder to notify of ([method _ask_once]), not as it
## starts. Without it nothing is shown, and reminders are said when the app is opened, as before.
##
## [b]How exact.[/b] The phone is asked in the ordinary way, which needs no further permission,
## and may be a few minutes late with it, later on a phone that has lain idle. What was handed
## over is forgotten when the phone is restarted, until the app is next opened.
##
## Only [Reminders] are notified of: not a mate's timers ([Timers]) nor the break reminders
## ([BreakReminders]), which count time the app is in front.

## How far ahead reminders are handed to the phone, in days, and how many at most (the nearest).
const DAYS := 7
const MOST := 40
## Where what was handed over is kept, with whether the user has been asked for their leave.
const FILE := "user://phone_notifications.json"

## The app whose reminders these are.
var app: BuddyDesktopApp
## What puts the notifications up: null where nothing can ([AndroidBackend] on Android). Tests
## give it a pretend one: any object with allowed(), ask(), schedule(id, when, title, text,
## channel), cancel_all() and clear_shown().
var backend: Object = null
## What was last handed to the phone ([method plan]'s entries), and whether the user has been
## asked for their leave to show notifications.
var planned: Array = []
var asked := false
## Where [member planned] and [member asked] are kept: tests give it a file of their own ("" for
## none).
var file := FILE

# What was handed over and came due while the app was out of sight: to be said by a mate if the
# book does not say it (see _say_missed), once there is a mate.
var _came_due: Array = []
var _timer: Timer
# The book as it was when it was last looked at for something to ask the user's leave for (its
# version), and when (milliseconds): it is looked at again when it has changed, or once a minute.
var _asked_about := -1
var _asked_at := 0


## What puts up notifications on Android: the little library in [code]native/phone_notify[/code],
## reached through Godot's [JavaClassWrapper]. Every call takes whole numbers and text only.
class AndroidBackend:
	extends RefCounted
	const LIBRARY := "com.friendlyuser.buddynotify.Notify"
	const PERMISSION := "android.permission.POST_NOTIFICATIONS"
	var _library: Variant = null

	## The library, or null where there is none: not Android, or an app built without Godot's
	## Gradle build (which is what takes the library in).
	static func find() -> AndroidBackend:
		if not OS.has_feature("android") or not Engine.has_singleton("AndroidRuntime"):
			return null
		var library: Variant = JavaClassWrapper.wrap(LIBRARY)
		if library == null or not bool(library.call("ready")):
			return null
		var found := AndroidBackend.new()
		found._library = library
		return found

	## True if Android would show a notification now.
	func allowed() -> bool:
		return bool(_library.call("allowed"))

	## Asks the user's leave to show notifications (Android's own question; nothing on Android 12
	## and before, which need none).
	func ask() -> void:
		OS.request_permission(PERMISSION)

	## Hands the phone one notification for [param when] ([method IcsReader.parts] of a time on
	## this phone's clock). Returns "" or what went wrong.
	func schedule(id: int, when: Dictionary, title: String, text: String, channel: String) -> String:
		return str(_library.call("schedule", id, int(when["year"]), int(when["month"]), int(when["day"]),
			int(when["hour"]), int(when["minute"]), int(when["second"]), title, text, channel))

	## Takes back everything handed over that has not been shown. Returns how many.
	func cancel_all() -> int:
		return int(_library.call("cancelAll"))

	## Takes down the notifications that are up.
	func clear_shown() -> void:
		_library.call("clearShown")


func _ready() -> void:
	if backend == null:
		backend = AndroidBackend.find()
	if backend == null:
		return
	_read()
	Log.info("Reminders can be shown as notifications while the app is out of sight")
	_timer = Timer.new()
	_timer.wait_time = 1.0
	_timer.timeout.connect(look)
	add_child(_timer)
	_timer.start()
	back()


## What to hand to the phone at [param now] (a time on this computer's clock): each reminder of
## [param book] that comes due after it and within [constant DAYS] days, earliest first, at most
## [param most]: the user's own timers and dates, the events of their calendars, and what was put
## off with "remind me again". Not what was answered. Each is {"id" (a number of its own, the
## same every time for the same reminder), "key" (see [method ReminderBook.occurrences]), "kind",
## "title", "due"}.
static func plan(book: ReminderBook, now: int, most: int = MOST) -> Array:
	var out: Array = []
	if book == null:
		return out
	var until := now + DAYS * IcsReader.DAY
	for key: String in book.snoozed.keys():
		var what: Dictionary = book.snoozed[key]["what"]
		var again := int(book.snoozed[key]["until"]) + book.clock_bias
		if again > now and again < until and book.wanted(what):
			out.append(_entry(key, str(what.get("kind", "")), str(what.get("title", "")), again))
	for one in book.occurrences(now - IcsReader.DAY, until, 2000):
		var due := int(one["due"])
		var key := str(one["key"])
		if due <= now or due >= until or book.handled.has(key) or book.snoozed.has(key):
			continue
		out.append(_entry(key, str(one["kind"]), str(one["title"]), due))
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return int(a["due"]) < int(b["due"]) if int(a["due"]) != int(b["due"]) else str(a["key"]) < str(b["key"]))
	if out.size() > most:
		out.resize(most)
	return out


static func _entry(key: String, kind: String, title: String, due: int) -> Dictionary:
	# (A number Android can keep: below 2^31, and the same for the same reminder every time.)
	return {"id": key.hash() & 0x3fffffff, "key": key, "kind": kind, "title": title, "due": due}


## The app is going out of sight: every reminder that comes due soon is handed to the phone
## ([method plan]), in place of what was handed over before. Nothing while reminders are switched
## off, or there is nothing to put them up with.
func gone() -> void:
	if backend == null:
		return
	backend.cancel_all()
	planned = []
	var keeper := app.remind if app != null else null
	if keeper != null and keeper.book != null and app.settings.reminders:
		var now := ReminderBook.now()
		var channel := Labels.text("notify.channel")
		for entry: Dictionary in plan(keeper.book, now):
			var title := str(entry["title"])
			if title == "":
				title = Labels.text("remind.prompt_timer")
			var problem := str(backend.schedule(int(entry["id"]), IcsReader.parts(int(entry["due"])), title,
				Labels.text("notify.text"), channel))
			if problem == "":
				planned.append(entry)
			else:
				Log.info("A reminder could not be handed to the phone: %s" % problem)
	Log.info("Reminders handed to the phone to show as notifications: %d" % planned.size())
	_write()


## The app is in front again (or has just started): what was handed to the phone is taken back,
## and the notifications that are up are taken down. What came due meanwhile is said by a mate:
## by [Reminders] as ever, and what it would not say, by [method _say_missed].
func back() -> void:
	if backend == null:
		return
	backend.cancel_all()
	backend.clear_shown()
	var now := ReminderBook.now()
	for entry: Variant in planned:
		if entry is Dictionary and int(entry.get("due", now + 1)) <= now:
			_came_due.append(entry)
	if not planned.is_empty():
		Log.info("Back in front: %d of the %d reminders handed to the phone came due meanwhile" % [_came_due.size(), planned.size()])
	planned = []
	_write()


## Once a second while there is something to do: says what came due while the app was out of
## sight, once there is a mate to say it; and asks the user's leave to show notifications the
## first time there is a reminder to notify of.
func look() -> void:
	if backend == null or app == null:
		return
	if not _came_due.is_empty():
		_say_missed()
	_ask_once()


# What came due while the app was out of sight and the book does not say now: said by the first
# mate in a plain note, one after the other. (Timers and dates only: a calendar is still being
# read as the app starts, so what the book has to say of its events is not known yet.)
func _say_missed() -> void:
	var keeper := app.remind
	if keeper == null or keeper.book == null or app.stages.is_empty() or not is_instance_valid(app.stages[0]):
		return
	if not app.settings.reminders:
		_came_due.clear()
		return
	keeper.tick()
	var said := {}
	for one in keeper.book.due(ReminderBook.now()):
		said[str(one["key"])] = true
	if not keeper.showing.is_empty():
		said[str(keeper.showing["key"])] = true
	var stage: MateStage = app.stages[0]
	for entry: Dictionary in _came_due:
		var kind := str(entry.get("kind", ""))
		if said.has(str(entry.get("key", ""))) or (kind != ReminderBook.KIND_TIMER and kind != ReminderBook.KIND_DATE):
			continue
		var title := str(entry.get("title", ""))
		var when := IcsReader.parts(int(entry.get("due", 0)))
		stage.announce_after(Labels.text("notify.missed"), "%s (%02d:%02d)" % [
			title if title != "" else Labels.text("remind.prompt_timer"), int(when["hour"]), int(when["minute"])])
		Log.info("A reminder that came due while the app was out of sight is said in a note (%s)" % kind)
	_came_due.clear()


# Asks the user's leave to show notifications, once ever, the first time there is a reminder to
# notify of. (Not as the app starts: a question out of nowhere is refused. Android 12 and before
# need no leave, and say so.)
func _ask_once() -> void:
	if asked or backend.allowed():
		return
	var keeper := app.remind
	if keeper == null or keeper.book == null or not app.settings.reminders:
		return
	var ticks := Time.get_ticks_msec()
	if keeper.book.version == _asked_about and ticks - _asked_at < 60000:
		return
	_asked_about = keeper.book.version
	_asked_at = ticks
	if plan(keeper.book, ReminderBook.now(), 1).is_empty():
		return
	asked = true
	_write()
	Log.info("Asking for leave to show notifications")
	backend.ask()


func _read() -> void:
	if file == "" or not FileAccess.file_exists(file):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	if parsed is Dictionary:
		asked = bool(parsed.get("asked", false))
		var kept: Variant = parsed.get("planned", [])
		if kept is Array:
			for entry: Variant in kept:
				if entry is Dictionary and entry.has("key") and entry.has("due"):
					planned.append(entry)


func _write() -> void:
	if file == "" or (app != null and not app.settings.persist):
		return
	var out := FileAccess.open(file, FileAccess.WRITE)
	if out != null:
		out.store_string(JSON.stringify({"asked": asked, "planned": planned}))
		out.close()
