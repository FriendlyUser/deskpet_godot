class_name IcsReader
## READS CALENDAR FILES (.ics, the iCalendar format every calendar app can save: RFC 5545) and
## works out when their events happen. [ReminderBook] keeps the calendars; this only reads.
##
## [b]Times.[/b] A time here is a whole number of seconds counted the way a clock on the wall
## shows it: 1970-01-01 00:00 is 0, and every day has 86400 of them ([method at] makes one,
## [method parts] takes one apart). Nothing is ever asked of the system's time zone, so a time
## means the same on every computer; whose wall it is, is said beside it (an event's "zone").
##
## [b]What is read from an event[/b] (a VEVENT): its name (SUMMARY), notes (DESCRIPTION), place
## (LOCATION), a link (URL, or the first web address in the place or the notes), when it starts
## and how long it lasts (DTSTART, DTEND or DURATION; a date alone is a whole day), how it
## repeats (RRULE, RDATE), the dates left out (EXDATE), and single dates that were moved
## (RECURRENCE-ID). Events marked as cancelled are left out. Alarms inside events are not read:
## the app has its own "how long before" ([member ReminderBook.options]).
##
## [b]Repeats.[/b] Every day, week, month or year, each so many (INTERVAL), a number of times
## (COUNT) or until a date (UNTIL), on given weekdays (BYDAY, also "the 2nd Tuesday" and "the
## last Friday"), days of the month (BYMONTHDAY, also counted from the end), months (BYMONTH) and
## places in the set (BYSETPOS). A rule that asks for more than that (by the hour, by week
## number, by day of the year) is not guessed at: the event is kept on its first date only, and
## counted in "unknown_repeats" so the user can be told.
##
## [b]Time zones.[/b] A time written with a zone (TZID) is worked out with the rules for that
## zone inside the file itself (its VTIMEZONE), a time ending in Z is UTC, and a time with
## neither is the time on this computer's clock. See [method settle] and [method local_time] for
## how an event's time becomes this computer's.

## The seconds in a day.
const DAY := 86400
## The weekdays as calendar files write them, Sunday first (as [enum Time.Weekday] counts them).
const WEEKDAYS := ["SU", "MO", "TU", "WE", "TH", "FR", "SA"]
## How a rule can repeat.
const FREQUENCIES := ["daily", "weekly", "monthly", "yearly"]
## The most events read from one file; the rest are counted in "left_out".
const MOST_EVENTS := 20000
## The most characters kept of an event's name, and of its notes and place.
const MOST_TITLE := 200
const MOST_NOTES := 600
## The most dates worked out for one question (see [method starts]).
const MOST_STARTS := 2000
# The most periods (days, weeks, months or years) one question looks through.
const _MOST_PERIODS := 60000
# Time zone names that mean UTC without any rules in the file.
const _UTC_NAMES := ["utc", "etc/utc", "gmt", "etc/gmt", "z", "zulu", "etc/zulu", "etc/universal", "universal"]
# The last year a time zone's rules are worked out for.
const _LAST_ZONE_YEAR := 2100
## "No end": what a rule's "until" is when it has none. (Not -1: times before 1970 are below zero.)
const NO_END := -(1 << 60)
## "For ever": what [method last_start] gives for an event that never stops.
const FOR_EVER := 1 << 60


# ---- Times --------------------------------------------------------------------------------------

## Whole division that rounds down for negative numbers too (-1 / 7 is -1, not 0).
static func floor_div(a: int, b: int) -> int:
	@warning_ignore("integer_division")
	return (a - posmod(a, b)) / b


## The number of the day [param y]-[param m]-[param d], counted from 1970-01-01 (day 0). Days
## before it are negative. (The usual calendar, carried back before it began: as [Time] does.)
static func day_number(y: int, m: int, d: int) -> int:
	if m <= 2:
		y -= 1
	var era := floor_div(y, 400)
	var year_of_era := y - era * 400
	@warning_ignore("integer_division")
	var day_of_year := (153 * (m + (-3 if m > 2 else 9)) + 2) / 5 + d - 1
	@warning_ignore("integer_division")
	var day_of_era := year_of_era * 365 + year_of_era / 4 - year_of_era / 100 + day_of_year
	return era * 146097 + day_of_era - 719468


## The date of day [param number] (see [method day_number]): x the year, y the month, z the day.
@warning_ignore("integer_division")
static func date_of_day(number: int) -> Vector3i:
	var z := number + 719468
	var era := floor_div(z, 146097)
	var day_of_era := z - era * 146097
	var year_of_era := (day_of_era - day_of_era / 1460 + day_of_era / 36524 - day_of_era / 146096) / 365
	var day_of_year := day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100)
	var shifted_month := (5 * day_of_year + 2) / 153
	var d := day_of_year - (153 * shifted_month + 2) / 5 + 1
	var m := shifted_month + (3 if shifted_month < 10 else -9)
	return Vector3i(year_of_era + era * 400 + (1 if m <= 2 else 0), m, d)


## The weekday of day [param number]: 0 for Sunday to 6 for Saturday.
static func weekday_of_day(number: int) -> int:
	return posmod(number + 4, 7)  # (1970-01-01 was a Thursday)


## How many days the month [param m] of the year [param y] has.
static func days_in_month(y: int, m: int) -> int:
	if m == 2:
		return 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28
	return 30 if m in [4, 6, 9, 11] else 31


## True if there is such a date and such a time of day.
static func is_real(y: int, m: int, d: int, hour: int = 0, minute: int = 0, second: int = 0) -> bool:
	return m >= 1 and m <= 12 and d >= 1 and d <= days_in_month(y, m) and y >= 1 and y <= 9999 \
			and hour >= 0 and hour <= 23 and minute >= 0 and minute <= 59 and second >= 0 and second <= 60


## The time of [param hour]:[param minute]:[param second] on [param y]-[param m]-[param d].
static func at(y: int, m: int, d: int, hour: int = 0, minute: int = 0, second: int = 0) -> int:
	return day_number(y, m, d) * DAY + hour * 3600 + minute * 60 + second


## Takes a time apart: {"year", "month", "day", "hour", "minute", "second", "weekday"} (weekday 0
## for Sunday to 6 for Saturday).
static func parts(time: int) -> Dictionary:
	var day := floor_div(time, DAY)
	var date := date_of_day(day)
	var rest := posmod(time, DAY)
	@warning_ignore("integer_division")
	return {"year": date.x, "month": date.y, "day": date.z, "hour": rest / 3600, "minute": (rest % 3600) / 60,
		"second": rest % 60, "weekday": weekday_of_day(day)}


## The time at the start of the day that [param time] is in.
static func day_start(time: int) -> int:
	return floor_div(time, DAY) * DAY


# ---- Reading a file -----------------------------------------------------------------------------

## Reads the text of a calendar file. Returns:
## [br]- "problem": "" or why nothing could be read ("empty", "not_a_calendar");
## [br]- "name": the calendar's own name, if it gives one;
## [br]- "zone_name": the time zone the calendar says it is kept in (X-WR-TIMEZONE), or "";
## [br]- "events": every event, in the order of the file (see [method _event] for what one holds);
## [br]- "zones": the time zones the file gives rules for, name -> a table for
##   [method offset_at_utc] and [method offset_at_wall];
## [br]- "unknown_repeats": how many events repeat in a way that is not understood (they are kept
##   on their first date); "unknown_zones": the zone names used that the file gives no rules for
##   (their times are taken as this computer's); "left_out": events that could not be read at all
##   (no start, or more than [constant MOST_EVENTS]).
static func read(text: String) -> Dictionary:
	var out := {"problem": "", "name": "", "zone_name": "", "events": [], "zones": {}, "unknown_repeats": 0,
		"unknown_zones": [], "left_out": 0}
	if text.strip_edges() == "":
		out["problem"] = "empty"
		return out
	var lines := unfold(text)
	var inside: Array[String] = []  # the parts we are inside, outermost first
	var found_calendar := false
	var raw_events: Array = []
	var raw_zones := {}  # name -> Array of the standard and daylight parts
	var event := {}
	var zone_name := ""
	var zone_parts: Array = []
	var zone_part := {}
	for line in lines:
		var prop := split_line(line)
		if prop.is_empty():
			continue
		var name: String = prop["name"]
		var value: String = prop["value"]
		if name == "BEGIN":
			var what := value.strip_edges().to_upper()
			inside.append(what)
			if what == "VCALENDAR":
				found_calendar = true
			elif what == "VEVENT" and inside.size() == 2:
				event = {"lines": []}
			elif what == "VTIMEZONE" and inside.size() == 2:
				zone_name = ""
				zone_parts = []
			elif (what == "STANDARD" or what == "DAYLIGHT") and inside.size() == 3 and inside[1] == "VTIMEZONE":
				zone_part = {"lines": []}
			continue
		if name == "END":
			var what := value.strip_edges().to_upper()
			# (A file that closes what it never opened is read as far as it makes sense.)
			if inside.is_empty() or inside[inside.size() - 1] != what:
				continue
			if what == "VEVENT" and inside.size() == 2:
				raw_events.append(event)
				event = {}
			elif what == "VTIMEZONE" and inside.size() == 2:
				if zone_name != "":
					raw_zones[zone_name] = zone_parts
			elif (what == "STANDARD" or what == "DAYLIGHT") and inside.size() == 3 and inside[1] == "VTIMEZONE":
				zone_parts.append(zone_part)
				zone_part = {}
			inside.pop_back()
			continue
		if inside.size() == 1 and inside[0] == "VCALENDAR":
			if name == "X-WR-CALNAME" and out["name"] == "":
				out["name"] = clean_text(value, MOST_TITLE)
			elif name == "X-WR-TIMEZONE" and out["zone_name"] == "":
				out["zone_name"] = value.strip_edges()
		elif inside.size() == 2 and inside[1] == "VEVENT":
			(event["lines"] as Array).append(prop)
		elif inside.size() == 2 and inside[1] == "VTIMEZONE":
			if name == "TZID":
				zone_name = value.strip_edges()
		elif inside.size() == 3 and inside[1] == "VTIMEZONE" and (inside[2] == "STANDARD" or inside[2] == "DAYLIGHT"):
			(zone_part["lines"] as Array).append(prop)
	if not found_calendar:
		out["problem"] = "not_a_calendar"
		return out
	for zone: String in raw_zones.keys():
		var table := _zone_table(raw_zones[zone])
		if not table.is_empty():
			(out["zones"] as Dictionary)[zone] = table
	var events: Array = []
	var moved := {}  # an event's uid -> the starts of its dates that another entry takes the place of
	for raw: Dictionary in raw_events:
		var made := _event(raw["lines"], out)
		if made.is_empty():
			continue
		if made.has("moved_from"):
			if not moved.has(made["uid"]):
				moved[made["uid"]] = []
			(moved[made["uid"]] as Array).append(made["moved_from"])
			made.erase("moved_from")
			made["rule"] = {}  # (one date of the others, never a row of its own)
			made["extra"] = []
		if made.get("cancelled", false):
			continue
		made.erase("cancelled")
		if events.size() >= MOST_EVENTS:
			out["left_out"] = int(out["left_out"]) + 1
			continue
		events.append(made)
	for made: Dictionary in events:
		if moved.has(made["uid"]) and not (made["rule"] as Dictionary).is_empty():
			for start: int in moved[made["uid"]]:
				if not (made["skip"] as Array).has(start):
					(made["skip"] as Array).append(start)
	out["events"] = events
	return out


## The lines of a calendar file, with the long ones that were folded over several lines put back
## together (a line that starts with a space or a tab goes on from the one before).
static func unfold(text: String) -> PackedStringArray:
	var out := PackedStringArray()
	for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
		if raw.begins_with(" ") or raw.begins_with("\t"):
			if not out.is_empty():
				out[out.size() - 1] += raw.substr(1)
		elif raw != "":
			out.append(raw)
	return out


## Takes one line apart: {"name" (in capitals), "params" (name in capitals -> value), "value"}.
## Empty for a line that is not "NAME;PARAM=...:value". A colon or a semicolon inside double
## quotes is part of a parameter, not the end of it.
static func split_line(line: String) -> Dictionary:
	var quoted := false
	var colon := -1
	var cuts: Array[int] = []  # where the semicolons are, before the colon
	for i in range(line.length()):
		var c := line[i]
		if c == "\"":
			quoted = not quoted
		elif c == ":" and not quoted:
			colon = i
			break
		elif c == ";" and not quoted:
			cuts.append(i)
	if colon <= 0:
		return {}
	cuts.append(colon)
	var name := line.substr(0, cuts[0]).strip_edges().to_upper()
	if name == "":
		return {}
	var params := {}
	for i in range(cuts.size() - 1):
		var param := line.substr(cuts[i] + 1, cuts[i + 1] - cuts[i] - 1)
		var equals := param.find("=")
		if equals > 0:
			params[param.substr(0, equals).strip_edges().to_upper()] = param.substr(equals + 1).strip_edges().trim_prefix("\"").trim_suffix("\"")
	return {"name": name, "params": params, "value": line.substr(colon + 1)}


## A text value as it was typed: "\n" is a new line, and "\," "\;" and "\\" are the character
## alone. Cut to [param most] characters, without the spaces around it.
static func clean_text(value: String, most: int) -> String:
	var out := ""
	var i := 0
	while i < value.length():
		var c := value[i]
		if c == "\\" and i + 1 < value.length():
			var next := value[i + 1]
			out += "\n" if (next == "n" or next == "N") else next
			i += 2
			continue
		out += c
		i += 1
	out = out.strip_edges()
	return out.substr(0, most).strip_edges() if out.length() > most else out


## The first web address (http or https) in [param text], or "". Anything else an event could
## name (a file, a program) is never taken for a link: opening one must be safe.
static func web_link(text: String) -> String:
	var lower := text.to_lower()
	var best := -1
	for scheme: String in ["https://", "http://"]:
		var found := lower.find(scheme)
		if found >= 0 and (best < 0 or found < best):
			best = found
	if best < 0:
		return ""
	var end := best
	while end < text.length() and not text[end] in [" ", "\t", "\n", "\r", "<", ">", "\"", "'", "\\", "|", "`", "^", "{", "}"] \
			and text.unicode_at(end) > 32:
		end += 1
	var link := text.substr(best, end - best)
	while link != "" and link[link.length() - 1] in [".", ",", ";", ":", ")", "]", "!", "?"]:
		link = link.substr(0, link.length() - 1)
	var rest := link.substr(link.find("://") + 3)
	return link if rest != "" and not rest.begins_with("/") and link.length() <= 2000 else ""


## Reads a date or a date with a time, as calendar files write them: "20270315" (a whole day),
## "20270315T093000" or "20270315T093000Z" (UTC). Returns {"time", "date" (true for a whole
## day), "utc"}, or an empty Dictionary if it is not one.
static func read_time(value: String) -> Dictionary:
	var text := value.strip_edges().to_upper()
	var utc := text.ends_with("Z")
	if utc:
		text = text.substr(0, text.length() - 1)
	if text.length() != 8 and text.length() != 15:
		return {}
	if not text.substr(0, 8).is_valid_int() or text.substr(0, 8).contains("-") or text.substr(0, 8).contains("+"):
		return {}
	var y := text.substr(0, 4).to_int()
	var m := text.substr(4, 2).to_int()
	var d := text.substr(6, 2).to_int()
	if text.length() == 8:
		return {"time": at(y, m, d), "date": true, "utc": false} if is_real(y, m, d) and not utc else {}
	var clock := text.substr(9, 6)
	if text[8] != "T" or not clock.is_valid_int() or clock.contains("-") or clock.contains("+"):
		return {}
	var hour := clock.substr(0, 2).to_int()
	var minute := clock.substr(2, 2).to_int()
	var second := clock.substr(4, 2).to_int()
	if not is_real(y, m, d, hour, minute, second):
		return {}
	return {"time": at(y, m, d, hour, minute, mini(second, 59)), "date": false, "utc": utc}


## Reads a length of time ("PT1H30M", "P2D", "P1W", "-PT15M") in seconds, or null if it is not one.
static func read_duration(value: String) -> Variant:
	var text := value.strip_edges().to_upper()
	var sign := 1
	if text.begins_with("-"):
		sign = -1
		text = text.substr(1)
	elif text.begins_with("+"):
		text = text.substr(1)
	if not text.begins_with("P") or text.length() < 3:
		return null
	var total := 0
	var digits := ""
	var in_time := false
	var any := false
	for i in range(1, text.length()):
		var c := text[i]
		if c == "T":
			if in_time or digits != "":
				return null
			in_time = true
		elif c >= "0" and c <= "9":
			digits += c
		else:
			if digits == "" or digits.length() > 7:
				return null
			var n := digits.to_int()
			digits = ""
			any = true
			if c == "W" and not in_time:
				total += n * 7 * DAY
			elif c == "D" and not in_time:
				total += n * DAY
			elif c == "H" and in_time:
				total += n * 3600
			elif c == "M" and in_time:
				total += n * 60
			elif c == "S" and in_time:
				total += n
			else:
				return null
	return sign * total if any and digits == "" else null


## Reads an offset from UTC ("+0100", "-0800", "+053000") in seconds, or null if it is not one.
static func read_offset(value: String) -> Variant:
	var text := value.strip_edges()
	if text.length() != 5 and text.length() != 7:
		return null
	if text[0] != "+" and text[0] != "-":
		return null
	var digits := text.substr(1)
	if not digits.is_valid_int() or digits.contains("-") or digits.contains("+"):
		return null
	var seconds := digits.substr(0, 2).to_int() * 3600 + digits.substr(2, 2).to_int() * 60
	if digits.length() == 6:
		seconds += digits.substr(4, 2).to_int()
	return seconds if text[0] == "+" else -seconds


## Reads how something repeats (an RRULE's value, such as "FREQ=WEEKLY;BYDAY=MO,WE;COUNT=10").
## Returns {"freq" (one of [constant FREQUENCIES]), "interval", "count" (0 = no end), "until" (a
## time, or [constant NO_END]), "until_utc" (true while "until" is still a UTC time: see
## [method read]), "days" ([place, weekday] pairs: place 0 for every such weekday, 2 for the
## second, -1 for the last), "month_days", "months", "places" (BYSETPOS), "week_start", "known"}.
## "known" is false for a rule the app cannot follow.
static func read_rule(value: String) -> Dictionary:
	var rule := {"freq": "", "interval": 1, "count": 0, "until": NO_END, "until_utc": false, "days": [], "month_days": [],
		"months": [], "places": [], "week_start": 1, "known": true}
	for part in value.strip_edges().split(";", false):
		var equals := part.find("=")
		if equals <= 0:
			continue
		var key := part.substr(0, equals).strip_edges().to_upper()
		var text := part.substr(equals + 1).strip_edges().to_upper()
		match key:
			"FREQ":
				rule["freq"] = text.to_lower() if FREQUENCIES.has(text.to_lower()) else ""
			"INTERVAL":
				rule["interval"] = mini(text.to_int(), 100000) if text.is_valid_int() and text.to_int() >= 1 else 0
			"COUNT":
				rule["count"] = clampi(text.to_int(), 1, 1000000) if text.is_valid_int() else -1
			"UNTIL":
				var until := read_time(text)
				if until.is_empty():
					rule["known"] = false
				else:
					# (A date alone: up to the end of that day.)
					rule["until"] = int(until["time"]) + (DAY - 1 if until["date"] else 0)
					rule["until_utc"] = bool(until["utc"])
			"BYDAY":
				for word in text.split(",", false):
					var day := WEEKDAYS.find(word.right(2))
					var place := word.substr(0, word.length() - 2)
					if day < 0 or (place != "" and not place.is_valid_int()) or absi(place.to_int()) > 53:
						rule["known"] = false
					else:
						(rule["days"] as Array).append([place.to_int(), day])
			"BYMONTHDAY":
				for word in text.split(",", false):
					if word.is_valid_int() and word.to_int() != 0 and absi(word.to_int()) <= 31:
						(rule["month_days"] as Array).append(word.to_int())
					else:
						rule["known"] = false
			"BYMONTH":
				for word in text.split(",", false):
					if word.is_valid_int() and word.to_int() >= 1 and word.to_int() <= 12:
						(rule["months"] as Array).append(word.to_int())
					else:
						rule["known"] = false
			"BYSETPOS":
				for word in text.split(",", false):
					if word.is_valid_int() and word.to_int() != 0 and absi(word.to_int()) <= 366:
						(rule["places"] as Array).append(word.to_int())
					else:
						rule["known"] = false
			"WKST":
				if WEEKDAYS.has(text):
					rule["week_start"] = WEEKDAYS.find(text)
				else:
					rule["known"] = false
			_:
				# (By the hour, by the week's number, by the day of the year...: not followed.)
				rule["known"] = false
	if rule["freq"] == "" or int(rule["interval"]) < 1 or int(rule["count"]) < 0:
		rule["known"] = false
	# "The 2nd Tuesday" only means something in a month or a year.
	if rule["freq"] in ["daily", "weekly"]:
		for day: Array in rule["days"]:
			if int(day[0]) != 0:
				rule["known"] = false
	if rule["freq"] == "weekly" and not (rule["month_days"] as Array).is_empty():
		rule["known"] = false
	return rule


# One event, from the lines between its BEGIN and END. Returns an empty Dictionary for one that
# cannot be used (counted in "left_out"), or:
# {"uid", "title", "notes", "place", "link", "all_day", "start", "seconds" (how long it lasts),
# "zone" ("" for this computer's clock, "utc", or the name of a time zone), "rule" (see
# read_rule; empty for an event that happens once), "skip" (starts left out), "extra" (starts
# added)}, and, for the reader alone, "cancelled" and "moved_from".
static func _event(lines: Array, report: Dictionary) -> Dictionary:
	var uid := ""
	var title := ""
	var notes := ""
	var place := ""
	var link := ""
	var start := {}
	var start_zone := ""
	var end := {}
	var end_zone := ""
	var length: Variant = null
	var rule := {}
	var skip: Array = []
	var extra: Array = []
	var cancelled := false
	var moved_from := {}
	for prop: Dictionary in lines:
		var value: String = prop["value"]
		var params: Dictionary = prop["params"]
		match prop["name"]:
			"UID":
				uid = value.strip_edges().substr(0, 300)
			"SUMMARY":
				title = clean_text(value, MOST_TITLE).replace("\n", " ")
			"DESCRIPTION":
				notes = clean_text(value, MOST_NOTES)
			"LOCATION":
				place = clean_text(value, MOST_NOTES).replace("\n", " ")
			"URL":
				link = web_link(value.strip_edges())
			"STATUS":
				cancelled = value.strip_edges().to_upper() == "CANCELLED"
			"DTSTART":
				start = read_time(value)
				start_zone = _zone_of(start, params, report)
			"DTEND":
				end = read_time(value)
				end_zone = _zone_of(end, params, report)
			"DURATION":
				length = read_duration(value)
			"RRULE":
				if rule.is_empty():
					rule = read_rule(value)
			"EXDATE", "RDATE":
				if str(params.get("VALUE", "")).to_upper() == "PERIOD":
					continue
				for word in value.split(",", false):
					var one := read_time(word)
					if not one.is_empty():
						(skip if prop["name"] == "EXDATE" else extra).append([one, _zone_of(one, params, report)])
			"RECURRENCE-ID":
				moved_from = read_time(value)
				if not moved_from.is_empty():
					moved_from["zone"] = _zone_of(moved_from, params, report)
	if start.is_empty():
		report["left_out"] = int(report["left_out"]) + 1
		return {}
	var all_day: bool = start["date"]
	var seconds := 0
	if not end.is_empty() and bool(end["date"]) == all_day:
		# (An end written in another zone than the start is brought to the start's first.)
		seconds = _same_wall(int(end["time"]), end_zone, start_zone, report["zones"]) - int(start["time"])
	elif length != null:
		seconds = int(length)
	elif all_day:
		seconds = DAY
	if seconds < 0:
		seconds = 0
	if all_day:
		# Whole days: at least one, and a whole number of them.
		seconds = maxi(DAY, floor_div(seconds + DAY - 1, DAY) * DAY)
	if not rule.is_empty():
		if not rule["known"]:
			report["unknown_repeats"] = int(report["unknown_repeats"]) + 1
			rule = {}
		elif rule["until_utc"]:
			# "Until" is written in UTC: brought to the wall the event's own times are on.
			rule["until"] = _same_wall(int(rule["until"]), "utc", start_zone, report["zones"])
			rule["until_utc"] = false
	var out := {"uid": uid if uid != "" else "no-uid-%d-%s" % [int(start["time"]), title.sha256_text().substr(0, 12)],
		"title": title, "notes": notes, "place": place,
		"link": link if link != "" else web_link(place) if web_link(place) != "" else web_link(notes),
		"all_day": all_day, "start": int(start["time"]), "seconds": seconds, "zone": start_zone, "rule": rule,
		"skip": [], "extra": [], "cancelled": cancelled}
	for pair: Array in skip:
		(out["skip"] as Array).append(_listed_start(pair, out, report["zones"]))
	for pair: Array in extra:
		(out["extra"] as Array).append(_listed_start(pair, out, report["zones"]))
	if not moved_from.is_empty():
		out["moved_from"] = _listed_start([moved_from, moved_from["zone"]], out, report["zones"])
	return out


# The zone a time just read is in: "" (this computer's clock; always so for a whole day), "utc",
# or the name of a zone the file has rules for. A zone it has none for counts as this computer's,
# and is noted in the report.
static func _zone_of(time: Dictionary, params: Dictionary, report: Dictionary) -> String:
	if time.is_empty() or time["date"]:
		return ""
	if time["utc"]:
		return "utc"
	var zone := str(params.get("TZID", "")).strip_edges()
	if zone == "":
		return ""
	if _UTC_NAMES.has(zone.to_lower()):
		return "utc"
	if (report["zones"] as Dictionary).has(zone):
		return zone
	if not (report["unknown_zones"] as Array).has(zone):
		(report["unknown_zones"] as Array).append(zone)
	return ""


# A start from a list (a date left out, added or moved), as a time on the event's own wall. A
# date alone stands for the event's own time of day on that date.
static func _listed_start(pair: Array, event: Dictionary, zones: Dictionary) -> int:
	var time: Dictionary = pair[0]
	if time["date"] and not event["all_day"]:
		return int(time["time"]) + posmod(int(event["start"]), DAY)
	return _same_wall(int(time["time"]), pair[1], event["zone"], zones)


# The time [param time], written on the wall of [param from], as the wall of [param to] shows it.
# ("" is this computer's clock, which only this computer knows: left as it is.)
static func _same_wall(time: int, from: String, to: String, zones: Dictionary) -> int:
	if from == to or from == "" or to == "":
		return time
	var utc := time if from == "utc" else time - offset_at_wall(zones.get(from, []), time)
	return utc if to == "utc" else utc + offset_at_utc(zones.get(to, []), utc)


# ---- When an event happens ----------------------------------------------------------------------

## The starts of [param event] from [param from] up to (not including) [param to], earliest
## first, on the event's own wall (see [method local_time]). At most [param most] of them.
static func starts(event: Dictionary, from: int, to: int, most: int = MOST_STARTS) -> Array[int]:
	var out: Array[int] = []
	var start := int(event["start"])
	var rule: Dictionary = event.get("rule", {})
	var skip: Array = event.get("skip", [])
	if rule.is_empty():
		if start >= from and start < to and not skip.has(start):
			out.append(start)
	else:
		for time in _rule_starts(start, rule, from, to, most + skip.size()):
			if not skip.has(time):
				out.append(time)
	var added := false
	for time: int in event.get("extra", []):
		if time >= from and time < to and not skip.has(time) and not out.has(time):
			out.append(time)
			added = true
	if added:
		out.sort()
	if out.size() > most:
		out.resize(most)
	return out


## The last time [param event] starts ("the end of the row"), or [constant FOR_EVER] for one that
## goes on for ever.
static func last_start(event: Dictionary) -> int:
	var rule: Dictionary = event.get("rule", {})
	var last := int(event["start"])
	for time: int in event.get("extra", []):
		last = maxi(last, time)
	if rule.is_empty():
		return last
	if int(rule["count"]) == 0 and int(rule["until"]) == NO_END:
		return FOR_EVER
	if int(rule["until"]) != NO_END:
		return maxi(last, int(rule["until"]))
	# (Counted: a rule asked for more periods than are ever looked through goes on, as far as
	# anyone will see.)
	var all := _rule_starts(int(event["start"]), rule, int(event["start"]), at(9999, 1, 1), 1000000, true)
	return maxi(last, all[0]) if not all.is_empty() else last


# The starts a rule gives, from [param from] up to [param to]. With [param only_last], only the
# very last one is returned (for a rule that ends after a number of times).
static func _rule_starts(start: int, rule: Dictionary, from: int, to: int, most: int, only_last: bool = false) -> Array[int]:
	var out: Array[int] = []
	var time_of_day := posmod(start, DAY)
	var first_day := floor_div(start, DAY)
	var interval := maxi(1, int(rule["interval"]))
	var count := int(rule["count"])
	var until := int(rule["until"])
	var made := 0
	var last := NO_END
	var period := 0
	if count == 0:
		# Not counted from the beginning: start looking just before the first period wanted.
		period = maxi(0, _period_of(rule, first_day, interval, floor_div(from, DAY)) - 1)
	for _guard in range(_MOST_PERIODS):
		if _period_first_day(rule, first_day, interval, period) * DAY >= to:
			break
		var days := _period_days(rule, first_day, interval, period)
		if period == 0 and not days.has(first_day):
			# The first date always counts, even when the rule itself would not land on it.
			days.append(first_day)
			days.sort()
		for day in days:
			var time := day * DAY + time_of_day
			if time < start:
				continue
			if (until != NO_END and time > until) or (count > 0 and made >= count):
				return _only(last) if only_last else out
			made += 1
			last = time
			if time >= to:
				return _only(last) if only_last else out
			if time >= from and not only_last:
				out.append(time)
				if out.size() >= most:
					return out
		period += 1
	return _only(last) if only_last else out


# A list of the one time [param time], or of nothing if it is not a time.
static func _only(time: int) -> Array[int]:
	var out: Array[int] = []
	if time != NO_END:
		out.append(time)
	return out


# Which period (counted from the one the first date is in) the day [param day] falls in or after.
static func _period_of(rule: Dictionary, first_day: int, interval: int, day: int) -> int:
	match rule["freq"]:
		"daily":
			return floor_div(day - first_day, interval)
		"weekly":
			return floor_div(day - _week_start(rule, first_day), 7 * interval)
		"monthly":
			var a := date_of_day(first_day)
			var b := date_of_day(day)
			return floor_div((b.x * 12 + b.y) - (a.x * 12 + a.y), interval)
	return floor_div(date_of_day(day).x - date_of_day(first_day).x, interval)


# The first day of the week the day [param day] is in, as the rule counts weeks.
static func _week_start(rule: Dictionary, day: int) -> int:
	return day - posmod(weekday_of_day(day) - int(rule["week_start"]), 7)


# The first day of period [param period].
static func _period_first_day(rule: Dictionary, first_day: int, interval: int, period: int) -> int:
	match rule["freq"]:
		"daily":
			return first_day + period * interval
		"weekly":
			return _week_start(rule, first_day) + period * interval * 7
		"monthly":
			var first := date_of_day(first_day)
			var month := first.x * 12 + (first.y - 1) + period * interval
			return day_number(floor_div(month, 12), posmod(month, 12) + 1, 1)
	return day_number(mini(date_of_day(first_day).x + period * interval, 9999), 1, 1)


# The days the rule lands on in period [param period], earliest first.
static func _period_days(rule: Dictionary, first_day: int, interval: int, period: int) -> Array[int]:
	var days: Array[int] = []
	var first := date_of_day(first_day)
	var rule_days: Array = rule["days"]
	var months: Array = rule["months"]
	var month_days: Array = rule["month_days"]
	match rule["freq"]:
		"daily":
			var day := first_day + period * interval
			var date := date_of_day(day)
			var fits := months.is_empty() or months.has(date.y)
			if fits and not rule_days.is_empty():
				fits = _has_weekday(rule_days, weekday_of_day(day))
			if fits and not month_days.is_empty():
				fits = month_days.has(date.z) or month_days.has(date.z - days_in_month(date.x, date.y) - 1)
			if fits:
				days.append(day)
		"weekly":
			var week := _week_start(rule, first_day) + period * interval * 7
			var wanted: Array = rule_days if not rule_days.is_empty() else [[0, weekday_of_day(first_day)]]
			for pair: Array in wanted:
				var day := week + posmod(int(pair[1]) - int(rule["week_start"]), 7)
				if (months.is_empty() or months.has(date_of_day(day).y)) and not days.has(day):
					days.append(day)
		"monthly":
			var month := first.x * 12 + (first.y - 1) + period * interval
			var y := floor_div(month, 12)
			var m := posmod(month, 12) + 1
			if months.is_empty() or months.has(m):
				days = _month_days(rule, y, m, first.z)
		"yearly":
			var y := first.x + period * interval
			if y > 9999:
				return days
			if months.is_empty() and not rule_days.is_empty() and month_days.is_empty():
				days = _year_weekdays(rule_days, y)
			else:
				for m: int in (months if not months.is_empty() else [first.y]):
					for day in _month_days(rule, y, m, first.z):
						if not days.has(day):
							days.append(day)
	days.sort()
	var places: Array = rule["places"]
	if places.is_empty() or days.is_empty():
		return days
	var picked: Array[int] = []
	for place: int in places:
		var index := place - 1 if place > 0 else days.size() + place
		if index >= 0 and index < days.size() and not picked.has(days[index]):
			picked.append(days[index])
	picked.sort()
	return picked


static func _has_weekday(rule_days: Array, weekday: int) -> bool:
	for pair: Array in rule_days:
		if int(pair[1]) == weekday:
			return true
	return false


# The days of one month a rule lands on (not yet in order).
static func _month_days(rule: Dictionary, y: int, m: int, usual_day: int) -> Array[int]:
	var days: Array[int] = []
	var length := days_in_month(y, m)
	var first := day_number(y, m, 1)
	var rule_days: Array = rule["days"]
	var month_days: Array = rule["month_days"]
	if not month_days.is_empty():
		for wanted: int in month_days:
			var d := wanted if wanted > 0 else length + 1 + wanted
			if d >= 1 and d <= length and (rule_days.is_empty() or _has_weekday(rule_days, weekday_of_day(first + d - 1))) \
					and not days.has(first + d - 1):
				days.append(first + d - 1)
	elif not rule_days.is_empty():
		for pair: Array in rule_days:
			for day in _nth_weekdays(first, length, int(pair[0]), int(pair[1])):
				if not days.has(day):
					days.append(day)
	elif usual_day <= length:
		# (A month without that day, the 31st in April, has none: it is passed over.)
		days.append(first + usual_day - 1)
	return days


# The days in a stretch of [param length] days from [param first] that are the weekday
# [param weekday]: all of them ([param place] 0), the place-th, or the place-th from the end.
static func _nth_weekdays(first: int, length: int, place: int, weekday: int) -> Array[int]:
	var days: Array[int] = []
	var earliest := first + posmod(weekday - weekday_of_day(first), 7)
	if place == 0:
		var day := earliest
		while day < first + length:
			days.append(day)
			day += 7
	elif place > 0:
		var day := earliest + (place - 1) * 7
		if day < first + length:
			days.append(day)
	else:
		var end := first + length - 1
		var day := end - posmod(weekday_of_day(end) - weekday, 7) + (place + 1) * 7
		if day >= first:
			days.append(day)
	return days


# The days of a year a rule with weekdays and no months lands on: "every Monday", or "the 20th
# Monday of the year".
static func _year_weekdays(rule_days: Array, y: int) -> Array[int]:
	var days: Array[int] = []
	var first := day_number(y, 1, 1)
	var length := day_number(y + 1, 1, 1) - first
	for pair: Array in rule_days:
		for day in _nth_weekdays(first, length, int(pair[0]), int(pair[1])):
			if not days.has(day):
				days.append(day)
	return days


# ---- Time zones ---------------------------------------------------------------------------------

# The table of one time zone, from the standard and daylight parts the file gives for it: every
# change of the clock up to the year _LAST_ZONE_YEAR, earliest first, each [the moment in UTC,
# the clock time from which a time on the wall is read with the new distance, seconds from UTC
# before, seconds from UTC after].
static func _zone_table(zone_parts: Array) -> Array:
	var table: Array = []
	for part: Dictionary in zone_parts:
		var start := {}
		var from: Variant = null
		var to: Variant = null
		var rule := {}
		var extra: Array = []
		for prop: Dictionary in part["lines"]:
			match prop["name"]:
				"DTSTART":
					start = read_time(prop["value"])
				"TZOFFSETFROM":
					from = read_offset(prop["value"])
				"TZOFFSETTO":
					to = read_offset(prop["value"])
				"RRULE":
					rule = read_rule(prop["value"])
				"RDATE":
					for word in str(prop["value"]).split(",", false):
						var one := read_time(word)
						if not one.is_empty():
							extra.append(int(one["time"]))
		if start.is_empty() or from == null or to == null:
			continue
		if not rule.is_empty():
			if not rule["known"]:
				rule = {}
			elif rule["until_utc"]:
				rule["until"] = int(rule["until"]) + int(from)
				rule["until_utc"] = false
		var changes := starts({"start": int(start["time"]), "rule": rule, "extra": extra}, int(start["time"]),
			at(_LAST_ZONE_YEAR + 1, 1, 1), 1000)
		for wall in changes:
			# (On the wall the change counts from the later of its two clock times: the hour the
			# clocks skip when they go forward is read with the time before it, as the format says.)
			table.append([wall - int(from), wall + maxi(0, int(to) - int(from)), int(from), int(to)])
	table.sort_custom(func(a: Array, b: Array) -> bool: return int(a[0]) < int(b[0]))
	return table


## How far a time zone is from UTC, in seconds, at the UTC time [param utc]. [param table] is one
## of the "zones" from [method read]; an empty one is UTC itself.
static func offset_at_utc(table: Array, utc: int) -> int:
	return _offset(table, utc, 0)


## How far a time zone is from UTC, in seconds, when its own clocks show [param wall]. In the
## hour the clocks are put back, which comes twice, the first of the two is meant; a time in the
## hour they skip when they go forward is read as the clocks stood before (so 02:30 on such a
## night is the moment that is 03:30 after the change), as RFC 5545 has it.
static func offset_at_wall(table: Array, wall: int) -> int:
	return _offset(table, wall, 1)


static func _offset(table: Array, time: int, column: int) -> int:
	if table.is_empty():
		return 0
	# (The last change at or before the time: looked for by halving, the tables are long.)
	var low := 0
	var high := table.size() - 1
	if int(table[0][column]) > time:
		return int(table[0][2])
	while low < high:
		@warning_ignore("integer_division")
		var middle := (low + high + 1) / 2
		if int(table[middle][column]) <= time:
			low = middle
		else:
			high = middle - 1
	return int(table[low][3])


## Works out, once a calendar is read, how its time zones stand to this computer's clock, which
## is [param bias] seconds from UTC at the UTC time [param now_utc]. Godot can only say how far
## this computer is from UTC [i]now[/i], not on another date, so:
## [br]- a zone of the file that is as far from UTC now as this computer is, is taken to be this
##   computer's own: its times are shown as they are written, through every change of the clocks;
## [br]- the first such zone (the calendar's own, if it is one) is "home": the rules by which
##   times from other zones, and UTC, are brought to this computer's clock;
## [br]- with no such zone in the file, [param bias] is used for every date (so a time from
##   another zone can be an hour out on the far side of a change of the clocks).
## Returns {"local" (zone name -> true), "home" (a table, or empty), "bias"}: what
## [method local_time] asks for.
static func settle(calendar: Dictionary, now_utc: int, bias: int) -> Dictionary:
	var local := {}
	var names: Array = (calendar["zones"] as Dictionary).keys()
	names.sort()
	var home: Array = []
	for name: String in names:
		if offset_at_utc(calendar["zones"][name], now_utc) == bias:
			local[name] = true
			if home.is_empty() or name == str(calendar.get("zone_name", "")):
				home = calendar["zones"][name]
	return {"local": local, "home": home, "bias": bias}


## The time [param time], on the wall of [param zone] ("" for this computer's clock, "utc", or a
## zone of the calendar), as this computer's clock shows it. [param zones] is the calendar's
## "zones", and [param settled] what [method settle] made of them.
static func local_time(time: int, zone: String, zones: Dictionary, settled: Dictionary) -> int:
	if zone == "" or (settled["local"] as Dictionary).has(zone):
		return time
	var utc := time if zone == "utc" else time - offset_at_wall(zones.get(zone, []), time)
	var home: Array = settled["home"]
	return utc + (offset_at_utc(home, utc) if not home.is_empty() else int(settled["bias"]))
