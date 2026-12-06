class_name ReminderBook
extends RefCounted
## THE REMINDER BOOK: everything the user asked to be reminded of, and what is coming up.
##
## Two kinds of thing are in it:
## [br]- [b]the user's own reminders[/b] ([member reminders]): a [b]timer[/b] ("in 25 minutes",
##   or "every 45 minutes") or a [b]date[/b] ("on the 14th at 9:30", once or every day, weekday,
##   week, month or year);
## [br]- [b]calendars[/b] ([member calendars]) read from calendar files (.ics, see [IcsReader]):
##   a file the user picked, or a web address the calendar is fetched from again now and then.
##
## The book answers three questions: what happens between two times ([method occurrences], for
## the calendar and the list of what is coming up), what is due now ([method due], for
## [Reminders], which has a mate say so), and what the user did about it ([method done],
## [method snooze]).
##
## [b]Times[/b] are seconds on this computer's own clock, as [IcsReader] counts them
## ([method now]). Nothing here asks what time it is: every question is given "now", so the
## tests can ask about any moment. A date is kept as the clock shows it ("9:30 on the 14th"
## stays 9:30 when the clocks change). A timer, and "remind me again in 10 minutes", count time
## that really goes by, so they are kept in UTC, which never jumps: [member clock_bias] says how
## far this computer's clock is from it.
##
## [b]Saved[/b] in [code]user://reminders.json[/code] (whole or not at all, see [UserFiles]):
## the user's reminders, the list of calendars, the options, and what was answered. The
## calendars themselves are kept as the files they came as, in [code]user://calendars[/code],
## and read again at every start.
##
## [b]What is never rung.[/b] A calendar's events from before it was added (nobody wants a year
## of old meetings at once); anything already answered; a date more than an hour gone (or, for a
## longer event, over) by the time the app could say so. The one thing kept however late is a
## date the user set to happen once: that was asked for, and is said the next time the app can.

## Something in the book changed (and was saved).
signal changed

## Where the book is saved, and where the calendars' files are kept. (Tests point these elsewhere.)
static var file_path := "user://reminders.json"
static var calendars_folder := "user://calendars"

## The two kinds of reminder the user can make.
const KIND_TIMER := "timer"
const KIND_DATE := "date"
## How a date can repeat.
const REPEATS := ["none", "daily", "weekdays", "weekly", "monthly", "yearly"]
## Where a calendar came from.
const FROM_FILE := "file"
const FROM_WEB := "web"
## The choices offered for "how long before an event" and "remind me again in", in minutes.
const LEADS := [0, 5, 10, 15, 30, 60]
const SNOOZES := [5, 10, 15, 30, 60]
## The longest a choice of buddy or of what it does can be (see [member options]), in characters.
const MOST_CHOICE := 120
## The most reminders and calendars kept, and the longest name of one.
const MOST_REMINDERS := 200
const MOST_CALENDARS := 20
const MOST_TITLE := 120
## The longest timer, in minutes (a week).
const MOST_MINUTES := 7 * 24 * 60
## How long after it started a date is still worth saying, in seconds.
const LATE_SECONDS := 3600
## How long an answer is remembered for, in seconds (see [member handled]).
const REMEMBER_SECONDS := 45 * IcsReader.DAY
## A calendar file bigger than this is not read (in bytes).
const MOST_FILE_BYTES := 20 * 1024 * 1024

## The user's own reminders, in the order they were made. Each is
## {"id", "kind", "title", "on", "link", "colour" (its note's colour, see
## [method ReminderColours.is_choice]), "sound" (what its note plays, see [method Sounds.is_choice])} and, for a
## timer, {"minutes", "repeat" (true or false),
## "due" (when it next rings)}; for a date, {"at" (its first time), "repeat" (one of
## [constant REPEATS]), "made" (when it was made: a repeating date never rings for a time before
## that)}. A timer's "due" is in UTC (see [member clock_bias]).
var reminders: Array[Dictionary] = []
## The calendars: each {"id", "name", "from" ([constant FROM_FILE] or [constant FROM_WEB]),
## "source" (the file's path or the web address), "on", "colour" and "sound" (the colour of the
## notes for its events, and what they play, as for a reminder), "since" (when it was added: nothing due
## before that is rung), "read" (when its file was last read, in UTC), "stamp" (for a file: when
## the file it came from was last changed, as the system counts it)} and, not saved, what was
## read from its file: {"events", "zones", "settled", "unknown_repeats", "unknown_zones", "left_out"}.
var calendars: Array[Dictionary] = []
## "lead": how many minutes before an event of a calendar it is said; "all_day": the time of day
## (minutes after midnight) an all-day event is said; "snooze": how many minutes "remind me
## again" waits; "week_start": the first day of the week in the calendar (0 Sunday to 6 Saturday);
## "teller": the id of the buddy that says the reminders ("" for whichever buddy has nothing else
## on, see [Reminders]); "act": what it does to catch the eye ([constant MateBrain.ACT_HOP],
## [constant MateBrain.ACT_DANCE], or the id of one of its own dances or actions, see
## [method MateBrain.remind]).
var options := {"lead": 10, "all_day": 9 * 60, "snooze": 10, "week_start": 1, "teller": "", "act": MateBrain.ACT_HOP}
## What was answered with "done": the key of each (see [method occurrences]) -> when it was due.
var handled := {}
## What was put off with "remind me again": key -> {"until" (in UTC), "what" (the occurrence
## itself)}.
var snoozed := {}
## How far this computer's clock is from UTC, in seconds (east of it is more). [Reminders] keeps
## it up to date; a time in UTC is a time on this computer's clock less this.
var clock_bias := 0
## False for throwaway runs (tests, --fresh) that must not write over the saved book.
var persist := true
## Goes up by one at every change: [Reminders] looks again at what is due when it has moved.
var version := 0

var _next_id := 1
# The text of calendars in a book that is not saved (tests).
var _texts := {}


# ---- The clock ----------------------------------------------------------------------------------

## The time on this computer's clock now.
static func now() -> int:
	var d := Time.get_datetime_dict_from_system()
	return IcsReader.at(d["year"], d["month"], d["day"], d["hour"], d["minute"], d["second"])


## The time in UTC now.
static func utc_now() -> int:
	return int(Time.get_unix_time_from_system())


## How far this computer's clock is from UTC now, in seconds.
static func bias() -> int:
	return int(Time.get_time_zone_from_system().get("bias", 0)) * 60


# ---- Loading and saving -------------------------------------------------------------------------

## Reads the saved book and its calendars, or returns an empty book if there is none. A file
## that cannot be read is kept as [code]reminders.json.unreadable[/code] first. With
## [param read_calendars] false the calendars are listed but not read yet: [Reminders] reads
## them in the background ([method take_read]), a big one takes a moment.
static func load_from_disk(read_calendars: bool = true) -> ReminderBook:
	var book := ReminderBook.new()
	book.clock_bias = bias()
	if not FileAccess.file_exists(file_path):
		return book
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(file_path))
	if not data is Dictionary:
		var kept := UserFiles.keep_unreadable(file_path)
		Log.error("Could not read %s, starting with no reminders%s" % [file_path,
			" (what was in it is kept in %s)" % kept if kept != "" else ""])
		return book
	book.apply(data)
	if read_calendars:
		for calendar in book.calendars:
			book.take_read(calendar, IcsReader.read(book.calendar_text(calendar["id"])))
	return book


## Takes over a saved book ([method to_dict]). Anything missing or of the wrong kind is left out.
func apply(d: Dictionary) -> void:
	reminders = []
	calendars = []
	handled = {}
	snoozed = {}
	_next_id = maxi(1, _whole(d.get("next_id"), 1))
	if d.get("options") is Dictionary:
		set_options(d["options"])
	if d.get("reminders") is Array:
		for entry: Variant in d["reminders"]:
			var one: Variant = checked(entry)
			if one != null and reminders.size() < MOST_REMINDERS and find(one["id"]).is_empty():
				reminders.append(one)
	if d.get("calendars") is Array:
		for entry: Variant in d["calendars"]:
			if not entry is Dictionary or not entry.get("id") is String or not _is_id(entry["id"]):
				continue
			if calendars.size() >= MOST_CALENDARS or not find_calendar(entry["id"]).is_empty():
				continue
			calendars.append(_empty_calendar({"id": entry["id"], "name": _line(entry.get("name"), MOST_TITLE),
				"from": FROM_WEB if entry.get("from") == FROM_WEB else FROM_FILE,
				"source": _line(entry.get("source"), 2000), "on": not (entry.get("on") is bool and not entry["on"]),
				"since": _whole(entry.get("since"), 0), "read": _whole(entry.get("read"), 0),
				"stamp": _whole(entry.get("stamp"), 0), "colour": ReminderColours.checked(entry.get("colour")),
				"sound": Sounds.checked(entry.get("sound"))}))
	if d.get("handled") is Dictionary:
		for key: Variant in (d["handled"] as Dictionary).keys():
			if key is String and _is_number(d["handled"][key]):
				handled[key] = int(d["handled"][key])
	if d.get("snoozed") is Dictionary:
		for key: Variant in (d["snoozed"] as Dictionary).keys():
			var entry: Variant = d["snoozed"][key]
			if key is String and entry is Dictionary and _is_number(entry.get("until")) and entry.get("what") is Dictionary:
				var what: Variant = _checked_occurrence(entry["what"])
				if what != null and what["key"] == key:
					snoozed[key] = {"until": int(entry["until"]), "what": what}
	# (The ids already given out are never given again.)
	for reminder in reminders:
		_next_id = maxi(_next_id, str(reminder["id"]).substr(1).to_int() + 1)
	for calendar in calendars:
		_next_id = maxi(_next_id, str(calendar["id"]).substr(1).to_int() + 1)


## The book as it is saved.
func to_dict() -> Dictionary:
	var calendar_list: Array = []
	for calendar in calendars:
		calendar_list.append({"id": calendar["id"], "name": calendar["name"], "from": calendar["from"],
			"source": calendar["source"], "on": calendar["on"], "since": calendar["since"], "read": calendar["read"],
			"stamp": calendar["stamp"], "colour": calendar["colour"], "sound": calendar["sound"]})
	return {"version": 1, "next_id": _next_id, "options": options.duplicate(), "reminders": reminders.duplicate(true),
		"calendars": calendar_list, "handled": handled.duplicate(), "snoozed": snoozed.duplicate(true)}


## Writes the book to disk and tells everyone it changed. Returns "" or what went wrong.
func save() -> String:
	version += 1
	var problem := ""
	if persist:
		problem = UserFiles.write_text(file_path, JSON.stringify(to_dict(), "\t", false))
		if problem != "":
			Log.error(problem)
	changed.emit()
	return problem


## Changes the options given in [param wanted] (see [member options]); anything that is not one
## of the choices is left as it is. Call [method save] afterwards.
func set_options(wanted: Dictionary) -> void:
	if _is_number(wanted.get("lead")) and LEADS.has(int(wanted["lead"])):
		options["lead"] = int(wanted["lead"])
	if _is_number(wanted.get("snooze")) and SNOOZES.has(int(wanted["snooze"])):
		options["snooze"] = int(wanted["snooze"])
	if _is_number(wanted.get("all_day")) and int(wanted["all_day"]) >= 0 and int(wanted["all_day"]) < 24 * 60:
		options["all_day"] = int(wanted["all_day"])
	if _is_number(wanted.get("week_start")) and int(wanted["week_start"]) >= 0 and int(wanted["week_start"]) <= 6:
		options["week_start"] = int(wanted["week_start"])
	if _is_choice(wanted.get("teller")):
		options["teller"] = (wanted["teller"] as String).to_lower()
	if _is_choice(wanted.get("act")):
		options["act"] = wanted["act"] if wanted["act"] != "" else MateBrain.ACT_HOP


# True for what can be kept as the buddy that says the reminders, or as what it does: one line of
# text, no longer than [constant MOST_CHOICE] (a buddy's id, or the id of one of its moves).
static func _is_choice(value: Variant) -> bool:
	return value is String and (value as String).length() <= MOST_CHOICE and value == _line(value, MOST_CHOICE)


# ---- The user's own reminders -------------------------------------------------------------------

## A reminder as it is kept, made from [param entry] (from the file, or from the form the user
## filled in), or null if it cannot be one: it needs a kind, a name, and, for a timer, between 1
## and [constant MOST_MINUTES] minutes; for a date, a time.
static func checked(entry: Variant) -> Variant:
	if not entry is Dictionary:
		return null
	var title := _line(entry.get("title"), MOST_TITLE)
	if title == "" or not entry.get("id") is String or not _is_id(entry["id"]):
		return null
	var out := {"id": entry["id"], "kind": entry.get("kind"), "title": title, "on": not (entry.get("on") is bool and not entry["on"]),
		"link": IcsReader.web_link(_line(entry.get("link"), 2000)), "colour": ReminderColours.checked(entry.get("colour")),
		"sound": Sounds.checked(entry.get("sound"))}
	if out["kind"] == KIND_TIMER:
		if not _is_number(entry.get("minutes")) or not _is_number(entry.get("due")):
			return null
		var minutes := int(entry["minutes"])
		if minutes < 1 or minutes > MOST_MINUTES:
			return null
		out["minutes"] = minutes
		out["repeat"] = entry.get("repeat") == true
		out["due"] = int(entry["due"])
		return out
	if out["kind"] == KIND_DATE:
		if not _is_number(entry.get("at")):
			return null
		out["at"] = int(entry["at"])
		out["repeat"] = entry["repeat"] if REPEATS.has(entry.get("repeat")) else "none"
		out["made"] = _whole(entry.get("made"), int(entry["at"]))
		return out
	return null


## Adds a timer: [param title] is said [param minutes] from [param at_time] on, and, with
## [param repeat], every [param minutes] after it is answered. [param look] can give it a
## "colour" and a "sound" of its own (see [member reminders]). Returns {"problem", "id"}:
## "problem" is "" or one of "no_title", "bad_minutes", "too_many".
func add_timer(title: String, minutes: int, repeat: bool, at_time: int, link: String = "", look: Dictionary = {}) -> Dictionary:
	if _line(title, MOST_TITLE) == "":
		return {"problem": "no_title", "id": ""}
	if minutes < 1 or minutes > MOST_MINUTES:
		return {"problem": "bad_minutes", "id": ""}
	if reminders.size() >= MOST_REMINDERS:
		return {"problem": "too_many", "id": ""}
	var one: Dictionary = checked({"id": _take_id("r"), "kind": KIND_TIMER, "title": title, "minutes": minutes,
		"repeat": repeat, "due": at_time - clock_bias + minutes * 60, "link": link, "colour": look.get("colour"),
		"sound": look.get("sound")})
	reminders.append(one)
	save()
	return {"problem": "", "id": one["id"]}


## Adds a date: [param title] is said at [param when], and again as [param repeat] says (one of
## [constant REPEATS]). [param look] can give it a "colour" and a "sound" of its own. Returns
## {"problem", "id"}: "problem" is "" or one of "no_title", "in_the_past" (a date that happens
## once and is over already), "too_many".
func add_date(title: String, when: int, repeat: String, at_time: int, link: String = "", look: Dictionary = {}) -> Dictionary:
	if _line(title, MOST_TITLE) == "":
		return {"problem": "no_title", "id": ""}
	if not REPEATS.has(repeat):
		repeat = "none"
	if repeat == "none" and when <= at_time:
		return {"problem": "in_the_past", "id": ""}
	if reminders.size() >= MOST_REMINDERS:
		return {"problem": "too_many", "id": ""}
	var one: Dictionary = checked({"id": _take_id("r"), "kind": KIND_DATE, "title": title, "at": when, "repeat": repeat,
		"made": at_time, "link": link, "colour": look.get("colour"), "sound": look.get("sound")})
	reminders.append(one)
	save()
	return {"problem": "", "id": one["id"]}


## The reminder with this id, or an empty Dictionary.
func find(id: String) -> Dictionary:
	for reminder in reminders:
		if reminder["id"] == id:
			return reminder
	return {}


## Takes the reminder [param id] out of the book. Returns false if there is none.
func remove(id: String) -> bool:
	var reminder := find(id)
	if reminder.is_empty():
		return false
	reminders.erase(reminder)
	_forget(id)
	save()
	return true


## Switches the reminder [param id] on or off. A timer switched on starts counting from
## [param at_time]; a date switched on does not ring for what went by while it was off.
func set_on(id: String, on: bool, at_time: int) -> void:
	var reminder := find(id)
	if reminder.is_empty() or reminder["on"] == on:
		return
	reminder["on"] = on
	if on and reminder["kind"] == KIND_TIMER:
		reminder["due"] = at_time - clock_bias + int(reminder["minutes"]) * 60
	elif on:
		reminder["made"] = at_time
	if not on:
		_forget(id)
	save()


## Gives the reminder or the calendar [param id] another colour ([param colour], see
## [method ReminderColours.is_choice]: one of the eight, or "#" and six hex digits for a colour
## of the user's own) or another sound ([param sound], see [method Sounds.is_choice]); null
## leaves that one as it is. Returns false if there is no such
## reminder or calendar, or neither is something it can have (nothing is changed then).
func set_look(id: String, colour: Variant = null, sound: Variant = null) -> bool:
	var entry := find(id)
	if entry.is_empty():
		entry = find_calendar(id)
	if entry.is_empty():
		return false
	if (colour != null and not ReminderColours.is_choice(colour)) \
			or (sound != null and not Sounds.is_choice(sound)):
		return false
	var before := [entry["colour"], entry["sound"]]
	if colour != null:
		entry["colour"] = ReminderColours.checked(colour)
	if sound != null:
		entry["sound"] = sound
	if before != [entry["colour"], entry["sound"]]:
		save()
	return true


## The colour of the note for [param what] (one of [method occurrences]): its reminder's, or its
## calendar's ([constant ReminderColours.DEFAULT] once that has gone).
func colour_of(what: Dictionary) -> String:
	return ReminderColours.checked(_source_of(what).get("colour"))


## What the note for [param what] plays: its reminder's choice of sound, or its calendar's
## ([constant Sounds.USUAL] once that has gone).
func sound_of(what: Dictionary) -> String:
	return Sounds.checked(_source_of(what).get("sound"))


# The reminder or the calendar [param what] comes from, or an empty Dictionary.
func _source_of(what: Dictionary) -> Dictionary:
	var id := str(what.get("id", ""))
	var reminder := find(id)
	return reminder if not reminder.is_empty() else find_calendar(id)


# Forgets what was put off or answered for the reminder or calendar [param id].
func _forget(id: String) -> void:
	for key: String in snoozed.keys():
		if (snoozed[key]["what"] as Dictionary)["id"] == id:
			snoozed.erase(key)
	for key: String in handled.keys():
		if key.begins_with(id + "@"):
			handled.erase(key)


## The reminder [param reminder] of the kind "date", as an event [IcsReader] can work out the
## dates of.
static func as_event(reminder: Dictionary) -> Dictionary:
	var rule := {}
	var repeat: String = reminder["repeat"]
	if repeat != "none":
		rule = IcsReader.read_rule("FREQ=" + ("WEEKLY;BYDAY=MO,TU,WE,TH,FR" if repeat == "weekdays" else repeat.to_upper()))
	return {"uid": reminder["id"], "title": reminder["title"], "start": int(reminder["at"]), "seconds": 0, "zone": "",
		"all_day": false, "rule": rule, "skip": [], "extra": [], "link": reminder["link"], "place": "", "notes": ""}


# ---- Calendars ----------------------------------------------------------------------------------

## Adds a calendar from the text of a calendar file. [param name] is what to call it when the
## file does not say (the file's own name); [param from] and [param source] say where it came
## from, so it can be read again. Returns {"problem", "id", "events"}: "problem" is "" or one of
## "empty", "not_a_calendar", "no_events", "too_big", "too_many", "not_saved".
func add_calendar(text: String, name: String, from: String, source: String, at_time: int) -> Dictionary:
	if calendars.size() >= MOST_CALENDARS:
		return {"problem": "too_many", "id": "", "events": 0}
	var calendar := _empty_calendar({"id": _take_id("c"), "name": _line(name, MOST_TITLE),
		"from": FROM_WEB if from == FROM_WEB else FROM_FILE, "source": _line(source, 2000), "on": true,
		"since": at_time, "read": at_time - clock_bias, "stamp": 0, "colour": ReminderColours.DEFAULT,
		"sound": Sounds.USUAL})
	var problem := _take_text(calendar, text)
	if problem != "":
		return {"problem": problem, "id": "", "events": 0}
	calendars.append(calendar)
	save()
	return {"problem": "", "id": calendar["id"], "events": (calendar["events"] as Array).size()}


## Reads the calendar [param id] again from [param text] (its file as it is now). What was
## answered stays answered. Returns {"problem", "id", "events"} as [method add_calendar] does;
## with a problem, the calendar stays as it was.
func read_again(id: String, text: String, at_time: int) -> Dictionary:
	var calendar := find_calendar(id)
	if calendar.is_empty():
		return {"problem": "no_calendar", "id": id, "events": 0}
	var fresh := calendar.duplicate()
	var problem := _take_text(fresh, text)
	if problem != "":
		return {"problem": problem, "id": id, "events": (calendar["events"] as Array).size()}
	for key: String in fresh.keys():
		calendar[key] = fresh[key]
	calendar["read"] = at_time - clock_bias
	save()
	return {"problem": "", "id": id, "events": (calendar["events"] as Array).size()}


# Reads [param text] into [param calendar] and keeps the text as the calendar's file. Returns ""
# or the problem.
func _take_text(calendar: Dictionary, text: String) -> String:
	if text.length() > MOST_FILE_BYTES:
		return "too_big"
	var problem := take_read(calendar, IcsReader.read(text))
	if problem != "":
		return problem
	if (calendar["events"] as Array).is_empty():
		return "no_events"
	if persist:
		DirAccess.make_dir_recursive_absolute(calendars_folder)
		if UserFiles.write_text(calendar_file(calendar["id"]), text) != "":
			return "not_saved"
	else:
		_texts[calendar["id"]] = text
	return ""


## Where the calendar [param id] keeps its file.
static func calendar_file(id: String) -> String:
	return calendars_folder.path_join(id + ".ics")


## The text of the calendar [param id]'s file, or "" if it has none.
func calendar_text(id: String) -> String:
	if _texts.has(id):
		return _texts[id]
	var path := calendar_file(id)
	return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""


## Fills [param calendar] with [param read], what [method IcsReader.read] made of its file.
## Returns "" or the problem; with a problem the calendar has no events.
func take_read(calendar: Dictionary, read: Dictionary) -> String:
	if read["problem"] != "":
		calendar["events"] = []
		return read["problem"]
	for key: String in ["events", "zones", "unknown_repeats", "unknown_zones", "left_out"]:
		calendar[key] = read[key]
	calendar["own_name"] = read["name"]
	if read["name"] != "":
		calendar["name"] = _line(read["name"], MOST_TITLE)
	calendar["zone_name"] = read["zone_name"]
	settle(calendar, utc_now(), clock_bias)
	return ""


## Works out how the calendar's time zones stand to this computer's clock (see
## [method IcsReader.settle]), and when each of its events is last heard of. Called when a
## calendar is read; tests call it to stand in another time zone.
func settle(calendar: Dictionary, utc: int, clock_bias: int) -> void:
	calendar["settled"] = IcsReader.settle(calendar, utc, clock_bias)
	for event: Dictionary in calendar["events"]:
		var last := IcsReader.last_start(event)
		event["last"] = last if last == IcsReader.FOR_EVER else last + int(event["seconds"])
	version += 1


# A calendar with nothing read into it yet.
static func _empty_calendar(calendar: Dictionary) -> Dictionary:
	calendar["colour"] = ReminderColours.checked(calendar.get("colour"))
	calendar["sound"] = Sounds.checked(calendar.get("sound"))
	calendar["events"] = []
	calendar["zones"] = {}
	calendar["settled"] = {"local": {}, "home": [], "bias": 0}
	calendar["unknown_repeats"] = 0
	calendar["unknown_zones"] = []
	calendar["left_out"] = 0
	calendar["zone_name"] = ""
	calendar["own_name"] = ""
	return calendar


## The calendar with this id, or an empty Dictionary.
func find_calendar(id: String) -> Dictionary:
	for calendar in calendars:
		if calendar["id"] == id:
			return calendar
	return {}


## Takes the calendar [param id] out of the book, and deletes its file. Returns false if there
## is none.
func remove_calendar(id: String) -> bool:
	var calendar := find_calendar(id)
	if calendar.is_empty():
		return false
	calendars.erase(calendar)
	_forget(id)
	_texts.erase(id)
	if persist and FileAccess.file_exists(calendar_file(id)):
		DirAccess.remove_absolute(calendar_file(id))
	save()
	return true


## Switches the calendar [param id] on or off. Switched on again, it does not ring for what went
## by while it was off.
func set_calendar_on(id: String, on: bool, at_time: int) -> void:
	var calendar := find_calendar(id)
	if calendar.is_empty() or calendar["on"] == on:
		return
	calendar["on"] = on
	if on:
		calendar["since"] = at_time
	else:
		_forget(id)
	save()


# ---- What happens when --------------------------------------------------------------------------

## Everything that happens from [param from] up to (not including) [param to], earliest first:
## the dates and timers of the user's own reminders that are on, and the events of the calendars
## that are on. An event that began before [param from] and is still going on is there too. At
## most [param most] of them. Each is
## {"key" (its own name: the reminder's or calendar's id, "@", and for a calendar the event, then
## the start), "id" (the reminder or the calendar), "kind" ("timer", "date" or "event"), "title",
## "start", "end", "all_day", "due" (when it is to be said), "link", "place", "notes", "calendar"
## (the calendar's name, "" for the user's own), "repeats"}.
func occurrences(from: int, to: int, most: int = 500) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for reminder in reminders:
		if not reminder["on"]:
			continue
		if reminder["kind"] == KIND_TIMER:
			var rings := int(reminder["due"]) + clock_bias
			if rings >= from and rings < to:
				out.append(_timer_occurrence(reminder))
		else:
			var event := as_event(reminder)
			for start in IcsReader.starts(event, from, to, most):
				out.append(_date_occurrence(reminder, start))
	for calendar in calendars:
		if not calendar["on"]:
			continue
		for event: Dictionary in calendar["events"]:
			_add_event_occurrences(out, calendar, event, from, to, most)
	out.sort_custom(_earlier)
	if out.size() > most:
		out.resize(most)
	return out


# The occurrences of one event of a calendar that are going on at some time from [param from] up
# to [param to], added to [param out].
func _add_event_occurrences(out: Array[Dictionary], calendar: Dictionary, event: Dictionary, from: int, to: int, most: int) -> void:
	# (An event's own wall can be up to 26 hours from this computer's clock.)
	const SLACK := 26 * 3600
	var seconds := int(event["seconds"])
	var start := int(event["start"])
	if start - SLACK >= to or (int(event.get("last", IcsReader.FOR_EVER)) + SLACK < from):
		return
	var zones: Dictionary = calendar["zones"]
	var settled: Dictionary = calendar["settled"]
	var lead := 0 if event["all_day"] else int(options["lead"]) * 60
	for wall in IcsReader.starts(event, from - seconds - SLACK, to + SLACK, most):
		var local := IcsReader.local_time(wall, event["zone"], zones, settled)
		if local >= to or local + maxi(seconds, 1) <= from:
			continue
		out.append({"key": "%s@%s@%d" % [calendar["id"], event["uid"], wall], "id": calendar["id"], "kind": "event",
			"title": event["title"], "start": local, "end": local + seconds, "all_day": event["all_day"],
			"due": (local + int(options["all_day"]) * 60) if event["all_day"] else local - lead,
			"link": event["link"], "place": event["place"], "notes": event["notes"], "calendar": calendar["name"],
			"repeats": not (event["rule"] as Dictionary).is_empty()})


func _timer_occurrence(reminder: Dictionary) -> Dictionary:
	var due := int(reminder["due"]) + clock_bias
	return {"key": "%s@%d" % [reminder["id"], int(reminder["due"])], "id": reminder["id"], "kind": KIND_TIMER, "title": reminder["title"],
		"start": due, "end": due, "all_day": false, "due": due, "link": reminder["link"], "place": "", "notes": "",
		"calendar": "", "repeats": bool(reminder["repeat"])}


static func _date_occurrence(reminder: Dictionary, start: int) -> Dictionary:
	return {"key": "%s@%d" % [reminder["id"], start], "id": reminder["id"], "kind": KIND_DATE, "title": reminder["title"],
		"start": start, "end": start, "all_day": false, "due": start, "link": reminder["link"], "place": "", "notes": "",
		"calendar": "", "repeats": reminder["repeat"] != "none"}


static func _earlier(a: Dictionary, b: Dictionary) -> bool:
	if int(a["start"]) != int(b["start"]):
		return int(a["start"]) < int(b["start"])
	if a["title"] != b["title"]:
		return str(a["title"]).naturalnocasecmp_to(str(b["title"])) < 0
	return str(a["key"]) < str(b["key"])


## What is coming up from [param at_time] on, for [param days] days: what has not ended yet,
## earliest first, at most [param most].
func upcoming(at_time: int, days: int = 30, most: int = 50) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for one in occurrences(at_time, at_time + days * IcsReader.DAY, most + 50):
		# (Something with no length that is "now" has just gone; a timer shows until it rings.)
		if int(one["end"]) > at_time or int(one["start"]) >= at_time:
			out.append(one)
	if out.size() > most:
		out.resize(most)
	return out


## How many things happen on each day from the day [param first_day] to the day
## [param last_day] (day numbers, see [method IcsReader.day_number]): day -> how many. An event
## that lasts several days counts on each of them.
func counts_by_day(first_day: int, last_day: int) -> Dictionary:
	var counts := {}
	for one in occurrences(first_day * IcsReader.DAY, (last_day + 1) * IcsReader.DAY, 200000):
		var from := maxi(first_day, IcsReader.floor_div(int(one["start"]), IcsReader.DAY))
		var to := mini(last_day, IcsReader.floor_div(maxi(int(one["start"]), int(one["end"]) - 1), IcsReader.DAY))
		for day in range(from, to + 1):
			counts[day] = int(counts.get(day, 0)) + 1
	return counts


# ---- What is due --------------------------------------------------------------------------------

## What is to be said at [param at_time], the longest overdue first: see the top of this file for
## what is, and what is never.
func due(at_time: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var seen := {}
	var utc := at_time - clock_bias
	# What was put off comes back when its time is up, however long ago it began.
	for key: String in snoozed.keys():
		if int(snoozed[key]["until"]) <= utc and wanted(snoozed[key]["what"]):
			var again: Dictionary = (snoozed[key]["what"] as Dictionary).duplicate()
			again["due"] = int(snoozed[key]["until"]) + clock_bias
			out.append(again)
			seen[key] = true
	for reminder in reminders:
		if not reminder["on"]:
			continue
		if reminder["kind"] == KIND_TIMER:
			if int(reminder["due"]) <= utc:
				out.append(_timer_occurrence(reminder))
		elif reminder["repeat"] == "none":
			var one := _date_occurrence(reminder, int(reminder["at"]))
			if int(reminder["at"]) <= at_time and not snoozed.has(one["key"]) and not handled.has(one["key"]):
				out.append(one)
		else:
			for start in IcsReader.starts(as_event(reminder), maxi(at_time - LATE_SECONDS, int(reminder["made"]) + 1), at_time + 1, 50):
				var one := _date_occurrence(reminder, start)
				if not snoozed.has(one["key"]) and not handled.has(one["key"]):
					out.append(one)
	var window: Array[Dictionary] = []
	for calendar in calendars:
		if calendar["on"]:
			for event: Dictionary in calendar["events"]:
				_add_event_occurrences(window, calendar, event, at_time - 2 * IcsReader.DAY, at_time + int(options["lead"]) * 60 + 1, 200)
	for one in window:
		if int(one["due"]) > at_time or snoozed.has(one["key"]) or handled.has(one["key"]) or seen.has(one["key"]):
			continue
		if int(one["due"]) < int(find_calendar(one["id"])["since"]):
			continue
		# Still worth saying: within the hour, or while it is going on (the first day of an
		# all-day event).
		var until := int(one["start"]) + IcsReader.DAY if one["all_day"] else maxi(int(one["start"]) + LATE_SECONDS, int(one["end"]))
		if at_time < until:
			out.append(one)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return int(a["due"]) < int(b["due"]) if int(a["due"]) != int(b["due"]) else str(a["key"]) < str(b["key"]))
	return out


## When something next becomes due after [param at_time], looking [param seconds] ahead; -1 if
## nothing does. ([Reminders] need not look again before then.)
func next_due(at_time: int, seconds: int = 3600) -> int:
	var next := -1
	for key: String in snoozed.keys():
		var until := int(snoozed[key]["until"]) + clock_bias
		if until > at_time and (next < 0 or until < next):
			next = until
	for reminder in reminders:
		var rings := int(reminder.get("due", 0)) + clock_bias
		if reminder["on"] and reminder["kind"] == KIND_TIMER and rings > at_time and (next < 0 or rings < next):
			next = rings
	for one in occurrences(at_time - IcsReader.DAY, at_time + seconds + int(options["lead"]) * 60 + 1, 2000):
		var when := int(one["due"])
		if one["kind"] != KIND_TIMER and when > at_time and (next < 0 or when < next) and not handled.has(one["key"]) \
				and not snoozed.has(one["key"]):
			next = when
	return next if next >= 0 and next <= at_time + seconds else -1


## True while the reminder or calendar [param what] (one of [method occurrences]) came from is
## still in the book and switched on.
func wanted(what: Dictionary) -> bool:
	var reminder := find(what["id"])
	if not reminder.is_empty():
		return reminder["on"]
	var calendar := find_calendar(what["id"])
	return not calendar.is_empty() and calendar["on"]


## The user has seen [param what] (one of [method due]) and is done with it: it is not said
## again. A timer that repeats starts counting again from [param at_time]; a timer or a date that
## happens once is finished, and leaves the book.
func done(what: Dictionary, at_time: int) -> void:
	snoozed.erase(what["key"])
	var reminder := find(what["id"])
	if not reminder.is_empty() and reminder["kind"] == KIND_TIMER:
		if reminder["repeat"]:
			reminder["due"] = at_time - clock_bias + int(reminder["minutes"]) * 60
		else:
			reminders.erase(reminder)
	elif not reminder.is_empty() and reminder["repeat"] == "none":
		reminders.erase(reminder)
	else:
		handled[what["key"]] = int(what["due"])
	_prune(at_time)
	save()


## The user wants [param what] said again in [param minutes] minutes (the book's own "snooze"
## when left out).
func snooze(what: Dictionary, at_time: int, minutes: int = -1) -> void:
	var wait := (minutes if minutes > 0 else int(options["snooze"])) * 60
	var reminder := find(what["id"])
	if not reminder.is_empty() and reminder["kind"] == KIND_TIMER:
		reminder["due"] = at_time - clock_bias + wait
	else:
		snoozed[what["key"]] = {"until": at_time - clock_bias + wait, "what": what.duplicate()}
	save()


## Puts the book right for a new start at [param at_time] (the app has just started, or
## reminders were switched on again): a repeating timer whose time went by meanwhile starts
## counting afresh rather than ringing at once, and answers too old to matter are forgotten.
## Returns true if anything changed (it is then saved).
func wake(at_time: int) -> bool:
	var before := JSON.stringify(to_dict())
	for reminder in reminders:
		if reminder["kind"] == KIND_TIMER and reminder["repeat"] and int(reminder["due"]) <= at_time - clock_bias:
			reminder["due"] = at_time - clock_bias + int(reminder["minutes"]) * 60
	_prune(at_time)
	if JSON.stringify(to_dict()) == before:
		return false
	save()
	return true


# Forgets the answers that are too old to be asked about again.
func _prune(at_time: int) -> void:
	for key: String in handled.keys():
		if int(handled[key]) < at_time - REMEMBER_SECONDS:
			handled.erase(key)


# ---- Little helpers -----------------------------------------------------------------------------

func _take_id(letter: String) -> String:
	_next_id += 1
	return "%s%d" % [letter, _next_id - 1]


# An id as this book gives them out: a letter and a number.
static func _is_id(id: String) -> bool:
	return id.length() >= 2 and id.length() <= 12 and (id[0] == "r" or id[0] == "c") and id.substr(1).is_valid_int() \
			and not id.substr(1).begins_with("-") and not id.substr(1).begins_with("+")


static func _is_number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and absf(float(value)) < 1.0e15


static func _whole(value: Variant, otherwise: int) -> int:
	return int(value) if _is_number(value) else otherwise


# One line of text, at most [param most] characters, or "" for anything that is not text.
static func _line(value: Variant, most: int) -> String:
	if not value is String:
		return ""
	var text := (value as String).replace("\n", " ").replace("\r", " ").replace("\t", " ").strip_edges()
	return text.substr(0, most).strip_edges() if text.length() > most else text


# An occurrence read back from the file (see snoozed), or null if it is not whole.
static func _checked_occurrence(entry: Dictionary) -> Variant:
	var out := {}
	for key: String in ["key", "id", "kind", "title", "link", "place", "notes", "calendar"]:
		if not entry.get(key) is String:
			return null
		out[key] = entry[key]
	for key: String in ["start", "end", "due"]:
		if not _is_number(entry.get(key)):
			return null
		out[key] = int(entry[key])
	out["link"] = IcsReader.web_link(out["link"])
	out["all_day"] = entry.get("all_day") == true
	out["repeats"] = entry.get("repeats") == true
	return out
