class_name Reminders
extends Node
## REMINDERS: when a timer runs out or a date comes up, a mate hops, holds up a note saying
## what it is, and waits for an answer.
##
## What there is to be reminded of is kept in the [ReminderBook] ([member book]): the user's own
## timers and dates, and the events of the calendars (.ics files) they added. This node looks at
## it once a second ([method tick]) and shows what is due, one thing at a time, in a
## [ReminderPrompt] above a mate. The note stays until it is answered ([method answer]): done,
## again in a few minutes, open the link, or switch reminders off.
##
## [b]When a note opens.[/b] Only when all of this holds:
## [br]- reminders are switched on ([member AppSettings.reminders], and the build has them: see
##   [Features]). They are switched off from a mate's menu, the Settings page, the calendar, or
##   the note itself;
## [br]- something is due (see [method ReminderBook.due] for what is, and what is too old);
## [br]- a mate is out on the desktop to say it. While every mate is stepping aside for a
##   full-screen game or video, the note waits, and opens when one is back. With several out, one
##   that has nothing else on says it: not one with a note above its head already, one hiding in
##   a game of hide and seek, or one napping through a power nap ([Timers]). The note is held up
##   clear of a timer's chip and of any other note ([method MateStage.body_and_above_on_screen]);
## [br]- no other note is open: the next one opens when this one is answered. (A note whose
##   reminder or calendar is removed or switched off meanwhile is put away.)
## A link is only ever opened when the user presses "Open the link", and only a web address
## (http or https): a calendar file from elsewhere cannot start a program.
##
## [b]Who says it, and how.[/b] Out of the box whichever buddy has nothing else on says a
## reminder, with a happy hop. The Reminders window's "Who tells you" card changes both, and the
## [ReminderBook] keeps them ([member ReminderBook.options]):
## [br]- "teller": the buddy that says them. It does whenever it is out and has nothing else on;
##   failing that another buddy with nothing else on does, then the chosen one all the same, then
##   the first buddy out ([method teller_stage]). A reminder is never late for the sake of the
##   choice. A note that is up moves when the choice changes, or when the buddy holding it is
##   changed for another;
## [br]- "act": what it does as the note opens ([method MateBrain.remind]): a hop, a short dance,
##   or one of the buddy's own dances and actions. A buddy that does not have that one hops
##   instead. A dance or an action that was chosen it does again and again, each time it is
##   through with it, until the note is answered ([method _repeat_move]): while the user is at
##   the computer, that is, and not to an empty room. A hop it does again when the user is back
##   from being away.
##
## [b]What is heard.[/b] As a note opens, its sound plays ([Sounds]): the one its reminder or its
## calendar was given ([method ReminderBook.sound_of]), which is the usual sound for reminders
## unless another was chosen. Left unanswered, the note rings again every
## [constant RING_EVERY] seconds while someone is at the computer, and as they come back to it,
## [constant MOST_RINGS] times in all. The sound stops when the note is answered or put away.
## The note's colour is its reminder's or its calendar's too ([method ReminderBook.colour_of]).
##
## [b]Calendars from the web[/b] are fetched again every [constant REFRESH_SECONDS], and a
## calendar file that changed on disk is read again when the app starts.
##
## The app makes one of these, unless the build leaves reminders out
## ([method BuddyDesktopApp.reminders]).

## The note opened or closed, or what is waiting changed.
signal prompt_changed

## How often, at the least, the book is asked what is due, in seconds. (It is asked at once when
## the book changes, and at the moment the next thing is known to be due.)
const LOOK_SECONDS := 30
## How often a calendar from the web is fetched again, and how long after a fetch that failed
## it is tried again, in seconds.
const REFRESH_SECONDS := 6 * 3600
const RETRY_SECONDS := 30 * 60
## What a mate does to catch the eye when nothing else was chosen (see [method MateBrain.remind]).
const ACT := MateBrain.ACT_HOP
## How far above the mate the note floats, in points.
const GAP := 8.0
## A note left unanswered plays its sound again this often, in seconds, and this many times in
## all (the first, as it opens, among them).
const RING_EVERY := 180
const MOST_RINGS := 5

## The app whose mates say the reminders.
var app: BuddyDesktopApp
## What there is to be reminded of. (Tests give it one of their own before [method tick].)
var book: ReminderBook
## What the note that is open is about (one of [method ReminderBook.due]); empty when none is.
var showing := {}
## The note that is open, or null.
var prompt: ReminderPrompt
## For tests: called instead of fetching from the web, with the address and a Callable to call
## back with (problem, text).
var fetcher := Callable()
## For tests: called with the link instead of opening it in the browser.
var opener := Callable()
## How many times a mate has been set to its dance or action again for a note left unanswered
## ([method _repeat_move]), since the app started.
var moves_repeated := 0

var _timer: Timer
var _holder: Node  # the note's window (on the desktop) or layer (in a room)
var _stage: MateStage  # the mate holding the note
var _stage_is := ""  # the buddy it was when the note opened
var _asked_teller := ""  # the buddy chosen to say the reminders when the note opened
var _own_moves := {}  # buddy id -> its own dances and actions (see own_moves_of)
var _due: Array[Dictionary] = []
var _seen_version := -1
var _look_at := 0
var _was_on := false
var _was_away := false
var _fetching := {}  # calendar id -> true while its address is being fetched
var _tried := {}  # calendar id -> when it was last fetched or tried (UTC)
var _placed := Vector2i(-1000000, -1000000)
var _rang_for := ""  # the key of what the note last rang for
var _rings := 0  # how many times it has rung for that
var _ring_at := 0  # when it rings next, if it is still unanswered
var _ring_was_away := false
var _ringing := 0  # what Sounds.play gave for the ring that may still be playing


func _ready() -> void:
	open_book()
	_timer = Timer.new()
	_timer.wait_time = 1.0
	_timer.timeout.connect(tick)
	add_child(_timer)
	_timer.start()
	set_process(false)


func _exit_tree() -> void:
	_close_prompt()


## Reads the saved book (unless one was given), and its calendars in the background.
func open_book() -> void:
	if book != null:
		return
	if app == null or not app.settings.persist:
		book = ReminderBook.new()
		book.persist = false
		book.clock_bias = ReminderBook.bias()
		return
	book = ReminderBook.load_from_disk(false)
	for calendar in book.calendars:
		var id: String = calendar["id"]
		var text := book.calendar_text(id)
		var done := func(read: Variant) -> void:
			var mine := book.find_calendar(id)
			if not mine.is_empty() and read is Dictionary:
				book.take_read(mine, read)
				_read_changed_file(mine)
		if app.jobs != null:
			app.jobs.run(func() -> Dictionary: return IcsReader.read(text), done, "reading a calendar")
		else:
			done.call(IcsReader.read(text))


# A calendar file that changed since it was read (the user saved it again from their calendar
# app) is read again.
func _read_changed_file(calendar: Dictionary) -> void:
	if calendar["from"] != ReminderBook.FROM_FILE or not FileAccess.file_exists(calendar["source"]):
		return
	if int(FileAccess.get_modified_time(calendar["source"])) != int(calendar["stamp"]):
		read_again(calendar["id"])


## True while reminders are switched on (and the build has them).
func is_on() -> bool:
	return app != null and Features.on("reminders", app.settings)


## Switches every reminder on or off, and remembers it.
func set_on(on: bool) -> void:
	if app == null or app.settings.reminders == on:
		return
	app.settings.reminders = on
	app.settings.save()
	tick()


## How many things are due and not answered yet (the one on the note among them).
func waiting() -> int:
	return _due.size()


## Looks at what is due at [param at_time] (now, when left out), and shows it. Called once a
## second; tests call it by hand.
func tick(at_time: int = -1) -> void:
	if app == null or book == null:
		return
	if at_time < 0:
		book.clock_bias = ReminderBook.bias()
	var now := at_time if at_time >= 0 else ReminderBook.now()
	var on := is_on()
	if on != _was_on:
		_was_on = on
		if on:
			# (Just started, or switched on again: a new start for the timers that repeat.)
			book.wake(now)
			_seen_version = -1
		else:
			_due = []
			_close_prompt()
	if not on:
		return
	_fetch_what_is_old(now - book.clock_bias)
	_ring_again(now)
	if not showing.is_empty():
		if not book.wanted(showing):
			# What the note is about was removed or switched off meanwhile: nothing to answer.
			_close_prompt()
			_seen_version = -1
		elif not is_instance_valid(_stage) or not app.stages.has(_stage) or _stage.paused or _stage.brain == null:
			# The mate holding the note is gone, or has stepped aside for a full-screen game: the
			# note is put away, and comes back with the next mate that is out.
			_close_prompt()
		elif _stage.character == null or _stage.character.id != _stage_is or _teller() != _asked_teller:
			# The mate holding the note was changed for another buddy, or another buddy was chosen
			# to say the reminders: the note goes to the one that says them now.
			var holder := teller_stage()
			if holder == null:
				_close_prompt()
			elif holder != _stage or holder.character.id != _stage_is:
				_open_prompt(showing, holder, now)
				return
			else:
				_asked_teller = _teller()
				return
		else:
			_nudge_when_back()
			_repeat_move()
			return
	if book.version != _seen_version or now >= _look_at:
		_seen_version = book.version
		_due = book.due(now)
		var next := book.next_due(now, LOOK_SECONDS)
		_look_at = next if next >= 0 else now + LOOK_SECONDS
	if _due.is_empty():
		return
	var stage := teller_stage()
	if stage != null:
		_open_prompt(_due[0], stage, now)


# The buddy chosen to say the reminders ("" for whichever has nothing else on).
func _teller() -> String:
	return str(book.options["teller"]).to_lower() if book != null else ""


# What the buddy does to catch the eye.
func _act() -> String:
	var act := str(book.options["act"]) if book != null else ""
	return act if act != "" else ACT


## The mate that says the next reminder, or null when none is out on the desktop. In this order:
## the first one that is the chosen buddy ([member ReminderBook.options], "teller") and has
## nothing else on (see [method _busy]); the first one of any buddy with nothing else on; the
## first one that is the chosen buddy, though it has something else on; the first one out. With
## no buddy chosen that is the first one with nothing else on, or failing that the first one out.
func teller_stage() -> MateStage:
	if app == null:
		return null
	var teller := _teller()
	var free: MateStage = null
	var chosen: MateStage = null
	var first: MateStage = null
	for stage in app.stages:
		if not is_instance_valid(stage) or stage.brain == null or stage.character == null or stage.paused:
			continue
		var is_chosen := teller != "" and stage.character.id.to_lower() == teller
		if not _busy(stage):
			if is_chosen or teller == "":
				return stage
			if free == null:
				free = stage
		elif is_chosen and chosen == null:
			chosen = stage
		if first == null:
			first = stage
	if free != null:
		return free
	return chosen if chosen != null else first


# True while [param stage]'s mate has something else on that a reminder would get in the way of, so
# that another mate says it if there is one: a note above its head (a break reminder, a timer
# ringing, an achievement), a game of hide and seek, or a power nap it has a timer for.
func _busy(stage: MateStage) -> bool:
	var brain := stage.brain
	return stage.view.announcing() or brain.hidden \
			or (app.hide_and_seek != null and app.hide_and_seek.has_player(brain)) \
			or (app.timers != null and app.timers.napping(brain))


# A user who was away when the note opened is shown it again, by a hop, when they are back. (A
# dance or an action that was chosen starts again then by itself: see _repeat_move.)
func _nudge_when_back() -> void:
	var idle := DesktopInfo.seconds_since_input()
	var away := idle >= BreakReminders.AWAY_SECONDS
	if _was_away and not away and idle >= 0.0 and not _stage.brain.has_reminder_move(_act()):
		_stage.brain.remind(_act())
	_was_away = away


# While the note is unanswered, a dance or an action that was chosen is done again as soon as the
# mate is through with it and free for it ([method MateBrain.free_for_reminder_move]): looked at
# once a second, so there is up to a second between two. Not a hop, and not what the buddy can only
# hop for (that would be a hop a second). And not while the user is away from the computer (where
# the system can tell): the mate would dance all night to an empty room, with the app at its full
# frame rate. It starts again when they are back.
func _repeat_move() -> void:
	var brain := _stage.brain
	var act := _act()
	if not brain.has_reminder_move(act) or not brain.free_for_reminder_move():
		return
	if DesktopInfo.seconds_since_input() >= BreakReminders.AWAY_SECONDS:
		return
	brain.remind(act)
	moves_repeated += 1


# ---- What is heard ------------------------------------------------------------------------------

# Plays the sound of the note that is open. The first ring for a thing counts from one; a note
# that only moves to another mate does not ring afresh.
func _ring(now: int) -> void:
	if showing.is_empty() or app == null:
		return
	var key := str(showing["key"])
	if key != _rang_for:
		_rang_for = key
		_rings = 0
	elif _rings >= MOST_RINGS:
		return
	_rings += 1
	_ring_at = now + RING_EVERY
	_ring_was_away = DesktopInfo.seconds_since_input() >= BreakReminders.AWAY_SECONDS
	_ringing = app.sound_player().play(book.sound_of(showing), "reminder")


# A note left unanswered rings again now and then: not to an empty room (where the system can
# tell), but at once when the user is back.
func _ring_again(now: int) -> void:
	if showing.is_empty() or _rings == 0 or _rings >= MOST_RINGS or str(showing["key"]) != _rang_for:
		return
	if not book.wanted(showing) or not is_instance_valid(_stage) or not app.stages.has(_stage) or _stage.paused:
		return  # (the note is about to be put away: see tick)
	var away := DesktopInfo.seconds_since_input() >= BreakReminders.AWAY_SECONDS
	var back := _ring_was_away and not away
	_ring_was_away = away
	if not away and (back or now >= _ring_at):
		_ring(now)


## How many times the note that is open has played its sound (0 with no note).
func rings() -> int:
	return _rings if not showing.is_empty() and str(showing["key"]) == _rang_for else 0


# ---- Who says it, and how -----------------------------------------------------------------------

## The buddies that can be chosen to say the reminders, as [code][id, name][/code] pairs: ""
## (whichever buddy has nothing else on), then every buddy there is, then the one chosen if it
## is not among them any more (a buddy that was removed: another says the reminders meanwhile).
func teller_choices() -> Array:
	var choices: Array = [["", Labels.text("remind.who_any")]]
	var teller := _teller()
	var found := teller == ""
	if app != null:
		for info in app.library.available():
			choices.append([info.id, info.display_name])
			found = found or info.id == teller
	if not found:
		choices.append([teller, Labels.text("remind.who_gone", {"name": teller})])
	return choices


## The buddy whose own dances and actions are offered: the one chosen to say the reminders, or
## with none chosen the one that would say one now. "" when no buddy is chosen and none is out.
func act_buddy() -> String:
	var teller := _teller()
	if teller != "":
		return teller
	var stage := teller_stage()
	return stage.character.id.to_lower() if stage != null else ""


## What the buddy can do to catch the eye, as [code][act, name][/code] pairs: a hop, a short
## dance, the own dances and actions of [method act_buddy], and then what is chosen if it is none
## of those (another buddy's own: this one hops instead).
func act_choices() -> Array:
	var choices: Array = [[MateBrain.ACT_HOP, Labels.text("settings.break_act_hop")], [MateBrain.ACT_DANCE, Labels.text("settings.break_act_dance")]]
	var act := _act()
	var found := act == MateBrain.ACT_HOP or act == MateBrain.ACT_DANCE
	for own: Array in own_moves_of(act_buddy()):
		choices.append(own)
		found = found or own[0] == act
	if not found:
		choices.append([act, Labels.text("remind.who_act_other")])
	return choices


## The buddy [param id]'s own dances and actions (see [method CharacterLibrary.own_moves_of]),
## remembered until [method forget_moves].
func own_moves_of(id: String) -> Array:
	if id == "" or app == null:
		return []
	if not _own_moves.has(id):
		_own_moves[id] = app.library.own_moves_of(id)
	return _own_moves[id]


## Forgets what [method own_moves_of] remembered (the Reminders window does when it opens: the
## characters may have changed).
func forget_moves() -> void:
	_own_moves.clear()


## "Try it now": the buddy that says the reminders does what was chosen (the one holding a note,
## while one is up). Gives its name, or "" when no buddy is out on the desktop to do it.
func try_act() -> String:
	var stage := _stage if not showing.is_empty() and is_instance_valid(_stage) and _stage.brain != null else teller_stage()
	if stage == null:
		return ""
	stage.brain.remind(_act())
	return stage.character.display_name


# ---- The note -----------------------------------------------------------------------------------

func _open_prompt(what: Dictionary, stage: MateStage, now: int) -> void:
	_close_prompt(false)
	if app.hide_and_seek != null and app.hide_and_seek.has_player(stage.brain):
		# The only mate out is in a game of hide and seek: the game ends, so that it can be seen to
		# say it (a timer that rings does the same, see Timers).
		app.stop_hide_and_seek()
	showing = what
	_stage = stage
	_stage_is = stage.character.id
	_asked_teller = _teller()
	prompt = ReminderPrompt.new()
	prompt.fill(what, stage.character.display_name, now, _due.size() - 1, int(book.options["snooze"]),
			ReminderColours.colour(book.colour_of(what)))
	prompt.answered.connect(answer)
	if app.room != null or stage.inside:
		var layer := CanvasLayer.new()
		layer.layer = 8  # above the mates, below the race and the Settings page
		layer.add_child(prompt)
		_holder = layer
		add_child(layer)
	else:
		var window := Window.new()
		window.title = Labels.app_name()
		window.transparent = true
		window.transparent_bg = true
		window.borderless = true
		window.unresizable = true
		window.unfocusable = true  # (it never takes the keyboard from what the user is typing in)
		window.always_on_top = true
		window.size = Vector2i(8, 8)
		window.add_child(prompt)
		_holder = window
		add_child(window)
		if DesktopInfo.can_hide_from_taskbar() and app.settings.hide_from_taskbar:
			DesktopInfo.set_in_taskbar(window, false)
	_placed = Vector2i(-1000000, -1000000)
	_was_away = DesktopInfo.seconds_since_input() >= BreakReminders.AWAY_SECONDS
	_place_prompt()
	set_process(true)
	stage.brain.remind(_act())
	if str(what["key"]) != _rang_for:
		_ring(now)
	# (What it says is the user's own business: only the kind goes in the log.)
	Log.info("A reminder is showing (%s)" % what["kind"])
	prompt_changed.emit()


func _close_prompt(tell: bool = true) -> void:
	var was_open := not showing.is_empty()
	showing = {}
	_stage = null
	prompt = null
	if _holder != null and is_instance_valid(_holder):
		_holder.queue_free()
	_holder = null
	_tell_mates(Rect2i())
	set_process(false)
	if tell and app != null and app.sounds != null and _ringing != 0:
		# (Put away for good, not only moved to another mate: its sound stops with it.)
		app.sounds.stop(_ringing)
		_ringing = 0
	if was_open and tell:
		prompt_changed.emit()


func _process(_delta: float) -> void:
	_place_prompt()


# Keeps the note just above the mate holding it and anything that shows above its head (beside it
# where there is no room above), inside the screen the mate is on.
func _place_prompt() -> void:
	if prompt == null or not is_instance_valid(_stage) or _stage.brain == null:
		return
	# (Clear of the mate, and of what shows above its head: a note, or its timer's chip.)
	var body := _stage.body_and_above_on_screen()
	if _holder is Window:
		var window := _holder as Window
		var scale := Platform.ui_scale_on(_stage.screen())
		var size := Vector2i((prompt.get_combined_minimum_size() * scale).ceil())
		if not is_equal_approx(window.content_scale_factor, scale):
			window.content_scale_factor = scale
		if window.size != size:
			window.size = size
			prompt.position = Vector2.ZERO
			prompt.size = Vector2(size) / scale
		var at := place_for(body, size, DisplayServer.screen_get_usable_rect(_stage.screen()), roundi(GAP * scale))
		if at != _placed:
			_placed = at
			window.position = at
		_tell_mates(Rect2i(at, size))
	else:
		var size := Vector2i(prompt.get_combined_minimum_size().ceil())
		var room := Rect2i(Vector2i.ZERO, Vector2i(_stage.get_viewport_rect().size)) if _stage.is_inside_tree() \
				else Rect2i(0, 0, 1280, 720)
		# Clear of a phone's bars and camera cut-out, where the window reaches under them.
		var keep_clear: Array[float] = [0.0, 0.0, 0.0, 0.0]
		if _stage.get_window() != null:
			keep_clear = Platform.safe_margins(_stage.get_window())
		room = Rect2i(room.position + Vector2i(roundi(keep_clear[0]), roundi(keep_clear[1])),
			Vector2i(maxi(room.size.x - roundi(keep_clear[0]) - roundi(keep_clear[2]), 1),
				maxi(room.size.y - roundi(keep_clear[1]) - roundi(keep_clear[3]), 1)))
		var at := place_for(body, size, room, roundi(GAP))
		if at != _placed:
			_placed = at
			prompt.position = Vector2(at)


# Tells every mate on the desktop where the note is on the screen ([param where]; no area when it
# has gone). A mate's window lets clicks through there ([member MateStage.note_on_screen]): the
# note is held up where the window of the mate holding it is too, and another mate's may pass in
# front of it, and nothing says which window is in front. So its buttons keep their clicks.
func _tell_mates(where: Rect2i) -> void:
	if app == null:
		return
	for stage: MateStage in app.stages:
		if is_instance_valid(stage) and stage.note_on_screen != where:
			stage.note_on_screen = where


## Where a note of [param size] goes for a mate whose body is [param body], on a screen whose
## usable part is [param area] (all in the same pixels): centred above the mate, [param gap]
## clear of it; beside it (on the roomier side) when there is no room above; and always whole
## on the screen.
static func place_for(body: Rect2i, size: Vector2i, area: Rect2i, gap: int) -> Vector2i:
	@warning_ignore("integer_division")
	var at := Vector2i(body.position.x + (body.size.x - size.x) / 2, body.position.y - gap - size.y)
	if at.y < area.position.y:
		var room_right := area.end.x - body.end.x
		var room_left := body.position.x - area.position.x
		at.x = body.end.x + gap if room_right >= room_left else body.position.x - gap - size.x
		at.y = body.position.y
	at.x = clampi(at.x, area.position.x, maxi(area.position.x, area.end.x - size.x))
	at.y = clampi(at.y, area.position.y, maxi(area.position.y, area.end.y - size.y))
	return at


## The user's answer to the note that is open: "done", "snooze", "open" (opens the link, and is
## done) or "off" (switches every reminder off; this one comes back when they are on again).
## [param at_time] is now, when left out.
func answer(what: String, at_time: int = -1) -> void:
	if showing.is_empty() or book == null:
		return
	var now := at_time if at_time >= 0 else ReminderBook.now()
	var about := showing
	_close_prompt(false)
	if app != null and app.sounds != null and _ringing != 0:
		app.sounds.stop(_ringing)
	_ringing = 0
	_rang_for = ""  # (said again later, after "remind me again", it rings afresh)
	match what:
		"open":
			open_link(str(about["link"]))
			book.done(about, now)
		"done":
			book.done(about, now)
		"snooze":
			book.snooze(about, now)
		"off":
			set_on(false)
	_due = []
	_seen_version = -1
	Log.info("A reminder was answered: %s" % what)
	prompt_changed.emit()
	if what != "off":
		tick(at_time)  # (the next one that is waiting, straight away)


## Opens a web address in the browser. Anything that is not one (http or https) is not opened.
## Returns true if it was handed to the system.
func open_link(link: String) -> bool:
	var safe := IcsReader.web_link(link)
	if safe == "" or safe != link.strip_edges():
		return false
	if opener.is_valid():
		opener.call(safe)
		return true
	return OS.shell_open(safe) == OK


# ---- Calendars ----------------------------------------------------------------------------------

## Adds the calendar file at [param path] to the book. Returns {"problem", "id", "events"} (see
## [method ReminderBook.add_calendar]; "problem" can also be "no_file").
func add_file(path: String, at_time: int = -1) -> Dictionary:
	if book == null or not FileAccess.file_exists(path):
		return {"problem": "no_file", "id": "", "events": 0}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {"problem": "no_file", "id": "", "events": 0}
	if file.get_length() > ReminderBook.MOST_FILE_BYTES:
		return {"problem": "too_big", "id": "", "events": 0}
	var text := file.get_as_text()
	file.close()
	var now := at_time if at_time >= 0 else ReminderBook.now()
	var result := book.add_calendar(text, path.get_file().get_basename(), ReminderBook.FROM_FILE, path, now)
	if result["problem"] == "":
		book.find_calendar(result["id"])["stamp"] = int(FileAccess.get_modified_time(path))
		book.save()
	return result


## A web address a calendar can be fetched from, made from what the user typed ("webcal://" is
## what calendar apps call "https://"), or "" if it is not one.
static func web_address(typed: String) -> String:
	var text := typed.strip_edges()
	if text.to_lower().begins_with("webcal://"):
		text = "https://" + text.substr(9)
	elif text.to_lower().begins_with("webcals://"):
		text = "https://" + text.substr(10)
	return text if text != "" and IcsReader.web_link(text) == text else ""


## Fetches the calendar at the web address [param typed] and adds it to the book. [param done]
## is called with {"problem", "id", "events"}; "problem" can also be "bad_address" or
## "not_fetched".
func add_web(typed: String, done: Callable, at_time: int = -1) -> void:
	var address := web_address(typed)
	if book == null or address == "":
		done.call({"problem": "bad_address", "id": "", "events": 0})
		return
	_fetch(address, func(problem: String, text: String) -> void:
		if problem != "":
			done.call({"problem": problem, "id": "", "events": 0})
			return
		var now := at_time if at_time >= 0 else ReminderBook.now()
		var result := book.add_calendar(text, Labels.text("remind.web_calendar"), ReminderBook.FROM_WEB, address, now)
		if result["problem"] == "":
			_tried[result["id"]] = now - book.clock_bias
		done.call(result))


## Reads the calendar [param id] again from where it came from: its file, or its web address.
## [param done] (when given) is called with {"problem", "id", "events"}; "problem" can also be
## "no_file" or "not_fetched".
func read_again(id: String, done: Callable = Callable(), at_time: int = -1) -> void:
	var calendar := book.find_calendar(id) if book != null else {}
	if calendar.is_empty():
		if done.is_valid():
			done.call({"problem": "no_calendar", "id": id, "events": 0})
		return
	var now := at_time if at_time >= 0 else ReminderBook.now()
	if calendar["from"] == ReminderBook.FROM_FILE:
		var result := {"problem": "no_file", "id": id, "events": (calendar["events"] as Array).size()}
		if FileAccess.file_exists(calendar["source"]):
			var stamp := int(FileAccess.get_modified_time(calendar["source"]))
			result = book.read_again(id, FileAccess.get_file_as_string(calendar["source"]), now)
			if result["problem"] == "":
				calendar["stamp"] = stamp
				book.save()
		if done.is_valid():
			done.call(result)
		return
	if _fetching.has(id):
		return
	_fetching[id] = true
	_tried[id] = now - book.clock_bias
	_fetch(str(calendar["source"]), func(problem: String, text: String) -> void:
		_fetching.erase(id)
		var result := {"problem": problem, "id": id, "events": 0}
		if problem == "" and not book.find_calendar(id).is_empty():
			result = book.read_again(id, text, now)
		if result["problem"] != "":
			Log.info("A calendar could not be read again (%s)" % result["problem"])
		if done.is_valid():
			done.call(result))


# Fetches the calendars from the web that were last read long enough ago, one at a time.
func _fetch_what_is_old(utc: int) -> void:
	if not _fetching.is_empty():
		return
	for calendar in book.calendars:
		if calendar["from"] != ReminderBook.FROM_WEB or not calendar["on"]:
			continue
		var id: String = calendar["id"]
		if utc - int(calendar["read"]) >= REFRESH_SECONDS and utc - int(_tried.get(id, -REFRESH_SECONDS)) >= RETRY_SECONDS:
			read_again(id, Callable(), utc + book.clock_bias)
			return


# Fetches the text at a web address, and calls [param done] with (problem, text): problem is ""
# or "not_fetched".
func _fetch(address: String, done: Callable) -> void:
	if fetcher.is_valid():
		fetcher.call(address, done)
		return
	if not is_inside_tree():
		done.call("not_fetched", "")
		return
	var http := HTTPRequest.new()
	http.timeout = 30.0
	http.body_size_limit = ReminderBook.MOST_FILE_BYTES
	add_child(http)
	http.request_completed.connect(func(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
		http.queue_free()
		if result != HTTPRequest.RESULT_SUCCESS or code != 200:
			done.call("not_fetched", "")
		else:
			done.call("", body.get_string_from_utf8()))
	if http.request(address) != OK:
		http.queue_free()
		done.call("not_fetched", "")
