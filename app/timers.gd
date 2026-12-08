class_name Timers
extends Node
## Timers and focus sessions, each mate its own: [b]Timer[/b] in a mate's menu. A mate keeps its
## timer on a little chip above its head ([TimerChip]), counting down, and when the time is up it
## rings: it does a little dance, with confetti, and shows a note ("Time's up!", or what the timer
## was for: "Your tea is ready!"). Until it is stopped (a click on the mate, or [b]Stop the timer[/b]
## in its menu) it rings again now and then, a few times, while someone is at the computer, and its
## chip says "Time's up!". A power nap has the mate nap too, until its timer wakes it. Each ring
## plays the usual sound for timers, if sounds are on ([Sounds]); it stops when the timer does.
##
## [b]Focus sessions.[/b] A mate can keep a focus session going instead: [member
## AppSettings.focus_minutes] of focus, then it calls a break of [member
## AppSettings.focus_break_minutes] (in its buddy's own break message, see [BreakReminders]), and
## when the break is over it calls the player back. The next stretch of focus starts when the
## player says so: a click on the mate, or [b]Start the next focus session[/b] in its menu. One
## focus session runs at a time. While it counts (its focus or its break), the break reminders wait:
## it has breaks of its own. The stretches of focus that run to the end are counted for the day
## ([method focused_today]). The call to take a break plays the usual sound for breaks, and the call
## back after it the one for timers.
##
## [b]Time.[/b] A timer counts the time on the computer's clock, as a kitchen timer does: time the
## computer was asleep counts too, and a timer that fell due meanwhile rings as it wakes up. A focus
## session takes the time asleep as a break ([constant SLEPT_SECONDS] or more between two counts):
## it waits for the player. On a phone or a tablet, and on the web, the app does not run at all
## while it is out of sight ([member stops_out_of_sight]), so there such a wait is time that went by:
## a stretch of focus that ended meanwhile is counted and its break called, with the time past its
## end taken off the break, and if the break is over too the mate calls the player back. A ring or a
## call that falls due while its mate is stepping aside for a full-screen game waits until the mate
## is back; one on a mate in a game of hide and seek ends the game first, so that it can be seen.
## The call back after a break, and a ring that comes again, wait for someone to be at the computer
## ([constant AWAY_SECONDS], see [method DesktopInfo.seconds_since_input]; where that cannot be
## told, they come at once).
##
## [b]Cheap.[/b] A mate that only counts down costs no more than one standing about: its chip says
## something new once a second at most, and that is drawn along with the mate when it is drawn
## anyway (a breath, a picture of its own clip), or by itself after a moment if it is not (see
## [member MatePicture.soon]); never on every frame. The frame-rate governor still sees it resting,
## or asleep ([method MateStage.activity]). The one-second timer that counts runs only while
## something counts.
##
## Timers are not saved: they end when the app quits. Only the day's count of stretches of focus is,
## with the settings ([method focused_today]). The app makes this node only while the build has
## timers ([method BuddyDesktopApp.mate_timers]; [Features] "timers").

## The lengths of timer offered in the menu, in minutes.
const MINUTES := [1, 3, 5, 10, 15, 20, 25, 30, 45, 60]
## Timers for something, each [id, minutes]: "Tea (4 minutes)" in the menu, and "Your tea is ready!"
## when it rings (the labels "menu.timer_<id>" and "timer.done_<id>"). The mate naps through a
## power nap ([constant NAP]) too.
const PRESETS := [["tea", 4], ["pasta", 10], ["nap", 20]]
## The power nap's id among [constant PRESETS].
const NAP := "nap"
## The lengths a focus session's stretches of focus can be, and its breaks, in minutes (the Settings
## page's Timers card), and what they are to begin with.
const FOCUS_MINUTES := [15, 20, 25, 30, 45, 50, 60]
const BREAK_MINUTES := [3, 5, 10, 15]
const DEFAULT_FOCUS := 25
const DEFAULT_BREAK := 5
## "Add 5 minutes", "Ring again in 5 minutes" and "5 more minutes of focus".
const ADD_MINUTES := 5
## The longest a timer can be, in minutes (--timer, and minutes added).
const MOST_MINUTES := 600
## How long the note of a ring or a call stays above the mate (seconds), or until it is clicked...
const NOTE_SECONDS := 20.0
## ...the note of a ring that comes again...
const AGAIN_SECONDS := 8.0
## ...and the note as a stretch of focus starts.
const START_SECONDS := 4.0
## A timer that is not stopped rings again this often (seconds), up to [constant MOST_RINGS] rings
## in all; then it is quiet, its chip saying "Time's up!" until it is stopped.
const RING_EVERY := 60.0
const MOST_RINGS := 5
## No key or mouse for this long (seconds): nobody is at the computer just now, so a ring that comes
## again, and the call back after a break, wait until somebody is.
const AWAY_SECONDS := 60.0
## This long or more between two counts (seconds), and the computer was asleep (a break, to a focus
## session; but see [member stops_out_of_sight]). Tests count in smaller steps: tick(5.0) again and
## again.
const SLEPT_SECONDS := BreakReminders.AWAY_SECONDS

## What a mate's countdown is doing: counting a timer down ([constant TIMER]), or in a focus
## session, the focus, the break, or waiting for the player after a break ([constant READY]).
enum Phase { TIMER, FOCUS, BREAK, READY }


## One mate's timer or focus session (see [Timers]). It keeps no Callable, so it can be let go of
## whenever it is done with.
class Countdown:
	## The brain of the mate it belongs to (which goes with the mate from window to window, see
	## [method MateStage.take_over_from]).
	var brain: MateBrain
	## What it is doing.
	var phase := Phase.TIMER
	## A timer for something ("tea", one of [constant PRESETS]), or "".
	var preset := ""
	## How long this count is in all, and how long is left, in seconds. (Its chip's dial is full at
	## [member total].)
	var total := 0.0
	var left := 0.0
	## A timer that has rung and not been stopped; in a focus session, the call to take a break
	## until it is answered or goes.
	var ringing := false
	## How many times a timer has rung, and how long (seconds) until it rings again.
	var rings := 0
	var next_ring := 0.0
	## After a break: the call to come back still waits for someone at the computer.
	var calling := false
	## True once this stretch of focus has been counted for the day (see [method Timers.focused_today]).
	var counted := false
	## A power nap: the nap its mate took for it ([member MateBrain.nap_count] then), or -1. While
	## the mate is still in that nap, Add 5 minutes has it sleep on, and Cancel wakes it; not once it
	## is up, or asleep again since (put to bed, say).
	var nap := -1
	## What its chip says, and a number that changes whenever the chip does (what [MateView] goes
	## by to draw it again, see [member MatePicture.soon]).
	var chip := ""
	var serial := 0
	## The computer's clock (Unix time) when it last counted.
	var stamp := 0.0

	## The whole seconds its chip shows: the time left, rounded up (so "0:00" only once it is up).
	func shown_seconds() -> int:
		return ceili(left - 0.001)


## The app whose mates count (null in tests that drive this by hand).
var app: BuddyDesktopApp
## Every timer and focus session going on, at most one a mate.
var countdowns: Array[Countdown] = []
## True where the app does not run at all while it is out of sight ([method
## Platform.stops_out_of_sight]): a long wait between two counts is then time that went by, not the
## computer asleep (see [method tick]). Tests set it themselves.
var stops_out_of_sight := Platform.stops_out_of_sight()

var _timer: Timer
# Gives every chip a number of its own (see Countdown.serial).
static var _chips := 0


func _ready() -> void:
	_timer = Timer.new()
	_timer.wait_time = 1.0
	_timer.timeout.connect(tick)
	add_child(_timer)
	_keep_ticking()


## The countdown of the mate whose brain is [param brain], or null.
func of(brain: MateBrain) -> Countdown:
	for each in countdowns:
		if each.brain == brain:
			return each
	return null


## Starts a timer of [param minutes] on the mate with [param brain], in place of anything it was
## counting (a focus session too). [param preset] says what it is for ("" for nothing, or one of
## [constant PRESETS]); a power nap has the mate nap until it rings.
func start(brain: MateBrain, minutes: int, preset: String = "") -> Countdown:
	var countdown := Countdown.new()
	countdown.brain = brain
	countdown.preset = preset
	countdown.total = clampi(minutes, 1, MOST_MINUTES) * 60.0
	countdown.left = countdown.total
	_put(countdown)
	if preset == NAP and brain.on_floor() and not brain.playing:
		brain.sleep(countdown.total + 60.0)  # (its timer wakes it, see MateBrain.remind)
		countdown.nap = brain.nap_count
	Log.info("Timer: %d minutes%s" % [roundi(countdown.total / 60.0), " (%s)" % preset if preset != "" else ""])
	return countdown


## Starts a focus session on the mate with [param brain]: a stretch of focus first (see
## [member AppSettings.focus_minutes]). A focus session on another mate ends: one runs at a time.
func start_focus(brain: MateBrain) -> Countdown:
	for each in countdowns.duplicate():
		if each.phase != Phase.TIMER and each.brain != brain:
			_forget(each)
	var countdown := Countdown.new()
	countdown.brain = brain
	countdown.phase = Phase.FOCUS
	_put(countdown)  # (first: the ring of a timer it replaces goes, and not the word below)
	_focus(countdown, _stage_of(brain))
	_show(countdown)
	Log.info("Focus session: %d minutes, then a break of %d" % [app.settings.focus_minutes, app.settings.focus_break_minutes])
	return countdown


## "Add 5 minutes": [param minutes] more for the timer counting on the mate with [param brain]. On a
## power nap, the mate sleeps on until the timer wakes it (if it is still in that nap).
func add_minutes(brain: MateBrain, minutes: int = ADD_MINUTES) -> void:
	var countdown := of(brain)
	if countdown == null or countdown.phase != Phase.TIMER or countdown.ringing:
		return
	var more := minf(minutes * 60.0, MOST_MINUTES * 60.0 - countdown.left)
	countdown.left += more
	countdown.total = maxf(countdown.total + more, countdown.left)
	if _napping(countdown):
		brain.sleep_on(countdown.left + 60.0)
	_show(countdown)


## Stops whatever the mate with [param brain] counts: "Cancel the timer", "Stop the timer" and "End
## the focus session". The note of its ring goes too. A power nap cancelled before it rings wakes
## the mate, if it is still in that nap.
func stop(brain: MateBrain) -> void:
	var countdown := of(brain)
	if countdown == null:
		return
	var stage := _stage_of(brain)
	if stage != null and stage.ringing():
		stage.view.dismiss_note()
	if stage != null:
		stage.hush()
	if not countdown.ringing and _napping(countdown):
		brain.wake()
	_forget(countdown)


## "Ring again in 5 minutes", for a timer that rings; or, in a focus session's break, "5 more
## minutes of focus" (the break comes after them, and that stretch of focus is not counted again).
## (Offered while the break's call shows, but taken a moment later too: the menu was open.)
func snooze(brain: MateBrain) -> void:
	var countdown := of(brain)
	if countdown == null or countdown.phase == Phase.READY or countdown.phase == Phase.FOCUS \
			or (countdown.phase == Phase.TIMER and not countdown.ringing):
		return
	var stage := _stage_of(brain)
	if stage != null and stage.ringing():
		stage.view.dismiss_note()
	if stage != null:
		stage.hush()
	if countdown.phase == Phase.BREAK:
		countdown.phase = Phase.FOCUS
	countdown.ringing = false
	countdown.total = ADD_MINUTES * 60.0
	countdown.left = countdown.total
	_show(countdown)


## Moves a focus session on at once: "Take the break now" while it focuses (that stretch of focus
## is not counted), "Start focusing now" in its break, and the next stretch of focus while it waits
## for the player.
func skip(brain: MateBrain) -> void:
	var countdown := of(brain)
	var stage := _stage_of(brain)
	if countdown == null or stage == null:
		return
	match countdown.phase:
		Phase.FOCUS:
			countdown.counted = true
			_take_break(countdown, stage)
		Phase.BREAK, Phase.READY:
			_focus(countdown, stage)
	_show(countdown)


## A click on the mate with [param brain] (see [method MateStage._finish_press]): a timer that rings
## stops; after a focus session's break, the next stretch of focus starts. (The note of a call to
## take a break has gone with the click already.)
func answer(brain: MateBrain) -> void:
	var countdown := of(brain)
	if countdown == null:
		return
	match countdown.phase:
		Phase.TIMER:
			if countdown.ringing:
				stop(brain)
		Phase.BREAK:
			countdown.ringing = false
		Phase.READY:
			skip(brain)


## True while [param brain]'s mate sleeps through the power nap it has a timer for. ([Reminders]
## leaves such a mate asleep while another can hold its note up.)
func napping(brain: MateBrain) -> bool:
	var countdown := of(brain)
	return countdown != null and _napping(countdown)


## True while the mate with [param brain] waits for an answer: a timer that rang and was not
## stopped, a focus session's call to take a break while it shows, and the wait for the player
## after a break. (Its menu then starts with the answers.)
func ringing(brain: MateBrain) -> bool:
	var countdown := of(brain)
	if countdown == null:
		return false
	match countdown.phase:
		Phase.TIMER:
			return countdown.ringing
		Phase.BREAK:
			var stage := _stage_of(brain)
			return countdown.ringing and stage != null and stage.ringing()
		Phase.READY:
			return true
	return false


## True while a focus session counts its focus or its break (the break reminders wait meanwhile).
func focusing() -> bool:
	for each in countdowns:
		if each.phase == Phase.FOCUS or each.phase == Phase.BREAK:
			return true
	return false


## How many stretches of focus have run to the end today. The count is kept with the settings
## ([member AppSettings.focused_count]), so a restart keeps it; a new day starts from 0.
func focused_today() -> int:
	if app == null or app.settings.focused_day != Time.get_date_string_from_system():
		return 0
	return app.settings.focused_count


## Lets go of the countdown of the mate with [param brain], which is leaving the desktop.
func drop(brain: MateBrain) -> void:
	var countdown := of(brain)
	if countdown != null:
		_forget(countdown)


## Stops everything (the build no longer has timers: a DLC given back, say).
func stop_all() -> void:
	for each in countdowns.duplicate():
		_forget(each)


## Counts the time since the last count on every countdown, rings what is due and moves the focus
## sessions on. Called once a second while something counts; tests call it by hand, with
## [param seconds] (in steps under [constant SLEPT_SECONDS], which on a computer would be the
## computer asleep).
func tick(seconds: float = -1.0) -> void:
	if app == null:
		return
	var now := Time.get_unix_time_from_system()
	for countdown in countdowns.duplicate():
		var step := seconds
		if step < 0.0:
			step = maxf(0.0, now - countdown.stamp)  # (the clock put back: no time went by)
		countdown.stamp = now
		var stage := _stage_of(countdown.brain)
		if stage == null:
			_forget(countdown)  # (its mate has gone)
			continue
		_count(countdown, stage, step)
		if countdowns.has(countdown):
			_show(countdown, stage)
	_keep_ticking()


## [param seconds] as a clock shows them: "4:59", "25:00", "90:00".
static func clock(seconds: int) -> String:
	var s := maxi(0, seconds)
	@warning_ignore("integer_division")
	return "%d:%02d" % [s / 60, s % 60]


# ---- Counting ---------------------------------------------------------------------------------

# One count of [param step] seconds on [param countdown], whose mate is on [param stage].
func _count(countdown: Countdown, stage: MateStage, step: float) -> void:
	match countdown.phase:
		Phase.TIMER:
			if countdown.ringing:
				_ring_again(countdown, stage, step)
				return
		Phase.FOCUS, Phase.BREAK:
			if step >= SLEPT_SECONDS:
				if not stops_out_of_sight:
					# The computer was asleep: that was a break, and the session waits for the player.
					Log.info("Focus session: the computer was asleep, so it waits for the player")
					_wait_for_player(countdown, stage)
					return
				Log.info("Focus session: %d seconds went by out of sight" % roundi(step))
			if countdown.ringing and not stage.ringing():
				countdown.ringing = false  # (the call to take a break has gone)
		Phase.READY:
			if countdown.calling:
				_call_back(countdown, stage)
			return
	var past := step - countdown.left  # (how far past its end this count went)
	countdown.left = maxf(0.0, countdown.left - step)
	if countdown.left > 0.0:
		return
	# (A ring waits while its mate cannot be seen: it comes on the first count it can be.)
	match countdown.phase:
		Phase.TIMER:
			if _can_ring(stage):
				_ring(countdown, stage)
		Phase.FOCUS:
			if _can_ring(stage):
				_take_break(countdown, stage)
				# The time past the end of the focus was break already (all of it, on a phone back after
				# a while out of sight): a break that is over too calls the player back.
				countdown.left = maxf(0.0, countdown.left - past)
				if countdown.left <= 0.0:
					_wait_for_player(countdown, stage)
		Phase.BREAK:
			_wait_for_player(countdown, stage)


# A timer's time is up: it rings, and keeps ringing (see _ring_again) until it is stopped.
func _ring(countdown: Countdown, stage: MateStage) -> void:
	countdown.ringing = true
	countdown.rings = 1
	countdown.next_ring = RING_EVERY
	stage.ring(_says(stage), _done(countdown), MateBrain.ACT_DANCE, NOTE_SECONDS, "timer")
	countdown.brain.celebrate()
	Log.info("Timer: %s rings" % stage.character.id)


# A timer not stopped rings again every RING_EVERY seconds, MOST_RINGS times in all, while somebody
# is at the computer to see it (one that comes due while nobody is waits for them).
func _ring_again(countdown: Countdown, stage: MateStage, step: float) -> void:
	if countdown.rings >= MOST_RINGS:
		return
	countdown.next_ring -= step
	if countdown.next_ring > 0.0 or stage.view.announcing() or not _someone_there() or not _can_ring(stage):
		return
	countdown.rings += 1
	countdown.next_ring = RING_EVERY
	stage.ring(_says(stage), _done(countdown), MateBrain.ACT_HOP, AGAIN_SECONDS, "timer")


# A stretch of focus starts, the first or the next, with a hop and a word from the mate on
# [param stage] (null: none).
func _focus(countdown: Countdown, stage: MateStage) -> void:
	var minutes: int = app.settings.focus_minutes
	countdown.phase = Phase.FOCUS
	countdown.total = minutes * 60.0
	countdown.left = countdown.total
	countdown.ringing = false
	countdown.calling = false
	countdown.counted = false
	if stage != null:
		stage.ring(_says(stage), Labels.text("timer.focus_start", {"minutes": minutes}), MateBrain.ACT_HOP, START_SECONDS)


# A stretch of focus is over: it is counted (once, if it ran to the end) and saved with the settings,
# and the mate calls the break, in its buddy's own words, with a little dance and confetti.
func _take_break(countdown: Countdown, stage: MateStage) -> void:
	if not countdown.counted:
		countdown.counted = true
		var settings := app.settings
		var today := Time.get_date_string_from_system()
		settings.focused_count = (settings.focused_count if settings.focused_day == today else 0) + 1
		settings.focused_day = today
		settings.save()
	var rest: int = app.settings.focus_break_minutes
	countdown.phase = Phase.BREAK
	countdown.total = rest * 60.0
	countdown.left = countdown.total
	countdown.ringing = true
	var id := stage.character.id
	var own: String = BreakReminders.settings_for(app.settings, id)["message"] if Features.in_build("break_reminders") else ""
	stage.ring(Labels.text("timer.break_title", {"minutes": rest}), BreakReminders.message_for(id, own), MateBrain.ACT_DANCE,
		NOTE_SECONDS, "break")
	countdown.brain.celebrate()
	Log.info("Focus session: a break of %d minutes (%d today)" % [rest, focused_today()])


# The break is over (or the computer was asleep): the session waits for the player, and the mate
# calls them back, at once if they are at the computer, else as soon as they are.
func _wait_for_player(countdown: Countdown, stage: MateStage) -> void:
	countdown.phase = Phase.READY
	countdown.total = 0.0
	countdown.left = 0.0
	countdown.ringing = false
	countdown.calling = true
	_call_back(countdown, stage)


# "Break's over! Click me when you're ready...": once somebody is at the computer, and the mate can
# be seen.
func _call_back(countdown: Countdown, stage: MateStage) -> void:
	if not _someone_there() or not _can_ring(stage):
		return
	countdown.calling = false
	stage.ring(_says(stage), Labels.text("timer.break_over_touch" if Platform.inside_window() else "timer.break_over"),
		MateBrain.ACT_HOP, NOTE_SECONDS, "timer")
	Log.info("Focus session: %s calls the player back" % stage.character.id)


# True while the mate of [param countdown], a power nap, still sleeps in the nap it took for it (see
# Countdown.nap).
static func _napping(countdown: Countdown) -> bool:
	var brain := countdown.brain
	return countdown.nap >= 0 and brain.state == MateBrain.State.SLEEP and brain.nap_count == countdown.nap


# True if [param stage]'s mate can be seen to ring now: not while it is stepping aside for a
# full-screen game (it rings once it is back). A game of hide and seek it is in ends first.
func _can_ring(stage: MateStage) -> bool:
	if stage.paused:
		return false
	if app.hide_and_seek != null and app.hide_and_seek.has_player(stage.brain):
		app.stop_hide_and_seek()
	return true


# True unless the keyboard and the mouse have been left alone for AWAY_SECONDS (where that cannot
# be told, as if somebody were there).
static func _someone_there() -> bool:
	return DesktopInfo.seconds_since_input() < AWAY_SECONDS


# The title of a ring's note: "<the buddy's name> says".
static func _says(stage: MateStage) -> String:
	return Labels.text("break.title", {"name": stage.character.display_name})


# What a timer says when it rings: "Time's up!", or what it was for.
static func _done(countdown: Countdown) -> String:
	return Labels.text("timer.done_%s" % countdown.preset) if countdown.preset != "" else Labels.text("timer.done")


# ---- The countdowns and their chips --------------------------------------------------------------

# Adds [param countdown], in place of what its mate counted before, and shows its chip.
func _put(countdown: Countdown) -> void:
	var before := of(countdown.brain)
	if before != null:
		var stage := _stage_of(before.brain)
		if stage != null and stage.ringing():
			stage.view.dismiss_note()  # (the ring of the timer it replaces goes)
		if stage != null:
			stage.hush()
		countdowns.erase(before)
	countdown.stamp = Time.get_unix_time_from_system()
	countdowns.append(countdown)
	_show(countdown)
	_keep_ticking()


# Takes [param countdown] away, and its chip.
func _forget(countdown: Countdown) -> void:
	countdowns.erase(countdown)
	if app != null:
		for stage in app.stages:
			if stage.view != null and stage.view.timer == countdown:
				stage.view.timer = null
	_keep_ticking()


# Works out what [param countdown]'s chip says, gives it a new number if that changed, and has the
# view of its mate's stage show it.
func _show(countdown: Countdown, stage: MateStage = null) -> void:
	var text := ""
	var time := clock(countdown.shown_seconds())
	match countdown.phase:
		Phase.TIMER:
			text = Labels.text("timer.done") if countdown.ringing else time
		Phase.FOCUS:
			text = Labels.text("timer.chip_focus", {"time": time})
		Phase.BREAK:
			text = Labels.text("timer.chip_break", {"time": time})
		Phase.READY:
			text = Labels.text("timer.chip_ready")
	if text != countdown.chip or countdown.serial == 0:
		countdown.chip = text
		_chips += 1
		countdown.serial = _chips
	var on := stage if stage != null else _stage_of(countdown.brain)
	if on != null and on.view != null and on.view.timer != countdown:
		on.view.timer = countdown


# The stage showing the mate with [param brain], or null.
func _stage_of(brain: MateBrain) -> MateStage:
	return app.stage_of(brain) if app != null else null


# The one-second timer runs only while something counts. (None in tests, which count by hand.)
func _keep_ticking() -> void:
	if _timer == null:
		return
	if countdowns.is_empty():
		_timer.stop()
	elif _timer.is_stopped():
		_timer.start()
