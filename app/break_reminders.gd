class_name BreakReminders
extends Node
## Break reminders, each buddy its own. Every so often a buddy on the desktop tells you to get up
## and take a break: it does something to catch your eye (a hop, a dance, or one of its own dances
## or actions) and shows a note above its head with its message.
##
## Each character keeps its own reminder in [member AppSettings.break_reminders] (character id ->
## {"on", "minutes", "message", "act"}): whether it reminds at all, how often, what it says (empty
## for its usual message, see [method message_for]) and what it does ([constant ACT_HOP],
## [constant ACT_DANCE], or the id of one of its own dances or actions). They are set on the
## Settings page, and "Remind me to take breaks" in a mate's menu switches its buddy's on and off.
##
## [b]How the time is counted.[/b] Each buddy's time counts while it is on the desktop, and starts
## again after each reminder. Time away from the computer is a break already: when the system says
## no key or mouse has been touched for [constant AWAY_SECONDS] (see
## [method DesktopInfo.seconds_since_input]), or the computer was asleep, every buddy starts
## counting again. A reminder that falls due while its buddy is stepping aside for a full-screen
## game waits until the buddy is back. With several mates showing the same buddy, one reminds.
## While a focus session counts its focus or its break ([method Timers.focusing]), every buddy's
## reminder waits, and counts from the start once it is over: the session has breaks of its own.

## The intervals offered, in minutes.
const MINUTES := [15, 20, 25, 30, 45, 60, 90, 120]
## The interval a buddy starts with, in minutes.
const DEFAULT_MINUTES := 45
## How long the note stays above the mate, in seconds.
const NOTE_SECONDS := 20.0
## No key or mouse for this long, in seconds, and the user is taking a break already.
const AWAY_SECONDS := 300.0
## "Remind me again in 5 minutes".
const SNOOZE_MINUTES := 5
## The longest message, in characters.
const MOST_MESSAGE := 200
## A happy hop and hearts (see [method MateBrain.remind]).
const ACT_HOP := MateBrain.ACT_HOP
## A short dance of the built-in moves that stay on the spot.
const ACT_DANCE := MateBrain.ACT_DANCE

## The app whose mates remind (null in tests that drive this by hand).
var app: BuddyDesktopApp

# Seconds each buddy has been counting: character id -> seconds.
var _elapsed := {}
# When the last tick was, in seconds of system time (a big jump is the computer waking up).
var _last_tick := -1.0
var _timer: Timer


## The reminder settings of a buddy that has none of its own: off, every
## [constant DEFAULT_MINUTES] minutes, its usual message, a hop.
static func defaults() -> Dictionary:
	return {"on": false, "minutes": DEFAULT_MINUTES, "message": "", "act": ACT_HOP}


## [param entry] as read from settings.json, made safe: a Dictionary with every key, each of the
## right kind and in range; or null if it is not a Dictionary at all.
static func checked(entry: Variant) -> Variant:
	if not entry is Dictionary:
		return null
	var d: Dictionary = entry
	var out := defaults()
	if d.get("on") is bool:
		out["on"] = d["on"]
	var minutes: Variant = d.get("minutes")
	if (minutes is int or minutes is float) and MINUTES.has(int(minutes)):
		out["minutes"] = int(minutes)
	if d.get("message") is String:
		out["message"] = (d["message"] as String).strip_edges().left(MOST_MESSAGE)
	if d.get("act") is String and (d["act"] as String).length() <= 120:
		out["act"] = d["act"]
	return out


## The reminder settings of the buddy [param id] (see [method defaults]).
static func settings_for(settings: AppSettings, id: String) -> Dictionary:
	var saved: Variant = settings.break_reminders.get(id.to_lower())
	return (saved as Dictionary).duplicate() if saved is Dictionary else defaults()


## Changes some of the reminder settings of the buddy [param id] ([param changes] holds the keys
## to change). Call [method AppSettings.save] afterwards.
static func change(settings: AppSettings, id: String, changes: Dictionary) -> void:
	var entry := settings_for(settings, id)
	entry.merge(changes, true)
	settings.break_reminders[id.to_lower()] = checked(entry)


## What the buddy [param id] says: [param custom] if it is not empty, else its own usual message
## (the label "break.message_<id>", which the buddies that come with the app have), else the
## usual message for every buddy ("break.message").
static func message_for(id: String, custom: String = "") -> String:
	if custom.strip_edges() != "":
		return custom.strip_edges()
	return Labels.text("break.message_%s" % id.to_lower(), {}, Labels.text("break.message"))


func _ready() -> void:
	_timer = Timer.new()
	_timer.wait_time = 1.0
	_timer.timeout.connect(tick)
	add_child(_timer)
	_timer.start()


## Counts the time since the last tick for every buddy on the desktop whose reminder is on, and
## has each that is due remind. Called once a second (tests call it by hand, with [param seconds]).
func tick(seconds: float = -1.0) -> void:
	var now := Time.get_unix_time_from_system()
	var step := seconds
	if step < 0.0:
		step = now - _last_tick if _last_tick >= 0.0 else 0.0
	_last_tick = now
	if step >= AWAY_SECONDS or DesktopInfo.seconds_since_input() >= AWAY_SECONDS:
		# Asleep, or away from the computer: that was a break.
		_elapsed.clear()
		return
	step = clampf(step, 0.0, 5.0)
	if app == null:
		return
	if app.timers != null and app.timers.focusing():
		_elapsed.clear()  # (a focus session calls the breaks: the reminders start again after it)
		return
	for id in _buddies_on_desktop():
		var entry := settings_for(app.settings, id)
		if not entry["on"]:
			_elapsed.erase(id)
			continue
		_elapsed[id] = float(_elapsed.get(id, 0.0)) + step
		if _elapsed[id] >= int(entry["minutes"]) * 60.0 and remind(id):
			_elapsed[id] = 0.0


## Has a mate showing the buddy [param id] remind now (also "Try it now" on the Settings page),
## with the usual sound for breaks if sounds are on ([Sounds]). False if none is on the desktop
## and out in the open.
func remind(id: String) -> bool:
	var stage := _stage_showing(id)
	if stage == null:
		return false
	var entry := settings_for(app.settings, id)
	stage.remind_break(Labels.text("break.title", {"name": stage.character.display_name}),
		message_for(id, entry["message"]), entry["act"], NOTE_SECONDS)
	Log.info("Break reminder from %s" % id)
	return true


## "Remind me again in 5 minutes": the buddy [param id] reminds again [constant SNOOZE_MINUTES]
## minutes from now.
func snooze(id: String) -> void:
	if app == null:
		return
	var every := int(settings_for(app.settings, id)["minutes"]) * 60.0
	_elapsed[id.to_lower()] = maxf(0.0, every - SNOOZE_MINUTES * 60.0)


## Starts the buddy [param id] counting from now (when its reminder is switched on or changed).
func restart(id: String) -> void:
	_elapsed[id.to_lower()] = 0.0


## How many seconds until the buddy [param id] reminds, counted as if it stays on the desktop
## (-1 if its reminder is off).
func seconds_left(id: String) -> float:
	if app == null:
		return -1.0
	var entry := settings_for(app.settings, id)
	if not entry["on"]:
		return -1.0
	return maxf(0.0, int(entry["minutes"]) * 60.0 - float(_elapsed.get(id.to_lower(), 0.0)))


## True if a mate showing the buddy [param id] is on the desktop.
func on_desktop(id: String) -> bool:
	return _buddies_on_desktop().has(id.to_lower())


func _buddies_on_desktop() -> PackedStringArray:
	var ids := PackedStringArray()
	if app == null:
		return ids
	for stage in app.stages:
		if stage.brain != null and stage.character != null and not ids.has(stage.character.id.to_lower()):
			ids.append(stage.character.id.to_lower())
	return ids


# The first mate showing the buddy [param id] that is not stepping aside for a full-screen game.
func _stage_showing(id: String) -> MateStage:
	if app == null:
		return null
	for stage in app.stages:
		if stage.brain != null and stage.character != null and stage.character.id.to_lower() == id.to_lower() \
				and not stage.paused:
			return stage
	return null
