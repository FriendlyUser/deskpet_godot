class_name ReminderText
## Puts dates, times and reminders into words, in the language the app is shown in: "Today
## 14:30", "Mon 14 December", "in 10 min". Used by the note a mate holds up ([ReminderPrompt]),
## the calendar ([RemindersView]) and a mate's menu.
##
## The names of the days and the months, and the calendar's weeks, come from the Calendar
## library (addons/calendar_library, by Peter Höglund): [method calendar] gives one whose names
## are the app's own labels, so they follow the language ([Labels]) like everything else.

# The label of each weekday, Sunday first (as the Calendar library and Godot count them).
const _DAYS := ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
const _MONTHS := ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
	"november", "december"]

static var _calendar: Calendar
static var _named_in := ""


## The Calendar library's calendar, with the days and months named in the app's language, and
## weeks that start on [param week_start] (0 for Sunday to 6 for Saturday).
static func calendar(week_start: int = 1) -> Calendar:
	if _calendar == null:
		_calendar = Calendar.new()
		_named_in = ""
	var language := Labels.language()
	if _named_in != language:
		_named_in = language
		var names := CalendarLocale.new()
		for i in range(7):
			names.set(_DAYS[i], Labels.text("remind.day_%d" % i))
			names.set("abbr_" + _DAYS[i], Labels.text("remind.day_%d" % i))
			names.set("short_" + _DAYS[i], Labels.text("remind.day_%d" % i).left(1))
		for i in range(12):
			names.set(_MONTHS[i], Labels.text("remind.month_%d" % (i + 1)))
			names.set("abbr_" + _MONTHS[i], Labels.text("remind.month_%d" % (i + 1)))
			names.set("short_" + _MONTHS[i], Labels.text("remind.month_%d" % (i + 1)).left(1))
		_calendar.calendar_locale = names
	_calendar.set_first_weekday(clampi(week_start, 0, 6) as Time.Weekday)
	return _calendar


# The calendar as it was last asked for: its weeks start on the day they did then (Monday, if it
# was never asked for).
static func _same_calendar() -> Calendar:
	return calendar(_calendar.first_weekday if _calendar != null else 1)


## Lets go of the calendar (when the app quits, or the tests are done with it).
static func forget() -> void:
	_calendar = null
	_named_in = ""


## The name of [param what] (one of [method ReminderBook.occurrences]) as it is shown: its own,
## or "(no name)" for an event of a calendar that came without one.
static func title(what: Dictionary) -> String:
	return str(what["title"]) if str(what["title"]) != "" else Labels.text("remind.no_title")


## A time of day: "09:05".
static func clock(time: int) -> String:
	var p := IcsReader.parts(time)
	return "%02d:%02d" % [p["hour"], p["minute"]]


## The day [param time] is on: "Today", "Tomorrow", "Yesterday", or its date ("Mon 14
## December", with the year when it is not this year's), seen from [param now].
static func day(time: int, now: int) -> String:
	var days := IcsReader.floor_div(time, IcsReader.DAY) - IcsReader.floor_div(now, IcsReader.DAY)
	if days == 0:
		return Labels.text("remind.today")
	if days == 1:
		return Labels.text("remind.tomorrow")
	if days == -1:
		return Labels.text("remind.yesterday")
	return date(time, IcsReader.parts(time)["year"] != IcsReader.parts(now)["year"])


## The date [param time] is on: "Mon 14 December", or with [param with_year] "Mon 14 December 2026".
static func date(time: int, with_year: bool = false) -> String:
	var p := IcsReader.parts(time)
	return _same_calendar().get_date_formatted(p["year"], p["month"], p["day"],
		Labels.text("remind.date_year" if with_year else "remind.date"))


## A month and its year: "December 2026".
static func month(year: int, month_number: int) -> String:
	return _same_calendar().get_date_formatted(year, month_number, 1, Labels.text("remind.month_year"))


# A day and a time of day: "Today 14:30".
static func _day_and_clock(time: int, now: int) -> String:
	return "%s %s" % [day(time, now), clock(time)]


## When [param what] (one of [method ReminderBook.occurrences]) happens, seen from [param now]:
## "Today 14:30 - 15:00", "Tomorrow, all day", "Mon 14 December 09:00".
static func when(what: Dictionary, now: int) -> String:
	var start := int(what["start"])
	var end := int(what["end"])
	if what["all_day"]:
		var last := end - 1 if end > start else start
		if IcsReader.floor_div(last, IcsReader.DAY) > IcsReader.floor_div(start, IcsReader.DAY):
			return Labels.text("remind.all_day_until", {"day": day(start, now), "last": day(last, now)})
		return Labels.text("remind.all_day", {"day": day(start, now)})
	if end <= start:
		return _day_and_clock(start, now)
	if IcsReader.floor_div(end, IcsReader.DAY) == IcsReader.floor_div(start, IcsReader.DAY):
		return "%s %s - %s" % [day(start, now), clock(start), clock(end)]
	return "%s %s - %s %s" % [day(start, now), clock(start), day(end, now), clock(end)]


## How far off [param time] is from [param now]: "now", "in 10 min", "in 2 h 5 min", "25 min
## ago". Empty when it is more than a day away either way (the date says it better).
static func how_soon(time: int, now: int) -> String:
	@warning_ignore("integer_division")
	var minutes := (absi(time - now) + 30) / 60
	if minutes == 0:
		return Labels.text("remind.now")
	if minutes >= 24 * 60:
		return ""
	@warning_ignore("integer_division")
	var length := Labels.text("remind.minutes", {"minutes": minutes}) if minutes < 60 else (
		Labels.text("remind.hours", {"hours": minutes / 60}) if minutes % 60 == 0
		else Labels.text("remind.hours_minutes", {"hours": minutes / 60, "minutes": minutes % 60}))
	return Labels.text("remind.in" if time > now else "remind.ago", {"length": length})


## How a date repeats, in words ("Every week"): [param repeat] is one of
## [constant ReminderBook.REPEATS].
static func repeat_name(repeat: String) -> String:
	return Labels.text("remind.repeat_%s" % (repeat if ReminderBook.REPEATS.has(repeat) else "none"))


## One line about a reminder of the user's own, for the list: "Every 45 min", "In 25 min, once",
## "Mon 14 December 09:30, every week".
static func summary(reminder: Dictionary, now: int, clock_bias: int) -> String:
	if reminder["kind"] == ReminderBook.KIND_TIMER:
		var rings := int(reminder["due"]) + clock_bias
		var length := Labels.text("remind.minutes", {"minutes": int(reminder["minutes"])})
		if reminder["repeat"]:
			return Labels.text("remind.summary_every", {"length": length, "next": _day_and_clock(rings, now)})
		return Labels.text("remind.summary_once", {"next": _day_and_clock(rings, now)})
	var at := int(reminder["at"])
	if reminder["repeat"] == "none":
		return _day_and_clock(at, now)
	return Labels.text("remind.summary_repeat", {"time": clock(at), "repeat": repeat_name(reminder["repeat"]),
		"from": date(at, IcsReader.parts(at)["year"] != IcsReader.parts(now)["year"])})
